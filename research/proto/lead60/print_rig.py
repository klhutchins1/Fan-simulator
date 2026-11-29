#!/usr/bin/env python3
"""Dry-run: print MRF bounds for the 2/5/10 mm upstream sweep. No CFD."""

from __future__ import annotations

from fansim.cfd.domain import MM_TO_M, mrf_axial_bounds
from fansim.cfd.frame import STRUT_AFTER_MRF_MM
from fansim.validation.reference_stl import DEFAULT_REFERENCE_STL

# In-tree close-reference STL bounds measured 2026-11-18 (mm).
Z_LO_MM = -8.35
Z_HI_MM = 8.35


def main() -> None:
    print(f"STL (documented): {DEFAULT_REFERENCE_STL}")
    print(f"z_lo, z_hi = {Z_LO_MM} mm, {Z_HI_MM} mm")
    print(f"STRUT_AFTER_MRF_MM = {STRUT_AFTER_MRF_MM}")
    for up in (2.0, 5.0, 10.0):
        lo, hi = mrf_axial_bounds(
            Z_LO_MM * MM_TO_M, Z_HI_MM * MM_TO_M, mrf_upstream_mm=up
        )
        lo_mm, hi_mm = lo / MM_TO_M, hi / MM_TO_M
        print(
            f"  upstream {up:g} mm: mrf_z = {lo_mm:.3f} .. {hi_mm:.3f} mm; "
            f"strut LE = {hi_mm + STRUT_AFTER_MRF_MM:.3f} mm"
        )


if __name__ == "__main__":
    main()
