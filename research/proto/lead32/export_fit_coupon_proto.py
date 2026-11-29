"""Lead #32 prototype: export_fit_coupon using MotorMount + carve_motor_mount."""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

sys.path.insert(0, "/workspace/fansim/repo-leads3133")
from fansim.fan_spec import MotorMount, get_fan_spec, mount_grip_pad_layout, mount_min_hub_radius
from fansim.geometry.export import export_stl
from fansim.manufacturability.print_export import carve_motor_mount

OUT = Path("/workspace/fansim/research/proto/lead32")
OUT.mkdir(parents=True, exist_ok=True)

# Current A12x25: clearance 0.35, protrude 0.7 → 0.35 mm squeeze.
# Bracket that squeeze with 5 protrusions (clearance held at 0.35).
PROTRUSIONS = (0.50, 0.60, 0.70, 0.80, 0.90)
RING_H_MM = 8.0  # short coupon; full cup is 13 mm deep — rings are test-fit height
PITCH_MM = 50.0  # centre-to-centre spacing of rings in the plate


def export_fit_coupon(mount: MotorMount, path: Path, protrusions=PROTRUSIONS) -> dict:
    """One STL with short hub rings at several grip_protrude_mm values.

    Reuses ``carve_motor_mount`` and ``mount_grip_pad_layout`` so the cup/pads
    match the real impeller export (only axial length and pad protrusion change).
    """
    spec = get_fan_spec("a12x25")
    hub_r = max(float(mount_min_hub_radius(spec) or 0.0) + 0.2, 22.0)
    wall = float(mount.min_wall_mm or 1.2)
    reports = []
    solids = []
    for i, prot in enumerate(protrusions):
        m = replace(mount, grip_protrude_mm=float(prot), cavity_depth_mm=min(float(mount.cavity_depth_mm), RING_H_MM - wall))
        # short tube
        h = RING_H_MM
        ring = cq.Workplane("XY").circle(hub_r).circle(0.01).extrude(h)  # solid, then carve
        # actually a solid cylinder; carve cuts cup + bore
        ring = cq.Workplane("XY").circle(hub_r).extrude(h)
        carved, fits, msg = carve_motor_mount(ring, m, hub_r)
        assert fits, msg
        layout = mount_grip_pad_layout(m)
        # translate along +X
        x = (i - (len(protrusions) - 1) / 2.0) * PITCH_MM
        solid = carved.val().translate((x, 0, 0))
        solids.append(solid)
        # mesh metrics
        tmp = OUT / f"ring_p{prot:.2f}.stl"
        export_stl(cq.Workplane(obj=solid), tmp)
        mesh = trimesh.load(str(tmp), force="mesh", process=True)
        reports.append({
            "grip_protrude_mm": prot,
            "squeeze_mm": round(prot - m.grip_clearance_mm, 3),
            "cavity_dia_cut_mm": m.cavity_dia_mm + 2 * m.grip_clearance_mm,
            "layout_cav_r_rcenter_gripr": layout,
            "fits": fits,
            "msg": msg,
            "watertight": bool(mesh.is_watertight or mesh.is_volume),
            "volume_mm3": float(mesh.volume),
            "height_mm": float(mesh.extents[2]),
            "n_faces": int(len(mesh.faces)),
        })

    fused = solids[0]
    for s in solids[1:]:
        fused = fused.fuse(s)
    export_stl(cq.Workplane(obj=fused), path)
    plate = trimesh.load(str(path), force="mesh", process=True)

    # Match check vs a full-depth cup on a stock-height hub (reference geometry)
    ref_ring = cq.Workplane("XY").circle(hub_r).extrude(float(mount.min_hub_height_mm or 15.0))
    ref, fits, msg = carve_motor_mount(ref_ring, mount, hub_r)
    assert fits, msg
    ref_layout = mount_grip_pad_layout(mount)
    mid = next(r for r in reports if abs(r["grip_protrude_mm"] - mount.grip_protrude_mm) < 1e-9)
    layout_match = mid["layout_cav_r_rcenter_gripr"] == ref_layout

    out = {
        "mount": asdict(mount),
        "hub_r_mm": hub_r,
        "n_rings": len(protrusions),
        "protrusions_mm": list(protrusions),
        "ring_height_mm": RING_H_MM,
        "rings": reports,
        "plate_stl": str(path),
        "plate_watertight": bool(plate.is_watertight or plate.is_volume),
        "plate_volume_mm3": float(plate.volume),
        "reuses_MotorMount_and_carve_motor_mount": True,
        "layout_matches_full_cup_at_default_protrude": layout_match,
        "ref_layout": ref_layout,
        "ref_msg": msg,
    }
    return out


if __name__ == "__main__":
    mount = get_fan_spec("a12x25").motor_mount
    out = export_fit_coupon(mount, OUT / "fit_coupon.stl")
    (OUT / "out.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
