"""Turn an optimized impeller into a print-ready deliverable: a fine-tessellation STL with an
optional parameterized motor-shaft bore, a per-material print-settings sheet, and a rotor-balance
report. Bridges the simulation to the physical showdown (plan Phase 5).

HONEST CAVEAT ON THE BORE: simple ``BoreSpec`` diameters are placeholders until measured.
For A12x25, prefer ``MotorMount`` from ``fansim.fan_spec`` (cup measured 2026-08-31) via
``export_print_ready(..., mount=spec.motor_mount)`` or ``scripts/export_a12x25_print_ready.py``.
Confirm with calipers when the commercial hub arrives; re-export if dimensions differ.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
import numpy as np

from fansim.fan_spec import estimate_weight_g
from fansim.geometry import build_impeller, export_stl, watertight_report
from fansim.geometry.blade import BladeParams
from fansim.geometry.export import WatertightReport, export_step
from fansim.manufacturability.materials import DEFAULT_MATERIAL, MATERIALS
from fansim.manufacturability.fdm_rules import (
    DEFAULT_NOZZLE_MM, body_wall_mm, check_printability, tip_wall_mm,
)
from fansim.manufacturability.printability_score import grade_printability
from fansim.structural.balance import required_counterweight, residual_force, static_unbalance

# Representative FDM print temperatures (°C) per material — nozzle / bed. Order-of-magnitude
# starting points for the print sheet, not a tuned profile; the user dials them in for their printer.
PRINT_TEMPS_C: dict[str, tuple[int, int]] = {
    "PLA": (210, 60), "PLA+": (215, 60), "PETG": (240, 80), "ABS": (250, 100), "TPU": (225, 40),
}

# A thin, curved, balance-critical aerodynamic part: fine layers, solid-ish walls, hub-down.
BLADE_PRINT_RULES = {
    "layer_height_mm": 0.12,      # fine — thin curved trailing edges and any surface features
    "wall_loops": 4,              # near-solid thin blades; strength + surface finish
    "infill_pct": 40,             # hub carries most volume; blades are near-solid from walls
    "orientation": "hub face down on the bed (blades sweeping up) — minimizes blade overhang",
    "supports": "only if a swept/winglet tip overhang exceeds ~50° from vertical; avoid on blades",
    "seam": "hide on the hub bore, never on a blade surface",
    "cooling": "max part cooling for PLA/PETG bridging thin edges; reduce for ABS to avoid warping",
    "brim": "5 mm brim (small hub footprint — helps adhesion and resists tip-heavy tipping)",
}


@dataclass
class BoreSpec:
    """Center shaft bore cut into the hub. dia is a PLACEHOLDER until the motor is measured."""
    bore_dia_mm: float
    through: bool = True                 # through-hole (default) vs blind to depth_mm
    depth_mm: float | None = None        # blind-bore depth from the back face (if not through)
    set_screw_dia_mm: float = 0.0        # >0 adds a radial set-screw hole into the bore
    placeholder: bool = True             # flagged in the readme until the user confirms the number


def bore_hub(model: cq.Workplane, bore: BoreSpec) -> cq.Workplane:
    """Cut a center shaft bore (and optional radial set-screw hole) into a built impeller."""
    shape = model.val()
    bb = shape.BoundingBox()
    r = float(bore.bore_dia_mm) / 2.0
    if r <= 0:
        return model
    if bore.through or bore.depth_mm is None:
        z0, h = bb.zmin - 1.0, (bb.zmax - bb.zmin) + 2.0   # full through-hole with margin
    else:
        z0, h = bb.zmin - 1.0, float(bore.depth_mm) + 1.0   # blind from the back face
    cutter = cq.Solid.makeCylinder(r, h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1))
    result = shape.cut(cutter)
    if bore.set_screw_dia_mm and bore.set_screw_dia_mm > 0:
        zc = 0.5 * (bb.zmin + bb.zmax)
        sr = float(bore.set_screw_dia_mm) / 2.0
        reach = max(bb.xmax, abs(bb.xmin)) + 1.0    # from outside the hub inward to the bore
        screw = cq.Solid.makeCylinder(sr, reach, cq.Vector(0, 0, zc), cq.Vector(1, 0, 0))
        result = result.cut(screw)
    return cq.Workplane(obj=result)


def carve_motor_mount(model: cq.Workplane, mount, hub_radius_mm: float, *,
                      z_bounds: tuple[float, float] | None = None):
    """Hollow the hub into a CUP that slips over the fan's motor: a cavity from the REAR (-Z) face + a
    central through-bore (bearing/shaft passage), optionally with axial grip cylinders.

    Returns (model, fits, msg). Does NOT widen the hub — if the hub is too narrow to house the motor
    with a wall, it returns fits=False and the model unchanged.

    Grip pads: cut an oversize smooth cup, then fuse cylinders whose centers sit near the cup wall
    (most of the pad in the wall; ``grip_protrude_mm`` sticks into the cavity). Bore is cut last.
    """
    import math

    n_grip = int(getattr(mount, "grip_count", 0) or 0)
    grip_d = float(getattr(mount, "grip_dia_mm", 0.0) or 0.0)
    # Radial oversize of the cup (slip fit); used with or without grip pads.
    clear = float(getattr(mount, "grip_clearance_mm", 0.0) or 0.0)
    from fansim.fan_spec import mount_grip_pad_layout

    need = mount.cavity_dia_mm / 2.0 + clear + mount.min_wall_mm
    layout = mount_grip_pad_layout(mount)
    if layout is not None:
        _cav, r_c, g_r = layout
        need = max(need, r_c + g_r + 0.05)
    if hub_radius_mm < need:
        return (model, False, "hub radius too small")
    shape = model.val()
    bb = shape.BoundingBox()
    if z_bounds is not None:
        # Carving a part (the bare hub) of a larger model: position the cup and bore from the WHOLE
        # model's axial extent, exactly as when carving the fused impeller.
        from types import SimpleNamespace

        bb = SimpleNamespace(zmin=float(z_bounds[0]), zmax=float(z_bounds[1]))
    eps = 0.5
    cav_r = float(mount.cavity_dia_mm) / 2.0 + clear
    cav_h = float(mount.cavity_depth_mm) + eps
    z0 = bb.zmin - eps
    cutter = cq.Solid.makeCylinder(cav_r, cav_h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1))
    result = shape.cut(cutter)
    grip_msg = ""
    if layout is not None:
        _cav_r, r_center, grip_r = layout
        protrude = grip_r - (r_center - cav_r)
        bore_r = float(mount.rear_bore_dia_mm or 0.0) / 2.0
        if r_center - grip_r <= bore_r + 0.3:
            grip_msg = f"; grip skipped (would collide with {mount.rear_bore_dia_mm:.0f} mm bore)"
        elif r_center + grip_r > hub_radius_mm - 0.05:
            grip_msg = (
                f"; grip skipped (Ø{grip_d:.1f} mm pads need hub radius "
                f">= {r_center + grip_r + 0.05:.1f} mm)"
            )
        else:
            pads = None
            for k in range(n_grip):
                a = 2.0 * math.pi * k / n_grip
                x = r_center * math.cos(a)
                y = r_center * math.sin(a)
                # Start the FUSED pad flush at the rear face (bb.zmin), not at the cutter's
                # z0 = bb.zmin - eps: the cut may overshoot the face for a clean break, but a
                # fused pad inheriting that overshoot leaves a nub sticking out the back. Height
                # cav_h keeps the top embedded just past the cavity floor for a clean fuse.
                pad = cq.Solid.makeCylinder(
                    grip_r, cav_h,
                    cq.Vector(x, y, bb.zmin), cq.Vector(0, 0, 1),
                )
                pads = pad if pads is None else pads.fuse(pad)
            result = result.fuse(pads)
            grip_msg = (
                f" + {n_grip}×Ø{grip_d:.1f} mm grip pads "
                f"(+{protrude:.2f} mm into cup, +{clear:.2f} mm radial clearance)"
            )
    try:
        result = result.clean()
    except Exception:  # noqa: BLE001
        pass
    if mount.rear_bore_dia_mm and mount.rear_bore_dia_mm > 0:
        h = (bb.zmax - bb.zmin) + 2 * eps
        bore = cq.Solid.makeCylinder(
            mount.rear_bore_dia_mm / 2.0, h,
            cq.Vector(0, 0, bb.zmin - eps), cq.Vector(0, 0, 1),
        )
        result = result.cut(bore)

    msg = (f"cup cavity {mount.cavity_dia_mm:.0f} mm x {mount.cavity_depth_mm:.0f} mm deep"
           + (f" + {mount.rear_bore_dia_mm:.0f} mm center bore" if mount.rear_bore_dia_mm else "")
           + grip_msg)
    return cq.Workplane(obj=result), True, msg


def _blade_angles_rad(params: BladeParams) -> np.ndarray:
    """Circumferential blade angles [rad]: the design's uneven pattern, else equal spacing."""
    if params.blade_angles_deg is not None:
        return np.radians(np.asarray(params.blade_angles_deg, float))
    n = params.n_blades
    return np.array([k * 2.0 * np.pi / n for k in range(n)])


def balance_summary(params: BladeParams, rpm: float) -> dict:
    """Static rotor balance from the blade angular pattern (identical unit blades).

    Equal-spaced or balanced-uneven patterns null out; only a broken/asymmetric pattern leaves a
    residual, for which we report the counterweight and the centrifugal force it would otherwise
    throw at the given RPM (radii normalized, so force is a relative red-flag, not an absolute N)."""
    ang = _blade_angles_rad(params)
    u = static_unbalance(ang)
    mr, cw_angle = required_counterweight(ang)
    omega = rpm * 2.0 * np.pi / 60.0
    return {
        "n_blades": int(params.n_blades),
        "even_spacing": params.blade_angles_deg is None,
        "normalized_unbalance": round(float(u.normalized), 6),
        "balanced": bool(u.normalized <= 1e-6),
        "counterweight_mr": round(float(mr), 6),
        "counterweight_angle_deg": round(float(np.degrees(cw_angle)), 1),
        "residual_force_rel": round(float(residual_force(u.normalized, omega)), 4),
    }


def recommend_print_settings(material: str = DEFAULT_MATERIAL,
                             nozzle_mm: float = DEFAULT_NOZZLE_MM) -> dict:
    """Print-settings recommendation for a fan blade in the given material."""
    material = material if material in MATERIALS else DEFAULT_MATERIAL
    mat = MATERIALS[material]
    nozzle_c, bed_c = PRINT_TEMPS_C.get(material, PRINT_TEMPS_C[DEFAULT_MATERIAL])
    nozzle_mm = float(nozzle_mm)
    return {
        "material": material,
        "nozzle_c": nozzle_c,
        "bed_c": bed_c,
        "nozzle_mm": nozzle_mm,
        "body_wall_mm": body_wall_mm(nozzle_mm),
        "tip_wall_mm": tip_wall_mm(nozzle_mm),
        "heat_deflection_c": mat.heat_deflection_c,
        "material_note": mat.note,
        "blade_suitable": mat.blade_suitable,
        "runout_mm": 0.0,
        "ovality_mm": 0.0,
        **BLADE_PRINT_RULES,
    }


def mount_hub_params(params: BladeParams, mount) -> tuple[BladeParams, str]:
    """Grow the hub so the motor cup has a floor (QA-18), all extra height below the blades (QA-44).

    The hub must be at least ``mount.min_hub_height_mm`` tall, and never shorter than the cup plus
    one wall. Growth is ``hub_height_mm = need`` and ``blade_hub_z_mm += Δh/2`` so the intake face
    stays put and the motor face drops. Returns ``(params, note)``; ``params`` is returned
    unchanged (same object, empty note) when the hub is already tall enough.
    """
    import dataclasses

    from fansim.geometry.blade import _hub_axial_range

    need = max(float(getattr(mount, "min_hub_height_mm", 0.0) or 0.0),
               float(mount.cavity_depth_mm) + float(getattr(mount, "min_wall_mm", 0.0) or 0.0))
    z0, z1 = _hub_axial_range(params)
    have = z1 - z0
    if have >= need - 1e-6:
        return params, ""
    delta = need - have
    bias = float(getattr(params, "blade_hub_z_mm", 0.0) or 0.0)
    grown = dataclasses.replace(
        params, hub_height_mm=need, blade_hub_z_mm=bias + delta / 2.0)
    return grown, f"hub grown {have:.1f} → {need:.1f} mm to hold the motor cup"


def build_impeller_with_mount(params: BladeParams, mount) -> tuple[cq.Workplane, bool, str]:
    """Build the aero impeller solid and carve the motor cup (+ grips) into the hub.

    CFD/Assess keep using ``build_impeller`` alone (solid hub). Print + optional preview
    use this so the STL includes the hub opening that matches the commercial motor.
    A hub too short for the cup is grown first (``mount_hub_params``); the message says so.
    """
    params, grow_note = mount_hub_params(params, mount)
    model, fits, msg = _carve_with_mount(params, mount)
    return model, fits, (f"{grow_note}; {msg}" if grow_note and msg else (grow_note or msg))


def _carve_with_mount(params: BladeParams, mount) -> tuple[cq.Workplane, bool, str]:
    import math

    from fansim.geometry.blade import build_impeller_parts, fuse_impeller

    hub, blades, ring = build_impeller_parts(params)
    # QA-45: an undersized cup hub used to fuse first and raise "did not join into one solid".
    need = mount.cavity_dia_mm / 2.0 + float(getattr(mount, "grip_clearance_mm", 0.0) or 0.0) + mount.min_wall_mm
    if params.hub_radius < need:
        return cq.Workplane(obj=hub), False, "hub radius too small"
    # Fast path (roadmap §23.19): carving the fused 9-blade impeller was ~3 of ~4.5 min of an export.
    # When no blade reaches into the cup/grip zone, carve the bare hub and fuse the blades after:
    # identical solid (Stock A/B: volume and bounds equal), ~3x faster. Otherwise the original order.
    # Only the CUTS (cavity, bore) depend on order; grip pads are added material and a union
    # commutes, so the blades just have to stay outside the cavity radius.
    reach = float(mount.cavity_dia_mm) / 2.0 + float(getattr(mount, "grip_clearance_mm", 0.0) or 0.0)
    verts, _faces = blades[0].tessellate(0.2)
    r_min = min(math.hypot(v.x, v.y) for v in verts)
    # The cup is measured from the hub's motor face, not the model's lowest point: a blade corner
    # or ring below the face used to eat into the 13 mm of grip (QA-16; blades are now also cut
    # at that face, clip_blade_below).
    hub_face = float(hub.BoundingBox().zmin)
    if r_min > reach + 0.05:
        bb = cq.Compound.makeCompound([hub, *blades] + ([ring] if ring is not None else [])).BoundingBox()
        carved, fits, msg = carve_motor_mount(
            cq.Workplane(obj=hub), mount, params.hub_radius, z_bounds=(hub_face, bb.zmax))
        if not fits:
            return cq.Workplane(obj=hub), False, msg
        return cq.Workplane(obj=fuse_impeller(carved.val(), blades, ring)), True, msg
    model = cq.Workplane(obj=fuse_impeller(hub, blades, ring))
    return carve_motor_mount(model, mount, params.hub_radius,
                             z_bounds=(hub_face, float(model.val().BoundingBox().zmax)))


def export_print_ready(
    params: BladeParams,
    out_stl: str | Path,
    *,
    bore: BoreSpec | None = None,
    mount=None,                       # a MotorMount to carve a real cup cavity (supersedes `bore`)
    tolerance: float = 0.02,          # finer than CFD export (0.05) — smooth printed surfaces
    angular_tolerance: float = 0.1,
    also_step: bool = True,
    print_id: str | None = None,
) -> WatertightReport:
    """Build the impeller, carve the motor mount (or a simple bore), export a fine STL, return the
    watertight report (with mount_fits/mount_msg when a MotorMount is given).

    When ``also_step`` is True (default), write a sibling ``.step`` B-rep next to the STL (§20.1).
    ``print_id`` engraves the Crockford code on the +Z hub (roadmap 28.3) when the hub is wide enough.
    """
    out_stl = Path(out_stl)
    mount_fits, mount_msg = None, ""
    if mount is not None:
        model, mount_fits, mount_msg = build_impeller_with_mount(params, mount)
    else:
        model = build_impeller(params)
        if bore is not None:
            model = bore_hub(model, bore)
    if print_id:
        from fansim.geometry.blade import _hub_axial_range
        from fansim.manufacturability.print_id_mark import engrave_print_id

        bore_r = 0.0
        if mount is not None:
            bore_r = float(getattr(mount, "rear_bore_dia_mm", 0.0) or 0.0) / 2.0
        elif bore is not None:
            bore_r = float(bore.bore_dia_mm) / 2.0
        # Hub +Z face, not the impeller bounding-box top: leaned blades (t9002) sit above
        # the hub, and a cutter there never hits the face.
        z_top = float(_hub_axial_range(params)[1])
        model = engrave_print_id(
            model, print_id, z_top=z_top, hub_radius=float(params.hub_radius),
            bore_r=bore_r,
        )
    export_stl(model, out_stl, tolerance=tolerance, angular_tolerance=angular_tolerance)
    if also_step:
        export_step(model, out_stl.with_suffix(".step"))
    rep = watertight_report(out_stl)
    rep.mount_fits, rep.mount_msg = mount_fits, mount_msg
    return rep


def export_id_coupon(
    out_stl: str | Path,
    code: str,
    *,
    hub_radius: float = 21.5,
    bore_r: float = 10.0,
    height_mm: float = 8.0,
    tolerance: float = 0.02,
    angular_tolerance: float = 0.1,
    also_step: bool = True,
) -> WatertightReport:
    """Short hub washer with the print-id on +Z. Re-print this to check T3, not a full fan.

    Print with the marked face on the bed (no supports on the glyphs).
    """
    from fansim.manufacturability.print_id_mark import engrave_print_id

    out_stl = Path(out_stl)
    disk = cq.Workplane("XY").circle(float(hub_radius)).circle(float(bore_r)).extrude(float(height_mm))
    model = engrave_print_id(
        disk, code, z_top=float(height_mm), hub_radius=float(hub_radius), bore_r=float(bore_r),
    )
    export_stl(model, out_stl, tolerance=tolerance, angular_tolerance=angular_tolerance)
    if also_step:
        export_step(model, out_stl.with_suffix(".step"))
    return watertight_report(out_stl)


def export_hub_fit_coupon(
    out_stl: str | Path,
    mount,
    *,
    hub_radius: float = 21.5,
    height_mm: float = 6.0,
    tolerance: float = 0.05,
    angular_tolerance: float = 0.2,
    also_step: bool = False,
) -> WatertightReport:
    """Short ring with the motor-cup grip pads. Fit check only — no blades.

    Same pad-tip circle as a full export (``mount_grip_pad_layout``). The cavity is cut
    through so the part is a few millimetres tall. Either face on the bed, no supports.
    Press the motor boss into the pad ring.
    """
    import math

    from fansim.fan_spec import mount_grip_pad_layout

    layout = mount_grip_pad_layout(mount)
    if layout is None:
        raise ValueError("hub fit coupon needs grip pads on the motor mount")
    cav_r, r_center, grip_r = layout
    h = float(height_mm)
    eps = 0.5
    hub = cq.Solid.makeCylinder(float(hub_radius), h, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
    cutter = cq.Solid.makeCylinder(cav_r, h + 2.0 * eps, cq.Vector(0, 0, -eps), cq.Vector(0, 0, 1))
    result = hub.cut(cutter)
    pads = None
    n_grip = int(getattr(mount, "grip_count", 0) or 0)
    for k in range(n_grip):
        a = 2.0 * math.pi * k / n_grip
        pad = cq.Solid.makeCylinder(
            grip_r, h,
            cq.Vector(r_center * math.cos(a), r_center * math.sin(a), 0.0),
            cq.Vector(0, 0, 1),
        )
        pads = pad if pads is None else pads.fuse(pad)
    if pads is not None:
        result = result.fuse(pads)
    bore_d = float(getattr(mount, "rear_bore_dia_mm", 0.0) or 0.0)
    if bore_d > 0.0:
        bore = cq.Solid.makeCylinder(
            bore_d / 2.0, h + 2.0 * eps,
            cq.Vector(0, 0, -eps), cq.Vector(0, 0, 1),
        )
        result = result.cut(bore)
    try:
        result = result.clean()
    except Exception:  # noqa: BLE001
        pass
    out_stl = Path(out_stl)
    export_stl(cq.Workplane(obj=result), out_stl, tolerance=tolerance, angular_tolerance=angular_tolerance)
    if also_step:
        export_step(cq.Workplane(obj=result), out_stl.with_suffix(".step"))
    return watertight_report(out_stl)


def export_handedness_pair(
    params: BladeParams,
    out_dir: str | Path,
    *,
    stem: str = "impeller",
    bore: BoreSpec | None = None,
    mount=None,
    designed_omega: int = +1,
    tolerance: float = 0.02,
    angular_tolerance: float = 0.1,
    as_designed_stl: str | Path | None = None,
    print_id: str | None = None,
) -> dict[str, Path]:
    """Export as-designed + mirrored STLs with paired ``*.handedness.json`` spin metadata (§19.4).

    Returns paths keyed ``as_designed_stl``, ``as_designed_meta``, ``mirrored_stl``, ``mirrored_meta``.
    ``as_designed_stl``: an already-exported as-designed STL (+ its ``.step``) to copy instead of
    building it again — the cockpit Export just wrote it (QA-17: a third full build, ~1 min).
    """
    import shutil

    from fansim.geometry.handedness import handedness_variants, write_handedness_meta

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for variant in handedness_variants(params, designed_omega=designed_omega):
        stl = out_dir / f"{stem}_{variant.label}.stl"
        meta = out_dir / f"{stem}_{variant.label}.handedness.json"
        if variant.label == "as_designed" and as_designed_stl is not None and Path(as_designed_stl).exists():
            src = Path(as_designed_stl)
            shutil.copyfile(src, stl)
            if src.with_suffix(".step").exists():
                shutil.copyfile(src.with_suffix(".step"), stl.with_suffix(".step"))
        else:
            export_print_ready(
                variant.params, stl, bore=bore, mount=mount,
                tolerance=tolerance, angular_tolerance=angular_tolerance,
                print_id=print_id,
            )
        write_handedness_meta(variant, meta)
        paths[f"{variant.label}_stl"] = stl
        paths[f"{variant.label}_meta"] = meta
    return paths


def print_readme(name: str, params: BladeParams, material: str, report: WatertightReport,
                 balance: dict, settings: dict, bore: BoreSpec | None,
                 objectives: dict | None = None, print_id: str | None = None,
                 surface_finish: str | None = None) -> str:
    """Human-readable print sheet (Markdown) accompanying an exported finalist STL."""
    (lo, hi) = report.bounds_mm
    dia = 2.0 * max(abs(lo[0]), abs(hi[0]), abs(lo[1]), abs(hi[1]))
    depth = hi[2] - lo[2]
    title = f"# Print sheet — {print_id}" if print_id else f"# Print sheet — {name}"
    L = [title, ""]
    if print_id:
        from fansim.manufacturability.print_id import mark_will_cut

        L += [
            f"**Sharpie this on the hub (+Z, inlet): `{print_id}`**",
            "",
        ]
        bore_r = float(getattr(bore, "bore_dia_mm", 0.0) or 0.0) / 2.0 if bore is not None else 10.0
        if mark_will_cut(print_id, float(params.hub_radius), bore_r):
            L += [
                "Same code as the filename and `*_print_fit.json`. Recessed on the hub (+Z, inlet); Sharpie it if the recess is hard to read.",
                "",
                "ID engraving removes about 2 % of the hub face; its effect on airflow was not simulated.",
                "",
            ]
        else:
            L += [
                "Same code as the filename and `*_print_fit.json`. Nothing was cut on this hub "
                "(too small for the ID ring, or the code is not a valid print-id); Sharpie the code on the hub (+Z, inlet).",
                "",
            ]
    if objectives:
        bits = []
        for k, v in objectives.items():
            if k == "noise_swl":
                bits.append(f"noise estimate {v:.1f} (not dB(A); not validated)")
            else:
                bits.append(f"{k} {v:.1f}")
        L.append("**Predicted performance (sim):** " + ", ".join(bits))
        L.append("")
    infill_pct = float(settings.get("infill_pct", 40))
    weight_g = estimate_weight_g(
        report.volume_mm3, material, infill_frac=infill_pct / 100.0,
    )
    L += [
        "## Geometry",
        f"- Blades: {params.n_blades}   hub radius: {params.hub_radius:.1f} mm",
        f"- Bounding: dia {dia:.1f} mm × depth {depth:.1f} mm",
        f"- Watertight: {'YES' if report.ok else 'NO — DO NOT PRINT (non-manifold)'} "
        f"({report.n_bodies} body, {report.n_faces} faces, {report.volume_mm3/1000:.1f} cm³)",
        f"- Predicted weight: {weight_g:.1f} g ({settings.get('material', material)}, "
        f"{infill_pct:.0f}% infill)",
        "",
        "## Motor mount",
    ]
    if report.mount_fits is True:
        L.append(f"- ✓ Motor cup carved: {report.mount_msg}. Slips over the motor.")
    elif report.mount_fits is False:
        L.append(f"- ⚠ **NOT MOUNTABLE as-is**: {report.mount_msg}. (Aero-optimal small hubs can't "
                 "house a big motor — widen the hub radius to fit, at some flow/eff cost.)")
    elif bore is None:
        L.append("- Solid hub, NO motor interface modeled. Add a cavity/bore before mounting.")
    if bore is not None and report.mount_fits is None:
        kind = "through-hole" if (bore.through or bore.depth_mm is None) else f"{bore.depth_mm:.1f} mm blind"
        L.append(f"- Center bore: **{bore.bore_dia_mm:.2f} mm dia** ({kind})"
                 + (f", radial set-screw {bore.set_screw_dia_mm:.1f} mm" if bore.set_screw_dia_mm else ""))
        if bore.placeholder:
            L.append("- ⚠ **PLACEHOLDER diameter** — measure your motor's shaft/boss and re-export "
                     "with the real value before printing. This number is a guess.")
    L += [
        "",
        "## Material & print settings",
        f"- Material: **{settings['material']}** (nozzle {settings['nozzle_c']} °C, bed {settings['bed_c']} °C, "
        f"softens ~{settings['heat_deflection_c']:.0f} °C — {settings['material_note']})",
        f"- Nozzle diameter: **{settings.get('nozzle_mm', 0):.1f} mm** "
        f"(printability gate: body ≥ {settings.get('body_wall_mm', 0):.1f} mm / "
        f"two lines, tip ≥ {settings.get('tip_wall_mm', 0):.1f} mm / one line)",
        f"- Layer height: {settings['layer_height_mm']} mm   walls: {settings['wall_loops']}   "
        f"infill: {settings['infill_pct']}%",
        f"- Orientation: {settings['orientation']}",
        f"- Supports: {settings['supports']}",
        f"- Seam: {settings['seam']}   brim: {settings['brim']}",
        f"- Cooling: {settings['cooling']}",
        "",
        "## Tip gap, runout and ovality",
    ]
    from fansim.structural.tip_gap_ring import format_gap_ring_lines
    from fansim.fan_bem import DEFAULT_TIP_GAP_MM
    L += format_gap_ring_lines(
        float(settings.get("tip_gap_mm", DEFAULT_TIP_GAP_MM)),
        float(settings.get("runout_mm", 0.0) or 0.0),
        float(settings.get("ovality_mm", 0.0) or 0.0),
    )
    L += [
        "",
        "## Printability",
    ]
    nozzle_for_gate = settings.get("nozzle_mm", DEFAULT_NOZZLE_MM)
    grade = grade_printability(params, nozzle_mm=nozzle_for_gate)
    L.append(f"- **{grade.summary}**")
    for f in grade.factors[:3]:
        if f.severity > 0.15:
            L.append(f"  - {f.name} ({f.severity*100:.0f}%): {f.note}")
    pr = check_printability(params, nozzle_mm=nozzle_for_gate)
    for w in pr.warnings:
        L.append(f"  - ⚠ {w}")
    from fansim.manufacturability.angle_check import check_card_section
    L += check_card_section(params)
    from fansim.manufacturability.surface_finish import finish_section
    L += finish_section(surface_finish)
    L += [
        "",
        "## Balance",
    ]
    if balance["balanced"]:
        L.append(f"- ✓ Statically balanced ({'even' if balance['even_spacing'] else 'balanced-uneven'} "
                 f"spacing, residual {balance['normalized_unbalance']:.2e}).")
    else:
        L.append(f"- ⚠ Residual static unbalance {balance['normalized_unbalance']:.3f}. Add a "
                 f"counterweight (m·r {balance['counterweight_mr']:.3f}) at "
                 f"{balance['counterweight_angle_deg']:.0f}°, or test-spin and trim the heavy blade.")
    L += [
        "",
        "screening mesh: compare designs, not absolute airflow; Stock reads about 5 % low",
        "",
        "*Print at your own risk — printed blades are a relative-comparison baseline, not a "
        "Noctua replacement. Tip clearance and balance matter; spin up gently the first time.*",
    ]
    return "\n".join(L)
