"""Goal-conflict report for a multi-objective fan study (opt-in).

Restates Brockhoff & Zitzler (2009), Evolutionary Computation 17(2):135–166
(ETH author copy opened 2026-11-20; MIT Press, no CC licence found — cited,
not copied; no pymoo / moocore). All objectives are treated as maximize.

The δ-error of dropping a subset of goals is the worst hidden-objective loss
over pairs: if design i is at least as good as j on the *kept* goals, how much
better can j be on a hidden goal? That additive bound is the paper's δ
(Definition 4 / the surrounding discussion). Units are whatever the columns
use (here CFM and efficiency percentage points); the paper assumes comparable
scales, which these mixed units are not — the number is still a useful
worst-pair warning, not a reason to delete a goal.
"""

from __future__ import annotations

import math
from itertools import combinations
from typing import Iterable, Sequence

import numpy as np

# BEM shut-off / peak static pressure lives on the stalled low-flow branch
# (lead #62: shaft work is through-flow Euler work only; Stock BEM shut-off
# is ~39 Pa vs the 22.9 Pa datasheet). Opt-in only; not a clean second goal.
SHUTOFF_OBJECTIVE_CAVEAT = (
    "BEM shut-off / peak static pressure is an opt-in extra goal, not a clean "
    "second objective: it sits on the stalled low-flow branch (lead #62), and "
    "Stock BEM shut-off is ~39 Pa against the 22.9 Pa datasheet. It is a BEM "
    "figure even when the other objectives come from CFD."
)


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Spearman rank correlation with average ranks for ties."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    def ranks(x):
        order = np.argsort(x, kind="mergesort")
        r = np.empty(x.size, dtype=float)
        # average ranks for ties
        i = 0
        while i < x.size:
            j = i
            while j + 1 < x.size and x[order[j + 1]] == x[order[i]]:
                j += 1
            avg = 0.5 * (i + j) + 1.0
            r[order[i:j + 1]] = avg
            i = j + 1
        return r
    ra, rb = ranks(a), ranks(b)
    ra -= ra.mean()
    rb -= rb.mean()
    den = math.sqrt(float(np.dot(ra, ra) * np.dot(rb, rb)))
    return 0.0 if den == 0.0 else float(np.dot(ra, rb) / den)


def spearman_matrix(values: np.ndarray, names: Sequence[str]) -> dict[str, dict[str, float]]:
    values = np.asarray(values, dtype=float)
    out: dict[str, dict[str, float]] = {}
    for i, ni in enumerate(names):
        out[ni] = {nj: spearman(values[:, i], values[:, j]) for j, nj in enumerate(names)}
    return out


def delta_error(values: np.ndarray, keep: Sequence[int], hidden: Sequence[int]) -> float:
    """Worst hidden-objective loss if only ``keep`` columns are used (maximize)."""
    A = np.asarray(values, dtype=float)
    keep_i = list(keep)
    hid_i = list(hidden)
    if not hid_i or A.shape[0] < 2:
        return 0.0
    i_ge_j = np.all(A[:, None, keep_i] >= A[None, :, keep_i] - 1e-12, axis=2)
    np.fill_diagonal(i_ge_j, False)
    hidden_loss = np.max(A[None, :, hid_i] - A[:, None, hid_i], axis=2)
    vals = hidden_loss[i_ge_j]
    return float(vals.max()) if vals.size else 0.0


def pareto_front_indices(values: np.ndarray) -> np.ndarray:
    """Indices of undominated rows (all columns maximized)."""
    A = np.asarray(values, dtype=float)
    ge = np.all(A[:, None, :] >= A[None, :, :] - 1e-12, axis=2)
    gt = np.any(A[:, None, :] > A[None, :, :] + 1e-12, axis=2)
    dominated = np.any(ge & gt, axis=0)
    return np.where(~dominated)[0]


def conflict_report(
    values: np.ndarray,
    names: Sequence[str],
) -> dict:
    """Rank correlations, δ-error table, and Pareto front size for maximize-goals."""
    A = np.asarray(values, dtype=float)
    names = list(names)
    if A.ndim != 2 or A.shape[1] != len(names):
        raise ValueError(f"values shape {A.shape} does not match names {names}")
    corr = spearman_matrix(A, names)
    front = pareto_front_indices(A)
    table = []
    for r in range(1, len(names)):
        for keep in combinations(range(len(names)), r):
            hidden = [k for k in range(len(names)) if k not in keep]
            table.append({
                "keep": [names[k] for k in keep],
                "hidden": [names[k] for k in hidden],
                "delta": delta_error(A, keep, hidden),
            })
    return {
        "n": int(A.shape[0]),
        "names": names,
        "spearman": corr,
        "delta": table,
        "front_size": int(front.size),
        "front_indices": front.tolist(),
    }


def conflict_sentence(report: dict) -> str:
    """One plain sentence for the Optimize summary / CLI log."""
    names = list(report["names"])
    n = report["n"]
    front = report["front_size"]
    # Highlight pairwise correlations among the first three airflow/efficiency goals if present.
    triples = [nm for nm in ("cfm_free", "cfm_load", "efficiency") if nm in names]
    bits = []
    if len(triples) >= 2:
        rhos = []
        for a, b in combinations(triples, 2):
            rhos.append(report["spearman"][a][b])
        lo, hi = min(rhos), max(rhos)
        bits.append(f"free/load/efficiency rank-correlate {lo:.2f}–{hi:.2f}")
    bits.append(f"Pareto front {front} of {n}")
    if report["delta"]:
        worst = max(report["delta"], key=lambda d: d["delta"])
        bits.append(
            f"worst hidden δ-error {worst['delta']:.1f} "
            f"(keep {', '.join(worst['keep'])}; do not drop a goal on that alone)"
        )
    return "Goal conflict: " + "; ".join(bits) + "."
