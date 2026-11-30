# Pre-registration: lead 77 opt-in Gurney flap (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 15 (research lead #77).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/15
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in Gurney flap, default off. It must not change default Euler BEM numbers and must not claim an efficiency gain. A serration conflict is a hard printability fail.

## Pass / fail (committed before the edit)

The checks in `tests/test_gurney_flap.py` from the issue patch, including:

1. **Default off.** A default design keeps the feature off.
2. **Identity.** A wrapped polar with the flap off is the unflapped polar.
3. **No efficiency claim.** The BEM efficiency gate never reports a gain from the flap, and the default Euler curve with the flap off matches the unflapped curve.
4. **Print.** Printability is checked at both 0.4 mm and 0.6 mm nozzles. Serrations plus a flap are a hard fail. The check passes when the flap is off.
5. **Search.** The flap is gated to the high-static search, not turned on for every design.

FAIL if any of those assertions fail, or if a default `pq_curve` call changes because the flap defaulted on.

INCONCLUSIVE is not a pass. No CFD.
