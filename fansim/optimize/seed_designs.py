"""Opt-in seeds for the NSGA-II first generation (research lead #94).

A seed is a design we already know is good (Stock replica, a previous run's Pareto row, a cockpit
flat dict). This module turns it into the optimizer's own trial parameters and enqueues it so that
NSGA-II evaluates it first AND can breed from it.

Why not plain ``study.enqueue_trial``: in Optuna 5.1.0 (installed) an enqueued trial is evaluated
first, but NSGA-II never gives it a generation number, so it is not in generation 0 and is not in the
parent pool of any later generation (measured, see docs/qa/notes/research-lead94-2026-12-10.md). The
seeded trial is therefore added as a WAITING trial that already carries
``NSGAIISampler:generation = 0``. That is an internal Optuna key, not a documented API: if a future
Optuna stops reading it, the seeds silently go back to "evaluated first, never a parent". The tests
check the key still works on the installed version.

Out-of-range values: Optuna only warns and evaluates the value as given, and fansim builds it as
given. So seeds are validated here first; the default is to REJECT an out-of-range seed (never clip
silently). ``on_out_of_range="clip"`` is available as an explicit choice.

Nothing here runs unless the caller passes seeds.
"""

from __future__ import annotations

import json
import math
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

NSGA_GENERATION_KEY = "NSGAIISampler:generation"
MAX_SEEDS = 4                      # scout: keep seeds to a few of the 16 so the search stays diverse
ON_OUT_OF_RANGE = ("reject", "clip")

# Keys the optimizer samples in its default (non-extended, no features) search, see suggest_params.
CORE_KEYS: tuple[str, ...] = (
    "n_blades",
    "stagger_root", "stagger_mid", "stagger_tip",
    "chord_root", "chord_mid", "chord_tip",
    "sweep_mid", "sweep_tip",
    "lean_mid", "lean_tip",
    "max_camber",
)
_INT_KEYS = {"n_blades", "spacing_seed", "stator_n_extra",
             "tubercle_waves", "serration_waves", "dimple_rows", "dimple_cols"}

# Recipe-only fields a 12-key seed cannot carry (reported, not silently dropped).
_LOSSY_SCALARS = {
    "shroud_thick_mm": 0.0, "sickle_mm": 0.0, "tip_round": 0.0,
    "winglet_sweep": 0.0, "winglet_lean": 0.0, "spacing_spread": 0.0,
    "tip_notch_count": 0,
}
_LOSSY_DEFAULTS = {           # default of the optimizer's fixed (non-searched) values
    "section_family": "naca", "span_interp": "linear",
    "le_thick_scale": 1.0, "te_thick_scale": 1.0,
}


@dataclass
class SeedSpec:
    """One candidate seed: the optimizer parameter dict plus what was dropped / why it was rejected."""
    label: str
    params: dict = field(default_factory=dict)
    dropped: list = field(default_factory=list)     # recipe fields the seed cannot carry
    problems: list = field(default_factory=list)    # missing / non-numeric / out-of-range
    clipped: list = field(default_factory=list)     # (key, from, to) if clip mode was used

    @property
    def ok(self) -> bool:
        return not self.problems


def optimizer_bounds(space: str = "open", *, with_features: bool = False,
                     with_spacing: bool = False, with_extended: bool = False,
                     hub_radius_range: tuple[float, float] | None = None,
                     with_winglet: bool = False, with_shroud: bool = False,
                     with_sickle: bool = False, stator: bool = False,
                     max_tip_radius: float | None = None) -> dict[str, tuple[float, float, bool]]:
    """``{param: (lo, hi, is_int)}`` of the parameters ``suggest_params`` (and the feature / sickle /
    stator helpers) sample for these flags. Mirrors search_space.py; the tip cap of
    ``frame_half_mm`` is not modelled (callers pass ``max_tip_radius``)."""
    from fansim.optimize import search_space as ss

    b = ss.BOUNDS[space]
    out: dict[str, tuple[float, float, bool]] = {}
    for k in CORE_KEYS:
        lo, hi = b[k]
        out[k] = (float(lo), float(hi), k in _INT_KEYS)
    if with_extended:
        for k in ("thickness_root", "thickness_mid", "thickness_tip", "camber_pos"):
            lo, hi = ss.EXTENDED[k]
            out[k] = (float(lo), float(hi), False)
    hub_range = hub_radius_range or (ss.EXTENDED["hub_radius"] if with_extended else None)
    if hub_range is not None:
        out["hub_radius"] = (float(hub_range[0]), float(hub_range[1]), False)
    if max_tip_radius is not None:
        out["tip_radius"] = (float(min(48.0, max_tip_radius - 1.0)), float(max_tip_radius), False)
    elif with_extended:
        lo, hi = ss.EXTENDED["tip_radius"]
        out["tip_radius"] = (float(lo), float(hi), False)
    if with_features:
        out.update({
            "tubercle_amp": (0.0, 0.10, False), "tubercle_waves": (0, 8, True),
            "serration_amp": (0.0, 0.06, False), "serration_waves": (0, 12, True),
            "dimple_amp": (0.0, 0.35, False), "dimple_rows": (0, 6, True), "dimple_cols": (0, 6, True),
        })
    if with_shroud:
        out["shroud_height_frac"] = (0.30, 1.0, False)
    if with_winglet:
        for k in ("winglet_sweep", "winglet_lean"):
            lo, hi = ss.WINGLET[k]
            out[k] = (float(lo), float(hi), False)
    if with_spacing:
        out["spacing_spread"] = (0.0, 0.6, False)
        out["spacing_seed"] = (0, 99999, True)
    if with_sickle:
        lo, hi = ss.SICKLE_BOUNDS
        out["sickle_mm"] = (float(lo), float(hi), False)
    if stator:
        for k in ("stator_stagger_deg", "stator_n_extra"):
            lo, hi = ss.STATOR_BOUNDS[k]
            out[k] = (float(lo), float(hi), k in _INT_KEYS)
    return out


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def flat_to_seed(flat: Mapping, bounds: Mapping[str, tuple[float, float, bool]], *,
                 label: str = "seed", on_out_of_range: str = "reject") -> SeedSpec:
    """Map a flat design dict (cockpit / ``blade_to_flat`` / Pareto row ``params``) to optimizer params.

    Only keys the optimizer samples are kept. Recipe-only content that the seed cannot carry
    (7-station station list, plate sections, tip notches, ...) is listed in ``dropped``.
    """
    if on_out_of_range not in ON_OUT_OF_RANGE:
        raise ValueError(f"on_out_of_range must be one of {ON_OUT_OF_RANGE}, got {on_out_of_range!r}")
    spec = SeedSpec(label=label)
    for k, (lo, hi, is_int) in bounds.items():
        if k not in flat or flat[k] is None:
            spec.problems.append(f"missing {k}")
            continue
        v = _num(flat[k])
        if v is None:
            spec.problems.append(f"{k} is not a finite number: {flat[k]!r}")
            continue
        if is_int:
            if abs(v - round(v)) > 1e-9:
                spec.problems.append(f"{k}={v:g} is not an integer")
                continue
            v = int(round(v))
        if v < lo - 1e-9 or v > hi + 1e-9:
            if on_out_of_range == "clip":
                nv = min(max(v, lo), hi)
                nv = int(round(nv)) if is_int else nv
                spec.clipped.append((k, v, nv))
                v = nv
            else:
                spec.problems.append(f"{k}={v:g} outside [{lo:g}, {hi:g}]")
                continue
        spec.params[k] = v
    # what the seed cannot carry
    if flat.get("stations"):
        spec.dropped.append(f"full station list ({len(flat['stations'])} stations) -> root/mid/tip slots only")
    for k in ("camber_root", "camber_tip"):
        if k in flat and "max_camber" in flat and abs(float(flat[k]) - float(flat["max_camber"])) > 1e-6:
            spec.dropped.append(f"{k}={float(flat[k]):.4f} differs from max_camber (optimizer uses one camber)")
    for k, zero in _LOSSY_SCALARS.items():
        if k in bounds:
            continue
        v = flat.get(k)
        if v not in (None, False) and _num(v) is not None and abs(float(v) - zero) > 1e-9:
            spec.dropped.append(f"{k}={v}")
    for k, dflt in _LOSSY_DEFAULTS.items():
        v = flat.get(k)
        if v is not None and str(v) != str(dflt):
            spec.dropped.append(f"{k}={v} (optimizer default {dflt})")
    return spec


def load_seed_source(source: str) -> list[tuple[str, dict]]:
    """``"stock"`` -> the parametric Stock a12x25 flat; a ``.json`` path -> Pareto rows / flats / db rows.

    Accepted JSON shapes: a list of Pareto rows (``{"params": {...}}``), a single flat dict, or
    ``{"pareto": [...]}``. Rows are returned best-first only if the file already is (no re-ranking).
    """
    key = str(source).strip()
    if key.lower() in ("stock", "stock:a12x25"):
        from fansim.optimize.search_space import stock_blade_flat
        return [("stock", dict(stock_blade_flat("a12x25")))]
    p = Path(key)
    if not p.is_file():
        raise FileNotFoundError(f"seed source not found: {source!r} (use 'stock' or a pareto.json path)")
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "pareto" in data:
        data = data["pareto"]
    rows = data if isinstance(data, list) else [data]
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            continue
        flat = r.get("params") if isinstance(r.get("params"), dict) else r
        out.append((f"{p.name}#{r.get('trial', i)}", dict(flat)))
    return out


def enqueue_seeds(study, seeds: Iterable[SeedSpec], *, as_generation_zero: bool = True,
                  population_size: int = 16) -> list[dict]:
    """Enqueue validated seeds. Returns one report dict per seed (enqueued / skipped + reason).

    ``as_generation_zero=True`` adds the WAITING trial with ``NSGAIISampler:generation = 0`` so the
    seeds count in generation 0 (and so in the parent pool). ``False`` uses plain
    ``study.enqueue_trial`` (evaluated first, never a parent in Optuna 5.1.0).
    """
    import optuna

    report = []
    n_ok = 0
    for s in seeds:
        if not s.ok:
            report.append({"label": s.label, "enqueued": False, "reason": "; ".join(s.problems)})
            continue
        if n_ok >= MAX_SEEDS:
            report.append({"label": s.label, "enqueued": False, "reason": f"more than {MAX_SEEDS} seeds"})
            continue
        if n_ok >= population_size:
            report.append({"label": s.label, "enqueued": False, "reason": "more seeds than population_size"})
            continue
        if as_generation_zero:
            study.add_trial(optuna.create_trial(
                state=optuna.trial.TrialState.WAITING,
                system_attrs={"fixed_params": dict(s.params), NSGA_GENERATION_KEY: 0},
            ))
        else:
            study.enqueue_trial(dict(s.params))
        n_ok += 1
        report.append({"label": s.label, "enqueued": True, "dropped": list(s.dropped),
                       "clipped": list(s.clipped), "generation_zero": bool(as_generation_zero)})
    return report


def prepare_seeds(sources: Iterable[str] | None, bounds, *, on_out_of_range: str = "reject",
                  extra_flats: Iterable[tuple[str, Mapping]] = ()) -> list[SeedSpec]:
    """Load seed sources and map each to a :class:`SeedSpec` (validated against ``bounds``)."""
    specs: list[SeedSpec] = []
    for src in sources or ():
        for label, flat in load_seed_source(src):
            specs.append(flat_to_seed(flat, bounds, label=label, on_out_of_range=on_out_of_range))
    for label, flat in extra_flats:
        specs.append(flat_to_seed(flat, bounds, label=label, on_out_of_range=on_out_of_range))
    return specs


def warn_seed_report(report: list[dict]) -> None:
    for r in report:
        if not r["enqueued"]:
            warnings.warn(f"seed {r['label']!r} not enqueued: {r['reason']}", stacklevel=2)
        elif r.get("dropped"):
            warnings.warn(f"seed {r['label']!r} enqueued, but it cannot carry: {', '.join(r['dropped'])}",
                          stacklevel=2)
