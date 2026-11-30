"""Optional Gurney flap (trailing-edge pressure-side lip) helpers.

A Gurney flap is a short right-angle lip at the trailing edge, typically 1–2.5 %
of local chord (~0.5–0.9 mm on a Stock 120 mm tip). Literature (Chen et al. 2018,
CC BY; cite/restate only) measured about +6 / +12 % total pressure at 1.25 / 2.5 %
chord on a 300 mm fan, with efficiency lower everywhere. This module is opt-in
(default off). The BEM polar wrapper may *rank* pressure; it must not be used to
claim an efficiency gain — CFD scores the trade (finer trailing-edge cells).

Lift model: Traub (2014/2015) AIAA J., doi:10.2514/1.J053234, Eq. 4 as quoted
publicly (paywalled; formula only):

    Cl = Cla * (alpha - alpha_ZL0 + 25.8° * sqrt(h/c))
         / (1 - 9.4 * Cla * sqrt(h/c))

    (A0 = -9.4, A1 = -25.8, degree units)

Low-Re effectiveness ``eta`` (default 0.5) is an uncalibrated scale at PC-fan
Re 2–5e4 (Jain et al. 2015, CC BY 3.0, cite only: extra camber shrinks as Re
drops toward 3e4). No assumed profile-drag add-on is applied here: an extra
ΔCd term is unsourced, and the default Euler BEM treats drag swirl as useful
work (fan_bem.py:199), so adding drag would *raise* reported pressure and
efficiency. The opt-in ``pressure_model="axial_force"`` already has the
correct drag sign; this lead does not change the default Euler model.

Math reimplemented in our own words. Not legal advice. Indian patent 563312
(1–2 % chord moulded flaps; India only; official-register status unverified)
is flagged in the lead notes, not in this runtime module.
"""

from __future__ import annotations

import math
from typing import Callable

# Traub (2014/2015) public constants, degree units. Cite-only.
TRAUB_A0 = -9.4
TRAUB_A1 = -25.8  # deg; zero-lift shift is -A1 * sqrt(h/c) in Traub's form

# fansim analytic low-Re lift slope ~ 0.88 * 2π per radian, expressed per degree
# so it matches Traub's degree-fitted A0 (same construction as the 2026-11-30 scout).
CLA_PER_DEG = 2.0 * math.pi * 0.88 * math.pi / 180.0

DEFAULT_ETA = 0.5          # uncalibrated at Re < ~6e4
DEFAULT_R_FROM = 0.5       # outer half-span (Stock 2.5 % then clears a 0.6 mm nozzle)
DEFAULT_R_TO = 1.0
MAX_H_FRAC = 0.03          # search / slider cap (Chen's 5 % flattened; also a printability friend)
HIGH_STATIC_PRESETS = frozenset({"heatsink", "radiator"})
HIGH_STATIC_LOAD_PA = 20.0  # heatsink; radiator is 35 Pa

# Lip thickness as a chord fraction used only for the loft bump (one nozzle on a
# ~34 mm tip is ~0.018 c at 0.6 mm). Clamped so the bump stays near the TE.
DEFAULT_T_FRAC = 0.02

PolarFn = Callable[..., tuple[float, float]]


def gurney_is_on(params_or_feat) -> bool:
    """True when a Gurney height is set (Features or BladeParams)."""
    feat = getattr(params_or_feat, "features", params_or_feat)
    try:
        return float(getattr(feat, "gurney_h_frac", 0.0) or 0.0) > 0.0
    except (TypeError, ValueError):
        return False


def gurney_span(feat) -> tuple[float, float]:
    lo = float(getattr(feat, "gurney_r_from", DEFAULT_R_FROM) or 0.0)
    hi = float(getattr(feat, "gurney_r_to", DEFAULT_R_TO) or 1.0)
    lo = max(0.0, min(1.0, lo))
    hi = max(0.0, min(1.0, hi))
    if hi < lo:
        lo, hi = hi, lo
    return lo, hi


def gurney_eta(feat) -> float:
    raw = getattr(feat, "gurney_eta", DEFAULT_ETA)
    try:
        val = float(raw if raw is not None else DEFAULT_ETA)
    except (TypeError, ValueError):
        val = DEFAULT_ETA
    return max(0.0, min(1.0, val))


def traub_shift(h_frac: float, eta: float = DEFAULT_ETA) -> tuple[float, float]:
    """Return ``(dalpha_rad, slope_factor)`` for a flap of height ``h_frac`` chord.

    ``dalpha_rad`` is added to incidence (zero-lift shift). ``slope_factor``
    multiplies Cl. Both are 0-shift / 1.0 when h_frac or eta is 0.
    """
    hc = max(0.0, float(h_frac))
    eff = max(0.0, float(eta))
    if hc <= 0.0 or eff <= 0.0:
        return 0.0, 1.0
    s = math.sqrt(hc)
    dalpha_rad = math.radians(eff * (-TRAUB_A1) * s)
    slope = 1.0 / (1.0 + TRAUB_A0 * CLA_PER_DEG * eff * s)
    return dalpha_rad, slope


def wrap_polar_for_gurney(polar: PolarFn, params_or_feat, *, kd: float = 0.0) -> PolarFn:
    """Return ``polar`` unchanged if the flap is off; otherwise apply Traub.

    ``kd`` is kept for characterisation tests only. Production callers must
    leave it at 0 — a drag add-on is unsourced, and default Euler BEM would
    treat it as useful work.
    """
    feat = getattr(params_or_feat, "features", params_or_feat)
    if not gurney_is_on(feat):
        return polar
    hc = float(feat.gurney_h_frac)
    dalpha, slope = traub_shift(hc, gurney_eta(feat))
    add_cd = float(kd) * hc

    def wrapped(alpha, camb, re=None, **kw):
        cl0, cd0 = polar(alpha + dalpha, camb, re=re, **kw)
        return cl0 * slope, cd0 + add_cd

    return wrapped


def bem_efficiency_trusted(params_or_feat) -> bool:
    """BEM efficiency is not a trustworthy scorer while a flap is on."""
    return not gurney_is_on(params_or_feat)


def report_bem_efficiency(params_or_feat, raw_eta: float,
                          baseline_eta: float | None = None) -> tuple[float, bool]:
    """Return ``(eta_to_show, trusted)``.

    When the flap is on, never report an efficiency *gain* over ``baseline_eta``.
    If no baseline is given, the raw value is returned with ``trusted=False`` so
    a caller cannot honestly advertise it as a benefit. CFD remains the scorer.
    """
    raw = float(raw_eta)
    if bem_efficiency_trusted(params_or_feat):
        return raw, True
    if baseline_eta is None:
        return raw, False
    return min(raw, float(baseline_eta)), False


def gurney_height_mm(chord_mm: float, h_frac: float) -> float:
    return max(0.0, float(chord_mm)) * max(0.0, float(h_frac))


def min_gurney_height_mm(params) -> float:
    """Smallest lip height (mm) on the flapped span, or 0 if the flap is off."""
    feat = params.features
    if not gurney_is_on(feat):
        return 0.0
    lo, hi = gurney_span(feat)
    hc = float(feat.gurney_h_frac)
    heights = []
    for s in params.stations:
        rf = float(s.r_frac)
        if lo - 1e-12 <= rf <= hi + 1e-12:
            heights.append(gurney_height_mm(s.chord, hc))
    if heights:
        return min(heights)
    # No control station inside the span: interpolate the nearer ends.
    st = sorted(params.stations, key=lambda s: s.r_frac)
    if not st:
        return 0.0
    # linear in r_frac between neighbouring stations at lo and hi
    def chord_at(rf: float) -> float:
        if rf <= st[0].r_frac:
            return float(st[0].chord)
        if rf >= st[-1].r_frac:
            return float(st[-1].chord)
        for a, b in zip(st, st[1:]):
            if a.r_frac <= rf <= b.r_frac:
                t = (rf - a.r_frac) / max(b.r_frac - a.r_frac, 1e-12)
                return float(a.chord) + t * (float(b.chord) - float(a.chord))
        return float(st[-1].chord)
    return min(gurney_height_mm(chord_at(lo), hc), gurney_height_mm(chord_at(hi), hc))


def gurney_conflicts_with_serrations(params_or_feat) -> bool:
    feat = getattr(params_or_feat, "features", params_or_feat)
    if not gurney_is_on(feat):
        return False
    return float(getattr(feat, "serration_amp", 0.0) or 0.0) > 0.0 and int(
        getattr(feat, "serration_waves", 0) or 0) > 0


def check_gurney_printability(params, nozzle_mm: float) -> tuple[bool, str]:
    """Hard gate: lip height must be at least one nozzle width on the flapped span.

    Also rejects a Gurney stacked on TE serrations (both occupy the trailing edge).
    A lip between 1 and 2 nozzle widths is printable as a single-bead wall but is
    a difficulty warning (see ``gurney_detail_warning``), not a hard fail.
    """
    feat = params.features
    if not gurney_is_on(feat):
        return True, ""
    if gurney_conflicts_with_serrations(feat):
        return False, ("Gurney flap and trailing-edge serrations are both on; "
                       "they share the trailing edge — pick one")
    h = min_gurney_height_mm(params)
    noz = float(nozzle_mm)
    if h + 1e-12 < noz:
        return False, (f"Gurney lip {h:.2f} mm < one nozzle width {noz:.2f} mm "
                       f"(raise h/c, restrict the flap to the outer span, or use a finer nozzle)")
    return True, ""


def gurney_detail_warning(params, nozzle_mm: float) -> str:
    """Non-fatal note when the lip is thinner than two nozzle widths."""
    if not gurney_is_on(params):
        return ""
    h = min_gurney_height_mm(params)
    noz = float(nozzle_mm)
    if noz <= 0:
        return ""
    if h < 2.0 * noz:
        return (f"Gurney lip {h:.2f} mm is {h / noz:.1f} nozzle widths "
                f"(under ~2×{noz:.2f} mm FDM detail; expect a rounded single-bead wall)")
    return ""


def te_refine_cell_mm(h_mm: float) -> float:
    """Suggested trailing-edge cell size (mm) so a lip of height ``h_mm`` is resolved.

    About 1/4 of the lip height, clamped to 0.10–0.20 mm as the scout recommended.
    Not a mesh run — a hint for the CFD case setup.
    """
    h = max(0.0, float(h_mm))
    if h <= 0.0:
        return 0.0
    return max(0.10, min(0.20, 0.25 * h))


def gurney_allowed_for_search(*, preset: str | None = None,
                              load_pa: float | None = None) -> bool:
    """High-static presets only (heatsink / radiator, or a load of at least 20 Pa)."""
    if preset is not None:
        return str(preset) in HIGH_STATIC_PRESETS
    if load_pa is not None:
        return float(load_pa) >= HIGH_STATIC_LOAD_PA
    return False


GURNEY_CAPTION = (
    "Gurney flap: optional trailing-edge lip (1–2.5 % of chord) for high-static "
    "(heatsink / radiator) presets only. Off by default. BEM may rank pressure "
    "but must not be trusted for efficiency — score the trade with CFD and a "
    "finer trailing-edge mesh (~0.1–0.2 mm cells). Chen et al. 2018 measured "
    "+6–12 % pressure and lower efficiency; one LES (Li 2020, abstract) said "
    "+12–13 dB. A 0.5–0.9 mm lip can fail a 0.6 mm nozzle (1.25 % is below one "
    "width; 2.5 % is about 1.4 widths at the Stock tip). Prefer the outer span."
)
