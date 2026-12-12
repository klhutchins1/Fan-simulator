# Pre-registration: lead 87 G2 stretch reference (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 25. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/25

## Change under test

Info-only stretch reference from Noctua's published G2 spec, fan-law scaled from
1800 rpm to 2000 rpm: 70.17 CFM and 38.02 Pa, beside the in-tree gen-1 bar
60.1 CFM and 22.9 Pa. Default off. Scores and Assess do not change. No Cybenetics
table or PDF is stored.

## Pass / fail (committed before the edit)

1. **Spec.** The 2000 rpm figures are 70.17 CFM and 38.02 Pa. Scaling them back
   to 1800 rpm and forward again returns the same pair. FAIL otherwise.
2. **Gen-1.** The comparison bar is 60.1 CFM and 22.9 Pa. FAIL if a different
   published pair is used.
3. **Off.** The default flag is off and `evaluate_candidate` does not read the
   stretch module. FAIL if a score path imports it.
4. **Cite only.** The tree has no Cybenetics 8-point table and no PDF. A source
   note may link the reports. FAIL if a table or PDF is added.

INCONCLUSIVE is not a pass. No CFD.
