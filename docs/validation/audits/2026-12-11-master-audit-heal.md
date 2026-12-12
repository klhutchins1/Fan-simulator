# Audit heal: register lead 65/68/73/75 modules + re-prove CHANGED units (2026-12-11)

Ruling by Cursor. **Not a new physics judgment.** The lead 65, 68, 73, 74, and 76
pre-registrations already govern the landed code. This file records a ledger catch-up after
those patches landed on `master` without registry rows or fingerprint re-proofs, which left
`scripts/audit_status.py --strict` red (`PROVEN=6 CHANGED=8 UNREGISTERED=30`).

## Scope

1. Register `acoustics.annoyance`, `cfd.clocking`, `physics.re_friction`, `structural.tip_gap_ring`
   against their existing unit tests and dated pre-regs.
2. Update stale contracts that still assumed the pre-lead-74 0.4 mm nozzle floor, the
   pre-lead-76 flutter WARN-in-reason text, and a re-export of `MU_AIR` from `fansim.fan_bem`
   (`test_fdm_min_wall_is_thickness_times_chord_in_mm`, `test_stock_blade_flags_beam_regime_warn`,
   `test_constants_single_source`). Pass/fail still matches the lead 74 / 76 preregs and #48
   single-source air constants (`NU_AIR` only on `fan_bem`).
3. Re-prove every CHANGED unit after those test edits (fingerprints include check files).

## Pass / fail

- `scripts/audit_status.py --strict` exits 0 with `UNREGISTERED=0` and every unit `PROVEN`.
- The two named tests pass.
- No CFD. No RV-1 snapshot rewrite unless a re-prove path forces it (expected: none).

INCONCLUSIVE is not a pass.

## Follow-up (CI chunk failures)

Also heal lead-76 / registry fallout that CI chunks hit outside the audit check files:

- `RELEASE_NOTES_v0.1.0.md`: 34-unit → 38-unit.
- `test_reject_hint_explains_resonance` and `test_g5_and_r15_flutter_copy`: Campbell copy (no "drop blades").
- `fan_assess.py` / `fan_trials.py`: replace bare `except Exception: pass` with `log_caught` (§15.4).

## Rebase onto master after leads 78–94

After rebasing onto `origin/master` (tongue-gap, tip-stall, BPM BL, CROR interaction, blunt TE),
also register `acoustics.bpm_bl`, `cfd.tip_stall`, `cror.interaction`, `volute.tongue_gap`, and
extend `fan.bem_prescreen` / `propeller.neuralfoil_polars` targets for the new symbols. Re-prove
all CHANGED/NEW units again.

## Rebase after leads 81–95

Register `cfd.rotor_disk` (only new PHYSICS_PACKAGES symbols). Re-prove `cror.interaction` after C0_AIR import.
