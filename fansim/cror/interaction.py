"""Rotor–rotor interaction tones for a counter-rotating pair (roadmap §4.2).

Tyler–Sofrin / Hanson-type mode rule as written for a small CR fan in Xu, Dong,
Yang & Ning (2023), GPPS-TC-2023-0175 (CC BY 4.0), after Wang & Huang (2018)
(paywalled, cite only). For opposite-spin rotors, interaction tones sit at

    f = n1·B1·rev1 + n2·B2·rev2

with circumferential mode m = n1·B1 − n2·B2 (same |m| as Xu's m = n2·B2 − n1·B1).
Radiation proxy: free-field Bessel factor |J_|m|(k r_tip)| at 90°. This is a
ranking aid, not a mic-calibrated SPL. Own code; nothing is copied from the PDFs.

Default ``rel_dba`` in ``estimate_cror_noise`` is unchanged. The table and a
loud / watch / quiet verdict are stamped beside it. A pair is *loud* when a
low-order (n1·n2 ≤ 2) mode has |m| ≤ 1 (plane-wave m = 0, or a single-lobe
mode at first or second harmonic). *Watch* is for |m| ≤ 1 only at higher
orders (the unweighted max-J proxy can look loud, but wake harmonics weaken
with order). Default 7/9 is quiet.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from fansim.physics.air import C0_AIR as C_SOUND
# Scout / Audit-07 CROR envelope; callers should pass the actual tip radius.
DEFAULT_R_TIP_M = 0.0575
DEFAULT_FMAX_HZ = 2500.0
DEFAULT_NMAX = 3


def bessel_j(n: int, x: float) -> float:
    """Integer-order J_n(x) via the power series (no scipy required)."""
    n = abs(int(n))
    if x == 0.0:
        return 1.0 if n == 0 else 0.0
    term = (x / 2.0) ** n / math.factorial(n)
    s = term
    xx = -(x * x) / 4.0
    for k in range(1, 80):
        term *= xx / (k * (k + n))
        s += term
        if abs(term) < 1e-16 * (1.0 + abs(s)):
            break
    return s


def _j_prime(n: int, x: float) -> float:
    n = abs(int(n))
    if x == 0.0:
        return 0.5 if n == 1 else 0.0
    return bessel_j(n - 1, x) - (n / x) * bessel_j(n, x)


def first_jp_zero(m: int) -> float:
    """First positive zero of J'_m (circular-duct cut-on for the (m, 0) mode)."""
    m = abs(int(m))
    if m == 0:
        return 0.0
    x = m + 1.8557571 * (m ** (1.0 / 3.0))
    for _ in range(40):
        jp = _j_prime(m, x)
        jpp = ((m * m) / (x * x) - 1.0) * bessel_j(m, x) - jp / x
        if abs(jpp) < 1e-18:
            break
        step = jp / jpp
        x -= step
        if x <= m:
            x = m + 0.5
        if abs(step) < 1e-12:
            break
    return x


@dataclass(frozen=True)
class InteractionTone:
    n1: int
    n2: int
    freq_hz: float
    mode_m: int
    radiation: float
    cut_on: bool
    weight: float


@dataclass
class InteractionReport:
    tones: tuple[InteractionTone, ...] = ()
    verdict: str = "quiet"  # loud / watch / quiet
    max_radiation: float = 0.0
    min_abs_m: int = 99
    weighted_energy: float = 0.0
    penalty_db: float = 0.0
    reason: str = ""


def interaction_tones(
    B1: int,
    B2: int,
    rpm1: float,
    rpm2: float,
    *,
    nmax: int = DEFAULT_NMAX,
    fmax_hz: float = DEFAULT_FMAX_HZ,
    r_tip_m: float = DEFAULT_R_TIP_M,
) -> list[InteractionTone]:
    """Interaction tones with f ≤ ``fmax_hz`` and 1 ≤ n1, n2 ≤ ``nmax``."""
    w1, w2 = float(rpm1) / 60.0, float(rpm2) / 60.0
    r_tip_m = max(float(r_tip_m), 1e-6)
    rows: list[InteractionTone] = []
    for n1, n2 in itertools.product(range(1, int(nmax) + 1), repeat=2):
        f = n1 * int(B1) * w1 + n2 * int(B2) * w2
        if f > fmax_hz or f <= 0:
            continue
        m = n1 * int(B1) - n2 * int(B2)
        kr = 2.0 * math.pi * f / C_SOUND * r_tip_m
        rad = abs(bessel_j(abs(m), kr))
        cut = True if m == 0 else kr > first_jp_zero(abs(m))
        weight = 1.0 / float(n1 * n2) ** 2
        rows.append(InteractionTone(n1, n2, float(f), int(m), float(rad), bool(cut), float(weight)))
    return rows


def classify_pair(tones: list[InteractionTone]) -> InteractionReport:
    if not tones:
        return InteractionReport(reason="no interaction tones in the scored band")
    jmax = max(t.radiation for t in tones)
    mmin = min(abs(t.mode_m) for t in tones)
    energy = sum(t.weight * t.radiation * t.radiation for t in tones)
    # Uncalibrated stamp: 10 log10(1 + energy). Not added to rel_dba by default.
    penalty = 10.0 * math.log10(1.0 + energy)
    loud = any(abs(t.mode_m) <= 1 and t.n1 * t.n2 <= 2 for t in tones)
    watch = (not loud) and any(abs(t.mode_m) <= 1 for t in tones)
    if loud:
        verdict = "loud"
        hits = [t for t in tones if abs(t.mode_m) <= 1 and t.n1 * t.n2 <= 2]
        bits = ", ".join(f"{t.n1}x/{t.n2}x m={t.mode_m} at {t.freq_hz:.0f} Hz" for t in hits)
        reason = (
            f"loud interaction: low-order |m|<=1 ({bits}). Equal blade counts and "
            f"low-order plane-wave (m=0) or single-lobe pairs radiate well. "
            f"Changing blade count, not just speed, is the fix."
        )
    elif watch:
        verdict = "watch"
        hits = [t for t in tones if abs(t.mode_m) <= 1]
        bits = ", ".join(f"{t.n1}x/{t.n2}x m={t.mode_m} at {t.freq_hz:.0f} Hz" for t in hits)
        reason = (
            f"interaction watch: |m|<=1 only at higher harmonics ({bits}). "
            f"The unweighted radiation proxy can look loud here, but real wake "
            f"harmonics weaken with order — not the same risk as a first-order m=0."
        )
    else:
        verdict = "quiet"
        reason = (
            f"interaction quiet: no |m|<=1 tone in n1,n2 <= {max(t.n1 for t in tones)}; "
            f"min |m|={mmin}, worst radiation factor {jmax:.2f}."
        )
    return InteractionReport(
        tones=tuple(tones),
        verdict=verdict,
        max_radiation=float(jmax),
        min_abs_m=int(mmin),
        weighted_energy=float(energy),
        penalty_db=float(penalty),
        reason=reason,
    )


def interaction_report(
    B1: int,
    B2: int,
    rpm1: float,
    rpm2: float,
    **kwargs,
) -> InteractionReport:
    return classify_pair(interaction_tones(B1, B2, rpm1, rpm2, **kwargs))


def is_loud_low_order_pair(B1: int, B2: int, rpm1: float = 3900.0, rpm2: float | None = None) -> bool:
    """True when an opt-in optimizer constraint should skip this count pair."""
    if rpm2 is None:
        rpm2 = rpm1
    return interaction_report(B1, B2, rpm1, rpm2).verdict == "loud"
