# Research leads #31–33 (2026-11-10 scout batch)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Date: 2026-11-10 (America/Denver). Prereg: `prereg/research-leads31-33` @ `e08154f` (written ~09:42 MST, before any prototype).
Clone: `/workspace/fansim/repo-leads3133` @ master `eeb0e2d` (fresh clone of `handoff_in/master_eeb0e2d.bundle`; also checked against `repo-r28`). No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize / Export / Randomize UI clicks. No outside STLs. No commits in the clone; fansim source was not edited. Nothing on Kimball's PC. Does not modify `research_leads23-29_out.zip` or `research_lead30_out.zip`.

Throwaway venvs only: `/tmp/lead3133venv` (CPython 3.13, manifold3d 3.5.4, shapely 2.2.0, trimesh 5.2.0) and a cp312 manylinux wheel unpacked at `/tmp/mani312` so the r28 Python 3.12 tree could import Manifold. CadQuery / Stock builds used the r28 `.venv`.

## Verdicts

| Lead | Status | Headline |
|---|---|---|
| #31 manifold3d booleans (Apache-2.0) | **worth-it/proposed** | Real Stock union 0.209 s vs OCCT fuse 27.07 s (~129×); volume rel err 0.041 %; watertight; max sampled distance 0.026 mm / p95 0.007 mm. Print-id recess 0.220 s vs OCCT 311.38 s (QA-76). Opt-in `fuse_engine="manifold"` / `print_id_engine="manifold"`, default OCCT. Print-id cut mesh still has 4 non-manifold edges. |
| #32 motor-fit test coupon | **worth-it/proposed** | `export_fit_coupon()`: 5 short 8 mm rings, protrusions 0.50–0.90 mm (squeeze 0.15–0.55 bracketing 0.35). Reuses `MotorMount` + `carve_motor_mount`; default-pad layout matches the full cup. US 2009/0246043 A1 abandoned (2012-04-05, failure to respond). Grgić CC BY 4.0. Added export, default path unchanged. |
| #33 Kiri:Moto / shapely dropout | **worth-it/proposed** (shapely fallback; Kiri itself **not-worth-it** as a bundled path) | Kiri/grid-apps is MIT but needs Node ≥ 22, ~91 MB unpacked *direct* npm deps, and `@salusoft89/planegcs` is LGPL-2.0-or-later. The trimesh+shapely layer-shrink check flags a 0.25 mm TE wedge and a 0.2 mm sliver and leaves an 8 mm block alone. Optional helper, not wired into export. |

All three pre-registered worth-it gates passed (for #33 via the fallback arm of the AND/OR). Patches are proposals only; `git apply --check` is clean on `eeb0e2d`, sequentially and each alone. **Not applied.**

---

## #31 Manifold mesh booleans vs a real Stock OCCT fuse

**Licence (L0).** manifold3d 3.5.4 wheel: Apache-2.0 (PyPI classifier + shipped `licenses/LICENSE` + `AUTHORS`). `ldd` on the manylinux cp312 `.so` shows only libstdc++/libm/libgcc/libc — no `libtbb`. Upstream builds with `MANIFOLD_PAR=ON` and `USE_BUILTIN_TBB=ON`, so oneTBB is statically linked (Apache-2.0). CrossSection almost certainly embeds Clipper2 (Boost Software License). The wheel dist-info does **not** ship a separate Clipper2 or TBB notice — if we vendor or pin the wheel, document those bundled notices. No GPL/AGPL/NC/ND. Criterion (a) **PASS**.

**Prototype.** `research/proto/lead31/stock_fuse_compare.py` against Stock (9-blade, no ring) on `eeb0e2d`:

| Step | Time | Mesh |
|---|---|---|
| `build_impeller_parts` | 13.29 s | — |
| OCCT `fuse_impeller` | **27.07 s** | — |
| OCCT tessellate fused solid | 2.64 s | watertight, volume **42959.480 mm³**, 87 966 faces |
| Tessellate 10 parts | 1.86 s | all volumes |
| manifold3d union of those parts | **0.209 s** | watertight, volume **42941.943 mm³**, 91 454 faces |

- Volume rel err **0.000408 (0.041 %)** — well inside the 1 % gate (c). About 17.5 mm³, consistent with tessellation, not a missing blade.
- Both meshes watertight / `is_volume` after `process=True` (raw OCCT STL with `process=False` is *not* a volume — 263 898 boundary edges; `merge_vertices` / `process=True` is required). Criterion (b) **PASS**.
- 4 000-point sampled surface distance, each way: max **0.0259 mm**, p95 **0.0067 mm** (other way max 0.0259 / p95 0.0060). Under the 0.2 mm / 0.05 mm fail line. Criterion (d) **PASS**.
- Speedup **~129×** vs the 27.07 s fuse (still ~14× if you add tessellation of parts + union vs fuse + tessellate). Criterion (e) **PASS**.

**Print-id / QA-76.** Code `A12X5`, 20 strokes, one-by-one OCCT `shape.cut` in `print_id_mark.py`: **311.38 s** (same order as the cited 356 s vs 41.7 s). `trimesh.boolean` union of the stroke tools failed ("Not all meshes are volumes") because overlapping glyph corners are not individually valid volumes. Native `manifold3d` batch union of the strokes, then one difference: **0.220 s**, cut volume 42949.16 vs uncut 42959.48 (Δ **10.3 mm³**, plausible for 0.5 mm deep strokes). Converted mesh is **not fully watertight** (`is_volume` false, 4 non-manifold edges after `process=True`). Documented honestly; cleanup is a follow-up, not a reason to keep the 5-minute OCCT loop. Criterion (e) also passes on this path alone.

**Patch.** `docs/qa/patches/manifold-fuse.patch` — adds `fansim/geometry/manifold_boolean.py` (`union_meshes`, `difference_meshes`, `fuse_impeller_mesh`), `engrave_print_id_mesh`, and opt-in kwargs on `export_print_ready`:

- `fuse_engine="occt"` (default) / `"manifold"`
- `print_id_engine="occt"` (default) / `"manifold"`

`manifold3d` is an optional extra, not a required dep. STEP stays OCCT: `also_step` is skipped when `fuse_engine="manifold"` (no secret 27 s fuse). When only the print-id engine is manifold, the STEP is the solid *before* the glyph cut. Manifold mount path carves the bare hub in OCCT then unions the blades (the usual Stock fast path); designs whose blades reach into the cup raise a clear error and should stay on OCCT. Tests: `tests/test_manifold_boolean.py` (union/difference of boxes).

**Revisit if** the print-id cut can be made watertight (repair / slightly thicker stroke union), or if a design needs cup-carve-after-fuse on the mesh path.

---

## #32 Motor-fit test coupon + Grgić / US 2009/0246043

**Licence / patent.** Grgić et al. 2023 (Dimensional accuracy of FDM, SERBIATRIB) is CC BY 4.0 (Crossref; already cited as published FDM fit offsets — we used our own coupon geometry plus already-cited numbers, not the paper's figures). US **2009/0246043 A1** (Nidec Sankyo, Otsubo, "Fan motor"): Google Patents legal event **2012-04-05 STCB, ABANDONED -- FAILURE TO RESPOND TO AN OFFICE ACTION**. It is a published application, never issued. The claims are about a *rotor yoke press-fitted into an impeller with radial ribs and gap spaces* (plus thermal-weld details), not a generic printed motor-cup fit coupon. Tracker already notes Nidec US8029251B2 expired. Not legal advice. Criteria (a) and (d) **PASS**.

**Prototype.** `research/proto/lead32/export_fit_coupon_proto.py` + `fit_coupon.stl`:

- Reuses `fan_spec.MotorMount` (Stock A12x25: cavity 37.25 × 13 mm, rear bore 20 mm, 20 × Ø2.4 mm pads, clearance 0.35, protrude 0.7) and `carve_motor_mount`.
- 5 rings, 8 mm tall (cavity depth shortened to ~7 mm so the cup does not punch through; full cup stays 13 mm).
- Protrusions **0.50, 0.60, 0.70, 0.80, 0.90 mm** → squeeze **0.15, 0.25, 0.35, 0.45, 0.55 mm**, bracketing today's 0.35 mm.
- At default 0.70 mm, `mount_grip_pad_layout` is identical to the full-depth cup: cav_r **18.975**, r_center **19.475**, grip_r **1.2**.
- Plate watertight, volume **21134.86 mm³**; ~3.5 s to build. Criteria (b)(c)(e) **PASS**.

**Patch.** `docs/qa/patches/export-fit-coupon.patch` — adds `export_fit_coupon()` to `print_export.py`. Not called from `export_print_ready`. Test: `tests/test_fit_coupon.py` (3 rings, layout match, watertight). ~3 s.

**Revisit if** a first print of the coupon (on the real motor) wants a different protrusion set, or a taller ring that includes the full 13 mm cavity.

---

## #33 Kiri:Moto headless vs trimesh+shapely dropout fallback

**Kiri feasibility (light only — no full Node install).** grid-apps / Kiri:Moto is MIT; engines field says `node>=22`. 34 runtime deps from package.json, metadata unpacked size **~91.0 MB** (not a full `node_modules` with transitives — a real install would be larger). GitHub repo size was listed around 69 151 KB. Licence mix of those 34:

- 25 MIT, plus a few MIT-via-type, 1 ISC, 1 Apache-2.0, 1 BSD-2-Clause, 1 Artistic-2.0 (`npm` itself, ~12 MB)
- `@fortawesome/fontawesome-free`: CC-BY-4.0 AND OFL-1.1 AND MIT (~24.7 MB)
- `jszip`: MIT OR GPL-3.0-or-later (can choose MIT)
- **`@salusoft89/planegcs` 1.3.0: LGPL-2.0-or-later (~0.85 MB)** — a problem if vendored/bundled into an MIT app

Kiri is **not-worth-it as a default or vendored extra** (Node ≥ 22, heavy tree, LGPL dep). Kimball already slices elsewhere. Licence of Kiri itself is fine; the tree is not.

**Dropout fallback (preferred).** `research/proto/lead33/layer_dropout.py` and patch helper `fansim/manufacturability/layer_dropout.py`:

- `trimesh.intersections.mesh_plane` + shapely `set_precision` / `polygonize` (no networkx — `path.to_planar` would have pulled it).
- Shrink by half the line width (0.2 mm at 0.4 mm line). Flag if a region vanishes, the section is uniformly thinner than the line, or shrink eats **> 0.5 mm** of envelope beyond a uniform inset rim (needed for a tapered TE: global min-width of the wedge section is ~2 mm, but the 0.25 mm tip is eaten by ~1.10 mm extra).
- Results (layer 0.4 mm, line 0.4 mm):

| Mesh | Layers checked | Dropout layers |
|---|---|---|
| thin TE wedge (2.0 → 0.25 mm over 15 mm chord, 20 mm span) | 50 | **50** (extra_eaten 1.097 mm) |
| 0.2 mm sliver box | 15 | **15** (area after shrink 0) |
| 8 mm thick block | 25 | **0** |

`pass: true`. shapely 2.2.0 is BSD-3-Clause; trimesh is already a required dep. shapely is optional, not added to `pyproject.toml`. Criterion **PASS** on the fallback arm.

**Patch.** `docs/qa/patches/layer-dropout.patch` — adds `layer_dropout_report()`. Not imported from `__init__`, not wired into export / Assess / Sweep. Test: `tests/test_layer_dropout.py`.

**Revisit if** a later finalist path wants real grams / print time (then a *user-local* slicer CLI, not a bundled Kiri), or if dropout should be called automatically on print-ready STLs.

---

## Patches (not applied)

| Patch | Default behaviour | `git apply --check` on `eeb0e2d` |
|---|---|---|
| `docs/qa/patches/manifold-fuse.patch` | OCCT (new kwargs default `"occt"`) | clean (also sequential with the others) |
| `docs/qa/patches/export-fit-coupon.patch` | unchanged (added function only) | clean |
| `docs/qa/patches/layer-dropout.patch` | unchanged (added helper only) | clean |

## Effort / gain
- #31: S to land the opt-in flag; follow-up S for print-id watertight cleanup. Large wall-time win on Export / QA-76.
- #32: S (function is written); one print-and-fit session on the real motor is Kimball's.
- #33: S for the dropout helper (done). Kiri integration parked / not recommended to vendor.
