"""Independent plate-fin dP check (Simons / Shah-London restated), vs scout demo numbers.

Does not import the scout demo. Air properties match fansim (AMCA rho=1.2, mu=1.81e-5).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

# Shah & London 1978 rectangular-duct series, written in the classic 24× form.
# 24 * (1.3553, 1.9467, 1.7012, 0.9564, 0.2537) = Simons 2003 eq. (10) coefficients.
SHAH_LONDON_A = (1.3553, 1.9467, 1.7012, 0.9564, 0.2537)

RHO = 1.2
MU = 1.81e-5
CFM_PER_M3S = 2118.882

# Scout's illustrative coolers (not measured hardware).
SINKS = {
    "open": dict(W=0.120, N=50, tf=0.4e-3, Hf=0.120, L=0.040),
    "typical": dict(W=0.120, N=60, tf=0.4e-3, Hf=0.120, L=0.050),
    "dense": dict(W=0.120, N=75, tf=0.4e-3, Hf=0.120, L=0.060),
}


def f_re_fd(aspect: float) -> float:
    a = max(float(aspect), 0.0)
    # If the gap is taller than it is wide, flip (series is for 0 < α ≤ 1).
    if a > 1.0:
        a = 1.0 / a
    c1, c2, c3, c4, c5 = SHAH_LONDON_A
    return 24.0 * (1.0 - c1 * a + c2 * a**2 - c3 * a**3 + c4 * a**4 - c5 * a**5)


def heatsink_dp_pa(G_m3s: float, W: float, N: int, tf: float, Hf: float, L: float,
                   rho: float = RHO, mu: float = MU) -> tuple[float, float]:
    """Restated Simons / Culham–Muzychka form. Returns (ΔP_Pa, Re_Dh)."""
    n = int(N)
    if n < 2:
        raise ValueError("need at least two fins to form a channel")
    b = (W - n * tf) / (n - 1)
    if b <= 0.0:
        raise ValueError("fin stack is solid (gap <= 0)")
    dh = 2.0 * b  # Simons: hydraulic diameter is approximately 2b
    sigma = 1.0 - n * tf / W
    kc = 0.42 * (1.0 - sigma**2)
    ke = (1.0 - sigma**2) ** 2
    # Simons eq. (6) uses N_fin in the denominator, not N_fin-1.
    v = G_m3s / (n * b * Hf)
    re = rho * v * dh / mu
    if re <= 0.0:
        return 0.0, 0.0
    lstar = (L / dh) / re
    f_re = f_re_fd(b / Hf)
    f_app = math.sqrt((3.44 / math.sqrt(lstar)) ** 2 + f_re**2) / re
    dp = (kc + 4.0 * f_app * L / dh + ke) * rho * v * v / 2.0
    return dp, re


def fit_ab(geom: dict, cfm_lo=5.0, cfm_hi=60.0, n=12) -> tuple[float, float]:
    cs = np.linspace(cfm_lo, cfm_hi, n)
    d = np.array([heatsink_dp_pa(c / CFM_PER_M3S, **geom)[0] for c in cs])
    A = np.vstack([cs, cs**2]).T
    (a, b), *_ = np.linalg.lstsq(A, d, rcond=None)
    return float(a), float(b)


def hose_pa(c_cfm: float, a: float, b: float) -> float:
    return a * c_cfm + b * c_cfm * c_cfm


def intersect_curve(q, dpf, sys_fn):
    ds = np.array([sys_fn(x) for x in q]) - dpf
    for i in range(len(q) - 1):
        if ds[i] <= 0 < ds[i + 1]:
            t = -ds[i] / (ds[i + 1] - ds[i])
            return float(q[i] + t * (q[i + 1] - q[i])), float(dpf[i] + t * (dpf[i + 1] - dpf[i]))
    return float("nan"), float("nan")


def main() -> None:
    import os, sys
    sys.path = [p for p in sys.path if p not in ("", os.getcwd())]
    sys.path.insert(0, "/workspace/fansim/research_leads59-60_work/stubs")
    sys.path.insert(0, "/workspace/fansim/repo-leads3941")
    import bootstrap  # noqa: F401
    from fansim.geometry.config import load_blade_params
    import fansim.fan_bem as fb

    # Confirm our fRe matches Simons (10) / scout polynomial at a typical aspect.
    lam = 0.002 / 0.120  # typical-tower-ish
    ours = f_re_fd(lam)
    scout_poly = (24 - 32.527 * lam + 46.721 * lam**2 - 40.829 * lam**3
                  + 22.954 * lam**4 - 6.089 * lam**5)
    yaml_path = "/workspace/fansim/repo-leads3941/config/problems/a12x25_reference.yaml"
    p = load_blade_params(yaml_path)
    curve = fb.pq_curve(p, 2000, n_points=40)
    q = np.array([pt.flow_cfm for pt in curve.points])
    dpf = np.array([pt.dp_static_pa for pt in curve.points])

    k_preset = 20.0 / 50.0**2
    qp, pp = intersect_curve(q, dpf, lambda c: k_preset * c * c)

    rows = {}
    for name, g in SINKS.items():
        dp50, re50 = heatsink_dp_pa(50.0 / CFM_PER_M3S, **g)
        a, b = fit_ab(g)
        qo, po = intersect_curve(q, dpf, lambda c, geom=g: heatsink_dp_pa(max(c, 0.1) / CFM_PER_M3S, **geom)[0])
        kk = dp50 / 2500.0
        qk, pk = intersect_curve(q, dpf, lambda c, k=kk: k * c * c)
        lin_share = a * 50.0 / (a * 50.0 + b * 2500.0)
        rows[name] = {
            "dp50_pa": round(dp50, 4),
            "re50": round(re50, 2),
            "a_pa_per_cfm": a,
            "b_pa_per_cfm2": b,
            "linear_share_at_50": lin_share,
            "op_cfm": qo,
            "op_pa": po,
            "kq2_op_cfm": qk,
            "kq2_op_pa": pk,
        }

    scout = {"open": 6.2, "typical": 11.0, "dense": 22.4}
    out = {
        "fRe_check": {"aspect": lam, "shah_london_24x": ours, "simons10_poly": scout_poly,
                      "abs_delta": abs(ours - scout_poly)},
        "stock_bem": {
            "free_cfm": curve.free_delivery_cfm,
            "shutoff_pa": curve.shutoff_dp_pa,
            "preset_20pa_op_cfm": qp,
            "preset_20pa_op_pa": pp,
        },
        "sinks": rows,
        "vs_scout_dp50": {k: {"ours": rows[k]["dp50_pa"], "scout": v,
                              "agree_0p1": abs(rows[k]["dp50_pa"] - v) < 0.15}
                          for k, v in scout.items()},
        "dense_ops": {
            "ours_full": rows["dense"]["op_cfm"],
            "ours_kq2": rows["dense"]["kq2_op_cfm"],
            "scout_full": 35.3,
            "scout_kq2": 38.8,
        },
    }
    dest = Path(__file__).with_name("heatsink_verify.json")
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
