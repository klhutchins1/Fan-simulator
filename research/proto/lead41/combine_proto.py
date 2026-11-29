#!/usr/bin/env python3
"""Lead #41: series (push-pull) and parallel combined curves on the real Stock BEM P–Q."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/workspace/fansim/repo-leads3941")
STUBS = Path("/workspace/fansim/research_leads3941_work/stubs")
sys.path.insert(0, str(STUBS))
sys.path.insert(0, str(ROOT))


def _combine_series(points, n=2):
    """Add pressure at each flow."""
    return [{"cfm": p["cfm"], "pa": n * p["pa"], "eta": p["eta"]} for p in points]


def _combine_parallel(points, n=2):
    """Add flow at each pressure (per-fan curve duplicated in Q)."""
    return [{"cfm": n * p["cfm"], "pa": p["pa"], "eta": p["eta"]} for p in points]


def _free_and_shut(points):
    shut = points[0]["pa"]  # low flow first
    # better shut-off: first point may not be Q=0; keep as the low-flow Pa plus later intercept
    free, status = 0.0, "no_rise"
    if any(p["pa"] > 0.0 for p in points):
        status = "beyond_sweep"
        free = points[-1]["cfm"]
        for a, b in zip(points, points[1:]):
            if a["pa"] > 0.0 >= b["pa"]:
                t = a["pa"] / (a["pa"] - b["pa"])
                free = a["cfm"] + t * (b["cfm"] - a["cfm"])
                status = "crossed"
                break
    # shut-off linear intercept of the first two positive-to-lower points is done by fan_bem;
    # here we just keep the first point's Pa as a lower-bound label and also accept an
    # external shutoff if provided.
    return free, shut, status


def intersect_points(points, k, cfm_per, q_free):
    hits = []
    for a, b in zip(points, points[1:]):
        qa, pa = a["cfm"] / cfm_per, a["pa"]
        qb, pb = b["cfm"] / cfm_per, b["pa"]
        fa, fb = pa - k * qa * qa, pb - k * qb * qb
        if fa * fb > 0 and fa != 0.0:
            continue
        if abs(fb - fa) < 1e-18:
            continue
        t = 0.0 if fa == 0.0 else fa / (fa - fb)
        t = min(1.0, max(0.0, t))
        q = qa + t * (qb - qa)
        if 0.0 < q < (q_free / cfm_per) + 1e-9:
            hits.append((q * cfm_per, k * q * q))
    return None if not hits else {"q_op_cfm": hits[0][0], "p_op_pa": hits[0][1]}


def main() -> None:
    t0 = time.perf_counter()
    from fansim.cfd.metrics import CFM_PER_M3S
    from fansim.fan_bem import pq_curve
    from fansim.geometry.config import load_blade_params
    from fansim.optimize.presets import PRESETS
    from fansim.optimize.system_curve import k_from_pa

    stock = load_blade_params(ROOT / "config/problems/a12x25_reference.yaml")
    curve = pq_curve(stock, float(stock.rpm), n_points=22, n_elem=20)
    pts = [{"cfm": float(p.flow_cfm), "m3s": float(p.flow_m3s),
            "pa": float(p.dp_static_pa), "eta": float(p.efficiency)}
           for p in curve.points]
    series = _combine_series(pts, 2)
    parallel = _combine_parallel(pts, 2)
    s_free, s_shut, s_st = _free_and_shut(series)
    p_free, p_shut, p_st = _free_and_shut(parallel)
    # For series, shut-off is ~2×; use official shutoff * 2 for reporting
    single_shut = float(curve.shutoff_dp_pa)

    arrangements = {
        "single": {"points": pts, "free": float(curve.free_delivery_cfm), "shut": single_shut},
        "series_push_pull": {"points": series, "free": s_free, "shut": 2.0 * single_shut,
                             "caveat": "ideal addition; real push-pull is less because the second fan sees swirled air"},
        "parallel_side_by_side": {"points": parallel, "free": p_free, "shut": single_shut,
                                  "flow_note": "totals are for the pair; per-fan flow is half"},
    }

    ops = {}
    for arr_name, arr in arrangements.items():
        ops[arr_name] = {}
        for pre_name, preset in PRESETS.items():
            k = k_from_pa(preset.load_pa)
            hit = intersect_points(arr["points"], k, CFM_PER_M3S, arr["free"])
            ops[arr_name][pre_name] = hit

    def pct(new, old):
        if not new or not old or old["q_op_cfm"] == 0:
            return None
        return 100.0 * (new["q_op_cfm"] / old["q_op_cfm"] - 1.0)

    gains = {}
    for pre in PRESETS:
        gains[pre] = {
            "single": ops["single"][pre],
            "series": ops["series_push_pull"][pre],
            "series_pct": pct(ops["series_push_pull"][pre], ops["single"][pre]),
            "parallel": ops["parallel_side_by_side"][pre],
            "parallel_pct": pct(ops["parallel_side_by_side"][pre], ops["single"][pre]),
        }

    # Scout 2-point line numbers (for comparison only; not the pass criterion)
    scout = {
        "case": {"single": 48.6, "series": 53.3, "parallel": 70.9},
        "heatsink": {"single": 40.3, "series": 46.8, "parallel": 52.4},
        "radiator": {"single": 34.5, "series": 41.6, "parallel": 42.4},
    }

    out = {
        "master": "eeb0e2d",
        "stock_single": {
            "free_delivery_cfm": float(curve.free_delivery_cfm),
            "shutoff_dp_pa": single_shut,
            "free_status": curve.free_status,
            "converged": bool(curve.converged),
        },
        "combined_ends": {
            "series_free": s_free, "series_shut_ideal": 2.0 * single_shut,
            "parallel_free": p_free, "parallel_shut": single_shut,
        },
        "ops": gains,
        "scout_2point_line": scout,
        "default_presets": {n: p.load_pa for n, p in PRESETS.items()},
        "caveat": (
            "Push-pull (series) addition is ideal: the second fan sees swirled air and "
            "spacing/straightener losses, so the real gain is below this sum. A "
            "contra-rotating pair is the CROR archetype, not this helper. Parallel "
            "totals are for the pair; do not read them as one fan's CFM."
        ),
        "elapsed_s": time.perf_counter() - t0,
        "points_single": pts,
    }
    (HERE / "out.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "stock": out["stock_single"],
        "ends": out["combined_ends"],
        "ops": gains,
        "scout": scout,
        "presets": out["default_presets"],
        "elapsed_s": out["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
