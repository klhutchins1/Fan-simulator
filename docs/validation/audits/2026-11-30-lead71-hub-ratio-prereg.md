# Pre-registration: lead 71 free-vortex hub-to-tip warning (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 9 (research lead #71).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/9
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Warning-only hub-to-tip check from the restated Wang & Kruyt 2022 Eq. 17 (free vortex). The paper is CC BY-NC-ND: the equation is restated in code, the PDF is not vendored. The check is off by default. `centre_hub_htr` defaults off, so the Optuna hub window does not move.

## Pass / fail (committed before the edit)

1. **Three duties.** Denver density 0.943, 2000 rpm, tip 54.5 mm: 50 CFM / 15 Pa gives κ_opt 0.342 ± 0.005; 35 CFM / 22 Pa gives 0.513 ± 0.005; 60 CFM / 5 Pa returns None. FAIL otherwise.
2. **Risk flag.** Stock κ = 21.5/54.5 is in range and not a risk at 50/15, is a risk with a warning at 35/22, and is out of range with no warning at 60/5. The out-of-range line says "out of range". FAIL otherwise.
3. **Centred window.** An optimum of 0.342 on a 54.5 mm tip, 8 mm wide, clamped to 17–28 mm, starts at 17.0 and ends at opt+4 mm ± 0.05. A mid-band 0.41 optimum is an 8 mm window centred on 0.41×54.5. `None` returns (17.0, 28.0). FAIL otherwise.
4. **Default search.** `centre_hub_htr` defaults to false. FAIL the task if the default hub bounds change.

INCONCLUSIVE is not a pass. No CFD. No PDF added to the tree.
