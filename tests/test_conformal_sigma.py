"""Lead #90: leave-one-out conformal calibration of the surrogate sigma. Pure maths, no CFD."""

from __future__ import annotations

import math

import numpy as np
import pytest

from fansim.surrogate.conformal import (
    ENV_CONFORMAL,
    conformal_enabled,
    conformal_quantile,
    dedupe_rows,
    loo_conformal_kappa,
    min_n_for_finite_k,
    quantile_position,
)
from fansim.surrogate.features import would_skip


class FakeGP:
    """Constant-mean model with a fixed sigma (and optional degenerate sigma at one x)."""

    sigma = 1.0
    degen_x0 = None

    def fit(self, X, y):
        self._m = float(np.mean(y))
        return self

    def predict(self, Xs, return_std=False):
        Xs = np.atleast_2d(Xs)
        mu = np.full(len(Xs), self._m)
        sg = np.full(len(Xs), self.sigma)
        if self.degen_x0 is not None:
            sg = np.where(np.isclose(Xs[:, 0], self.degen_x0), 0.0, sg)
        return (mu, sg) if return_std else mu


def _data(n, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    y = rng.normal(50.0, 5.0, size=n)
    return X, y


def test_quantile_position_rule():
    assert quantile_position(8, 0.10) == 9      # > n: impossible
    assert quantile_position(9, 0.10) == 9
    assert quantile_position(15, 0.10) == 15
    assert quantile_position(14, 0.10) == 14
    assert quantile_position(19, 0.10) == 18
    assert min_n_for_finite_k(0.10) == 9
    assert min_n_for_finite_k(0.20) == 4


def test_conformal_quantile_is_kth_smallest_or_inf():
    s = [0.5, 3.0, 1.0, 2.0]
    # ceil((4+1)*0.5)=3 -> third smallest of [0.5,1,2,3] = 2.0
    assert conformal_quantile(s, 0.5) == 2.0
    assert math.isinf(conformal_quantile(s, 0.10))    # ceil(5*0.9)=5 > 4


def test_would_skip_default_kappa_unchanged():
    assert would_skip(20.0, 2.0, 30.0) is True
    assert would_skip(20.0, 2.0, 30.0, kappa=1.0) is True
    assert would_skip(20.0, 20.0, 30.0) is False
    # kappa=0.2: 20 + 0.2*20 = 24 < 30 -> skip; kappa=1: 40 > 30 -> keep
    assert would_skip(20.0, 20.0, 30.0, kappa=0.2) is True
    # larger calibrated k makes the screen skip less
    assert would_skip(20.0, 2.0, 30.0, kappa=6.0) is False


def test_small_n_falls_back_to_k1_with_warning():
    X, y = _data(6)
    cal = loo_conformal_kappa(X, y, model_factory=FakeGP)
    assert cal.n == 6
    assert cal.fallback is True
    assert cal.k == 1.0
    assert any("fell back to k=1" in w for w in cal.warnings)
    assert "keeping k=1" in cal.readout()


def test_enough_n_uses_conformal_k():
    X, y = _data(12, seed=3)
    cal = loo_conformal_kappa(X, y, model_factory=FakeGP, sided="two")
    assert cal.n == 12 and cal.fallback is False
    assert cal.quantile_pos == 12
    assert cal.k == pytest.approx(max(cal.scores))
    assert cal.covered_at_k == 12
    assert "n=12" in cal.readout()


def test_upper_sided_uses_signed_residual():
    X = np.arange(10, dtype=float)[:, None]
    y = np.full(10, 50.0)
    y[3] = 40.0   # below mean -> negative signed score
    cal_two = loo_conformal_kappa(X, y, model_factory=FakeGP, sided="two", dedupe=False)
    cal_up = loo_conformal_kappa(X, y, model_factory=FakeGP, sided="upper", dedupe=False)
    assert all(s >= 0 for s in cal_two.scores)
    assert min(cal_up.scores) < 0


def test_duplicate_feature_rows_are_merged():
    X, y = _data(11, seed=1)
    X2 = np.vstack([X, X[0]])
    y2 = np.append(y, y[0] + 1.0)
    Xu, yu, groups = dedupe_rows(X2, y2)
    assert len(yu) == 11
    cal = loo_conformal_kappa(X2, y2, model_factory=FakeGP)
    assert cal.n_rows == 12 and cal.n == 11
    assert any("identical surrogate features" in w for w in cal.warnings)


def test_degenerate_sigma_falls_back():
    class Degen(FakeGP):
        degen_x0 = 0.0

    X = np.arange(12, dtype=float)[:, None]
    y = np.linspace(40, 60, 12)
    cal = loo_conformal_kappa(X, y, model_factory=Degen, dedupe=False)
    assert cal.degenerate >= 1
    assert cal.fallback is True and cal.k == 1.0


def test_env_flag_default_off(monkeypatch):
    monkeypatch.delenv(ENV_CONFORMAL, raising=False)
    assert conformal_enabled() is False
    monkeypatch.setenv(ENV_CONFORMAL, "1")
    assert conformal_enabled() is True
    monkeypatch.setenv(ENV_CONFORMAL, "off")
    assert conformal_enabled() is False


def test_real_gp_loo_runs_and_reports_n():
    from fansim.surrogate.gp import GaussianProcess

    rng = np.random.default_rng(5)
    X = rng.normal(size=(15, 4))
    y = X[:, 0] * 3.0 + 55.0 + rng.normal(0, 1.0, 15)
    cal = loo_conformal_kappa(X, y, model_factory=GaussianProcess)
    assert cal.n == 15
    assert cal.quantile_pos == 15
    assert cal.fallback is False
    assert math.isfinite(cal.k) and cal.k > 0
