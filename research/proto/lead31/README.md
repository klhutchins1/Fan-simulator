# lead 31 smoke test (2026-11-10, scout run)
Synthetic only: 9 twisted cambered-plate blade meshes (36 chord x 30 span pts, 4,200 faces each) + 128-segment hub
cylinder, unioned with `trimesh.boolean.union(..., engine="manifold")` (trimesh + manifold3d 3.5.4, fresh uv venv in /tmp).
Result on the box: union 186 ms, watertight=True, 39,690 faces; motor-cup cylinder difference 43 ms, watertight=True.
NOT a comparison against fansim's OCCT fuse (cadquery not installed in this venv) — QA should time it on real
`build_impeller_preview` meshes and diff volume/area vs the OCCT-fused STL.
Run: `uv venv && uv pip install trimesh manifold3d numpy scipy && python manifold_union_smoke.py`
