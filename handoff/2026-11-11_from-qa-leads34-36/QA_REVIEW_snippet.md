## Research leads #34–36 (2026-11-11) — Fan Sim QA

Prereg `c73d84e` on `prereg/research-leads34-36` (09:38 MST, before any prototype). Clone master `eeb0e2d`. Lead 30/32 patches used only in a disposable tree. No CFD/Assess/Sweep/Optimize. Patches not applied.

| Lead | Status | Note |
|---|---|---|
| #34 Majjigi & Gliebe 1984 wake (NASA CR-174849) | worth-it/proposed | Public / US Gov public use re-checked. Eqs. 2–4; Eq. 4 matches the report example (0.16621 vs 0.1663). Into lead 30's lift proxy (no second decay): 0.5→8 mm gap is 0 to −11.9 dB (~−1.59 dB/mm); higher Cd is louder. No boxed spanwise CFD traces. Large-rotor / s/c≪0.5 caveats. Patch: majjigi-wake.patch. |
| #35 Sobol BEM + print-tolerance CFM | worth-it/proposed | SciPy BSD-3, already a dep. n=128 in 13.6 s. ST: tip stagger 0.31, mid stagger 0.23, tip gap 0.21, camber 0.19, chords ~0.03, tip lean 0.00. Print band 59.1–61.7 CFM (~±1.3) around 60.4; watch angle (±1° → ±1.4 CFM). 1991 evals, 23.6 s. Patch: sobol-sensitivity.patch. |
| #36 3MF print-kit (trimesh) | worth-it/proposed | Named impeller+frame+fit_coupon, unit=millimeter; re-import scale/volume err ~0. Official exporter needs optional lxml+networkx; stdlib fallback in the patch. No lib3mf. Default STL unchanged. Slicer check is Kimball's. Patch: export-3mf.patch. |

Zip: `research_leads34-36_out.zip` (placement needs Kimball approval). Does not modify the #23–29, #30, or #31–33 zips.
