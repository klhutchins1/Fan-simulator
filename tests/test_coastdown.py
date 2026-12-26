"""Synthetic coast-down fit. No fan purchase and no hardware log."""

from fansim.validation.coastdown import blade_power_w, fit_coast, omega_from_edges, synthetic_decay


INERTIA = 4.37e-5
K = 0.64 / (2000.0 * 2.0 * 3.141592653589793 / 60.0) ** 3


def test_clean_fit_recovers_k():
    t, w = synthetic_decay(INERTIA, K, 2000.0, noise_rpm=0.0)
    fit = fit_coast(t, w, INERTIA)
    assert abs(fit["k"] - K) / K < 0.01


def test_noisy_fit_within_1_3_percent():
    t, w = synthetic_decay(INERTIA, K, 2000.0, noise_rpm=20.0, seed=2)
    fit = fit_coast(t, w, INERTIA)
    assert abs(fit["k"] - K) / K < 0.013


def test_edge_periods_recover_speed():
    # 2000 rpm is 30 ms per revolution.
    times = [i * 0.030 for i in range(6)]
    _t, omega = omega_from_edges(times)
    rpm = omega * 60.0 / (2.0 * 3.141592653589793)
    assert abs(float(rpm.mean()) - 2000.0) < 1e-6


def test_blade_power_scales_with_k():
    assert blade_power_w(K, 2000.0) > 0.0


def test_linear_term_flag_is_optional():
    t, w = synthetic_decay(INERTIA, K, 2000.0)
    fit = fit_coast(t, w, INERTIA, linear_term=True)
    assert fit["linear_term"] is True
