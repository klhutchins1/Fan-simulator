# Pre-registration: lead 64 objective-conflict report (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 2 (research lead #64).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/2
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in, off-by-default goal-conflict sentence (Spearman plus Brockhoff–Zitzler δ-error, numpy only) and an opt-in caveated BEM shut-off objective. Default Optimize argv does not gain `--goal-report` or `shutoff_pa`.

## Pass / fail (committed before the edit)

1. **Spearman.** Identical series correlate at +1 and a reversed series at −1. FAIL otherwise.
2. **δ-error and front.** On the three-row maximize example in `tests/test_objective_conflict.py`, the front is all three rows, hiding efficiency costs 11, the sentence starts with "Goal conflict:" and says not to drop a goal, and the shut-off caveat names BEM shut-off. FAIL if the front, the δ-error, or those words differ.
3. **Dominated point.** A strictly worse second row is not on the front. FAIL if it is.
4. **Default argv.** A default `optimization_argv` contains neither `--goal-report` nor `shutoff_pa`. Each flag appears only when its switch is on. FAIL if the default argv changes.

INCONCLUSIVE is not a pass. No CFD. pymoo is out of scope.
