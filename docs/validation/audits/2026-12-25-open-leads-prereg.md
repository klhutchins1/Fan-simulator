# Pre-registration: open Gitea leads 63 and 96–109 (2026-12-25)

Ruling by Cursor, **before** the code and before any judging test. Kimball asked
to implement what each open issue supports. Where the issue left a choice, the
safe default below is the one that will be judged. A missing dataset is not
invented.

Gitea: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues

## Choices locked before the run

| Issue | Lead | Choice |
|---|---|---|
| 1 | 63 | Land the opt-in helper. A 3-grid bar is an illustration. `fully_valid` only at 4 or more grids. Do not relax `parse_cells`. Do not run CFD. |
| 34 | 96 | User-supplied path only. No download. No `data/enola/`. Licence limits written in the module. Not wired to a score. |
| 35 | 97 | `--constraints` default off. Keep `-1e6` in the database. No finite placeholders. Margin cap 10. Geometry and CFD failures use margin 1.0. |
| 36 | 98 | Report-only. Store the León CSV only if the CC BY 4.0 file can be fetched unchanged. Otherwise a loader that skips when the file is absent. Do not rescale polars. |
| 37 | 99 | Advisory warning and measure-plan line. Thresholds 0.04 D, 0.15 D, 0.40 D. No printable grid. No cockpit field. |
| 38 | 100 | Default off. 1975 form `D = TE + 2δ`, as printed, with no extra blade-count factor. Not wired to the optimizer. |
| 39 | 101 | `hub_loss` default off. When on, denominator is local `r`. Tip loss stays Prandtl. Shen is an experimental switch and is labelled unfit for hover. The NC-ND paper is cited only. |
| 40 | 102 | Report-only fixture of the directions the paper states in text. No digitised plots. No PDF. No change to the prop-noise score. |
| 41 | 103 | Fit script and synthetic tests only. Sidecar JSON. No purchase. No hardware run. |
| 42 | 104 | Opt-in helper. Doppler exponent 2. Rotation limit `ω/Ω = 10`. No default score change. No cockpit readout. |
| 43 | 105 | Opt-in tonal helper. Mid-chord line. Weight `r³`. Broadband deferred because lead 3 has no BPM spectrum. `tonal.py` unchanged. |
| 44 | 106 | Local-path loader. Do not download the PIV fields. Do not invent the 33 thrust rows. Vendor a summary only if the real CC BY file is fetched. |
| 45 | 107 | Local-path comparison. No UIUC file in the repo. Do not cap or rebuild the built-in tables. |
| 46 | 108 | Opt-in report. Poisson ratio stays inside the module. No BEMT change. Angles above 5° labelled indicative. |
| 47 | 109 | Opt-in print-sheet guidance only when `surface_finish` is passed. Do not change `wall_roughness.py`. Do not feed CFD. |

## Pass / fail

1. **63.** The stamped free-air ladder gives `p` within 0.01 of 5.25, fit `d2w`, `Fs = 3`, `U` within 0.01 CFM of 1.13, `fully_valid` false. A synthetic 4-grid `φ = 10 + 0.3 h²` is fully valid and is not a CFD result. Default GCI is unchanged. FAIL otherwise.
2. **96.** With no path, the loader returns nothing and does not download. The module text names CC BY-SA and the research-and-education limit. FAIL if a data file is added.
3. **97.** With the flag off, an infeasible result still carries `-1e6` and no constraint is required. With the flag on, a named violation `<= 0` is feasible. FAIL if the default objective numbers move.
4. **98.** The comparison does not change `section_table` or BEM. If the CSV is absent, the real-data test skips. FAIL if a row is invented.
5. **99.** For a 120 mm fan the warning bands are 4.8 mm, 18 mm and 48 mm. Preset loads are unchanged. FAIL if a grid STL is added.
6. **100.** `enable` false returns None. The 1975 score uses `D` to the first power. FAIL if the optimizer noise objective imports it.
7. **101.** Default `analyze` matches the old thrust. `hub_loss=True` changes thrust. Shen is not the default. FAIL if the default path moves.
8. **102.** The fixture states only text directions. The noise score is not edited. FAIL if a plot is digitised into the fixture.
9. **103.** A synthetic decay recovers `k` within 1.3 % at 20 rpm noise, matching the issue's synthetic bar. FAIL if a purchase or a hardware log is required.
10. **104.** Exponent 2 is the default. The helper returns nothing unless enabled. FAIL if a default noise score changes.
11. **105.** A straight blade gives 0 dB. The helper is opt-in. FAIL if `tonal.py` changes.
12. **106.** No PIV file is stored. Absent data returns nothing. FAIL if thrust rows are invented.
13. **107.** The comparison reads a local folder and ships no UIUC table. Built-in polar files are unchanged. FAIL if a GPL table is added.
14. **108.** Default structural gates are unchanged. The report is opt-in. FAIL if BEMT thrust changes when the report is not requested.
15. **109.** A print sheet with no finish keyword is unchanged. A passed finish adds guidance and does not change `ks`. FAIL if `wall_roughness.py` changes.

INCONCLUSIVE is not a pass. No CFD. No night-queue change.
