# Pre-registration: lead 68 MRF clocking warning (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 6 (research lead #68).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/6
The issue's box-local prereg `3335e698` is not a commit in this repo. This file is the in-repo rule.
Patch base in the issue was `eeb0e2d`; this rule is for current master `93c3653`.

## Change under test

Opt-in bookkeeping and an Assess warning for frozen-rotor clocking against the four frame struts.
No CFD. Default single-position MRF scores stay as they are. `clock_deg` defaults to 0 and does not rotate blades.

## Pass / fail (committed before the edit)

1. **Bookkeeping.** With 4 struts, blade counts 5–11: 9 is immune (`m = 4`, repeat 10°); 8 is worst (`m = 1`, repeat 45°); 6 and 10 are between (`m = 2`, repeats 30° and 18°); 5, 7, and 11 are immune (`m = 4`). FAIL if any of those labels differ.
2. **Warning only for 6, 8, 10.** `clocking_warning` is None for 5, 7, 9, 11 and a non-empty "Clocking:" / "finalist" string for 6, 8, 10, with "worst" on 8. FAIL if an immune count warns or a warned count is silent.
3. **Finalist positions.** 8 blades → `[0, 15, 30]` degrees. 9 blades → `[0, 10/3, 20/3]`. FAIL if the three positions do not cover one repeat angle.
4. **Default geometry.** `clock_deg` absent or 0 does not add an angle offset in `build_impeller_parts`. FAIL if the default path rotates blades.

INCONCLUSIVE is not a pass. No CFD campaign is part of this gate.
