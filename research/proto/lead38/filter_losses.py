"""Vendored Blevins / Idelchik grille, screen and open-mesh loss coefficients.

Formulas transcribed from fluids 1.3.1 (MIT, Copyright (C) 2016-2025 Caleb Bell),
which cites Blevins, R. D., *Applied Fluid Dynamics Handbook*, Van Nostrand
Reinhold, 1984 (and Idelchik's handbook for the same family of correlations).
We implement the maths and the published square-edge screen interpolating
table; handbook figures are not copied.

K is referenced to the approach (face) velocity. Uniform-flow assumption.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

# Blevins / fluids.filters.square_edge_screen interpolating table.
# alpha = open-area fraction; K = loss coefficient.
_SQUARE_SCREEN_ALPHA = (
    0.0015625, 0.003125, 0.00625, 0.0125, 0.025, 0.05, 0.1, 0.15, 0.2, 0.25,
    0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 1.0,
)
_SQUARE_SCREEN_K = (
    1024000.0, 256000.0, 64000.0, 16000.0, 4000.0, 1000.0, 250.0, 85.0, 52.0,
    30.0, 17.0, 11.0, 7.7, 5.5, 3.8, 2.8, 2.0, 1.5, 1.1, 0.78, 0.53, 0.35,
    0.08, 0.0,
)


def square_edge_grill(
    alpha: float,
    l: float | None = None,
    Dh: float | None = None,
    fd: float | None = None,
) -> float:
    """Square-edge stamped grille / perforated plate (Blevins via fluids).

    K = [0.5(1-α) + (1-α²)] / α²
    and, if l, Dh, fd are all given and l > 50 Dh, add f l / D inside the
    numerator (long plate friction). If any of l/Dh/fd is omitted, the short
    form is used.
    """
    alpha = float(alpha)
    if alpha <= 0.0:
        raise ValueError("open-area fraction alpha must be positive")
    x0 = 0.5 * (1.0 - alpha) + (1.0 - alpha * alpha)
    if Dh is not None and l is not None and fd is not None and l > 50.0 * Dh:
        x0 += fd * l / Dh
    return x0 / (alpha * alpha)


def square_edge_screen(alpha: float) -> float:
    """Square-edge wire / nylon-style screen (Blevins table, linear interpolation)."""
    alpha = float(alpha)
    if alpha <= 0.0:
        raise ValueError("open-area fraction alpha must be positive")
    # piecewise linear, clamp to table ends
    xs, ys = _SQUARE_SCREEN_ALPHA, _SQUARE_SCREEN_K
    if alpha <= xs[0]:
        return float(ys[0])
    if alpha >= xs[-1]:
        return float(ys[-1])
    for i in range(1, len(xs)):
        if alpha <= xs[i]:
            t = (alpha - xs[i - 1]) / (xs[i] - xs[i - 1])
            return float(ys[i - 1] + t * (ys[i] - ys[i - 1]))
    return float(ys[-1])


_OPEN_MESH = {
    "round bar screen": (0.95, 0.2),
    "diamond pattern wire": (0.67, 1.3),
    "knotted net": (0.70, 4.9),
    "knotless net": (0.72, 2.1),
}


def round_edge_open_mesh(
    alpha: float,
    subtype: str = "round bar screen",
    angle: float = 0.0,
) -> float:
    """Round-edge open mesh / wire guard (Blevins via fluids).

    'round bar screen':   K = 0.95(1-α) + 0.2(1-α)²
    'diamond pattern wire': K = 0.67(1-α) + 1.3(1-α)²
    Plus a cos²(angle) factor for angle < 45° (0 = face-on).
    """
    alpha = float(alpha)
    if subtype not in _OPEN_MESH:
        raise ValueError(f"unknown open-mesh subtype {subtype!r}")
    a, b = _OPEN_MESH[subtype]
    one = 1.0 - alpha
    k = (a + b * one) * one
    ang = float(angle or 0.0)
    if ang < 45.0:
        k *= math.cos(math.radians(ang)) ** 2.0
    else:
        # fluids uses a further table above 45°; we only need face-on guards.
        raise ValueError("angles >= 45° are not vendored; use a face-on guard")
    return k


def part_k(kind: str, alpha: float, **kwargs) -> float:
    kind = str(kind).strip().lower()
    if kind in {"grill", "grille", "square_edge_grill", "stamped_grille"}:
        return square_edge_grill(alpha, **{k: kwargs[k] for k in ("l", "Dh", "fd") if k in kwargs})
    if kind in {"screen", "square_edge_screen", "filter", "nylon_screen"}:
        return square_edge_screen(alpha)
    if kind in {"mesh", "guard", "wire_guard", "round_edge_open_mesh"}:
        subtype = kwargs.get("subtype", "round bar screen")
        angle = kwargs.get("angle", 0.0)
        return round_edge_open_mesh(alpha, subtype=subtype, angle=angle)
    raise ValueError(f"unknown part kind {kind!r}")


@dataclass(frozen=True)
class LossPart:
    kind: str
    alpha: float
    name: str = ""
    subtype: str | None = None


def parts_k_sum(parts: list[LossPart]) -> float:
    total = 0.0
    for p in parts:
        kw = {}
        if p.subtype:
            kw["subtype"] = p.subtype
        total += part_k(p.kind, p.alpha, **kw)
    return total


def face_velocity_mps(cfm: float, face_diameter_m: float = 0.120) -> float:
    from fansim.cfd.metrics import CFM_PER_M3S

    q = float(cfm) / CFM_PER_M3S
    area = math.pi * (float(face_diameter_m) / 2.0) ** 2
    if area <= 0.0:
        raise ValueError("face diameter must be positive")
    return q / area


def dynamic_pressure_pa(cfm: float, face_diameter_m: float = 0.120, rho: float = 1.2) -> float:
    v = face_velocity_mps(cfm, face_diameter_m)
    return 0.5 * float(rho) * v * v


def parts_dp_pa(
    parts: list[LossPart],
    cfm: float,
    face_diameter_m: float = 0.120,
    rho: float = 1.2,
) -> float:
    """ΔP = (Σ K) · ½ ρ V_face²  (uniform face flow)."""
    return parts_k_sum(parts) * dynamic_pressure_pa(cfm, face_diameter_m, rho)


def parts_system_k(
    parts: list[LossPart],
    face_diameter_m: float = 0.120,
    rho: float = 1.2,
) -> float:
    """k for ΔP = k Q² with Q in m³/s (compatible with system_curve.intersect_fan_line)."""
    area = math.pi * (float(face_diameter_m) / 2.0) ** 2
    return parts_k_sum(parts) * 0.5 * float(rho) / (area * area)
