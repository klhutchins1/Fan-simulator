"""Cybenetics 25FN4A Section G expanded uncertainty (k=2, ~95 %).

The formula is a stated fact in the report. This module does not vendor the
P–Q table or the PDF.

Test results provided by Cybenetics. Original report:
https://www.cybenetics.com/evaluations/fans/4/pdf/

Opt-in: nothing on the default validation or optimizer path imports this
module. Default pass/fail gates (Noctua 60.1 CFM ±10 %, 22.9 Pa ±5 Pa) are
unchanged. Set FANSIM_CYBENETICS_BAND=1 and run
``scripts/cybenetics_band_check.py`` (no CFD) to print the inside/outside
table, or call the helpers from a report.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

# Section G, English 25FN4A PDF opened 2026-12-06:
#   U(Q) = 2·√[(1.8200)² + (0.0123176·Q)²] CFM, valid 2.4–250 CFM
#   Fan Static Pressure: ±0.6727 Pa over 0–20 mmAq
U_FLOW_OFFSET_CFM = 1.8200
U_FLOW_SLOPE = 0.0123176  # also the table-header "±1.23176 % of reading" figure
U_FLOW_K = 2.0
U_PRESSURE_PA = 0.6727
RANGE_Q_CFM = (2.4, 250.0)

# Derived 2000-rpm free-air reference (lead 67). Measured 56.11 CFM at 2132 rpm
# (25FN4A Section E 100 % PWM free-air / Section D Max Airflow). Two published
# summary figures and a fan law — not a table dump.
MEAS_FREE_AIR_CFM = 56.11
MEAS_FREE_AIR_RPM = 2132.0
RPM_REF = 2000.0
REF_Q_2000_CFM = MEAS_FREE_AIR_CFM * RPM_REF / MEAS_FREE_AIR_RPM  # ≈ 52.636

# Mid-curve derived figure already cited in docs/qa/benchmarks/README.md.
MIDCURVE_Q_CFM = 31.5
BEM_MIDCURVE_REL_EULER = 0.22
BEM_MIDCURVE_REL_AXIAL = 0.33

ENV_BAND = "FANSIM_CYBENETICS_BAND"

# In-tree CFD figures (docs/validation/a12x25_pq_report.md). 50.8 is the
# wall-resolved Richardson extrapolation; 48.4 is the 2.7 mm fine grid;
# 48.0 / 51.0 are the published ~48–51 CFM band ends; 59.8 is the close-ref
# STL complete-setup run. Lead 63's ±1.13 CFM is on the *old* thin-wall
# ladder (~44.7 CFM) and must not be combined with these.
CFD_POINTS = (
    ("fine-grid 2.7 mm", 48.4),
    ("coarse/lower band end", 48.0),
    ("Richardson", 50.8),
    ("upper band end", 51.0),
    ("close-ref STL", 59.8),
)


def band_flag_on(environ: dict[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    return str(env.get(ENV_BAND, "")).strip().lower() in {"1", "true", "yes", "on"}


def cybenetics_u_flow(q_cfm: float) -> float:
    """Expanded airflow uncertainty U(Q) in CFM (k=2, ≈95 %), per Section G.

    Applies to a *measured* reading on the Long Win LW-9266 apparatus.
    """
    q = float(q_cfm)
    if not math.isfinite(q):
        raise ValueError("q_cfm must be finite")
    return U_FLOW_K * math.sqrt(U_FLOW_OFFSET_CFM**2 + (U_FLOW_SLOPE * q) ** 2)


def cybenetics_u_pressure_pa() -> float:
    """Expanded static-pressure uncertainty in Pa (k=2), 0–20 mmAq range only."""
    return U_PRESSURE_PA


def header_percent_of_reading_cfm(q_cfm: float) -> float:
    """The Section G table-header '±1.23176 % of reading', in CFM.

    This is the *standard-uncertainty* relative coefficient times Q, not the
    expanded U(Q). At 25 CFM it is 0.31 CFM; the same cell's worked example
    is ±3.69 CFM, which matches ``cybenetics_u_flow(25)``.
    """
    return U_FLOW_SLOPE * float(q_cfm)


def cybenetics_u_flow_scaled(
    q_meas_cfm: float,
    rpm: float,
    rpm_ref: float = RPM_REF,
) -> tuple[float, float]:
    """Fan-law scale a measured flow and propagate U(Q_meas), treating rpm as exact.

    Returns ``(q_ref, u_ref)``. Use this for a *derived* 2000-rpm reference:
    Q' = Q·(n_ref/n), U' = U(Q)·(n_ref/n). That is not the same as
    ``cybenetics_u_flow(q_ref)``, which would be the apparatus bar if Q'
    itself had been measured.
    """
    if rpm <= 0 or rpm_ref <= 0:
        raise ValueError("rpm and rpm_ref must be positive")
    scale = float(rpm_ref) / float(rpm)
    q_ref = float(q_meas_cfm) * scale
    return q_ref, cybenetics_u_flow(q_meas_cfm) * scale


def a12x25_2000_flow_band(method: str = "propagated") -> tuple[float, float, float, float]:
    """Default 2000-rpm free-air reference band (q_ref, u, lo, hi).

    * ``propagated`` (default): scale U(56.11 CFM) by 2000/2132 → ≈52.64 ± 3.65,
      band 49.0–56.3 CFM once rounded as in the 2026-12-06 scout log.
    * ``formula_at_ref``: evaluate U at the scaled flow, ≈52.64 ± 3.86,
      band 48.77–56.50 CFM. Slightly wider; treats the derived point as if
      it were a measured reading.
    """
    q_ref = REF_Q_2000_CFM
    if method == "propagated":
        q_ref, u = cybenetics_u_flow_scaled(MEAS_FREE_AIR_CFM, MEAS_FREE_AIR_RPM)
    elif method == "formula_at_ref":
        u = cybenetics_u_flow(q_ref)
    else:
        raise ValueError(f"unknown method {method!r}")
    return q_ref, u, q_ref - u, q_ref + u


@dataclass(frozen=True)
class BandCheck:
    q: float
    q_ref: float
    u_lab: float
    u_extra: float
    combined_u: float
    lo: float
    hi: float
    delta: float
    inside: bool
    method: str

    def line(self) -> str:
        flag = "inside" if self.inside else "outside"
        extra = ""
        if self.u_extra:
            extra = f"; combined U={self.combined_u:.2f} with extra {self.u_extra:.2f}"
        return (
            f"{self.q:.1f} CFM vs {self.q_ref:.2f} ± {self.combined_u:.2f} "
            f"({self.lo:.1f}–{self.hi:.1f}) is {flag} the lab k=2 band{extra}"
        )


def combine_u(*parts: float) -> float:
    """Root-sum-square of expanded uncertainties (same coverage assumed)."""
    return math.sqrt(sum(float(p) ** 2 for p in parts if p))


def inside_flow_band(
    q: float,
    q_ref: float | None = None,
    u_lab: float | None = None,
    *,
    method: str = "propagated",
    u_extra: float = 0.0,
) -> BandCheck:
    """Whether ``q`` sits inside the lab (optionally combined) k=2 flow band."""
    if q_ref is None or u_lab is None:
        q_def, u_def, _, _ = a12x25_2000_flow_band(method=method)
        if q_ref is None:
            q_ref = q_def
        if u_lab is None:
            u_lab = u_def if q_ref == q_def else cybenetics_u_flow(q_ref)
    u = combine_u(u_lab, u_extra)
    lo, hi = q_ref - u, q_ref + u
    return BandCheck(
        q=float(q),
        q_ref=float(q_ref),
        u_lab=float(u_lab),
        u_extra=float(u_extra),
        combined_u=u,
        lo=lo,
        hi=hi,
        delta=float(q) - float(q_ref),
        inside=lo <= float(q) <= hi,
        method=method,
    )


def format_inside_band_report(
    points: tuple[tuple[str, float], ...] = CFD_POINTS,
    *,
    method: str = "propagated",
    u_extra: float = 0.0,
) -> str:
    """Plain-text inside/outside table for the validation report (no CFD)."""
    q_ref, u, lo, hi = a12x25_2000_flow_band(method=method)
    lines = [
        "Cybenetics 25FN4A lab k=2 airflow band on the lead-67 2000-rpm "
        "derived free-air reference.",
        "Test results provided by Cybenetics; "
        "https://www.cybenetics.com/evaluations/fans/4/pdf/",
        f"Method {method}: Q_ref={q_ref:.3f} CFM, U={u:.3f} CFM, "
        f"band {lo:.2f}–{hi:.2f} CFM"
        + (f", plus extra U={u_extra:.3f} in quadrature" if u_extra else "")
        + ".",
        f"Static pressure U = ±{cybenetics_u_pressure_pa():.4f} Pa "
        "(0–20 mmAq range only).",
    ]
    for name, q in points:
        chk = inside_flow_band(q, method=method, u_extra=u_extra)
        flag = "INSIDE" if chk.inside else "OUTSIDE"
        lines.append(
            f"  {name}: {q:.1f} CFM  Δ={chk.delta:+.2f}  {flag}"
        )
    mid_u = cybenetics_u_flow(MIDCURVE_Q_CFM)
    for label, rel in (
        ("euler +22 %", BEM_MIDCURVE_REL_EULER),
        ("axial_force +33 %", BEM_MIDCURVE_REL_AXIAL),
    ):
        miss = rel * MIDCURVE_Q_CFM
        flag = "still a real miss" if miss > mid_u else "inside mid-curve U"
        lines.append(
            f"  BEM mid-curve vs {MIDCURVE_Q_CFM:.1f} CFM ({label}): "
            f"miss {miss:.2f} CFM vs U={mid_u:.2f} CFM — {flag}"
        )
    return "\n".join(lines) + "\n"
