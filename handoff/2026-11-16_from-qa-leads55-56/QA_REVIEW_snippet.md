## Research leads #55–56 (2026-11-16) — Fan Sim QA

Prereg `e799383a28f84e6f99d21f6c56069387e52b2e8c` on `prereg/research-leads55-56` (9:41 AM MST / America/Denver, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement. `validation/rig.md` and `docs/validation/first_print_measure_plan.md` live under those paths on this checkout (not `src/validation/`).

| Lead | Status | Note |
|---|---|---|
| #55 Simple radial equilibrium + hub-starvation flag | worth-it/proposed | NASA SP-36 public use. SRE-off matches in-tree pq_curve free CFM (v2 58.2, v3 60.4, v1 61.9); max \|ΔP\| 0.005 Pa. Scout v2 numbers reproduced: 30 CFM hub/mid/tip **0.33/1.06/1.32×**, free **58.2→58.0 CFM**, shut-off intercept **39.5→42.4 Pa** (farther from 22.9 Pa datasheet). v3: 60.4→60.0 CFM, 38.87→41.4 Pa, hub 0.33×, `hub_starved` vs 0.4. FAN-01 LDA (CC BY 4.0, 495 mm) is tip-light, not a Stock hub-starvation confirmation. Audit #4 n=7: only v1+v2 loadable; order unchanged; Spearman not computed on n=2. v1 twist tilts *do* change rank under SRE. Patch: sre-radial-eq.patch (`radial_eq=False` default). |
| #56 Phone dB(A) background validity | worth-it/proposed | ISO 3744 cited only; under 6 dB = upper bound, 6–15 dB corrected (K1≈0.458 at ΔL=10), >15 dB fine. NIOSH SLM brochure opened: ±2 dB(A) (2014 apps) / ±1 dB(A) (2016 external mic). Mid-case room 30 + phone floor 30 → L_bg 33.0; 22.6 dB(A) fan at 1 m is ΔL≈0.38 dB (upper bound only); **r≈0.15 m** for 6 dB clearance (spherical, optimistic). Default 1 m pose stays documented. Fields: `background_dba`, `mic_distance_m`, `noise_correction_db`, `noise_validity`. Leads 21 and 44 noted. Patch: phone-background-noise.patch. |

Zip: `research_leads55-56_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
