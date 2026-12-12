"""Info-only NF-A12x25 G2 stretch reference (lead #87).

Noctua's published spec, fan-law scaled from 1800 rpm to 2000 rpm.
Not a score. Cybenetics numbers are cited in the benchmark note, not stored
as a table. Default off.
"""

from __future__ import annotations

# Fan-law from the 1800 rpm published spec to 2000 rpm (issue #25).
G2_CFM_2000 = 70.17
G2_PA_2000 = 38.02
G2_SPEC_RPM = 1800.0
GEN1_CFM_2000 = 60.1
GEN1_PA_2000 = 22.9
COMPARE_RPM = 2000.0


def at_rpm(cfm_2000: float, pa_2000: float, rpm: float, *, from_rpm: float = COMPARE_RPM) -> tuple[float, float]:
    """Fan law: flow with rpm, pressure with rpm squared."""
    scale = float(rpm) / float(from_rpm)
    return float(cfm_2000) * scale, float(pa_2000) * scale * scale


def stretch_line(enabled: bool = False) -> str | None:
    """One info line. ``None`` when the stretch reference is off."""
    if not enabled:
        return None
    pct_q = 100.0 * GEN1_CFM_2000 / G2_CFM_2000
    pct_p = 100.0 * GEN1_PA_2000 / G2_PA_2000
    return (
        f"G2 stretch (info only, Noctua spec at {COMPARE_RPM:.0f} rpm): "
        f"{G2_CFM_2000:.2f} CFM / {G2_PA_2000:.2f} Pa. "
        f"Gen-1 bar {GEN1_CFM_2000:.1f} CFM / {GEN1_PA_2000:.1f} Pa "
        f"is {pct_q:.0f}% / {pct_p:.0f}% of that spec. "
        "A gen-1 donor motor may slow a G2-like impeller; pair them before "
        "reading a 'beat the G2' number."
    )
