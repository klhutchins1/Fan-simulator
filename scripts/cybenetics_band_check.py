"""Print the Cybenetics k=2 inside/outside table (no CFD, no OpenFOAM).

Opt-in. Does not change default validation pass/fail. Typical use:

    FANSIM_CYBENETICS_BAND=1 PYTHONPATH=. python scripts/cybenetics_band_check.py

Without the flag the script still prints, so a deliberate run is enough;
the flag exists so other tools can detect the opt-in.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validation.cybenetics_uncertainty import (  # noqa: E402
    format_inside_band_report,
)


def main() -> int:
    print(format_inside_band_report())
    print("Lab-only band (default). Combined with wall-resolved GCI_fine "
          "6.2 % of 48.4 CFM:")
    print(format_inside_band_report(u_extra=0.062 * 48.4))
    print("Default Noctua ±10 % / ±5 Pa gates are unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
