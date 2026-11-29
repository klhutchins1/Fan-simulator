# Lead 62 — Independent Stock BEM shaft power @ 2000 rpm

No CFD. `shaft_power_verify.py` re-derives `pq_curve` from `fansim/fan_bem.py` on both
recipes. Results: `shaft_power_verify.json`.

The scout demo (`research/proto/scout1119/shaft_power_demo.py`) used the box-copy yaml
(free 58.2 CFM, default n_points=22). Those 0.65 / 0.08 W / 54% figures match that
recipe exactly. The eeb0e2d recipe (free 60.4 CFM) has the same falling-power shape
with a 0.73 W peak.

Falling power toward shut-off is a model artefact (severity medium): shaft work is
through-flow Euler work only (`power += dm * U * vth`).
