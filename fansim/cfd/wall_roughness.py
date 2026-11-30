"""Sand-grain wall roughness for OpenFOAM ``nut`` BCs (roadmap §7.6 stage 2).

Default screening stays smooth ``nutkWallFunction``. Opt-in ``wall_ks_mm`` switches the
printed impeller (and optional frame/stator) to ``nutkRoughWallFunction``. The circular
screening casing stays smooth — it is a duct artifact, not an FDM part.
"""

from __future__ import annotations

# ~0.2 mm FDM layer → sand-grain order of magnitude (not a fit to one paper).
FDM_WALL_KS_MM = 0.10
ROUGH_CS = 0.5


def wall_ks_m(wall_ks_mm: float | None) -> float:
    """Non-negative roughness height in metres; ``None`` / ≤0 → smooth (0)."""
    if wall_ks_mm is None:
        return 0.0
    return max(0.0, float(wall_ks_mm) * 1e-3)


def nut_wall_bc(name: str, wall_ks_m: float = 0.0) -> str:
    """One ``0/nut`` boundary patch block (trailing newline)."""
    ks = float(wall_ks_m)
    if ks > 0.0:
        return (
            f"    {name}\n"
            f"    {{\n"
            f"        type            nutkRoughWallFunction;\n"
            f"        Ks              uniform {ks};\n"
            f"        Cs              uniform {ROUGH_CS};\n"
            f"        value           uniform 0;\n"
            f"    }}\n"
        )
    return f"    {name} {{ type nutkWallFunction; value uniform 0; }}\n"

# Keep in sync with manufacturability.print_export.BLADE_PRINT_RULES["layer_height_mm"]
# (do not import that module here — it pulls CadQuery).
DEFAULT_LAYER_HEIGHT_MM = 0.12
# Mid-span up-facing order on a Stock-like rotor (tip ~16°, root ~40°).
DEFAULT_FDM_FACE_ANGLE_DEG = 25.0


def _fdm_profile_stats(layer_mm: float, face_angle_deg: float, n_layers: int = 40, n_pts: int = 4000) -> dict[str, float]:
    """Rounded-staircase filament profile (rectangle + semicircle sides), restated.

    Geometry follows the construction in Buj-Corral et al., *Materials* 12(23):3834
    (2019), CC BY 4.0. Returns heights in the same units as ``layer_mm``.
    """
    import math

    t = float(layer_mm)
    a = math.radians(min(max(float(face_angle_deg), 8.0), 80.0))
    run = t / math.tan(a)
    rad = t / 2.0
    xs: list[float] = []
    zs: list[float] = []
    n_arc, n_flat = 200, 60
    for k in range(int(n_layers)):
        zc = (k + 0.5) * t
        ck = zc / math.tan(a)
        for j in range(n_arc):
            th = -0.5 * math.pi + math.pi * j / (n_arc - 1)
            xs.append(ck + rad - rad * math.cos(th))
            zs.append(zc + rad * math.sin(th))
        for j in range(n_flat):
            xs.append(ck + rad + run * j / (n_flat - 1))
            zs.append(zc + rad)
    # rotate into along-face / face-normal
    ca, sa = math.cos(a), math.sin(a)
    s = [xs[i] * ca + zs[i] * sa for i in range(len(xs))]
    d = [-xs[i] * sa + zs[i] * ca for i in range(len(xs))]
    order = sorted(range(len(s)), key=lambda i: s[i])
    s = [s[i] for i in order]
    d = [d[i] for i in order]
    lo, hi = s[0] + 5.0 * t, s[-1] - 5.0 * t
    if hi <= lo:
        return {"Ra": 0.0, "Rq": 0.0, "Rz": 0.0, "Sk": 0.0, "ks": 0.0}
    ss = [lo + (hi - lo) * i / (n_pts - 1) for i in range(n_pts)]
    dd = []
    j = 0
    for x in ss:
        while j < len(s) - 2 and s[j + 1] < x:
            j += 1
        span = s[j + 1] - s[j] or 1e-12
        dd.append(d[j] + (d[j + 1] - d[j]) * (x - s[j]) / span)
    mean = sum(dd) / len(dd)
    dd = [v - mean for v in dd]
    rq = math.sqrt(sum(v * v for v in dd) / len(dd))
    ra = sum(abs(v) for v in dd) / len(dd)
    sk = (sum(v ** 3 for v in dd) / len(dd) / (rq ** 3)) if rq > 0 else 0.0
    period = t / math.sin(a)
    per = max(int(n_pts * period / (hi - lo)), 2)
    rz_vals = []
    i = 0
    while i + per <= n_pts:
        chunk = dd[i:i + per]
        rz_vals.append(max(chunk) - min(chunk))
        i += per
    rz = sum(rz_vals) / len(rz_vals) if rz_vals else 0.0
    # Flack & Schultz (2010) J. Fluids Eng. 132:041203, Eq. form ks = 4.43 k_rms (1+Sk)^1.37
    # for 3-D irregular roughness with Sk ≥ −1. US government work + ASME redistribution
    # terms; formula restated, paper not vendored.
    ks = 4.43 * rq * (1.0 + max(sk, -1.0)) ** 1.37
    return {"Ra": ra, "Rq": rq, "Rz": rz, "Sk": sk, "ks": ks}


def fdm_ks_mm(layer_height_mm: float, face_angle_deg: float = DEFAULT_FDM_FACE_ANGLE_DEG) -> float:
    """Equivalent sand-grain roughness [mm] from layer height and face angle.

    FDM ridges are 2-D bars, usually more draggy per unit height than 3-D irregular
    roughness, so this ks is not an underestimate of height-equivalent drag. The
    *skin-friction rise* is still an upper bound at fan-chord Reynolds numbers that
    may be laminar (lead #37). Off by default: callers must opt in.

    At the default print-export layer height 0.12 mm and a mid-span face of ~25°,
    the result is about 0.12 mm — same order as the existing FDM_WALL_KS_MM = 0.10
    (that constant is not a fit to one paper and is left unchanged).
    """
    t = float(layer_height_mm)
    if t <= 0.0:
        return 0.0
    return float(_fdm_profile_stats(t, face_angle_deg)["ks"])


def ks_plus(ks_mm: float, u_tau: float, nu: float = 1.5e-5) -> float:
    """Dimensionless sand-grain height Ks+ = Ks u_τ / ν."""
    return (float(ks_mm) * 1e-3) * float(u_tau) / max(float(nu), 1e-18)


def resolve_wall_ks_mm(
    *,
    wall_ks: bool,
    use_layer_ks: bool = False,
    layer_height_mm: float | None = None,
    face_angle_deg: float = DEFAULT_FDM_FACE_ANGLE_DEG,
) -> float | None:
    """Opt-in ks for Assess / Optimize. Defaults preserve today's 0.10 mm stamp.

    ``use_layer_ks`` is off by default. When both ``wall_ks`` and ``use_layer_ks``
    are on, ks comes from ``fdm_ks_mm`` at the print layer height (default 0.12 mm)
    and face angle (default 25°).
    """
    if not wall_ks:
        return None
    if use_layer_ks:
        t = DEFAULT_LAYER_HEIGHT_MM if layer_height_mm is None else float(layer_height_mm)
        return fdm_ks_mm(t, face_angle_deg)
    return FDM_WALL_KS_MM
