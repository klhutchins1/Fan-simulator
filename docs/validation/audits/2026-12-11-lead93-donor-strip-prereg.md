# Pre-registration: lead 93 donor strip is one-way (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 31. The patch was not posted.
Nothing is purchased.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/31

## Change under test

Docs and an optional recorder field. Measure genuine A before the impeller
comes off. A second NF-A12x25 is a written recommendation, not an order.
`fan_unit` blank leaves old records unchanged.

## Pass / fail (committed before the edit)

1. **Order.** The first-print plan, `north-star-staged.md` and `rig.md` say
   to measure the genuine impeller before stripping, and that it does not go
   back on. FAIL if the only instruction is still "strip, then measure".
2. **Field.** `MeasuredPoint.fan_unit` defaults to `""`. An old CSV without
   the column still loads and the field is blank. FAIL if a blank value
   changes CFM.
3. **Header.** Appending to an existing CSV keeps that file's header. A value
   for a column the old header lacks is dropped with a warning, not shifted
   into another column. FAIL if an old header grows or a value moves.
4. **BOM.** `hardware_bom.csv` has a row `3b` whose notes say it is a
   recommendation to buy later, not a checkout. FAIL if the row is marked owned.

INCONCLUSIVE is not a pass. No purchase and no CFD.
