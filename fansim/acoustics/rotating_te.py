"""Opt-in rotating trailing-edge helper. Default scores are unchanged.

Time-averaged Doppler weighting uses exponent 2. The rotation limit used here
is ω/Ω = 10. Nothing imports this module unless a caller asks.
"""

from __future__ import annotations

import math
import os

from fansim.physics.air import C0_AIR

DEFAULT_EXPONENT = 2
ROTATION_LIMIT = 10.0


def _enabled(enable: bool) -> bool:
    return bool(enable) or os.environ.get("FANSIM_ROTATING_TE_HELPER") == "1"


def doppler_ratio(mach: float, observer_polar_rad: float, azimuth_rad: float) -> float:
    """ω'/ω for an in-plane component. 1 on the axis."""
    return 1.0 / (1.0 - float(mach) * math.sin(observer_polar_rad) * math.cos(azimuth_rad))


def doppler_weight(ratio: float, exponent: int = DEFAULT_EXPONENT) -> float:
    if exponent not in {0, 1, 2, -2}:
        raise ValueError("exponent must be 0, 1, 2, or -2")
    return float(ratio) ** int(exponent)


def kc(frequency_hz: float, chord_m: float, c_sound: float = C0_AIR) -> float:
    return 2.0 * math.pi * float(frequency_hz) * float(chord_m) / float(c_sound)


def classify_band(
    frequency_hz: float,
    chord_m: float,
    omega: float,
    shaft_omega: float,
    *,
    enable: bool = False,
) -> str | None:
    if not _enabled(enable):
        return None
    if shaft_omega > 0.0 and float(omega) / float(shaft_omega) < ROTATION_LIMIT:
        return "rotation_limited"
    value = kc(frequency_hz, chord_m)
    if value > 1.0:
        return "valid"
    if value > 0.1:
        return "extended"
    return "outside"


def averaged_weight(
    mach: float,
    observer_polar_rad: float,
    *,
    exponent: int = DEFAULT_EXPONENT,
    enable: bool = False,
    n_az: int = 72,
) -> float | None:
    if not _enabled(enable):
        return None
    total = 0.0
    for i in range(n_az):
        azimuth = 2.0 * math.pi * i / n_az
        total += doppler_weight(doppler_ratio(mach, observer_polar_rad, azimuth), exponent)
    return total / n_az
