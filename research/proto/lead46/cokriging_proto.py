#!/usr/bin/env python3
"""Lead 46: two-level co-kriging (Kennedy–O'Hagan / Le Gratiet recursive form).

Math is implemented here on fansim's in-house RBF GP. EmuKit and GPy are
reference only and are not imported. No new dependencies.

Cheap level = a BEM-like function; expensive level = a CFD-like function.
Also reports the in-tree BEM–CFD rank correlation from
docs/validation/audits/bem_vs_cfd_audit4.json (n=7, already in the repo).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
# Prefer a fansim checkout that has fansim/surrogate/gp.py (eeb0e2d or later).
CANDIDATES = [
    Path("/workspace/fansim/repo-leads3941"),
    HERE.parents[3],  # repo root if proto lives at research/proto/lead46
    Path.cwd(),
]
ROOT = next((p for p in CANDIDATES if (p / "fansim" / "surrogate" / "gp.py").is_file()), None)
if ROOT is None:
    sys.exit("need a fansim checkout with fansim/surrogate/gp.py on PYTHONPATH")
sys.path.insert(0, str(ROOT))

from fansim.surrogate.gp import GaussianProcess  # noqa: E402


# In-tree Audit #4 pairs (docs/validation/audits/bem_vs_cfd_audit4.json on eeb0e2d).
# Stock used the complete ring+frame+layers mesh; optimizer rows used the
# optimizer default mesh. Numbers copied from the committed JSON, then
# Spearman is recomputed here.
AUDIT4_PAIRS = [
    # id, bem_cfm, cfd_cfm, mesh
    ("stock_v2", 58.0, 56.5, "complete setup"),
    ("stock_v1", 61.9, 77.4, "complete setup"),
    ("opt_run1_t9000", 57.6, 51.72, "optimizer default mesh"),
    ("opt_run1_t9005", 58.4, 67.201, "optimizer default mesh"),
    ("opt_run1_t9006", 60.7, 52.483, "optimizer default mesh"),
    ("opt_run1_t9008", 61.1, 55.11, "optimizer default mesh"),
    ("opt_run1_t9012", 42.6, 27.42, "optimizer default mesh"),
]


class TwoLevelGP:
    """Recursive co-kriging: y_h(x) ≈ ρ μ_cheap(x) + μ_δ(x).

    1. Fit GP_c to the cheap observations (BEM).
    2. At the expensive locations, residual r = y_exp − ρ μ_c(x_exp).
       ρ is a scalar from least squares of μ_c(x_exp) onto y_exp (no intercept).
    3. Fit GP_δ to those residuals.
    4. Predict ρ μ_c(x) + μ_δ(x). Variances add as ρ² σ_c² + σ_δ²
       (the two GPs are treated as independent, the usual recursive form).
    """

    def __init__(self, rho: float | None = None, **gp_kw):
        self.rho_fixed = rho
        self.gp_kw = gp_kw
        self._fitted = False

    def fit(self, X_cheap, y_cheap, X_exp, y_exp) -> "TwoLevelGP":
        X_c = np.atleast_2d(np.asarray(X_cheap, float))
        y_c = np.asarray(y_cheap, float).ravel()
        X_e = np.atleast_2d(np.asarray(X_exp, float))
        y_e = np.asarray(y_exp, float).ravel()
        if len(y_c) < 2 or len(y_e) < 2:
            raise ValueError("need at least 2 cheap and 2 expensive points")
        self.gp_c = GaussianProcess(**self.gp_kw).fit(X_c, y_c)
        mu_c_e = np.asarray(self.gp_c.predict(X_e), float).ravel()
        denom = float(np.dot(mu_c_e, mu_c_e))
        if self.rho_fixed is not None:
            self.rho = float(self.rho_fixed)
        elif denom <= 1e-18:
            self.rho = 1.0
        else:
            self.rho = float(np.dot(mu_c_e, y_e) / denom)
        resid = y_e - self.rho * mu_c_e
        # A tiny GP on a handful of CFD points: skip length-scale optimization
        # when n_exp is small so the fit stays well-conditioned.
        dkw = dict(self.gp_kw)
        if len(y_e) < 4:
            dkw.setdefault("optimize", False)
        self.gp_d = GaussianProcess(**dkw).fit(X_e, resid)
        self._fitted = True
        return self

    def predict(self, Xstar, return_std: bool = False):
        if not self._fitted:
            raise RuntimeError("call fit() before predict()")
        if return_std:
            mu_c, s_c = self.gp_c.predict(Xstar, return_std=True)
            mu_d, s_d = self.gp_d.predict(Xstar, return_std=True)
            mu = self.rho * mu_c + mu_d
            var = (self.rho ** 2) * (s_c ** 2) + (s_d ** 2)
            return mu, np.sqrt(np.maximum(var, 0.0))
        mu_c = self.gp_c.predict(Xstar)
        mu_d = self.gp_d.predict(Xstar)
        return self.rho * mu_c + mu_d


# Forrester, Sóbester & Keane 2007 multi-fidelity toy (restated):
#   f_h(x) = (6x−2)² sin(12x−4)
#   f_l(x) = 0.5 f_h(x) + 10(x−0.5) − 5
# x in [0, 1]. Cheap = low fidelity, expensive = high fidelity.
def f_high(x):
    x = np.asarray(x, float).ravel()
    return ((6 * x - 2) ** 2) * np.sin(12 * x - 4)


def f_low(x):
    return 0.5 * f_high(x) + 10 * (np.asarray(x, float).ravel() - 0.5) - 5


def rmse(a, b):
    a = np.asarray(a, float).ravel()
    b = np.asarray(b, float).ravel()
    return float(np.sqrt(np.mean((a - b) ** 2)))


def max_abs(a, b):
    return float(np.max(np.abs(np.asarray(a, float) - np.asarray(b, float))))


def top3(ids, vals):
    return {ids[i] for i in sorted(range(len(ids)), key=lambda i: -vals[i])[:3]}


def main():
    t0 = time.perf_counter()
    rng = np.random.default_rng(46)

    # --- Synthetic 1-D Forrester demo (CPU-light) ---
    x_cheap = np.linspace(0.0, 1.0, 11)
    # 4 expensive points, including the ends (a standard small HF set)
    x_exp = np.array([0.0, 0.4, 0.6, 1.0])
    y_cheap = f_low(x_cheap)
    y_exp = f_high(x_exp)
    x_test = np.linspace(0.0, 1.0, 81)
    y_true = f_high(x_test)

    two = TwoLevelGP().fit(x_cheap[:, None], y_cheap, x_exp[:, None], y_exp)
    mu_two = two.predict(x_test[:, None])

    gp_hf = GaussianProcess(optimize=False).fit(x_exp[:, None], y_exp)
    mu_hf = gp_hf.predict(x_test[:, None])

    gp_lf = GaussianProcess().fit(x_cheap[:, None], y_cheap)
    mu_lf = gp_lf.predict(x_test[:, None])

    # Cheap-only compared to the *high-fidelity* truth (shows the bias a
    # BEM-only surrogate would carry).
    synth = {
        "n_cheap": int(len(x_cheap)),
        "n_expensive": int(len(x_exp)),
        "n_test": int(len(x_test)),
        "rho_hat": float(two.rho),
        "rmse_two_level": rmse(mu_two, y_true),
        "rmse_hf_only": rmse(mu_hf, y_true),
        "rmse_cheap_as_high": rmse(mu_lf, y_true),
        "max_abs_two_level": max_abs(mu_two, y_true),
        "max_abs_hf_only": max_abs(mu_hf, y_true),
    }
    synth["rmse_reduction_vs_hf_only_pct"] = (
        100.0 * (synth["rmse_hf_only"] - synth["rmse_two_level"]) / synth["rmse_hf_only"]
        if synth["rmse_hf_only"] else 0.0
    )

    # --- 2-D quadratic: cheap is a scaled, shifted copy of the expensive ---
    def f_h2(X):
        X = np.atleast_2d(X)
        return 2.0 * X[:, 0] ** 2 + 1.5 * X[:, 1] ** 2 + 0.4 * X[:, 0] * X[:, 1]

    def f_c2(X):
        return 0.8 * f_h2(X) + 0.5 * np.atleast_2d(X)[:, 0] - 0.3

    Xc = rng.uniform(0.0, 1.0, size=(24, 2))
    # 6 expensive points on a small grid
    g = np.linspace(0.05, 0.95, 3)
    xx, yy = np.meshgrid(g, g)
    Xe = np.column_stack([xx.ravel(), yy.ravel()])[:6]
    Xt = rng.uniform(0.0, 1.0, size=(80, 2))
    two2 = TwoLevelGP().fit(Xc, f_c2(Xc), Xe, f_h2(Xe))
    hf2 = GaussianProcess(optimize=False).fit(Xe, f_h2(Xe))
    yt = f_h2(Xt)
    two2d = {
        "n_cheap": 24,
        "n_expensive": int(len(Xe)),
        "n_test": int(len(Xt)),
        "rho_hat": float(two2.rho),
        "rmse_two_level": rmse(two2.predict(Xt), yt),
        "rmse_hf_only": rmse(hf2.predict(Xt), yt),
    }
    two2d["rmse_reduction_vs_hf_only_pct"] = (
        100.0 * (two2d["rmse_hf_only"] - two2d["rmse_two_level"]) / two2d["rmse_hf_only"]
        if two2d["rmse_hf_only"] else 0.0
    )

    # --- In-tree BEM vs CFD rank (Audit #4); no new CFD ---
    ids = [r[0] for r in AUDIT4_PAIRS]
    bem = [r[1] for r in AUDIT4_PAIRS]
    cfd = [r[2] for r in AUDIT4_PAIRS]
    rho_all = float(spearmanr(bem, cfd).statistic)
    p_all = float(spearmanr(bem, cfd).pvalue)
    t3_c, t3_b = top3(ids, cfd), top3(ids, bem)
    # drop the large-error outlier opt_run1_t9012 (CFD 27.4 vs BEM 42.6)
    bem6 = [r[1] for r in AUDIT4_PAIRS if r[0] != "opt_run1_t9012"]
    cfd6 = [r[2] for r in AUDIT4_PAIRS if r[0] != "opt_run1_t9012"]
    ids6 = [r[0] for r in AUDIT4_PAIRS if r[0] != "opt_run1_t9012"]
    rho6 = float(spearmanr(bem6, cfd6).statistic)
    p6 = float(spearmanr(bem6, cfd6).pvalue)
    # Official eval_rank PASS: n>=5 and rho>=0.6 (or 0.5<=rho<0.6 and top3 overlap>=2)
    # Applied informally to these existing BEM-vs-CFD numbers (not a re-run of BEM).
    overlap = len(t3_c & t3_b)
    informal = "would_pass_rho_ge_0.6" if (len(ids) >= 5 and rho_all >= 0.6) else (
        "would_pass_alt" if (len(ids) >= 5 and rho_all >= 0.5 and overlap >= 2) else "would_fail_or_inconclusive"
    )

    catalog_paths = [
        Path("/workspace/fansim/src/catalog/catalog.db"),
        Path("/workspace/fansim/repo/catalog/catalog.db"),
    ]
    catalog_info = []
    import sqlite3
    for p in catalog_paths:
        if not p.is_file():
            catalog_info.append({"path": str(p), "exists": False})
            continue
        con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        try:
            n = con.execute("SELECT COUNT(*) FROM designs").fetchone()[0]
        except sqlite3.Error as exc:
            n = f"error: {exc}"
        con.close()
        catalog_info.append({"path": str(p), "exists": True, "n_designs": n, "size_bytes": p.stat().st_size})

    elapsed = time.perf_counter() - t0
    out = {
        "lead": 46,
        "elapsed_s": round(elapsed, 3),
        "gp": "fansim.surrogate.gp.GaussianProcess (in-house RBF, no EmuKit/GPy)",
        "synthetic_forrester": synth,
        "synthetic_2d": two2d,
        "audit4_rank": {
            "source": "docs/validation/audits/bem_vs_cfd_audit4.json (committed; numbers recomputed)",
            "n": 7,
            "spearman": rho_all,
            "pvalue": p_all,
            "top3_cfd": sorted(t3_c),
            "top3_bem": sorted(t3_b),
            "top3_overlap": overlap,
            "pairs": [
                {"id": i, "bem_cfm": b, "cfd_cfm": c, "mesh": m}
                for i, b, c, m in AUDIT4_PAIRS
            ],
            "without_t9012": {"n": 6, "spearman": rho6, "pvalue": p6},
            "informal_eval_rank_reading": informal,
            "caveats": [
                "Stock rows used the complete ring+frame+layers mesh; optimizer rows used the optimizer default mesh",
                "These are historical BEM vs CFD CFM pairs, not a fresh eval_rank_vs_cfd.py run (that script also needs axial-force-pressure.diff and a designs.csv with geometry)",
                "Dropping one outlier (t9012) drops Spearman from 0.714 to 0.543",
                "p-value on n=7 is 0.071 (not significant at 0.05)",
                "top-3 overlap is only 1",
            ],
        },
        "catalog": catalog_info,
        "verdict_hint": "blocked pending rank test: encouraging but ambiguous in-tree correlation; official test cannot run on this empty catalog",
    }
    dest = HERE / "out.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    print(f"wrote {dest} in {elapsed:.3f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
