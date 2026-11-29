# Pre-registration: research leads #55–56 (2026-11-16 scout batch)

**Written:** 2026-11-16 09:41 MST (9:41 AM MST, America/Denver), before any
independent SRE measurement, scout-demo re-run, FAN-01 LDA readout, NASA
SP-36 page fetch, ISO/Kardous/NIOSH source fetch, background-correction
implementation, or licence-page re-fetch for these leads.
**Code under test:** box master `eeb0e2d` (existing clone
`/workspace/fansim/repo-leads3941` or equivalent). Kimball's tree is
reported at `r111-hide-surrogate` @ `606132a`; we keep working against
`eeb0e2d` unless a newer box master is present (none was found in a
name listing of box clones at write time).
**Seen before writing:** INTEGRATION_LEADS.md "## 2026-11-16 daily scout"
§55–56 text, including the *scout's* figures (SRE off matches `pq_curve`,
Stock 58.2 CFM free; SRE on hub/mid/tip 0.33/1.06/1.32× at 30 CFM and
0.21/0.94/1.55× at 15 CFM; free 58.2→58.0 CFM; shut-off 39.5→42.4 Pa vs
22.9 Pa datasheet; ±6° tilt spread; ISO 3744 6/15 dB / K1 summary; 22.6
dB(A) rating; Kardous & Shaw 65–95 dB range). Those are the scout's
figures, not ours. LEADS_TRACKER.md rows for #55–56 (status `new`).
Filename listing only under `research/proto/scout1116/`: `sre_demo.py`,
`_stub.py`, `.venv/`, `__pycache__/`. Those files were not opened for
code or results this turn. No licence-page re-fetch this turn. No SRE
or K1 numbers of our own this turn.
**Scope:** leads #55–56 only. No CFD / Docker / OpenFOAM / Assess /
Sweep / Optimize / Export / Randomize UI clicks. No new CFD. No outside
STLs. No commits in investigation clones. Patches under `docs/qa/patches/`
only; behaviour-changing paths off by default (`pq_curve` / uniform axial
speed stays the default; first-print and logger behaviour stay valid
without the new fields). Nothing on Kimball's PC. Do not modify prior
research zips (`research_leads23-29_out.zip` through
`research_leads46-48_out.zip`, `research_bioinspired_out.zip`). Do not
send for placement. Paywalled / ISO text: cite and restate in our own
words; do not copy standard or journal text or figures. No new required
dependencies. Reject NC, ND, GPL, LGPL, and AGPL.

**Outputs planned (after data):**
`docs/qa/notes/research-leads55-56-2026-11-16.md`, patches if worth-it,
QA_REVIEW snippet, updated LEADS_TRACKER.md (update rows #55–56; never
delete rows), `/workspace/fansim/research_leads55-56_out.zip` with
manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`,
`blocked`. Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves. NASA SP-36: confirm public-use /
  US-gov status from a page we open; use equations only, no figures or
  long verbatim. FAN-01 LDA: confirm CC BY 4.0 and attribute. ISO 3744:
  cite the standard; implement the well-known 6 dB / 15 dB / K1 rule in
  our own words; do not copy ISO text. Kardous & Shaw: prefer the open
  NIOSH summary / abstract; do not copy paywalled body or figures.
  Skip `nasa/turbo-design` if it still has no licence (already on the
  rejects list).
- **L1** no source edits/commits in clones; **L2** cheap prototypes,
  CPU light.

## Per-lead worth-it criteria

### #55 Simple radial equilibrium + hub-starvation flag
**Prototype:** independently verify the scout's stand-alone idea. Either
re-run a carefully read copy of `sre_demo.py` *after* this commit and/or
re-implement the SRE loop on top of in-tree `fansim/fan_bem.py` (or a
short standalone that calls the same Stock geometry). The deciding
off-switch test: with SRE off, results must match in-tree `pq_curve` to
numerical exactness (or we report the residual and fail this gate).
Report our own hub/mid/tip Vx/Vmean at 30 CFM (and 15 CFM if cheap),
free-delivery CFM, and shut-off intercept, and say whether they agree
with the scout's 0.33/1.06/1.32, 58.2→58.0 CFM, and 39.5→42.4 Pa
figures. If FAN-01 LDA profiles are already in-tree or are a light,
licence-OK download, compare a radial Vx (or similar) shape in our own
words; if not accessible or not light, say so and skip. Use the in-tree
n=7 BEM-vs-CFD Audit #4 pairs (`docs/validation/audits/bem_vs_cfd_audit4.json`,
same set as lead 46) to see whether turning SRE on changes BEM rank
agreement with CFD (Spearman and top-3 overlap, with and without SRE).
If some of those seven designs cannot be re-run here (missing geometry,
empty catalog), report that and use whatever subset we can run honestly.
Propose an **opt-in** patch (`radial_eq` or equivalent off by default)
plus a hub-starvation flag (threshold stated; calibrate-later is OK).
Default uniform-Vx BEM stays unchanged. No new CFD.

**worth-it/proposed** if ALL of:
- (a) licences OK (NASA public use confirmed from a page we open, or
  an equivalent public source; FAN-01 CC BY 4.0 if used; equations
  restated; no figures copied; no unlicensed turbo-design code);
- (b) SRE-off matches in-tree `pq_curve` (or we fail this gate and do
  not claim a clean drop-in);
- (c) we report our own loaded-span ratios, free CFM, and shut-off
  numbers, and whether they support the scout's qualitative picture
  (hub starved at load; free CFM barely moves; shut-off not fixed);
- (d) we report a rank-correlation comparison on the n=7 set or a
  documented subset, or record why it could not be run;
- (e) any code patch is opt-in; default `pq_curve` path unchanged; no
  new required dependency.

**not-worth-it** if SRE-off does not match `pq_curve`, or SRE-on does
not change the spanwise picture in a useful way, or it clearly
worsens rank agreement with no compensating diagnostic value, and no
honest opt-in flag remains useful.

**blocked** if we cannot independently verify the math against in-tree
`pq_curve`, or a needed source is not usable under L0.

### #56 Background-noise validity check for phone dB(A)
**Prototype:** implement the well-known background correction in our
own words (cite ISO 3744, do not copy the standard): if the source-on
level is less than 6 dB above the fan-off background, report an upper
bound only; if the margin is 6–15 dB, apply K1 = −10 log10(1 − 10^(−ΔL/10));
if the margin is above 15 dB, no correction is needed. Estimate, with
stated assumptions, the microphone distance at which a ~22.6 dB(A) fan
would clear a typical quiet room plus a phone noise floor (both
assumptions written down). Propose a docs + logger patch for
`docs/validation/first_print_measure_plan.md`, `validation/rig.md`
(on eeb0e2d these live under `validation/`, not `src/validation/`),
and `scripts/rig_logger.py` / cockpit Record fields
(`background_dba`, `mic_distance_m`, correction, validity flag).
Default logger/load of older CSVs must still work. Note links to
lead 21 (ECMA-74 sound power) and lead 44 (auralization). Fetch
Kardous & Shaw / NIOSH accuracy-range facts from an open page we
open (abstract, NIOSH blog, or NIOSH SLM PDF).

**worth-it/proposed** if ALL of:
- (a) we cite ISO 3744 and restate the rule; no ISO text or paywalled
  body copied; NIOSH/Kardous facts come from a page we opened;
- (b) a small helper implements the 6 / 6–15 / >15 dB rule and we
  report a distance estimate with explicit room and floor assumptions;
- (c) any patch is additive (new fields optional; old CSVs still
  load; first-print default pose is documented, not silently changed
  to a new unlogged distance);
- (d) leads 21 and 44 are noted as later consumers, not re-implemented
  here.

**not-worth-it** if the first-print plan already covers this honestly,
or the correction cannot be stated without copying ISO text.

**blocked** if we cannot find a citable open restatement of the rule.
