#!/usr/bin/env python3
"""Fill-time window for a 120 mm PC fan vs realistic bag volumes (LBNL-51551 method: V/t)."""
from __future__ import annotations

import json
import time
from pathlib import Path

# 1 CFM = 0.00047194745 m³/s = 0.47194745 L/s
L_PER_S_PER_CFM = 0.47194745

FLOWS = {
    "stock_free_bem": 60.4,          # Stock BEM free delivery (leads 37–41)
    "noctua_datasheet": 60.1,
    "case_hose": 50.46,              # Stock ∩ 8 Pa @ 50 CFM hose
    "radiator_hose": 33.47,          # Stock ∩ 35 Pa @ 50 CFM hose (meets at ~15.7 Pa)
}

# litres; include nominal vs calibrated from LBNL Table 12
BAGS = {
    "100_L": 100.0,
    "113_L_nominal_bag4_5": 113.0,
    "147_L_nominal_bag3": 147.0,
    "170_L_cal_bag1": 170.0,
    "190_L_cal_bag3": 190.0,         # LBNL: 147 L nominal → 190 L calibrated
    "200_L_approx_55gal": 200.0,
    "208_L_55gallon": 208.198,       # 55 US gal
    "300_L": 300.0,
    "306_L_cal_bag2": 306.0,
}


def fill_s(volume_l, cfm):
    q = cfm * L_PER_S_PER_CFM
    return volume_l / q


def in_window(t, lo=2.0, hi=20.0):
    return lo <= t <= hi


def main():
    t0 = time.perf_counter()
    table = {}
    for fname, cfm in FLOWS.items():
        row = {}
        for bname, vol in BAGS.items():
            t = fill_s(vol, cfm)
            row[bname] = {"t_s": t, "in_2_20s": in_window(t)}
        table[fname] = {"cfm": cfm, "L_s": cfm * L_PER_S_PER_CFM, "fills": row}

    # recommended band: 170–300 L
    rec = {}
    for fname, cfm in FLOWS.items():
        rec[fname] = {
            "t_170s": fill_s(170, cfm),
            "t_200s": fill_s(200, cfm),
            "t_300s": fill_s(300, cfm),
            "all_in_window": all(in_window(fill_s(v, cfm)) for v in (170, 200, 300)),
        }

    out = {
        "method": "airflow = bag_volume / fill_time (LBNL-51551; US DOE)",
        "window_s": [2.0, 20.0],
        "window_note": (
            "LBNL-51551 does not literally mandate a 2–20 s window; it reports fill times "
            "of a couple of seconds at ~100 CFM (e.g. 2.2 s) and emphasizes calibrated volume. "
            "2–20 s is used here as a practical stopwatch/handling window (too short to time, "
            "too long for the bag to sag or leak)."
        ),
        "lbnl_table12": {
            "bag3_nominal_L": 147,
            "bag3_calibrated_L": 190,
            "source": "LBNL-51551 Table 12 (fetched 2026-11-14)",
        },
        "lbnl_accuracy": {
            "rms_pct": [5.4, 6.9],
            "note": "Table 14 multi-branch: Bag 2 RMS 5.4%, Bag 1 RMS 6.9%; bias <1% / 4%. Repeatability ~3%. Three-way-throw / highly directed jets ~10% (Bags 1 and 2, >50 L/s).",
        },
        "table": table,
        "recommended_170_300_L": rec,
        "elapsed_s": time.perf_counter() - t0,
    }
    Path(__file__).with_name("out.json").write_text(json.dumps(out, indent=2) + "\n")
    # compact print
    print(json.dumps({"recommended_170_300_L": rec, "sample_free_200L_s": table["stock_free_bem"]["fills"]["200_L_approx_55gal"], "sample_rad_200L_s": table["radiator_hose"]["fills"]["200_L_approx_55gal"], "elapsed_s": out["elapsed_s"]}, indent=2))


if __name__ == "__main__":
    main()
