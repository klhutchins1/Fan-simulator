# Pre-registration: lead 84 tip-stall flag (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 22 (research lead #84).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/22
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in warning that a steady CFD point already shows tip-clearance backflow. Off unless `FANSIM_TIP_STALL=1` or the caller passes metrics in. It must not change CFM, efficiency, pass/fail, or any optimizer score. The default score caption stays the same when the label is absent.

## Pass / fail (committed before the edit)

The checks in `tests/test_tip_stall.py` from the issue patch, including:

1. **Synthetic fields.** Reversed-flow share maps to clear / watch / near-stall as the patch tests state. A missing blade extent does not invent a stall. FAIL otherwise.
2. **Default off.** `tip_stall_enabled()` is false when the environment variable is unset, and true only for 1 / true / yes / on. FAIL if a default run turns the check on.
3. **Caption.** `score_caption` without `tip_stall_label` is unchanged. With the label, the caption includes the warning. `stamp_score_extra` copies `tip_stall_label` and does not invent one. FAIL if the default caption changes.
4. **Sanity note.** An unconverged point with an applying tip-stall result uses the tip-stall note. A default sanity run does not require the flag. FAIL if converged status or CFM is rewritten.

INCONCLUSIVE is not a pass. No CFD. The thresholds are uncalibrated starting values, not a published stall limit.
