"""Opt-in first-print rig corrections (lead #82 sleeve straightener).

These helpers estimate how much a printed sleeve grid costs in back-pressure.
They do not change default BEM numbers or required measurement fields; call
them only when a straightener is in the sleeve.
"""

from __future__ import annotations

from fansim.manufacturability.straightener import (  # noqa: F401
    StraightenerSpec,
    honeycomb_dp,
    intersect_curve_with_grid,
)
