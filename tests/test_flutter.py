"""Tests for the cantilever first-bending vs strut-order Campbell gate."""

from __future__ import annotations

import math

import pytest

from fansim.geometry.blade import BladeParams, RadialStation
from fansim.structural.flutter import (
    first_bending_hz,
    flutter_report,
    campbell_crossings,
    crossing_rpm,
    max_blades_for_margin,
    resonance_user_message,
    DEFAULT_N_STRUTS,
    DEFAULT_RPM_LO,
    DEFAULT_RPM_HI,
)


def _stock(thickness_scale: float = 1.0, n_blades: int = 9) -> BladeParams:
    """a12x25_reference.yaml hub/tip + mid station (closest to r_frac=0.5)."""
    p = BladeParams()
    p.section_family = "plate"  # a12x25_reference.yaml is plate: K_A = K_I = 1
    p.n_blades = n_blades
    p.hub_radius = 21.5
    p.tip_radius = 54.5
    p.rpm = 2000.0
    p.stations = [
        RadialStation(r_frac=0.0, chord=18.7018, stagger_deg=23.5154, thickness=0.1321),
        RadialStation(r_frac=0.5329, chord=25.4399, stagger_deg=31.1959,
                      thickness=0.0985 * thickness_scale),
        RadialStation(r_frac=1.0, chord=33.709, stagger_deg=22.4624, thickness=0.0733),
    ]
    return p


def test_default_petg_is_clear_of_bpf():
    p = BladeParams()
    p.section_family = "plate"
    r = flutter_report(p)
    assert r.bpf_ok
    assert r.f1_hz > 1.2 * r.bpf_hz
    # Default 3-station mid is a wide plate; 12x may sit in the PWM window as a watch.
    assert r.ok is True


def test_default_naca_blade_fails_strong_strut_order():
    # #123: NACA K_A/K_I lower f1 to ~259 Hz; 8x (strong, S=4 x 2) lands at ~1946 rpm in the window.
    r = flutter_report(BladeParams())
    assert r.f1_hz < 300.0
    assert r.ok is False
    strong = [c for c in r.crossings if c.severity == "strong" and c.in_window]
    assert any(c.engine_order == 8 for c in strong)


def test_tpu_high_rpm_can_fail():
    p = BladeParams()
    p.rpm = 30000.0
    r = flutter_report(p, material="TPU")
    assert r.ok is False
    assert r.campbell_ok is False
    reason = r.reason.lower()
    assert "vibration" in reason
    assert "strut" in reason or "engine order" in reason
    assert "drop blades" not in reason
    assert "fewer blades" not in reason


def test_resonance_message_is_frame_side_only():
    msg = resonance_user_message(
        f1_hz=384.0, bpf_hz=333.0, margin=1.15, min_margin=1.2,
        material="PETG", n_blades=10, rpm=2000.0,
    )
    assert "frame" in msg.lower() or "strut" in msg.lower()
    assert "drop Blades" not in msg
    assert max_blades_for_margin(384.0, 2000.0) == 9


def test_f1_scales_with_sqrt_modulus():
    p = BladeParams()
    petg = first_bending_hz(p, "PETG")
    tpu = first_bending_hz(p, "TPU")
    assert petg / tpu == pytest.approx(math.sqrt(2.1 / 0.02), rel=0.05)


def test_stock_petg_12x_is_a_watch_not_a_reject():
    r = flutter_report(_stock(1.0, 9), "PETG")
    assert r.f1_hz == pytest.approx(399.91, rel=1e-3)
    assert r.bpf_ok
    assert r.margin == pytest.approx(1.333, rel=1e-3)
    assert r.ok is True
    assert r.campbell_ok is True
    assert r.campbell_watch is True
    twelves = [c for c in r.crossings if c.engine_order == 12 and c.in_window]
    assert len(twelves) == 1
    # K=0 default: 60*f1/12 ≈ 2000 rpm (design / PWM ceiling), a 3S watch.
    assert twelves[0].rpm == pytest.approx(1999.5, abs=1.0)
    assert twelves[0].severity == "watch"
    assert "watch" in r.reason.lower()
    assert "drop blades" not in r.reason.lower()
    assert "12x" in r.reason.lower() or "12×" in r.reason


def test_blade_count_flips_bpf_but_not_campbell():
    thin = 0.75
    r9 = flutter_report(_stock(thin, 9), "PETG")
    r5 = flutter_report(_stock(thin, 5), "PETG")
    assert r9.f1_hz == pytest.approx(r5.f1_hz, rel=1e-9)
    assert r9.f1_hz == pytest.approx(299.93, rel=1e-3)
    # Old gate: 9 blades fail (1.00x), 5 blades pass (1.80x). Same blade.
    assert r9.bpf_ok is False
    assert r5.bpf_ok is True
    assert r9.margin == pytest.approx(1.00, abs=0.01)
    assert r5.margin == pytest.approx(1.80, abs=0.01)
    # Real exposure is a 12x watch near 1500 rpm, not a strong 4x/8x fail.
    assert r9.ok is True and r5.ok is True
    assert r9.campbell_watch and r5.campbell_watch
    for r in (r9, r5):
        cx = [c for c in r.crossings if c.engine_order == 12 and c.in_window]
        assert len(cx) == 1
        assert cx[0].rpm == pytest.approx(1500.0, abs=1.0)
        assert "drop blades" not in r.reason.lower()


def test_half_thickness_petg_fails_on_8x_regardless_of_blade_count():
    r9 = flutter_report(_stock(0.5, 9), "PETG")
    r5 = flutter_report(_stock(0.5, 5), "PETG")
    for r in (r9, r5):
        assert r.ok is False
        assert r.campbell_ok is False
        eights = [c for c in r.crossings if c.engine_order == 8 and c.at_or_below_hi]
        assert len(eights) == 1
        assert eights[0].rpm == pytest.approx(1500.0, abs=1.0)
        assert eights[0].severity == "strong"
        assert "8x" in r.reason.lower() or "8×" in r.reason
        assert "drop blades" not in r.reason.lower()


def test_campbell_crossings_independent_of_blade_count():
    f1 = 299.93
    a = campbell_crossings(f1)
    b = campbell_crossings(f1)  # no n_blades argument
    assert [(c.engine_order, round(c.rpm)) for c in a if c.in_window] == [
        (12, 1500)
    ]
    assert [c.engine_order for c in b if c.in_window] == [12]
    # crossing_rpm closed form (K=0)
    assert crossing_rpm(399.91, 12) == pytest.approx(60.0 * 399.91 / 12.0, rel=1e-9)


def test_tpu_strong_order_below_idle_is_still_a_risk():
    # Very soft blades cross 4x/8x below the 450 rpm PWM floor; that is still a
    # strong-order hit (already traversed on the way up, or always supercritical).
    r = flutter_report(BladeParams(), "TPU")
    assert r.ok is False
    strong = [c for c in r.crossings if c.severity == "strong" and c.at_or_below_hi]
    assert strong
    assert any(c.engine_order == 4 for c in strong)
