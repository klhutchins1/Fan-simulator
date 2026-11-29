# Lead 61 — FluidX3D licence flag + XLB port feasibility

XLB was **not** run here. The scout CPU smoke log was read only:

` /workspace/fansim/research/proto/scout1119/xlb_cpu_smoke.log `

- Warp 1.19.0, CUDA driver not available, CPU only
- Grid 120×84×84, 400 steps, “Simulation completed successfully”
- Wall 3m3.723s; implied ~1.8 MLUPs/s (not printed in the log)
- No GPU speed or accuracy claim

Licence files were opened (2026-11-19) and saved under the work-dir `sources/` for the
investigation; they are **not** copied into this zip (FluidX3D is a custom licence;
do not vendor it). Product-tree note is `docs/qa/patches/fluidx3d-licence-note.patch`.
Port feasibility: `docs/validation/xlb_port_feasibility.md` inside that patch.

XLB example paths confirmed present (not executed):

- `examples/cfd/rotating_sphere_3d.py`
- `examples/ibm/wind_turbine_ibm.py` (`rotate_rotor` kernel)
