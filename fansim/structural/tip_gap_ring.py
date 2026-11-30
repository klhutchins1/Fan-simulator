"""Circumferential tip-gap ring under impeller runout and frame ovality.

A single design leftover (typically 0.5 mm) is not one number on a home print:
the impeller may sit off-centre (once-around runout) and the frame bore may be
oval (twice-around). The ring used here is

    g(θ) = nominal − runout·cos θ − ovality·cos 2θ

(Graf, Wong, Greitzer et al. 1998, *J. Turbomach.* 120:648 — cite only, ASME
paywalled; OSTI abstract 316080. Liu et al. 2023, *Symmetry* 15(1):201, CC BY 4.0
— cited / restated only.) Mean gap equals the nominal (harmonics average to
zero). Efficiency in a linear leak model follows that mean. Peak pressure / stall
tends to follow the *widest* gap; rub risk follows the *tightest*.

The min is exactly nominal − runout − ovality (both harmonics peak together at
θ = 0). The max is **not** nominal + runout + ovality: for 0.2 mm runout and
0.15 mm ovality the max is ≈ 0.68 mm, not 0.85 mm. Use :func:`gap_ring_extrema`.

Defaults are 0.0 (opt-in). Suggested first-print placeholders of 0.15 / 0.10 mm
are documented, not baked in, until they are measured.
"""

from __future__ import annotations

from dataclasses import dataclass


def gap_ring_extrema(
    nominal_mm: float,
    runout_mm: float = 0.0,
    ovality_mm: float = 0.0,
) -> tuple[float, float, float]:
    """Return ``(min_mm, mean_mm, max_mm)`` for the runout / ovality ring.

    ``mean_mm`` is the nominal leftover (the harmonics average to zero).
    Negative ``runout_mm`` / ``ovality_mm`` are treated as 0.
    """
    g0 = float(nominal_mm)
    e = max(float(runout_mm), 0.0)
    ov = max(float(ovality_mm), 0.0)
    gmin = g0 - e - ov
    cands = [g0 + e - ov]
    if ov > 1e-15 and abs(e / (4.0 * ov)) <= 1.0:
        x = -e / (4.0 * ov)
        cands.append(g0 - e * x - ov * (2.0 * x * x - 1.0))
    elif ov <= 1e-15:
        cands.append(g0 + e)
    return gmin, g0, max(cands)


def min_gap_mm(nominal_mm: float, runout_mm: float = 0.0, ovality_mm: float = 0.0) -> float:
    """Tight-side leftover used by the FSI rub gate."""
    return gap_ring_extrema(nominal_mm, runout_mm, ovality_mm)[0]


def max_gap_mm(nominal_mm: float, runout_mm: float = 0.0, ovality_mm: float = 0.0) -> float:
    """Widest-side leftover for a labelled loaded-branch / shut-off estimate."""
    return gap_ring_extrema(nominal_mm, runout_mm, ovality_mm)[2]


def rubs_at_rest(nominal_mm: float, runout_mm: float = 0.0, ovality_mm: float = 0.0) -> bool:
    """True when the tight side is ≤ 0 (geometric rub even with no deflection)."""
    return min_gap_mm(nominal_mm, runout_mm, ovality_mm) <= 0.0


@dataclass
class GapRingReport:
    nominal_mm: float
    runout_mm: float
    ovality_mm: float
    min_mm: float
    mean_mm: float
    max_mm: float
    rubs: bool


def describe_gap_ring(
    nominal_mm: float,
    runout_mm: float = 0.0,
    ovality_mm: float = 0.0,
) -> GapRingReport:
    gmin, gmean, gmax = gap_ring_extrema(nominal_mm, runout_mm, ovality_mm)
    return GapRingReport(
        float(nominal_mm), max(float(runout_mm), 0.0), max(float(ovality_mm), 0.0),
        gmin, gmean, gmax, gmin <= 0.0,
    )


def format_gap_ring_lines(
    nominal_mm: float,
    runout_mm: float = 0.0,
    ovality_mm: float = 0.0,
) -> list[str]:
    """Markdown bullets for the print sheet (no cadquery)."""
    r = describe_gap_ring(nominal_mm, runout_mm, ovality_mm)
    lines = [
        f"- Design leftover: **{r.nominal_mm:.2f} mm** (mean). "
        f"Opt-in impeller runout {r.runout_mm:.2f} mm, frame ovality {r.ovality_mm:.2f} mm "
        f"(defaults 0 until measured; 0.15 / 0.10 mm are placeholders only).",
        f"- Three gaps: tight **{r.min_mm:.2f} mm** (rub risk) / mean **{r.mean_mm:.2f} mm** "
        f"(efficiency, what the BEM leak term uses) / wide **{r.max_mm:.2f} mm** "
        f"(loaded-side / shut-off estimate).",
        "- First-print feeler-gauge step: one frame position, turn the impeller by hand "
        "(impeller runout); then walk one blade around the frame (frame out-of-round). "
        "Log both so a wobble is not mistaken for a bad blade shape.",
    ]
    if r.rubs:
        lines.append(
            f"- ⚠ Geometric rub: tight-side leftover {r.min_mm:.2f} mm ≤ 0 "
            f"with this runout / ovality."
        )
    return lines


PQ_GAP_CAPTION = (
    "Printed tip gap is not one number if the impeller is off-centre or the frame is oval: "
    "efficiency follows the mean gap (what the BEM leak term uses), loaded / shut-off "
    "behaviour tends to follow the widest gap, and rub risk follows the tightest "
    "(deflection + runout + ovality vs leftover). Measure both with a feeler gauge on the "
    "first print; enter them as opt-in runout / ovality (defaults 0)."
)
