"""Lead 95: optional dashboard. Dry-run does not bind. Copy leaves the source."""

from __future__ import annotations

import hashlib
import socket
import sqlite3
import sys
from pathlib import Path

from fansim.optimize.dashboard import DEFAULT_HOST, DEFAULT_PORT, dry_run_argv, feasible_copy, main


def test_import_does_not_load_the_package():
    assert "optuna_dashboard" not in sys.modules
    import fansim.optimize.dashboard as dashboard

    assert dashboard.DEFAULT_HOST == "127.0.0.1"
    assert "optuna_dashboard" not in sys.modules


def test_dry_run_does_not_bind(tmp_path, capsys):
    db = tmp_path / "study.db"
    db.write_bytes(b"not a server")
    before = _listeners()
    code = main([str(db), "--dry-run"])
    assert code == 0
    out = capsys.readouterr().out
    assert "--host" in out and "127.0.0.1" in out and "8081" in out
    assert _listeners() == before
    argv = dry_run_argv(db)
    assert argv[argv.index("--host") + 1] == DEFAULT_HOST
    assert argv[argv.index("--port") + 1] == str(DEFAULT_PORT)


def test_feasible_copy_keeps_the_source(tmp_path):
    src = tmp_path / "study.db"
    _write_study(src)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    dest = feasible_copy(src, tmp_path / "study.feasible.db")
    assert hashlib.sha256(src.read_bytes()).hexdigest() == digest
    with sqlite3.connect(dest) as con:
        left = con.execute("SELECT COUNT(*) FROM trials").fetchone()[0]
    assert left == 1


def test_optional_extra_and_score_path():
    text = Path("pyproject.toml").read_text(encoding="utf-8")
    assert 'dashboard = ["optuna-dashboard>=0.21"]' in text
    deps = text.split("[project.optional-dependencies]", 1)[0]
    assert "optuna-dashboard" not in deps
    objectives = Path("fansim/optimize/objectives.py").read_text(encoding="utf-8")
    assert "dashboard" not in objectives
    ui = Path("fansim/cockpit/fan_core.py").read_text(encoding="utf-8")
    assert "state.dashboard_feasible_only = False" in ui


def _listeners() -> set[int]:
    found = set()
    for port in (8080, 8081):
        sock = socket.socket()
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            found.add(port)
        finally:
            sock.close()
    return found


def _write_study(path: Path) -> None:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE trials (trial_id INTEGER PRIMARY KEY)")
    con.execute("CREATE TABLE trial_user_attributes (trial_id INTEGER, key TEXT, value_json TEXT)")
    con.execute("INSERT INTO trials (trial_id) VALUES (1), (2)")
    con.execute(
        "INSERT INTO trial_user_attributes (trial_id, key, value_json) VALUES (1, 'feasible', 'false')"
    )
    con.execute(
        "INSERT INTO trial_user_attributes (trial_id, key, value_json) VALUES (2, 'feasible', 'true')"
    )
    con.commit()
    con.close()
