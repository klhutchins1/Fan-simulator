## Bio-inspired quiet blades (Kimball, 2026-11-15) — Fan Sim QA

Prereg `74b94f0` on `prereg/research-bioinspired` (6:18 PM MST / America/Denver, before any paper fetch). Clone master `eeb0e2d`. No CFD. Patches not applied. Not sent for placement. Not legal advice / not FTO.

The Berkeley work is Wei, Wang, Farris, Chennuri, Wang, Shinsato, Demir, Horii & Gu (2024), Nature Communications 15:4337, doi:10.1038/s41467-024-48454-3, CC BY 4.0. Press: https://engineering.berkeley.edu/news/2026/11/better-by-design/

| Lead | Status | Note |
|---|---|---|
| #49 Berkeley 3D-SC + cicada planform | blocked | Open paper, not a shippable preset. 6-inch Polyjet props; up to 5.5 dB unweighted OASPL vs DJI Phantom 3 at 30°, 20.2% less power at 50 gf (22.6% on 12-inch at 150 gf). 3-D surface waves (0.01–0.04 in x 0.1–0.4 in), not in-tree 2-D TE teeth. WO 2024/097669: Google Patents shows NENP/EP non-entry and Ceased; UC page still said pending. FDM: 0.25 mm amp no; 0.80 mm at 120 mm scale maybe. |
| #50 Owl LE combs | not-worth-it | Hook is lead 30 (parked) + lead 47, not tonal.py. In-tree has smooth tubercles, not sharp combs. No opened dimensioned source. |
| #51 TE serrations (Howe) | not-worth-it | Already in features.py. Stock: 1.7–2.0 mm amp, 2.8–4.1 mm pitch, FDM-printable. Tested NULL at screening fidelity. Hook: future BPM (lead 3). |
| #52 Velvet / porous | not-worth-it | Fibre/pore scale, not FDM. |
| #53 Cicada corrugation | not-worth-it | Berkeley used a planform, not corrugation; planform omitted because of the patent flag. |
| #54 Tubercles | not-worth-it | Already in features.py. Stock: 2.5–3.4 mm / 4.1–8.3 mm, printable. US8535008B2 20-year term 2025-10-18 (PTA not computed). |

Patch (advisory only, no 3D-SC geometry): `bioinspired-fdm-printability.patch`. Zip: `research_bioinspired_out.zip` (placement needs Kimball approval; not requested here). Does not modify earlier research zips.
