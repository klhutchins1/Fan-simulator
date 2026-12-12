# Pre-registration: lead 90 conformal sigma check (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 28 (research lead #90).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/28
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in leave-one-out check of the surrogate's sigma before a prescreen skip. Default kappa stays 1. The check runs only when `surrogate_conformal=True` / `conformal=True` or `FANSIM_SURROGATE_CONFORMAL` is set. If n is too small or sigma is degenerate, it falls back to k = 1 and warns. It does not change a default `would_skip` decision.

## Pass / fail (committed before the edit)

The checks in `tests/test_conformal_sigma.py` from the issue patch:

1. **Quantile.** For alpha 0.10, the finite-k minimum n is 9, and the position is ceil((n+1)·0.9). FAIL otherwise.
2. **Default off.** `conformal_enabled()` is false unless the environment variable is truthy. `would_skip` with the default kappa matches the old one-sided rule `mu + sigma < floor`. FAIL if an unset variable changes a skip.
3. **Fallback.** Too few rows, or a degenerate sigma, returns k = 1 with a warning. FAIL if those cases invent a large k or raise out of the helper.
4. **Usable calibration.** On a synthetic set large enough for a finite quantile, k is the conformal quantile and the readout names it. FAIL if the fallback path is taken on that set.

INCONCLUSIVE is not a pass. No CFD. The cockpit readout is info-only.
