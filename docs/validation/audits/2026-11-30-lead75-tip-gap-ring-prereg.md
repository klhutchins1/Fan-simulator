# Pre-registration: lead 75 tip-gap ring (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 13 (research lead #75).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/13
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in circumferential tip gap `g(θ) = 0.5 − e·cos θ − ovality·cos 2θ` style extrema. Runout and ovality default to 0, so a uniform ring stays the nominal gap. No CFD.

## Pass / fail (committed before the edit)

1. **Uniform.** `gap_ring_extrema(0.5)` is (0.5, 0.5, 0.5) and does not rub. FAIL otherwise.
2. **Scout table.** Runout 0.2 mm and ovality 0 gives 0.30 / 0.50 / 0.70 mm. Adding ovality 0.15 mm gives min 0.15 mm, mean 0.50 mm, max about 0.683 mm (under 0.80, not the naive 0.85) and does not rub. Runout 0.5 mm with no ovality rubs (min 0, max 1.0). FAIL outside 1e-9 (max with ovality 1e-6).
3. **Caption.** The report names 0.15, 0.50, and a feeler gauge. The caption says the widest gap is what to read, or the lines say "wide", and the caption says "defaults 0". FAIL otherwise.

INCONCLUSIVE is not a pass. Defaults of runout and ovality stay 0.
