## Research leads #39–41 (2026-11-13) — Fan Sim QA

Prereg `456ba6c` on `prereg/research-leads39-41` (09:38 MST, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement.

| Lead | Status | Note |
|---|---|---|
| #39 Altitude + humidity air density | worth-it/proposed | Formulas vendored (fluids 1.3.1 MIT USSA 1976 P(z); psychrolib 2.5.0 MIT ASHRAE moist density; re-checked). 1985 m, 20 °C, 30% RH: ρ=0.943407 kg/m³ (scout 0.943), ratio 0.78617. Audit test passes (no new RHO/NU literals). Stock default unchanged 60.4 CFM / 38.87 Pa. Altitude ρ+ν: 60.5 / 31.27 (ρ-only shut 30.56; Re +0.71 Pa). Home 30.6 Pa → 38.92 std. Radiator: 33.47 CFM @ 15.68 Pa → unscaled 30.03 / scaled 33.30. Patch: altitude-air-density.patch. |
| #40 Euler + Wiesner meanline prescreen | not-worth-it | TurboFlow MIT, formulas only (no CoolProp/pandas/pydantic). Default mixed-flow meanline 132.9 CFM free vs in-tree v5 CFD 67.0 (ratio 1.98, lower bound); case hose 111.1 CFM @ 39.5 Pa vs 44.3 @ 7.0 (ratio 2.51). Hopeless rpm/tip rejected; 3 vs 9 blades barely ranks. Existing axial adapter (54.4 CFM) is closer. No patch. |
| #41 Push-pull / side-by-side combined curves | worth-it/proposed | Real Stock polyline (not the scout 2-point line). Case 50.45 → series 54.68 (+8.4%) / parallel 69.50 (+37.8%). Heatsink 41.07 → 48.49 (+18.1%) / 46.40 (+13.0%). Radiator 33.47 → 42.66 (+27.5%) / 36.05 (+7.7%). Vs scout radiator 34.5 / 41.6 / 42.4: real mid-curve is softer, so series helps more and parallel less. 8/20/35 unchanged. Swirl caveat documented. Patch: multi-fan-curves.patch. |

Zip: `research_leads39-41_out.zip` (placement needs Kimball approval; not requested here). Does not modify the #23–29, #30, #31–33, #34–36, or #37–38 zips.
