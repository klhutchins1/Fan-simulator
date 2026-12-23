"""Export the two STLs for Kimball's first print night.

1. Stock v3 — print session 1 article B (T1–T6 vs genuine Noctua).
2. t9002 — extra CFD-scored 7-blade NACA (scored_free 56.6 vs Stock 49.6). Not T1–T6.

Same path as the cockpit: Fit hub + Fit frame, issue a print-id, engrave, sidecars.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fansim.cockpit.fan_export import do_export, staged_export_path
from fansim.cockpit.paths import exports_dir
from fansim.cockpit.placement import prepare_export_flat
from fansim.fan_spec import get_fan_spec
from fansim.geometry.features import Features, features_from_flat
from fansim.manufacturability.print_id import export_stem, issue_print_id
from fansim.optimize.search_space import blade_from_flat, stock_blade_flat


ROOT = Path(__file__).resolve().parents[1]
CFD_CSV = ROOT / "handoff" / "2026-10-09_to-qa-2" / "cfd_designs.csv"


def _load_cfd_row(design_id: str) -> dict:
    with CFD_CSV.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["design_id"] == design_id:
                return row
    raise SystemExit(f"design {design_id!r} not in {CFD_CSV}")


def _export_one(
    *,
    spec,
    flat: dict,
    features: Features,
    base: str,
    banner: str,
    design_id: str,
    session_tag: str,
) -> dict:
    fitted, changes = prepare_export_flat(flat, spec, fit_frame=True, features=features, fit_hub=True)
    params = blade_from_flat(fitted, features)
    print_id = issue_print_id()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = exports_dir()
    dest.mkdir(exist_ok=True)
    final = dest / f"{export_stem(print_id, base, stamp)}.stl"
    print(f"exporting {design_id} as {final.name} …", flush=True)
    summary = do_export(
        params,
        staged_export_path(final),
        spec,
        print_id=print_id,
        design_id=design_id,
        publish_dir=final.parent,
    )
    md = final.with_suffix(".md")
    if md.is_file() and banner:
        md.write_text(banner.rstrip() + "\n\n" + md.read_text(encoding="utf-8"), encoding="utf-8")
    note = dest / f"{final.stem}_SESSION.txt"
    note.write_text(
        f"{banner}\nprint_id={print_id}\ndesign_id={design_id}\n"
        f"session={session_tag}\nfit_changes={changes}\nsummary={summary}\n",
        encoding="utf-8",
    )
    print(
        f"  print_id={print_id} ok={summary.get('ok')} "
        f"mount_fits={summary.get('mount_fits')} gauge={summary.get('gauge')}",
        flush=True,
    )
    return {"print_id": print_id, "stl": str(final), "summary": summary, "base": base}


def main() -> int:
    spec = get_fan_spec("a12x25")
    if spec.motor_mount is None:
        print("ERROR: a12x25 has no MotorMount")
        return 2

    stock = _export_one(
        spec=spec,
        flat=dict(stock_blade_flat("a12x25")),
        features=Features(),
        base="a12x25_stock_reference",
        design_id="a12x25_stock_v3",
        session_tag="print-session-1-article-B",
        banner=(
            "**Print session 1 article B (T1–T6).** This is the printed Stock v3 reference.\n"
            "Judge fit, weight, ID, tach vs phone, and 12 V rpm against the genuine Noctua (article A).\n"
            "Pre-registration: `docs/validation/audits/2026-11-09-first-print-tach-phone-prereg.md`."
        ),
    )

    row = _load_cfd_row("t9002")
    flat = json.loads(row["flat"])
    extra = _export_one(
        spec=spec,
        flat=flat,
        features=features_from_flat(flat),
        base="t9002_cfd_extra",
        design_id="t9002",
        session_tag="print-session-1-EXTRA-not-T1-T6",
        banner=(
            "**NOT T1–T6.** Extra CFD-scored impeller (t9002, 7-blade NACA, scored_free 56.6 vs Stock 49.6).\n"
            "Practice print for the tachometer and ID. Do not use this part for the session-1 pass/fail table.\n"
            "CFD numbers are from `handoff/2026-10-09_to-qa-2/cfd_designs.csv`; this is not a validated claim."
        ),
    )

    index = exports_dir() / "PRINT_SESSION_1.txt"
    index.write_text(
        "Print session 1 — two STLs\n\n"
        f"ARTICLE B (T1–T6): {stock['print_id']}\n  {stock['stl']}\n\n"
        f"EXTRA not T1–T6 (t9002): {extra['print_id']}\n  {extra['stl']}\n",
        encoding="utf-8",
    )
    print(index.read_text(encoding="utf-8"))
    ok = bool(stock["summary"].get("ok") and extra["summary"].get("ok"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
