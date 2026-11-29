"""Independent SRE check against eeb0e2d fan_bem (not a copy of the scout demo).

SRE-off path calls in-tree operating_point / pq_curve.
SRE-on path uses the textbook simple-radial-equilibrium form (restated from
NASA SP-36 ch. VIII): with Vr=0 and entropy neglected,
    d(Vx^2/2)/dr = dh0/dr - (Vth/r) d(r Vth)/dr
plus continuity, and an actuator-disk rule that the velocity at the blade is
the mean of far-upstream uniform Vx and the far-downstream SRE exit profile.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path("/workspace/fansim/repo-leads3941")
STUBS = Path("/workspace/fansim/research_leads55-56_work/stubs")
sys.path.insert(0, str(STUBS))
sys.path.insert(0, str(ROOT))
import bootstrap  # noqa: E402  # cadquery/trimesh stubs

from fansim.geometry.config import load_blade_params
import fansim.fan_bem as fb
from fansim.fan_bem import (
    CFM_PER_M3S,
    K_FRICTION,
    K_TIP_LEAK,
    N_ITER_MAX,
    NU_AIR,
    RHO_AIR,
    SLIP,
    _table_polar,
    _interp_geometry,
    operating_point,
    pq_curve,
)


def _elem_swirl(U, Vx, c, beta, camb, B, r, rho, polar):
    vth = 0.0
    ok = False
    for _ in range(N_ITER_MAX):
        vth_m = 0.5 * vth
        phi = math.atan2(Vx, max(U - vth_m, 0.05))
        W = math.hypot(Vx, U - vth_m)
        cl, cd = polar(beta - phi, camb, re=W * c / NU_AIR)
        f = 0.5 * rho * W * W * c * B * (cl * math.sin(phi) + cd * math.cos(phi))
        new = f / (rho * max(Vx, 0.05) * 2 * math.pi * r) if Vx or r else 0.0
        new = max(0.0, min(new, 0.95 * U))
        if abs(new - vth) < 1e-3:
            return new, True
        vth = 0.5 * vth + 0.5 * new
    return vth, ok


def op_sre(params, rpm, Q, n=20, tip_gap_mm=0.5, rho=RHO_AIR, sre=True, n_outer=40,
           relax=0.3, starve_thresh=0.4):
    """One operating point. sre=False uses a per-element loop matching in-tree physics."""
    hub = params.hub_radius / 1e3
    tip = params.tip_radius / 1e3
    B = int(params.n_blades)
    om = rpm * 2 * math.pi / 60
    area = math.pi * (tip**2 - hub**2)
    Vm = Q / area
    chord_fn, stag_fn, camb_fn = _interp_geometry(params)
    e = np.linspace(hub, tip, n + 1)
    r = 0.5 * (e[1:] + e[:-1])
    dr = np.diff(e)
    rf = (r - hub) / (tip - hub)
    c = np.array([chord_fn(x) for x in rf]) / 1e3
    beta = np.radians([stag_fn(x) for x in rf])
    camb = np.array([camb_fn(x) for x in rf])
    U = om * r
    leak = np.where(
        rf > 0.65,
        np.maximum(0.2, 1 - K_TIP_LEAK * (tip_gap_mm / 1e3) / np.maximum(c, 1e-3)),
        1.0,
    )
    polar = _table_polar
    vx = np.full(n, Vm)
    vth = np.zeros(n)
    ok_all = True
    for _it in range(n_outer if sre else 1):
        vth = np.zeros(n)
        ok_all = True
        for i in range(n):
            vth[i], ok = _elem_swirl(U[i], max(vx[i], 0.05), c[i], beta[i], camb[i], B, r[i], rho, polar)
            ok_all = ok_all and ok
        ve = SLIP * leak * vth
        if not sre:
            break
        h0 = U * ve
        rv = r * ve
        g = np.gradient(h0, r) - (ve / r) * np.gradient(rv, r)  # d(Vx^2/2)/dr
        I = np.concatenate([[0.0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(r))])
        def mass_err(a):
            return float(np.sum(np.sqrt(np.maximum(a**2 + 2 * I, 1e-6)) * 2 * math.pi * r * dr) - Q)
        lo, hi = 0.0, 5 * Vm + 10
        mid = lo
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if mass_err(mid) < 0 else (lo, mid)
        vxe = np.sqrt(np.maximum(mid**2 + 2 * I, 1e-6))
        new = 0.5 * (Vm + vxe)
        new *= Q / np.sum(new * 2 * math.pi * r * dr)
        if np.max(np.abs(new - vx)) < 1e-3 * max(Vm, 0.1):
            vx = new
            break
        vx = (1.0 - relax) * vx + relax * new
    dm = rho * np.maximum(vx, 0) * 2 * math.pi * r * dr
    m = float(dm.sum())
    dp0 = float(np.sum(rho * U * ve * dm) / m) if m else 0.0
    swirl = float(np.sum(0.5 * rho * ve**2 * dm) / m) if m else 0.0
    dps = dp0 - swirl - K_FRICTION * 0.5 * rho * Vm**2
    pw = float(np.sum(dm * U * vth))
    eta = (Q * max(dps, 0) / pw) if pw > 1e-6 else 0.0
    ratio = vx / max(Vm, 1e-9)
    return {
        "dp_static_pa": dps,
        "dp_total_pa": dp0,
        "efficiency": eta,
        "power_w": pw,
        "vx_over_vmean": ratio,
        "hub_ratio": float(ratio[0]),
        "hub_starved": bool(ratio[0] < starve_thresh),
        "converged": ok_all,
        "r": r,
        "vx": vx,
        "vmean": Vm,
    }


def curve_sre(params, rpm, sre, n_points=22, tip_gap_mm=0.5):
    tip, hub = params.tip_radius / 1e3, params.hub_radius / 1e3
    area = math.pi * (tip**2 - hub**2)
    v_tip = (rpm * 2 * math.pi / 60) * tip
    q_max = 0.6 * v_tip * area
    flows = np.linspace(0.02 * q_max, q_max, n_points)
    pts = [op_sre(params, rpm, float(q), tip_gap_mm=tip_gap_mm, sre=sre) for q in flows]
    dps = np.array([p["dp_static_pa"] for p in pts])
    cfm = flows * CFM_PER_M3S
    # same free-delivery interpolation as pq_curve
    if not any(d > 0 for d in dps):
        free, status = 0.0, "no_rise"
    else:
        free, status = float(cfm[-1]), "beyond_sweep"
        for i in range(len(dps) - 1):
            if dps[i] > 0.0 >= dps[i + 1]:
                t = dps[i] / (dps[i] - dps[i + 1])
                free = round(float(cfm[i] + t * (cfm[i + 1] - cfm[i])), 1)
                status = "crossed"
                break
    from fansim.analyze.fan_curve import shut_off_pa as _shut_off_pa
    shut_proxy = _shut_off_pa(
        [{"cfm": float(cfm[i]), "static_pa": float(dps[i])} for i in range(len(dps))],
        q_near_zero=max(5.0, 0.15 * free),
    )
    shutoff = float(shut_proxy) if shut_proxy is not None else float(np.max(dps))
    eta = max(p["efficiency"] for p in pts)
    return {"free_cfm": free, "shutoff_pa": round(shutoff, 2), "peak_eta": eta,
            "status": status, "cfm": cfm, "dps": dps, "pts": pts}


def station_ratios(ratio, r, hub, tip, targets=(0.0, 0.5, 1.0)):
    rf = (r - hub) / (tip - hub)
    out = {}
    for t in targets:
        out[t] = float(np.interp(t, rf, ratio))
    return out


def tilt_params(params, dtip):
    st = []
    for s in params.stations:
        st.append(dataclasses.replace(
            s, stagger_deg=s.stagger_deg + dtip * float(s.r_frac) - dtip * 0.5))
    return dataclasses.replace(params, stations=st)


def summarize_recipe(name, path, rpm=2000):
    p = load_blade_params(path)
    hub, tip = p.hub_radius / 1e3, p.tip_radius / 1e3
    ref = pq_curve(p, rpm, tip_gap_mm=0.5)
    # in-tree points vs our sre=False at the same flows
    off = curve_sre(p, rpm, sre=False)
    on = curve_sre(p, rpm, sre=True)
    # pointwise match at in-tree sweep
    max_dp_err = 0.0
    for pt in ref.points:
        ours = op_sre(p, rpm, pt.flow_m3s, sre=False)
        max_dp_err = max(max_dp_err, abs(ours["dp_static_pa"] - pt.dp_static_pa))
    rows = {}
    for cfm in (15.0, 30.0):
        q = cfm / CFM_PER_M3S
        s = op_sre(p, rpm, q, sre=True)
        o = op_sre(p, rpm, q, sre=False)
        rows[cfm] = {
            "sre_on": {
                "hub_mid_tip": station_ratios(s["vx_over_vmean"], s["r"], hub, tip),
                "hub_ratio": s["hub_ratio"],
                "hub_starved": s["hub_starved"],
                "dp_static_pa": s["dp_static_pa"],
            },
            "sre_off_dp": o["dp_static_pa"],
        }
    tilts = []
    for dtip in (-6, -3, 0, 3, 6):
        q2 = tilt_params(p, dtip)
        a = curve_sre(q2, rpm, False)
        b = curve_sre(q2, rpm, True)
        tilts.append({
            "dtip": dtip,
            "flat_free": a["free_cfm"], "flat_so": a["shutoff_pa"],
            "sre_free": b["free_cfm"], "sre_so": b["shutoff_pa"],
        })
    return {
        "name": name,
        "path": path,
        "in_tree": {
            "free_cfm": ref.free_delivery_cfm,
            "shutoff_pa": ref.shutoff_dp_pa,
            "peak_eta": ref.peak_efficiency,
            "n_points": len(ref.points),
        },
        "sre_off": {"free_cfm": off["free_cfm"], "shutoff_pa": off["shutoff_pa"],
                    "peak_eta": off["peak_eta"], "max_abs_dp_err_vs_tree": max_dp_err},
        "sre_on": {"free_cfm": on["free_cfm"], "shutoff_pa": on["shutoff_pa"],
                   "peak_eta": on["peak_eta"]},
        "loaded": rows,
        "tilts": tilts,
    }


def main():
    recipes = [
        ("stock_v3_eeb0e2d", str(ROOT / "config/problems/a12x25_reference.yaml")),
        ("stock_v2_planar", str(ROOT / "config/problems/a12x25_reference_planar.yaml")),
        ("stock_v1", str(ROOT / "config/problems/a12x25_reference_v1.yaml")),
    ]
    src_yaml = Path("/workspace/fansim/src/config/problems/a12x25_reference.yaml")
    if src_yaml.exists():
        recipes.append(("stock_v2_src_scout_path", str(src_yaml)))
    out = [summarize_recipe(*r) for r in recipes]
    dest = Path("/workspace/fansim/research_leads55-56_work/proto/sre_verify.json")
    dest.write_text(json.dumps(out, indent=2, default=float))
    for row in out:
        print("=" * 72)
        print(row["name"])
        print("  in-tree pq_curve: free {free_cfm} CFM  shut-off {shutoff_pa} Pa  eta {peak_eta}".format(**row["in_tree"]))
        print("  SRE-off  proto:   free {free_cfm} CFM  shut-off {shutoff_pa} Pa  eta {peak_eta}  max|dP| vs tree {max_abs_dp_err_vs_tree:.6f} Pa".format(**row["sre_off"]))
        print("  SRE-on   proto:   free {free_cfm} CFM  shut-off {shutoff_pa} Pa  eta {peak_eta}".format(**row["sre_on"]))
        for cfm, blk in row["loaded"].items():
            r = blk["sre_on"]["hub_mid_tip"]
            print(f"  at {cfm} CFM SRE Vx/Vmean hub/mid/tip "
                  f"{r[0]:.2f}/{r[0.5]:.2f}/{r[1.0]:.2f}×  "
                  f"starved={blk['sre_on']['hub_starved']}  "
                  f"dP on {blk['sre_on']['dp_static_pa']:.2f} / off {blk['sre_off_dp']:.2f} Pa")
        for t in row["tilts"]:
            print(f"  tilt {t['dtip']:+d}°  flat {t['flat_free']:.1f} CFM / {t['flat_so']:.1f} Pa  |  "
                  f"SRE {t['sre_free']:.1f} CFM / {t['sre_so']:.1f} Pa")
    print("wrote", dest)


if __name__ == "__main__":
    main()
