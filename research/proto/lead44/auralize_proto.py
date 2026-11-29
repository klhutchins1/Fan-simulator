#!/usr/bin/env python3
"""Relative A/B WAV synthesizer: BPF + harmonics + uneven sidebands + 1/3-octave noise.

Method inspired by Aumann et al. 2015, NTRS 20160006430 (Public Use Permitted).
Our own numpy/scipy implementation; no NAF code is vendored.
Results are RELATIVE A/B only, not calibrated loudness.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    "/workspace/fansim/research_leads3941_work/stubs",
    "/workspace/fansim/repo-leads3941",
]
from fansim.acoustics.tonal import blade_passing_modes
from fansim.structural.balance import equal_spacing
from scripts.design_uneven_spacing import search as design_search

SR = 44100
DUR_S = 2.5
RPM = 2000.0
# Relative mix: tones vs broadband. Not a calibrated level.
TONE_GAIN = 0.18
NOISE_GAIN = 0.08


def third_octave_centers(fmin=50.0, fmax=8000.0):
    # IEC preferred mid-band frequencies, generated as 1000 * 2^{k/3}
    k0 = int(math.floor(3 * math.log2(fmin / 1000.0)))
    k1 = int(math.ceil(3 * math.log2(fmax / 1000.0)))
    return [1000.0 * 2 ** (k / 3.0) for k in range(k0, k1 + 1)]


def shaped_noise(n, sr, rng):
    """White noise filtered into 1/3-octave bands with a gentle falling envelope.

    Band levels are a simple relative prescription (not a NASA/NAF spectrum and
    not a calibrated BPM model): roughly flat below 400 Hz, then about -3 dB /
    1/3-octave. For A/B listening only.
    """
    x = rng.standard_normal(n).astype(np.float64)
    # very slight DC-block
    ny = sr / 2.0
    centers = third_octave_centers(80.0, 8000.0)
    acc = np.zeros(n, dtype=np.float64)
    for fc in centers:
        lo = fc / 2 ** (1 / 6)
        hi = fc * 2 ** (1 / 6)
        if lo <= 20 or hi >= ny - 1:
            continue
        # relative band weight
        if fc <= 400:
            w_db = 0.0
        else:
            # -3 dB per 1/3-octave above 400 Hz
            steps = 3 * math.log2(fc / 400.0)
            w_db = -3.0 * steps
        w = 10 ** (w_db / 20.0)
        sos = butter(2, [lo / ny, hi / ny], btype="band", output="sos")
        acc += w * sosfilt(sos, x)
    # normalize noise to unit rms before mix
    rms = float(np.sqrt(np.mean(acc * acc))) or 1.0
    return acc / rms


def tone_track(n, sr, angles, rpm, n_blades):
    t = np.arange(n) / sr
    shaft_hz = rpm / 60.0
    m, amp = blade_passing_modes(angles, m_max=4 * n_blades)
    # normalize so equal-spacing BPF has amplitude 1
    a = amp / float(n_blades)
    sig = np.zeros(n, dtype=np.float64)
    used = []
    for mi, ai in zip(m, a):
        if ai < 0.02:  # drop tiny sidebands
            continue
        f = float(mi) * shaft_hz
        if f >= sr / 2 * 0.9:
            continue
        sig += float(ai) * np.sin(2 * math.pi * f * t)
        used.append({"m": int(mi), "hz": f, "amp_norm": float(ai)})
    return sig, used


def fade(sig, sr, ms=20):
    n = int(sr * ms / 1000)
    if n < 2 or n * 2 >= len(sig):
        return sig
    w = np.linspace(0, 1, n)
    sig = sig.copy()
    sig[:n] *= w
    sig[-n:] *= w[::-1]
    return sig


def write_wav(path, sig, sr=SR):
    # peak-normalize to 0.5 FS so A and B are equally loud at the peak
    peak = float(np.max(np.abs(sig))) or 1.0
    y = 0.5 * sig / peak
    wavfile.write(path, sr, np.int16(np.clip(y, -1, 1) * 32767))
    return {"path": str(path), "n": int(len(y)), "peak_norm": 0.5, "sr": sr}


def main():
    t0 = time.perf_counter()
    rng = np.random.default_rng(0)
    n = int(SR * DUR_S)
    noise = shaped_noise(n, SR, rng)

    # Stock equal 9-blade; uneven = design-script 7-blade min-gap 30 seed 0
    spreads = np.linspace(0.15, 0.9, 16)
    best = design_search(7, 400, spreads, 0, min_gap_deg=30.0)
    ang_eq = equal_spacing(9)
    ang_un = best["angles"]

    tones_eq, used_eq = tone_track(n, SR, ang_eq, RPM, 9)
    tones_un, used_un = tone_track(n, SR, ang_un, RPM, 7)
    # same noise realization under both, so the A/B difference is the tones
    sig_eq = fade(TONE_GAIN * tones_eq + NOISE_GAIN * noise, SR)
    sig_un = fade(TONE_GAIN * tones_un + NOISE_GAIN * noise, SR)

    p_eq = HERE / "stock_equal_9blade_2000rpm.wav"
    p_un = HERE / "uneven_7blade_2000rpm.wav"
    meta_eq = write_wav(p_eq, sig_eq)
    meta_un = write_wav(p_un, sig_un)

    out = {
        "licence": "Method from Aumann et al. 2015 NTRS 20160006430, Public Use Permitted. Own numpy/scipy implementation. NAF code not vendored.",
        "relative_ab_only": True,
        "rpm": RPM,
        "duration_s": DUR_S,
        "sr": SR,
        "stock": {"n_blades": 9, "spacing": "equal", "tones": used_eq, "wav": Path(p_eq).name,
                  "bpf_hz": 9 * RPM / 60.0},
        "uneven": {"n_blades": 7, "spacing": "design_script min_gap 30 seed 0",
                   "spread": best["spread"], "tones": used_un, "wav": Path(p_un).name,
                   "bpf_hz": 7 * RPM / 60.0,
                   "angles_deg": np.round(np.degrees(np.sort(ang_un)), 1).tolist()},
        "wav_eq": meta_eq,
        "wav_un": meta_un,
        "elapsed_s": time.perf_counter() - t0,
    }
    (HERE / "out.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "wavs": [Path(p_eq).name, Path(p_un).name],
        "n_tones_eq": len(used_eq), "n_tones_un": len(used_un),
        "bpf_eq": 9 * RPM / 60, "bpf_un": 7 * RPM / 60,
        "first_tones_eq": used_eq[:4], "first_tones_un": used_un[:8],
        "elapsed_s": out["elapsed_s"],
    }, indent=2))


if __name__ == "__main__":
    main()
