# Research leads #55–56 (2026-11-16) — Fan Sim QA

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Investigated against box master `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2`. Kimball's tree HEAD is `r111-hide-surrogate` @ `606132a`; no newer investigation clone than `eeb0e2d` was used. Pre-registration was committed first, in `/workspace/fansim/qa/prereg_r6` on branch `prereg/research-leads55-56` from a separate worktree (`/workspace/fansim/qa/prereg_wt_leads55-56`), **before** any prototype re-run, FAN-01 LDA readout, or K1 implementation.

- Prereg commit: `e799383a28f84e6f99d21f6c56069387e52b2e8c` (2026-11-16 9:41 AM MST, America/Denver)
- No CFD, Docker, or OpenFOAM. No outside STLs used (FAN-01 `lda_data.zip` only).
- No clone commits. Source edits are proposals in patches; behaviour-changing paths default off.
- `validation/rig.md` and the first-print plan live under `docs/validation/first_print_measure_plan.md` and `validation/` on this checkout (not `src/validation/`).
- Patches apply on `eeb0e2d` alone and together (`git apply --check`). Throwaway apply + tests: 40 passed (background, ingest, logger, store, `test_fan_bem`, `test_fan_bem_sre`, `test_bem_no_rise`). Clone restored to clean `eeb0e2d`.

## Licences

- NASA SP-36 (Johnsen & Bullock eds., 1965), NTRS citation 19650013744 / chapter 19650013752: **Distribution Limits Public; Copyright Work of the US Gov. Public Use Permitted** (NTRS page opened 2026-11-16). Equations restated in our own words; the standard is cited, not copied. `nasa/turbo-design` was not used (still unlicensed / on the rejects list).
- FAN-01 LDA: Krömer et al., Zenodo record 23943494 (concept doi:10.5281/zenodo.8418340), **CC BY 4.0**, confirmed on the record page opened 2026-11-16. Downloaded only `lda_data.zip` (750,500 bytes; sha256 `3c527f49b02e9e1b80718915a79468381e927dfb8239ba68f7a33d575df4f707`; Zenodo md5 `4cafb1602e81dc18f1681e6facd495a0`). The in-tree `validation/reference/fan01/` folder on `eeb0e2d` has the characteristic and CAD, not this LDA zip.
- ISO 3744: **cited only**, rule restated in our own words; no standard text copied.
- Kardous & Shaw 2014 / NIOSH SLM: the NIOSH Sound Level Meter Application brochure (CDC PDF, opened 2026-11-16) cites Kardous & Shaw 2014 and states that 4 of the 2014 iOS apps met **±2 dB(A)** mean difference from a Type 1 meter, and that the 2016 follow-up with a **calibrated external microphone** was within **±1 dB(A)**. PMC, AIP, Europe PMC, and CDC stacks pages for the 2014 paper returned 403 or a challenge this turn, so the scout's "65–95 dB test range" was **not independently re-read from a page that returned content**. The brochure we did open does not restate that band. Phone accuracy at ~22–35 dB(A) is therefore unproven by the sources we opened.

## #55 Simple radial equilibrium (SRE) + hub-starvation flag — worth-it/proposed

**Status:** worth-it/proposed (opt-in diagnostic). Not a P–Q level fix.

### Independent check of the scout prototype

The scout demo (`research/proto/scout1116/sre_demo.py`) loaded `/workspace/fansim/src/config/problems/a12x25_reference.yaml`, which is **Stock v2** (planar / 2026-09-29 fit). On `eeb0e2d`, `config/problems/a12x25_reference.yaml` is **Stock v3** (cylinder sections, 2026-10-13). `a12x25_reference_planar.yaml` matches the scout yaml. Numbers below were produced by an independent proto (`research/proto/lead55/verify_sre.py`) that uses in-tree `_table_polar` and the same shut-off helper as `pq_curve`, plus a 30-point linear intercept to match the scout's reported shut-off method.

SRE-off vs in-tree `pq_curve` (same 22-point sweep, `_shut_off_pa`):

| Recipe | In-tree free / shut-off | SRE-off proto | max \|ΔP\| vs tree |
|---|---:|---:|---:|
| Stock v3 (`a12x25_reference.yaml`) | 60.4 CFM / 38.87 Pa | 60.4 CFM / 38.81 Pa | 0.0042 Pa |
| Stock v2 (planar = scout yaml) | 58.2 CFM / 38.87 Pa | 58.2 CFM / 38.80 Pa | 0.0050 Pa |
| Stock v1 | 61.9 CFM / 35.76 Pa | 61.9 CFM / 35.70 Pa | 0.0049 Pa |

Free delivery matches exactly. The ~0.005 Pa shut-off wiggle is from an independent element loop, not from a different polar. The **patch** keeps the uniform-Vx loop verbatim when `radial_eq=False`, so default `pq_curve` is bit-identical (confirmed by `test_radial_eq_off_matches_default`).

Scout claim "reproduces `pq_curve` exactly with SRE off": **supported for free delivery and for static rise to ~0.005 Pa**. Scout shut-off **39.5 → 42.4 Pa** is their 30-point low-flow linear intercept, not `_shut_off_pa` on the 22-point in-tree sweep. Recomputed on v2 with that intercept: **39.5 Pa off, 42.4 Pa on** — exact match to the scout's printed shut-off pair. Free **58.2 → 58.0 CFM** also matches.

Loaded-span ratios, SRE on, 2000 rpm. The scout printed `Vx/Vmean[::3]` mid-element (index 10 of 20), not a radius-interpolated mid-span. With that same indexing on v2:

| Flow | Scout claim (hub / mid-elem / tip) | Our v2 (same indexing) | Our v3 (same indexing) |
|---|---|---|---|
| 30 CFM | 0.33 / 1.06 / 1.32× | **0.33 / 1.06 / 1.32×** | 0.33 / 0.97 / 1.41× |
| 15 CFM | 0.21 / 0.94 / 1.55× | **0.21 / 0.94 / 1.55×** | 0.22 / 0.90 / 1.56× |

Radius-interpolated mid-span on v2 at 30 CFM is 1.02×, not 1.06× — same picture, different station definition. Hub ratio 0.33 is below the 0.4 screening threshold, so `hub_starved` fires at both 15 and 30 CFM on Stock v1/v2/v3. Threshold is a stated guess; calibrate later is fine.

SRE-on curve vs datasheet 22.9 Pa / 60.1 CFM (v2 intercept method): free 58.2→58.0 CFM, shut-off 39.5→42.4 Pa. On v3 with in-tree shut-off: free 60.4→60.0 CFM, shut-off 38.87→41.4 Pa. SRE moves shut-off **farther** from the 22.9 Pa datasheet. This is not a stall/shut-off fix (lead 8 territory). Friction still uses mean Vx, as in the uniform model.

### FAN-01 LDA (qualitative only)

FAN-01 is a **495 mm**, 9-blade, **1486 rpm**, design **1.4 m³/s**, hub diameter **248 mm** (hub/tip ≈ 0.50) short-duct fan — not a 120 mm Stock (hub/tip ≈ 0.39, 2000 rpm). Time-averaged LDA at the design point (`n1ug_1_4`, r/R_duct 0.532–0.984, starting just outside the hub at 0.496):

- Downstream (pressure side / TE): ux/mean inner–mid–outer **1.06 / 1.24 / 0.37**; tip is collapsed, near-hub is healthy.
- Upstream (suction side): **1.23 / 1.04 / 0.67**.

This does **not** confirm the Stock SRE "hub starved, tip loaded" profile. Different machine, different hub ratio, and a tip/casing deficit rather than a hub deficit. Useful as a caution, not as a calibration target.

### Audit #4 n=7 rank

The same constraint as lead 46: `catalog.db` is empty, and the five `opt_run1_t9000/9005/9006/9008/9012` designs have **no loadable geometry** in the tree. Only **stock_v1** and **stock_v2** (planar) can be re-run. Spearman / top-3 overlap on n=2 is not meaningful and was not computed as a pass/fail. On that pair, free-delivery **order does not flip**:

| Design | Historical Audit #4 BEM / CFD (lead 46) | Our SRE-off free | Our SRE-on free |
|---|---|---:|---:|
| stock_v1 | 61.9 / 77.4 CFM | 61.9 | 63.6 |
| stock_v2 | 58.0 / 56.5 CFM | 58.2 | 58.0 |

(The 58.0 vs 58.2 on historical v2 is the audit-era recipe vs current planar yaml / 22-point sweep; not re-litigated.)

Supplementary twist-tilt (±6° tip-vs-mid stagger, the scout's sensitivity check), ranking by free CFM:

- v2 and v3: order stays −6 < −3 < 0 < +3 < +6 with SRE on or off.
- **v1: order changes.** Flat peaks at 0° (61.9 CFM) and falls at +6° (61.2). SRE rises with positive tilt to **64.6 CFM at +6°**. SRE is not rank-neutral on every nearby design, even if we could not re-score the missing five audit designs.

### Patch

`docs/qa/patches/sre-radial-eq.patch` — opt-in `radial_eq=False` on `operating_point` / `pq_curve`. Default uniform-Vx loop is unchanged (early dispatch to `_operating_point_sre` only when True). `FanPoint.vx_hub_ratio` / `hub_starved`; threshold `HUB_STARVE_RATIO = 0.4`. Tests: `tests/test_fan_bem_sre.py`.

**Gain vs effort:** S–M. Cheap diagnostic for hub unloading and a warning flag; will not fix shut-off over-prediction; ranking effect on the missing catalog designs remains unknown.

## #56 Background-noise validity for phone dB(A) — worth-it/proposed

**Status:** worth-it/proposed.

Helper `validation/background_noise.py` (no new dependencies) restates the usual rule in our own words (ISO 3744 cited only):

- ΔL = L_on − L_off < 6 dB → `upper_bound_only` (no corrected level).
- 6 ≤ ΔL ≤ 15 dB → `corrected`, K1 = −10 log10(1 − 10^(−ΔL/10)) (positive dB, subtracted from L_on). ΔL = 10 dB → K1 ≈ **0.458 dB**.
- ΔL > 15 dB → `valid_uncorrected`, K1 = 0.

### Mic distance for a ~22.6 dB(A) fan

Assumptions (written down, not measured):

- 22.6 dB(A) is the published Noctua NF-A12x25 figure, treated as a **1 m sound-pressure rating**, not a phone-at-1 m truth.
- Quiet-room A-weighted levels 25 / 30 / 35 dB(A) as a typical indoor range.
- Phone noise floor 30 or 35 dB(A) as a **guess**. The NIOSH brochure we opened does not report a floor, and we did not retrieve the 2014 test band from an open full-text page.
- Combined background is the energetic sum. Spreading is spherical (20 dB per decade from 1 m). A reverberant room falls more slowly, so the distances are an **optimistic** (farthest) estimate. Closer than about one fan diameter (~0.12 m) is starting to enter the near field and is not a 1 m rating.

| Room dB(A) | Phone floor dB(A) | L_bg | ΔL at 1 m | Validity at 1 m | r for 6 dB | r for 15 dB |
|---:|---:|---:|---:|---|---:|---:|
| 30 | 30 | 33.0 | 0.38 | upper bound only | **0.151 m** | 0.054 m |
| 30 | 35 | 36.2 | 0.19 | upper bound only | 0.105 m | 0.037 m |
| 25 | 30 | 31.2 | 0.56 | upper bound only | 0.186 m | 0.066 m |
| 35 | 35 | 38.0 | 0.12 | upper bound only | 0.085 m | 0.030 m |
| 30 (room only) | — | 30.0 | 0.73 | upper bound only | 0.214 m | 0.076 m |

Headline: at the documented **1.0 m** first-print pose, a 22.6 dB(A) fan in a typical quiet room plus a plausible phone floor is an **upper bound only**. A mid-case 6 dB clearance is about **15 cm**. Prefer A/B at a **fixed logged** closer distance; do not silently change the documented 1 m default pose.

### Patch

`docs/qa/patches/phone-background-noise.patch`:

- `first_print_measure_plan.md` and `validation/rig.md`: background procedure, validity rule, leads 21 and 44, default pose stays 1.0 m.
- `scripts/rig_logger.py` + `validation/ingest.py` / `store.py`: optional fields `background_dba`, `mic_distance_m`, `noise_correction_db`, `noise_validity`. Old CSVs still load. Logger fills K1 + validity when both levels are present.
- Cockpit Record panel: optional Background dB(A) and Mic distance m (`fan_tab_ui.py`, `fan_core.py`, `fan_trials.py`); validity is shown in the save message. Empty fields keep older sessions working.

**Links:** lead 21 (ECMA-74 sound power) and lead 44 (auralization) should consume only `corrected` or `valid_uncorrected` rows as absolute levels; A/B at a logged distance remains valid even when the flag is `upper_bound_only`.

**Gain vs effort:** S. Cheap, defaults unchanged, and it stops a 1 m phone reading of a quiet fan being treated as a 22.6 dB(A) fact.
