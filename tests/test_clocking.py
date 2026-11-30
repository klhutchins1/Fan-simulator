"""MRF clocking bookkeeping (no CFD, no Docker)."""

from __future__ import annotations

from fansim.cfd.clocking import (
    CLOCKING_WARN_BLADES,
    clocking_warning,
    finalist_positions_deg,
    strut_clocking,
)


def test_four_strut_bookkeeping_5_to_11():
    rows = {b: strut_clocking(b) for b in range(5, 12)}
    assert rows[9]["m"] == 4 and rows[9]["band"] == "immune" and rows[9]["P_deg"] == 10.0
    assert rows[8]["m"] == 1 and rows[8]["band"] == "worst" and rows[8]["P_deg"] == 45.0
    assert rows[6]["m"] == 2 and rows[6]["band"] == "between" and rows[6]["P_deg"] == 30.0
    assert rows[10]["m"] == 2 and rows[10]["band"] == "between" and rows[10]["P_deg"] == 18.0
    for b in (5, 7, 11):
        assert rows[b]["m"] == 4 and rows[b]["band"] == "immune"
    assert CLOCKING_WARN_BLADES == frozenset({6, 8, 10})


def test_assess_warning_only_for_6_8_10():
    for b in (5, 7, 9, 11):
        assert clocking_warning(b) is None
    for b in (6, 8, 10):
        w = clocking_warning(b)
        assert w and "Clocking:" in w and "finalist" in w
    assert "worst" in clocking_warning(8).lower()


def test_finalist_three_positions_cover_one_repeat():
    pos = finalist_positions_deg(8)
    assert pos == [0.0, 15.0, 30.0]
    assert finalist_positions_deg(9) == [0.0, 10.0 / 3.0, 20.0 / 3.0]
