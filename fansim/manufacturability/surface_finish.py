"""Opt-in print-kit finishing guidance. Does not set CFD wall roughness.

120 mm fans stay hydraulically smooth for raw FDM and for a sanded coat.
Guidance: sand 400 and add a thin clear coat. Sanding alone was noisier.
Skrna Ra numbers are cited only.
"""

from __future__ import annotations

PRESETS = {
    "raw_fdm": {"ra_um": (7.47, 10.11), "label": "raw FDM"},
    "sanded_400_coated": {"ra_um": (2.48, 4.85), "label": "sand 400 + thin clear coat"},
}


def ks_band_mm(ra_um: float) -> tuple[float, float]:
    """ks from Ra to 6·Ra, returned in mm."""
    ra_mm = float(ra_um) / 1000.0
    return ra_mm, 6.0 * ra_mm


def guidance_lines(preset: str = "sanded_400_coated") -> list[str]:
    if preset not in PRESETS:
        raise ValueError(f"unknown surface finish {preset!r}")
    return [
        "## Surface finish",
        "",
        "- Sand with 400 grit and add a thin clear coat.",
        "- Sanding alone lowered Ra and was noisier, so Ra alone does not rank noise.",
        "- Cited Ra, not copied: raw 7.47–10.11 µm, 400 + coat 2.48–4.85 µm (Skrna et al.).",
        "- A 120 mm fan stays hydraulically smooth. This note does not change CFD roughness.",
        "",
    ]


def finish_section(preset: str | None) -> list[str]:
    if not preset:
        return []
    return guidance_lines(preset)
