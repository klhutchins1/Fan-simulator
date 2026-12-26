"""UIUC comparison reads a local folder and ships no LSAT table."""

from pathlib import Path

from fansim.validation.uiuc_lsat import compare_peak_cl, local_dir


def test_absent_folder_returns_nothing(monkeypatch):
    monkeypatch.delenv("FANSIM_UIUC_LSAT_DIR", raising=False)
    assert local_dir() is None
    assert compare_peak_cl(1.45) is None


def test_local_file_is_compared(tmp_path):
    (tmp_path / "e387.txt").write_text("alpha cl cd\n0 0.4 0.02\n6 1.20 0.03\n", encoding="utf-8")
    report = compare_peak_cl(1.45, tmp_path, "e387.txt")
    assert report["measured_peak"] == 1.20
    assert report["ratio"] > 1.0


def test_repo_has_no_uiuc_lsat_table():
    hits = list(Path(".").glob("**/uiuc_lsat/**"))
    assert hits == []
    text = Path("fansim/validation/uiuc_lsat.py").read_text(encoding="utf-8")
    assert "GPL" in text
