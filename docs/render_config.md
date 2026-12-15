# Render Configuration

Canonical values live in [`scripts/config.py`](../scripts/config.py); the generated shard plan for the
delivered render is committed as [`config/plan_final.json`](../config/plan_final.json) (with the
GitHub Actions matrix in `config/matrix_final.json`).

## Timeline

| | |
|---|---|
| Duration | 59.400 s |
| FPS | 30 (constant frame rate, no retiming/interpolation) |
| Frames | 1,782 (`f_00000.png` … `f_01781.png`) |
| Canvas | 10.8 × 19.2 world units (1 unit = 100 px at 1080 × 1920) |
| Shots | 22 contiguous, cut-for-cut with the reference edit |
| Narration lines | 28 (see `docs/narration_script.md`) |

## Quality presets

| Preset | Resolution | Samples | Denoise | Use |
|---|---|---|---|---|
| `preview` | 540 × 960 | 4 | OIDN | storyboard / stills / fast full-pipeline smoke test |
| `standard` | 1080 × 1920 | 10 | OIDN | `.blend` bake, medium renders |
| **`final`** | **1080 × 1920** | **20** | **OIDN** | **delivered MP4** |
| `4k` | 2160 × 3840 | 16 | OIDN | future use; intentionally not rendered (artifact bandwidth) |

Cycles CPU settings: max bounces 1, diffuse/glossy/transmission/volume bounces 0, transparent max
bounces 32, adaptive sampling off, denoiser OpenImageDenoise (prefilter FAST), view transform Standard,
pixel filter Blackman–Harris, film transparent off. Flat emission shaders make the render noise-free in
lit areas; OIDN removes residual grain from semi-transparent overlays (tint, glows, flags).

## Sharding

`scripts/render.py --plan N --preset P` splits **global frame indices** into N contiguous, balanced
ranges (74–75 frames each for N=24). Each shard groups its frames by shot and builds each shot scene
once, then renders only its local frames. This keeps every shard’s workload even and avoids duplicate
scene construction. The GitHub Actions workflow emits the matrix directly from this plan.

```
python scripts/render.py --plan 24 --preset final \
  --plan-out config/plan_final.json --matrix-out config/matrix_final.json
```

Per-shard rendering is resumable: `--resume` skips existing non-empty `f_XXXXX.png` files, so a failed
or cancelled shard can be re-run without redoing completed frames.

## Encoding & audio (finalize.py)

| Setting | Value |
|---|---|
| Video | H.264 High, yuv420p, CRF 17, preset slow, level 4.2, GOP 60, B-frames 2 |
| Rate control | CRF 17 (quality-targeted) |
| Colour | BT.709 primaries/transfer/matrix tagged |
| Audio | AAC-LC, 192 kbps, 48 kHz, stereo |
| Loudness | two-pass EBU R128: I = −14 LUFS, TP = −1.5 dBTP, LRA = 11 |
| Captions | ASS burned in with libass (`captions/en.ass`, DejaVu Sans Bold, 1080×1920 PlayRes) |
| Container | MP4 with `+faststart` |
| Duration | fixed `-t 59.400`, `-frames:v 1782` |

## Fonts

DejaVu Sans Bold is loaded from `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`
(`fonts-dejavu-core` on CI), with an optional repository asset override (`assets/DejaVuSans-Bold.ttf`)
or `RIDDLE_FONT` environment variable. The same font is used for in-scene signage and burned captions.

## Determinism

All procedural randomness (grain, terrazzo flecks, zellige variation, rain, sparkles) uses seeded
`random.Random`/`numpy.random.default_rng`. Scene construction and animation are pure functions of
frame number, so any shard can be rendered independently and combined without seams. All shots are
rebuilt from code — no frame is cached or reused from the reference.

## QC gates (must all pass)

* all 1,782 frames present and > 1.5 KB;
* H.264 / yuv420p / 1080 × 1920 / 30/1 fps / 1,782 frames / 59.40 s;
* AAC / 48 kHz / stereo / 59.40 s; A/V delta < 50 ms;
* clean full decode (no ffmpeg errors);
* no black segments (freeze detection is advisory and reviewed visually);
* SHA-256 emitted for the MP4 and for the `.blend`.

## Measured runs

| Run | Preset | Shards | Result |
|---|---|---|---|
| Preview smoke test (run 49597413693) | preview 540×960, 4 spp | 12 | all 1,782 frames in ~2.5 min wall time; encode + QC 50 s; all QC checks pass |
| Delivery render (run 49619641736) | final 1080×1920, 20 spp | 24 | success in 36 min 9 s wall time; encode + QC 118 s; all 14 QC checks pass; no black/freeze segments |
