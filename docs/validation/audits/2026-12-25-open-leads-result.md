# Result: open Gitea leads 63 and 96–109 (2026-12-25)

Judged against `docs/validation/audits/2026-12-25-open-leads-prereg.md`, committed
before the code.

Focused tests: `103 passed, 3 skipped`. The three skips are the real ENOLA reads,
which stay skipped while `FANSIM_ENOLA_DIR` is unset. Windows pytest then exited
with a native crash after the summary. The summary is the result.

| Lead | Result |
|---|---|
| 63 | Pass. Stamped 3-grid bar matches the locked checks. `fully_valid` is false on three grids. No CFD ladder was invented. `parse_cells` still requires three sizes. |
| 96 | Pass. User-path loader only. No download and no `data/enola/`. |
| 97 | Pass. `--constraints` defaults off. `-1e6` stays in the stored result. |
| 98 | Pass. 204 published baseline rows stored unchanged. Polars unchanged. |
| 99 | Pass. Warning bands for 120 mm are 4.8, 18 and 48 mm. No grid. |
| 100 | Pass. Helper returns nothing unless enabled. 1975 width is first power. |
| 101 | Pass. Default BEMT matches. Hub loss and Shen are opt-in. |
| 102 | Pass. Fixture holds text directions only. Noise score unchanged. |
| 103 | Pass. Synthetic fit recovers `k`. No purchase and no hardware run. |
| 104 | Pass. Helper is opt-in. Exponent 2. Default noise score unchanged. |
| 105 | Pass. Straight blade is 0 dB. `tonal.py` unchanged. Broadband deferred. |
| 106 | Pass for the local-path loader. PIV files were not downloaded. The 33 thrust rows were not invented. Structural check stays inconclusive. |
| 107 | Pass. Local-path comparison. No UIUC LSAT table in the repo. |
| 108 | Pass. Report is opt-in. BEMT thrust unchanged when the report is not requested. |
| 109 | Pass. Default print sheet unchanged. Finish guidance does not change `wall_roughness.py`. |
