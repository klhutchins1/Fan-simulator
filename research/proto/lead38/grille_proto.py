#!/usr/bin/env python3
"""Lead #38: reproduce scout 50 CFM grille/filter/guard drops and intersect Stock P–Q."""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path("/workspace/fansim/repo-leads3738")
HERE = Path("/workspace/fansim/research_leads3738_work/research/proto/lead38")
STUBS = Path("/workspace/fansim/research_leads3738_work/stubs")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUBS))
sys.path.insert(0, str(HERE))

from filter_losses import (  # noqa: E402
    LossPart,
    dynamic_pressure_pa,
    face_velocity_mps,
    part_k,
    parts_dp_pa,
    parts_k_sum,
    parts_system_k,
    round_edge_open_mesh,
    square_edge_grill,
    square_edge_screen,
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


def intersect_polyline(curve, k: float, cfm_per_m3s: float) -> dict | None:
    """Intersect fan P–Q polyline with ΔP = k Q² (Q in m³/s)."""
    pts = list(curve.points)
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
        p = k * q * q
        hits.append((q, p))
    if not hits:
        return None
    # Prefer the physically useful branch: 0 < Q < free delivery, lowest |P - fan| already 0
    q_free = float(curve.free_delivery_cfm) / cfm_per_m3s
    in_range = [(q, p) for q, p in hits if 0.0 < q < q_free + 1e-9]
    q, p = (in_range[0] if in_range else hits[0])
    return {"q_op_cfm": q * cfm_per_m3s, "p_op_pa": p}


def rel_ok(got: float, scout: float, frac: float = 0.20, floor_pa: float = 1.0) -> dict:
    err = abs(got - scout)
    tol = max(frac * abs(scout), floor_pa)
    return {"got": got, "scout": scout, "abs_err": err, "tol": tol, "pass": err <= tol}


def main() -> None:
    t0 = time.perf_counter()
    from fansim.cfd.metrics import CFM_PER_M3S
    from fansim.geometry.config import load_blade_params
    from fansim.fan_bem import pq_curve
    from fansim.optimize.system_curve import intersect_fan_line, k_from_pa
    from fansim.optimize.presets import PRESETS
    from fansim.physics.air import RHO_AMCA

    import fluids.filters as ff

    rho = float(RHO_AMCA)  # 1.2
    d_face = 0.120
    q50, q30 = 50.0, 30.0
    v50 = face_velocity_mps(q50, d_face)
    qdyn50 = dynamic_pressure_pa(q50, d_face, rho)
    v30 = face_velocity_mps(q30, d_face)
    qdyn30 = dynamic_pressure_pa(q30, d_face, rho)

    # Scout's four cited 50 CFM cases + 30 CFM band.
    cited = [
        # name, kind, alpha, scout 50 CFM Pa, scout 30 CFM Pa, fluids fn
        ("stamped_grille_60pct", "grill", 0.60, 6.1, 2.2, "square_edge_grill"),
        ("stamped_grille_40pct", "grill", 0.40, 18.6, 6.7, "square_edge_grill"),
        ("nylon_screen_50pct", "screen", 0.50, 8.6, 3.1, "square_edge_screen"),
        ("wire_guard_80pct", "mesh", 0.80, 1.0, 0.3, "round_edge_open_mesh"),
    ]

    cases = []
    for name, kind, alpha, s50, s30, fn in cited:
        Kv = part_k(kind, alpha) if kind != "mesh" else part_k(kind, alpha, subtype="round bar screen")
        # fluids cross-check
        if fn == "square_edge_grill":
            Kf = float(ff.square_edge_grill(alpha))
        elif fn == "square_edge_screen":
            Kf = float(ff.square_edge_screen(alpha))
        else:
            Kf = float(ff.round_edge_open_mesh(alpha, subtype="round bar screen"))
        dp50 = Kv * qdyn50
        dp30 = Kv * qdyn30
        # also report diamond-pattern for the guard, in case the scout used that
        extra = {}
        if kind == "mesh":
            for sub in ("round bar screen", "diamond pattern wire"):
                extra[sub] = {
                    "K_vendor": part_k("mesh", alpha, subtype=sub),
                    "K_fluids": float(ff.round_edge_open_mesh(alpha, subtype=sub)),
                    "dp50": part_k("mesh", alpha, subtype=sub) * qdyn50,
                    "dp30": part_k("mesh", alpha, subtype=sub) * qdyn30,
                }
        cases.append({
            "name": name, "kind": kind, "alpha": alpha, "K_vendor": Kv, "K_fluids": Kf,
            "K_match": abs(Kv - Kf) < 1e-12,
            "v50_mps": v50, "q50_pa": qdyn50,
            "dp50_vendor": dp50, "dp30_vendor": dp30,
            "vs_scout_50": rel_ok(dp50, s50),
            "vs_scout_30": rel_ok(dp30, s30),
            "mesh_subtypes": extra or None,
        })

    # All fluids variants at 50 CFM, for the discrepancy write-up
    variants = {}
    for label, K in {
        "square_edge_grill_50": ff.square_edge_grill(0.5),
        "square_edge_screen_50": ff.square_edge_screen(0.5),
        "square_edge_grill_80": ff.square_edge_grill(0.8),
        "square_edge_screen_80": ff.square_edge_screen(0.8),
        "round_edge_grill_50": ff.round_edge_grill(0.5),
        "round_bar_mesh_80": ff.round_edge_open_mesh(0.8, subtype="round bar screen"),
        "diamond_mesh_80": ff.round_edge_open_mesh(0.8, subtype="diamond pattern wire"),
    }.items():
        variants[label] = {"K": float(K), "dp50": float(K) * qdyn50}

    # Stock BEM curve (default UIUC table backend)
    stock = load_blade_params(ROOT / "config/problems/a12x25_reference.yaml")
    curve = pq_curve(stock, float(stock.rpm), n_points=22, n_elem=20)
    stock_sum = {
        "free_delivery_cfm": float(curve.free_delivery_cfm),
        "shutoff_dp_pa": float(curve.shutoff_dp_pa),
        "peak_efficiency": float(curve.peak_efficiency),
        "points": [
            {"cfm": float(p.flow_cfm), "pa": float(p.dp_static_pa), "eta": float(p.efficiency)}
            for p in curve.points
        ],
    }

    # Parts-list stacks
    stacks = {
        "grille_60": [LossPart("grill", 0.60, "60% stamped grille")],
        "grille_40": [LossPart("grill", 0.40, "40% stamped grille")],
        "screen_50": [LossPart("screen", 0.50, "50% nylon-style screen")],
        "guard_80": [LossPart("mesh", 0.80, "80% wire guard", subtype="round bar screen")],
        "open_grille_60_plus_guard": [
            LossPart("grill", 0.60, "60% stamped grille"),
            LossPart("mesh", 0.80, "80% wire guard", subtype="round bar screen"),
        ],
        "grille40_plus_filter": [
            LossPart("grill", 0.40, "40% stamped grille"),
            LossPart("screen", 0.50, "50% nylon-style screen"),
        ],
        "grille60_plus_filter": [
            LossPart("grill", 0.60, "60% stamped grille"),
            LossPart("screen", 0.50, "50% nylon-style screen"),
        ],
    }

    intersections = {}
    for name, parts in stacks.items():
        k = parts_system_k(parts, d_face, rho)
        dp50 = parts_dp_pa(parts, 50.0, d_face, rho)
        hit = intersect_polyline(curve, k, CFM_PER_M3S)
        # Also the existing 2-point helper: free delivery + 8 Pa probe (or mid)
        probe_pa = 8.0
        q_probe = _cfm_at_pa(curve, probe_pa)
        line = None
        if q_probe and 0.0 < q_probe < curve.free_delivery_cfm:
            try:
                q_op, p_op = intersect_fan_line(
                    curve.free_delivery_cfm, q_probe, probe_pa, k, p_free_pa=0.0,
                )
                line = {"q_op_cfm": q_op, "p_op_pa": p_op, "probe_cfm": q_probe, "probe_pa": probe_pa}
            except Exception as e:  # noqa: BLE001
                line = {"error": str(e)}
        intersections[name] = {
            "parts": [p.__dict__ for p in parts],
            "K_sum": parts_k_sum(parts),
            "system_k": k,
            "dp_at_50cfm": dp50,
            "polyline_intersection": hit,
            "fan_line_intersection": line,
        }

    # Preset comparison: 8/20/35 Pa defined at 50 CFM (k_from_pa)
    presets = {}
    for name, preset in PRESETS.items():
        k = k_from_pa(preset.load_pa)
        hit = intersect_polyline(curve, k, CFM_PER_M3S)
        presets[name] = {
            "load_pa_at_50cfm": preset.load_pa,
            "system_k": k,
            "polyline_intersection": hit,
            "cfm_at_fixed_pa": _cfm_at_pa(curve, preset.load_pa),
        }

    # Default-presets-unchanged check
    default_ok = (
        PRESETS["case"].load_pa == 8.0
        and PRESETS["heatsink"].load_pa == 20.0
        and PRESETS["radiator"].load_pa == 35.0
    )

    all_50 = all(c["vs_scout_50"]["pass"] for c in cases)
    all_k_match = all(c["K_match"] for c in cases)

    out = {
        "master": "eeb0e2d",
        "fluids_version": __import__("fluids").__version__,
        "rho": rho,
        "face_diameter_m": d_face,
        "CFM_PER_M3S": CFM_PER_M3S,
        "at_50cfm": {"v_mps": v50, "q_pa": qdyn50},
        "at_30cfm": {"v_mps": v30, "q_pa": qdyn30},
        "cited_cases": cases,
        "all_50cfm_within_tol": all_50,
        "vendor_matches_fluids": all_k_match,
        "fluids_variants_at_50cfm": variants,
        "stock": stock_sum,
        "intersections": intersections,
        "preset_intersections": presets,
        "default_presets_unchanged": default_ok,
        "elapsed_s": time.perf_counter() - t0,
        "caveats": [
            "K assumes uniform face flow; a fan against a grille sees swirl and a hub shadow.",
            "Radiators / heatsinks are not in these formulas; keep numeric presets.",
            "Face area is the 120 mm circle (scout), not the hub–tip annulus.",
        ],
    }
    path = HERE / "out.json"
    path.write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps({
        "q50_pa": qdyn50, "v50": v50,
        "cited": [
            {k: c[k] for k in ("name", "K_vendor", "K_fluids", "dp50_vendor", "dp30_vendor", "vs_scout_50", "vs_scout_30")}
            for c in cases
        ],
        "all_50cfm_within_tol": all_50,
        "vendor_matches_fluids": all_k_match,
        "ops": {n: v["polyline_intersection"] for n, v in intersections.items()},
        "preset_ops": {n: v["polyline_intersection"] for n, v in presets.items()},
        "stock_free": stock_sum["free_delivery_cfm"],
        "stock_shut": stock_sum["shutoff_dp_pa"],
        "default_presets_unchanged": default_ok,
        "elapsed_s": out["elapsed_s"],
        "wrote": str(path),
    }, indent=2))


if __name__ == "__main__":
    main()
