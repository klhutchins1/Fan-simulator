## Research leads #42–45 (2026-11-14) — Fan Sim QA

Prereg `4bb19c4` on `prereg/research-leads42-45` (09:40 MST, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement. #42 is a design-around check, not legal advice; family/continuations not checked.

| Lead | Status | Note |
|---|---|---|
| #42 US10648486B2 adjacency guard | worth-it/proposed | Claim 1 read from Google Patents (Active, expiry 2038-02-16). Spec defines “smallest/largest angle” as reference-axis neighbours (true of any circular impeller), so a gap guard may not address claim 1 as specified. Current designs often hit the *pitch* reading: the documented 7-blade 30–76° result has gaps 30.83° next to 77.38° (−4.72 dB); 84.5 % of n=7 `balanced_uneven_spacing` draws do too. Guard cost 0.74 dB (−4.72 → −3.98), unbalance still ~0. Patch: uneven-spacing-adjacency-guard.patch. |
| #43 Timed bag airflow (LBNL-51551) | worth-it/proposed | US DOE; V/t only. 147 L nominal → 190 L calibrated; 5.4–6.9 % RMS. 170–300 L bags: 6.0–10.5 s at 60.4 CFM free, 10.8–19.0 s on the radiator hose, inside 2–20 s. Pair with lead 27 rpm. Patch: bag-airflow-test.patch. |
| #44 Auralization | worth-it/proposed | NTRS 20160006430 Public Use Permitted; own numpy/scipy; NAF not vendored. Relative A/B only. Stock tones 300/600/900/1200 Hz; uneven 7-blade has 27 sidebands. Sample WAVs in proto/lead44/. Patch: auralize-listen.patch (Listen helper, button not wired). |
| #45 Strut shedding vs BPF | worth-it/proposed | TN 3169 + TN 3038 public use; rectangular St ≈ 0.2 (not cylinder-only). Existing Uz 2.475 m/s → 206 Hz vs BPF 300 Hz (no lock-in); swirl speed 4.02 m/s → 335 Hz (+11.5 %, just outside). Flag can trip nearby (e.g. 1800 rpm). Patch: strut-shedding-check.patch (opt-in). |

Zip: `research_leads42-45_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
