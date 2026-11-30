"""Analytic tests for the opt-in Gurney flap (lead #77). No CFD, no cadquery install."""
from __future__ import annotations

import math
import sys
import types

import numpy as np
import pytest

# Light CAD stubs so fansim.geometry / fan_bem import without a cadquery install.
class _Any(types.ModuleType):
    def __getattr__(self, k):
        return _Any(k)

    def __call__(self, *a, **k):
        return _Any("x")


for _m in ("cadquery", "OCP", "trimesh", "pyvista", "vtk", "manifold3d"):
    sys.modules.setdefault(_m, _Any(_m))

from fansim.geometry.blade import BladeParams, RadialStation
from fansim.geometry.features import Features, apply_features, features_from_flat
from fansim.geometry.gurney import (
    CLA_PER_DEG,
    DEFAULT_ETA,
    DEFAULT_R_FROM,
    HIGH_STATIC_LOAD_PA,
    TRAUB_A0,
    TRAUB_A1,
    bem_efficiency_trusted,
    check_gurney_printability,
    gurney_allowed_for_search,
    gurney_is_on,
    min_gurney_height_mm,
    report_bem_efficiency,
    te_refine_cell_mm,
    traub_shift,
    wrap_polar_for_gurney,
)
from fansim.manufacturability.fdm_rules import (
    DEFAULT_NOZZLE_MM,
    check_printability,
)
from fansim.optimize.search_space import suggest_features
from fansim.geometry.config import load_blade_params
from fansim import fan_bem


STOCK_YAML = "config/problems/a12x25_reference.yaml"


def _stock() -> BladeParams:
    from pathlib import Path
    # tests run with cwd / PYTHONPATH at the repo root
    here = Path(__file__).resolve().parents[1]
    return load_blade_params(str(here / STOCK_YAML))


def test_defaults_keep_feature_off():
    f = Features()
    assert f.gurney_h_frac == 0.0
    assert not f.active
    assert not gurney_is_on(f)
    assert bem_efficiency_trusted(f)
    p = BladeParams()
    assert not gurney_is_on(p)
    ok, reason = check_gurney_printability(p, 0.6)
    assert ok and reason == ""


def test_active_when_gurney_on():
    f = Features(gurney_h_frac=0.025)
    assert f.active
    assert gurney_is_on(f)


def test_features_from_flat_roundtrip():
    f = features_from_flat({"gurney_h_frac": 0.025, "gurney_r_from": 0.5})
    assert f.gurney_h_frac == 0.025
    assert f.gurney_r_from == 0.5
    assert features_from_flat({}).gurney_h_frac == 0.0


def test_traub_shift_closed_form():
    dalpha, slope = traub_shift(0.0125, 0.5)
    s = math.sqrt(0.0125)
    assert dalpha == pytest.approx(math.radians(0.5 * (-TRAUB_A1) * s))
    assert slope == pytest.approx(1.0 / (1.0 + TRAUB_A0 * CLA_PER_DEG * 0.5 * s))
    assert traub_shift(0.0, 0.5) == (0.0, 1.0)
    assert traub_shift(0.025, 0.0) == (0.0, 1.0)


def test_wrap_polar_identity_when_off():
    def polar(alpha, camb, re=None, **kw):
        return 1.1, 0.02
    wrapped = wrap_polar_for_gurney(polar, Features())
    assert wrapped is polar


def test_wrap_polar_shifts_lift_without_assumed_drag():
    def polar(alpha, camb, re=None, **kw):
        return 0.8 + 5.0 * alpha, 0.02  # linear stand-in
    feat = Features(gurney_h_frac=0.025, gurney_eta=0.5)
    wrapped = wrap_polar_for_gurney(polar, feat)
    cl0, cd0 = polar(0.1, 0.04)
    cl, cd = wrapped(0.1, 0.04)
    dalpha, slope = traub_shift(0.025, 0.5)
    assert cl == pytest.approx((0.8 + 5.0 * (0.1 + dalpha)) * slope)
    assert cd == pytest.approx(0.02)  # production wrapper adds no drag


def test_bem_efficiency_gate_never_claims_a_gain():
    feat = Features(gurney_h_frac=0.025)
    shown, trusted = report_bem_efficiency(feat, 0.45, baseline_eta=0.40)
    assert trusted is False
    assert shown == 0.40  # clamped; no advertised gain
    shown2, trusted2 = report_bem_efficiency(feat, 0.35, baseline_eta=0.40)
    assert trusted2 is False
    assert shown2 == 0.35  # a drop may be shown
    raw, ok = report_bem_efficiency(Features(), 0.45, baseline_eta=0.40)
    assert ok is True and raw == 0.45


def test_printability_against_0p4_and_0p6_nozzle():
    stock = _stock()
    tip = stock.stations[-1].chord  # 33.709 mm
    # 1.25 % on the full span: tip 0.421 mm, root 0.234 mm — fails one 0.6 mm nozzle
    stock.features = Features(gurney_h_frac=0.0125, gurney_r_from=0.0, gurney_r_to=1.0)
    ok, reason = check_gurney_printability(stock, 0.6)
    assert not ok and "0.6" in reason
    # same lip vs the in-tree 0.4 mm default: root 0.234 mm still fails one width
    ok4, _ = check_gurney_printability(stock, 0.4)
    assert not ok4
    # 2.5 % on the default outer half-span: min height is at r_frac=0.5, ~0.62 mm
    # (outer 60 %, r_from=0.4, would be ~0.59 mm and would fail a 0.6 mm nozzle).
    stock.features = Features(gurney_h_frac=0.025, gurney_r_from=DEFAULT_R_FROM, gurney_r_to=1.0)
    h = min_gurney_height_mm(stock)
    assert 0.60 <= h < 0.75  # ~0.62 mm at r=0.5
    ok_outer_06, _ = check_gurney_printability(stock, 0.6)
    assert ok_outer_06, h
    # 2.5 % on the full span fails at the root on a 0.6 mm nozzle (0.47 mm)
    stock.features = Features(gurney_h_frac=0.025, gurney_r_from=0.0, gurney_r_to=1.0)
    ok_full, reason_full = check_gurney_printability(stock, 0.6)
    assert not ok_full
    # 4 % at the tip-only span clears two 0.6 mm widths (1.35 mm)
    stock.features = Features(gurney_h_frac=0.04, gurney_r_from=0.95, gurney_r_to=1.0)
    assert min_gurney_height_mm(stock) == pytest.approx(0.04 * tip, rel=1e-3)
    ok_tip, _ = check_gurney_printability(stock, 0.6)
    assert ok_tip
    # In-tree default nozzle is still 0.4 mm on eeb0e2d (lead #74 is a separate patch).
    assert DEFAULT_NOZZLE_MM == 0.4


def test_serration_conflict_is_a_hard_fail():
    p = _stock()
    p.features = Features(gurney_h_frac=0.025, serration_amp=0.05, serration_waves=8)
    ok, reason = check_gurney_printability(p, 0.4)
    assert not ok and "serration" in reason.lower()
    report = check_printability(p, nozzle_mm=0.4)
    assert not report.printable


def test_check_printability_passes_when_gurney_off():
    p = _stock()
    report = check_printability(p)  # default 0.4 mm nozzle, Stock walls are printable
    assert report.printable


def test_search_space_gated_to_high_static():
    assert gurney_allowed_for_search(preset="heatsink")
    assert gurney_allowed_for_search(preset="radiator")
    assert not gurney_allowed_for_search(preset="case")
    assert gurney_allowed_for_search(load_pa=HIGH_STATIC_LOAD_PA)
    assert not gurney_allowed_for_search(load_pa=8.0)
    assert not gurney_allowed_for_search()

    class _Trial:
        def suggest_float(self, name, lo, hi):
            return hi if name == "gurney_h_frac" else 0.0

        def suggest_int(self, name, lo, hi):
            return 0

    off = suggest_features(_Trial(), allow_gurney=False)
    assert off.gurney_h_frac == 0.0
    on = suggest_features(_Trial(), allow_gurney=True)
    assert on.gurney_h_frac == pytest.approx(0.03)


def test_apply_features_extends_pressure_side_at_te():
    feat = Features(gurney_h_frac=0.025, gurney_r_from=0.0, gurney_r_to=1.0)
    x = np.array([0.0, 0.99, 1.0, 0.99])
    a = np.zeros_like(x)
    b = np.array([0.2, 0.04, 0.0, -0.04])  # suction (+), then pressure (-)
    _, b2 = apply_features(x, a, b, r_frac=0.8, chord=40.0, feat=feat)
    w = (0.99 - 0.98) / 0.02
    assert b2[1] == pytest.approx(0.04)  # suction side untouched
    assert b2[3] == pytest.approx(-0.04 - 0.025 * 40.0 * w)
    # outside the flapped span, no change
    _, b3 = apply_features(x, a, b, r_frac=0.2, chord=40.0, feat=Features(
        gurney_h_frac=0.025, gurney_r_from=0.5, gurney_r_to=1.0))
    assert np.allclose(b3, b)


def test_te_refine_hint_is_in_the_0p1_0p2_mm_band():
    assert te_refine_cell_mm(0.0) == 0.0
    assert te_refine_cell_mm(0.84) == pytest.approx(0.20)  # 0.25*0.84=0.21 -> cap 0.20
    assert te_refine_cell_mm(0.42) == pytest.approx(max(0.10, 0.25 * 0.42))
    assert 0.10 <= te_refine_cell_mm(0.50) <= 0.20


def test_default_bem_numbers_unchanged_with_flap_off(monkeypatch):
    p = _stock()
    q40 = 40 / fan_bem.CFM_PER_M3S
    a = fan_bem.operating_point(p, 2000, q40)
    # wrap is a no-op; a second call matches
    b = fan_bem.operating_point(p, 2000, q40)
    assert a.dp_static_pa == b.dp_static_pa
    assert a.efficiency == b.efficiency
    # The eeb0e2d snapshot (14.11 Pa / 0.396) is not this master's Euler number.
    # The flap-off path must still match a polar that was never wrapped.
    import fansim.geometry.gurney as gurney
    monkeypatch.setattr(gurney, "wrap_polar_for_gurney", lambda polar, *_a, **_k: polar)
    bare = fan_bem.operating_point(p, 2000, q40)
    assert a.dp_static_pa == bare.dp_static_pa
    assert a.efficiency == bare.efficiency


def test_euler_bem_does_not_get_to_claim_an_eta_gain():
    p = _stock()
    q40 = 40 / fan_bem.CFM_PER_M3S
    base = fan_bem.operating_point(p, 2000, q40)
    p.features = Features(gurney_h_frac=0.025, gurney_eta=0.5)
    flapped = fan_bem.operating_point(p, 2000, q40)
    # Pressure may rise (ranking only). Efficiency may also rise in the default
    # Euler model — that is the known sign/accounting issue, and the gate
    # must refuse to advertise it.
    assert flapped.dp_static_pa > base.dp_static_pa
    shown, trusted = report_bem_efficiency(p, flapped.efficiency, baseline_eta=base.efficiency)
    assert trusted is False
    assert shown <= base.efficiency


def test_axial_force_model_drops_efficiency_when_drag_is_added():
    """Characterise the Euler sign bug vs the existing axial_force opt-in.

    Not a change to the default Euler model (that would move validated numbers).
    Adding an unsourced kd*h/c drag term *raises* Euler pressure and eta, and
    *lowers* both under pressure_model='axial_force'.
    """
    p = _stock()
    q40 = 40 / fan_bem.CFM_PER_M3S
    table = fan_bem._table_polar
    stall = fan_bem._cl_cd_post_stall
    hc, eta, kd = 0.025, 0.5, 0.5
    dalpha, slope = traub_shift(hc, eta)

    def _shift(orig):
        def lift_only(alpha, camb, re):
            cl, cd = orig(alpha + dalpha, camb, re)
            return cl * slope, cd

        def lift_and_drag(alpha, camb, re):
            cl, cd = orig(alpha + dalpha, camb, re)
            return cl * slope, cd + kd * hc

        return lift_only, lift_and_drag

    table_only, table_drag = _shift(table)
    stall_only, stall_drag = _shift(stall)
    fan_bem._table_polar = table_only
    fan_bem._cl_cd_post_stall = stall_only
    eu0 = fan_bem.operating_point(p, 2000, q40, pressure_model="euler")
    ax0 = fan_bem.operating_point(p, 2000, q40, pressure_model="axial_force")
    fan_bem._table_polar = table_drag
    fan_bem._cl_cd_post_stall = stall_drag
    eu1 = fan_bem.operating_point(p, 2000, q40, pressure_model="euler")
    ax1 = fan_bem.operating_point(p, 2000, q40, pressure_model="axial_force")
    fan_bem._table_polar = table
    fan_bem._cl_cd_post_stall = stall
    assert eu1.dp_static_pa > eu0.dp_static_pa
    assert eu1.efficiency >= eu0.efficiency
    assert ax1.dp_static_pa < ax0.dp_static_pa
    assert ax1.efficiency < ax0.efficiency
