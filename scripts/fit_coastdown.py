"""Fit a coast-down log. Does not talk to hardware.

Usage:
    python scripts/fit_coastdown.py edges.csv --inertia 4.37e-5 [--linear-term]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fansim.validation.coastdown import fit_coast, omega_from_edges


def main() -> int:
    parser = argparse.ArgumentParser(description="Fit coast-down shaft power from tach edge times")
    parser.add_argument("csv_path")
    parser.add_argument("--inertia", type=float, required=True)
    parser.add_argument("--linear-term", action="store_true")
    parser.add_argument("--store-design", default=None, help="write validation/measurements/<id>.coastdown.json")
    args = parser.parse_args()
    with open(args.csv_path, newline="", encoding="utf-8") as handle:
        times = [float(row["t_s"]) for row in csv.DictReader(handle)]
    t, omega = omega_from_edges(times)
    fit = fit_coast(t, omega, args.inertia, linear_term=args.linear_term)
    print(json.dumps(fit, indent=2))
    if args.store_design:
        out = Path("validation/measurements") / f"{args.store_design}.coastdown.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(fit, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
