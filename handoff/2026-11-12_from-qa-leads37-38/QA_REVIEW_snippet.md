## Research leads #37–38 (2026-11-12) — Fan Sim QA

Prereg `30d244c` on `prereg/research-leads37-38` (09:37 MST, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied.

| Lead | Status | Note |
|---|---|---|
| #37 Mack N-crit + NeuralFoil `n_crit` / `xtr` | worth-it/proposed | NeuralFoil MIT, Mack US Gov public use, Matamoros CC BY 4.0, re-checked. Formula matches 0.1/0.55/1/2% → 8.15/4.06/2.62/0.96. Today n_crit is never passed. NACA 4410 Re 20k α=5° xlarge L/D 6.71/12.22/18.64/18.42 (scout 6.8/11.9/18.8/17.9). Stock UIUC 60.4 CFM unchanged by the knobs; NeuralFoil medium free 55.8 (n_crit 9) → 60.4 (Tu 1% / n_crit 2); +3.8 to +4.7 CFM at 8 Pa. UIUC stays default. Patch: neuralfoil-ncrit.patch. |
| #38 Grille / filter / guard system curve | worth-it/proposed | fluids not in the tree; 3–4 Blevins/Idelchik formulas vendored (fluids 1.3.1 MIT, exact match). 50 CFM: 60% grille 6.095 Pa (scout 6.1), 40% 18.610 (18.6), 50% screen 9.926 (8.6, within 20%), 80% guard 0.517 (1.0, within 1 Pa). Stock ops: 60% grille 52.3 CFM @ 6.67 Pa; 40% grille+filter 36.3 @ 15.02 (near the 35 Pa hose). 8/20/35 unchanged. Patch: grille-system-curve.patch. |

Zip: `research_leads37-38_out.zip` (placement needs Kimball approval). Does not modify the #23–29, #30, #31–33, or #34–36 zips.
