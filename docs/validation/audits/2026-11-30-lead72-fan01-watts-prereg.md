# Pre-registration: lead 72 FAN-01 shaft power is watts (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 10 (research lead #72).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/10
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Rename the in-tree FAN-01 column to `shaft_power_w` and say the values are watts. Numeric rows stay the v4 extract. Default Euler BEM is not changed. Two Stock shape checks are expected `xfail` (strict) until a low-flow power model exists.

## Pass / fail (committed before the edit)

1. **Units.** `load_characteristic` reads `shaft_power_w`. The 20 numeric rows are unchanged from the previous `shaft_power_w_or_as_named` column. FAIL if a measured value changes.
2. **Legacy header.** The loader still accepts `shaft_power_w_or_as_named`. FAIL if that header raises.
3. **Shape xfail.** `test_stock_shutoff_power_at_least_0_8_of_design` and `test_stock_peak_efficiency_flow_between_40_and_90_percent_of_free` are strict xfails on default Euler BEM at Stock 2000 rpm. FAIL the task if either unexpectedly passes (the model changed) or errors for a reason other than the assertion.
4. **No BEM edit.** This change does not modify `fansim/fan_bem.py`. FAIL the task if it does.

INCONCLUSIVE is not a pass. No CFD.
