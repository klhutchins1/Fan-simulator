"""ENOLA loader: synthetic layout only. Real data skips unless the user set a path."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from fansim.propeller.enola_fixture import (
    LICENCE,
    README_LIMIT,
    enola_dir,
    load_chord_twist,
    load_hover_results,
)


def test_licence_limits_are_written_in_the_module():
    text = Path("fansim/propeller/enola_fixture.py").read_text(encoding="utf-8")
    assert LICENCE == "CC BY-SA 4.0"
    assert "CC BY-SA" in text
    assert "research and educational purposes only" in text
    assert "decision-making" in README_LIMIT
    assert "never downloads" in text


def test_absent_path_returns_nothing(monkeypatch, tmp_path):
    monkeypatch.delenv("FANSIM_ENOLA_DIR", raising=False)
    assert enola_dir() is None
    assert load_chord_twist() is None
    assert load_hover_results() is None
    assert load_chord_twist(tmp_path / "missing") is None


def test_synthetic_chord_table(tmp_path):
    folder = tmp_path / "enola"
    folder.mkdir()
    (folder / "XOAR_blade_definition.csv").write_text(
        "r_R,chord_mm,twist_deg\n0.2,18,30\n0.5,16,22\n",
        encoding="utf-8",
    )
    rows = load_chord_twist(folder)
    assert rows is not None
    assert rows[0]["chord_mm"] == "18"
    assert len(rows) == 2


def test_synthetic_hover_results(tmp_path):
    folder = tmp_path / "enola"
    folder.mkdir()
    (folder / "hover_abs.csv").write_text("rpm,thrust_n\n3900,1.2\n", encoding="utf-8")
    rows = load_hover_results(folder)
    assert rows == [{"rpm": "3900", "thrust_n": "1.2"}]


def test_does_not_create_a_repo_data_folder():
    assert not Path("data/enola").exists()


@pytest.mark.skipif(not os.environ.get("FANSIM_ENOLA_DIR"), reason="FANSIM_ENOLA_DIR unset")
def test_real_chord_table_when_user_supplied():
    rows = load_chord_twist()
    assert rows


@pytest.mark.skipif(not os.environ.get("FANSIM_ENOLA_DIR"), reason="FANSIM_ENOLA_DIR unset")
def test_real_hover_results_when_user_supplied():
    rows = load_hover_results()
    assert rows


@pytest.mark.skipif(not os.environ.get("FANSIM_ENOLA_DIR"), reason="FANSIM_ENOLA_DIR unset")
def test_real_folder_is_the_user_path():
    assert enola_dir() is not None
