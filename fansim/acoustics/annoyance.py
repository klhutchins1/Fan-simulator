"""PC-fan psychoacoustic annoyance helpers (lead #73).

Reimplemented with credit, no paper code/data/text copied. Formula and band
limits after Cerkovnik, Murovec, Novaković & Prezelj, Applied Acoustics 237
(2025) 110749, doi:10.1016/j.apacoust.2025.110749, CC BY 4.0 (Crossref VOR
and PDF footer checked 2026-11-27).

HFREQ is the sum of Zwicker Bark-band SPL from 15 Bark to 24 Bark
(~2700–15500 Hz, Eq. 6). The published score (Eq. 7) is printed with
all-negative signs, while the paper's prose says a lower value is pleasant
and a higher value is annoying — those two statements cannot both be
true as written, because raising sharpness / HFREQ / tonality / roughness
makes the printed value *more negative*. This module therefore exposes:

* ``pa_hfreq_printed`` — Eq. 7 as printed;
* ``pa_hfreq_rank`` — the same magnitudes with "higher = more annoying"
  (the sign convention implied by the results section).

The absolute scale is uncalibrated (Aures metrics in NI LabVIEW; MoSQITo
will not match 1:1). Use the rank score only, and only on a spectrum that
actually contains the 2.7–15.5 kHz band. fansim's default FW-H / DES path
low-passes at 2500 Hz, so that band is missing unless a >2.5 kHz estimate
(lead #3 BPM, or a recording / auralization) is supplied.

Zwicker critical-band edges are the standard public table (Zwicker 1961),
not taken from the paper.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

import numpy as np

# Zwicker 24-band edges [Hz], 25 values. Band k (0-based) is edges[k]..edges[k+1].
# HFREQ uses bands whose lower edge is 2700 Hz through the last band ending at 15500 Hz
# (9 bands; the interval 15–24 Bark).
ZWICKER_BARK_EDGES_HZ = np.array(
    [20, 100, 200, 300, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000,
     2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500, 12000, 15500],
    dtype=float,
)

HFREQ_FMIN_HZ = 2700.0
HFREQ_FMAX_HZ = 15500.0
# bands 2–7 Bark as an interval: lower edge 200 Hz through the band ending at 770 Hz
# (indices 2:7 on this table — same convention as the #73 scout proto).
LFREQ_FMIN_HZ = 200.0
LFREQ_FMAX_HZ = 770.0

# Default fansim FW-H / DES low-pass (acoustics/fwh.py, farfield.py, cfd/des_fwh.py).
FWH_DEFAULT_CUTOFF_HZ = 2500.0

PREF_PA = 20e-6

# Eq. 7 magnitudes (Cerkovnik et al. 2025). See module docstring for signs.
W_SHARPNESS = 1.0
W_HFREQ = 0.03
W_TONALITY = 0.7
W_ROUGHNESS = 18.0


def _band_index_range(fmin: float, fmax: float) -> slice:
    edges = ZWICKER_BARK_EDGES_HZ
    # inclusive of the band that starts at fmin and the band that ends at fmax
    starts = np.where(np.isclose(edges[:-1], fmin))[0]
    ends = np.where(np.isclose(edges[1:], fmax))[0]
    if len(starts) != 1 or len(ends) != 1:
        raise ValueError(f"no unique Bark interval {fmin}–{fmax} Hz")
    return slice(int(starts[0]), int(ends[0]) + 1)


HFREQ_BANDS = _band_index_range(HFREQ_FMIN_HZ, HFREQ_FMAX_HZ)
LFREQ_BANDS = _band_index_range(LFREQ_FMIN_HZ, LFREQ_FMAX_HZ)


def bark_band_spl(
    freq_hz: np.ndarray,
    psd_pa2_hz: np.ndarray,
    *,
    cutoff_hz: float | None = None,
    floor_db: float = 0.0,
) -> np.ndarray:
    """One SPL [dB] per Zwicker band from a one-sided PSD [Pa^2/Hz] on a uniform grid.

    Bands whose energy is below ``floor_db`` are clipped to ``floor_db`` so a
    silent bin does not contribute a large negative dB to the paper's dB-sum.
    """
    f = np.asarray(freq_hz, dtype=float)
    psd = np.asarray(psd_pa2_hz, dtype=float)
    if f.ndim != 1 or psd.shape != f.shape or len(f) < 2:
        raise ValueError("freq_hz and psd_pa2_hz must be 1-D and the same length")
    df = float(f[1] - f[0])
    if cutoff_hz is not None:
        psd = np.where(f <= float(cutoff_hz), psd, 0.0)
    out: np.ndarray = np.empty(len(ZWICKER_BARK_EDGES_HZ) - 1, dtype=float)
    for i, (lo, hi) in enumerate(pairwise(ZWICKER_BARK_EDGES_HZ)):
        m = (f >= lo) & (f < hi)
        energy = float(psd[m].sum() * df)
        spl = 10.0 * np.log10(max(energy, 1e-30) / PREF_PA**2)
        out[i] = max(spl, floor_db)
    return out


def hfreq(band_spl: np.ndarray) -> float:
    """Sum of Bark-band SPL in 15–24 Bark (~2.7–15.5 kHz). Paper Eq. 6 (dB-sum)."""
    return float(np.asarray(band_spl, dtype=float)[HFREQ_BANDS].sum())


def lfreq(band_spl: np.ndarray) -> float:
    """Sum of Bark-band SPL in 2–7 Bark. Paper Eq. 5 (dB-sum)."""
    return float(np.asarray(band_spl, dtype=float)[LFREQ_BANDS].sum())


def pa_hfreq_printed(sharpness: float, hfreq_value: float, tonality: float, roughness: float) -> float:
    """Eq. 7 as printed: −1·S − 0.03·HFREQ − 0.7·T − 18·R."""
    return (
        -W_SHARPNESS * float(sharpness)
        - W_HFREQ * float(hfreq_value)
        - W_TONALITY * float(tonality)
        - W_ROUGHNESS * float(roughness)
    )


def pa_hfreq_rank(sharpness: float, hfreq_value: float, tonality: float, roughness: float) -> float:
    """Same magnitudes as Eq. 7, higher = more annoying (rank only, uncalibrated)."""
    return -pa_hfreq_printed(sharpness, hfreq_value, tonality, roughness)


@dataclass(frozen=True)
class HighBandReport:
    status: str  # "ok" | "truncated" | "missing"
    warning: str | None
    f_max_hz: float | None
    cutoff_hz: float | None
    n_hfreq_bands: int = 9
    n_hfreq_bands_fully_above_cutoff: int | None = None


def high_band_report(
    *,
    f_max_hz: float | None = None,
    cutoff_hz: float | None = None,
) -> HighBandReport:
    """Flag when the 2.7–15.5 kHz HFREQ band is missing or cut off."""
    cap = None
    if f_max_hz is not None and cutoff_hz is not None:
        cap = min(float(f_max_hz), float(cutoff_hz))
    elif f_max_hz is not None:
        cap = float(f_max_hz)
    elif cutoff_hz is not None:
        cap = float(cutoff_hz)

    n_above = None
    if cutoff_hz is not None:
        lo = ZWICKER_BARK_EDGES_HZ[:-1][HFREQ_BANDS]
        n_above = int((lo >= float(cutoff_hz)).sum())

    if cap is None:
        return HighBandReport("ok", None, f_max_hz, cutoff_hz, 9, n_above)
    if cap < HFREQ_FMIN_HZ:
        msg = (
            f"HFREQ band (~{HFREQ_FMIN_HZ:.0f}–{HFREQ_FMAX_HZ:.0f} Hz) is missing: "
            f"spectrum/cutoff ends at {cap:.0f} Hz. Default fansim FW-H/DES is "
            f"{FWH_DEFAULT_CUTOFF_HZ:.0f} Hz, so this score cannot see the "
            "band PC-fan listeners rate as most annoying (Cerkovnik et al. 2025). "
            "Needs a >2.5 kHz estimate (lead #3 BPM, or a recording)."
        )
        return HighBandReport("missing", msg, f_max_hz, cutoff_hz, 9, n_above)
    if cap < HFREQ_FMAX_HZ:
        msg = (
            f"HFREQ band (~{HFREQ_FMIN_HZ:.0f}–{HFREQ_FMAX_HZ:.0f} Hz) is truncated: "
            f"spectrum/cutoff ends at {cap:.0f} Hz. Rank is not comparable to a full-band score."
        )
        return HighBandReport("truncated", msg, f_max_hz, cutoff_hz, 9, n_above)
    return HighBandReport("ok", None, f_max_hz, cutoff_hz, 9, n_above)


@dataclass(frozen=True)
class AnnoyanceScore:
    lfreq: float
    hfreq: float
    pa_printed: float
    pa_rank: float
    high_band: HighBandReport
    sharpness: float
    tonality: float
    roughness: float

    @property
    def warning(self) -> str | None:
        return self.high_band.warning


def score_spectrum(
    freq_hz: np.ndarray,
    psd_pa2_hz: np.ndarray,
    *,
    sharpness: float,
    tonality: float,
    roughness: float,
    cutoff_hz: float | None = None,
) -> AnnoyanceScore:
    """HFREQ/LFREQ from a PSD plus a rank PA from supplied sharpness/tonality/roughness.

    Sharpness, tonality and roughness are *inputs* (Aures-type in the paper).
    This function does not compute them (MoSQITo / lead #2 is a follow-up).
    """
    f = np.asarray(freq_hz, dtype=float)
    bands = bark_band_spl(f, psd_pa2_hz, cutoff_hz=cutoff_hz)
    hf = hfreq(bands)
    lf = lfreq(bands)
    f_max = float(f[-1])
    report = high_band_report(f_max_hz=f_max, cutoff_hz=cutoff_hz)
    return AnnoyanceScore(
        lfreq=lf,
        hfreq=hf,
        pa_printed=pa_hfreq_printed(sharpness, hf, tonality, roughness),
        pa_rank=pa_hfreq_rank(sharpness, hf, tonality, roughness),
        high_band=report,
        sharpness=float(sharpness),
        tonality=float(tonality),
        roughness=float(roughness),
    )
