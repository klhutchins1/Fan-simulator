"""Report-only direction check. Does not change the prop-noise score."""

from __future__ import annotations

import csv
from pathlib import Path

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "validation"
    / "reference"
    / "santak_fa2026_tip_noise"
    / "santak_fa2026_directions.csv"
)


def load_directions(path: str | Path | None = None) -> list[dict[str, str]] | None:
    target = Path(path) if path is not None else FIXTURE
    if not target.is_file():
        return None
    with target.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def direction_report(path: str | Path | None = None) -> dict | None:
    rows = load_directions(path)
    if not rows:
        return None
    return {
        "rows": rows,
        "score_sees_sweep": False,
        "note": (
            "estimate_prop_noise ignores tip sweep and sees a narrower tip only through thrust. "
            "This fixture records the paper's text directions. It does not digitise the plots."
        ),
    }
