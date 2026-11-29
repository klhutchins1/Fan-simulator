# Pre-registration: research leads #34–36 (2026-11-11 scout batch)

**Written:** 2026-11-11 ~09:38 MST, before any NASA-PDF formula extraction, wake
prototype, Sobol/BEM sampling, 3MF export, licence-page re-fetch, CFD-wake
comparison, or runtime measurement for these leads.
**Code under test:** latest box master `eeb0e2d` (`repo-r28`, `repo-leads3133`, or a
fresh clone of `handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md §34–36 text; LEADS_TRACKER.md rows
for #34–36 (status `new`); filenames `fansim/acoustics/` (no `wake.py` or
`strut_gust.py` on master — lead 30's `amiet-strut-tone.patch` is in
`research_lead30_work/docs/qa/patches/` and is not applied),
`fansim/cfd/frame.py`, `fansim/cfd/spanwise.py`,
`scripts/a12x25_recipe_sensitivity.py`, `fansim/geometry/export.py`,
`fansim/manufacturability/print_export.py`, lead 32's `export-fit-coupon.patch`
(also not applied). pyproject already lists `scipy>=1.11` and `trimesh>=4.0`.
`fansim/optimize/search_space.py` was named in the lead and was not listed on
master from a directory listing. No wake-deficit numbers, no Sobol indices, no
print-tolerance CFM spread, no 3MF round-trip results, no runtimes, no NTRS
PDF text extracted, no spanwise CFD comparison.
**Scope:** leads #34–36 only. No CFD / Docker / OpenFOAM / Assess / Sweep /
Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No
commits in investigation clones. Patches under `docs/qa/patches/` only;
behaviour-changing paths off by default. Include lead #30 and #32 patches only
where a lead builds on them (apply in a disposable tree or import the proposed
modules; do not apply to the investigation clone's committed history). Nothing
on Kimball's PC. Do not modify research_leads23-29_out.zip, research_lead30_out.zip,
or research_leads31-33_out.zip.
**Outputs planned (after data):** `docs/qa/notes/research-leads34-36-2026-11-11.md`,
patches if worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads34-36_out.zip` with manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL/LGPL). Bundled
  native libs in a wheel count. Attribution-required CC BY is OK with citation.
  Public-domain / NASA public-use / BSD / MIT / Apache are OK.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #34 Majjigi & Gliebe 1984 rotor-wake model (NASA CR-174849)
**Prototype:** `acoustics/wake.py` (or a standalone equivalent) giving wake depth
and half-width vs. axial distance from the report's formulas, fed by BEM
section Cd/loading and a rotor–strut gap. Feed that gust into lead 30's tonal
model (apply/import `amiet-strut-tone.patch` only in a disposable tree) to get
an absolute `strut_tone_level_db`. Sanity-check the trend against gap and
loading (do not require an absolute dB match to a datasheet). Cross-check
against existing `cfd/spanwise.py` output if such data is already on the box;
no new CFD. Record the large-rotor / higher-Re caveat. Recheck NTRS public-use
status ourselves.

**worth-it/proposed** if ALL of:
- (a) NASA CR-174849 is usable under a public / government-public-use
  determination we re-check (not NC/ND/GPL); we implement formulas, we do not
  copy protected figures;
- (b) the prototype returns a wake deficit and a half-width that both vary
  smoothly with downstream distance (deficit decays or half-width grows, or
  both, in the physically expected direction);
- (c) trend sanity: at otherwise equal inputs, a larger rotor–strut gap gives a
  weaker (or no louder) strut-tone level, and higher blade loading / drag gives
  a stronger (or no quieter) tone — fail if the trend reverses without a
  documented reason in the report;
- (d) the wake output can be plugged into lead 30's `strut_tone_level_db` (or
  an equivalent wrapper) to produce a numeric dB, not only a qualitative
  "quieter";
- (e) effort stays S for deficit+width+hook (tip-vortex / turbulence spectrum
  may be parked as M);
- (f) if existing spanwise CFD traces are on the box, we compare at least a
  qualitative deficit/width at the strut plane and report agreement or
  disagreement honestly; **absence of existing CFD data is not a fail** (then
  document "no boxed CFD wake to compare").

**not-worth-it** if the report cannot be implemented cheaply, trends fail (c),
the hook to lead 30 does not work, or the licence fails.

**blocked** if the NTRS report / rights statement cannot be inspected, or lead
30's proposed API cannot be used even as a patch in a disposable tree.

### #35 Sobol sensitivity on the BEM via `scipy.stats.sobol_indices`
**Prototype:** first- and total-order Sobol indices for the main design knobs
on a Stock-like BEM response (free CFM and/or a design-point pressure or CFM),
plus a print-tolerance CFM spread from blade angle ±0.5–1°, thickness
±0.05 mm, and tip gap ±0.1 mm. Use SciPy only (skip SALib unless already
present — it pulls matplotlib/pandas). Keep the BEM call count modest:
pre-registered budget **≤ 4000 `pq_curve` (or equivalent) evaluations** and
**aim under ~3 minutes** wall time on the box; if a coarse `n` is needed to
stay in budget, say so and still report first/total indices with a stability
check (e.g. two `n` values, or bootstrap CIs if cheap). Recheck SciPy BSD-3.
Do not click cockpit Assess.

**worth-it/proposed** if ALL of:
- (a) SciPy BSD-3 re-confirmed; no new GPL/NC/ND dependency;
- (b) first- and total-order indices are produced for a stated set of main
  knobs (at least stagger/angle, chord or solidity, camber or thickness, and
  tip gap if the BEM exposes it; include tip lean if it is a BEM input so the
  "does nothing" hint can be tested);
- (c) the indices are not garbage: they are non-negative and sum of first-order
  indices is ≤ 1 + 0.15 numerical slack; at least one knob is clearly more
  influential than the smallest, or a documented "all small" result with
  stable totals;
- (d) a print-tolerance run yields a usable CFM spread (a number or interval,
  e.g. ±X CFM or a percentile range) from the stated error ranges;
- (e) call count and runtime stay within the budget in (prototype), or a
  documented slight overrun with a still-modest cost (fail if we need tens of
  thousands of full curves or >15 minutes to get a stable answer).

**not-worth-it** if the estimator will not run on `fan_bem`, the indices are
unstable/nonsensical, or the call count is too high for the gain (the existing
one-factor script already exists).

**blocked** if `scipy.stats.sobol_indices` is missing from the installed SciPy
and cannot be used without a new heavy dependency, or the BEM cannot be called
without forbidden UI/CFD.

### #36 3MF export via trimesh (`export_3MF`)
**Prototype:** write a 3MF containing the impeller, the frame, and the fit
coupon as named parts with millimetre units (coupon via lead 32's
`export-fit-coupon.patch` in a disposable tree if needed; a short stand-in
ring is acceptable if the patch cannot be used, but prefer the real coupon).
Re-import the file and check scale, part names, and volumes against the
matching STLs. Do not click the cockpit Export button. Slicer open/scale
check is **Kimball's** — we do not pass or fail on it; only note that it is
required before making 3MF the default. Recheck trimesh MIT and prefer
trimesh's exporter (do not add `lib3mf` unless already present and clearly
BSD-2). Behaviour-changing default: `also_3mf` / a new `export_3mf` helper
off by default or only as an added export, so today's STL/STEP path is
unchanged.

**worth-it/proposed** if ALL of:
- (a) trimesh MIT re-confirmed; 3MF core spec BSD-2 or equivalent permissive;
  no lib3mf if its licence is unclear; no GPL/NC/ND;
- (b) one 3MF contains at least three named parts (impeller, frame, coupon or
  documented stand-in);
- (c) the file records millimetre units (or an equivalent 3MF unit field we
  can read back);
- (d) re-import: part names survive, linear scale agrees with the STL to
  within 0.1 % (bounding-box or a known length), and each part's volume agrees
  with its STL to within 1 % (or a documented tessellation reason, fail if
  wildly off or scaled as inches/metres);
- (e) default export behaviour is unchanged (3MF is opt-in or an added
  sibling function).

**not-worth-it** if trimesh cannot write a usable multi-part mm 3MF, or the
round-trip fails (c)/(d).

**blocked** if impeller or frame solids cannot be built without forbidden UI,
or the 3MF exporter is missing in the pinned trimesh.

## Aggregate
Patches only for worth-it code ideas; behaviour-changing export/sensitivity
paths default off. Lead 30 / 32 patches used only as needed, not committed
onto clones. Zip includes note + tracker + QA_REVIEW snippet + patches if any.
