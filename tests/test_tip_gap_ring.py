"""Analytic tip-gap ring + rub leftover (no CFD, no cadquery import of print_export)."""

from __future__ import annotations

from fansim.structural.tip_gap_ring import (
    PQ_GAP_CAPTION,
    format_gap_ring_lines,
    gap_ring_extrema,
    max_gap_mm,
    min_gap_mm,
    rubs_at_rest,
)


def test_uniform_ring_is_the_nominal():
    assert gap_ring_extrema(0.5) == (0.5, 0.5, 0.5)
    assert not rubs_at_rest(0.5)


def test_scout_runout_and_ovality_table():
    mn, mean, mx = gap_ring_extrema(0.5, 0.2, 0.0)
    assert abs(mn - 0.30) < 1e-9 and abs(mean - 0.5) < 1e-9 and abs(mx - 0.70) < 1e-9
    mn, mean, mx = gap_ring_extrema(0.5, 0.2, 0.15)
    assert abs(mn - 0.15) < 1e-9 and abs(mean - 0.5) < 1e-9
    assert abs(mx - 0.6833333333) < 1e-6  # not the naive 0.85
    assert max_gap_mm(0.5, 0.2, 0.15) < 0.80
    assert min_gap_mm(0.5, 0.2, 0.15) == 0.15
    assert not rubs_at_rest(0.5, 0.2, 0.15)
    mn, mean, mx = gap_ring_extrema(0.5, 0.5, 0.0)
    assert abs(mn) < 1e-12 and abs(mx - 1.0) < 1e-9
    assert rubs_at_rest(0.5, 0.5, 0.0)


def test_report_lines_and_caption_mention_feeler_and_three_gaps():
    text = "\n".join(format_gap_ring_lines(0.5, 0.2, 0.15))
    assert "0.15" in text and "0.50" in text and "feeler" in text.lower()
    assert "widest" in PQ_GAP_CAPTION.lower() or "wide" in text.lower()
    assert "defaults 0" in PQ_GAP_CAPTION
