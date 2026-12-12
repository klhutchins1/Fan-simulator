# Pre-registration: lead 83 GUM bar on B/A (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 21. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/21

## Change under test

Opt-in 95 % error bar on the printed/genuine CFM ratio. The pass band stays
prediction 0.91, limits 0.85–0.97. A mean-only record keeps a point-estimate verdict.

## Pass / fail (committed before the edit)

1. **Illustration.** Relative sample standard deviation 3 % on both articles, plus a
   rectangular meter term of 0.003 relative, expanded with the Student-t factor
   (not z): n=3 at ratio 0.91 is within 0.001 of ±0.0617; n=10 is within 0.001 of
   ±0.0259. The n=3 coverage factor is within 0.02 of 2.75. FAIL outside that.
2. **Verdict.** The bar is inconclusive when it crosses 0.85 or 0.97. A bar that
   sits entirely inside is a pass. A bar entirely outside is a fail. A record with
   no repeated readings has no bar and keeps a point estimate. FAIL if a mean-only
   record is called inconclusive.
3. **Drift.** An interleaved order (ABAB or ABBA) drops a caller-supplied drift.
   A blocked order keeps it. A missing order does not invent a drift and does not
   zero one the caller passed. FAIL otherwise.
4. **Band.** The plan text still says prediction 0.91 and band 0.85–0.97. FAIL if
   those numbers move.

INCONCLUSIVE as a test result is not a pass. No CFD.
