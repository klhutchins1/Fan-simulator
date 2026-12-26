# Research leads #34–36 (2026-11-11 scout batch)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

Date: 2026-11-11 (America/Denver). Prereg: `prereg/research-leads34-36` @ `c73d84e` (written 09:38 MST, before any prototype).
Clone: `/workspace/fansim/repo-leads3436` @ master `eeb0e2d` (fresh clone of `repo-leads3133` / `handoff_in/master_eeb0e2d.bundle`). Lead 30's `amiet-strut-tone.patch` and lead 32's `export-fit-coupon.patch` were applied only in that disposable tree (not committed; not applied to `repo-leads3133`). No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize / Export / Randomize UI clicks. No new CFD. No outside STLs. No commits in investigation clones; fansim source was not edited. Nothing on Kimball's PC. Does not modify research_leads23-29_out.zip, research_lead30_out.zip, or research_leads31-33_out.zip.

## Verdicts

| Lead | Status | Headline |
|---|---|---|
| #34 Majjigi & Gliebe 1984 wake (NASA CR-174849) | **worth-it/proposed** | Eqs. 2–4 implemented; Eq. 4 matches the report example (rel err 0.056%). Gap 0.5→8 mm: 0 to −11.9 dB (~−1.59 dB/mm) into lead 30's lift proxy. Higher Cd is louder. No boxed CFD wake traces. Large-rotor / near-wake caveats apply. |
| #35 Sobol BEM + print-tolerance CFM | **worth-it/proposed** | n=128 in 13.6 s (1152 curves). ST: tip stagger 0.31, mid stagger 0.23, tip gap 0.21, camber 0.19, chords ~0.03, tip lean 0.00. Print band 59.1–61.7 CFM (~±1.3) around 60.4; watch blade angle. 1991 evals, 23.6 s. |
| #36 3MF print kit via trimesh | **worth-it/proposed** | Named impeller + frame + fit_coupon, unit=millimeter. Re-import: scale err 0, volume err ~0. Official exporter needs optional lxml+networkx; stdlib fallback in the patch. Slicer check is Kimball's. Default STL path unchanged. |

All three pre-registered worth-it gates passed. Patches are proposals only; `git apply --check` is clean on `eeb0e2d`, alone and in sequence. **Not applied.**

---

## #34 Majjigi & Gliebe rotor wake → lead 30 strut tone

**Licence (L0).** NTRS page for NASA-CR-174849 / 19850018357 re-checked 2026-11-11: **Distribution Limits Public**; **Work of the US Gov. Public Use Permitted.** We transcribed Eqs. (2)–(4) from pp. 16–17 of the PDF and did not copy figures. Criterion (a) **PASS**.

**Prototype.** `research/proto/lead34/wake_proto.py` and patch module `fansim/acoustics/wake.py`.

- Eq. (2) δ/S (high-solidity form used in the report's program), cap 0.5; Eq. (3) δ/c; Eq. (4) centerline defect (Wdc/Wo) / Cd^{1/4}.
- Eq. (4) numerator slope 0.365 is from a messy OCR; it reproduces the report's worked example (s/c=0.5, Cd=0.02 → Wdc/Wo=**0.1663**) as **0.16621** (rel err **0.056%**). Criterion (b) **PASS** (deficit decays, semiwidth grows with s).
- Streamwise s from an axial gap: s = gap / sin(midspan stagger), because fansim stagger is from the tangential plane.
- Stock midspan (7-station cockpit recipe, mid-loading Vx=0.35 U): chord 25.0 mm, spacing 26.5 mm, solidity **0.94** (Eq. 2 is the right form), Cd **0.050**, U 8.0 m/s, Re ~1.4×10⁴.
- Hook: lead 30's `_lift_proxy` with the Majjigi deficit already evaluated at s, **`gap_mm=0` so the lead-30 exponential is not applied twice**. 0 dB = 0.5 mm axial gap, Stock Cd.

| Axial gap (mm) | s/c | Wdc/Wo | δ (mm) | tone (dB) |
|---|---|---|---|---|
| 0.5 | 0.038 | 0.722 | 1.48 | 0.0 |
| 2.0 | 0.151 | 0.441 | 2.09 | −4.28 |
| 4.0 | 0.301 | 0.295 | 2.87 | −7.77 |
| 8.0 | 0.602 | 0.183 | 4.30 | −11.91 |

Average **−1.59 dB per mm** of axial gap (0.5→8 mm). At 2 mm, Cd ×0.5 / ×1 / ×2 → −5.78 / −4.28 / −2.77 dB: higher loading is louder. Criteria (c)(d) **PASS**.

**CFD cross-check (f).** `cfd/spanwise.py` writes PNGs into a case workdir after a CFD run. No `spanwise.json` or boxed wake-velocity dump was on the box. Documented; not a fail.

**Caveats.** Fitted to larger, faster research rotors. The report's intended rotor–stator spacing is **0.5–5.0 chords**; a PC-fan gap of a few mm is s/c ≪ 0.5 (near-wake). Trend > absolute dB. Tip-vortex and turbulence spectrum parked (M).

**Patch.** `docs/qa/patches/majjigi-wake.patch` — adds `fansim/acoustics/wake.py` and `tests/test_wake.py` (4 passed). Not imported from `acoustics/__init__.py`. The dB hook imports lead 30's `strut_gust` only when called.

---

## #35 Sobol sensitivity + print-tolerance CFM spread

**Licence (L0).** SciPy 1.18.1 METADATA: **BSD-3-Clause** (already a required dep). `scipy.stats.sobol_indices` is present. SALib was not installed or used. (The SciPy wheel METADATA also mentions a GCC-exception-3.1 runtime notice, typical of binary wheels; we did not add a new GPL source.) Criterion (a) **PASS**.

**Prototype.** `research/proto/lead35/sobol_bem.py` and `fansim/optimize/sensitivity.py`. Response: `pq_curve` free-air CFM, 22 points, Stock a12x25 (baseline **60.4 CFM**). `pq_curve` is ~19 ms, so the budget is easy.

Knobs (uniform, GUIDED-ish ranges): mid/tip stagger, mid/tip chord, global max_camber, tip lean, tip gap.

| Knob | S1 (n=128) | ST (n=128) |
|---|---|---|
| stagger_tip_deg | 0.30 | **0.31** |
| stagger_mid_deg | 0.24 | **0.23** |
| tip_gap_mm | 0.21 | **0.21** |
| max_camber | 0.21 | **0.19** |
| chord_mid_mm | 0.04 | 0.03 |
| chord_tip_mm | 0.03 | 0.03 |
| lean_tip_deg | 0.00 | **0.00** |

- n=64: 576 evals, 7.0 s; n=128: 1152 evals, 13.6 s. Rank by ST is **identical**. Tip lean is exactly 0: the BEM interpolates chord/stagger/camber only. Sum S1=1.03 (numerical overshoot, under the 1.15 slack). Criteria (b)(c)(e) **PASS**.

**Print tolerance** (256 MC + one-factor extremes, 2.9 s): angle ±1° (common offset on all stations), thickness ±0.05 mm, tip gap 0.5±0.1 mm.

- 5th–95th percentile: **59.1–61.7 CFM** (half-range **±1.3 CFM**) around 60.4.
- One-factor: angle ±1° → **±1.4 CFM**; tip gap ±0.1 mm → **±0.3 CFM**; thickness ±0.05 mm → **0.0 CFM** (this BEM does not use thickness). Criterion (d) **PASS**.

Total **1991** BEM curves, **23.6 s** (budget was ≤4000 and ~3 minutes).

**Patch.** `docs/qa/patches/sobol-sensitivity.patch` — `bem_sobol_indices`, `print_tolerance_spread`. Not wired into Assess. Tests: lean does not move CFM; stagger does; thickness one-factor is 0 (3 passed, with the other suites).

---

## #36 3MF print-kit export

**Licence (L0).** trimesh MIT re-checked (already a dep). Official `export_3MF` always writes `unit="millimeter"`. We did not add `lib3mf`. Optional extras used only in the official path: lxml (BSD) and networkx (BSD) — trimesh 5.x's Scene exporter needs both; they are **not** new required fansim deps. The patch falls back to a stdlib zip+XML writer. Criterion (a) **PASS**.

**Prototype.** Impeller from the in-repo golden `validation/reference/a12x25_impeller.stl` (format test; avoided a 27 s OCCT fuse). Frame from `build_frame_solid` + `rig_for_impeller` (tip gap 0.5 mm). Coupon from lead 32's `export_fit_coupon` (3 rings, 8 mm) in the disposable tree. Parts placed side-by-side in a `trimesh.Scene`.

Re-import (names, unit attribute, extents, volumes vs the STLs):

| Part | STL volume (mm³) | 3MF volume | scale rel err | volume rel err |
|---|---|---|---|---|
| impeller | 31175.30 | 31175.30 | 0 | ~0 |
| frame | 5013.09 | 5013.09 | ~0 | ~0 |
| fit_coupon | 12682.31 | 12682.31 | 0 | 0 |

XML `unit="millimeter"`; object names `impeller`, `frame`, `fit_coupon` survive. Criteria (b)(c)(d) **PASS**. (e) 3MF is an added helper, default STL/STEP unchanged **PASS**.

**Slicer.** Not done. Kimball should open `print_kit.3mf` and confirm millimetres before making 3MF the default.

**Patch.** `docs/qa/patches/export-3mf.patch` — `export_3mf()` / `load_3mf_parts()` in `geometry/export.py`, stdlib fallback, `tests/test_export_3mf.py`.

---

## Patches (not applied)

| Patch | Default behaviour | `git apply --check` on `eeb0e2d` |
|---|---|---|
| `docs/qa/patches/majjigi-wake.patch` | unchanged (new module, not hooked in `__init__`) | clean |
| `docs/qa/patches/sobol-sensitivity.patch` | unchanged (call the helpers yourself) | clean |
| `docs/qa/patches/export-3mf.patch` | unchanged (added export) | clean |

Lead 30's patch is needed only to *call* `wake.strut_tone_level_db`. Lead 32's patch was used only to build the proto coupon, not required to apply the 3MF helper.

## Effort / gain
- #34: S — formulas + hook are written; a boxed CFD wake comparison is still pending if a spanwise dump appears.
- #35: S — done; can shrink the optimizer search (drop lean as a BEM-only knob) and quote ±1.3 CFM as a first-print band, with the honesty that thickness is invisible to this BEM.
- #36: XS–S — done as an opt-in export; slicer confirmation is Kimball's.
