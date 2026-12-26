"""Untwist report is opt-in and does not change BEMT."""

from fansim.geometry.blade import BladeParams, RadialStation
from fansim.prop_spec import get_prop_spec
from fansim.propeller import prop_blade_params
from fansim.propeller.bemt import analyze
from fansim.structural.untwist import centrifugal_untwist, shear_modulus_pa, with_untwist


def _fan() -> BladeParams:
    return BladeParams(
        n_blades=9,
        hub_radius=21.5,
        tip_radius=54.5,
        stations=[
            RadialStation(0.0, 22.0, 35.0, thickness=0.08),
            RadialStation(1.0, 16.0, 22.0, thickness=0.08),
        ],
    )


def test_petg_shear_uses_assumed_poisson():
    # 2.1 GPa * 0.70 / (2 * 1.38) = 0.533 GPa
    assert abs(shear_modulus_pa("PETG") / 1e9 - 0.533) < 0.01


def test_stock_fan_untwist_is_small():
    from fansim.geometry.config import load_blade_params

    params = load_blade_params("config/problems/a12x25_reference.yaml")
    report = centrifugal_untwist(params, 2000.0)
    assert report.tip_untwist_deg < 0.0
    assert abs(report.tip_untwist_deg) < 1.0
    assert report.warning is None


def test_materials_file_has_no_poisson_ratio():
    text = open("fansim/manufacturability/materials.py", encoding="utf-8").read().lower()
    assert "poisson" not in text


def test_bemt_unchanged_when_report_is_not_requested():
    prop = prop_blade_params(get_prop_spec("fpv_5inch"))
    before = analyze(prop, rpm=15000).thrust_n
    with_untwist(prop, 15000.0)
    after = analyze(prop, rpm=15000).thrust_n
    assert before == after


def test_large_angle_is_indicative():
    report = centrifugal_untwist(prop_blade_params(get_prop_spec("fpv_5inch")), 30000.0)
    if abs(report.tip_untwist_deg) > 5.0:
        assert report.indicative_only is True
        assert report.warning
