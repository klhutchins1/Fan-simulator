"""Meanline seed from target duty: Cordier sizing, velocity triangles, loading gates (§20.4).

From target Q / ΔP / RPM produce:
  * dimensionless specific speed & diameter (Cordier / Balje form),
  * free-, forced-, or opt-in controlled-vortex (power-law) triangles → per-station
    stagger & camber *magnitudes*,
  * cheap Lieblein diffusion-factor and de Haller ratio gates (no CFD).

**Freeze:** emit magnitudes only. Handedness and sign come from the existing editor /
geometry convention (apply with ``preserve_sign``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from fansim.cfd.metrics import CFM_PER_M3S  # CadQuery-free; single source (§10.9 / #49)
from fansim.physics.air import RHO_AMCA

# Classic cascade limits (Lieblein 1959; de Haller 1953). Ranking gates only.
DF_LIMIT = 0.60
DE_HALLER_LIMIT = 0.72

# UI-ish clamps matching Design sliders (magnitudes).
STAGGER_DEG_MIN = 15.0
STAGGER_DEG_MAX = 55.0
CAMBER_MIN = 0.0
CAMBER_MAX = 0.15

# Hub-outlet starvation threshold, same as lead #55 (Cz2_hub / mean Cz).
HUB_CZ_STARVE = 0.4
# Default power-law exponent for vortex="controlled" (Vad 2001 band ~0.7–0.9).
CONTROLLED_N_DEFAULT = 0.8
# Warning-only tip check, compared to the public wording of US9004860B2 claim 1
# (r/R_tip = 0.95 → tip). Not legal advice and not a freedom-to-operate opinion.
TIP_GUARD_R_OVER_RTIP = 0.95
TIP_CAMBER_RISE = 0.10
TIP_BLADE_ANGLE_RISE_RAD = 0.01

# Cordier optimal-line fit for mixed/axial machines (Balje / Cordier chart, SI form).
# δ_opt ≈ A · σ^B — used only as a sizing *hint*, not a hard design rule.
_CORDIER_A = 2.22
_CORDIER_B = -0.485


@dataclass(frozen=True)
class DutyPoint:
    """Target operating point in cockpit units."""

    cfm: float
    dp_pa: float
    rpm: float

    @property
    def q_m3s(self) -> float:
        return float(self.cfm) / CFM_PER_M3S

    @property
    def omega(self) -> float:
        return float(self.rpm) * 2.0 * math.pi / 60.0

    @property
    def specific_work(self) -> float:
        """Y = ΔP/ρ [J/kg]."""
        return float(self.dp_pa) / RHO_AMCA


def cfm_to_m3s(cfm: float) -> float:
    return float(cfm) / CFM_PER_M3S


def specific_speed(omega: float, q_m3s: float, specific_work: float) -> float:
    """Dimensionless specific speed σ = ω √Q / Y^(3/4) (Cordier / Balje SI form).

    Sources: Cordier (1953); Balje, *Turbomachines* (1981); Dixon & Hall §2.
    """
    y = float(specific_work)
    q = float(q_m3s)
    if y <= 0.0 or q < 0.0:
        raise ValueError("specific_work and q_m3s must be non-negative; Y > 0")
    return float(omega) * math.sqrt(q) / (y ** 0.75)


def specific_diameter(d_m: float, q_m3s: float, specific_work: float) -> float:
    """Dimensionless specific diameter δ = D · Y^(1/4) / √Q."""
    y = float(specific_work)
    q = float(q_m3s)
    if y <= 0.0 or q <= 0.0:
        raise ValueError("specific_work and q_m3s must be positive")
    return float(d_m) * (y ** 0.25) / math.sqrt(q)


def cordier_delta_opt(sigma: float) -> float:
    """Approximate Cordier optimal δ for a given σ (axial/mixed band)."""
    s = max(float(sigma), 1e-6)
    return _CORDIER_A * (s ** _CORDIER_B)


def suggest_tip_diameter_m(duty: DutyPoint) -> float:
    """Tip diameter from Cordier δ_opt(σ) at the duty (sizing hint)."""
    y = duty.specific_work
    q = duty.q_m3s
    if y <= 0.0 or q <= 0.0:
        raise ValueError("duty must have positive CFM and ΔP")
    sigma = specific_speed(duty.omega, q, y)
    delta = cordier_delta_opt(sigma)
    return delta * math.sqrt(q) / (y ** 0.25)


def axial_cz(q_m3s: float, hub_r_m: float, tip_r_m: float) -> float:
    """Uniform axial velocity through the annulus [m/s]."""
    if tip_r_m <= hub_r_m:
        raise ValueError("tip_r_m must exceed hub_r_m")
    area = math.pi * (tip_r_m * tip_r_m - hub_r_m * hub_r_m)
    if area <= 0.0:
        raise ValueError("annulus area must be positive")
    return float(q_m3s) / area


def solidity(n_blades: int, chord_m: float, r_m: float) -> float:
    """Cascade solidity σ = c / s with pitch s = 2πr / N.

    Not ``geometry.blade.blade_solidity``, which is the PROJECTED overlap measure c·cos(stagger)/s.
    """
    if r_m <= 0.0 or n_blades <= 0:
        raise ValueError("r_m and n_blades must be positive")
    pitch = 2.0 * math.pi * float(r_m) / float(n_blades)
    return float(chord_m) / pitch


def lieblein_df(w1: float, w2: float, delta_cu: float, sol: float) -> float:
    """Lieblein diffusion factor DF = (1 − W2/W1) + ΔCu / (2 σ W1).

    Source: Lieblein, Schwenk & Broderick, NACA RM E53A15 (1953) / Lieblein (1959).
    """
    w1a = max(float(w1), 1e-12)
    return (1.0 - float(w2) / w1a) + float(delta_cu) / (2.0 * max(float(sol), 1e-9) * w1a)


def de_haller_ratio(w1: float, w2: float) -> float:
    """de Haller ratio W2/W1 (limit typically ≥ 0.72).

    Source: de Haller, *Das Verhalten von Tragflügelgittern in Axialverdichtern* (1953).
    """
    return float(w2) / max(float(w1), 1e-12)


def camber_from_turning_rad(turning_rad: float, solidity: float = 1.0,
                            beta2_ax_deg: float = 0.0) -> float:
    """Max-camber fraction for a circular-arc section that turns the flow by ``turning_rad``.

    The blade must be cambered more than the flow turns, because the flow leaves the trailing
    edge with deviation δ. Carter's rule (Dixon & Hall, *Fluid Mechanics and Thermodynamics of
    Turbomachinery*, ch. 3): δ = m·θ/√σ with m = 0.23 + β2/500 (circular arc, max camber at
    mid-chord, β2 in degrees from axial), so the camber angle is θ = ε / (1 − m/√σ). A circular
    arc of camber angle θ has max camber (c/2)·tan(θ/4) ≈ θ/8.

    The old rule m = |ε|/4 assumed θ = 2ε, about twice the camber at σ ≈ 1 (QA 2026-10-08,
    roadmap §23.10). Only seeds the cockpit meanline recipe; CFD/BEM still score the design.
    """
    eps = abs(float(turning_rad))
    m_carter = 0.23 + abs(float(beta2_ax_deg)) / 500.0
    denom = max(1.0 - m_carter / math.sqrt(max(float(solidity), 1e-6)), 0.2)
    theta = eps / denom
    return min(max(0.5 * math.tan(theta / 4.0), CAMBER_MIN), CAMBER_MAX)


def stagger_from_disk_deg(beta1_ax_rad: float, beta2_ax_rad: float) -> float:
    """Metal stagger from the *rotation plane* (BladeParams convention).

    Relative flow angles are from axial; disk stagger = 90° − mean(β1, β2).
    Magnitudes only (always ≥ 0).
    """
    mean_ax = 0.5 * (float(beta1_ax_rad) + float(beta2_ax_rad))
    from_disk = 90.0 - math.degrees(mean_ax)
    return min(max(abs(from_disk), STAGGER_DEG_MIN), STAGGER_DEG_MAX)


def preserve_sign(current: float, magnitude: float) -> float:
    """Apply suggested magnitude without flipping the existing sign/handedness."""
    mag = abs(float(magnitude))
    if float(current) < 0.0:
        return -mag
    return mag


@dataclass
class StationTriangle:
    r_frac: float
    r_m: float
    u_mps: float
    cz_mps: float
    cu2_mps: float
    beta1_ax_deg: float
    beta2_ax_deg: float
    stagger_deg: float
    camber: float
    w1_mps: float
    w2_mps: float
    solidity: float
    df: float
    de_haller: float
    df_ok: bool
    de_haller_ok: bool


@dataclass
class MeanlineSeed:
    duty: DutyPoint
    vortex: str
    sigma: float
    delta: float
    delta_opt: float
    tip_d_suggest_m: float
    cz_mps: float
    stations: list[StationTriangle] = field(default_factory=list)
    note: str = (
        "§20.4 meanline seed — magnitudes only; Lieblein/de Haller are cheap gates, not CFD"
    )
    vortex_n: float | None = None
    hub_cz_ratio: float | None = None
    hub_starved: bool = False
    warnings: list[str] = field(default_factory=list)


def _cu2_distribution(
    vortex: str,
    *,
    y: float,
    omega: float,
    r_m: float,
    r_mid_m: float,
    vortex_n: float = CONTROLLED_N_DEFAULT,
    k: float | None = None,
) -> float:
    """Exit swirl Cu2 [m/s] for axial inlet (Cu1=0), free / forced / controlled vortex."""
    if vortex == "free":
        # r·Cu = Y/ω = const → Cu2 = Y / U = Y / (ω r)
        return y / max(omega * r_m, 1e-12)
    if vortex == "forced":
        # Cu = λ r with λ from mid-radius Euler work: Y = ω λ r_mid²
        lam = y / max(omega * r_mid_m * r_mid_m, 1e-12)
        return lam * r_m
    if vortex == "controlled":
        # r·Cu = K (r/rm)^n  (n=0 free, n=2 solid-body; Vad 2001 power-law form, restated)
        n = float(vortex_n)
        if n < 0.0 or n > 2.0:
            raise ValueError(f"vortex_n must be in [0, 2], got {n}")
        kk = (y / max(omega, 1e-12)) if k is None else float(k)
        return kk * ((r_m / max(r_mid_m, 1e-12)) ** n) / max(r_m, 1e-12)
    raise ValueError(f"vortex must be 'free', 'forced', or 'controlled', got {vortex!r}")


def _trapz(y: list[float], x: list[float]) -> float:
    s = 0.0
    for i in range(len(x) - 1):
        s += 0.5 * (y[i] + y[i + 1]) * (x[i + 1] - x[i])
    return s


def _lin_interp(xs: list[float], ys: list[float], x: float) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i] or 1e-12)
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


def solve_sre_power_law(
    *,
    hub_m: float,
    tip_m: float,
    omega: float,
    q_m3s: float,
    y: float,
    n: float,
    n_r: int = 401,
) -> tuple[list[float], float, list[float], list[float], float]:
    """Simple radial equilibrium for r·Cu2 = K (r/rm)^n (axial inlet, no losses).

    d(Cz2²)/dr = 2 (ω − Cu2/r) d(r·Cu2)/dr  (NASA SP-36 form, as in lead #55).
    K is iterated so the flow-averaged Euler work equals Y. Hub Cz2 is chosen so
    the outlet still carries Q. Returns (r, cz1, cu2, cz2, K).
    """
    if n < 0.0 or n > 2.0:
        raise ValueError(f"vortex_n must be in [0, 2], got {n}")
    if tip_m <= hub_m:
        raise ValueError("tip_m must exceed hub_m")
    cz1 = q_m3s / (math.pi * (tip_m * tip_m - hub_m * hub_m))
    rm = 0.5 * (hub_m + tip_m)
    n_r = max(int(n_r), 5)
    r = [hub_m + i * (tip_m - hub_m) / (n_r - 1) for i in range(n_r)]
    k = y / max(omega, 1e-12)
    cu2: list[float] = [0.0] * n_r
    cz2: list[float] = [cz1] * n_r
    for _ in range(60):
        rcu = [k * ((ri / rm) ** n) for ri in r]
        cu2 = [rcu[i] / r[i] for i in range(n_r)]
        # analytic d(r·Cu)/dr = K n r^{n-1} / rm^n  (0 when n=0)
        if abs(n) < 1e-15:
            deriv = [0.0] * n_r
        else:
            deriv = [k * n * (ri ** (n - 1.0)) / (rm ** n) for ri in r]
        dcz2sq = [2.0 * (omega - cu2[i] / r[i]) * deriv[i] for i in range(n_r)]
        integ = [0.0] * n_r
        for i in range(n_r - 1):
            integ[i + 1] = integ[i] + 0.5 * (dcz2sq[i] + dcz2sq[i + 1]) * (r[i + 1] - r[i])
        lo, hi = 0.0, 5.0 * cz1
        for _bis in range(80):
            h = 0.5 * (lo + hi)
            cz2 = [math.sqrt(max(h * h + integ[i], 0.0)) for i in range(n_r)]
            q = _trapz([cz2[i] * 2.0 * math.pi * r[i] for i in range(n_r)], r)
            if q < q_m3s:
                lo = h
            else:
                hi = h
        ybar = _trapz(
            [omega * rcu[i] * cz2[i] * 2.0 * math.pi * r[i] for i in range(n_r)], r
        ) / max(q_m3s, 1e-12)
        k *= y / max(ybar, 1e-12)
    return r, cz1, cu2, cz2, k


def _chord_at_r(r_m: float, hub_m: float, tip_m: float, chords: dict[float, float]) -> float:
    """Linear interpolation of chord in r_frac (root / mid / tip)."""
    rf = (r_m - hub_m) / (tip_m - hub_m)
    keys = sorted(chords)
    return _lin_interp(keys, [chords[k] for k in keys], rf)


def tip_camber_angle_guard(
    *,
    camber_095: float,
    camber_tip: float,
    stagger_095_deg: float,
    stagger_tip_deg: float,
) -> dict:
    """Warning-only comparison with the public wording of US9004860B2 claim 1.

    The in-tree blade angle is stagger from the *rotation plane*. This is not legal
    advice and not a freedom-to-operate opinion. A warning is not a clearance.
    """
    cam_rise = float(camber_tip) / max(float(camber_095), 1e-12) - 1.0
    d_stag = math.radians(float(stagger_tip_deg) - float(stagger_095_deg))
    trips = bool(cam_rise >= TIP_CAMBER_RISE and d_stag >= TIP_BLADE_ANGLE_RISE_RAD)
    warning = None
    if trips:
        warning = (
            "Warning (not legal advice): tip camber is "
            f"{100.0 * cam_rise:.1f}% above the r/R_tip={TIP_GUARD_R_OVER_RTIP:.2f} "
            f"station and stagger (from the rotation plane) rises {d_stag:.4f} rad "
            "over that last 5% of radius. Compare with the public wording of "
            "US9004860B2 claim 1; this is not a freedom-to-operate opinion."
        )
    return {
        "camber_rise_frac": cam_rise,
        "d_stagger_rad": d_stag,
        "trips": trips,
        "warning": warning,
    }


def velocity_triangle_station(
    *,
    r_frac: float,
    r_m: float,
    omega: float,
    cz: float,
    cu2: float,
    chord_m: float,
    n_blades: int,
) -> StationTriangle:
    """One radius: relative angles, stagger/camber magnitudes, DF / de Haller."""
    u = omega * r_m
    # Relative speeds (axial inlet Cu1=0): Wθ1 = −U, Wθ2 = Cu2 − U
    w1 = math.hypot(cz, u)
    w_theta2 = cu2 - u
    w2 = math.hypot(cz, w_theta2)
    beta1 = math.atan2(u, max(cz, 1e-12))  # from axial, magnitude
    beta2 = math.atan2(abs(w_theta2), max(cz, 1e-12))
    turning = beta1 - beta2
    stag = stagger_from_disk_deg(beta1, beta2)
    sol = solidity(n_blades, chord_m, r_m)
    cam = camber_from_turning_rad(turning, sol, math.degrees(beta2))
    df = lieblein_df(w1, w2, abs(cu2), sol)
    dh = de_haller_ratio(w1, w2)
    return StationTriangle(
        r_frac=float(r_frac),
        r_m=float(r_m),
        u_mps=float(u),
        cz_mps=float(cz),
        cu2_mps=float(cu2),
        beta1_ax_deg=math.degrees(beta1),
        beta2_ax_deg=math.degrees(beta2),
        stagger_deg=stag,
        camber=cam,
        w1_mps=float(w1),
        w2_mps=float(w2),
        solidity=float(sol),
        df=float(df),
        de_haller=float(dh),
        df_ok=df <= DF_LIMIT,
        de_haller_ok=dh >= DE_HALLER_LIMIT,
    )


def seed_from_duty(
    duty: DutyPoint,
    *,
    hub_radius_mm: float,
    tip_radius_mm: float,
    n_blades: int,
    chord_root_mm: float,
    chord_mid_mm: float,
    chord_tip_mm: float,
    vortex: str = "free",
    vortex_n: float = CONTROLLED_N_DEFAULT,
) -> MeanlineSeed:
    """Build Cordier numbers + per-station stagger/camber magnitudes and gates.

    ``vortex="controlled"`` is opt-in (default remains ``"free"``). It uses a
    power-law r·Cu2 = K (r/rm)^n and solves outlet Cz from simple radial
    equilibrium; triangles use the mean of inlet and outlet Cz. Forced and free
    seeds keep today's uniform-Cz behaviour.
    """
    if duty.cfm <= 0.0 or duty.dp_pa <= 0.0 or duty.rpm <= 0.0:
        raise ValueError("duty CFM, ΔP, and RPM must be positive")
    hub_m = float(hub_radius_mm) / 1000.0
    tip_m = float(tip_radius_mm) / 1000.0
    y = duty.specific_work
    q = duty.q_m3s
    omega = duty.omega
    sigma = specific_speed(omega, q, y)
    delta = specific_diameter(2.0 * tip_m, q, y)
    delta_opt = cordier_delta_opt(sigma)
    tip_d_sug = suggest_tip_diameter_m(duty)
    cz = axial_cz(q, hub_m, tip_m)
    r_mid = 0.5 * (hub_m + tip_m)
    chords = {
        0.0: float(chord_root_mm) / 1000.0,
        0.5: float(chord_mid_mm) / 1000.0,
        1.0: float(chord_tip_mm) / 1000.0,
    }
    warnings: list[str] = []
    hub_cz_ratio: float | None = None
    hub_starved = False
    n_used: float | None = None
    sre_r = sre_cu = sre_cz2 = None
    sre_k = None
    if vortex == "controlled":
        n_used = float(vortex_n)
        sre_r, _cz1, sre_cu, sre_cz2, sre_k = solve_sre_power_law(
            hub_m=hub_m, tip_m=tip_m, omega=omega, q_m3s=q, y=y, n=n_used,
        )
        hub_cz_ratio = sre_cz2[0] / max(cz, 1e-12)
        hub_starved = bool(hub_cz_ratio < HUB_CZ_STARVE)
        if hub_starved:
            warnings.append(
                f"Hub outlet Cz is {hub_cz_ratio:.2f}× the mean "
                f"(threshold {HUB_CZ_STARVE:.2f}); n≥1 typically starves the hub on this duty."
            )
        warnings.append(
            "Caveat (Vad & Horváth, ASME GT2008-50333, abstract only; the paper is not "
            "CC BY): CVD rotors tend to stall earlier than free-vortex designs; forward "
            "sweep is a published remedy. Pair with the existing sickle/sweep controls."
        )
    stations: list[StationTriangle] = []
    for rf, ch in chords.items():
        r = hub_m + rf * (tip_m - hub_m)
        if vortex == "controlled":
            cu2 = _lin_interp(sre_r, sre_cu, r)
            cz_st = 0.5 * (cz + _lin_interp(sre_r, sre_cz2, r))
        else:
            cu2 = _cu2_distribution(vortex, y=y, omega=omega, r_m=r, r_mid_m=r_mid)
            cz_st = cz
        stations.append(
            velocity_triangle_station(
                r_frac=rf,
                r_m=r,
                omega=omega,
                cz=cz_st,
                cu2=cu2,
                chord_m=ch,
                n_blades=int(n_blades),
            )
        )
    # Tip-camber / blade-angle warning (r/R_tip = 0.95 → tip). Evaluated on the
    # seed distribution, including free/forced, so a later camber interpolate
    # can be compared the same way.
    r_095 = TIP_GUARD_R_OVER_RTIP * tip_m
    rf_095 = (r_095 - hub_m) / (tip_m - hub_m)
    ch_095 = _chord_at_r(r_095, hub_m, tip_m, chords)
    if vortex == "controlled":
        cu_095 = _lin_interp(sre_r, sre_cu, r_095)
        cz_095 = 0.5 * (cz + _lin_interp(sre_r, sre_cz2, r_095))
        cu_tip = _lin_interp(sre_r, sre_cu, tip_m)
        cz_tip = 0.5 * (cz + _lin_interp(sre_r, sre_cz2, tip_m))
    else:
        cu_095 = _cu2_distribution(vortex, y=y, omega=omega, r_m=r_095, r_mid_m=r_mid)
        cz_095 = cz
        cu_tip = _cu2_distribution(vortex, y=y, omega=omega, r_m=tip_m, r_mid_m=r_mid)
        cz_tip = cz
    st_095 = velocity_triangle_station(
        r_frac=rf_095, r_m=r_095, omega=omega, cz=cz_095, cu2=cu_095,
        chord_m=ch_095, n_blades=int(n_blades),
    )
    st_tip = velocity_triangle_station(
        r_frac=1.0, r_m=tip_m, omega=omega, cz=cz_tip, cu2=cu_tip,
        chord_m=chords[1.0], n_blades=int(n_blades),
    )
    guard = tip_camber_angle_guard(
        camber_095=st_095.camber,
        camber_tip=st_tip.camber,
        stagger_095_deg=st_095.stagger_deg,
        stagger_tip_deg=st_tip.stagger_deg,
    )
    if guard["warning"]:
        warnings.append(guard["warning"])
    if vortex == "forced":
        warnings.append(
            "Forced seed keeps uniform axial Cz (in-tree behaviour; not consistent "
            "with simple radial equilibrium — QA #69). Use vortex='controlled' with "
            "n=2 for an SRE-consistent solid-body swirl."
        )
    return MeanlineSeed(
        duty=duty,
        vortex=vortex,
        sigma=sigma,
        delta=delta,
        delta_opt=delta_opt,
        tip_d_suggest_m=tip_d_sug,
        cz_mps=cz,
        stations=stations,
        vortex_n=n_used,
        hub_cz_ratio=hub_cz_ratio,
        hub_starved=hub_starved,
        warnings=warnings,
    )


def format_meanline_seed(seed: MeanlineSeed) -> list[str]:
    """Human-readable cockpit lines."""
    d = seed.duty
    lines = [
        (
            f"§20.4 seed @ {d.cfm:.0f} CFM / {d.dp_pa:.0f} Pa / {d.rpm:.0f} RPM "
            f"({seed.vortex}-vortex)"
        ),
        (
            f"σ={seed.sigma:.3f}  δ={seed.delta:.3f}  δ_opt≈{seed.delta_opt:.3f}  "
            f"D_sug≈{1000.0 * seed.tip_d_suggest_m:.1f} mm  Cz={seed.cz_mps:.2f} m/s"
        ),
    ]
    for st in seed.stations:
        tag = {0.0: "root", 0.5: "mid", 1.0: "tip"}.get(st.r_frac, f"r{st.r_frac}")
        gates = []
        gates.append("DF✓" if st.df_ok else f"DF✗({st.df:.2f}>{DF_LIMIT})")
        gates.append("dH✓" if st.de_haller_ok else f"dH✗({st.de_haller:.2f}<{DE_HALLER_LIMIT})")
        lines.append(
            f"  {tag}: stagger {st.stagger_deg:.1f}°  camber {st.camber:.3f}  "
            f"σ_sol={st.solidity:.2f}  {' '.join(gates)}"
        )
    if seed.vortex == "controlled" and seed.vortex_n is not None:
        lines[0] = lines[0].replace(
            "(controlled-vortex)", f"(controlled-vortex n={seed.vortex_n:g})"
        )
        if seed.hub_cz_ratio is not None:
            flag = " STARVED" if seed.hub_starved else ""
            lines.append(
                f"  hub Cz2 / mean = {seed.hub_cz_ratio:.2f}×{flag}  "
                f"(starve < {HUB_CZ_STARVE:.2f})"
            )
    for w in seed.warnings:
        lines.append(w)
    lines.append(seed.note)
    return lines


def station_magnitudes(seed: MeanlineSeed) -> dict[str, float]:
    """Flat stagger/camber magnitudes for root/mid/tip (always ≥ 0)."""
    by_rf = {st.r_frac: st for st in seed.stations}
    out: dict[str, float] = {}
    for rf, name in ((0.0, "root"), (0.5, "mid"), (1.0, "tip")):
        st = by_rf[rf]
        out[f"stagger_{name}"] = float(st.stagger_deg)
        out[f"camber_{name}"] = float(st.camber)
    return out


# ---------------------------------------------------------------------------
# Lead #71: free-vortex optimal hub-to-tip ratio (Wang & Kruyt 2022 Eq. 17)
# ---------------------------------------------------------------------------
# Formulae restated from Wang & Kruyt, J. Fluids Eng. 144(8):081201 (2022),
# author copy opened 2026-11-25. ASME copyright: cite, do not copy text.
# Identical to the Strscheletzky (axially unlimited) backflow criterion (Eck).
# Applies to a *free-vortex* rotor only (in-tree lead #69 exponent n=0;
# some literature writes r^n Cu = const with n=1 for the same case).
# Default pressure coefficient uses the *static* ΔP as a stand-in for ψ_tt;
# callers may pass a total-pressure value. Out-of-range duties (ideal η_ts ≤ 0,
# typically near free air) return None and must not warn or centre Optuna.

ETA_H_DEFAULT = 0.85  # hydraulic efficiency assumed in Wang & Kruyt's examples
KAPPA_OPT_LO = 0.02
KAPPA_OPT_HI = 0.98


def flow_pressure_coefficients(
    q_m3s: float,
    dp_pa: float,
    rpm: float,
    tip_radius_m: float,
    rho: float = RHO_AMCA,
) -> tuple[float, float]:
    """φ = Q / (U_tip π R_tip²), ψ = ΔP / (½ ρ U_tip²).

    Matches Wang & Kruyt Eq. (15): u_x2 = φ/(1−j²), u_θ2 = ψ_tt/(2 η_h r*).
    ``dp_pa`` is whatever pressure the caller wants in ψ (static stand-in or total).
    """
    if tip_radius_m <= 0.0 or rpm <= 0.0:
        raise ValueError("tip_radius_m and rpm must be positive")
    omega = float(rpm) * 2.0 * math.pi / 60.0
    u_tip = omega * float(tip_radius_m)
    phi = float(q_m3s) / (math.pi * omega * tip_radius_m ** 3)
    psi = float(dp_pa) / (0.5 * float(rho) * u_tip * u_tip)
    return phi, psi


def eta_ts_ideal_free_vortex(
    kappa: float, phi: float, psi_tt: float, eta_h: float = ETA_H_DEFAULT,
) -> float:
    """Ideal total-to-static efficiency for a free-vortex rotor (Eq. 16, restated)."""
    k = float(kappa)
    if k <= 0.0 or k >= 1.0 or float(psi_tt) == 0.0:
        return float("nan")
    ax = (float(phi) / (1.0 - k * k)) ** 2
    sw = (float(psi_tt) / float(eta_h)) ** 2 * (-math.log(k)) / (2.0 * (1.0 - k * k))
    return float(eta_h) * (float(psi_tt) - (ax + sw)) / float(psi_tt)


def _eq17_rhs(kappa: float) -> float | None:
    """Right-hand side of Eq. 17; None if the radicand is not positive."""
    k = float(kappa)
    if k <= 0.0 or k >= 1.0:
        return None
    rad = (1.0 - k * k) ** 2 / (2.0 * k * k) + (1.0 - k * k) * math.log(k)
    if rad <= 0.0:
        return None
    return 0.5 * math.sqrt(rad)


def kappa_opt_free_vortex(
    phi: float,
    psi_tt: float,
    eta_h: float = ETA_H_DEFAULT,
) -> float | None:
    """Optimal hub-to-tip ratio j_opt for a free-vortex rotor (Eq. 17, bisection).

    Returns None when the stationary point is not a usable design: non-positive
    φ or ψ_tt, or ideal η_ts at the stationary point ≤ 0 (the formula's
    breakdown near free air / a tiny pressure coefficient). Callers must not
    emit ``hub_backflow_risk`` or centre an Optuna range on a None result.
    """
    if float(phi) <= 0.0 or float(psi_tt) <= 0.0 or float(eta_h) <= 0.0:
        return None
    target = float(eta_h) * float(phi) / float(psi_tt)
    lo, hi = KAPPA_OPT_LO, KAPPA_OPT_HI
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        rhs = _eq17_rhs(mid)
        if rhs is None or rhs > target:
            lo = mid
        else:
            hi = mid
    kappa = 0.5 * (lo + hi)
    eta = eta_ts_ideal_free_vortex(kappa, phi, psi_tt, eta_h)
    if not (eta == eta) or eta <= 0.0:
        return None
    return kappa


def hub_backflow_risk(
    kappa: float,
    phi: float,
    psi_tt: float,
    eta_h: float = ETA_H_DEFAULT,
) -> dict:
    """Warning-only Strscheletzky / Eq. 17 check.

    ``risk`` is True only when κ_opt exists (in-range) and the actual hub-to-tip
    ratio is below it. Out-of-range duties never warn. This is a different test
    from the lead #55/#69 ``hub_starved`` flag (SRE Cz2_hub/mean < 0.4) and
    must not overwrite it.
    """
    k_opt = kappa_opt_free_vortex(phi, psi_tt, eta_h)
    in_range = k_opt is not None
    risk = bool(in_range and float(kappa) < k_opt)
    warning = None
    if risk:
        warning = (
            f"Hub-to-tip ratio {float(kappa):.3f} is below the free-vortex "
            f"optimum {k_opt:.3f} (Wang & Kruyt 2022 Eq. 17 / Strscheletzky). "
            "Expect a hub dead-water / backflow region at this duty. "
            "Warning only; free-vortex idealisation; not a CFD result."
        )
    return {
        "kappa_opt": k_opt,
        "in_range": in_range,
        "risk": risk,
        "warning": warning,
    }


def centred_hub_radius_range(
    kappa_opt: float | None,
    tip_radius_mm: float,
    *,
    width_mm: float = 8.0,
    lo_mm: float = 17.0,
    hi_mm: float = 28.0,
    mount_min_mm: float | None = None,
) -> tuple[float, float]:
    """Opt-in Optuna hub-radius window centred on κ_opt * tip.

    Default width is 8 mm, clamped to ``search_space.EXTENDED['hub_radius']``
    (17–28 mm). An 11 mm window would fill that bound and not actually centre.
    If ``kappa_opt`` is None (out of range), the incoming (lo, hi) bounds are
    returned unchanged (after an optional mount-minimum clamp). Off by default
    at every call site.
    """
    lo = float(lo_mm)
    hi = float(hi_mm)
    if mount_min_mm is not None:
        lo = max(lo, float(mount_min_mm))
    if hi < lo:
        hi = lo
    if kappa_opt is None or tip_radius_mm <= 0.0:
        return (lo, hi)
    mid = min(max(float(kappa_opt) * float(tip_radius_mm), lo), hi)
    half = 0.5 * float(width_mm)
    a = max(lo, mid - half)
    b = min(hi, mid + half)
    if b <= a:
        return (lo, hi)
    return (a, b)


def format_hub_ratio_check(
    kappa: float,
    phi: float,
    psi_tt: float,
    eta_h: float = ETA_H_DEFAULT,
) -> list[str]:
    """Human-readable lines for an opt-in duty-check. Empty if out of range."""
    chk = hub_backflow_risk(kappa, phi, psi_tt, eta_h)
    if not chk["in_range"]:
        return [
            "Hub-to-tip check skipped: Eq. 17 is out of range at this duty "
            "(ideal free-vortex η_ts ≤ 0; typical near free air)."
        ]
    lines = [
        f"Free-vortex κ_opt={chk['kappa_opt']:.3f} (Eq. 17); actual κ={float(kappa):.3f}"
    ]
    if chk["warning"]:
        lines.append(chk["warning"])
    return lines
