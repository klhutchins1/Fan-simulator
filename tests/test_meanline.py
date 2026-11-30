"""§20.4 meanline Cordier sizing, velocity triangles, Lieblein / de Haller gates."""

from __future__ import annotations

import math

import pytest

from fansim.optimize.meanline import (
    CAMBER_MAX,
    CFM_PER_M3S,
    DE_HALLER_LIMIT,
    DF_LIMIT,
    DutyPoint,
    axial_cz,
    camber_from_turning_rad,
    cfm_to_m3s,
    cordier_delta_opt,
    de_haller_ratio,
    centred_hub_radius_range,
    flow_pressure_coefficients,
    format_hub_ratio_check,
    format_meanline_seed,
    hub_backflow_risk,
    kappa_opt_free_vortex,
    lieblein_df,
    preserve_sign,
    seed_from_duty,
    tip_camber_angle_guard,
    solidity,
    specific_diameter,
    specific_speed,
    stagger_from_disk_deg,
    station_magnitudes,
    suggest_tip_diameter_m,
)
from fansim.physics.air import RHO_AMCA


def test_cfm_to_m3s_known():
    # 2118.882 CFM = 1 m³/s by definition of CFM_PER_M3S
    assert cfm_to_m3s(CFM_PER_M3S) == pytest.approx(1.0)


def test_specific_speed_hand_calc():
    # ω=100 rad/s, Q=0.01 m³/s, Y=100 J/kg
    # σ = 100 * sqrt(0.01) / 100^0.75 = 10 / (100^0.75)
    y = 100.0
    expected = 100.0 * math.sqrt(0.01) / (y ** 0.75)
    assert specific_speed(100.0, 0.01, y) == pytest.approx(expected)
    assert expected == pytest.approx(0.316227766, rel=1e-6)


def test_specific_diameter_hand_calc():
    # D=0.12, Q=0.0283, Y=19.083 (≈22.9 Pa / 1.2)
    y = 22.9 / RHO_AMCA
    q = 60.1 / CFM_PER_M3S
    d = 0.12
    expected = d * (y ** 0.25) / math.sqrt(q)
    assert specific_diameter(d, q, y) == pytest.approx(expected)


def test_cordier_delta_opt_decreases_with_sigma():
    assert cordier_delta_opt(1.0) > cordier_delta_opt(2.0) > cordier_delta_opt(3.0)


def test_suggest_tip_diameter_positive_for_a12x25_ish():
    duty = DutyPoint(cfm=60.1, dp_pa=22.9, rpm=2000.0)
    d = suggest_tip_diameter_m(duty)
    # PC axial tip OD should land in a plausible cm-scale band
    assert 0.05 < d < 0.25


def test_axial_cz_annulus():
    # Q=0.01, hub=0.02, tip=0.05 → A = π(0.0025-0.0004)=π*0.0021
    q = 0.01
    a = math.pi * (0.05**2 - 0.02**2)
    assert axial_cz(q, 0.02, 0.05) == pytest.approx(q / a)


def test_solidity_seven_blades():
    # N=7, c=0.04 m, r=0.04 m → s=2πr/N, σ=c/s
    r, c, n = 0.04, 0.04, 7
    s = 2.0 * math.pi * r / n
    assert solidity(n, c, r) == pytest.approx(c / s)


def test_lieblein_df_and_de_haller_known():
    w1, w2, dcu, sol = 20.0, 15.0, 5.0, 1.0
    # DF = (1 - 15/20) + 5/(2*1*20) = 0.25 + 0.125 = 0.375
    assert lieblein_df(w1, w2, dcu, sol) == pytest.approx(0.375)
    assert de_haller_ratio(w1, w2) == pytest.approx(0.75)
    assert de_haller_ratio(w1, w2) >= DE_HALLER_LIMIT
    assert lieblein_df(w1, w2, dcu, sol) <= DF_LIMIT


def test_lieblein_df_fails_when_highly_diffusing():
    # Heavy diffusion: W2<<W1 and large ΔCu / low solidity
    df = lieblein_df(30.0, 10.0, 15.0, 0.4)
    assert df > DF_LIMIT


def test_camber_from_turning():
    # Carter's rule + circular arc (Dixon & Hall ch. 3). 20° turning, σ = 1, β2 = 0:
    # θ = ε / (1 − 0.23) ≈ 25.97°, max camber = ½·tan(θ/4) ≈ 0.0569.
    eps = math.radians(20.0)
    theta = eps / (1.0 - 0.23)
    assert camber_from_turning_rad(eps, 1.0, 0.0) == pytest.approx(0.5 * math.tan(theta / 4.0))
    assert camber_from_turning_rad(eps, 1.0, 0.0) == pytest.approx(0.0569, abs=5e-4)
    # no-deviation circular arc would be ≈ ε/8; the old ε/4 rule was ~2× that
    assert eps / 8.0 < camber_from_turning_rad(eps) < eps / 4.0
    # higher solidity guides the flow better -> less over-camber needed
    assert camber_from_turning_rad(eps, 2.0) < camber_from_turning_rad(eps, 0.7)
    assert camber_from_turning_rad(math.radians(80.0)) == pytest.approx(CAMBER_MAX)


def test_stagger_from_disk_convention():
    # Both β from axial = 60° → mean 60° → disk stagger = 30°
    b = math.radians(60.0)
    assert stagger_from_disk_deg(b, b) == pytest.approx(30.0)


def test_preserve_sign_does_not_flip():
    assert preserve_sign(26.0, 33.5) == pytest.approx(33.5)
    assert preserve_sign(-26.0, 33.5) == pytest.approx(-33.5)
    assert preserve_sign(0.0, 22.0) == pytest.approx(22.0)


def test_seed_free_vortex_magnitudes_and_gates():
    duty = DutyPoint(cfm=50.0, dp_pa=15.0, rpm=2000.0)
    seed = seed_from_duty(
        duty,
        hub_radius_mm=18.5,
        tip_radius_mm=55.0,
        n_blades=7,
        chord_root_mm=34.0,
        chord_mid_mm=44.0,
        chord_tip_mm=38.0,
        vortex="free",
    )
    assert seed.vortex == "free"
    assert seed.sigma > 0.0
    assert len(seed.stations) == 3
    mags = station_magnitudes(seed)
    for k, v in mags.items():
        assert v >= 0.0, k
    # Free vortex: Cu ∝ 1/r so tip Cu < root Cu
    assert seed.stations[0].cu2_mps > seed.stations[2].cu2_mps
    # Free vortex Euler: U·Cu = Y constant
    y = duty.specific_work
    for st in seed.stations:
        assert st.u_mps * st.cu2_mps == pytest.approx(y, rel=1e-5)


def test_seed_forced_vortex_cu_grows_with_r():
    duty = DutyPoint(cfm=50.0, dp_pa=15.0, rpm=2000.0)
    seed = seed_from_duty(
        duty,
        hub_radius_mm=18.5,
        tip_radius_mm=55.0,
        n_blades=7,
        chord_root_mm=34.0,
        chord_mid_mm=44.0,
        chord_tip_mm=38.0,
        vortex="forced",
    )
    assert seed.stations[0].cu2_mps < seed.stations[2].cu2_mps


def test_format_mentions_section():
    duty = DutyPoint(cfm=60.0, dp_pa=20.0, rpm=1800.0)
    seed = seed_from_duty(
        duty,
        hub_radius_mm=18.0,
        tip_radius_mm=55.0,
        n_blades=7,
        chord_root_mm=30.0,
        chord_mid_mm=40.0,
        chord_tip_mm=35.0,
    )
    text = "\n".join(format_meanline_seed(seed))
    assert "§20.4" in text
    assert "stagger" in text


def _stock_seed(vortex="free", vortex_n=0.8):
    # Stock annulus + scout nearest-station chords (not the test_meanline 18.5/55 / B=7 fixture).
    duty = DutyPoint(cfm=50.0, dp_pa=15.0, rpm=2000.0)
    return seed_from_duty(
        duty,
        hub_radius_mm=21.5,
        tip_radius_mm=54.5,
        n_blades=9,
        chord_root_mm=17.75,
        chord_mid_mm=25.12,
        chord_tip_mm=33.53,
        vortex=vortex,
        vortex_n=vortex_n,
    )


def test_controlled_n0_matches_free_on_stock():
    free = _stock_seed("free")
    cvd = _stock_seed("controlled", 0.0)
    assert cvd.hub_cz_ratio == pytest.approx(1.0, abs=1e-3)
    assert not cvd.hub_starved
    for a, b in zip(free.stations, cvd.stations):
        assert a.cu2_mps == pytest.approx(b.cu2_mps, rel=1e-4)
        assert a.stagger_deg == pytest.approx(b.stagger_deg, abs=0.05)
        assert a.de_haller == pytest.approx(b.de_haller, abs=1e-3)


def test_controlled_n08_stock_duty_gates():
    seed = _stock_seed("controlled", 0.8)
    root, _mid, tip = seed.stations
    assert root.de_haller == pytest.approx(0.725, abs=0.01)
    assert (root.stagger_deg - tip.stagger_deg) == pytest.approx(14.2, abs=0.3)
    assert seed.hub_cz_ratio == pytest.approx(0.49, abs=0.02)
    assert not seed.hub_starved
    text = "\n".join(format_meanline_seed(seed))
    assert "stall earlier" in text
    assert "US9004860B2" not in text or "not legal advice" in text
    # n=0.8 does not trip the warning guard (camber and stagger both fall toward the tip).
    assert all("tip camber" not in w for w in seed.warnings)


def test_controlled_n1_starves_hub():
    seed = _stock_seed("controlled", 1.0)
    assert seed.hub_cz_ratio < 0.4
    assert seed.hub_starved


def test_forced_seed_still_uniform_cz():
    seed = _stock_seed("forced")
    assert all(abs(st.cz_mps - seed.cz_mps) < 1e-12 for st in seed.stations)
    text = "\n".join(format_meanline_seed(seed))
    assert "uniform axial Cz" in text


def test_tip_camber_angle_guard_trips_only_when_both_hold():
    # Neither condition: no trip.
    g = tip_camber_angle_guard(
        camber_095=0.050, camber_tip=0.049,
        stagger_095_deg=20.0, stagger_tip_deg=19.5,
    )
    assert not g["trips"]
    # Camber +10% but angle falls: no trip.
    g = tip_camber_angle_guard(
        camber_095=0.040, camber_tip=0.048,
        stagger_095_deg=20.0, stagger_tip_deg=19.0,
    )
    assert not g["trips"]
    # Both: camber +20%, stagger +0.02 rad (~1.15°).
    g = tip_camber_angle_guard(
        camber_095=0.040, camber_tip=0.048,
        stagger_095_deg=20.0, stagger_tip_deg=21.15,
    )
    assert g["trips"]
    assert "not legal advice" in g["warning"]


def test_free_default_unchanged_on_legacy_fixture():
    duty = DutyPoint(cfm=50.0, dp_pa=15.0, rpm=2000.0)
    seed = seed_from_duty(
        duty,
        hub_radius_mm=18.5,
        tip_radius_mm=55.0,
        n_blades=7,
        chord_root_mm=34.0,
        chord_mid_mm=44.0,
        chord_tip_mm=38.0,
    )
    assert seed.vortex == "free"
    assert seed.vortex_n is None
    y = duty.specific_work
    for st in seed.stations:
        assert st.u_mps * st.cu2_mps == pytest.approx(y, rel=1e-5)


# --- lead #71: Wang & Kruyt 2022 Eq. 17 (free-vortex hub-to-tip) ---

_RHO_DENVER = 0.943
_RTIP = 0.0545
_STOCK_K = 21.5 / 54.5


def _htr_phi_psi(cfm, dp_pa, rho=_RHO_DENVER):
    q = cfm / CFM_PER_M3S
    return flow_pressure_coefficients(q, dp_pa, 2000.0, _RTIP, rho)


def test_kappa_opt_free_vortex_three_scout_duties():
    # Denver air, 2000 rpm, R_tip 54.5 mm, eta_h 0.85; static ΔP as ψ_tt stand-in.
    phi, psi = _htr_phi_psi(50, 15)
    k = kappa_opt_free_vortex(phi, psi)
    assert k == pytest.approx(0.342, abs=0.005)
    phi, psi = _htr_phi_psi(35, 22)
    k = kappa_opt_free_vortex(phi, psi)
    assert k == pytest.approx(0.513, abs=0.005)
    # Near free air the stationary point has non-positive ideal η_ts → None (safe).
    phi, psi = _htr_phi_psi(60, 5)
    assert kappa_opt_free_vortex(phi, psi) is None


def test_hub_backflow_risk_loaded_not_mid_not_freeair():
    # Stock κ ≈ 0.394 is near-optimal at 50/15 (above opt) and below opt at 35/22.
    phi, psi = _htr_phi_psi(50, 15)
    mid = hub_backflow_risk(_STOCK_K, phi, psi)
    assert mid["in_range"] and mid["kappa_opt"] == pytest.approx(0.342, abs=0.005)
    assert not mid["risk"]
    phi, psi = _htr_phi_psi(35, 22)
    loaded = hub_backflow_risk(_STOCK_K, phi, psi)
    assert loaded["risk"] and loaded["warning"]
    phi, psi = _htr_phi_psi(60, 5)
    free = hub_backflow_risk(_STOCK_K, phi, psi)
    assert not free["in_range"] and not free["risk"] and free["warning"] is None
    lines = format_hub_ratio_check(_STOCK_K, phi, psi)
    assert "out of range" in lines[0]


def test_centred_hub_radius_range_opt_in_and_safe_out_of_range():
    # Default EXTENDED window is 17–28 mm; mid-duty opt 0.342 * 54.5 ≈ 18.6 mm.
    # 8 mm window, clamped to the 17–28 mm EXTENDED bound.
    lo, hi = centred_hub_radius_range(0.342, 54.5, width_mm=8.0, lo_mm=17.0, hi_mm=28.0)
    opt = 0.342 * 54.5
    assert lo <= opt <= hi
    assert lo == pytest.approx(17.0)
    assert hi == pytest.approx(opt + 4.0, abs=0.05)
    # A mid-band optimum keeps a symmetric 8 mm window.
    lo2, hi2 = centred_hub_radius_range(0.41, 54.5, width_mm=8.0, lo_mm=17.0, hi_mm=28.0)
    assert 0.5 * (lo2 + hi2) == pytest.approx(0.41 * 54.5, abs=0.05)
    assert (hi2 - lo2) == pytest.approx(8.0)
    # Out of range: do not invent a centre, return the incoming bounds.
    assert centred_hub_radius_range(None, 54.5) == (17.0, 28.0)
