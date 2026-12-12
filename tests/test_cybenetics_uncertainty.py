"""Tests for validation.cybenetics_uncertainty (pure math, no CFD, no cadquery)."""

import math

import pytest

from validation.cybenetics_uncertainty import (
    BEM_MIDCURVE_REL_AXIAL,
    BEM_MIDCURVE_REL_EULER,
    ENV_BAND,
    MIDCURVE_Q_CFM,
    REF_Q_2000_CFM,
    a12x25_2000_flow_band,
    band_flag_on,
    combine_u,
    cybenetics_u_flow,
    cybenetics_u_flow_scaled,
    cybenetics_u_pressure_pa,
    format_inside_band_report,
    header_percent_of_reading_cfm,
    inside_flow_band,
)


def test_report_worked_examples_match_formula():
    assert cybenetics_u_flow(25) == pytest.approx(3.69, abs=5e-3)
    assert cybenetics_u_flow(92) == pytest.approx(4.29, abs=5e-3)
    assert cybenetics_u_flow(250) == pytest.approx(7.15, abs=5e-3)


def test_header_percent_contradicts_formula_at_25_cfm():
    # Section G table header says "±1.23176 % of reading" and then gives
    # examples that match the formula, not 1.23 % of the reading.
    header = header_percent_of_reading_cfm(25)
    formula = cybenetics_u_flow(25)
    assert header == pytest.approx(0.30794, abs=1e-5)
    assert formula == pytest.approx(3.6917, abs=1e-3)
    assert formula > 10 * header


def test_u_at_measured_free_air_rounds_to_3_89():
    assert cybenetics_u_flow(56.11) == pytest.approx(3.89, abs=5e-3)


def test_propagated_2000_rpm_band_is_49_0_to_56_3():
    q_ref, u, lo, hi = a12x25_2000_flow_band("propagated")
    assert q_ref == pytest.approx(56.11 * 2000 / 2132)
    assert q_ref == pytest.approx(52.636, abs=5e-4)
    # Scout applied U(56.11) * (2000/2132) ≈ 3.65, not U(52.64) ≈ 3.86.
    assert u == pytest.approx(cybenetics_u_flow(56.11) * 2000 / 2132)
    assert u == pytest.approx(3.65, abs=5e-3)
    assert f"{q_ref:.1f}" == "52.6"
    assert f"{u:.2f}" == "3.65"
    assert f"{lo:.1f}" == "49.0"
    assert f"{hi:.1f}" == "56.3"

    # The rounded label 56.3 sits 0.01 CFM past the exact hi (56.29); do not
    # treat the displayed edge as an exact inside/outside cut.
    assert hi < 56.3
    assert lo < 49.0


def test_formula_at_ref_is_slightly_wider():
    q_ref, u, lo, hi = a12x25_2000_flow_band("formula_at_ref")
    assert q_ref == pytest.approx(REF_Q_2000_CFM)
    assert u == pytest.approx(cybenetics_u_flow(q_ref))
    assert u == pytest.approx(3.864, abs=1e-3)
    assert lo == pytest.approx(48.772, abs=5e-3)
    assert hi == pytest.approx(56.500, abs=5e-3)


def test_scaled_helper_matches_propagated_band():
    q, u = cybenetics_u_flow_scaled(56.11, 2132)
    q2, u2, _, _ = a12x25_2000_flow_band("propagated")
    assert q == pytest.approx(q2)
    assert u == pytest.approx(u2)


@pytest.mark.parametrize(
    "q, inside_prop, inside_formula",
    [
        (50.8, True, True),
        (51.0, True, True),
        (48.0, False, False),
        (48.4, False, False),
        (59.8, False, False),
        (49.05, True, True),
        (56.20, True, True),
    ],
)
def test_cfd_points_vs_lab_only_band(q, inside_prop, inside_formula):
    assert inside_flow_band(q, method="propagated").inside is inside_prop
    assert inside_flow_band(q, method="formula_at_ref").inside is inside_formula


def test_bem_midcurve_misses_remain_outside_u():
    u = cybenetics_u_flow(MIDCURVE_Q_CFM)
    assert u == pytest.approx(3.72, abs=2e-2)
    assert BEM_MIDCURVE_REL_EULER * MIDCURVE_Q_CFM > u
    assert BEM_MIDCURVE_REL_AXIAL * MIDCURVE_Q_CFM > u
    # Relative misses ~12 % would sit on the bar; +22 % and +33 % do not.
    assert 0.12 * MIDCURVE_Q_CFM == pytest.approx(u, abs=0.15)


def test_static_pressure_constant():
    assert cybenetics_u_pressure_pa() == pytest.approx(0.6727)
    # Shut-off ~22.66 Pa (lead 67 derived) → about ±3 %.
    assert 100 * cybenetics_u_pressure_pa() / 22.66 == pytest.approx(2.97, abs=0.05)


def test_lead63_old_ladder_u_must_not_be_used_as_the_50_8_mesh_bar():
    # Lead 63 ±1.13 CFM is the thin-wall ~44.7 CFM ladder. Even if it were
    # (wrongly) combined with the lab bar, 48.0 stays just outside; the
    # wall-resolved GCI_fine 6.2 % on 48.4 CFM is the relevant mesh figure
    # and *does* pull 48.0/48.4 inside the combined bar.
    u_lab = a12x25_2000_flow_band("propagated")[1]
    assert inside_flow_band(48.0, u_extra=1.13).inside is False
    u_gci = 0.062 * 48.4
    assert u_gci == pytest.approx(3.0008, abs=1e-3)
    assert inside_flow_band(48.0, u_extra=u_gci).inside is True
    assert inside_flow_band(48.4, u_extra=u_gci).inside is True
    # 50.8 / 51.0 stay inside either way; 59.8 stays outside.
    assert inside_flow_band(50.8, u_extra=u_gci).inside is True
    assert inside_flow_band(59.8, u_extra=u_gci).inside is False
    assert combine_u(u_lab, u_gci) == pytest.approx(math.sqrt(u_lab**2 + u_gci**2))


def test_band_flag_default_off(monkeypatch):
    monkeypatch.delenv(ENV_BAND, raising=False)
    assert band_flag_on() is False
    monkeypatch.setenv(ENV_BAND, "1")
    assert band_flag_on() is True
    monkeypatch.setenv(ENV_BAND, "off")
    assert band_flag_on() is False


def test_format_inside_band_report_lists_verdicts():
    text = format_inside_band_report()
    assert "Test results provided by Cybenetics" in text
    assert "https://www.cybenetics.com/evaluations/fans/4/pdf/" in text
    assert "INSIDE" in text and "OUTSIDE" in text
    assert "50.8 CFM" in text and "48.0 CFM" in text
    assert "still a real miss" in text
    # Default gates are not mentioned as flipped.
    assert "PASS" not in text and "FAIL" not in text


def test_rejects_non_finite_and_bad_rpm():
    with pytest.raises(ValueError):
        cybenetics_u_flow(float("nan"))
    with pytest.raises(ValueError):
        cybenetics_u_flow_scaled(56.11, 0.0)
    with pytest.raises(ValueError):
        a12x25_2000_flow_band("nope")
