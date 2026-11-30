"""Lightweight FDM printability gate for candidate blades.

Fast, analytic checks used to reject un-buildable designs during optimization (full slicer
analysis is reserved for finalists). The binding rule is minimum wall thickness, applied
RADIUS-AWARE: the blade BODY needs a real 2-perimeter wall, but the TIP EDGE is allowed to taper
down to a single extrusion width — real fan/prop blades have thin tips, and a rounded/tapered tip
is a designed thin edge, not a structural wall. Only below ONE nozzle width is it truly unprintable
(no path for plastic).

The default nozzle is 0.6 mm (the operator's Ender 3). Earlier trees hard-wired 0.4 mm; passing
``nozzle_mm`` (or using 0.4 explicitly in tests) keeps the old floors. Changing the default is a
behaviour change for thin-tip / thin-body designs that used to pass at 0.4 mm. The gate still
does not inspect trailing-edge thickness, only each station's max section thickness (t/c × chord).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from fansim.geometry.blade import BladeParams

# Operator default: 0.6 mm Ender 3 nozzle (was 0.4). Callers may pass another size.
DEFAULT_NOZZLE_MM = 0.6
MIN_WALL_PERIMETERS = 2   # blade BODY: 2 perimeters
TIP_WALL_PERIMETERS = 1   # blade TIP EDGE: a single extrusion width is the real floor
TIP_ZONE_FRAC = 0.85      # stations beyond this span fraction are the "tip edge" (allowed thinner)

# Soft fractional-line flag: leftover above this (mm) is "not an integer number of lines".
_FRACTIONAL_ATOL_MM = 0.03


def body_wall_mm(nozzle_mm: float = DEFAULT_NOZZLE_MM) -> float:
    """Two-perimeter body wall at ``nozzle_mm`` (1.2 mm at the 0.6 mm default)."""
    return MIN_WALL_PERIMETERS * float(nozzle_mm)


def tip_wall_mm(nozzle_mm: float = DEFAULT_NOZZLE_MM) -> float:
    """Single-extrusion tip floor at ``nozzle_mm`` (0.6 mm at the 0.6 mm default)."""
    return TIP_WALL_PERIMETERS * float(nozzle_mm)


def extrusion_lines(thickness_mm: float, nozzle_mm: float) -> tuple[int, float]:
    """Return ``(full_lines, leftover_mm)`` for a wall of ``thickness_mm`` at line width ``nozzle_mm``."""
    w = float(nozzle_mm)
    t = float(thickness_mm)
    if w <= 0.0:
        return 0, t
    n = int(math.floor((t / w) + 1e-9))
    return n, t - n * w


def is_fractional_wall(thickness_mm: float, nozzle_mm: float,
                       *, atol: float = _FRACTIONAL_ATOL_MM) -> bool:
    """True when the wall is not an integer number of line widths (Classic leftover / Arachne fit)."""
    _n, left = extrusion_lines(thickness_mm, nozzle_mm)
    return left > atol and abs(left - float(nozzle_mm)) > atol


def fractional_wall_warning(kind: str, thickness_mm: float, nozzle_mm: float) -> str | None:
    """Soft (non-blocking) note when a wall is a fraction of a line. Cite Orca/Prusa docs only."""
    if not is_fractional_wall(thickness_mm, nozzle_mm):
        return None
    n, left = extrusion_lines(thickness_mm, nozzle_mm)
    ratio = float(thickness_mm) / float(nozzle_mm)
    return (
        f"{kind} {thickness_mm:.2f} mm is {ratio:.2f} line widths at a {nozzle_mm:.2f} mm nozzle "
        f"({n} full line(s), {left:.2f} mm leftover). Classic walls may leave a gap; Arachne "
        f"(Orca Wall Generator / Prusa Arachne docs) can widen or narrow lines to fit. "
        f"Soft flag only — not a gate failure."
    )


def shroud_caption(nozzle_mm: float = DEFAULT_NOZZLE_MM) -> str:
    """Cockpit / preview wording that used to hard-code 0.8 / 1.6 mm."""
    two = body_wall_mm(nozzle_mm)
    four = 2.0 * two
    return (
        f"First thickness step is {two:.1f} mm (two walls at a {nozzle_mm:.1f} mm nozzle); "
        f"{four:.1f} mm is four walls."
    )


@dataclass
class PrintabilityReport:
    printable: bool
    min_section_thickness_mm: float
    min_wall_mm: float
    reason: str = ""
    warnings: list[str] = field(default_factory=list)


def _section_thickness_mm(s) -> float:
    """Max thickness (mm) of one airfoil station = thickness fraction * chord."""
    return s.thickness * s.chord


def min_section_thickness_mm(params: BladeParams, body_only: bool = False) -> float:
    """Smallest station max-thickness (mm). With ``body_only``, ignore the tapered tip edge (stations
    beyond TIP_ZONE_FRAC) so a designed thin/rounded tip doesn't read as a thin blade BODY."""
    stations = params.stations
    if body_only:
        body = [s for s in stations if s.r_frac <= TIP_ZONE_FRAC]
        stations = body or stations           # keep at least one station if everything is "tip"
    return min(_section_thickness_mm(s) for s in stations)


def check_printability(
    params: BladeParams, nozzle_mm: float = DEFAULT_NOZZLE_MM
) -> PrintabilityReport:
    """Gate a blade on wall thickness: the BODY must meet a 2-perimeter wall; the TIP EDGE only a
    single extrusion width. Reports the tighter-binding failure. ``min_section_thickness_mm`` on the
    report is the overall thinnest section (for the difficulty score / info).

    Soft ``warnings`` flag walls that are a fraction of a line (Arachne may still print them).
    """
    from fansim.geometry.blade import SHROUD_MIN_WALL_MM

    nozzle_mm = float(nozzle_mm)
    body_wall = body_wall_mm(nozzle_mm)
    tip_wall = tip_wall_mm(nozzle_mm)
    overall = min_section_thickness_mm(params)
    body_t = min_section_thickness_mm(params, body_only=True)
    tip_t = min((_section_thickness_mm(s) for s in params.stations if s.r_frac > TIP_ZONE_FRAC),
                default=body_t)

    warnings: list[str] = []
    for kind, t in (("blade body", body_t), ("tip edge", tip_t)):
        w = fractional_wall_warning(kind, t, nozzle_mm)
        if w:
            warnings.append(w)

    shroud_t = float(getattr(params, "shroud_thick_mm", 0.0) or 0.0)
    if shroud_t > 0.0:
        sw = fractional_wall_warning("shroud wall", shroud_t, nozzle_mm)
        if sw:
            warnings.append(sw)
        if shroud_t < SHROUD_MIN_WALL_MM:
            return PrintabilityReport(
                False, overall, SHROUD_MIN_WALL_MM,
                f"shroud wall {shroud_t:.2f} mm < min printable wall {SHROUD_MIN_WALL_MM:.2f} mm",
                warnings)

    if body_t < body_wall:                          # thin over the blade BODY -> genuinely un-buildable
        return PrintabilityReport(False, overall, body_wall,
                                  f"blade body thinnest {body_t:.2f} mm < min wall {body_wall:.2f} mm",
                                  warnings)
    if tip_t < tip_wall:                            # tip below a single extrusion width -> no plastic path
        return PrintabilityReport(False, overall, tip_wall,
                                  f"tip edge {tip_t:.2f} mm < one extrusion width {tip_wall:.2f} mm "
                                  f"(round the tip less, or thicken the tip)",
                                  warnings)
    from fansim.geometry.gurney import check_gurney_printability
    ok, reason = check_gurney_printability(params, nozzle_mm)
    if not ok:
        return PrintabilityReport(False, overall, nozzle_mm, reason, warnings)
    return PrintabilityReport(True, overall, body_wall, "", warnings)


# --- spliced preview_unprintable_note (recovery) ---
def preview_unprintable_note(reason: str, nozzle_mm: float = DEFAULT_NOZZLE_MM) -> str:
    """Cockpit preview caption when the shape draws but would fail Assess/Export."""
    if "shroud" in reason.lower():
        two = body_wall_mm(nozzle_mm)
        four = 2.0 * two
        return (f"⚠ Not printable as-is: {reason}. Preview shown anyway — raise Shroud "
                f"thickness to at least {two:.1f} mm at a {nozzle_mm:.1f} mm nozzle "
                f"({four:.1f} mm is four walls; the absolute snap floor is still 0.8 mm); "
                f"it'll be gated at Assess/Export.")
    return (f"⚠ Not printable as-is: {reason}. Preview shown anyway — thicken the "
            f"tip (Airfoil → Thickness tip) or lower Tip round; it'll be gated at Assess/Export.")
