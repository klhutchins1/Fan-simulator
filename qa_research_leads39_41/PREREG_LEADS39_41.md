# Pre-registration: research leads #39–41 (2026-11-13 scout batch)

**Written:** 2026-11-13 ~09:38 MST, before any density evaluation, Stock BEM at altitude,
licence-page re-fetch, TurboFlow / Wiesner / mixed-flow CFD-number readout, or
series/parallel curve combination for these leads.
**Code under test:** latest box master `eeb0e2d` (existing eeb0e2d clone or a fresh
clone of `handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md §39–41 text (including the scout's
scratch density, 2-point Stock, and combined-curve figures — those are the *scout's*
figures, not ours); LEADS_TRACKER.md rows for #39–41 (status `new`); scout path
`research/proto/scout1113/` (filename listing only: `curves.py`); filenames
`fansim/physics/air.py`, `tests/audit/test_air_properties.py`,
`fansim/fan_bem.py`, `scripts/calibrate_from_store.py`, `scripts/rig_logger.py`
(those scripts already name `ambient_c` / `humidity_pct`),
`fansim/optimize/system_curve.py`, `fansim/optimize/presets.py`,
`docs/validation/mixed_vs_axial_v5.md`, `config/problems/mixed_flow_a12x25.yaml`,
`fansim/cockpit/volute_tab.py`, `scripts/evaluate_volute.py`,
`scripts/evaluate_mixed_flow.py`. `psychrolib` / `turboflow` were not listed in
`pyproject.toml` from a name search. No density, shut-off, op-point, meanline, or
combined-curve numbers of our own, and no licence-page re-fetch this turn.
**Scope:** leads #39–41 only. No CFD / Docker / OpenFOAM / Assess / Sweep /
Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No commits
in investigation clones. Patches under `docs/qa/patches/` only; behaviour-changing
paths off by default (`RHO_AMCA` / sea-level remains the default; single-fan
8/20/35 Pa presets stay; axial BEM stays the default axial screen). Nothing on
Kimball's PC. Do not modify prior research zips
(`research_leads23-29_out.zip`, `research_lead30_out.zip`,
`research_leads31-33_out.zip`, `research_leads34-36_out.zip`,
`research_leads37-38_out.zip`).
**Outputs planned (after data):** `docs/qa/notes/research-leads39-41-2026-11-13.md`,
patches if worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads39-41_out.zip` with manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL/LGPL). Bundled
  native libs in a wheel count. Attribution-required CC BY is OK with citation.
  Public-domain / NASA public-use / BSD / MIT / Apache are OK. Vendor short
  published formulas rather than adding a required dependency when we can.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #39 Altitude + humidity air density
**Prototype:** add `air_density(...)` (T, RH, P or elevation) in
`fansim/physics/air.py` without introducing new *module-level density literals*
(the audit test `tests/audit/test_air_properties.py` forbids those). Keep
`RHO_AMCA` as the default. Prefer vendoring the short ASHRAE / US Standard
Atmosphere 1976 formulas over a new required dep; `psychrolib` and `fluids` are
MIT and may be used as a cross-check. Plumb `rho` and ν = μ/ρ into `fan_bem` so
Reynolds number sees the thinner air. Where sensible, wire the rig's
`ambient_c` / `humidity_pct` (and an elevation or barometer field) into
`scripts/calibrate_from_store.py` and `scripts/rig_logger.py` so measured Pa can
be converted to standard air. Verify the scout's **0.943 kg/m³ at ~1,985 m,
20 °C, 30 % RH**. Measure Stock shut-off and operating points at that air,
including the **scaled vs unscaled** preset load (turbulent load should scale
with density; leaving the sea-level Pa fixed while derating the fan should
not). No new CFD; CFD templates stay on standard air.

**worth-it/proposed** if ALL of:
- (a) psychrolib MIT and/or `fluids` MIT re-confirmed if used or cited; vendored
  formulas are short published relations (no GPL/NC/ND; no handbook figures);
- (b) our density at 1,985 m, 20 °C, 30 % RH agrees with **0.943 kg/m³ to within
  1 % or 0.010 kg/m³**, whichever is larger; also record sea-level 20 °C / 30 %
  RH (scout ~1.201) and the density ratio;
- (c) `tests/audit/test_air_properties.py` still **passes on the patched tree**;
- (d) Stock BEM at that air reports shut-off and at least the case and radiator
  operating points, once with the hose k (or Pa@50 CFM) scaled by ρ/ρ_std and
  once left at the sea-level preset. Record the swings vs standard air;
- (e) default `RHO_AMCA` / sea-level Assess path is unchanged (altitude is
  opt-in);
- (f) effort stays S; no new *required* dependency if a short vendor will do.

**not-worth-it** if we cannot reproduce the 0.943 check, the audit test fails
and cannot be satisfied by a function (no new literals), the Stock swings are
a no-op for both pressure and Re, or a licence fails.

**blocked** if the audit constraint cannot be met without rewriting unrelated
constants, or we cannot run Stock BEM / the audit test without forbidden
UI/CFD.

### #40 Euler head + Wiesner slip meanline prescreen (volute / mixed-flow)
**Prototype:** port Wiesner's slip factor (slip velocity = U₂·√cos β₂ / Z^0.7,
as a published correlation; TurboFlow MIT is the reference implementation, not
a dependency) plus Euler head and at most a couple of simple loss terms into a
stand-alone meanline prescreen. Do **not** add CoolProp, pandas, or pydantic.
Do **not** run new CFD. If mixed-flow v5 CFD numbers are already in the tree
(scout cites 67.0 CFM free / 44.3 CFM at the case hose), compare against those.
Report whether the model ranks or rejects designs usefully (e.g. hopeless vs
plausible, or a ballpark of the existing CFD point). It is explicitly fine to
mark this **not-worth-it** or **blocked** if the evidence is weak. Default
axial BEM is unchanged.

**worth-it/proposed** if ALL of:
- (a) TurboFlow MIT re-confirmed; we implement the published Wiesner / Euler
  maths and do not copy figures or pull TurboFlow's compressor-oriented deps;
- (b) a cheap meanline evaluation runs on the mixed-flow and/or volute geometry
  already in the tree (or a documented stand-in from those recipes);
- (c) comparison to existing in-tree mixed-flow v5 CFD (if present) and/or a
  small set of perturbed designs shows a *useful* prescreen: either the
  predicted free / loaded CFM is within a factor of ~2 of the existing CFD
  point, or the model consistently rejects obviously hopeless designs
  (zero/negative rise, backwards blades, very low tip speed) while keeping the
  existing v5-like design;
- (d) effort stays at most M and CPU-light; opt-in, axial BEM default unchanged.

**not-worth-it** if the model is wildly off the existing CFD with no useful
reject/rank cutoff, losses at this Re are too unconstrained to trust, or a
licence fails.

**blocked** if TurboFlow / Wiesner rights cannot be confirmed, or neither
mixed-flow/volute geometry nor the cited CFD numbers can be used without new
CFD.

### #41 Push-pull (series) and side-by-side (parallel) combined curves
**Prototype:** implement the textbook combination rules (series: add pressure
at each flow; parallel: add flow at each pressure) on the **real Stock BEM
P–Q polyline**, not only the 2-point fan line the scout used. Intersect with
the existing case and radiator (and optionally heatsink) hoses. Report the
operating points and the % change vs a single fan. Document the swirl-loss
caveat for push-pull (the second fan sees swirled air; ideal addition is
optimistic). Label per-fan vs total flow for parallel. Default single-fan
8/20/35 Pa presets and Assess path stay unchanged; `n_fans` / arrangement are
opt-in. Math only; do not copy Noctua/AMCA figures.

**worth-it/proposed** if ALL of:
- (a) sources are free explainers / textbook rules; we implement maths only
  (no copied figures, no GPL/NC/ND);
- (b) series and parallel combinations of the Stock BEM polyline yield finite
  operating points for at least the **case** and **radiator** loads; we report
  CFM, Pa, and the % change vs single-fan;
- (c) default single-fan presets / `k_from_pa` path are unchanged;
- (d) the push-pull swirl / spacing caveat is documented in the notes (and in
  the patch docstring);
- (e) effort stays S.

**not-worth-it** if the real-curve combination is a no-op, we cannot get a
Stock polyline intersection, or a licence/source-use issue appears.

**blocked** if a Stock P–Q curve cannot be produced without forbidden UI/CFD.

## Aggregate
Patches only for worth-it code ideas; altitude, meanline, and multi-fan
arrangement default off. Zip includes note + tracker + QA_REVIEW snippet +
patches if any. `git apply --check` alone and together on `eeb0e2d`.
