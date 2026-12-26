# Research leads #37–38 (2026-11-12 scout batch)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Date: 2026-11-12 (America/Denver). Prereg: `prereg/research-leads37-38` @ `30d244c6155d85f470c3656ddf1f3b8718113f7a` (written 09:37 MST, committed 09:37:35 MST, before any prototype).
Clone: `/workspace/fansim/repo-leads3738` @ master `eeb0e2d` (clone of `repo-r28` / `handoff_in/master_eeb0e2d.bundle`). No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No commits in investigation clones; fansim source was not left edited (patches generated, then the tree was restored). Nothing on Kimball's PC. Does not modify research_leads23-29_out.zip, research_lead30_out.zip, research_leads31-33_out.zip, or research_leads34-36_out.zip.

## Verdicts

| Lead | Status | Headline |
|---|---|---|
| #37 Mack N-crit + NeuralFoil `n_crit` / `xtr` | **worth-it/proposed** | Formula and hook work; L/D moves 2–3× and Stock NeuralFoil free CFM moves 55.8 → 60.4 when n_crit goes from 9 to ~2. UIUC default is unchanged. Opt-in only. |
| #38 Grille / filter / finger-guard system curve | **worth-it/proposed** | Vendored 3–4 Blevins/Idelchik formulas (no new required dep). Scout 50 CFM numbers reproduced within tolerance. Parts-list hose intersects Stock at sensible CFM/Pa. 8/20/35 presets unchanged. |

Both pre-registered worth-it gates passed. Patches are proposals only; `git apply --check` is clean on `eeb0e2d`, alone and in sequence. **Not applied.**

---

## #37 Mack N-crit + NeuralFoil `n_crit` / forced transition

**Licence (L0).** Re-checked 2026-11-12:
- NeuralFoil 0.3.3: GitHub API `license.key=mit` on [peterdsharpe/NeuralFoil](https://github.com/peterdsharpe/NeuralFoil); wheel `LICENSE.txt` is the MIT text (Copyright 2023 Peter Sharpe). AeroSandbox (the runtime dependency) is also MIT.
- Mack, L. M. (1977) *Transition and Laminar Instability*, JPL Publ. 77-15 / NASA-CR-153203, [NTRS 19770017114](https://ntrs.nasa.gov/citations/19770017114): **Distribution Limits Public**; **Copyright Work of the US Gov. Public Use Permitted.** We implement the published one-line rule only; no figures copied.
- Matamoros, Mora, Villareal & Richmond-Navarro (2025), doi:10.15446/ing.investig.113187: Crossref `license.URL` = `https://creativecommons.org/licenses/by/4.0` (CC BY 4.0, no NC/ND). Cited only (acetone-vapour smoothing raised L/D ~27 % at Re 2×10⁵); no figures copied.

Criterion (a) **PASS**.

**Mack helper.** `N_crit = −8.43 − 2.4·ln(Tu)` with Tu as a fraction:

| Tu | Expected | Got | err |
|---|---:|---:|---:|
| 0.1 % (0.001) | 8.1 | 8.149 | 0.049 |
| 0.55 % (0.0055) | 4.0 | 4.057 | 0.057 |
| 1 % (0.01) | 2.6 | 2.622 | 0.022 |
| 2 % (0.02) | 1.0 | 0.959 | 0.041 |

All within the prereg ±0.15 band. Criterion (b) **PASS**.

**Today's hook.** `fansim/propeller/neuralfoil_polars.py` `_nf_cl_cd` calls `neuralfoil.get_aero_from_airfoil` with only `alpha`, `Re`, `model_size`. NeuralFoil 0.3.3 defaults `n_crit=9`, `xtr_upper=xtr_lower=1` (free transition). The word `n_crit` does not appear in the file on `eeb0e2d`. `fan_bem` → `_cl_cd` → `_section_aero` → `section_neuralfoil` never passes it.

**Section L/D (NACA 4410, α = 5°, NeuralFoil 0.3.3).** Scout used the library directly (default model is `xlarge`). The app's backend uses `medium`. Both were measured. Confidence is NeuralFoil's `analysis_confidence`.

xlarge (matches the scout's scratch):

| Re | n_crit 9 | n_crit 5 | n_crit 2 | trip xtr=0.05 | scout 9 / 5 / 2 / trip |
|---:|---:|---:|---:|---:|---|
| 20k | 6.71 (conf 0.989) | 12.22 (0.995) | 18.64 (0.993) | 18.42 (0.972) | 6.8 / 11.9 / 18.8 / 17.9 |
| 40k | 11.88 (0.979) | 28.33 (0.990) | 33.33 (0.994) | 26.10 (0.978) | 11.6 / 28.3 / 32.8 / 26.1 |

medium (what `section_neuralfoil` uses), via the hooked helper: 6.77 / 11.72 / 18.06 / 16.91 at Re 20k and 10.93 / 28.00 / 32.09 / 25.41 at Re 40k. Same 2–3× swing.

**Stock BEM** (`a12x25_reference.yaml`, 9 blades, 2000 rpm, tip 54.5 mm, `section_family=plate` — NeuralFoil still maps camber+thickness to a NACA 4-digit, which is the existing backend limitation, not new here). `n_points=22`, `n_elem=20`. Euler model.

UIUC table (default backend): free **60.4 CFM**, shut-off **38.87 Pa**, 50.6 CFM @ 8 Pa, 12.8 CFM @ 20 Pa. Setting `n_crit=2` and `xtr=0.05` left every one of those numbers unchanged. After the run the process backend was restored to `table`. Criterion (d) **PASS**.

NeuralFoil medium, knobs vs n_crit 9 / free xtr (55.8 CFM free, 38.40 Pa shut, 45.6 CFM @ 8 Pa, 29.5 CFM @ 20 Pa):

| Setting | Free CFM | Δ free | Shut Pa | CFM @ 8 Pa | Δ @ 8 Pa | CFM @ 20 Pa |
|---|---:|---:|---:|---:|---:|---:|
| n_crit 9 (tunnel default) | 55.8 | — | 38.40 | 45.6 | — | 29.5 |
| Tu 0.1 % (N_crit 8.15) | 55.9 | +0.1 | 38.40 | 45.7 | +0.0 | 29.7 |
| n_crit 5 | 59.1 | +3.3 | 38.42 | 49.6 | +4.0 | 32.1 |
| Tu 1 % (N_crit 2.62) | 60.4 | +4.6 | 38.59 | 50.4 | +4.7 | 31.8 |
| n_crit 2 | 60.4 | +4.6 | 38.62 | 50.3 | +4.7 | 31.5 |
| xtr = 0.05, n_crit 9 | 60.0 | +4.2 | 38.60 | 49.4 | +3.8 | 30.9 |
| xtr = 0.20, n_crit 9 | 60.3 | +4.5 | 38.44 | 49.9 | +4.3 | 31.7 |

A second design, `a12x25_flow_candidate.yaml`: NeuralFoil free 75.8 CFM at n_crit 9 → **81.6** at n_crit 2 (+5.8) and 81.3 with xtr=0.05. Criterion (c) **PASS**.

**Read-through.** Clean-tunnel n_crit 9 under-predicts Stock free delivery versus the UIUC table (55.8 vs 60.4). A case-like Tu of ~1 % (N_crit ≈ 2.6), or a leading-edge trip, brings the NeuralFoil free CFM up onto the table number. Shut-off barely moves. That is cheap evidence that inflow turbulence / print roughness is a real part of the free-air / loaded-branch story, but it is **not** a CFD-scored ranking check — that stays parked, as the lead said. Several NeuralFoil Stock curves reported `converged=False` (some elements hit the swirl iteration cap); free delivery still crossed and the swings repeated.

**Effort.** S. ~32 s for the whole prototype (about 2.5–2.9 s per NeuralFoil P–Q curve after the hook; table curves are 15 ms). No new required dependency (uses the existing optional `neuralfoil` extra). Criterion (e) **PASS**.

**Patch:** `docs/qa/patches/neuralfoil-ncrit.patch`. Adds `n_crit_from_tu`, `set_transition` / `get_transition` (also re-exported from `bemt`), and passes `n_crit` / `xtr_*` into `get_aero_from_airfoil`. Defaults remain n_crit=9, free transition, UIUC table backend. Tests cover the Mack check cases, “table ignores the knobs,” and (when the extra is present) a section L/D swing.

---

## #38 Grille / dust filter / finger-guard system curve

**Licence (L0).** `fluids` is **not** listed in `pyproject.toml` on master `eeb0e2d` (lead 26 may add it later). Re-checked 2026-11-12: GitHub API `license.key=mit` on [CalebBell/fluids](https://github.com/CalebBell/fluids); wheel `LICENSE.txt` is MIT (Copyright 2016–2025 Caleb Bell). We vendored the 3–4 published formulas / the square-edge screen interpolating table from fluids 1.3.1, citing Blevins (1984) *Applied Fluid Dynamics Handbook* (and Idelchik's handbook as the same family). Maths only; no handbook figures copied. No GPL/NC/ND. Criterion (a) **PASS**. Prefer-vendor gate (e) **PASS**.

**50 CFM scratch (120 mm circle, ρ = 1.2, V = 2.086 m/s, q = 2.612 Pa).** Vendored K matches `fluids.filters` exactly.

| Part | K | ΔP @ 50 CFM | Scout | err | ΔP @ 30 CFM | Scout | within tol? |
|---|---:|---:|---:|---:|---:|---:|---|
| 60 % stamped grille (`square_edge_grill`) | 2.333 | 6.095 Pa | 6.1 | 0.005 | 2.194 | 2.2 | yes |
| 40 % stamped grille | 7.125 | 18.610 Pa | 18.6 | 0.010 | 6.700 | 6.7 | yes |
| 50 % nylon-style screen (`square_edge_screen`) | 3.8 | 9.926 Pa | 8.6 | 1.33 | 3.573 | 3.1 | yes (20 %) |
| 80 % wire guard (`round_edge_open_mesh`, round bar) | 0.198 | 0.517 Pa | 1.0 | 0.48 | 0.186 | 0.3 | yes (1 Pa floor) |

The 60 / 40 % grille numbers are the short-form Blevins grille formula and match the scout to 0.01 Pa. The screen and guard are within the prereg band (20 % or 1 Pa, whichever is larger) but not exact — the scout's 8.6 / 1.0 are a bit lower / higher than fluids' table and the open-mesh closed form (a 50 % square-edge *grille* would be 10.45 Pa; a square-edge *screen* at 80 % would be 1.38 Pa). We ship the fluids/Blevins forms and document the slack. Criterion (b) **PASS**.

**Stock intersection** (UIUC table BEM, 60.4 CFM free, 38.87 Pa shut-off; polyline vs ΔP = k Q²). Also the existing two-point `intersect_fan_line` (free + 8 Pa probe), which agrees closely near free delivery and drifts a little on the steeper hoses (the polyline is the better number):

| Hose | K_sum | ΔP @ 50 CFM | Operating point |
|---|---:|---:|---|
| 60 % grille | 2.33 | 6.09 Pa | **52.3 CFM @ 6.67 Pa** |
| 40 % grille | 7.13 | 18.61 Pa | **41.9 CFM @ 13.09 Pa** |
| 50 % screen | 3.80 | 9.93 Pa | **48.6 CFM @ 9.36 Pa** |
| 80 % wire guard | 0.20 | 0.52 Pa | **59.6 CFM @ 0.73 Pa** |
| 60 % grille + guard | 2.53 | 6.61 Pa | 51.8 CFM @ 7.09 Pa |
| 60 % grille + filter | 6.13 | 16.02 Pa | 43.7 CFM @ 12.25 Pa |
| 40 % grille + filter | 10.93 | 28.54 Pa | **36.3 CFM @ 15.02 Pa** |

Preset hoses (k from 8 / 20 / 35 Pa @ 50 CFM) on the same Stock curve: case **50.5 CFM @ 8.15 Pa**, heatsink **41.1 CFM @ 13.50 Pa**, radiator **33.5 CFM @ 15.68 Pa**. So “open grille” sits near / under the 8 Pa case preset, and “40 % grille + filter” lands near the *radiator hose operating point* (~15 Pa, mid-30s CFM), not at a 35 Pa wall — Stock's computed points only reach 34.2 Pa at 2.3 CFM, so a fixed 35 Pa probe is already off the swept curve, while the quadratic hose is well defined. Criterion (c) **PASS**.

**Defaults.** `PRESETS` remain case 8 / heatsink 20 / radiator 35 Pa. The Assess picker is unchanged. `parts_list_load` / `parts_system_k` are opt-in. Criterion (d) **PASS**.

**Caveats.** Loss coefficients assume uniform face flow; a fan hard against a grille sees swirl and a hub shadow, so treat the Pa as a ballpark. Face area is the 120 mm circle (as in the scout), not the hub–tip annulus. Radiators / heatsinks are not in these formulas — keep those as numeric presets.

**Effort.** S. The Stock curve + all intersections ran in 0.89 s. No new required dependency.

**Patch:** `docs/qa/patches/grille-system-curve.patch`. New `fansim/optimize/filter_losses.py` and `presets.parts_list_load`. Tests do not need `fluids`.

---

## Packaging

Zip: `/workspace/fansim/research_leads37-38_out.zip`. Placement was **not** requested this turn.
