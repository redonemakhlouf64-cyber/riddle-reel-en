"""Build the final audio mix: narration + a procedurally generated music bed.

Usage:
    python scripts/mix_audio.py [--out audio/mix_final.wav] [--level 0.16]

Inputs
------
narration/narration_full.wav   mono 48 kHz timeline built by make_narration.py

Outputs
-------
audio/mix_final.wav            stereo 48 kHz PCM16, exactly DURATION_S long

The bed is synthesised from scratch with numpy (no samples, no copyright
issues): a slow minor-tinged pad on a 4-chord loop, a soft clock-like tick
that fits the "solve the riddle" mood, and sparse bell accents on chord
changes.  It is sidechain-ducked under the narration so the voice always
wins, then peak-limited with a gentle fade in/out.
"""
from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config  # noqa: E402

SR = 48000

# A minor-ish loop that reads as "thinking music": Am - F - C - G
CHORDS = [
    (220.00, 261.63, 329.63),   # A3 C4 E4   (Am)
    (174.61, 220.00, 261.63),   # F3 A3 C4   (F)
    (196.00, 261.63, 329.63),   # G3 C4 E4   (C/G)
    (196.00, 246.94, 293.66),   # G3 B3 D4   (G)
]
CHORD_SECONDS = 4.0


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR, w.getframerate()
        assert w.getnchannels() == 1, w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float32) / 32768.0


def write_wav(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo, -1.0, 1.0)
    pcm = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def envelope(x: np.ndarray, win: int) -> np.ndarray:
    """Rectified running-mean envelope (same length as x)."""
    k = np.ones(win, dtype=np.float32) / win
    e = np.convolve(np.abs(x), k, mode="same")
    return e


def build_bed(n: int, level: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    bed = np.zeros(n, dtype=np.float32)

    # --- pad: one chord every CHORD_SECONDS, cosine cross-faded ----------
    seg = int(CHORD_SECONDS * SR)
    for ci, chord in enumerate(CHORDS):
        start = ci * seg
        if start >= n:
            break
        length = min(seg + int(1.5 * SR), n - start)  # overlap into next chord
        tt = np.arange(length, dtype=np.float32) / SR
        voice = np.zeros(length, dtype=np.float32)
        for k, f in enumerate(chord):
            det = 1.0 + (0.0016 * (k - 1))          # slight detune, wide sound
            voice += np.sin(2 * np.pi * f * det * tt) * (0.9 / (k + 1.6))
            voice += np.sin(2 * np.pi * f * 2 * tt) * 0.10 / (k + 2.0)
        # envelope: slow attack, long release (cross-fade region)
        env = np.minimum(1.0, tt / 1.2) * np.minimum(1.0, (length - tt) / 1.5)
        env = np.clip(env, 0.0, 1.0)
        bed[start:start + length] += (voice * env).astype(np.float32)

    # --- soft clock tick every 0.8 s (gentle, filtered-sounding) --------
    tick_period = 0.8
    phase = np.mod(t, tick_period)
    tick = np.exp(-phase * 26.0) * np.sin(2 * np.pi * 1400.0 * t)
    bed += tick.astype(np.float32) * 0.05

    # --- sparse bell accent at each chord change ------------------------
    for ci in range(len(CHORDS) + 2):
        t0 = ci * CHORD_SECONDS + 0.04
        i0 = int(t0 * SR)
        if i0 >= n:
            break
        length = min(int(1.6 * SR), n - i0)
        tt = np.arange(length, dtype=np.float32) / SR
        f = CHORDS[ci % len(CHORDS)][-1] * 2.0
        bell = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.2)
        bed[i0:i0 + length] += bell.astype(np.float32) * 0.10

    # gentle low-pass (one-pole) so the bed sits behind the voice
    a = 0.06
    y = np.empty_like(bed)
    acc = 0.0
    for i in range(0, n, 4096):                     # chunked for speed
        blk = bed[i:i + 4096]
        out = np.empty_like(blk)
        for j, v in enumerate(blk):
            acc += a * (v - acc)
            out[j] = acc
        y[i:i + 4096] = out
    bed = y

    peak = float(np.max(np.abs(bed))) or 1.0
    return bed * (level / peak)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--narration", default=str(config.ROOT / "narration" / "narration_full.wav"))
    ap.add_argument("--out", default=str(config.ROOT / "audio" / "mix_final.wav"))
    ap.add_argument("--level", type=float, default=0.16, help="bed peak level before ducking")
    ap.add_argument("--duck", type=float, default=0.62, help="max bed attenuation under speech")
    args = ap.parse_args(argv)

    narr_path = Path(args.narration)
    if not narr_path.exists():
        print(f"[mix] missing narration: {narr_path}", file=sys.stderr)
        return 1

    narr = read_wav(narr_path)
    n = int(round(config.DURATION_S * SR))
    if len(narr) < n:
        narr = np.pad(narr, (0, n - len(narr)))
    narr = narr[:n]

    bed = build_bed(n, args.level)

    # sidechain ducking from the narration envelope
    env = envelope(narr, int(0.05 * SR))
    ref = float(np.percentile(env[env > 1e-4], 80)) if np.any(env > 1e-4) else 1e-3
    speech = np.clip(env / max(ref, 1e-6), 0.0, 1.0)
    gain = 1.0 - args.duck * speech
    bed = bed * gain.astype(np.float32)

    mono = narr * 0.97 + bed
    # stereo: tiny Haas-style offset on the bed only keeps the voice centred
    delay = int(0.011 * SR)
    bed_l = bed
    bed_r = np.concatenate([np.zeros(delay, dtype=np.float32), bed[:-delay]])
    left = narr * 0.97 + bed_l
    right = narr * 0.97 + bed_r

    # fades
    fi, fo = int(0.45 * SR), int(1.4 * SR)
    for ch in (left, right):
        ch[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
        ch[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    if peak > 0.95:                                # soft limit, keep headroom
        stereo = np.tanh(stereo * (0.95 / peak) * 1.25) * 0.92

    out = Path(args.out)
    write_wav(out, stereo)
    dur = len(stereo) / SR
    rms = float(np.sqrt(np.mean(np.square(stereo))))
    print(f"[mix] wrote {out} ({out.stat().st_size} bytes, {dur:.3f} s, "
          f"peak={float(np.max(np.abs(stereo))):.3f}, rms={rms:.4f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
