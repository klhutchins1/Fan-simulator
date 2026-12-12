# Pre-registration: lead 91 cockpit tour (2026-12-11)

Ruling by Cursor, **before** the code. Gitea issue 29. The patch was not posted.
The driver.js 1.14.0 files are the MIT release (© Kamran Ahmed), vendored with
its licence. No CDN at runtime.
Source: http://192.168.1.13:3000/klhutchins/Fan-simulator/issues/29

## Change under test

A highlight-only first-run tour of the Fan tab. It does not click Assess,
Optimize, Export, Sweep or Randomize, and it does not change scores.

## Pass / fail (committed before the edit)

1. **Vendor.** `driver.js.iife.js`, `driver.css` and `LICENSE.driver.js` are
   present. The licence text is MIT and names Kamran Ahmed. FAIL if a CDN URL
   is in the tour script or if the licence file is missing.
2. **Highlight only.** The tour script sets `disableActiveInteraction: true`
   and `advanceOnClick: false`, and the file contains no `.click(`, no
   `dispatchEvent`, and no `trigger(`. FAIL otherwise.
3. **Memory.** The storage key is `fansim.tour_seen`. If storage throws, the
   tour does not auto-start. FAIL if another key is used.
4. **Targets.** The Fan tab source names `tour-preset`, `tour-fan-curve`,
   `tour-assess`, `tour-optimize` and `tour-export`. Button labels are
   unchanged. FAIL if a label string moves.

Visual placement is not part of this gate. INCONCLUSIVE is not a pass.
