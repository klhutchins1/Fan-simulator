"""Opt-in "point already stalled" flag for steady CFD (research lead #84).

Idea (Vo, Tan & Greitzer, J. Turbomach. 130(1):011023, 2008; Vo's MIT thesis, hdl:1721.1/8104):
a blade row's steady solution stops existing once tip-clearance flow (a) spills ahead of the
leading-edge plane and (b) backflows at the trailing-edge plane, both just below the blade tip.
A frozen-rotor (MRF) steady solve cannot show rotating stall cells, so a point in that state
limit-cycles and its flow number is not a real operating point. This module counts reversed
axial flow in the outer tip band of two thin slabs, one just upstream of the blade's leading edge
and one just downstream of its trailing edge, and turns the result into a label.

WARNING-FIRST. Nothing here changes CFM, efficiency, pass/fail or any optimizer score. It is off
unless ``FANSIM_TIP_STALL=1`` (or a caller passes metrics in explicitly). The thresholds are
STARTING VALUES taken from a scout note, not calibrated: they have not been run on a stored CFD
field. Pure numpy; reuses ``fansim.cfd.flow_report`` samples and the blade LE/TE z-range.

Axial sign: fansim's CFD frame flows inlet -Z -> outlet +Z (``flow_sign=+1``), so reversed means
Uz < 0. Weights are cell volumes; the slabs have equal thickness, so that is an area weight.
"""

from __future__ import annotations

import math
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from fansim.cfd.flow_report import FlowSamples
from fansim.cfd.spanwise import cylindrical_velocity

ENV_FLAG = "FANSIM_TIP_STALL"
TIP_BAND_FRAC = 0.05          # outer share of the hub-to-tip span that is "the tip"
GAP_CAP_FRAC = 0.03           # band reaches this share of tip_r past the blade tip when r_case is unknown
PLANE_GAP_FRAC_OF_EXTENT = 0.05  # slab starts this share of the blade's axial extent outside LE / TE
MIN_GAP_M = 0.001
SLAB_HALF_FRAC = 0.02         # slab half-thickness as a share of tip_r (min 1 mm)
REVERSE_TOL = 0.02            # Uz below -tol * (plane mean forward speed) counts as reversed
WATCH_FRAC = 0.02             # reversed share of the tip band that counts as "present" (unvalidated)
MIN_CELLS = 50                # fewer effective cells than this in a tip band: say "unavailable", do not guess
                              # (one cell of n is 1/n of the share; 2 % needs n >= 50 to be resolved)

CLEAR, WATCH, NEAR_STALL, UNAVAILABLE = "clear", "watch", "near_stall", "unavailable"


def tip_stall_enabled(env: dict | None = None) -> bool:
    """True when the opt-in flag is set (``FANSIM_TIP_STALL`` = 1 / true / yes / on)."""
    val = (os.environ if env is None else env).get(ENV_FLAG, "")
    return str(val).strip().lower() in ("1", "true", "yes", "on")


@dataclass
class TipStallMetrics:
    le_backflow_frac: float
    te_backflow_frac: float
    le_cells: int
    te_cells: int
    verdict: str
    net_reversed: bool = False
    plane_z_le: float = math.nan
    plane_z_te: float = math.nan
    missing: dict[str, str] = field(default_factory=dict)

    @property
    def applies(self) -> bool:
        """True when the metric produced a watch / near-stall reading."""
        return self.verdict in (WATCH, NEAR_STALL)

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, v in list(d.items()):
            if isinstance(v, float) and math.isnan(v):
                d[k] = None
        return d


def tip_planes(blade_z: tuple[float, float], tip_r: float,
               gap_m: float | None = None) -> tuple[float, float, float]:
    """``(z_le_centre, z_te_centre, half_width)`` of the two tip slabs, just outside the blade row.

    ``gap_m`` overrides the clear distance between the blade end and the slab (default 5 % of the
    blade's axial extent, at least 1 mm). Pass the MRF margin to keep the slab outside the MRF zone.
    """
    le, te = float(min(blade_z)), float(max(blade_z))
    half = max(SLAB_HALF_FRAC * float(tip_r), MIN_GAP_M)
    gap = float(gap_m) if gap_m is not None else max(PLANE_GAP_FRAC_OF_EXTENT * (te - le), MIN_GAP_M)
    return le - gap - half, te + gap + half, half


def _plane_backflow(pts, uz, r, w, z0, half, *, hub_r, tip_r, r_hi, flow_sign, tol):
    """``(reversed_share_of_tip_band, effective_cells, annulus_mean_forward, n_cells)`` on one slab."""
    on = np.abs(pts[:, 2] - z0) <= half
    ann = on & (r >= hub_r) & (r <= tip_r)
    w_ann = float(np.sum(w[ann]))
    mean_fwd = float(np.sum(flow_sign * uz[ann] * w[ann]) / w_ann) if w_ann > 0 else math.nan
    r_lo = tip_r - TIP_BAND_FRAC * (tip_r - hub_r)
    band = on & (r >= r_lo) & (r <= r_hi)
    n = int(np.count_nonzero(band))
    wb = float(np.sum(w[band]))
    if n == 0 or wb <= 0 or not math.isfinite(mean_fwd):
        return math.nan, 0.0, mean_fwd, n
    n_eff = wb * wb / float(np.sum(w[band] ** 2))  # equal weights: n; one huge cell: ~1
    rev = (flow_sign * uz[band]) < -tol * abs(mean_fwd)
    return float(np.sum(w[band] * rev) / wb), n_eff, mean_fwd, n


def compute_tip_stall(
    s: FlowSamples, *, hub_r: float, tip_r: float, blade_z: tuple[float, float] | None,
    r_case: float | None = None, flow_sign: float = 1.0, tol: float = REVERSE_TOL,
    watch_frac: float = WATCH_FRAC, gap_m: float | None = None,
) -> TipStallMetrics:
    """Reversed-flow share in the outer tip band just ahead of the LE and just behind the TE."""
    missing: dict[str, str] = {}
    if blade_z is None:
        # Fixed planes can cut through the blade row, and blade-passage flow would read as backflow.
        return TipStallMetrics(math.nan, math.nan, 0, 0, UNAVAILABLE,
                               missing={"planes": "blade position unknown: no tip planes placed"})
    pts, u, w = np.asarray(s.pts, float), np.asarray(s.u, float), np.asarray(s.w, float)
    r, uz, _ = cylindrical_velocity(pts, u)
    r_hi = float(r_case) if r_case is not None else float(tip_r) * (1.0 + GAP_CAP_FRAC)
    z_le, z_te, half = tip_planes(blade_z, tip_r, gap_m)
    kw = dict(hub_r=float(hub_r), tip_r=float(tip_r), r_hi=r_hi, flow_sign=float(flow_sign), tol=float(tol))
    le, eff_le, mean_le, n_le = _plane_backflow(pts, uz, r, w, z_le, half, **kw)
    te, eff_te, mean_te, n_te = _plane_backflow(pts, uz, r, w, z_te, half, **kw)
    net_rev = bool((math.isfinite(mean_te) and mean_te < 0) or (math.isfinite(mean_le) and mean_le < 0))
    for name, val, eff, n in (("le", le, eff_le, n_le), ("te", te, eff_te, n_te)):
        if eff < MIN_CELLS or not math.isfinite(val):
            missing[f"{name}_backflow_frac"] = (
                f"only {n} cells ({eff:.0f} effective) in the tip band (need {MIN_CELLS})")
    if missing:
        return TipStallMetrics(le, te, n_le, n_te, UNAVAILABLE, net_rev, z_le, z_te, missing)
    hits = int(le >= watch_frac) + int(te >= watch_frac)
    verdict = NEAR_STALL if (hits == 2 or net_rev) else WATCH if hits == 1 else CLEAR
    return TipStallMetrics(le, te, n_le, n_te, verdict, net_rev, z_le, z_te, missing)


def _pct(x: float) -> str:
    return f"{100.0 * x:.1f}%"


def label(m: TipStallMetrics | None) -> str:
    """Plain-language label, or '' when there is nothing to warn about."""
    if m is None or not m.applies:
        return ""
    detail = f"reversed flow at the blade tips: ahead {_pct(m.le_backflow_frac)}, behind {_pct(m.te_backflow_frac)}"
    if m.verdict == NEAR_STALL:
        extra = "; net flow reversed" if m.net_reversed else ""
        return f"NEAR-STALL, don't trust this flow number ({detail}{extra})"
    return f"WATCH: this point may be close to stall ({detail})"


def sanity_note(m: TipStallMetrics | None, *, drift_pct: float, osc_pct: float) -> str | None:
    """Replacement text for the generic non-convergence note, or None when the metric does not apply."""
    text = label(m)
    if not text:
        return None
    return (f"{text}; steady solve cannot settle past stall onset "
            f"(flow_drift_pct={drift_pct:.2f}%, oscillation_pct={osc_pct:.2f}%)")


def pq_point_style(verdict: str | None, enabled: bool | None = None) -> dict:
    """Marker style for a CFD point on a P-Q plot. Default (flag off): unchanged, full colour."""
    on = tip_stall_enabled() if enabled is None else bool(enabled)
    if on and verdict in (WATCH, NEAR_STALL):
        return {"opacity": 0.35 if verdict == WATCH else 0.2, "color": "#9e9e9e",
                "hover": label_for_verdict(verdict)}
    return {"opacity": 1.0, "color": None, "hover": ""}


def label_for_verdict(verdict: str) -> str:
    return {WATCH: "watch: close to stall", NEAR_STALL: "near-stall: don't trust"}.get(verdict, "")


def compute_for_case(case_dir, *, mesh=None, loader=None) -> TipStallMetrics | None:
    """Metrics for a saved case field; None when fields or geometry are missing (never raises)."""
    try:
        from fansim.cfd.flow_report_case import (
            _default_loader, blade_z_extent, case_geometry, samples_from_mesh,
        )
        case_dir = Path(case_dir)
        if mesh is None:
            mesh = (loader or _default_loader)(case_dir)
        if mesh is None:
            return None
        hub_r, tip_r, _z = case_geometry(case_dir, mesh)
        return compute_tip_stall(samples_from_mesh(mesh), hub_r=hub_r, tip_r=tip_r,
                                 blade_z=blade_z_extent(case_dir, hub_r=hub_r))
    except Exception:  # noqa: BLE001 - a warning must never break a sanity run
        return None


def stamp(raw: dict, m: TipStallMetrics | None, enabled: bool | None = None) -> dict:
    """Copy the verdict and label into a score ``raw`` / ``extra`` dict, only when enabled and it fired.

    Adds metadata for ``score_caption``; it never touches CFM, efficiency or any objective value.
    """
    on = tip_stall_enabled() if enabled is None else bool(enabled)
    if on and m is not None and m.applies:
        raw["tip_stall_verdict"] = m.verdict
        raw["tip_stall_label"] = label(m)
    return raw
