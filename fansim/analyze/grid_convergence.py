"""Grid Convergence Index (Roache 1994) — report discretization error from 3 mesh solutions.

The right way to say "the mesh is fine enough": from a coarse/medium/fine triplet, estimate the
observed order of convergence p, the Richardson-extrapolated (h->0) value, and a banded uncertainty
(GCI). Replaces eyeballing the 6/4/3 mm CFM trend in the grid-convergence scripts with a number.

Reference (docs/bibliography.md sec.4): Roache, P. J. (1994), J. Fluids Eng. 116, 405-413.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class GCIResult:
    p: float                 # observed order of convergence
    f_extrapolated: float    # Richardson value as h -> 0
    gci_fine_pct: float      # % uncertainty band on the FINE solution (f1)
    gci_medium_pct: float    # % uncertainty band on the medium solution (f2)
    asymptotic_ratio: float  # ~1.0 => solutions are in the asymptotic range
    converged: bool          # asymptotic_ratio within 10% of 1.0

    def __str__(self) -> str:
        return (f"GCI: p={self.p:.2f}, f(h->0)={self.f_extrapolated:.3f}, "
                f"GCI_fine={self.gci_fine_pct:.2f}%, asymptotic={self.asymptotic_ratio:.3f} "
                f"({'in' if self.converged else 'NOT in'} asymptotic range)")


def grid_convergence_index(h1: float, h2: float, h3: float,
                           f1: float, f2: float, f3: float,
                           safety_factor: float = 1.25) -> GCIResult:
    """Roache GCI from three grids (h1<h2<h3 = fine<medium<coarse) and their solution values.

    h* are representative cell sizes (e.g. base_cell in mm); f* the reported quantity (e.g. CFM).
    Handles unequal refinement ratios via the iterative order estimate. Raises ValueError on
    degenerate input (equal solutions, non-monotone ordering).
    """
    if not (h1 < h2 < h3):
        raise ValueError(f"need h1<h2<h3 (fine<medium<coarse); got {h1}, {h2}, {h3}")
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = f2 - f1, f3 - f2
    if e21 == 0.0 or e32 == 0.0:
        raise ValueError("solutions do not change between grids; order is undefined")
    s = math.copysign(1.0, e32 / e21)

    # iterate p:  p = |ln|e32/e21| + q(p)| / ln(r21),  q(p) = ln((r21^p - s)/(r32^p - s))
    p = math.log(abs(e32 / e21)) / math.log(r21)  # initial guess (q=0)
    for _ in range(100):
        q = math.log((r21**p - s) / (r32**p - s)) if r21 != r32 else 0.0
        p_new = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
        if abs(p_new - p) < 1e-10:
            p = p_new
            break
        p = p_new

    f_ext = f1 + (f1 - f2) / (r21**p - 1.0) if f1 != 0.0 or f2 != 0.0 else f1
    ea21 = abs((f1 - f2) / f1) if f1 != 0.0 else abs(f1 - f2)
    ea32 = abs((f2 - f3) / f2) if f2 != 0.0 else abs(f2 - f3)
    gci_fine = safety_factor * ea21 / (r21**p - 1.0)
    gci_med = safety_factor * ea32 / (r32**p - 1.0)
    # asymptotic-range check: GCI_23 / (r21^p * GCI_12) ~ 1
    asymptotic = (gci_med) / (r21**p * gci_fine) if gci_fine > 0 else float("inf")
    return GCIResult(
        p=p,
        f_extrapolated=f_ext,
        gci_fine_pct=100.0 * gci_fine,
        gci_medium_pct=100.0 * gci_med,
        asymptotic_ratio=asymptotic,
        converged=abs(asymptotic - 1.0) < 0.1,
    )


@dataclass
class EcaHoekstraResult:
    """Least-squares numerical uncertainty (Eça & Hoekstra 2014), finest-grid bar.

    Restated from the published procedure (J. Comput. Phys. 262:104–130). Cited, not copied.
    ``fully_valid`` is True only when four or more grids were supplied. A three-grid result
    is an illustration: the observed order can still be classified, but the fit has no spare
    points. This is not a substitute for the default GCI, and a 3-grid bar is not a published
    uncertainty for the free-air ladder.
    """

    p: float | None
    f_extrapolated: float
    u_fine: float
    u_fine_pct: float
    Fs: float
    fit_kind: str
    sigma: float
    dphi_range: float
    branch: str
    n_grids: int
    fully_valid: bool
    phi_fine: float

    def __str__(self) -> str:
        ptxt = "n/a" if self.p is None else f"{self.p:.2f}"
        valid = "fully valid (≥4 grids)" if self.fully_valid else "3-grid caveat (paper wants ≥4)"
        return (
            f"Eça–Hoekstra: p={ptxt}, fit={self.fit_kind}, φ0={self.f_extrapolated:.3f}, "
            f"Fs={self.Fs:g}, U_fine=±{self.u_fine:.3g} ({self.u_fine_pct:.2f}%), {valid}"
        )


def _eh_weights(h: np.ndarray, weighted: bool) -> np.ndarray:
    if not weighted:
        return np.ones_like(h, dtype=float)
    w = 1.0 / np.asarray(h, dtype=float)
    return w / w.sum()


def _eh_sigma(resid: np.ndarray, w: np.ndarray, n_params: int, weighted: bool) -> float:
    n = int(resid.size)
    dof = n - n_params
    if dof <= 0:
        return 0.0
    if not weighted:
        return float(np.sqrt(np.sum(resid**2) / dof))
    return float(np.sqrt(n * np.dot(w, resid**2) / dof))


def _eh_fit_power(h, phi, p_fixed: float, weighted: bool) -> dict:
    h = np.asarray(h, dtype=float)
    phi = np.asarray(phi, dtype=float)
    w = _eh_weights(h, weighted)
    x = h ** p_fixed
    A = np.column_stack([np.ones_like(h), x])
    if weighted:
        sw = np.sqrt(w)
        beta, *_ = np.linalg.lstsq(A * sw[:, None], phi * sw, rcond=None)
    else:
        beta, *_ = np.linalg.lstsq(A, phi, rcond=None)
    phi0, alpha = float(beta[0]), float(beta[1])
    fit = phi0 + alpha * x
    resid = phi - fit
    return {
        "kind": ("d2w" if p_fixed == 2 else "d1w") if weighted else ("d2" if p_fixed == 2 else "d1"),
        "p": float(p_fixed),
        "phi0": phi0,
        "fit": fit,
        "resid": resid,
        "sigma": _eh_sigma(resid, w, 2, weighted),
        "weighted": weighted,
        "n_params": 2,
    }


def _eh_fit_12(h, phi, weighted: bool) -> dict:
    h = np.asarray(h, dtype=float)
    phi = np.asarray(phi, dtype=float)
    w = _eh_weights(h, weighted)
    A = np.column_stack([np.ones_like(h), h, h**2])
    if weighted:
        sw = np.sqrt(w)
        beta, *_ = np.linalg.lstsq(A * sw[:, None], phi * sw, rcond=None)
    else:
        beta, *_ = np.linalg.lstsq(A, phi, rcond=None)
    phi0, a1, a2 = (float(beta[0]), float(beta[1]), float(beta[2]))
    fit = phi0 + a1 * h + a2 * h**2
    resid = phi - fit
    return {
        "kind": "d12w" if weighted else "d12",
        "p": float("nan"),
        "phi0": phi0,
        "fit": fit,
        "resid": resid,
        "sigma": _eh_sigma(resid, w, 3, weighted),
        "weighted": weighted,
        "n_params": 3,
    }


def _eh_fit_re(h, phi, weighted: bool, pmin: float = 0.05, pmax: float = 8.0) -> dict:
    """φ = φ0 + α h^p. Scan p, using the closed form for φ0 and α."""
    h = np.asarray(h, dtype=float)
    phi = np.asarray(phi, dtype=float)
    w_raw = _eh_weights(h, weighted)
    ws = w_raw / w_raw.sum()

    def ab(p: float):
        hp = h ** p
        s_phi = float(np.dot(ws, phi))
        s_hp = float(np.dot(ws, hp))
        denom = float(np.dot(ws, hp * hp) - s_hp * s_hp)
        if abs(denom) < 1e-30:
            return None
        alpha = float((np.dot(ws, phi * hp) - s_phi * s_hp) / denom)
        phi0 = s_phi - alpha * s_hp
        return phi0, alpha

    def residual_ss(p: float) -> float:
        v = ab(p)
        if v is None:
            return 1e300
        phi0, alpha = v
        r = phi - (phi0 + alpha * h**p)
        return float(np.dot(ws, r * r))

    ps = np.linspace(pmin, pmax, 800)
    scores = np.array([residual_ss(p) for p in ps])
    p0 = float(ps[int(np.argmin(scores))])
    lo, hi = max(pmin, p0 - 0.3), min(pmax, p0 + 0.3)
    for _ in range(60):
        a, b = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
        if residual_ss(a) < residual_ss(b):
            hi = b
        else:
            lo = a
    p = 0.5 * (lo + hi)
    at_bound = (p - pmin) < 0.03 or (pmax - p) < 0.03
    fitted = ab(p)
    if fitted is None:
        raise ValueError("Eça–Hoekstra power fit is singular for this ladder")
    phi0, alpha = fitted
    fit = phi0 + alpha * h**p
    resid = phi - fit
    return {
        "kind": "REw" if weighted else "RE",
        "p": float(p),
        "phi0": float(phi0),
        "fit": fit,
        "resid": resid,
        "sigma": _eh_sigma(resid, w_raw, 3, weighted),
        "weighted": weighted,
        "n_params": 3,
        "at_bound": at_bound,
    }


def eca_hoekstra(h, phi) -> EcaHoekstraResult:
    """Eça & Hoekstra (2014) least-squares uncertainty from a grid ladder.

    ``h`` and ``phi`` are typical cell sizes and the integral quantity, in any order.
    The uncertainty is quoted on the finest grid (smallest ``h``). Defaults of
    :func:`grid_convergence_index` are unchanged. ``parse_cells`` still requires
    exactly three sizes; this helper does not run CFD and does not invent a fourth grid.
    """
    h = np.asarray(h, dtype=float).reshape(-1)
    phi = np.asarray(phi, dtype=float).reshape(-1)
    if h.size != phi.size or h.size < 3:
        raise ValueError(f"need at least 3 (h, φ) pairs; got {h.size}")
    if np.any(h <= 0) or not np.all(np.isfinite(h)) or not np.all(np.isfinite(phi)):
        raise ValueError("h must be positive and finite; φ must be finite")
    if len(set(np.round(h, 15))) < h.size:
        raise ValueError("cell sizes must be unique")

    re_fits = [_eh_fit_re(h, phi, False), _eh_fit_re(h, phi, True)]
    established = [f for f in re_fits if not f["at_bound"] and np.isfinite(f["p"])]
    p_class: float | None
    if not established:
        p_class = None
        branch = "p_low_or_unknown"
    else:
        p_class = next((f["p"] for f in established if not f["weighted"]), established[0]["p"])
        if 0.5 <= p_class <= 2.0:
            branch = "RE"
        elif p_class > 2.0:
            branch = "p>2_fixed_order"
        else:
            branch = "p_low_or_unknown"

    candidates: list[dict] = []
    if branch == "RE":
        candidates = [f for f in established if 0.5 <= f["p"] <= 2.0]
    else:
        for weighted in (False, True):
            candidates.append(_eh_fit_power(h, phi, 1.0, weighted))
            candidates.append(_eh_fit_power(h, phi, 2.0, weighted))
            if branch == "p_low_or_unknown":
                candidates.append(_eh_fit_12(h, phi, weighted))

    finite = [f for f in candidates if np.isfinite(f["sigma"])]
    if not finite:
        raise ValueError("no usable Eça–Hoekstra fit for this ladder")
    chosen = min(finite, key=lambda f: (f["sigma"], 0 if not f["weighted"] else 1))

    dphi_range = (float(np.max(phi)) - float(np.min(phi))) / (len(phi) - 1)
    sig = float(chosen["sigma"])
    p_for_fs = p_class if p_class is not None else float("nan")
    if branch == "RE":
        p_for_fs = float(chosen["p"])
    fs_ok = p_class is not None and 0.5 <= p_for_fs < 2.1 and sig < dphi_range
    Fs = 1.25 if fs_ok else 3.0

    i_fine = int(np.argmin(h))
    phi_f = float(phi[i_fine])
    delta = abs(float(chosen["phi0"]) - phi_f)
    resid_f = abs(phi_f - float(chosen["fit"][i_fine]))
    if sig < dphi_range:
        uncertainty = Fs * delta + sig + resid_f
    elif dphi_range > 0:
        uncertainty = 3.0 * (sig / dphi_range) * delta + sig + resid_f
    else:
        uncertainty = 3.0 * delta + sig + resid_f

    return EcaHoekstraResult(
        p=(None if p_class is None else float(p_class)),
        f_extrapolated=float(chosen["phi0"]),
        u_fine=float(uncertainty),
        u_fine_pct=(100.0 * uncertainty / abs(phi_f) if phi_f else float("nan")),
        Fs=float(Fs),
        fit_kind=str(chosen["kind"]),
        sigma=sig,
        dphi_range=float(dphi_range),
        branch=branch,
        n_grids=int(h.size),
        fully_valid=h.size >= 4,
        phi_fine=phi_f,
    )
