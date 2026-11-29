"""Lead #36: multi-part millimetre 3MF (impeller + frame + fit coupon) via trimesh."""
from __future__ import annotations

import json
import sys
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import trimesh
from trimesh.exchange.threemf import export_3MF

sys.path.insert(0, "/workspace/fansim/repo-leads3436")

OUT = Path("/workspace/fansim/research/proto/lead36")
OUT.mkdir(parents=True, exist_ok=True)


def _volume_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load(str(path), force="mesh", process=True)
    if not isinstance(m, trimesh.Trimesh):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    return m


def _write_stl_and_mesh(solid_or_wp, path: Path) -> trimesh.Trimesh:
    from fansim.geometry.export import export_stl
    import cadquery as cq
    wp = solid_or_wp if hasattr(solid_or_wp, "val") else cq.Workplane(obj=solid_or_wp)
    export_stl(wp, path)
    return _volume_mesh(path)


def main():
    t0 = time.perf_counter()
    from fansim.cfd.domain import rig_for_impeller
    from fansim.cfd.frame import build_frame_solid
    from fansim.fan_spec import get_fan_spec
    from fansim.geometry.export import export_stl
    from fansim.manufacturability.print_export import export_fit_coupon
    from fansim.optimize.search_space import blade_from_flat, stock_blade_flat
    import cadquery as cq

    params = blade_from_flat(stock_blade_flat("a12x25"))
    # Impeller: in-repo golden STL (same Stock geometry; avoids a 27 s OCCT fuse for a format test).
    imp_stl = Path("/workspace/fansim/repo-leads3436/validation/reference/a12x25_impeller.stl")
    impeller = _volume_mesh(imp_stl)
    export_stl_imp = OUT / "impeller.stl"
    impeller.export(str(export_stl_imp))

    rig = rig_for_impeller(params, tip_gap_mm=0.5)
    frame = build_frame_solid(params, rig)
    frame_mesh = _write_stl_and_mesh(frame, OUT / "frame.stl")

    mount = get_fan_spec("a12x25").motor_mount
    coupon_path = OUT / "coupon.stl"
    export_fit_coupon(mount, coupon_path, protrusions=(0.50, 0.70, 0.90), ring_height_mm=8.0)
    coupon = _volume_mesh(coupon_path)

    # Place on a virtual bed: parts side by side in X so they don't overlap (print kit).
    def placed(mesh, x):
        m = mesh.copy()
        m.apply_translation([x - float(m.centroid[0]), -float(m.bounds[0, 1]), -float(m.bounds[0, 2])])
        return m

    gap = 15.0
    w_imp = float(impeller.extents[0])
    w_frm = float(frame_mesh.extents[0])
    w_cpn = float(coupon.extents[0])
    x0 = 0.0
    x1 = w_imp / 2 + gap + w_frm / 2
    x2 = x1 + w_frm / 2 + gap + w_cpn / 2
    parts = {
        "impeller": placed(impeller, x0),
        "frame": placed(frame_mesh, x1),
        "fit_coupon": placed(coupon, x2),
    }
    scene = trimesh.Scene(parts)
    data = export_3MF(scene)
    out_3mf = OUT / "print_kit.3mf"
    out_3mf.write_bytes(data)

    # Read unit attribute raw from the 3MF XML (not just the loader default).
    with zipfile.ZipFile(out_3mf) as z:
        model_name = next(n for n in z.namelist() if n.lower().endswith("3dmodel.model"))
        xml = z.read(model_name)
    root = ET.fromstring(xml)
    # handle namespace
    unit = root.attrib.get("unit") or root.attrib.get(
        "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}unit"
    )
    names_in_xml = []
    for el in root.iter():
        if el.tag.endswith("object") and el.attrib.get("name"):
            names_in_xml.append(el.attrib.get("name"))

    loaded = trimesh.load(str(out_3mf), force="scene")
    if not isinstance(loaded, trimesh.Scene):
        loaded = trimesh.Scene(loaded)
    geom = {k: (v if isinstance(v, trimesh.Trimesh) else trimesh.util.concatenate(v))
            for k, v in loaded.geometry.items()}
    # map names loosely
    def pick(key):
        for n, m in geom.items():
            if key in n.lower() or n.lower() in key:
                return n, m
        return None, None

    report = {"parts": {}, "unit_attr": unit, "xml_object_names": names_in_xml,
              "loaded_geometry_names": list(geom),
              "loader_metadata": getattr(loaded, "metadata", None)}
    ok_scale = True
    ok_vol = True
    ok_names = True
    stls = {"impeller": impeller, "frame": frame_mesh, "fit_coupon": coupon}
    for key, stl in stls.items():
        name, mesh = pick(key)
        if mesh is None:
            ok_names = False
            report["parts"][key] = {"found": False}
            continue
        # compare extents (placement may change origin, not size)
        ext_stl, ext_3mf = np.asarray(stl.extents, float), np.asarray(mesh.extents, float)
        scale_err = np.max(np.abs(ext_3mf - ext_stl) / np.maximum(ext_stl, 1e-9))
        v_stl, v_3mf = float(abs(stl.volume)), float(abs(mesh.volume))
        vol_err = abs(v_3mf - v_stl) / max(v_stl, 1e-9)
        ok_scale = ok_scale and (scale_err <= 0.001)
        ok_vol = ok_vol and (vol_err <= 0.01)
        report["parts"][key] = {
            "found_as": name,
            "stl_extents_mm": ext_stl.tolist(),
            "3mf_extents_mm": ext_3mf.tolist(),
            "scale_rel_err": float(scale_err),
            "stl_volume_mm3": v_stl,
            "3mf_volume_mm3": v_3mf,
            "volume_rel_err": float(vol_err),
            "stl_watertight": bool(stl.is_watertight or stl.is_volume),
            "3mf_watertight": bool(mesh.is_watertight or mesh.is_volume),
        }

    out = {
        "trimesh_version": trimesh.__version__,
        "licenses": "trimesh MIT (re-checked METADATA); 3MF exporter is in-tree trimesh (no lib3mf added)",
        "impeller_source": "validation/reference/a12x25_impeller.stl (in-repo golden; format test, no 27s fuse)",
        "3mf_path": str(out_3mf),
        "unit": unit,
        "named_parts": list(stls),
        "roundtrip": report,
        "checks": {
            "three_named_parts": all(k in str(report["loaded_geometry_names"]).lower() or
                                     any(k in (n or "").lower() for n in report["xml_object_names"] + report["loaded_geometry_names"])
                                     for k in ("impeller", "frame", "fit_coupon")),
            "unit_is_millimeter": unit in ("millimeter", "millimeters", "mm"),
            "scale_within_0p1pct": ok_scale,
            "volume_within_1pct": ok_vol,
            "names_survived": ok_names,
        },
        "slicer_check": "Kimball's — not done here; required before making 3MF the default.",
        "runtime_s": time.perf_counter() - t0,
    }
    # tighten three_named_parts
    blob = " ".join(report["xml_object_names"] + report["loaded_geometry_names"]).lower()
    out["checks"]["three_named_parts"] = all(k.replace("_", " ") in blob or k in blob or k.split("_")[0] in blob
                                            for k in ("impeller", "frame", "fit_coupon"))
    (OUT / "out.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
