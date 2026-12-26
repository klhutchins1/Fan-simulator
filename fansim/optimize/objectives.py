"""Evaluate one blade design into multi-objective performance numbers.

Objectives (all maximized):
  * cfm_free   -- airflow at free delivery (back-pressure 0): raw flow capability
  * cfm_load   -- airflow at the system-curve operating point (load is Pa at 50 CFM on ΔP = k Q²)
  * efficiency -- aerodynamic efficiency at the system-curve operating point: power thriftiness

Operating points are kept on the STABLE part of the fan curve (low back-pressure). The old
2 Pa load sat in the near-stall region where the steady solve oscillates and never converges
(see docs/adversarial-review.md §3.4); every solve now reports whether its integrated flow
actually settled (`converged`/`flow_drift_pct`, the tail-mean shift; swing reported separately
as `oscillation_pct`), and unconverged results are flagged.

Lightweight manufacturability + structural gates reject un-buildable designs cheaply,
before any CFD is spent on them.
"""

from __future__ import annotations

import dataclasses
import json
import math
import shutil
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fansim.cfd.casing import export_casing_stl
from fansim.cfd.domain import OPTIMIZER_TIP_GAP_MM, remaining_tip_gap_mm, rig_for_impeller
from fansim.cfd.frame import export_frame_stl, stack_frame_z_start_mm
from fansim.cfd.metrics import FanMetrics, latest_pp_file, parse_fan_metrics
from fansim.cfd.openfoam_case import (
    ASSESS_SURF_MAX_FLOOR,
    MeshResolution,
    build_case,
    run_mesh,
    run_solve,
)
from fansim.cfd.orientation import prepare_axial_cfd
from fansim.cfd.runner import OpenFOAMRunner
from fansim.cfd.sanity import FAIL as SANITY_FAIL
from fansim.cfd.sanity import overall as sanity_overall
from fansim.cfd.sanity import run_sanity
from fansim.cfd.sanity import summarize as summarize_sanity
from fansim.cfd.stator import export_stator_stl
from fansim.fan_spec import (
    A12X25,
    FanSpec,
    check_build,
    estimate_weight_g,
    mount_min_hub_radius,
    over_spec_flags,
)
from fansim.geometry import build_impeller, export_stl, watertight_report
from fansim.geometry.blade import (
    BladeParams,
    blade_solidity,
    min_blade_wall_mm,
    signed_design_camber,
    validate_blade_params,
)
from fansim.manufacturability.fdm_rules import check_printability
from fansim.optimize.near_stall import near_stall_report
from fansim.optimize.print_penalty import apply_print_penalty, tip_section_thickness
from fansim.optimize.system_curve import (
    REF_CFM,
    SystemCurveError,
    bem_exploit_reason,
    bem_screen_cfm,
    derated_probe_pa,
    refine_operating_metrics,
    score_operating_point,
)
from fansim.structural.deflection import (
    deflection_report,
    root_bending_stress,
)
from fansim.structural.flutter import flutter_report
from fansim.structural.stress import centrifugal_root_stress

INFEASIBLE = -1.0e6      # rejected value for MAXIMIZED objectives (optimizer avoids them)
INFEASIBLE_NOISE = 1.0e6  # rejected value for the MINIMIZED noise objective (high = bad)
# Free-air metrics written as soon as that solve finishes, so a run killed during the load solve
# still reports its free-air result (fansim.optimize.isolated_eval.partial_free_note).
PARTIAL_FREE_FILE = "_partial_free.json"
FREE_HISTORY_DIR = "free_history"  # free-air outletFlow + moment histories, kept past the load solve

# Layered GCI campaign (roadmap §1.5 / §10.8): p≈0.28, GCI_fine≈21%, not asymptotic.
# Do not quote screening CFM with a 3–5% bar. Shared by axial / mixed / CROR / volute evaluate.
SCREENING_GRID_STAMP = {
    "grid_converged": False,
    "grid_note": "screening mesh not grid-converged (GCI_fine≈21%, p≈0.28)",
}


@dataclass
class ObjectiveResult:
    feasible: bool
    cfm_free: float = INFEASIBLE
    cfm_load: float = INFEASIBLE
    efficiency: float = INFEASIBLE
    noise_swl: float = INFEASIBLE_NOISE  # Proudman broadband SWL [dB] at free delivery (minimize)
    shutoff_pa: float = INFEASIBLE  # opt-in BEM shut-off / peak-static proxy (maximize; caveated)
    actual_rpm: float = 0.0            # RPM the motor actually holds under load (<= rated if power-limited)
    over_spec: list = field(default_factory=list)  # nominal limits exceeded within leeway (flags)
    reason: str = ""
    raw: dict = field(default_factory=dict)
    runtime_s: float = 0.0
    violations: dict = field(default_factory=dict)  # opt-in gate margins; omitted from to_dict

    def as_tuple(self, with_noise: bool = False, with_shutoff_pa: bool = False) -> tuple[float, ...]:
        """Objective tuple: (cfm_free, cfm_load, efficiency[, shutoff_pa][, noise_swl])."""
        base: tuple[float, ...] = (self.cfm_free, self.cfm_load, self.efficiency)
        if with_shutoff_pa:
            base = base + (self.shutoff_pa,)
        return base + (self.noise_swl,) if with_noise else base

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload.pop("violations", None)
        return payload


def _infeasible(reason: str, t0: float, raw: dict | None = None) -> ObjectiveResult:
    return ObjectiveResult(False, reason=reason, runtime_s=round(time.time() - t0, 1),
                           raw=raw or {})


def _operating_point_reason(
    exc: Exception,
    *,
    free_signed: float,
    probe_signed: float,
    derate: float,
    p_free_pa: float,
    p_probe_pa: float,
    converged: bool,
    free_drift_pct: float,
    load_drift_pct: float,
    free_osc_pct: float = 0.0,
    load_osc_pct: float = 0.0,
) -> str:
    """Human-readable reason when the system-curve intersection fails, degrading gracefully.

    Rather than surface the raw ``probe CFM must be positive``, report the free-air delivery and
    *why* there is no loaded operating point. Two physical cases, distinguished by the SIGNED CFD
    flow (metrics.py: negative reads as reverse flow, never masked by abs):

    * free delivery itself reversed -> almost always a duct/spin sign problem (actionable hint);
    * free delivery is fine but the hose probe reversed -> the fan's CFD static ceiling is below
      the hose, so it stalls at this load (CFD's static ceiling is a little below the datasheet's,
      about 10 %; G4 / QA-71). Suggest a lighter
      hose instead of a cryptic reject.
    """
    conv = "" if converged else (
        f"; steady solve UNCONVERGED (free mean shift {free_drift_pct:.1f}%, "
        f"osc {free_osc_pct:.1f}%; load mean shift {load_drift_pct:.1f}%, "
        f"osc {load_osc_pct:.1f}%) — number is a solver artifact near stall")
    if free_signed <= 0.0:
        return (
            f"system-curve: {exc} — free outletFlow {free_signed:+.1f} CFM (signed); "
            "reverse/zero flow usually means the rotor orientation or axial BC fought the blades "
            f"(see fansim/cfd/orientation.py).{conv}"
        )
    if probe_signed <= 0.0:
        return (
            f"stalls at this hose — free delivery {free_signed * derate:.1f} CFM, but the "
            f"{p_probe_pa:.1f} Pa probe reverses to {probe_signed:+.1f} CFM (CFD static ceiling "
            f"is below the hose; CFD's static ceiling is a little below the datasheet's, about 10 %). "
            f"Try a lighter hose.{conv}"
        )
    return (
        f"system-curve: {exc} (free {p_free_pa:.1f} Pa, probe {p_probe_pa:.1f} Pa)"
    )


def printed_weight_g(stl: Path, material: str) -> tuple[float | None, str | None]:
    """Printed mass [g] from STL volume, or (None, error) if trimesh cannot read volume (O6 / #52)."""
    try:
        import trimesh
        vol = abs(float(trimesh.load(str(stl)).volume))
        return estimate_weight_g(vol, material), None
    except Exception as exc:  # noqa: BLE001 — volume optional; caller stamps weight_error
        return None, f"{type(exc).__name__}: {exc}"


@dataclass
class _GateContext:
    """Outputs from cheap structural/manufacturability/clearance gates."""

    gap_raw: dict[str, Any]
    remaining: float
    casing_id: float
    vibration_warning: str
    printable: Any
    stress: Any
    defl: Any


@dataclass
class _GeometryContext:
    """Outputs from impeller STL build, watertight, envelope, and solidity checks."""

    stl: Path
    dia: float
    depth: float
    weight_g: float | None


@dataclass
class _CfdContext:
    """Outputs from meshing and free/load OpenFOAM solves."""

    m_free: FanMetrics
    m_load: FanMetrics
    noise_swl: float
    sanity_note: str
    solve_at: Callable[[float, str | None], FanMetrics]


def _run_cheap_gates(
    params: BladeParams,
    *,
    spec: FanSpec,
    material: str,
    load_pa: float,
    require_mountable: bool,
    tip_gap_mm: float | None,
    t0: float,
    runout_mm: float = 0.0,
    ovality_mm: float = 0.0,
) -> tuple[_GateContext | None, ObjectiveResult | None]:
    """Run cheap pre-CFD gates: mountability, parameter validity, print, stress, tip gap, FSI."""
    if require_mountable:
        need = mount_min_hub_radius(spec)
        if need is not None and params.hub_radius < need:
            return None, _infeasible(
                f"not mountable: hub radius {params.hub_radius:.1f} < {need:.1f} mm "
                f"needed to house the {spec.name} motor", t0)
    try:
        validate_blade_params(params)
    except ValueError as exc:
        return None, _infeasible(str(exc), t0)
    printable = check_printability(params)
    if not printable.printable:
        return None, _infeasible(f"unprintable: {printable.reason}", t0)
    stress = centrifugal_root_stress(params, material=material)
    if not stress.ok:
        return None, _infeasible(f"overstressed: {stress.reason}", t0)
    bend = root_bending_stress(params, material=material, load_pa=float(load_pa))
    if not bend.ok:
        return None, _infeasible(f"root bending: {bend.reason}", t0)
    # Resonance gate (UI Assess material picker / §7.6 flutter) — stamps beam_regime (§19.18).
    flutter = flutter_report(params, material=material)
    # WARNING, not a reject (user decision 2026-10-08): the Euler-Bernoulli beam model is
    # order-of-magnitude (§19.18) and unverified against printed blades. Stamped on the result;
    # revisit once print/measure data exists (roadmap §23.40).
    if not flutter.ok:
        vibration_warning = f"⚠ vibration risk (unverified until prints): {flutter.reason}"
    elif getattr(flutter, "campbell_watch", False):
        vibration_warning = f"⚠ vibration watch (unverified until prints): {flutter.reason}"
    else:
        vibration_warning = ""

    if tip_gap_mm is None:
        tip_gap_mm = OPTIMIZER_TIP_GAP_MM
    floor = float(tip_gap_mm)
    casing_id = float(spec.tip_dia_mm[1])
    remaining = remaining_tip_gap_mm(params, casing_id)
    gap_raw: dict[str, Any] = {
        "tip_gap_mm": remaining,
        "casing_id_mm": casing_id,
        "tip_gap_floor_mm": floor,
        "beam_aspect": float(flutter.beam_aspect),
        "beam_regime_ok": bool(flutter.beam_regime_ok),
        "f1_hz": float(flutter.f1_hz),
        "bpf_hz": float(flutter.bpf_hz),
        "f1_bpf_margin": float(flutter.margin),
        "bpf_ok": bool(getattr(flutter, "bpf_ok", flutter.ok)),
        "campbell_ok": bool(getattr(flutter, "campbell_ok", flutter.ok)),
        "campbell_watch": bool(getattr(flutter, "campbell_watch", False)),
        "n_struts": int(getattr(flutter, "n_struts", 4)),
        "campbell_crossings": [
            {"engine_order": int(c.engine_order), "rpm": float(c.rpm),
             "severity": str(c.severity), "in_window": bool(c.in_window)}
            for c in getattr(flutter, "crossings", ())
            if getattr(c, "in_window", False) or (
                getattr(c, "severity", "") == "strong" and getattr(c, "at_or_below_hi", False)
            )
        ],
        "vibration_warning": vibration_warning,
        **SCREENING_GRID_STAMP,
    }
    if remaining < floor:
        return None, _infeasible(
            f"{spec.name}: tip gap {remaining:.2f} mm < min {floor:.2f} mm "
            f"to {casing_id:.0f} mm frame",
            t0, raw=gap_raw)
    # FSI tip-rub gate (§7.6): δ ≥ leftover tip gap.
    defl = deflection_report(
        params, tip_gap_mm=remaining, material=material, load_pa=float(load_pa),
        runout_mm=runout_mm, ovality_mm=ovality_mm,
    )
    gap_raw["tip_deflection_mm"] = float(defl.tip_deflection_mm)
    gap_raw["beam_aspect"] = float(defl.beam_aspect)
    gap_raw["beam_regime_ok"] = bool(defl.beam_regime_ok and flutter.beam_regime_ok)
    if defl.reason and "WARN" in defl.reason:
        gap_raw["beam_regime_warn"] = defl.reason
    elif (not flutter.beam_regime_ok) or (flutter.reason and "WARN beam regime" in flutter.reason):
        gap_raw["beam_regime_warn"] = flutter.reason
    if not defl.ok:
        return None, _infeasible(defl.reason, t0, raw=gap_raw)
    return _GateContext(
        gap_raw=gap_raw,
        remaining=remaining,
        casing_id=casing_id,
        vibration_warning=vibration_warning,
        printable=printable,
        stress=stress,
        defl=defl,
    ), None


def _run_prescreens(
    params: BladeParams,
    *,
    target_rpm: float,
    load_pa: float,
    remaining: float,
    gap_raw: dict[str, Any],
    exploit_guard: bool,
    bem_prescreen_cfm: float,
    stator: bool,
    surrogate_prescreen_cfm: float,
    surrogate: Any,
    surrogate_load: Any,
    t0: float,
    surrogate_kappa: float = 1.0,
) -> ObjectiveResult | None:
    """Run BEM exploit guard, near-stall stamp, BEM pre-screen, and GP surrogate pre-screen."""
    # --- Exploit guard (QA-4): always on, ~0.1 s. Refuse blades the axial-force BEM says cannot
    # pump (paddles, wrong-hand blades) instead of spending a ~20 min CFD run on them. ---
    if exploit_guard:
        try:
            why = bem_exploit_reason(params, target_rpm, remaining)
        except Exception as exc:  # noqa: BLE001 - the guard must never break the eval
            why = ""
            gap_raw["exploit_guard_error"] = f"{type(exc).__name__}: {exc}"
        if why:
            return _infeasible(f"bem-guard: {why} (axial-force BEM; skipped CFD)", t0, raw=gap_raw)

    # --- Near-stall warning (25.10): stamp only. Never skips CFD, never changes scores. ---
    try:
        ns = near_stall_report(params, float(target_rpm), float(load_pa), remaining)
        gap_raw["near_stall"] = bool(ns.flagged)
        gap_raw["near_stall_rule"] = ns.rule
        gap_raw["near_stall_reason"] = ns.reason
    except Exception as exc:  # noqa: BLE001 - warning must never break the eval
        gap_raw["near_stall_error"] = f"{type(exc).__name__}: {exc}"

    # --- BEM pre-screen (roadmap §7.1c): reject clearly-non-viable designs before CFD.
    # Floor is on hose operating CFM (same axis as CFD cfm_load), not free-delivery.
    # Off (0.0) by default. Cheap; never allowed to break the eval. ---
    if bem_prescreen_cfm > 0.0:
        try:
            bem_free, bem_op = bem_screen_cfm(
                params, target_rpm, load_pa, remaining, stator=bool(stator))
            gap_raw["bem_cfm_free"] = bem_free
            gap_raw["bem_cfm_load"] = bem_op
            if bem_op < bem_prescreen_cfm:
                return _infeasible(
                    f"bem-prescreen: {bem_op:.0f} CFM load < {bem_prescreen_cfm:.0f} "
                    f"floor (free {bem_free:.0f}; skipped CFD)",
                    t0, raw=gap_raw,
                )
        except Exception as exc:  # noqa: BLE001 - the screen must never break the eval
            # RV-3: stamp it. A silent pass sent the design to CFD with no trace of the crash.
            gap_raw["bem_prescreen_error"] = f"{type(exc).__name__}: {exc}"

    # --- Catalog GP pre-screen (roadmap §7.4): skip CFD when the GP is confident the
    # predicted CFM is below the floor (mean + 1 std). Prefer the load-line GP when fitted.
    # Uncertain (large std) still goes to CFD. Off by default. Predict crashes are
    # infeasible — never silent CFD (§9.6). ---
    screen = surrogate_load if surrogate_load is not None else surrogate
    label = "load" if surrogate_load is not None else "free"
    raw_mu = "surr_cfm_load" if surrogate_load is not None else "surr_cfm_free"
    if surrogate_prescreen_cfm > 0.0 and screen is not None:
        try:
            from fansim.surrogate.features import feature_vector, would_skip
            mu, sigma = screen.predict(
                feature_vector(params).reshape(1, -1), return_std=True)
            mu, sigma = float(mu[0]), float(sigma[0])
            gap_raw[raw_mu] = mu
            gap_raw["surr_std"] = sigma
            if would_skip(mu, sigma, surrogate_prescreen_cfm, kappa=surrogate_kappa):
                _k = "" if float(surrogate_kappa) == 1.0 else f" (k={float(surrogate_kappa):.2f})"
                return _infeasible(
                    f"surrogate-prescreen: {mu:.0f}+/-{sigma:.0f} CFM {label}{_k} < "
                    f"{surrogate_prescreen_cfm:.0f} (skipped CFD)",
                    t0, raw=gap_raw)
        except Exception as exc:  # noqa: BLE001 - stamp; do not fall through to CFD (§9.6)
            gap_raw["surrogate_prescreen_error"] = f"{type(exc).__name__}: {exc}"
            return _infeasible(
                f"surrogate-prescreen failed: {type(exc).__name__}: {exc} (skipped CFD)",
                t0, raw=gap_raw)
    return None


def _build_and_gate_geometry(
    params: BladeParams,
    *,
    workdir: Path,
    spec: FanSpec,
    material: str,
    min_sol_mid: float | None,
    min_sol_tip: float | None,
    gap_raw: dict[str, Any],
    t0: float,
) -> tuple[_GeometryContext | None, ObjectiveResult | None]:
    """Build impeller STL and run watertight, spec envelope/weight, and solidity gates."""
    try:
        stl = export_stl(build_impeller(params), workdir / "impeller.stl")
    except Exception as exc:  # noqa: BLE001 - geometry/loft/boolean failure -> infeasible
        return None, _infeasible(f"geometry failed: {type(exc).__name__}: {exc}", t0, raw=gap_raw)
    rep = watertight_report(stl)
    if not rep.ok:
        return None, _infeasible(f"not watertight ({rep.n_bodies} bodies)", t0, raw=gap_raw)
    # Fan-model build gate: tip/hub diameter, depth, and printed weight must fit the model's spec.
    (xmin, ymin, zmin), (xmax, ymax, zmax) = rep.bounds_mm
    dia = 2.0 * max(abs(xmin), abs(xmax), abs(ymin), abs(ymax))
    depth = zmax - zmin
    hub_dia = 2.0 * params.hub_radius
    weight_g, weight_err = printed_weight_g(stl, material)
    if weight_err is not None:
        gap_raw["weight_error"] = weight_err  # O6 / #52: never silent when the weight gate is skipped
    ok, reason = check_build(spec, dia, hub_dia, depth, weight_g)
    if not ok:
        return None, _infeasible(reason, t0, raw=gap_raw)
    # Per-blade-loading cap (solidity floor): reject too-sparse blades that overload each vane.
    if min_sol_mid is not None or min_sol_tip is not None:
        sol = blade_solidity(params)
        if min_sol_mid is not None and sol["mid"] < min_sol_mid:
            return None, _infeasible(
                f"overloaded blades (sol_mid {sol['mid']:.2f} < {min_sol_mid})",
                t0, raw=gap_raw)
        if min_sol_tip is not None and sol["tip"] < min_sol_tip:
            return None, _infeasible(
                f"overloaded blades (sol_tip {sol['tip']:.2f} < {min_sol_tip})",
                t0, raw=gap_raw)
    return _GeometryContext(stl=stl, dia=dia, depth=depth, weight_g=weight_g), None


def _salvage_free_history(workdir: Path, m_free: FanMetrics, gap_raw: dict[str, Any]) -> None:
    """Persist free-air metrics and iteration history before the load solve wipes postProcessing."""
    try:
        (workdir / PARTIAL_FREE_FILE).write_text(
            json.dumps(m_free.to_dict()), encoding="utf-8")
        # The load solve wipes postProcessing; keep the free-air iteration history
        # (screening-tier audits replay it, e.g. scripts/screen_rank_audit.py).
        hist = workdir / FREE_HISTORY_DIR
        for fo, name in (("outletFlow", "surfaceFieldValue.dat"),
                         ("forces", "moment.dat")):
            try:
                src = latest_pp_file(workdir, fo, name)
            except FileNotFoundError:
                continue
            (hist / fo).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, hist / fo / name)
    except Exception as exc:  # noqa: BLE001 - salvage file is best-effort
        gap_raw["free_salvage_error"] = f"{type(exc).__name__}: {exc}"


def _stamp_sanity(
    sanity_by_label: dict[str, list],
    sanity_errors: dict[str, str],
    gap_raw: dict[str, Any],
) -> str:
    """Stamp flag-only sanity checks/errors into ``gap_raw`` and return summary note."""
    sanity_checks_all = [
        *sanity_by_label.get("free", []),
        *sanity_by_label.get("load", []),
    ]
    if sanity_errors:
        sanity_status = "ERROR"
        gap_raw["sanity_error"] = sanity_errors
    else:
        sanity_status = sanity_overall(sanity_checks_all) if sanity_checks_all else "SKIP"
    gap_raw["sanity"] = [
        {"phase": phase, **asdict(c)}
        for phase, checks in sanity_by_label.items()
        for c in checks
    ]
    gap_raw["sanity_status"] = sanity_status
    sanity_notes: list[str] = []
    if sanity_checks_all and sanity_overall(sanity_checks_all) == SANITY_FAIL:
        sanity_notes.append(summarize_sanity(sanity_checks_all))
    if sanity_errors:
        err_phases = ", ".join(f"{k}: {v}" for k, v in sanity_errors.items())
        sanity_notes.append(f"sanity ERROR ({err_phases})")
    return "  ".join(sanity_notes)


def _run_cfd_solves(
    params: BladeParams,
    *,
    workdir: Path,
    spec: FanSpec,
    stl: Path,
    remaining: float,
    casing_id: float,
    procs: int,
    base_cell: float,
    iters: int,
    load_pa: float,
    with_noise: bool,
    noise_model: str,
    wall_ks_mm: float | None,
    stator: bool,
    stator_stack: bool,
    stator_stagger_deg: float | None,
    stator_n_extra: int | None,
    stepped_inlet: bool,
    parallel_mesh: bool,
    surf_max_floor: int | None,
    gap_raw: dict[str, Any],
    t0: float,
) -> tuple[_CfdContext | None, ObjectiveResult | None]:
    """Orient rotor, build frame/stator/casing STLs, mesh once, solve free & load points."""
    # Duct lengths matter: short ducts put the outlet boundary too close to the fan and
    # under-predict flow ~15% + hurt convergence (2.0/4.0 diameters converge cleanly to ~77/81
    # for trial 2; the earlier 1.0/1.5 gave ~65/71 unconverged — see adversarial-review §3.4).
    # Reusing one meshed dir across back-pressures was verified to NOT contaminate results.
    gap_raw["stator"] = (
        "stack" if stator_stack else ("stator" if stator else "frame"))
    gap_raw["inlet"] = "stepped" if stepped_inlet else "plain"
    if wall_ks_mm is not None and float(wall_ks_mm) > 0:
        gap_raw["wall_ks_mm"] = float(wall_ks_mm)
    rig0 = rig_for_impeller(
        params,
        tip_gap_mm=remaining,
        casing_id_mm=casing_id,
        inlet_diameters=2.0,
        outlet_diameters=4.0,
    )
    # Audit #1: CFD solves the designed rotation only with the rotor flipped (spin stays −1), and
    # the MRF zone must contain the whole rotor, so size it from the oriented STL.
    stl, rig0 = prepare_axial_cfd(stl, rig0, workdir, source="builder",
                                  design_camber=signed_design_camber(params))  # audit 2026-10-10
    frame_path = None
    stator_path = None
    try:
        if stator or stator_stack:
            stator_path = workdir / "stator.stl"
            export_stator_stl(
                params, rig0, stator_path,
                stagger_deg=stator_stagger_deg, n_extra=stator_n_extra)
        if not stator or stator_stack:
            frame_path = workdir / "frame.stl"
            z_start = stack_frame_z_start_mm(rig0) if stator_stack else None
            export_frame_stl(params, rig0, frame_path, z_start_mm=z_start)
    except Exception as exc:  # noqa: BLE001 - stator/frame build failure -> infeasible
        which = "stator" if (stator or stator_stack) and frame_path is None else "frame"
        return None, _infeasible(f"{which} failed: {type(exc).__name__}: {exc}", t0, raw=gap_raw)

    casing_path = None
    if stepped_inlet:
        casing_path = workdir / "casing.stl"
        try:
            export_casing_stl(rig0, casing_path, stepped=True)
        except Exception as exc:  # noqa: BLE001 - casing build failure -> infeasible
            return None, _infeasible(f"casing failed: {type(exc).__name__}: {exc}", t0, raw=gap_raw)

    runner = OpenFOAMRunner(workdir)
    # Adapt surface refinement to the blade's thinnest wall: a thin plate meshed to ~1 cell
    # loses ~30% of its loading and reads an artificially low, mesh-sensitive CFM (the a12x25
    # refit investigation). Thick blades keep the cheap baseline level.
    # surf_max_floor: override the Assess floor (mesh-fairness check, roadmap §23.39).
    mesh0 = MeshResolution.for_blade(
        base_cell, min_blade_wall_mm(params),
        min_surf_max=ASSESS_SURF_MAX_FLOOR if surf_max_floor is None else int(surf_max_floor))
    gap_raw["surf_max"] = int(mesh0.surf_max)  # stamped so coarser-mesh scores can be flagged
    gap_raw["hub_clip"] = bool(getattr(params, "clip_below_hub", True))  # blades cut at hub face
    gap_raw["motor_eff"] = float(spec.motor_efficiency)  # derate budget (audit 2026-10-10)
    try:
        build_case(workdir, stl, rig0, mesh=mesh0,
                   n_iters=iters, n_subdomains=procs, back_pressure_pa=0.0,
                   frame_stl_mm=frame_path, casing_stl_mm=casing_path,
                   stator_stl_mm=stator_path, wall_ks_mm=wall_ks_mm)
        # parallel_mesh: snappyHexMesh on ``procs`` ranks (see openfoam_case.mesh_pipeline).
        run_mesh(runner, n_procs=procs if parallel_mesh else 1)
    except Exception as exc:  # noqa: BLE001 - meshing failure -> infeasible
        return None, _infeasible(f"mesh failed: {type(exc).__name__}: {exc}", t0, raw=gap_raw)

    # Sanity checks (fansim.cfd.sanity) are report-only: they flag, they never make a design
    # infeasible. Each solve's postProcessing is wiped by the NEXT solve, so we must run them
    # here, immediately after parsing that solve's metrics, keyed by which operating point
    # ("free"/"load") this call is for.
    sanity_by_label: dict[str, list] = {}
    sanity_errors: dict[str, str] = {}

    def solve_at(back_pa: float, label: str | None = None) -> FanMetrics:
        build_case(workdir, stl, rig0, mesh=mesh0,
                   n_iters=iters, n_subdomains=procs, back_pressure_pa=back_pa,
                   frame_stl_mm=frame_path, casing_stl_mm=casing_path,
                   stator_stl_mm=stator_path, wall_ks_mm=wall_ks_mm)
        run_solve(runner, n_procs=procs)
        m = parse_fan_metrics(workdir, omega_rad_s=rig0.omega_rad_s)
        if label is not None:
            try:
                sanity_by_label[label] = run_sanity(
                    workdir, metrics=m, omega_signed=rig0.omega_signed)
            except Exception as exc:  # noqa: BLE001 - sanity is report-only, never breaks eval
                sanity_by_label[label] = []
                sanity_errors[label] = f"{type(exc).__name__}: {exc}"  # RV-3: not "no warnings"
        return m

    noise_swl = INFEASIBLE_NOISE
    try:
        if with_noise and noise_model == "proudman":
            # Proudman broadband proxy needs the free field on disk: solve LOAD first, FREE last,
            # reconstruct, integrate turbulence over the domain. (Ranks LBM noise POORLY, rho~0.21.)
            m_load = solve_at(load_pa, "load")
            m_free = solve_at(0.0, "free")
            try:
                from fansim.acoustics.case import proudman_swl_from_case
                runner.run("reconstructPar -latestTime", check=False)
                noise_swl = float(proudman_swl_from_case(workdir))
            except Exception as exc:  # noqa: BLE001 - noise read failed -> worst score
                noise_swl = INFEASIBLE_NOISE
                gap_raw["proudman_error"] = f"{type(exc).__name__}: {exc}"
        else:
            m_free = solve_at(0.0, "free")
            _salvage_free_history(workdir, m_free, gap_raw)
            m_load = solve_at(load_pa, "load")
            # Loading-noise proxy deferred until after motor derate (O7 / #53): thrust ∝ λ².
    except Exception as exc:  # noqa: BLE001 - any solver failure makes this design infeasible
        return None, _infeasible(f"solve failed: {type(exc).__name__}: {exc}", t0, raw=gap_raw)

    # Sanity: flag-only. A FAIL is stamped into raw/reason for visibility but never rejects
    # the design (user decision, .superpowers/sdd/constraints-sanity.md).
    sanity_note = _stamp_sanity(sanity_by_label, sanity_errors, gap_raw)
    return _CfdContext(
        m_free=m_free, m_load=m_load, noise_swl=noise_swl,
        sanity_note=sanity_note, solve_at=solve_at,
    ), None


def _score_operating_result(
    params: BladeParams,
    *,
    spec: FanSpec,
    target_rpm: float,
    load_pa: float,
    with_noise: bool,
    noise_model: str,
    refine_op: bool,
    print_penalty: bool,
    gate_ctx: _GateContext,
    geom_ctx: _GeometryContext,
    cfd_ctx: _CfdContext,
    t0: float,
    re_friction: bool = False,
    motor_match: bool = False,
    motor_nl_over_rated: float | None = None,
) -> ObjectiveResult:
    """Apply motor power derate, system-curve intersection, print knockdown, and pack result."""
    gap_raw = gate_ctx.gap_raw
    gap_raw["motor_match"] = bool(motor_match)
    m_free, m_load, noise_swl = cfd_ctx.m_free, cfd_ctx.m_load, cfd_ctx.noise_swl

    # Flag under-converged solves: near the stall operating point the steady RANS may not
    # settle within the iteration budget, making the number untrustworthy (see the
    # adversarial review). We surface it rather than silently trusting it.
    # RPM is NOT fixed: under load exceeding motor budget the motor settles at a lower RPM
    # (affinity: power ∝ RPM³, flow ∝ RPM, pressure ∝ RPM², η ~invariant).
    budget = spec.max_shaft_power_w_leeway
    shaft_rated = max(m_free.shaft_power_w, m_load.shaft_power_w, 1e-9)
    if motor_match:
        # Opt-in: intersect the linear motor line, and allow rpm above rated when
        # torque is below the rated-point budget. Default off. BEM/CFD shut-off
        # torque inherits the already-high shut-off / falling-power artefact
        # (leads #62/#64) — do not treat a faster shut-off rpm as measured.
        from fansim.optimize.motor_curve import motor_operating_rpm
        omega = target_rpm * (2.0 * math.pi / 60.0)
        t_rated = shaft_rated / max(omega, 1e-9)
        actual_rpm = motor_operating_rpm(
            t_rated, spec, clamp_at_rated=False, nl_over_rated=motor_nl_over_rated)
        derate = actual_rpm / target_rpm if target_rpm else 1.0
    else:
        derate = min(1.0, (budget / shaft_rated) ** (1.0 / 3.0))
        actual_rpm = target_rpm * derate
    cfm_free = m_free.cfm * derate                       # flow ∝ RPM
    cfm_load = max(m_load.cfm, 0.0) * derate
    over = over_spec_flags(spec, geom_ctx.dia, geom_ctx.depth, geom_ctx.weight_g)
    if with_noise and noise_model != "proudman":
        # Default: cheap calibrated LOADING proxy (no reconstruct; tracks LBM dipole better
        # than Proudman — blade count + per-blade thrust). Affinity: thrust ∝ λ² so scale
        # rated RANS thrust by derate² before the proxy (O7 / #53).
        from fansim.acoustics.loading import loading_proxy_operating
        noise_swl = float(loading_proxy_operating(params.n_blades, m_free.thrust_n, derate))

    cfm_probe = cfm_load
    # Affinity: probe CFD was at rated RPM with back-pressure ``load_pa``; scale as λ².
    p_probe_pa = derated_probe_pa(load_pa, derate)
    # Stamp measured free static (affinity λ²) so the fan line matches the free endpoint.
    p_free_pa = max(0.0, float(m_free.static_pressure_rise_pa)) * (derate * derate)
    if re_friction and derate < 0.995:
        # Extra Re correction on top of the fan laws (opt-in). Uses the BEM free-CFM
        # ratio, applied to flow and to stamped pressures (Noctua's L.N.A. shortfall
        # is similar on both). Not taken from BEM shut-off, which is still too high.
        from fansim.physics.re_friction import affinity_re_extras
        q_x, p_x = affinity_re_extras(params, target_rpm, actual_rpm)
        cfm_free *= q_x
        cfm_load *= q_x
        p_probe_pa *= p_x
        p_free_pa *= p_x
    if p_probe_pa <= p_free_pa:
        return _infeasible(
            f"system-curve: free static {p_free_pa:.1f} Pa ≥ hose probe {p_probe_pa:.1f} Pa "
            f"— use Case / Heatsink / Radiator (1 Pa legacy is below free residual)",
            t0,
            raw={**gap_raw, "p_free_pa": p_free_pa, "p_probe_pa": p_probe_pa,
                 "load_pa": float(load_pa)},
        )
    try:
        op = score_operating_point(
            q_free_cfm=cfm_free, q_probe_cfm=cfm_probe, p_probe_pa=p_probe_pa,
            eta_free=m_free.efficiency, eta_load=m_load.efficiency,
            load_pa=load_pa, p_free_pa=p_free_pa,
        )
    except SystemCurveError as exc:
        free_signed, probe_signed = float(m_free.cfm), float(m_load.cfm)
        reason = _operating_point_reason(
            exc, free_signed=free_signed, probe_signed=probe_signed, derate=derate,
            p_free_pa=p_free_pa, p_probe_pa=p_probe_pa,
            converged=bool(m_free.converged and m_load.converged),
            free_drift_pct=float(m_free.flow_drift_pct),
            load_drift_pct=float(m_load.flow_drift_pct),
            free_osc_pct=float(m_free.oscillation_pct),
            load_osc_pct=float(m_load.oscillation_pct),
        )
        return _infeasible(
            reason, t0,
            raw={**gap_raw, "p_free_pa": p_free_pa, "p_probe_pa": p_probe_pa,
                 "cfm_free_signed": free_signed, "cfm_probe_signed": probe_signed,
                 # free-air delivery (derated) so the UI can still report it on a stalled hose
                 "cfm_free": free_signed * derate,
                 "converged": bool(m_free.converged and m_load.converged)},
        )
    cfm_load = op.q_op_cfm
    efficiency = max(op.eta * 100.0, 0.0)
    if refine_op:
        refined = refine_operating_metrics(op, derate, load_pa, m_load, cfd_ctx.solve_at)
        cfm_load = refined.q_op_cfm
        efficiency = max(refined.eta * 100.0, 0.0)
        gap_raw["cfm_op_alg"] = refined.cfm_op_alg
        gap_raw["op_cfd"] = refined.op_cfd

    conv_note = gate_ctx.vibration_warning
    if derate < 0.995:
        conv_note += ("  " if conv_note else "") + (
            f"motor-limited: {actual_rpm:.0f} RPM ({derate * 100:.0f}% of {target_rpm:.0f})")
    if not (m_free.converged and m_load.converged):
        conv_note += ("  " if conv_note else "") + (
            f"UNCONVERGED (free mean shift {m_free.flow_drift_pct:.1f}%, "
            f"osc {m_free.oscillation_pct:.1f}%; load mean shift {m_load.flow_drift_pct:.1f}%, "
            f"osc {m_load.oscillation_pct:.1f}%)")
    if cfd_ctx.sanity_note:
        conv_note += ("  " if conv_note else "") + cfd_ctx.sanity_note

    # Sim→print knockdown (§7.6): report printed CFM/η from smooth-wall (or ks) RANS.
    # Reuse defl.tip_deflection_mm from the FSI gate above (same params/material/load_pa).
    cfm_free, cfm_load, efficiency, print_stamps = apply_print_penalty(
        cfm_free, cfm_load, efficiency,
        enabled=print_penalty,
        tip_thickness=tip_section_thickness(params),
        tip_deflection_mm=float(gate_ctx.defl.tip_deflection_mm),
        tip_gap_mm=float(gate_ctx.remaining),
    )

    return ObjectiveResult(
        feasible=True, cfm_free=cfm_free, cfm_load=cfm_load, efficiency=efficiency,
        noise_swl=noise_swl, actual_rpm=actual_rpm, over_spec=over, reason=conv_note,
        raw={**gap_raw, "free": m_free.to_dict(), "load": m_load.to_dict(),
             "converged": bool(m_free.converged and m_load.converged),
             "noise_swl": noise_swl, "actual_rpm": actual_rpm, "derate": derate,
             "shaft_power_rated_w": shaft_rated,
             "min_wall_mm": gate_ctx.printable.min_section_thickness_mm,
             "sigma_root_mpa": gate_ctx.stress.sigma_root_mpa,
             "k": op.k, "dp_op_pa": op.p_op_pa, "q_ref_cfm": REF_CFM, "cfm_probe": cfm_probe,
             "p_probe_pa": p_probe_pa, "p_free_pa": p_free_pa, **print_stamps},
        runtime_s=round(time.time() - t0, 1),
    )


def evaluate_candidate(
    params: BladeParams,
    workdir: str | Path,
    procs: int = 8,
    base_cell: float = 0.005,
    iters: int = 1000,
    load_pa: float = 1.0,
    material: str = "PETG",
    min_sol_mid: float | None = None,
    min_sol_tip: float | None = None,
    with_noise: bool = False,
    noise_model: str = "loading",
    spec: FanSpec = A12X25,
    require_mountable: bool = False,
    bem_prescreen_cfm: float = 0.0,
    exploit_guard: bool = True,
    tip_gap_mm: float | None = None,
    surrogate_prescreen_cfm: float = 0.0,
    surrogate=None,
    surrogate_load=None,
    surrogate_kappa: float = 1.0,
    refine_op: bool = False,
    print_penalty: bool = True,
    wall_ks_mm: float | None = None,
    stator: bool = False,
    stator_stack: bool = False,
    stator_stagger_deg: float | None = None,
    stator_n_extra: int | None = None,
    stepped_inlet: bool = False,
    rpm: float | None = None,
    parallel_mesh: bool = False,
    surf_max_floor: int | None = None,
    re_friction: bool = False,
    motor_match: bool = False,
    motor_nl_over_rated: float | None = None,
    runout_mm: float = 0.0,
    ovality_mm: float = 0.0,
    constraints: bool = False,
) -> ObjectiveResult:
    """Gate, mesh once, solve at free-delivery and at ``load_pa``, return objectives.

    ``min_sol_mid``/``min_sol_tip`` impose a per-blade-loading cap: a solidity FLOOR. Low solidity
    means each blade carries more load (higher diffusion factor -> more broadband noise), so a floor
    forces the search to spread load over enough blade area rather than overloading a few blades.
    ``require_mountable`` gates (pre-CFD) designs whose hub is too small to house the fan model's
    motor — so the search only produces impellers that can actually be mounted.

    ``parallel_mesh`` runs snappyHexMesh on ``procs`` ranks instead of one (meshing was ~9 min
    serial on a 1M-cell case); the mesh is equivalent but not bit-identical to serial."""
    if stator and stator_stack:
        raise ValueError("cannot combine stator and stator_stack")
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    target_rpm = float(rpm) if rpm is not None else float(spec.rpm)

    # One hub for validate, CFD and export (R1.7 / QA-44): grow to the motor cup with
    # the extra height below the blades, matching ``mount_hub_params``.
    if spec.motor_mount is not None:
        from fansim.manufacturability.print_export import mount_hub_params
        params, _grow_note = mount_hub_params(params, spec.motor_mount)
    # Every gate below (centrifugal stress ∝ rpm², resonance vs blade-pass ∝ rpm) and the CFD must
    # judge the speed the design will run at: the fan model's rpm or an Optuna --search-rpm sample.
    # A copy, so the caller's params are not changed (RV-3: gates used to see the stale params.rpm).
    params = dataclasses.replace(params, rpm=target_rpm)

    gate_ctx, reject = _run_cheap_gates(
        params, spec=spec, material=material, load_pa=load_pa,
        require_mountable=require_mountable, tip_gap_mm=tip_gap_mm, t0=t0,
        runout_mm=runout_mm, ovality_mm=ovality_mm,
    )
    def _with_constraints(result: ObjectiveResult) -> ObjectiveResult:
        if constraints:
            from fansim.optimize.constraints import violations_for

            result.violations = violations_for(result.feasible, result.reason)
        return result

    if reject is not None or gate_ctx is None:
        return _with_constraints(reject or _infeasible("cheap gates failed", t0))

    prescreen_reject = _run_prescreens(
        params, target_rpm=target_rpm, load_pa=load_pa, remaining=gate_ctx.remaining,
        gap_raw=gate_ctx.gap_raw, exploit_guard=exploit_guard,
        bem_prescreen_cfm=bem_prescreen_cfm, stator=stator,
        surrogate_prescreen_cfm=surrogate_prescreen_cfm,
        surrogate=surrogate, surrogate_load=surrogate_load, t0=t0,
        surrogate_kappa=surrogate_kappa,
    )
    if prescreen_reject is not None:
        return _with_constraints(prescreen_reject)

    geom_ctx, geom_reject = _build_and_gate_geometry(
        params, workdir=workdir, spec=spec, material=material,
        min_sol_mid=min_sol_mid, min_sol_tip=min_sol_tip, gap_raw=gate_ctx.gap_raw, t0=t0,
    )
    if geom_reject is not None or geom_ctx is None:
        return _with_constraints(
            geom_reject or _infeasible("geometry gates failed", t0, raw=gate_ctx.gap_raw)
        )

    cfd_ctx, cfd_reject = _run_cfd_solves(
        params, workdir=workdir, spec=spec, stl=geom_ctx.stl,
        remaining=gate_ctx.remaining, casing_id=gate_ctx.casing_id,
        procs=procs, base_cell=base_cell, iters=iters, load_pa=load_pa,
        with_noise=with_noise, noise_model=noise_model, wall_ks_mm=wall_ks_mm,
        stator=stator, stator_stack=stator_stack, stator_stagger_deg=stator_stagger_deg,
        stator_n_extra=stator_n_extra, stepped_inlet=stepped_inlet,
        parallel_mesh=parallel_mesh, surf_max_floor=surf_max_floor,
        gap_raw=gate_ctx.gap_raw, t0=t0,
    )
    if cfd_reject is not None or cfd_ctx is None:
        return _with_constraints(cfd_reject or _infeasible("cfd failed", t0, raw=gate_ctx.gap_raw))

    result = _score_operating_result(
        params, spec=spec, target_rpm=target_rpm, load_pa=load_pa,
        with_noise=with_noise, noise_model=noise_model, refine_op=refine_op,
        print_penalty=print_penalty, gate_ctx=gate_ctx, geom_ctx=geom_ctx,
        cfd_ctx=cfd_ctx, t0=t0, re_friction=re_friction,
        motor_match=motor_match, motor_nl_over_rated=motor_nl_over_rated,
    )
    return _with_constraints(result)
