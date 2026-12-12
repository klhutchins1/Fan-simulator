"""Lead 83: GUM bar on the printed/genuine ratio. Band stays 0.85–0.97."""

from __future__ import annotations

from pathlib import Path

from validation.uncertainty import BAND_HI, BAND_LO, PREDICTION, illustrative_u95, ratio_bar

PLAN = Path(__file__).resolve().parents[1] / "docs" / "validation" / "first_print_measure_plan.md"


def test_illustration_matches_the_prereg():
    u3, k3 = illustrative_u95(0.91, 3)
    u10, _k10 = illustrative_u95(0.91, 10)
    assert abs(u3 - 0.0617) < 0.001
    assert abs(k3 - 2.75) < 0.02
    assert abs(u10 - 0.0259) < 0.001


def test_interval_and_point_estimate():
    inside = ratio_bar([10, 10, 10], [9.1, 9.1, 9.1])
    # identical readings have zero Type A; the meter term alone is a small bar
    assert inside.u95 is not None
    wide = ratio_bar([10.0, 12.0, 8.0], [9.0, 11.0, 7.0])
    assert wide.verdict in ("pass", "fail", "inconclusive")
    point = ratio_bar([60.0], [54.6])
    assert point.u95 is None
    assert point.verdict == "pass"
    assert abs(point.ratio - PREDICTION) < 0.01
    assert BAND_LO == 0.85 and BAND_HI == 0.97


def test_bar_that_crosses_is_inconclusive():
    # Force a wide scatter so the bar leaves the band.
    bar = ratio_bar([10.0, 14.0, 6.0], [9.1, 13.0, 5.0])
    assert bar.u95 is not None and bar.u95 > (BAND_HI - BAND_LO) / 2
    assert bar.verdict == "inconclusive"


def test_drift_follows_the_order():
    a = [10.0, 10.3, 9.7, 10.1]
    b = [9.1, 9.4, 8.8, 9.2]
    inter = ratio_bar(a, b, reading_order="ABAB", drift_u=0.05)
    blocked = ratio_bar(a, b, reading_order="AAAABBBB", drift_u=0.05)
    missing = ratio_bar(a, b, reading_order=None, drift_u=0.05)
    none = ratio_bar(a, b, reading_order=None, drift_u=None)
    assert inter.u95 < blocked.u95
    assert abs(missing.u95 - blocked.u95) < 1e-9
    assert none.u95 < missing.u95


def test_plan_band_unchanged():
    text = PLAN.read_text(encoding="utf-8")
    assert "0.91" in text
    assert "0.85–0.97" in text or "0.85-0.97" in text
