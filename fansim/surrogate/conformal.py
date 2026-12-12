"""Leave-one-out conformal calibration of the surrogate's sigma (research lead #90).

Math only, in-tree (numpy). No MAPIE dependency and no MAPIE code.

Score (normalised residual) for a left-out CFD-labelled design i, with the surrogate
refit on the other n-1 designs:
    two-sided : s_i = |y_i - mu_-i| / sigma_-i
    upper     : s_i = (y_i - mu_-i) / sigma_-i      (for the one-sided rule mu + k*sigma >= y)

Finite-sample level: k is the ceil((n+1) * (1 - alpha))-th smallest score. If that
position is > n (n < 9 at alpha = 0.10) no finite k reaches the target coverage and
the caller falls back to the current k = 1 with a warning.

Opt-in: nothing calls this module unless FANSIM_SURROGATE_CONFORMAL is truthy.
Papers (cite only, arXiv non-exclusive licence): arXiv:1604.04173 (split conformal),
arXiv:1905.02928 (jackknife+), arXiv:2107.07511 (normalised scores).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

import numpy as np

ENV_CONFORMAL = "FANSIM_SURROGATE_CONFORMAL"
DEFAULT_ALPHA = 0.10
DEFAULT_KAPPA = 1.0
# A left-out sigma below this fraction of the typical (median) left-out sigma is
# treated as degenerate (e.g. a duplicate feature vector left in the training set).
DEGENERATE_SIGMA_FRAC = 1e-3
_DUP_DECIMALS = 9


def conformal_enabled(environ: dict[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    return str(env.get(ENV_CONFORMAL, "")).strip().lower() in {"1", "true", "yes", "on"}


def quantile_position(n: int, alpha: float = DEFAULT_ALPHA) -> int:
    """1-based position ceil((n + 1) * (1 - alpha)) among n sorted scores."""
    if n < 0:
        raise ValueError("n must be >= 0")
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    raw = (n + 1) * (1.0 - alpha)
    return int(math.ceil(raw - 1e-9))


def min_n_for_finite_k(alpha: float = DEFAULT_ALPHA) -> int:
    """Smallest n with ceil((n + 1)(1 - alpha)) <= n. 9 for alpha = 0.10."""
    n = 1
    while quantile_position(n, alpha) > n:
        n += 1
        if n > 100000:  # pragma: no cover
            raise RuntimeError("no finite n")
    return n


def conformal_quantile(scores, alpha: float = DEFAULT_ALPHA) -> float:
    """The ceil((n+1)(1-alpha))-th smallest score, or +inf when that exceeds n."""
    s = np.sort(np.asarray(scores, float).ravel())
    n = len(s)
    if n == 0:
        return math.inf
    pos = quantile_position(n, alpha)
    if pos > n:
        return math.inf
    return float(s[pos - 1])


def dedupe_rows(X, y) -> tuple[np.ndarray, np.ndarray, list[list[int]]]:
    """Merge rows with identical feature vectors (y averaged). Returns groups of row ids."""
    X = np.atleast_2d(np.asarray(X, float))
    y = np.asarray(y, float).ravel()
    groups: dict[tuple, list[int]] = {}
    for i in range(len(y)):
        key = tuple(np.round(X[i], _DUP_DECIMALS))
        groups.setdefault(key, []).append(i)
    Xu = np.vstack([X[v[0]] for v in groups.values()])
    yu = np.array([float(np.mean(y[v])) for v in groups.values()])
    return Xu, yu, list(groups.values())


def loo_mu_sigma(X, y, model_factory=None) -> tuple[np.ndarray, np.ndarray]:
    """Leave-one-out (mu, sigma) at each row, refitting the model on the other n-1 rows."""
    if model_factory is None:
        from fansim.surrogate.gp import GaussianProcess
        model_factory = GaussianProcess
    X = np.atleast_2d(np.asarray(X, float))
    y = np.asarray(y, float).ravel()
    n = len(y)
    mus = np.full(n, np.nan)
    sgs = np.full(n, np.nan)
    for i in range(n):
        m = np.ones(n, dtype=bool)
        m[i] = False
        if m.sum() < 2:
            continue
        model = model_factory().fit(X[m], y[m])
        pred = model.predict(X[i:i + 1], return_std=True)
        if not isinstance(pred, tuple):
            mus[i] = float(np.ravel(pred)[0])
            sgs[i] = 0.0
            continue
        mu, sg = pred
        mus[i] = float(np.ravel(mu)[0])
        sgs[i] = float(np.ravel(sg)[0])
    return mus, sgs


@dataclass
class ConformalCalibration:
    n_rows: int                      # CFD-labelled rows supplied
    n: int                           # calibration units after merging duplicate features
    alpha: float
    sided: str                       # "upper" (skip rule) or "two"
    k: float                         # multiplier used (DEFAULT_KAPPA when fallback)
    k_raw: float                     # conformal quantile before fallback (may be inf)
    fallback: bool
    reason: str
    quantile_pos: int
    covered_at_1: int                # calibration points with score <= 1
    covered_at_k: int
    duplicate_groups: list = field(default_factory=list)
    degenerate: int = 0
    warnings: list = field(default_factory=list)
    scores: list = field(default_factory=list)

    def readout(self) -> str:
        """Info-only one-liner (cockpit / log). Never changes a decision by itself."""
        tgt = f"{(1.0 - self.alpha) * 100.0:.0f}%"
        side = "mu+k*sigma>=y" if self.sided == "upper" else "|y-mu|<=k*sigma"
        base = (f"surrogate sigma check ({side}): mu+-1sigma-style k=1 covered "
                f"{self.covered_at_1}/{self.n} past CFD labels")
        if self.fallback:
            return base + f"; {tgt} k not usable ({self.reason}); keeping k=1"
        return (base + f"; {tgt} conformal k={self.k:.2f} (n={self.n}, "
                f"quantile {self.quantile_pos}/{self.n})")


def loo_conformal_kappa(
    X,
    y,
    *,
    alpha: float = DEFAULT_ALPHA,
    sided: str = "upper",
    model_factory=None,
    dedupe: bool = True,
) -> ConformalCalibration:
    """Jackknife-style LOO conformal multiplier for mu + k*sigma.

    sided="upper": score (y - mu)/sigma, matches the one-sided skip rule mu + k*sigma < floor.
    sided="two":   score |y - mu|/sigma (symmetric band).
    Falls back to k = 1 (with a warning) when n is too small for a finite quantile or when
    a left-out sigma is degenerate.
    """
    if sided not in {"upper", "two"}:
        raise ValueError("sided must be 'upper' or 'two'")
    X = np.atleast_2d(np.asarray(X, float))
    y = np.asarray(y, float).ravel()
    n_rows = len(y)
    warns: list[str] = []
    dup_groups: list = []
    if dedupe:
        X, y, groups = dedupe_rows(X, y)
        dup_groups = [g for g in groups if len(g) > 1]
        if dup_groups:
            warns.append(
                f"{sum(len(g) for g in dup_groups)} rows share identical surrogate features "
                f"in {len(dup_groups)} group(s); merged (y averaged) -> n={len(y)}")
    n = len(y)
    mu, sg = loo_mu_sigma(X, y, model_factory=model_factory)
    finite = np.isfinite(sg)
    med = float(np.median(sg[finite & (sg > 0)])) if np.any(finite & (sg > 0)) else 0.0
    degen_mask = ~finite | (sg <= DEGENERATE_SIGMA_FRAC * med) | (sg <= 0)
    degenerate = int(degen_mask.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        resid = (y - mu) if sided == "upper" else np.abs(y - mu)
        scores = resid / sg
    scores = np.where(degen_mask, np.inf if sided == "two" else np.where(resid > 0, np.inf, -np.inf), scores)
    pos = quantile_position(n, alpha) if n > 0 else 1
    k_raw = conformal_quantile(scores, alpha)
    covered_1 = int(np.sum(scores <= 1.0))
    fallback = False
    reason = ""
    if n == 0 or pos > n or not math.isfinite(k_raw):
        fallback = True
        reason = (f"n={n} < {min_n_for_finite_k(alpha)}: quantile position {pos} > n, "
                  f"no finite {(1 - alpha) * 100:.0f}% k") if n == 0 or pos > n else \
                 "degenerate left-out sigma (duplicate features?) makes the quantile infinite"
    elif degenerate:
        fallback = True
        reason = f"{degenerate} left-out sigma degenerate"
    k = DEFAULT_KAPPA if fallback else k_raw
    if fallback:
        warns.append(f"conformal calibration fell back to k=1: {reason}")
    covered_k = int(np.sum(scores <= k))
    return ConformalCalibration(
        n_rows=n_rows, n=n, alpha=float(alpha), sided=sided, k=float(k), k_raw=float(k_raw),
        fallback=fallback, reason=reason, quantile_pos=pos, covered_at_1=covered_1,
        covered_at_k=covered_k, duplicate_groups=dup_groups, degenerate=degenerate,
        warnings=warns, scores=[float(s) for s in scores],
    )
