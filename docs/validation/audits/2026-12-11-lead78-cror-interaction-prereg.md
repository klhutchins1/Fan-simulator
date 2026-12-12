# Pre-registration: lead 78 CROR interaction tones (2026-12-11)

Ruling by Cursor, **before** applying Gitea issue 16 (research lead #78).
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/16
The issue's box-local prereg is not a commit in this repo. Patch base was `eeb0e2d`; this rule is for current master.

## Change under test

Opt-in warning for counter-rotating blade-count pairs. Default 7/9 stays allowed. `estimate_cror_noise` keeps today's `rel_dba` (own-rotor sum only). The interaction verdict and `penalty_db` are stamped beside it and are not added into `rel_dba`. `avoid_loud_interaction_pairs` defaults off. `CrorParams.rear_rpm_ratio` defaults to 1.0, so both dual-MRF omega values stay as they are.

## Pass / fail (committed before the edit)

The checks in `tests/test_cror_interaction.py` from the issue patch:

1. **Cut-on zeros.** `first_jp_zero(1)` is about 1.84118 and `first_jp_zero(2)` is about 3.05424. FAIL otherwise.
2. **Default 7/9.** Verdict `quiet`, min |m| = 2, worst radiation about 0.136. Not a loud pair. FAIL if 7/9 is rejected.
3. **Equal counts.** 6/6, 7/7, 8/8 and 9/9 are `loud`, min |m| = 0, and the (1,1) tone is m = 0 and cut-on. FAIL otherwise.
4. **5/10 and 6/11.** Both are `loud`. 5/10 has an m = 0 tone at (2,1). 6/11 has a low-order |m| = 1 tone at (2,1). FAIL if either is quiet.
5. **5/7, 5/8 and 7/5.** Verdict `watch`, not `loud`. min |m| = 1, worst radiation about 0.57, and every |m| ≤ 1 tone has n1·n2 ≥ 3. FAIL if they are rejected as loud.
6. **Quiet pairs.** 7/10, 8/11 and 7/11 are `quiet` with min |m| ≥ 3. FAIL otherwise.
7. **Formulas.** 7/7 at 3900 rpm, (1,1): 910 Hz, m = 0. 5/7 (3,2): m = 1, 1885 Hz. FAIL otherwise.
8. **Penalty stamp.** Quiet 7/9 penalty_db < 0.2 and below the 7/7 penalty. FAIL if the quiet default is scored like an equal-count pair.

FAIL if `rel_dba` starts including `interaction_penalty_db`, or if a default `dual_mrf_dict` / `cfd_dual_mrf_dict` changes omega because `rear_rpm_ratio` is not 1.

INCONCLUSIVE is not a pass. No CFD. The ranking is not a measured dB delta.
