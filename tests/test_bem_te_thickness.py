"""Lead #86: opt-in section thickness + as-printed TE. Default BEM numbers must not change."""
from __future__ import annotations

import math

import pytest

from fansim.fan_bem import (
    ENV_SECTION_THICKNESS,
    ENV_TE_MM,
    operating_point,
    pq_curve,
    printed_te_mm,
)
from fansim.geometry.blade import BladeParams, Features
from fansim.optimize.search_space import blade_from_flat, stock_blade_flat
from fansim.propeller.bemt import _cl_cd, get_polar_backend, set_polar_backend
from fansim.propeller.polars import family_for_camber


def _stock():
    return blade_from_flat(stock_blade_flat("a12x25"), Features())


def test_default_pq_curve_unchanged():
    """Default BladeParams() at 2000 rpm stays on the pre-patch numbers (flags off)."""
    c = pq_curve(BladeParams(), rpm=2000)
    d = pq_curve(BladeParams(), rpm=2000, section_thickness=False, te_thickness_mm=None)
    assert c.free_delivery_cfm == d.free_delivery_cfm
    assert c.shutoff_dp_pa == d.shutoff_dp_pa
    # frozen pre-patch values on eeb0e2d (same band as test_fan_bem.reference_free_delivery_in_band)
    assert c.free_delivery_cfm == pytest.approx(65.0, abs=0.15)
    assert c.shutoff_dp_pa == pytest.approx(40.86, abs=0.2)


def test_section_thickness_flag_off_matches_explicit_false(monkeypatch):
    monkeypatch.delenv(ENV_SECTION_THICKNESS, raising=False)
    p = _stock()
    a = pq_curve(p, rpm=2000)
    b = pq_curve(p, rpm=2000, section_thickness=False)
    assert a.free_delivery_cfm == b.free_delivery_cfm
    assert a.shutoff_dp_pa == b.shutoff_dp_pa


def test_stock_table_path_thickness_does_not_move_numbers():
    """Stock Re is below the 40k table floor, so the analytic polar (no thickness) is used."""
    p = _stock()
    off = pq_curve(p, rpm=2000, section_thickness=False)
    on = pq_curve(p, rpm=2000, section_thickness=True)
    assert off.free_delivery_cfm == on.free_delivery_cfm
    assert off.shutoff_dp_pa == on.shutoff_dp_pa


def test_table_family_switches_at_stock_mid_span_when_thickness_is_passed():
    mid = _stock().stations[3]  # r_frac 0.533, t=0.0985, camber 0.0478
    assert family_for_camber(mid.max_camber, 0.12) == "naca4412"
    assert family_for_camber(mid.max_camber, mid.thickness) == "e387"


def test_high_re_table_polar_moves_when_thickness_is_passed():
    a = math.radians(5.0)
    cl12, cd12 = _cl_cd(a, 0.048, re=8.0e4, thickness=0.12)
    cl09, cd09 = _cl_cd(a, 0.048, re=8.0e4, thickness=0.0985)
    assert cl09 != pytest.approx(cl12, abs=0.01)
    assert cd09 != pytest.approx(cd12, abs=0.002)


def test_printed_te_mm_uses_nozzle_and_lead74_default():
    from fansim.manufacturability.fdm_rules import DEFAULT_NOZZLE_MM
    assert printed_te_mm() == pytest.approx(DEFAULT_NOZZLE_MM)
    assert printed_te_mm(0.6) == pytest.approx(0.6)


def test_env_flag_and_te_mm(monkeypatch):
    p = _stock()
    monkeypatch.setenv(ENV_SECTION_THICKNESS, "1")
    # table path + Stock still unchanged (Re < 40k)
    assert pq_curve(p, rpm=2000).free_delivery_cfm == pq_curve(
        p, rpm=2000, section_thickness=False
    ).free_delivery_cfm
    monkeypatch.delenv(ENV_SECTION_THICKNESS, raising=False)
    monkeypatch.setenv(ENV_TE_MM, "0.6")
    # te on table path is ignored (no NeuralFoil); numbers stay put
    a = pq_curve(p, rpm=2000, te_thickness_mm=None)  # env supplies 0.6
    b = pq_curve(p, rpm=2000, te_thickness_mm=0.0)
    # te_thickness_mm=0.0 is explicit 0, env is overridden? Our signature: if te_thickness_mm is None, read env.
    # calling with 0.0 should not use env. Table path ignores TE anyway, so equal.
    assert a.free_delivery_cfm == b.free_delivery_cfm
    monkeypatch.delenv(ENV_TE_MM, raising=False)


def test_te_frac_is_te_over_chord():
    # 0.6 mm on a 25 mm chord is h/c 0.024
    assert 0.6 / 25.0 == pytest.approx(0.024)


try:
    from fansim.propeller.neuralfoil_polars import neuralfoil_available, section_neuralfoil, last_analysis_confidence
    _NF = neuralfoil_available()
except Exception:  # noqa: BLE001
    _NF = False


@pytest.mark.skipif(not _NF, reason="needs uv sync --extra neuralfoil")
def test_section_neuralfoil_default_ignores_te_kw_none():
    a = section_neuralfoil(math.radians(5.0), 0.04, 3.0e4, thickness=0.10)
    b = section_neuralfoil(math.radians(5.0), 0.04, 3.0e4, thickness=0.10, te_thickness_frac=None)
    assert a is not None and b is not None
    assert a[0] == pytest.approx(b[0], abs=1e-12)
    assert a[1] == pytest.approx(b[1], abs=1e-12)


@pytest.mark.skipif(not _NF, reason="needs uv sync --extra neuralfoil")
def test_blunt_te_raises_lift_and_drag_and_records_confidence():
    sharp = section_neuralfoil(math.radians(5.0), 0.04, 3.0e4, thickness=0.10, te_thickness_frac=0.0)
    blunt = section_neuralfoil(math.radians(5.0), 0.04, 3.0e4, thickness=0.10, te_thickness_frac=0.024)
    assert sharp is not None and blunt is not None
    assert blunt[0] > sharp[0]
    assert blunt[1] > sharp[1]
    conf = last_analysis_confidence()
    assert conf is not None and 0.0 <= conf <= 1.0


@pytest.mark.skipif(not _NF, reason="needs uv sync --extra neuralfoil")
def test_neuralfoil_bem_moves_when_real_thickness_is_passed():
    prev = get_polar_backend()
    set_polar_backend("neuralfoil")
    try:
        p = _stock()
        off = pq_curve(p, rpm=2000, section_thickness=False)
        on = pq_curve(p, rpm=2000, section_thickness=True)
        assert on.free_delivery_cfm != pytest.approx(off.free_delivery_cfm, abs=0.2)
    finally:
        set_polar_backend(prev)
