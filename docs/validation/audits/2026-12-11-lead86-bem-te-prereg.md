# Pre-registration: lead 86 blunt trailing edge and section thickness (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 24 (research lead #86).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/24
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in as-printed trailing-edge thickness, and an opt-in pass of each station's real thickness into the fan BEM polar. Both default off. The thickness pass is not unconditional: at Re ≥ 40 000 the table path can switch family. Default `pq_curve` must stay on today's numbers.

Measured on current master before the edit, `pq_curve(BladeParams(), rpm=2000)` is 64.865 CFM free and 40.840 Pa shut-off, inside the patch's eeb0e2d band of 65.0 ± 0.15 CFM and 40.86 ± 0.2 Pa.

## Pass / fail (committed before the edit)

The checks in `tests/test_bem_te_thickness.py` from the issue patch, including:

1. **Default unchanged.** `pq_curve(BladeParams(), rpm=2000)` matches the same call with `section_thickness=False` and `te_thickness_mm=None`, and stays inside 65.0 ± 0.15 CFM and 40.86 ± 0.2 Pa. FAIL if the default curve moves.
2. **Flag off.** With the environment unset, Stock at 2000 rpm matches an explicit `section_thickness=False`. Turning the flag on does not move Stock on the table path (Re below 40 000). FAIL otherwise.
3. **High Re.** `_cl_cd` at 5°, camber 0.048, Re 80 000, thickness 0.12 vs 0.0985, moves Cl by more than 0.01 and Cd by more than 0.002. The Stock mid station's family is naca4412 at 12 % and e387 at its real thickness. FAIL otherwise.
4. **Nozzle.** `printed_te_mm()` equals the current default nozzle, and `printed_te_mm(0.6)` is 0.6. FAIL otherwise.
5. **NeuralFoil.** Tests that need NeuralFoil may skip when it is not installed. If they run, a blunt edge must not be applied unless asked, and the opt-in thickness pass must move Stock free delivery by more than 0.2 CFM on that backend. FAIL if they run and disagree.

INCONCLUSIVE is not a pass. No CFD. As-printed STL generation is not part of this lead.
