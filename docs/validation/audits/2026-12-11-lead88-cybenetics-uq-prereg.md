# Pre-registration: lead 88 Cybenetics U(Q) helper (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 26 (research lead #88).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/26
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master, which already has lead 67's cite-only note.

## Change under test

An opt-in helper for the Cybenetics Section G airflow formula and an inside-the-band check. The 8-point table stays out of the tree. Default Noctua ±10 % / ±5 Pa gates and optimizer scores stay as they are.

## Pass / fail (committed before the edit)

The checks in `tests/test_cybenetics_uncertainty.py` from the issue patch:

1. **Formula.** U(Q) is about ±3.69 / 4.29 / 7.15 CFM at 25 / 92 / 250, and about ±3.89 CFM at 56.11. The header "1.23176 % of reading" at 25 CFM is about 0.31 CFM, not the formula. FAIL otherwise.
2. **Propagated band.** 56.11 CFM at 2132 rpm scaled to 2000 rpm is about 52.64 CFM with U about ±3.65 CFM. The rounded band is 49.0–56.3 CFM. The formula evaluated at 52.64 is wider, about ±3.86 CFM (48.77–56.50). FAIL if the propagated bar uses U(52.64) instead of U(56.11) scaled by 2000/2132.
3. **Inside / outside, lab only.** 50.8 and 51.0 are inside both bars. 48.0, 48.4 and 59.8 are outside both. FAIL if a default gate moves because of this check.
4. **No table.** The helper does not embed the 8-point Cybenetics table. FAIL if a CSV or PDF of that table is added.

INCONCLUSIVE is not a pass. No CFD. Lead 67's docs stay; this lead only sharpens the bar and the licence sentence.
