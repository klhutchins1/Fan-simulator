"""Opt-in Re-scaled BEM friction (lead #65). Defaults must stay unchanged."""

from __future__ import annotations

import pytest

from fansim.fan_bem import pq_curve
from fansim.geometry.config import load_blade_params
from fansim.optimize.pwm_table import A12X25_PWM
from fansim.physics.re_friction import noctua_lna_fan_law_ratios


def _stock():
    return load_blade_params("config/problems/a12x25_reference.yaml")


def test_noctua_lna_fan_law_ratio():
    """Published 2000 rpm vs L.N.A. figures, fan laws only (noctua.at, 2026-11-21)."""
    q_r, p_r = noctua_lna_fan_law_ratios()
    # 49.73/51.0765 ≈ 0.9736, 1.65/1.69065 ≈ 0.9760
    assert q_r == pytest.approx(0.97364, abs=5e-5)
    assert p_r == pytest.approx(0.97596, abs=5e-5)


def test_re_friction_default_off_is_bit_identical():
    p = _stock()
    a = pq_curve(p, 1700.0)
    b = pq_curve(p, 1700.0, re_friction=False)
    assert a == b


def test_re_friction_pin_stock_2000_sea_unchanged():
    p = _stock()
    off = pq_curve(p, 2000.0)
    on = pq_curve(p, 2000.0, re_friction=True)
    assert on.free_delivery_cfm == pytest.approx(off.free_delivery_cfm, abs=1e-9)
    assert on.shutoff_dp_pa == pytest.approx(off.shutoff_dp_pa, abs=1e-9)


def test_re_friction_lna_worse_than_fan_law():
    """At 1700 rpm the opt-in helper is slightly worse than the fan laws (default is slightly better)."""
    p = _stock()
    c0 = pq_curve(p, 2000.0, re_friction=True)
    c1 = pq_curve(p, 1700.0, re_friction=True)
    lam = 1700.0 / 2000.0
    ratio = c1.free_delivery_cfm / (c0.free_delivery_cfm * lam)
    default = pq_curve(p, 1700.0, re_friction=False)
    default_ratio = default.free_delivery_cfm / (pq_curve(p, 2000.0).free_delivery_cfm * lam)
    assert default_ratio == pytest.approx(1.001, abs=0.002)
    # Schlichting default: ~0.990. Band stays above the datasheet 0.974 (BEM only
    # scales the K_FRICTION bucket) and below 1.0 (sign is now correct).
    assert 0.985 <= ratio <= 0.995
    # Closer to Noctua than the uncorrected BEM, not past it.
    noctua, _ = noctua_lna_fan_law_ratios()
    assert abs(ratio - noctua) < abs(default_ratio - noctua)


def test_re_friction_does_not_repair_shutoff():
    """The friction term vanishes as Q→0; shut-off still rises above the fan laws at low rpm."""
    p = _stock()
    rpm = A12X25_PWM.rpm_at_duty(25)  # 837.5
    c0 = pq_curve(p, 2000.0, re_friction=True)
    c1 = pq_curve(p, rpm, re_friction=True)
    lam = rpm / 2000.0
    shut_ratio = c1.shutoff_dp_pa / (c0.shutoff_dp_pa * lam * lam)
    assert shut_ratio == pytest.approx(1.065, abs=0.02)
