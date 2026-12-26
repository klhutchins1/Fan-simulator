"""Report-only comparison with the León clean NACA 4412 measurements.

Does not change ``section_table`` or the BEM. If the fixture is absent, callers
get nothing.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "validation"
    / "reference"
    / "leon_naca4412"
    / "leon_naca4412_clean_baseline.csv"
)


def load_clean_baseline(path: str | Path | None = None) -> list[dict[str, str]] | None:
    target = Path(path) if path is not None else FIXTURE
    if not target.is_file():
        return None
    with target.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def best_lift_to_drag(rows: list[dict[str, str]], reynolds: float) -> float | None:
    best = None
    for row in rows:
        if abs(float(row["Re"]) - reynolds) > 1.0:
            continue
        if row.get("Cl") in (None, "") or row.get("Cd") in (None, ""):
            continue
        cl = float(row["Cl"])
        cd = float(row["Cd"])
        if cd <= 0.0 or not math.isfinite(cl) or not math.isfinite(cd):
            continue
        ratio = cl / cd
        if best is None or ratio > best:
            best = ratio
    return best


def comparison_report(path: str | Path | None = None) -> dict | None:
    rows = load_clean_baseline(path)
    if not rows:
        return None
    reynolds = sorted({float(row["Re"]) for row in rows})
    return {
        "n_rows": len(rows),
        "reynolds": reynolds,
        "best_ld": {re: best_lift_to_drag(rows, re) for re in reynolds},
        "note": "report only; polars and BEM are unchanged",
    }
