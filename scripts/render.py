"""Blender renderer for the elevator-riddle reconstruction.

Run inside Blender (``blender -b --python scripts/render.py -- ...``) or with
``python scripts/render.py ... --plan-only`` for pure planning (no bpy needed
for --plan-only? bpy is imported lazily in render paths).

Modes
-----
--plan N --plan-out FILE [--matrix-out FILE]
    Split all TOTAL_FRAMES into N contiguous balanced shards (pure Python).
--stills "s01:0,s10:12" --out DIR
    Render individual shot-local frames (fast visual checks).
--storyboard --out DIR
    Render the middle frame of every shot (contact-sheet check).
--num-shards N --shard-index I --out DIR [--resume] [--save-blend FILE]
    Render one shard (global inclusive start .. exclusive end).
--bake-all --out DIR [--save-blend FILE]
    Render every shard sequentially in one process (useful locally).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import config  # noqa: E402


def shard_range(index: int, num: int, total: int) -> tuple[int, int]:
    index = max(0, min(num - 1, index))
    g0 = int(round(index * total / num))
    g1 = int(round((index + 1) * total / num))
    return g0, g1


def frame_segments(g0: int, g1: int, shots):
    """Group a global frame range into (shot, local_start, local_end) segments."""
    segs = []
    for s in shots:
        a = max(g0, s["start_frame"])
        b = min(g1, s["end_frame"])
        if a < b:
            segs.append((s["id"], a - s["start_frame"], b - s["start_frame"]))
    return segs


def build_plan(num_shards: int, preset: str, plan_out=None, matrix_out=None) -> dict:
    rp = config.render_plan(preset)
    total = rp["frame_count"]
    include = []
    for i in range(num_shards):
        g0, g1 = shard_range(i, num_shards, total)
        segs = frame_segments(g0, g1, rp["shots"])
        include.append({
            "name": f"shard-{i:02d}", "index": i, "start": g0, "end": g1,
            "frames": g1 - g0,
            "segments": [{"shot": sid, "local_start": a, "local_end": b} for sid, a, b in segs],
        })
    plan = {"preset": preset, "width": rp["width"], "height": rp["height"],
            "samples": rp["samples"], "fps": rp["fps"], "frame_count": total,
            "duration_seconds": rp["duration_seconds"], "num_shards": num_shards,
            "shots": rp["shots"], "shards": include}
    if plan_out:
        config.save_json(plan_out, plan)
    if matrix_out:
        config.save_json(matrix_out, {"include": include})
    return plan


def setup_text_font_early():
    """Ensure assets/DejaVuSans-Bold.ttf is found regardless of CWD."""
    os.environ.setdefault("RIDDLE_ASSETS", str(config.ROOT / "assets"))


def _open_shot(shot_id: str, preset: str, out_dir: str | None = None):
    """Reset Blender, set up render + camera, instantiate the shot. Returns (scene, cam, update, rp)."""
    import bpy
    import draw
    import shots as shots_mod

    rp = config.render_plan(preset)
    scene = draw.reset_scene()
    draw.setup_render(scene, rp["width"], rp["height"], rp["samples"])
    cam = draw.make_camera(scene)
    update = shots_mod.build_shot(shot_id, scene, cam)
    if out_dir:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
    return scene, cam, update, rp


def _render_to(scene, path: Path):
    scene.render.filepath = str(path)
    import bpy
    bpy.ops.render.render(write_still=True)


def _save_blend(path: Path):
    import bpy
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print(f"Saved blend: {path} ({path.stat().st_size} bytes)")


def run_stills(spec: str, preset: str, out: str):
    pairs = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        sid, fr = item.split(":")
        pairs.append((sid, int(fr)))
    by_shot = {}
    for sid, fr in pairs:
        by_shot.setdefault(sid, []).append(fr)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    for sid, frames in by_shot.items():
        sh = config.SHOT_BY_ID[sid]
        scene, cam, update, rp = _open_shot(sid, preset, str(out_dir))
        for fr in frames:
            fr = max(0, min(sh["frames"] - 1, fr))
            update(fr)
            path = out_dir / f"still_{sid}_{fr:03d}.png"
            t0 = time.time()
            _render_to(scene, path.resolve())
            print(f"[still] {sid} f={fr} -> {path.name} in {time.time() - t0:.2f}s")
    print(f"[stills] done {len(pairs)} frames in {time.time() - t_all:.1f}s")


def run_storyboard(preset: str, out: str, frac=0.5, shots_filter=None, save_blend=None):
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    idx = 0
    for s in config.SHOTS:
        if shots_filter and s["id"] not in shots_filter:
            continue
        fr = max(0, min(s["frames"] - 1, int(round(s["frames"] * frac))))
        scene, cam, update, rp = _open_shot(s["id"], preset, str(out_dir))
        update(fr)
        path = out_dir / f"sb_{s['index']:02d}_{s['id']}.png"
        t0 = time.time()
        _render_to(scene, path.resolve())
        print(f"[storyboard] {s['id']} f={fr} -> {path.name} in {time.time() - t0:.2f}s")
        if save_blend and idx == 0:
            _save_blend(Path(save_blend))
        idx += 1
    print(f"[storyboard] done in {time.time() - t_all:.1f}s")


def run_shard(index: int, num: int, preset: str, out: str, resume=False, save_blend=None,
              shots_filter=None, time_budget=None):
    rp = config.render_plan(preset)
    g0, g1 = shard_range(index, num, rp["frame_count"])
    segs = frame_segments(g0, g1, rp["shots"])
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    rendered = skipped = 0
    for sid, a, b in segs:
        if shots_filter and sid not in shots_filter:
            continue
        sh = config.SHOT_BY_ID[sid]
        todo = []
        for lf in range(a, b):
            gf = sh["start_frame"] + lf
            target = out_dir / f"f_{gf:05d}.png"
            if resume and target.exists() and target.stat().st_size > 1000:
                skipped += 1
            else:
                todo.append((lf, gf, target))
        if not todo:
            print(f"[shard {index}] {sid}: all {b - a} frames already present, skipping scene build")
            continue
        scene, cam, update, _ = _open_shot(sid, preset, str(out_dir))
        print(f"[shard {index}] {sid}: rendering {len(todo)} frames ({a}..{b - 1})")
        for n, (lf, gf, target) in enumerate(todo):
            update(lf)
            t0 = time.time()
            _render_to(scene, target.resolve())
            rendered += 1
            if n % 10 == 0 or n == len(todo) - 1:
                el = time.time() - t_all
                rate = el / max(1, rendered)
                print(f"[shard {index}] {sid} f={lf} (g={gf}) {target.name} "
                      f"{time.time() - t0:.2f}s  total {rendered} frames, avg {rate:.2f}s/frame",
                      flush=True)
            if time_budget and (time.time() - t_all) > time_budget:
                print(f"[shard {index}] time budget reached, stopping early (resume later)")
                break
        if save_blend and sid == segs[0][0]:
            _save_blend(Path(save_blend))
    print(f"[shard {index}] DONE rendered={rendered} skipped={skipped} in {time.time() - t_all:.1f}s")
    return {"shard": index, "rendered": rendered, "skipped": skipped,
            "start": g0, "end": g1, "seconds": round(time.time() - t_all, 1)}


def run_bake_all(preset: str, out: str, resume=False, save_blend=None):
    total = config.TOTAL_FRAMES
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    rendered = 0
    for s in config.SHOTS:
        sh = s
        todo = []
        for lf in range(sh["frames"]):
            gf = sh["start_frame"] + lf
            target = out_dir / f"f_{gf:05d}.png"
            if resume and target.exists() and target.stat().st_size > 1000:
                continue
            todo.append((lf, gf, target))
        if not todo:
            print(f"[bake] {sh['id']} complete, skip")
            continue
        scene, cam, update, _ = _open_shot(sh["id"], preset, str(out_dir))
        print(f"[bake] {sh['id']}: {len(todo)} frames")
        for lf, gf, target in todo:
            update(lf)
            t0 = time.time()
            _render_to(scene, target.resolve())
            rendered += 1
            if lf % 5 == 0 or lf == todo[-1][0]:
                print(f"[bake] {sh['id']} f={lf} g={gf} {target.name} {time.time() - t0:.2f}s "
                      f"(total {rendered}, elapsed {time.time() - t_all:.0f}s)", flush=True)
            if lf == 0 and save_blend:
                _save_blend(Path(save_blend))
    print(f"[bake] DONE rendered={rendered} in {time.time() - t_all:.1f}s")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", default="preview", choices=["preview", "standard", "final", "4k"])
    ap.add_argument("--out", default="output/frames")
    ap.add_argument("--plan", type=int, default=0, help="number of shards (plan only)")
    ap.add_argument("--plan-out", default=None)
    ap.add_argument("--matrix-out", default=None)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--storyboard", action="store_true")
    ap.add_argument("--storyboard-frac", type=float, default=0.5)
    ap.add_argument("--shots", default=None, help="comma separated shot ids filter (storyboard/bake/shard)")
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--save-blend", default=None)
    ap.add_argument("--bake-all", action="store_true")
    ap.add_argument("--time-budget", type=float, default=None, help="seconds; stop early (resume later)")
    args = ap.parse_args(argv)

    if args.plan:
        plan = build_plan(args.plan, args.preset, args.plan_out, args.matrix_out)
        print(f"[plan] {plan['num_shards']} shards, {plan['frame_count']} frames, "
              f"{plan['width']}x{plan['height']} @ {plan['fps']} fps, preset={plan['preset']}")
        return 0

    shots_filter = None
    if args.shots:
        shots_filter = {s.strip() for s in args.shots.split(",") if s.strip()}

    setup_text_font_early()
    if args.stills:
        run_stills(args.stills, args.preset, args.out)
    elif args.storyboard:
        run_storyboard(args.preset, args.out, args.storyboard_frac, shots_filter, args.save_blend)
    elif args.bake_all:
        run_bake_all(args.preset, args.out, args.resume, args.save_blend)
    else:
        info = run_shard(args.shard_index, args.num_shards, args.preset, args.out, args.resume,
                         args.save_blend, shots_filter, args.time_budget)
        manifest = Path(args.out) / f"manifest_shard_{args.shard_index:02d}.json"
        config.save_json(manifest, info)
    return 0


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    sys.exit(main(argv))
