"""Advisory intake-gap warning. No CFM, pressure, or noise number changes.

Thresholds, inclusive, from Nakamori et al. 2026 restated in gap/diameter:
0.04 reverse, 0.15 unstable, 0.40 caution. For a 120 mm fan those are 4.8, 18
and 48 mm. The printable inlet grid stays deferred.
"""

from __future__ import annotations

REVERSE_D = 0.04
UNSTABLE_D = 0.15
CAUTION_D = 0.40


def intake_gap_warning(gap_mm: float, diameter_mm: float = 120.0) -> str | None:
    """Return a warning, or None when the gap is wider than the caution band."""
    diameter = float(diameter_mm)
    gap = float(gap_mm)
    if diameter <= 0.0:
        raise ValueError("diameter_mm must be positive")
    ratio = gap / diameter
    if ratio <= REVERSE_D:
        level = "flow can reverse"
    elif ratio <= UNSTABLE_D:
        level = "fan curve can be unstable"
    elif ratio <= CAUTION_D:
        level = "caution: earlier rig work saw a performance drop"
    else:
        return None
    return (
        f"intake gap {gap:g} mm is {ratio:.2f} D ({level}). "
        f"Keep at least {UNSTABLE_D * diameter:g} mm clear of a wall or panel. "
        "Advisory only; predicted airflow is unchanged."
    )


def preset_intake_gap_warning(gap_mm: float | None, diameter_mm: float = 120.0) -> str | None:
    if gap_mm is None:
        return None
    return intake_gap_warning(gap_mm, diameter_mm)
