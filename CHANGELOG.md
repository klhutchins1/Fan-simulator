# Changelog

## Unreleased

### Fixed

- Hub print-id glyphs are un-mirrored, and the cap is larger (QA-73, code landed in `2bfde35`). The printed coupon has not passed.
- Structural math (Epic #169 P1C / `#123`, PR #188): root-station bending, tapered centrifugal load, airfoil
  ``K_A``/``K_I``, and isotropic RESIN adhesion knockdown.
- Seed-duty / glyph-scale numeric validation in the Fan tab (UI-41, PR #191).
- Physics audit ledger healed after research leads 65–95 (`PROVEN=43`, PR #192).

### Changed

- The noise row is never marked better or worse. Expert still shows a hint that scales with tip speed and airflow only (`8d06672`). That hint is not a noise comparison.
- Stock's Expert text states that the parametric recipe reads about 5% less airflow than the real A12x25 shape in the same test (55.7 vs 58.3 CFM). Designs are compared with this Stock.
- Validate, Assess, and Export use the same hub height, with growth below the blades.
- A built blade that hangs more than 2 mm is refused.
- Blade vibration gate follows frame-strut Campbell engine orders (lead 76); advice no longer says to drop blades.
- Default FDM nozzle is 0.6 mm (1.2 mm body wall floor; lead 74). Callers can still pass 0.4 mm.
- Propeller BEMT / polar math close-out (Epic #169 P1B / `#109`–`#112`, PR #187): APC SF 9×4.7 ``C_T(J)`` RMS
  0.0139 PASS; static ``C_P`` remains a known FAIL (−20.2 %).
- Geometry thickness-about-camber and radius-fraction alignment (Epic #169 P1A / `#116`/`#117`, PR #181).
- Acoustics CV-force / proxies / tonal close-out (Epic #169 P1D / `#124`/`#125`, PR #189).
- Home "How it works" step 1 starts at fan hub & motor fit, not the blade (GitHub `#171`, PR #190).
- Linux clean-clone release export re-verified (R4.1 / P3.2): 1597/1724 files, 62 passed / 2 skipped, cockpit HTTP 200, `PROVEN=43`.

Assess on the screening mesh is for ranking. This list does not treat that mesh as a grid-converged airflow number. No printed measurement has been accepted.
