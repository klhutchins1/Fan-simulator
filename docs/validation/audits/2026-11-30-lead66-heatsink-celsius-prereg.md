# Pre-registration: lead 66 heatsink temperature report (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 4 (research lead #66).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/4
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in fin-stack °C-over-intake sentence. Watts of 0 means no report. The sentence is fin-side, not a CPU temperature. It uses the lead #59 fin-stack load, not the 20 Pa hose preset.

## Pass / fail (committed before the edit)

1. **Unused form.** `stack_from_fields(0, 0, 0, 0, 0)` and a one-fin stack are None. FAIL if either builds a stack.
2. **2000 rpm scout.** Open / typical / dense at 50.5 / 45.5 / 35.3 CFM and 150 W are 9.1 / 7.4 / 7.9 °C within 0.15, all in range, eta in [0.93, 0.99], and typical < dense < open. FAIL otherwise.
3. **1000 rpm flip.** Open / typical / dense at 23.07 / 18.85 / 11.61 CFM are 14.2 / 14.7 / 22.5 °C within 0.20, and dense is more than 5 °C worse than typical. FAIL otherwise.
4. **Sensitivity.** A 10 % flow cut raises typical by 0.4–0.9 °C and dense by 2.0–3.0 °C. FAIL outside those bands.
5. **Sentence.** It starts with "≈", names "150 W" and "fin-side", and the caveat says it is not a CPU temperature. FAIL otherwise.

INCONCLUSIVE is not a pass. No CFD. Default Assess with watts at 0 does not print the sentence.
