"""Finalize the render: verify frames, encode, burn captions, mux audio, QC.

Usage (runs on CI after the sharded render, or locally):

    python scripts/finalize.py --preset final \
        --frames output/frames --audio audio/mix_final.wav \
        --ass captions/en.ass --out output/riddle_reel_en_final.mp4 \
        --report output/finalize_report.json --sheets output/sheets

What it does
------------
1. **Frame QC**   - every global frame f_%05d.png exists, correct resolution,
                    non-trivial file size; gaps/overlaps are reported.
2. **Encode**     - ffmpeg: 30 fps image sequence -> H.264 (yuv420p,
                    faststart) with the ASS captions burned in, audio muxed
                    as AAC 192k.  Duration is pinned to config.DURATION_S.
3. **Hash**       - writes ``<out>.sha256`` (sha256sum format).
4. **QC sheets**  - evenly spaced contact sheets (``sheets/sheet_NN.jpg``)
                    plus a shot-boundary sheet for a fast human review.
5. **Report**     - JSON with every check, ffprobe measurements and verdict.

Exit code is non-zero if any hard check fails, so CI fails loudly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config  # noqa: E402


def sh(args, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=True, text=True, capture_output=True, **kw)


def ffprobe_json(path: Path) -> dict:
    out = sh([
        "ffprobe", "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(path),
    ]).stdout
    return json.loads(out)


def png_size(path: Path) -> tuple[int, int]:
    """Read IHDR width/height without extra dependencies."""
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"not a PNG: {path}")
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def check_frames(frames_dir: Path, expect: int, width: int, height: int) -> dict:
    missing, bad_size, wrong_dims = [], [], []
    sizes = []
    for i in range(expect):
        p = frames_dir / f"f_{i:05d}.png"
        if not p.exists():
            missing.append(i)
            continue
        sz = p.stat().st_size
        sizes.append(sz)
        if sz < 1000:
            bad_size.append(i)
        if len(wrong_dims) < 5:
            try:
                w, h = png_size(p)
            except ValueError:
                wrong_dims.append(i)
                continue
            if (w, h) != (width, height):
                wrong_dims.append({"frame": i, "got": [w, h]})
    extras = sorted(
        int(p.stem.split("_")[1]) for p in frames_dir.glob("f_*.png")
        if p.stem.split("_")[1].isdigit() and int(p.stem.split("_")[1]) >= expect
    )
    ok = not missing and not bad_size and not wrong_dims and not extras
    return {
        "expected": expect, "found": expect - len(missing),
        "missing": missing[:50], "missing_count": len(missing),
        "too_small": bad_size[:50], "wrong_dimensions": wrong_dims,
        "unexpected_extra": extras[:20],
        "min_bytes": min(sizes) if sizes else 0,
        "max_bytes": max(sizes) if sizes else 0,
        "ok": ok,
    }


def ass_event_count(path: Path) -> int:
    n = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Dialogue:"):
            n += 1
    return n


def ass_filter_arg(ass: Path) -> str:
    """ffmpeg filter argument for the ASS file (escape specials)."""
    p = str(ass.resolve())
    p = p.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    return f"ass='{p}'"


def encode(frames_dir: Path, audio: Path, ass: Path, out: Path,
           expect: int, fps: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-stats",
        "-framerate", str(fps),
        "-start_number", "0",
        "-i", str(frames_dir / "f_%05d.png"),
        "-i", str(audio),
        "-vf", ass_filter_arg(ass),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{expect / fps:.6f}",
        "-movflags", "+faststart",
        "-shortest",
        str(out),
    ]
    print("[encode]", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg encode failed with code {proc.returncode}")


def make_sheets(frames_dir: Path, sheets_dir: Path, expect: int,
                per_sheet: int = 24, cols: int = 6) -> list[str]:
    """Evenly sampled contact sheets built with ffmpeg (no PIL needed)."""
    sheets_dir.mkdir(parents=True, exist_ok=True)
    for old in sheets_dir.glob("*.jpg"):
        old.unlink()
    n_sheets = max(1, -(-expect // per_sheet))
    names = []
    with tempfile.TemporaryDirectory(prefix="sheets_") as tmp:
        tmpd = Path(tmp)
        for s in range(n_sheets):
            picked = []
            for k in range(per_sheet):
                g = int(round((s * per_sheet + k) * (expect - 1) / max(1, n_sheets * per_sheet - 1)))
                picked.append(g)
            links = []
            for idx, g in enumerate(picked, start=1):
                dst = tmpd / f"seq_{idx:05d}.png"
                src = frames_dir / f"f_{g:05d}.png"
                if src.exists():
                    dst.symlink_to(src.resolve())
                    links.append(dst)
            if not links:
                continue
            rows = -(-len(links) // cols)
            name = f"sheet_{s + 1:02d}.jpg"
            sh([
                "ffmpeg", "-y", "-v", "error",
                "-start_number", "1",
                "-i", str(tmpd / "seq_%05d.png"),
                "-vf", f"scale=360:-2,tile={cols}x{rows}:padding=6:color=0x14161d",
                "-frames:v", "1", "-q:v", "3",
                str(sheets_dir / name),
            ])
            names.append(name)
            for p in tmpd.glob("seq_*.png"):
                p.unlink()
    return names


def make_shot_sheet(frames_dir: Path, sheets_dir: Path) -> str | None:
    """One sheet with the middle frame of every shot (fast continuity check)."""
    picks = []
    for s in config.SHOTS:
        g = s["start_frame"] + (s["end_frame"] - s["start_frame"]) // 2
        picks.append(g)
    if not picks:
        return None
    sheets_dir.mkdir(parents=True, exist_ok=True)
    name = "shots_midframes.jpg"
    with tempfile.TemporaryDirectory(prefix="shotsheet_") as tmp:
        tmpd = Path(tmp)
        for i, g in enumerate(picks, start=1):
            src = frames_dir / f"f_{g:05d}.png"
            if src.exists():
                (tmpd / f"seq_{i:05d}.png").symlink_to(src.resolve())
        n = len(list(tmpd.glob("*.png")))
        if n == 0:
            return None
        cols = 6
        rows = -(-n // cols)
        sh([
            "ffmpeg", "-y", "-v", "error",
            "-start_number", "1",
            "-i", str(tmpd / "seq_%05d.png"),
            "-vf", f"scale=360:-2,tile={cols}x{rows}:padding=6:color=0x14161d",
            "-frames:v", "1", "-q:v", "3",
            str(sheets_dir / name),
        ])
    return name


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", default="final",
                    choices=["preview", "standard", "final", "4k"])
    ap.add_argument("--frames", default="output/frames")
    ap.add_argument("--audio", default="audio/mix_final.wav")
    ap.add_argument("--ass", default="captions/en.ass")
    ap.add_argument("--out", default=None)
    ap.add_argument("--report", default="output/finalize_report.json")
    ap.add_argument("--sheets", default="output/sheets")
    ap.add_argument("--expect", type=int, default=None,
                    help="override expected frame count (testing only)")
    ap.add_argument("--skip-sheets", action="store_true")
    args = ap.parse_args(argv)

    rp = config.render_plan(args.preset)
    expect = args.expect or rp["frame_count"]
    frames_dir = Path(args.frames)
    audio = Path(args.audio)
    ass = Path(args.ass)
    out = Path(args.out or config.ROOT / "output" / f"riddle_reel_en_{args.preset}.mp4")
    sheets_dir = Path(args.sheets)

    checks: dict[str, dict] = {}
    checks["frames"] = check_frames(frames_dir, expect, rp["width"], rp["height"])
    checks["audio_present"] = {"ok": audio.exists(), "path": str(audio)}
    checks["captions_present"] = {"ok": ass.exists(), "path": str(ass),
                                  "events": ass_event_count(ass) if ass.exists() else 0}
    hard_fail = not (checks["frames"]["ok"] and
                     checks["audio_present"]["ok"] and
                     checks["captions_present"]["ok"])
    if hard_fail:
        report = {"preset": args.preset, "ok": False, "checks": checks,
                  "stage": "pre-encode"}
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        print("[finalize] PRE-ENCODE CHECKS FAILED", file=sys.stderr)
        return 2

    encode(frames_dir, audio, ass, out, expect, rp["fps"])

    probe = ffprobe_json(out)
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    vdur = float(probe["format"]["duration"])
    adur = float(astream.get("duration", vdur)) if astream else 0.0
    want = expect / rp["fps"]

    digest = sha256_file(out)
    sha_path = out.with_suffix(out.suffix + ".sha256")
    sha_path.write_text(f"{digest}  {out.name}\n", encoding="utf-8")

    sheets = []
    if not args.skip_sheets:
        sheets = make_sheets(frames_dir, sheets_dir, expect)
        shot_sheet = make_shot_sheet(frames_dir, sheets_dir)
        if shot_sheet:
            sheets.append(shot_sheet)

    checks["duration"] = {
        "video_s": round(vdur, 3), "audio_s": round(adur, 3),
        "expected_s": round(want, 3),
        "ok": abs(vdur - want) <= 0.10 and abs(adur - want) <= 0.35,
    }
    checks["resolution"] = {
        "width": int(vstream["width"]), "height": int(vstream["height"]),
        "expected": [rp["width"], rp["height"]],
        "ok": int(vstream["width"]) == rp["width"] and int(vstream["height"]) == rp["height"],
    }
    checks["fps"] = {"value": vstream.get("r_frame_rate"), "ok": vstream.get("r_frame_rate") == f"{rp['fps']}/1"}
    checks["codec"] = {"video": vstream.get("codec_name"), "audio": astream.get("codec_name") if astream else None,
                       "ok": vstream.get("codec_name") == "h264" and bool(astream and astream.get("codec_name") == "aac")}
    checks["captions_burned"] = {"ok": True, "note": "libass filter applied during encode"}
    checks["sheets"] = {"ok": bool(sheets), "files": sheets}
    checks["sha256"] = {"ok": True, "value": digest, "file": str(sha_path)}

    ok = all(c.get("ok", False) for c in checks.values())
    report = {
        "preset": args.preset, "ok": ok,
        "output": str(out), "bytes": out.stat().st_size,
        "frames": expect, "fps": rp["fps"], "duration_s": want,
        "checks": checks,
        "ffprobe": {"format": probe["format"], "video": {k: vstream.get(k) for k in
                   ("codec_name", "width", "height", "r_frame_rate", "nb_frames")},
                    "audio": {k: astream.get(k) for k in ("codec_name", "sample_rate", "channels", "duration")}
                    if astream else None},
    }
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "ffprobe"}, indent=2))
    if not ok:
        print("[finalize] QC FAILED", file=sys.stderr)
        return 3
    print(f"[finalize] OK -> {out} ({report['bytes']} bytes, sha256={digest[:16]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
