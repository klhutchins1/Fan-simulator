# Pre-registration: lead 95 optional Optuna dashboard (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 33. The patch was not posted.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/33

## Change under test

Optional viewer for `study.db`. It is not a default dependency. The cockpit
imports it only when the button is used. `--feasible-only` copies the database
and edits the copy.

## Pass / fail (committed before the edit)

1. **Defaults.** Host 127.0.0.1 and port 8081. `--dry-run` does not bind a
   socket. FAIL if the default host is not loopback or dry-run opens a port.
2. **Copy.** `--feasible-only` leaves the source file's sha256 unchanged and
   the copy has fewer trials when one trial is marked infeasible. FAIL if the
   source bytes change.
3. **Extra.** `optuna-dashboard` is an optional extra, not a required
   dependency. Importing `fansim.optimize.dashboard` does not import
   `optuna_dashboard`. FAIL if the package is required to import the helper.
4. **Off.** The cockpit switch defaults off. FAIL if Optimize's score path
   calls the dashboard.

INCONCLUSIVE is not a pass. The dashboard process is not started by the tests.
