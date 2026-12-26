# Research leads #46–48 (2026-11-15)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Fan Sim QA. Pre-registered on `prereg/research-leads46-48` at `a114efd927996b5668f967bfd760f4ab2b27a756` (written 2026-11-15 09:40:41 -0700 / 11:40:41 AM EST, America/New_York) in a separate worktree of `/workspace/fansim/qa/prereg_r6`, before any prototype. Investigation clone: master `eeb0e2d`. No commits on the clone. No fansim source edits outside the patches. No CFD, Docker, or OpenFOAM. No outside STLs. CPU-light (co-kriging proto 0.018 s). Patches were `git apply --check`'d alone and together, then the clone was restored. Not sent for placement.

On this checkout `validation/rig.md` and `validation/hardware_bom.csv` live under `validation/`, not `src/validation/`.

---

## #46 Two-level co-kriging surrogate

**Verdict: blocked pending rank test** (effort S–M). The math works on the in-house GP, licences are fine, and a small in-tree BEM–CFD set is encouraging but too fragile to flip the default. An opt-in patch sketch is packaged; the official rank test still has to be run on a machine with CFD-scored designs.

**Licence (L0).** EmuKit: GitHub API `license.key=apache-2.0` on 2026-11-15 (LICENSE Apache 2.0; NOTICE Copyright 2020–2024 The Emukit Authors / 2018–2020 Amazon). GPy: GitHub API `bsd-3-clause` on 2026-11-15. Both were reference only — not imported, not added as dependencies. Kennedy & O'Hagan (2000), Forrester, Sóbester & Keane (2007) and Le Gratiet & Garnier (2014) are journal sources; the recursive form is restated in our own words with no figures or verbatim text. Criterion (a) **PASS**.

**Math (our own words).** The expensive (CFD) response is ρ times the cheap (BEM) response plus a discrepancy. Fit GP_c on many BEM points; at the CFD locations take residual r = y_CFD − ρ μ_c(x); fit GP_δ on those residuals; predict ρ μ_c(x) + μ_δ(x). ρ is a scalar from least squares of μ_c(x_CFD) onto y_CFD (no intercept). Variances add as ρ² σ_c² + σ_δ², treating the two GPs as independent. Implemented on `fansim.surrogate.gp.GaussianProcess` (existing RBF / Cholesky).

**Synthetic prototype** (`research/proto/lead46/cokriging_proto.py`, 0.018 s, no EmuKit/GPy):

| Demo | cheap / expensive / test | ρ̂ | RMSE two-level | RMSE expensive-only | Reduction |
|---|---|---:|---:|---:|---:|
| Forrester 2007 1-D toy | 11 / 4 / 81 | 0.533 | 3.934 | 4.438 | **11.4 %** |
| 2-D quadratic | 24 / 6 / 80 | 1.148 | 0.0170 | 0.2244 | **92.4 %** |

The 1-D Forrester function is a hard test with only four expensive points, so the gain is modest. The 2-D case, where the cheap function is a scaled-and-shifted copy of the expensive one (the situation we hope BEM vs CFD is in), shows the two-level model clearly beating an expensive-only GP. Criterion (b) **PASS**.

**BEM vs CFD rank, in-tree only.** Every `catalog.db` on this box is empty (`designs` count 0, 12,288 bytes), including `/workspace/fansim/src/catalog/catalog.db`. The eeb0e2d clone has no catalog. So `eval_rank_vs_cfd.py` cannot be run here. The committed Audit #4 file `docs/validation/audits/bem_vs_cfd_audit4.json` already stores seven paired free-air CFM values (historical BEM vs CFD). Recomputed here:

| id | BEM CFM | CFD CFM | mesh |
|---|---:|---:|---|
| stock_v2 | 58.0 | 56.5 | complete setup |
| stock_v1 | 61.9 | 77.4 | complete setup |
| opt_run1_t9000 | 57.6 | 51.72 | optimizer default mesh |
| opt_run1_t9005 | 58.4 | 67.201 | optimizer default mesh |
| opt_run1_t9006 | 60.7 | 52.483 | optimizer default mesh |
| opt_run1_t9008 | 61.1 | 55.11 | optimizer default mesh |
| opt_run1_t9012 | 42.6 | 27.42 | optimizer default mesh |

Spearman **ρ = 0.714** (n = 7, p = 0.071). Top-3 overlap is only **1** (CFD: stock_v1, stock_v2, t9005; BEM: stock_v1, t9008, t9006). Dropping the large-error outlier t9012 drops ρ to **0.543** (n = 6, p = 0.27). Informal reading of the pre-registered eval_rank rule on these numbers would "pass" on ρ ≥ 0.6, but the mesh mix, the p-value, the top-3 miss, and the leave-one-out drop make the correlation **ambiguous**. Criterion (c) recorded; not a clean pass.

**Patch sketch.** `docs/qa/patches/co-kriging-surrogate.patch` adds `fansim/surrogate/cokriging.py` (`TwoLevelGP`, same `predict` shape as the in-house GP), exports it, hooks `fit_two_level` in `surrogate_search.py`, and adds `--surrogate-cokriging` (off by default) on `scripts/run_optimization.py`. If the flag is set, `study.py` prints that the rank test is still pending and **keeps the existing CFD-only prescreen**. No new dependencies. Default CFD path unchanged. Criterion (d) **PASS** as a sketch.

**Command for Kimball** (criterion e). On a checkout that already has `axial-force-pressure.diff` applied (the script exits if `fan_bem` has no `axial_force` mode), build a `designs.csv` with header

```
design_id,cfd_free_cfm,geometry
```

(`geometry` is a `.yaml` / `.flat.json` path, the word `stock`, or use `flat` / flat-param columns instead; optional `rpm`, `tip_gap_mm`). From the checkout root:

```bash
uv run python handoff/2026-10-09_from-qa/eval_rank_vs_cfd.py designs.csv --out runs/eval_rank_vs_cfd.json
```

The script's docstring still mentions the box path `/workspace/fansim/research/proto/eval_rank_vs_cfd.py`; the in-tree copy above is the same program on eeb0e2d. Pre-registered PASS: n ≥ 5 AND ρ_new ≥ 0.6 AND ρ_new ≥ ρ_base − 0.10; alternative PASS if 0.5 ≤ ρ_new < 0.6 and top-3 overlap ≥ 2 (and the ρ_base condition); n < 5 → INCONCLUSIVE. After a real PASS, the `--surrogate-cokriging` reserved hook can be wired to actually fit `TwoLevelGP`.

---

## #47 Washburn & Lauchle 0.3-fan-radius inlet rule

**Verdict: worth-it/proposed** (effort S).

**Licence (L0).** DTIC ADA160579 abstract (Washburn & Lauchle, 1985) is a public US DoD citation abstract. `apps.dtic.mil` was under maintenance on 2026-11-15; the abstract text, including the recommendation of a minimum axial distance of 0.3 fan radii for inlet obstructions, was taken from that public citation/OAI abstract and is restated here in our own words. The 1988 *Noise Control Engineering Journal* and *J. Acoust. Soc. Am.* versions are paywalled — cited, not copied. Purdue Herrick Paper 107, Shin, Bolton & Mongeau (2009), https://docs.lib.purdue.edu/herrick/107/: Purdue e-Pubs marks the slides "made available"; there is no clear Creative Commons licence on the record, and general e-Pubs policies are not a third-party reuse licence, so we cite and do not copy figures or long verbatim passages. Criterion (a) **PASS**.

**What we verified.** 0.3 × fan radius for a 120 mm-class fan (radius 60 mm) is **18.0 mm**. Using the in-tree Stock tip radius **54.5 mm**, 0.3 R is **16.35 mm**. The abstract also recommends aerodynamic shaping of obstructions that cannot be moved, and avoiding lateral-inflow blockage. Purdue 2009 (year verified from the record): a 3-D-printed 120 mm fan at about 2250 rpm, with a 120 × 120 mm plate at **15 / 20 / 25 / 30 mm** in front of the inlet — those distances bracket 18 mm. A foam inlet treatment suppressed stall / instability noise but introduced high-frequency tones and cost about **25 %** of free-air flow. Criterion (b) **PASS**.

**Patch.** `docs/qa/patches/inlet-clearance-warning.patch` adds `fansim/optimize/inlet_clearance.py` (`min_inlet_clearance_mm`, `inlet_obstruction_warning`, plus `grille_inlet_warning` for lead 38 and `pull_radiator_warning` for lead 41) and `preset_inlet_warnings(...)` on `presets.py`. **PRESETS load values are unchanged. Warnings are advisory and do not change predicted CFM or dB.** Notes in `validation/rig.md` (the existing ≥1-diameter free-air clearance is kept; 0.3 R is the *minimum* when a grille, pull-mode radiator, probe or fixture must sit in front of the inlet) and in `docs/validation/first_print_measure_plan.md` (probe / fixture distance). Lead 38 and lead 41 patches are not on eeb0e2d; the helpers are ready for those features when they land. Criterion (c) **PASS**.

---

## #48 Noctua tach / PWM from the donor motor

**Verdict: worth-it/proposed** (effort S).

**Licence / facts (L0).** Noctua PWM specifications white paper, fetched 2026-11-15 from https://noctua.at/pub/media/wysiwyg/Noctua_PWM_specifications_white_paper.pdf, and the microcontroller FAQ at https://www.noctua.at/en/support/faqs/microcontroller-guide-pwm-setup-and-rpm-monitoring. Vendor documentation; we use interface facts only and copy no figures. The sketch is MIT. Patents were not checked (industry-standard 4-wire fan interface). Criterion (a) **PASS**.

**Verified numbers.** 2 pulses per revolution; rpm = frequency[Hz] × 60 ÷ 2 (FAQ example: 80 Hz → 2400 rpm). PWM target **25 kHz**, acceptable **21–28 kHz**. Duty below 20 % is undefined (most fans still run; some stay at minimum speed at 0 %). No PWM signal → full speed. Tach is open-collector. Logic high 3.3 V or 5 V; VIL = 0.8 V; PWM pin Imax = 5 mA, VMax = 5.25 V. Do not put 12 V or 24 V on the PWM or tach pin. FAQ: optional ~1 kΩ pull-up on the RPM wire and a 1 µF non-polarised capacitor to ground. Typical colours: black GND, yellow power, green tach, blue PWM (chromax is not colour-coded). Share grounds; yellow goes to the 12 V supply, not the ESP32.

**Patch.** `docs/qa/patches/noctua-tach-pwm-esp32.patch` adds MIT `scripts/esp32_noctua_tach_pwm.ino` (tach interrupt counting, 25 kHz LEDC PWM, Arduino-ESP32 2.x and 3.x, prints `tach=…` which `scripts/rig_logger.py --serial` already maps to `tach_rpm`, accepts `duty=0..100`). Updates `validation/rig.md`, `validation/hardware_bom.csv` (laser tach demoted to optional, row not deleted; ESP32 notes updated) and `docs/validation/first_print_measure_plan.md`. Default logger behaviour is unchanged. One-time cross-check against lead 27's phone-mic rpm (`docs/qa/notes/lead-27-bpf_rpm_sketch.py` on this checkout). Criteria (b)–(c) **PASS**.

---

## Patches and tests

| Patch | Lead | `git apply --check` |
|---|---|---|
| `co-kriging-surrogate.patch` | #46 | alone and together: ok |
| `inlet-clearance-warning.patch` | #47 | alone and together: ok |
| `noctua-tach-pwm-esp32.patch` | #48 | alone and together: ok |

After applying all three on a throwaway tree: `tests/test_cokriging.py` and `tests/test_inlet_clearance.py` — 6 passed in 0.51 s (cadquery stub on `PYTHONPATH` only because `surrogate_search` imports geometry). Clone restored to clean `eeb0e2d`.
