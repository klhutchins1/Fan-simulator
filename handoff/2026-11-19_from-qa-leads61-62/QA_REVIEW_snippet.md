# QA review snippet — research leads #61–62 (2026-11-19)

Not sent for placement. Against box master `eeb0e2d`. Prereg `78f49da63cda784006bf9658aa74a3751b1056f2` (`prereg/research-leads61-62`) before any data.

- **#61** worth-it/proposed. FluidX3D commercial-use ban confirmed from LICENSE.md (opened). No FluidX3D code vendored. Licence note added. XLB + Warp Apache-2.0; rotating-sphere and IBM wind-turbine examples exist. Scout CPU smoke log read only (success, 3m3.723s, implied ~1.8 MLUPs/s). Port effort L, not implemented; no speed or accuracy claim. Patch: `fluidx3d-licence-note.patch`.
- **#62** proposed/blocked-on-hardware. Scout 0.65 W / 0.08 W / 54% confirmed on the box-copy 58.2 CFM recipe; eeb0e2d is 0.73 W peak / 0.08 W / 54.2%. Falling power is a medium-severity BEM artefact (through-flow Euler work only). Patch: `ina226-rig-power.patch` (INA226/INA219 BOM, rig.md bare-motor procedure, opt-in logger columns). No live INA measurement.
- Tracker line 65 formatting fixed (`max &#124;ΔP&#124;`) without changing factual content.
