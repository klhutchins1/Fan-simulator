"""Lead 91: highlight-only tour. No button presses in the script."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "fansim" / "cockpit" / "tour_assets"
UI = (ROOT / "fansim" / "cockpit" / "fan_tab_ui.py").read_text(encoding="utf-8")


def test_vendor_and_licence():
    licence = (ASSETS / "LICENSE.driver.js").read_text(encoding="utf-8")
    assert "MIT License" in licence
    assert "Kamran Ahmed" in licence
    assert (ASSETS / "driver.js.iife.js").stat().st_size > 1000
    assert (ASSETS / "driver.css").stat().st_size > 100
    script = (ASSETS / "fansim_tour.js").read_text(encoding="utf-8")
    assert "http://" not in script and "https://" not in script
    assert "disableActiveInteraction: true" in script
    assert "advanceOnClick: false" in script
    assert ".click(" not in script
    assert "dispatchEvent" not in script
    assert "trigger(" not in script
    assert "fansim.tour_seen" in script
    assert "catch (err)" in script


def test_targets_and_labels():
    for ident in ("tour-preset", "tour-fan-curve", "tour-assess", "tour-optimize", "tour-export"):
        assert ident in UI
    assert "Assess (~30–40 min)" in UI
    assert "Optimize (hours)" in UI
    assert 'v3.VBtn(\n                        "Export STL"' in UI or '"Export STL"' in UI
