#!/usr/bin/env python3
"""Lead 47: 0.3-fan-radius inlet clearance arithmetic (Washburn & Lauchle).

No figures copied. Rule restated from the public DTIC ADA160579 abstract.
"""
from __future__ import annotations

import json
from pathlib import Path

RULE_RADII = 0.3
HERE = Path(__file__).resolve().parent


def min_inlet_clearance_mm(fan_diameter_mm: float = 120.0, fan_radius_mm: float | None = None) -> float:
    r = float(fan_radius_mm) if fan_radius_mm is not None else float(fan_diameter_mm) / 2.0
    return RULE_RADII * r


def warning(clearance_mm, *, fan_diameter_mm=120.0, fan_radius_mm=None, context=""):
    need = min_inlet_clearance_mm(fan_diameter_mm, fan_radius_mm)
    if clearance_mm is None:
        return None
    if float(clearance_mm) + 1e-9 >= need:
        return None
    ctx = f" ({context})" if context else ""
    return (
        f"inlet obstruction at {float(clearance_mm):.1f} mm is closer than "
        f"0.3 fan radii ({need:.1f} mm){ctx}. Extra blade tones are likely; "
        "this warning is advisory and does not change predicted CFM or dB."
    )


def main():
    cases = {
        "rule_radii": RULE_RADII,
        "d120_frame_radius_60mm": min_inlet_clearance_mm(120.0),
        "stock_tip_radius_54_5mm": min_inlet_clearance_mm(fan_radius_mm=54.5),
        "purdue_plate_distances_mm": [15, 20, 25, 30],
        "purdue_vs_18mm": {
            "15_mm_below_18": 15 < 18,
            "20_mm_above_18": 20 > 18,
            "note": "Purdue 2009 plates at 15/20/25/30 mm bracket 0.3*60=18 mm (cite, do not copy figures)",
        },
        "warnings": {
            "grille_10mm": warning(10.0, context="lead 38 my-case grille on the inlet"),
            "grille_18mm": warning(18.0, context="lead 38 my-case grille on the inlet"),
            "pull_radiator_8mm": warning(8.0, context="lead 41 pull-mode radiator in front of the inlet"),
            "pull_radiator_25mm": warning(25.0, context="lead 41 pull-mode radiator in front of the inlet"),
            "free_air_120mm": warning(120.0, context="rig free-air inlet clearance"),
        },
    }
    (HERE / "out.json").write_text(json.dumps(cases, indent=2) + "\n")
    print(json.dumps(cases, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
