"""Lead #34 prototype: Majjigi & Gliebe 1984 (NASA CR-174849) wake deficit + semiwidth.

Formulas transcribed from the public NTRS PDF (Eqs. 2–4, pp. 16–17) and checked
against the report's worked example (s/c=0.5, CD=0.02 → Wdc/Wo = 0.1663).
We implement the maths; we do not copy figures.
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspace/fansim/repo-leads3436")

OUT = Path("/workspace/fansim/research/proto/lead34")
OUT.mkdir(parents=True, exist_ok=True)

# Eq. 4 numerator slope: OCR of the PDF is messy ("0.. 6J5"); 0.365 reproduces
# the report's worked example (f=0.1663) to <0.1% relative. Denominator 7.65
# and intercept 1.95 are clear in the text.
_EQ4_A = 0.365
_EQ4_B = 1.95
_EQ4_C = 7.65


@dataclass(frozen=True)
class WakeProps:
    s_over_c: float
    cd: float
    deficit: float          # Wdc / Wo  (relative-velocity centerline defect)
    semiwidth_over_S: float  # δ / S, capped at 0.5
    semiwidth_over_c: float  # δ / c from Eq. 3 (uncapped, informational)
    semiwidth_mm: float
    spacing_mm: float
    chord_mm: float
    s_mm: float


def wake_semiwidth_over_spacing(s_over_c: float, cd: float) -> float:
    """Eq. (2): δ/S vs (s/c) Cd^{1/8}. High-solidity form used in the report's program.

    Capped at 0.5 (adjacent-wake merger).
    """
    cd = max(float(cd), 1e-12)
    x = float(s_over_c) * cd ** 0.125
    y = (0.31875 * x + 0.048) / (0.268125 * x + 1.0)
    return float(min(y, 0.5))


def wake_semiwidth_over_chord(s_over_c: float, cd: float) -> float:
    """Eq. (3): δ/c vs (s/c) Cd^{1/8}."""
    cd = max(float(cd), 1e-12)
    x = float(s_over_c) * cd ** 0.125
    return float((0.2375 * x + 0.034125) / (0.357 * x + 1.0))


def wake_centerline_deficit(s_over_c: float, cd: float) -> float:
    """Eq. (4): (Wdc/Wo) / Cd^{1/4} = (0.365 (s/c) + 1.95) / (7.65 (s/c) + 1)."""
    cd = max(float(cd), 1e-12)
    s_c = max(float(s_over_c), 0.0)
    y = (_EQ4_A * s_c + _EQ4_B) / (_EQ4_C * s_c + 1.0)
    return float(y * cd ** 0.25)


def majjigi_wake(
    *,
    s_mm: float,
    chord_mm: float,
    spacing_mm: float,
    cd: float,
) -> WakeProps:
    s_c = float(s_mm) / max(float(chord_mm), 1e-9)
    deficit = wake_centerline_deficit(s_c, cd)
    d_over_S = wake_semiwidth_over_spacing(s_c, cd)
    d_over_c = wake_semiwidth_over_chord(s_c, cd)
    return WakeProps(
        s_over_c=s_c,
        cd=float(cd),
        deficit=deficit,
        semiwidth_over_S=d_over_S,
        semiwidth_over_c=d_over_c,
        semiwidth_mm=d_over_S * float(spacing_mm),
        spacing_mm=float(spacing_mm),
        chord_mm=float(chord_mm),
        s_mm=float(s_mm),
    )


def midspan_geometry(params) -> dict:
    """Mid-station chord, spacing, and a BEM midspan Cd at a mid-curve flow."""
    from fansim.fan_bem import _interp_geometry, _table_polar, RHO_AIR, NU_AIR
    import math as _m

    hub_r = params.hub_radius / 1000.0
    tip_r = params.tip_radius / 1000.0
    r = 0.5 * (hub_r + tip_r)
    chord_fn, stag_fn, camb_fn = _interp_geometry(params)
    rf = 0.5
    c_m = chord_fn(rf) / 1000.0
    beta = _m.radians(stag_fn(rf))
    camb = camb_fn(rf)
    spacing_m = 2.0 * _m.pi * r / max(int(params.n_blades), 1)
    # Representative flow: ~free-air-ish axial ~ 0.4 * tip speed * (annulus/disk) — use
    # Vx such that flow coefficient is moderate (design-ish), not shut-off.
    omega = float(params.rpm) * 2.0 * _m.pi / 60.0
    U = omega * r
    Vx = 0.35 * U  # mid-loading operating point
    phi = _m.atan2(Vx, U)
    W = _m.hypot(Vx, U)
    re = W * c_m / NU_AIR
    alpha = beta - phi
    cl, cd = _table_polar(alpha, camb, re)
    return {
        "r_mm": r * 1000.0,
        "chord_mm": c_m * 1000.0,
        "spacing_mm": spacing_m * 1000.0,
        "stagger_deg": math.degrees(beta),
        "camber": camb,
        "U_mps": U,
        "Vx_mps": Vx,
        "W_mps": W,
        "alpha_deg": math.degrees(alpha),
        "cl": cl,
        "cd": cd,
        "Re": re,
        "solidity": c_m / spacing_m,
    }


def strut_tone_from_wake(
    wake: WakeProps,
    *,
    skew_deg: float = 0.0,
    strut_chord_mm: float = 8.0,
    span_mm: float = 33.0,
    U_mps: float,
    bpf_hz: float = 300.0,
    rho: float = 1.2,
    ref_lift: float | None = None,
) -> tuple[float, float]:
    """Absolute-ish dB: lead-30 lift proxy with Majjigi deficit already at station s.

    ``gap_mm=0`` in the lead-30 exponential so we do not decay the deficit twice.
    Returns (level_db, lift). If ref_lift is None, the caller should pass one
    (typically the lift at a stated baseline gap/Cd).
    """
    from fansim.acoustics.strut_gust import _lift_proxy

    lift = _lift_proxy(
        gap_mm=0.0,
        skew_deg=skew_deg,
        strut_chord_mm=strut_chord_mm,
        span_mm=span_mm,
        U_mps=U_mps,
        bpf_hz=bpf_hz,
        w0_over_U=wake.deficit,
        wake_width_mm=max(wake.semiwidth_mm, 1e-6),
        rho=rho,
    )
    if ref_lift is None:
        return float("nan"), lift
    if lift <= 0 or ref_lift <= 0:
        return float("-inf"), lift
    return 20.0 * math.log10(lift / ref_lift), lift


def main() -> None:
    from fansim.optimize.search_space import blade_from_flat, stock_blade_flat

    t0 = time.perf_counter()
    # --- report worked example ---
    f_ex = wake_centerline_deficit(0.5, 0.02)
    example = {"s_over_c": 0.5, "cd": 0.02, "Wdc_over_Wo": f_ex, "report": 0.1663,
               "rel_err": abs(f_ex - 0.1663) / 0.1663}

    params = blade_from_flat(stock_blade_flat("a12x25"))
    geo = midspan_geometry(params)

    # Streamwise s from an axial gap: s = gap / sin(stagger from tangential).
    # Stagger is from the tangential plane, so the axial component is sin(beta).
    sin_ax = max(math.sin(math.radians(geo["stagger_deg"])), 0.2)

    def s_from_gap(gap_mm: float) -> float:
        return float(gap_mm) / sin_ax

    # Baseline: 0.5 mm axial gap, Stock midspan Cd
    gaps = [0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0]
    cds = [0.5 * geo["cd"], geo["cd"], 1.5 * geo["cd"], 2.0 * geo["cd"]]

    base_wake = majjigi_wake(
        s_mm=s_from_gap(0.5), chord_mm=geo["chord_mm"],
        spacing_mm=geo["spacing_mm"], cd=geo["cd"],
    )
    _, ref_lift = strut_tone_from_wake(base_wake, U_mps=geo["U_mps"], ref_lift=1.0)
    # use that lift as the reference (0 dB at 0.5 mm, Stock Cd)
    ref_lift = _lift_at(base_wake, geo["U_mps"])

    gap_rows = []
    for g in gaps:
        w = majjigi_wake(
            s_mm=s_from_gap(g), chord_mm=geo["chord_mm"],
            spacing_mm=geo["spacing_mm"], cd=geo["cd"],
        )
        db, lift = strut_tone_from_wake(w, U_mps=geo["U_mps"], ref_lift=ref_lift)
        gap_rows.append({"gap_mm": g, "s_mm": w.s_mm, **asdict(w), "tone_db": db, "lift": lift})

    load_rows = []
    for cd in cds:
        w = majjigi_wake(
            s_mm=s_from_gap(2.0), chord_mm=geo["chord_mm"],
            spacing_mm=geo["spacing_mm"], cd=cd,
        )
        db, lift = strut_tone_from_wake(w, U_mps=geo["U_mps"], ref_lift=ref_lift)
        load_rows.append({"cd": cd, "cd_over_stock": cd / geo["cd"], **asdict(w),
                          "tone_db": db, "lift": lift})

    # Trend checks
    dbs = [r["tone_db"] for r in gap_rows]
    gap_monotone = all(dbs[i] >= dbs[i + 1] - 1e-9 for i in range(len(dbs) - 1))
    loads = [r["tone_db"] for r in load_rows]
    load_monotone = all(loads[i] <= loads[i + 1] + 1e-9 for i in range(len(loads) - 1))
    # deficit decays / width grows with s
    defs = [r["deficit"] for r in gap_rows]
    widths = [r["semiwidth_mm"] for r in gap_rows]
    deficit_decays = all(defs[i] >= defs[i + 1] - 1e-12 for i in range(len(defs) - 1))
    width_grows = all(widths[i] <= widths[i + 1] + 1e-12 for i in range(len(widths) - 1))

    db_per_mm = (gap_rows[-1]["tone_db"] - gap_rows[0]["tone_db"]) / (
        gap_rows[-1]["gap_mm"] - gap_rows[0]["gap_mm"]
    )

    out = {
        "license": "NASA CR-174849, NTRS 19850018357; Distribution Limits Public; "
                   "Work of the US Gov. Public Use Permitted (NTRS page re-checked 2026-11-11).",
        "example_eq4": example,
        "stock_midspan": geo,
        "s_from_axial_gap": "s = gap / sin(midspan stagger); stagger is from tangential",
        "sin_axial": sin_ax,
        "baseline_ref": "0 dB = Majjigi wake at 0.5 mm axial gap, Stock midspan Cd, lead-30 lift proxy (no second exponential decay)",
        "gap_sweep": gap_rows,
        "loading_sweep_at_2mm_gap": load_rows,
        "checks": {
            "eq4_rel_err_vs_report": example["rel_err"],
            "deficit_decays_with_s": deficit_decays,
            "semiwidth_grows_with_s": width_grows,
            "larger_gap_quieter_or_equal": gap_monotone,
            "higher_cd_louder_or_equal": load_monotone,
        },
        "db_per_mm_gap_0.5_to_8": db_per_mm,
        "cfd_spanwise_compare": "no boxed spanwise wake traces found (spanwise.py writes PNGs after a CFD case; no spanwise.json / velocity dump on the box). Not a fail.",
        "caveat": "Correlations fitted to larger, faster research rotors (higher Re). Report's intended rotor-stator spacing is 0.5–5.0 chords; a PC-fan gap of a few mm is s/c << 0.5 (near-wake). Trend is more trustworthy than absolute dB. Tip-vortex and turbulence spectrum parked (M).",
        "runtime_s": time.perf_counter() - t0,
    }
    (OUT / "out.json").write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps(out, indent=2, default=float))


def _lift_at(wake: WakeProps, U_mps: float) -> float:
    from fansim.acoustics.strut_gust import _lift_proxy
    return _lift_proxy(
        gap_mm=0.0, skew_deg=0.0, strut_chord_mm=8.0, span_mm=33.0,
        U_mps=U_mps, bpf_hz=300.0, w0_over_U=wake.deficit,
        wake_width_mm=max(wake.semiwidth_mm, 1e-6), rho=1.2,
    )


if __name__ == "__main__":
    main()
