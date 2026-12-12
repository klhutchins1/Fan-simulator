# Pre-registration: lead 82 sleeve straightener (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 20 (research lead #82).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/20
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master. `scripts/export_finalists.py` is not in this tree.

## Change under test

Opt-in plain fixed square grid in a constant-diameter sleeve. It is not a funnel and not the Testo arrangement. Default BEM curve, required measurement fields, and the default print kit do not change. A read-only exit-swirl angle may be reported on the operating point.

## Pass / fail (committed before the edit)

The checks in `tests/test_straightener.py` from the issue patch:

1. **Shape.** The mesh is a constant outside diameter of the requested length. FAIL if the ends differ by more than the patch tolerance (that would be a funnel).
2. **Drop.** The insertion-loss formula matches the patch's frozen Pascal value at 60 CFM. FAIL outside that tolerance.
3. **Swirl readout.** Stock free-air exit swirl is reported and the default CFM and static pressure stay inside their existing bands. FAIL if adding the readout moves CFM or pressure.
4. **Off by default.** The Stock print export does not write a straightener STL unless asked. FAIL if the default kit gains the part.

INCONCLUSIVE is not a pass. No CFD. Patents EP2618116B1 and US9453746B2 stay out of the generator.
