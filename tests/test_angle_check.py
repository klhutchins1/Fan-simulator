"""Lead #80: blade-angle check card (recipe height steps + as-printed CFM).

Pure arithmetic / in-tree BEM. No CFD, no STL slice, no cadquery.
"""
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


# Stub only when the real library cannot be imported. A process-wide stand-in
# for trimesh makes a later straightener mesh test see an empty bounds tuple.
for _m in ("cadquery", "OCP", "trimesh", "pyvista", "vtk", "manifold3d", "networkx"):
    if _m in sys.modules:
        continue
    try:
        __import__(_m)
    except Exception:
        sys.modules[_m] = _Any(_m)

from fansim.geometry.config import load_blade_params  # noqa: E402
from fansim.manufacturability.angle_check import (  # noqa: E402
    DEFAULT_CHECK_R_FRACS,
    BladeAngleReading,
    angle_from_dz,
    apply_measured_angles,
    check_card_text,
    expected_height_steps,
    height_step,
    predict_at_measured_angle,
    sensitivity_mm_per_deg,
    write_check_card,
)
from fansim.geometry.export import WatertightReport  # noqa: E402
from fansim.manufacturability.print_export import (  # noqa: E402
    balance_summary,
    print_readme,
    recommend_print_settings,
)

REPO = Path(__file__).resolve().parents[1]
YAML = REPO / "config/problems/a12x25_reference.yaml"


def _params():
    return load_blade_params(YAML)


def test_height_step_is_chord_times_sin_stagger():
    assert height_step(25.0, 30.0) == pytest.approx(25.0 * math.sin(math.radians(30.0)))
    # 90 deg: height equals chord; 0 deg: flat in the rotation plane.
    assert height_step(10.0, 90.0) == pytest.approx(10.0)
    assert height_step(10.0, 0.0) == pytest.approx(0.0)


def test_angle_from_dz_inverts_the_forward_formula():
    chord, stag = 25.4399, 31.1959
    dz = height_step(chord, stag)
    assert angle_from_dz(dz, chord) == pytest.approx(stag, abs=1e-9)
    with pytest.raises(ValueError, match="exceeds chord"):
        angle_from_dz(chord + 0.1, chord)


def test_eeb0e2d_mm_per_deg_at_station_radii():
    """Verified on eeb0e2d a12x25_reference.yaml (not the scout's /src yaml)."""
    p = _params()
    by_frac = {round(s.r_frac, 3): s for s in p.stations}
    mid = by_frac[0.377]
    tipish = by_frac[0.844]
    s_mid = sensitivity_mm_per_deg(mid.chord, mid.stagger_deg)
    s_out = sensitivity_mm_per_deg(tipish.chord, tipish.stagger_deg)
    assert s_mid == pytest.approx(0.328, abs=0.002)
    assert s_out == pytest.approx(0.499, abs=0.002)
    # Brief / scout range 0.33–0.51 still holds on this recipe.
    assert 0.32 <= s_mid <= 0.34
    assert 0.49 <= s_out <= 0.51


def test_expected_steps_default_three_radii_avoid_tip():
    steps = expected_height_steps(_params())
    assert [s.r_frac for s in steps] == list(DEFAULT_CHECK_R_FRACS)
    assert steps[-1].r_frac <= 0.80
    for s in steps:
        assert s.dz_mm == pytest.approx(height_step(s.chord_mm, s.stagger_deg))
        assert s.mm_per_deg == pytest.approx(
            sensitivity_mm_per_deg(s.chord_mm, s.stagger_deg)
        )
        assert s.r_mm > 0 and s.chord_mm > 0


def test_empty_readings_leave_params_and_prediction_unchanged():
    p = _params()
    q = apply_measured_angles(p, [])
    assert [s.stagger_deg for s in q.stations] == [s.stagger_deg for s in p.stations]
    pred = predict_at_measured_angle(p, [], rpm=2000)
    assert pred["d_cfm"] == pytest.approx(0.0, abs=1e-9)
    assert pred["cfm_free_at_measured_angle"] == pytest.approx(pred["cfm_free_design"])
    # eeb0e2d froze 60.4 CFM. Current master Stock free air is 60.2 CFM after later BEM work.
    assert pred["cfm_free_design"] == pytest.approx(60.20, abs=0.15)


def test_uniform_one_degree_shifts_free_air_about_1_4_cfm():
    p = _params()
    # One mid-span angle reading applies a uniform offset.
    mid = expected_height_steps(p, (0.55,))[0]
    plus = predict_at_measured_angle(
        p, [BladeAngleReading(r_frac=0.55, angle_deg=mid.stagger_deg + 1.0)], rpm=2000
    )
    minus = predict_at_measured_angle(
        p, [BladeAngleReading(r_frac=0.55, angle_deg=mid.stagger_deg - 1.0)], rpm=2000
    )
    # eeb0e2d: +1.4 / −1.4 CFM (scout src yaml was +1.4 / −1.5).
    assert plus["d_cfm"] == pytest.approx(1.4, abs=0.15)
    assert minus["d_cfm"] == pytest.approx(-1.4, abs=0.15)
    assert plus["cfm_free_design"] == pytest.approx(60.20, abs=0.15)


def test_reading_from_measured_height_matches_direct_angle():
    p = _params()
    mid = expected_height_steps(p, (0.55,))[0]
    # 0.5 deg flatter via a slightly smaller height step.
    dz = height_step(mid.chord_mm, mid.stagger_deg - 0.5)
    from_dz = apply_measured_angles(p, [BladeAngleReading(r_frac=0.55, dz_mm=dz)])
    from_ang = apply_measured_angles(
        p, [BladeAngleReading(r_frac=0.55, angle_deg=mid.stagger_deg - 0.5)]
    )
    for a, b in zip(from_dz.stations, from_ang.stations, strict=True):
        assert a.stagger_deg == pytest.approx(b.stagger_deg, abs=1e-9)


def test_tip_ramp_two_readings_drops_free_air_and_duty_pressure():
    """Tip-only warp: 0 at mid-span, −2 deg at the tip (scout from_frac=0.5)."""
    p = _params()
    mid = expected_height_steps(p, (0.50,))[0]
    tip = expected_height_steps(p, (1.00,))[0]
    pred = predict_at_measured_angle(
        p,
        [
            BladeAngleReading(r_frac=0.50, angle_deg=mid.stagger_deg),
            BladeAngleReading(r_frac=1.00, angle_deg=tip.stagger_deg - 2.0),
        ],
        rpm=2000,
    )
    # eeb0e2d: about −1.3 CFM and about −5 % duty pressure (scout src yaml
    # was −1.5 CFM / −7 %). Assert the eeb0e2d numbers, not the scout's.
    assert pred["d_cfm"] == pytest.approx(-1.3, abs=0.15)
    d_pct = pred["d_dp_pa_duty"] / pred["dp_pa_duty_design"] * 100.0
    assert d_pct == pytest.approx(-4.9, abs=0.4)


def test_check_card_names_method_sources_and_edge_caveat(tmp_path):
    text = check_card_text(_params(), name="Stock A12x25")
    assert "Blade-angle check card — Stock A12x25" in text
    assert "| 0.35 |" in text and "| 0.55 |" in text and "| 0.80 |" in text
    assert "FAA-H-8083-32B" in text
    assert "17 U.S.C." in text
    assert "Greenheck" in text
    assert "CN116428948" in text
    assert "Rounded or thin printed edges" in text
    assert "0.01–0.02 mm" in text
    path = write_check_card(tmp_path / "blade_angle_check_card.md", _params(), name="t")
    assert path.is_file() and "expected height step" in path.read_text(encoding="utf-8")


def test_print_readme_gains_blade_angle_section_without_changing_geometry():
    p = _params()
    # Minimal watertight report so print_readme can render; no STL is written.
    rep = WatertightReport(
        watertight=True, n_vertices=8, n_faces=4, volume_mm3=1000.0,
        n_bodies=1,
        bounds_mm=((-50.0, -50.0, 0.0), (50.0, 50.0, 25.0)),
        mount_fits=None, mount_msg="",
    )
    md = print_readme(
        "t", p, "PETG", rep, balance_summary(p, 2000),
        recommend_print_settings("PETG"), None, {"cfm_free": 60.4},
    )
    assert "## Blade-angle check" in md
    assert "blade_angle_check_card.md" in md
    assert "Record measurement" in md


def test_first_print_plan_mentions_the_check_card():
    plan = (REPO / "docs/validation/first_print_measure_plan.md").read_text(encoding="utf-8")
    assert "B/A < 0.85" in plan
    assert "check blade angle with the print-kit check card" in plan.lower()
