"""GUM / NIST-style 95 % bar on a printed-over-genuine CFM ratio (lead #83).

The pass band is not changed: prediction 0.91, limits 0.85 and 0.97.
A mean-only record has no bar. Maths only; no GUM text is copied.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

PREDICTION = 0.91
BAND_LO = 0.85
BAND_HI = 0.97
# Rectangular meter offset on the ratio, as the issue states (~0.003 relative).
METER_OFFSET_REL = 0.003


@dataclass(frozen=True)
class RatioBar:
    ratio: float
    u95: float | None
    k: float | None
    verdict: str  # pass, fail, inconclusive, point

    def format(self) -> str:
        if self.u95 is None:
            return f"B/A = {self.ratio:.2f} (point estimate)"
        return f"B/A = {self.ratio:.2f} ± {self.u95:.2f} (95%)"


def _sample_sd(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        raise ValueError("need at least two readings for a sample standard deviation")
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return math.sqrt(var)


def student_k(nu: float) -> float:
    """Two-sided 95 % Student-t factor. Not the normal z = 1.96."""
    from scipy.stats import t

    if nu <= 0:
        raise ValueError("degrees of freedom must be positive")
    return float(t.ppf(0.975, nu))


def _welch_nu(parts: list[tuple[float, float]]) -> float:
    """Welch–Satterthwaite. Each part is (standard uncertainty, dof). Infinite dof is None."""
    finite = [(u, v) for u, v in parts if v is not None and u > 0]
    u2 = sum(u * u for u, _ in parts)
    if u2 <= 0 or not finite:
        return float("inf")
    denom = sum((u ** 4) / v for u, v in finite)
    if denom <= 0:
        return float("inf")
    return (u2 ** 2) / denom


def illustrative_u95(ratio: float, n: int, rel_sd: float = 0.03) -> tuple[float, float]:
    """Bar for equal relative scatter on both articles, plus the meter term.

    Returns ``(U95, k)``. Used for the issue's 3 % illustration, not for a
    saved mean-only record.
    """
    if n < 2:
        raise ValueError("n must be at least 2")
    # Type A of each mean, relative, then the ratio (equal relative s).
    rel_mean = rel_sd / math.sqrt(n)
    rel_ratio = math.sqrt(2.0) * rel_mean
    # Two samples, nu from the ratio of the means at this ratio.
    r = float(ratio)
    nu_a = (n - 1) * (1.0 + r * r) ** 2 / (1.0 + r ** 4)
    u_a = abs(r) * rel_ratio
    u_b = abs(r) * METER_OFFSET_REL
    u = math.sqrt(u_a * u_a + u_b * u_b)
    nu = _welch_nu([(u_a, nu_a), (u_b, None)])
    k = student_k(nu)
    return k * u, k


def _order_kind(order: str | None) -> str:
    if not order:
        return "missing"
    tokens = [t.strip().upper() for t in order.replace("-", "").replace(",", " ") if t.strip()]
    # "ABAB" or "A B A B" or "ABBA"
    if len(tokens) == 1 and all(ch in "AB" for ch in tokens[0]):
        tokens = list(tokens[0])
    if tokens in (["A", "B", "A", "B"], ["A", "B", "B", "A"]):
        return "interleaved"
    if tokens and tokens == sorted(tokens):
        # AAAA...BBB...
        return "blocked"
    if tokens[:1] == ["A"] and "B" in tokens and tokens.index("B") > 0 and tokens[tokens.index("B"):] == ["B"] * tokens.count("B"):
        return "blocked"
    alternations = sum(tokens[i] != tokens[i - 1] for i in range(1, len(tokens)))
    if alternations >= max(1, len(tokens) - 2) and "A" in tokens and "B" in tokens:
        return "interleaved"
    return "other"


def ratio_bar(
    a_readings: list[float] | None,
    b_readings: list[float] | None,
    *,
    ratio: float | None = None,
    reading_order: str | None = None,
    drift_u: float | None = None,
) -> RatioBar:
    """95 % bar from repeated readings. No readings → point estimate."""
    if not a_readings or not b_readings or len(a_readings) < 2 or len(b_readings) < 2:
        if ratio is None:
            if a_readings and b_readings and a_readings[0]:
                ratio = float(b_readings[0]) / float(a_readings[0])
            else:
                raise ValueError("need a ratio or two means")
        return RatioBar(float(ratio), None, None, _point_verdict(float(ratio)))

    mean_a = sum(a_readings) / len(a_readings)
    mean_b = sum(b_readings) / len(b_readings)
    if mean_a == 0:
        raise ValueError("genuine mean is zero")
    r = float(mean_b / mean_a if ratio is None else ratio)
    sd_a = _sample_sd(a_readings)
    sd_b = _sample_sd(b_readings)
    u_a = sd_a / math.sqrt(len(a_readings))
    u_b = sd_b / math.sqrt(len(b_readings))
    # u(R)/R = sqrt( (uA/A)^2 + (uB/B)^2 )
    rel = math.sqrt((u_a / mean_a) ** 2 + (u_b / mean_b) ** 2)
    u_type_a = abs(r) * rel
    nu_a = _welch_nu([
        (u_a, float(len(a_readings) - 1)),
        (u_b, float(len(b_readings) - 1)),
    ])
    parts: list[tuple[float, float | None]] = [(u_type_a, nu_a)]
    u2 = u_type_a * u_type_a
    u_meter = abs(r) * METER_OFFSET_REL
    parts.append((u_meter, None))
    u2 += u_meter * u_meter
    kind = _order_kind(reading_order)
    if drift_u is not None and drift_u > 0 and kind != "interleaved":
        # missing order keeps a drift the caller passed; blocked keeps it too
        parts.append((float(drift_u), None))
        u2 += float(drift_u) ** 2
    u = math.sqrt(u2)
    nu = _welch_nu(parts)
    k = student_k(nu) if math.isfinite(nu) else 1.96
    u95 = k * u
    return RatioBar(r, u95, k, _interval_verdict(r, u95))


def _point_verdict(ratio: float) -> str:
    if BAND_LO <= ratio <= BAND_HI:
        return "pass"
    return "fail"


def _interval_verdict(ratio: float, u95: float) -> str:
    lo = ratio - u95
    hi = ratio + u95
    crosses = lo < BAND_LO or hi > BAND_HI
    inside = lo >= BAND_LO and hi <= BAND_HI
    outside = hi < BAND_LO or lo > BAND_HI
    if inside:
        return "pass"
    if outside:
        return "fail"
    if crosses:
        return "inconclusive"
    return "inconclusive"
