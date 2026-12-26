"""Opt-in Optuna 5 gate constraints. Default optimizer path stays on the -1e6 penalty.

Feasible means every named value is <= 0. Margins are capped at 10. Geometry and
CFD failures use margin 1.0. The stored objective values are unchanged, including
the -1e6 sentinel, so existing readers of the study database keep working.
"""

from __future__ import annotations

GATE_KEYS = (
    "mountable",
    "printable",
    "stress",
    "bending",
    "tip_gap",
    "tip_rub",
    "bem_prescreen",
    "surrogate",
    "solidity_mid",
    "solidity_tip",
    "geometry",
    "build",
    "system_curve",
    "cfd",
)

MARGIN_CAP = 10.0
FIXED_MARGIN = 1.0

_REASON_GATES = (
    ("not mountable", "mountable"),
    ("unprintable", "printable"),
    ("overstressed", "stress"),
    ("root bending", "bending"),
    ("tip gap", "tip_gap"),
    ("tip rub", "tip_rub"),
    ("bem-prescreen", "bem_prescreen"),
    ("bem-guard", "bem_prescreen"),
    ("surrogate-prescreen", "surrogate"),
    ("sol_mid", "solidity_mid"),
    ("sol_tip", "solidity_tip"),
    ("geometry failed", "geometry"),
    ("not watertight", "geometry"),
    ("system-curve", "system_curve"),
    ("mesh failed", "cfd"),
    ("solve failed", "cfd"),
    ("casing failed", "cfd"),
    ("failed:", "cfd"),
)


def cap_margin(value: float) -> float:
    return max(0.0, min(float(value), MARGIN_CAP))


def gate_for_reason(reason: str) -> str:
    text = (reason or "").lower()
    for needle, gate in _REASON_GATES:
        if needle in text:
            return gate
    if "build" in text or "diameter" in text or "weight" in text:
        return "build"
    return "cfd"


def violations_for(feasible: bool, reason: str = "", margin: float | None = None) -> dict[str, float]:
    """All 14 keys. A feasible design is <= 0 on every key."""
    values = {key: 0.0 for key in GATE_KEYS}
    if feasible:
        return values
    gate = gate_for_reason(reason)
    values[gate] = cap_margin(FIXED_MARGIN if margin is None else margin)
    return values


def apply_trial_constraints(trial, violations: dict[str, float]) -> None:
    """Optuna 5: one named float per call. A list is the wrong call shape."""
    for key in GATE_KEYS:
        trial.set_constraint(key, float(violations.get(key, 0.0)))
