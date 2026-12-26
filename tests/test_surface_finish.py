"""Finish guidance is opt-in and does not touch wall roughness."""

from pathlib import Path

from fansim.geometry.blade import BladeParams, RadialStation
from fansim.geometry.export import WatertightReport
from fansim.manufacturability.materials import material_ra_note
from fansim.manufacturability.print_export import print_readme, recommend_print_settings
from fansim.manufacturability.surface_finish import finish_section, ks_band_mm


def _sheet(**kwargs) -> str:
    params = BladeParams(
        stations=[RadialStation(0.0, 20.0, 30.0), RadialStation(1.0, 16.0, 20.0)]
    )
    report = WatertightReport(True, 8, 12, 1.0, 1, ((-60, -60, 0), (60, 60, 25)))
    balance = {
        "balanced": True,
        "even_spacing": True,
        "normalized_unbalance": 0.0,
        "counterweight_mr": 0.0,
        "counterweight_angle_deg": 0.0,
    }
    return print_readme(
        "t", params, "PETG", report, balance, recommend_print_settings("PETG"), None, **kwargs
    )


def test_default_sheet_has_no_finish_section():
    text = _sheet()
    assert "Surface finish" not in text
    assert finish_section(None) == []


def test_passed_finish_adds_guidance_before_balance():
    text = _sheet(surface_finish="sanded_400_coated")
    assert "sand 400" in text.lower() or "Sand with 400" in text
    assert text.index("Surface finish") < text.index("## Balance")
    assert "sanding alone" in text.lower() or "Sanding alone" in text


def test_ks_band_and_wall_module_untouched():
    lo, hi = ks_band_mm(10.0)
    assert lo == 0.01
    assert hi == 0.06
    text = Path("fansim/cfd/wall_roughness.py").read_text(encoding="utf-8")
    assert "surface_finish" not in text
    assert "PETG" in material_ra_note("PETG")
