"""Tests for the Roache GCI (fansim.analyze.grid_convergence)."""

import pytest

from fansim.analyze import eca_hoekstra, grid_convergence_index


def test_exact_second_order_series():
    """A synthetic f = f_inf - C*h^2 on h=1,2,4 must recover p=2, f_inf=100, asymptotic range."""
    finf, c = 100.0, 1.0
    f = lambda h: finf - c * h**2
    r = grid_convergence_index(1.0, 2.0, 4.0, f(1.0), f(2.0), f(4.0))
    assert r.p == pytest.approx(2.0, abs=1e-6)
    assert r.f_extrapolated == pytest.approx(100.0, abs=1e-6)
    assert r.gci_fine_pct > 0
    assert r.converged  # asymptotic_ratio ~ 1


def test_real_fan_grid_study():
    """Our actual A12x25 free-delivery study: 3/4/6 mm -> 59.6/57.7/56.8 CFM.

    Richardson extrapolation should land near the published ~60 CFM and flag a few-% fine-mesh GCI.
    """
    r = grid_convergence_index(3.0, 4.0, 6.0, 59.6, 57.7, 56.8)
    assert r.p > 0
    assert 59.0 < r.f_extrapolated < 63.0     # ~61 CFM as h->0, consistent with the +2% validation
    assert 1.0 < r.gci_fine_pct < 8.0         # the "~3-5% discretization error" quantified


def test_rejects_bad_ordering():
    with pytest.raises(ValueError):
        grid_convergence_index(4.0, 2.0, 1.0, 1.0, 2.0, 3.0)  # h not increasing


def test_rejects_flat_solutions():
    with pytest.raises(ValueError):
        grid_convergence_index(1.0, 2.0, 4.0, 50.0, 50.0, 50.0)


def test_eca_hoekstra_a12x25_free_air_stamp():
    """Stamped 8/6/4 mm free-air ladder. Three grids: illustration only, not a published bar."""
    h = (0.008, 0.006, 0.004)
    phi = (43.92280291527, 44.576280956244, 44.739227219808)
    g = grid_convergence_index(0.004, 0.006, 0.008, phi[2], phi[1], phi[0])
    assert g.p == pytest.approx(5.25, abs=0.01)
    r = eca_hoekstra(h, phi)
    assert r.p == pytest.approx(5.25, abs=0.01)
    assert r.fit_kind == "d2w"
    assert r.Fs == 3.0
    assert r.u_fine == pytest.approx(1.13, abs=0.01)
    assert r.u_fine_pct == pytest.approx(2.5, abs=0.05)
    assert r.f_extrapolated == pytest.approx(45.05, abs=0.02)
    assert r.n_grids == 3 and r.fully_valid is False
    assert r.branch == "p>2_fixed_order"


def test_eca_hoekstra_obj2_matches_gci():
    h = (0.005, 0.0035, 0.0025)
    phi = (923.9402956157302, 1037.935788470069, 1108.5403272269327)
    g = grid_convergence_index(0.0025, 0.0035, 0.005, phi[2], phi[1], phi[0])
    r = eca_hoekstra(h, phi)
    assert g.p == pytest.approx(1.21, abs=0.01)
    assert r.p == pytest.approx(g.p, abs=1e-3)
    assert r.fit_kind.startswith("RE")
    assert r.Fs == 1.25
    gci_abs = g.gci_fine_pct / 100.0 * phi[2]
    assert r.u_fine == pytest.approx(gci_abs, rel=1e-3)
    assert r.fully_valid is False


def test_eca_hoekstra_obj1_flags_meaningless():
    h = (0.005, 0.0035, 0.0025)
    phi = (61.5187938796633, 59.05759969000627, 44.543758571989414)
    g = grid_convergence_index(0.0025, 0.0035, 0.005, phi[2], phi[1], phi[0])
    assert g.converged is False
    r = eca_hoekstra(h, phi)
    assert r.p is None
    assert r.fit_kind.startswith("d12")
    assert r.Fs == 3.0
    assert r.u_fine == pytest.approx(244.0, abs=1.0)
    assert r.u_fine_pct > 500.0
    assert r.branch == "p_low_or_unknown"


def test_eca_hoekstra_synthetic_four_grid_matches_gci():
    """Synthetic φ = 10 + 0.3 h². Not a CFD ladder."""
    h = (1.0, 2.0, 3.0, 4.0)
    phi = tuple(10.0 + 0.3 * x * x for x in h)
    r = eca_hoekstra(h, phi)
    g = grid_convergence_index(1.0, 2.0, 4.0, phi[0], 10.0 + 0.3 * 4.0, 10.0 + 0.3 * 16.0)
    assert r.p == pytest.approx(2.0, abs=1e-6)
    assert r.Fs == 1.25
    assert r.fully_valid is True
    assert r.f_extrapolated == pytest.approx(10.0, abs=1e-8)
    assert r.u_fine == pytest.approx(0.375, abs=1e-8)
    assert r.u_fine == pytest.approx(g.gci_fine_pct / 100.0 * phi[0], abs=1e-8)
