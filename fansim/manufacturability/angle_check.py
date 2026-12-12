"""Blade-angle check card: expected LE→TE height step at a few radii.

The fansim convention is that stagger is the chord angle to the rotation
plane, so the axial height step between the leading and trailing edges on
the chord line is

    dz = chord * sin(stagger)

(see ``fan_bem``: "chord axial component = sin(stagger)"). This is exact
for points on the chord line regardless of camber. A caliper reading of
that step, taken with the hub face down, is inverted back to an
as-printed angle:

    angle = asin(dz / chord)

and the difference from the recipe stagger can be used to re-run the BEM
P–Q curve.

The check radii default to r_frac 0.35 / 0.55 / 0.80 so the card stays
inside the blade and clear of the outer TE-notch / cylindrical-tip band
on the A12x25 print kit. The card is recipe-based (interpolated stations);
it does not slice an STL.

Licence (lead #80):
* Method follows the geometric-pitch / blade-angle idea in
  FAA-H-8083-32B Chapter 7 (Aviation Maintenance Technician Handbook —
  Powerplant, U.S. Department of Transportation / FAA, 2023). That
  handbook is a United States government work and is not subject to
  U.S. copyright (17 U.S.C. § 105). Handbook text is not copied here.
* Greenheck pitch-protractor product sheets are cited only as industry
  practice; they are not vendored and their reuse terms were not checked.
* CN116428948 (printed-impeller measurement jig) is noted as unchecked
  and is not used.
"""

from __future__ import annotations

import copy
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


# Inboard / mid / outboard, clear of the tip-notch band.
DEFAULT_CHECK_R_FRACS = (0.35, 0.55, 0.80)

# A12x25 first-print duty used only as an extra stamped pressure point.
DEFAULT_DUTY_CFM = 40.0


@dataclass(frozen=True)
class HeightStep:
    """Expected (or measured) LE–TE height step at one radius."""

    r_frac: float
    r_mm: float
    chord_mm: float
    stagger_deg: float
    dz_mm: float
    mm_per_deg: float


@dataclass(frozen=True)
class BladeAngleReading:
    """One caliper (or direct-angle) reading.

    Provide ``dz_mm`` and/or ``angle_deg``. When only the height step is
    given, the angle is recovered as asin(dz / chord) at this radius.
    """

    r_frac: float
    dz_mm: float | None = None
    angle_deg: float | None = None


def _lin(xs: list[float], ys: list[float], x: float) -> float:
    if not xs:
        raise ValueError("no stations")
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            span = xs[i] - xs[i - 1]
            t = 0.0 if span == 0 else (x - xs[i - 1]) / span
            return ys[i - 1] + t * (ys[i] - ys[i - 1])
    return ys[-1]


def _station_arrays(params: Any) -> tuple[list[float], list[float], list[float]]:
    fracs = [float(s.r_frac) for s in params.stations]
    chords = [float(s.chord) for s in params.stations]
    staggers = [float(s.stagger_deg) for s in params.stations]
    return fracs, chords, staggers


def radius_mm(params: Any, r_frac: float) -> float:
    hub = float(params.hub_radius)
    tip = float(params.tip_radius)
    return hub + float(r_frac) * (tip - hub)


def interpolate_section(params: Any, r_frac: float) -> tuple[float, float, float]:
    """Return (r_mm, chord_mm, stagger_deg) interpolated at ``r_frac``."""
    fracs, chords, staggers = _station_arrays(params)
    return (
        radius_mm(params, r_frac),
        _lin(fracs, chords, r_frac),
        _lin(fracs, staggers, r_frac),
    )


def height_step(chord_mm: float, stagger_deg: float) -> float:
    """Axial LE–TE height on the chord line: chord * sin(stagger)."""
    return float(chord_mm) * math.sin(math.radians(float(stagger_deg)))


def sensitivity_mm_per_deg(chord_mm: float, stagger_deg: float) -> float:
    """d(dz)/d(stagger_deg) = chord * cos(stagger) * pi/180."""
    return float(chord_mm) * math.cos(math.radians(float(stagger_deg))) * math.pi / 180.0


def angle_from_dz(dz_mm: float, chord_mm: float) -> float:
    """Invert dz = chord * sin(angle). Raises if |dz| > chord."""
    if chord_mm == 0:
        raise ValueError("chord is zero")
    ratio = float(dz_mm) / float(chord_mm)
    if abs(ratio) > 1.0:
        raise ValueError(f"height step {dz_mm} mm exceeds chord {chord_mm} mm")
    return math.degrees(math.asin(ratio))


def expected_height_steps(
    params: Any,
    r_fracs: tuple[float, ...] | list[float] = DEFAULT_CHECK_R_FRACS,
) -> list[HeightStep]:
    """Recipe height steps at the check radii (interpolated stations)."""
    out: list[HeightStep] = []
    for rf in r_fracs:
        r_mm, chord, stagger = interpolate_section(params, float(rf))
        out.append(
            HeightStep(
                r_frac=float(rf),
                r_mm=r_mm,
                chord_mm=chord,
                stagger_deg=stagger,
                dz_mm=height_step(chord, stagger),
                mm_per_deg=sensitivity_mm_per_deg(chord, stagger),
            )
        )
    return out


def resolve_reading(params: Any, reading: BladeAngleReading) -> tuple[float, float, float]:
    """Return (r_frac, measured_angle_deg, design_stagger_deg)."""
    _r, chord, design = interpolate_section(params, reading.r_frac)
    if reading.angle_deg is not None:
        angle = float(reading.angle_deg)
    elif reading.dz_mm is not None:
        angle = angle_from_dz(reading.dz_mm, chord)
    else:
        raise ValueError("reading needs dz_mm or angle_deg")
    return float(reading.r_frac), angle, design


def apply_measured_angles(
    params: Any,
    readings: list[BladeAngleReading],
) -> Any:
    """Return a copy of ``params`` with stagger shifted to the measured angles.

    One reading applies a uniform offset to every station. Two or more
    readings interpolate the offset in r_frac (held constant outside the
    measured span). An empty list returns a deep copy with no change.
    """
    q = copy.deepcopy(params)
    if not readings:
        return q
    pts = sorted((resolve_reading(params, r) for r in readings), key=lambda t: t[0])
    fracs = [p[0] for p in pts]
    offsets = [p[1] - p[2] for p in pts]
    for s in q.stations:
        if len(fracs) == 1:
            s.stagger_deg = float(s.stagger_deg) + offsets[0]
        else:
            s.stagger_deg = float(s.stagger_deg) + _lin(fracs, offsets, float(s.r_frac))
    return q


def predict_at_measured_angle(
    params: Any,
    readings: list[BladeAngleReading],
    rpm: float,
    *,
    duty_cfm: float = DEFAULT_DUTY_CFM,
) -> dict[str, Any]:
    """Re-run the in-tree BEM P–Q curve at the as-printed angles.

    Returns design and as-printed free-delivery CFM, shut-off pressure,
    and static pressure at ``duty_cfm``. Empty ``readings`` returns the
    design numbers with a zero delta (no behaviour change).
    """
    from fansim import fan_bem

    duty_m3s = float(duty_cfm) / fan_bem.CFM_PER_M3S

    def _score(p: Any) -> tuple[float, float, float]:
        curve = fan_bem.pq_curve(p, float(rpm))
        op = fan_bem.operating_point(p, float(rpm), duty_m3s)
        return (
            float(curve.free_delivery_cfm),
            float(curve.shutoff_dp_pa),
            float(op.dp_static_pa),
        )

    design = _score(params)
    printed = _score(apply_measured_angles(params, readings))
    steps = expected_height_steps(params)
    resolved = [resolve_reading(params, r) for r in readings] if readings else []
    return {
        "rpm": float(rpm),
        "duty_cfm": float(duty_cfm),
        "cfm_free_design": design[0],
        "shutoff_dp_pa_design": design[1],
        "dp_pa_duty_design": design[2],
        "cfm_free_at_measured_angle": printed[0],
        "shutoff_dp_pa_at_measured_angle": printed[1],
        "dp_pa_duty_at_measured_angle": printed[2],
        "d_cfm": printed[0] - design[0],
        "d_dp_pa_duty": printed[2] - design[2],
        "readings": [
            {
                "r_frac": rf,
                "angle_deg": ang,
                "design_stagger_deg": des,
                "offset_deg": ang - des,
            }
            for rf, ang, des in resolved
        ],
        "design_steps": [asdict(s) for s in steps],
    }


def check_card_text(
    params: Any,
    name: str = "",
    r_fracs: tuple[float, ...] | list[float] = DEFAULT_CHECK_R_FRACS,
) -> str:
    """Markdown check card to sit next to the print kit."""
    steps = expected_height_steps(params, r_fracs)
    title = f"# Blade-angle check card — {name}" if name else "# Blade-angle check card"
    lines = [
        title,
        "",
        "Sit the impeller hub-face down. At each radius below, measure the "
        "axial height step from the leading edge to the trailing edge on the "
        "same blade (caliper tips on the chord-line edges). Repeat on three "
        "blades and average. The expected step is `chord × sin(blade angle)`, "
        "which is exact for points on the chord line regardless of camber.",
        "",
        f"Blades: {int(params.n_blades)}    "
        f"hub {float(params.hub_radius):.1f} mm    "
        f"tip {float(params.tip_radius):.1f} mm",
        "",
        "| r/R | r (mm) | chord (mm) | blade angle (deg) | expected height step (mm) | mm per deg |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in steps:
        lines.append(
            f"| {s.r_frac:.2f} | {s.r_mm:.1f} | {s.chord_mm:.2f} | "
            f"{s.stagger_deg:.2f} | {s.dz_mm:.2f} | {s.mm_per_deg:.3f} |"
        )
    lines += [
        "",
        "## How to use a reading",
        "",
        "Recover the as-printed angle as `asin(measured step / chord)` and "
        "enter the three height steps (or the angles) in **Record measurement**. "
        "The cockpit re-predicts free-air CFM at that as-printed angle; the "
        "design prediction is left unchanged when the fields are empty.",
        "",
        "## Accuracy",
        "",
        "A 0.01–0.02 mm caliper *resolution* is only about 0.02–0.06 deg at "
        f"{steps[0].mm_per_deg:.2f}–{steps[-1].mm_per_deg:.2f} mm/deg. The "
        "practical 0.1–0.2 deg claim assumes a reading uncertainty of about "
        "0.05 mm (a careful digital-caliper repeat), not the bare resolution. "
        "Rounded or thin printed edges of 0.1–0.2 mm dominate that budget "
        "(about 0.3–0.6 deg) — take each reading on three blades and average, "
        "and do not treat a 0.01 mm last-digit change as a real angle error. "
        "Avoid the outer TE-notch / cylindrical-tip band; stay at r/R ≤ 0.80. "
        "A hub face that does not sit flat shifts every radius the same way.",
        "",
        "## Sources",
        "",
        "* Method: FAA-H-8083-32B Chapter 7 (Aviation Maintenance Technician "
        "Handbook — Powerplant, U.S. DOT / FAA, 2023). United States "
        "government work; 17 U.S.C. § 105, public domain in the United States. "
        "https://www.faa.gov/regulationspolicies/handbooksmanuals/aviation/faa-h-8083-32b-aviation-maintenance-technician",
        "* Practice: Greenheck pitch-protractor product sheets (cited only; "
        "not vendored; reuse terms not checked).",
        "* CN116428948 (printed-impeller jig) is noted as unchecked and is not used.",
        "",
    ]
    return "\n".join(lines)


def check_card_section(
    params: Any,
    r_fracs: tuple[float, ...] | list[float] = DEFAULT_CHECK_R_FRACS,
) -> list[str]:
    """Short Markdown section for the print sheet (does not change the STL)."""
    steps = expected_height_steps(params, r_fracs)
    lines = [
        "",
        "## Blade-angle check",
        "",
        "After printing, measure the LE→TE height step at three radii "
        "(hub face down; average three blades). Expected step = "
        "`chord × sin(blade angle)`. A full card is written as "
        "`blade_angle_check_card.md` next to this sheet. Enter the measured "
        "steps in Record measurement to re-predict CFM at the as-printed "
        "angle; leave the fields empty to keep the design prediction.",
        "",
        "| r/R | r (mm) | chord (mm) | angle (deg) | expected step (mm) | mm/deg |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in steps:
        lines.append(
            f"| {s.r_frac:.2f} | {s.r_mm:.1f} | {s.chord_mm:.2f} | "
            f"{s.stagger_deg:.2f} | {s.dz_mm:.2f} | {s.mm_per_deg:.3f} |"
        )
    lines.append("")
    return lines


def write_check_card(
    path: str | Path,
    params: Any,
    name: str = "",
    r_fracs: tuple[float, ...] | list[float] = DEFAULT_CHECK_R_FRACS,
) -> Path:
    """Write ``blade_angle_check_card.md`` (or the given path)."""
    path = Path(path)
    path.write_text(check_card_text(params, name=name, r_fracs=r_fracs), encoding="utf-8")
    return path
