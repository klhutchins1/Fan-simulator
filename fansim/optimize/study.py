"""Optuna multi-objective study (NSGA-II) over the blade design vector.

Each trial: sample a design -> evaluate_candidate (gates + CFD at two operating points) ->
report (cfm_free, cfm_load, efficiency). Infeasible designs return large-negative objectives
so the sampler learns to avoid them. The study is backed by SQLite so it is resumable.
"""

from __future__ import annotations

import contextlib
import copy
import json
from pathlib import Path

import optuna

from fansim.cfd.metrics import CFD_VERSION
from fansim.geometry.blade import SHROUD_DEFAULT_MM, BladeParams, apply_notched_tips, apply_sickle
from fansim.geometry.gurney import gurney_allowed_for_search
from fansim.optimize.objectives import evaluate_candidate
from fansim.optimize.search_space import (
    OBJECTIVE_DIRECTIONS,
    OBJECTIVE_NAMES,
    TIP_CAP_CLEARANCE_MM,
    suggest_features,
    suggest_params,
    suggest_sickle,
    suggest_stator,
)
from fansim.optimize.trial_attrs import trial_flat

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _bem_shutoff_pa(params, rpm: float) -> float:
    """BEM shut-off Pa for the opt-in fourth objective. Never raises."""
    from fansim.optimize.objectives import INFEASIBLE
    try:
        from fansim.fan_bem import pq_curve
        curve = pq_curve(params, float(rpm))
        v = float(curve.shutoff_dp_pa)
        return v if v > 0.0 else INFEASIBLE
    except Exception:  # noqa: BLE001 - opt-in goal must never break a trial
        return INFEASIBLE



def optimizer_max_tip_radius(spec, with_shroud: bool = False) -> float:
    """Largest sampled tip_radius (mm) that still fits ``spec``'s frame.

    Sampled blades use the BladeParams default ``cylindrical_tip``, which trims the solid to exactly
    tip_radius, so only the frame clearance is needed (a12x25: 54.5 mm, = Stock). The old 4 mm margin
    was for untrimmed tips whose LE/TE corners bulge past tip_radius; it applies only if that
    default is ever turned off. A tip ring sits outside the tip, so it comes off the cap too.
    """
    bulge_mm = 0.0 if BladeParams().cylindrical_tip else 4.0
    cap = spec.tip_dia_mm[1] / 2.0 - max(TIP_CAP_CLEARANCE_MM, bulge_mm)
    if with_shroud:
        cap = max(20.0, cap - SHROUD_DEFAULT_MM)
    return cap


def make_study(study_name: str, storage: str, seed: int | None = 42,
               directions=None) -> optuna.Study:
    sampler = optuna.samplers.NSGAIISampler(seed=seed, population_size=16)
    return optuna.create_study(
        study_name=study_name,
        storage=storage,
        sampler=sampler,
        directions=list(directions) if directions is not None else list(OBJECTIVE_DIRECTIONS),
        load_if_exists=True,
    )


def _fit_prescreen_surrogates(
    surrogate_db: str | Path | None,
    *,
    surrogate_boost: bool,
    surrogate_nn: bool,
) -> tuple[list, list, list]:
    """Fit free and load prescreen surrogates from catalog DB."""
    from fansim.catalog import CATALOG_DB
    from fansim.surrogate.catalog import prescreen_fit

    db = Path(surrogate_db) if surrogate_db is not None else CATALOG_DB
    if surrogate_nn and surrogate_boost:
        print("surrogate-prescreen: nn enabled; boost ignored")

    surr_free_xy: list = [None, None]
    surr_load_xy: list = [None, None]
    surr_models: list = [None, None]
    specs = (
        ("free", {"boost": surrogate_boost, "nn": surrogate_nn}, surr_free_xy, 0),
        ("load", {"y_attr": "cfm_load", "require_k": True, "boost": surrogate_boost, "nn": surrogate_nn}, surr_load_xy, 1),
    )
    for label, kw, xy_cell, idx in specs:
        surrogate, x_arr, y_arr, why = prescreen_fit(db, **kw)
        if surrogate is None:
            print(f"surrogate-prescreen: {label} off ({why})")
        else:
            xy_cell[0], xy_cell[1] = x_arr, y_arr
            surr_models[idx] = surrogate
            if why:
                print(f"surrogate-prescreen: {label} ({why})")
            elif surrogate_nn:
                print(f"surrogate-prescreen: {label} nn+GP ensemble")
            elif surrogate_boost:
                print(f"surrogate-prescreen: {label} boost+GP ensemble")
    return surr_models, surr_free_xy, surr_load_xy


def _update_online_surrogates(
    params,
    result,
    surr_models: list,
    surr_free_xy: list,
    surr_load_xy: list,
) -> None:
    """Online GP update (§7.4): teach the in-memory screen from this study's CFD."""
    with contextlib.suppress(Exception):  # online update must never break the study
        from fansim.surrogate.catalog import append_and_refit
        from fansim.surrogate.features import feature_vector

        x = feature_vector(params)
        if surr_models[0] is not None and surr_free_xy[0] is not None and result.cfm_free > -1e5:
            surr_models[0], surr_free_xy[0], surr_free_xy[1] = append_and_refit(
                surr_models[0], surr_free_xy[0], surr_free_xy[1], x, result.cfm_free,
            )
        if (
            surr_models[1] is not None
            and surr_load_xy[0] is not None
            and result.raw.get("k") is not None
            and result.cfm_load > -1e5
        ):
            surr_models[1], surr_load_xy[0], surr_load_xy[1] = append_and_refit(
                surr_models[1], surr_load_xy[0], surr_load_xy[1], x, result.cfm_load,
            )


def _record_trial_attrs(
    trial: optuna.Trial,
    params,
    result,
    workdir: Path,
    *,
    load_pa: float,
    refine_op: bool,
    wall_ks_mm: float | None,
    with_noise: bool,
) -> None:
    """Persist trial user_attrs and ``result.json``."""
    trial.set_user_attr("feasible", result.feasible)
    trial.set_user_attr("reason", result.reason)
    if result.raw.get("converged") is not None:  # QA-65: loaded point settled? (caption K1)
        trial.set_user_attr("converged", bool(result.raw["converged"]))
    trial.set_user_attr("n_blades", params.n_blades)
    trial.set_user_attr("runtime_s", result.runtime_s)
    trial.set_user_attr("cfd_version", CFD_VERSION)  # so stale (pre-fix) scores are detectable
    if result.raw.get("surf_max") is not None:   # mesh level actually used (§23.39 floor)
        trial.set_user_attr("surf_max", int(result.raw["surf_max"]))
    if result.raw.get("motor_eff") is not None:  # motor budget the derate used
        trial.set_user_attr("motor_eff", float(result.raw["motor_eff"]))
    if result.raw.get("hub_clip") is not None:   # blades cut at the hub face
        trial.set_user_attr("hub_clip", bool(result.raw["hub_clip"]))
    # The hose the load score is on; without it, load CFM across runs can't be compared
    # (2026-10-07: had to be inferred from result.json's system-curve k).
    trial.set_user_attr("load_pa", float(load_pa))
    trial.set_user_attr("refine_op", bool(refine_op))
    if wall_ks_mm is not None and float(wall_ks_mm) > 0:
        trial.set_user_attr("wall_ks_mm", float(wall_ks_mm))
    if with_noise:
        trial.set_user_attr("noise_swl", result.noise_swl)
    if "sanity_status" in result.raw:
        trial.set_user_attr("sanity_status", result.raw["sanity_status"])
        trial.set_user_attr("sanity", result.raw.get("sanity", []))
    if result.raw:
        (workdir / "result.json").write_text(
            json.dumps(result.to_dict(), indent=2), encoding="utf-8",
        )


def run_study(
    n_trials: int,
    out_dir: str | Path,
    study_name: str = "fansim",
    procs: int = 8,
    base_cell: float = 0.005,
    iters: int = 1000,
    load_pa: float = 1.0,
    with_features: bool = False,
    base_params: BladeParams | None = None,
    space: str = "open",
    with_spacing: bool = False,
    with_extended: bool = False,
    min_sol_mid: float | None = None,
    min_sol_tip: float | None = None,
    with_noise: bool = False,
    noise_model: str = "loading",
    fan_model: str = "a12x25",
    mountable: bool = False,
    with_winglet: bool = False,
    with_shroud: bool = False,
    with_sickle: bool = False,
    with_notched_tips: bool = False,
    refine_op: bool = False,
    stator: bool = False,
    stator_stack: bool = False,
    stepped_inlet: bool = False,
    bem_prescreen_cfm: float = 0.0,
    tip_gap_mm: float | None = None,
    surrogate_prescreen_cfm: float = 0.0,
    surrogate_db: str | Path | None = None,
    surrogate_boost: bool = False,
    surrogate_nn: bool = False,
    surrogate_conformal: bool | None = None,
    search_rpm: bool = False,
    rpm_min: float | None = None,
    rpm_max: float | None = None,
    wall_ks_mm: float | None = None,
    material: str = "PETG",
    centre_hub_htr: bool = False,
    htr_cfm: float | None = None,
    htr_dp_pa: float | None = None,
    htr_rpm: float | None = None,
    htr_rho: float | None = None,
    on_trial=None,
    with_shutoff_pa: bool = False,
    with_goal_report: bool = False,
    seed_designs: list[str] | None = None,
    seed_out_of_range: str = "reject",
    constraints: bool = False,
) -> optuna.Study:
    from fansim.fan_spec import get_fan_spec, mount_min_hub_radius
    from fansim.manufacturability.materials import DEFAULT_MATERIAL, MATERIALS
    from fansim.optimize.pwm_table import resolve_pwm_table, suggest_rpm

    if stator and stator_stack:
        raise SystemExit("cannot combine --stator and --stator-stack")
    mat = str(material or DEFAULT_MATERIAL)
    if mat not in MATERIALS:
        print(f"WARNING: unknown material {mat!r}; using {DEFAULT_MATERIAL}")
        mat = DEFAULT_MATERIAL
    spec = get_fan_spec(fan_model)
    max_tip_radius = optimizer_max_tip_radius(spec, with_shroud=with_shroud)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    storage = f"sqlite:///{(out_dir / 'study.db').as_posix()}"
    directions = list(OBJECTIVE_DIRECTIONS)
    if with_shutoff_pa:
        directions.append("maximize")
    if with_noise:
        directions.append("minimize")
    study = make_study(study_name, storage, directions=directions)

    # --mountable: sample the hub radius in [motor-mount minimum, hub-diameter max/2] so every design
    # can actually house the motor (and gate any that slip through). Needs a fan model with a motor_mount.
    hub_range = None
    if mountable:
        lo = mount_min_hub_radius(spec)
        if lo is None:
            raise SystemExit(f"--mountable: fan model '{fan_model}' has no motor_mount defined.")
        hi = max(lo + 0.1, spec.hub_dia_mm[1] / 2.0)
        hub_range = (lo, hi)

    # Opt-in: centre the sampled hub window on Wang & Kruyt Eq. 17 (lead #71).
    # Default is off, so today's search range is unchanged. Out-of-range duties
    # (near free air) leave the incoming bounds alone and never invent a κ_opt.
    if centre_hub_htr:
        from fansim.optimize.meanline import (
            centred_hub_radius_range,
            flow_pressure_coefficients,
            kappa_opt_free_vortex,
        )
        from fansim.optimize.search_space import EXTENDED
        from fansim.physics.air import RHO_AMCA

        cfm = htr_cfm
        dp = htr_dp_pa if htr_dp_pa is not None else float(load_pa)
        rpm = htr_rpm if htr_rpm is not None else 2000.0
        rho = float(htr_rho) if htr_rho is not None else RHO_AMCA
        if cfm is not None and float(cfm) > 0.0 and float(dp) > 0.0 and float(rpm) > 0.0:
            tip_mm = float(spec.tip_dia_mm[1]) / 2.0
            from fansim.optimize.meanline import CFM_PER_M3S
            q = float(cfm) / CFM_PER_M3S
            phi, psi = flow_pressure_coefficients(q, float(dp), float(rpm), tip_mm / 1000.0, rho)
            k_opt = kappa_opt_free_vortex(phi, psi)
            base = hub_range or EXTENDED["hub_radius"]
            mount_lo = hub_range[0] if mountable and hub_range is not None else None
            hub_range = centred_hub_radius_range(
                k_opt, tip_mm, lo_mm=base[0], hi_mm=base[1], mount_min_mm=mount_lo,
            )

    pwm_table = None
    if search_rpm:
        pwm_table = resolve_pwm_table(rpm_min, rpm_max)

    if surrogate_prescreen_cfm > 0.0:
        surr_models, surr_free_xy, surr_load_xy = _fit_prescreen_surrogates(
            surrogate_db, surrogate_boost=surrogate_boost, surrogate_nn=surrogate_nn,
        )
    else:
        surr_free_xy = [None, None]
        surr_load_xy = [None, None]
        # Mutable cells so the trial closure can rebind models after online refit.
        surr_models = [None, None]  # [free, load]

    # Lead #90 (opt-in): leave-one-out conformal check of the screen's sigma. Off unless
    # surrogate_conformal=True or FANSIM_SURROGATE_CONFORMAL is truthy. Info-only readout;
    # the skip multiplier changes only when the calibration is usable (else k=1 + warning).
    surr_kappa = 1.0
    if surrogate_prescreen_cfm > 0.0:
        from fansim.surrogate.conformal import conformal_enabled, loo_conformal_kappa
        if surrogate_conformal is None:
            surrogate_conformal = conformal_enabled()
        if surrogate_conformal:
            screen_xy = (surr_load_xy if surr_models[1] is not None else surr_free_xy)
            screen_model = surr_models[1] if surr_models[1] is not None else surr_models[0]
            if screen_model is None or screen_xy[0] is None:
                print("surrogate-conformal: no fitted screen; keeping k=1")
            else:
                try:
                    cal = loo_conformal_kappa(
                        screen_xy[0], screen_xy[1], sided="upper",
                        model_factory=lambda: type(screen_model)())
                except Exception as exc:  # noqa: BLE001 - info-only; never break the study
                    cal = None
                    print(f"surrogate-conformal: WARNING calibration failed "
                          f"({type(exc).__name__}: {exc}); keeping k=1")
                if cal is not None:
                    surr_kappa = cal.k
                    print("surrogate-conformal: " + cal.readout())
                    for w in cal.warnings:
                        print("surrogate-conformal: WARNING " + w)

    # Lead 94 (opt-in): evaluate known-good designs first AND let NSGA-II breed from them.
    if seed_designs and len(study.trials) == 0:   # a resumed study keeps its own history
        from fansim.optimize.seed_designs import (
            enqueue_seeds, optimizer_bounds, prepare_seeds, warn_seed_report)
        _bounds = optimizer_bounds(
            space, with_features=with_features, with_spacing=with_spacing,
            with_extended=with_extended, hub_radius_range=hub_range, with_winglet=with_winglet,
            with_shroud=with_shroud, with_sickle=with_sickle, stator=stator or stator_stack,
            max_tip_radius=max_tip_radius)
        _specs = prepare_seeds(seed_designs, _bounds, on_out_of_range=seed_out_of_range)
        warn_seed_report(enqueue_seeds(study, _specs, population_size=16))
    elif seed_designs:
        print("seed-from: study already has trials (resumed); seeds not enqueued")

    def objective(trial: optuna.Trial):
        allow_gurney = gurney_allowed_for_search(load_pa=load_pa)
        if base_params is not None:
            # Feature-isolation study: fix the base geometry, vary only the feature layer.
            params = copy.deepcopy(base_params)
            params.features = suggest_features(trial, allow_gurney=allow_gurney)
        else:
            params = suggest_params(trial, with_features=with_features, space=space,
                                    with_spacing=with_spacing, with_extended=with_extended,
                                    hub_radius_range=hub_range, with_winglet=with_winglet,
                                    with_shroud=with_shroud,
                                    max_tip_radius=max_tip_radius,
                                    allow_gurney=allow_gurney)
        if with_sickle:
            sickle_mm = suggest_sickle(trial)
            apply_sickle(params, sickle_mm)
            trial.set_user_attr("sickle_mm", float(sickle_mm))
        if with_notched_tips:
            apply_notched_tips(params)
        if with_shroud:
            trial.set_user_attr("shroud_thick_mm", float(params.shroud_thick_mm))
        stator_kw: dict = {}
        if stator or stator_stack:
            stator_kw = suggest_stator(trial, n_blades=params.n_blades)
        trial_rpm = suggest_rpm(trial, pwm_table) if search_rpm else None
        workdir = out_dir / "trials" / f"trial_{trial.number:04d}"
        result = evaluate_candidate(params, workdir, procs=procs, base_cell=base_cell,
                                    iters=iters, load_pa=load_pa,
                                    material=mat,
                                    min_sol_mid=min_sol_mid, min_sol_tip=min_sol_tip,
                                    with_noise=with_noise, noise_model=noise_model, spec=spec,
                                    require_mountable=mountable, bem_prescreen_cfm=bem_prescreen_cfm,
                                    tip_gap_mm=tip_gap_mm,
                                    surrogate_prescreen_cfm=surrogate_prescreen_cfm,
                                    surrogate=surr_models[0], surrogate_load=surr_models[1],
                                    surrogate_kappa=surr_kappa,
                                    refine_op=refine_op, stator=stator,
                                    stator_stack=stator_stack,
                                    stator_stagger_deg=stator_kw.get("stagger_deg"),
                                    stator_n_extra=stator_kw.get("n_extra"),
                                    stepped_inlet=stepped_inlet,
                                    rpm=trial_rpm,
                                    wall_ks_mm=wall_ks_mm,
                                    constraints=constraints)
        if constraints:
            from fansim.optimize.constraints import apply_trial_constraints, violations_for

            apply_trial_constraints(
                trial, result.violations or violations_for(result.feasible, result.reason)
            )
        if result.feasible and surrogate_prescreen_cfm > 0.0:
            _update_online_surrogates(params, result, surr_models, surr_free_xy, surr_load_xy)
        _record_trial_attrs(
            trial, params, result, workdir,
            load_pa=load_pa, refine_op=refine_op, wall_ks_mm=wall_ks_mm, with_noise=with_noise,
        )
        if on_trial:
            on_trial(trial, params, result)
        if with_shutoff_pa:
            rpm_for_bem = float(trial_rpm) if trial_rpm is not None else 2000.0
            result.shutoff_pa = (
                _bem_shutoff_pa(params, rpm_for_bem) if result.feasible else result.shutoff_pa
            )
            trial.set_user_attr("shutoff_pa", result.shutoff_pa)
        return result.as_tuple(with_noise=with_noise, with_shutoff_pa=with_shutoff_pa)

    study.optimize(objective, n_trials=n_trials)
    return study


def pareto_summary(study: optuna.Study) -> list[dict]:
    """Feasible best-trials on the Pareto front, as plain dicts."""
    rows = []
    for t in study.best_trials:
        if not t.user_attrs.get("feasible", False):
            continue
        names = list(OBJECTIVE_NAMES)
        extra = len(t.values) - 3
        if extra == 1:
            names.append("noise_swl" if "noise_swl" in t.user_attrs else "shutoff_pa")
        elif extra >= 2:
            names.extend(["shutoff_pa", "noise_swl"])
        shroud = float(t.user_attrs.get("shroud_thick_mm", 0.0) or 0.0)
        params = trial_flat(t)
        params.setdefault("shroud_thick_mm", shroud)  # --shroud stamps after sampling; carry it in params
        rows.append({
            "trial": t.number,
            "n_blades": t.user_attrs.get("n_blades"),
            **{name: round(val, 2) for name, val in zip(names, t.values)},
            "shroud_thick_mm": shroud,
            "params": params,
        })
    return rows
