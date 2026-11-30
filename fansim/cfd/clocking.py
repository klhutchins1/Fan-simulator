"""Frozen-rotor (MRF) clocking bookkeeping for a 4-strut frame (lead #68).

The four exhaust struts sit at 0/90/180/270 deg, 0.5 mm axially downstream of
the MRF zone (``STRUT_AFTER_MRF_MM`` in frame.py / stator.py). A single frozen
rotor position can bias the answer when the blades line up with the struts.
This module does not run CFD; it names the vulnerable blade counts and the
repeat angle a finalist multi-position study should cover.
"""

from __future__ import annotations

from math import gcd

# Four-bar frame in fansim.cfd.frame.
FRAME_STRUTS = 4
# Blade counts in the optimizer OPEN / GUIDED range (5–11) where the lowest
# in-phase blade-wake harmonic at the struts is m = 1 (worst) or m = 2 (between).
# Odd counts in that range (5, 7, 9, 11) have m = 4 and largely cancel.
CLOCKING_WARN_BLADES = frozenset({6, 8, 10})


def lcm(a: int, b: int) -> int:
    return a * b // gcd(a, b)


def strut_clocking(n_blades: int, n_struts: int = FRAME_STRUTS) -> dict:
    """Return repeat angle P [deg] and in-phase harmonic m = S / gcd(B, S)."""
    b = int(n_blades)
    s = int(n_struts)
    if b <= 0 or s <= 0:
        raise ValueError("n_blades and n_struts must be positive")
    g = gcd(b, s)
    m = s // g
    p_deg = 360.0 / lcm(b, s)
    if m == 1:
        band = "worst"
    elif m == 2:
        band = "between"
    else:
        band = "immune"
    return {"n_blades": b, "n_struts": s, "gcd": g, "m": m, "P_deg": p_deg, "band": band}


def clocking_warning(n_blades: int, n_struts: int = FRAME_STRUTS) -> str | None:
    """One-line Assess warning, or None when the count is clocking-immune at the struts."""
    info = strut_clocking(n_blades, n_struts)
    if int(n_blades) not in CLOCKING_WARN_BLADES and info["band"] == "immune":
        return None
    if info["band"] == "immune":
        return None
    label = "worst case" if info["band"] == "worst" else "moderately sensitive"
    return (
        f"Clocking: {int(n_blades)} blades with {int(n_struts)} struts is {label} "
        f"(m={info['m']}, repeat P={info['P_deg']:.1f}°). A single frozen-rotor "
        f"position can bias CFM; for a finalist, average 0, P/3 and 2P/3 "
        f"(see docs/validation/mrf_clocking_finalist_spec.md)."
    )


def finalist_positions_deg(n_blades: int, n_struts: int = FRAME_STRUTS) -> list[float]:
    """Three equally spaced clock angles covering one repeat, starting at 0."""
    p = strut_clocking(n_blades, n_struts)["P_deg"]
    return [0.0, p / 3.0, 2.0 * p / 3.0]
