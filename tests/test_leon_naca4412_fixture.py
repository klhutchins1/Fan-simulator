"""León fixture is report-only. Missing file skips the real-data checks."""

from __future__ import annotations

from pathlib import Path

import pytest

from fansim.propeller.polars import section_table
from fansim.validation.leon_naca4412 import FIXTURE, comparison_report, load_clean_baseline


def test_missing_fixture_returns_nothing(tmp_path):
    assert load_clean_baseline(tmp_path / "absent.csv") is None
    assert comparison_report(tmp_path / "absent.csv") is None


def test_comparison_does_not_change_section_table():
    before = section_table(0.1, 0.04, 60000.0, thickness=0.12)
    comparison_report()
    after = section_table(0.1, 0.04, 60000.0, thickness=0.12)
    assert before == after


@pytest.mark.skipif(not FIXTURE.is_file(), reason="León fixture absent")
def test_fixture_has_204_unchanged_baseline_rows():
    rows = load_clean_baseline()
    assert rows is not None
    assert len(rows) == 204
    assert all(row["config"].startswith("baseline_no_VG") for row in rows)


@pytest.mark.skipif(not FIXTURE.is_file(), reason="León fixture absent")
def test_report_lists_measured_reynolds():
    report = comparison_report()
    assert report is not None
    assert report["n_rows"] == 204
    assert 30000.0 in report["reynolds"]
    assert "unchanged" in report["note"]


def test_source_credit_is_beside_the_fixture():
    source = Path("validation/reference/leon_naca4412/SOURCE.md")
    if not FIXTURE.is_file():
        pytest.skip("León fixture absent")
    text = source.read_text(encoding="utf-8")
    assert "CC BY 4.0" in text
    assert "University of León" in text
