"""Lead #33 fallback: layer-shrink dropout check (trimesh + shapely). No slicer, no Node."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from shapely import set_precision
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import linemerge, polygonize, unary_union

OUT = Path("/workspace/fansim/research/proto/lead33")
OUT.mkdir(parents=True, exist_ok=True)


def section_polygons(mesh: trimesh.Trimesh, z: float) -> list[Polygon]:
    """Slice mesh at z with trimesh.intersections (no networkx) and polygonize."""
    segs = trimesh.intersections.mesh_plane(
        mesh, plane_normal=np.array([0.0, 0.0, 1.0]), plane_origin=np.array([0.0, 0.0, z])
    )
    if segs is None or len(segs) == 0:
        return []
    xy = np.asarray(segs, float)[:, :, :2]
    lines = [set_precision(LineString(s), 1e-6) for s in xy if np.linalg.norm(s[0] - s[1]) > 1e-12]
    if not lines:
        return []
    merged = unary_union(lines)
    polys = [p for p in polygonize(merged) if isinstance(p, Polygon) and not p.is_empty and p.area > 1e-8]
    return polys


def dropout_layers(mesh: trimesh.Trimesh, layer_h=0.2, line_width=0.4) -> dict:
    inset = 0.5 * float(line_width)
    z0, z1 = float(mesh.bounds[0, 2]), float(mesh.bounds[1, 2])
    zs = np.arange(z0 + 0.5 * layer_h, z1 - 1e-9, layer_h)
    hits = []
    n_checked = 0
    for z in zs:
        polys = section_polygons(mesh, float(z))
        if not polys:
            continue
        n_checked += 1
        before = unary_union(polys)
        after = before.buffer(-inset, join_style=2)
        vanished = 0
        parts = list(before.geoms) if hasattr(before, "geoms") else [before]
        for p in parts:
            sh = p.buffer(-inset, join_style=2)
            if p.area > 1e-6 and (sh.is_empty or sh.area <= 1e-6):
                vanished += 1
        lost = before.area > 1e-6 and (after is None or after.is_empty or after.area <= 1e-6)
        # min width of the *whole* section (flags a uniformly thin sliver, not a local TE taper)
        min_w = None
        try:
            pts = np.vstack([np.asarray(p.exterior.coords) for p in parts])
            c = pts.mean(0)
            _, _, vh = np.linalg.svd(pts - c, full_matrices=False)
            rot = (pts - c) @ vh[:2].T
            min_w = float((rot.max(0) - rot.min(0)).min())
        except Exception:
            min_w = None
        thin = min_w is not None and min_w < line_width - 1e-9
        # Local thin features (tapered TE): shrink eats more than a uniform inset rim.
        extra_eaten = 0.0
        if after is not None and not after.is_empty:
            bb, ba = before.bounds, after.bounds
            extra_eaten = max(
                (ba[0] - bb[0]) - inset,
                (ba[1] - bb[1]) - inset,
                (bb[2] - ba[2]) - inset,
                (bb[3] - ba[3]) - inset,
                0.0,
            )
        feature_lost = extra_eaten > 0.5  # mm of envelope eaten beyond the inset rim
        if lost or vanished or thin or feature_lost:
            hits.append({
                "z_mm": round(float(z), 3),
                "area_before_mm2": round(float(before.area), 3),
                "area_after_mm2": round(float(0.0 if after is None or after.is_empty else after.area), 3),
                "vanished_islands": vanished,
                "min_width_mm": None if min_w is None else round(min_w, 3),
                "extra_eaten_mm": round(float(extra_eaten), 3),
            })
    return {
        "layer_h_mm": layer_h,
        "line_width_mm": line_width,
        "inset_mm": inset,
        "n_layers_checked": n_checked,
        "n_dropout_layers": len(hits),
        "hits": hits[:12],
    }


def make_thin_te_solid(thick=2.0, thin=0.25, span=20.0, chord=15.0) -> trimesh.Trimesh:
    w0, w1 = thick, thin
    pts = np.array([
        [0, 0, 0], [w0, 0, 0], [w1, chord, 0], [0, chord, 0],
        [0, 0, span], [w0, 0, span], [w1, chord, span], [0, chord, span],
    ], float)
    faces = [
        [0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6],
        [0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2],
        [2, 6, 7], [2, 7, 3], [3, 7, 4], [3, 4, 0],
    ]
    m = trimesh.Trimesh(vertices=pts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def main():
    thin = make_thin_te_solid()
    thick = trimesh.creation.box(extents=(8.0, 8.0, 10.0))
    thin.export(str(OUT / "thin_te.stl"))
    r_thin = dropout_layers(thin, layer_h=0.4, line_width=0.4)
    r_thick = dropout_layers(thick, layer_h=0.4, line_width=0.4)
    # also a standalone sliver thinner than the line
    sliver = trimesh.creation.box(extents=(0.2, 8.0, 6.0))
    r_sliver = dropout_layers(sliver, layer_h=0.4, line_width=0.4)
    out = {
        "thin_te_wedge_0.25mm": {**r_thin, "extents": thin.extents.tolist()},
        "thick_block_8mm": {**r_thick, "extents": thick.extents.tolist()},
        "sliver_0.2mm": {**r_sliver, "extents": sliver.extents.tolist()},
        "flags_thin_te_wedge": r_thin["n_dropout_layers"] > 0,
        "flags_sliver": r_sliver["n_dropout_layers"] > 0,
        "flags_thick": r_thick["n_dropout_layers"] > 0,
        "pass": bool(r_thin["n_dropout_layers"] > 0 and r_sliver["n_dropout_layers"] > 0
                     and r_thick["n_dropout_layers"] == 0),
        "deps": "trimesh + shapely (BSD-3); no networkx, no Node, no Kiri",
    }
    (OUT / "out.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
