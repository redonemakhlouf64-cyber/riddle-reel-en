"""Generate the English narration with edge-tts, fitted to each line's slot.

Usage:
    python scripts/make_narration.py [--voice en-US-GuyNeural] [--only 3,5] [--force]

Outputs
-------
narration/lines/line_XX.mp3   raw edge-tts speech per line
narration/lines/line_XX.wav   48 kHz mono PCM16
narration/narration_manifest.json   measured durations, rates, offsets
narration/narration_full.wav   mono 48 kHz timeline (DURATION_S long)

Each line is placed inside its original time slot with a tiny lead-in; the rate
is increased only as much as needed to fit (clamped to [-10, +60] %).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config  # noqa: E402

SR = 48000
NARR_DIR = config.ROOT / "narration"
LINES_DIR = NARR_DIR / "lines"


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path),
    ])
    return float(out.decode().strip())


def ffmpeg_to_wav(src: Path, dst: Path, sr: int = SR):
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(src),
        "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(dst),
    ])


async def synth(text: str, voice: str, rate: int, out_path: Path, tries: int = 6):
    import edge_tts
    last = None
    for attempt in range(tries):
        try:
            kwargs = {"voice": voice}
            if rate != 0:
                kwargs["rate"] = f"{rate:+d}%"
            comm = edge_tts.Communicate(text, **kwargs)
            await comm.save(str(out_path))
            if out_path.exists() and out_path.stat().st_size > 1500:
                return
            last = RuntimeError("edge-tts produced an empty file")
        except Exception as e:  # network hiccups happen: retry with backoff
            last = e
            await asyncio.sleep(2.5 * (attempt + 1))
    raise RuntimeError(f"edge-tts failed for {text!r}: {last}")


def trim_silence(wav_path: Path, thr: float = 0.012, pad_s: float = 0.03) -> float:
    """Trim leading/trailing near-silence from a PCM16 wav in place. Returns new duration."""
    with wave.open(str(wav_path), "rb") as w:
        sr = w.getframerate(); ch = w.getnchannels(); sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    assert sw == 2
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch)
        mono = np.max(np.abs(a), axis=1)
    else:
        mono = np.abs(a)
    # smooth 10 ms RMS so isolated clicks/sibilants don't count as speech
    blk = int(sr * 8 / len(mono) + 0.01 * sr) if False else int(0.010 * sr)
    nblk = len(mono) // blk
    if nblk == 0:
        return len(mono) / sr
    blocks = np.sqrt(np.mean(mono[: nblk * blk].reshape(nblk, blk) ** 2, axis=1))
    active = np.where(blocks > thr)[0]
    if len(active) == 0:
        return len(mono) / sr
    start = max(0, int(active[0] * blk - pad_s * sr))
    end = min(len(mono), int((active[-1] + 1) * blk + pad_s * sr))
    if ch > 1:
        a = a[start:end, :]
    else:
        a = a[start:end]
    pcm = np.clip(a, -1, 1)
    pcm = (pcm * 32767.0).astype("<i2")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return (end - start) / sr


async def make_line(line: dict, voice: str, force: bool):
    lid = line["id"]
    slot = line["end"] - line["start"]
    # leave a small breathing gap at the end of each slot
    target = max(0.45, slot - 0.14)
    mp3 = LINES_DIR / f"line_{lid:02d}.mp3"
    wav = LINES_DIR / f"line_{lid:02d}.wav"
    meta_path = LINES_DIR / f"line_{lid:02d}.json"
    if not force and meta_path.exists() and mp3.exists() and wav.exists():
        meta = json.loads(meta_path.read_text())
        if (abs(meta["slot"] - slot) < 1e-6 and meta["text"] == line["text"] and meta["voice"] == voice
                and meta.get("trim_ver") == 2):
            print(f"[narr {lid:02d}] cached dur={meta['dur']:.3f}s rate={meta['rate']:+d}%", flush=True)
            return meta

    tmp_mp3 = LINES_DIR / f"line_{lid:02d}_try.mp3"
    tmp_wav = LINES_DIR / f"line_{lid:02d}_try.wav"
    rate = 0
    history = []
    for attempt in range(6):
        t0 = time.time()
        await synth(line["text"], voice, rate, tmp_mp3)
        ffmpeg_to_wav(tmp_mp3, tmp_wav)
        dur = trim_silence(tmp_wav)
        history.append({"rate": rate, "dur": round(dur, 3)})
        if dur > target + 0.015:
            # too long: speed up proportionally (+ small headroom)
            need = int(round((dur / target - 1) * 100)) + 2
            new_rate = min(45, max(rate + 3, rate + need))
        elif dur < target * 0.86:
            # room to slow down for a calmer, fuller delivery
            need = int(round((dur / target - 1) * 100))
            new_rate = max(-10, min(rate - 3, rate + need))
        else:
            break
        if new_rate == rate:
            break
        rate = new_rate
    tmp_wav.replace(wav)
    tmp_mp3.replace(mp3)
    dur = ffprobe_duration(wav)
    lead = min(0.08, max(0.0, (slot - dur) * 0.25))
    meta = {"id": lid, "text": line["text"], "voice": voice, "slot": slot,
            "slot_start": line["start"], "slot_end": line["end"],
            "rate": rate, "dur": round(dur, 3), "lead": round(lead, 3),
            "target": round(target, 3), "trim_ver": 2, "attempts": history,
            "fits": round(dur, 3) <= round(slot, 3) + 1e-6}
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    flag = "OK" if meta["fits"] else "OVERFLOW"
    print(f"[narr {lid:02d}] {flag} dur={dur:.3f}s / slot={slot:.2f}s rate={rate:+d}% "
          f"({len(history)} tries, {time.time() - t0:.1f}s): {line['text'][:56]}", flush=True)
    return meta


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getsampwidth() == 2, path
        sr = w.getframerate()
        data = w.readframes(w.getnframes())
    arr = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
    if sr != SR:
        raise RuntimeError(f"unexpected sample rate {sr} in {path}")
    return arr


def write_wav(path: Path, arr: np.ndarray, sr: int = SR):
    arr = np.clip(arr, -1.0, 1.0)
    pcm = (arr * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def build_full(metas: list[dict]):
    total_n = int(round(config.DURATION_S * SR))
    track = np.zeros(total_n, dtype=np.float32)
    for m in metas:
        x = read_wav_mono(LINES_DIR / f"line_{m['id']:02d}.wav")
        # tiny fade in/out to avoid clicks
        f = int(0.008 * SR)
        if len(x) > 2 * f:
            x[:f] *= np.linspace(0, 1, f, dtype=np.float32)
            x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        # normalize each line to a consistent RMS-ish peak then scale
        peak = float(np.max(np.abs(x))) or 1.0
        x = x * (0.82 / peak)
        start = int(round((m["slot_start"] + m["lead"]) * SR))
        end = min(total_n, start + len(x))
        if start >= total_n:
            continue
        if end < start + len(x):
            print(f"[narr] WARNING line {m['id']} truncated by {len(x) - (end - start)} samples")
        track[start:end] += x[: end - start]
    # soft limiter
    peak = float(np.max(np.abs(track))) or 1.0
    if peak > 0.99:
        track *= 0.99 / peak
    write_wav(NARR_DIR / "narration_full.wav", track)
    print(f"[narr] wrote narration_full.wav ({len(track) / SR:.3f}s, peak {float(np.max(np.abs(track))):.3f})")


async def amain(args):
    LINES_DIR.mkdir(parents=True, exist_ok=True)
    only = None
    if args.only:
        only = {int(x) for x in args.only.split(",") if x.strip()}
    metas = []
    for line in config.LINES:
        if only and line["id"] not in only:
            mp = LINES_DIR / f"line_{line['id']:02d}.json"
            if mp.exists():
                metas.append(json.loads(mp.read_text()))
            continue
        metas.append(await make_line(line, args.voice, args.force))
    manifest = {"voice": args.voice, "sample_rate": SR, "lines": metas}
    (NARR_DIR / "narration_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if len(metas) == len(config.LINES):
        build_full(metas)
    else:
        print("[narr] not all lines present; skipping full timeline")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="en-US-GuyNeural")
    ap.add_argument("--only", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    return asyncio.run(amain(args))


if __name__ == "__main__":
    sys.exit(main())
