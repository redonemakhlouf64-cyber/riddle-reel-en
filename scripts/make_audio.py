"""Synthesize original background music + SFX and mix with the narration.

Everything here is generated from scratch with numpy (no samples, no source
audio from the reference Reel), so the soundtrack is 100% original and
legally safe.

Usage:
    python scripts/make_audio.py [--dur 59.4]

Inputs : narration/narration_full.wav  (from make_narration.py)
Outputs: audio/music.wav, audio/sfx.wav, audio/narration_track.wav, audio/mix_final.wav,
         audio/mix_final.mp3, audio/audio_report.json
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config  # noqa: E402

SR = 48000
AUDIO_DIR = config.ROOT / "audio"


# ---------------------------------------------------------------------------
# wav helpers
# ---------------------------------------------------------------------------
def read_wav(path: Path) -> np.ndarray:
    """Return float32 array shape (channels, n) for 16-bit PCM wav."""
    with wave.open(str(path), "rb") as w:
        ch = w.getnchannels()
        sr = w.getframerate()
        sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sr != SR:
        raise RuntimeError(f"{path}: expected {SR} Hz, got {sr}")
    if sw != 2:
        raise RuntimeError(f"{path}: expected 16-bit PCM")
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    return a.reshape(-1, ch).T.copy()


def write_wav(path: Path, buf: np.ndarray):
    """buf: float array shape (channels, n) or (n,)."""
    if buf.ndim == 1:
        buf = buf[None, :]
    buf = np.clip(buf, -1.0, 1.0)
    pcm = (buf.T * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(buf.shape[0])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def db(x: float) -> float:
    return 20.0 * math.log10(max(1e-12, x))


def rms(buf: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(buf, dtype=np.float64))))


def pan_gains(pan: float):
    p = max(-1.0, min(1.0, pan))
    a = (p + 1.0) * math.pi / 4.0
    return math.cos(a), math.sin(a)


def add_mono(buf: np.ndarray, t0: float, sig: np.ndarray, gain=1.0, pan=0.0):
    if len(sig) == 0:
        return
    start = int(round(t0 * SR))
    if start >= buf.shape[1]:
        return
    if start < 0:
        sig = sig[-start:]
        start = 0
    n = min(len(sig), buf.shape[1] - start)
    if n <= 0:
        return
    gl, gr = pan_gains(pan)
    buf[0, start:start + n] += (sig[:n] * gain * gl).astype(np.float32)
    buf[1, start:start + n] += (sig[:n] * gain * gr).astype(np.float32)


def fade(sig: np.ndarray, fin=0.005, fout=0.02) -> np.ndarray:
    n = len(sig)
    a = int(min(n // 2, fin * SR))
    b = int(min(n // 2, fout * SR))
    if a > 0:
        sig[:a] = sig[:a] * np.linspace(0, 1, a, dtype=np.float32)
    if b > 0:
        sig[-b:] = sig[-b:] * np.linspace(1, 0, b, dtype=np.float32)
    return sig


# ---------------------------------------------------------------------------
# Instruments (all synthesized)
# ---------------------------------------------------------------------------
def pluck(freq: float, dur: float = 1.1, decay: float = 0.24, seed: int = 0, bright=1.0) -> np.ndarray:
    """Oud / qanun-like plucked string: inharmonic-ish partial stack with fast decay."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    sig = np.zeros(n, dtype=np.float32)
    amps = [1.0, 0.52 * bright, 0.30 * bright, 0.16 * bright, 0.09 * bright, 0.05 * bright]
    ratios = [1.0, 2.002, 3.006, 4.012, 5.02, 6.03]
    for h, (a, r) in enumerate(zip(amps, ratios)):
        d = decay / (1.0 + 0.55 * h)
        env = np.exp(-t / d)
        ph = rng.uniform(0, 2 * math.pi)
        sig += a * env * np.sin(2 * math.pi * freq * r * t + ph).astype(np.float32)
    # second detuned string for shimmer
    sig += 0.35 * np.exp(-t / (decay * 0.9)) * np.sin(2 * math.pi * freq * 1.003 * t + 0.7).astype(np.float32) * bright
    # body resonance around 220 Hz + attack click
    sig += 0.18 * np.exp(-t / 0.09) * np.sin(2 * math.pi * 220.0 * t).astype(np.float32)
    att = 1.0 - np.exp(-t / 0.0035)
    click = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t / 0.004) * 0.12
    sig = sig * att + click
    sig = fade(sig, 0.001, 0.06)
    peak = float(np.max(np.abs(sig))) or 1.0
    return (sig / peak).astype(np.float32)


def bass_note(freq: float, dur: float = 0.9) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1 - np.exp(-t / 0.012)) * np.exp(-t / 0.32)
    sig = (np.sin(2 * math.pi * freq * t) + 0.35 * np.sin(2 * math.pi * freq * 2 * t + 0.3) +
           0.12 * np.sin(2 * math.pi * freq * 3 * t + 0.9)) * env
    return fade(sig.astype(np.float32), 0.002, 0.05)


def pad_chord(freqs, dur: float, attack=0.6, release=0.8) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.ones(n, dtype=np.float32)
    a = int(min(n // 2, attack * SR))
    r = int(min(n // 2, release * SR))
    env[:a] = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, a, dtype=np.float32))
    env[-r:] = 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, r, dtype=np.float32))
    sig = np.zeros(n, dtype=np.float32)
    for i, f in enumerate(freqs):
        lfo = 1.0 + 0.12 * np.sin(2 * math.pi * (0.17 + 0.05 * i) * t + i)
        for det in (-0.003, 0.003):
            sig += (np.sin(2 * math.pi * f * (1 + det) * t + i * 1.3) * lfo / (1.0 + 0.35 * i)).astype(np.float32)
    sig *= env
    peak = float(np.max(np.abs(sig))) or 1.0
    return (sig / peak).astype(np.float32)


def dum(strength=1.0) -> np.ndarray:
    n = int(0.34 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = 46.0 + 78.0 * np.exp(-t / 0.028)
    ph = 2 * math.pi * np.cumsum(f) / SR
    env = np.exp(-t / 0.095) * (1 - np.exp(-t / 0.002))
    rng = np.random.default_rng(11)
    click = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t / 0.006) * 0.10
    sig = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env + click
    return fade((sig * strength).astype(np.float32), 0.001, 0.04)


def tek(seed=3) -> np.ndarray:
    n = int(0.16 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n).astype(np.float32)
    # crude band-pass: difference (high-pass) then moving-average low-pass
    hp = np.diff(noise, prepend=0.0)
    k = 4
    lp = np.convolve(hp, np.ones(k, dtype=np.float32) / k, mode="same")
    body = (0.55 * np.sin(2 * math.pi * 720 * t) + 0.35 * np.sin(2 * math.pi * 1480 * t + 0.4) +
            0.22 * np.sin(2 * math.pi * 2380 * t + 0.9))
    env = np.exp(-t / 0.032) * (1 - np.exp(-t / 0.0015))
    sig = 0.55 * lp * np.exp(-t / 0.022) + 0.5 * body * env
    return fade(sig.astype(np.float32), 0.001, 0.02)


def shaker(seed=5) -> np.ndarray:
    n = int(0.075 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n).astype(np.float32)
    hp = np.diff(noise, prepend=0.0)
    hp = np.diff(hp, prepend=0.0)
    env = np.exp(-t / 0.014) * (1 - np.exp(-t / 0.002))
    return (hp * env * 0.5).astype(np.float32)


# ---------------------------------------------------------------------------
# Original background music
# ---------------------------------------------------------------------------
def build_music(total_n: int) -> np.ndarray:
    rng = np.random.default_rng(20261215)
    out = np.zeros((2, total_n), dtype=np.float32)
    bpm = 102.0
    beat = 60.0 / bpm
    bar = 4 * beat
    step = beat / 2.0  # eighth note
    n_bars = int(math.ceil(total_n / SR / bar)) + 1

    # D Phrygian-dominant / Hijaz-flavoured scale (D Eb F# G A Bb C D)
    intervals = [0, 1, 4, 5, 7, 8, 10, 12]
    D4 = 293.66
    def deg_freq(d, octave=0):
        return D4 * (2.0 ** ((intervals[d % len(intervals)] + 12 * octave) / 12.0))

    roots = [73.42, 73.42, 65.41, 58.27, 73.42, 73.42, 49.00, 55.00]  # D D C Bb D D G A
    motifs = [
        [0, 2, 4, 2, 3, 4, 2, None],
        [4, 3, 2, 4, 5, 4, 2, 0],
        [0, None, 2, 3, 4, None, 2, 0],
        [4, 5, 4, 3, 2, 3, 4, None],
        [0, 2, 4, 5, 4, 2, 3, 2],
        [2, 3, 4, None, 5, 4, 2, 0],
        [0, 4, 2, 3, 4, 5, 4, None],
        [2, 0, 2, 3, 4, 2, 0, None],
    ]
    phrase_order = [0, 1, 2, 3, 4, 5, 6, 7]
    perc_dum = dum(1.0)
    perc_tek_a = tek(3)
    perc_tek_b = tek(8)
    perc_sh_a = shaker(5)
    perc_sh_b = shaker(9)

    for bi in range(n_bars):
        t_bar = bi * bar
        if t_bar >= total_n / SR:
            break
        root = roots[bi % len(roots)]
        mi = phrase_order[(bi // 1) % len(phrase_order)]
        motif = motifs[mi]
        # section dynamics: gentle lift after intro, tiny drop in the question, calm final bar
        if bi == 0:
            dyn = 0.78
        elif 18 <= bi <= 21:
            dyn = 0.88
        elif bi >= n_bars - 2:
            dyn = 0.72
        else:
            dyn = 1.0
        # --- bass ---
        for bb, off, vel in ((0, 0.0, 1.0), (2, 0.0, 0.72), (3, beat * 0.5, 0.55)):
            sig = bass_note(root, dur=beat * 1.15)
            add_mono(out, t_bar + bb * beat + off, sig, gain=0.20 * vel * dyn, pan=0.0)
        # --- pad chord (2 bars long, every 2 bars) ---
        if bi % 2 == 0:
            third = deg_freq(2 if bi % 8 in (0, 1, 4, 5) else 3) / 2.0
            padf = [root * 2.0, root * 2.0 * 1.5, third * 2.0, root * 4.0]
            p = pad_chord(padf, dur=bar * 2.05, attack=0.9, release=1.1)
            add_mono(out, t_bar, p, gain=0.045 * dyn, pan=0.0)
        # --- plucked melody ---
        for si, deg in enumerate(motif):
            if deg is None:
                continue
            # occasional octave sparkle on the first note of the bar
            octv = 0
            if si == 0 and (bi % 8) in (4, 5):
                octv = 0
            f = deg_freq(deg, octv)
            sig = pluck(f, dur=1.15, decay=0.26, seed=int(rng.integers(1, 10_000)), bright=0.9)
            ts = t_bar + si * step
            # slight humanization
            ts += float(rng.normal(0, 0.004))
            pan = -0.28 if si % 2 == 0 else 0.28
            vel = (0.23 if si in (0, 4) else 0.175) * dyn * float(rng.uniform(0.92, 1.06))
            add_mono(out, ts, sig, gain=vel, pan=pan)
            # soft echo (dotted eighth) panned opposite
            add_mono(out, ts + step * 1.5, sig, gain=vel * 0.20, pan=-pan)
            add_mono(out, ts + step * 3.0, sig, gain=vel * 0.08, pan=pan)
        # --- percussion ---
        if bi >= 1 and bi < n_bars - 1:
            for bb, vel in ((0, 1.0), (2, 0.85)):
                add_mono(out, t_bar + bb * beat, perc_dum, gain=0.32 * vel * dyn, pan=0.0)
            if bi % 4 == 3:
                # little dum pickup
                add_mono(out, t_bar + 3.5 * beat, perc_dum, gain=0.20 * dyn, pan=0.0)
            for bb, vel in ((1, 0.9), (3, 1.0)):
                tk = perc_tek_a if bb == 1 else perc_tek_b
                add_mono(out, t_bar + bb * beat, tk, gain=0.125 * vel * dyn, pan=-0.18 if bb == 1 else 0.22)
            for si in range(8):
                if si % 2 == 1:
                    sh = perc_sh_a if (si // 2) % 2 == 0 else perc_sh_b
                    vel = 0.8 + 0.2 * (si == 7)
                    add_mono(out, t_bar + si * step, sh, gain=0.075 * vel * dyn, pan=0.32)

    # global fades
    t_all = np.arange(total_n, dtype=np.float32) / SR
    env_in = np.clip(t_all / 0.45, 0, 1)
    env_out = np.clip((total_n / SR - t_all) / 1.6, 0, 1)
    env = (0.5 - 0.5 * np.cos(math.pi * env_in)) * (0.5 - 0.5 * np.cos(math.pi * env_out))
    out *= env[None, :]
    r = rms(out)
    out *= 0.155 / max(1e-6, r)  # target music RMS around -16 dBFS before ducking
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# SFX
# ---------------------------------------------------------------------------
def whoosh(dur=0.38, f0=900.0, f1=250.0, seed=0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n).astype(np.float32)
    # time-varying one-pole low-pass via simple block smoothing approximation
    env = np.sin(math.pi * np.clip(t / dur, 0, 1)) ** 1.6
    # combine low-passed noise with swept sine for a soft "air move"
    k = 24
    kernel = np.hanning(k).astype(np.float32)
    smooth = np.convolve(noise, kernel / kernel.sum(), mode="same")
    sweep_f = f0 + (f1 - f0) * (t / dur)
    sweep = np.sin(2 * math.pi * np.cumsum(sweep_f) / SR) * 0.35
    sig = (smooth * 1.4 + 0.12 * noise + sweep * 0.4) * env
    return (sig * 0.5).astype(np.float32)


def click_tone(f=1400.0, dur=0.09, body=1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t / 0.024)
    sig = (np.sin(2 * math.pi * f * t) + 0.4 * np.sin(2 * math.pi * f * 1.5 * t)) * env
    rng = np.random.default_rng(int(f) % 997)
    tick = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t / 0.003) * 0.5
    return fade((sig * 0.5 + tick * 0.4) * body, 0.001, 0.01)


def beep(f=880.0, dur=0.14) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.minimum(1, t / 0.006) * np.minimum(1, (dur - t) / 0.05)
    sig = np.sin(2 * math.pi * f * t) + 0.25 * np.sin(2 * math.pi * 2 * f * t)
    return fade((sig * env * 0.5).astype(np.float32), 0.001, 0.02)


def bell(f, dur=1.6, partials=((1.0, 1.0, 0.45), (2.0, 0.42, 0.28), (2.76, 0.28, 0.18),
                               (4.07, 0.14, 0.12), (5.4, 0.08, 0.08))) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.zeros(n, dtype=np.float32)
    for ratio, amp, dec in partials:
        sig += (amp * np.exp(-t / dec) * np.sin(2 * math.pi * f * ratio * t)).astype(np.float32)
    att = 1 - np.exp(-t / 0.002)
    sig *= att
    return fade(sig / max(1e-6, float(np.max(np.abs(sig)))), 0.001, 0.08)


def elevator_ding() -> np.ndarray:
    """Warm two-tone arrival chime: E6 then C6 a fourth below (staggered)."""
    dur = 1.6
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    b1 = bell(1318.51, dur=dur)
    b2 = bell(1046.50, dur=dur)
    sh = int(0.16 * SR)
    out[:n] += b1 * 0.8
    out[sh:] += b2[: n - sh] * 0.72
    return out


def door_slide(dur=1.0, seed=2, closing=False) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n).astype(np.float32)
    k = 60
    kern = np.hanning(k).astype(np.float32)
    low = np.convolve(noise, kern / kern.sum(), mode="same")
    # rumble + soft air
    rumble = np.sin(2 * math.pi * 55.0 * t + 0.5 * np.sin(2 * math.pi * 3.0 * t)) * 0.28
    # amplitude bumps as the doors travel
    bump = np.sin(math.pi * np.clip(t / dur, 0, 1)) ** 0.7
    sig = (low * 1.6 + 0.15 * noise + rumble) * bump
    # soft stop thud near the end
    th_n = int(0.16 * SR)
    th_t = np.arange(th_n, dtype=np.float32) / SR
    thud = np.sin(2 * math.pi * (62.0 * th_t) + 0.0) * np.exp(-th_t / 0.045)
    th_pos = max(0, n - int(0.20 * SR))
    sig[th_pos: th_pos + th_n] += thud[: max(0, min(th_n, n - th_pos))] * 0.5
    return fade(sig.astype(np.float32) * 0.32, 0.05, 0.03)


def rain_bed(dur: float, seed=7) -> np.ndarray:
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n).astype(np.float32)
    # high-pass-ish (difference) mixed with soft low hiss
    hp = np.diff(noise, prepend=0.0)
    k = 12
    kern = np.hanning(k).astype(np.float32)
    mid = np.convolve(noise, kern / kern.sum(), mode="same")
    t = np.arange(n, dtype=np.float32) / SR
    lfo1 = 0.85 + 0.15 * np.sin(2 * math.pi * 0.23 * t + 0.4)
    lfo2 = 0.88 + 0.12 * np.sin(2 * math.pi * 0.11 * t + 1.7)
    sig = hp * 0.55 * lfo1 + mid * 0.9 * lfo2
    # sparse droplets
    drops = np.zeros(n, dtype=np.float32)
    nd = int(dur * 14)
    for _ in range(nd):
        pos = int(rng.integers(0, max(1, n - 400)))
        f = float(rng.uniform(1800, 4200))
        ln = int(rng.integers(120, 380))
        tt = np.arange(ln, dtype=np.float32) / SR
        drops[pos: pos + ln] += (np.sin(2 * math.pi * f * tt) * np.exp(-tt / 0.012) * rng.uniform(0.3, 1.0)).astype(np.float32)
    sig = sig * 0.24 + drops * 0.10
    att = int(0.5 * SR)
    rel = int(0.8 * SR)
    if n > att + rel:
        sig[:att] *= np.linspace(0, 1, att, dtype=np.float32)
        sig[-rel:] *= np.linspace(1, 0, rel, dtype=np.float32)
    return sig.astype(np.float32)


def sparkle_cluster(seed=5) -> np.ndarray:
    dur = 1.1
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(seed)
    notes = [1567.98, 1975.53, 2349.32, 2637.02, 3135.96]
    for i, f in enumerate(notes):
        b = bell(f, dur=0.85, partials=((1.0, 1.0, 0.22), (2.0, 0.3, 0.12), (3.01, 0.15, 0.08)))
        sh = int(i * 0.055 * SR)
        if sh + len(b) > n:
            b = b[: n - sh]
        out[sh: sh + len(b)] += b * (0.8 - 0.06 * i) * float(rng.uniform(0.85, 1.0))
    return fade(out, 0.001, 0.1)


def build_sfx(total_n: int) -> np.ndarray:
    out = np.zeros((2, total_n), dtype=np.float32)
    D = total_n / SR

    def at(t):
        return max(0.0, min(D - 0.02, t))

    # ---- shot transition air whooshes ----
    for i, s in enumerate(config.SHOTS):
        if s["id"] in ("s01",):
            continue
        t = s["start_s"] - 0.10
        if s["id"] in ("s05", "s11"):  # street exteriors: slightly different colour
            w = whoosh(0.46, 650, 180, seed=40 + i)
        else:
            w = whoosh(0.36, 950, 260, seed=40 + i)
        gain = 0.16 if s["frames"] >= 40 else 0.11
        add_mono(out, at(t), w, gain=gain, pan=(-0.25 if i % 2 == 0 else 0.25))

    # ---- S03: finger presses button 7 + OK beep ----
    s03 = config.SHOT_BY_ID["s03"]["start_s"]
    add_mono(out, s03 + 1.09, click_tone(1250, 0.10), gain=0.5, pan=0.05)
    add_mono(out, s03 + 1.14, beep(1174.66, 0.12), gain=0.22, pan=0.05)
    add_mono(out, s03 + 1.17, beep(1567.98, 0.16), gain=0.16, pan=0.05)

    # ---- S17: every button ticks in sequence, then the OK -> ? flip ----
    s17 = config.SHOT_BY_ID["s17"]["start_s"]
    for i in range(11):
        tt = s17 + 0.55 + i * 0.25
        f = 1500.0 * (2.0 ** (i * 0.9 / 12.0))
        add_mono(out, tt - 0.02, click_tone(900 + 40 * i, 0.07, body=0.8), gain=0.32, pan=0.0)
        add_mono(out, tt, beep(f, 0.075), gain=0.15, pan=0.0)
    flip_t = s17 + 4.08
    # descending two-note "huh?" for the '?' indicator
    add_mono(out, flip_t, beep(659.25, 0.16), gain=0.24, pan=0.0)
    add_mono(out, flip_t + 0.14, beep(493.88, 0.26), gain=0.24, pan=0.0)

    # ---- elevator arrival ding (S18) ----
    s18 = config.SHOT_BY_ID["s18"]["start_s"]
    add_mono(out, s18 + 2.28, elevator_ding(), gain=0.42, pan=0.0)

    # ---- lift doors ----
    s02 = config.SHOT_BY_ID["s02"]["start_s"]
    add_mono(out, s02 + 0.26, door_slide(1.0, seed=12), gain=0.42, pan=0.0)
    s06 = config.SHOT_BY_ID["s06"]["start_s"]
    add_mono(out, s06 + 0.0, door_slide(0.46, seed=13), gain=0.40, pan=0.0)
    s07 = config.SHOT_BY_ID["s07"]["start_s"]
    add_mono(out, s07 + 0.22, door_slide(1.16, seed=14, closing=True), gain=0.42, pan=0.0)
    s13 = config.SHOT_BY_ID["s13"]["start_s"]
    add_mono(out, s13 + 0.22, door_slide(0.62, seed=15), gain=0.42, pan=-0.05)
    s14 = config.SHOT_BY_ID["s14"]["start_s"]
    add_mono(out, s14 + 1.72, door_slide(0.66, seed=16, closing=True), gain=0.40, pan=0.05)

    # ---- S16: sparkles twinkling around the perfectly working lift ----
    s16 = config.SHOT_BY_ID["s16"]["start_s"]
    for k, off in enumerate((0.25, 0.62, 0.98, 1.32, 1.60)):
        add_mono(out, s16 + off, sparkle_cluster(seed=30 + k), gain=0.15, pan=(-0.35 + 0.17 * k))

    # ---- S22: final "aha" sparkle ----
    s22 = config.SHOT_BY_ID["s22"]["start_s"]
    add_mono(out, s22 + 0.25, sparkle_cluster(seed=77), gain=0.16, pan=0.15)

    # ---- rain ambience (rainy street + lobby, and rainy window scenes) ----
    rain_spans = [
        (config.SHOT_BY_ID["s11"]["start_s"], config.SHOT_BY_ID["s14"]["start_s"] + 0.6, 0.40),  # S11-S13 (rain story)
        (config.SHOT_BY_ID["s20"]["start_s"] - 0.1, config.SHOT_BY_ID["s22"]["start_s"] + 0.4, 0.26),  # S20-S21
    ]
    for k, (a, b, g) in enumerate(rain_spans):
        b = min(b, D)
        dur = b - a
        if dur <= 0.2:
            continue
        rb = rain_bed(dur, seed=60 + k)
        add_mono(out, at(a), rb, gain=g, pan=0.0)
        # widen: second decorrelated gentle bed panned, quieter
        rb2 = rain_bed(dur, seed=70 + k)
        add_mono(out, at(a), rb2[: len(rb2) // 2 + len(rb2) % 2], gain=g * 0.0, pan=0.0)  # kept mono for clarity

    # gentle final resolve chime near the end
    add_mono(out, D - 1.35, sparkle_cluster(seed=91), gain=0.10, pan=-0.15)
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# Mixing
# ---------------------------------------------------------------------------
def speech_envelope(narr: np.ndarray, total_n: int):
    """Mono speech envelope (0..1) smoothed for music ducking."""
    mono = np.mean(np.abs(narr), axis=0) if narr.ndim == 2 else np.abs(narr)
    if len(mono) < total_n:
        mono = np.pad(mono, (0, total_n - len(mono)))
    mono = mono[:total_n]
    win = int(0.035 * SR)
    ker = np.hanning(win).astype(np.float32)
    ker /= ker.sum()
    env = np.convolve(mono, ker, mode="same")
    # threshold + smooth with long window (attack/release ~120 ms)
    env = np.clip(env / 0.06, 0.0, 1.0)
    win2 = int(0.16 * SR)
    ker2 = np.hanning(win2).astype(np.float32)
    ker2 /= ker2.sum()
    env = np.convolve(env, ker2, mode="same")
    return np.clip(env, 0.0, 1.0).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=config.DURATION_S)
    ap.add_argument("--narr", default=str(config.ROOT / "narration" / "narration_full.wav"))
    args = ap.parse_args()
    total_n = int(round(args.dur * SR))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    narr_raw = read_wav(Path(args.narr))
    narr = np.zeros((1, total_n), dtype=np.float32)
    m = min(total_n, narr_raw.shape[1])
    narr[0, :m] = narr_raw[0, :m]
    # stereo narration track (dual-mono), normalized with headroom
    narr_peak = float(np.max(np.abs(narr))) or 1.0
    narr_gain = 0.86 / narr_peak
    narr *= narr_gain
    narr_st = np.vstack([narr[0], narr[0]]).astype(np.float32)
    write_wav(AUDIO_DIR / "narration_track.wav", narr_st)

    print("[audio] synthesizing original music ...", flush=True)
    music = build_music(total_n)
    print("[audio] synthesizing original SFX ...", flush=True)
    sfx = build_sfx(total_n)

    # duck music under speech
    env = speech_envelope(narr[0], total_n)
    duck = 1.0 - 0.52 * env
    music_ducked = music * duck[None, :].astype(np.float32)
    sfx_ducked = sfx * (1.0 - 0.25 * env)[None, :].astype(np.float32)

    write_wav(AUDIO_DIR / "music.wav", music_ducked)
    write_wav(AUDIO_DIR / "sfx.wav", sfx_ducked)

    mix = music_ducked + sfx_ducked + narr_st
    # safety: gentle tanh soft clip if peaks exceed 0.97
    peak = float(np.max(np.abs(mix)))
    if peak > 0.97:
        mix = np.tanh(mix * (0.97 / peak) * 1.05) / 1.05
    # final peak normalize to -1.2 dBFS
    peak = float(np.max(np.abs(mix))) or 1.0
    mix *= 0.87 / peak
    # hard cut / micro-fade at the very end
    f = int(0.02 * SR)
    mix[:, -f:] *= np.linspace(1, 0, f, dtype=np.float32)
    write_wav(AUDIO_DIR / "mix_final.wav", mix)

    # mp3 for convenient listening/upload
    mp3 = AUDIO_DIR / "mix_final.mp3"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(AUDIO_DIR / "mix_final.wav"),
        "-c:a", "libmp3lame", "-b:a", "256k", str(mp3),
    ])

    def stats(b):
        return {"peak_dbfs": round(db(float(np.max(np.abs(b)))), 2),
                "rms_dbfs": round(db(rms(b)), 2)}

    report = {
        "sample_rate": SR, "channels": 2, "duration_s": round(total_n / SR, 4),
        "narration": stats(narr_st), "music_ducked": stats(music_ducked),
        "sfx": stats(sfx_ducked), "mix": stats(mix),
        "music_duck_depth": 0.52,
        "voice": json.loads((config.ROOT / "narration" / "narration_manifest.json").read_text())["voice"],
        "notes": "All music and SFX synthesized from scratch with numpy; no source audio is reused.",
    }
    (AUDIO_DIR / "audio_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("[audio] " + json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
