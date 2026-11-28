"""Cantilever first-bending vs frame-strut engine orders (cheap Campbell resonance check).

Treat the blade as a uniform Euler-Bernoulli cantilever of mid-span chord × thickness, using
section-family shape factors ``(K_A, K_I)`` from :mod:`fansim.structural.deflection`
(``plate``: ``1.0 / 1.0``; ``naca``: ``0.6809 / 0.4706``, #123). This is not flutter
derivatives or FEA — it only catches TPU / extreme RPM / long-span / thin-blade pathologies.

A blade riding on the rotor is excited at integer engine orders set by what stands still:
S frame struts give forcing at S, 2S and 3S times shaft speed, plus low orders 1–4 from
imbalance, the square frame's corners and lopsided inflow. Blade-pass frequency
(n_blades × rev) is what a *fixed* point (the struts, a microphone) feels, not what one
blade feels. ``ok`` follows the strong strut orders (S, 2S), not f1/BPF. The f1/BPF
margin is still stamped as a frame-side check, where BPF is the right frequency.

Wide plates (span/chord ≲ :data:`~fansim.structural.deflection.BEAM_ASPECT_MIN`) stamp
``beam_regime_ok=False`` without failing the resonance gate alone (§19.18).

With a full tip ring (shroud, §2.1) the blades are tied together and vibrate as a
ring-and-blades disk. Then blade count matters again through nodal diameters, and the
ring check is a separate FEA problem. The simple per-blade rule below is for free-tip
blades.

Engine-order crossings use a ±5 % band (customary Campbell margin; textbook rule as
used in Moss 1987, NASA CR NTRS 19870016951 — we implement the rule in our own code;
nothing is copied from that PDF). Default operating window is 450–2000 rpm (Noctua
NF-A12x25 PWM spec; lead 67 measured ~1978–2132 rpm under load/free, so a 12×
crossing just above 2000 rpm can sit outside this default window).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from fansim.geometry.blade import BladeParams
from fansim.manufacturability.materials import MATERIALS
from fansim.structural.deflection import (
    BEAM_ASPECT_MIN,
    _fdm_e_factor,
    _section_shape_factors,
    _validate_radii,
    beam_aspect_ratio,
)
from fansim.structural.stress import MM_TO_M

CANTILEVER_LAMBDA = 1.875104
MIN_F1_OVER_BPF = 1.2

# fansim/cfd/frame.py: "Four radial struts fused into one solid."
DEFAULT_N_STRUTS = 4

# Noctua NF-A12x25 PWM range (spec). Not automatically widened to lead 67's
# measured 2132 rpm free-delivery point.
DEFAULT_RPM_LO = 450.0
DEFAULT_RPM_HI = 2000.0

# ±5 % band on speed / frequency: customary Campbell margin.
CAMPBELL_BAND = 0.05

# Optional Southwell spin-stiffening: f(rpm)^2 = f0^2 + K·(rpm/60)^2.
# An order-of-magnitude K ≈ 1.2 is sometimes quoted for a cantilever first
# flap mode; the coefficient citation was not independently checked, and at
# ~33 rev/s vs 200–500 Hz the shift is well under 1 %. Default is 0 (omit).
DEFAULT_SOUTHWELL_K = 0.0


@dataclass(frozen=True)
class CampbellCrossing:
    """One engine-order intersection with blade f1, in rpm."""

    engine_order: int
    rpm: float
    severity: str  # "strong" (S, 2S) or "watch" (3S and 1–4)
    in_window: bool  # ±band overlaps [rpm_lo, rpm_hi]
    at_or_below_hi: bool  # ±band lower edge is at or below rpm_hi (startup + range)


@dataclass
class FlutterReport:
    ok: bool
    f1_hz: float
    rpm_hz: float
    bpf_hz: float
    margin: float
    reason: str = ""
    beam_aspect: float = float("inf")
    beam_regime_ok: bool = True
    crossings: tuple[CampbellCrossing, ...] = ()
    n_struts: int = DEFAULT_N_STRUTS
    campbell_ok: bool = True
    bpf_ok: bool = True
    campbell_watch: bool = False


def _mid_station(params: BladeParams):
    if not params.stations:
        raise ValueError("BladeParams.stations must not be empty")
    return min(params.stations, key=lambda s: abs(float(s.r_frac) - 0.5))


def first_bending_hz(params: BladeParams, material: str = "PETG") -> float:
    mat = MATERIALS[material]
    hub, tip = _validate_radii(params)
    span_m = max(tip - hub, 1.0) * MM_TO_M
    st = _mid_station(params)
    chord_raw = float(st.chord)
    thick_raw = float(st.thickness)
    if not (math.isfinite(chord_raw) and math.isfinite(thick_raw)):
        raise ValueError(
            f"station chord and thickness must be finite, got chord={st.chord!r}, thickness={st.thickness!r}"
        )
    chord_m = max(chord_raw, 1e-3) * MM_TO_M
    thick_m = max(thick_raw, 1e-4) * chord_m
    k_a, k_i = _section_shape_factors(params)
    area = k_a * chord_m * thick_m
    inertia = k_i * chord_m * thick_m ** 3 / 12.0
    mu = mat.density_kg_m3 * area
    e = mat.youngs_modulus_gpa * 1e9 * _fdm_e_factor(material)
    return float(
        (CANTILEVER_LAMBDA ** 2) / (2.0 * math.pi) * math.sqrt(e * inertia / (mu * span_m ** 4))
    )


def max_blades_for_margin(
    f1_hz: float,
    rpm: float,
    *,
    min_margin: float = MIN_F1_OVER_BPF,
) -> int:
    """Largest blade count that still clears ``f1 / BPF ≥ min_margin`` at ``rpm``.

    This is a frame-side helper (the struts feel BPF). It is not advice for
    the blade-excitation check; blade count does not change what one blade feels.
    """
    f1 = float(f1_hz)
    rpm_f = float(rpm)
    margin_f = float(min_margin)
    if not (math.isfinite(f1) and math.isfinite(rpm_f)):
        raise ValueError(f"f1_hz and rpm must be finite, got f1_hz={f1_hz!r}, rpm={rpm!r}")
    if not (math.isfinite(margin_f) and margin_f > 0.0):
        raise ValueError(f"min_margin must be finite and > 0, got {min_margin!r}")
    if rpm_f <= 0.0 or f1 <= 0.0:
        return 0
    max_bpf = f1 / margin_f
    return max(0, math.floor(max_bpf * 60.0 / rpm_f))


def default_engine_orders(n_struts: int = DEFAULT_N_STRUTS) -> tuple[int, ...]:
    s = max(int(n_struts), 1)
    return tuple(sorted({1, 2, 3, 4, s, 2 * s, 3 * s}))


def crossing_rpm(
    f1_hz: float,
    engine_order: int,
    *,
    k_southwell: float = DEFAULT_SOUTHWELL_K,
) -> float | None:
    """Shaft speed (rpm) where f1 meets ``engine_order`` times rev/s. None if no positive root."""
    eo = float(engine_order)
    w2 = eo * eo - float(k_southwell)
    if w2 <= 0 or f1_hz <= 0:
        return None
    return 60.0 * float(f1_hz) / math.sqrt(w2)


def _band_edges(rpm_x: float, band: float) -> tuple[float, float]:
    b = max(float(band), 0.0)
    return rpm_x / (1.0 + b), rpm_x * (1.0 + b)


def campbell_crossings(
    f1_hz: float,
    rpm_range: tuple[float, float] = (DEFAULT_RPM_LO, DEFAULT_RPM_HI),
    n_struts: int = DEFAULT_N_STRUTS,
    orders: tuple[int, ...] | None = None,
    band: float = CAMPBELL_BAND,
    k_southwell: float = DEFAULT_SOUTHWELL_K,
) -> list[CampbellCrossing]:
    """Engine-order crossings of ``f1_hz`` over ``rpm_range`` (default 450–2000 rpm)."""
    lo, hi = float(rpm_range[0]), float(rpm_range[1])
    if hi < lo:
        lo, hi = hi, lo
    s = max(int(n_struts), 1)
    use = orders if orders is not None else default_engine_orders(s)
    out: list[CampbellCrossing] = []
    for eo in use:
        rpm_x = crossing_rpm(f1_hz, int(eo), k_southwell=k_southwell)
        if rpm_x is None:
            continue
        blo, bhi = _band_edges(rpm_x, band)
        in_window = blo <= hi and bhi >= lo
        at_or_below_hi = blo <= hi
        harmonic = int(eo) // s if (int(eo) % s == 0) else 0
        severity = "strong" if harmonic in (1, 2) else "watch"
        out.append(CampbellCrossing(
            engine_order=int(eo),
            rpm=float(rpm_x),
            severity=severity,
            in_window=in_window,
            at_or_below_hi=at_or_below_hi,
        ))
    return out


def resonance_user_message(
    *,
    f1_hz: float,
    bpf_hz: float,
    margin: float,
    min_margin: float,
    material: str,
    n_blades: int,
    rpm: float,
) -> str:
    """Legacy BPF-gate text (frame-side). Not used for the blade-excitation flag."""
    need_f1 = float(bpf_hz) * float(min_margin)
    return (
        f"frame/strut blade-pass check ({material}): the blade's natural bend "
        f"frequency ({f1_hz:.0f} Hz) vs the blade-pass tone (BPF {bpf_hz:.0f} Hz = "
        f"{n_blades} blades x {rpm:.0f} RPM) is {margin:.2f}x; the frame-side "
        f"margin is {min_margin:.1f}x (>= {need_f1:.0f} Hz). This is what the "
        f"struts feel, not a blade-excitation verdict."
    )


def _shroud_note(params: BladeParams) -> str:
    t = float(getattr(params, "shroud_thick_mm", 0.0) or 0.0)
    if t <= 0.0:
        return ""
    return (
        " Note: a full tip ring ties the blades into a disk, so this per-blade "
        "rule is only a first look (nodal-diameter modes need FEA)."
    )


def campbell_user_message(
    *,
    f1_hz: float,
    material: str,
    crossings: list[CampbellCrossing],
    n_struts: int,
    rpm_lo: float,
    rpm_hi: float,
    band: float,
    bpf_margin: float,
    params: BladeParams | None = None,
) -> str:
    """Plain-language Campbell text. Never advises dropping the blade count."""
    strong = [c for c in crossings if c.severity == "strong" and c.at_or_below_hi]
    watch = [c for c in crossings if c.severity == "watch" and c.in_window]
    shroud = _shroud_note(params) if params is not None else ""
    band_pct = band * 100.0
    if strong:
        bits = ", ".join(f"{c.engine_order}x near {c.rpm:.0f} rpm" for c in strong)
        where = "inside the PWM window or already crossed on the way up to idle"
        return (
            f"blade vibration risk ({material}): first bend at {f1_hz:.0f} Hz crosses "
            f"a strong strut engine order ({bits}; {n_struts} frame struts; "
            f"{rpm_lo:.0f}-{rpm_hi:.0f} rpm, ±{band_pct:.0f} % band, {where}). "
            f"Avoid that PWM speed or stiffen the blade (raise Thickness mid, or "
            f"shorten Tip radius). Blade count does not change what one blade feels."
            f"{shroud}"
        )
    if watch:
        bits = ", ".join(f"{c.engine_order}x near {c.rpm:.0f} rpm" for c in watch)
        return (
            f"blade vibration watch ({material}): first bend at {f1_hz:.0f} Hz is "
            f"within {band_pct:.0f} % of {bits} ({n_struts} frame struts; "
            f"{rpm_lo:.0f}-{rpm_hi:.0f} rpm). 12x is the 3rd strut harmonic and is "
            f"a weaker kick than 4x/8x — this is a watch, not a reject. Avoid "
            f"dwelling there or stiffen the blade. (f1 vs BPF {bpf_margin:.2f}x is "
            f"a frame/strut check only.)"
            f"{shroud}"
        )
    return ""


def flutter_report(
    params: BladeParams,
    material: str = "PETG",
    min_margin: float = MIN_F1_OVER_BPF,
    *,
    n_struts: int = DEFAULT_N_STRUTS,
    rpm_lo: float = DEFAULT_RPM_LO,
    rpm_hi: float = DEFAULT_RPM_HI,
    band: float = CAMPBELL_BAND,
    k_southwell: float = DEFAULT_SOUTHWELL_K,
) -> FlutterReport:
    rpm = float(params.rpm)
    n_blades = int(params.n_blades)
    margin_f = float(min_margin)
    if not (math.isfinite(rpm) and rpm >= 0.0):
        raise ValueError(f"rpm must be finite and >= 0, got {params.rpm!r}")
    if n_blades < 0:
        raise ValueError(f"n_blades must be >= 0, got {params.n_blades!r}")
    if not (math.isfinite(margin_f) and margin_f > 0.0):
        raise ValueError(f"min_margin must be finite and > 0, got {min_margin!r}")
    f1 = first_bending_hz(params, material)
    rpm_hz = rpm / 60.0
    bpf = n_blades * rpm_hz
    margin = float(f1 / bpf) if bpf > 1e-9 else float("inf")
    bpf_ok = margin >= margin_f
    aspect = beam_aspect_ratio(params, station="mid")
    regime = aspect >= BEAM_ASPECT_MIN
    crossings = tuple(campbell_crossings(
        f1,
        rpm_range=(rpm_lo, rpm_hi),
        n_struts=n_struts,
        band=band,
        k_southwell=k_southwell,
    ))
    strong = [c for c in crossings if c.severity == "strong" and c.at_or_below_hi]
    watch = [c for c in crossings if c.severity == "watch" and c.in_window]
    campbell_ok = not strong
    campbell_watch = bool(watch) and campbell_ok
    ok = campbell_ok
    reason = campbell_user_message(
        f1_hz=f1,
        material=material,
        crossings=list(crossings),
        n_struts=n_struts,
        rpm_lo=rpm_lo,
        rpm_hi=rpm_hi,
        band=band,
        bpf_margin=margin,
        params=params,
    )
    if not reason and not regime:
        reason = (
            f"WARN beam regime: mid span/chord={aspect:.2f} < {BEAM_ASPECT_MIN} "
            f"(wide plate; f1 is order-of-magnitude only — §19.18)"
        )
    return FlutterReport(
        ok, f1, rpm_hz, bpf, margin, reason, aspect, regime,
        crossings=crossings,
        n_struts=int(n_struts),
        campbell_ok=campbell_ok,
        bpf_ok=bpf_ok,
        campbell_watch=campbell_watch,
    )
