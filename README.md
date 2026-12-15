# Riddle Reel EN — “Why only the 7th floor?”

An English reconstruction of **ZhortiQ’s** Moroccan-Darija elevator riddle Reel
([`DgXZqTAoe9j`](https://www.instagram.com/reel/DgXZqTAoe9j/), published 2026-11-30), rebuilt as a
procedural **2D flat-vector animation in Blender** and rendered with Cycles on GitHub Actions.

> A man lives on the 10th floor. Every day he takes the lift only to the 7th and climbs the rest.
> On rainy days — or whenever someone is with him — he rides all the way up. The lift and every
> button work perfectly. Why?

* **Final video:** 1080 × 1920 (9:16) · 30 fps CFR · 59.40 s · 1,782 frames · H.264 High (yuv420p, CRF 17) · AAC 192 kbps 48 kHz stereo · English captions burned in · original synthesized music/SFX · English narration (`edge-tts`, `en-US-GuyNeural`). 45.57 MB · SHA-256 `34e837c2d9e1b7334ca8602a4e1bb60a2f21f541e2ae088318c91c01c6afade1`.
* **QC:** all 14 checks pass (`docs/final_report.md`); delivery run [#49619641736](https://github.com/redonemakhlouf64-cyber/riddle-reel-en/actions/runs/49619641736).
* **No source material is reused:** every set, prop, character, frame, note and sound effect is generated from scratch. The reference Reel is used only for analysis and is not redistributed.
* **Cut-for-cut edit:** 22 shots matching the reference’s scene changes, same story order, same ending on the unanswered question.

## Deliverables

| Item | Path |
|------|------|
| Final MP4 (1080×1920) | [`release v1.0-en`](https://github.com/redonemakhlouf64-cyber/riddle-reel-en/releases/tag/v1.0-en) · `output/riddle_reel_en_final.mp4` |
| Blender master file (22 keyframed scenes) | release asset · `output/riddle_reel_en.blend` |
| Python source (modular) | `scripts/*.py` |
| English narration script + timings | [`docs/narration_script.md`](docs/narration_script.md) |
| Scene-by-scene report | [`docs/scene_report.md`](docs/scene_report.md) |
| Technical comparison vs. reference | [`docs/technical_comparison.md`](docs/technical_comparison.md) |
| Render configuration / shard plan | [`docs/render_config.md`](docs/render_config.md), `config/plan_final.json` |
| Audio files | `audio/mix_final.wav`, `audio/mix_final.mp3`, `audio/audio_report.json`, `narration/narration_full.wav` |
| Captions | `captions/en.ass` |
| Final report + QC | `docs/final_report.md`, `output/finalize_report.json` |
| CI workflows | `.github/workflows/render.yml`, `.github/workflows/stills.yml` |

## Repository layout

```
scripts/
  config.py          # single source of truth: 22 shots, 28 narration lines, presets
  draw.py            # 2D drawing layer on Blender (emission materials, curves, text, camera)
  characters.py      # hero + neighbour rigs, faces, limbs, umbrella, pointing hand
  sets.py            # lobby, panel, hallway, stairs, lift interior, street, facade, rain
  shots.py           # 22 shot builders + per-frame animation closures
  render.py          # shard plan, storyboard/stills, Cycles frame renderer
  export_blend.py    # bakes all shots into one .blend with 22 keyframed scenes
  make_narration.py  # edge-tts narration, silence-trimmed and rate-fitted per line
  make_captions.py   # ASS English captions with key-phrase highlights
  make_audio.py      # original music + SFX synthesis and final mix (numpy)
  finalize.py        # two-pass loudness, H.264 encode, caption burn-in, QC + contact sheets
tests/test_plan.py   # pure-Python checks (timing, shards, line windows, captions)
.github/workflows/   # sharded render / stills workflows
docs/, config/, audio/, narration/, captions/, assets/
```

## Reproduce

### 1. Local prerequisites

* Blender **4.5.17** (the scripts target the 4.x API; CI pins 4.5.17)
* Python 3.11+ with `numpy`, `edge-tts` (audio/narration only)
* `ffmpeg`/`ffprobe` with libass, DejaVu fonts (`fonts-dejavu-core`)

```bash
pip install numpy edge-tts
sudo apt-get install ffmpeg fonts-dejavu-core       # Debian/Ubuntu
python -m unittest discover -s tests -v
```

### 2. Storyboard / stills (fast visual checks)

```bash
blender -b --python scripts/render.py -- --storyboard --preset preview --out output/stills
blender -b --python scripts/render.py -- --stills "s03:30,s13:60,s22:20" --preset preview --out output/stills
```

### 3. Full render, sharded

```bash
# one shard (i of N); resume skips existing frames
blender -b --python scripts/render.py -- --preset final --num-shards 24 --shard-index 0 \
        --out output/frames --resume
# or all shots sequentially in one process
blender -b --python scripts/render.py -- --preset final --bake-all --out output/frames --resume
```

Presets: `preview` 540×960 (4 spp), `standard` 1080×1920 (10 spp), `final` 1080×1920 (20 spp),
`4k` 2160×3840 (16 spp). Cycles CPU, 1 max bounce, 32 transparent bounces, OpenImageDenoise, Standard view transform.
The 4K preset is provided for future use but was not rendered here: the PNG frame set is ~4× the 1080p
artifact bandwidth and the deliverable would exceed practical GitHub artifact limits without any
real editorial benefit for a 9:16 social video. We do **not** upscale 1080p.

### 4. Narration, audio, captions

```bash
python scripts/make_narration.py            # edge-tts -> narration/lines + narration_full.wav
python scripts/make_audio.py                # original music/SFX + mix -> audio/mix_final.wav/.mp3
python scripts/make_captions.py             # -> captions/en.ass
```

`make_narration.py` removes edge-tts’ leading/trailing silence, measures the actual speech, and
adjusts the rate per line (clamped to a natural range) so each line fits its original timing slot.
`make_audio.py` synthesizes a D-Hijaz-flavoured plucked-string groove, bass, soft pad, dum/tek/shaker
percussion, lift chime, button ticks, door slides and rain beds entirely with numpy, ducks the music
under speech and writes the final stereo mix at 48 kHz.

### 5. Finalize (encode + QC)

```bash
python scripts/finalize.py --preset final \
  --frames output/frames --audio audio/mix_final.wav --ass captions/en.ass \
  --out output/riddle_reel_en_final.mp4 \
  --report output/finalize_report.json --sheets output/sheets
```

This verifies all 1,782 frames, applies two-pass EBU R128 normalization (−14 LUFS / −1.5 dBTP),
encodes H.264 High yuv420p 30 fps with `+faststart`, burns in the ASS captions with libass, checks
stream parameters/frame count/AV sync, performs a full decode pass and black/freeze scans, writes
SHA-256, and builds contact sheets (one frame every 2 s + three 1 fps sheets + a caption spot-check).

### 6. GitHub Actions

`render.yml` (workflow dispatch):

1. **plan** — splits the timeline into N contiguous, balanced frame shards and emits a matrix.
2. **render** — one job per shard, cached Blender install, renders PNG frames, uploads artifacts.
3. **finalize** — downloads all shards, encodes + burns captions + runs QC, uploads the MP4/report/sheets.
4. **blend** — bakes every shot into a single `.blend` with 22 scenes, smoke-tests it, uploads it.

`stills.yml` renders a 22-shot storyboard or arbitrary shot-local frames at low resolution for review.

## Quality control

The final QC report (`output/finalize_report.json`) must show all checks green:
codec/pixel format, exact width/height, 30/1 fps, 1,782 frames, 59.40 s video/audio, AAC 48 kHz stereo,
clean decode, no black segments, and an A/V duration delta < 50 ms. Freeze detection is advisory
(the single flagged beat in an early preview — the button panel — was fixed by adding a slow camera drift).

Contact sheets and the caption spot-check are uploaded with the final artifact for visual review of
continuity, subtitle placement and highlight colours.

## Credits and legal notes

* Reconstruction, code, English adaptation, original music/SFX: generated for this project.
* Original Reel: **ZhortiQ** (Instagram), used only as an analytical reference; no footage, audio,
  artwork or text is copied into the deliverable.
* Voice: Microsoft Edge neural TTS (`en-US-GuyNeural`) via `edge-tts`; review Microsoft’s terms before
  commercial use.
* Fonts: DejaVu Sans Bold (Bitstream Vera license).
* The riddle text is a short, commonly retold brain-teaser; the English wording here is an original
  translation/adaptation.
