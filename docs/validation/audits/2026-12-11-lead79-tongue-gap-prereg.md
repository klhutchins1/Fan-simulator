# Pre-registration: lead 79 volute tongue-gap badge (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 17 (research lead #79).
The issue's patch was not posted. This rule uses the numbers written in the issue.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/17

## Change under test

Always-on geometry badge for the tongue gap as a fraction of impeller diameter.
Optional Optimize floor t/D2 ≥ 0.03, default off. `noise_swl` stays the infeasible placeholder.
Wide gaps are flagged and not rejected. Search bounds stay as they are.

## Pass / fail (committed before the edit)

1. **Default.** Clearance 3 mm + tongue tip 1 mm on a 100 mm impeller (tip radius 50 mm) is t/D2 = 0.040, badge `green`. FAIL otherwise.
2. **Corners.** With the current search bounds (clearance 1–8 mm, tongue 0.5–4 mm, tip radius 35–60 mm) the closed-form corners are 0.0125 and 0.1714. FAIL if those corners move.
3. **Bands.** red below 0.02, amber from 0.02 up to 0.035, green from 0.035 through 0.10, wide above 0.10. FAIL if a band edge is wrong.
4. **Floor off.** `min_t_over_d2` defaults to None. A wide gap (above 0.10) is not rejected. A tight gap is rejected only when the floor is set. FAIL if the default study drops a trial for tongue gap.
5. **Noise.** `evaluate_volute` still sets `noise_swl` to the infeasible placeholder. FAIL if this lead writes a dB score.

INCONCLUSIVE is not a pass. No CFD. The 4.1 % / 16.5 % sample shares in the issue are not a gate (they depend on a sampler that was not posted).
