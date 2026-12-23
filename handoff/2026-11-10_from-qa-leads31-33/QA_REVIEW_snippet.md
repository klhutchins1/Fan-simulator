## Research leads #31–33 (2026-11-10) — Fan Sim QA

Prereg `e08154f` on `prereg/research-leads31-33` (~09:42 MST, before any prototype). Clone master `eeb0e2d`. No CFD/Assess/Sweep/Optimize/Export/Randomize. Patches not applied.

| Lead | Status | Note |
|---|---|---|
| #31 manifold3d booleans (Apache-2.0) | worth-it/proposed | Real Stock: OCCT fuse 27.07 s vs manifold union 0.209 s (~129×); vol 42959.48 vs 42941.94 mm³ (0.041 %); both watertight; sampled max 0.026 mm / p95 0.007 mm. Print-id A12X5: OCCT 311.38 s vs manifold 0.220 s (QA-76); cut mesh has 4 non-manifold edges. Wheel Apache-2.0; statically linked oneTBB (Apache-2.0); Clipper2 (Boost) likely bundled without a separate wheel notice. Patch: manifold-fuse.patch (`fuse_engine` / `print_id_engine`, default OCCT). |
| #32 motor-fit test coupon | worth-it/proposed | 5×8 mm rings, protrusions 0.50–0.90 (squeeze 0.15–0.55 bracketing 0.35). Reuses MotorMount + carve_motor_mount; default layout matches full cup (cav_r 18.975, r_center 19.475, grip_r 1.2). Plate watertight, 21135 mm³. US 2009/0246043 A1 abandoned 2012-04-05 (failure to respond). Grgić CC BY 4.0. Patch: export-fit-coupon.patch (added export). |
| #33 Kiri:Moto / shapely dropout | worth-it/proposed (Kiri itself not-worth-it to vendor) | grid-apps MIT but Node ≥ 22, ~91 MB direct npm unpacked, `@salusoft89/planegcs` LGPL-2.0-or-later. trimesh+shapely layer-shrink flags a 0.25 mm TE wedge (50/50 layers, extra_eaten 1.10 mm) and a 0.2 mm sliver (15/15), not an 8 mm block (0/25). Patch: layer-dropout.patch (helper only, not wired in). |

Zip: `research_leads31-33_out.zip` (placement needs Kimball approval). Does not modify the #23–29 or #30 zips.
