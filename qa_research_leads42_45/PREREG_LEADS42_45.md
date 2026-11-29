# Pre-registration: research leads #42–45 (2026-11-14 scout batch)

**Written:** 2026-11-14 09:40 MST, before any patent-claim readout, uneven-spacing
gap-adjacency measurement, bag fill-time calculation, WAV synthesis, Strouhal
lookup, or licence-page re-fetch for these leads.
**Code under test:** latest box master `eeb0e2d` (existing eeb0e2d clone or a fresh
clone of `handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md §42–45 text (including the scout's
own claim-1 paraphrase, bag-window sketch, ~300 Hz BPF, and St ≈ 0.2 remark —
those are the *scout's* figures, not ours); LEADS_TRACKER.md rows for #42–45
(status `new`); filename listing only under `research/proto/` (no `scout1114/`
directory present); filenames
`fansim/structural/balance.py`, `scripts/design_uneven_spacing.py`,
`fansim/acoustics/tonal.py`, `fansim/cfd/frame.py`,
`docs/validation/first_print_measure_plan.md`, `validation/rig.md`,
`scripts/rig_logger.py`, `scripts/calibrate_from_store.py`. No claim-1 text of
our own, no spacing-gap adjacency check, no fill-time arithmetic, no WAV, and
no shedding-frequency numbers this turn. No licence-page re-fetch this turn.
**Scope:** leads #42–45 only. No CFD / Docker / OpenFOAM / Assess / Sweep /
Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No
commits in investigation clones. Patches under `docs/qa/patches/` only;
behaviour-changing paths off by default (equal-spacing remains the default
path; existing logger/calibrate CLI stays; Listen is opt-in; the shedding
check does not change geometry by default). Nothing on Kimball's PC. Do not
modify prior research zips
(`research_leads23-29_out.zip`, `research_lead30_out.zip`,
`research_leads31-33_out.zip`, `research_leads34-36_out.zip`,
`research_leads37-38_out.zip`, `research_leads39-41_out.zip`).
**Outputs planned (after data):** `docs/qa/notes/research-leads42-45-2026-11-14.md`,
patches if worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads42-45_out.zip` with manifest + sha256.
#42 is a design-around check, **not legal advice**. Family and continuations
will not be checked. Do not send for placement.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL/LGPL). Bundled
  native libs in a wheel count. Attribution-required CC BY is OK with citation.
  Public-domain / NASA / US-gov public-use / BSD / MIT / Apache are OK. Vendor
  short published formulas rather than adding a required dependency when we can.
  Do **not** vendor NASA Auralization Framework (NAF) code (release terms not
  pre-checked).
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #42 Microsoft US10648486B2 (avoid) — smallest/largest gap adjacency guard
**Prototype:** read claim 1 ourselves from
https://patents.google.com/patent/US10648486B2/en (do not rely only on the
scout's paraphrase). Measure whether current uneven-spacing outputs —
especially a 7-blade 30–76° result if it is in the tree or is reproduced by
`balanced_uneven_spacing` / `set_uneven_spacing` / `scripts/design_uneven_spacing.py`
— place the smallest gap next to the largest gap. If a guard is warranted,
propose an opt-in or default-safe constraint that keeps the smallest and
largest gaps from being neighbours, with a test, and report the acoustic and
balance cost of applying the guard (peak-tone / tonal-ratio change and residual
imbalance, on that 7-blade case and at least one other shipped-style pattern).
Equal-spacing default path must stay unchanged. Describe the work as a
design-around *check*, not legal advice; family / continuations are not
checked.

**worth-it/proposed** if ALL of:
- (a) we have read claim 1 ourselves and accurately report what it requires
  (confirm or correct the scout's "smallest-angle blade next to largest-angle
  blade" reading);
- (b) we measure adjacency of the min and max gaps on the current
  uneven-spacing outputs named above, and state clearly whether those designs
  currently hit that element;
- (c) a guard can be expressed as a small, testable constraint (retry /
  re-order / reject) that prevents min/max-gap neighbours, without changing
  the equal-spacing default;
- (d) acoustic and balance cost of the guard is reported with numbers (not
  just "small");
- (e) notes state this is not legal advice and that family / continuations
  were not checked;
- (f) effort stays S; no new dependency.

**not-worth-it** if claim 1, once read, is clearly about something else and a
gap-adjacency guard would not address it, or if a guard cannot be stated
without guessing at unreadable claim text.

**blocked** if claim 1 cannot be retrieved, or if writing a patch would require
us to claim a freedom-to-operate conclusion we are not offering.

A guard may still be **worth-it/proposed** if current examples happen to avoid
adjacency, provided the search/tooling *can* land on a min-next-to-max layout
and the guard is a cheap preventive with measured cost.

### #43 Timed garbage-bag airflow test (LBNL-51551)
**Prototype:** using the published method (airflow = bag volume ÷ fill time),
check whether a 120 mm PC fan's flow (~Stock free and at least one restricted
point) fits the 2–20 s fill window with realistic bag volumes. Do not treat
nominal box volumes as truth. Propose documentation in
`docs/validation/first_print_measure_plan.md` and/or `validation/rig.md`, plus
a `restriction_id="bag"` path in `rig_logger.py` and `calibrate_from_store.py`
(volume + fill times → CFM, with a printed/genuine ratio if both exist). Note
how this pairs with lead 27's phone-mic rpm. No new hardware, no CFD.

**worth-it/proposed** if ALL of:
- (a) LBNL-51551 (or the equivalent public US-DOE / public-domain method
  write-up we actually use) is confirmed as public-use; we use the V/t method
  only; no report figures copied; no GPL/NC/ND;
- (b) we compute fill times for a 120 mm-class flow with realistic bag
  volumes (a range, including the "nominal is not real volume" caveat) and
  report whether 2–20 s is achievable at free and at a restricted point;
- (c) a doc + logger/calibrate patch can be written; default non-bag logging
  and calibrate behaviour stay unchanged;
- (d) pairing with lead 27 rpm is documented;
- (e) notes state this is for ratios and rough CFM, not datasheet-grade
  numbers; effort stays S.

**not-worth-it** if realistic bags cannot keep a 120 mm PC fan in the 2–20 s
window at either free or restricted flow, or the method cannot be documented
honestly without copying restricted material.

**blocked** if the report cannot be confirmed as public-use and no other
public method write-up is usable.

### #44 Auralization (NASA Auralization Framework *method* only)
**Prototype:** a numpy/scipy WAV synthesizer: sines at BPF, its harmonics, and
the uneven-spacing sidebands already computed in `fansim/acoustics/tonal.py`,
plus 1/3-octave shaped noise. Do **not** vendor any NAF source. Present
results as relative A/B only (not calibrated loudness). Produce a couple of
sample WAVs (Stock vs uneven) and a patch *sketch* for a cockpit "Listen"
button. CPU-light; short clips.

**worth-it/proposed** if ALL of:
- (a) NTRS 20160006430 (or the page we actually rely on) is confirmed
  public-use; implementation is our own; NAF C++ / NAF source is not vendored;
  numpy/scipy are already-allowed deps (BSD); no GPL/NC/ND;
- (b) the prototype writes WAVs that include BPF + harmonics + (for the uneven
  case) sidebands + shaped broadband;
- (c) at least two sample WAVs (Stock vs uneven) are in the zip, clearly
  labelled relative A/B only;
- (d) a Listen-button patch sketch is opt-in and does not change Assess
  numeric results by default;
- (e) effort stays S for tones + filtered noise.

**not-worth-it** if we cannot produce a usable relative A/B clip without
vendoring NAF, or the existing tonal model cannot supply frequencies.

**blocked** if the method paper is not public-use, or the only practical path
is to vendor NAF whose terms we have not cleared.

### #45 Strut vortex-shedding vs BPF lock-in (Roshko 1954, NACA TN 3169)
**Prototype:** f ≈ St · U / t with the in-tree strut section in
`fansim/cfd/frame.py` (scout: 2.4 × 8 mm). Find a published Strouhal number for
a roughly 3:1 rectangular section — **not** the round-cylinder 0.2 — and cite
it. Take a plausible outlet speed from *existing* repo CFD/LBM results or the
model; do not run new CFD. Check whether the shedding tone falls within ±10 %
of BPF or a harmonic (9 blades at 2,000 rpm is about 300 Hz; recompute). If
the check is useful, propose a math-only, opt-in warning patch.

**worth-it/proposed** if ALL of:
- (a) NACA TN 3169 / Roshko 1954 is confirmed public-use; any St source we use
  is licence-OK (no NC/ND/GPL); math only, no figures copied;
- (b) St is taken from a published rectangular (or nearest documented
  rectangular/bluff) section, not assumed 0.2;
- (c) U is taken from an existing in-tree number with a citation, or from a
  clearly stated model assumption if no CFD/LBM figure exists; no new CFD;
- (d) we report f_shed vs BPF and its first few harmonics and whether a
  ±10 % flag would trip at Stock-like 9×2000 rpm (and at least one other
  plausible rpm or blade count);
- (e) if the check can honestly fire or honestly clear with the cited St and
  U, propose a math-only opt-in patch; default geometry and Assess path stay
  unchanged;
- (f) effort stays S.

**not-worth-it** if we cannot find a licence-OK rectangular St, if U cannot be
grounded without new CFD, or if the evidence is too weak to flag anything
honestly (including a clear miss that would only reflect a guessed St or U).
Fine to mark not-worth-it when the scout's "near 300 Hz" intuition does not
hold under a real rectangular St.

**blocked** if NACA TN 3169 is not usable and no other public-use source
supplies the math, or only NC/ND/GPL sources give a rectangular St.

## Aggregate
Patches only for worth-it code or doc ideas. #42 is not a product feature to
adopt; any patch is a preventive guard plus a test and a short documentation
caveat, not a legal opinion. #44 may ship sample WAVs and a patch sketch
without wiring Listen into the default cockpit path. #45 may be notes-only if
the evidence is weak. Zip layout matches earlier batches (notes, patches if
any, handoff snippet + json, prereg, tracker, proto, manifest with sha256).
Not sent for placement.
