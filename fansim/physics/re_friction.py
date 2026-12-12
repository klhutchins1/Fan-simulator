"""Opt-in Reynolds-number correction to a fixed BEM friction factor.

Restates standard flat-plate skin-friction formulas (Blasius / Schlichting)
and the idea that a fraction of turbomachine losses should scale with cf(Re)
(Pfleiderer 1946, Ackeret 1948; discussed in Pelz & Stonjek, Int. J. Fluid
Mach. Syst. 6(4):177–187, 2013, doi:10.5293/IJFMS.2013.6.4.177, J-STAGE free
access, no CC licence found — cited, not copied). The first-order
“all inefficiency is friction” form is *not* used here: it over-predicts
the loss at PC-fan Reynolds numbers (Stock ~1.8e4 vs the paper’s validated
range 6e5–8.6e6).

The shipped hook only scales the empirical K_FRICTION (and AX_K_FRICTION)
by cf(Re_0.7)/cf(Re_ref), with Re_ref pinned to the Stock recipe at
2000 rpm and sea-level NU_AIR so that point is unchanged. Off by default.
Speeds below ~50 % PWM are an extrapolation until a rig point exists.
This term vanishes as Q → 0 and does not explain the high BEM shut-off.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from fansim.physics.air import NU_AIR

# Published Noctua NF-A12x25 PWM specification (noctua.at, opened 2026-11-21).
# Used only as a regression target, not bundled as a data file.
NOCTUA_RPM_MAX = 2000.0
NOCTUA_CFM_MAX = 60.09
NOCTUA_MMH2O_MAX = 2.34
NOCTUA_RPM_LNA = 1700.0
NOCTUA_CFM_LNA = 49.73
NOCTUA_MMH2O_LNA = 1.65


def fan_law_q(q0: float, n: float, n0: float) -> float:
    return float(q0) * (float(n) / float(n0))


def fan_law_p(p0: float, n: float, n0: float) -> float:
    r = float(n) / float(n0)
    return float(p0) * r * r


def noctua_lna_fan_law_ratios() -> tuple[float, float]:
    """Published L.N.A. figures divided by the fan-law prediction from the 2000 rpm point."""
    q_law = fan_law_q(NOCTUA_CFM_MAX, NOCTUA_RPM_LNA, NOCTUA_RPM_MAX)
    p_law = fan_law_p(NOCTUA_MMH2O_MAX, NOCTUA_RPM_LNA, NOCTUA_RPM_MAX)
    return NOCTUA_CFM_LNA / q_law, NOCTUA_MMH2O_LNA / p_law


def cf_schlichting(re: float) -> float:
    """Turbulent smooth flat-plate mean skin friction, cf = 0.455 (log10 Re)^(-2.58)."""
    return 0.455 * (math.log10(max(float(re), 10.0)) ** -2.58)


def cf_laminar(re: float) -> float:
    """Blasius laminar flat-plate mean skin friction, cf = 1.328 / sqrt(Re)."""
    return 1.328 / math.sqrt(max(float(re), 10.0))


LAWS: dict[str, Callable[[float], float]] = {
    "schlichting": cf_schlichting,
    "laminar": cf_laminar,
}

DEFAULT_LAW = "schlichting"


def cf_ratio(re: float, re_ref: float, law: str = DEFAULT_LAW) -> float:
    fn = LAWS.get(law)
    if fn is None:
        raise ValueError(f"unknown re_friction law {law!r}; choose from {sorted(LAWS)}")
    return fn(re) / fn(re_ref)


def blade_re_070(params, rpm: float, nu: float | None = None) -> float:
    """Local blade Reynolds number at 70 % span, using wheel speed U (W ≈ U)."""
    from fansim.fan_bem import _interp_geometry

    nu_eff = float(NU_AIR if nu is None else nu)
    hub = float(params.hub_radius) / 1000.0
    tip = float(params.tip_radius) / 1000.0
    r = hub + 0.7 * (tip - hub)
    u = (float(rpm) * 2.0 * math.pi / 60.0) * r
    chord_fn, _, _ = _interp_geometry(params)
    c = chord_fn(0.7) / 1000.0
    return u * c / max(nu_eff, 1e-12)


def stock_re_ref() -> float:
    """Stock 70 % span Re at 2000 rpm and sea-level NU_AIR (the friction pin)."""
    try:
        from pathlib import Path

        import fansim
        from fansim.geometry.config import load_blade_params

        root = Path(fansim.__file__).resolve().parents[1]
        params = load_blade_params(root / "config/problems/a12x25_reference.yaml")
        return blade_re_070(params, 2000.0, NU_AIR)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        # eeb0e2d Stock fallback (r=0.0446 m, c=0.028323 m at 70 % span).
        r_m, c_m = 0.0446, 0.028323263198458574
        u = (2000.0 * 2.0 * math.pi / 60.0) * r_m
        return u * c_m / float(NU_AIR)


def k_scale(re: float, re_ref: float | None = None, law: str = DEFAULT_LAW) -> float:
    return cf_ratio(re, stock_re_ref() if re_ref is None else re_ref, law=law)


def affinity_re_extras(
    params,
    rpm_ref: float,
    rpm: float,
    *,
    law: str = DEFAULT_LAW,
    rho: float | None = None,
    nu: float | None = None,
) -> tuple[float, float]:
    """Extra (flow, pressure) factors *on top of* the fan laws, from Re-scaled BEM free CFM.

    Pressure uses the same factor as flow (Noctua's L.N.A. shortfall is similar on
    both). Shut-off pressure is *not* used: that BEM term still rises *above* the
    fan laws at low rpm and is not repaired by this correction.
    """
    from fansim.fan_bem import pq_curve
    from fansim.physics.air import RHO_AMCA

    rho_eff = float(RHO_AMCA if rho is None else rho)
    c0 = pq_curve(
        params, float(rpm_ref),
        re_friction=True, re_friction_law=law, nu=nu, rho=rho_eff, n_points=12,
    )
    c1 = pq_curve(
        params, float(rpm),
        re_friction=True, re_friction_law=law, nu=nu, rho=rho_eff, n_points=12,
    )
    lam = float(rpm) / float(rpm_ref)
    if c0.free_delivery_cfm <= 0.0 or lam <= 0.0:
        return 1.0, 1.0
    q_x = float(c1.free_delivery_cfm) / (float(c0.free_delivery_cfm) * lam)
    return q_x, q_x
