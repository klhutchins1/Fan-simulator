# Research leads #39–41 (2026-11-13 scout batch)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

**Master:** `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2` (clone `/workspace/fansim/repo-leads3941`; bundle `handoff_in/master_eeb0e2d.bundle`).
**Prereg:** `456ba6cbb675e9f42a5b82bf02f7eb35c8e1cad4` on `prereg/research-leads39-41`, written 2026-11-13 09:38:55 America/Denver in the separate worktree `/workspace/fansim/qa/prereg_wt_leads39-41`, before any prototype or density evaluation. The leftover prereg copy `qa_research_leads39_41/PREREG_LEADS39_41.md` was removed on 2026-12-25.
**Rules:** no commits in investigation clones; no fansim source edits except as patches; no CFD / Docker / OpenFOAM; CPU-light; licence re-check (reject NC, ND, GPL/LGPL). Prior research zips were not modified. Patches were not applied to master and were not sent for placement.

`git apply --check` on `eeb0e2d`: `altitude-air-density.patch` alone OK; `multi-fan-curves.patch` alone OK; both together OK.

---

## #39 Altitude + humidity air density

**Verdict: worth-it/proposed** (effort S).

**Licence (L0).** Formulas vendored; no new required dependency. Re-checked 2026-11-13:

- [psychrolib](https://github.com/psychrometrics/psychrolib) 2.5.0 — GitHub API `license.key=mit` (MIT). ASHRAE Handbook — Fundamentals (2017) ch. 1 eqns for liquid-water saturation pressure, humidity ratio, and moist density. Maths only; no handbook figures copied.
- [fluids](https://github.com/CalebBell/fluids) 1.3.1 — GitHub API `license.key=mit` (already used as a reference in lead #38; still not a required dep on master). U.S. Standard Atmosphere 1976 troposphere constants and \(P(z)\) (geopotential height \(H = r_0 Z / (r_0 + Z)\)). We use fluids only for the *pressure* at elevation. `ATMOSPHERE_1976.rho` is the ISA-lapse density (about 1.008 kg/m³ at 1,985 m / 275 K) and is the *wrong* number for indoor air; the indoor dry-bulb and RH are applied after \(P(z)\).

Criterion (a) **PASS**. Prefer-vendor gate **PASS**.

**Density vs the scout (criterion b).** Vendored `air_density` matches psychrolib exactly at every check case. 1,985 m, 20 °C, 30 % RH: \(P = 79\,649.5\) Pa (79.65 kPa), \(\rho = 0.943407\) kg/m³ (scout 0.943; abs err 0.00041, well inside 0.010 / 1 %). Ratio vs `RHO_AMCA` (1.2): **0.78617** (scout 0.786). Other cases also pass: sea-level 20 °C 30 % RH \(\rho = 1.201000\); 2,103 m 20 °C 0.929635; 1,985 m 25 °C 0.926485; 2,103 m 25 °C 0.912944.

**Stock BEM (criteria d, e).** Default `rho=RHO_AMCA` path is unchanged: **60.4 CFM free / 38.87 Pa shut-off**, and a repeat after the altitude run still returns those numbers (`stock_std_repeat_unchanged`).

| Condition | Free CFM | Shut-off Pa |
|---|---:|---:|
| Standard AMCA air (default) | 60.4 | 38.87 |
| 1,985 m, ρ only (ν held at `NU_AIR`) | 60.4 | 30.56 (= 38.87 × 0.78617) |
| 1,985 m, ρ + ν (`ν = NU_AIR · RHO_AMCA / ρ` = 1.908×10⁻⁵ m²/s) | 60.5 | 31.27 |

The Re effect is real but small: +0.71 Pa shut-off, +0.1 CFM free versus pure density scaling. Fan-law conversion of a 30.6 Pa home shut-off reading: \(P_\mathrm{std} = 38.92\) Pa (factor 1.272).

**Scaled vs unscaled preset hose** (turbulent \(k\) scales with \(\rho/\rho_\mathrm{std}\) when the load is a density-scaled system curve). The 8/20/35 Pa preset *numbers* are unchanged; these are intersections of the Stock polyline with \(k Q^2\), using the real mid-curve (softer than a 2-point free/shut line — same observation as lead #38).

| Load | Std air | Altitude, unscaled \(k\) | Altitude, density-scaled \(k\) |
|---|---|---|---|
| Case (8 Pa @ 50 CFM) | 50.46 CFM @ 8.15 Pa | 48.29 @ 7.46 | 50.46 @ 6.41 |
| Heatsink (20 Pa @ 50 CFM) | 41.08 @ 13.50 | 37.73 @ 11.39 | 40.95 @ 10.55 |
| Radiator (35 Pa @ 50 CFM) | 33.47 @ 15.68 | 30.03 @ 12.62 | 33.30 @ 12.21 |

Scaled \(k\) keeps volume flow nearly constant (case stays 50.46; radiator 33.47 → 33.30). Unscaled \(k\) drops CFM (radiator → 30.03). Direction agrees with the scout's 2-point sketch (radiator 34.5 → 32.0 unscaled / stays when scaled); the absolute mid-curve CFM is lower on the real BEM than on a straight 60.4–38.87 line.

**Audit (criterion c).** `tests/audit/test_air_properties.py` (including `test_no_new_local_copies`) plus new `tests/test_air_density.py` and the extended `tests/test_rig_logger.py` all pass on the patched tree (33 tests in the air / rig / system-curve set). New density is a *function* in `fansim/physics/air.py`; no new module-level `RHO`/`NU`/`MU` literals were added in `fansim/` or `scripts/`. Existing `RHO_AMCA=1.2`, `RHO_ISA=1.225`, `MU_AIR`, `NU_AIR` stay the defaults. `kinematic_viscosity(RHO_AMCA)` returns `NU_AIR` exactly (uses the published rounded `NU_AIR`, not `MU_AIR/RHO_AMCA` to the last digit).

**Plumbing.** `fan_bem.operating_point` / `pq_curve` gain an optional `nu=`. Omitted, `ν = NU_AIR * RHO_AMCA / rho`, so the default `rho` path keeps `NU_AIR` bit-identically. `rig_logger` accepts `elevation` / `barometer` aliases and, when ambient + elevation (or barometer) + a measured Pa are present, fills `static_pressure_std_pa`. `CSV_COLUMNS`, `MeasuredPoint`, and `load_measurements` gained those optional columns (old CSVs still load). `calibrate_from_store.py` gains opt-in `--to-standard-air` with `--elevation-m` / `--pressure-pa` / ambient fallbacks; default CLI behaviour is unchanged.

**Effort.** 0.53 s for the Stock + density prototype; tests are a couple of seconds. Criterion (f) **PASS**.

**Patch:** `docs/qa/patches/altitude-air-density.patch`. Off by default.

---

## #40 Euler head + Wiesner slip meanline prescreen

**Verdict: not-worth-it** (S prototype of an M idea). No patch.

**Licence (L0).** [TurboFlow](https://github.com/turbo-sim/turboflow) — GitHub API `license.key=mit`; `LICENSE.md` Copyright 2024 Lasse Borg Anderson, Roberto Agromayor, Fredrik Haglind, Lars Nord. Default branch `main` (last push 2026-11-05). Formulas only, from `turboflow/turbo_components/performance_models/loss_model/slip_model.py` (Wiesner 1967): \(v_s = U_2 \sqrt{\cos\beta_2} / Z^{0.7}\), with \(\beta_2\) the trailing-edge angle from the radial (0 = radial blades). Euler \(\Delta P_0 = \rho U_2 C_{\theta 2}\), \(C_{\theta 2} = \max(0, U_2 - C_{m2}\tan\beta_2 - v_s)\), zero inlet swirl. Wiesner 1967 text only; no figures copied. CoolProp, pandas and pydantic were **not** added. Criterion (a) **PASS**.

**In-tree CFD and geometry (no new CFD).** `docs/validation/mixed_vs_axial_v5.md` already records mixed-flow v5 CFD: **67.0 CFM free / 44.3 CFM at the case hose (7.0 Pa)**; axial Stock 54.4 / 44.3 (they tie at the case hose). Mixed-flow defaults (`MixedFlowParams`): 9 blades, \(r_\mathrm{eye}=16\), \(r_\mathrm{back}=28\), \(r_\mathrm{tip}=54.5\) mm, 2,000 rpm. The 35° stagger is a meridional tilt, not Wiesner \(\beta_2\); the default recipe has no explicit backsweep (\(\beta_2 = 0\)). Volute defaults: 7 radial flat blades, \(r_\mathrm{tip}=50\) mm, 3,000 rpm. `fansim.centrifugal.bem` is an axial stand-in (free 54.4 CFM / 39.09 Pa shut-off) and is **not** a calibrated mixed-flow CFM.

**Meanline vs v5 CFD (criterion c — fail for quantitative use).**

| Design | Meanline free CFM | Shut-off Pa | Case-hose op | Notes |
|---|---:|---:|---|---|
| Mixed default (9 blades, 2,000 rpm, \(\beta_2=0\)) | 132.9 (lower bound; `beyond_sweep`) | 74.57 | 111.1 CFM @ 39.5 Pa | vs CFD 67.0 free (ratio **1.98**) and 44.3 @ 7.0 (CFM ratio **2.51**, Pa ~5×) |
| Mixed, 3 blades | 132.9 (same lower bound) | 61.38 | 100.8 @ 32.5 | Barely ranks vs 9 blades |
| Mixed, 15 blades | 132.9 | 76.41 | 112.5 @ 40.5 | Same problem |
| Mixed, 200 rpm | 13.3 | 0.75 | 11.1 @ 0.40 | Hopeless — rejected |
| Mixed, tiny tip | 3.9 | 10.04 | no intersection | Hopeless — rejected |
| Mixed, 40° backsweep | 110.5 | 75.41 | 88.1 @ 24.8 | Still ~2× the CFD free |
| Volute default | 167.3 | 179.3 | 165.0 @ 87.1 | No in-tree CFD to compare |
| Volute, 200 rpm | 11.2 | 0.80 | 11.0 @ 0.39 | Hopeless — rejected |

Simple ranking-only losses (through-flow swirl KE dumped + exit dynamic; volute swirl-recovery default 0.5) are not enough to bring the static curve down to the CFD point. Free delivery is a *lower bound* (the 0.8 \(U_2\) sweep never crossed zero), so the true model free-flow is even more optimistic than 132.9 CFM. Criterion (c) allowed “within a factor of ~2 **or** consistently rejects hopeless designs.” The factor-of-two gate already fails at the case hose (2.51), and the free-delivery 1.98 is only a lower bound. Hopeless reject works for absurd rpm / tip radius, but among *plausible* designs (3 vs 9 vs 15 blades, modest backsweep) the model does not usefully rank or cut off. The existing axial adapter (54.4 CFM free) is closer to the mixed CFD free (ratio 0.81) than Euler+Wiesner.

**Default axial BEM path unchanged.** 0.47 s. No patch — not worth wiring a prescreen that is a factor of two (or more) high.

---

## #41 Push-pull (series) and side-by-side (parallel) combined curves

**Verdict: worth-it/proposed** (effort S).

**Licence (L0).** Arithmetic only (series adds pressure at each flow; parallel adds flow at each pressure). Noctua / AMCA public explainers were used as conceptual references; maths only, no figures copied. No new dependency. Criterion (a) **PASS**.

**Real Stock polyline, not the scout's 2-point line.** Stock BEM: 60.4 CFM free / 38.87 Pa shut-off. Ideal combined ends: series free 60.43 CFM / shut 77.74 Pa; parallel free 120.86 CFM / shut 38.87 Pa. Intersections with the 8/20/35 Pa @ 50 CFM hoses:

| Load | Single | Series (push-pull, n=2) | Parallel (side-by-side, n=2) |
|---|---|---|---|
| Case | 50.45 CFM @ 8.15 Pa | 54.68 @ 9.57 (**+8.4 %**) | 69.50 @ 15.46 (**+37.8 %**) |
| Heatsink | 41.07 @ 13.50 | 48.49 @ 18.81 (**+18.1 %**) | 46.40 @ 17.22 (**+13.0 %**) |
| Radiator | 33.47 @ 15.68 | 42.66 @ 25.48 (**+27.5 %**) | 36.05 @ 18.20 (**+7.7 %**) |

Scout 2-point line (free 60.4 / shut 38.87): case 48.6 / 53.3 / 70.9; heatsink 40.3 / 46.8 / 52.4; radiator 34.5 / 41.6 / 42.4. On the real mid-curve (softer than that straight line, same as lead #38 — the 35 Pa hose actually meets at 15.7 Pa, not 35), **push-pull helps more and parallel helps less** on the steep radiator hose than the 2-point sketch claimed (series +27.5 % vs +21 %; parallel +7.7 % vs +23 %). Parallel Q is the *total* through the pair; per-fan flow is Q/2.

Finite case and radiator operating points: criterion (b) **PASS**. Default single-fan 8/20/35 Pa `PRESETS` and `resolve_load` / Assess picker are unchanged: criterion (c) **PASS**.

**Swirl-loss caveat (criterion d).** Ideal series addition is optimistic when the downstream fan sees residual swirl or the pair is tightly spaced. Documented as `SERIES_SWIRL_CAVEAT` on the helper. **PASS**.

**Effort.** 0.46 s. Criterion (e) **PASS**.

**Patch:** `docs/qa/patches/multi-fan-curves.patch`. Adds `combine_pq_points`, `intersect_pq_points`, `arrangement_operating_point` in `system_curve.py` and `arrangement_load_point` in `presets.py`. Opt-in; default `arrangement="single"`. Tests in `tests/test_multi_fan_curves.py`.

---

## Packaging

- Patches: `altitude-air-density.patch`, `multi-fan-curves.patch` (none for #40).
- Tracker rows for #39–41 updated in `research/LEADS_TRACKER.md` (no rows deleted).
- This notes file, prereg commit + text, proto runners + `out.json`, and a QA_REVIEW snippet live in `research_leads39-41_out.zip`.
- Not sent for placement.
