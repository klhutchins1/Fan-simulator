# Pre-registration: lead 80 blade-angle check card (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 18 (research lead #80).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/18
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master. `scripts/export_finalists.py` is not in this tree; the card is written from the print sheet and the Stock print-ready export instead.

## Change under test

Opt-in print check card: caliper LE–TE height at three radii and, if those heights are filled in, re-predict CFM at the as-printed angle. Empty fields leave the design prediction alone. Default BEM and the print STL do not change.

## Pass / fail (committed before the edit)

The checks in `tests/test_angle_check.py` from the issue patch:

1. **Geometry.** Height step is chord × sin(blade angle), and the inverse recovers the angle. FAIL otherwise.
2. **Empty.** No height readings leaves the blade and the prediction unchanged. FAIL if an empty form re-predicts.
3. **One degree.** A uniform +1° change on Stock moves free-air CFM by about 1.4 CFM, within the patch's tolerance. FAIL if the sign is wrong or the shift is outside that tolerance.
4. **Card.** The markdown card names the method and the rounded-edge caveat, and the print sheet gains that section without changing the blade geometry. FAIL otherwise.
5. **Plan.** The first-print plan mentions the check card. FAIL if that sentence is missing.

INCONCLUSIVE is not a pass. No CFD. The card is recipe-based; it does not slice an STL.
