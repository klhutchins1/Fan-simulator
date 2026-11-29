"""Lead #35: Sobol first/total indices on Stock BEM + print-tolerance CFM spread."""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import numpy as np
from scipy import stats

import sys
sys.path.insert(0, "/workspace/fansim/repo-leads3436")

from fansim.fan_bem import pq_curve
from fansim.optimize.search_space import blade_from_flat, stock_blade_flat

OUT = Path("/workspace/fansim/research/proto/lead35")
OUT.mkdir(parents=True, exist_ok=True)

# Main-knob ranges (GUIDED-ish, around cockpit Stock). Independent uniforms.
KNOBS = [
    # name, lo, hi, how applied
    ("stagger_mid_deg", 26.0, 44.0),
    ("stagger_tip_deg", 18.0, 38.0),
    ("chord_mid_mm", 20.0, 36.0),
    ("chord_tip_mm", 26.0, 40.0),
    ("max_camber", 0.02, 0.06),
    ("lean_tip_deg", 0.0, 45.0),
    ("tip_gap_mm", 0.2, 1.2),
]


def _stock():
    return blade_from_flat(stock_blade_flat("a12x25"))


def _apply(base, xrow: np.ndarray):
    p = copy.deepcopy(base)
    mid, tip = p.stations[3], p.stations[-1]  # r_frac ≈ 0.53 and 1.0 on 7-station Stock
    mid.stagger_deg = float(xrow[0])
    tip.stagger_deg = float(xrow[1])
    mid.chord = float(xrow[2])
    tip.chord = float(xrow[3])
    cam = float(xrow[4])
    for s in p.stations:
        s.max_camber = cam
    tip.lean_deg = float(xrow[5])
    gap = float(xrow[6])
    return p, gap


def _free_cfm(params, tip_gap_mm: float, n_points=22, n_elem=20) -> float:
    curve = pq_curve(params, float(params.rpm), n_points=n_points, n_elem=n_elem,
                     tip_gap_mm=tip_gap_mm)
    return float(curve.free_delivery_cfm)


def _make_func(base, n_points=22, n_elem=20):
    def func(x):
        # x shape (d, n)
        d, n = x.shape
        y = np.empty((1, n), dtype=float)
        for j in range(n):
            p, gap = _apply(base, x[:, j])
            y[0, j] = _free_cfm(p, gap, n_points=n_points, n_elem=n_elem)
        return y
    return func


def _indices_dict(res, names):
    # scipy 1.18 result object
    first = np.asarray(res.first_order, float).ravel()
    total = np.asarray(res.total_order, float).ravel()
    out = []
    for i, name in enumerate(names):
        row = {"name": name, "S1": float(first[i]), "ST": float(total[i])}
        out.append(row)
    return out, float(np.nansum(first)), float(np.nansum(total))


def print_tolerance_spread(base, n_mc=256, rng=None) -> dict:
    """Independent uniform print errors around Stock: angle ±1°, thickness ±0.05 mm, gap ±0.1 mm."""
    rng = np.random.default_rng(rng)
    # Stock baseline
    base_cfm = _free_cfm(base, 0.5)
    cfms = np.empty(n_mc)
    for i in range(n_mc):
        p = copy.deepcopy(base)
        d_ang = rng.uniform(-1.0, 1.0)  # degrees, all stations
        for s in p.stations:
            s.stagger_deg = float(s.stagger_deg) + d_ang
            # thickness is a fraction of chord; ±0.05 mm
            s.thickness = max(0.005, float(s.thickness) + rng.uniform(-0.05, 0.05) / max(float(s.chord), 1e-6))
        gap = 0.5 + rng.uniform(-0.1, 0.1)
        cfms[i] = _free_cfm(p, gap)
    # one-at-a-time contributions at the extremes (honest about thickness)
    def shift(kind):
        p = copy.deepcopy(base)
        gap = 0.5
        if kind == "angle+1":
            for s in p.stations:
                s.stagger_deg = float(s.stagger_deg) + 1.0
        elif kind == "angle-1":
            for s in p.stations:
                s.stagger_deg = float(s.stagger_deg) - 1.0
        elif kind == "thick+0.05":
            for s in p.stations:
                s.thickness = float(s.thickness) + 0.05 / max(float(s.chord), 1e-6)
        elif kind == "thick-0.05":
            for s in p.stations:
                s.thickness = max(0.005, float(s.thickness) - 0.05 / max(float(s.chord), 1e-6))
        elif kind == "gap+0.1":
            gap = 0.6
        elif kind == "gap-0.1":
            gap = 0.4
        return _free_cfm(p, gap) - base_cfm

    one = {k: shift(k) for k in ("angle+1", "angle-1", "thick+0.05", "thick-0.05", "gap+0.1", "gap-0.1")}
    return {
        "n_mc": n_mc,
        "baseline_free_cfm": base_cfm,
        "mean_cfm": float(cfms.mean()),
        "std_cfm": float(cfms.std(ddof=1)),
        "p05_cfm": float(np.percentile(cfms, 5)),
        "p95_cfm": float(np.percentile(cfms, 95)),
        "min_cfm": float(cfms.min()),
        "max_cfm": float(cfms.max()),
        "half_range_p05_p95": float(0.5 * (np.percentile(cfms, 95) - np.percentile(cfms, 5))),
        "one_factor_delta_cfm": one,
        "errors": "stagger ±1° (all stations, common offset); thickness ±0.05 mm (independent per station); tip gap 0.5±0.1 mm",
    }


def main():
    t_all = time.perf_counter()
    base = _stock()
    names = [k[0] for k in KNOBS]
    dists = [stats.uniform(loc=lo, scale=hi - lo) for _, lo, hi in KNOBS]
    func = _make_func(base)
    results = {}
    n_eval = 0
    for n in (64, 128):
        t0 = time.perf_counter()
        res = stats.sobol_indices(func=func, n=n, dists=dists, rng=0)
        dt = time.perf_counter() - t0
        ev = n * (len(KNOBS) + 2)
        n_eval += ev
        rows, s1_sum, st_sum = _indices_dict(res, names)
        results[f"n={n}"] = {
            "n": n,
            "n_eval": ev,
            "runtime_s": dt,
            "indices": rows,
            "sum_S1": s1_sum,
            "sum_ST": st_sum,
        }

    t1 = time.perf_counter()
    tol = print_tolerance_spread(base, n_mc=256, rng=0)
    tol["runtime_s"] = time.perf_counter() - t1
    tol["n_eval"] = 1 + 256 + 6  # baseline + MC + one-factor extremes
    n_eval += tol["n_eval"]

    # stability: rank by ST at n=64 vs n=128
    r64 = [r["name"] for r in sorted(results["n=64"]["indices"], key=lambda r: -r["ST"])]
    r128 = [r["name"] for r in sorted(results["n=128"]["indices"], key=lambda r: -r["ST"])]

    first128 = results["n=128"]["indices"]
    s1 = np.array([r["S1"] for r in first128])
    st = np.array([r["ST"] for r in first128])
    checks = {
        "S1_nonnegative": bool(np.all(s1 >= -0.02)),
        "ST_nonnegative": bool(np.all(st >= -0.02)),
        "sum_S1_le_1p15": bool(results["n=128"]["sum_S1"] <= 1.15),
        "some_knob_dominates_smallest": bool(np.nanmax(st) > np.nanmin(st) + 0.05),
        "lean_tip_ST_small": float(next(r["ST"] for r in first128 if r["name"] == "lean_tip_deg")),
        "rank_ST_n64": r64,
        "rank_ST_n128": r128,
        "top2_stable": r64[:2] == r128[:2],
    }
    out = {
        "scipy_version": __import__("scipy").__version__,
        "scipy_license": "BSD-3-Clause (METADATA); already a fansim dependency",
        "response": "pq_curve free_delivery_cfm, n_points=22, n_elem=20, Stock a12x25",
        "baseline_free_cfm": tol["baseline_free_cfm"],
        "knobs": [{"name": n, "lo": lo, "hi": hi} for n, lo, hi in KNOBS],
        "sobol": results,
        "print_tolerance": tol,
        "checks": checks,
        "n_eval_total": n_eval,
        "runtime_s": time.perf_counter() - t_all,
    }
    (OUT / "out.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
