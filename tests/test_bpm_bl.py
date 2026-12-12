"""Research lead #92: trailing-edge delta* input stage for a BPM noise term (opt-in, default unchanged).

No OpenFOAM / Docker / cadquery-built geometry is used; NeuralFoil tests skip when the extra is absent.
"""

from __future__ import annotations

import math

import pytest

from fansim.acoustics import bpm_bl as B
from fansim.propeller.neuralfoil_polars import neuralfoil_available, section_te_boundary_layer

needs_nf = pytest.mark.skipif(not neuralfoil_available(), reason="needs uv sync --extra neuralfoil")


def test_bpm_fit_branches_are_continuous():
    # RP-1218 angle scalings must join at their switch angles (guards constant typos)
    for tripped, a_sw in ((False, 7.5), (True, 5.0)):
        below = B.bpm_delta_star(1.0e6, a_sw - 1e-9, tripped)[1]
        above = B.bpm_delta_star(1.0e6, a_sw + 1e-9, tripped)[1]
        assert above == pytest.approx(below, rel=2e-3)
    for tripped in (False, True):
        below = B.bpm_delta_star(1.0e6, 12.5 - 1e-9, tripped)[1]
        above = B.bpm_delta_star(1.0e6, 12.5 + 1e-9, tripped)[1]
        assert above == pytest.approx(below, rel=5e-3)


def test_bpm_zero_alpha_hand_values():
    lr = math.log10(3.0e4)
    assert B.bpm_delta_star_zero_alpha(3.0e4) == pytest.approx(10 ** (3.0187 - 1.5397 * lr + 0.1059 * lr * lr))
    assert B.bpm_delta_star_zero_alpha(3.0e4, tripped=True) == pytest.approx(0.0601 * 3.0e4 ** -0.114)
    # zero alpha: pressure == suction == delta*_0
    dp, ds = B.bpm_delta_star(3.0e4, 0.0)
    assert dp == ds == pytest.approx(B.bpm_delta_star_zero_alpha(3.0e4))
    # scout log value (Re 30 000, alpha 4): suction 0.0331, pressure 0.0124 (untripped)
    dp4, ds4 = B.bpm_delta_star(3.0e4, 4.0)
    assert ds4 == pytest.approx(0.0331, abs=5e-4) and dp4 == pytest.approx(0.0124, abs=5e-4)


def test_default_source_is_bpm_and_unchanged(monkeypatch):
    monkeypatch.delenv(B.ENV_SOURCE, raising=False)
    assert B.delta_star_source() == "bpm_naca0012"
    r = B.te_delta_star(4.0, 0.04, 3.0e4, 0.1)
    dp, ds = B.bpm_delta_star(3.0e4, 4.0)
    assert (r.dstar_suction, r.dstar_pressure, r.source, r.fallback_reason) == (ds, dp, "bpm_naca0012", None)


def test_env_switch_and_bad_value(monkeypatch):
    monkeypatch.setenv(B.ENV_SOURCE, "neuralfoil")
    assert B.delta_star_source() == "neuralfoil"
    assert B.delta_star_source("bpm_naca0012") == "bpm_naca0012"   # explicit argument wins
    monkeypatch.setenv(B.ENV_SOURCE, "xfoil")
    with pytest.raises(ValueError):
        B.delta_star_source()


def test_falls_back_to_bpm_without_neuralfoil(monkeypatch):
    import fansim.propeller.neuralfoil_polars as P
    monkeypatch.setattr(P, "neuralfoil_available", lambda: False)
    r = B.te_delta_star(2.0, 0.04, 3.0e4, 0.1, source="neuralfoil")
    dp, ds = B.bpm_delta_star(3.0e4, 2.0)
    assert r.source == "bpm_naca0012" and r.requested == "neuralfoil"
    assert r.fallback_reason == "neuralfoil_not_installed"
    assert (r.dstar_suction, r.dstar_pressure) == (ds, dp)


def test_falls_back_on_low_confidence_and_failure(monkeypatch):
    import fansim.propeller.neuralfoil_polars as P
    monkeypatch.setattr(P, "neuralfoil_available", lambda: True)
    good = {"dstar_upper": 0.05, "dstar_lower": 0.01, "confidence": 0.3, "xtr_upper": 1.0}
    monkeypatch.setattr(P, "section_te_boundary_layer", lambda *a, **k: dict(good))
    r = B.te_delta_star(2.0, 0.04, 3.0e4, 0.1, source="neuralfoil", min_confidence=0.5)
    assert r.source == "bpm_naca0012" and r.fallback_reason.startswith("low_confidence")
    r2 = B.te_delta_star(2.0, 0.04, 3.0e4, 0.1, source="neuralfoil", min_confidence=0.2)
    assert r2.source == "neuralfoil" and r2.dstar_suction == 0.05 and r2.dstar_pressure == 0.01
    monkeypatch.setattr(P, "section_te_boundary_layer", lambda *a, **k: None)
    assert B.te_delta_star(2.0, 0.04, 3.0e4, 0.1, source="neuralfoil").fallback_reason == "neuralfoil_failed"


def test_negative_alpha_swaps_suction_and_pressure(monkeypatch):
    import fansim.propeller.neuralfoil_polars as P
    monkeypatch.setattr(P, "neuralfoil_available", lambda: True)
    monkeypatch.setattr(P, "section_te_boundary_layer", lambda *a, **k: {
        "dstar_upper": 0.05, "dstar_lower": 0.01, "confidence": 0.9, "xtr_upper": 1.0, "xtr_lower": 0.5})
    pos = B.te_delta_star(3.0, 0.04, 3.0e4, 0.1, source="neuralfoil")
    neg = B.te_delta_star(-3.0, 0.04, 3.0e4, 0.1, source="neuralfoil")
    assert (pos.dstar_suction, pos.dstar_pressure) == (0.05, 0.01)
    assert (neg.dstar_suction, neg.dstar_pressure) == (0.01, 0.05)


def test_shift_db_is_ten_log_ratio():
    a = B.TEDeltaStar(0.08, 0.01, "neuralfoil", "neuralfoil")
    b = B.TEDeltaStar(0.04, 0.02, "bpm_naca0012", "bpm_naca0012")
    s = B.delta_star_shift_db(a, b)
    assert s["suction_db"] == pytest.approx(10 * math.log10(2.0))
    assert s["pressure_db"] == pytest.approx(10 * math.log10(0.5))
    assert s["total_db"] == pytest.approx(10 * math.log10(0.09 / 0.06))


@needs_nf
def test_neuralfoil_te_bl_matches_scout_row_and_is_sane():
    # scout te_bl_demo.log: NACA 4406, Re 30 000, alpha 0, large model: d*s 0.0381, d*p 0.0063
    r = section_te_boundary_layer(0.0, 0.04, 3.0e4, 0.06, model_size="large")
    assert r is not None
    assert r["dstar_upper"] == pytest.approx(0.0381, rel=0.05)
    assert r["dstar_lower"] == pytest.approx(0.0063, rel=0.08)
    assert r["dstar_upper"] > r["dstar_lower"] > 0.0          # convex side thicker on a cambered section
    assert 0.0 <= r["confidence"] <= 1.0
    assert r["x_te_station"] == pytest.approx(0.984375)         # last NeuralFoil station is NOT x/c = 1


@needs_nf
def test_extrapolation_to_te_is_small_and_never_below_station():
    a = section_te_boundary_layer(2.0, 0.04, 3.0e4, 0.1)
    b = section_te_boundary_layer(2.0, 0.04, 3.0e4, 0.1, extrapolate_to_te=True)
    assert b["x_te_station"] == 1.0
    for k in ("dstar_upper", "dstar_lower"):
        assert b[k] >= a[k]
        assert 10 * math.log10(b[k] / a[k]) < 1.0               # a 1.6 % chord step: well under 1 dB


@needs_nf
def test_te_delta_star_neuralfoil_path_opt_in(monkeypatch):
    monkeypatch.delenv(B.ENV_SOURCE, raising=False)
    off = B.te_delta_star(2.0, 0.04, 3.0e4, 0.06)
    assert off.source == "bpm_naca0012"
    on = B.te_delta_star(2.0, 0.04, 3.0e4, 0.06, source="neuralfoil")
    assert on.source == "neuralfoil" and on.fallback_reason is None and on.confidence is not None
    monkeypatch.setenv(B.ENV_SOURCE, "neuralfoil")
    assert B.te_delta_star(2.0, 0.04, 3.0e4, 0.06).source == "neuralfoil"


def test_station_states_match_fan_bem_power():
    from fansim.fan_bem import RHO_AIR, operating_point
    from fansim.geometry.blade import BladeParams
    p = BladeParams()
    rpm, q = 2000.0, 0.02
    st = B.fan_station_states(p, rpm, q)
    assert len(st) == 20 and all(s["re"] > 0 and s["chord"] > 0 for s in st)
    area = math.pi * ((p.tip_radius / 1000.0) ** 2 - (p.hub_radius / 1000.0) ** 2)
    vx = q / area
    omega = rpm * 2 * math.pi / 60.0
    power = sum(RHO_AIR * vx * 2 * math.pi * s["r"] * s["dr"] * omega * s["r"] * s["vth"] for s in st)
    assert power == pytest.approx(operating_point(p, rpm, q).power_w, abs=0.011)
    # thickness is the real station thickness, not the BEM's 12 % default
    assert any(abs(s["thickness"] - 0.12) > 1e-3 for s in st)


def test_relative_level_default_matches_bpm_only(monkeypatch):
    from fansim.geometry.blade import BladeParams
    monkeypatch.delenv(B.ENV_SOURCE, raising=False)
    st = B.fan_station_states(BladeParams(), 2000.0, 0.02, n_elem=8)
    lv, tes = B.te_relative_level_db(st)
    assert all(t.source == "bpm_naca0012" for t in tes) and math.isfinite(lv)
    # doubling blade count adds 3.01 dB (incoherent sum)
    st2 = [dict(s, n_blades=2 * s["n_blades"]) for s in st]
    assert B.te_relative_level_db(st2)[0] - lv == pytest.approx(10 * math.log10(2.0))
