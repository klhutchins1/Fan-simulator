"""Opt-in fin-side heatsink °C (lead #66). Defaults stay off when watts/form are unused."""

from __future__ import annotations

import pytest

from fansim.optimize.heatsink_thermal import (
    CAVEAT,
    FinStack,
    ILLUSTRATIVE_STACKS,
    delta_t_sentence,
    fin_resistance,
    stack_from_fields,
)


def _stack(name: str) -> FinStack:
    return FinStack(**ILLUSTRATIVE_STACKS[name])


def test_unused_form_is_none():
    assert stack_from_fields(0, 0, 0, 0, 0) is None
    assert stack_from_fields(120, 1, 0.4, 120, 50) is None


def test_box_copy_2000rpm_cfm_matches_scout_celsius():
    """Fixed flows are the #59 fin-stack operating points on the box-copy recipe."""
    cases = (
        ("open", 50.5, 9.1),
        ("typical", 45.5, 7.4),
        ("dense", 35.3, 7.9),
    )
    temps = []
    for name, cfm, scout in cases:
        r = fin_resistance(_stack(name), cfm, power_w=150.0)
        temps.append(r.delta_t_k)
        assert r.delta_t_k == pytest.approx(scout, abs=0.15)
        assert r.in_valid_range
        assert 0.93 <= r.eta <= 0.99
    # Typical is slightly best; dense is close, not worst.
    assert temps[1] < temps[2] < temps[0]


def test_1000rpm_dense_flips_to_worst():
    cases = (
        ("open", 23.07, 14.2),
        ("typical", 18.85, 14.7),
        ("dense", 11.61, 22.5),
    )
    temps = []
    for name, cfm, scout in cases:
        r = fin_resistance(_stack(name), cfm, power_w=150.0)
        temps.append(r.delta_t_k)
        assert r.delta_t_k == pytest.approx(scout, abs=0.20)
        assert r.in_valid_range
    assert temps[2] > temps[1] > temps[0]
    assert temps[2] - temps[1] > 5.0


def test_ten_percent_less_flow_sensitivity():
    r0 = fin_resistance(_stack("typical"), 45.5, power_w=150.0)
    r1 = fin_resistance(_stack("typical"), 0.9 * 45.5, power_w=150.0)
    assert 0.4 <= (r1.delta_t_k - r0.delta_t_k) <= 0.9
    d0 = fin_resistance(_stack("dense"), 11.61, power_w=150.0)
    d1 = fin_resistance(_stack("dense"), 0.9 * 11.61, power_w=150.0)
    assert 2.0 <= (d1.delta_t_k - d0.delta_t_k) <= 3.0


def test_sentence_is_relative_not_cpu_temp():
    r = fin_resistance(_stack("typical"), 45.5, power_w=150.0)
    s = delta_t_sentence(r, watts=150.0)
    assert s.startswith("≈")
    assert "150 W" in s
    assert "CPU temperature" in s or "not a CPU" in CAVEAT
    assert "fin-side" in s
