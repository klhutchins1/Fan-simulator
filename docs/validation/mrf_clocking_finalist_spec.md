# MRF clocking — finalist-only multi-position run spec (lead #68)

Specification only. No runs were made for this lead. Do not treat this file as results.

## Why

fansim's axial CFD is a frozen-rotor (MRF) solve. The four-bar exhaust frame sits
**0.5 mm** axially downstream of the MRF zone (`STRUT_AFTER_MRF_MM` in
`fansim/cfd/frame.py` and `fansim/cfd/stator.py`), with struts at 0/90/180/270°.
A single frozen snapshot can bias CFM and pressure when blades line up with those
struts. This is distinct from lead #60 (MRF *zone size*).

Bookkeeping (Tyler–Sofrin / lowest in-phase blade-wake harmonic), for `S = 4` struts:

- Repeat angle `P = 360 / lcm(B, S)` degrees: rotating the rotor by `P` repeats the
  rotor+strut picture, so positions only need to cover `[0, P)`.
- `m = S / gcd(B, S)`. `m = 1` means every strut sees the same blade phase (worst);
  `m = 4` means the four struts see four different phases (largely cancels).

In the optimizer's default OPEN / GUIDED range **5–11 blades**: 5, 7, 9 (Stock) and 11
are immune at the struts; **8 is worst** (`P = 45°`); **6 and 10 are between**.
GUIDED_LC is 7–11 and still includes 8 and 10. Uneven blade spacing (leads #4 / #42)
breaks the symmetry (`P = 360°`).

Literature (cite only; Franzke 2019 thesis © Randi Franzke, no CC grant found;
Gullberg & Löfdahl 2011 was not opened, cited via Franzke): on an 8-blade / 4-strut
fan, averaging rotor positions removes an artificial blade-wake imprint; 3 × 15° was
nearly as good as 9 × 5°.

## Protocol (finalists only)

For a design that has already passed a single-position Assess / grid check:

1. Leave the default `clock_deg = 0` score as position A (today's alignment).
2. Re-run the *same* mesh and hose at `clock_deg = P/3` and `2P/3`
   (`fansim.cfd.clocking.finalist_positions_deg`). Optional helper field:
   `BladeParams.clock_deg` (0 keeps today's geometry path bit-for-bit).
3. Report the **mean** free-air and load CFM, and the **spread** (max − min), next
   to the grid uncertainty of lead #63. Do not replace the single-position number
   silently.
4. Do not run this on the whole optimizer population. Stock (9 blades) is
   clocking-immune at the four struts; prioritize 6/8/10-blade finalists.

No CFD for this batch. Suggested later command shape:
`python -m fansim.optimize.assess ... --clock-deg 0,15,30` (not implemented here).
