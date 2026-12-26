# Research leads #57–58 (2026-11-17) — Fan Sim QA

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Investigated against box master `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2` (`/workspace/fansim/repo-leads3941`). An `r111-hide-surrogate` checkout exists on the box; origin/master on the investigation clone is still `eeb0e2d`. Pre-registration was committed first, in `/workspace/fansim/qa/prereg_r6` on branch `prereg/research-leads57-58` from a separate worktree (`/workspace/fansim/qa/prereg_wt_leads57-58`), **before** any demo re-run, Gutin implementation, Zawodny readout, lip prototype, or licence-page numbers.

- Prereg commit: `965a96730036018015c61f061cb1ad44db89cd81` (2026-11-17 9:39 AM MST, America/Denver)
- No CFD, Docker, or OpenFOAM. No outside STLs.
- No clone commits. Source edits are proposals in patches; behaviour-changing paths default off.
- Patches apply on `eeb0e2d` alone and together (`git apply --check`). Throwaway apply + tests: **9 passed** (`test_gutin_tone`, `test_inlet_lip`, `test_prop_noise`). Clone restored to clean `eeb0e2d`.
- Not sent for placement. Earlier research zips were not modified.

## Licences

- **NACA TM 1195** (Gutin, 1948 translation), NTRS 20030068996: **Distribution Limits Public; Copyright Work of the US Gov. Public Use Permitted** (NTRS page opened 2026-11-17). Formula restated in our own words; the memorandum was not copied. The PDF download timed out this turn; the compact-source form was checked against the scout demo and the usual textbook restatement.
- **Zawodny, Boyd & Burley 2016**, NTRS 20160009054: **Public; Work of the US Gov. Public Use Permitted** (NTRS page opened). PDF downloaded for a numeric check; see #57.
- **Deming NACA TN 679**, NTRS 19930081438: **Public; Work of the US Gov. Public Use Permitted** (NTRS page opened 2026-11-17). Previously unchecked; now verified. Cited only — thickness-noise add-on not implemented in the patch.
- **Liu, Shiomi et al. 2014**, Int. J. Fluid Mach. Syst. 7(2):60, doi:10.5293/ijfms.2014.7.2.060. Free to read on J-STAGE (PDF opened). IJFMS author guidelines (ijfms.org/sub03.html, opened): authors transfer copyright to the supporting societies; the journal is all-rights-reserved, not CC BY. Findings restated in our own words; figures and long excerpts were not vendored.
- **Liu et al. 2012**, Int. J. Rotating Machinery 2012:463585, doi:10.1155/2012/463585. Hindawi/Wiley page and PDF fetches timed out or 403'd; a CC BY line was **not** confirmed on a page we opened. Cited only. That paper varies *how much of the tip is covered*, not lip radius, so it is not the geometry we prototyped.
- **Benedek, Vad & Lendvai 2021**, Applied Acoustics (Elsevier): cite only. The web-summary ~5–6 dB was **not verified** from a source we opened (no open full text or abstract with that figure this turn). **Do not claim 5–6 dB.**
- **US20100183437**: Google Patents page opened. Application granted as **US8360719B2** on 2013-01-29, assigned to Delta Electronics, Inc. Status listed as **Active**. 4th, 8th, and **12th-year** maintenance fees recorded (12th year paid 2024-07-29). Google Patents "adjusted expiration" **2030-10-20**. This is a status flag only, **not legal advice**, and not a freedom-to-operate opinion. The claims include a housing with a smooth curved inlet *and* other features (side holes, blade shape). A plain circular-arc inlet is decades-old practice; we still flag this granted patent as in force.

## `src/.venv` / lockfile (lead 57)

`/workspace/fansim/src` is **not** a git repository, so there is no git dirty state there. `pyproject.toml` already listed `scipy>=1.11`, and `uv.lock` already locked SciPy. Both files' mtimes are **2026-11-15 10:47 AM MST** — they were **not** modified by the scout's `uv run`. What *was* left changed is the local `/workspace/fansim/src/.venv`, recreated/synced at **2026-11-17 9:36 AM MST** (America/Denver); that venv now has SciPy 1.18.1. We did not run `uv` again and did not delete or "fix" the venv. (`src/exports` has an 8:19 AM MST mtime today, before the venv sync; not attributed to this scout run.)

## #57 Gutin rotor-tone formula — worth-it/proposed

**Status:** worth-it/proposed (opt-in). Gain vs effort: **S**.

Independent implementation of the compact-source form (effective radius 0.8 R, RMS factor 2√2 in the denominator, Bessel J_{mB}) matches the scout demo **exactly** when re-run:

| Case | BPF | SPL at 1 m, 60° / 90° / 120° |
|---|---:|---|
| 9×6 in, 2-blade, 6000 rpm, T=5 N, Q=0.09 N·m | **200 Hz** | **57.2 / 64.5 / 65.1 dB** |
| same, 3 blades | 300 Hz | **45.0 / 53.5 / 52.9 dB** |
| 120 mm fan, 9-blade, 2000 rpm, example T=0.03 N, Q=0.004 N·m | 300 Hz | −182.0 / **−170.7** / −181.9 dB |
| same fan, 7 blades | 233 Hz | −124.6 / **−115.8** / −124.5 dB |

That confirms the scout's ~57–65 dB, ~45–54 dB, ≈ −171 dB, and ≈ −116 dB figures (the 120° 2-blade point is 65.1 dB, just above a rounded "65").

In-tree Stock v3 BEM (`a12x25_reference.yaml`, tip 54.5 mm, 2000 rpm), using T = ΔP × annulus area and Q = shaft power / ω:

- At 30 CFM: T = 0.129 N, Q = 0.00234 N·m → 9-blade 90° **−181.2 dB** (7-blade −124.6 dB).
- Near free delivery (60.4 CFM): T ≈ 0, Q = 0.00306 N·m → 9-blade 90° **−178.9 dB**.

The ~−170 dB rotor-alone fan tone is **confirmed**; with in-tree T, Q, and tip radius it is around **−180 dB** at 1 m — still inaudible. Fan tones remain a strut-wake / inflow problem (leads 1, 30, 34, 47), not a Gutin rotor-alone tone. A one-line note is in `fansim/propeller/gutin.py` (`FAN_ROTOR_ALONE_NOTE`).

**Zawodny 2016:** the public PDF was downloaded, but the text layer is figure-heavy and did not yield a clean tabulated BPF SPL, mic distance, and thrust/RPM set we could compare without reading a plot by eye. The NTRS abstract we opened already says motor noise matters and OASPL can differ by up to 8 dB at nearly the same thrust. Gutin is a loading-tone-only far-field model, so it should not be expected to match OASPL. The numeric one-case check is **honestly skipped**.

**Does Gutin change prop rankings vs `propeller/noise.py`?** Yes, on a 3×3 grid of the in-tree `fpv_5inch` recipe (2/3/4 blades × 12k/20k/30k rpm):

- The hand-tuned `rel_dba` is almost entirely tip-speed (rpm) ordered; within one rpm, more blades are only slightly quieter (and at 12k rpm the 2-blade is *quietest* on `rel_dba` because it makes less thrust).
- Gutin at the same rpm can rank a 3-blade *louder* than a 2-blade at 30k (97.8 vs 96.5 dB at 90°) because thrust is higher and the Bessel argument is no longer tiny.
- Rank lists are **not identical**.
- At **matched thrust** (~5.74 N): 2-blade @ 20k, 3-blade @ 17k, 4-blade @ 15k. Both metrics say more blades are quieter, but Gutin's spread is much larger (**81.5 → 72.7 → 60.8 dB** vs `rel_dba` **69.6 → 66.3 → 63.7**).

So Gutin is a better-grounded *tone* ranking and can reorder designs; it still ignores broadband and motor noise. Keep the hand-tuned score as the default axis; add Gutin opt-in.

**Patch:** `docs/qa/patches/gutin-rotor-tone.patch` — new `fansim/propeller/gutin.py`; `estimate_prop_noise(..., include_gutin=False)` adds `gutin_spl_db` only when requested and does not change `rel_dba`. SciPy is already a project dependency (`scipy>=1.11`). Tests: `tests/test_gutin_tone.py`.

## #58 Inlet bellmouth lip — worth-it/proposed

**Status:** worth-it/proposed (opt-in geometry). Gain vs effort: **S–M** (geometry + Fit/FDM notes; no CFD performance claim).

Liu 2014 (PDF opened; findings only, ARR): 5-blade rotor, tip diameter ≈ **180 mm**, 3000 rpm, rear half of the tip covered (1 mm gap), front half open. Six circular-arc bellmouths: R = **25, 20, 15, 10, 5, and 0 mm** (about **0.14 D** down to none). Shaft power barely changed; pressure rise near best efficiency, and therefore peak efficiency, dropped as the lip shrank. Maximum efficiency was about **42%** at φ = 0.265 for R25. A 0.05–0.10 D starting range (6–12 mm on a 120 mm fan) sits inside that tested set (R10–R20 on the 180 mm rotor).

Benedek ~5–6 dB: **not claimed**.

**Fit budget (25 mm a12x25 frame, Stock hub 16.5 mm):** leftover is about **8.5 mm** if impeller depth is the 16.5 mm hub. A **0.05 D (6 mm)** proud lip would still fit with ~2.5 mm to spare on that assumption; a **0.10 D (12 mm)** lip would overshoot by ~3.5 mm and fail Fit unless intake overbuild is on, or the lip lives on the *frame* face rather than the impeller. Recommendation: put a 0.05–0.10 D lip on the printed/CFD **frame inlet**, not on the impeller shroud, for the 25 mm class. The patch still allows a shroud-ring lip and adds it to `shroud_axial_range` so Fit sees the extra depth.

**FDM:** a quarter-circle printed inlet-up starts as a horizontal overhang and typically needs support. Printing **inlet-down** (lip on the bed) is the clean orientation. A 45° chamfer is more FDM-friendly than a quarter-circle; not implemented in this patch, only documented.

**Patch:** `docs/qa/patches/inlet-bellmouth-lip.patch`

- `BladeParams.inlet_lip_radius_mm = 0` (default off). `_shroud_solid` fuses a circular-arc flare only when > 0; `_extend_span_for_inlet_lip` feeds Fit.
- `build_casing_solid(..., inlet_lip_mm=0)`: default path unchanged; lip > 0 adds a bellmouth at the CFD casing inlet (−Z).
- `inlet_lip_fdm_note()` advisory (not a printability gate).
- Tests: `tests/test_inlet_lip.py`.

Patent flag as above; not legal advice.

## Suggested cockpit follow-up (not in the patches)

A one-line use of `FAN_ROTOR_ALONE_NOTE` on the fan noise panel would make the −180 dB result visible. Left as a follow-up so this batch stays out of a large UI diff.
