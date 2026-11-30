# nf-a12x25: Noctua NF-A12x25 PWM, 120 mm frame, 9 blades, 2000 rpm

- **Curve (2 points):** Noctua spec page https://www.noctua.at/en/products/nf-a12x25-pwm/specifications
  - Max airflow 60.09 CFM, max static pressure 2.34 mmH2O, at 2000 rpm max speed.
  - Rig and uncertainty are not stated. Manufacturer numbers are cited only.
- **Not stored, citation only:** Cybenetics test report (issued 2023-04-27), https://www.cybenetics.com/evaluations/fans/4/
  - A full P–Q table at 100 % PWM (1978–2132 rpm) with current and power, measured on a Long Win LW-9266 rig to ISO 5801 / AMCA 210.
  - Stated expanded uncertainty: U(Q) = 2·√[(1.8200)² + (0.0123176·Q)²] CFM (k=2), and ±0.67 Pa static.
  - The in-tree PDF text extract (`research/proto/r6/cyb_a12x25.pdf`) did not include reuse terms (previously marked `terms_unclear`). The public evaluation page, opened 2026-11-23, states that data and graphs in the report may be used by any individual if (1) it is mentioned that the test results are provided by Cybenetics and (2) the link to the original report is given. Certification *marks* remain restricted. Even with that attribution condition, do not vendor the PDF or copy its point table into the public tree; quote derived summary figures only, with the credit and link.
- **Geometry: derived, not OEM.** The repo Stock recipe `config/problems/a12x25_reference.yaml` (master 31228d0) is fitted to `validation/reference/a12x25_impeller.stl`. That STL is user-provided and its origin is undocumented.
  - The licence of that STL is unknown. Ask Kimball before any MIT release of the geometry.
- **Geometry quality: full (derived).**
