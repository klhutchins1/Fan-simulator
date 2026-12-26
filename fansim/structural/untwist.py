"""Opt-in centrifugal untwist report. No gate and no BEMT change.

m = −ρ ω² (I_chord − I_thick) sinβ cosβ. PETG shear modulus uses the existing
Young's modulus, FDM_E_K 0.70, and an assumed Poisson ratio of 0.38 kept in
this module. Angles above about 5° are indicative only. The warning follows
the untwist angle, because thrust can rise when sections are stalled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from fansim.manufacturability.materials import MATERIALS
from fansim.structural.stress import FDM_E_K

POISSON = {"PETG": 0.38, "PLA": 0.36, "PLA+": 0.36, "ABS": 0.35}
INDICATIVE_DEG = 5.0
WARN_DEG = 1.0


@dataclass
class UntwistReport:
    tip_untwist_deg: float
    indicative_only: bool
    warning: str | None
    shear_modulus_pa: float


def shear_modulus_pa(material: str = "PETG") -> float:
    mat = MATERIALS[material]
    nu = POISSON.get(material, 0.38)
    young = mat.youngs_modulus_gpa * 1e9 * FDM_E_K
    return young / (2.0 * (1.0 + nu))


def _station_untwist_deg(chord_m, thick_m, stagger_deg, radius_m, span_m, rho, omega, shear) -> float:
    i_chord = chord_m ** 3 * thick_m / 12.0
    i_thick = chord_m * thick_m ** 3 / 12.0
    beta = math.radians(stagger_deg)
    torque = -rho * omega ** 2 * (i_chord - i_thick) * math.sin(beta) * math.cos(beta)
    torsion_j = chord_m * thick_m ** 3 / 3.0
    # Twist rate integrated over the remaining span, rectangle model.
    rate = torque / (shear * max(torsion_j, 1e-18))
    return math.degrees(rate * max(span_m, 0.0))


def _interp_station(stations, attr: str, frac: float) -> float:
    if frac <= stations[0].r_frac:
        return float(getattr(stations[0], attr))
    if frac >= stations[-1].r_frac:
        return float(getattr(stations[-1], attr))
    for left, right in zip(stations, stations[1:]):
        if left.r_frac <= frac <= right.r_frac:
            span = right.r_frac - left.r_frac or 1.0
            a = float(getattr(left, attr))
            b = float(getattr(right, attr))
            return a + (b - a) * (frac - left.r_frac) / span
    return float(getattr(stations[-1], attr))


def centrifugal_untwist(params, rpm: float, material: str = "PETG", rho: float | None = None) -> UntwistReport:
    density = MATERIALS[material].density_kg_m3 if rho is None else float(rho)
    omega = float(rpm) * 2.0 * math.pi / 60.0
    shear = shear_modulus_pa(material)
    stations = sorted(params.stations, key=lambda s: s.r_frac)
    r_hub = float(params.hub_radius) / 1000.0
    r_tip = float(params.tip_radius) / 1000.0
    n_elem = 24
    dr = (r_tip - r_hub) / n_elem
    # m' is torque per unit span. Section torque at r is the integral of m' from r to the tip.
    m_prime = []
    gj = []
    for i in range(n_elem):
        radius = r_hub + (i + 0.5) * dr
        frac = (radius - r_hub) / max(r_tip - r_hub, 1e-9)
        chord = _interp_station(stations, "chord", frac) / 1000.0
        thick = _interp_station(stations, "thickness", frac) * chord
        stagger = _interp_station(stations, "stagger_deg", frac)
        i_chord = chord ** 3 * thick / 12.0
        i_thick = chord * thick ** 3 / 12.0
        beta = math.radians(stagger)
        m_prime.append(
            -density * omega ** 2 * (i_chord - i_thick) * math.sin(beta) * math.cos(beta)
        )
        torsion_j = chord * thick ** 3 / 3.0
        gj.append(shear * max(torsion_j, 1e-18))
    angle = 0.0
    for i in range(n_elem):
        section_torque = sum(m_prime[i:]) * dr
        angle += math.degrees(section_torque / gj[i] * dr)
    indicative = abs(angle) > INDICATIVE_DEG
    warning = None
    if abs(angle) >= WARN_DEG:
        warning = (
            f"tip untwist {angle:.2f} deg. Warning is based on angle, not on thrust. "
            + ("Above 5 deg the linear model is indicative only." if indicative else "")
        )
    return UntwistReport(angle, indicative, warning, shear)


def with_untwist(params, rpm: float, material: str = "PETG"):
    """Return the report only. The blade and BEMT inputs are not modified."""
    return centrifugal_untwist(params, rpm, material)
