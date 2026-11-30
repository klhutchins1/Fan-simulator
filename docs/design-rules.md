# Fan design rules (data-driven)

From `opt_v3`: **14 feasible trials**, **14 noise-scored** (LBM control-volume dipole, relative). Spearman rank correlations below; sign = direction, magnitude = strength (|rho|>0.5 notable at this n). Correlational, screening-fidelity — **design guidance to test, not law**.

## Strongest driver of each objective

- **Free-air airflow (max)** — driven by `max_camber` (-0.79), `stagger_mid` (+0.65), `stagger_mean` (+0.50), `chord_tip` (+0.49)
- **Airflow under load (max)** — driven by `max_camber` (-0.78), `stagger_mid` (+0.65), `stagger_mean` (+0.50), `chord_tip` (+0.49)
- **Efficiency (max)** — driven by `max_camber` (-0.78), `n_blades` (-0.61), `chord_tip` (+0.60), `sol_mid` (-0.57)
- **Noise estimate (min)** — driven by `stagger_mid` (-0.79), `sol_tip` (+0.70), `sol_mid` (+0.67), `n_blades` (+0.64)
- **Blade-pass tone (min)** — driven by `chord_tip` (-0.50), `chord_mean` (-0.50), `lean_mid` (+0.50), `stagger_mid` (+0.47)
- **Blade loading |thrust|** — driven by `stagger_tip` (+0.51), `sol_hub` (+0.49), `sol_mid` (+0.46), `stagger_root` (-0.44)

## Full correlation table

| design var | cfm_free | cfm_load | efficiency | noise_dba_band | bpf_tone_db | thrust_abs |
|---|---|---|---|---|---|---|
| `n_blades` | -0.35 | -0.35 | -0.61 | +0.64 | +0.06 | +0.40 |
| `stagger_root` | +0.13 | +0.14 | -0.19 | +0.03 | -0.11 | -0.44 |
| `stagger_mid` | +0.65 | +0.65 | +0.44 | -0.79 | +0.47 | +0.03 |
| `stagger_tip` | -0.22 | -0.22 | -0.29 | +0.07 | +0.21 | +0.51 |
| `chord_root` | +0.28 | +0.28 | +0.30 | -0.11 | -0.17 | +0.09 |
| `chord_mid` | -0.26 | -0.26 | -0.24 | +0.40 | +0.22 | +0.23 |
| `chord_tip` | +0.49 | +0.49 | +0.60 | +0.16 | -0.50 | -0.17 |
| `sweep_mid` | -0.03 | -0.00 | -0.22 | -0.48 | +0.45 | +0.15 |
| `sweep_tip` | -0.42 | -0.42 | -0.30 | +0.06 | +0.14 | -0.25 |
| `lean_mid` | +0.16 | +0.16 | -0.09 | +0.15 | +0.50 | +0.27 |
| `lean_tip` | +0.21 | +0.21 | +0.49 | +0.31 | -0.32 | -0.28 |
| `max_camber` | -0.79 | -0.78 | -0.78 | +0.22 | +0.10 | +0.08 |
| `sol_hub` | -0.06 | -0.06 | -0.13 | +0.25 | +0.01 | +0.49 |
| `sol_mid` | -0.47 | -0.47 | -0.57 | +0.67 | +0.20 | +0.46 |
| `sol_tip` | +0.01 | +0.01 | -0.11 | +0.70 | -0.24 | +0.29 |
| `chord_mean` | +0.16 | +0.16 | +0.29 | +0.39 | -0.50 | -0.03 |
| `stagger_mean` | +0.50 | +0.50 | +0.13 | -0.33 | +0.24 | -0.03 |
| `lean_mean` | +0.33 | +0.32 | +0.40 | +0.28 | +0.02 | -0.09 |

## Read-out

- **Blade count / solidity** trades loading, tone and efficiency. The table's airflow correlation with blade count is negative (ρ −0.35), so do not assume more blades mean more airflow.
- **Efficiency** favours *fewer, lightly-loaded* blades; **airflow** favours *more chord*. The quiet+efficient and the high-flow corners are geometrically distinct.
- **Noise** tracks blade loading (|thrust|) and blade count more than any single angle — so to get quieter at fixed flow, spread the load (more blades at lower stagger) rather than over-loading few blades.

_Caveats: n is small; screening mesh, GCI ≈ 21 %; ranks designs, ±1 % run to run on Stock; absolute noise is coarse-grid-limited so only the ranking is used; correlations are not causation._

## Literature notes — PC-fan annoyance (Cerkovnik et al. 2025, lead #73)

These are measured trends from Cerkovnik, Murovec, Novaković & Prezelj, Applied Acoustics 237:110749 (CC BY 4.0; reimplemented with credit, no copied figures or data). They are **not** from the correlation table above. The score is rank-only and the paper's recorded fans were at free delivery only (mostly 1300 rpm, 120 mm). Do not treat them as Noctua-class numbers.

- **The 2.7–15.5 kHz band matters, and the default FW-H / DES path cannot see it.** Listeners linked high-frequency content (about 4–16 kHz in the discussion; HFREQ is the Bark 15–24 sum, ~2.7–15.5 kHz) with "cheap / annoying / malfunctioning." `fansim.acoustics.annoyance` will warn when that band is missing. Default `cutoff_hz=2500` in `acoustics/fwh.py`, `acoustics/farfield.py` and `cfd/des_fwh.py` leaves all nine HFREQ bands above the cut. Raising the CFD cutoff is a mesh-cost question (roadmap §1.4), not a one-line change. A usable score on predicted spectra needs lead #3 (BPM self-noise) or a recording / auralization for content above 2.5 kHz.
- **Equal strut / blade counts raise annoyance.** On their 7-blade rotors, 7 motor mounts (vs 3 or 5) sharply raised tonality, high-frequency level, LpA and PA. This agrees with lead #1 (Tyler–Sofrin / Huang rotor–strut coincidence). Keep strut count off the blade count.
- **A "tangential" motor-mount planform raised annoyance; this is not the same as lead #22 lean.** In the paper, a spiral mount planform had the highest LpA, and a tangential planform raised sharpness, HFREQ and PA. Lead #22 (Ito, Minorikawa & Fan 2009) is a different operation: leaning otherwise-radial struts *against rotation* as a crude stator, mainly an efficiency lever, plus rounded outlet corners. #22 does not claim that a tangential mount planform is quieter. There is no demonstrated conflict. A printed frame can still try #22 lean for airflow while avoiding a tangential planform and equal counts; re-check PA if a lean implementation becomes a strongly tangential arm.
- **A treated inlet edge cut whine without airflow loss, in the same direction as lead #58.** Their chamfered / specially designed housing intake halved tonality, dropped HFREQ by about 10 %, and left free-delivery flow unchanged. Lead #58 is a sized bellmouth lip, not this chamfer — same direction, not the same geometry.
- **Rotor–strut axial gap had a 2–3 mm sweet spot on their two rotors, not a monotone "bigger is quieter."** Lowest LpA and PA were at 2 mm (BASE-1) and 3 mm (BASE-2) in a 1–4 mm sweep; high-frequency level and tonality dropped there. Lead #34 (Majjigi & Gliebe wake decay) supplies a wake *input* to a strut-tone model and would tend to weaken the kick at larger gap; it does not itself prescribe 2–3 mm. Complementary, not a confirmation. Free delivery and 1300 rpm only.
- **Score caveats.** Eq. 7 is printed with all-negative signs, while the prose says higher = more annoying. `pa_hfreq_rank` uses higher = more annoying; do not quote the absolute scale (Aures / LabVIEW metrics). Off by default — not a fourth NSGA-II objective until lead #3 (or measured spectra) can fill the high band.
