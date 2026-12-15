"""Generate the burned-in English caption track (ASS) from config.LINES.

Usage: python scripts/make_captions.py [--out captions/en.ass]

The ASS uses a 1080x1920 PlayRes so it scales cleanly for the 540x960 preview
and 2160x3840 4K presets as well (libass scales by video height).  A handful
of key phrases ("tenth floor", "seventh floor", "rainy day", "no cheating!")
are highlighted in a warm gold that matches the film palette.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config  # noqa: E402

# phrase -> palette hex (first match on the *caption* text, case-insensitive)
HIGHLIGHTS = {
    "tenth floor": "#F2C14E",
    "seventh floor": "#F2C14E",
    "rainy day": "#6FC7E8",
    "every single button": "#6FC7E8",
    "no cheating!": "#F26B4E",
}


def bgr(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{b}{g}{r}&".upper()


def ass_time(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def fmt_caption(text: str, highlight_phrases=True) -> str:
    # captions in config already contain manual line breaks ("\n")
    lines = text.split("\n")
    out_lines = []
    for ln in lines:
        if highlight_phrases:
            done = False
            for phrase, col in HIGHLIGHTS.items():
                if done:
                    break
                m = re.search(re.escape(phrase), ln, flags=re.IGNORECASE)
                if m:
                    before, hit, after = ln[: m.start()], ln[m.start(): m.end()], ln[m.end():]
                    ln_ass = (esc(before) + "{\\c" + bgr(col) + "&}" + esc(hit) +
                              "{\\c&HFFFFFF&}" + esc(after))
                    done = True
                    break
            if not done:
                ln_ass = esc(ln)
        else:
            ln_ass = esc(ln)
        out_lines.append(ln_ass)
    return "\\N".join(out_lines)


def build_ass(lines=None) -> str:
    lines = lines or config.LINES
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {config.WIDTH}
PlayResY: {config.HEIGHT}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
Title: Riddle Reel EN - English captions

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,58,&H00FFFFFF,&H000000FF,&H00141414,&H96000000,-1,0,0,0,100,100,0.4,0,1,5,2.2,2,56,56,292,1
Style: CaptionTop,DejaVu Sans,54,&H00FFFFFF,&H000000FF,&H00141414,&H96000000,-1,0,0,0,100,100,0.4,0,1,4.5,2,8,56,56,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for l in lines:
        txt = fmt_caption(l["caption"])
        start = ass_time(l["start"])
        end = ass_time(l["end"])
        ev.append(f"Dialogue: 0,{start},{end},Caption,,0,0,0,,{{\\fad(110,110)}}{txt}")
    return header + "\n".join(ev) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(config.ROOT / "captions" / "en.ass"))
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_ass(), encoding="utf-8")
    print(f"[captions] wrote {out} ({len(config.LINES)} events)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
