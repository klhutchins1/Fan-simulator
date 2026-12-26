# Third-party data and models

Fan Simulator's own code is MIT-licensed (`LICENSE`). The files below come from other people and
keep **their own licences**. Credit them as shown when you reuse them.

**Public releases** are made with `scripts/export_release.py`, which copies the tracked files minus the
paths in `RELEASE_EXCLUDE`: data we may not redistribute (nv150, the drone props) and the internal
QA-bot `handoff/` folder. Start the public repository from that export (no git history), so excluded
files never appear in it. Tests that need excluded data skip when it is absent.
Large CC-BY geometry stays in git and is left out of the public export (no Git LFS): `validation/reference/fan01/*.stl`, `validation/reference/fan01/cad_model.zip`, and `validation/reference/a12x25_impeller.stl`.

| What | Where in this repo | Source and author | Licence | Notes |
|---|---|---|---|---|
| A12x25 impeller model (the "Stock" reference shape) | `validation/reference/a12x25_impeller.stl`; also the Stock recipe fitted to it (`config/problems/a12x25_reference.yaml`) | "A12x25" by **MajorHardware**, Thingiverse thing 5893432: <https://www.thingiverse.com/thing:5893432> | **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>) | A close community model of the Noctua NF-A12x25 impeller, not Noctua CAD. Reoriented and centred for CFD (see `validation/reference/README.md`) |
| FAN-01 benchmark fan (geometry + measured curve) | `validation/reference/fan01/` | Krömer, Junger, Becker, Kaltenbacher, Czwielong, Schoder, Zenodo 10787093: <https://zenodo.org/records/10787093> | **CC BY 4.0** | Unmodified copies plus a derived CSV |
| UIUC propeller data | `validation/reference/uiuc_propdb/`, `tests/data/uiuc_gws_5x4.3/` | UIUC Propeller Data Site (Selig, Brandt, Deters et al.): <https://m-selig.ae.illinois.edu/props/propDB.html> | Public use with citation | |
| lt120 benchmark fan (geometry table, 5 digitised points) | `docs/qa/benchmarks/lt120/` | Tutar & Cam (2025), *Int. J. Turbomach. Propuls. Power* 10(1):1 (CC BY 4.0), re-plotting Lin & Tsai (2011) | **CC BY 4.0** for the geometry numbers; the points are cited from Lin & Tsai | See its `source.md` |
| nv150 benchmark fan (geometry + digitised curve) | `docs/qa/benchmarks/nv150/` | See its `source.md` | **CC BY-NC-ND 4.0: NOT compatible with MIT** | **Exclude from any public release** (non-commercial + no-derivatives) |
| Fan datasheet numbers (Noctua, Delta) | `docs/qa/benchmarks/*/curve.csv`, `fansim/fan_spec.py` | Manufacturer spec pages (links in each `source.md`) | Facts cited with links | Only the numbers, never copied pages |
| Cybenetics NF-A12x25 test report | cited only | <https://www.cybenetics.com/evaluations/fans/4/de/pdf/> | No reuse terms found | **Never stored here**; derived comparisons only |
| Cybenetics NF-A12x25 G2 test report | cited only, in `docs/qa/benchmarks/nf-a12x25-g2/source.md` | <https://www.cybenetics.com/evaluations/fans/195/> | No reuse terms found | **Never stored here**. No table and no PDF. The stretch line uses Noctua's published spec |
| driver.js 1.14.0 (cockpit tour) | `fansim/cockpit/tour_assets/` | Kamran Ahmed, <https://github.com/kamranahmedse/driver.js> | **MIT** (`LICENSE.driver.js`) | Highlight-only. Served from disk. No CDN at runtime |
| León NACA 4412 clean-baseline polars | `validation/reference/leon_naca4412/` | University of León, Zenodo 20353483: <https://doi.org/10.5281/zenodo.20353483> | **CC BY 4.0** | 204 baseline rows, values unchanged. Report-only. See `SOURCE.md` |
| Šantak tip-noise directions | `validation/reference/santak_fa2026_tip_noise/` | Šantak et al., Forum Acusticum 2026 | **CC BY 3.0** | Text-stated directions only. PDF not stored |
| Drone radial / impeller STLs | `validation/reference/drone_radial/` | Downloaded batch, `radial+impeller_stls` | **Unknown (Kimball doesn't know the source, 2026-10-10)** | **Exclude from any public release.** Tests and the prop-CFD audit use them; replacing them is roadmap §25.8 |
