"""Optional Optuna Dashboard launcher (lead #95).

Not a default dependency. ``import fansim.optimize.dashboard`` does not import
``optuna_dashboard``. ``--feasible-only`` edits a copy of ``study.db`` only.
"""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8081


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def feasible_copy(src: str | Path, dest: str | Path) -> Path:
    """Copy ``study.db`` and drop trials whose user attr ``feasible`` is false."""
    src = Path(src)
    dest = Path(dest)
    if dest.resolve() == src.resolve():
        raise ValueError("refusing to edit the source study.db")
    digest_before = sha256_file(src)
    shutil.copy2(src, dest)
    if sha256_file(src) != digest_before:
        raise RuntimeError("source study.db changed during the copy")
    con = sqlite3.connect(dest)
    try:
        tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "trial_user_attributes" not in tables or "trials" not in tables:
            return dest
        bad: list[int] = []
        for trial_id, raw in con.execute(
            "SELECT trial_id, value_json FROM trial_user_attributes WHERE key = 'feasible'"
        ):
            text = str(raw).strip().lower()
            if text in ("false", "0", "0.0"):
                bad.append(int(trial_id))
        if not bad:
            return dest
        marks = ",".join("?" for _ in bad)
        for table in (
            "trial_values",
            "trial_params",
            "trial_user_attributes",
            "trial_intermediate_values",
            "trial_heartbeats",
        ):
            if table in tables:
                con.execute(f"DELETE FROM {table} WHERE trial_id IN ({marks})", bad)
        id_col = "trial_id" if _has_column(con, "trials", "trial_id") else "number"
        # Optuna's trials table uses trial_id as the primary key.
        if _has_column(con, "trials", "trial_id"):
            con.execute(f"DELETE FROM trials WHERE trial_id IN ({marks})", bad)
        else:
            con.execute(f"DELETE FROM trials WHERE {id_col} IN ({marks})", bad)
        con.commit()
    finally:
        con.close()
    if sha256_file(src) != digest_before:
        raise RuntimeError("source study.db changed while filtering the copy")
    return dest


def _has_column(con: sqlite3.Connection, table: str, column: str) -> bool:
    rows = con.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row[1] == column for row in rows)


def dry_run_argv(
    study_db: str | Path,
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    feasible_only: bool = False,
) -> list[str]:
    """Command that would be launched. Does not bind a socket."""
    target = str(study_db)
    if feasible_only:
        target = str(Path(study_db).with_name(Path(study_db).stem + ".feasible.db"))
    return [
        "optuna-dashboard",
        target,
        "--host",
        host,
        "--port",
        str(int(port)),
    ]


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Open a run's study.db in Optuna Dashboard")
    parser.add_argument("study", help="path to study.db or its run directory")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--feasible-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.study)
    if path.is_dir():
        path = path / "study.db"
    if args.dry_run:
        print(" ".join(dry_run_argv(
            path, host=args.host, port=args.port, feasible_only=args.feasible_only,
        )))
        return 0
    serve(path, host=args.host, port=args.port, feasible_only=args.feasible_only)
    return 0


def serve(
    study_db: str | Path,
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    feasible_only: bool = False,
) -> None:
    """Bind the dashboard. Imports optuna-dashboard only here."""
    import optuna_dashboard

    path = Path(study_db)
    if feasible_only:
        path = feasible_copy(path, path.with_name(path.stem + ".feasible.db"))
    optuna_dashboard.run_server(str(path), host=host, port=int(port))


if __name__ == "__main__":
    raise SystemExit(main())
