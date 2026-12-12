"""Opt-in abrupt outlet-flare estimate (lead #89).

Rennels & Hudson 2012 conical-diffuser loss, restated for the 20–60° branch
with diameter ratio at least 0.5. Loss coefficient is on the upstream bore
dynamic pressure. Recovery is gross of hub mixing. Not an attached diffuser:
every canned flare is about 53°.

Default off. Assess and evaluate_candidate do not call this.
No ring, no hub tube.
"""

from __future__ import annotations

import math

from fansim.physics.air import RHO_AMCA

BORE_MM = 110.0
HUB_MM = 21.5
TIP_MM = 54.5
# Included half-angle tangent is 0.5 on every canned flare → 53.13°.
CANNED = (
    (120.0, 10.0),
    (130.0, 20.0),
    (140.0, 30.0),
)
CFM_PER_M3S = 2118.88


def included_angle_deg(d1_mm: float, d2_mm: float, length_mm: float) -> float:
    half = math.atan(0.5 * (d2_mm - d1_mm) / length_mm)
    return math.degrees(2.0 * half)


def rennels_k(d1_mm: float, d2_mm: float, length_mm: float, fd: float = 0.0) -> float:
    """Loss coefficient on the smaller diameter. Abrupt branch (20–60°, beta≥0.5)."""
    ang = math.radians(included_angle_deg(d1_mm, d2_mm, length_mm))
    ang_deg = math.degrees(ang)
    if not (20.0 < ang_deg <= 60.0):
        raise ValueError(f"canned flares are the 20–60° branch, got {ang_deg:.2f}")
    beta = d1_mm / d2_mm
    if beta < 0.5:
        raise ValueError("beta < 0.5 is a different Rennels branch")
    beta2 = beta * beta
    term = 1.366 * math.sqrt(math.sin(2.0 * math.pi * (ang_deg - 15.0) / 180.0)) - 0.170
    friction = 0.125 * float(fd) * (1.0 - beta2 * beta2) / math.sin(0.5 * ang)
    return term * (1.0 - beta2) ** 2 + friction


def _q_bore(cfm: float, rho: float) -> float:
    area = math.pi * (BORE_MM / 2000.0) ** 2
    speed = (float(cfm) / CFM_PER_M3S) / area
    return 0.5 * float(rho) * speed * speed


def recovery_pa(
    d2_mm: float,
    length_mm: float,
    cfm: float,
    *,
    rho: float = RHO_AMCA,
    fd: float = 0.0,
) -> float:
    """Static recovery, gross of hub mixing. (Cp_ideal − K) · ½ρV²."""
    beta2 = (BORE_MM / d2_mm) ** 2
    cp_ideal = 1.0 - beta2 * beta2
    k = rennels_k(BORE_MM, d2_mm, length_mm, fd=fd)
    return (cp_ideal - k) * _q_bore(cfm, rho)


def hub_mixing_pa(cfm: float, *, rho: float = RHO_AMCA) -> float:
    """Borda–Carnot of the hub shadow into the tip disk. Not subtracted above.

    ``HUB_MM`` and ``TIP_MM`` are radii. The loss stays on its own line.
    """
    hub_r = HUB_MM / 1000.0
    tip_r = TIP_MM / 1000.0
    area_hub = math.pi * hub_r * hub_r
    area_tip = math.pi * tip_r * tip_r
    k = (area_hub / area_tip) ** 2
    annulus = math.pi * (tip_r * tip_r - hub_r * hub_r)
    speed = (float(cfm) / CFM_PER_M3S) / annulus
    q = 0.5 * float(rho) * speed * speed
    return k * q


def info_line(preset: str, cfm: float = 50.0, *, enabled: bool = False) -> str | None:
    """Credit on case/legacy exhaust. Yardstick only on heatsink/radiator."""
    if not enabled:
        return None
    key = (preset or "").strip().lower()
    if key in ("heatsink", "radiator"):
        return (
            "Radiator/heatsink shroud is a thermal yardstick, not a pressure credit. "
            "Blog thermal percentages are not used as Pa."
        )
    if key not in ("case", "legacy", ""):
        return None
    bits = []
    for d2, length in CANNED:
        pa = recovery_pa(d2, length, cfm)
        bits.append(f"110→{d2:.0f}/{length:.0f} mm {pa:.2f} Pa")
    return (
        "Abrupt flare (about 53°, not an attached diffuser), gross of hub mixing: "
        + "; ".join(bits)
        + f". Hub mixing about {hub_mixing_pa(cfm):.2f} Pa, not subtracted."
    )
