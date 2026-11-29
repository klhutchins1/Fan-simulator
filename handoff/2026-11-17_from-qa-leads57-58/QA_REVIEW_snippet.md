## Research leads #57–58 (2026-11-17) — Fan Sim QA

Prereg `965a96730036018015c61f061cb1ad44db89cd81` on `prereg/research-leads57-58` (9:39 AM MST / America/Denver, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize. Patches not applied. Not sent for placement.

| Lead | Status | Note |
|---|---|---|
| #57 Gutin rotor-tone (NACA TM 1195) | worth-it/proposed | Public use confirmed (TM 1195, Zawodny, Deming TN 679). Demo match exact: 2-blade 9×6 @ 6000 rpm 57.2/64.5/65.1 dB at 1 m (BPF 200 Hz); 3-blade 45.0/53.5/52.9; fan example −170.7 dB (9b) / −115.8 dB (7b). In-tree Stock BEM: ~−181 dB at 30 CFM. Zawodny numeric table skipped (figure-heavy PDF). Gutin *does* change fpv_5inch ranks vs rel_dba; matched-thrust 2/3/4 blades 81.5/72.7/60.8 dB vs rel 69.6/66.3/63.7. src uv.lock untouched; .venv synced 9:36 AM MST. Patch: gutin-rotor-tone.patch (`include_gutin=False`). |
| #58 Inlet bellmouth lip | worth-it/proposed | Liu 2014 ARR, findings only (180 mm, R=25…0 mm, η drops as lip shrinks). Liu 2012 licence not confirmed on an opened page (cite only). Benedek 5–6 dB not claimed. Fit: 0.05D=6 mm can fit a ~8.5 mm leftover on a 16.5 mm Stock hub in a 25 mm frame; 0.10D=12 mm overshoots unless the lip is on the frame. FDM: print inlet-down or support. US20100183437 → US8360719B2 Active, 12th-year fee paid 2024-07-29, Google Patents expiry 2030-10-20 (not legal advice). Patch: inlet-bellmouth-lip.patch (defaults 0). |

Zip: `research_leads57-58_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
