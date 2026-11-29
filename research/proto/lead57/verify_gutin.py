"""Independent Gutin loading-tone check (NACA TM 1195 restated). Not app code."""
from __future__ import annotations

import dataclasses
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.special import jv

C0 = 343.0
PREF = 20e-6


def gutin_spl(B, rpm, R, T, Q, r=1.0, theta_deg=90.0, m=1, c0=C0, re_frac=0.8):
    """Far-field RMS SPL of harmonic m. Restated Gutin / TM 1195 compact-source form."""
    Om = rpm * 2.0 * math.pi / 60.0
    Re = re_frac * R
    th = math.radians(theta_deg)
    arg = m * B * Om * Re * math.sin(th) / c0
    amp = (m * B * Om) / (2.0 * math.sqrt(2.0) * math.pi * c0 * r)
    amp *= abs(-T * math.cos(th) + Q * c0 / (Om * Re * Re))
    amp *= float(jv(m * B, arg))
    spl = 20.0 * math.log10(max(abs(amp), 1e-30) / PREF)
    bpf = m * B * rpm / 60.0
    return spl, bpf, arg, float(jv(m * B, arg))


def main():
    cases = {
        "120mm fan, 9 blades, 2000 rpm (example T=0.03 N, Q=0.004 N*m)": (9, 2000, 0.06, 0.03, 0.004),
        "same fan, 7 blades": (7, 2000, 0.06, 0.03, 0.004),
        "9x6in prop, 2 blades, 6000 rpm (example T=5 N, Q=0.09 N*m)": (2, 6000, 0.1143, 5.0, 0.09),
        "same prop, 3 blades": (3, 6000, 0.1143, 5.0, 0.09),
    }
    demo = {}
    for k, (B, rpm, R, T, Q) in cases.items():
        row = []
        for th in (60, 90, 120):
            spl, bpf, arg, J = gutin_spl(B, rpm, R, T, Q, 1.0, th)
            row.append({"theta_deg": th, "spl_db": round(spl, 2), "bpf_hz": bpf, "bessel_arg": arg, "Jv": J})
        demo[k] = row
        vals = ", ".join(f"{x['spl_db']:.1f}" for x in row)
        print(f"{k}: BPF {row[0]['bpf_hz']:.0f} Hz; SPL@1m 60/90/120: {vals} dB")

    # in-tree fan T, Q from BEM
    sys.path.insert(0, "/workspace/fansim/research_leads57-58_work/stubs")
    sys.path.insert(0, "/workspace/fansim/repo-leads3941")
    import bootstrap  # noqa: E402
    from fansim.geometry.config import load_blade_params
    from fansim.fan_bem import CFM_PER_M3S, operating_point, pq_curve
    from fansim.physics.air import C0_AIR

    p = load_blade_params("/workspace/fansim/repo-leads3941/config/problems/a12x25_reference.yaml")
    rpm = 2000.0
    omega = rpm * 2 * math.pi / 60
    tip = p.tip_radius / 1e3
    hub = p.hub_radius / 1e3
    area = math.pi * (tip**2 - hub**2)
    curve = pq_curve(p, rpm, tip_gap_mm=0.5)
    fan_rows = []
    for label, q in [("30cfm", 30.0 / CFM_PER_M3S), ("free_approx", curve.free_delivery_cfm / CFM_PER_M3S)]:
        pt = operating_point(p, rpm, q, tip_gap_mm=0.5)
        T = pt.dp_static_pa * area  # static-pressure thrust (ducted)
        Qtor = pt.power_w / omega if omega else 0.0
        rec = {"label": label, "cfm": pt.flow_cfm, "dp_pa": pt.dp_static_pa, "power_w": pt.power_w,
               "T_n": T, "Q_nm": Qtor, "tip_r_m": tip, "area_m2": area, "n_blades": int(p.n_blades)}
        for th in (60, 90, 120):
            spl, bpf, arg, J = gutin_spl(int(p.n_blades), rpm, tip, T, Qtor, 1.0, th)
            rec[f"spl_{th}"] = round(spl, 2)
            rec[f"arg_{th}"] = arg
        # 7-blade same T,Q for comparison
        spl7, _, _, _ = gutin_spl(7, rpm, tip, T, Qtor, 1.0, 90)
        rec["spl_90_7blades"] = round(spl7, 2)
        fan_rows.append(rec)
        print(f"in-tree {label}: T={T:.4f} N  Q={Qtor:.5f} N·m  Gutin 9b 90° {rec['spl_90']:.1f} dB  "
              f"7b {spl7:.1f} dB  (R={tip:.4f} m, dp={pt.dp_static_pa} Pa, {pt.flow_cfm} CFM)")

    # also scout T,Q but in-tree R=54.5 mm
    spl_s, _, _, _ = gutin_spl(9, 2000, tip, 0.03, 0.004, 1.0, 90)
    print(f"scout T,Q but Stock tip 54.5 mm: 9b 90° {spl_s:.1f} dB")

    # prop ranking vs hand-tuned score
    from fansim.prop_spec import get_prop_spec
    from fansim.propeller import prop_blade_params
    from fansim.propeller.bemt import analyze
    from fansim.propeller.noise import estimate_prop_noise

    spec0 = get_prop_spec("fpv_5inch")
    rank_rows = []
    for blades in (2, 3, 4):
        for rpm in (12000, 20000, 30000):
            spec = dataclasses.replace(spec0, n_blades=blades)
            params = prop_blade_params(spec)
            perf = analyze(params, rpm=rpm)
            rel = estimate_prop_noise(params, rpm, perf)
            R = params.tip_radius / 1000.0
            g90, bpf, arg, J = gutin_spl(blades, rpm, R, perf.thrust_n, perf.torque_nm, 1.0, 90)
            rank_rows.append({
                "n_blades": blades, "rpm": rpm,
                "thrust_n": perf.thrust_n, "torque_nm": perf.torque_nm,
                "rel_dba": rel["rel_dba"], "tip_mach": rel["tip_mach"],
                "gutin_90_db": round(g90, 2), "bpf_hz": bpf, "bessel_arg": arg,
            })
            print(f"prop {blades}b {rpm} rpm  T={perf.thrust_n:.3f} N  rel={rel['rel_dba']:.1f}  "
                  f"Gutin90={g90:.1f}  M={rel['tip_mach']:.3f}")

    # rank order by rel_dba (louder first) vs Gutin
    by_rel = sorted(rank_rows, key=lambda x: -x["rel_dba"])
    by_gutin = sorted(rank_rows, key=lambda x: -x["gutin_90_db"])
    print("rank by rel_dba (loudest first):", [(r["n_blades"], r["rpm"], r["rel_dba"]) for r in by_rel])
    print("rank by Gutin 90 (loudest first):", [(r["n_blades"], r["rpm"], r["gutin_90_db"]) for r in by_gutin])

    # same-thrust-ish: 2-blade @ 20000 vs 3/4-blade rpm interpolated to same thrust
    target = [r for r in rank_rows if r["n_blades"] == 2 and r["rpm"] == 20000][0]["thrust_n"]
    matched = []
    for blades in (2, 3, 4):
        # coarse rpm scan
        best = None
        for rpm in range(8000, 36000, 1000):
            spec = dataclasses.replace(spec0, n_blades=blades)
            params = prop_blade_params(spec)
            perf = analyze(params, rpm=rpm)
            err = abs(perf.thrust_n - target)
            if best is None or err < best[0]:
                rel = estimate_prop_noise(params, rpm, perf)
                R = params.tip_radius / 1000.0
                g90, _, _, _ = gutin_spl(blades, rpm, R, perf.thrust_n, perf.torque_nm, 1.0, 90)
                best = (err, rpm, perf.thrust_n, rel["rel_dba"], g90, rel["tip_mach"])
        matched.append({"n_blades": blades, "rpm": best[1], "thrust_n": best[2],
                        "rel_dba": best[3], "gutin_90_db": round(best[4], 2),
                        "tip_mach": best[5], "thrust_err": best[0]})
        print(f"match T~{target:.3f}: {blades}b @ {best[1]} rpm T={best[2]:.3f} rel={best[3]:.1f} Gutin={best[4]:.1f}")

    out = {
        "demo_vs_scout": demo,
        "fan_in_tree": fan_rows,
        "prop_grid": rank_rows,
        "prop_rank_rel": [(r["n_blades"], r["rpm"]) for r in by_rel],
        "prop_rank_gutin": [(r["n_blades"], r["rpm"]) for r in by_gutin],
        "rank_identical": [(r["n_blades"], r["rpm"]) for r in by_rel] == [(r["n_blades"], r["rpm"]) for r in by_gutin],
        "same_thrust_match": matched,
        "target_thrust_n": target,
        "c0": C0_AIR,
    }
    dest = Path("/workspace/fansim/research_leads57-58_work/proto/gutin_verify.json")
    dest.write_text(json.dumps(out, indent=2, default=float))
    print("wrote", dest, "rank_identical", out["rank_identical"])


if __name__ == "__main__":
    main()
