# FAN-01 benchmark (low-pressure axial fan in a short duct)

External CFD-method benchmark with exact published geometry and a measured fan characteristic.

**Source:** Zenodo record 10787093, "FAN-01 Benchmark: Low pressure Axial Fan in a short Duct", v4 (2024-03-06),
<https://zenodo.org/records/10787093>. Authors: Krömer, Junger, Becker, Kaltenbacher, Czwielong, Schoder
(FAU Erlangen-Nürnberg, TU Wien, TU Graz). Dataset paper: <https://arxiv.org/abs/2211.12014>.

**License:** Creative Commons Attribution 4.0 International (CC-BY-4.0). Files here are unmodified copies
(`cad_model.zip`, `characteristic.zip`) plus a derived CSV.

## Design parameters (dataset paper, Table 2)

| | |
|---|---|
| fan diameter | 495 mm |
| hub diameter | 248 mm |
| tip clearance | 2.5 mm |
| blades | 9 |
| design volume flow | 1.4 m³/s |
| design total-to-static pressure | 150 Pa |
| rotational speed | 1486 rpm |
| test rig | ISO 5801 inlet test chamber |

## Files

- `cad_model.zip`: IGES + Parasolid of the rig assembly (rotor, duct, rig parts). IGES is surfaces only;
  the rotor must be isolated and sewn (see `fansim/validation/fan01.py` once written).
- `characteristic.zip`: measured characteristic (`characteristic_n1ug.h5` / `.mat`, `annotations.txt`,
  `pressure_sensors.pdf`). The chamber static pressure is measured against ambient.
- `characteristic.csv`: 20-point extract. Columns: volume flow (m³/s), chamber static pressure (Pa),
  and shaft power in watts (`shaft_power_w`; values ~235–347). The upstream v4 HDF5/MAT key was
  `P_shaft_in_Nm`. A dimensional check η_ts = Q·Δp_chamber/P at the published design flow
  (Q = 1.40324 m³/s, Δp = 126.457 Pa, P = 333.301) gives 53.24%, a plausible total-to-static
  efficiency for this 495 mm fan. If the column were torque in N·m, P = T·ω with
  ω = 1486·2π/60 ≈ 155.61 rad/s would give ~51.9 kW and η_ts ≈ 0.34%. Dataset v6 (Zenodo
  record 23943494, published 2026-11-04, CC BY 4.0; record page opened 2026-11-26) renames the
  key to `P_shaft_in_W` ("the values are a power") and states that no measured value has changed.
  This tree still vendors the v4 snapshot (record 10787093, CC-BY-4.0); the 20 numeric rows are
  unchanged. The previous derived header `shaft_power_w_or_as_named` is still accepted by
  `fansim.validation.fan01.load_characteristic`.

Extracted folders (`cad_model/`, `characteristic/`) are not committed.
