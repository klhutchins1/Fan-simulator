"""Bio-inspired blade features, applied as perturbations to airfoil sections.

Each feature modulates the chordwise (a) and thickness (b) coordinates of a section as a
function of spanwise position ``r_frac`` and chordwise fraction ``x`` (0 = leading edge,
1 = trailing edge). They are deliberately implemented as smooth deformations of the loft --
not boolean cuts -- so the resulting solid stays watertight and meshable.

  * tubercles  -- humpback-whale leading-edge undulation (delays stall; can cut noise)
  * serrations -- owl-wing sawtooth trailing edge (broadband noise reduction)
  * dimples    -- golf-ball-style surface depressions (trip the boundary layer)

References: Miklosovic 2004 (tubercles), Howe 1991 (TE serrations), plus the fan-specific
studies in docs/bibliography.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

TWO_PI = 2.0 * np.pi


@dataclass
class Features:
    """Feature-layer parameters. All amplitudes 0 => feature off (base blade)."""

    tubercle_amp: float = 0.0      # leading-edge undulation, fraction of chord
    tubercle_waves: int = 0        # number of undulations along the span
    serration_amp: float = 0.0     # trailing-edge sawtooth depth, fraction of chord
    serration_waves: int = 0       # number of serrations along the span
    dimple_amp: float = 0.0        # depression depth, fraction of local thickness
    dimple_rows: int = 0           # dimples along the chord
    dimple_cols: int = 0           # dimples along the span
    # Optional Gurney flap (trailing-edge pressure-side lip). All defaults keep the
    # feature off so existing Feature() / catalog rows are unchanged (lead #77).
    gurney_h_frac: float = 0.0     # lip height as a fraction of local chord; 0 = off
    gurney_r_from: float = 0.5     # span start (0 = hub); default outer half-span
    gurney_r_to: float = 1.0       # span end (1 = tip)
    gurney_eta: float = 0.5        # Traub low-Re effectiveness; uncalibrated at PC-fan Re

    @property
    def active(self) -> bool:
        return bool(
            (self.tubercle_amp > 0 and self.tubercle_waves > 0)
            or (self.serration_amp > 0 and self.serration_waves > 0)
            or (self.dimple_amp > 0 and self.dimple_rows > 0 and self.dimple_cols > 0)
            or (self.gurney_h_frac > 0)
        )

    # Loft resolution per feature wave. Kept modest (~6/wave) so featured geometry stays
    # light enough to generate and mesh quickly; capped so the search can't explode it.
    SECTIONS_PER_WAVE = 6
    MAX_SPAN_SECTIONS = 72

    def required_span_sections(self, base: int) -> int:
        """Spanwise loft resolution needed to resolve the active features."""
        waves = max(self.tubercle_waves, self.serration_waves, self.dimple_cols)
        need = base if waves == 0 else max(base, self.SECTIONS_PER_WAVE * waves + 1)
        return min(need, self.MAX_SPAN_SECTIONS)

    def required_chord_points(self, base: int) -> int:
        if self.dimple_rows > 0:
            return min(max(base, 6 * self.dimple_rows), 96)
        return base


def _sawtooth(phase: np.ndarray | float) -> np.ndarray | float:
    """Triangular wave in [-1, 1] with unit period (symmetric serration teeth)."""
    frac = np.asarray(phase) % 1.0
    return 2.0 * np.abs(2.0 * (frac - np.floor(frac + 0.5))) - 1.0


def apply_features(
    x: np.ndarray,
    a: np.ndarray,
    b: np.ndarray,
    r_frac: float,
    chord: float,
    feat: Features,
    *,
    yc_mm: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (a, b) modified in place-safe fashion for the active features.

    ``a`` is chordwise distance from mid-chord (LE negative, TE positive); ``b`` is
    thickness-wise distance. ``x`` is the chord fraction of each point (0=LE, 1=TE).
    When ``yc_mm`` (meanline height in mm) is provided, dimples scale thickness strictly
    about the camber line so the section camber is preserved (#116).
    """
    a = a.copy()
    b = b.copy()

    if feat.tubercle_amp > 0 and feat.tubercle_waves > 0:
        # Undulate the leading edge; effect ramps from full at LE (x=0) to 0 at mid-chord.
        ramp_le = np.clip((0.5 - x) / 0.5, 0.0, 1.0)
        delta = feat.tubercle_amp * chord * np.cos(TWO_PI * feat.tubercle_waves * r_frac)
        a = a - delta * ramp_le  # negative a = forward (leading edge)

    if feat.serration_amp > 0 and feat.serration_waves > 0:
        # Sawtooth the trailing edge; effect ramps from 0 at mid-chord to full at TE (x=1).
        ramp_te = np.clip((x - 0.5) / 0.5, 0.0, 1.0)
        delta = feat.serration_amp * chord * _sawtooth(feat.serration_waves * r_frac)
        a = a + delta * ramp_te

    if feat.dimple_amp > 0 and feat.dimple_rows > 0 and feat.dimple_cols > 0:
        # Grid of smooth depressions: thin the section locally (dents both surfaces inward).
        along_chord = 0.5 + 0.5 * np.cos(TWO_PI * feat.dimple_rows * x)
        along_span = 0.5 + 0.5 * np.cos(TWO_PI * feat.dimple_cols * r_frac)
        factor = np.clip(1.0 - feat.dimple_amp * along_chord * along_span, 0.2, 1.0)
        if yc_mm is not None:
            yc = np.asarray(yc_mm, dtype=float)
            b = yc + (b - yc) * factor  # keep thickness safely positive about camber line
        else:
            b = b * factor  # keep thickness safely positive

    if feat.gurney_h_frac > 0:
        # Short pressure-side lip at the trailing edge (Gurney flap). In the
        # airfoil frame, b > 0 is the upper / suction surface and b < 0 is the
        # lower / pressure surface. The bump is a loft, so the solid stays watertight.
        lo = max(0.0, min(1.0, float(feat.gurney_r_from)))
        hi = max(0.0, min(1.0, float(feat.gurney_r_to)))
        if lo > hi:
            lo, hi = hi, lo
        if lo - 1e-12 <= r_frac <= hi + 1e-12:
            t_frac = 0.02
            w = np.clip((x - (1.0 - t_frac)) / t_frac, 0.0, 1.0)
            h = float(feat.gurney_h_frac) * float(chord)
            pressure = b <= 0.0
            b = np.where(pressure, b - h * w, b)

    return a, b


# --- spliced features_from_flat (recovery) ---
FEATURE_FLAT_KEYS = ("tubercle_amp", "tubercle_waves", "serration_amp",
                     "serration_waves", "dimple_amp", "dimple_rows", "dimple_cols",
                     "gurney_h_frac", "gurney_r_from", "gurney_r_to", "gurney_eta")


def features_from_flat(flat: dict | None) -> Features:
    """Rebuild ``Features`` from a merged flat/params dict (missing keys → defaults).

    Catalog rows, assess JSON, and cockpit save dicts often stash tubercle/serration/dimple
    fields alongside geometry. Fit/measure must use the same layer Preview/Assess build with.
    """
    if not flat:
        return Features()
    kw: dict = {}
    for name in FEATURE_FLAT_KEYS:
        if name not in flat or flat[name] is None:
            continue
        raw = flat[name]
        try:
            kw[name] = int(raw) if name.endswith(("_waves", "_rows", "_cols")) else float(raw)
        except (TypeError, ValueError):
            continue
    return Features(**kw)
