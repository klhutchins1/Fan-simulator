"""Opt-in constraints. Default objective sentinel stays -1e6."""

from __future__ import annotations

import optuna

from fansim.optimize.constraints import GATE_KEYS, apply_trial_constraints, cap_margin, violations_for
from fansim.optimize.objectives import INFEASIBLE, ObjectiveResult


def test_default_result_dict_omits_violations():
    result = ObjectiveResult(False, reason="unprintable: wall")
    payload = result.to_dict()
    assert "violations" not in payload
    assert result.cfm_free == INFEASIBLE
    assert INFEASIBLE == -1.0e6


def test_feasible_violations_are_not_positive():
    values = violations_for(True)
    assert set(values) == set(GATE_KEYS)
    assert all(v <= 0.0 for v in values.values())


def test_named_failure_is_positive_and_capped():
    values = violations_for(False, "not mountable: hub radius 10 < 12 mm", margin=25.0)
    assert values["mountable"] == 10.0
    assert cap_margin(25.0) == 10.0
    assert values["cfd"] == 0.0


def test_geometry_failure_uses_margin_one():
    values = violations_for(False, "geometry failed: ValueError: bad")
    assert values["geometry"] == 1.0


def test_trial_constraints_use_named_floats():
    study = optuna.create_study()
    trial = study.ask()
    apply_trial_constraints(trial, violations_for(False, "unprintable: thin"))
    study.tell(trial, 1.0)
    stored = study.trials[0].constraints
    assert stored["printable"] > 0.0
    assert stored["mountable"] <= 0.0


def test_cli_constraints_default_off():
    import importlib.util
    from pathlib import Path

    path = Path("scripts/run_optimization.py")
    spec = importlib.util.spec_from_file_location("run_optimization", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    args = mod.build_parser().parse_args([])
    assert args.constraints is False
