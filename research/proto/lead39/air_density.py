"""Vendored altitude + humidity moist-air density (QA lead #39).

Pressure vs elevation: U.S. Standard Atmosphere 1976 troposphere, as coded in
fluids 1.3.1 (MIT, Caleb Bell), `ATMOSPHERE_1976`. Indoor temperature is *not*
the ISA lapse temperature — we take P(z) from the standard atmosphere and
evaluate density at the given dry-bulb T and RH (home indoor air).

Moist-air density: ASHRAE Handbook — Fundamentals (2017) ch. 1 eqns 5–6, 11,
20, 26, as implemented in psychrolib (MIT). We vendor the SI branch only
(T > 0.01 °C uses the liquid-water saturation formula).

No new *required* dependency. Functions only — no new module-level density
literals (see tests/audit/test_air_properties.py).
"""
from __future__ import annotations

import math

# USSA 1976 / fluids.atmosphere (troposphere layer)
_R0_M = 6356766.0          # Earth radius used for geopotential height, m
_G0 = 9.80665              # m/s²
_M0 = 28.9644              # kg/kmol
_R_UNIV = 8314.32          # J/(kmol·K)  (fluids ATMOSPHERE_1976)
_T0_K = 288.15
_P0_PA = 101325.0
_LAPSE = -0.0065           # K/m
_TROPOPAUSE_M = 11000.0

# ASHRAE / psychrolib SI
_R_DA = 287.042            # J/(kg·K) dry air
_EPS = 0.621945            # molar-mass ratio water/dry air
_VOL_FACTOR = 1.607858     # ASHRAE eqn 26
_MIN_W = 1e-7


def standard_pressure_pa(elevation_m: float) -> float:
    """U.S. Standard Atmosphere 1976 static pressure [Pa] at geometric elevation.

    Troposphere only (0–11 km). Uses geopotential height H = r0 Z / (r0 + Z).
    """
    z = float(elevation_m)
    if z < -500.0 or z > _TROPOPAUSE_M:
        raise ValueError("elevation_m must be in [-500, 11000] m (troposphere)")
    h = _R0_M * z / (_R0_M + z)
    t = _T0_K + _LAPSE * h
    # P = P0 * (T0/T)^(g0 M0 / (R L)) with L = -0.0065
    return _P0_PA * (_T0_K / t) ** (_G0 * _M0 / (_R_UNIV * _LAPSE))


def _sat_vap_pres_pa(t_c: float) -> float:
    """ASHRAE 2017 ch. 1 eqns 5–6 (SI), T in °C, water above the triple point."""
    if t_c <= 0.01 or t_c > 200.0:
        raise ValueError("t_c must be in (0.01, 200] °C for the liquid-water formula")
    t = t_c + 273.15
    ln_pws = (
        -5.8002206e03 / t + 1.3914993 - 4.8640239e-02 * t
        + 4.1764768e-05 * t * t - 1.4452093e-08 * t**3
        + 6.5459673 * math.log(t)
    )
    return math.exp(ln_pws)


def air_density(
    t_c: float,
    rh: float,
    *,
    pressure_pa: float | None = None,
    elevation_m: float | None = None,
) -> float:
    """Moist-air density [kg/m³] at dry-bulb ``t_c`` °C and relative humidity ``rh``.

    ``rh`` is a fraction in [0, 1]. Pass ``pressure_pa`` *or* ``elevation_m``
    (USSA 1976 P(z)). If both are omitted, sea-level 101325 Pa is used.
    """
    if rh < 0.0 or rh > 1.0:
        raise ValueError("rh must be a fraction in [0, 1]")
    if pressure_pa is not None and elevation_m is not None:
        raise ValueError("pass pressure_pa or elevation_m, not both")
    if pressure_pa is None:
        pressure_pa = _P0_PA if elevation_m is None else standard_pressure_pa(elevation_m)
    p = float(pressure_pa)
    if p <= 0.0:
        raise ValueError("pressure_pa must be positive")
    p_w = rh * _sat_vap_pres_pa(t_c)
    if p_w >= p:
        raise ValueError("vapor pressure exceeds total pressure")
    w = max(_EPS * p_w / (p - p_w), _MIN_W)
    t_k = float(t_c) + 273.15
    # v is m³ / kg *dry* air; density of the mixture is (1+W)/v
    vol = _R_DA * t_k * (1.0 + _VOL_FACTOR * w) / p
    return (1.0 + w) / vol


def density_ratio(
    t_c: float,
    rh: float,
    *,
    pressure_pa: float | None = None,
    elevation_m: float | None = None,
    rho_std: float | None = None,
) -> float:
    """ρ / ρ_std. ``rho_std`` defaults to ``fansim.physics.air.RHO_AMCA``."""
    if rho_std is None:
        from fansim.physics.air import RHO_AMCA
        rho_std = float(RHO_AMCA)
    return air_density(t_c, rh, pressure_pa=pressure_pa, elevation_m=elevation_m) / float(rho_std)


def to_standard_air_pa(
    measured_pa: float,
    t_c: float,
    rh: float,
    *,
    pressure_pa: float | None = None,
    elevation_m: float | None = None,
    rho_std: float | None = None,
) -> float:
    """Convert a measured pressure to standard-air Pa: P_std = P_meas · (ρ_std / ρ).

    Volume flow is left unchanged (AMCA 210 / ISO 5801 fan-law density scaling).
    """
    r = density_ratio(
        t_c, rh, pressure_pa=pressure_pa, elevation_m=elevation_m, rho_std=rho_std,
    )
    if r <= 0.0:
        raise ValueError("density ratio must be positive")
    return float(measured_pa) / r


def kinematic_viscosity(rho: float, mu: float | None = None) -> float:
    """ν = μ/ρ. ``mu`` defaults to ``fansim.physics.air.MU_AIR`` (20 °C Sutherland)."""
    if mu is None:
        from fansim.physics.air import MU_AIR
        mu = float(MU_AIR)
    if rho <= 0.0:
        raise ValueError("rho must be positive")
    return float(mu) / float(rho)
