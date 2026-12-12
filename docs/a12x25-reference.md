# NF-A12x25 Reference Data (validation ground truth)

Published manufacturer specs for the **Noctua NF-A12x25 PWM** — the target our CFD must
eventually reproduce (within a stated tolerance) before any absolute-performance claim.
Sources: [Noctua specs](https://noctua.at/en/nf-a12x25-pwm/specification),
[PCPartPicker](https://pcpartpicker.com/product/zxx2FT/noctua-nf-a12x25-pwm-601-cfm-120mm-fan-nf-a12x25-pwm).

| Quantity | Published value | SI |
|---|---|---|
| Max rotational speed | 2000 RPM | 209.4 rad/s |
| Speed range (PWM) | 450–2000 RPM | — |
| **Max airflow** (free delivery) | **60.1 CFM** | 102.1 m³/h = 0.02836 m³/s |
| **Max static pressure** (shut-off) | **2.34 mmH₂O** | **22.9 Pa** |
| **Max acoustic noise** | **22.6 dB(A)** | (18.8 dB(A) min) |
| Input power (max) | ~1.68 W | — |
| Tip clearance | **0.5 mm** | Sterrox LCP + MIM hub |
| Blade count | 9 | — |

## Acceptance budgets (geometry vs CFD)

Two **separate** gates apply before absolute-performance claims; they must not be merged into one pass/fail:

1. **Geometry fidelity** — blade count, tip/hub radii, axial depth, LE sickle character, and **0.5 mm** tip clearance vs the **110 mm** frame ID (vs trusted STL when available, else the parametric envelope).
2. **CFD fidelity** — vs this table at 2000 RPM: interim **±10%** on free-air (**60.1 CFM**) and **±5 Pa** on shut-off (**22.9 Pa**), until further validation on more fans tightens them (the CFD v5 setup — sealed ring + four-bar frame + prism layers — is validated on a close-reference STL of the A12x25: 59.8 vs 60.1 CFM; `docs/validation/a12x25_pq_report.md`).

## A second free-air / shut-off band (Cybenetics, derived, one lab)

Noctua's 60.1 CFM / 22.9 Pa figures are "at 2000 rpm max" but the test rpm at each point is not
published. An independent PHI report for one NF-A12x25 unit (Cybenetics 25FN4A, issued 2023-04-27;
[original report](https://www.cybenetics.com/evaluations/fans/4/); test results provided by
Cybenetics) logged rpm at every point on a Long Win LW-9266 chamber (ISO 5801 / AMCA 210). At
100 % PWM the fan ran at **2132 rpm in free air** (56.11 CFM, 1.32 W) and **1978 rpm at shut-off**
(2.26 mmAq, 1.50 W) — a 7.8 % swing (max/min − 1). Fan-law rescaling of those two end points to
2000 rpm (Q ∝ n, P ∝ n²; 1 mmAq = 9.80665 Pa) gives about **52.6 CFM** free-air and **22.7 Pa**
shut-off.

That is a **range from one unit in one lab**, not a replacement datasheet. The report's own
expanded airflow uncertainty is U(Q) = 2·√[(1.8200)² + (0.0123176·Q)²] CFM (k=2), about **±3.9 CFM**
at 52.6 CFM, plus ±0.67 Pa static (0–20 mmAq only). The header "±1.23176 % of reading" contradicts
that formula (1.23 % of 25 CFM is 0.31, not the worked example ±3.69); use the formula. Propagating
U(56.11) with rpm treated as exact gives **±3.65 CFM** and a rounded band **49.0–56.3 CFM**.
Evaluating the formula at 52.64 itself is slightly wider (**±3.86 CFM**, 48.77–56.50). Helper:
`validation.cybenetics_uncertainty` (opt-in; default Noctua ±10 % / ±5 Pa gates unchanged).
Lab-only, 50.8 and 51.0 CFM are inside either bar; 48.0, 48.4 and the close-ref 59.8 are outside.
Do not combine this with lead 63's ±1.13 CFM (old thin-wall ladder). Mid-curve points barely move under the same rescale, so
mid-curve comparisons already in this tree still stand. The report cover lists a max speed of 2134 rpm;
the 100 % table's free-air point is 2132 rpm.

Against this 2000-rpm-rescaled pair, the in-tree **grid-converged parametric** free-air figure
(~48–51 CFM, Richardson ≈ 50.8, `a12x25_pq_report.md` correction banner) is about **−3 to −9 %**,
not −15 to −20 % vs Noctua 60.1. Two of those three comparison points sit inside the lab's ±3.9 CFM
band. The **close-reference STL** complete-setup run (59.8 CFM, −0.5 % vs Noctua) would be about
**+14 % vs 52.6 CFM** — so this band does *not* make every in-tree CFD number look closer. Judge
free-air error as a band (Cybenetics-at-2000 … Noctua spec), and say which CFD figure is being
compared. Do not copy or vendor the Cybenetics PDF or its point table.

Opt-in motor matching (`evaluate_candidate(..., motor_match=True)`, default off) can let a design's
shaft torque set rpm on a linear motor line, including above rated when the load is light, via
`motor_operating_rpm(..., clamp_at_rated=False)`. The in-tree `NL_OVER_RATED = 1.15` is unchanged;
a one-lab fit on the same report extrapolates to about 1.40× (torque line spans only 0.110–0.125 A;
use only for small torque changes). BEM shut-off torque inherits the already-high shut-off /
falling-power artefact (leads #62 / #64) and would spin *faster* at shut-off, the opposite of the
measured 1978 rpm — do not treat that BEM rpm as a motor measurement.

Full criteria, numeric bands (e.g. tip radius **54.0–54.5 mm**, hub **20–23 mm**, **9** blades), and the rule that geometry pass **does not** imply CFD pass (and vice versa): [validation/a12x25_geometry_acceptance.md](validation/a12x25_geometry_acceptance.md).

## Historical: the reality check that drove the validation work (2026-09)

*Kept for context. Still open: near-stall points (steady RANS does not settle) and the Stock
recipe gap (parametric Stock reads about 5 % low vs the real shape). See
`docs/validation/a12x25_pq_report.md` and `docs/validation/audits/2026-09-28-audit-02-cfd-method-validation.md`.*

Our parametric Stock / approximate recipes historically under-resolved tip leakage and frame losses;
published free-air is **60.1 CFM** at 2000 RPM. Closing the gap requires a trusted impeller mesh
(see `validation/reference/a12x25_impeller.stl`), resolved tip gap (**0.5 mm**), and honest duct/frame
physics — not datasheet-tuning of BEM alone:
- **Slip duct walls** remove all duct friction (real ducts/frames add loss).
- **No fan frame / motor struts / venturi inlet** — the real fan has flow-blocking structure.
- **No resolved tip-leakage** (0.5 mm gap, ~1 mesh cell) — a dominant real loss.
- **Fully-turbulent SST at transitional Re**, coarse mesh (grid convergence pending).
- Geometry mismatch: parametric planform vs close-reference STL (blade count must be **9**).

## Validation plan (review §6.1)

1. Prefer the **close-reference STL** under `validation/reference/a12x25_impeller.stl` (user-provided;
   not OEM CAD) over envelope-only parametric builds for absolute CFD claims.
2. Run the full **P–Q curve** at 2000 RPM and compare to (60.1 CFM free-air, 22.9 Pa
   shut-off). Report the error.
3. Add the missing physics in priority of impact: resolved tip gap → frame struts/venturi →
   no-slip walls → grid convergence → transition model — and watch the error shrink.
4. Only once free-air CFM and shut-off pressure land within a documented tolerance do
   absolute numbers (and any "beats stock" claim) become defensible. Relative rankings on a
   controlled printed baseline remain valid before then.

## Noise target
22.6 dB(A) max is the published datasheet number. Noise outputs are not validated: the blade-pass
tone frequency is exact (rpm × blades); sound levels are estimates for exploration only.

## G2 stretch (info only)
Noctua's NF-A12x25 G2 spec, fan-law scaled from 1800 rpm to 2000 rpm, is 70.17 CFM and 38.02 Pa.
The gen-1 bar on this page stays 60.1 CFM and 22.9 Pa. That pair is a stretch reference, off by
default, and it is not a score. Cybenetics' G2 report is linked from
`docs/qa/benchmarks/nf-a12x25-g2/source.md` and is not stored here. A G2-like impeller can slow a
gen-1 donor motor.
