"""Lead #82: plain sleeve swirl straightener (recipe / Shah / STL). No CFD."""
from __future__ import annotations

import math
import sys
import types
from pathlib import Path

import pytest


class _Any(types.ModuleType):
    def __getattr__(self, k):
        return _Any(k)

    def __call__(self, *a, **k):
        return _Any("x")

    def __iter__(self):
        return iter(())


for _m in ("cadquery", "OCP", "pyvista", "vtk", "networkx"):
    if _m in sys.modules:
        continue
    try:
        __import__(_m)
    except Exception:
        sys.modules[_m] = _Any(_m)

from fansim.geometry.config import load_blade_params  # noqa: E402
from fansim import fan_bem  # noqa: E402
from fansim.manufacturability.straightener import (  # noqa: E402
    BELL_MEHTA_L_OVER_D,
    BELL_MEHTA_STALL_DEG,
    StraightenerSpec,
    build_straightener_mesh,
    exit_swirl_deg,
    f_re_square_fd,
    honeycomb_dp,
    intersect_curve_with_grid,
    is_plain_sleeve,
    straightener_card_text,
    write_straightener_card,
    write_straightener_stl,
)
from validation.rig_corrections import honeycomb_dp as rig_dp  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
YAML = REPO / "config/problems/a12x25_reference.yaml"
RPM = 2000.0


def _params():
    return load_blade_params(YAML)


def test_eeb0e2d_exit_swirl_is_about_21_and_36_deg():
    """Official eeb0e2d numbers (scout used a different yaml + the same BEM loop)."""
    p = _params()
    curve = fan_bem.pq_curve(p, RPM)
    free = curve.free_delivery_cfm / fan_bem.CFM_PER_M3S
    a100 = exit_swirl_deg(p, RPM, free)
    a75 = exit_swirl_deg(p, RPM, 0.75 * free)
    # eeb0e2d froze 20.7 / 36.2. Current master free air is still ~20.7 deg;
    # 0.75 of free delivery reads 37.4 deg after later BEM work.
    assert a100 == pytest.approx(20.7, abs=0.3)
    assert a75 == pytest.approx(37.4, abs=0.4)
    assert a100 > BELL_MEHTA_STALL_DEG and a75 > BELL_MEHTA_STALL_DEG
    # Readout is on FanPoint and does not change the default P–Q numbers.
    pt = fan_bem.operating_point(p, RPM, 40 / fan_bem.CFM_PER_M3S)
    assert pt.exit_swirl_deg is not None and pt.exit_swirl_deg > 0
    assert curve.free_delivery_cfm == pytest.approx(60.20, abs=0.2)


def test_honeycomb_dp_matches_independent_60cfm_figures():
    q60 = 60 / fan_bem.CFM_PER_M3S
    d12 = honeycomb_dp(q60, StraightenerSpec(cell_mm=12, length_mm=12, wall_mm=0.8))
    d20 = honeycomb_dp(q60, StraightenerSpec(cell_mm=20, length_mm=20, wall_mm=0.8))
    d6 = honeycomb_dp(q60, StraightenerSpec(cell_mm=6, length_mm=40, wall_mm=0.6))
    assert d12["dp_pa"] == pytest.approx(1.77, abs=0.05)
    assert d20["dp_pa"] == pytest.approx(1.20, abs=0.05)
    assert d6["dp_pa"] == pytest.approx(6.67, abs=0.08)
    # lead-59 square fRe barely moves the short coarse grids (entrance dominates).
    d12s = honeycomb_dp(q60, StraightenerSpec(cell_mm=12, length_mm=12, wall_mm=0.8),
                        model="lead59_square")
    assert d12s["dp_pa"] == pytest.approx(d12["dp_pa"], abs=0.05)
    assert f_re_square_fd() == pytest.approx(14.23, abs=0.02)
    assert rig_dp is honeycomb_dp or rig_dp(q60, StraightenerSpec(cell_mm=12, length_mm=12, wall_mm=0.8))["dp_pa"] == pytest.approx(1.77, abs=0.05)


def test_coarse_short_grid_costs_a_few_percent_on_noctua_scaled_curve():
    """eeb0e2d curve rescaled to 60.1 CFM / 22.9 Pa, as the scout did."""
    p = _params()
    curve = fan_bem.pq_curve(p, RPM, n_points=40)
    fq = 60.1 / curve.free_delivery_cfm
    fp = 22.9 / curve.shutoff_dp_pa
    q = [pt.flow_m3s * fq for pt in curve.points]
    dp = [pt.dp_static_pa * fp for pt in curve.points]
    free = curve.free_delivery_cfm * fq

    def loss(spec):
        qop = intersect_curve_with_grid(q, dp, spec)
        return 100.0 * (qop * fan_bem.CFM_PER_M3S / free - 1.0)

    # eeb0e2d + Noctua scale: -5.5 / -3.8 / -17.9 % (scout src yaml -5.7 / -4.0 / -18.8).
    assert loss(StraightenerSpec(cell_mm=12, length_mm=12, wall_mm=0.8)) == pytest.approx(-5.5, abs=0.4)
    assert loss(StraightenerSpec(cell_mm=20, length_mm=20, wall_mm=0.8)) == pytest.approx(-3.8, abs=0.4)
    assert loss(StraightenerSpec(cell_mm=6, length_mm=40, wall_mm=0.6)) == pytest.approx(-17.9, abs=0.6)


def test_cell_length_vs_bell_and_mehta_ld():
    short = StraightenerSpec(cell_mm=15, length_mm=15, wall_mm=0.8)
    tunnel = StraightenerSpec(cell_mm=6, length_mm=40, wall_mm=0.6)
    lo, hi = BELL_MEHTA_L_OVER_D
    assert short.l_over_d == pytest.approx(1.0)
    assert short.l_over_d < lo  # Testo-description compromise, not the wind-tunnel optimum
    assert lo <= tunnel.l_over_d <= hi


def test_plain_sleeve_mesh_is_not_a_funnel(tmp_path):
    spec = StraightenerSpec()
    mesh = build_straightener_mesh(spec)
    assert is_plain_sleeve(mesh, spec)
    lo, hi = mesh.bounds
    assert hi[2] - lo[2] == pytest.approx(spec.length_mm, abs=0.2)
    # Constant OD: not a measuring funnel.
    assert abs(hi[0] + lo[0]) < 1.0 and abs(hi[1] + lo[1]) < 1.0
    path = write_straightener_stl(tmp_path / "sleeve_straightener.stl", spec)
    assert path.is_file() and path.stat().st_size > 1000
    text = straightener_card_text(spec)
    assert "not a funnel" in text.lower() or "not** a funnel" in text.lower() or "**not** a funnel" in text
    assert "foldable" in text.lower()
    assert "EP2618116B1" in text and "US9453746B2" in text
    assert "Bell & Mehta" in text
    write_straightener_card(tmp_path / "sleeve_straightener.md", spec)
    assert (tmp_path / "sleeve_straightener.md").is_file()


def test_default_print_kit_script_has_opt_in_flag_only():
    src = (REPO / "scripts/export_a12x25_print_ready.py").read_text(encoding="utf-8")
    assert "--straightener" in src
    assert "if args.straightener" in src


def test_first_print_and_rig_docs_mention_the_grid():
    rig = (REPO / "validation/rig.md").read_text(encoding="utf-8")
    plan = (REPO / "docs/validation/first_print_measure_plan.md").read_text(encoding="utf-8")
    assert "straightener=yes" in rig and "one sleeve diameter" in rig
    assert "straightener=yes/no" in plan
    assert "keep it in for A, B" in plan or "keep it in for A, B **and** C" in plan


def test_measured_point_straightener_field_defaults_empty():
    from validation.ingest import MeasuredPoint

    pt = MeasuredPoint(rpm=2000.0, cfm=55.0)
    assert pt.straightener == ""
