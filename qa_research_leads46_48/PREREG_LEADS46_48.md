# Pre-registration: research leads #46–48 (2026-11-15 scout batch)

**Written:** 2026-11-15 09:40 MST, before any co-kriging implementation or
synthetic RMSE, BEM↔CFD rank-correlation measurement, Washburn / DTIC /
Purdue-slide readout, Noctua PWM/tach fact check, or licence-page re-fetch
for these leads.
**Code under test:** latest box master `eeb0e2d` (existing eeb0e2d clone or a
fresh clone of `handoff_in/master_eeb0e2d.bundle`).
**Seen before writing:** INTEGRATION_LEADS.md "## 2026-11-15 daily scout"
§46–48 text (including the scout's own synthetic RMSE 1.43→1.02, 0.3·R ≈ 18 mm,
and 2 pulses/rev / 25 kHz remarks — those are the *scout's* figures, not
ours); LEADS_TRACKER.md rows for #46–48 (status `new`); filename listing only
under `research/proto/scout1115/` (`mf_demo.py` — not opened); filenames
`fansim/optimize/surrogate_search.py`, `scripts/run_surrogate_search.py`,
`scripts/screen_rank_audit.py`, `docs/validation/first_print_measure_plan.md`,
`validation/rig.md`, `validation/hardware_bom.csv`. On this eeb0e2d tree,
`src/validation/rig.md` and `src/validation/hardware_bom.csv` are not present
(the brief named those paths; we will patch whichever copies exist on master).
`scripts/eval_rank_vs_cfd.py` is not present at that path in a name listing.
No RMSE, Spearman, inlet-distance, or tach/PWM numbers of our own this turn.
No licence-page re-fetch this turn. Scout demo output was not read.
**Scope:** leads #46–48 only. No CFD / Docker / OpenFOAM / Assess / Sweep /
Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No
commits in investigation clones. Patches under `docs/qa/patches/` only;
behaviour-changing paths off by default (CFD-only surrogate stays the default;
8/20/35 Pa and single-fan presets stay; logger/serial behaviour unchanged
unless the new sketch is used). Nothing on Kimball's PC. Do not modify prior
research zips
(`research_leads23-29_out.zip`, `research_lead30_out.zip`,
`research_leads31-33_out.zip`, `research_leads34-36_out.zip`,
`research_leads37-38_out.zip`, `research_leads39-41_out.zip`,
`research_leads42-45_out.zip`).
**Outputs planned (after data):** `docs/qa/notes/research-leads46-48-2026-11-15.md`,
patches if worth-it (or a patch *sketch* plus a Kimball command for #46),
QA_REVIEW snippet, updated LEADS_TRACKER.md,
`/workspace/fansim/research_leads46-48_out.zip` with manifest + sha256.
Do not send for placement. Paywalled rules are restated in our own words;
no new required dependencies.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`
(including `blocked pending rank test` for #46). Never delete rows.

## Shared gates
- **L0 licence:** re-check ourselves; reject NC/ND/GPL (and AGPL/LGPL). Bundled
  native libs in a wheel count. Attribution-required CC BY is OK with citation.
  Public-domain / US-gov public-use / BSD / MIT / Apache are OK. Vendor short
  published formulas rather than adding a required dependency. EmuKit / GPy are
  *reference only* — do not add them as dependencies. Paywalled papers: restate
  rules in our own words; do not copy text or figures.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU light.

## Per-lead worth-it criteria

### #46 Two-level co-kriging (BEM cheap level + CFD correction)
**Prototype:** implement the Kennedy & O'Hagan / Forrester / Le Gratiet
recursive idea ourselves (two GPs + a ρ, or an equivalent recursive
correction) on top of fansim's existing in-house GP if that is practical, or
as a short standalone math sketch if the existing GP is easier to wrap than
to fork. EmuKit and GPy are reference only — no new required dependency.
Do not run new CFD. The box `catalog.db` is reported empty, so the deciding
rank test (`eval_rank_vs_cfd.py` / does BEM rank like CFD?) cannot run here.
Search the repo for any *existing* BEM-vs-CFD paired results (prior QA / CFD
outputs) and, if a usable set exists, report a rank correlation (e.g.
Spearman) and say whether co-kriging is likely to help. Otherwise propose an
opt-in patch *sketch* for `surrogate/gp.py` and/or `optimize/surrogate_search.py`
and `--surrogate-prescreen`, plus an exact command Kimball can run on his
machine for the rank test. It is acceptable to mark **blocked pending rank
test** if the in-tree evidence is too thin to decide payoff.

**worth-it/proposed** if ALL of:
- (a) licences OK: math restated in our own words; EmuKit Apache-2.0 (and GPy
  BSD, if cited) re-confirmed; no EmuKit/GPy required dep; no figures or
  paywalled verbatim;
- (b) a small prototype of the two-level math runs (synthetic and/or any
  in-tree pairs we find) and we report numbers;
- (c) we have searched for existing BEM–CFD pairs and either report a rank
  correlation or record that none usable were found;
- (d) any code patch or patch sketch is opt-in; the CFD-only surrogate path
  stays the default;
- (e) if the catalog is empty and in-tree pairs are insufficient, we still
  give the exact command for the rank test; effort stays S–M.

**blocked pending rank test** if (a)(d) hold but we cannot honestly judge
whether BEM ranking tracks CFD (empty catalog, no adequate in-tree pairs, or
an ambiguous correlation). A patch sketch + Kimball command may still be
packaged.

**not-worth-it** if a usable in-tree pair set shows BEM ranking is clearly
uncorrelated with CFD *and* the method would add complexity for no likely
gain, or a licence fails.

**blocked** (other) if the only practical implementation requires a rejected
dependency or paywalled code.

### #47 Washburn & Lauchle 0.3-fan-radius inlet rule
**Prototype:** verify what we can from *accessible* sources (DTIC ADA160579
abstract; Purdue Herrick slides). Do not copy paywalled NCEJ / JASA text or
figures; restate any used rules in our own words. Check the Purdue slides'
reuse terms; if unclear, cite and do not copy slides. For a 120 mm fan,
0.3·R is about 18 mm — confirm or correct from the sources we can actually
read. Propose warnings for lead 38's "my case" grille loads and lead 41's
push-pull presets (especially a pull-mode radiator in front of the inlet),
plus notes in `validation/rig.md` (or `src/validation/rig.md` if that is the
eeb0e2d path) and `docs/validation/first_print_measure_plan.md` about
probe / fixture distance, as a patch. Default numeric presets stay unchanged.

**worth-it/proposed** if ALL of:
- (a) accessible sources are licence-OK to *cite*; paywalled material is not
  copied; Purdue terms are checked or we cite-don't-copy; no GPL/NC/ND;
- (b) we report what we could verify (including whether 0.3·R ≈ 18 mm is in
  an accessible source, or only in a paywalled paper we did not open);
- (c) a doc + warning-string patch can be written; 8/20/35 Pa and single-fan
  defaults stay; the warning is opt-in or advisory, not a silent change of
  predicted CFM or dB;
- (d) effort stays S.

**not-worth-it** if accessible sources do not support stating the rule
honestly.

**blocked** if the only way to state the 0.3·R rule would be to copy
paywalled or terms-uncleared material.

### #48 Noctua tach / PWM from the donor motor's wires
**Prototype:** verify the spec facts from the Noctua PWM white paper PDF
(and the microcontroller FAQ only if we can fetch it). Propose an MIT ESP32
sketch (tach interrupt counting + 25 kHz LEDC PWM, serial output that
`scripts/rig_logger.py --serial` already accepts as `tach_rpm`), plus updates
to `rig.md`, `hardware_bom.csv` and `first_print_measure_plan.md` (the copies
that exist on eeb0e2d — brief said `src/validation/`; filename listing shows
`validation/`). Note a one-time cross-check against lead 27's phone-mic rpm.
No hardware will be wired on this box.

**worth-it/proposed** if ALL of:
- (a) 2 pulses/rev and 25 kHz PWM (and any other interface fact we rely on)
  are verified from the Noctua PDF or FAQ we actually open; vendor specs,
  facts only; our sketch is MIT; no GPL/NC/ND;
- (b) the sketch is short and prints lines the existing `rig_logger.py
  --serial` parser can accept (`tach=` / `tach_rpm`);
- (c) a docs + BOM patch can make the laser tach optional, update the
  first-print steps, and mention the lead-27 cross-check; default logger
  behaviour without the sketch is unchanged;
- (d) effort stays S.

**not-worth-it** if we cannot verify the pulse-count or PWM frequency from
an accessible Noctua (or Intel 4-wire) spec.

**blocked** if the PDF cannot be retrieved and no other public vendor spec
is usable.

## Aggregate
Patches only for worth-it code or doc ideas. #46 may be notes + a patch
sketch + a Kimball command, with status `blocked pending rank test`, and
that is an allowed complete outcome. #47 and #48 are expected to be doc /
warning / sketch patches if the sources check out. Zip layout matches
earlier batches. Not sent for placement.
