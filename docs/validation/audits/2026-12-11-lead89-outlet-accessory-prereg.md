# Pre-registration: lead 89 outlet-accessory estimate (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 27. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/27

## Change under test

Opt-in estimate of an abrupt round flare, 110 mm bore to 120/10, 130/20 or
140/30 mm, using the Rennels 20–60° loss (beta ≥ 0.5). Default off. Assess,
`evaluate_candidate`, and the CFD hose are not changed. No ring STL and no hub tube.

## Pass / fail (committed before the edit)

1. **Angle.** Each canned flare has an included angle of 53.1° within 0.1°.
   FAIL if one is in the 0–20° attached branch.
2. **Recovery.** At AMCA density 1.2 kg/m³ and 50 CFM the three recoveries are
   within 0.03 Pa of 0.97, 1.44 and 1.64 Pa. At Denver density 0.943 they are
   within 0.03 Pa of 0.76, 1.13 and 1.28 Pa. FAIL outside that.
3. **Gross.** The reported recovery does not subtract hub mixing. Hub mixing at
   50 CFM is its own positive number near 0.12 Pa (within 0.04). FAIL if the
   recovery line is net of that loss.
4. **Off.** The default call returns no credit. Radiator and heatsink get a
   yardstick sentence, not a Pa credit. FAIL if `evaluate_candidate` imports
   the module.

INCONCLUSIVE is not a pass. No CFD. Martin's thermal percentages are not stored.
