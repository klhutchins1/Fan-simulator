"""Optional NeuralFoil polar backend for BEM / BEMT (§19.15 / §20.2).

Maps station (camber, thickness) to a NACA 4-digit section and evaluates Cl/Cd via
NeuralFoil. Requires ``uv sync --extra neuralfoil``. Default BEMT path stays on the
vendored UIUC tables; call :func:`set_polar_backend` or set ``FANSIM_POLAR_BACKEND=neuralfoil``.

**α coverage (proven engineering 360°):**

- **NeuralFoil-native** band: ``ALPHA_NF_MIN``…``ALPHA_NF_MAX`` (±25°). Raw NeuralFoil
  values are used here (camber asymmetry preserved).
- **Outside that band** through ±180°: Viterna–Corrigan post-stall extrapolation
  (NREL / AeroDyn style) matched at the NF band edge, with reverse-flow mirroring
  near ±180° back onto the NF band. Flat-plate asymptote ``CD_MAX`` at ±90°.

Raw NeuralFoil alone returns finite numbers past ±25° but is **not** physical there
(e.g. Cd ≪ 1 at 90°) — do not treat unextended NF as a 360° claim.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

_MODEL_SIZE = "medium"
# NeuralFoil-native evaluation band (trusted attached / near-stall).
ALPHA_NF_MIN = -25.0
ALPHA_NF_MAX = 25.0
# Full-circle wrap targets after Viterna extension (§20.2 proven 360°).
ALPHA_DEG_MIN = -180.0
ALPHA_DEG_MAX = 180.0
# Soft thin-airfoil stall onset used for stalled / cl_cap parity with the table path.
STALL_ALPHA_DEG = 12.0
# Viterna aspect-ratio proxy → CD_MAX = 1.11 + 0.018·AR (NREL AirfoilPrep default form).
VITERNA_AR = 10.0
CD_MAX = 1.11 + 0.018 * VITERNA_AR


def neuralfoil_available() -> bool:
    try:
        import neuralfoil  # noqa: F401
        import aerosandbox  # noqa: F401
        return True
    except ImportError:
        return False


def naca4_name(camber: float, thickness: float, *, camber_pos: float = 0.4) -> str:
    """NACA 4-digit name from max-camber / thickness fractions (camber_pos fixed at 0.4)."""
    m = int(round(max(0.0, min(0.09, float(camber))) * 100.0))
    p = int(round(max(0.1, min(0.9, float(camber_pos))) * 10.0))
    tt = int(round(max(0.01, min(0.40, float(thickness))) * 100.0))
    return f"naca{m}{p}{tt:02d}"


def _wrap_alpha_deg(alpha_deg: float) -> float:
    """Wrap to (-180, 180]."""
    x = ((float(alpha_deg) + 180.0) % 360.0) - 180.0
    return 180.0 if x == -180.0 else x


# Last NeuralFoil analysis_confidence (0-1) from this process, or None. Opt-in callers can warn
# below CONFIDENCE_WARN. The default return of section_neuralfoil is unchanged (no extra field).
_LAST_CONFIDENCE: float | None = None
CONFIDENCE_WARN = 0.8


def last_analysis_confidence() -> float | None:
    """Most recent NeuralFoil ``analysis_confidence``, or None if none has been run."""
    return _LAST_CONFIDENCE


def _record_confidence(conf: float | None) -> None:
    global _LAST_CONFIDENCE
    _LAST_CONFIDENCE = conf


@lru_cache(maxsize=8192)
def _nf_cl_cd_cached(naca: str, alpha_deg: float, re_log10: float, model_size: str,
                     te_key: float | None) -> tuple[float, float, float | None]:
    import aerosandbox as asb
    import neuralfoil as nf

    re = 10.0 ** float(re_log10)
    if te_key is None:
        # Default path: unchanged. asb.Airfoil(naca) keeps the section's native TE thickness
        # (about 0.21 % chord for NACA 4410), then NeuralFoil's get_aero_from_airfoil.
        af = asb.Airfoil(naca)
        out = nf.get_aero_from_airfoil(
            af, alpha=float(alpha_deg), Re=re, model_size=model_size,
        )
    else:
        k = asb.Airfoil(naca).to_kulfan_airfoil(n_weights_per_side=8)
        kp = dict(
            lower_weights=k.lower_weights,
            upper_weights=k.upper_weights,
            leading_edge_weight=k.leading_edge_weight,
            TE_thickness=float(te_key),
        )
        out = nf.get_aero_from_kulfan_parameters(
            kp, alpha=float(alpha_deg), Re=re, model_size=model_size,
        )
    try:
        conf = float(np.asarray(out["analysis_confidence"]).ravel()[0])
    except (KeyError, TypeError, ValueError, IndexError):
        conf = None
    cl = float(np.asarray(out["CL"]).ravel()[0])
    cd = float(np.asarray(out["CD"]).ravel()[0])
    return cl, max(cd, 1e-4), conf


def _nf_cl_cd(naca: str, alpha_deg: float, re_log10: float, model_size: str,
              te_thickness_frac: float | None = None) -> tuple[float, float]:
    te_key = None if te_thickness_frac is None else float(te_thickness_frac)
    cl, cd, conf = _nf_cl_cd_cached(naca, alpha_deg, re_log10, model_size, te_key)
    _record_confidence(conf)
    return cl, cd


def _viterna_coeffs(
    alpha_match_deg: float, cl_match: float, cd_match: float, cd_max: float
) -> tuple[float, float, float, float]:
    """Viterna–Corrigan A1, A2, B1, B2 matched at ``alpha_match_deg`` (> 0)."""
    a = math.radians(float(alpha_match_deg))
    s, c = math.sin(a), math.cos(a)
    if abs(c) < 1e-9:
        raise ValueError("Viterna match angle must be away from ±90°")
    a1 = float(cd_max) / 2.0
    b1 = float(cd_max)
    a2 = (float(cl_match) - float(cd_max) * s * c) * s / (c * c)
    b2 = (float(cd_match) - float(cd_max) * s * s) / c
    return a1, a2, b1, b2


def _viterna_eval(
    alpha_deg: float, a1: float, a2: float, b1: float, b2: float
) -> tuple[float, float]:
    a = math.radians(float(alpha_deg))
    s, c = math.sin(a), math.cos(a)
    if abs(s) < 1e-12:
        return 0.0, max(b2 * c, 1e-4)
    cl = a1 * math.sin(2.0 * a) + a2 * c * c / s
    cd = b1 * s * s + b2 * c
    return float(cl), max(float(cd), 1e-4)


def _extend_positive(
    alpha_abs_deg: float,
    naca: str,
    re_key: float,
    model_size: str,
    cl_match: float,
    cd_match: float,
) -> tuple[float, float]:
    """Cl/Cd for α in (ALPHA_NF_MAX, 180] using Viterna + reverse NF mirror."""
    a = float(alpha_abs_deg)
    am = ALPHA_NF_MAX
    ah = 180.0 - am
    if a <= 90.0:
        return _viterna_eval(a, *_viterna_coeffs(am, cl_match, cd_match, CD_MAX))
    if a < ah:
        return _viterna_eval(a, *_viterna_coeffs(ah, -cl_match, cd_match, CD_MAX))
    # Reverse-flow trust mirror onto NeuralFoil band: α' = α − 180 ∈ [-AM, 0].
    ap = a - 180.0
    return _nf_cl_cd(naca, round(ap, 2), re_key, model_size)


def section_neuralfoil(
    alpha_rad: float,
    camber: float,
    re: float | None,
    thickness: float = 0.12,
    *,
    model_size: str = _MODEL_SIZE,
    te_thickness_frac: float | None = None,
) -> tuple[float, float, bool, float] | None:
    """Return `(cl, cd, stalled, cl_cap)` or ``None`` if NeuralFoil is unavailable / fails.

    ``te_thickness_frac`` is the trailing-edge thickness as a fraction of chord (NeuralFoil's
    ``TE_thickness``). ``None`` (the default) keeps the NACA section's native sharp-ish edge.
    """
    if re is None or float(re) <= 0.0 or not neuralfoil_available():
        return None
    a_deg = _wrap_alpha_deg(math.degrees(float(alpha_rad)))
    re_c = max(1.0e4, min(1.0e6, float(re)))
    naca = naca4_name(camber, thickness)
    re_key = round(math.log10(re_c), 3)
    try:
        if ALPHA_NF_MIN <= a_deg <= ALPHA_NF_MAX:
            cl, cd = _nf_cl_cd(naca, round(a_deg, 2), re_key, model_size,
                               te_thickness_frac=te_thickness_frac)
        else:
            cl_m, cd_m = _nf_cl_cd(naca, round(ALPHA_NF_MAX, 2), re_key, model_size,
                                   te_thickness_frac=te_thickness_frac)
            cl, cd = _extend_positive(abs(a_deg), naca, re_key, model_size, cl_m, cd_m)
            if a_deg < 0.0:
                cl = -cl
        # cl_cap at stall-onset α so Prandtl–Glauert in bemt stays bounded like the table path.
        stall_a = math.copysign(STALL_ALPHA_DEG, a_deg if a_deg != 0.0 else 1.0)
        cl_stall, _cd_stall = _nf_cl_cd(naca, round(stall_a, 2), re_key, model_size,
                                        te_thickness_frac=te_thickness_frac)
    except Exception:  # noqa: BLE001 - polar miss must fall through to tables/analytic
        return None
    stalled = abs(a_deg) >= STALL_ALPHA_DEG
    cl_cap = abs(cl_stall)
    return cl, cd, stalled, cl_cap


# --- Trailing-edge boundary layer (research lead #92, opt-in input stage for a BPM noise term) ---
# NeuralFoil returns theta, H and ue/vinf at ``Data.N`` = 32 mid-point stations per side. The last
# one sits at x/c = 0.984375 (cell mid-point), NOT exactly at the trailing edge; displacement
# thickness is ``delta* = theta * H``. Nothing in the BEM / polar path calls this function.
def section_te_boundary_layer(
    alpha_deg: float,
    camber: float,
    re: float,
    thickness: float = 0.12,
    *,
    camber_pos: float = 0.4,
    n_crit: float = 9.0,
    model_size: str = _MODEL_SIZE,
    extrapolate_to_te: bool = False,
) -> dict | None:
    """Trailing-edge BL of a NACA-4 section from NeuralFoil, chord-normalised, or ``None``.

    Returns ``dstar_upper`` / ``dstar_lower`` (delta*/c on the convex / concave side), ``theta_*``,
    ``H_*``, ``xtr_upper`` / ``xtr_lower`` (transition x/c, 1.0 = still laminar at the edge),
    ``confidence`` (NeuralFoil's analysis_confidence, a convergence classifier, not an error bar),
    ``cl`` and ``x_te_station``. With ``extrapolate_to_te`` the last two stations are extended
    linearly to x/c = 1 (clamped to >= the last station's value).
    """
    if re is None or float(re) <= 0.0 or not neuralfoil_available():
        return None
    try:
        import aerosandbox as asb
        import neuralfoil as nf

        naca = naca4_name(camber, thickness, camber_pos=camber_pos)
        out = nf.get_aero_from_airfoil(
            asb.Airfoil(naca), alpha=float(alpha_deg), Re=float(re),
            n_crit=float(n_crit), model_size=model_size,
        )
        n = int(nf.bl_x_points.size)
        xs = np.asarray(nf.bl_x_points, float)

        def side(prefix: str) -> tuple[float, float, float]:
            th = np.array([float(np.ravel(out[f"{prefix}_bl_theta_{i}"])[0]) for i in (n - 2, n - 1)])
            hh = np.array([float(np.ravel(out[f"{prefix}_bl_H_{i}"])[0]) for i in (n - 2, n - 1)])
            ds = th * hh
            if extrapolate_to_te:
                slope = (ds[1] - ds[0]) / (xs[-1] - xs[-2])
                d_te = max(ds[1], ds[1] + slope * (1.0 - xs[-1]))
            else:
                d_te = ds[1]
            return float(d_te), float(th[1]), float(hh[1])

        du, tu, hu = side("upper")
        dl, tl, hl = side("lower")
        res = {
            "dstar_upper": du, "dstar_lower": dl, "theta_upper": tu, "theta_lower": tl,
            "H_upper": hu, "H_lower": hl,
            "xtr_upper": float(np.ravel(out["Top_Xtr"])[0]),
            "xtr_lower": float(np.ravel(out["Bot_Xtr"])[0]),
            "confidence": float(np.ravel(out["analysis_confidence"])[0]),
            "cl": float(np.ravel(out["CL"])[0]),
            "x_te_station": float(xs[-1]) if not extrapolate_to_te else 1.0,
        }
    except Exception:  # noqa: BLE001 - optional backend must never break a caller
        return None
    if not all(np.isfinite(v) for v in res.values()) or res["dstar_upper"] <= 0 or res["dstar_lower"] <= 0:
        return None
    return res
