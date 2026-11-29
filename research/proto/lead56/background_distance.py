"""Background-noise validity for phone dB(A) readings.

ISO 3744 is cited only — this module restates the usual background correction in our own
words and does not copy the standard:

* Let ΔL = L_on − L_off (source on minus background, same pose, A-weighted).
* If ΔL is under 6 dB, the on reading is an upper bound only; do not treat it as a
  corrected source level.
* If ΔL is between 6 and 15 dB inclusive, subtract K1 from L_on, where
  K1 = −10 log10(1 − 10^(−ΔL/10)). K1 is a positive number of decibels.
* If ΔL is greater than 15 dB, no correction is required.

Kardous & Shaw 2014 and the NIOSH Sound Level Meter brochure (page opened 2026-11-16)
report that the best smartphone apps were within ±2 dB(A) of a Type 1 meter, and that a
calibrated external mic in the 2016 follow-up was within ±1 dB(A). Those studies do not
establish accuracy at the ~22–35 dB(A) levels of a quiet PC fan plus a quiet room, so a
phone floor is an assumption, not a measured fact.

Lead 21 (ECMA-74 sound power) and lead 44 (auralization) should consume a *valid*
corrected level, or else compare A vs B only at a fixed logged distance.
"""

from __future__ import annotations

import math
from typing import Any

VALIDITY_UPPER_BOUND = "upper_bound_only"
VALIDITY_CORRECTED = "corrected"
VALIDITY_UNCORRECTED = "valid_uncorrected"
VALIDITY_MISSING = "missing_background"


def background_correction(l_on: float, l_off: float) -> dict[str, Any]:
    """Return ΔL, K1 (dB to subtract from L_on, or None), the corrected level, and a validity flag."""
    delta = float(l_on) - float(l_off)
    if delta < 6.0:
        return {
            "delta_db": delta,
            "k1_db": None,
            "l_corrected": None,
            "validity": VALIDITY_UPPER_BOUND,
        }
    if delta <= 15.0:
        # 10^(-ΔL/10) is in (0, 1); the argument of the log is positive.
        k1 = -10.0 * math.log10(1.0 - 10.0 ** (-delta / 10.0))
        return {
            "delta_db": delta,
            "k1_db": k1,
            "l_corrected": float(l_on) - k1,
            "validity": VALIDITY_CORRECTED,
        }
    return {
        "delta_db": delta,
        "k1_db": 0.0,
        "l_corrected": float(l_on),
        "validity": VALIDITY_UNCORRECTED,
    }


def combine_dba(*levels: float) -> float:
    """Energetic sum of A-weighted levels, 10 log10(Σ 10^(L/10))."""
    return 10.0 * math.log10(sum(10.0 ** (float(L) / 10.0) for L in levels))


def mic_distance_m(
    l_source_at_1m: float,
    l_background: float,
    delta_db: float = 6.0,
    spreading_db: float = 20.0,
) -> float:
    """Distance in metres at which a source rated ``l_source_at_1m`` at 1 m exceeds
    ``l_background`` by ``delta_db``, assuming the level falls ``spreading_db`` per
    decade of distance (20 dB = spherical spreading from a compact source).

    In a reverberant room the level falls more slowly, so this distance is an
    *optimistic* (farthest) estimate. Close distances may also sit in the fan's
    near field and are not a 1 m rating.
    """
    return 10.0 ** ((float(l_source_at_1m) - (float(l_background) + float(delta_db))) / float(spreading_db))
