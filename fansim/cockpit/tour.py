"""First-run highlight tour assets (lead #91). Served locally, no CDN."""

from __future__ import annotations

from pathlib import Path

TOUR_URL_PREFIX = "fansim_tour"
TOUR_DIR = Path(__file__).resolve().parent / "tour_assets"
TOUR_SEEN_KEY = "fansim.tour_seen"
