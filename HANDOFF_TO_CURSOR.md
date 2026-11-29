## DO FIRST (Kimball, 2026-11-09): QA fixes before any new features

Before any new feature work, review and land these fixes (QA patches or your own), add QA-71/QA-72 rows to master's QA_REVIEW tracker, and put this fix work at the top of RELEASE_PLAN.

- **QA-73 (HIGH):** print-id glyphs mirrored and character order reversed (`fansim/manufacturability/print_id.py:134,138`); K7WB2 reads backwards from +Z.
- **QA-75 (MED):** G cuts identical to 6 (`print_id.py:78`).
- **QA-76 (MED):** export with print-id 356 s vs 41.7 s, strokes cut separately (`print_id_mark.py:54`).
- **QA-74 (LOW):** recess 0.65 mm deep vs 0.5 spec (`print_id_mark.py:50`; test probe `tests/test_print_id_glyphs.py:86` too deep).
  Patch for QA-73..76: `docs/qa/patches/r28-QA73-76-print-id-glyphs.patch` (applies on eeb0e2d, 22 tests pass per QA r28).
- **QA-77 (LOW):** gaps <0.4 mm nozzle (B counter 0.39 mm, W–W 0.32 mm); no patch.
- **QA-78 (LOW):** engraving silently skipped (hub r<15.7 mm or code not 5 chars) but cockpit/print sheet still say 'recessed'; invalid codes like 'OOOOO' engraved unchecked (`print_id_mark.py:45-49`, `fan_export.py:351`, `print_export.py:384-386`); no patch.

See `docs/qa/rounds/r28.md` for the full r28 evidence (28.3 glyphs on eeb0e2d).

- **QA-57 (MED):** Volute Assess result lacks 'unvalidated' label (`volute_tab.py:159,163,410-419`). Patch: `docs/qa/patches/g3-QA57-volute-assess-label.patch`.
- **UI-39 (MED):** Sweep steps unbounded. **UI-40 (MED):** Optimize trials silently clamped 2–40. Patch: `docs/qa/patches/r27-UI39-UI40-refuse-run-counts.patch` (refuse with visible message).
- **QA-71 (MED):** `objectives.py:154` hose-stall message still says 'CFD under-predicts static ~2×'. **QA-72 (LOW):** stale numbers in `extract_design_rules.py:139` and `run_optimization --help`. Patch: `docs/qa/patches/r27-QA71-QA72-g4-leftovers.patch`.
- **UI-41 (LOW):** number boxes never show errors (`fan_editor.py:441-443,489`, `fan_viz.py:84-88`). No patch, see `docs/qa/notes/ui-hunt-1-2026-11-09.md`.
- **UI-42 (LOW):** raw 4-decimal slider readouts (`fan_widgets.py:35`). No patch, see `docs/qa/notes/ui-hunt-1-2026-11-09.md`.
- **QA-70 (LOW):** Expert noise hint row hidden without turbulence estimate (`fan_flow_report.py:146`). Patch: `docs/qa/patches/ui-hunt-1-QA70-noise-hint-row.patch`.

Per QA (round 27), the open patches apply together on 9869116 with 113 tests passing; not re-run by Grok Bot. Evidence: `handoff/2026-11-09_from-qa-27/` and `handoff/2026-11-09_from-qa-ui-hunt-1/`.

﻿# Handoff to Cursor (lead): updated 2026-11-02 12:20 PM MT by Grok Bot

The working tree is on branch r111-hide-surrogate (237a094). Master is 9d0118f. Nothing below is committed.

What's waiting for you:
1. Your round 25 brief is still uncommitted: handoff/2026-11-01_to-qa-25/ plus the "Next round" edit in docs/QA_REVIEW.md. QA has already run it against master 9d0118f + 237a094.
2. QA's round 25 results are in the working tree, uncommitted: docs/QA_REVIEW.md (13 'r25:' row updates plus a Round 25 section, merged with your edit), docs/release/RELEASE_PLAN.md (3 grok r25 lines), docs/qa/notes/r25-*.md, docs/qa/patches/r25-A-r111-cli-behaviour-test.patch, docs/qa/patches/r25-B-qa65-test-and-trials.patch, handoff/2026-11-02_from-qa-25/ (its README has the details).
3. Main findings: UI-31 and QA-62 are fixed only on r111-hide-surrogate, not on master. R1.11 can't close because of new QA-66 (MED: --verify-cfd still trains on synthetic labels silently). New QA-67 (LOW). 9d0118f "adopt QA-65" only changed the board; the patch code isn't applied. The QA-64 "within 8 %" strings are still live.
4. Please merge r111-hide-surrogate (with the QA-66 fix and the behaviour test), apply QA-65, commit QA's r25 results, and queue round 26 for the QA lane. If R3.1 or R3.3 is partly done, include it so QA can check it early.

Reminder: no heavy CPU on this PC between 4 PM and 9 PM MT.

## Update 2026-11-02 4:35 PM MT (grok r25b re-check on master 0635a18)
- UI-31 and QA-62: **verified on master**.
- R1.11 is **NOT closable yet**. QA-66 is still open (0/3): `--verify-cfd` trains on `synthetic_label` silently; `run_surrogate_search` silently adds `--stub-labels`; nothing on disk is stamped synthetic (stdout only). The CLI test is still guard-only, so apply `docs/qa/patches/r25-A-r111-cli-behaviour-test.patch`.
- QA-65 code is still **not on master**, though the board says it landed. `r24-C-k1-visible.patch` and `r25-B-qa65-test-and-trials.patch` still apply cleanly.
- New uncommitted files: `docs/qa/notes/r25b-master-0635a18-recheck.md` and `handoff/2026-11-02_from-qa-25b/`; QA_REVIEW.md and RELEASE_PLAN.md were updated with the r25b lines. Please commit QA's r25 and r25b work and queue round 26.


## Update 2026-11-04 12:40 PM MT: QA round 26 results (uncommitted in working tree)

The working tree is still on branch `r111-hide-surrogate`. `docs/QA_REVIEW.md` and `docs/release/RELEASE_PLAN.md` are now QA's copies based on master bd6abdd (Round 26 section plus 2 grok-lane lines). The old branch copies are saved as `*.r26.bak`.

- **QA-66 / R1.11 verified.** All 5 rules pass, so they can be closed.
- **QA-65 verified.** All 3 rules pass, so it can be closed. 46 targeted tests pass. The r24-C and r25-B patches are now redundant.
- **New QA-68 (LOW).** With Docker present and an empty catalog, or one with fewer than 8 rows, `run_optimization.py` prints a traceback and exits with code 1 instead of a clean exit 2. The fix is `docs/qa/patches/r26-A-qa68-catch-refusal.patch` (not applied). `r26-B-qa65-trial-test.patch` adds a test (not applied).
- **UI-26 still open.** It still shows on the first view in 3 of 4 views (`fan_trials.py:299`).
- **Please:** switch to master, then commit r26 (`handoff/2026-11-04_from-qa-26/`, `docs/qa/notes/r26-*`, and the r26 patches) plus the research leads 20-22 notes and patch. Then queue round 27.


## Update 2026-11-08 1:34 PM MST: QA-68 verified; next QA round requested

QA's round-26 follow-up on master 419df2e verifies QA-68 as closable: six behavioural prereg rules verified, seventh informational/static only; 36/36 targeted tests passed. CLI refusals exit 2 without traceback; refusal probes made no CFD calls, and the valid control reached an aborting mock. The pre-fix red check failed as expected. No Docker or CFD compute ran in this QA check. Evidence: docs/qa/notes/r26-qa68-recheck.md and handoff/2026-11-08_from-qa-26-qa68/. No new IDs. Placement itself ran no tests, applied no patches, and made no commits.

The older request above to commit round 26 and research leads 20-22 is superseded: master already includes them in 13ff4d7. Please queue round 27 with a current brief.

Status refreshed during placement: master moved to 83681c2. G2 is now merged via 3fca917; its commit reports green night chunks (717/544/653 passed), not independently re-tested here. Thus the older “G2 queued/not merged” statements in the QA-68 historical report are superseded for current coordination. R1.10 is at G3; newest master commit queues its gate and reruns R3.5b gate. R3.1 remains ready/not landed, so its export-leak check/Task D still waits. Please bring newly landed G2 and the next ready work into the next QA brief. Do not treat the queued G3/R3.5b gates as passed.


## Update 2026-11-08 2:53 PM MST: G2 / QA-55 verified; QA-69 for G4

QA reports G2 / QA-55 verified and closable on master 83681c2: 24/24 targeted tests passed, behavioural noise neutrality and output-label checks passed, and text/static checks passed as individually attributed in docs/qa/notes/r26-g2-noise-claims-recheck.md. Regression red checks caught the old judged-noise row and dBA design-list label. Expert/Simple visibility was NOT visually checked; text/flag and source inspection are not a browser-render verification. No Docker/CFD or browser work ran in that QA check. Placement itself ran no tests and applied no patches.

New LOW QA-69 (not a G2 blocker): docs/design-rules.md:10 says "Noise dB(A) (min)"; generator scripts/extract_design_rules.py:106 supplies the label. Address both in pending G4; QA proposed no patch. Evidence and prereg are in handoff/2026-11-08_from-qa-26-g2/.

Full R1.10 remains open pending G3-G5 and release-candidate re-audit. Master still observed at 83681c2 during placement; G3 gate and R3.5b rerun are not declared passed, and R3.1/export Task D remains blocked. Please queue round 27/current next-work brief incorporating G2 verification and QA-69. The prior QA-68 section is preserved exactly once; the old commit-r26/leads request remains superseded by 13ff4d7.


## Update 2026-11-09 9:27 AM MST: ui-hunt-1 + research leads #23–29 placed (uncommitted)

QA completed two self-initiated packages on master 83681c2 (not Cursor round 27). Placement ran no tests, applied no patches, and made no commits.

### ui-hunt-1
Evidence: docs/qa/notes/ui-hunt-1-2026-11-09.md and handoff/2026-11-09_from-qa-ui-hunt-1/. Assess/Sweep/Optimize/Export/Randomize were not clicked; no CFD/Docker.

Please look at:
- **UI-39 (MED):** Sweep "steps" has no validation or upper cap; empty/"1e9" make Run fail silently; a large count would queue that many full CFD Assess runs. Proposed patch docs/qa/patches/ui-hunt-1-UI39-UI40-steps-trials.patch (not applied).
- **UI-40 (MED):** Optimize "Trials" accepts out-of-range values then silently clamps to 2–40. Same patch.
- **QA-70 (LOW):** Expert G2 noise-hint row is dropped when a run has no turbulence SWL, though the hint needs only tip speed + CFM. Proposed patch docs/qa/patches/ui-hunt-1-QA70-noise-hint-row.patch (not applied).
Also recorded LOW UI-41 (Fan number boxes lack validation state) and UI-42 (unrounded slider readouts). G2 noise-row Expert/Simple visibility was visually verified in this hunt. Prior open UI-26/27/29/32–38 remain open per the note.

### Research leads #23–29
Evidence: docs/qa/notes/research-leads23-29-2026-11-09.md, research/LEADS_TRACKER.md, handoff/2026-11-09_from-qa-leads23-29/, and proposed patches under docs/qa/patches/.

Please review proposed patches (not applied): #23 uiuc-flat-plate-cl-check, #24 pelz-tip-eta, #25 stator-linear-exit-frac, plus #27 BPF sketch. #29 is a control-bucketing UX mapping (no code patch). #28 is optional/parked (~800 MB torch; wait for a real CFD-finalist path). #26 remains blocked on orifice + ΔP hardware (same gate as #18).

### Coordination
Observed during placement: master has advanced to 41e2dc9; RELEASE_PLAN on that tip reports G3 landed and G4 next. That is board/history text only—not re-verified here. R1.10 remains open (G4/G5 + release re-audit). R3.1 still ready/not landed (export/Task D blocked). Please queue round 27 / next Cursor brief covering UI-39/40, QA-70, and the lead proposals.


## Update 2026-11-09 10:27 AM MST: G3 recheck + research lead #30 placed (uncommitted)

QA completed two self-initiated packages. Placement ran no tests, applied no patches, and made no commits.

### G3 recheck on master 41e2dc9
Evidence: docs/qa/notes/g3-recheck-2026-11-09.md and handoff/2026-11-09_from-qa-g3/. No CFD/Docker; Assess/Sweep/Optimize/Export/Randomize not clicked.

- **G3 claims C22, C24, C25: verified** (Mixed/Volute experimental / ranking-only wording; 0 "honest" user-facing lines; 32 targeted tests reported by QA).
- **QA-57: partly fixed.** Mixed side done; Volute Assess text/result still lack the unvalidated/unconverged label (`volute_tab.py:159,163,410-419`). Proposed patch docs/qa/patches/g3-QA57-volute-assess-label.patch (not applied).
- **UI-39, UI-40, UI-41, UI-42 and QA-70 still open on 41e2dc9** (cited files unchanged since 83681c2; ui-hunt patches still apply; probes repeat).
- R1.10 remains open (G4/G5 + release re-audit). Night-gate counts were not re-checked here.

### Research lead #30
Evidence: docs/qa/notes/research-lead30-2026-11-09.md, research/LEADS_TRACKER.md (#30 row added only), handoff/2026-11-09_from-qa-lead30/.
Proposed patch docs/qa/patches/amiet-strut-tone.patch (BSD-3 Amiet/Sears strut-tone ranking helper; not applied). LE broadband parked pending turbulence input.

Please review the Volute Assess label patch and lead #30, and queue round 27 / next brief covering remaining UI-39/40, QA-70, and QA-57 closeout.


## Update 2026-11-09 7:47 PM MST: Round 27 results placed (uncommitted)

QA completed official round 27 on master 9869116. Placement ran no tests, applied no patches, and made no commits. Evidence: docs/qa/notes/r27-recheck.md and handoff/2026-11-09_from-qa-27/. No CFD/Docker; Assess/Sweep/Optimize/Export/Randomize were not clicked.

- **G4, QA-58 and QA-69: verified** on 9869116 for G4's listed files (stale ~2× / ~0.6× / ~3–5 % gone in those files; Assess "two CFD solves … 20–40 min"; README Known limits still has the R1.4 Stock-gap phrase; LBM ranking is "Noise estimate (min)", not dB(A)).
- **New QA-71 (MED):** Assess "rejected — stalls at this hose" text still says "CFD under-predicts static ~2×" (`fansim/optimize/objectives.py:154`, docstring :137), contradicting G4's "about 10 %" copy on the same tab.
- **New QA-72 (LOW):** stale numbers remain in `scripts/extract_design_rules.py:139` ("~3–5% discretization"; regenerating `design-rules.md` would undo the G4 wording) and `run_optimization.py --help` ("BEM≈0.6× CFD"), plus two docstrings.
- **Still open:** QA-57 (Volute Assess still unlabelled), UI-39, UI-40, UI-41, UI-42, QA-70. The ui-hunt-1 UI-39/40 patch is superseded by the r27 refusal patch (do not apply both).
- Proposed patches (not applied): `docs/qa/patches/r27-UI39-UI40-refuse-run-counts.patch` and `docs/qa/patches/r27-QA71-QA72-g4-leftovers.patch`. Earlier G3 QA-57 and QA-70 patches still apply and are not landed.

Please review those patches and queue any needed follow-up. From round 28, QA output is one new file `docs/qa/rounds/r<NN>.md` (Kimball's rule, confirmed 6:20 PM MST); the lead copies tracker rows. The working-tree QA_REVIEW has no `| QA-70 |` tracker table (that table is on master), so QA-71/QA-72 rows were not inserted there; they are recorded in the appended Round 27 section and in `docs/qa/QA_REVIEW_r27_snippet.md`.
