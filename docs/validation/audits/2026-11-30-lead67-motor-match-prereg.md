# Pre-registration: lead 67 NF-A12x25 rpm band and motor match (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 5 (research lead #67).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/5
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Document a derived Cybenetics end-point band (citation only, no PDF, no point table). Add an opt-in `motor_match` path that may run above rated rpm. Default `motor_operating_rpm` stays clamped at rated. Default BEM and default Assess stay at the fan model's rpm.

## Pass / fail (committed before the edit)

1. **Default clamp.** `motor_operating_rpm(0.5 * t_avail, spec)` equals `spec.rpm`. FAIL if the default unclamped path is taken.
2. **Unclamped intersect.** With `clamp_at_rated=False` and half the available torque, rpm is above rated and the motor line matches the fan torque line within 1e-6 relative. FAIL otherwise.
3. **No-load.** `motor_operating_rpm(0, spec, clamp_at_rated=False, nl_over_rated=1.40)` equals `spec.rpm * 1.40`. FAIL otherwise.
4. **Existing motor tests.** The tests already in `tests/test_motor_curve.py` still pass. FAIL if default clamp behaviour moves.
5. **No vendored table.** The patch must not add the Cybenetics PDF or its point table. FAIL the task if it does.

INCONCLUSIVE is not a pass. No CFD.
