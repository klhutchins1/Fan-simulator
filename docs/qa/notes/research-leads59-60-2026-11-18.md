# Research leads #59–60 (2026-11-18) — Fan Sim QA

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Investigated against box master `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2` (`/workspace/fansim/repo-leads3941`). Pre-registration was committed first, in `/workspace/fansim/qa/prereg_r6` on branch `prereg/research-leads59-60` from a separate worktree (`/workspace/fansim/qa/prereg_wt_leads59-60`), **before** any demo re-run, formula implementation, licence-page numbers, domain inspection, sweep-spec drafting, or the missing-file check.

- Prereg commit: `505bf300f50d916c1277e2c3d458f52c3f951513` (2026-11-18 9:43 AM MST, America/Denver)
- No CFD, Docker, or OpenFOAM was run on the box. No outside STLs.
- No clone commits. Source edits are proposals in patches; behaviour-changing paths default off.
- Patches apply on `eeb0e2d` alone and together (`git apply --check`). Throwaway apply + tests: **33 passed** (`test_heatsink_dp`, `test_mrf_margin`, `test_presets`, `test_system_curve`, `test_score_caption`). Clone restored to clean `eeb0e2d`.
- Not sent for placement. Earlier research zips were not modified.

## Missing-file check (box copy vs eeb0e2d)

The three scout paths are **missing as written in both trees**. They were never at those locations on `eeb0e2d`.

| Scout path | Box copy `/workspace/fansim/src` | eeb0e2d `repo-leads3941` | Where the equivalent actually is |
|---|---|---|---|
| `src/memory/cockpit-trame-gotchas.md` | **not found** (no file of that name) | **not found** | Nowhere in either tree. `src/memory/` and eeb0e2d `memory/` hold the same `MEMORY.md` / `fan-sim-*.md` set; there is no `cockpit-trame-gotchas.md`. |
| `src/docs/validation/rig.md` | **missing at that path** | **missing at that path** | Present in **both** as `validation/rig.md` (box: `src/validation/rig.md`). `docs/validation/` exists in both and holds a12x25 reports, not `rig.md`. |
| `src/docs/validation/hardware_bom.csv` | **missing at that path** | **missing at that path** | Present in **both** as `validation/hardware_bom.csv`. |

So: `rig.md` and `hardware_bom.csv` are not missing from the box copy or from eeb0e2d; the scout paths used a `src/docs/validation/` prefix that neither tree uses. `cockpit-trame-gotchas.md` is genuinely absent from both.

Separately (not requested, noted because it affected the #59 demo): `src/config/problems/a12x25_reference.yaml` on the box copy is **not** the same file as eeb0e2d (older stations, no `section_wrap`; BEM free delivery **58.2 CFM** vs eeb0e2d **60.4 CFM**). We did not change either file.

## Licences

- **Simons 2003**, Electronics Cooling (page opened 2026-11-18, including formula images for a check only). Site footer: "Copyright © 2026 Lectrix®. All Rights Reserved." No CC licence. **Cite and restate only**; equation images were not vendored. Culham & Muzychka 2001 (IEEE) and Shah & London 1978: cited, not copied. Optional bypass article (Simons & Schmidt 2004) was not implemented; the no-bypass limit is documented.
- **Franzke et al. 2019**, Energies 12(15):2934. MDPI page opened. **Crossref licence URL `https://creativecommons.org/licenses/by/4.0/`** (verified 2026-11-18). Findings restated.
- **Manaserh et al. 2021**, Int. J. Heat Mass Transfer 174:121291. Crossref lists Elsevier TDM / STM licences only — **no CC BY**. NSF PAR accepted manuscript was used only to confirm numbers already named in the scout brief. **Cite numbers only**; the manuscript was not vendored.
- SAE 2011-01-0652: cite abstract only (paywalled). Chang et al. 2000 stays parked.

## #59 Plate-fin heatsink load — worth-it/proposed

**Status:** worth-it/proposed (opt-in). Gain vs effort: **S**.

Independent restatement (Shah & London fRe as 24× the classic series; Simons contraction/expansion, Dh ≈ 2b, V = G / (N_fin b H_f), developing-flow f_app) matches Simons equation (10) to ~3e-6 in fRe and matches the scout demo ΔP at 50 CFM to the reported tenth of a pascal:

| Cooler (illustrative, 120 mm face, 0.4 mm fins) | ΔP @ 50 CFM | fin-gap Re | linear share |
|---|---:|---:|---:|
| open, 2.4 mm pitch, 40 mm deep | **6.2 Pa** | 521 | 66 % |
| typical, 2.0 mm, 50 mm | **11.0 Pa** | 435 | 75 % |
| dense, 1.6 mm, 60 mm | **22.4 Pa** | 348 | 84 % |

Scout demo was re-run read-only on the box copy (free **58.2 CFM**): preset k·Q² op **40.0 CFM @ 12.8 Pa**; dense op **35.3 CFM** vs a pure k·Q² through the same 50 CFM point **38.8 CFM** (~10 % optimistic). On the eeb0e2d recipe (free **60.4 CFM**) the same ΔP curve gives dense **35.7 vs 39.8 CFM**. The formula agrees; operating CFM follows the fan curve.

A published numeric ΔP sanity check was **honestly skipped**: Simons' worked example is figure-only (10 fins × 12.5 mm, an unnamed fan delivers 4.1 CFM) with no tabulated Pa we could cite, and no easy licence-clean measured table turned up on a light search (several hits were CC BY-NC-ND or unlicensed).

**Limits:** heat pipes, dimpled/staggered/louvered fins, and bypass around an unshrouded stack are ignored — low-side ballpark for a ducted/shrouded stack, laminar Re only. Radiator preset stays a number (Chang 2000 parked).

**Relation to #38 and #41:** this is the cooler-side partner of lead 38's "my case" grille/filter hose and lead 41's push-pull combiner. A tower cooler with two fans is the lead 41 series case, now with a more honest (mostly linear) hose than 20 Pa k·Q². All three should stay composable; this patch does not merge them.

**Patch:** `docs/qa/patches/heatsink-fin-stack-load.patch` — new `fansim/optimize/heatsink_dp.py`; `my_heatsink_hose` / `hose_ab_for_screen(..., fins=)` in `presets.py`; `intersect_fan_hose_ab` and an optional `hose_ab=` on `bem_screen_cfm`. The named `heatsink` preset remains **20 Pa at 50 CFM, k·Q²**. Tests: `tests/test_heatsink_dp.py`.

## #60 MRF zone margin — proposed/blocked-on-CFD

**Status:** proposed/blocked-on-CFD. Gain vs effort: **S** for the spec + caveat; the A/B itself waits on Kimball's machine. No CFD was run here.

**Licence / numbers:** Franzke 2019 **CC BY 4.0** (Crossref). The paper itself is about transport through the zone (temperature/wake vs RBM). It also states, from earlier work, that MRF commonly under-predicts the fan curve at low-to-medium flow, that "a large MRF domain has therefore been shown to give better agreement with experimentally obtained fan curves," that a sufficient axial extent helps uniform inflow, and that the zone must be rotationally symmetric and **must not contain stationary, non-rotationally symmetric parts** (struts). Tight packing often prevents a large domain.

Manaserh 2021, **numbers only**, confirmed from the NSF PAR accepted manuscript table for the free environment (FE): experiment 29.26×10⁻³ m³/s and 428 Pa; MRF 26.89×10⁻³ m³/s (**8.1 % low** on max flow) and 494.45 Pa (**15.5 % high** on max static). The 3.9 % figure in the abstract is the blocked/ITE case, not free delivery. The 602 Pa figure in that table is the lumped-fan CFD, not a vendor curve — we do not repeat the scout's vendor-curve wording. These numbers are an order-of-magnitude floor, **not a correction factor**. The caveat is judged sound on that basis and is included.

**Code inspection (`eeb0e2d`):**

- `fansim/cfd/domain.py` `rig_for_impeller(..., mrf_margin_mm=2.0)` pads **both** ends: `mrf_z_min = z_lo - margin`, `mrf_z_max = z_hi + margin`.
- `fansim/validation/reference_stl.py` `rig_for_reference_stl` does the same from the STL z-bounds (default 2 mm). `scripts/run_a12x25_validation.py` `_rig_for_case` never overrides the default, so close-reference validation is 2 mm both sides.
- FAN-01 already uses `FAN01_MRF_MARGIN_MM = 5.0`.
- Exhaust struts: `fansim/cfd/frame.py` `STRUT_AFTER_MRF_MM = 0.5`; `default_frame_z_start_mm = mrf_z_max + 0.5 mm`. Growing **downstream** margin moves `mrf_z_max` and therefore **moves the struts** (geometry change). Downstream padding is already at the maximum that keeps a 0.5 mm gap in front of the current strut LE.

In-tree close-reference STL (`validation/reference/a12x25_impeller.stl`): z = ±8.35 mm (depth 16.7 mm), tip radius ~55.3 mm. Default MRF z = ±10.35 mm; strut LE 10.85 mm. Upstream-only 5 / 10 mm: `mrf_z_min` = −13.35 / −18.35 mm; `mrf_z_max` and strut LE stay put.

**Sweep spec (for Kimball's machine, not run here):** `research/proto/lead60/SWEEP_SPEC.md`. Three free-air cases, close-reference STL, tip gap 0.5 mm, `base_cell=0.006`, no layers, open duct — the same setup as the §10 **49.8 CFM (−17 %)** result. Upstream padding **2 / 5 / 10 mm**, downstream fixed at 2 mm. Pass/fail and default-change rule are the pre-registered ones: if free-air CFM moves by **more than 2 %** vs the 2 mm case (about **1.0 CFM** on 49.8), prefer the larger zone that produced the move as the new default and record it in the report; if the move is ≤ 2 %, rule the zone-size knob out in the §5 table and keep the method-floor caveat. Optional framed follow-up must pin strut LE at 10.85 mm.

**Patch:** `docs/qa/patches/mrf-method-floor-caveat.patch` — `mrf_axial_bounds` + optional `mrf_upstream_mm` / `mrf_downstream_mm` (defaults unchanged); `MRF_METHOD_FLOOR_NOTE`; §5 row in `docs/validation/a12x25_pq_report.md`; a paragraph in `docs/how-scores-are-computed.md`; a Results caption under the Gold ✕ note (expert mode). Tests: `tests/test_mrf_margin.py`.
