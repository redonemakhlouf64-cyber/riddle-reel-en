# Technical Comparison — Reference Reel vs. English Reconstruction

Reference: **ZhortiQ**, Instagram Reel [`DgXZqTAoe9j`](https://www.instagram.com/reel/DgXZqTAoe9j/), published 2026-11-30.
Reconstruction: this repository (`riddle-reel-en`), 2026-12.

## 1. Delivery specifications

| | Reference Reel | English reconstruction |
|---|---|---|
| Container / codecs | MP4 · VP9 video + AAC audio | MP4 · H.264 High video + AAC audio |
| Resolution | 1080 × 1920 (9:16) | 1080 × 1920 (9:16) |
| Frame rate | 30 fps, 1,782 frames | 30 fps CFR, 1,782 frames (no interpolation) |
| Duration | 59.400 s | 59.400 s |
| Video bitrate | ≈ 1.52 Mbps (VP9) | ≈ 8–12 Mbps (H.264 CRF 17, final) |
| Pixel format / colour | VP9 4:2:0 | yuv420p, BT.709 primaries/transfer/matrix |
| Audio | AAC 44.1 kHz stereo, ≈ 68 kbps | AAC 48 kHz stereo, 192 kbps, −14 LUFS / −1.5 dBTP |
| Size | 11.8 MB | See `output/finalize_report.json` (release asset) |
| Captions | burned-in Arabic (Darija) | burned-in English (ASS/libass) |
| Narration | Moroccan Darija voice-over | English neural voice (`en-US-GuyNeural`), rate-fitted per line |
| Music/SFX | source audio | 100 % original numpy synthesis |

The reconstruction intentionally keeps the source’s vertical 9:16 format, exact duration and 30 fps
cadence, so it can be compared frame-for-frame. Nothing is upscaled.

## 2. Story and edit fidelity

* **Same story, same order, same ending.** Man on the 10th floor; daily 7th-floor lift ride; walks
  down and to work; returns to 7 and climbs three floors; on rainy days or with anyone he rides to 10;
  the lift and all buttons work; the question is posed; comments are invited; “no cheating”.
  The answer is **not** revealed, matching the source.
* **28 English narration lines**, aligned to the source’s spoken segments. Original segment starts
  (from the ASR pass) were mapped to our line windows with at most a few tenths of a second of
  adjustment to keep English natural. Speech ends at 59.17 s, leaving a short music tail before 59.40 s.
* **22 shots**, cut at the same story beats as the reference. Original cut points detected on the
  source (`ffmpeg` scene score ≥ 0.35): 0.10, 2.43, 3.60, 4.97, 6.17, 6.87, 11.43, 14.17, 15.57,
  16.83, 26.53, 28.83, 31.67, 34.77, 37.07, 38.27, 42.10, 45.47, 48.87, 55.10, 58.07 s. Our edit
  uses whole-frame boundaries (30 fps) at the same narrative transitions.
* **Pacing preserved:** the button-press close-up, the stair climb, the rain sequence, the neighbour
  reveal, the all-buttons sequence and the final finger-raise all occupy their original slots.

### Narration localisation

The source is spoken in **Moroccan Darija**, not Modern Standard Arabic: e.g. *النهار* (“day”),
*الشتاء* (“rain”, literally winter), *نيشاً* (“straight”), *بحال جارو* (“like his neighbour”),
*خدم زيان* (“works well”), *بطونات* (“buttons”), *بلأ ما تغش* (“without cheating”). The ASR pass
returned a mixed MSA/Darija transcript, which was manually checked against the audio and the visual
storyboard. English lines are a **sense-for-sense adaptation**, not a word-for-word gloss; lines 3,
18 and 23–26 were tightened slightly so they fit 1.3–2.6 s slots at a natural rate. All key facts and
the rhetorical structure are retained. See `docs/narration_script.md`.

## 3. Visual fidelity

| Element | Reference | Reconstruction |
|---|---|---|
| Overall style | flat 2D cut-out cartoon, paper-like layers | procedural flat 2D vector style, orthographic camera, emission shaders |
| Hero | round white head, brown bowl hair, round black glasses, light-blue denim jacket, red/orange vertically striped shirt, navy stick limbs, brown briefcase | same palette and silhouette; custom face rig (normal/wide/tired/happy/closed eyes; neutral/smile/grin/talk/tired/o/hmm mouths) |
| Neighbour | white beard, white cap with green band, cream djellaba with mustard vertical stripes, slippers | same costume and proportions; waving/talking rig |
| Ground lobby | grey lift doors + dark frame, orange **RDC** indicator, zellige wainscot, wood trim, terrazzo floor with teal strip, framed sunset art, gold/teal plaque, wall button panel | rebuilt with **G** indicator and **GROUND** plaque (English localisation); all layout elements retained |
| 10th-floor hallway | teal apartment door **10A**, tiled wainscot, warm light | same door plaque **10A**, same composition |
| Exterior | colourful 10-storey building with balconies, shutters, laundry, palms | procedural facade with 9 balcony floors + terrace, shutters, laundry, palms, birds, clouds; crane-down opening |
| Street | zellige entrance, green awning, brick wall, tiled pavement, red curb, palms, café | rebuilt with **CAFÉ** and **ÉPICERIE** signs; same street geography and warm palette |
| Stairwell | switchback flights, handrail, floor medallions | three flights with 8/9/10 medallions and **UP** sign |
| Lift interior | warm wood cab, mirror, handrail, button column, floor display, “DING!” | same elements; 10→9→8→7 countdown, chime, sparkles |
| Button panel | 10…1, RDC, **OK**; amber buttons | 10…1, **G**, **OK → ?**; same physical layout and press interaction |
| Rain | cool desaturated street/lobby, rain streaks | rain layers (background + foreground), wet palette, umbrella, rain beds in the mix |
| Ending | hero grins and raises a finger | close-up grin, wink, raised finger, sparkles, “no cheating!” |

### Deliberate localisation / deviations

* **RDC → G**, plaques **GROUND / FLOOR 07 / FLOOR 10**, **10A** kept, **OK/?** kept. This is the
  requested English localisation while preserving the Moroccan visual setting.
* Shop signage is rendered as **CAFÉ / ÉPICERIE** (French–Moroccan flavour) rather than source Arabic
  lettering, because the reconstruction is English-facing and uses the DejaVu font family.
* Art is a **respectful procedural homage**, not a traced copy: silhouettes, palettes and staging
  match, while line work, faces, textures and typography are built from scratch. Some background
  detail is simplified to keep the vector look clean at 1080p.
* Character lip-sync is indicative (open/closed mouth talk loop keyed to speech activity), not
  phoneme-accurate; this matches the stylised cut-out idiom.
* The voice is neural TTS, not a human impression. Rate and pauses were fitted to the source timing;
  timbre and accent are necessarily different.
* **Music and SFX are original**: a D-Hijaz-flavoured plucked-string groove (102 BPM), bass, pad,
  dum/tek/shaker percussion, plus lift chime, button ticks, door slides, sparkles and rain beds.
  The source audio is never reused. Music is ducked −0.58 under speech.

## 4. Camera, motion and animation

The source appears to be assembled from generated/animated 2D clips with narration. The reconstruction
uses a deterministic per-frame animation system rather than AI video generation:

* an **orthographic camera** (1 unit = 100 px at 1080p) with scripted crane-down, push-ins, pans and
  parallax-free flat staging that matches the 2D look;
* **22 shot builders** with per-frame closures for walk cycles, blinks, talking mouths, brow raises,
  door slides, button lights, rain fall, sparkles and lift floor countdown;
* **no flicker or morphing**: geometry is stable across frames; emissive flat materials and
  OpenImageDenoise remove stochastic grain from stacked transparent overlays;
* **seeded randomness** for grain, rain, texture flecks and sparkles, so shards render deterministically.

## 5. Quality and verification

* Exact frame count (1,782) and constant 30 fps verified by `ffprobe` (`nb_read_frames`).
* A/V durations equal to 59.400 s; delta < 50 ms.
* Full decode pass with no errors; black-frame scan clean.
* Freeze detection advisory only: an early preview flagged a 0.77 s static button-panel beat; it was
  fixed by extending the camera drift through the button sequence. The final render is re-checked.
* Two-pass EBU R128 loudness to −14 LUFS / −1.5 dBTP for social-platform consistency.
* Contact sheets (one frame every 2 s, three 1 fps sections) and a caption spot-check sheet are
  generated from the encoded MP4, not from intermediate stills, so they verify the delivered file.
* SHA-256 checksums are produced for the MP4 and the `.blend`.

## 6. Honest limitations

* Not a pixel-identical reproduction: character art, textures, typography and some props are
  rebuilt and will differ in small details (e.g. face geometry, exact zellige patterns, sign wording).
* English narration changes the sound and rhythm of the original Darija delivery; timing is matched,
  not the voice.
* 4K is available as a preset but was not rendered: artifact size/bandwidth would grow ~4× for little
  benefit on a 9:16 social deliverable, and we do not fake upscale.
* The source Reel is not redistributed; only the independently generated reconstruction is published.
