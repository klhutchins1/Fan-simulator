"""Research lead #94: opt-in seeds for the NSGA-II first generation. No CFD / Docker / OpenFOAM."""

from __future__ import annotations

import json
import warnings

import pytest

optuna = pytest.importorskip("optuna")
optuna.logging.set_verbosity(optuna.logging.ERROR)

from fansim.optimize import seed_designs as sd  # noqa: E402

KEY = sd.NSGA_GENERATION_KEY


def _toy(trial):
    x = trial.suggest_float("x", 0.0, 1.0)
    y = trial.suggest_float("y", 0.0, 1.0)
    return -(x - 0.9) ** 2 - (y - 0.1) ** 2, -(x - 0.1) ** 2 - (y - 0.9) ** 2


def _bounds():
    return {"x": (0.0, 1.0, False), "y": (0.0, 1.0, False)}


def _study(pop=4, seed=3):
    return optuna.create_study(directions=["maximize", "maximize"],
                               sampler=optuna.samplers.NSGAIISampler(seed=seed, population_size=pop))


# ---------------------------------------------------------------- mapping / validation
def test_open_bounds_accept_stock_and_guided_bounds_reject_it():
    from fansim.optimize.search_space import stock_blade_flat
    stock = stock_blade_flat("a12x25")
    ok = sd.flat_to_seed(stock, sd.optimizer_bounds("open"), label="stock")
    assert ok.ok, ok.problems
    assert set(ok.params) == set(sd.CORE_KEYS)
    bad = sd.flat_to_seed(stock, sd.optimizer_bounds("guided"), label="stock")
    assert not bad.ok
    # 2026-11-25 guided wrap bounds brought Stock stagger_root inside the window.
    # Stock is still outside on sweep_mid (negative) and lean_mid.
    assert any("sweep_mid" in p for p in bad.problems)
    assert any("lean_mid" in p for p in bad.problems)


def test_stock_seed_reports_what_it_cannot_carry():
    from fansim.optimize.search_space import stock_blade_flat
    spec = sd.flat_to_seed(stock_blade_flat("a12x25"), sd.optimizer_bounds("open"), label="stock")
    text = " | ".join(spec.dropped)
    assert "7 stations" in text
    assert "section_family=plate" in text


def test_out_of_range_reject_vs_clip():
    b = _bounds()
    rej = sd.flat_to_seed({"x": 1.5, "y": 0.2}, b)
    assert not rej.ok and "outside" in rej.problems[0]
    cl = sd.flat_to_seed({"x": 1.5, "y": 0.2}, b, on_out_of_range="clip")
    assert cl.ok and cl.params["x"] == 1.0 and cl.clipped == [("x", 1.5, 1.0)]


def test_missing_and_non_numeric_are_problems():
    s = sd.flat_to_seed({"x": "abc"}, _bounds())
    assert not s.ok and len(s.problems) == 2


def test_int_key_must_be_integer():
    b = {"n_blades": (5, 11, True)}
    assert sd.flat_to_seed({"n_blades": 7.0}, b).params["n_blades"] == 7
    assert not sd.flat_to_seed({"n_blades": 7.5}, b).ok


def test_pareto_json_rows_and_stock_source(tmp_path):
    rows = [{"trial": 3, "params": {"x": 0.1, "y": 0.2}}, {"trial": 4, "params": {"x": 0.3, "y": 0.4}}]
    p = tmp_path / "pareto.json"
    p.write_text(json.dumps(rows))
    got = sd.load_seed_source(str(p))
    assert [g[0] for g in got] == ["pareto.json#3", "pareto.json#4"]
    assert got[1][1] == {"x": 0.3, "y": 0.4}
    with pytest.raises(FileNotFoundError):
        sd.load_seed_source(str(tmp_path / "nope.json"))


# ---------------------------------------------------------------- Optuna behaviour
def test_plain_enqueue_is_not_in_generation_zero_but_tagged_is():
    plain = _study()
    plain.enqueue_trial({"x": 0.9, "y": 0.1})
    plain.optimize(_toy, n_trials=8)
    assert KEY not in plain.trials[0].system_attrs          # documented-by-measurement Optuna 5.1 behaviour
    tagged = _study()
    spec = sd.flat_to_seed({"x": 0.9, "y": 0.1}, _bounds())
    rep = sd.enqueue_seeds(tagged, [spec], population_size=4)
    assert rep[0]["enqueued"]
    tagged.optimize(_toy, n_trials=8)
    assert tagged.trials[0].system_attrs.get(KEY) == 0
    assert tagged.trials[0].params == {"x": 0.9, "y": 0.1}


def test_tagged_seed_is_a_parent_of_generation_one():
    samp = optuna.samplers.NSGAIISampler(seed=3, population_size=4)
    s = optuna.create_study(directions=["maximize", "maximize"], sampler=samp)
    sd.enqueue_seeds(s, [sd.flat_to_seed({"x": 0.9, "y": 0.1}, _bounds())], population_size=4)
    s.optimize(_toy, n_trials=8)
    parents = [t.number for t in samp.get_parent_population(s, 1)]
    assert 0 in parents


def test_rejected_seed_is_not_enqueued_and_warns():
    s = _study()
    bad = sd.flat_to_seed({"x": 9.0, "y": 0.1}, _bounds(), label="bad")
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        rep = sd.enqueue_seeds(s, [bad])
        sd.warn_seed_report(rep)
    assert rep[0]["enqueued"] is False
    assert len(s.trials) == 0
    assert any("not enqueued" in str(x.message) for x in w)


def test_seed_count_is_capped_at_four():
    s = _study(pop=16)
    specs = [sd.flat_to_seed({"x": 0.1 * i, "y": 0.5}, _bounds(), label=f"s{i}") for i in range(6)]
    rep = sd.enqueue_seeds(s, specs, population_size=16)
    assert sum(r["enqueued"] for r in rep) == sd.MAX_SEEDS == 4


def test_out_of_range_enqueue_is_evaluated_as_given_by_optuna():
    # Optuna only warns: the reason fansim validates seeds itself.
    s = _study()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        s.enqueue_trial({"x": 5.0, "y": 0.1})
        s.optimize(_toy, n_trials=1)
    assert s.trials[0].params["x"] == 5.0
    assert any("out of range" in str(x.message) for x in w)


# ---------------------------------------------------------------- fansim search space
def test_seeded_trial_builds_the_seed_design_in_suggest_params():
    from fansim.optimize.search_space import stock_blade_flat, suggest_params
    stock = stock_blade_flat("a12x25")
    spec = sd.flat_to_seed(stock, sd.optimizer_bounds("open"), label="stock")
    s = _study(pop=16)
    sd.enqueue_seeds(s, [spec], population_size=16)
    built = {}

    def o(t):
        bp = suggest_params(t, space="open")
        built["n"] = bp.n_blades
        built["stg_mid"] = bp.stations[1].stagger_deg
        return 0.0, 0.0

    s.optimize(o, n_trials=1)
    assert built["n"] == int(stock["n_blades"])
    assert built["stg_mid"] == pytest.approx(stock["stagger_mid"])


def test_default_sequence_unchanged_when_no_seeds():
    from fansim.optimize.search_space import suggest_params

    def run(enqueue_empty):
        s = _study(pop=16, seed=42)
        if enqueue_empty:
            sd.enqueue_seeds(s, [], population_size=16)
        got = []

        def o(t):
            suggest_params(t, space="open")
            got.append(dict(t.params))
            return 0.0, 0.0

        s.optimize(o, n_trials=20)
        return got

    assert run(False) == run(True)


def test_surrogate_nsga_accepts_seed_designs():
    import inspect
    from fansim.optimize.surrogate_search import nsga_on_surrogate
    assert "seed_designs" in inspect.signature(nsga_on_surrogate).parameters


def test_cli_has_seed_from_flag():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "scripts" / "run_optimization.py"
    spec = importlib.util.spec_from_file_location("run_optimization_l94", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    args = mod.build_parser().parse_args(["--seed-from", "stock", "--seed-from", "p.json"])
    assert args.seed_from == ["stock", "p.json"]
    assert mod.build_parser().parse_args([]).seed_from is None
