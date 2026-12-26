# Research leads #42–45 (2026-11-14 scout batch)

Leftover files this note pointed at were removed from the repo on 2026-12-25. The findings stay in this note.

**Master:** `eeb0e2d6c296f3e0457cfeb0f2efb15dc0dd9dc2` (clone `/workspace/fansim/repo-leads3941`; bundle `handoff_in/master_eeb0e2d.bundle`).
**Prereg:** `4bb19c4f4da1f64569bb030743a0ff4964dad80a` on `prereg/research-leads42-45`, written 2026-11-14 09:40:41 America/Denver in the separate worktree `/workspace/fansim/qa/prereg_wt_leads42-45`, before any patent-claim readout, spacing measurement, bag arithmetic, WAV synthesis, Strouhal lookup, or licence-page re-fetch. The leftover prereg copy `qa_research_leads42_45/PREREG_LEADS42_45.md` was removed on 2026-12-25.
**Rules:** no commits in investigation clones; no fansim source edits except as patches; no CFD / Docker / OpenFOAM / outside STLs; CPU-light; licence re-check (reject NC, ND, GPL/LGPL). Prior research zips were not modified. Patches were not applied to master and were not sent for placement.

`git apply --check` on `eeb0e2d`: each of the four patches alone OK; all four together OK.

---

## #42 Microsoft US10648486B2 (avoid) — min/max-gap adjacency guard

**Verdict: worth-it/proposed** (effort S), as a *conservative preventive guard* with a measured acoustic cost. **This is a design-around check, not legal advice.** Family and continuations were **not** checked.

**Claim 1, read ourselves** from https://patents.google.com/patent/US10648486B2/en (fetched 2026-11-14; also checked against the same text on patentsdb). Google Patents status **Active**, adjusted expiration **2038-02-16**. Assignee Microsoft Technology Licensing LLC. Quote:

> 1. A fan for cooling an electronic device, the fan comprising: an enclosure; a motor secured within the enclosure; and an impeller to be turned by the motor, the impeller having a plurality of blades in an arrangement so that a blade with a smallest angle is adjacent to a blade with a largest angle, wherein an angular spacing of the blades results in an audio spread-spectrum within a range of audio frequencies, and wherein the angular spacing of the blades and a blade pass frequency (BPF) results in sound that is distributed in the range of audio frequencies.

The scout's paraphrase of that sentence is fair *as a reading of the claim text in isolation* (smallest-angle blade next to largest-angle blade). **The specification, however, defines those words differently.** It says the smallest angle “includes the first blade adjacent to a reference angle” (e.g. the +Y axis), and the largest angle is the blade adjacent to that reference in the opposite direction — i.e. the two blades that *straddle a reference axis*. Under that definition the element is true of any circular impeller (the first and last blades in a 0–360° numbering are always neighbours). Dependent claims 2–6 describe a specific “sort, group min with max, swap to fix the centre of mass” recipe; fansim balances with Σe^{iθ}=0 and a Newton projection, which is a different method (keep it that way).

A min-gap / max-gap adjacency guard therefore **may not address claim 1 as the specification defines those terms**. It is still a cheap conservative check against the pitch-angle reading, and it is what the scout asked us to measure and propose. It is **not** a freedom-to-operate conclusion.

**Do current designs hit the pitch-angle reading? Yes, often, including the documented 7-blade 30–76° result.**

Reproduced `scripts/design_uneven_spacing.py --n-blades 7 --samples 400 --seed 0 --min-gap 30` (the un-guarded historical search; memory/`fan-sim-uneven-spacing.md` recorded “gaps 30–76deg … −4.7 dB”):

- angles (deg): 7.9, 38.8, 116.1, 157.9, 197.0, 263.8, 311.3
- gaps (deg): **30.83, 77.38**, 41.79, 39.08, 66.82, 47.52, 56.57
- **smallest gap is next to the largest gap** (`adjacent=true`)
- unbalance 2.2×10⁻¹⁷; peak-tone ratio 0.581; **−4.72 dB** vs equal (matches the recorded −4.7 dB)

The `--min-gap 25` best on the same seed is also adjacent (25.2° next to 78.5°). The 9-blade `--min-gap 30` best on that seed is *not* adjacent (31.4–59.7°).

Hit rates on the shipped generators (400 draws):

| Generator | Adjacent fraction |
|---|---:|
| `balanced_uneven_spacing(7, spread=0.3)` | **84.5 %** (338/400) |
| `balanced_uneven_spacing(7, spread=0.5)` | **84.5 %** |
| `set_uneven_spacing` 7-blade, spread 0.3, min_gap 20° | **83.5 %** (334/400) |
| `balanced_uneven_spacing(9, spread=0.3)` | **64.3 %** |

So the current tools *can and usually do* land on a min-next-to-max-gap layout. Equal spacing (the default path) has all gaps equal; the helper treats that as not adjacent.

**Guard cost (same 7-blade, 400 samples, min-gap 30, seed 0):**

| | Peak-tone reduction | Ratio | Unbalance | Gaps |
|---|---:|---:|---:|---|
| Unguarded (historical best) | −4.72 dB | 0.581 | 2.2×10⁻¹⁷ | 30.8–77.4°, adjacent |
| Guarded | −3.98 dB | 0.633 | 8.5×10⁻¹⁷ | 34.4–71.3°, not adjacent |

Acoustic cost: **0.74 dB less peak-tone reduction** (still about −4 dB vs equal). Balance cost: none (still ~0). Of 187 min-gap-ok candidates, 153 were rejected as adjacent (34 remained). At min-gap 25° the cost is 0.50 dB (−4.81 → −4.32). The 9-blade min-gap-30 best was already non-adjacent, so the guard costs 0 dB there.

**Patch:** `docs/qa/patches/uneven-spacing-adjacency-guard.patch`. `balanced_uneven_spacing(..., avoid_min_max_adjacent=False)` stays the default so existing rng tests and the un-guarded historical search still reproduce. `set_uneven_spacing` and `scripts/design_uneven_spacing.py` default the guard **on** (`--allow-min-max-adjacent` to turn it off). Equal-spacing default path unchanged. Tests in `tests/test_spacing_adjacency_guard.py`.

---

## #43 Timed garbage-bag airflow test (LBNL-51551)

**Verdict: worth-it/proposed** (effort S).

**Licence (L0).** LBNL-51551, Walker, Wray, Guillot & Masson (2003), *Evaluation of Commercially Available Techniques…*, US DOE DE-AC03-76SF00098. Fetched 2026-11-14 from https://eta-publications.lbl.gov/sites/default/files/lbnl-51551.pdf. US-government-sponsored report; we use the V/t method only; no figures copied. Criterion (a) **PASS**.

**LBNL numbers we actually read.** Table 12: Bag 3 nominal **147 L**, calibrated **190 L**. Table 14 (multi-branch, calibrated bags): RMS **5.4 %** (Bag 2) and **6.9 %** (Bag 1); bias <1 % / 4 %; repeatability ~3 %. Highly directed / three-way-throw jets were worse, about 10 %. The report does not literally mandate a 2–20 s window (it discusses fills of a couple of seconds at ~100 CFM, e.g. 2.2 s); we use 2–20 s as a practical stopwatch/handling window.

**120 mm PC fan fill times (airflow = V/t).** 1 CFM = 0.47195 L/s.

| Bag | 60.4 CFM free (Stock BEM) | 50.46 CFM case hose | 33.47 CFM radiator hose |
|---|---:|---:|---:|
| 147 L (nominal Bag 3) | 5.16 s | 6.17 s | 9.31 s |
| 190 L (calibrated Bag 3) | 6.67 s | 7.98 s | 12.03 s |
| 200 L (~55 gal) | 7.02 s | 8.40 s | 12.66 s |
| 170–300 L band | **6.0–10.5 s** | **7.1–12.6 s** | **10.8–19.0 s** |

All of those are inside 2–20 s, including a restricted radiator point (300 L at 33.47 CFM is 19.0 s, just inside). A 100 L bag at free air is 3.51 s (still in). Criterion (b) **PASS**.

The first-print plan already had a short bag sketch (2026-11-09 T6 prereg). The patch adds the LBNL citation, the nominal-vs-calibrated warning, the fill-window arithmetic, logger fields, and a B/A helper. Default non-bag logging and calibrate behaviour are unchanged.

**Pairing with lead 27.** Read rpm with a tach or `scripts/analyze_fan_recording.py` (phone-mic) during each fill; scale CFM by `2000 / tach_rpm` before the B/A ratio, same as the existing plan.

**Patch:** `docs/qa/patches/bag-airflow-test.patch` — docs in `first_print_measure_plan.md` and `validation/rig.md`; `restriction_id=bag` plus `bag_volume_l` / `bag_fill_s` in ingest/logger (V/t fills `cfm` when omitted); `calibrate_from_store.py --bag-ratio`.

---

## #44 Auralization (NASA Auralization Framework *method* only)

**Verdict: worth-it/proposed** (effort S).

**Licence (L0).** Aumann, Tuttle, Rizzi et al., *The NASA Auralization Framework and Plugin Architecture*, INTER-NOISE 2015, [NTRS 20160006430](https://ntrs.nasa.gov/citations/20160006430): Distribution Limits Public, **Copyright Public Use Permitted** (fetched 2026-11-14). Implementation is our own numpy/scipy (BSD; already deps: numpy 2.x, scipy 1.18.1). **NAF C++ was not vendored** (NASA software catalog lists NAF as a General Public Release under a usage agreement; terms were not cleared for bundling, as pre-registered). Criterion (a) **PASS**.

**Prototype.** Sines at shaft-harmonic frequencies with amplitudes from `fansim.acoustics.tonal.blade_passing_modes` (equal spacing: energy only at BPF and harmonics; uneven: sidebands). Plus 1/3-octave-filtered noise with a simple falling envelope (relative, not a calibrated BPM spectrum). Same noise realization under both clips; peak-normalized to 0.5 FS. 2.5 s, 44.1 kHz.

- Stock equal 9-blade at 2000 rpm: tones at **300 / 600 / 900 / 1200 Hz** (amplitude 1.0 at each harmonic of BPF).
- Uneven 7-blade (the un-guarded design-script pattern above) at 2000 rpm: 27 sidebands; BPF itself is 233 Hz (amp 0.55) with neighbours at 200, 267, 300, 333 Hz, etc.

Sample WAVs (relative A/B only, **not calibrated loudness**): `research/proto/lead44/stock_equal_9blade_2000rpm.wav` and `uneven_7blade_2000rpm.wav`.

**Patch:** `docs/qa/patches/auralize-listen.patch` — `fansim/acoustics/auralize.py` with `write_ab_wavs()` for a cockpit “Listen” button to call (HTML audio player on the two paths). The button is **not** wired into the cockpit UI; Assess numeric results are unchanged. Test: `tests/test_auralize.py`.

---

## #45 Strut vortex-shedding vs BPF lock-in

**Verdict: worth-it/proposed** (effort S), as a math-only opt-in warning, with a clear Re / St caveat.

**Licence (L0).** Roshko (1954), NACA TN 3169, [NTRS 19930083869](https://ntrs.nasa.gov/citations/19930083869): **Work of the US Gov. Public Use Permitted.** That report measured a circular cylinder, a 90° wedge and a flat plate *normal* to the flow — not a 3:1 rectangle — and we do not use the round-cylinder St=0.2 alone. Rectangular St is taken from Delany & Sorensen (1953), NACA TN 3038, [NTRS 19930083675](https://ntrs.nasa.gov/citations/19930083675): **Public Use Permitted.** They tested rectangular cylinders of fineness 1:2, 1:1 and 2:1 and wrote that at subcritical Re “the Strouhal numbers for all the shapes were close to 0.2” (a 2:1 rectangle went to about 0.4 only in the supercritical regime, which we are not in). Maths only; no figures copied. Criterion (a)(b) **PASS**.

**Geometry and U (no new CFD).** `fansim/cfd/frame.py`: struts **2.4 mm thick × 8 mm deep** (streamwise aspect **3.33:1** when flow is axial; closest published rectangle is 2:1). U from existing Stock CFD: **mean exit Uz = +2.475 m/s** (case hose, `docs/validation/audits/2026-10-10-flow-report-checks.md`, `runs/screen_rank_audit/stock_hubclip/full`). The same audit: Stock leaves **62 %** of exit KE as swirl, which implies |U| ≈ **4.015 m/s**. A free-air scale by 60.4/50.46 CFM gives Uz ≈ 2.96 m/s and |U| ≈ 4.81 m/s if the exit area and swirl fraction hold. Re based on thickness is only **~400–770**, far below TN 3038’s 1.1×10⁴–2.3×10⁶, so St=0.2 is an extrapolation.

**f = 0.20 · U / 0.0024 vs BPF (9 blades × 2000 rpm = 300 Hz):**

| U source | U (m/s) | f_shed (Hz) | vs 300 Hz | ±10 % lock-in? |
|---|---:|---:|---:|---|
| Case-hose mean exit Uz | 2.475 | 206.3 | −31 % | no |
| Case-hose \|U\| (62 % swirl KE) | 4.015 | 334.6 | **+11.5 %** | no (just outside) |
| Free-air Uz (CFM-scaled) | 2.963 | 246.9 | −18 % | no |
| Free-air \|U\| | 4.806 | 400.5 | +33 % (or −33 % vs 2×BPF) | no |

So at **Stock 9×2000** the flag does **not** trip on any of the four grounded U choices. It *does* trip in the nearby envelope: e.g. free-air Uz at **1800 rpm** (BPF 270 Hz, f=247 Hz, −8.6 %), and free-air Uz with a 7-blade rotor at 2000 rpm (BPF 233 Hz, +5.8 %). A ±10 % check is therefore capable of firing, and the Stock 2000 rpm case-hose swirl speed is a near miss. Default geometry and Assess stay unchanged.

**Patch:** `docs/qa/patches/strut-shedding-check.patch` — `fansim/acoustics/shedding.py` (`shedding_lock_in`, default U=2.475 m/s, St=0.20). Opt-in; not wired into Assess. Tests in `tests/test_shedding.py`.

---

## Packaging

- Patches: `uneven-spacing-adjacency-guard.patch`, `bag-airflow-test.patch`, `auralize-listen.patch`, `strut-shedding-check.patch`.
- Sample WAVs live under `research/proto/lead44/`.
- Tracker rows for #42–45 updated (no rows deleted).
- Not sent for placement.
