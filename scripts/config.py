"""Single source of truth for timing, captions and render configuration.

Pure Python (no bpy) so it can be imported by tests, narration/audio
generators, caption maker and the finalizer on any host.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FPS = 30
WIDTH = 1080
HEIGHT = 1920
DURATION_S = 59.4
TOTAL_FRAMES = 1782  # 59.4 s * 30 fps

# World canvas: 1 unit = 100 px at 1080x1920 (ortho_scale 19.2 == 19.2 units high)
VIEW_W = 10.8
VIEW_H = 19.2

# ---------------------------------------------------------------------------
# Shots.  Times in seconds, aligned to the reference Reel's edit + narration.
# ---------------------------------------------------------------------------
SHOT_DEFS = [
    # (id, slug, start_s, end_s, description)
    ("s01", "ext_building",     0.000,  2.433, "Establishing: colourful 10-storey apartment building, hero waves from the 10th-floor balcony; camera cranes down the facade."),
    ("s02", "lobby_gf_walk",    2.433,  4.967, "Ground-floor lobby (RDC -> G). Hero walks to the lift with his briefcase; doors slide open."),
    ("s03", "panel_7",          4.967,  8.000, "Button-panel close-up: finger presses 7; the 7 button lights amber and the OK display confirms."),
    ("s04", "hall_10a",         8.000, 11.433, "10th-floor hallway. Hero walks past door 10A and the lift, heading to work."),
    ("s05", "street_day",      11.433, 15.567, "Sunny street: Moroccan zellige entrance, green awning, brick wall; hero strides to work, camera tracks."),
    ("s06", "lobby_gf_return", 15.567, 16.833, "Evening ground-floor lobby. Hero returns from work; lift doors open and he steps in."),
    ("s07", "lobby_7",         16.833, 19.000, "7th-floor lift lobby. Hero steps out of the lift on floor 7."),
    ("s08", "stairs_climb",    19.000, 22.000, "Stairwell. Hero climbs flight after flight on foot, passing floor markers 8 and 9; camera follows up."),
    ("s09", "hall_10a_arrive", 22.000, 24.333, "10th floor. Hero reaches apartment 10A, wipes his brow and opens the door."),
    ("s10", "closeup_tired",   24.333, 26.500, "Close-up at door 10A: hero sighs, glances at the camera and shrugs - what is going on?"),
    ("s11", "street_rain",     26.500, 28.833, "Rainy street. Cool blue palette, falling rain, puddles; hero walks under a red umbrella."),
    ("s12", "lobby_gf_rain",   28.833, 31.667, "Ground-floor lobby. Hero arrives dripping under his closed umbrella, presses the lift button, doors open."),
    ("s13", "lobby_neighbor",  31.667, 34.767, "Ground-floor lobby. Lift doors open on the neighbour (green cap, white beard, striped djellaba); hero looks up, neighbour waves."),
    ("s14", "walk_together",   34.767, 37.067, "Neighbour and hero walk into the lift together; doors begin to close."),
    ("s15", "stairs_alone",    37.067, 38.267, "Quick insert: hero alone trudging up the stairs."),
    ("s16", "doors_close",     38.267, 40.500, "Ground-floor lobby: the closed lift doors; indicator reads G. Slow push-in on the working lift."),
    ("s17", "panel_all",       40.500, 45.467, "Button-panel close-up: every button G..10 lights up in sequence; OK display flips to a question mark."),
    ("s18", "elevator_in",     45.467, 48.867, "Inside the lift: hero alone with his briefcase, thinking; the lift reaches 7, doors open."),
    ("s19", "lobby_7_leave",   48.867, 52.100, "7th-floor lobby: hero steps out, walks to the STAIRS door and exits."),
    ("s20", "lobby_10_neigh",  52.100, 55.100, "10th-floor lobby, rainy window: neighbour and hero arrive together, chatting happily."),
    ("s21", "lobby_10_think",  55.100, 57.467, "10th-floor lobby: hero alone in front of the closed lift, thinking hard."),
    ("s22", "closeup_aha",     57.467, 59.400, "Close-up: hero grins, raises his finger with a wink - Aha! Answer in the comments."),
]


def _frames(t: float) -> int:
    return int(round(t * FPS))


SHOTS = []
for _i, (_id, _slug, _t0, _t1, _desc) in enumerate(SHOT_DEFS):
    _f0, _f1 = _frames(_t0), _frames(_t1)
    SHOTS.append({
        "index": _i + 1, "id": _id, "slug": _slug,
        "start_s": _t0, "end_s": _t1,
        "start_frame": _f0,          # inclusive, global 0-based
        "end_frame": _f1,            # exclusive
        "frames": _f1 - _f0,
        "description": _desc,
    })
assert SHOTS[0]["start_frame"] == 0
assert SHOTS[-1]["end_frame"] == TOTAL_FRAMES
for _a, _b in zip(SHOTS, SHOTS[1:]):
    assert _a["end_frame"] == _b["start_frame"], (_a["id"], _b["id"])

SHOT_BY_ID = {s["id"]: s for s in SHOTS}
SHOT_BY_SLUG = {s["slug"]: s for s in SHOTS}

# ---------------------------------------------------------------------------
# English narration (localisation of the reference's spoken MSA narration) and
# burned-in English captions.  One caption per narration line; "caption" may
# contain "\n" for a controlled two-line break.
# ---------------------------------------------------------------------------
LINES = [
    {"id": 1,  "start": 0.12,  "end": 2.25,  "text": "A man lived on the tenth floor.",
     "caption": "A man lived on the tenth floor."},
    {"id": 2,  "start": 2.32,  "end": 4.82,  "text": "But the strange thing is, every day,",
     "caption": "But the strange thing is,\nevery day,"},
    {"id": 3,  "start": 4.86,  "end": 6.95,  "text": "he takes the elevator only to the seventh floor.",
     "caption": "he takes the elevator\nonly to the seventh floor."},
    {"id": 4,  "start": 7.34,  "end": 9.90,  "text": "Every morning, this man leaves his home,",
     "caption": "Every morning,\nthis man leaves his home,"},
    {"id": 5,  "start": 9.98,  "end": 11.18, "text": "gets into the elevator,",
     "caption": "gets into the elevator,"},
    {"id": 6,  "start": 11.22, "end": 13.64, "text": "rides down, and walks to work as usual.",
     "caption": "rides down, and walks to work as usual."},
    {"id": 7,  "start": 13.72, "end": 15.55, "text": "But when he comes back from work,",
     "caption": "But when he comes back from work,"},
    {"id": 8,  "start": 15.60, "end": 16.76, "text": "he gets into the elevator",
     "caption": "he gets into the elevator"},
    {"id": 9,  "start": 16.82, "end": 18.95, "text": "and rides up to the seventh floor,",
     "caption": "and rides up to the seventh floor,"},
    {"id": 10, "start": 19.00, "end": 22.08, "text": "then climbs three more floors on foot, in the stairwell,",
     "caption": "then climbs three more floors\non foot, in the stairwell,"},
    {"id": 11, "start": 22.14, "end": 23.82, "text": "until he reaches his apartment.",
     "caption": "until he reaches his apartment."},
    {"id": 12, "start": 24.36, "end": 26.40, "text": "But the strange thing in this story",
     "caption": "But the strange thing in this story"},
    {"id": 13, "start": 26.48, "end": 28.72, "text": "is that on a rainy day,",
     "caption": "is that on a rainy day,"},
    {"id": 14, "start": 28.78, "end": 31.74, "text": "he takes the elevator straight to the tenth floor.",
     "caption": "he takes the elevator\nstraight to the tenth floor."},
    {"id": 15, "start": 31.82, "end": 33.20, "text": "And when someone is with him,",
     "caption": "And when someone is with him,"},
    {"id": 16, "start": 33.28, "end": 34.88, "text": "like his neighbor, or anyone else,",
     "caption": "like his neighbor, or anyone else,"},
    {"id": 17, "start": 34.96, "end": 37.22, "text": "he goes straight up to the tenth floor.",
     "caption": "he goes straight up to the tenth floor."},
    {"id": 18, "start": 37.32, "end": 38.55, "text": "Otherwise, he takes the stairs.",
     "caption": "Otherwise, he takes the stairs."},
    {"id": 19, "start": 38.64, "end": 40.22, "text": "And stranger than all of that:",
     "caption": "And stranger than all of that:"},
    {"id": 20, "start": 40.32, "end": 42.22, "text": "the elevator works perfectly,",
     "caption": "the elevator works perfectly,"},
    {"id": 21, "start": 42.30, "end": 44.08, "text": "every single button works,",
     "caption": "every single button works,"},
    {"id": 22, "start": 44.16, "end": 45.70, "text": "and there is nothing wrong with it.",
     "caption": "and there is nothing wrong with it."},
    {"id": 23, "start": 46.30, "end": 48.90, "text": "So here is the question: why does this man,",
     "caption": "So here is the question:\nwhy does this man,"},
    {"id": 24, "start": 49.00, "end": 50.80, "text": "when he is all alone, ride only to the seventh floor,",
     "caption": "when he is all alone,\nride only to the seventh floor,"},
    {"id": 25, "start": 50.88, "end": 53.08, "text": "yet on rainy days, or when someone is with him,",
     "caption": "yet on rainy days,\nor when someone is with him,"},
    {"id": 26, "start": 53.16, "end": 54.84, "text": "he goes all the way up to the tenth?",
     "caption": "he goes all the way up to the tenth?"},
    {"id": 27, "start": 54.96, "end": 57.70, "text": "If you have solved the riddle, write your answer in the comments.",
     "caption": "If you have solved the riddle,\nwrite your answer in the comments."},
    {"id": 28, "start": 57.80, "end": 59.28, "text": "And please, no cheating!",
     "caption": "And please, no cheating!"},
]


def shot_at_global_frame(global_frame: int) -> dict:
    for s in SHOTS:
        if s["start_frame"] <= global_frame < s["end_frame"]:
            return s
    raise IndexError(global_frame)


def render_plan(preset: str = "final") -> dict:
    presets = {
        "preview": {"width": 540, "height": 960, "samples": 4},
        "standard": {"width": 1080, "height": 1920, "samples": 6},
        "final": {"width": 1080, "height": 1920, "samples": 10},
        "4k": {"width": 2160, "height": 3840, "samples": 10},
    }
    p = presets[preset]
    return {
        "width": p["width"], "height": p["height"], "samples": p["samples"],
        "fps": FPS, "frame_count": TOTAL_FRAMES, "duration_seconds": DURATION_S,
        "preset": preset, "shots": SHOTS, "lines": LINES,
    }


def save_json(path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
