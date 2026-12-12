"""Lead 93: measure A before the strip. No purchase. Old CSV headers stay put."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "scripts"))

from rig_logger import append_row, parse_line  # noqa: E402
from validation.ingest import MeasuredPoint, load_measurements  # noqa: E402


def test_docs_say_measure_before_strip():
    plan = (PROJECT / "docs" / "validation" / "first_print_measure_plan.md").read_text(encoding="utf-8")
    north = (PROJECT / "docs" / "validation" / "north-star-staged.md").read_text(encoding="utf-8")
    rig = (PROJECT / "validation" / "rig.md").read_text(encoding="utf-8")
    for text in (plan, north, rig):
        assert "before" in text.lower() or "first" in text.lower()
        assert "does not go back" in text or "do not go back" in text or "does not go back on" in text
    bom = (PROJECT / "validation" / "hardware_bom.csv").read_text(encoding="utf-8")
    assert "3b," in bom
    assert "not a checkout" in bom
    assert "not purchased" in bom


def test_blank_fan_unit_does_not_change_cfm():
    point = MeasuredPoint(rpm=2000, cfm=60.2, fan_unit="")
    assert point.cfm == 60.2 and point.fan_unit == ""


def test_existing_header_is_kept(tmp_path, capsys):
    path = tmp_path / "legacy.csv"
    path.write_text("rpm,cfm\n2000,60\n", encoding="utf-8")
    row = parse_line("rpm=2000,cfm=61,unit=A")
    append_row(path, row)
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["rpm", "cfm"]
    assert rows[1] == ["2000", "60"]
    assert rows[2][0] == "2000" and rows[2][1] == "61"
    assert "fan_unit" not in rows[0]
    err = capsys.readouterr().err
    assert "dropped" in err
    loaded = load_measurements(path)
    assert loaded[0].cfm == 60.0 and loaded[0].fan_unit == ""
    assert loaded[1].cfm == 61.0 and loaded[1].fan_unit == ""
