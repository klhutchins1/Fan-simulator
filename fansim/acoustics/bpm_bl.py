"""Trailing-edge displacement thickness for a BPM (NASA RP-1218) trailing-edge noise term.

Research lead #92 -- input stage only. fansim has no BPM spectrum yet (lead #3); this module supplies
the one number BPM's turbulent-boundary-layer trailing-edge (TBL-TE) term needs from the blade: delta*/c
on the suction and pressure sides at the trailing edge, from either

- ``"bpm_naca0012"`` (DEFAULT): BPM's own curve fits for a symmetric NACA 0012 (RP-1218 Eqs. 2-3 and the
  angle-of-attack scalings; US-government work, cite only, the constants are facts), or
- ``"neuralfoil"`` (opt-in): the real NACA-4 section's boundary layer from NeuralFoil (MIT, optional
  ``neuralfoil`` extra). Falls back to the BPM fits, with a reason, when NeuralFoil is missing, fails or
  is below ``min_confidence``.

Opt in with ``source="neuralfoil"`` or env ``FANSIM_BPM_DELTA_STAR=neuralfoil``. Nothing else in fansim calls
this module, so default scores cannot change.

HONEST SCOPE: relative screening input. BPM's fits were measured at Re_c >= ~0.4e6; fan blades run at
Re_c 7k-27k. BPM's own shear-layer correction (alpha*) is not applied. Attached-flow TBL-TE only: no
separation (SPL_alpha), laminar vortex shedding (LBL-VS), blunt-TE or tip-vortex terms.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

import numpy as np

SOURCES = ("bpm_naca0012", "neuralfoil")
ENV_SOURCE = "FANSIM_BPM_DELTA_STAR"
DEFAULT_MIN_CONFIDENCE = 0.5
ALPHA_STAR_MAX_DEG = 25.0   # BPM angle-scaling range (RP-1218 fits stop at 25 deg)


def delta_star_source(source: str | None = None) -> str:
    """Resolve the delta* source: explicit argument, else env ``FANSIM_BPM_DELTA_STAR``, else the BPM fits."""
    key = (source if source is not None else os.environ.get(ENV_SOURCE, "") or "bpm_naca0012")
    key = str(key).strip().lower() or "bpm_naca0012"
    if key not in SOURCES:
        raise ValueError(f"delta* source must be one of {SOURCES}, got {key!r}")
    return key


def bpm_delta_star_zero_alpha(re_c: float, tripped: bool = False) -> float:
    """BPM delta*_0 / c at zero angle of attack, NACA 0012 (RP-1218 Eqs. 2-3; untripped / tripped)."""
    re_c = max(float(re_c), 1.0)
    lr = math.log10(re_c)
    if tripped:
        if re_c <= 3.0e5:
            return 0.0601 * re_c ** -0.114
        return 10.0 ** (3.411 - 1.5397 * lr + 0.1059 * lr * lr)
    return 10.0 ** (3.0187 - 1.5397 * lr + 0.1059 * lr * lr)


def bpm_delta_star(re_c: float, alpha_deg: float, tripped: bool = False) -> tuple[float, float]:
    """BPM ``(delta*_pressure/c, delta*_suction/c)`` for a NACA 0012 at ``alpha_deg`` (0..25 deg, |alpha| used).

    Suction side beyond 12.5 deg uses BPM's last branch (valid to 25 deg); alpha is clamped there.
    """
    a = min(abs(float(alpha_deg)), ALPHA_STAR_MAX_DEG)
    d0 = bpm_delta_star_zero_alpha(re_c, tripped)
    dp = d0 * 10.0 ** (-0.0432 * a + 0.00113 * a * a)
    if tripped:
        if a <= 5.0:
            ds = d0 * 10.0 ** (0.0679 * a)
        elif a <= 12.5:
            ds = d0 * 0.381 * 10.0 ** (0.1516 * a)
        else:
            ds = d0 * 14.296 * 10.0 ** (0.0258 * a)
    else:
        if a <= 7.5:
            ds = d0 * 10.0 ** (0.0679 * a)
        elif a <= 12.5:
            ds = d0 * 0.0162 * 10.0 ** (0.3066 * a)
        else:
            ds = d0 * 52.42 * 10.0 ** (0.0258 * a)
    return float(dp), float(ds)


@dataclass
class TEDeltaStar:
    """delta*/c at the trailing edge, suction / pressure side, and where it came from."""
    dstar_suction: float
    dstar_pressure: float
    source: str                     # source actually used
    requested: str                  # source asked for
    fallback_reason: str | None = None
    xtr_suction: float | None = None
    confidence: float | None = None

    @property
    def total(self) -> float:
        return self.dstar_suction + self.dstar_pressure


def te_delta_star(alpha_deg: float, camber: float, re_c: float, thickness: float = 0.12, *,
                  source: str | None = None, tripped: bool = False,
                  min_confidence: float = DEFAULT_MIN_CONFIDENCE,
                  extrapolate_to_te: bool = False) -> TEDeltaStar:
    """Trailing-edge delta*/c (suction, pressure) for one blade section, default = BPM NACA 0012 fits."""
    req = delta_star_source(source)
    dp, ds = bpm_delta_star(re_c, alpha_deg, tripped)
    if req == "bpm_naca0012":
        return TEDeltaStar(ds, dp, "bpm_naca0012", req)
    reason = None
    from fansim.propeller.neuralfoil_polars import neuralfoil_available, section_te_boundary_layer
    if not neuralfoil_available():
        reason = "neuralfoil_not_installed"
    else:
        bl = section_te_boundary_layer(alpha_deg, camber, re_c, thickness,
                                       extrapolate_to_te=extrapolate_to_te)
        if bl is None:
            reason = "neuralfoil_failed"
        elif bl["confidence"] < min_confidence:
            reason = f"low_confidence_{bl['confidence']:.2f}"
        else:
            # convex ("upper") side is the suction side at positive incidence; swap for negative alpha
            up, lo = bl["dstar_upper"], bl["dstar_lower"]
            if alpha_deg < 0.0:
                up, lo = lo, up
            return TEDeltaStar(up, lo, "neuralfoil", req, None,
                               bl["xtr_upper"] if alpha_deg >= 0.0 else bl["xtr_lower"],
                               bl["confidence"])
    return TEDeltaStar(ds, dp, "bpm_naca0012", req, reason)


def delta_star_shift_db(new: TEDeltaStar, old: TEDeltaStar) -> dict:
    """10*log10 ratios (BPM amplitude prefactor delta*): per side and attached-flow total."""
    return {
        "suction_db": 10.0 * math.log10(new.dstar_suction / old.dstar_suction),
        "pressure_db": 10.0 * math.log10(new.dstar_pressure / old.dstar_pressure),
        "total_db": 10.0 * math.log10(new.total / old.total),
    }


# --- per-station fan operating state (same swirl iteration as fan_bem.operating_point) -------------
def fan_station_states(params, rpm: float, flow_m3s: float, n_elem: int = 20, *,
                       pressure_model: str = "euler") -> list[dict]:
    """Per-element ``r, dr, chord, W, alpha_deg, re, camber, thickness`` at one operating point.

    Mirrors ``fan_bem.operating_point`` (same iteration, same polar) without changing it, so the
    BEM numbers are untouched. ``thickness`` is the real interpolated station thickness.
    """
    from fansim.fan_bem import (N_ITER_MAX, NU_AIR, PRESSURE_MODELS, RHO_AIR, _cl_cd_post_stall,
                                _interp_geometry, _table_polar)
    if pressure_model not in PRESSURE_MODELS:
        raise ValueError(f"pressure_model must be one of {PRESSURE_MODELS}, got {pressure_model!r}")
    polar = _cl_cd_post_stall if pressure_model == "axial_force" else _table_polar
    hub_r = params.hub_radius / 1000.0
    tip_r = params.tip_radius / 1000.0
    omega = rpm * 2.0 * math.pi / 60.0
    area = math.pi * (tip_r * tip_r - hub_r * hub_r)
    vx = flow_m3s / area if area > 0 else 0.0
    chord_fn, stag_fn, camb_fn = _interp_geometry(params)
    st = sorted(params.stations, key=lambda s: s.r_frac)
    rs = np.array([s.r_frac for s in st])
    ts = np.array([s.thickness for s in st])
    edges = np.linspace(hub_r, tip_r, n_elem + 1)
    B = int(params.n_blades)
    out = []
    for i in range(n_elem):
        r = 0.5 * (edges[i] + edges[i + 1])
        dr = edges[i + 1] - edges[i]
        rf = (r - hub_r) / (tip_r - hub_r) if tip_r > hub_r else 0.0
        U = omega * r
        c = chord_fn(rf) / 1000.0
        beta = math.radians(stag_fn(rf))
        camb = camb_fn(rf)
        vth = 0.0
        for _ in range(N_ITER_MAX):
            vth_m = 0.5 * vth
            phi = math.atan2(vx, max(U - vth_m, 0.05))
            w = math.hypot(vx, U - vth_m)
            re = w * c / NU_AIR
            alpha = beta - phi
            cl, cd = polar(alpha, camb, re)
            f_theta = 0.5 * RHO_AIR * w * w * c * B * (cl * math.sin(phi) + cd * math.cos(phi))
            denom = RHO_AIR * max(vx, 0.05) * 2.0 * math.pi * r
            vth_new = f_theta / denom if denom > 0 else vth
            vth_new = max(0.0, min(vth_new, 0.95 * U))
            if abs(vth_new - vth) < 1e-3:
                vth = vth_new
                break
            vth = 0.5 * vth + 0.5 * vth_new
        out.append({"r": r, "dr": dr, "chord": c, "W": w, "alpha_deg": math.degrees(alpha),
                    "re": re, "camber": camb, "thickness": float(np.interp(rf, rs, ts)),
                    "vth": vth, "n_blades": B})
    return out


def te_relative_level_db(states: list[dict], source: str | None = None, *,
                         tripped: bool = False, **kw) -> tuple[float, list[TEDeltaStar]]:
    """Relative attached-flow TBL-TE level [dB, arbitrary reference] of a blade row.

    ``10*log10( B * sum_i W_i^5 * dr_i * (delta*_s + delta*_p)_i )`` with delta* = (delta*/c) * c: BPM's
    ``delta* M^5 L`` prefactor, directivity / distance dropped. Ranking only; unweighted level.
    """
    tes = [te_delta_star(s["alpha_deg"], s["camber"], s["re"], s["thickness"], source=source,
                         tripped=tripped, **kw) for s in states]
    tot = sum(s["W"] ** 5 * s["dr"] * s["chord"] * t.total for s, t in zip(states, tes))
    b = states[0]["n_blades"] if states else 1
    return (10.0 * math.log10(max(b * tot, 1e-300)), tes)
