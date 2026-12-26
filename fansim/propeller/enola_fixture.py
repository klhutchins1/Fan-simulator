"""Optional ENOLA propeller tables, from a user-supplied local copy only.

The Zenodo record (https://zenodo.org/records/20111572) is CC BY-SA 4.0. Share-alike
means ENOLA files and tables derived from them must not be copied into this MIT
repository. The dataset README also says the data is for research and educational
purposes only and must not be used for operational, safety-critical, navigational,
or decision-making purposes.

This loader never downloads. It returns nothing when the path is absent. It is not
wired into a score, a ranking, or a design decision.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

LICENCE = "CC BY-SA 4.0"
README_LIMIT = (
    "ENOLA data is for research and educational purposes only and must not be used "
    "for operational, safety-critical, navigational, or decision-making purposes."
)


def enola_dir(path: str | Path | None = None) -> Path | None:
    """Return the user's extracted folder, or None. Does not fetch anything."""
    raw = path if path is not None else os.environ.get("FANSIM_ENOLA_DIR")
    if not raw:
        return None
    folder = Path(raw)
    return folder if folder.is_dir() else None


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def load_chord_twist(path: str | Path | None = None) -> list[dict[str, str]] | None:
    """Read a chord/twist table from the user's copy. None if the data is absent."""
    folder = enola_dir(path)
    if folder is None:
        return None
    matches = sorted(folder.rglob("*blade*definition*.csv")) + sorted(folder.rglob("*chord*.csv"))
    if not matches:
        return None
    return _read_csv(matches[0])


def load_hover_results(path: str | Path | None = None) -> list[dict[str, str]] | None:
    """Read hover result CSVs from the user's copy. None if the data is absent."""
    folder = enola_dir(path)
    if folder is None:
        return None
    matches = sorted(folder.rglob("*hover*.csv"))
    if not matches:
        return None
    rows: list[dict[str, str]] = []
    for match in matches:
        rows.extend(_read_csv(match))
    return rows
