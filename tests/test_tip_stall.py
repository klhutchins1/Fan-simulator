"""Unit tests for fansim.cfd.tip_stall (lead #84): synthetic fields with known answers, no CFD."""
from __future__ import annotations

import math

import numpy as np
import pytest

from fansim.cfd import tip_stall as ts
from fansim.cfd.flow_report import FlowSamples
from fansim.cfd.metrics import FanMetrics
from fansim.cfd.sanity import _check_converged, run_sanity
from fansim.cockpit.score_caption import score_caption, stamp_score_extra

HUB, TIP, CASE = 0.0186, 0.055, 0.056
BLADE_Z = (-0.0081, 0.0084)


def _field(rev, *, uz0=3.0, sign=1.0, swirl=0.0, nr=14, nth=72):
    """Annulus cells at the two tip planes; ``rev = (le_share, te_share)`` of the tip band reversed."""
    z_le, z_te, half = ts.tip_planes(BLADE_Z, TIP)
    rs = np.linspace(HUB + 5e-4, CASE - 3e-4, nr)
    th = np.linspace(-np.pi, np.pi, nth, endpoint=False)
    pts, u = [], []
    for zc, share in ((z_le, rev[0]), (z_te, rev[1])):
        for dz in (-3e-4, 0.0, 3e-4):
            R, T = np.meshgrid(rs, th, indexing="ij")
            uz = np.full(R.shape, uz0)
            band = R >= TIP - 0.05 * (TIP - HUB)
            uz = np.where(band & ((T + np.pi) / (2 * np.pi) < share), -0.3 * uz0, uz)
            ux, uy = -swirl * np.sin(T) * R, swirl * np.cos(T) * R
            pts.append(np.column_stack([(R * np.cos(T)).ravel(), (R * np.sin(T)).ravel(),
                                        np.full(R.size, zc + dz)]))
            u.append(np.column_stack([ux.ravel(), uy.ravel(), sign * uz.ravel()]))
    pts, u = np.vstack(pts), np.vstack(u)
    return FlowSamples(pts=pts, u=u, p=np.zeros(len(pts)), w=np.ones(len(pts)))


def _run(rev, **kw):
    s = _field(rev, **{k: kw.pop(k) for k in list(kw) if k in ("uz0", "sign", "swirl", "nr", "nth")})
    return ts.compute_tip_stall(s, hub_r=HUB, tip_r=TIP, blade_z=BLADE_Z, r_case=CASE, **kw)


def _fan_metrics(converged):
    return FanMetrics(flow_m3s=0.1, cfm=200.0, static_pressure_rise_pa=50.0, thrust_n=1.0, torque_nm=0.1,
                      shaft_power_w=10.0, air_power_w=5.0, efficiency=0.5, p_inlet_kin=0.0, p_outlet_kin=0.0,
                      converged=converged, flow_drift_pct=7.5, oscillation_pct=28.0)


def test_clear_when_nothing_reversed():
    m = _run((0.0, 0.0))
    assert m.verdict == ts.CLEAR and m.le_backflow_frac == 0.0 and m.te_backflow_frac == 0.0
    assert ts.label(m) == ""


def test_backflow_fraction_matches_imposed_share():
    m = _run((0.25, 0.5))
    assert m.le_backflow_frac == pytest.approx(0.25, abs=0.02)
    assert m.te_backflow_frac == pytest.approx(0.5, abs=0.02)


def test_metric_is_monotone_in_imposed_share():
    vals = [_run((f, f)).le_backflow_frac for f in np.linspace(0.0, 1.0, 11)]
    assert all(b >= a for a, b in zip(vals, vals[1:]))


def test_one_plane_is_watch_two_planes_is_near_stall():
    assert _run((0.0, 0.3)).verdict == ts.WATCH
    assert _run((0.3, 0.0)).verdict == ts.WATCH
    assert _run((0.3, 0.4)).verdict == ts.NEAR_STALL


def test_labels_say_watch_and_dont_trust():
    assert ts.label(_run((0.0, 0.3))).startswith("WATCH")
    near = ts.label(_run((0.3, 0.4)))
    assert near.startswith("NEAR-STALL") and "don't trust" in near


def test_threshold_is_a_parameter():
    s = _field((0.0, 0.03))
    kw = dict(hub_r=HUB, tip_r=TIP, blade_z=BLADE_Z, r_case=CASE)
    assert ts.compute_tip_stall(s, watch_frac=0.02, **kw).verdict == ts.WATCH
    assert ts.compute_tip_stall(s, watch_frac=0.10, **kw).verdict == ts.CLEAR


def test_swirl_does_not_change_the_axial_metric():
    a, b = _run((0.1, 0.1)), _run((0.1, 0.1), swirl=150.0)
    assert (a.le_backflow_frac, a.te_backflow_frac) == (b.le_backflow_frac, b.te_backflow_frac)


def test_flipped_axial_sign_needs_flow_sign():
    wrong = _run((0.0, 0.0), sign=-1.0)
    assert wrong.verdict == ts.NEAR_STALL and wrong.net_reversed
    right = _run((0.0, 0.0), sign=-1.0, flow_sign=-1.0)
    assert right.verdict == ts.CLEAR


def test_net_reversed_flow_is_near_stall():
    m = _run((0.0, 0.0), uz0=-1.0)
    assert m.verdict == ts.NEAR_STALL and m.net_reversed
    assert "net flow reversed" in ts.label(m)


def test_unknown_blade_position_is_unavailable_not_guessed():
    m = ts.compute_tip_stall(_field((0.5, 0.5)), hub_r=HUB, tip_r=TIP, blade_z=None)
    assert m.verdict == ts.UNAVAILABLE and "planes" in m.missing and not m.applies


def test_coarse_tip_band_is_unavailable():
    m = _run((0.5, 0.5), nr=6, nth=16)
    assert m.verdict == ts.UNAVAILABLE and m.missing


def test_one_flipped_cell_is_below_the_watch_threshold():
    s = _field((0.0, 0.0), nr=10, nth=36)
    r = np.hypot(s.pts[:, 0], s.pts[:, 1])
    z_le, _, half = ts.tip_planes(BLADE_Z, TIP)
    idx = np.flatnonzero((np.abs(s.pts[:, 2] - z_le) <= half) & (r >= TIP - 0.05 * (TIP - HUB)))[0]
    s.u[idx, 2] = -1.0
    m = ts.compute_tip_stall(s, hub_r=HUB, tip_r=TIP, blade_z=BLADE_Z, r_case=CASE)
    assert 0.0 < m.le_backflow_frac < ts.WATCH_FRAC and m.verdict == ts.CLEAR


def test_planes_sit_outside_the_blade_and_gap_is_overridable():
    z_le, z_te, half = ts.tip_planes(BLADE_Z, TIP)
    assert z_le + half < BLADE_Z[0] and z_te - half > BLADE_Z[1]
    z_le2, z_te2, _ = ts.tip_planes(BLADE_Z, TIP, gap_m=0.005)
    assert z_le2 < z_le and z_te2 > z_te


def test_flag_is_off_by_default_and_reads_the_env(monkeypatch):
    monkeypatch.delenv(ts.ENV_FLAG, raising=False)
    assert ts.tip_stall_enabled() is False
    monkeypatch.setenv(ts.ENV_FLAG, "1")
    assert ts.tip_stall_enabled() is True
    monkeypatch.setenv(ts.ENV_FLAG, "0")
    assert ts.tip_stall_enabled() is False


def test_sanity_note_replaces_generic_text_only_when_metric_applies():
    near = _run((0.3, 0.4))
    c = _check_converged(_fan_metrics(False), near)
    assert c.status == "WARN" and "NEAR-STALL" in c.note and "oscillation_pct=28.00%" in c.note
    clear = _run((0.0, 0.0))
    generic = _check_converged(_fan_metrics(False))
    assert _check_converged(_fan_metrics(False), clear).note == generic.note
    assert _check_converged(_fan_metrics(False), None).note == generic.note
    assert _check_converged(_fan_metrics(False), ts.compute_tip_stall(
        _field((0.5, 0.5)), hub_r=HUB, tip_r=TIP, blade_z=None)).note == generic.note


def test_default_sanity_never_touches_the_flow_field(monkeypatch, tmp_path):
    monkeypatch.delenv(ts.ENV_FLAG, raising=False)

    def boom(*a, **k):
        raise AssertionError("tip-stall must not run when the flag is off")

    monkeypatch.setattr(ts, "compute_for_case", boom)
    checks = run_sanity(tmp_path)
    assert [c.name for c in checks][-2] == "converged"


def test_flag_on_runs_the_metric_and_converged_status_stays_a_warning(monkeypatch, tmp_path):
    monkeypatch.setenv(ts.ENV_FLAG, "1")
    monkeypatch.setattr(ts, "compute_for_case", lambda case_dir, **k: _run((0.3, 0.4)))
    conv = [c for c in run_sanity(tmp_path, metrics=_fan_metrics(False)) if c.name == "converged"][0]
    assert conv.status == "WARN" and "NEAR-STALL" in conv.note


def test_compute_for_case_never_raises():
    assert ts.compute_for_case("/no/such/case", loader=lambda d: None) is None

    def bad(_d):
        raise RuntimeError("no mesh")

    assert ts.compute_for_case("/no/such/case", loader=bad) is None


def test_score_caption_unchanged_by_default_and_warns_when_stamped():
    base = {"load_pa": 8.0, "preset": "legacy", "converged": False}
    plain = score_caption(base)
    assert "NEAR-STALL" not in plain
    stamped = ts.stamp(dict(base), _run((0.3, 0.4)), enabled=True)
    assert "NEAR-STALL" in score_caption(stamped)
    assert ts.stamp(dict(base), _run((0.3, 0.4)), enabled=False) == base
    out = stamp_score_extra({}, {"tip_stall_label": "WATCH: x"}, load_pa=8.0, preset="legacy")
    assert out["tip_stall_label"] == "WATCH: x"


def test_pq_style_is_unchanged_unless_enabled():
    assert ts.pq_point_style(ts.NEAR_STALL, enabled=False)["opacity"] == 1.0
    assert ts.pq_point_style(ts.CLEAR, enabled=True)["opacity"] == 1.0
    grey = ts.pq_point_style(ts.NEAR_STALL, enabled=True)
    assert grey["opacity"] < 0.5 and grey["color"] and "don't trust" in grey["hover"]
    assert 0.2 <= ts.pq_point_style(ts.WATCH, enabled=True)["opacity"] <= 0.5


def test_to_dict_is_strict_json_friendly():
    import json
    m = ts.compute_tip_stall(_field((0.5, 0.5)), hub_r=HUB, tip_r=TIP, blade_z=None)
    json.dumps(m.to_dict(), allow_nan=False)
    assert math.isnan(m.le_backflow_frac)
