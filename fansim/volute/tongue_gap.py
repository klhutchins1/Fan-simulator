"""Tongue-gap badge for a radial volute (lead #79).

Gap is the radial distance from the impeller tip to the cutwater tip:
``volute_clearance_mm + tongue_tip_clearance_mm``. t/D2 divides that gap by
the impeller diameter. This is a geometry flag, not a dB score. Bands are a
trend from larger blowers and are labelled uncalibrated for a 100 mm plate.
"""

from __future__ import annotations

from typing import Any

# Uncalibrated bands for a 100 mm printed radial plate (lead #79).
RED_BELOW = 0.02
AMBER_BELOW = 0.035
GREEN_THROUGH = 0.10
OPTIONAL_FLOOR = 0.03


def gap_mm(params: Any) -> float:
    return float(params.volute_clearance_mm) + float(params.tongue_tip_clearance_mm)


def t_over_d2(params: Any) -> float:
    diameter = 2.0 * float(params.r_tip_mm)
    if diameter <= 0.0:
        return float("nan")
    return gap_mm(params) / diameter


def fillet_over_d2(params: Any) -> float:
    diameter = 2.0 * float(params.r_tip_mm)
    if diameter <= 0.0:
        return float("nan")
    return float(params.tongue_fillet_mm) / diameter


def verdict(t: float) -> str:
    if t < RED_BELOW:
        return "red"
    if t < AMBER_BELOW:
        return "amber"
    if t <= GREEN_THROUGH:
        return "green"
    return "wide"


def tongue_gap_stamps(params: Any) -> dict[str, float | str | bool]:
    t = t_over_d2(params)
    return {
        "tongue_gap_mm": gap_mm(params),
        "t_over_d2": t,
        "tongue_fillet_over_d2": fillet_over_d2(params),
        "tongue_gap_verdict": verdict(t),
        "tongue_gap_calibrated": False,
    }


def floor_rejects(t: float, min_t_over_d2: float | None) -> bool:
    """True only when an optional floor is set and the gap is tighter than it.

    A wide gap is never rejected. ``None`` (the default) rejects nothing.
    """
    if min_t_over_d2 is None:
        return False
    return float(t) < float(min_t_over_d2)


def badge_line(params: Any) -> str:
    s = tongue_gap_stamps(params)
    return (
        f"Tongue gap t/D2 = {float(s['t_over_d2']):.3f} ({s['tongue_gap_verdict']}, "
        "uncalibrated). Wide gaps are flagged, not rejected."
    )
