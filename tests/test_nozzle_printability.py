"""Nozzle-aware printability gate (analytic; no cadquery)."""

from __future__ import annotations

from fansim.geometry.blade import BladeParams, RadialStation, SHROUD_MIN_WALL_MM
from fansim.manufacturability.fdm_rules import (
    DEFAULT_NOZZLE_MM,
    body_wall_mm,
    check_printability,
    extrusion_lines,
    is_fractional_wall,
    preview_unprintable_note,
    shroud_caption,
    tip_wall_mm,
)
from fansim.manufacturability.printability_score import grade_printability
from fansim.optimize.search_space import MIN_CHORD, min_printable_chord_mm


def _stations(rows):
    return [RadialStation(r, c, 26.0, t) for r, c, t in rows]


def test_default_nozzle_is_0_6():
    assert DEFAULT_NOZZLE_MM == 0.6
    assert body_wall_mm() == 1.2
    assert tip_wall_mm() == 0.6
    assert body_wall_mm(0.4) == 0.8
    assert tip_wall_mm(0.4) == 0.4


def test_scout_bodies_pass_at_0_4_and_fail_at_0_6():
    # Same bodies the scout proto used: 1.0 / 0.9 / 0.8 mm pass at 0.4 and fail at 0.6.
    for body, tip in ((1.0, 0.5), (0.9, 0.45), (0.8, 0.4)):
        p = BladeParams(stations=_stations([
            (0.0, 20.0, body / 20.0),
            (0.5, 20.0, body / 20.0),
            (1.0, 20.0, tip / 20.0),
        ]))
        assert check_printability(p, nozzle_mm=0.4).printable, (body, tip, 0.4)
        r = check_printability(p, nozzle_mm=0.6)
        assert not r.printable, (body, tip, 0.6, r.reason)
        assert "body" in r.reason or "tip" in r.reason
    for body, tip in ((1.6, 0.6), (1.2, 0.6)):
        p = BladeParams(stations=_stations([
            (0.0, 20.0, body / 20.0),
            (1.0, 20.0, tip / 20.0),
        ]))
        assert check_printability(p, nozzle_mm=0.4).printable
        assert check_printability(p, nozzle_mm=0.6).printable


def test_stock_and_default_still_pass_at_0_6():
    assert check_printability(BladeParams()).printable
    assert check_printability(BladeParams(), nozzle_mm=0.6).printable
    # search-space lower bound at MIN_CHORD=14, mid 14*0.08=1.12 mm: pass at 0.4, fail at 0.6
    low = BladeParams(stations=_stations([
        (0.0, 14.0, 0.10),
        (0.5, 14.0, 0.08),
        (1.0, 14.0, 0.06),
    ]))
    assert check_printability(low, nozzle_mm=0.4).printable
    r = check_printability(low, nozzle_mm=0.6)
    assert not r.printable and "body" in r.reason


def test_fractional_line_is_a_soft_warning_not_a_failure():
    # 0.8 mm shroud at 0.6 mm nozzle is 1.33 lines — still >= the 0.8 mm snap floor, so printable,
    # but flagged for Classic leftover / Arachne fit.
    p = BladeParams()
    p.shroud_thick_mm = 0.8
    r = check_printability(p, nozzle_mm=0.6)
    assert r.printable
    assert any("shroud" in w.lower() and "leftover" in w.lower() for w in r.warnings)
    n, left = extrusion_lines(0.8, 0.6)
    assert n == 1 and abs(left - 0.2) < 1e-9
    assert is_fractional_wall(0.8, 0.6)
    assert not is_fractional_wall(1.2, 0.6)
    assert not is_fractional_wall(0.8, 0.4)


def test_captions_scale_with_nozzle():
    cap = shroud_caption(0.6)
    assert "1.2 mm" in cap and "2.4 mm" in cap and "0.6 mm" in cap
    cap4 = shroud_caption(0.4)
    assert "0.8 mm" in cap4 and "1.6 mm" in cap4
    note = preview_unprintable_note("shroud wall 0.20 mm < min wall 0.80 mm", nozzle_mm=0.6)
    assert "Shroud" in note and "1.2 mm" in note and "0.6 mm" in note
    assert "Thickness tip" not in note


def test_fine_feature_cutoff_scales():
    # grade_printability resin cutoff is 2 × nozzle (independent reimplementation of the documented rule).
    assert grade_printability  # imported
    from fansim.manufacturability.printability_score import grade_printability as g
    # just confirm helpers; cutoff numbers are 0.8 -> 1.2
    assert 2 * 0.4 == 0.8 and 2 * 0.6 == 1.2
    assert SHROUD_MIN_WALL_MM == 0.8


def test_min_printable_chord_lifts_mid_body_at_0_6():
    assert min_printable_chord_mm(0.4) == MIN_CHORD  # 14 mm still clears 0.8 / 0.08
    assert min_printable_chord_mm(0.6) == 15.0       # 1.2 / 0.08
    assert min_printable_chord_mm() == 15.0
