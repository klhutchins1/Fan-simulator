# Pre-registration: research leads #59–60 (2026-11-18 scout batch)

**Written:** 2026-11-18 09:42 MST (9:42 AM MST, America/Denver), before any
demo re-run, heatsink formula implementation, published dP sanity
check, licence-page numbers, `cfd/domain.py` / `reference_stl.py`
inspection, MRF sweep-spec drafting, caveat-text drafting, or the
box-copy vs eeb0e2d missing-file check.

**Code under test:** box master `eeb0e2d` (existing clone
`/workspace/fansim/repo-leads3941`). origin/master on the
investigation clone is still `eeb0e2d`, so work stays on that commit
unless a newer *master* appears. On `eeb0e2d`, `validation/rig.md`
and first-print docs live under `validation/` / `docs/validation/`,
not `src/validation/` — the missing-file check below will confirm
whether the scout's `src/memory/` and `src/docs/validation/` paths
are absent from the box copy, the eeb0e2d tree, or both.

**Seen before writing:** INTEGRATION_LEADS.md "## 2026-11-18 daily scout"
(the brief, including the scout's claimed demo numbers and literature
figures as *targets to check after this commit*, not as results),
LEADS_TRACKER.md rows #59–60 with status "new", a *listing only* of
`research/proto/scout1118/` (it contains `heatsink_dp_demo.py`,
`_stub.py`, and `__pycache__`; the demo was not opened for code or
results), and the standing QA rules used for leads #57–58. No demo
run, Electronics Cooling / MDPI / NSF-PAR page, published heatsink
dP table, or CFD/domain source inspection was collected for this
batch before this commit.

**Branch:** `prereg/research-leads59-60` in a separate worktree
`/workspace/fansim/qa/prereg_wt_leads59-60`, forked from `prereg_r6`
master `31228d0`. One commit, this file only.

**Scope:** leads #59–60 only. No CFD / Docker / OpenFOAM / Assess /
Sweep / Optimize / Export / Randomize clicks. Lead #60 must not run
CFD on the box; the deliverable is a ready-to-run sweep spec for
Kimball's machine plus (if judged sound) a caveat-text patch. No
outside STLs. No source edits or commits in investigation clones;
behaviour-changing proposals are patches with defaults off. CPU and
token use stay light. Do not send for placement. Do not modify
earlier research zips.

**Outputs planned (after data):** notes under
`docs/qa/notes/research-leads59-60-2026-11-18.md`; patches under
`docs/qa/patches/` (suggested names: `heatsink-fin-stack-load.patch`,
`mrf-method-floor-caveat.patch`); a 3-case MRF-margin sweep spec
under `docs/qa/` or `research/proto/lead60/`; tracker rows #59–60
updated in place (never deleted); zip
`/workspace/fansim/research_leads59-60_out.zip` with a manifest and
sha256. Also report whether
`src/memory/cockpit-trame-gotchas.md`,
`src/docs/validation/rig.md`, and
`src/docs/validation/hardware_bom.csv` are missing from the box
copy vs the eeb0e2d tree.

## Status vocabulary

`worth-it/proposed` | `not-worth-it` | `blocked` | `proposed/blocked-on-CFD`

(`proposed/blocked-on-CFD` is allowed for lead #60: the box cannot
run the A/B, so a complete sweep spec plus a sound caveat may still
be proposed while results wait on Kimball's machine.)

## Shared gates

- **L0 licence:** reject NC, ND, GPL, LGPL, AGPL. Prefer restating
  published formulas in our own words. Cite paywalled papers and
  standards; do not copy them (including from sample PDFs).
  Simons 2003 (Electronics Cooling): confirm reuse terms from a page
  we open, or restate the formula in our own words and cite only;
  do not vendor the article or its equation images. Culham &
  Muzychka 2001 (IEEE) and Shah & London: cite; do not copy the
  papers. Optional bypass add-on (Simons & Schmidt 2004): same rule;
  only if we open it and it is useful, otherwise note the limit and
  skip implementing bypass. Franzke et al. 2019: verify **CC BY**
  from a page we open (scout said CC BY 4.0 via Crossref / MDPI).
  Manaserh et al. 2021 (Elsevier; accepted manuscript on NSF PAR
  with no CC licence per the scout): **cite numbers only**; do not
  copy figures or text. SAE 2011-01-0652: cite the abstract only
  (paywalled). Chang et al. 2000 louver-fin correlation stays parked
  (paywalled; not in this batch's patches).
- **L1** no source edits/commits in clones; **L2** cheap prototypes,
  CPU light; **no CFD / Docker / OpenFOAM on the box**.
- **Missing-file check (after this commit):** report whether
  `src/memory/cockpit-trame-gotchas.md`, `src/docs/validation/rig.md`
  and `src/docs/validation/hardware_bom.csv` are absent from the box
  copy, from the eeb0e2d tree, or both, and where the eeb0e2d
  equivalents actually live if they exist under other paths. Report
  only; do not invent or copy files into the source tree.

## Per-lead worth-it criteria

### #59 Plate-fin heatsink pressure-drop curve (Simons 2003 / Culham–Muzychka / Shah–London)

**Prototype:** independently re-derive the parallel-plate / rectangular-
duct pressure-drop formula in our own words (channel friction,
developing-flow or apparent-friction terms as used by the restated
Simons / Shah–London form, entrance/exit losses if they are part of
that form). After this commit, check it against the scout demo
(`research/proto/scout1118/heatsink_dp_demo.py`, illustrative
geometry only) and report our own numbers for the scout's three
coolers at 50 CFM and the dense-cooler operating point vs a pure
k·Q² curve (scout claims **6.2 / 11.0 / 22.4 Pa** at 50 CFM and
dense **35.3 vs 38.8 CFM**). If a Simons worked example is readable
from a page we open, compare that too. Sanity-check against any
openly published heatsink ΔP data if one is easy to find and
licence-clean; if not, say so and skip. Write an **opt-in** patch
for `fansim/optimize/presets.py` and the quick fan screen so a "my
heatsink" load can be built from fin geometry and stored as
ΔP = a·Q + b·Q²; the existing heatsink preset (the guessed 20 Pa at
50 CFM, k·Q²) stays the default and is unchanged when the option is
off. Document limits (heat pipes, fin dimples/stagger, flow bypass
around an unshrouded stack) and how this sits next to lead #38
("my case" load) and lead #41 (push-pull combiner). No new CFD. No
patent search required; if we happen to open one, flag only, not
legal advice.

**worth-it/proposed** if ALL of: (a) sources pass L0 or we only
restate formulas we are allowed to use; (b) our independent
implementation agrees with the restated form and we have reported
our own demo numbers vs the scout's 6.2/11.0/22.4 Pa and 35.3 vs
38.8 CFM; (c) the published ΔP sanity check is done or honestly
skipped; (d) the opt-in patch leaves the existing preset / default
screen behaviour unchanged; (e) limits and the #38 / #41 relation
are documented.

**not-worth-it** if the restated formula disagrees with the scout or
with the opened source in a way we cannot reconcile, or the curve
does not usefully improve on the guessed 20 Pa k·Q² preset (for
example it does not change operating points or design rankings
enough to justify a form, and no honest caveat is worth shipping).

**blocked** if we cannot independently restate or run the formula, or
a source we would need to rely on fails L0 and no findings-only /
own-code path remains.

### #60 MRF rotating-zone margin (Franzke 2019; Manaserh 2021 numbers only)

**Prototype:** do **not** run CFD, Docker, or OpenFOAM on the box.
Verify the Franzke 2019 CC BY licence from a page we open. Cite
Manaserh 2021 numbers only (scout: free-flow **8.1 % low**, max
pressure **15.5 % high** on a carefully done small-electronics-fan
case; those figures are targets to confirm from a citable record
after this commit, not results). Inspect `fansim/cfd/domain.py` and
`validation/reference_stl.py` for how `mrf_margin_mm` is used and
where the struts limit the downstream margin (`STRUT_AFTER_MRF_MM`
or equivalent). Produce a ready-to-run **3-case** sweep spec for
Kimball's machine: upstream padding **2 / 5 / 10 mm** (free to
grow), downstream padding only up to the real strut position so
struts stay outside the zone; include the case files or exact
commands, the close-reference STL / tip-gap 0.5 mm setup the scout
named if that is how the in-tree validation is run, pass/fail
rules, and **what result would change the default** (pre-registered
here: if free-air CFM moves by **more than 2 %** relative to the
current 2 mm padding, prefer the larger zone that produced the
move as the new default and record it in the validation report; if
the move is ≤ 2 %, rule the zone-size knob out in the §5 error
table and document an MRF method-floor caveat instead of retuning
geometry to close a method gap). The ~8 % figure is a literature
order-of-magnitude floor (one 12,000 rpm server/electronics fan),
**not** a correction factor to apply to fansim numbers. If we judge
that caveat sound after licence and source checks, add a patch
with the "~8 % MRF method floor" text for Results and/or
validation docs; if we do not, explain why and skip the patch.
Status for this lead is expected to be `proposed/blocked-on-CFD`
when the spec and (optional) caveat are complete but the A/B has
not been run.

**worth-it/proposed** only if the above is complete *and* CFD results
from the specified sweep are already in hand from a prior allowed
run (not expected on this box).

**proposed/blocked-on-CFD** if ALL of: (a) Franzke licence is
verified CC BY from a page we open, and Manaserh is cited numbers-
only; (b) `mrf_margin_mm` use and the strut-limited downstream
margin are documented from the inspected sources; (c) the 3-case
sweep spec is ready to run on Kimball's machine, with the pass/fail
and default-change rule above; (d) the caveat patch is included if
judged sound, or honestly omitted; (e) no CFD was run on the box.

**not-worth-it** if inspection shows the lever is already tested, or
the literature does not support even a qualitative method-floor
note and zone size is not a real untested knob.

**blocked** if we cannot inspect the code paths, or Franzke fails L0
and no findings-only path remains.

## What will not be changed after this commit

These pass/fail rules are fixed, including the #60 default-change
threshold (free-air CFM move of more than 2 % vs the 2 mm padding).
Measured numbers, licence outcomes, sanity-check results, the
missing-file finding, and the final status for each lead will be
written after data collection.
