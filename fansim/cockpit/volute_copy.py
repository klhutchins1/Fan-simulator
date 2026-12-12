"""Volute Design tooltip copy (roadmap §14.4)."""

from __future__ import annotations

VOLUTE_DESC = {
    "volute_n_blades": "Radial impeller blade count.",
    "volute_r_hub": "Hub radius (mm).",
    "volute_r_tip": "Impeller tip radius (mm).",
    "volute_blade_h": "Blade height / axial width (mm).",
    "volute_blade_thick": "Blade wall thickness (mm).",
    "volute_backplate": "Backplate thickness (mm).",
    "volute_spiral": "Scroll outer-radius growth over 360° (mm).",
    "volute_clearance": "Tip-to-scroll radial clearance (mm).",
    "volute_wall": "Volute casing wall thickness (mm).",
    "volute_tongue_angle": "Cutwater tongue angular thickness (deg).",
    "volute_tongue_clear": (
        "Tongue tip clearance outside r_in (mm). "
        "Together with scroll clearance this is the tongue gap t/D2. "
        "The badge is uncalibrated; a tight gap is not rejected unless you turn the floor on."
    ),
    "volute_tongue_fillet": "Tongue tip fillet radius (mm).",
    "volute_out_w": "Outlet width (mm).",
    "volute_out_l": "Outlet length (mm).",
    "volute_out_h": "Outlet height (mm).",
    "volute_rpm": "Impeller shaft speed for CFD Assess (RPM).",
    "volute_load_pa": "Back-pressure load point at 50 CFM reference flow (Pa). Higher Pa = tighter downstream duct.",
}
