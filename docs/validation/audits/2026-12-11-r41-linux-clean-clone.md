# R4.1 / P3.2 Linux clean-clone (2026-12-11)

**Ruling / run note by Cursor.** Peak-window rule waived by Kimball for this session.

## Command chain
1. `scripts/export_release.py --out runs/p32-r41/export`
2. `uv sync --extra dev` in the export
3. `uv run fansim-cockpit --help`
4. Core pytest subset (export/release/validation/seed/physics/air)
5. Headless cockpit bind + `curl -L` → HTTP 200
6. `scripts/audit_status.py --strict` in the export

## Result — PASS

```
# P3.2 / R4.1 clean-clone 2026-12-11T19:48:07-07:00
master: 748da2d
exported 1597 of 1724 tracked files to /home/kimball/Documents/Programming2/Fan-simulator/runs/p32-r41/export; left out 127 under validation/reference/drone_radial/, docs/qa/benchmarks/nv150/, handoff/, archive/, memory/, docs/qa/screenshots/, *.bak, CHAT_RECOVERY/, validation/reference/fan01/*.stl, validation/reference/fan01/cad_model.zip, validation/reference/a12x25_impeller.stl
Using CPython 3.12.16
Creating virtual environment at: .venv
...
usage: fansim-cockpit [-h] [--run RUN] [--study-name STUDY_NAME] [--port PORT]
62 passed, 2 skipped in 12.01s
DONE
headless_cockpit_http=302
http_no_follow=302 http_follow=200
PROVEN=43  CHANGED=0  AFFECTED=0  NEW=0  UNREGISTERED=0
PROVEN=43  CHANGED=0  AFFECTED=0  NEW=0  UNREGISTERED=0
```

Master tip at run: `748da2d` (includes research leads 65–95 + GitHub `#171`).
