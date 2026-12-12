"""Plain fixed-grid sleeve swirl straightener (lead #82).

Own code on trimesh (already an MIT in-tree dependency). The part is a
constant-diameter sleeve with a square cell grid — not a funnel, not
foldable, and not a copy of the Testo testovent 417 arrangement.

Licence / patents (checked 2026-12-03; not legal advice; search not exhaustive):
* Honeycomb swirl-removal rules: Bell & Mehta (1989), NASA CR 19890017495,
  NTRS record "Work of the US Gov. Public Use Permitted." Handbook/CR
  prose is not copied here. Mehta & Bradshaw (1979, Aeronautical J.) is
  cited only (paywalled).
* Back-pressure: Shah (1978) developing-laminar apparent friction, same
  family as lead 59 / Shah & London; vendor notes (Testo, Visma, BBRI/AIVC)
  are cited for the vane-meter swirl effect only and are not vendored.
* Live Testo patents (Google Patents, this session): EP2618116B1 (Active,
  anticipated expiry 2033-01-18; claim 1 is a measuring funnel + tubular
  adapter with a straightener + interchangeable anemometer receptacles;
  annual fees paid 2026 in several states) and US9453746B2 (Active,
  anticipated expiry 2035-01-09; 8th-year maintenance paid 2024-03-12;
  claim 1 is a foldable funnel with a foldable straightener). This
  generator does not implement those claimed features.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

DEFAULT_SLEEVE_ID_MM = 120.0
DEFAULT_CELL_MM = 15.0
DEFAULT_LENGTH_MM = 15.0
DEFAULT_WALL_MM = 0.8
DEFAULT_SLEEVE_WALL_MM = 1.6
# Wind-tunnel optimum from Bell & Mehta 1989 (about 6-8 cell widths).
BELL_MEHTA_L_OVER_D = (6.0, 8.0)
# Incoming yaw above which Bell & Mehta say honeycomb cells "stall".
BELL_MEHTA_STALL_DEG = 10.0


@dataclass(frozen=True)
class StraightenerSpec:
    """Plain fixed square grid in a plain cylindrical sleeve."""

    sleeve_id_mm: float = DEFAULT_SLEEVE_ID_MM
    cell_mm: float = DEFAULT_CELL_MM
    length_mm: float = DEFAULT_LENGTH_MM
    wall_mm: float = DEFAULT_WALL_MM
    sleeve_wall_mm: float = DEFAULT_SLEEVE_WALL_MM

    @property
    def sleeve_od_mm(self) -> float:
        return self.sleeve_id_mm + 2.0 * self.sleeve_wall_mm

    @property
    def pitch_mm(self) -> float:
        return self.cell_mm + self.wall_mm

    @property
    def l_over_d(self) -> float:
        return self.length_mm / self.cell_mm if self.cell_mm else float("nan")

    @property
    def open_area_ratio(self) -> float:
        a, t = self.cell_mm, self.wall_mm
        return (a / (a + t)) ** 2


def f_re_square_fd() -> float:
    """Shah & London square-duct Fanning fRe (lead 59 series at aspect 1)."""
    a = 1.0
    c1, c2, c3, c4, c5 = 1.3553, 1.9467, 1.7012, 0.9564, 0.2537
    return 24.0 * (1.0 - c1 * a + c2 * a**2 - c3 * a**3 + c4 * a**4 - c5 * a**5)


def honeycomb_dp(
    flow_m3s: float,
    spec: StraightenerSpec,
    *,
    model: str = "scout_circular",
    rho: float | None = None,
    nu: float | None = None,
) -> dict[str, float]:
    """Insertion pressure drop of the printed square grid (Pa).

    ``scout_circular`` is the Shah (1978) circular-duct apparent-fRe form
    the scout used (fully-developed Fanning fRe = 16). ``lead59_square``
    swaps in the Shah & London square-duct fully-developed fRe (≈14.23)
    with the lead-59 combined developing-flow expression. Sudden
    contraction / expansion use the open-area ratio. Cell stall above
    ~10 deg is not modelled.
    """
    from fansim.fan_bem import RHO_AIR
    from fansim.physics.air import NU_AIR

    rho = RHO_AIR if rho is None else float(rho)
    nu = NU_AIR if nu is None else float(nu)
    a = spec.cell_mm / 1000.0
    L = spec.length_mm / 1000.0
    d_s = spec.sleeve_id_mm / 1000.0
    area = math.pi * d_s * d_s / 4.0
    beta = spec.open_area_ratio
    vc = float(flow_m3s) / (area * beta)
    re = vc * a / nu
    dyn = 0.5 * rho * vc * vc
    xp = L / (a * max(re, 1e-9))
    if model == "scout_circular":
        fre = 3.44 / math.sqrt(xp) + (1.25 / (4 * xp) + 16 - 3.44 / math.sqrt(xp)) / (
            1 + 0.00021 * xp**-2
        )
        k_fric = 4.0 * (fre / re) * L / a
    elif model == "lead59_square":
        f_app = math.sqrt((3.44 / math.sqrt(xp)) ** 2 + f_re_square_fd() ** 2) / re
        k_fric = 4.0 * f_app * L / a
    else:
        raise ValueError(f"unknown friction model {model!r}")
    k_in = 0.5 * (1.0 - beta)
    k_out = (1.0 - beta) ** 2
    return {
        "dp_pa": (k_fric + k_in + k_out) * dyn,
        "re": re,
        "open_area": beta,
        "l_over_d": spec.l_over_d,
        "cell_speed_m_s": vc,
    }


def exit_swirl_deg(params: Any, rpm: float, flow_m3s: float, n_elem: int = 20) -> float:
    """Mass-weighted exit swirl angle atan2(Vtheta, Vx) from the in-tree BEM loop."""
    from fansim.fan_bem import operating_point

    pt = operating_point(params, rpm, flow_m3s, n_elem=n_elem)
    if pt.exit_swirl_deg is None:
        raise RuntimeError("operating_point did not return exit_swirl_deg")
    return float(pt.exit_swirl_deg)


def intersect_curve_with_grid(
    flow_m3s: Any,
    dp_static_pa: Any,
    spec: StraightenerSpec,
    *,
    model: str = "scout_circular",
) -> float:
    """Flow (m3/s) where the fan curve meets the grid drop. NaN if no crossing."""
    q = list(flow_m3s)
    dp = list(dp_static_pa)
    for i in range(len(q) - 1):
        f0 = dp[i] - honeycomb_dp(q[i], spec, model=model)["dp_pa"]
        f1 = dp[i + 1] - honeycomb_dp(q[i + 1], spec, model=model)["dp_pa"]
        if f0 > 0 >= f1:
            t = f0 / (f0 - f1)
            return q[i] + t * (q[i + 1] - q[i])
    return float("nan")


def _grid_centres(spec: StraightenerSpec) -> list[float]:
    """Wall centre-lines (mm) for a square grid centred on the sleeve axis."""
    pitch = spec.pitch_mm
    r = spec.sleeve_id_mm / 2.0
    n = int(math.floor(2.0 * r / pitch))
    if n < 1:
        return []
    span = n * pitch
    # Place walls at half-pitch offsets so cells (not walls) straddle the axis.
    start = -span / 2.0 + pitch / 2.0
    xs = [start + i * pitch for i in range(n)]
    return [x for x in xs if abs(x) + spec.wall_mm / 2.0 < r]


def build_straightener_mesh(spec: StraightenerSpec | None = None, *, sections: int = 64):
    """Build a plain cylindrical sleeve + square grid as a trimesh.

    Bodies are concatenated (no boolean). The outer diameter is constant
    along the length — this is deliberately not a funnel.
    """
    import trimesh

    spec = spec or StraightenerSpec()
    if spec.cell_mm <= 0 or spec.length_mm <= 0 or spec.wall_mm <= 0:
        raise ValueError("cell, length and wall must be positive")
    r_in = spec.sleeve_id_mm / 2.0
    r_out = spec.sleeve_od_mm / 2.0
    h = spec.length_mm
    sleeve = trimesh.creation.annulus(r_min=r_in, r_max=r_out, height=h, sections=sections)
    sleeve.apply_translation([0.0, 0.0, h / 2.0])
    parts = [sleeve]
    half = spec.wall_mm / 2.0
    for x in _grid_centres(spec):
        y_max = math.sqrt(max(r_in * r_in - (abs(x) + half) ** 2, 0.0))
        if y_max <= half:
            continue
        box = trimesh.creation.box(extents=[spec.wall_mm, 2.0 * y_max, h])
        box.apply_translation([x, 0.0, h / 2.0])
        parts.append(box)
        box2 = trimesh.creation.box(extents=[2.0 * y_max, spec.wall_mm, h])
        box2.apply_translation([0.0, x, h / 2.0])
        parts.append(box2)
    mesh = trimesh.util.concatenate(parts)
    mesh.merge_vertices()
    return mesh


def is_plain_sleeve(mesh, spec: StraightenerSpec, *, tol_mm: float = 0.2) -> bool:
    """True if the mesh is a constant-OD cylinder (not a funnel) of the requested length."""
    lo, hi = mesh.bounds
    od = spec.sleeve_od_mm
    if abs((hi[2] - lo[2]) - spec.length_mm) > tol_mm:
        return False
    # Radial extent at the two ends should match (no taper).
    v = np.asarray(mesh.vertices)
    z0 = v[:, 2].min()
    z1 = v[:, 2].max()
    def ring_r(z, band=0.5):
        sel = v[np.abs(v[:, 2] - z) <= band]
        if len(sel) == 0:
            return 0.0
        return float(np.sqrt(sel[:, 0] ** 2 + sel[:, 1] ** 2).max())
    r0, r1 = ring_r(z0), ring_r(z1)
    if abs(r0 - r1) > tol_mm:
        return False
    if abs(2.0 * max(r0, r1) - od) > tol_mm + 0.5:
        return False
    return True


def write_straightener_stl(
    path: str | Path,
    spec: StraightenerSpec | None = None,
) -> Path:
    """Write ``sleeve_straightener.stl`` (or the given path). Opt-in; not part of the default kit."""
    spec = spec or StraightenerSpec()
    path = Path(path)
    mesh = build_straightener_mesh(spec)
    mesh.export(path.as_posix())
    return path


def straightener_card_text(spec: StraightenerSpec | None = None) -> str:
    """Markdown card to sit next to an opt-in straightener STL."""
    spec = spec or StraightenerSpec()
    from fansim.fan_bem import CFM_PER_M3S

    dp60 = honeycomb_dp(60.0 / CFM_PER_M3S, spec)
    lines = [
        "# Sleeve swirl straightener (plain fixed grid)",
        "",
        "A constant-diameter sleeve with a square cell grid, printed as one piece. "
        "This is generic wind-tunnel practice. It is **not** a funnel, it is **not** "
        "foldable, and it is not a copy of the Testo testovent 417 arrangement.",
        "",
        f"- Sleeve ID: {spec.sleeve_id_mm:.1f} mm    OD: {spec.sleeve_od_mm:.1f} mm",
        f"- Cells: {spec.cell_mm:.1f} mm square, {spec.length_mm:.1f} mm long, "
        f"walls {spec.wall_mm:.1f} mm (L/D = {spec.l_over_d:.2f})",
        f"- Open area: {spec.open_area_ratio*100:.0f}%",
        f"- Shah insertion drop at 60 CFM (circular apparent-fRe, stall not modelled): "
        f"{dp60['dp_pa']:.2f} Pa (cell Re {dp60['re']:.0f})",
        "",
        "## How to use it",
        "",
        "Sit the grid at least one fan diameter downstream of the outlet and about "
        "one sleeve diameter before the vane anemometer. Keep the same grid in place "
        "for genuine A, printed B, **and** candidate C. Record `straightener=yes` in "
        "Record measurement. The point of the grid is to kill exit swirl so the A/B "
        "ratio stays honest when C's blade angle or blade count differs from Stock.",
        "",
        "## Swirl-removal caveat (Bell & Mehta 1989)",
        "",
        "Honeycombs remove swirl well only while the incoming yaw is under about "
        f"{BELL_MEHTA_STALL_DEG:.0f} deg; above that the cells can stall (more loss, "
        "less straightening). The Stock BEM jet is around 21 deg at free air and "
        "36 deg at 75% flow, so some cell stall is expected. Wind-tunnel practice "
        f"uses a cell length of about {BELL_MEHTA_L_OVER_D[0]:.0f}–{BELL_MEHTA_L_OVER_D[1]:.0f} "
        "cell widths; the default here is L/D ≈ 1 (a short, coarse grid) so a 120 mm "
        "fan's ~23 Pa of static is not eaten by a fine honeycomb. A short empty "
        "sleeve section upstream of the grid is still a good idea.",
        "",
        "## Sources / patents (not legal advice)",
        "",
        "* Bell & Mehta (1989), NASA CR 19890017495: Work of the US Gov. Public Use "
        "Permitted (NTRS). Mehta & Bradshaw (1979) cited only.",
        "* Shah (1978) developing-laminar apparent friction, as in lead 59.",
        "* Testo EP2618116B1 and US9453746B2 are live patents; this part avoids the "
        "claimed funnel / interchangeable-receptacle / foldable features. Quick claim "
        "read only.",
        "",
    ]
    return "\n".join(lines)


def write_straightener_card(path: str | Path, spec: StraightenerSpec | None = None) -> Path:
    path = Path(path)
    path.write_text(straightener_card_text(spec), encoding="utf-8")
    return path
