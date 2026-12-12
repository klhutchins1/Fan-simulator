# Pre-registration: lead 92 BPM displacement-thickness input (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 30 (research lead #92).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/30
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in trailing-edge displacement thickness for a future BPM hiss term. The default source stays the BPM NACA 0012 curve fits. NeuralFoil is used only when the caller or `FANSIM_BPM_DELTA_STAR=neuralfoil` asks for it. `fansim/acoustics/proxies.py` and `fansim/fan_bem.py` stay untouched, so current noise and BEM scores do not change.

## Pass / fail (committed before the edit)

The checks in `tests/test_bpm_bl.py` from the issue patch:

1. **Default source.** With no switch, the source is the BPM fit and a NeuralFoil call is not made. FAIL if the default path calls NeuralFoil.
2. **Switch.** The environment switch accepts the documented values and rejects a bad one. FAIL if an unset variable selects NeuralFoil.
3. **Fallback.** Missing NeuralFoil, low confidence, or a solver failure returns the BPM fit. FAIL if those cases raise or invent a thickness.
4. **BPM fits.** Zero-alpha hand values match the patch, the branches are continuous, and a negative angle swaps suction and pressure. FAIL otherwise.
5. **Shift.** The dB shift is ten-log of the thickness ratio. FAIL otherwise.
6. **NeuralFoil path.** When NeuralFoil is installed, the opt-in path matches the scout row and uses the station thickness, not the 12 % BEM default. Those tests may skip when NeuralFoil is absent. FAIL if they run and disagree, or if the default relative level stops matching the BPM-only value.

INCONCLUSIVE is not a pass. No CFD. This is an input stage only, not a noise objective.
