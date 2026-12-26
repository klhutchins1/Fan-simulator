# León NACA 4412 clean-baseline polars

`leon_naca4412_clean_baseline.csv` holds the 204 `baseline_no_VG_exp1` and
`baseline_no_VG_exp2` rows from the University of León wind-tunnel CSVs.
Values are unchanged. Vortex-generator and XFOIL rows are not included.

- Record: https://doi.org/10.5281/zenodo.20353483
- Licence: CC BY 4.0
- Credit: Aerospace Engineering Research Group, University of León.
  Domínguez, López, Parra and García-Gutiérrez, experimental NACA 4412 data
  at low Reynolds number.

Source file MD5:

| file | md5 |
|---|---|
| Re30000_aerodynamic_data.csv | 7ce39988ae963b2b7e636ac141775725 |
| Re40000_aerodynamic_data.csv | e76c479f694201912b3742ee3765196e |
| Re50000_aerodynamic_data.csv | fd20cb3f6d1c721a0adb43dca3472ed3 |
| Re60000_aerodynamic_data.csv | ca4579d35d91d6ee4bdde3f38a07ee44 |
| Re75000_aerodynamic_data.csv | 0498e50b62799418886e5c1961439e7e |
| Re100000_aerodynamic_data.csv | 75770c42decde2f62dad6ec26dc61c0d |

This fixture is report-only. It does not rescale the built-in polars. Below
Re 40,000 the fan BEM uses the analytic polar, not the naca4412 table.
