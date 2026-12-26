# Research leads #61–62 (2026-11-19) — Fan Sim QA

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Investigated against box master `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2` (`/workspace/fansim/repo-leads3941`). Pre-registration was committed first, in `/workspace/fansim/qa/prereg_r6` on branch `prereg/research-leads61-62` from a separate worktree (`/workspace/fansim/qa/prereg_wt_leads61-62`), **before** any licence-file readout, repo grep, XLB smoke-log read, BEM shaft-power re-derivation, or the tracker line-65 fix.

- Prereg commit: `78f49da63cda784006bf9658aa74a3751b1056f2` (2026-11-19 9:41 AM MST, America/Denver)
- No CFD, Docker, OpenFOAM, FluidX3D, or XLB was run on the box. The scout's CPU smoke log was read only. No outside STLs.
- No clone commits. Source edits are proposals in patches. Behaviour-changing logger paths are opt-in; existing lines and existing CSVs stay valid.
- Patches apply on `eeb0e2d` alone and together (`git apply --check`). Throwaway apply + tests: **8 passed** (`tests/test_rig_logger.py`, including new power-column and legacy-header tests). Clone restored to clean `eeb0e2d`.
- Not sent for placement. Earlier research zips were not modified.
- Tracker formatting: line 65 (`#55` notes) had extra `|` characters from `max \|ΔP\|`, which broke the markdown table. Replaced with `max &#124;ΔP&#124;` so the displayed meaning stays “max |ΔP| 0.005 Pa”. Factual content was not changed.

Separately (same yaml difference as #59): `src/config/problems/a12x25_reference.yaml` on the box copy is **not** the eeb0e2d file (BEM free delivery **58.2 CFM** vs eeb0e2d **60.4 CFM**). We did not change either file. The scout's #62 demo used the box-copy recipe.

## Licences

- **FluidX3D** `LICENSE.md` (https://raw.githubusercontent.com/ProjectPhysX/FluidX3D/master/LICENSE.md, opened 2026-11-19). Custom licence (GitHub SPDX Other / NOASSERTION). Public research, education or personal use only; **"Commercial use is not allowed"**, including selling the software or providing a paid product or service whose value derives from it, unless the copyright owner grants permission; no military use; no AI training on its source. Copyright (c) 2022–2026. Short restatement only; the full text was not vendored into the product tree or this zip. Not legal advice; patents not checked.
- **Autodesk XLB** `LICENSE` (opened 2026-11-19): Apache License 2.0, “Copyright 2023 Autodesk Inc”. GitHub licence API reported NOASSERTION; PyPI `xlb` 0.3.2 licence field is “Apache License 2.0”. Trust the file and PyPI.
- **NVIDIA Warp** `LICENSE.md` (opened 2026-11-19; `/LICENSE` 404s): Apache-2.0, Copyright 2022 NVIDIA. GitHub licence API Apache-2.0.
- Copyleft LBM codes were already flagged by the scout and are **rejected** as in-tree or required deps: Palabos AGPL-3.0, waLBerla GPL-3.0-only, lbmpy GPL-3.0-or-later, TCLB GPL-3.0 (not re-opened this turn beyond that note).
- **INA226**: Rob Tillaart Arduino library `LICENSE` opened 2026-11-19, MIT (2021–2026).
- **INA219**: Adafruit CircuitPython library LICENSE opened, MIT; Adafruit Arduino `license.txt` opened, BSD (Adafruit 2012). GitHub API for the Arduino repo is NOASSERTION; trust the file.
- **Twin City Fan FE-2300**, *Fan Performance Characteristics of Axial Fans*, PDF at tcf.com (HTTP 200, 141512 bytes, checked 2026-11-19). **Cite only; not opened into the zip and not vendored.** Used only as the named industry-guide reference that axial power is typically flat or rising toward no-flow.

## #61 XLB / FluidX3D licence flag — worth-it/proposed

**Status:** worth-it/proposed. Gain vs effort: **S** for the licence note; a solver port is **L** and was **not implemented**.

**FluidX3D in this repo:** no FluidX3D C++/kernel sources are vendored (`setup.cpp` / `defines.hpp` / `.cl` not present as FluidX3D code; no local `../FluidX3D` on the box). Invocation is `fansim/external_tools.py` plus `scripts/evaluate_noise.py` / `scripts/evaluate_shutoff.py`, default `REPO.parent / "FluidX3D"` or `$FANSIM_FLUIDX3D`. README lines 5 / 32 / 88–89 call it optional but did not state the commercial ban. `docs/fluidx3d-setup.md` called it “a free GPU lattice-Boltzmann CFD code.” `docs/validation/dependency_peer_audit.md` (Task 4.1, 2026-09-14) had no FluidX3D section. `THIRD_PARTY.md`, the bibliography, the roadmap, and the memory files also lacked the restriction.

**XLB examples (paths confirmed via GitHub contents API HTTP 200 and raw file reads; not executed):** `examples/cfd/rotating_sphere_3d.py` uses halfway bounce-back with a prescribed rotational wall-velocity profile; `examples/ibm/wind_turbine_ibm.py` loads a rotor STL and advances it with a `rotate_rotor` kernel (Warp backend).

**Scout CPU smoke log** (`research/proto/scout1119/xlb_cpu_smoke.log`, read only): Warp 1.19.0, CUDA driver not available, CPU only, grid 120×84×84, D3Q27, 400 steps, “Simulation completed successfully”, wall **3m3.723s**. The log does not print MLUPs/s; an implied figure is 120×84×84×400 / 183.723 s ≈ **1.8 MLUPs/s**. This is not a GPU result and is not an accuracy claim.

**Port feasibility** (see also `docs/validation/xlb_port_feasibility.md` in the patch):

- `fansim/cfd/lbm_shutoff.py` only *reduces* a FluidX3D time-series CSV (`t_s,step,rho_intake,rho_disch,dp_pa,cfm`). An XLB port needs a case builder that logs the same columns at dead-head; `settle_shutoff` can stay.
- `fansim/cfd/lbm_geometry_ab.py` expects FluidX3D `mode=shutoff` for impeller variants (STL + tip clearance); casing A/B is STL export only. A port needs IBM STL import (wind-turbine example is the closest hook), tip-gap / duct walls, blocked-outlet BCs, and the same CSV writer so `compare_shutoff_deltas` can stay.
- `fansim/cfd/des_fwh.py` is the OpenFOAM DES permeable FW-H reducer. The LBM noise path is `scripts/evaluate_noise.py` / `fansim/acoustics/farfield.py` reading `fan_cv_force.csv`. A port needs XLB IBM / momentum-exchange (or CV flux) written to that CSV so Curle / FW-H reducers can be reused. No accuracy claim.

FluidX3D may remain an optional personal/research *external* tool if the commercial ban is respected and no source is vendored. An RTX 4070 Ti XLB test would be on Kimball's machine only.

**Patch:** `docs/qa/patches/fluidx3d-licence-note.patch` — licence paragraph on `README.md`; “not free for any use” caveat on `docs/fluidx3d-setup.md`; FluidX3D / XLB / Warp rows in `docs/validation/dependency_peer_audit.md`; external-tool row in `THIRD_PARTY.md`; new `docs/validation/xlb_port_feasibility.md`.

## #62 Rig electrical power + BEM shaft-power check — proposed/blocked-on-hardware

**Status:** proposed/blocked-on-hardware. Gain vs effort: **S** for the BOM / procedure / opt-in logger. No INA hardware was purchased or measured.

**Independent Stock BEM shaft power vs flow at 2000 rpm** (`fansim/fan_bem.py` `pq_curve`, default `pressure_model="euler"`, power rounded to 0.01 W in `FanPoint`). No CFD.

Scout figures (0.65 W peak / 0.08 W near shut-off / 54% peak static efficiency) were reproduced **exactly** on the **box-copy** recipe the scout used (`/workspace/fansim/src/config/problems/a12x25_reference.yaml`, free **58.2 CFM**, default `n_points=22`):

| CFM (nearest point) | Shaft power | Static ΔP | Static η |
|---:|---:|---:|---:|
| 2.3 (near shut-off) | **0.08 W** | 34.38 Pa | 0.477 |
| 13.0 | 0.24 W | 20.81 Pa | **0.536 (53.6%)** |
| 29.0 | 0.49 W | 16.97 Pa | 0.474 |
| 45.0 | **0.65 W** (peak) | 10.07 Pa | 0.331 |
| 55.6 (~56) | 0.60 W | 2.2 Pa | 0.096 |

Peak static η 0.536 at 13.0 CFM is the scout's “54%.”

On the **eeb0e2d** recipe (`config/problems/a12x25_reference.yaml`, free **60.4 CFM**, `n_points=22`) the *shape* is the same but the peak power is higher:

| CFM (nearest point) | Shaft power | Static ΔP | Static η |
|---:|---:|---:|---:|
| 2.3 | **0.08 W** | 34.16 Pa | 0.48 |
| 13.0 | 0.22 W | 19.84 Pa | **0.542 (54.2%)** |
| 29.0 | 0.47 W | 16.47 Pa | 0.474 |
| 45.0 | 0.72 W | 11.68 Pa | 0.346 |
| 50.3 | **0.73 W** (peak) | — | — |
| 55.6 | 0.69 W | 4.06 Pa | 0.154 |

With `n_points=40` the eeb0e2d peak is 0.73 W at 48.3 CFM and peak η 0.544 at 10.9 CFM; near shut-off stays 0.08 W at 2.3 CFM. So: the scout numbers are confirmed on the recipe the scout ran; on current master they should be quoted as **0.73 W peak / 0.08 W near shut-off / 54% peak static η**.

**QA finding — falling power toward shut-off is a model artefact. Severity: medium.**

Shaft work is `power += dm * U * vth` (`fansim/fan_bem.py`, through-flow Euler work). `pq_curve` starts at 2% of free-delivery flow, so “near shut-off” is 2.3 CFM, not a true blocked point — but as Q → 0, `dm` → 0, so predicted shaft power → 0 even if the blades are still churning recirculating air. There is no recirculation / stirring-loss term. The default polar is `_table_polar` (stall-banded); the opt-in `axial_force` model continues with Viterna–Corrigan post-stall, but power is still mass-flow based, so post-stall drag cannot keep shaft power up once through-flow vanishes. Industry axial-fan guides (Twin City Fan FE-2300, cite only) typically describe power as flat or rising toward no-flow — the opposite shape. Peak static efficiency is air power / that collapsing shaft-work figure and reads ~54% at mid-low flow, well above the file's own ~25–35% small-axial comment. This does not by itself invalidate free-air P–Q screening, but BEM `power_w` and efficiency on the loaded branch should not be presented as expected motor watts. The INA shaft-proxy (once hardware exists) is the check.

**Patch:** `docs/qa/patches/ina226-rig-power.patch` — INA226 (preferred) and INA219 (alternative) rows on `validation/hardware_bom.csv` (notes quoted so commas don't break the CSV; product pages HTTP 200 on 2026-11-19, $ band is not a live quote); wiring + bare-motor subtraction procedure (matched `tach_rpm`) in `validation/rig.md`; opt-in `volts` / `amps` / `watts` / `watts_bare` / `watts_shaft` columns and aliases on `scripts/rig_logger.py` + `validation/ingest.py`. `watts_shaft` auto-fills as `watts - watts_bare` when both are given. Existing key=value lines still parse; unknown keys still error; appending to an older 11-column CSV keeps its header. Tests: `tests/test_rig_logger.py` (8 passed, including legacy-header and power-column cases).
