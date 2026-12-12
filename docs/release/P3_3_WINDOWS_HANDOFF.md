# P3.3 / R4.2 + W1 — Windows handoff (Kimball)

Linux side of Epic #169 Phase 3 is done through **P3.2** (`f99b214`). Remaining release gate is Windows-only.

## Goal
Close **W1** (no stray work on the Windows PC) and **R4.2** (clean Windows install + one OpenFOAM Assess), then Cursor can finish **P3.4** tag/publish.

## W1 — rescue checklist (CPU: none)
On the Windows box, from `T:/Projects/Fan Simulator` (or the main checkout):

```bat
.venv\Scripts\python.exe scripts\stray_work.py
```

Must print nothing that is yours. Known stranded trees from the board:

| Path | Branch / notes | Action |
|---|---|---|
| `T:/Projects/fansim-merge-master` | `stock-outline` — 17 local commits + dirt | commit, push, add board task or drop if obsolete |
| `T:/Projects/fansim-a0c-wake` | `r22a-wake-aspect` — ~500 lines in `scripts/prop_section_2d.py` + test | commit & push (v0.1.1 A0c) |
| `T:/Projects/fansim-p1-glyphs` | glyph worktree | keep anything absent from master, else remove |
| `T:/Projects/fansim-r110-g2-merge` | r110 merge tree | keep/push or drop |
| Main `T:/Projects/Fan Simulator` | must end clean on `master` | archive loose handoffs, `git pull --ff-only` |
| Loose `T:/Projects/dbg_*.py`, `*.log` | October debug | delete |

When clean: set **W1** to `done <date>` on `docs/release/RELEASE_PLAN.md` (or ask Cursor to stamp it).

## R4.2 — Windows install + one Assess
1. Fresh export or clone of current `master` (after W1 push).
2. `uv sync --extra dev`
3. `fansim-cockpit --help` (or Windows entrypoint equivalent)
4. One OpenFOAM Assess of Stock / a12x25 (or the usual smoke case) **outside 4–9 PM** if the peak bill still applies on that machine.
5. Paste pass/fail + run id into a short note under `docs/validation/audits/YYYY-MM-DD-r42-windows.md` (or reply here and Cursor will file it).

## After both green
Cursor: mark **P3.3** `done`, unblock **P3.4** / R4.4 (`CHANGELOG` → `v0.1.0`, tag, GitHub release from export).

## Non-blocking (parallel)
Print session **P4** / **P6** still `needs Kimball` but do not block the tag if you want v0.1.0 without print results.
