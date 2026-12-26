"""Local-path loader for the Ratz hover dataset. No PIV file is stored here.

The Zenodo record is CC BY 4.0. The large PIV fields are not downloaded. The
33-row thrust summary is not invented. A caller may point at a local summary
CSV. The structural comparison stays inconclusive: blade material is not given.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

LICENCE = "CC BY 4.0"
SOURCE = "https://doi.org/10.5281/zenodo.23083730"


def local_dir(path: str | Path | None = None) -> Path | None:
    raw = path if path is not None else os.environ.get("FANSIM_RATZ_DIR")
    if not raw:
        return None
    folder = Path(raw)
    return folder if folder.is_dir() else None


def load_steady_summary(path: str | Path | None = None) -> list[dict[str, str]] | None:
    folder = local_dir(path)
    if folder is None:
        return None
    target = folder / "steady_summary.csv"
    if not target.is_file():
        return None
    with target.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def thrust_report(path: str | Path | None = None) -> dict | None:
    rows = load_steady_summary(path)
    if not rows:
        return None
    return {"n_rows": len(rows), "note": "report only; BEMT is unchanged"}


def bending_report(path: str | Path | None = None) -> dict:
    """Structural check stays inconclusive without blade material."""
    return {
        "status": "inconclusive",
        "reason": "blade material and stiffness are not given",
        "data_present": load_steady_summary(path) is not None,
    }
