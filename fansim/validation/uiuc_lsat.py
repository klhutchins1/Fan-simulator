"""Local-path comparison with UIUC Low-Speed Airfoil Tests.

The UIUC LSAT tables are GPL copyleft. This module ships no UIUC file and no
extracted table. It reads a folder the user already has. Built-in polar tables
are not capped or rebuilt.
"""

from __future__ import annotations

import os
from pathlib import Path

LICENCE_NOTE = (
    "UIUC LSAT data is GPL. Credit the UIUC LSAT program and include the licence. "
    "Do not copy those tables into this repository."
)


def local_dir(path: str | Path | None = None) -> Path | None:
    raw = path if path is not None else os.environ.get("FANSIM_UIUC_LSAT_DIR")
    if not raw:
        return None
    folder = Path(raw)
    return folder if folder.is_dir() else None


def peak_cl_from_text(text: str) -> float | None:
    peak = None
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        try:
            cl = float(parts[1])
        except ValueError:
            continue
        if peak is None or cl > peak:
            peak = cl
    return peak


def compare_peak_cl(table_peak: float, path: str | Path | None = None, filename: str = "") -> dict | None:
    folder = local_dir(path)
    if folder is None or not filename:
        return None
    target = folder / filename
    if not target.is_file():
        return None
    measured = peak_cl_from_text(target.read_text(encoding="utf-8", errors="replace"))
    if measured is None or measured == 0.0:
        return None
    return {
        "table_peak": float(table_peak),
        "measured_peak": measured,
        "ratio": float(table_peak) / measured,
        "note": "report only; built-in tables are unchanged",
    }
