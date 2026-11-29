## Research leads #59–60 (2026-11-18) — Fan Sim QA

Prereg `505bf300f50d916c1277e2c3d458f52c3f951513` on `prereg/research-leads59-60` (9:43 AM MST / America/Denver, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement.

| Lead | Status | Note |
|---|---|---|
| #59 Plate-fin heatsink load (Simons / Shah–London) | worth-it/proposed | Lectrix ARR; formulas restated. Demo match: 6.2 / 11.0 / 22.4 Pa at 50 CFM; dense 35.3 vs k·Q² 38.8 CFM on the box-copy 58.2 CFM recipe (eeb0e2d recipe is 60.4 CFM → 35.7 vs 39.8). Published ΔP table skipped. Limits: heat pipes, bypass. Next to #38 / #41. Patch: heatsink-fin-stack-load.patch (preset stays 20 Pa k·Q²). |
| #60 MRF zone margin | proposed/blocked-on-CFD | Franzke 2019 CC BY 4.0 verified. Manaserh 2021 numbers only: FE 8.1 % low / 15.5 % high. Default 2 mm both ends; struts at mrf_z_max+0.5 mm (LE 10.85 mm on the close-ref STL). Sweep spec: 2/5/10 mm upstream, downstream pinned, same as the §10 49.8 CFM run; default changes if CFM moves >2 %. Caveat judged sound. Patch: mrf-method-floor-caveat.patch. |

Missing-file check: `src/memory/cockpit-trame-gotchas.md` is absent from both the box copy and eeb0e2d. `src/docs/validation/rig.md` and `hardware_bom.csv` are wrong paths; both files exist in both trees as `validation/rig.md` and `validation/hardware_bom.csv`.

Zip: `research_leads59-60_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
