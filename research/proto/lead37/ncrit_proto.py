#!/usr/bin/env python3
"""Lead #37: Mack N_crit + NeuralFoil n_crit / xtr hook, L/D and Stock BEM sweeps.

Does not edit the investigation clone. Monkey-patches the in-memory NeuralFoil
backend (opt-in; UIUC/table path ignores the knobs).
"""
from __future__ import annotations

import json
import math
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path("/workspace/fansim/repo-leads3738")
OUT = Path("/workspace/fansim/research_leads3738_work/research/proto/lead37")
STUBS = Path("/workspace/fansim/research_leads3738_work/stubs")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUBS))

# ---------------------------------------------------------------------------
# Mack 1977 (JPL 77-15 / NASA-CR-153203): N_crit = -8.43 - 2.4 ln(Tu)
# Tu is a fraction (0.0055 == 0.55 %), ln is the natural log.
# ---------------------------------------------------------------------------

def n_crit_from_tu(tu: float) -> float:
    tu = float(tu)
    if tu <= 0.0:
        raise ValueError("Tu must be a positive fraction")
    return -8.43 - 2.4 * math.log(tu)


# Process-wide NeuralFoil transition knobs (NeuralFoil defaults: n_crit=9, xtr=1).
_TRANSITION = {"n_crit": 9.0, "xtr_upper": 1.0, "xtr_lower": 1.0}


def get_transition() -> dict:
    return dict(_TRANSITION)


def set_transition(
    *,
    n_crit: float | None = None,
    tu: float | None = None,
    xtr: float | None = None,
    xtr_upper: float | None = None,
    xtr_lower: float | None = None,
) -> dict:
    if tu is not None and n_crit is not None:
        raise ValueError("pass tu or n_crit, not both")
    if tu is not None:
        _TRANSITION["n_crit"] = float(n_crit_from_tu(tu))
    if n_crit is not None:
        _TRANSITION["n_crit"] = float(n_crit)
    if xtr is not None:
        _TRANSITION["xtr_upper"] = float(xtr)
        _TRANSITION["xtr_lower"] = float(xtr)
    if xtr_upper is not None:
        _TRANSITION["xtr_upper"] = float(xtr_upper)
    if xtr_lower is not None:
        _TRANSITION["xtr_lower"] = float(xtr_lower)
    return get_transition()


def install_hook() -> None:
    """Replace NeuralFoil polar helpers so n_crit / xtr actually reach NeuralFoil."""
    import aerosandbox as asb
    import neuralfoil as nf

    import fansim.propeller.neuralfoil_polars as nfp

    @lru_cache(maxsize=8192)
    def _nf_cl_cd(naca, alpha_deg, re_log10, model_size, n_crit, xtr_upper, xtr_lower):
        af = asb.Airfoil(naca)
        out = nf.get_aero_from_airfoil(
            af,
            alpha=float(alpha_deg),
            Re=10.0 ** float(re_log10),
            n_crit=float(n_crit),
            xtr_upper=float(xtr_upper),
            xtr_lower=float(xtr_lower),
            model_size=model_size,
        )
        cl = float(np.asarray(out["CL"]).ravel()[0])
        cd = float(np.asarray(out["CD"]).ravel()[0])
        conf = None
        for key in ("analysis_confidence", "confidence", "analysis_Confidence"):
            if key in out:
                conf = float(np.asarray(out[key]).ravel()[0])
                break
        return cl, max(cd, 1e-4), conf

    def _active(n_crit, xtr_upper, xtr_lower):
        t = get_transition()
        return (
            t["n_crit"] if n_crit is None else float(n_crit),
            t["xtr_upper"] if xtr_upper is None else float(xtr_upper),
            t["xtr_lower"] if xtr_lower is None else float(xtr_lower),
        )

    def section_neuralfoil(
        alpha_rad,
        camber,
        re,
        thickness=0.12,
        *,
        model_size=nfp._MODEL_SIZE,
        n_crit=None,
        xtr_upper=None,
        xtr_lower=None,
    ):
        if re is None or float(re) <= 0.0 or not nfp.neuralfoil_available():
            return None
        a_deg = nfp._wrap_alpha_deg(math.degrees(float(alpha_rad)))
        re_c = max(1.0e4, min(1.0e6, float(re)))
        naca = nfp.naca4_name(camber, thickness)
        re_key = round(math.log10(re_c), 3)
        nc, xu, xl = _active(n_crit, xtr_upper, xtr_lower)
        try:
            if nfp.ALPHA_NF_MIN <= a_deg <= nfp.ALPHA_NF_MAX:
                cl, cd, _conf = _nf_cl_cd(
                    naca, round(a_deg, 2), re_key, model_size, nc, xu, xl
                )
            else:
                cl_m, cd_m, _c = _nf_cl_cd(
                    naca, round(nfp.ALPHA_NF_MAX, 2), re_key, model_size, nc, xu, xl
                )
                # Local extend that uses the new cache key
                def _ext(alpha_abs_deg, cl_match, cd_match):
                    a = float(alpha_abs_deg)
                    am = nfp.ALPHA_NF_MAX
                    ah = 180.0 - am
                    if a <= 90.0:
                        return nfp._viterna_eval(a, *nfp._viterna_coeffs(am, cl_match, cd_match, nfp.CD_MAX))
                    if a < ah:
                        return nfp._viterna_eval(a, *nfp._viterna_coeffs(ah, -cl_match, cd_match, nfp.CD_MAX))
                    ap = a - 180.0
                    clx, cdx, _ = _nf_cl_cd(naca, round(ap, 2), re_key, model_size, nc, xu, xl)
                    return clx, cdx

                cl, cd = _ext(abs(a_deg), cl_m, cd_m)
                if a_deg < 0.0:
                    cl = -cl
            stall_a = math.copysign(nfp.STALL_ALPHA_DEG, a_deg if a_deg != 0.0 else 1.0)
            cl_stall, _cd_stall, _c = _nf_cl_cd(
                naca, round(stall_a, 2), re_key, model_size, nc, xu, xl
            )
        except Exception:
            return None
        stalled = abs(a_deg) >= nfp.STALL_ALPHA_DEG
        return cl, cd, stalled, abs(cl_stall)

    nfp._nf_cl_cd_ncrit = _nf_cl_cd  # type: ignore[attr-defined]
    nfp.section_neuralfoil = section_neuralfoil  # type: ignore[assignment]


def _direct_ld(naca: str, alpha: float, re: float, n_crit: float, xtr_u: float, xtr_l: float, model_size: str):
    import aerosandbox as asb
    import neuralfoil as nf

    af = asb.Airfoil(naca)
    out = nf.get_aero_from_airfoil(
        af, alpha=alpha, Re=re, n_crit=n_crit, xtr_upper=xtr_u, xtr_lower=xtr_l, model_size=model_size,
    )
    cl = float(np.asarray(out["CL"]).ravel()[0])
    cd = float(np.asarray(out["CD"]).ravel()[0])
    conf = None
    keys = list(out.keys())
    for key in ("analysis_confidence", "confidence"):
        if key in out:
            conf = float(np.asarray(out[key]).ravel()[0])
            break
    ld = cl / cd if cd else None
    return {"cl": cl, "cd": cd, "ld": ld, "confidence": conf, "keys": keys}


def _curve_summary(curve) -> dict:
    pts = [
        {"cfm": float(p.flow_cfm), "pa": float(p.dp_static_pa), "eta": float(p.efficiency),
         "power_w": float(p.power_w), "converged": bool(p.converged)}
        for p in curve.points
    ]
    # CFM at 8 and 20 Pa (linear in the P-Q polyline)
    def cfm_at(pa_target: float):
        if pa_target >= float(curve.shutoff_dp_pa):
            return 0.0
        seq = list(curve.points)
        for a, b in zip(seq, seq[1:]):
            pa, pb = float(a.dp_static_pa), float(b.dp_static_pa)
            if pa >= pa_target >= pb or pb >= pa_target >= pa:
                if abs(pb - pa) < 1e-12:
                    return float(a.flow_cfm)
                t = (pa_target - pa) / (pb - pa)
                return float(a.flow_cfm) + t * (float(b.flow_cfm) - float(a.flow_cfm))
        return None

    return {
        "free_delivery_cfm": float(curve.free_delivery_cfm),
        "shutoff_dp_pa": float(curve.shutoff_dp_pa),
        "peak_efficiency": float(curve.peak_efficiency),
        "peak_eff_cfm": float(curve.peak_eff_cfm),
        "free_status": curve.free_status,
        "converged": bool(curve.converged),
        "cfm_at_8pa": cfm_at(8.0),
        "cfm_at_20pa": cfm_at(20.0),
        "points": pts,
    }


def _run_curve(params, n_points=22, n_elem=20):
    from fansim.fan_bem import pq_curve
    return pq_curve(params, float(params.rpm), n_points=n_points, n_elem=n_elem)


def main() -> None:
    t0 = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)

    # --- Mack check cases (prereg ±0.15) ---
    tu_cases = {"0.1%": 0.001, "0.55%": 0.0055, "1%": 0.01, "2%": 0.02}
    expected = {"0.1%": 8.1, "0.55%": 4.0, "1%": 2.6, "2%": 1.0}
    mack = {}
    for name, tu in tu_cases.items():
        val = n_crit_from_tu(tu)
        mack[name] = {"tu": tu, "n_crit": val, "expected": expected[name],
                      "abs_err": abs(val - expected[name]),
                      "pass": abs(val - expected[name]) <= 0.15}

    # --- Direct NeuralFoil L/D (scout cases) ---
    cases = []
    # default xtr=1 (free), trip at 5% chord
    nf_runs = []
    for model in ("xlarge", "medium"):
        for re in (20_000.0, 40_000.0):
            for label, nc, xu, xl in (
                ("n_crit=9 (tunnel default)", 9.0, 1.0, 1.0),
                ("n_crit=5", 5.0, 1.0, 1.0),
                ("n_crit=2", 2.0, 1.0, 1.0),
                ("trip xtr=0.05, n_crit=9", 9.0, 0.05, 0.05),
            ):
                row = _direct_ld("naca4410", 5.0, re, nc, xu, xl, model)
                row.update({"naca": "naca4410", "alpha_deg": 5.0, "re": re,
                            "n_crit": nc, "xtr_upper": xu, "xtr_lower": xl,
                            "model_size": model, "label": label})
                # drop bulky keys list after first
                nf_runs.append(row)
    # keep keys only once
    nf_keys = nf_runs[0].pop("keys") if nf_runs else []
    for r in nf_runs:
        r.pop("keys", None)

    # --- Hook + BEM ---
    install_hook()
    from fansim.geometry.config import load_blade_params
    from fansim.propeller import bemt as bemt
    from fansim.propeller.neuralfoil_polars import neuralfoil_available, section_neuralfoil

    assert neuralfoil_available()
    stock = load_blade_params(ROOT / "config/problems/a12x25_reference.yaml")
    try:
        other = load_blade_params(ROOT / "config/problems/a12x25_flow_candidate.yaml")
    except Exception:
        other = None

    # Confirm today's unpatched path would ignore n_crit: section_neuralfoil signature
    import inspect, fansim.propeller.neuralfoil_polars as nfp_mod
    # After hook, our function accepts n_crit. Record original file still has no n_crit in source.
    src = (ROOT / "fansim/propeller/neuralfoil_polars.py").read_text()
    original_has_ncrit = "n_crit" in src

    # UIUC / table backend: set n_crit wildly, CFM must not change
    bemt.set_polar_backend("table")
    set_transition(n_crit=9.0, xtr=1.0)
    t_table_a = time.perf_counter()
    table_default = _curve_summary(_run_curve(stock))
    set_transition(n_crit=2.0, xtr=0.05)
    table_perturbed = _curve_summary(_run_curve(stock))
    table_time_s = time.perf_counter() - t_table_a
    table_unchanged = (
        abs(table_default["free_delivery_cfm"] - table_perturbed["free_delivery_cfm"]) < 1e-9
        and abs(table_default["shutoff_dp_pa"] - table_perturbed["shutoff_dp_pa"]) < 1e-9
    )
    set_transition(n_crit=9.0, xtr=1.0)

    # NeuralFoil backend sweeps on Stock
    bemt.set_polar_backend("neuralfoil")
    # hook default (n_crit 9, free xtr) must match an explicit pass
    nf_cases = [
        {"name": "nf_ncrit9_free", "n_crit": 9.0, "xtr": 1.0},
        {"name": "nf_ncrit8.1_Tu0.1pct", "n_crit": n_crit_from_tu(0.001), "xtr": 1.0},
        {"name": "nf_ncrit5", "n_crit": 5.0, "xtr": 1.0},
        {"name": "nf_ncrit2.6_Tu1pct", "n_crit": n_crit_from_tu(0.01), "xtr": 1.0},
        {"name": "nf_ncrit2", "n_crit": 2.0, "xtr": 1.0},
        {"name": "nf_ncrit9_xtr05", "n_crit": 9.0, "xtr": 0.05},
        {"name": "nf_ncrit9_xtr20", "n_crit": 9.0, "xtr": 0.20},
    ]
    nf_curves = {}
    nf_times = {}
    for c in nf_cases:
        set_transition(n_crit=c["n_crit"], xtr=c["xtr"])
        t1 = time.perf_counter()
        nf_curves[c["name"]] = {
            **_curve_summary(_run_curve(stock)),
            "n_crit": c["n_crit"],
            "xtr": c["xtr"],
        }
        nf_times[c["name"]] = time.perf_counter() - t1

    # Second design, just default vs n_crit 2 (optional)
    other_curves = None
    if other is not None:
        other_curves = {}
        for name, nc, xtr in (("nf_ncrit9_free", 9.0, 1.0), ("nf_ncrit2", 2.0, 1.0),
                              ("nf_ncrit9_xtr05", 9.0, 0.05)):
            set_transition(n_crit=nc, xtr=xtr)
            other_curves[name] = {
                **_curve_summary(_run_curve(other)),
                "n_crit": nc, "xtr": xtr,
                "design": "a12x25_flow_candidate",
            }

    # Restoring table default (leave process clean)
    bemt.set_polar_backend("table")
    set_transition(n_crit=9.0, xtr=1.0)

    # Section L/D via the hooked fansim helper (medium, NACA 4410 = camber 0.04, t=0.10)
    hooked_ld = []
    bemt.set_polar_backend("neuralfoil")
    for re in (20_000.0, 40_000.0):
        for nc, xtr, label in ((9.0, 1.0, "n_crit=9"), (5.0, 1.0, "n_crit=5"),
                               (2.0, 1.0, "n_crit=2"), (9.0, 0.05, "xtr=0.05")):
            set_transition(n_crit=nc, xtr=xtr)
            row = section_neuralfoil(math.radians(5.0), 0.04, re, thickness=0.10)
            cl, cd = row[0], row[1]
            hooked_ld.append({
                "re": re, "n_crit": nc, "xtr": xtr, "label": label,
                "cl": cl, "cd": cd, "ld": cl / cd, "stalled": row[2],
                "via": "section_neuralfoil (medium, naca4410)",
            })
    bemt.set_polar_backend("table")
    set_transition(n_crit=9.0, xtr=1.0)

    def delta(a, b, key):
        va, vb = a[key], b[key]
        if va is None or vb is None:
            return None
        return vb - va

    base = nf_curves["nf_ncrit9_free"]
    swings = {}
    for name, cur in nf_curves.items():
        swings[name] = {
            "d_free_cfm": delta(base, cur, "free_delivery_cfm"),
            "d_shut_pa": delta(base, cur, "shutoff_dp_pa"),
            "d_cfm_8pa": None if base["cfm_at_8pa"] is None or cur["cfm_at_8pa"] is None
            else cur["cfm_at_8pa"] - base["cfm_at_8pa"],
            "d_cfm_20pa": None if base["cfm_at_20pa"] is None or cur["cfm_at_20pa"] is None
            else cur["cfm_at_20pa"] - base["cfm_at_20pa"],
        }

    out = {
        "master": "eeb0e2d",
        "neuralfoil_version": __import__("neuralfoil").__version__,
        "elapsed_s": time.perf_counter() - t0,
        "mack": mack,
        "mack_all_pass": all(v["pass"] for v in mack.values()),
        "original_source_mentions_n_crit": original_has_ncrit,
        "direct_ld_naca4410": nf_runs,
        "direct_ld_output_keys": nf_keys,
        "hooked_section_ld": hooked_ld,
        "stock": {
            "path": "config/problems/a12x25_reference.yaml",
            "n_blades": int(stock.n_blades),
            "rpm": float(stock.rpm),
            "hub_radius": float(stock.hub_radius),
            "tip_radius": float(stock.tip_radius),
            "section_family": getattr(stock, "section_family", None),
        },
        "table_backend": {
            "default_ncrit9": {k: v for k, v in table_default.items() if k != "points"},
            "perturbed_ncrit2_xtr05": {k: v for k, v in table_perturbed.items() if k != "points"},
            "unchanged": table_unchanged,
            "time_s": table_time_s,
        },
        "neuralfoil_stock": {k: {kk: vv for kk, vv in cur.items() if kk != "points"} | {"n_points": len(cur["points"])}
                             for k, cur in nf_curves.items()},
        "neuralfoil_stock_points": {k: cur["points"] for k, cur in nf_curves.items()},
        "neuralfoil_stock_times_s": nf_times,
        "neuralfoil_stock_swings_vs_ncrit9": swings,
        "other_design": None if other_curves is None else {
            k: {kk: vv for kk, vv in cur.items() if kk != "points"}
            for k, cur in other_curves.items()
        },
        "default_backend_after_run": bemt.get_polar_backend(),
    }
    path = OUT / "out.json"
    path.write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps({
        "mack": {k: round(v["n_crit"], 3) for k, v in mack.items()},
        "mack_all_pass": out["mack_all_pass"],
        "original_source_mentions_n_crit": original_has_ncrit,
        "table_unchanged": table_unchanged,
        "table_free": table_default["free_delivery_cfm"],
        "nf_swings": swings,
        "nf_free": {k: v["free_delivery_cfm"] for k, v in nf_curves.items()},
        "other_free": None if other_curves is None else {k: v["free_delivery_cfm"] for k, v in other_curves.items()},
        "direct_ld_sample": [
            {k: r[k] for k in ("model_size", "re", "label", "cl", "cd", "ld", "confidence")}
            for r in nf_runs if r["model_size"] == "xlarge"
        ],
        "elapsed_s": out["elapsed_s"],
        "wrote": str(path),
    }, indent=2))


if __name__ == "__main__":
    main()
