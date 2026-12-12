"""Hand-entered home stall sweep (lead #85).

Box, sliding card, phone dB(A) and yarn tufts. Typed numbers only.
No SDP, no audio analysis, no stall control. BEM defaults are not changed.
A scout opening is not treated as the Stock onset.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OnsetRange:
    """Card-opening fraction where tufts first reverse, as a low–high pair."""

    low: float
    high: float

    def overlaps(self, other: "OnsetRange") -> bool:
        return self.low <= other.high and other.low <= self.high


def compare_onsets(genuine: OnsetRange, printed: OnsetRange) -> str:
    """Which impeller gave up first. Overlap means take more sweeps."""
    if genuine.overlaps(printed):
        return "inconclusive, take more sweeps"
    # A smaller opening is further toward shut-off, so a higher onset opening
    # means it stalled earlier (gave up while the hole was still larger).
    if printed.low > genuine.high:
        return "printed stalled first"
    if genuine.low > printed.high:
        return "genuine stalled first"
    return "inconclusive, take more sweeps"


def noise_jump_trusted(running_dba: float, background_dba: float, rise_dba: float) -> str:
    """A 3 dB rise counts only when the fan is at least 6 dB above fan-off."""
    if running_dba < background_dba + 6.0:
        return "trust the tufts"
    if rise_dba >= 3.0:
        return "jump"
    return "no jump"
