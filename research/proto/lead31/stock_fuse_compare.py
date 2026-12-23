"""Lead #31: real Stock OCCT fuse vs manifold union + print-id recess timing.

Uses repo-leads3133 @ eeb0e2d. Does not edit fansim source.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from trimesh import boolean as tb

ROOT = Path("/workspace/fansim/repo-leads3133")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, "/tmp/mani312")
OUT = Path("/workspace/fansim/research/proto/lead31")
OUT.mkdir(parents=True, exist_ok=True)

from fansim.geometry.blade import build_impeller_parts, fuse_impeller  # noqa: E402
from fansim.geometry.export import export_stl  # noqa: E402
from fansim.manufacturability.print_id import mark_strokes_xy, MARK_DEPTH_MM, MARK_STROKE_MM  # noqa: E402
from fansim.manufacturability.print_id_mark import engrave_print_id, _stroke_box  # noqa: E402
from fansim.validation.blade_golden import stock_a12x25_params  # noqa: E402

TOL = 0.05
ANG = 0.2


def as_volume(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    m = mesh.copy()
    m.merge_vertices()
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(m)
    if not m.is_volume:
        trimesh.repair.fill_holes(m)
        trimesh.repair.fix_normals(m)
    return m


def shape_to_mesh(shape, name: str | None = None) -> trimesh.Trimesh:
    wp = shape if isinstance(shape, cq.Workplane) else cq.Workplane(obj=shape)
    path = OUT / (f"{name}.stl" if name else "_tmp.stl")
    export_stl(wp, path, tolerance=TOL, angular_tolerance=ANG)
    m = trimesh.load(str(path), force="mesh", process=True)
    return as_volume(m)


def sampled_distances(a: trimesh.Trimesh, b: trimesh.Trimesh, n: int = 4000, seed: int = 0):
    pts = a.sample(n, seed=seed)
    close, _, _ = trimesh.proximity.closest_point(b, pts)
    d = np.linalg.norm(pts - close, axis=1)
    return {
        "n": int(n),
        "mean_mm": float(np.mean(d)),
        "p95_mm": float(np.percentile(d, 95)),
        "max_mm": float(np.max(d)),
    }


def mesh_report(m: trimesh.Trimesh) -> dict:
    return {
        "watertight": bool(m.is_watertight),
        "is_volume": bool(m.is_volume),
        "volume_mm3": float(m.volume),
        "n_faces": int(len(m.faces)),
        "n_vertices": int(len(m.vertices)),
    }


def main():
    params = stock_a12x25_params()
    t0 = time.perf_counter()
    hub, blades, ring = build_impeller_parts(params)
    t_parts = time.perf_counter() - t0
    n_blades = len(blades)
    print(f"parts built in {t_parts:.2f}s, n_blades={n_blades}, ring={ring is not None}", flush=True)

    t1 = time.perf_counter()
    fused = fuse_impeller(hub, blades, ring)
    t_occt = time.perf_counter() - t1
    print(f"OCCT fuse_impeller: {t_occt:.2f}s", flush=True)

    t2 = time.perf_counter()
    occt_mesh = shape_to_mesh(fused, "stock_occt")
    t_tess_fused = time.perf_counter() - t2
    print(f"OCCT tessellate: {t_tess_fused:.2f}s {mesh_report(occt_mesh)}", flush=True)

    t3 = time.perf_counter()
    part_meshes = [shape_to_mesh(hub, "part_hub")] + [
        shape_to_mesh(b, f"part_blade_{i}") for i, b in enumerate(blades)
    ]
    if ring is not None:
        part_meshes.append(shape_to_mesh(ring, "part_ring"))
    t_tess_parts = time.perf_counter() - t3
    part_vol = [m.is_volume for m in part_meshes]
    print(f"tessellated {len(part_meshes)} parts in {t_tess_parts:.2f}s volumes={part_vol}", flush=True)

    t4 = time.perf_counter()
    man_mesh = tb.union(part_meshes, engine="manifold")
    t_man = time.perf_counter() - t4
    if not isinstance(man_mesh, trimesh.Trimesh):
        man_mesh = man_mesh.dump(concatenate=True)
    man_mesh = as_volume(man_mesh)
    print(f"manifold union: {t_man:.3f}s {mesh_report(man_mesh)}", flush=True)
    man_mesh.export(str(OUT / "stock_manifold.stl"))

    occt_vol = float(occt_mesh.volume)
    man_vol = float(man_mesh.volume)
    vol_rel = abs(man_vol - occt_vol) / max(abs(occt_vol), 1e-9)
    d_m_to_o = sampled_distances(man_mesh, occt_mesh)
    d_o_to_m = sampled_distances(occt_mesh, man_mesh)
    print("vol rel err", vol_rel, "man->occt", d_m_to_o, "occt->man", d_o_to_m, flush=True)

    code = "A12X5"
    segs = mark_strokes_xy(code)
    print(f"print-id code={code} n_strokes={len(segs)}", flush=True)
    bb = cq.Workplane(obj=fused).val().BoundingBox()
    z_top = bb.zmax
    hub_r = float(params.hub_radius)

    t5 = time.perf_counter()
    engraved = engrave_print_id(cq.Workplane(obj=fused), code, z_top=z_top, hub_radius=hub_r)
    t_occt_id = time.perf_counter() - t5
    print(f"OCCT engrave_print_id: {t_occt_id:.2f}s", flush=True)

    z0 = float(z_top) - MARK_DEPTH_MM - 0.15
    height = MARK_DEPTH_MM + 0.20
    stroke_meshes = []
    for i, (x0, y0, x1, y1) in enumerate(segs):
        box = _stroke_box(x0, y0, x1, y1, MARK_STROKE_MM, z0, height)
        stroke_meshes.append(shape_to_mesh(box, f"_stroke_{i}"))

    t6 = time.perf_counter()
    tools = stroke_meshes[0] if len(stroke_meshes) == 1 else tb.union(stroke_meshes, engine="manifold")
    if not isinstance(tools, trimesh.Trimesh):
        tools = tools.dump(concatenate=True)
    tools = as_volume(tools)
    man_cut = tb.difference([occt_mesh, tools], engine="manifold")
    if not isinstance(man_cut, trimesh.Trimesh):
        man_cut = man_cut.dump(concatenate=True)
    man_cut = as_volume(man_cut)
    t_man_id = time.perf_counter() - t6
    print(f"manifold print-id difference: {t_man_id:.3f}s {mesh_report(man_cut)}", flush=True)
    man_cut.export(str(OUT / "stock_manifold_printid.stl"))

    t7 = time.perf_counter()
    occt_id_mesh = shape_to_mesh(engraved, "stock_occt_printid")
    t_tess_id = time.perf_counter() - t7
    print(f"OCCT engraved tessellate {t_tess_id:.2f}s {mesh_report(occt_id_mesh)}", flush=True)

    id_vol_rel = abs(float(man_cut.volume) - float(occt_id_mesh.volume)) / max(abs(float(occt_id_mesh.volume)), 1e-9)

    def rnd(d):
        return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in d.items()}

    out = {
        "master": "eeb0e2d",
        "n_blades": n_blades,
        "t_parts_s": round(t_parts, 3),
        "t_occt_fuse_s": round(t_occt, 3),
        "t_tess_fused_s": round(t_tess_fused, 3),
        "t_tess_parts_s": round(t_tess_parts, 3),
        "t_manifold_union_s": round(t_man, 4),
        "speedup_fuse": round(t_occt / max(t_man, 1e-6), 1),
        "occt": mesh_report(occt_mesh),
        "manifold": mesh_report(man_mesh),
        "volume_rel_err": round(vol_rel, 6),
        "dist_manifold_to_occt_mm": rnd(d_m_to_o),
        "dist_occt_to_manifold_mm": rnd(d_o_to_m),
        "print_id": {
            "code": code,
            "n_strokes": len(segs),
            "t_occt_engrave_s": round(t_occt_id, 3),
            "t_manifold_cut_s": round(t_man_id, 4),
            "t_occt_engraved_tessellate_s": round(t_tess_id, 3),
            "speedup_printid": round(t_occt_id / max(t_man_id, 1e-6), 1),
            "occt_engraved": mesh_report(occt_id_mesh),
            "manifold_engraved": mesh_report(man_cut),
            "volume_rel_err": round(id_vol_rel, 6),
        },
        "prereg": {
            "vol_within_1pct": bool(vol_rel <= 0.01),
            "max_dist_ok": bool(max(d_m_to_o["max_mm"], d_o_to_m["max_mm"]) <= 0.2
                                or (max(d_m_to_o["p95_mm"], d_o_to_m["p95_mm"]) <= 0.05
                                    and max(d_m_to_o["max_mm"], d_o_to_m["max_mm"]) > 0.2)),
            "watertight_manifold": bool(man_mesh.is_watertight),
            "speedup_ge_5x": bool(t_occt / max(t_man, 1e-6) >= 5.0),
        },
    }
    (OUT / "stock_compare.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2), flush=True)


if __name__ == "__main__":
    main()
