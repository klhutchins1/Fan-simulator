#!/usr/bin/env python3
"""Measure min/max-gap adjacency on current uneven-spacing outputs, and the cost of a guard."""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    "/workspace/fansim/research_leads3941_work/stubs",
    "/workspace/fansim/repo-leads3941",
]
from fansim.acoustics.tonal import peak_tone_reduction_db, tonal_peak_ratio
from fansim.geometry.blade import BladeParams, set_uneven_spacing
from fansim.structural.balance import balanced_uneven_spacing, static_unbalance
from scripts.design_uneven_spacing import search as design_search

TWO_PI = 2 * math.pi


def gaps_deg(ang) -> np.ndarray:
    ang = np.sort(np.asarray(ang, float) % TWO_PI)
    return np.degrees(np.diff(np.concatenate([ang, [ang[0] + TWO_PI]])))


def min_max_adjacent(ang) -> dict:
    g = gaps_deg(ang)
    i_min = int(np.argmin(g))
    i_max = int(np.argmax(g))
    n = len(g)
    # unique? ties: any min-index neighboring any max-index
    mins = np.flatnonzero(np.isclose(g, g[i_min]))
    maxs = np.flatnonzero(np.isclose(g, g[i_max]))
    adj = False
    if not np.isclose(g[i_min], g[i_max]):
        for a in mins:
            for b in maxs:
                if min(abs(int(a) - int(b)), n - abs(int(a) - int(b))) == 1:
                    adj = True
                    break
    return {
        "gaps_deg": [round(float(x), 2) for x in g],
        "min_deg": float(g[i_min]),
        "max_deg": float(g[i_max]),
        "i_min": i_min,
        "i_max": i_max,
        "adjacent": adj,
        "angles_deg": [round(float(x), 2) for x in np.degrees(np.sort(np.asarray(ang) % TWO_PI))],
        "unbalance": float(static_unbalance(ang).normalized),
        "tonal_peak_ratio": float(tonal_peak_ratio(ang)),
        "peak_tone_reduction_db": float(peak_tone_reduction_db(ang)),
    }


def search_with_guard(n_blades, samples, spreads, seed, min_gap_deg, avoid=True):
    rng = np.random.default_rng(seed)
    best = None
    n_ok = 0
    n_adj = 0
    for _ in range(samples):
        spread = float(rng.choice(spreads))
        ang = balanced_uneven_spacing(n_blades, spread=spread, rng=rng)
        g = gaps_deg(ang)
        if float(g.min()) < min_gap_deg:
            continue
        info = min_max_adjacent(ang)
        if info["adjacent"]:
            n_adj += 1
            if avoid:
                continue
        n_ok += 1
        ratio = info["tonal_peak_ratio"]
        if best is None or ratio < best["ratio"]:
            best = {"angles": ang, "ratio": ratio, "spread": spread, "info": info}
    return best, n_ok, n_adj


def main():
    t0 = time.perf_counter()
    spreads = np.linspace(0.15, 0.9, 16)
    out = {
        "claim1_source": "https://patents.google.com/patent/US10648486B2/en (fetched 2026-11-14)",
        "status_active_expiry": "Active, adjusted expiration 2038-02-16 (Google Patents, seen 2026-11-14)",
        "not_legal_advice": True,
        "family_continuations_checked": False,
    }

    # Reproduce the documented 7-blade design-script result (memory: min-gap 30, 400 samples).
    results = {}
    for min_gap, samples, seed, label in [
        (30.0, 400, 0, "design_script_n7_mingap30_seed0"),
        (25.0, 400, 0, "design_script_n7_mingap25_seed0"),
        (30.0, 400, 0, "design_script_n9_mingap30_seed0_n9"),
    ]:
        n = 9 if "n9" in label else 7
        best = design_search(n, samples, spreads, seed, min_gap_deg=min_gap)
        info = min_max_adjacent(best["angles"])
        info["spread"] = best["spread"]
        info["script_ratio"] = best["ratio"]
        results[label] = info

    # set_uneven_spacing / balanced_uneven_spacing hit rate
    hit = {}
    for n, spread, n_draw, label in [
        (7, 0.3, 400, "balanced_n7_spread0.3"),
        (7, 0.5, 400, "balanced_n7_spread0.5"),
        (9, 0.3, 400, "balanced_n9_spread0.3"),
        (7, 0.3, 400, "set_uneven_n7_spread0.3"),
    ]:
        adj = 0
        ok = 0
        fallback = 0
        examples = []
        rng = np.random.default_rng(1)
        for i in range(n_draw):
            if label.startswith("set_uneven"):
                p = BladeParams(n_blades=n)
                set_uneven_spacing(p, spread=spread, rng=np.random.default_rng(1000 + i), min_gap_deg=20.0)
                if p.blade_angles_deg is None:
                    fallback += 1
                    continue
                ang = np.radians(p.blade_angles_deg)
            else:
                ang = balanced_uneven_spacing(n, spread=spread, rng=rng)
            info = min_max_adjacent(ang)
            ok += 1
            if info["adjacent"]:
                adj += 1
                if len(examples) < 3:
                    examples.append(info)
        hit[label] = {
            "n_ok": ok, "n_adjacent": adj,
            "frac_adjacent": (adj / ok) if ok else None,
            "n_fallback_equal": fallback,
            "examples": examples,
        }

    # cost of the guard on the 7-blade search (same seed/samples/min_gap as the documented run)
    unguarded, n_ok_u, n_adj_u = search_with_guard(7, 400, spreads, 0, 30.0, avoid=False)
    guarded, n_ok_g, n_adj_g = search_with_guard(7, 400, spreads, 0, 30.0, avoid=True)
    # also 7-blade min_gap 25 and 9-blade
    un25, _, adj25u = search_with_guard(7, 400, spreads, 0, 25.0, avoid=False)
    g25, _, adj25g = search_with_guard(7, 400, spreads, 0, 25.0, avoid=True)
    un9, _, adj9u = search_with_guard(9, 400, spreads, 0, 30.0, avoid=False)
    g9, _, adj9g = search_with_guard(9, 400, spreads, 0, 30.0, avoid=True)

    def slim(best):
        if best is None:
            return None
        i = best["info"]
        return {
            "spread": best["spread"],
            "ratio": best["ratio"],
            "reduction_db": i["peak_tone_reduction_db"],
            "unbalance": i["unbalance"],
            "min_deg": i["min_deg"],
            "max_deg": i["max_deg"],
            "adjacent": i["adjacent"],
            "gaps_deg": i["gaps_deg"],
            "angles_deg": i["angles_deg"],
        }

    out["design_script_results"] = results
    out["hit_rates"] = hit
    out["guard_cost"] = {
        "n7_mingap30": {
            "unguarded": slim(unguarded),
            "guarded": slim(guarded),
            "n_candidates_unguarded_ok": n_ok_u,
            "n_rejected_as_adjacent": n_adj_u,
            "n_candidates_guarded": n_ok_g,
            "d_reduction_db": (
                None if not (unguarded and guarded) else
                guarded["info"]["peak_tone_reduction_db"] - unguarded["info"]["peak_tone_reduction_db"]
            ),
            "d_ratio": (
                None if not (unguarded and guarded) else
                guarded["ratio"] - unguarded["ratio"]
            ),
        },
        "n7_mingap25": {
            "unguarded": slim(un25), "guarded": slim(g25),
            "d_reduction_db": None if not (un25 and g25) else
                g25["info"]["peak_tone_reduction_db"] - un25["info"]["peak_tone_reduction_db"],
        },
        "n9_mingap30": {
            "unguarded": slim(un9), "guarded": slim(g9),
            "n_rejected_as_adjacent": adj9u,
            "d_reduction_db": None if not (un9 and g9) else
                g9["info"]["peak_tone_reduction_db"] - un9["info"]["peak_tone_reduction_db"],
        },
    }
    out["elapsed_s"] = time.perf_counter() - t0
    (HERE / "out.json").write_text(json.dumps(out, indent=2) + "\n")
    slim_print = {k: v for k, v in out.items()}
    print(json.dumps({
        "design_script_results": {k: {kk: vv for kk, vv in val.items() if kk not in ()} for k, val in results.items()},
        "hit_rates": {k: {kk: v[kk] for kk in ("n_ok", "n_adjacent", "frac_adjacent", "n_fallback_equal")} for k, v in hit.items()},
        "guard_cost": out["guard_cost"],
        "elapsed_s": out["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
