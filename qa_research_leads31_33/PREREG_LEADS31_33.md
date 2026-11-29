# Pre-registration: research leads #31–33 (2026-11-10 scout batch)

**Written:** 2026-11-10 ~09:42 MST, before any Stock OCCT/manifold timing, volume/area
diff, wheel-license unpack, coupon STL export, patent-page fetch, Node/npm size check,
or shapely dropout prototype for these leads.
**Code under test:** latest box master `eeb0e2d` (`repo-r28` or a fresh clone of
`handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md §31–33 text; LEADS_TRACKER.md rows 41–43
(status `new`; #31 already notes a *synthetic* 9-blade 0.19 s smoke, not a Stock build);
filenames `geometry/blade.py`, `manufacturability/print_id_mark.py`,
`manufacturability/print_export.py`, `fan_spec.py` `MotorMount`, `mount_gauge.py`.
No Stock fuse times, no volume/Hausdorff numbers, no wheel LICENSE contents, no coupon
meshes, no US 2009/0246043 status, no Node install size, no dropout-layer flags.
**Scope:** leads #31–33 only. No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize /
Export / Randomize UI clicks. No outside STLs. No commits in investigation clones.
Patches under `docs/qa/patches/` only; behaviour-changing paths off by default.
Nothing on Kimball's PC. Do not modify research_leads23-29_out.zip or research_lead30_out.zip.
**Outputs planned (after data):** `docs/qa/notes/research-leads31-33-2026-11-10.md`,
patches if worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads31-33_out.zip` with manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL). Bundled native libs
  in a wheel count. Attribution-required CC BY is OK with citation.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #31 manifold3d booleans (Apache-2.0) via trimesh
**Prototype:** time a *real* Stock impeller OCCT fuse vs a manifold union of the same
tessellated parts; check watertightness, volume, and a surface-distance (e.g. Hausdorff
or sampled max distance) vs the OCCT solid. Recheck Apache-2.0 and inspect bundled
native-library licenses in the manifold3d wheel. Also time the print-id recess cut
(QA-76: one-by-one strokes in `print_id_mark.py`) on manifold.

**worth-it/proposed** if ALL of:
- (a) Apache-2.0 confirmed and bundled wheel libs are permissive (or clearly documented
  and acceptable; GPL/AGPL/NC/ND in the wheel → reject or blocked);
- (b) manifold Stock union is watertight;
- (c) volume agrees with OCCT to within 1 % (or a documented tighter/looser bound if
  that is physically ~one layer of tessellation error — fail if volume/area is wildly off);
- (d) surface distance is small relative to print/CFD use (pre-registered fail if max
  sampled distance > 0.2 mm on Stock, unless clearly a tessellation artefact at a sharp
  edge and 95th percentile is ≤ 0.05 mm);
- (e) wall time is at least 5× faster than OCCT on the same Stock build, or the print-id
  recess path is similarly sped up enough to address QA-76's order-of-magnitude gap;
- (f) can be an opt-in `fuse_engine="manifold"` (default remains OCCT) for STL-only;
  STEP stays on OCCT.

**not-worth-it** if geometry disagrees beyond (c)/(d), is not watertight, is not clearly
faster, or licence fails.

**blocked** if a real Stock OCCT build cannot be produced without forbidden UI/CFD, or
the wheel license cannot be inspected.

### #32 motor-fit test coupon + Grgić FDM offsets
**Prototype:** `export_fit_coupon()` (or equivalent standalone) exporting 4–5 short rings
with grip-pad protrusion bracketing 0.35 mm squeeze; confirm reuse of `fan_spec.MotorMount`
and geometric match to the real cup (same bore, pad count/shape family, shorter axial
length). Quick patent check of US 2009/0246043. Recheck Grgić CC BY 4.0 if fetched.

**worth-it/proposed** if ALL of:
- (a) Grgić CC BY 4.0 holds (or we use only our own coupon geometry + already-cited
  numbers); SERBIATRIB used only as cited numbers if its licence stays unchecked;
- (b) coupon reuses MotorMount / existing cup+pad carve (not a one-off invented cup);
- (c) 4–5 rings, protrusions bracket the current 0.35 mm squeeze (include a value at or
  below and at or above today's 0.7 mm protrusion / 0.35 mm oversize);
- (d) cheap patent check: US 2009/0246043 not a live claim that blocks a generic pad
  coupon (expired/abandoned/unrelated → OK; live distinctive claim → document and maybe
  blocked or redesign);
- (e) effort remains S; default export path unchanged (coupon is an added export).

**not-worth-it** if the coupon cannot reuse MotorMount or does not match the real cup.

**blocked** if a live patent clearly covers the coupon geometry we would ship.

### #33 Kiri:Moto headless slicer / trimesh+shapely dropout fallback
**Prototype:** *light* feasibility only for Kiri (Node install size, licence of npm deps
from package-lock/package.json — do not pull a huge Node tree if size is already clearly
heavy). Prefer prototyping the trimesh+shapely layer-shrink dropout fallback on a small
mesh (synthetic thin-TE solid or a cheap Stock STL if already on the box). No huge deps.

**worth-it/proposed** if:
- the shapely/trimesh dropout fallback flags a known-thin region and leaves a thick
  region, effort S, licences of shapely/trimesh already OK (or re-checked); AND/OR
- Kiri is MIT, npm deps are permissive, and Node install is a reasonable optional
  extra (not a default dep) — then worth-it as optional finalist path.

**not-worth-it** if dropout fallback is unreliable and Kiri's Node/deps cost is too high
for the gain (Kimball already slices elsewhere), or licences fail.

**blocked** if npm deps cannot be licence-checked without a huge install *and* the
fallback cannot be prototyped with already-present or light packages.

## Aggregate
Patches only for worth-it code ideas; behaviour-changing fuse/slicer paths default off.
Zip includes note + tracker + QA_REVIEW snippet + patches if any.
