"""Fin-side thermal resistance for a parallel-plate heatsink (opt-in).

Restates the Teertstra, Yovanovich & Culham (1999) forced-convection channel
model as given in the UWaterloo MHTL99-3 author PDF (eqs. 5–12, Churchill–
Usagi n=3) and described by Simons (2003, Electronics Cooling Calculation
Corner; Lectrix ARR — cited, not copied). Fins only: no base spreading,
heat pipes, contact paste, louvers, or bypass. Numbers are a relative
ranking (°C over intake air, fin-side), not a predicted CPU temperature.

The five caliper inputs match lead #59 (width, fin count, thickness, stack
height, depth). Channel velocity for heat transfer uses N_fin−1 gaps (the
actual flow area). The #59 pressure-drop helper used N_fin in the
denominator following Simons eq. (6); that small difference is documented,
not hidden. Fin efficiency uses a conduction length (default 15 mm,
heat-pipe-to-fin-edge), not the full 120 mm stack height.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from fansim.physics.air import MU_AIR, RHO_AMCA

# Same factor as fansim.cfd.metrics.CFM_PER_M3S (avoid importing the CFD package here).
CFM_PER_M3S = 2118.882

# Dry air at 20 °C, consistent with AMCA rho/mu.
K_AIR = 0.0257  # W/m·K
CP_AIR = 1005.0  # J/kg·K
PR_AIR = MU_AIR * CP_AIR / K_AIR
K_FIN_AL_ALLOY = 200.0  # W/m·K, typical 6063-ish aluminium
L_COND_DEFAULT_MM = 15.0

# Illustrative 120 mm-face towers used in leads #59 and #66 (not measured hardware).
ILLUSTRATIVE_STACKS = {
    "open": dict(width_mm=120.0, n_fins=50, thickness_mm=0.4, height_mm=120.0, depth_mm=40.0),
    "typical": dict(width_mm=120.0, n_fins=60, thickness_mm=0.4, height_mm=120.0, depth_mm=50.0),
    "dense": dict(width_mm=120.0, n_fins=75, thickness_mm=0.4, height_mm=120.0, depth_mm=60.0),
}

CAVEAT = (
    "fin-side only, over intake air; ignores base, heat pipes, paste and bypass "
    "— a relative ranking, not a CPU temperature"
)

RE_STAR_VALID = (0.26, 175.0)


@dataclass(frozen=True)
class FinStack:
    """Five caliper numbers. All lengths in mm. Same fields as lead #59."""

    width_mm: float
    n_fins: int
    thickness_mm: float
    height_mm: float
    depth_mm: float


@dataclass(frozen=True)
class FinThermal:
    r_hs_k_per_w: float
    delta_t_k: float
    re_star: float
    eta: float
    in_valid_range: bool
    flow_cfm: float
    power_w: float


def stack_from_fields(
    width_mm: float,
    n_fins: float | int,
    thickness_mm: float,
    height_mm: float,
    depth_mm: float,
) -> FinStack | None:
    """Return a stack if all five numbers are usable, else None (form unused)."""
    try:
        w, tf, h, d = float(width_mm), float(thickness_mm), float(height_mm), float(depth_mm)
        n = int(round(float(n_fins)))
    except (TypeError, ValueError):
        return None
    if n < 2 or min(w, tf, h, d) <= 0.0:
        return None
    if w <= n * tf:
        return None
    return FinStack(w, n, tf, h, d)


def teertstra_nu(re_star: float, pr: float = PR_AIR) -> float:
    """Composite channel Nusselt number (fully developed + developing, n=3)."""
    re_star = max(float(re_star), 1e-12)
    nu_fd = (re_star * pr) / 2.0
    nu_dev = (
        0.664 * math.sqrt(re_star) * (pr ** (1.0 / 3.0))
        * math.sqrt(1.0 + 3.65 / math.sqrt(re_star))
    )
    return (nu_fd ** (-3.0) + nu_dev ** (-3.0)) ** (-1.0 / 3.0)


def fin_resistance(
    stack: FinStack,
    flow_cfm: float,
    *,
    power_w: float,
    k_fin: float = K_FIN_AL_ALLOY,
    l_cond_mm: float = L_COND_DEFAULT_MM,
    k_air: float = K_AIR,
    mu: float = MU_AIR,
    rho: float = RHO_AMCA,
) -> FinThermal:
    """Fin-side resistance and ΔT at ``power_w``. ``flow_cfm`` is through the stack."""
    n = int(stack.n_fins)
    w = float(stack.width_mm) * 1e-3
    tf = float(stack.thickness_mm) * 1e-3
    hf = float(stack.height_mm) * 1e-3
    length = float(stack.depth_mm) * 1e-3
    l_cond = float(l_cond_mm) * 1e-3
    b = (w - n * tf) / (n - 1)
    g = float(flow_cfm) / CFM_PER_M3S
    if b <= 0.0 or g <= 0.0 or l_cond <= 0.0 or k_fin <= 0.0:
        raise ValueError("fin stack and flow must be positive")
    # N−1 channels = actual gap flow area (thermal path).
    v = g / ((n - 1) * b * hf)
    nu_kin = float(mu) / float(rho)
    re_star = (v * b / nu_kin) * (b / length)
    h = teertstra_nu(re_star) * k_air / b
    m_l = math.sqrt(2.0 * h / (k_fin * tf)) * l_cond
    eta = math.tanh(m_l) / m_l if m_l > 1e-12 else 1.0
    a_base = (n - 1) * b * length
    a_fin = 2.0 * hf * length
    ua = h * (a_base + n * eta * a_fin)
    r_hs = 1.0 / ua
    lo, hi = RE_STAR_VALID
    return FinThermal(
        r_hs_k_per_w=r_hs,
        delta_t_k=r_hs * float(power_w),
        re_star=re_star,
        eta=eta,
        in_valid_range=lo <= re_star <= hi,
        flow_cfm=float(flow_cfm),
        power_w=float(power_w),
    )


def delta_t_sentence(
    result: FinThermal,
    *,
    watts: float,
    vs_stock_dt: float | None = None,
) -> str:
    """One plain sentence for Assess / Results."""
    line = (
        f"≈ {result.delta_t_k:.1f} °C over intake at {watts:.0f} W "
        f"({result.flow_cfm:.1f} CFM through the fins; {CAVEAT})"
    )
    if vs_stock_dt is not None:
        d = vs_stock_dt - result.delta_t_k
        if abs(d) < 0.05:
            line += f". Stock BEM on the same stack is about the same ({vs_stock_dt:.1f} °C)"
        elif d > 0:
            line += f". About {d:.1f} °C cooler than Stock BEM on the same stack ({vs_stock_dt:.1f} °C)"
        else:
            line += f". About {-d:.1f} °C warmer than Stock BEM on the same stack ({vs_stock_dt:.1f} °C)"
    if not result.in_valid_range:
        line += f". Warning: channel Re*={result.re_star:.2f} is outside the {RE_STAR_VALID[0]}–{RE_STAR_VALID[1]} validation range"
    return line


# --- #59-style stack ΔP (Simons / Shah–London), used only to find operating CFM ---
# Velocity denominator here follows Simons eq. (6) / lead #59 (N_fin, not N_fin−1).
_SHAH_LONDON = (1.3553, 1.9467, 1.7012, 0.9564, 0.2537)


def stack_dp_pa(flow_cfm: float, stack: FinStack, *, rho: float = RHO_AMCA, mu: float = MU_AIR) -> float:
    """Parallel-plate stack ΔP [Pa] at ``flow_cfm`` (same form as lead #59)."""
    n = int(stack.n_fins)
    w = float(stack.width_mm) * 1e-3
    tf = float(stack.thickness_mm) * 1e-3
    hf = float(stack.height_mm) * 1e-3
    length = float(stack.depth_mm) * 1e-3
    b = (w - n * tf) / (n - 1)
    if b <= 0.0:
        raise ValueError("fin stack is solid (gap <= 0)")
    dh = 2.0 * b
    sigma = 1.0 - n * tf / w
    kc = 0.42 * (1.0 - sigma * sigma)
    ke = (1.0 - sigma * sigma) ** 2
    g = float(flow_cfm) / CFM_PER_M3S
    v = g / (n * b * hf)
    re = rho * v * dh / mu
    if re <= 0.0 or g <= 0.0:
        return 0.0
    lstar = (length / dh) / re
    a = min(b / hf, hf / b)
    c1, c2, c3, c4, c5 = _SHAH_LONDON
    f_re = 24.0 * (1.0 - c1 * a + c2 * a**2 - c3 * a**3 + c4 * a**4 - c5 * a**5)
    f_app = math.sqrt((3.44 / math.sqrt(lstar)) ** 2 + f_re**2) / re
    return (kc + 4.0 * f_app * length / dh + ke) * rho * v * v / 2.0


def intersect_fan_and_stack(q_cfm, dp_fan, stack: FinStack) -> tuple[float, float]:
    """Linear-segment intersection of a fan P–Q table with the stack ΔP curve."""
    ds = [stack_dp_pa(max(float(c), 0.1), stack) - float(p) for c, p in zip(q_cfm, dp_fan)]
    for i in range(len(q_cfm) - 1):
        if ds[i] <= 0 < ds[i + 1] or ds[i] >= 0 > ds[i + 1]:
            t = -ds[i] / (ds[i + 1] - ds[i])
            q = float(q_cfm[i] + t * (q_cfm[i + 1] - q_cfm[i]))
            p = float(dp_fan[i] + t * (dp_fan[i + 1] - dp_fan[i]))
            return q, p
    return float("nan"), float("nan")


def bem_fin_delta_t(
    params,
    rpm: float,
    stack: FinStack,
    power_w: float,
    *,
    tip_gap_mm: float = 0.5,
    l_cond_mm: float = L_COND_DEFAULT_MM,
) -> FinThermal | None:
    """Stock/design BEM operating point on the #59 stack curve, then fin-side ΔT."""
    from fansim.fan_bem import pq_curve

    curve = pq_curve(params, float(rpm), tip_gap_mm=tip_gap_mm, n_points=40)
    q = [pt.flow_cfm for pt in curve.points]
    dp = [pt.dp_static_pa for pt in curve.points]
    q_op, _p = intersect_fan_and_stack(q, dp, stack)
    if q_op != q_op or q_op <= 0.0:  # NaN
        return None
    return fin_resistance(stack, q_op, power_w=power_w, l_cond_mm=l_cond_mm)


def stack_from_state(state) -> FinStack | None:
    """Caliper fields win; otherwise an illustrative example name."""
    stack = stack_from_fields(
        getattr(state, "assess_fin_width_mm", 0),
        getattr(state, "assess_fin_count", 0),
        getattr(state, "assess_fin_thick_mm", 0),
        getattr(state, "assess_fin_height_mm", 0),
        getattr(state, "assess_fin_depth_mm", 0),
    )
    if stack is not None:
        return stack
    ex = str(getattr(state, "assess_fin_example", "") or "")
    if ex in ILLUSTRATIVE_STACKS:
        return FinStack(**ILLUSTRATIVE_STACKS[ex])
    return None


def assess_delta_t_line(state, params, rpm: float, *, tip_gap_mm: float = 0.5) -> str | None:
    """Opt-in Assess/Results sentence, or None when the report is off."""
    try:
        watts = float(getattr(state, "assess_cpu_watts", 0) or 0)
    except (TypeError, ValueError):
        return None
    if watts <= 0.0:
        return None
    stack = stack_from_state(state)
    if stack is None:
        return None
    try:
        l_cond = float(getattr(state, "assess_fin_lcond_mm", L_COND_DEFAULT_MM) or L_COND_DEFAULT_MM)
    except (TypeError, ValueError):
        l_cond = L_COND_DEFAULT_MM
    try:
        th = bem_fin_delta_t(params, rpm, stack, watts, tip_gap_mm=tip_gap_mm, l_cond_mm=l_cond)
    except Exception:
        return None
    if th is None:
        return None
    return delta_t_sentence(th, watts=watts)
