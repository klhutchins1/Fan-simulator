"""Lead #79 tongue-gap badge. No CFD."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from fansim.volute.optimize import _CLEARANCE, _R_TIP, _TONGUE_CLEAR, run_volute_study
from fansim.volute.tongue_gap import (
    badge_line,
    fillet_over_d2,
    floor_rejects,
    t_over_d2,
    tongue_gap_stamps,
    verdict,
)
from fansim.volute.geometry import VoluteParams


def _p(**kw):
    base = dict(volute_clearance_mm=3.0, tongue_tip_clearance_mm=1.0,
                r_tip_mm=50.0, tongue_fillet_mm=1.5)
    base.update(kw)
    return SimpleNamespace(**base)


def test_default_gap_is_0_040_green():
    p = VoluteParams()
    assert t_over_d2(p) == pytest.approx(0.040)
    stamps = tongue_gap_stamps(p)
    assert stamps["tongue_gap_verdict"] == "green"
    assert stamps["tongue_gap_calibrated"] is False
    assert fillet_over_d2(p) == pytest.approx(0.015)


def test_search_corners_match_the_issue():
    lo = (_CLEARANCE[0] + _TONGUE_CLEAR[0]) / (2.0 * _R_TIP[1])
    hi = (_CLEARANCE[1] + _TONGUE_CLEAR[1]) / (2.0 * _R_TIP[0])
    assert lo == pytest.approx(0.0125)
    assert hi == pytest.approx(0.1714, abs=1e-4)
    assert verdict(lo) == "red"
    assert verdict(hi) == "wide"


def test_bands():
    assert verdict(0.0199) == "red"
    assert verdict(0.02) == "amber"
    assert verdict(0.0349) == "amber"
    assert verdict(0.035) == "green"
    assert verdict(0.10) == "green"
    assert verdict(0.1001) == "wide"


def test_floor_is_off_and_wide_is_not_rejected():
    assert floor_rejects(0.0125, None) is False
    assert floor_rejects(0.17, None) is False
    assert floor_rejects(0.17, 0.03) is False
    assert floor_rejects(0.029, 0.03) is True
    assert floor_rejects(0.03, 0.03) is False


def test_default_study_does_not_drop_trials_for_tongue_gap():
    study, _ = run_volute_study(n_trials=3, seed=0)
    assert study.trials
    assert all(t.user_attrs.get("reason") != "tongue gap below t/D2 floor" for t in study.trials)
    assert all("t_over_d2" in t.user_attrs for t in study.trials if t.values is not None)


def test_badge_line_names_the_ratio():
    text = badge_line(_p())
    assert "0.040" in text
    assert "green" in text


def test_evaluate_keeps_infeasible_noise():
    from pathlib import Path
    src = Path("fansim/volute/evaluate.py").read_text(encoding="utf-8")
    assert "noise_swl=INFEASIBLE_NOISE" in src
    assert "tongue_gap_stamps" in src
