# Pre-registration: lead 74 default nozzle 0.6 mm (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 12 (research lead #74).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/12
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

The default FDM nozzle moves from 0.4 mm to 0.6 mm. That is an intentional behaviour change: body walls of 1.0 / 0.9 / 0.8 mm that pass a 0.4 mm nozzle fail a 0.6 mm nozzle. Stock v3 must still pass. A caller can still ask for a 0.4 mm nozzle.

## Pass / fail (committed before the edit)

1. **Default settings.** `recommend_print_settings("PETG")` reports nozzle 0.6 mm, body wall 1.2 mm, tip wall 0.6 mm. Passing `nozzle_mm=0.4` still gives a body wall of 0.8 mm. FAIL otherwise.
2. **Thin wall.** `grade_printability` of the thin-body fixture at `nozzle_mm=0.4` is still resin class with difficulty above 55. FAIL if the 0.4 mm path no longer flags it.
3. **Stock.** The Stock v3 printability check in the patch's tests still passes at the new default. FAIL if Stock becomes unprintable.
4. **Explicit 0.4.** Existing checks that name a 0.4 mm nozzle keep that nozzle. FAIL if the patch removes the ability to score a 0.4 mm nozzle.

INCONCLUSIVE is not a pass. No CFD. The default change is the change under test.
