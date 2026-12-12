"""Lead 87: info-only G2 stretch. No Cybenetics table."""

from __future__ import annotations

from pathlib import Path

from fansim.optimize.g2_stretch import (
    G2_CFM_2000,
    G2_PA_2000,
    GEN1_CFM_2000,
    GEN1_PA_2000,
    at_rpm,
    stretch_line,
)

ROOT = Path(__file__).resolve().parents[1]


def test_spec_round_trip():
    cfm_1800, pa_1800 = at_rpm(G2_CFM_2000, G2_PA_2000, 1800)
    cfm, pa = at_rpm(cfm_1800, pa_1800, 2000, from_rpm=1800)
    assert abs(cfm - 70.17) < 1e-9
    assert abs(pa - 38.02) < 1e-9
    assert GEN1_CFM_2000 == 60.1 and GEN1_PA_2000 == 22.9
    assert stretch_line(False) is None
    assert "70.17" in stretch_line(True)


def test_scores_do_not_read_it():
    text = (ROOT / "fansim" / "optimize" / "objectives.py").read_text(encoding="utf-8")
    assert "g2_stretch" not in text


def test_no_cybenetics_table():
    folder = ROOT / "docs" / "qa" / "benchmarks" / "nf-a12x25-g2"
    names = [p.name for p in folder.iterdir()]
    assert names == ["source.md"]
    note = (folder / "source.md").read_text(encoding="utf-8")
    assert "cybenetics.com" in note
    assert ".pdf" not in note.lower() or "not stored" in note.lower() or "not copied" in note.lower()
