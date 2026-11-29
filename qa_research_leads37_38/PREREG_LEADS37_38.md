# Pre-registration: research leads #37–38 (2026-11-12 scout batch)

**Written:** 2026-11-12 ~09:37 MST, before any NeuralFoil n_crit / xtr sweep, L/D or
CFM measurement, NTRS/Crossref re-fetch, fluids.filters evaluation, Stock P–Q
intersection, or runtime measurement for these leads.
**Code under test:** latest box master `eeb0e2d` (`repo-r28`, existing eeb0e2d
clones, or a fresh clone of `handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md §37–38 text (including the scout's
scratch L/D and 50 CFM grille numbers — those are the *scout's* figures, not ours);
LEADS_TRACKER.md rows for #37–38 (status `new`); filenames
`fansim/propeller/bemt.py`, `fansim/propeller/neuralfoil_polars.py`,
`fansim/propeller/polars.py`, `fansim/fan_bem.py`,
`fansim/optimize/presets.py`, `fansim/optimize/system_curve.py`,
`tests/test_neuralfoil_polars.py`. `fluids` was not listed in `pyproject.toml` from
a name search (lead 26 may have proposed it; it is not assumed present). No
NeuralFoil n_crit or xtr outputs from fansim, no Stock CFM swings, no reproduced
grille ΔP, no system-curve intersection, no licence-page re-fetch this turn.
**Scope:** leads #37–38 only. No CFD / Docker / OpenFOAM / Assess / Sweep /
Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No commits
in investigation clones. Patches under `docs/qa/patches/` only; behaviour-changing
paths off by default (UIUC polar remains the default; 8/20/35 Pa presets stay).
Nothing on Kimball's PC. Do not modify research_leads23-29_out.zip,
research_lead30_out.zip, research_leads31-33_out.zip, or
research_leads34-36_out.zip.
**Outputs planned (after data):** `docs/qa/notes/research-leads37-38-2026-11-12.md`,
patches if worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads37-38_out.zip` with manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL/LGPL). Bundled
  native libs in a wheel count. Attribution-required CC BY is OK with citation.
  Public-domain / NASA public-use / BSD / MIT / Apache are OK.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #37 Mack N-crit + NeuralFoil `n_crit` / forced transition
**Prototype:** implement `N_crit = −8.43 − 2.4·ln(Tu)` with Tu as a fraction
(document the scout's check cases, e.g. Tu 0.55 % → N_crit ≈ 4 and the 0.1 / 1 / 2 %
band). Optional `xtr` (forced transition) for a rough print. Hook into
`fan_bem` → `_cl_cd` → NeuralFoil so `n_crit` / `xtr` are actually passed
(today, per the lead, they are not, so NeuralFoil stays at 9). Measure section
L/D and Stock free-air / a loaded-point CFM (and maybe one other design) vs a
small set of `n_crit` and `xtr` at relevant Re (~20–40k). Confirm the hook
affects only the NeuralFoil backend and is opt-in (UIUC remains default). Recheck
NeuralFoil MIT, Mack as NASA/JPL / public-use formula only, Matamoros CC BY 4.0.
No CFD-scored ranking this run (that is parked as a later check).

**worth-it/proposed** if ALL of:
- (a) NeuralFoil MIT re-confirmed; Mack formula is usable as a published NASA/JPL
  relation (report public-use / government work, or clearly just a one-line
  published rule we implement); Matamoros CC BY 4.0 if we cite it (we do not copy
  figures). Fail if any source is NC/ND/GPL;
- (b) the N_crit helper matches the published rule (e.g. Tu 0.001 / 0.0055 / 0.01
  / 0.02 give N_crit ≈ 8.1 / 4 / 2.6 / 1.0 within 0.15);
- (c) passing `n_crit` / `xtr` through the NeuralFoil backend changes section L/D
  and/or BEM CFM on Stock at relevant Re (not a no-op). Record the swings. A
  second design is optional and does not fail the lead if skipped for cost;
- (d) the UIUC (default) backend is unchanged when the new knobs are left at
  default / unset; NeuralFoil remains opt-in (roadmap §20.2 — do not flip the
  default);
- (e) effort stays S (plumb args + a cheap sweep; no new heavy dependency beyond
  the existing optional NeuralFoil extra).

**not-worth-it** if NeuralFoil does not respond to `n_crit`/`xtr` in fansim, the
CFM/L/D swing is negligible at PC-fan Re, the hook cannot be made opt-in, or a
licence fails.

**blocked** if NeuralFoil cannot be imported in a light throwaway venv, or the
Mack report / rights statement cannot be inspected and we are unwilling to treat
the one-line published rule as citable without that check.

### #38 Grille / dust filter / finger-guard ΔP (`fluids.filters` / Blevins / Idelchik)
**Prototype:** build a system curve from a parts list (grille, screen/filter,
finger-guard) instead of `presets.py`'s fixed 8/20/35 Pa. Reproduce the scout's
50 CFM scratch numbers (120 mm face: 60 % stamped grille ≈ 6.1 Pa, 40 % ≈ 18.6 Pa,
50 % nylon-style screen ≈ 8.6 Pa, 80 % wire guard ≈ 1.0 Pa). Then intersect the
parts-list curve with a Stock BEM fan curve (or the existing P–Q helper) and
report the operating CFM/Pa. Prefer vendoring the 3–4 formulas if that avoids a
new required dependency; use `fluids` only if it is already in the tree or we
treat it as an optional extra (MIT, lead 26). Recheck `fluids` MIT if used.
Radiators/heatsinks stay as numeric presets; assume uniform face flow. Do not
click cockpit Assess.

**worth-it/proposed** if ALL of:
- (a) licence OK: vendored handbook formulas, or `fluids` MIT re-confirmed; no
  GPL/NC/ND; we implement maths, we do not copy handbook figures;
- (b) our 50 CFM ΔP values agree with the scout's scratch numbers to within
  **20 % or 1.0 Pa**, whichever is larger, for the four cited cases (if we
  vendor, also say whether we match `fluids` when it can be imported lightly);
- (c) a parts-list curve (quadratic / k Q² is fine) intersects a Stock P–Q curve
  and yields a finite operating point (CFM and Pa);
- (d) the existing 8/20/35 Pa presets and default Assess path are unchanged
  (custom parts list is an added / opt-in preset);
- (e) effort stays S; no new *required* dependency if a short formula vendor
  will do.

**not-worth-it** if we cannot reproduce the ΔP numbers, the intersection is
nonsensical (e.g. no crossing, or a load far outside any useful band for an
unexplained reason), or a licence fails.

**blocked** if the formulas / `fluids` cannot be inspected, or a Stock P–Q curve
cannot be produced without forbidden UI/CFD.

## Aggregate
Patches only for worth-it code ideas; NeuralFoil n_crit/xtr and custom load
curves default off. Zip includes note + tracker + QA_REVIEW snippet + patches if any.
