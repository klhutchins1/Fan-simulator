# Pre-registration: research leads #23–29 (2026-11-09 scout batch)

**Written:** 2026-11-09 ~08:52 MST, before any prototype run, data download, licence re-fetch,
patent search, or patch drafting for these leads.
**Code under test:** fresh clone of `handoff_in/master_83681c2.bundle` (master 83681c2 or newer).
**Seen before writing:** INTEGRATION_LEADS.md §23–29 text; LEADS_TRACKER.md rows 33–39 (status `new`);
lead-20/21/22 note format; static filenames (`fan_bem.py`, `cfd/stator.py`, `cockpit/fan_tab_ui.py`,
`data/polars/`, `optimize/`, `scripts/rig_logger.py`). No measured points, no PDF body, no GitHub
file contents, no patent-page results, no toy BEM numbers have been collected yet.
**Scope:** investigate leads #23–29 only. No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize.
No PyTorch install for #28. No outside STLs. No commits in the investigation clone. No edits to
fansim source (patches under `docs/qa/patches/` only). Nothing on Kimball's PC.
**Outputs planned (after data):** `docs/qa/notes/research-leads23-29-2026-11-09.md` (+ per-lead notes
if useful), patches for worth-it items, QA_REVIEW.md snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads23-29_out.zip` with manifest + sha256. Placement needs Kimball approval.

## Status vocabulary (tracker; never delete rows)
`investigating` → then exactly one of: `worth-it/proposed`, `not-worth-it`, `blocked`
(or `proposed` / `worth-it` synonyms used historically). `blocked` only when a hard external
gate stops a positive verdict (hardware, NC/ND/GPL, missing Cd book, etc.).

## Shared pass/fail gates (all leads)
- **L0 licence:** re-check the claimed licence ourselves (page or LICENSE file). Fail → reject
  (not-worth-it or blocked). NC / ND / GPL → reject. Attribution-required data may ship only
  with the required notice.
- **L1 no-source-edit:** investigation clone stays uncommitted; code ideas only as patches.
- **L2 cheap prototype:** CPU/token light; standalone scripts only; no Assess/Sweep/Optimize/
  CFD/Docker.

## Per-lead worth-it criteria (pre-registered)

### #23 UIUC Vol 5 flat-plate polars @ Re ≈ 40k
- **Prototype:** download/parse `fp_baseline_lift.dat` (Cl, Cm); sanity-compare Cl vs the repo's
  current plate / `_cl_cd` stand-in at a few α; note Cd absence.
- **worth-it/proposed** if ALL of: (a) licence allows commercial use with attribution (confirmed);
  (b) ASCII parses cleanly with ≥8 α points near Re 4e4; (c) Cl trend is physically plausible
  (Cl rises with α through stall region, not nonsense); (d) useful as a NeuralFoil / plate check
  OR as a new `data/polars/` table even without Cd; (e) effort remains S (ingest + unit test).
- **not-worth-it** if Cl is unusable / wrong Re / flat≠cambered makes it useless even as a check,
  or if only the paid Vol 5 PDF has the needed Cd and Cl alone adds nothing over lead-20 notes.
- **blocked** if the data URL is gone or the licence page contradicts free commercial use.

### #24 Pelz & Karstadt tip-clearance η scaling (∝ s²ψ²)
- **Prototype:** toy comparison of current `K_TIP_LEAK` knockdown vs a Pelz-style s²ψ² term on a
  few (gap, ψ) points; no full BEM redesign.
- **worth-it/proposed** if ALL of: (a) free PDF readable and formula paraphrased (no figure copy);
  (b) patents US7326032B2 / US8568095B2 confirmed expired or irrelevant to the *formula*;
  (c) the scaling is expressible as an opt-in / additive term beside today's tip-leak factor;
  (d) toy numbers show gap-dependent η change of meaningful size (≥~1 % η over Stock's gap
  range) OR clear ranking value for shrouded vs open; (e) effort S and patchable without CFD.
- **not-worth-it** if the formula needs unavailable machine constants, duplicates today's
  empirical factor with no gain, or PC-fan Re makes it meaningless on paper.
- **blocked** if PDF inaccessible or a live patent clearly covers the scaling formula itself.

### #25 Kim et al. 2021 cambered OGV rules (CC BY 4.0)
- **Prototype:** map the three rules (≈30 % linear exit; 2-D averaged inlet; ~0.25D duct after
  short vanes) onto current `stator.py` defaults/params; quick patent search for distinctive
  short-vane OGV claims.
- **worth-it/proposed** if ALL of: (a) CC BY 4.0 confirmed; (b) at least two of the three rules
  are not already the stator default and can be expressed as params/defaults; (c) no live patent
  obviously blocks a generic linear-exit cambered plate OGV; (d) effort S–M for geometry params
  (CFD A/B left for Kimball); (e) industrial-size caveat documented (use rules, not angles).
- **not-worth-it** if stator already matches the rules, or size mismatch makes rules unusable,
  or only absolute angles (not portable) are the contribution.
- **blocked** if CC BY fails re-check or a live patent clearly covers the distinctive shape we'd ship.

### #26 fluids (MIT) ISO 5167 orifice/Venturi maths
- **Prototype:** licence check + API surface skim (`fluids.flow_meter`); one textbook orifice
  example if importable without heavy deps. No hardware.
- **worth-it/proposed** only if MIT confirmed AND a thin wrapper is clearly S — but tracker may
  still be **blocked (hardware)** like lead #18 until orifice + ΔP sensor exist. Prefer
  `blocked (hardware not bought)` with a positive technical note over pretending it's adoptable now.
- **not-worth-it** if fluids is unsuitable / wrong API / licence fail.
- **blocked** (expected default): hardware gate same as #18, even when maths is sound.

### #27 acoustic-tachometer (MIT) + blade-pass RPM
- **Prototype:** licence + deps check; size a ~40-line scipy BPF peak-pick sketch (synthetic tone
  only — no mic hardware). Do not require the Android app.
- **worth-it/proposed** if MIT confirmed, deps OK (or BPF fallback needs only numpy/scipy already
  in tree), and it clearly serves leads 15/16 / rig ingest with effort S.
- **not-worth-it** if stock tool is awkward and BPF sketch can't separate BPF from strut tones
  even on synthetic data, or deps are GPL/NC.
- **blocked** if useful only with hardware we don't have and no offline sketch proves the method.

### #28 Ax + BoTorch qNEHVI / fully Bayesian GP
- **Prototype:** paper/docs judgement only — **do not install PyTorch**. Compare scope to lead #5
  (Optuna GPSampler) and current surrogate/Optuna path; estimate install size and optional-extra cost.
- **worth-it/proposed** if ALL of: (a) Ax and BoTorch MIT confirmed from LICENSE text; (b) qNEHVI /
  fully Bayesian clearly adds something lead #5 does not (multi-objective hypervolume under tiny
  CFD budgets); (c) can stay optional (extras / lazy import); (d) effort ≤ M and payoff is for
  CFD-budget finalists, not BEM stub.
- **not-worth-it** if it duplicates lead #5 with no clear gain, or PyTorch weight makes optional
  path unrealistic for this project, or docs don't support the small-data claim for our use.
- **blocked** only if LICENSE cannot be verified without install and web fetch fails both ways.

### #29 PartForge progressive-disclosure UX (patterns only)
- **Prototype:** map current Fan-tab / cockpit controls into Preset / Primary / Advanced / Hidden
  buckets from static UI code (no browser required for the mapping; tie findings to ui-hunt-1).
- **worth-it/proposed** if ALL of: (a) PartForge MIT confirmed; (b) current UI has a long flat
  control list that the 4-tier pattern would improve; (c) a concrete regroup plan or small patch
  sketch exists without new backend; (d) effort S.
- **not-worth-it** if cockpit already matches the pattern, or pattern adds no actionable regroup.
- **blocked** if LICENSE cannot be verified.

## Aggregate batch rules
- A lead may be **worth-it/proposed** with a patch, or **worth-it/proposed (parked)** when the
  idea is sound but gated (hardware, CFD A/B for Kimball).
- Tracker updates never delete rows; status column only.
- Zip must include note + tracker update + QA_REVIEW snippet; patches only for worth-it code ideas.
