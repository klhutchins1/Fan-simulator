"""Rotating-TE helper is opt-in. Exponent 2 is the default."""

from fansim.acoustics.rotating_te import (
    DEFAULT_EXPONENT,
    ROTATION_LIMIT,
    averaged_weight,
    classify_band,
    doppler_weight,
)


def test_default_exponent_and_limit():
    assert DEFAULT_EXPONENT == 2
    assert ROTATION_LIMIT == 10.0
    assert doppler_weight(1.2) == 1.2 ** 2


def test_disabled_returns_none():
    assert averaged_weight(0.03, 1.57) is None
    assert classify_band(2000.0, 0.03, 2000.0, 100.0) is None


def test_enabled_average_is_near_one_at_low_mach():
    weight = averaged_weight(0.033, 1.5708, enable=True)
    assert weight is not None
    assert abs(weight - 1.0) < 0.01


def test_rotation_limit():
    assert classify_band(5000.0, 0.01, 50.0, 10.0, enable=True) == "rotation_limited"


def test_noise_score_does_not_import_helper():
    text = open("fansim/propeller/noise.py", encoding="utf-8").read()
    assert "rotating_te" not in text
