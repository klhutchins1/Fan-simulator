"""Opt-in Fukano–Kodama–Senoo wake-width noise score. Default off.

1975 form, as printed: E = π ρ0 / (1200 a0³) ∫ D W⁶ dR, with D = TE + 2δ and
2δ = 10 C Re^(−0.5). Equation (19) has no blade-count factor. The relative score
used for ranking is B · ∫ D W⁶ dr, the later form that restores blade count.
Absolute watts are order-of-magnitude only. Not wired to the optimizer or cockpit.
"""

from __future__ import annotations

import math
import os

from fansim.physics.air import C0_ISA as C0_AIR
from fansim.physics.air import NU_ISA
from fansim.physics.air import RHO_ISA as RHO_AIR


def _enabled(enable: bool) -> bool:
    return bool(enable) or os.environ.get("FANSIM_FUKANO_WAKE_NOISE") == "1"


def laminar_two_delta_m(chord_m: float, reynolds: float) -> float:
    """2δ = 10 C Re^(−0.5), laminar flat-plate thickness from the 1975 paper."""
    if reynolds <= 0.0 or chord_m <= 0.0:
        return 0.0
    return 10.0 * chord_m * reynolds ** -0.5


def fukano_wake_score(
    stations: list[dict],
    *,
    n_blades: int,
    enable: bool = False,
    wake_form: str = "fks1975",
) -> dict | None:
    """Relative score. ``stations`` items need r_m, dr_m, chord_m, w_m_s, te_m, reynolds."""
    if not _enabled(enable):
        return None
    if wake_form not in {"fks1975", "dstar"}:
        raise ValueError("wake_form must be fks1975 or dstar")
    integral = 0.0
    for station in stations:
        chord = float(station["chord_m"])
        reynolds = float(station["reynolds"])
        te = float(station["te_m"])
        if wake_form == "fks1975":
            width = te + laminar_two_delta_m(chord, reynolds)
        else:
            # Scout form needs displacement thicknesses. Without them, fall back to the 1975 width.
            dstar = station.get("dstar_m")
            width = te + (float(dstar) if dstar is not None else laminar_two_delta_m(chord, reynolds))
        speed = float(station["w_m_s"])
        integral += width * speed ** 6 * float(station["dr_m"])
    score = float(n_blades) * integral
    rel_db = 10.0 * math.log10(score) if score > 0.0 else float("-inf")
    return {
        "wake_form": wake_form,
        "relative_score": score,
        "rel_db": rel_db,
        "note": "relative only; not a calibrated dB(A)",
    }


def sound_power_w_1975(stations: list[dict], *, enable: bool = False) -> float | None:
    """Equation (19) as printed: no blade-count factor. Order-of-magnitude only."""
    if not _enabled(enable):
        return None
    integral = 0.0
    for station in stations:
        width = float(station["te_m"]) + laminar_two_delta_m(
            float(station["chord_m"]), float(station["reynolds"])
        )
        integral += width * float(station["w_m_s"]) ** 6 * float(station["dr_m"])
    return math.pi * RHO_AIR / (1200.0 * C0_AIR ** 3) * integral


def stations_from_blade(params, rpm: float, te_m: float = 0.0, n_elem: int = 12) -> list[dict]:
    """Simple span samples from blade stations. Screening geometry only."""
    stations = sorted(params.stations, key=lambda s: s.r_frac)
    r_hub = float(params.hub_radius) / 1000.0
    r_tip = float(params.tip_radius) / 1000.0
    omega = float(rpm) * 2.0 * math.pi / 60.0
    out = []
    for i in range(n_elem):
        frac = (i + 0.5) / n_elem
        radius = r_hub + frac * (r_tip - r_hub)
        # Linear chord from the nearest stations.
        chord_mm = stations[0].chord
        for left, right in zip(stations, stations[1:]):
            if left.r_frac <= frac <= right.r_frac:
                span = right.r_frac - left.r_frac or 1.0
                chord_mm = left.chord + (right.chord - left.chord) * (frac - left.r_frac) / span
                break
        chord = chord_mm / 1000.0
        speed = omega * radius
        reynolds = speed * chord / NU_ISA
        out.append({
            "r_m": radius,
            "dr_m": (r_tip - r_hub) / n_elem,
            "chord_m": chord,
            "w_m_s": speed,
            "te_m": float(te_m),
            "reynolds": reynolds,
        })
    return out
