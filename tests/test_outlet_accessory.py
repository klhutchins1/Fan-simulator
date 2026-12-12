"""Lead 89: abrupt flare estimate, gross of hub mixing, default off."""

from __future__ import annotations

from pathlib import Path

from fansim.optimize.outlet_accessory import (
    CANNED,
    BORE_MM,
    hub_mixing_pa,
    included_angle_deg,
    info_line,
    recovery_pa,
)

ROOT = Path(__file__).resolve().parents[1]
AMCA = (0.97, 1.44, 1.64)
DENVER = (0.76, 1.13, 1.28)


def test_canned_flares():
    for (d2, length), amca, denver in zip(CANNED, AMCA, DENVER):
        ang = included_angle_deg(BORE_MM, d2, length)
        assert abs(ang - 53.1) < 0.1
        assert abs(recovery_pa(d2, length, 50.0) - amca) < 0.03
        assert abs(recovery_pa(d2, length, 50.0, rho=0.943) - denver) < 0.03
    mix = hub_mixing_pa(50.0)
    assert abs(mix - 0.12) < 0.04
    gross = recovery_pa(140.0, 30.0, 50.0)
    assert gross > mix


def test_default_off_and_yardstick():
    assert info_line("case") is None
    line = info_line("case", enabled=True)
    assert "not an attached diffuser" in line
    assert "not subtracted" in line
    yard = info_line("radiator", enabled=True)
    assert "Pa" not in yard.split("not a pressure credit")[0] or "not a pressure" in yard
    assert "thermal" in yard


def test_evaluate_candidate_does_not_import_it():
    text = (ROOT / "fansim" / "optimize" / "objectives.py").read_text(encoding="utf-8")
    assert "outlet_accessory" not in text
