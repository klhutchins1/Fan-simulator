"""Opt-in PC-fan annoyance helpers (fansim.acoustics.annoyance). No CFD."""
from __future__ import annotations

import numpy as np
import pytest

from fansim.acoustics.annoyance import (
    FWH_DEFAULT_CUTOFF_HZ,
    HFREQ_FMIN_HZ,
    ZWICKER_BARK_EDGES_HZ,
    high_band_report,
    pa_hfreq_printed,
    pa_hfreq_rank,
    score_spectrum,
)


def _toy(f, hf_slope_db_oct=-5.0, te_hump=None):
    bb = np.where(f < 500, 1.0, (f / 500.0) ** (hf_slope_db_oct / 3.0103))
    psd = 1e-9 * bb
    if te_hump is not None:
        fp, g, w = te_hump
        psd = psd * (1 + (10 ** (g / 10) - 1) * np.exp(
            -0.5 * (np.log2(np.maximum(f, 1) / fp) / (w / 2.355)) ** 2
        ))
    bpf = 2000 / 60 * 9
    for k in range(1, 8):
        i = int(np.argmin(np.abs(f - k * bpf)))
        psd[i] += 4e-9 * 10 ** (-0.6 * (k - 1)) / (f[1] - f[0])
    return psd


def test_hfreq_band_is_entirely_above_default_fwh_cutoff():
    assert FWH_DEFAULT_CUTOFF_HZ == 2500.0
    assert HFREQ_FMIN_HZ == 2700.0
    lo = ZWICKER_BARK_EDGES_HZ[:-1]
    # 9 HFREQ bands, all starting at or above 2700 Hz
    assert (lo[15:24] >= 2700.0).all() and len(lo[15:24]) == 9
    report = high_band_report(cutoff_hz=FWH_DEFAULT_CUTOFF_HZ)
    assert report.status == "missing"
    assert report.n_hfreq_bands_fully_above_cutoff == 9
    assert report.warning and "2500" in report.warning


def test_toy_spectra_rank_and_cutoff_hides_them():
    f = np.arange(1.0, 20000.0, 1.0)
    kwargs = dict(sharpness=1.2, tonality=0.1, roughness=0.02)
    a = score_spectrum(f, _toy(f), **kwargs)
    b = score_spectrum(f, _toy(f, te_hump=(4000, 8, 1.0)), **kwargs)
    c = score_spectrum(f, _toy(f, hf_slope_db_oct=-8.0), **kwargs)
    assert a.hfreq == pytest.approx(150.1, abs=0.1)
    assert b.hfreq == pytest.approx(187.8, abs=0.1)
    assert c.hfreq == pytest.approx(53.5, abs=0.1)
    # sensible rank: blunt hump more annoying than smooth TE than steeper roll-off
    assert b.pa_rank > a.pa_rank > c.pa_rank
    # after the 2500 Hz cut, HFREQ is 0 and the three designs tie on the score
    ac = score_spectrum(f, _toy(f), cutoff_hz=2500.0, **kwargs)
    bc = score_spectrum(f, _toy(f, te_hump=(4000, 8, 1.0)), cutoff_hz=2500.0, **kwargs)
    cc = score_spectrum(f, _toy(f, hf_slope_db_oct=-8.0), cutoff_hz=2500.0, **kwargs)
    assert ac.hfreq == bc.hfreq == cc.hfreq == 0.0
    assert ac.high_band.status == "missing"
    assert ac.pa_rank == pytest.approx(bc.pa_rank) == pytest.approx(cc.pa_rank)


def test_sign_ambiguity_reverses_rank_if_printed_score_is_treated_as_higher_worse():
    # Fixed S, T, R: printed (lower = worse) matches rank; using printed as
    # "higher = more annoying" (the paper's prose) reverses the order.
    f = np.arange(1.0, 20000.0, 1.0)
    kwargs = dict(sharpness=1.2, tonality=0.1, roughness=0.02)
    scores = [
        score_spectrum(f, _toy(f), **kwargs),
        score_spectrum(f, _toy(f, te_hump=(4000, 8, 1.0)), **kwargs),
        score_spectrum(f, _toy(f, hf_slope_db_oct=-8.0), **kwargs),
    ]
    by_rank = tuple(id(s) for s in sorted(scores, key=lambda s: -s.pa_rank))
    by_printed_lower = tuple(id(s) for s in sorted(scores, key=lambda s: s.pa_printed))
    by_printed_higher = tuple(id(s) for s in sorted(scores, key=lambda s: -s.pa_printed))
    assert by_rank == by_printed_lower
    assert by_printed_higher == tuple(reversed(by_rank))
    # A single sign flip on HFREQ, with varied S/T/R, can scramble the order.
    mixed = [
        pa_hfreq_rank(1.0, 150.1, 0.05, 0.01),
        pa_hfreq_rank(0.8, 187.8, 0.04, 0.01),
        pa_hfreq_rank(1.5, 53.5, 0.20, 0.05),
    ]
    flipped_hf = [
        1.0 * 1.0 - 0.03 * 150.1 + 0.7 * 0.05 + 18.0 * 0.01,
        1.0 * 0.8 - 0.03 * 187.8 + 0.7 * 0.04 + 18.0 * 0.01,
        1.0 * 1.5 - 0.03 * 53.5 + 0.7 * 0.20 + 18.0 * 0.05,
    ]
    assert np.argsort(-np.array(mixed)).tolist() != np.argsort(-np.array(flipped_hf)).tolist()


def test_printed_and_rank_are_negatives():
    assert pa_hfreq_rank(1.2, 150.0, 0.1, 0.02) == pytest.approx(6.13, abs=0.01)
    assert pa_hfreq_printed(1.2, 150.0, 0.1, 0.02) == pytest.approx(
        -pa_hfreq_rank(1.2, 150.0, 0.1, 0.02)
    )


def test_truncated_status_when_cap_is_inside_the_band():
    r = high_band_report(f_max_hz=8000.0)
    assert r.status == "truncated" and r.warning
