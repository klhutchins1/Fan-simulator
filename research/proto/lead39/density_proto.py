#!/usr/bin/env python3
"""Lead #39: vendor density check + Stock BEM at altitude (scaled vs unscaled load)."""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/workspace/fansim/repo-leads3941")
STUBS = Path("/workspace/fansim/research_leads3941_work/stubs")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUBS))
sys.path.insert(0, str(ROOT))

from air_density import (  # noqa: E402
    air_density,
    density_ratio,
    kinematic_viscosity,
    standard_pressure_pa,
    to_standard_air_pa,
)


def _cfm_at_pa(curve, pa_target: float):
    if pa_target >= float(curve.shutoff_dp_pa):
        return 0.0
    pts = list(curve.points)
    for a, b in zip(pts, pts[1:]):
        pa, pb = float(a.dp_static_pa), float(b.dp_static_pa)
        if pa >= pa_target >= pb or pb >= pa_target >= pa:
            if abs(pb - pa) < 1e-12:
                return float(a.flow_cfm)
            t = (pa_target - pa) / (pb - pa)
            return float(a.flow_cfm) + t * (float(b.flow_cfm) - float(a.flow_cfm))
    return None


def intersect_polyline(curve, k: float, cfm_per_m3s: float):
    pts = list(curve.points)
    q_free = float(curve.free_delivery_cfm) / cfm_per_m3s
    hits = []
    for a, b in zip(pts, pts[1:]):
        qa, pa = float(a.flow_m3s), float(a.dp_static_pa)
        qb, pb = float(b.flow_m3s), float(b.dp_static_pa)
        fa = pa - k * qa * qa
        fb = pb - k * qb * qb
        if fa == 0.0:
            hits.append((qa, pa))
            continue
        if fa * fb > 0.0:
            continue
        if abs(fb - fa) < 1e-18:
            continue
        t = fa / (fa - fb)
        t = min(1.0, max(0.0, t))
        q = qa + t * (qb - qa)
        hits.append((q, k * q * q))
    in_range = [(q, p) for q, p in hits if 0.0 < q < q_free + 1e-9]
    if not in_range:
        return None
    q, p = in_range[0]
    return {"q_op_cfm": q * cfm_per_m3s, "p_op_pa": p}


def _curve_summary(curve):
    return {
        "free_delivery_cfm": float(curve.free_delivery_cfm),
        "shutoff_dp_pa": float(curve.shutoff_dp_pa),
        "peak_efficiency": float(curve.peak_efficiency),
        "free_status": curve.free_status,
        "converged": bool(curve.converged),
        "points": [
            {"cfm": float(p.flow_cfm), "pa": float(p.dp_static_pa), "eta": float(p.efficiency)}
            for p in curve.points
        ],
    }


def main() -> None:
    t0 = time.perf_counter()
    from fansim.cfd.metrics import CFM_PER_M3S
    from fansim.fan_bem import pq_curve
    from fansim.geometry.config import load_blade_params
    from fansim.optimize.presets import PRESETS
    from fansim.optimize.system_curve import k_from_pa
    from fansim.physics.air import MU_AIR, NU_AIR, RHO_AMCA

    import fluids
    from fluids.atmosphere import ATMOSPHERE_1976
    import psychrolib as psy
    psy.SetUnitSystem(psy.SI)

    cases = [
        {"name": "sea_20C_30rh", "t_c": 20.0, "rh": 0.30, "elevation_m": 0.0, "scout_rho": 1.201, "scout_p_kpa": 101.325},
        {"name": "elev1985_20C_30rh", "t_c": 20.0, "rh": 0.30, "elevation_m": 1985.0, "scout_rho": 0.943, "scout_p_kpa": 79.65},
        {"name": "elev2103_20C_30rh", "t_c": 20.0, "rh": 0.30, "elevation_m": 2103.0, "scout_rho": 0.930, "scout_p_kpa": 78.49},
        {"name": "elev1985_25C_30rh", "t_c": 25.0, "rh": 0.30, "elevation_m": 1985.0, "scout_rho": 0.927, "scout_p_kpa": None},
        {"name": "elev2103_25C_30rh", "t_c": 25.0, "rh": 0.30, "elevation_m": 2103.0, "scout_rho": 0.913, "scout_p_kpa": None},
    ]
    density_rows = []
    for c in cases:
        p_vendor = standard_pressure_pa(c["elevation_m"])
        p_fluids = float(ATMOSPHERE_1976(c["elevation_m"]).P)
        rho_v = air_density(c["t_c"], c["rh"], elevation_m=c["elevation_m"])
        w = psy.GetHumRatioFromRelHum(c["t_c"], c["rh"], p_fluids)
        rho_psy = float(psy.GetMoistAirDensity(c["t_c"], w, p_fluids))
        err = abs(rho_v - c["scout_rho"])
        tol = max(0.01, 0.01 * c["scout_rho"])
        density_rows.append({
            **c,
            "P_vendor_pa": p_vendor,
            "P_fluids_pa": p_fluids,
            "rho_vendor": rho_v,
            "rho_psychrolib": rho_psy,
            "ratio_vs_RHO_AMCA": rho_v / float(RHO_AMCA),
            "vs_scout": {"abs_err": err, "tol": tol, "pass": err <= tol},
            "vs_psychrolib": abs(rho_v - rho_psy),
            "vs_fluids_P": abs(p_vendor - p_fluids),
        })

    # Stock BEM: default path vs altitude air (rho + nu = MU/rho, with nu=NU_AIR at standard)
    stock = load_blade_params(ROOT / "config/problems/a12x25_reference.yaml")
    rpm = float(stock.rpm)
    curve_std = pq_curve(stock, rpm, n_points=22, n_elem=20, rho=float(RHO_AMCA))

    rho_alt = air_density(20.0, 0.30, elevation_m=1985.0)
    ratio = rho_alt / float(RHO_AMCA)
    # Plumb ν: at standard rho, keep NU_AIR exactly; at other rho, ν ∝ 1/ρ (μ at 20 °C)
    nu_alt = float(NU_AIR) * float(RHO_AMCA) / rho_alt
    # Monkey-patch operating_point to use nu_alt — done by passing after we patch fan_bem in the
    # investigation via a local wrapper that temporarily replaces NU_AIR? We must not edit the
    # clone. Use a module-level swap of fansim.fan_bem.NU_AIR for the altitude curve only.
    import fansim.fan_bem as fb
    curve_rho_only = pq_curve(stock, rpm, n_points=22, n_elem=20, rho=rho_alt)  # Re still NU_AIR
    old_nu = fb.NU_AIR
    fb.NU_AIR = nu_alt
    try:
        curve_alt = pq_curve(stock, rpm, n_points=22, n_elem=20, rho=rho_alt)
    finally:
        fb.NU_AIR = old_nu
    # confirm default unchanged after restore
    curve_std2 = pq_curve(stock, rpm, n_points=22, n_elem=20)

    def pack(curve, extra=None):
        s = {k: v for k, v in _curve_summary(curve).items() if k != "points"}
        s["points"] = _curve_summary(curve)["points"]
        if extra:
            s.update(extra)
        return s

    presets = {}
    for name, preset in PRESETS.items():
        k_std = k_from_pa(preset.load_pa)
        k_scaled = k_std * ratio
        presets[name] = {
            "load_pa_at_50cfm_sealevel": preset.load_pa,
            "k_std": k_std,
            "k_scaled": k_scaled,
            "std_air": intersect_polyline(curve_std, k_std, CFM_PER_M3S),
            "alt_unscaled_load": intersect_polyline(curve_alt, k_std, CFM_PER_M3S),
            "alt_scaled_load": intersect_polyline(curve_alt, k_scaled, CFM_PER_M3S),
            "rho_only_unscaled": intersect_polyline(curve_rho_only, k_std, CFM_PER_M3S),
            "rho_only_scaled": intersect_polyline(curve_rho_only, k_scaled, CFM_PER_M3S),
        }

    # Standard-air conversion helper check: 30.6 Pa home → std
    p_home = 30.6
    p_std = to_standard_air_pa(p_home, 20.0, 0.30, elevation_m=1985.0)

    out = {
        "master": "eeb0e2d",
        "fluids_version": fluids.__version__,
        "psychrolib_version": getattr(psy, "__version__", "2.5.0"),
        "RHO_AMCA": float(RHO_AMCA),
        "NU_AIR": float(NU_AIR),
        "MU_AIR": float(MU_AIR),
        "nu_alt": nu_alt,
        "rho_alt": rho_alt,
        "ratio": ratio,
        "density_cases": density_rows,
        "all_scout_density_pass": all(r["vs_scout"]["pass"] for r in density_rows),
        "stock_std": pack(curve_std),
        "stock_std_repeat_unchanged": (
            curve_std.free_delivery_cfm == curve_std2.free_delivery_cfm
            and curve_std.shutoff_dp_pa == curve_std2.shutoff_dp_pa
        ),
        "stock_alt_rho_and_nu": pack(curve_alt, {"rho": rho_alt, "nu": nu_alt}),
        "stock_alt_rho_only": pack(curve_rho_only, {"rho": rho_alt, "nu": float(NU_AIR)}),
        "preset_ops": presets,
        "to_standard_air_example": {
            "p_home_pa": p_home,
            "p_std_pa": p_std,
            "factor": p_std / p_home,
        },
        "elapsed_s": time.perf_counter() - t0,
    }
    # trim points from the printed summary later; keep in json
    path = HERE / "out.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "density": [
            {k: r[k] for k in ("name", "P_vendor_pa", "rho_vendor", "rho_psychrolib", "ratio_vs_RHO_AMCA", "vs_scout")}
            for r in density_rows
        ],
        "all_pass": out["all_scout_density_pass"],
        "stock_std": {k: out["stock_std"][k] for k in ("free_delivery_cfm", "shutoff_dp_pa")},
        "stock_alt": {k: out["stock_alt_rho_and_nu"][k] for k in ("free_delivery_cfm", "shutoff_dp_pa")},
        "stock_rho_only_shut": out["stock_alt_rho_only"]["shutoff_dp_pa"],
        "repeat_ok": out["stock_std_repeat_unchanged"],
        "ops": {
            n: {k: v[k] for k in ("std_air", "alt_unscaled_load", "alt_scaled_load")}
            for n, v in presets.items()
        },
        "to_std": out["to_standard_air_example"],
        "ratio": ratio,
        "elapsed_s": out["elapsed_s"],
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
