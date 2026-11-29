# Pre-registration: bio-inspired quiet blades (Kimball lead, 2026-11-15)

**Written:** 2026-11-15 18:17 MST (6:17 PM MST, America/Denver), before any
web search, paper fetch, licence-page fetch, patent search, or prototype for
this lead. No Berkeley title, DOI, author list, or measured noise/flow
numbers of our own this turn.
**Code under test:** box master `eeb0e2d` (existing clone
`/workspace/fansim/repo-leads3941` or equivalent).
**Request:** Kimball asked us to look into UC Berkeley 3D-printed propeller
blades inspired by owls and cicadas, check whether that research can be used
in Fan Sim, and survey closely related bio-inspired quiet-blade work.
This is a Kimball lead, not an arxiv-scout batch.
**Seen before writing:** the request text; LEADS_TRACKER.md through #48
(next free numbers start at #49); INTEGRATION_LEADS.md notes that the scout
had already listed "Howe serrations" and "tubercles" under "already used, so
not re-suggested," and a patent table row for serrated trailing edges (REM
US11795975B2 Active, claim 1 limited to industrial fans >900 mm; several
expired/abandoned filings); lead 3 is NASA BPM (RP-1218), still status
`new`; lead 30 covers Amiet leading-edge broadband (parked). Filename
listing only: `docs/bibliography.md` §3 "Bio-inspired blade features"
(Miklosovic 2004, Fish 2011, Howe 1991, pointing at
`fansim/geometry/features.py`); `docs/roadmap.md` has a line about tip-round
and bio-features; `fansim/geometry/features.py`, `fansim/acoustics/tonal.py`.
Those files were not opened for numbers this turn, and no web search was run.
**Scope:** leads #49–54 as defined below. No CFD / Docker / OpenFOAM /
Assess / Sweep / Optimize / Export / Randomize UI clicks. No new CFD. No
outside STLs. No commits in investigation clones. Patches under
`docs/qa/patches/` only; behaviour-changing paths off by default (Stock
geometry and default acoustics stay unchanged). Nothing on Kimball's PC.
Do not modify prior research zips (`research_leads23-29_out.zip` through
`research_leads46-48_out.zip`). Do not send for placement. Paywalled rules
are restated in our own words; no new required dependencies. Reject NC, ND,
GPL, LGPL, and AGPL. Flag live patents to avoid (this is a design-around
check, not legal advice or FTO).

**Outputs planned (after data):**
`docs/qa/notes/research-bioinspired-2026-11-15.md`, patches if an idea is
worth-it, QA_REVIEW snippet, updated LEADS_TRACKER.md (add rows #49–54;
never delete existing rows), `/workspace/fansim/research_bioinspired_out.zip`
with manifest + sha256.

## Status vocabulary
`investigating` → then one of: `worth-it/proposed`, `not-worth-it`, `blocked`.
Never delete rows. An idea that only restates an already-shipped or already-
proposed feature, with no new usable parameter, printability finding, or
acoustic hook, is `not-worth-it` as a *new* lead (the existing work stays).

## Shared gates
- **L0 licence:** re-check ourselves by opening the source or its licence
  page. Reject NC/ND/GPL/LGPL/AGPL. Attribution-required CC BY is OK with
  citation. Public-domain / US-gov public-use / BSD / MIT / Apache are OK.
  Vendor short published formulas or restate journal rules in our own words
  rather than adding a required dependency. Paywalled papers: cite; restate
  in our own words; do not copy text or figures. University press pages are
  used for identification only; we still need the paper's own licence or a
  clearly open version.
- **Patents:** search for live patents clearly covering the geometry we'd
  ship (LE combs, TE serrations, tubercles, corrugated sections, velvet/
  porous skins) at PC-fan / small-prop scale. Report numbers and status.
  Flag live claims. This is not legal advice. A live, on-point patent can
  still leave a *documentation / "don't offer this preset"* outcome, but it
  blocks shipping a default or a one-click "owl blade" that practices the
  claim. Expired / abandoned / clearly out-of-scope (e.g. >900 mm industrial)
  filings are noted, not blockers.
- **L1** no source edits/commits in clones; **L2** cheap prototypes, CPU
  light. Prefer a parameter/printability/acoustic-estimate prototype over
  any geometry export that would need an outside STL or new CFD.

## Lead list (numbers reserved now)

- **#49** UC Berkeley 3-D-printed propeller blades inspired by owls and
  cicadas (Kimball's seed). Identify the actual paper(s) and press
  coverage: title, authors, venue, DOI, year, licence. Restate what they
  built and measured, in our own words. Verdict on whether Fan Sim can
  use the work (geometry idea, numbers, or method — not their CAD/STL).
- **#50** Owl-inspired leading-edge serrations or combs.
- **#51** Trailing-edge serrations or fringes (Howe 1991 is already in
  the in-tree bibliography; check overlap with `features.py` and lead 3
  BPM blunt/TE terms).
- **#52** Porous or velvet-like surfaces (owl underwing / similar).
- **#53** Cicada or insect wing corrugation.
- **#54** Humpback-whale leading-edge tubercles (Miklosovic 2004 / Fish
  2011 already in the in-tree bibliography; check overlap with
  `features.py`).

## Per-lead worth-it criteria (apply to each of #49–54)

**worth-it/proposed** if ALL of:
- (a) licence OK to use the *idea and published numbers* in Fan Sim
  (or, for #49, at least one open or clearly citable source lets us
  restate the findings; we do not copy figures, CAD, or code under a
  rejected licence);
- (b) we report title/authors/venue/DOI (or a documented failure to find
  a paper, with the best available press identification) and a patent
  flag (live / expired / none found in a sanity search — not FTO);
- (c) we estimate, at 120 mm-fan scale, at least one geometry parameter
  (e.g. serration amplitude and wavelength, tubercle amplitude and count,
  corrugation pitch, porous-layer thickness), state whether it is
  printable on a typical FDM printer (minimum feature vs a ~0.4 mm
  nozzle / ~0.2 mm layer, with a short yes/no/maybe and the numbers),
  and restate expected noise and flow effects from sources we opened;
- (d) we say how `fansim/acoustics/tonal.py` and/or a future BPM
  (lead 3) / existing `features.py` hook could estimate it — or why it
  cannot, honestly;
- (e) any code patch is opt-in; Stock / default acoustics stay unchanged;
  no new required dependency; no outside STL; no new CFD.

**not-worth-it** if the idea fails a licence test we cannot work around
by restating a public rule; or is not printable at our scale and has no
useful non-geometry hook; or is fully already covered in-tree (existing
feature + existing docs) with no new parameter, printability finding, or
acoustic estimate; or the published effect at our Reynolds number is
negligible or not usable for ranking.

**blocked** if we cannot identify a citable source, or a live on-point
patent would be practiced by the only useful patch, or a needed formula
is paywalled with too little accessible fact to size a feature honestly.

For #49 specifically: finding the Berkeley paper and reporting what it
actually is (even if the verdict is not-worth-it or blocked) is required.
A press-only identification without a paper is recorded, not invented.

## Prototype plan (after this commit only)

If useful and cheap: inspect in-tree `fansim/geometry/features.py` and
`fansim/acoustics/tonal.py`; scale published lengths to a 120 mm Stock
blade (in-tree tip radius 54.5 mm, existing chord); a short CPU-light
script may estimate a Howe-style TE-serration or similar correction, or
flag features smaller than the FDM nozzle. No CFD. No outside STLs.

## Overlap rules (declared now)

- Lead 3 (BPM, status `new`) is the planned broadband TE / tip / stall
  hiss model. Bio-inspired TE/LE treatments should be described as
  *modifiers* to that future model, not a second BPM implementation.
  Avoid GPL BPM ports (already rejected).
- Lead 30's parked LE-broadband term may be the right hook for LE combs
  once a turbulence input exists; say so rather than inventing a second
  LE model if that is the honest fit.
- In-tree Howe / tubercle bibliography and `features.py` are prior art
  *in this repo*. We will measure what is already implemented after this
  commit and only propose a patch if something new and licence-OK is
  missing (parameter, printability guard, or acoustic estimate).
