"""Coast-down shaft-power fit. Synthetic and logged decays only. No hardware is required.

T = I dω/dt. Fit I dω/dt = −(c0 + c1 ω + k ω²), so blade power is about k ω³.
Log tach edge timestamps and use the period of one revolution. Pulse counts in
50–100 ms windows bias k. Tach behaviour at 0 % PWM is still unknown.
"""

from __future__ import annotations

import math

import numpy as np


def _poly_derivative(time_s: np.ndarray, omega: np.ndarray, degree: int = 5) -> np.ndarray:
    """Differentiate a low-order fit of ω(t). Tach noise averages out of the coefficients."""
    coef = np.polyfit(time_s, omega, degree)
    return np.polyval(np.polyder(coef), time_s)


def omega_from_edges(edge_times_s: list[float]) -> tuple[np.ndarray, np.ndarray]:
    """One speed per revolution from successive edge timestamps."""
    times = np.asarray(edge_times_s, dtype=float)
    if times.size < 3:
        raise ValueError("need at least 3 edge timestamps")
    periods = np.diff(times)
    if np.any(periods <= 0.0):
        raise ValueError("edge timestamps must increase")
    omega = 2.0 * math.pi / periods
    mid = 0.5 * (times[:-1] + times[1:])
    return mid, omega


def fit_coast(
    time_s,
    omega,
    inertia: float,
    *,
    linear_term: bool = False,
) -> dict:
    """Least-squares fit of −I dω/dt = c0 + c1 ω + k ω²."""
    t = np.asarray(time_s, dtype=float)
    w = np.asarray(omega, dtype=float)
    if t.size != w.size or t.size < 4:
        raise ValueError("need at least 4 speed samples")
    dw = _poly_derivative(t, w)
    y = -float(inertia) * dw
    cols = [np.ones_like(w), w ** 2]
    if linear_term:
        cols = [np.ones_like(w), w, w ** 2]
    design = np.column_stack(cols)
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    if linear_term:
        c0, c1, k = (float(coef[0]), float(coef[1]), float(coef[2]))
    else:
        c0, k = float(coef[0]), float(coef[1])
        c1 = 0.0
    return {"c0": c0, "c1": c1, "k": k, "linear_term": bool(linear_term)}


def blade_power_w(k: float, rpm: float) -> float:
    omega = float(rpm) * 2.0 * math.pi / 60.0
    return float(k) * omega ** 3


def synthetic_decay(
    inertia: float,
    k: float,
    rpm0: float,
    *,
    c0: float = 0.0,
    duration_s: float = 3.0,
    dt: float = 0.002,
    noise_rpm: float = 0.0,
    seed: int = 1,
) -> tuple[np.ndarray, np.ndarray]:
    """Integrate I dω/dt = −(c0 + k ω²) and optionally add rpm noise."""
    n = int(duration_s / dt) + 1
    t = np.linspace(0.0, duration_s, n)
    w = np.empty(n)
    w[0] = float(rpm0) * 2.0 * math.pi / 60.0
    for i in range(1, n):
        torque = c0 + k * w[i - 1] ** 2
        w[i] = max(w[i - 1] - dt * torque / float(inertia), 1.0)
    if noise_rpm:
        rng = np.random.default_rng(seed)
        w = w + rng.normal(0.0, float(noise_rpm) * 2.0 * math.pi / 60.0, size=n)
    return t, w


def compare_shaft_power(coast_w: float, bem_w: float | None, cfd_torque_nm: float | None, rpm: float) -> dict:
    omega = float(rpm) * 2.0 * math.pi / 60.0
    cfd_w = None if cfd_torque_nm is None else float(cfd_torque_nm) * omega
    return {
        "coast_w": float(coast_w),
        "bem_w": bem_w,
        "cfd_w": cfd_w,
        "note": "comparison only; tach at 0% PWM is unknown",
    }
