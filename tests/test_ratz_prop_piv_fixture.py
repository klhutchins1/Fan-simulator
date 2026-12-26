"""Ratz loader does not vendor PIV or invent thrust rows."""

from pathlib import Path

from fansim.validation.ratz_prop_piv import bending_report, load_steady_summary, thrust_report


def test_absent_data_returns_nothing(monkeypatch):
    monkeypatch.delenv("FANSIM_RATZ_DIR", raising=False)
    assert load_steady_summary() is None
    assert thrust_report() is None


def test_structural_check_is_inconclusive():
    report = bending_report()
    assert report["status"] == "inconclusive"


def test_no_piv_or_invented_summary_in_repo():
    root = Path("validation/reference")
    assert not list(root.rglob("*piv*.h5"))
    assert not (root / "ratz_prop_piv" / "steady_summary.csv").exists()


def test_local_summary_is_read_when_supplied(tmp_path):
    (tmp_path / "steady_summary.csv").write_text("rpm,thrust_n\n3000,1.0\n", encoding="utf-8")
    rows = load_steady_summary(tmp_path)
    assert rows == [{"rpm": "3000", "thrust_n": "1.0"}]
