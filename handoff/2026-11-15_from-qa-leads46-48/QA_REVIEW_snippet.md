## Research leads #46–48 (2026-11-15) — Fan Sim QA

Prereg `a114efd` on `prereg/research-leads46-48` (11:40 AM EST / America/New_York, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement. `validation/rig.md` and `validation/hardware_bom.csv` live under `validation/` on this checkout (not `src/validation/`).

| Lead | Status | Note |
|---|---|---|
| #46 Two-level co-kriging (BEM + CFD) | blocked pending rank test | EmuKit Apache-2.0 / GPy BSD-3 reference only; math on the in-house GP. Forrester 1-D RMSE 3.934 vs 4.438 (−11.4 %); 2-D 0.017 vs 0.224 (−92.4 %). Catalog empty. Audit #4 n=7 Spearman 0.714 (p=0.071), top-3 overlap 1; drop t9012 → 0.543. Patch sketch: co-kriging-surrogate.patch (`--surrogate-cokriging` reserved, default unchanged). Kimball: `uv run python handoff/2026-10-09_from-qa/eval_rank_vs_cfd.py designs.csv --out runs/eval_rank_vs_cfd.json` (needs axial-force-pressure.diff). |
| #47 0.3-fan-radius inlet rule | worth-it/proposed | DTIC ADA160579 abstract: 0.3 R → **18.0 mm** on a 120 mm fan (tip 54.5 mm → 16.35 mm). Purdue 2009 plates 15/20/25/30 mm bracket 18 mm; cite, don't copy. Advisory warnings for lead 38 grilles and lead 41 pull-mode radiators; PRESETS / CFM / dB unchanged. Patch: inlet-clearance-warning.patch. |
| #48 Donor-motor tach + 25 kHz PWM | worth-it/proposed | Noctua white paper + FAQ: 2 pulses/rev, rpm=f×60÷2, PWM 25 kHz (21–28). MIT ESP32 sketch prints `tach=` for existing `rig_logger.py --serial`. Laser tach optional after a one-time cross-check vs lead 27. Patch: noctua-tach-pwm-esp32.patch. |

Zip: `research_leads46-48_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
