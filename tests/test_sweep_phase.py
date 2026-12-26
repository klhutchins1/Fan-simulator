"""Sweep-phase helper is opt-in. A straight blade cancels nothing."""

from fansim.geometry.blade import BladeParams, RadialStation
from fansim.acoustics.sweep_phase import cancellation_db


def _blade(lean_tip: float) -> BladeParams:
    return BladeParams(
        n_blades=9,
        hub_radius=21.5,
        tip_radius=54.5,
        stations=[
            RadialStation(0.0, 20.0, 30.0, lean_deg=0.0),
            RadialStation(1.0, 16.0, 20.0, lean_deg=lean_tip),
        ],
    )


def test_disabled_returns_none():
    assert cancellation_db(_blade(30.0)) is None


def test_straight_blade_is_zero_db():
    value = cancellation_db(_blade(0.0), enable=True)
    assert value is not None
    assert abs(value) < 1e-6


def test_swept_blade_cancels():
    straight = cancellation_db(_blade(0.0), enable=True)
    swept = cancellation_db(_blade(30.0), enable=True)
    assert swept < straight - 1.0


def test_tonal_defaults_unchanged():
    text = open("fansim/acoustics/tonal.py", encoding="utf-8").read()
    assert "sweep_phase" not in text
    frame = open("fansim/cfd/frame.py", encoding="utf-8").read()
    assert "sweep_phase" not in frame
