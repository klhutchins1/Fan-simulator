"""Euler head + Wiesner slip meanline prescreen (QA lead #40).

Wiesner (1967) slip *velocity*, as coded in TurboFlow (MIT) slip_model.py:

    vs = U2 * sqrt(cos β2) / Z**0.7

β2 is the blade trailing-edge angle from the *radial* direction (0 = radial
blades; TurboFlow `trailing_edge_angle`, radians). We implement the published
formula; we do not depend on TurboFlow (or CoolProp / pandas / pydantic).

Euler total-pressure rise (zero inlet swirl): ΔP0 = ρ U2 Cθ2, with
Cθ2 = max(0, U2 - Cm2 tan β2 - vs).

Losses are deliberately simple (ranking only, not a fit to compressors):
  * through-flow (mixed-flow in a frame): swirl KE is lost, plus an exit-dynamic
    term: ΔPs = ΔP0 - ½ρ Cθ2² - ½ρ Cm2²
  * volute: a fraction of the swirl KE is recovered (default 0.5):
    ΔPs = ΔP0 - (1-η_rec) ½ρ Cθ2² - ½ρ Cm2²

These loss terms are not TurboFlow's compressor-fitted sets.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from fansim.physics.air import RHO_AMCA

CFM_PER_M3S = 2118.882


def wiesner_slip_velocity(u2: float, beta2_rad: float, n_blades: int) -> float:
    """Slip velocity vs = U2 · √(cos β2) / Z^0.7. β2 from radial, |β2| < 90°."""
    c = math.cos(float(beta2_rad))
    if c <= 0.0:
        # Wiesner form is undefined / non-physical past 90° from radial.
        return float(u2)
    z = int(n_blades)
    if z < 2:
        raise ValueError("n_blades must be >= 2")
    return float(u2) * math.sqrt(c) / (z ** 0.7)


def c_theta2(u2: float, cm2: float, beta2_rad: float, n_blades: int) -> float:
    """Absolute tangential velocity at the outlet, zero inlet swirl."""
    vs = wiesner_slip_velocity(u2, beta2_rad, n_blades)
    # Backward-swept from radial: Cθ_ideal = U2 - Cm tan β2
    return max(0.0, float(u2) - float(cm2) * math.tan(float(beta2_rad)) - vs)


@dataclass(frozen=True)
class MeanlineGeometry:
    name: str
    n_blades: int
    r_out_m: float
    area_out_m2: float
    beta2_from_radial_deg: float
    rpm: float
    kind: str  # "throughflow" | "volute"
    swirl_recovery: float = 0.0  # 0 = all swirl KE lost; 1 = ideal recovery


def mixed_flow_geom(
    n_blades: int = 9,
    r_tip_mm: float = 54.5,
    r_back_mm: float = 28.0,
    stagger_tip_deg: float = 35.0,
    rpm: float = 2000.0,
    beta2_from_radial_deg: float = 0.0,
) -> MeanlineGeometry:
    """Default MixedFlowParams annulus as the through-flow exit.

    stagger is the meridional tilt (fansim convention) and is *not* Wiesner β2.
    The default recipe has no explicit backsweep, so β2 = 0 (radial in the r–θ
    plane) unless overridden. ``stagger_tip_deg`` is recorded only as metadata.
    """
    r = r_tip_mm / 1000.0
    rb = r_back_mm / 1000.0
    area = math.pi * max(r * r - rb * rb, 1e-9)
    return MeanlineGeometry(
        name=f"mixed n={n_blades} r={r_tip_mm} beta2={beta2_from_radial_deg} stag={stagger_tip_deg}",
        n_blades=n_blades, r_out_m=r, area_out_m2=area,
        beta2_from_radial_deg=beta2_from_radial_deg, rpm=rpm,
        kind="throughflow", swirl_recovery=0.0,
    )


def volute_geom(
    n_blades: int = 7,
    r_tip_mm: float = 50.0,
    blade_height_mm: float = 20.0,
    rpm: float = 3000.0,
    beta2_from_radial_deg: float = 0.0,
    swirl_recovery: float = 0.5,
) -> MeanlineGeometry:
    """Default VoluteParams: radial flat blades, cylindrical exit 2π r b."""
    r = r_tip_mm / 1000.0
    b = blade_height_mm / 1000.0
    area = 2.0 * math.pi * r * b
    return MeanlineGeometry(
        name=f"volute n={n_blades} r={r_tip_mm} beta2={beta2_from_radial_deg}",
        n_blades=n_blades, r_out_m=r, area_out_m2=area,
        beta2_from_radial_deg=beta2_from_radial_deg, rpm=rpm,
        kind="volute", swirl_recovery=swirl_recovery,
    )


def operating_point(geom: MeanlineGeometry, flow_m3s: float, rho: float = RHO_AMCA) -> dict:
    omega = float(geom.rpm) * 2.0 * math.pi / 60.0
    u2 = omega * geom.r_out_m
    cm2 = float(flow_m3s) / geom.area_out_m2 if geom.area_out_m2 > 0 else 0.0
    beta = math.radians(geom.beta2_from_radial_deg)
    cth = c_theta2(u2, cm2, beta, geom.n_blades)
    vs = wiesner_slip_velocity(u2, beta, geom.n_blades)
    dp0 = float(rho) * u2 * cth
    swirl_ke = 0.5 * float(rho) * cth * cth
    exit_dyn = 0.5 * float(rho) * cm2 * cm2
    rec = min(1.0, max(0.0, float(geom.swirl_recovery)))
    dps = dp0 - (1.0 - rec) * swirl_ke - exit_dyn
    power = float(rho) * float(flow_m3s) * u2 * (cth + vs) if flow_m3s > 0 else 0.0
    # shaft work uses the blade force (~ U (Cθ+vs) = U (U - Cm tanβ)); optional
    eta = (float(flow_m3s) * max(dps, 0.0) / power) if power > 1e-9 else 0.0
    return {
        "flow_m3s": float(flow_m3s),
        "flow_cfm": float(flow_m3s) * CFM_PER_M3S,
        "u2": u2, "cm2": cm2, "c_theta2": cth, "vs": vs,
        "sigma": (1.0 - vs / u2) if u2 else 0.0,
        "dp_total_pa": dp0, "dp_static_pa": dps, "eta": eta,
    }


def pq_curve(geom: MeanlineGeometry, n_points: int = 24, rho: float = RHO_AMCA) -> dict:
    omega = float(geom.rpm) * 2.0 * math.pi / 60.0
    u2 = omega * geom.r_out_m
    # generous flow: Cm up to ~0.8 U2
    q_max = 0.8 * u2 * geom.area_out_m2
    flows = [q_max * i / max(n_points - 1, 1) for i in range(n_points)]
    pts = [operating_point(geom, q, rho) for q in flows]
    # shut-off: Q=0 intercept already in pts[0]
    shut = pts[0]["dp_static_pa"]
    free = 0.0
    status = "no_rise"
    if any(p["dp_static_pa"] > 0.0 for p in pts):
        status = "beyond_sweep"
        free = pts[-1]["flow_cfm"]
        for a, b in zip(pts, pts[1:]):
            if a["dp_static_pa"] > 0.0 >= b["dp_static_pa"]:
                t = a["dp_static_pa"] / (a["dp_static_pa"] - b["dp_static_pa"])
                free = a["flow_cfm"] + t * (b["flow_cfm"] - a["flow_cfm"])
                status = "crossed"
                break
    return {
        "geom": geom.__dict__,
        "free_delivery_cfm": free,
        "shutoff_dp_pa": shut,
        "free_status": status,
        "u2": u2,
        "points": pts,
    }


def intersect_k(curve: dict, k: float):
    """Intersect ΔP=k Q² (Q in m³/s) with the meanline polyline."""
    pts = curve["points"]
    q_free = curve["free_delivery_cfm"] / CFM_PER_M3S
    for a, b in zip(pts, pts[1:]):
        qa, pa = a["flow_m3s"], a["dp_static_pa"]
        qb, pb = b["flow_m3s"], b["dp_static_pa"]
        fa, fb = pa - k * qa * qa, pb - k * qb * qb
        if fa * fb > 0 and fa != 0.0:
            continue
        if abs(fb - fa) < 1e-18:
            continue
        t = 0.0 if fa == 0.0 else fa / (fa - fb)
        t = min(1.0, max(0.0, t))
        q = qa + t * (qb - qa)
        if 0.0 < q < q_free + 1e-9 or curve["free_status"] != "crossed":
            if q > 0:
                return {"q_op_cfm": q * CFM_PER_M3S, "p_op_pa": k * q * q}
    return None
