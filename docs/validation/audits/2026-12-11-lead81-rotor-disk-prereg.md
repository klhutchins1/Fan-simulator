# Pre-registration: lead 81 rotorDisk text writer (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 19. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/19

## Change under test

An opt-in text writer for an OpenFOAM v2406 `rotorDisk` fvOption. Nothing imports it.
It does not run CFD and it does not replace the MRF `topoSetDict`.

## Pass / fail (committed before the edit)

1. **Dictionary.** `trimModel` is `fixedTrim` with `fixedTrimCoeffs` (`theta0`, `theta1c`, `theta1s`) and `flapCoeffs`. `tipEffect` is not 1.0. `rhoInf` is absent. `axis` is minus the flow axis and rpm stays positive. FAIL otherwise.
2. **Files.** The writer writes `system/fvOptions` and `system/topoSetDict.rotorDisk`. It refuses to write a file named `topoSetDict`. FAIL if the MRF dict path is the destination.
3. **Rotation.** `Cl_slot = Cl cos φ − Cd sin φ` and `Cd_slot = Cl sin φ + Cd cos φ`. FAIL if a unit check of that identity is wrong.
4. **Scale.** `DEFAULT_FORCE_SCALE` is 0.71 and the module text calls it a stand-in, not a lift scale. FAIL if it is used as a calibrated factor.
5. **Header.** Every generated file says the thrust sign, the `eqn -= force` sign, and the scale are UNVERIFIED. FAIL if that label is missing.
6. **Isolation.** No other module under `fansim/` imports `rotor_disk`. FAIL if one does.

The eeb0e2d force table (35.6 / 26.5 Pa and the 0.1075 N tangential force) is not a gate. Those numbers were computed on an older BEM. No OpenFOAM parse is required. INCONCLUSIVE is not a pass.
