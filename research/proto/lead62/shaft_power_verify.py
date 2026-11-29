#!/usr/bin/env python3
"""Re-derive Stock BEM shaft power vs flow at 2000 rpm (no CFD).

Uses fansim.fan_bem.pq_curve. Default n_points=22 matches the scout demo.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Expect PYTHONPATH to include the fansim repo root (eeb0e2d clone or equivalent).
from fansim.geometry.config import load_blade_params
from fansim.fan_bem import pq_curve

RECIPES = {
    "eeb0e2d": Path("/workspace/fansim/repo-leads3941/config/problems/a12x25_reference.yaml"),
    "box_src": Path("/workspace/fansim/src/config/problems/a12x25_reference.yaml"),
}


def summarize(path: Path, n_points: int = 22) -> dict:
    curve = pq_curve(load_blade_params(path), 2000, n_points=n_points)
    pts = list(curve.points)
    peak = max(pts, key=lambda x: x.power_w)
    near = pts[0]

    def at(cfm: float) -> dict:
        best = min(pts, key=lambda x: abs(x.flow_cfm - cfm))
        return {
            "ask": cfm,
            "flow_cfm": best.flow_cfm,
            "power_w": best.power_w,
            "dp_pa": best.dp_static_pa,
            "eta": best.efficiency,
        }

    return {
        "path": str(path),
        "n_points": n_points,
        "free_cfm": curve.free_delivery_cfm,
        "shutoff_pa": curve.shutoff_dp_pa,
        "peak_power_w": peak.power_w,
        "peak_power_cfm": peak.flow_cfm,
        "near_shutoff_flow_cfm": near.flow_cfm,
        "near_shutoff_power_w": near.power_w,
        "curve_peak_efficiency": curve.peak_efficiency,
        "curve_peak_eff_cfm": curve.peak_eff_cfm,
        "samples": [at(c) for c in (2.3, 13, 29, 45, 56)],
    }


def main() -> int:
    out = {name: summarize(path) for name, path in RECIPES.items() if path.exists()}
    dest = Path(__file__).with_suffix(".json")
    dest.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    for name, s in out.items():
        print(
            f"{name}: free {s['free_cfm']} CFM, peak {s['peak_power_w']} W "
            f"@ {s['peak_power_cfm']} CFM, near shut-off {s['near_shutoff_power_w']} W, "
            f"peak eta {s['curve_peak_efficiency']} @ {s['curve_peak_eff_cfm']} CFM"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
