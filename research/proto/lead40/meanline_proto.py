#!/usr/bin/env python3
"""Lead #40: Euler+Wiesner prescreen vs mixed-flow v5 CFD (in-tree, no new CFD)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/workspace/fansim/repo-leads3941")
STUBS = Path("/workspace/fansim/research_leads3941_work/stubs")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUBS))
sys.path.insert(0, str(ROOT))

from wiesner_meanline import (  # noqa: E402
    CFM_PER_M3S,
    intersect_k,
    mixed_flow_geom,
    pq_curve,
    volute_geom,
    wiesner_slip_velocity,
)


def brief(curve):
    return {
        "name": curve["geom"]["name"],
        "free_delivery_cfm": curve["free_delivery_cfm"],
        "shutoff_dp_pa": curve["shutoff_dp_pa"],
        "free_status": curve["free_status"],
        "u2": curve["u2"],
        "sigma": curve["points"][0]["sigma"],
        "n_blades": curve["geom"]["n_blades"],
        "beta2": curve["geom"]["beta2_from_radial_deg"],
        "rpm": curve["geom"]["rpm"],
    }


def main() -> None:
    t0 = time.perf_counter()
    from fansim.optimize.system_curve import k_from_pa

    # Wiesner numeric check vs TurboFlow formula
    u = 10.0
    checks = []
    for beta_deg, z, expected in [
        # vs = 10 * sqrt(cos β) / z^0.7
        (0.0, 9, 10.0 * (1.0) / (9 ** 0.7)),
        (0.0, 7, 10.0 * (1.0) / (7 ** 0.7)),
        (30.0, 9, 10.0 * (0.8660254037844386 ** 0.5) / (9 ** 0.7)),
    ]:
        got = wiesner_slip_velocity(u, __import__("math").radians(beta_deg), z)
        checks.append({"beta_deg": beta_deg, "z": z, "got": got, "expected": expected, "err": abs(got - expected)})

    cfd = {"source": "docs/validation/mixed_vs_axial_v5.md", "mixed_free_cfm": 67.0,
           "mixed_case_cfm": 44.3, "mixed_case_pa": 7.0, "axial_free_cfm": 54.4,
           "axial_case_cfm": 44.3}

    k_case = k_from_pa(8.0)
    designs = {
        "mixed_default": mixed_flow_geom(),
        "mixed_few_blades": mixed_flow_geom(n_blades=3),
        "mixed_many_blades": mixed_flow_geom(n_blades=15),
        "mixed_slow": mixed_flow_geom(rpm=200.0),
        "mixed_tiny_tip": mixed_flow_geom(r_tip_mm=20.0, r_back_mm=15.0),
        "mixed_backsweep40": mixed_flow_geom(beta2_from_radial_deg=40.0),
        "volute_default": volute_geom(),
        "volute_slow": volute_geom(rpm=200.0),
        "volute_few": volute_geom(n_blades=3),
        "volute_no_recovery": volute_geom(swirl_recovery=0.0),
    }
    curves = {k: pq_curve(g) for k, g in designs.items()}
    rows = {}
    for k, c in curves.items():
        hit = intersect_k(c, k_case)
        rows[k] = {**brief(c), "case_hose": hit}

    # Compare default mixed-flow to CFD
    d = curves["mixed_default"]
    cmp = {
        "cfd": cfd,
        "meanline_free": d["free_delivery_cfm"],
        "meanline_shut": d["shutoff_dp_pa"],
        "meanline_case": rows["mixed_default"]["case_hose"],
        "free_ratio_vs_cfd": (d["free_delivery_cfm"] / cfd["mixed_free_cfm"]) if d["free_delivery_cfm"] else None,
        "case_ratio_vs_cfd": (
            rows["mixed_default"]["case_hose"]["q_op_cfm"] / cfd["mixed_case_cfm"]
            if rows["mixed_default"]["case_hose"] else None
        ),
    }

    # Hopeless reject: slow / tiny should be far below default; default should stay positive
    def score(name):
        r = rows[name]
        return r["free_delivery_cfm"], r["shutoff_dp_pa"], (r["case_hose"] or {}).get("q_op_cfm")

    # Also run axial-adapter BEM on default mixed-flow if imports work
    adapter = None
    try:
        from fansim.centrifugal.bem import mixed_bem_screen_cfm, mixed_to_blade_params
        from fansim.centrifugal.geometry import MixedFlowParams
        from fansim.fan_bem import pq_curve as axial_pq
        p = MixedFlowParams()  # may import cadquery (stubbed)
        bp = mixed_to_blade_params(p)
        # MixedFlowParams has no rpm; use 2000 as the v5 campaign
        ac = axial_pq(bp, 2000.0, n_points=22, n_elem=20)
        adapter = {
            "free_delivery_cfm": float(ac.free_delivery_cfm),
            "shutoff_dp_pa": float(ac.shutoff_dp_pa),
            "note": "axial stand-in (fansim.centrifugal.bem); not a calibrated mixed-flow CFM",
        }
    except Exception as e:  # noqa: BLE001
        adapter = {"error": f"{type(e).__name__}: {e}"}

    out = {
        "master": "eeb0e2d",
        "wiesner_checks": checks,
        "wiesner_ok": all(c["err"] < 1e-12 for c in checks),
        "designs": rows,
        "vs_cfd": cmp,
        "axial_adapter": adapter,
        "elapsed_s": time.perf_counter() - t0,
    }
    (HERE / "out.json").write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps({
        "wiesner_ok": out["wiesner_ok"],
        "vs_cfd": cmp,
        "designs": {k: {kk: vv for kk, vv in r.items() if kk != "name"} for k, r in rows.items()},
        "axial_adapter": adapter,
        "elapsed_s": out["elapsed_s"],
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
