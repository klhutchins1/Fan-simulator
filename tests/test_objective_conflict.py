"""Unit tests for the opt-in objective-conflict report (no pymoo)."""

from __future__ import annotations

import numpy as np
import pytest

from fansim.optimize.objective_conflict import (
    SHUTOFF_OBJECTIVE_CAVEAT,
    conflict_report,
    conflict_sentence,
    delta_error,
    pareto_front_indices,
    spearman,
)


def test_spearman_perfect_and_independent():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert spearman(x, x) == pytest.approx(1.0)
    assert spearman(x, -x) == pytest.approx(-1.0)


def test_delta_and_front_on_tiny_set():
    # Three maximize goals. C is the unique non-dominated best-on-goal-3 design;
    # A is best on 0 and 1; B is in between.
    names = ("cfm_free", "cfm_load", "efficiency")
    A = np.array([
        [10.0, 8.0, 1.0],
        [9.0, 7.5, 5.0],
        [4.0, 3.0, 12.0],
    ])
    front = pareto_front_indices(A)
    assert set(front.tolist()) == {0, 1, 2}
    # Hide efficiency only: A also weakly dominates C on the kept pair, so
    # the worst hidden loss is C's 12 minus A's 1 = 11 (not just A vs B = 4).
    assert delta_error(A, keep=(0, 1), hidden=(2,)) == pytest.approx(11.0)
    rep = conflict_report(A, names)
    assert rep["n"] == 3 and rep["front_size"] == 3
    sent = conflict_sentence(rep)
    assert sent.startswith("Goal conflict:")
    assert "do not drop a goal" in sent
    assert "BEM shut-off" in SHUTOFF_OBJECTIVE_CAVEAT


def test_dominated_point_not_on_front():
    A = np.array([
        [10.0, 10.0, 10.0],
        [1.0, 1.0, 1.0],
    ])
    assert pareto_front_indices(A).tolist() == [0]
