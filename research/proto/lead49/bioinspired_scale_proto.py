#!/usr/bin/env python3
"""Lead 49–54: scale published bio-inspired lengths to a 120 mm Stock blade
and check FDM printability. No CFD, no outside STLs, no Berkeley CAD.

Sources (restated in our own words; figures not copied):
- Wei, Wang, Farris, Chennuri, Wang, Shinsato, Demir, Horii & Gu (2024),
  Nature Communications 15:4337, doi:10.1038/s41467-024-48454-3, CC BY 4.0.
  6-inch (152.4 mm) Polyjet (~32 µm layers) propellers; 3D sinusoidal
  surface serrations with amplitudes 0.01–0.04 in and wavelengths 0.1–0.4 in;
  plus a cicada-wing planform. Baseline waveform 0.04 × 0.4 in.
- In-tree Stock (eeb0e2d a12x25_reference.yaml): tip radius 54.5 mm,
  hub 21.5 mm, tip chord 33.709 mm, mid (r_frac 0.5329) chord 25.440 mm.
- FDM assumption: 0.4 mm nozzle, 0.2 mm layer (typical desktop printer).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
INCH_MM = 25.4
NU_AIR = 1.5e-5
RPM = 2000.0
TIP_RADIUS_MM = 54.5
HUB_RADIUS_MM = 21.5
TIP_CHORD_MM = 33.709
MID_CHORD_MM = 25.4399
SPAN_MM = TIP_RADIUS_MM - HUB_RADIUS_MM
NOZZLE_MM = 0.4
LAYER_MM = 0.2
# A designed wave needs a few layers and a couple of nozzle widths.
MIN_AMP_MM = 2 * LAYER_MM  # 0.4 mm
MIN_WAVE_MM = 2 * NOZZLE_MM  # 0.8 mm

BERKELEY_DIAMETER_MM = 6 * INCH_MM  # 152.4
SCALE_120 = 120.0 / BERKELEY_DIAMETER_MM


def fdm_ok(amp_mm: float, wave_mm: float | None = None) -> str:
    amp_ok = amp_mm + 1e-12 >= MIN_AMP_MM
    if wave_mm is None:
        return "maybe" if amp_ok else "no"
    wave_ok = wave_mm + 1e-12 >= MIN_WAVE_MM
    if amp_ok and wave_ok and amp_mm >= 1.0 and wave_mm >= 2.0:
        return "yes"
    if amp_ok and wave_ok:
        return "maybe"
    return "no"


def main():
    tip_speed = (RPM / 60.0) * 2 * math.pi * (TIP_RADIUS_MM / 1000.0)
    re_tip = tip_speed * (TIP_CHORD_MM / 1000.0) / NU_AIR

    berkeley = []
    for a_in, l_in, label in [
        (0.04, 0.4, "paper baseline 0.04×0.4 in"),
        (0.04, 0.1, "lowest OASPL at 2000 rpm in their matrix"),
        (0.01, 0.1, "finest amplitude in their matrix"),
        (0.01, 0.4, "small amp, long wave"),
    ]:
        a_mm, l_mm = a_in * INCH_MM, l_in * INCH_MM
        a_s, l_s = a_mm * SCALE_120, l_mm * SCALE_120
        berkeley.append({
            "label": label,
            "amp_in": a_in,
            "wave_in": l_in,
            "amp_mm": round(a_mm, 3),
            "wave_mm": round(l_mm, 3),
            "scaled_to_120mm_amp_mm": round(a_s, 3),
            "scaled_to_120mm_wave_mm": round(l_s, 3),
            "amp_frac_stock_tip_chord": round(a_s / TIP_CHORD_MM, 4),
            "waves_along_stock_span": round(SPAN_MM / l_s, 2),
            "fdm_at_paper_size": fdm_ok(a_mm, l_mm),
            "fdm_scaled_to_120mm": fdm_ok(a_s, l_s),
        })

    # In-tree search-space maxima and a mid setting
    intree = []
    for name, amp_frac, waves, kind in [
        ("tubercle search max", 0.10, 8, "le"),
        ("tubercle mid", 0.05, 4, "le"),
        ("TE serration search max", 0.06, 12, "te"),
        ("TE serration mid (test_features)", 0.05, 8, "te"),
        ("TE serration 12 teeth", 0.05, 12, "te"),
    ]:
        amp_tip = amp_frac * TIP_CHORD_MM
        amp_mid = amp_frac * MID_CHORD_MM
        wave = SPAN_MM / waves if waves else None
        intree.append({
            "label": name,
            "amp_frac_chord": amp_frac,
            "waves": waves,
            "amp_mm_at_tip": round(amp_tip, 3),
            "amp_mm_at_mid": round(amp_mid, 3),
            "wavelength_mm": None if wave is None else round(wave, 3),
            "fdm_at_tip": fdm_ok(amp_tip, wave),
        })

    # Dimple: depth is fraction of local thickness. Tip t/c = 0.0733.
    tip_thick = 0.0733 * TIP_CHORD_MM
    dimple_depth = 0.30 * tip_thick  # mid search / test value
    intree.append({
        "label": "dimple amp 0.30 of tip thickness (not a real hole; thickness thinning)",
        "amp_frac_thickness": 0.30,
        "depth_mm_at_tip": round(dimple_depth, 3),
        "tip_thickness_mm": round(tip_thick, 3),
        "fdm_at_tip": fdm_ok(dimple_depth),
    })

    out = {
        "stock": {
            "tip_radius_mm": TIP_RADIUS_MM,
            "hub_radius_mm": HUB_RADIUS_MM,
            "span_mm": SPAN_MM,
            "tip_chord_mm": TIP_CHORD_MM,
            "mid_chord_mm": MID_CHORD_MM,
            "rpm": RPM,
            "tip_speed_m_s": round(tip_speed, 3),
            "Re_tip_chord": round(re_tip, 0),
            "nu_air": NU_AIR,
        },
        "fdm_thresholds_mm": {
            "nozzle": NOZZLE_MM,
            "layer": LAYER_MM,
            "min_amplitude": MIN_AMP_MM,
            "min_wavelength": MIN_WAVE_MM,
            "yes_means": "amp>=1 mm and wavelength>=2 mm (several layers and nozzle widths)",
        },
        "berkeley_2024": {
            "diameter_mm": BERKELEY_DIAMETER_MM,
            "scale_to_120mm": round(SCALE_120, 4),
            "print_process": "Stratasys Polyjet, ~32 µm layers, digital ABS",
            "waveforms": berkeley,
            "headline_effects_restated": {
                "oaspl_vs_B4_dB": 5.5,
                "where": "unweighted OASPL, 30 deg mic angle, vs DJI Phantom 3 (B4)",
                "power_cut_vs_B4_pct_6inch_50gf": 20.2,
                "power_cut_vs_B4_pct_12inch_150gf": 22.6,
                "cicada_planform_B1_vs_B3_power_cut_pct": 26.7,
                "3D_vs_conventional_B3_dB_0p1m_50gf": 1.6,
            },
        },
        "in_tree_features_eeb0e2d": intree,
        "notes": [
            "Existing features.py serrations are 2D trailing-edge sawteeth, not the paper's surface-wide 3D sinusoid.",
            "Existing tubercles are smooth leading-edge undulations, not sharp owl combs.",
            "Dimples are local thickness thinning, not carved craters.",
            "Roadmap: tip-round and bio-features tested NULL on flow AND noise at screening fidelity; do not re-optimize.",
            "tonal.py is a spacing array-factor model and cannot estimate serration broadband hiss; that belongs with lead 3 (BPM) or lead 30 (LE gust).",
        ],
    }
    dest = HERE / "out.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    print("wrote", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
