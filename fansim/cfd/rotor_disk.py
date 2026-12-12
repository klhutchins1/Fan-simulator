"""Opt-in OpenFOAM v2406 rotorDisk text writer (lead #81).

Uncalibrated. Screening only, and poor near stall. This module writes dictionary
text. It does not run OpenFOAM, and nothing else in fansim imports it.

The thrust direction, the sign of ``eqn -= force``, and ``DEFAULT_FORCE_SCALE``
are UNVERIFIED until one blade-resolved MRF comparison exists. Do not treat
0.71 as a disk lift scale. It is the Euler swirl-bucket stand-in.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

# Euler swirl bucket, not a calibrated rotorDisk lift scale (lead #81).
DEFAULT_FORCE_SCALE = 0.71
# v2406: tipEffect 1.0 zeroes lift on the outermost cell ring.
TIP_EFFECT = 1.1

_HEADER = """\
// UNVERIFIED until a blade-resolved MRF run: thrust direction,
// the sign of eqn -= force, and DEFAULT_FORCE_SCALE (0.71 stand-in,
// not a lift scale). Poor near stall. Screening, not blade CFD.
"""


def frame_rotate(cl: float, cd: float, phi_rad: float) -> tuple[float, float]:
    """Blade-element coefficients into the rotorDisk slot frame.

    ``phi`` is twist minus alpha. ``rotorDisk`` does not rotate the tables
    itself, so the writer does it here.
    """
    c = math.cos(phi_rad)
    s = math.sin(phi_rad)
    cl_slot = cl * c - cd * s
    cd_slot = cl * s + cd * c
    return cl_slot, cd_slot


def _fmt_vec(xyz: tuple[float, float, float]) -> str:
    parts = []
    for value in xyz:
        value = float(value)
        if value == 0.0:
            value = 0.0  # drop a signed zero from the minus-axis
        parts.append(f"{value:.6g}")
    return "(" + " ".join(parts) + ")"


def axis_for_flow(flow_axis: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> tuple[float, float, float]:
    """Disk axis is minus the flow direction. rpm stays positive."""
    return (-float(flow_axis[0]), -float(flow_axis[1]), -float(flow_axis[2]))


def fv_options_text(
    *,
    rpm: float,
    n_blades: int,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    flow_axis: tuple[float, float, float] = (0.0, 0.0, 1.0),
    tip_radius_m: float = 0.06,
    profiles: list[tuple[float, float, float]] | None = None,
    blade_rows: list[tuple[float, float, float]] | None = None,
    rho_ref: float = 1.2,
    zone: str = "rotorDisk",
) -> str:
    """``system/fvOptions`` body. ``tipEffect`` is not 1. ``rhoInf`` is omitted."""
    if float(rpm) <= 0.0:
        raise ValueError("rpm stays positive; flip axis, not rpm")
    axis = axis_for_flow(flow_axis)
    profiles = profiles or [(0.0, 0.02, 0.0), (10.0, 0.04, 0.8), (90.0, 1.8, 0.0)]
    # alpha ascending so the lookup table is monotone
    profiles = sorted(profiles, key=lambda row: row[0])
    blade_rows = blade_rows or [(0.2, 0.0, 0.02), (0.8, 0.0, 0.015)]
    prof_lines = "\n".join(f"                ({a:.4g} {cd:.5g} {cl:.5g})" for a, cd, cl in profiles)
    blade_lines = "\n".join(
        f"            (section ({r:.4g} {twist:.4g} {chord:.5g}))" for r, twist, chord in blade_rows
    )
    tip_note = f"// tip radius {float(tip_radius_m):.6g} m is the cell-set radius\n"
    return (
        _HEADER
        + tip_note
        + f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvOptions;
}}

rotorDisk
{{
    type            rotorDiskSource;
    active          true;
    selectionMode   cellZone;
    cellZone        {zone};
    fields          (U);
    rhoRef          {rho_ref:.6g};
    rpm             {float(rpm):.6g};
    nBlades         {int(n_blades)};
    inletFlowType   local;
    geometryMode    specified;
    origin          {_fmt_vec(origin)};
    axis            {_fmt_vec(axis)};
    refDirection    (1 0 0);
    tipEffect       {TIP_EFFECT:.3g};
    trimModel       fixedTrim;
    fixedTrimCoeffs
    {{
        theta0          0;
        theta1c         0;
        theta1s         0;
    }}
    flapCoeffs
    {{
        beta0           0;
        beta1c          0;
        beta2s          0;
    }}
    blade
    {{
        data
        (
{blade_lines}
        );
    }}
    profiles
    {{
        section
        {{
            type    lookup;
            data
            (
{prof_lines}
            );
        }}
    }}
}}
"""
    )


def toposet_text(
    *,
    radius_m: float,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    flow_axis: tuple[float, float, float] = (0.0, 0.0, 1.0),
    thickness_m: float = 0.001,
    zone: str = "rotorDisk",
) -> str:
    """Separate ``topoSetDict.rotorDisk``. Never the MRF ``topoSetDict``."""
    axis = axis_for_flow(flow_axis)
    p1 = origin
    p2 = (
        origin[0] + axis[0] * thickness_m,
        origin[1] + axis[1] * thickness_m,
        origin[2] + axis[2] * thickness_m,
    )
    return (
        _HEADER
        + "\n"
        + f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      topoSetDict.rotorDisk;
}}

actions
(
    {{
        name    {zone}Set;
        type    cellSet;
        action  new;
        source  cylinderToCell;
        sourceInfo
        {{
            p1      {_fmt_vec(p1)};
            p2      {_fmt_vec(p2)};
            radius  {float(radius_m):.6g};
        }}
    }}
    {{
        name    {zone};
        type    cellZoneSet;
        action  new;
        source  setToCellZone;
        sourceInfo
        {{
            set     {zone}Set;
        }}
    }}
);
"""
    )


def write_rotor_disk(
    case_dir: str | Path,
    *,
    rpm: float,
    n_blades: int,
    tip_radius_m: float = 0.06,
    flow_axis: tuple[float, float, float] = (0.0, 0.0, 1.0),
    **kwargs: Any,
) -> dict[str, Path]:
    """Write ``system/fvOptions`` and ``system/topoSetDict.rotorDisk``."""
    case_dir = Path(case_dir)
    system = case_dir / "system"
    system.mkdir(parents=True, exist_ok=True)
    fv_path = system / "fvOptions"
    topo_path = system / "topoSetDict.rotorDisk"
    if topo_path.name == "topoSetDict":
        raise ValueError("refusing to write the MRF topoSetDict")
    fv_path.write_text(
        fv_options_text(
            rpm=rpm,
            n_blades=n_blades,
            flow_axis=flow_axis,
            tip_radius_m=tip_radius_m,
            **{k: v for k, v in kwargs.items() if k in ("origin", "profiles", "blade_rows", "rho_ref", "zone")},
        ),
        encoding="utf-8",
    )
    topo_path.write_text(
        toposet_text(
            radius_m=tip_radius_m,
            flow_axis=flow_axis,
            origin=kwargs.get("origin", (0.0, 0.0, 0.0)),
            zone=kwargs.get("zone", "rotorDisk"),
        ),
        encoding="utf-8",
    )
    mrf = system / "topoSetDict"
    if mrf.is_file() and mrf.read_text(encoding="utf-8").startswith("// UNVERIFIED"):
        raise RuntimeError("MRF topoSetDict was overwritten")
    return {"fvOptions": fv_path, "topoSetDict.rotorDisk": topo_path}
