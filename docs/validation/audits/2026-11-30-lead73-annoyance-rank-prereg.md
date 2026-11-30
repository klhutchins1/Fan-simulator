# Pre-registration: lead 73 psychoacoustic annoyance rank (2026-11-30)

Ruling by Cursor, **before** applying Gitea issue 11 (research lead #73).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/11
The issue's box-local prereg is not a commit in this repo. Patch base in the issue was `eeb0e2d`; this rule is for master after lead 68.

## Change under test

Opt-in, off-by-default rank of high-frequency annoyance (`pa_hfreq_rank`) and a warning that the default FW-H cutoff (2500 Hz) cannot hear the 2.7–15.5 kHz bands. This does not raise the cutoff and does not add an optimizer objective.

## Pass / fail (committed before the edit)

1. **Cutoff.** The nine HFREQ bands start at or above 2700 Hz. A report at the 2500 Hz cutoff is status `missing`, counts 9 bands fully above the cutoff, and the warning names 2500. FAIL otherwise.
2. **Toy spectra.** Independent anchors: HFREQ 150.1, 187.8, and 53.5 (absolute tolerance 0.1). Rank order is hump > smooth > steeper roll-off. After a 2500 Hz cut, all three HFREQ values are 0 and the ranks tie. FAIL if the order or the cutoff tie breaks.
3. **Sign.** `pa_hfreq_printed` is the negation of `pa_hfreq_rank`. Treating the printed score as "higher = more annoying" reverses the rank order. FAIL if the two scores are not negatives.
4. **Truncation.** A cap inside the band (8 kHz) is status `truncated` and warns. FAIL if it reports a full band.

INCONCLUSIVE is not a pass. No CFD. Wiring this as a default objective is out of scope.
