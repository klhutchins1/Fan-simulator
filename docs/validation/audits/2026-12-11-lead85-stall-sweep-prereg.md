# Pre-registration: lead 85 home stall sweep (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 23. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/23

## Change under test

Opt-in helper for hand-entered box, card, phone dB and tuft notes. No audio
analysis, no SDP, no change to BEM or CFD defaults.

## Pass / fail (committed before the edit)

1. **Overlap.** Two onset ranges that overlap compare as inconclusive. Ranges
   that do not overlap name which impeller stalled first. FAIL if an overlap
   is called a winner.
2. **Openings.** The helper does not treat 0.18 or 0.25 as a Stock onset.
   FAIL if those numbers are hard-coded as the result.
3. **Phone.** A 3 dB rise counts only when the running level is at least 6 dB
   above the fan-off background. Otherwise the helper says to trust the tufts.
   FAIL if a buried reading is treated as a stall jump.
4. **Fields.** `card_open_frac` and `tuft_state` default empty and an old CSV
   without them still loads. FAIL if a blank field changes a stored CFM.

INCONCLUSIVE is not a pass. No CFD.
