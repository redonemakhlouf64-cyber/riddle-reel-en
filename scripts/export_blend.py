"""Bake every shot into one master .blend with 22 scenes + keyframed animation.

Run inside Blender:
    blender -b --python scripts/export_blend.py -- --out output/riddle_reel_en.blend [--preset standard]

Each shot gets its own scene (named ``01_s01_ext_building`` ...) containing the
complete set, characters, orthographic camera and per-frame keyframes for every
animated empty (roots, limbs, doors, camera), the rain layers and visibility
switches (faces, buttons, sparkles).  The final baked render is produced by
``scripts/render.py``; the .blend is the editable/source deliverable.

Notes
-----
* Text objects whose *body* changes (the elevator floor readout counting
  10 -> 9 -> 8 -> 7 in S18) are animated in ``shots.py``; in the .blend they
  keep the initial text ("10").  The '?' vs 'OK' display uses visibility
  toggles and therefore *is* baked.
* Pass ``--no-bake`` for a lightweight static .blend (one pose per scene).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import config  # noqa: E402


def iter_fcurves(action):
    """Yield fcurves from legacy or layered (4.4+/4.5) actions, deduped."""
    seen, out = set(), []
    def _add(fcs):
        for fc in fcs:
            try:
                key = fc.as_pointer()
            except Exception:
                key = id(fc)
            if key not in seen:
                seen.add(key)
                out.append(fc)
    fcs = getattr(action, "fcurves", None)
    if fcs is not None:
        try:
            _add(list(fcs))
        except Exception:
            pass
    for layer in getattr(action, "layers", []) or []:
        for strip in getattr(layer, "strips", []) or []:
            bags = getattr(strip, "channelbags", None)
            if bags is not None:
                try:
                    for cb in bags:
                        _add(cb.fcurves)
                except Exception:
                    pass
    for fc in out:
        yield fc


def set_interpolation(obj, hide=False):
    ad = getattr(obj, "animation_data", None)
    action = getattr(ad, "action", None) if ad else None
    if not action:
        return
    for fc in iter_fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if hide else "LINEAR"
        fc.update()


def bake_scene(scene, update, cam, dur_frames, log_prefix=""):
    import bpy
    objs = list(scene.objects)
    empties = [o for o in objs if o.type == "EMPTY"]
    rain_objs = [o for o in objs if o.type == "CURVE" and o.name.startswith("rain_")]
    track = set(empties) | set(rain_objs) | {cam}
    keys = {o.name: o for o in track}
    rec = {o.name: {"loc": [], "rot": [], "scale": []} for o in track}
    rec_hide = {o.name: [] for o in objs}
    # ---------- pass 1: sample every frame ----------
    for lf in range(dur_frames):
        update(lf)
        for o in track:
            r = rec[o.name]
            r["loc"].append(tuple(round(v, 6) for v in o.location))
            r["rot"].append(tuple(round(v, 6) for v in o.rotation_euler))
            r["scale"].append(tuple(round(v, 6) for v in o.scale))
        for o in objs:
            rec_hide[o.name].append(bool(o.hide_render))
        if lf % 25 == 0:
            print(f"{log_prefix} sampled {lf + 1}/{dur_frames}", flush=True)
    # ---------- pass 2: write keyframes ----------
    n_keys = 0
    for name, o in keys.items():
        r = rec[name]
        for prop, vals in (("location", r["loc"]), ("rotation_euler", r["rot"]), ("scale", r["scale"])):
            first = vals[0]
            if all(v == first for v in vals):
                continue
            for lf, v in enumerate(vals):
                if lf == 0 or v != vals[lf - 1]:
                    setattr(o, prop, v)
                    o.keyframe_insert(prop, frame=lf)
                    n_keys += 1
            # leave object at frame-0 pose for cleanliness
            setattr(o, prop, first)
        set_interpolation(o, hide=False)
    hide_animated = 0
    for o in objs:
        vals = rec_hide[o.name]
        first = vals[0]
        if all(v == first for v in vals):
            continue
        hide_animated += 1
        # key every frame for visibility-animated objects so even Bezier/Linear
        # interpolation cannot flip a boolean mid-interval
        for lf, v in enumerate(vals):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=lf)
            n_keys += 1
        set_interpolation(o, hide=True)
        o.hide_render = first
    scene.frame_start = 0
    scene.frame_end = max(0, dur_frames - 1)
    scene.frame_set(0)
    print(f"{log_prefix} baked {n_keys} keys, {hide_animated} visibility-animated objects", flush=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="output/riddle_reel_en.blend")
    ap.add_argument("--preset", default="standard", choices=["preview", "standard", "final", "4k"])
    ap.add_argument("--no-bake", action="store_true")
    ap.add_argument("--shots", default=None, help="comma separated shot ids (debug subset)")
    args = ap.parse_args(argv)

    import bpy
    import draw
    import shots as shots_mod

    rp = config.render_plan(args.preset)
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shots_filter = None
    if args.shots:
        shots_filter = {s.strip() for s in args.shots.split(",") if s.strip()}

    # start from a clean factory file and remove the default scene later
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t_all = time.time()

    def _newname(base):
        return base

    for s in config.SHOTS:
        if shots_filter and s["id"] not in shots_filter:
            continue
        t0 = time.time()
        scene = bpy.data.scenes.new(f"{s['index']:02d}_{s['id']}_{s['slug']}")
        # link all objects/cameras built by draw.* into this scene (works headless)
        draw._STATE.update({"zbase": 0.0, "seq": 0, "target_scene": scene})
        scene.render.engine = "CYCLES"
        draw.setup_render(scene, rp["width"], rp["height"], rp["samples"])
        cam = draw.make_camera(scene)
        update = shots_mod.build_shot(s["id"], scene, cam)
        update(max(0, min(s["frames"] - 1, int(s["frames"] * 0.5))))
        if not args.no_bake:
            bake_scene(scene, update, cam, s["frames"], log_prefix=f"[blend {s['id']}]")
        else:
            update(max(0, min(s["frames"] - 1, int(s["frames"] * 0.5))))
        print(f"[blend] {s['id']} ({scene.name}) built in {time.time() - t0:.1f}s, "
              f"{len(scene.objects)} objects", flush=True)

    # remove any leftover empty scenes with no objects
    for sc in list(bpy.data.scenes):
        if len(sc.objects) == 0 and sc.name not in {f"{s['index']:02d}_{s['id']}_{s['slug']}" for s in config.SHOTS}:
            bpy.data.scenes.remove(sc)

    # pick first shot scene as active
    names = [f"{s['index']:02d}_{s['id']}_{s['slug']}" for s in config.SHOTS]
    for nm in names:
        sc = bpy.data.scenes.get(nm)
        if sc is not None:
            try:
                bpy.context.window.scene = sc
            except Exception:
                pass
            break

    # add a text datablock with usage notes
    try:
        txt = bpy.data.texts.new("README_riddle_reel_en")
        txt.write(
            "Riddle Reel EN - Blender reconstruction source file\n"
            "===================================================\n"
            "22 scenes, one per shot (01_s01_ext_building .. 22_s22_closeup_aha).\n"
            "Open the scene you want in the top-bar Scene selector, then render\n"
            "the animation or scrub the timeline (30 fps).\n"
            f"Resolution: {rp['width']}x{rp['height']}, Cycles CPU, {rp['samples']} samples.\n"
            "Animated properties were baked per frame from scripts/shots.py.\n"
            "The floor readout text in S18 keeps its initial value ('10') in this\n"
            "file; the rendered film animates it via scripts/shots.py.\n"
            "Final film: rendered by scripts/render.py on GitHub Actions.\n"
        )
    except Exception as e:
        print("README text block skipped:", e)

    bpy.ops.wm.save_as_mainfile(filepath=str(out_path), compress=True)
    size_mb = out_path.stat().st_size / 1e6
    print(f"[blend] SAVED {out_path} ({size_mb:.1f} MB) in {time.time() - t_all:.1f}s")
    return 0


if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    sys.exit(main(argv))
