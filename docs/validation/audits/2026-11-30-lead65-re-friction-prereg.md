# Pre-registration: lead 65 Reynolds friction correction (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 3 (research lead #65).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/3
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in `re_friction` on the BEM friction bucket. Default is off. Stock at 2000 rpm with the switch on must match the switch off. Default BEM calls stay bit-identical.

## Pass / fail (committed before the edit)

1. **Datasheet ratios.** `noctua_lna_fan_law_ratios()` is 0.97364 on flow and 0.97596 on pressure, absolute tolerance 5e-5. FAIL otherwise.
2. **Default off.** `pq_curve(stock, 1700)` equals `pq_curve(stock, 1700, re_friction=False)`. FAIL if they differ.
3. **Pin at 2000 rpm.** With `re_friction=True`, Stock free delivery and shut-off match the default curve within 1e-9. FAIL otherwise.
4. **L.N.A. sign.** At 1700/2000 the default flow ratio is 1.001 ± 0.002. The opt-in ratio is in [0.985, 0.995] and closer to the Noctua flow ratio than the default is. FAIL otherwise.
5. **Shut-off not repaired.** At the 25% PWM rpm the opt-in shut-off ratio versus fan-law rpm² is 1.065 ± 0.02. FAIL otherwise.

INCONCLUSIVE is not a pass. No CFD. Default Euler numbers must not move.
