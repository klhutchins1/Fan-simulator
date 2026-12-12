"""Analytic tests for CROR rotor–rotor interaction tones (no CFD, no cadquery)."""

from __future__ import annotations

import pytest

from fansim.cror.interaction import (
    first_jp_zero,
    interaction_report,
    interaction_tones,
    is_loud_low_order_pair,
)


def test_bessel_cuton_zeros():
    assert first_jp_zero(1) == pytest.approx(1.84118, rel=1e-5)
    assert first_jp_zero(2) == pytest.approx(3.05424, rel=1e-5)


def test_default_7_9_is_quiet():
    r = interaction_report(7, 9, 3900.0, 3900.0)
    assert r.verdict == "quiet"
    assert r.min_abs_m == 2
    assert r.max_radiation == pytest.approx(0.136, abs=0.002)
    assert "drop" not in r.reason.lower()
    assert not is_loud_low_order_pair(7, 9)


def test_equal_counts_are_loud():
    for n in (6, 7, 8, 9):
        r = interaction_report(n, n, 3900.0, 3900.0)
        assert r.verdict == "loud"
        assert r.min_abs_m == 0
        # First interaction is a plane-wave m=0 at 2 * n * rev/s.
        first = [t for t in r.tones if t.n1 == 1 and t.n2 == 1]
        assert first and first[0].mode_m == 0 and first[0].cut_on
        assert is_loud_low_order_pair(n, n)


def test_five_ten_is_loud_m0_at_second_front():
    r = interaction_report(5, 10, 3900.0, 3900.0)
    assert r.verdict == "loud"
    assert r.min_abs_m == 0
    hits = [t for t in r.tones if t.mode_m == 0]
    assert any(t.n1 == 2 and t.n2 == 1 for t in hits)
    assert is_loud_low_order_pair(5, 10)


def test_five_seven_and_five_eight_are_watch_not_loud():
    """Unweighted max-J looks loud; the |m|=1 tone is a high-order (3x/2x) harmonic."""
    for pair in ((5, 7), (5, 8), (7, 5)):
        r = interaction_report(*pair, 3900.0, 3900.0)
        assert r.verdict == "watch", (pair, r.reason)
        assert r.min_abs_m == 1
        assert r.max_radiation == pytest.approx(0.57, abs=0.02)
        lows = [t for t in r.tones if abs(t.mode_m) <= 1]
        assert lows and all(t.n1 * t.n2 >= 3 for t in lows)
        assert not is_loud_low_order_pair(*pair)


def test_six_eleven_is_loud_low_order_single_lobe():
    r = interaction_report(6, 11, 3900.0, 3900.0)
    assert r.verdict == "loud"
    lows = [t for t in r.tones if abs(t.mode_m) <= 1 and t.n1 * t.n2 <= 2]
    assert any(t.n1 == 2 and t.n2 == 1 and abs(t.mode_m) == 1 for t in lows)
    assert is_loud_low_order_pair(6, 11)


def test_quiet_pairs_seven_ten_eight_eleven():
    for pair in ((7, 10), (8, 11), (7, 11)):
        r = interaction_report(*pair, 3900.0, 3900.0)
        assert r.verdict == "quiet", (pair, r.verdict, r.min_abs_m, r.reason)
        assert r.min_abs_m >= 3
        assert not is_loud_low_order_pair(*pair)


def test_mode_and_frequency_formulas():
    # 7/7 at 3900 rpm, (1,1): f = (7+7)*65 = 910 Hz, m = 0
    tones = interaction_tones(7, 7, 3900.0, 3900.0)
    t11 = next(t for t in tones if t.n1 == 1 and t.n2 == 1)
    assert t11.freq_hz == pytest.approx(910.0, abs=0.6)
    assert t11.mode_m == 0
    # 5/7 (3,2): m = 15-14 = 1, f = (15+14)*65 = 1885 Hz
    tones = interaction_tones(5, 7, 3900.0, 3900.0)
    t32 = next(t for t in tones if t.n1 == 3 and t.n2 == 2)
    assert t32.mode_m == 1
    assert t32.freq_hz == pytest.approx(1885.0, abs=0.6)


def test_penalty_not_a_hard_number_for_quiet_default():
    quiet = interaction_report(7, 9, 3900.0, 3900.0).penalty_db
    loud = interaction_report(7, 7, 3900.0, 3900.0).penalty_db
    assert quiet < 0.2
    assert loud > quiet
