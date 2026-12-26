"""Analysis utilities: turn raw study/CFD outputs into rigorous, reportable numbers."""

from fansim.analyze.grid_convergence import (
    EcaHoekstraResult,
    GCIResult,
    eca_hoekstra,
    grid_convergence_index,
)

__all__ = ["grid_convergence_index", "GCIResult", "eca_hoekstra", "EcaHoekstraResult"]
