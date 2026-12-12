# Pre-registration: lead 94 NSGA-II seeds (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 32 (research lead #94).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/32
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in seeds for the NSGA-II first generation. A default study with no `--seed-from` and no `seed_designs` is unchanged. Seeds are skipped when the study already has trials. Out-of-range seeds are rejected unless the caller asks to clip. At most four seeds are enqueued. `--seed-from` is not wired into `--surrogate-guided`.

## Pass / fail (committed before the edit)

The checks in `tests/test_seed_designs.py` from the issue patch:

1. **Default.** Preparing no seeds enqueues nothing. A study created without `seed_designs` has no generation-0 tagged trials before optimize. FAIL if a default run enqueues a seed.
2. **Generation tag.** An enqueued seed is a WAITING trial with `NSGAIISampler:generation` = 0, so the installed Optuna NSGA-II can breed from it. FAIL if the tag is missing.
3. **Bounds.** A seed outside the open-space bounds is rejected by default and is not enqueued. Clip mode changes the value and records the clip. FAIL if reject mode silently clips.
4. **Resume.** Seeds are not enqueued when the study already has trials. FAIL otherwise.
5. **Cap.** More than four sources keep only the first four. FAIL if a fifth is enqueued.
6. **CLI.** `--seed-from` together with `--surrogate-guided` exits 2. FAIL if that combination starts a study.

INCONCLUSIVE is not a pass. No CFD. The BEM hypervolume table in the issue is not a pass gate for this landing.
