"""Šantak fixture states text directions only and does not edit the noise score."""

from pathlib import Path

from fansim.propeller.noise import estimate_prop_noise
from fansim.validation.santak_tip_noise import direction_report, load_directions


def test_fixture_has_text_directions_only():
    rows = load_directions()
    assert rows is not None
    blob = " ".join(row["direction"] for row in rows)
    assert "1-3 dB" in blob
    assert "condition-dependent" in blob
    assert "digitised" not in blob


def test_report_says_the_score_ignores_sweep():
    report = direction_report()
    assert report["score_sees_sweep"] is False
    assert "ignores tip sweep" in report["note"]


def test_noise_module_has_no_tip_shape_term():
    text = Path("fansim/propeller/noise.py").read_text(encoding="utf-8")
    assert "santak" not in text.lower()
    assert "sweep" not in text.lower()
    assert estimate_prop_noise.__name__ == "estimate_prop_noise"


def test_pdf_is_not_stored():
    folder = Path("validation/reference/santak_fa2026_tip_noise")
    assert not list(folder.glob("*.pdf"))
