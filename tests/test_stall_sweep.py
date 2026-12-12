"""Lead 85: hand-entered stall sweep. No hard-coded scout openings."""

from __future__ import annotations

from pathlib import Path

from fansim.validation.stall_sweep import OnsetRange, compare_onsets, noise_jump_trusted
from validation.ingest import MeasuredPoint, load_measurements

SRC = Path(__file__).resolve().parents[1] / "fansim" / "validation" / "stall_sweep.py"


def test_overlap_is_inconclusive():
    assert "inconclusive" in compare_onsets(OnsetRange(0.30, 0.40), OnsetRange(0.35, 0.45))
    assert compare_onsets(OnsetRange(0.20, 0.30), OnsetRange(0.40, 0.50)) == "printed stalled first"


def test_source_does_not_hardcode_scout_openings():
    text = SRC.read_text(encoding="utf-8")
    assert "0.18" not in text
    assert "0.25" not in text


def test_phone_jump_needs_a_clear_margin():
    assert noise_jump_trusted(40.0, 38.0, 3.0) == "trust the tufts"
    assert noise_jump_trusted(50.0, 38.0, 3.0) == "jump"
    assert noise_jump_trusted(50.0, 38.0, 1.0) == "no jump"


def test_old_csv_still_loads(tmp_path):
    path = tmp_path / "old.csv"
    path.write_text("rpm,cfm\n2000,60.2\n", encoding="utf-8")
    pts = load_measurements(path)
    assert pts[0].cfm == 60.2
    assert pts[0].fan_unit == ""
    assert pts[0].card_open_frac is None
    assert pts[0].tuft_state == ""
    blank = MeasuredPoint(rpm=2000, cfm=60.2)
    assert blank.fan_unit == "" and blank.cfm == 60.2
