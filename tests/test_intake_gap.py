"""Intake-gap warning is advisory. Preset loads stay the same."""

from fansim.cockpit.score_caption import score_caption
from fansim.optimize.intake_gap import intake_gap_warning
from fansim.optimize.presets import PRESETS, preset_intake_gap_warning, resolve_load


def test_120mm_bands():
    assert "reverse" in intake_gap_warning(4.8)
    assert "unstable" in intake_gap_warning(18.0)
    assert "caution" in intake_gap_warning(48.0)
    assert intake_gap_warning(48.1) is None


def test_preset_loads_unchanged():
    assert resolve_load(preset="case") == (8.0, "case")
    assert PRESETS["heatsink"].load_pa == 20.0
    assert preset_intake_gap_warning(None) is None
    assert preset_intake_gap_warning(10.0)


def test_caption_silent_without_gap():
    assert "intake gap" not in score_caption({"load_pa": 8.0})


def test_caption_shows_warning_only_when_caller_supplies_gap():
    text = score_caption({"intake_gap_mm": 10.0, "fan_diameter_mm": 120.0})
    assert "intake gap" in text
    assert "unchanged" in text
