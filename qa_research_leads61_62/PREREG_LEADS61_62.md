# Pre-registration: research leads #61–62 (2026-11-19 scout batch)

**Written:** 2026-11-19 09:41 MST (9:41 AM MST, America/Denver), before any
licence-page or LICENSE-file readout, repo grep for FluidX3D / XLB / Warp
notes, XLB smoke-log read, BEM shaft-power re-derivation, TCF / INA driver
page, hardware_bom / rig_logger / fan_bem inspection, port-feasibility
drafting, or the tracker line-65 formatting fix.

**Code under test:** box master `eeb0e2d` (existing clone
`/workspace/fansim/repo-leads3941`). origin/master on the investigation
clone is still `eeb0e2d`, so work stays on that commit unless a newer
*master* appears. On `eeb0e2d`, `validation/rig.md` and
`validation/hardware_bom.csv` live under `validation/`, not
`src/docs/validation/`.

**Seen before writing:** INTEGRATION_LEADS.md "## 2026-11-19 daily scout"
(the brief, including the scout's claimed licence wording, demo numbers
and smoke-test figures as *targets to check after this commit*, not as
results), LEADS_TRACKER.md rows #61–62 with status "new", a notice that
tracker line 65 has extra `|` characters (the line was listed only, not
edited), a *listing only* of `research/proto/scout1119/` (it contains
`xlb_cpu_smoke.py`, `xlb_cpu_smoke.log`, `shaft_power_demo.py`,
`_stub.py`, plot/PNG/STL artefacts; none were opened for code, logs or
results), and the standing QA rules used for leads #59–60. No LICENSE
file, GitHub licence API result, BEM curve, or XLB log was collected for
this batch before this commit.

**Branch:** `prereg/research-leads61-62` in a separate worktree
`/workspace/fansim/qa/prereg_wt_leads61-62`, forked from `prereg_r6`
master `31228d0`. One commit, this file only.

**Scope:** leads #61–62 only, plus a formatting-only fix of LEADS_TRACKER.md
line 65 (extra `|` characters; **content must not change**). No CFD of any
kind on the box, including XLB / LBM / FluidX3D / OpenFOAM / Docker solver
runs. **Do not run XLB** (the scout already ran a CPU smoke test; after
this commit, only *read* its log). No Assess / Sweep / Optimize / Export /
Randomize clicks. No outside STLs. No source edits or commits in
investigation clones; behaviour-changing proposals are patches with
defaults off. CPU and token use stay light. Do not send for placement.
Do not modify earlier research zips.

**Outputs planned (after data):** notes under
`docs/qa/notes/research-leads61-62-2026-11-19.md`; patches under
`docs/qa/patches/` (suggested names: `fluidx3d-licence-note.patch`,
`ina226-rig-power.patch`); a short XLB port-feasibility note under
`docs/qa/` or `research/proto/lead61/`; tracker rows #61–62 updated in
place (never deleted) and line 65 formatting fixed without changing
content; zip `/workspace/fansim/research_leads61-62_out.zip` with a
manifest and sha256.

## Status vocabulary

`worth-it/proposed` | `not-worth-it` | `blocked` | `proposed/blocked-on-hardware`

(`proposed/blocked-on-hardware` is allowed for lead #62 if the documentation
and opt-in logger patch are complete but a physical INA measurement has
not been run. Lead #61 is not blocked on a GPU test: an RTX 4070 Ti run
is out of scope here and, if done later, is only on Kimball's machine.)

## Shared gates

- **L0 licence:** reject NC, ND, GPL, LGPL, AGPL. Prefer restating
  published formulas and findings in our own words. Cite paywalled
  papers, standards, and vendor PDFs; do not copy them (including the
  Twin City Fan FE-2300 PDF — **cite only**, do not vendor). FluidX3D
  licence: verify the current LICENSE text from a page or file we open
  (scout: commercial use is not allowed). XLB and NVIDIA Warp: verify
  **Apache-2.0** from a LICENSE file or GitHub/PyPI licence record we
  open. INA219 / INA226 (and any INA260 we mention) driver licences:
  verify MIT / BSD from a page or file we open; reject if a needed
  driver is NC/ND/GPL/LGPL/AGPL and no other clean driver remains.
  The XLB paper (Ataei & Salehipour 2024) and ITherm 2016: cite only
  unless an open licence is confirmed from a page we open. No patent
  search is required; if we happen to open one, flag only, not legal
  advice.
- **L1** no source edits/commits in clones; **L2** cheap prototypes,
  CPU light; **no CFD / LBM / XLB / FluidX3D / Docker / OpenFOAM on
  the box**.
- **Tracker formatting (after this commit):** fix LEADS_TRACKER.md
  line 65 so extra `|` characters no longer break the markdown table,
  without changing the factual content of that row.

## Per-lead worth-it criteria

### #61 XLB (Apache-2.0) as a commercial-safe alternative + FluidX3D licence flag

**Prototype:** after this commit, verify FluidX3D's *current* LICENSE
text directly (the commercial-use ban and any other restrictions the
file actually states). Confirm that fansim bundles no FluidX3D code
and that it calls an external build at `../FluidX3D` (or equivalent).
Grep the eeb0e2d tree (README, `docs/validation/dependency_peer_audit.md`,
`docs/fluidx3d-setup.md`, bibliography, roadmap, memory files) for any
existing licence or dependency note and report what is and is not
already said. Verify the XLB and Warp Apache-2.0 licences from a
LICENSE file or GitHub/PyPI record we open. Check whether XLB has a
rotating-rotor and/or IBM example (scout named
`examples/cfd/rotating_sphere_3d.py` and
`examples/ibm/wind_turbine_ibm.py`); confirm or refute from a tree or
page we open, without running those examples. Read the scout's CPU
smoke log only (`research/proto/scout1119/xlb_cpu_smoke.log`); do not
re-run XLB or recreate the scout venv. Deliverable: a patch that adds
a FluidX3D licence note to the README and/or the dependency audit
(this note is worth shipping even if XLB is not adopted). Also write a
short port-feasibility note on what `fansim/cfd/lbm_shutoff.py`,
`lbm_geometry_ab.py` and `des_fwh.py` would need for an optional XLB
path. Do **not** claim speed or accuracy. A full port is effort **L**;
an RTX 4070 Ti test would be on Kimball's machine only and is not part
of this investigation. No XLB / FluidX3D solver run. Defaults stay
unchanged (licence text and a feasibility note only; no new required
dependency).

**worth-it/proposed** if ALL of: (a) FluidX3D, XLB and Warp licences
are verified from sources we open, and L0 is respected (FluidX3D may
remain an optional personal/research external tool if its commercial
ban is confirmed, provided the note is honest and no FluidX3D code is
vendored); (b) we have confirmed or refuted bundling of FluidX3D code
and reported the grep of existing notes; (c) the rotating-rotor / IBM
example check is done or honestly skipped; (d) the scout smoke log is
read, not re-run; (e) the licence-note patch exists; (f) the
port-feasibility note exists and does not claim speed or accuracy.

**not-worth-it** if the FluidX3D restriction is already fully and
accurately documented in-tree *and* an XLB path is not worth even a
feasibility note (for example XLB has no usable rotor/IBM hook and no
licence-clean reason remains to mention it).

**blocked** if we cannot verify a needed licence, or a source we would
need to rely on fails L0 and no findings-only path remains.

### #62 Rig electrical power (INA219/INA226) + BEM shaft-power check

**Prototype:** check the INA219 / INA226 driver licences (MIT/BSD as
claimed) from a page or file we open. The Twin City Fan FE-2300 PDF is
**cite only**; do not vendor it or copy long excerpts. Independently
re-derive Stock BEM shaft power vs flow at 2000 rpm from
`fansim/fan_bem.py` (BEM is allowed; **no CFD**). Report our own
peak shaft power, near-shut-off shaft power, and peak static
efficiency, and say whether they confirm or refute the scout's
**0.65 W peak / 0.08 W near shut-off / 54 % peak static efficiency**.
State the recipe used (eeb0e2d `a12x25_reference.yaml` and, if the
scout used a different box-copy recipe, say so). If power falling
toward shut-off is a model artefact, explain why (stall / no-loss
handling or other), and flag it as a QA finding with a stated
severity. Deliverable: a patch that adds INA226 (and INA219 if we
judge both should be listed) to `validation/hardware_bom.csv`, a
wiring / measurement procedure in `validation/rig.md` (including
bare-motor subtraction at matched rpm), and an **opt-in** power
column on `scripts/rig_logger.py`, with existing logger behaviour
unchanged when the column is unused. No hardware purchase or live
measurement is required on the box.

**worth-it/proposed** if ALL of: (a) driver licences pass L0 and TCF
is cited only; (b) we have reported our own BEM numbers vs the
scout's 0.65 / 0.08 W and 54 %; (c) the falling-power shape is
explained or honestly left open, with a severity if it is a QA
finding; (d) the opt-in patch leaves default logger behaviour
unchanged and the BOM / rig procedure is honest.

**proposed/blocked-on-hardware** if (a)–(d) hold but a physical INA
measurement is still needed before treating the BEM power curve as
settled against a real fan (expected if we do not run hardware).

**not-worth-it** if the BEM power numbers already match a checked
measurement and no logger/BOM/procedure gap remains, or the sensors
cannot be licence-cleared and no alternative remains.

**blocked** if we cannot run the BEM check or a needed source fails
L0 and no findings-only path remains.

## What will not be changed after this commit

These pass/fail rules are fixed. Measured numbers, licence outcomes,
the BEM vs scout comparison, the QA-finding severity, the line-65
formatting fix, and the final status for each lead will be written
after data collection.
