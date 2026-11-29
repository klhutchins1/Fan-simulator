#!/usr/bin/env python3
"""Strut vortex-shedding vs BPF lock-in (Roshko / NACA TN 3169 math; St from TN 3038 rectangles)."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

# in-tree frame (fansim/cfd/frame.py)
STRUT_THICK_M = 2.4e-3
STRUT_DEPTH_M = 8.0e-3  # streamwise when flow is axial
NU = 1.5e-5  # fansim.physics.air.NU_AIR

# Stock mean exit Uz from existing CFD (no new CFD):
# docs/validation/audits/2026-10-10-flow-report-checks.md
# runs/screen_rank_audit/stock_hubclip/full — Stock, case hose, "mean exit Uz +2.475 m/s"
U_AX = 2.475
# Same audit: "Stock leaves 62 % of its exit kinetic energy as swirl"
SWIRL_KE_FRAC = 0.62


def speed_from_swirl_frac(uz, frac):
    # frac = U_theta^2 / (Uz^2 + U_theta^2)
    if not (0 < frac < 1):
        return uz, 0.0, uz
    uth = math.sqrt(frac / (1.0 - frac)) * uz
    return uz, uth, math.hypot(uz, uth)


def f_shed(st, u, t):
    return st * u / t


def near(f, f0, tol=0.10):
    if f0 <= 0:
        return False
    return abs(f - f0) / f0 <= tol


def main():
    t0 = time.perf_counter()
    ar = STRUT_DEPTH_M / STRUT_THICK_M  # 8/2.4 = 3.333, long side streamwise
    uz, uth, uspeed = speed_from_swirl_frac(U_AX, SWIRL_KE_FRAC)
    # free-air scale from CFM ratio 60.4/50.46 if the exit area is the same
    u_free_ax = U_AX * (60.4 / 50.46)
    _, _, u_free_spd = speed_from_swirl_frac(u_free_ax, SWIRL_KE_FRAC)

    # St: NACA TN 3038 (Delany & Sorensen 1953), Public Use Permitted.
    # Rectangular cylinders of fineness 1:2, 1:1, 2:1: "at subcritical Reynolds
    # numbers the Strouhal numbers for all the shapes were close to 0.2."
    # Closest published rectangle is 2:1 (our axial aspect is 3.33:1).
    # Their Re was 1.1e4–2.3e6; ours is much lower (see Re below).
    # Supercritical 2:1 rectangle was "about 0.4" — we are not in that Re range.
    st_rect = 0.20
    st_band = (0.16, 0.24)  # "close to 0.2" band we use for a sensitivity check
    # Roshko TN 3169 circular is also ~0.2 at high Re; we do *not* rely on the
    # circular value alone. Flat-plate (normal) in TN 3169 is bluffer / lower St;
    # our strut is an elongated rectangle, not a normal flat plate.

    def pack(u, label):
        re = u * STRUT_THICK_M / NU
        f = f_shed(st_rect, u, STRUT_THICK_M)
        f_lo = f_shed(st_band[0], u, STRUT_THICK_M)
        f_hi = f_shed(st_band[1], u, STRUT_THICK_M)
        return {
            "label": label, "U_mps": u, "Re_t": re,
            "f_st0.20_hz": f, "f_st0.16_hz": f_lo, "f_st0.24_hz": f_hi,
        }

    speeds = [
        pack(uz, "case_hose_mean_exit_Uz"),
        pack(uspeed, "case_hose_|U|_62pct_swirl_KE"),
        pack(u_free_ax, "free_air_Uz_scaled_by_CFM"),
        pack(u_free_spd, "free_air_|U|_62pct_swirl_KE"),
    ]

    def flags(f, rpm, n_blades, n_harm=4):
        bpf = n_blades * rpm / 60.0
        hits = []
        for k in range(1, n_harm + 1):
            fk = k * bpf
            hits.append({
                "k": k, "f_hz": fk,
                "rel_err": (f - fk) / fk,
                "within_10pct": near(f, fk, 0.10),
            })
        return {"bpf_hz": bpf, "harmonics": hits, "any_hit": any(h["within_10pct"] for h in hits)}

    cases = []
    for sp in speeds:
        for n_blades, rpm, name in [
            (9, 2000, "stock_9x2000"),
            (9, 1500, "stock_9x1500"),
            (7, 2000, "uneven_style_7x2000"),
            (9, 1800, "stock_9x1800"),
        ]:
            cases.append({
                "speed": sp["label"], "U": sp["U_mps"], "f_shed_hz": sp["f_st0.20_hz"],
                "fan": name, **flags(sp["f_st0.20_hz"], rpm, n_blades),
            })

    out = {
        "sources": {
            "geometry": "fansim/cfd/frame.py STRUT_THICK_MM=2.4, STRUT_DEPTH_MM=8.0",
            "U": "docs/validation/audits/2026-10-10-flow-report-checks.md mean exit Uz +2.475 m/s (Stock, case hose, no new CFD); swirl 62% of exit KE, same audit",
            "St": "NACA TN 3038 Delany & Sorensen 1953 (NTRS 19930083675), Public Use Permitted; rectangular St close to 0.2 at subcritical Re. Roshko NACA TN 3169 (NTRS 19930083869) Public Use Permitted supplies the f=St U/t framework (circular / wedge / flat plate, not a 3:1 rectangle).",
        },
        "aspect_ratio_streamwise": ar,
        "speeds": speeds,
        "st_used": st_rect,
        "cases": cases,
        "elapsed_s": time.perf_counter() - t0,
    }
    Path(__file__).with_name("out.json").write_text(json.dumps(out, indent=2) + "\n")
    # compact
    print(json.dumps({
        "aspect": ar,
        "speeds": speeds,
        "hits": [
            {k: c[k] for k in ("speed", "U", "f_shed_hz", "fan", "bpf_hz", "any_hit")}
            | {"closest": min(c["harmonics"], key=lambda h: abs(h["rel_err"]))}
            for c in cases
        ],
        "elapsed_s": out["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
