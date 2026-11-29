# Pre-registration: research leads #57–58 (2026-11-17 scout batch)

**Written:** 2026-11-17 09:39 MST (9:39 AM MST, America/Denver), before any
prototype re-run, Gutin formula implementation, Zawodny readout, lip
geometry prototype, or licence-page numbers.

**Code under test:** box master `eeb0e2d` (existing clone
`/workspace/fansim/repo-leads3941`). Kimball also has an
`r111-hide-surrogate` checkout on the box; origin/master on the
investigation clone is still `eeb0e2d`, so work stays on that commit
unless a newer *master* appears. On `eeb0e2d`, `validation/rig.md`
lives under `validation/`, not `src/validation/`.

**Seen before writing:** INTEGRATION_LEADS.md "## 2026-11-17 daily scout"
(the brief), LEADS_TRACKER.md rows #57–58 with status "new", a *listing
only* of `research/proto/scout1117/` (it contains `gutin_demo.py`; the
file was not opened for code or results), and the standing QA rules
used for leads #55–56. No demo, NTRS PDF, J-STAGE/Hindawi licence page,
patent record, or `propeller/noise.py` result was collected for this
batch before this commit.

**Branch:** `prereg/research-leads57-58` in a separate worktree
`/workspace/fansim/qa/prereg_wt_leads57-58`, forked from `prereg_r6`
master `31228d0`. One commit, this file only.

**Scope:** leads #57–58 only. No CFD / Docker / OpenFOAM / Assess /
Sweep / Optimize / Export / Randomize clicks. No outside STLs. No
source edits or commits in investigation clones; behaviour-changing
proposals are patches with defaults off. CPU and token use stay light.
Do not send for placement. Do not modify earlier research zips.

**Outputs planned (after data):** notes under
`docs/qa/notes/research-leads57-58-2026-11-17.md`; patches under
`docs/qa/patches/` (suggested names: `gutin-rotor-tone.patch`,
`inlet-bellmouth-lip.patch`); tracker rows #57–58 updated in place
(never deleted); zip `/workspace/fansim/research_leads57-58_out.zip`
with a manifest and sha256.

## Status vocabulary

`worth-it/proposed` | `not-worth-it` | `blocked`

## Shared gates

- **L0 licence:** reject NC, ND, GPL, LGPL, AGPL. Prefer restating
  published formulas in our own words. Cite paywalled papers and
  standards; do not copy them (including from sample PDFs). NACA
  TM 1195 and Zawodny 2016: confirm Public Use Permitted from NTRS
  pages we open. Deming TN 679: verify public-use status on a page we
  open, or cite only and do not vendor its thickness-noise add-on.
  Liu 2014 (J-STAGE) and Liu 2012 (Hindawi): confirm reuse licence
  from a page we open before relying on figures or numbers; findings
  may be restated if the licence is open (e.g. CC BY). Benedek 2021
  is Elsevier: cite only; do **not** claim the web-summary ~5–6 dB
  unless we can verify that figure from a source we open. US20100183437:
  flag status from a page we open; this is not legal advice.
- **L1** no source edits/commits in clones; **L2** cheap prototypes,
  CPU light.
- **Dirty venv / lockfile (lead 57):** the scout notes that an
  `uv run` of the demo synced `src/.venv` (SciPy had been missing).
  After this commit, inspect whether the box `src/.venv` or a lockfile
  was left dirty and report it. Do not silently "fix" lockfiles as
  part of this investigation; document the state.

## Per-lead worth-it criteria

### #57 Gutin rotor-tone formula (NACA TM 1195)

**Prototype:** independently verify the scout's stand-alone idea.
After this commit, either re-run a carefully read copy of
`research/proto/scout1117/gutin_demo.py` and/or re-implement the Gutin
loading-tone formula in our own words from TM 1195 (Bessel term, thrust
and torque contributions, BPF and harmonics, observer distance and
angle). Report our own dB at 1 m for the scout's example inputs
(9×6 in, 2-blade, 6000 rpm, T = 5 N, Q = 0.09 N·m at 60°/90°/120°;
same thrust with 3 blades; 120 mm-class fan T = 0.03 N, Q = 0.004 N·m,
9 vs 7 blades at 90°) and say whether they agree with the scout's
~57–65 dB / ~45–54 dB / ≈ −171 dB / ≈ −116 dB figures and BPF 200 Hz.
If a Zawodny 2016 case is usable and light (public NTRS data or a
table we can cite without copying figures), compare one case; if not
accessible or not light, say so and skip. Compare Gutin levels (or a
Gutin-based ranking) with the current hand-tuned weights in
`fansim/propeller/noise.py` on a small, honest set of in-tree or
cheap prop designs, and state whether design *rank* changes. Independently
confirm or refute the ~−170 dB rotor-alone fan tone at 1 m for a
120 mm, 9-blade, 2000 rpm fan, with the thrust/torque source stated
(in-tree BEM vs the scout's example inputs). Propose an **opt-in**
patch that can replace or sit beside the hand-tuned score; the old
score remains the default or an explicit fallback. Defaults stay
unchanged. No new CFD.

**worth-it/proposed** if ALL of: (a) TM 1195 (and Zawodny if used)
licences pass L0 from pages we open; Deming is verified or cited-only;
(b) our implementation agrees with the restated TM 1195 form and we
have reported our own demo numbers vs the scout's; (c) the Zawodny
check is done or honestly skipped; (d) we have a clear statement on
whether Gutin changes prop rankings vs `propeller/noise.py`; (e) the
fan rotor-alone tone is confirmed or refuted with stated inputs;
(f) the opt-in patch leaves the default score unchanged.

**not-worth-it** if the formula as implemented disagrees with TM 1195,
or it is not a useful replacement/companion for the current score
(for example it does not change rankings and offers no clearer
absolute-dB hook, and the fan-tone check is not worth a cockpit note
on its own).

**blocked** if we cannot independently restate or run the formula, or
a needed source fails L0.

### #58 Inlet bellmouth lip on the printed frame / shroud

**Prototype:** verify Liu 2014 (J-STAGE) and Liu 2012 (Hindawi)
licences from pages we open. Benedek 2021: cite only; claim the
~5–6 dB tip-leakage-noise figure only if we verify it from a source
we open, otherwise flag it as unverified. Prototype an optional lip
radius in the 0.05–0.10 D range on the in-tree frame/shroud geometry
as a patch, **off by default**, with existing output identical when
the option is off (or radius is zero). Check the Fit depth budget on
the 25 mm-class frame (whether the lip eats axial length or can sit
proud of the frame face) and whether a circular-arc lip is a clean
FDM print (overhang / bridging, stated in our own words). Flag
US20100183437 status from a page we open; this is not legal advice.
No A/B CFD.

**worth-it/proposed** if ALL of: (a) Liu licences pass L0 or we only
restate findings we are allowed to use, and Benedek is handled as
above; (b) the opt-in lip patch exists and default/off output is
identical; (c) Fit budget and FDM notes are honest; (d) patent status
is flagged, not advised.

**not-worth-it** if a usable open source cannot support even a
findings-only lip, or the lip cannot be added without breaking default
geometry / Fit, or FDM/Fit constraints make a 0.05–0.10 D lip
impractical with no honest workaround to document.

**blocked** if we cannot identify the frame/shroud geometry path, or a
source we would need to rely on fails L0 and no findings-only path
remains.

## What will not be changed after this commit

These pass/fail rules are fixed. Measured numbers, licence outcomes,
rank-change results, Fit/FDM notes, and the final status for each
lead will be written after data collection.
