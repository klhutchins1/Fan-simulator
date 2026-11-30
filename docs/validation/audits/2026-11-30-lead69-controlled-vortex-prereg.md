# Pre-registration: lead 69 controlled-vortex meanline (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 7 (research lead #69).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/7
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in controlled-vortex seed (`vortex="controlled"`, power-law n). The default call stays free vortex. The in-tree free-vortex exponent is the code's n=0, which this seed must match.

## Pass / fail (committed before the edit)

1. **n=0 matches free.** On the Stock annulus seed, controlled n=0 matches free-vortex Cu, stagger (0.05°), and de Haller (1e-3). Hub Cz ratio is 1 within 1e-3 and the hub is not starved. FAIL otherwise.
2. **n=0.8 gates.** Root de Haller is 0.725 ± 0.01, root-minus-tip stagger is 14.2° ± 0.3, hub Cz ratio is 0.49 ± 0.02, hub is not starved, the text says "stall earlier", and the tip-camber warning does not fire. A patent number appears only next to "not legal advice". FAIL otherwise.
3. **n=1 starves.** Hub Cz ratio is below 0.4 and `hub_starved` is true. FAIL otherwise.
4. **Forced.** Axial Cz stays uniform and the text says "uniform axial Cz". FAIL otherwise.
5. **Guard.** The tip-camber guard trips only when camber rises and stagger rises together, and the warning says "not legal advice". FAIL if either condition alone trips it.
6. **Default unchanged.** A `seed_from_duty` call that omits vortex stays `vortex=="free"`, `vortex_n is None`, and `u*cu2` matches specific work within 1e-5 on the legacy 18.5/55 mm, 7-blade fixture. FAIL otherwise.

INCONCLUSIVE is not a pass. No CFD.
