# Pre-registration: research lead #30 — Amiet/Sears gust-response via amiet_tools

**Written:** 2026-11-09 ~09:31 MST, before any amiet_tools clone/install, prototype run,
licence re-fetch, patent search, or patch drafting for this lead.
**Code under test:** fresh clone of `handoff_in/master_83681c2.bundle` (master 83681c2 or newer).
**Seen before writing:** INTEGRATION_LEADS.md §30 text; LEADS_TRACKER.md row (status `new`);
filenames `acoustics/tonal.py`, `acoustics/proxies.py`, `cfd/frame.py`; prior lead-22 strut-skew
note format. No amiet_tools source, no Amiet PDF body, no patent-page results, no toy dB numbers.
**Scope:** lead #30 only. No CFD / Docker / OpenFOAM / Assess / Sweep / Optimize. No commits in
the investigation clone. Patches under `docs/qa/patches/` only. Nothing on Kimball's PC.
**Outputs planned (after data):** `docs/qa/notes/research-lead30-2026-11-09.md`, patch if
worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md, `/workspace/fansim/research_lead30_out.zip`
with manifest + sha256. Do not modify `research_leads23-29_out.zip`. Placement needs approval.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`. Never delete rows.

## Shared gates
- **L0 licence:** re-check amiet_tools LICENSE (must be BSD-3 or similarly permissive; reject
  NC/ND/GPL). Keep notice if vendored.
- **L1 no-source-edit** in investigation clone; **L2** cheap standalone prototype only.

## Worth-it criteria (pre-registered)
**Prototype:** standalone script — strut-tone relative level vs strut gap and/or skew from an
assumed wake-deficit / sinusoidal-gust model; check ranking sensibility and robustness to the
assumed gust amplitude/width. Optionally skim amiet_tools API without heavy deps beyond
numpy/scipy. Quick patent sanity check (analytical method; no geometry claim expected).

**worth-it/proposed** if ALL of:
- (a) BSD-3 (or better) confirmed on LICENSE file;
- (b) API or a thin re-implementation can score a relative strut-tone level from (gap, chord,
  skew, assumed gust) without CFD;
- (c) ranking is sensible (e.g. larger gap or weaker gust interaction → quieter tone; skew that
  spreads the interaction does not wildly invert under ±2× gust amplitude);
- (d) connects clearly to frame.py strut params (lead 22) and/or tonal.py / proxies.py;
- (e) effort remains S (strut tone) or clearly scoped S–M for broadband LE later;
- (f) no live patent obviously blocks implementing the analytical Amiet/Sears *method*.

**not-worth-it** if ranking is dominated by the arbitrary gust guess (order flips under ±2×
gust), or the library is unusable / wrong licence, or it duplicates lead 1's count rule with
no amplitude gain.

**blocked** if LICENSE cannot be verified, or a usable relative score is impossible without a
gust/turbulence estimator we cannot even stub (hard gate beyond documenting the caveat).

## Note on gust input caveat
The lead already flags that fansim lacks a wake/turbulence estimator. A stubbed wake-deficit
model is allowed for the prototype; worth-it may be **worth-it/proposed (parked on gust model)**
if the ranking is good under the stub but adoption needs a real wake probe/model.
