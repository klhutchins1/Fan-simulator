# Lead #60 — ready-to-run MRF-margin sweep (Kimball's machine)

**Do not run this on the QA box.** No CFD / Docker / OpenFOAM was executed in the
#59–60 investigation. This spec is for the machine that already runs
`scripts/run_a12x25_validation.py`.

**Prereg (fixed):** `505bf300f50d916c1277e2c3d458f52c3f951513`, branch
`prereg/research-leads59-60`. Default-change rule is not to be moved after
seeing the numbers.

## Setup (match docs/validation/a12x25_pq_report.md §10)

- Geometry: in-tree close-reference `validation/reference/a12x25_impeller.stl`
  (z = ±8.35 mm, depth 16.7 mm, tip ~55.3 mm). No outside STLs.
- Tip gap 0.5 mm, `base_cell = 0.006` m, no prism layers, open duct (no frame).
- This is the campaign that reported **49.8 CFM (−17 %)** vs published 60.1 CFM.
- Downstream MRF padding stays **2 mm** so a later framed run can keep struts
  at the current LE (`mrf_z_max + STRUT_AFTER_MRF_MM` = **10.85 mm**). Do not
  pass a symmetric 5 or 10 mm margin: that would move `mrf_z_max` and the frame.

Measured extents if the optional patch is applied
(`mrf_axial_bounds` / `mrf_upstream_mm`):

| Case | upstream mm | downstream mm | mrf_z_min mm | mrf_z_max mm | strut LE mm |
|---|---:|---:|---:|---:|---:|
| A (current default) | 2 | 2 | −10.35 | 10.35 | 10.85 |
| B | 5 | 2 | −13.35 | 10.35 | 10.85 |
| C | 10 | 2 | −18.35 | 10.35 | 10.85 |

## Commands

Apply `mrf-method-floor-caveat.patch` first (adds `mrf_upstream_mm` on
`rig_for_reference_stl`, defaults unchanged). Then, from the repo root, either
call `rig_for_reference_stl(..., mrf_upstream_mm=2|5|10)` from a thin wrapper
around `scripts/run_a12x25_validation.py --stl --ladder-only --mesh-ladder 0.006 --tip-gap-mm 0.5`,
or use `print_rig.py --dry-run` in this folder to print the bounds, then run
the three free-air solves with those rigs.

Suggested outputs:

    runs/mrf_margin_up2/
    runs/mrf_margin_up5/
    runs/mrf_margin_up10/

Record free-air CFM, convergence, drift, cell count, and wall time for each.

The current validation script does not yet expose a CLI flag for one-sided
padding; a wrapper must pass `mrf_upstream_mm` into `rig_for_reference_stl`
(the patch adds that keyword). Do not use a single `mrf_margin_mm=5` or `10`
on both ends.

## Pass / fail and what changes the default (pre-registered)

Compare B and C to case A (2 mm), on the same mesh and STL.

- If free-air CFM moves by **more than 2 %** relative to case A (more than
  about **1.0 CFM** if A reproduces ~49.8), prefer the larger zone that
  produced the move as the new default, and record it in the P–Q validation
  report. "Moves" means a signed change in free-air CFM, not a change in
  residual or cell count.
- If the move is **≤ 2 %**, rule the zone-size knob out in the §5 error
  table and keep the ~8 % MRF method-floor caveat rather than retuning
  geometry to close a method gap.

The 8.1 % / 15.5 % Manaserh figures are a literature order-of-magnitude
floor for one 12,000 rpm electronics fan, **not** a correction factor to
apply to fansim numbers. Interim ±10 % band vs Noctua 60.1 CFM stays as
documented; do not silently widen it.

## Optional follow-up (not required to close the lead)

`--with-frame`, same three upstream values, but **pin** `z_start_mm` of the
frame to **10.85 mm** (the 2 mm-margin strut LE). If the frame is allowed to
track `mrf_z_max`, the test is no longer a zone-size A/B.

FAN-01 already uses a 5 mm margin; do not change that default as part of
this A/B.
