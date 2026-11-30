# Pre-registration: lead 70 layer-height wall roughness (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 8 (research lead #70).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/8
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in map from FDM layer height and face angle to sand-grain ks. Off by default. The existing 0.10 mm stamp stays unless `assess_fdm_layer_ks` is on together with wall roughness.

## Pass / fail (committed before the edit)

1. **Settings default.** `capture` of a default state has `use_layer_ks is False`. Turning `assess_fdm_layer_ks` and `assess_wall_ks` on sets both flags. FAIL otherwise.
2. **Layer map bands.** `fdm_ks_mm` at 16° and 40° is inside the lead #70 bands: 0.12 mm → (130, 145) and (50, 65) µm; 0.20 mm → (220, 240) and (90, 105) µm; 0.30 mm → (330, 360) and (135, 155) µm. Default 0.12 mm at 25° is 0.12 mm ± 0.01 mm. FAIL outside a band.
3. **Stamp unchanged.** `resolve_wall_ks_mm(wall_ks=False)` is None. `wall_ks=True` and `use_layer_ks=False` (even at 0.30 mm layer) return `FDM_WALL_KS_MM`. The opt-in pair returns `fdm_ks_mm(0.12, 25)`. FAIL if the default stamp moves.
4. **ks+.** `ks_plus(0.10, 0.8, 1.5e-5)` equals `0.10e-3 * 0.8 / 1.5e-5`. FAIL otherwise.

INCONCLUSIVE is not a pass. No CFD.
