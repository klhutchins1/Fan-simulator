"""Opt-in tonal phase-cancellation helper. Broadband correction waits for a BPM spectrum.

F_h = |∫ w(r) exp(−i h B Δθ(r)) dr| / ∫ w(r) dr, with w = r³ by default.
The blade line is mid-chord. ``tonal.py`` and ``frame.py`` are unchanged.
The result is a relative upper bound, not a calibrated BPF level.
"""

from __future__ import annotations

import cmath
import math
import os


def _enabled(enable: bool) -> bool:
    return bool(enable) or os.environ.get("FANSIM_SWEEP_PHASE") == "1"


def _interp(stations, attr: str, frac: float) -> float:
    ordered = sorted(stations, key=lambda s: s.r_frac)
    if frac <= ordered[0].r_frac:
        return float(getattr(ordered[0], attr))
    if frac >= ordered[-1].r_frac:
        return float(getattr(ordered[-1], attr))
    for left, right in zip(ordered, ordered[1:]):
        if left.r_frac <= frac <= right.r_frac:
            span = right.r_frac - left.r_frac or 1.0
            a = float(getattr(left, attr))
            b = float(getattr(right, attr))
            return a + (b - a) * (frac - left.r_frac) / span
    return float(getattr(ordered[-1], attr))


def cancellation_db(
    params,
    harmonic: int = 1,
    *,
    enable: bool = False,
    line: str = "mid",
    weight: str = "r3",
    n_elem: int = 48,
) -> float | None:
    """20 log10(F_h). A straight blade returns 0 dB."""
    if not _enabled(enable):
        return None
    if line not in {"mid", "le", "te"}:
        raise ValueError("line must be mid, le, or te")
    r_hub = float(params.hub_radius)
    r_tip = float(params.tip_radius)
    blades = int(params.n_blades)
    num = 0j
    den = 0.0
    dr = (r_tip - r_hub) / n_elem
    for i in range(n_elem):
        radius = r_hub + (i + 0.5) * dr
        frac = (radius - r_hub) / (r_tip - r_hub)
        lean = math.radians(_interp(params.stations, "lean_deg", frac))
        skew = _interp(params.stations, "skew", frac)
        chord = _interp(params.stations, "chord", frac)
        if line == "le":
            skew = skew + _interp(params.stations, "le_skew", frac)
        elif line == "te":
            skew = skew - 0.0
        # Mid-chord angle: lean plus the tangential skew over the local radius.
        delta = lean + math.atan2(skew, max(radius, 1e-6))
        if line == "te":
            delta = lean + math.atan2(skew - 0.5 * chord * math.cos(lean), max(radius, 1e-6))
        w = radius ** 3 if weight == "r3" else 1.0
        num += w * cmath.exp(-1j * harmonic * blades * delta) * dr
        den += w * dr
    factor = abs(num) / den if den else 1.0
    factor = min(1.0, max(factor, 1e-12))
    return 20.0 * math.log10(factor)
