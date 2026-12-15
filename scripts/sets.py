"""Reusable 2D vector sets for the elevator-riddle reconstruction.

Every set is built from flat emission shapes (gradients, zellige tilework,
terrazzo floors, wood grain, bricks, glass and soft lighting overlays) and
returns a small controls dict (animatable doors, buttons, anchors, ...).
"""
from __future__ import annotations

import math
import random

from draw import (arc, circle, ellipse, ellipse_pts, empty, layer, line,
                  multilines, next_z, poly, rect, ring, rrect, text)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY = "#1B1D2A"
WALL_TOP = "#F7F0E3"
WALL_BOT = "#ECE0CB"
CREAM = "#FBF6E9"
TEAL = "#1F9A97"
BLUE = "#2E63B8"
YELLOW = "#F2C43B"
GREEN = "#4FA35E"
ORANGE = "#F25A2E"
AMBER = "#F6C431"
GOLD = "#E7B642"
GOLD_D = "#9A6A1F"


# ---------------------------------------------------------------------------
# Small math helpers
# ---------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def seg(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def smooth(t, t0, t1, a=0.0, b=1.0):
    return lerp(a, b, ease(seg(t, t0, t1)))


def pulse(t, t0, t1, fade=0.12):
    """0 -> 1 -> 0 window with smooth edges (for presses/highlights)."""
    return ease(seg(t, t0, t0 + fade)) * (1.0 - ease(seg(t, t1 - fade, t1)))


# ---------------------------------------------------------------------------
# Texture helpers
# ---------------------------------------------------------------------------
def _speck_polys(x0, y0, x1, y1, n, rx, ry, seed):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        cx = rnd.uniform(x0, x1)
        cy = rnd.uniform(y0, y1)
        out.append(ellipse_pts(cx, cy, rx * rnd.uniform(0.45, 1.25),
                               ry * rnd.uniform(0.45, 1.25), seg=8))
    return out


def wall_bg(x0=-3.0, y0=3.2, x1=14.0, y1=22.5, top=WALL_TOP, bottom=WALL_BOT,
            seed=1, n_speck=72):
    """Warm plaster wall with vertical gradient and speckled plaster texture."""
    rect("wall_base", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0,
         bottom, grad=top, grad_mid=lerp_hex(bottom, top, 0.5), grad_axis="Y")
    if n_speck:
        polys = _speck_polys(x0 + 0.1, y0 + 0.2, x1 - 0.1, y1 - 0.2, n_speck,
                             0.055, 0.042, seed)
        # multipoly uses world coordinates; no parent
        multipoly_world("wall_specks", polys, "#D8C8AE", alpha=0.55)


def lerp_hex(a, b, t):
    a = a.lstrip("#")
    b = b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    c = [round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3)]
    return "#" + "".join(f"{v:02X}" for v in c)


def multipoly_world(name, polys, color, **kw):
    """multipoly wrapper that accepts our palette kwargs (alpha etc.)."""
    from draw import multipoly
    return multipoly(name, polys, color, **kw)


def zellige(x0, y0, x1, y1, cell=0.84, seed=0):
    """Moroccan zellige wainscot: cream ground, teal/blue 8-point stars, yellow rosettes."""
    rect("zel_bg", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, CREAM)
    cols = max(1, int(round((x1 - x0) / cell)))
    rows = max(1, int(round((y1 - y0) / cell)))
    cw = (x1 - x0) / cols
    ch = (y1 - y0) / rows
    u = min(cw, ch)
    a_teal, a_blue, b_teal, b_blue, c_yel, c_grn, d_white = [], [], [], [], [], [], []
    a_teal2, a_blue2 = [], []
    for r in range(rows):
        for c in range(cols):
            cx = x0 + (c + 0.5) * cw
            cy = y0 + (r + 0.5) * ch
            hs = u * 0.275
            hd = u * 0.375
            sq = [(cx - hs, cy - hs), (cx + hs, cy - hs), (cx + hs, cy + hs), (cx - hs, cy + hs)]
            di = [(cx, cy - hd), (cx + hd, cy), (cx, cy + hd), (cx - hd, cy)]
            # small dark corner squares make the white ground read as an 8-point star
            if (r + c) % 2 == 0:
                a_teal.append(sq)
                b_blue.append(di)
            else:
                a_blue.append(sq)
                b_teal.append(di)
            # tiny leaf accents between cells
            if (r + c) % 2 == 0:
                a_teal2.append(ellipse_pts(cx, cy + ch / 2, u * 0.075, u * 0.075, seg=8))
            else:
                a_blue2.append(ellipse_pts(cx, cy + ch / 2, u * 0.075, u * 0.075, seg=8))
            if (r * 3 + c * 5 + seed) % 7 == 0:
                c_grn.append(ellipse_pts(cx, cy, u * 0.135, u * 0.135, seg=14))
            else:
                c_yel.append(ellipse_pts(cx, cy, u * 0.135, u * 0.135, seg=14))
            d_white.append(ellipse_pts(cx, cy, u * 0.05, u * 0.05, seg=8))
    multipoly_world("zel_teal", a_teal, "#1C8E8B")
    multipoly_world("zel_blue", a_blue, "#2E63B8")
    multipoly_world("zel_teal_b", b_teal, "#1C8E8B")
    multipoly_world("zel_blue_b", b_blue, "#2E63B8")
    multipoly_world("zel_teal_dot", a_teal2, "#1C8E8B")
    multipoly_world("zel_blue_dot", a_blue2, "#2E63B8")
    multipoly_world("zel_yellow", c_yel, "#F2C43B")
    multipoly_world("zel_green", c_grn, "#4FA35E")
    multipoly_world("zel_white", d_white, "#FBF6E9")


def terrazzo(y_top=3.25, x0=-3.5, x1=14.5, bottom=-6.0, wet=False, seed=3):
    """Polished terrazzo floor with chips and a signature teal inlay strip."""
    h = y_top - bottom
    cy = (y_top + bottom) / 2
    rect("floor_base", (x0 + x1) / 2, cy, x1 - x0, h, "#DED2BF", grad="#F5EEE2",
         grad_mid="#EBE0CF", grad_axis="Y")
    rnd = random.Random(seed)
    groups = {"#D8C8AE": [], "#C4B8A5": [], "#A9CFC8": [], "#DCA57F": [], "#B9A98F": []}
    keys = list(groups.keys())
    for _ in range(120):
        cx = rnd.uniform(x0, x1)
        cy2 = rnd.uniform(bottom, y_top - 0.85)
        ang = rnd.uniform(0, math.pi)
        ln = rnd.uniform(0.10, 0.20) * (1.6 if wet else 1.0)
        dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
        groups[keys[rnd.randrange(len(keys))]].append([(cx - dx, cy2 - dy), (cx + dx, cy2 + dy)])
    for i, (col, lines) in enumerate(groups.items()):
        if lines:
            from draw import _curve_obj
            _curve_obj(f"floor_chips{i}", lines, 0.045, col, alpha=0.85)
    # polished sheen
    ellipse("floor_sheen", (x0 + x1) / 2 - 1.0, y_top - 2.2, 5.2, 0.8, "#FFFFFF", alpha=0.16, seg=28)
    if wet:
        ellipse("floor_puddle", 1.2, 1.3, 2.6, 0.28, "#BFD9E8", alpha=0.35, seg=28)
        ellipse("floor_puddle2", 7.6, 1.9, 1.9, 0.18, "#BFD9E8", alpha=0.28, seg=24)
    # teal strip
    rect("floor_strip", (x0 + x1) / 2, y_top - 0.58, x1 - x0, 0.17, "#45B1AB")
    rect("floor_strip_hi", (x0 + x1) / 2, y_top - 0.525, x1 - x0, 0.045, "#9BE3DC", alpha=0.85)
    rect("floor_strip_dk", (x0 + x1) / 2, y_top - 0.665, x1 - x0, 0.03, "#238A85", alpha=0.7)
    rect("floor_edge", (x0 + x1) / 2, y_top + 0.01, x1 - x0, 0.06, "#8E7C63", alpha=0.8)


def brick_wall(x0, y0, x1, y1, bw=0.95, bh=0.44, seed=1):
    """Warm Moroccan brick wall with clipped running-bond bricks."""
    rect("brick_mortar", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, "#8B4A2E")
    rnd = random.Random(seed)
    cols = int(math.ceil((x1 - x0) / bw)) + 2
    rows = int(math.ceil((y1 - y0) / bh))
    buckets = {"#C97A4E": [], "#BC6A40": [], "#A95B35": [], "#D28A5C": []}
    keys = list(buckets.keys())
    gap = 0.045
    for r in range(rows):
        off = (bw / 2) if (r % 2) else 0.0
        yb = y0 + r * bh
        for c in range(-1, cols):
            xa = x0 + c * bw + off + gap
            xb = xa + bw - 2 * gap
            ya = yb + gap
            yb2 = yb + bh - gap
            if xb <= x0 or xa >= x1 or ya >= y1 or yb2 <= y0:
                continue
            xa2, xb2 = max(xa, x0), min(xb, x1)
            ya2, yb2_ = max(ya, y0), min(yb2, y1)
            if xb2 - xa2 < 0.08 or yb2_ - ya2 < 0.06:
                continue
            key = keys[rnd.randrange(len(keys))]
            buckets[key].append([(xa2, ya2), (xb2, ya2), (xb2, yb2_), (xa2, yb2_)])
    for i, (col, polys) in enumerate(buckets.items()):
        if polys:
            multipoly_world(f"bricks_{i}", polys, col)
    # a few highlight lines on bricks
    hl = []
    for _ in range(max(4, int((x1 - x0) * (y1 - y0) * 0.35))):
        bx = rnd.uniform(x0 + 0.1, x1 - 0.3)
        by = rnd.uniform(y0 + 0.1, y1 - 0.4)
        r = rnd.randrange(rows)
        yb = y0 + (r + 0.86) * bh
        if y0 < yb < y1:
            hl.append([(bx, yb), (min(x1 - 0.05, bx + rnd.uniform(0.2, 0.55)), yb)])
    if hl:
        from draw import _curve_obj
        _curve_obj("brick_hl", hl, 0.035, "#E3A075", alpha=0.55)


def floor_tiles(x0, y0, x1, y1, size=1.15, seed=5, base="#E0CFB0", warm=True):
    """Decorative tiled pavement (checker diamonds) for the street."""
    rect("tiles_base", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, base)
    cols = int(math.ceil((x1 - x0) / size)) + 2
    rows = int(math.ceil((y1 - y0) / (size * 0.5))) + 2
    cols_d = ["#D6BF98", "#C9AE84", "#DCC8A2", "#C2A67B", "#E6D5B5"]
    buckets = {c: [] for c in cols_d}
    rnd = random.Random(seed)
    for r in range(rows):
        cy = y0 + r * size * 0.5
        off = (size / 2) if (r % 2) else 0.0
        for c in range(-1, cols):
            cx = x0 + c * size + off
            rx, ry = size * 0.46, size * 0.46 * 0.5
            # clip to rect region by simple bounding check
            if cx + rx < x0 or cx - rx > x1 or cy + ry < y0 or cy - ry > y1:
                continue
            pts = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]
            pts = [(min(max(px, x0), x1), min(max(py, y0), y1)) for px, py in pts]
            key = cols_d[rnd.randrange(len(cols_d))]
            buckets[key].append(pts)
    for i, (col, polys) in enumerate(buckets.items()):
        if polys:
            multipoly_world(f"tiles_{i}", polys, col)


def rain_static(x0, y0, x1, y1, n=70, seed=11, color="#DCEBF7", alpha=0.55,
                ln=0.55, width=0.045):
    """Static slanted rain streaks inside a rectangle (use inside clipped areas)."""
    rnd = random.Random(seed)
    lines = []
    for _ in range(n):
        cx = rnd.uniform(x0, x1)
        cy = rnd.uniform(y0, y1)
        lines.append([(cx, cy), (cx - ln * 0.22, cy - ln)])
    from draw import _curve_obj
    _curve_obj("rain_streaks", lines, width, color, alpha=alpha)


# ---------------------------------------------------------------------------
# Shared props
# ---------------------------------------------------------------------------
def art_frame(x0, y0, x1, y1, style="sunset", seed=0):
    """Framed wall art: warm wooden frame with a stylised sunset-city print."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = x1 - x0, y1 - y0
    rrect("art_frame", cx, cy, w, h, 0.10, "#9A532B", grad="#C8814A", grad_mid="#B36A3B")
    rrect("art_frame_in", cx, cy, w - 0.16, h - 0.16, 0.06, "#6E3A1C")
    rrect("art_frame_gold", cx, cy, w - 0.22, h - 0.22, 0.04, "#E2B24A")
    ax0, ay0, ax1, ay1 = x0 + 0.20, y0 + 0.20, x1 - 0.20, y1 - 0.20
    aw, ah = ax1 - ax0, ay1 - ay0
    acx, acy = (ax0 + ax1) / 2, (ay0 + ay1) / 2
    rect("art_sky", acx, acy, aw, ah, "#F4B24A", grad="#F8DA82", grad_mid="#F6C663", grad_axis="Y")
    if style == "sunset":
        # sun
        circle("art_sun", acx + aw * 0.08, acy + ah * 0.16, aw * 0.20, "#FFF3CF", seg=36)
        circle("art_sun_glow", acx + aw * 0.08, acy + ah * 0.16, aw * 0.30, "#FFE9AE", alpha=0.35, seg=30)
        # stylised city skyline (layered blocks + domes)
        cols = ["#9B3F52", "#7C3A64", "#B8553F", "#63355F"]
        rnd = random.Random(seed + 4)
        base_y = ay0
        for layer_i in range(3):
            shade = cols[layer_i % len(cols)]
            x = ax0 - 0.1
            while x < ax1:
                bw_ = rnd.uniform(aw * 0.10, aw * 0.20)
                bh_ = ah * rnd.uniform(0.16, 0.34) * (1.0 + 0.25 * (2 - layer_i))
                xb = min(ax1, x + bw_)
                if xb - x > 0.06:
                    poly(f"art_bld{layer_i}", [(max(ax0, x), base_y), (xb, base_y),
                                                (xb, base_y + bh_), (max(ax0, x), base_y + bh_)], shade)
                    # lit windows
                    for k in range(2):
                        wx = lerp(max(ax0, x) + 0.12, xb - 0.12, rnd.random())
                        wy = base_y + bh_ * rnd.uniform(0.25, 0.75)
                        rect(f"art_w{layer_i}", wx, wy, aw * 0.035, ah * 0.035, "#FFD978", alpha=0.9)
                x = xb + rnd.uniform(0.03, 0.10)
        # crescent / palm accent
        circle("art_moon", ax1 - aw * 0.18, ay1 - ah * 0.20, aw * 0.10, "#FFF3CF", seg=24)
    elif style == "sea":
        rect("art_sea", acx, ay0 + ah * 0.25, aw, ah * 0.5, "#2C6E9A", grad="#63B4C8", grad_axis="Y")
        circle("art_sun2", acx + aw * 0.12, ay1 - ah * 0.24, aw * 0.16, "#FFF0C2", seg=28)
        for k in range(4):
            line(f"art_wave{k}", [(ax0 + aw * (0.1 + 0.2 * k), ay0 + ah * (0.15 + 0.07 * k)),
                                   (ax0 + aw * (0.28 + 0.2 * k), ay0 + ah * (0.15 + 0.07 * k))],
                 0.07, "#BFE6EE", alpha=0.75)
    elif style == "arch":
        rect("art_arch_sky", acx, acy, aw, ah, "#E9A85A", grad="#F7D692", grad_axis="Y")
        # keyhole arch doorway
        poly("art_arch", [(acx - aw * 0.26, ay0), (acx + aw * 0.26, ay0),
                           (acx + aw * 0.26, acy + ah * 0.05), (acx, ay1 - ah * 0.06),
                           (acx - aw * 0.26, acy + ah * 0.05)], "#2F8F94")
        poly("art_arch_in", [(acx - aw * 0.17, ay0), (acx + aw * 0.17, ay0),
                              (acx + aw * 0.17, acy + ah * 0.02), (acx, ay1 - ah * 0.14),
                              (acx - aw * 0.17, acy + ah * 0.02)], "#7CC7C2")
    elif style == "green":
        rect("art_g_sky", acx, acy, aw, ah, "#E7C47A", grad="#F5E2B0", grad_axis="Y")
        circle("art_g_sun", ax1 - aw * 0.24, ay1 - ah * 0.22, aw * 0.13, "#FFF4D2", seg=24)
        for k, (fx, fh) in enumerate(((0.22, 0.55), (0.50, 0.80), (0.76, 0.50))):
            cx_ = ax0 + aw * fx
            poly(f"art_g_pyr{k}", [(cx_ - aw * 0.2, ay0), (cx_ + aw * 0.2, ay0), (cx_, ay0 + ah * fh * 0.86)],
                 "#3D8E63" if k != 1 else "#2F7A55")
            line(f"art_g_rib{k}", [(cx_ - aw * 0.2, ay0), (cx_, ay0 + ah * fh * 0.86)], 0.05, "#7CB88E", alpha=0.8)
    # glass reflection
    poly("art_gloss", [(ax0, ay1), (ax0 + aw * 0.34, ay1), (ax0 + aw * 0.10, ay0), (ax0, ay0)],
         "#FFFFFF", alpha=0.10)


def window_view(x0, y0, x1, y1, mode="rain", seed=2, sill=True, frame_col="#F1E9D8"):
    """Framed window with a painted exterior (rain, dusk, or sunny)."""
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    if frame_col is not None:
        rrect("win_frame_o", cx, cy, w + 0.42, h + 0.42, 0.16, "#6A5847", grad="#8C7760")
        rrect("win_frame", cx, cy, w + 0.28, h + 0.28, 0.12, frame_col, grad="#FFF9EC")
        rrect("win_frame_i", cx, cy, w, h, 0.05, "#4A3A2C")
    ax0, ay0, ax1, ay1 = x0 + 0.10, y0 + 0.10, x1 - 0.10, y1 - 0.10
    aw, ah = ax1 - ax0, ay1 - ay0
    acx, acy = (ax0 + ax1) / 2, (ay0 + ay1) / 2
    if mode == "rain":
        rect("win_sky", acx, acy, aw, ah, "#4A6E97", grad="#8FB2D6", grad_mid="#6A8FBC", grad_axis="Y")
        # dark building silhouettes
        poly("win_city", [(ax0, ay0), (ax1, ay0), (ax1, ay0 + ah * 0.36), (ax0 + aw * 0.74, ay0 + ah * 0.36),
                          (ax0 + aw * 0.74, ay0 + ah * 0.50), (ax0 + aw * 0.52, ay0 + ah * 0.50),
                          (ax0 + aw * 0.52, ay0 + ah * 0.30), (ax0 + aw * 0.28, ay0 + ah * 0.30),
                          (ax0 + aw * 0.28, ay0 + ah * 0.44), (ax0, ay0 + ah * 0.44)], "#41546E")
        # lit windows on silhouette
        for k, (fx, fy) in enumerate(((0.12, 0.18), (0.38, 0.14), (0.63, 0.2), (0.84, 0.2), (0.44, 0.3))):
            rect(f"win_lit{k}", ax0 + aw * fx, ay0 + ah * fy, 0.12, 0.16, "#FFD77A", alpha=0.9)
        # droplets on glass + falling streaks
        rnd = random.Random(seed)
        drops = []
        for _ in range(26):
            dx = rnd.uniform(ax0 + 0.1, ax1 - 0.1)
            dy = rnd.uniform(ay0 + 0.1, ay1 - 0.1)
            l = rnd.uniform(0.18, 0.42)
            drops.append([(dx, dy), (dx - 0.03, dy - l)])
        from draw import _curve_obj
        _curve_obj("win_rain", drops, 0.045, "#DCEBF7", alpha=0.6)
        dots = _speck_polys(ax0 + 0.1, ay0 + 0.1, ax1 - 0.1, ay1 - 0.1, 22, 0.035, 0.055, seed + 7)
        multipoly_world("win_drops", dots, "#E3F1FA", alpha=0.65)
    elif mode == "dusk":
        rect("win_sky", acx, acy, aw, ah, "#E9985A", grad="#4B5E92", grad_mid="#B26E7A", grad_axis="Y")
        circle("win_sun", acx + aw * 0.15, ay0 + ah * 0.30, aw * 0.16, "#FFE6AE", seg=28)
        poly("win_city", [(ax0, ay0), (ax1, ay0), (ax1, ay0 + ah * 0.24), (ax0 + aw * 0.7, ay0 + ah * 0.24),
                          (ax0 + aw * 0.7, ay0 + ah * 0.34), (ax0 + aw * 0.45, ay0 + ah * 0.34),
                          (ax0 + aw * 0.45, ay0 + ah * 0.2), (ax0 + aw * 0.2, ay0 + ah * 0.2),
                          (ax0 + aw * 0.2, ay0 + ah * 0.3), (ax0, ay0 + ah * 0.3)], "#3C4266")
        for k, (fx, fy) in enumerate(((0.1, 0.12), (0.33, 0.1), (0.6, 14), (0.82, 0.12))):
            rect(f"win_lit{k}", ax0 + aw * fx, ay0 + ah * (fy if fy < 1 else 0.14), 0.12, 0.15, "#FFD77A", alpha=0.9)
    else:
        rect("win_sky", acx, acy, aw, ah, "#6FC1E8", grad="#C8ECFA", grad_axis="Y")
        circle("win_sun", ax1 - aw * 0.24, ay1 - ah * 0.22, aw * 0.14, "#FFF6D8", seg=28)
        ellipse("win_cloud1", ax0 + aw * 0.34, ay0 + ah * 0.70, aw * 0.18, ah * 0.07, "#FFFFFF", alpha=0.9, seg=20)
        ellipse("win_cloud2", ax0 + aw * 0.44, ay0 + ah * 0.73, aw * 0.12, ah * 0.06, "#FFFFFF", alpha=0.9, seg=20)
        poly("win_city", [(ax0, ay0), (ax1, ay0), (ax1, ay0 + ah * 0.2), (ax0 + aw * 0.72, ay0 + ah * 0.2),
                          (ax0 + aw * 0.72, ay0 + ah * 0.3), (ax0 + aw * 0.4, ay0 + ah * 0.3),
                          (ax0 + aw * 0.4, ay0 + ah * 0.18), (ax0, ay0 + ah * 0.18)], "#3E7D82")
    # mullions (wood cross)
    rect("win_mull_v", acx, acy, 0.14, ah, "#F3E7D0", grad="#D7C3A4")
    rect("win_mull_h", acx, acy + ah * 0.06, aw, 0.14, "#F3E7D0", grad="#D7C3A4")
    line("win_mull_vs", [(acx + 0.075, ay0), (acx + 0.075, ay1)], 0.03, "#B39C7C", alpha=0.85)
    line("win_mull_hs", [(ax0, acy + ah * 0.06 - 0.075), (ax1, acy + ah * 0.06 - 0.075)], 0.03, "#B39C7C", alpha=0.85)
    # glass gloss
    poly("win_gloss", [(ax0, ay1), (ax0 + aw * 0.28, ay1), (ax0 + aw * 0.08, ay0), (ax0, ay0)], "#FFFFFF", alpha=0.13)
    if sill:
        rrect("win_sill", cx, y0 - 0.16, w + 0.62, 0.24, 0.07, "#E9DCC4", grad="#FFF6E6")
        rrect("win_sill_sh", cx, y0 - 0.31, w + 0.54, 0.08, 0.03, "#5B4633", alpha=0.22)


def plant(x, y, s=1.0, style="palm", zroot=70.0, name="plant"):
    """Potted plant (terracotta pot + lush stylised leaves)."""
    root = empty(f"{name}_root", x, y, zroot)
    root.scale = (s, s, 1.0)
    _zc = [0]

    def zl():
        _zc[0] += 1
        return _zc[0] * 0.0008  # local z, independent of active layer

    ellipse(f"{name}_shadow", 0, 0.04, 0.55, 0.10, "#000000", parent=root, z=zl(), alpha=0.18, seg=20)
    # pot body
    poly(f"{name}_pot_o", [(-0.44, 0.06), (0.44, 0.06), (0.36, 0.78), (-0.36, 0.78)], NAVY, parent=root, z=zl())
    poly(f"{name}_pot", [(-0.38, 0.10), (0.38, 0.10), (0.31, 0.74), (-0.31, 0.74)], "#C96F3C",
         parent=root, z=zl(), grad="#E39A66", grad_axis="X", grad_mid="#D57E49")
    rect(f"{name}_pot_hi", -0.19, 0.44, 0.08, 0.48, "#F0B48A", parent=root, z=zl(), alpha=0.6)
    rrect(f"{name}_pot_rim_o", 0, 0.80, 0.96, 0.22, 0.08, NAVY, parent=root, z=zl())
    rrect(f"{name}_pot_rim", 0, 0.80, 0.88, 0.15, 0.055, "#D8814B", parent=root, z=zl(), grad="#F0AB78")
    ellipse(f"{name}_soil", 0, 0.885, 0.36, 0.05, "#4A2E1E", parent=root, z=zl(), seg=20)
    if style == "palm":
        specs = [(-0.95, 2.55, -38, 1.05, 0.32), (-0.45, 3.05, -16, 0.95, 0.28),
                 (0.05, 3.35, 2, 1.05, 0.28), (0.55, 3.0, 20, 0.95, 0.28),
                 (1.0, 2.5, 42, 1.0, 0.30), (-0.72, 1.85, -56, 0.85, 0.26),
                 (0.78, 1.85, 58, 0.85, 0.26)]
        for i, (tx, ty, ang, ln, wd) in enumerate(specs):
            stem = [(0.0, 0.86), (tx * 0.45, 0.86 + (ty - 0.86) * 0.58), (tx * 0.85, ty - 0.12)]
            line(f"{name}_stem{i}", stem, 0.065, "#2F6F44", parent=root, z=zl())
            mx, my = tx * 0.80, ty - 0.05
            ellipse(f"{name}_leaf{i}", mx, my, ln * 0.52, wd, "#3E8E57" if i % 2 == 0 else "#4AA265",
                    parent=root, z=zl(), rot=ang, seg=26, grad="#2E7647" if i % 2 == 0 else "#398C55",
                    grad_axis="Y")
            # leaf midrib
            rad = math.radians(ang)
            dx, dy = math.cos(rad) * ln * 0.42, math.sin(rad) * ln * 0.42
            line(f"{name}_rib{i}", [(mx - dx, my - dy), (mx + dx, my + dy)], 0.03, "#79C08F",
                 parent=root, z=zl(), alpha=0.8)
    else:
        # broad rubber-plant style with big rounded leaves
        specs = [(-0.55, 2.6, -25, 0.62), (0.15, 3.25, 6, 0.66), (0.72, 2.45, 32, 0.56),
                 (-0.95, 1.75, -52, 0.50), (0.9, 1.65, 55, 0.48), (0.0, 2.0, 0, 0.50)]
        for i, (tx, ty, ang, rr) in enumerate(specs):
            stem = [(0.0, 0.86), (tx * 0.4, 0.86 + (ty - 0.86) * 0.55), (tx, ty)]
            line(f"{name}_stem{i}", stem, 0.06, "#2F6F44", parent=root, z=zl())
            ellipse(f"{name}_leaf{i}", tx, ty, rr, rr * 0.64, "#3E8E57" if i % 2 == 0 else "#4FA566",
                    parent=root, z=zl(), rot=ang, seg=24, grad="#2C7143", grad_axis="Y")
            line(f"{name}_rib{i}", [(tx - rr * 0.35, ty), (tx + rr * 0.35, ty)], 0.03, "#8CD09F",
                 parent=root, z=zl(), alpha=0.75, )
    return root


def make_umbrella_prop(x, y, s=1.0, zroot=72.0, name="umbprop"):
    """Standing/held open umbrella prop (root at pole handle)."""
    root = empty(f"{name}_root", x, y, zroot)
    root.scale = (s, s, 1.0)
    _zc = [0]

    def zl():
        _zc[0] += 1
        return _zc[0] * 0.0008

    line(f"{name}_pole", [(0, 0), (0, 4.6)], 0.075, NAVY, parent=root, z=zl())
    line(f"{name}_hook", [(0, 0.05), (0, -0.22), (0.18, -0.32)], 0.085, "#7A4A2A", parent=root, z=zl())
    top = 4.55
    pts_o = [(1.62 * math.cos(math.radians(a)), top + 0.95 * math.sin(math.radians(a))) for a in range(0, 181, 12)]
    pts_o += [(-1.62, top - 0.06), (1.62, top - 0.06)]
    poly(f"{name}_dome_o", pts_o, NAVY, parent=root, z=zl())
    pts = [(1.54 * math.cos(math.radians(a)), top + 0.88 * math.sin(math.radians(a))) for a in range(0, 181, 12)]
    pts += [(-1.54, top - 0.02), (1.54, top - 0.02)]
    poly(f"{name}_dome", pts, "#D63A31", parent=root, z=zl(), grad="#A3211D", grad_mid="#D63A31", grad_axis="Y")
    for k, gx in enumerate((-0.78, 0.0, 0.78)):
        top_y = 0.88 * math.sqrt(max(0.0, 1 - (gx / 1.54) ** 2)) - 0.02
        line(f"{name}_gore{k}", [(gx, top + top_y), (gx * 1.12, top - 0.03)], 0.045, "#8E1B18", parent=root, z=zl())
    for k, sx in enumerate((-1.17, -0.39, 0.39, 1.17)):
        scallop = [(sx + 0.39 * math.cos(math.radians(a)), top - 0.03 - 0.10 * math.sin(math.radians(a)))
                   for a in range(0, 181, 20)]
        line(f"{name}_scallop{k}", scallop, 0.05, "#8E1B18", parent=root, z=zl())
    circle(f"{name}_tip", 0, top + 0.99, 0.08, GOLD, parent=root, z=zl(), seg=16)
    return root


# ---------------------------------------------------------------------------
# Shared lift doors / frames
# ---------------------------------------------------------------------------
def door_leaf(name, cx, cy, z=10.0, w=2.2, h=11.0, warm=False):
    """Create a sliding lift-door leaf whose pivot sits at its centre.

    Returns the pivot empty (top-level, z=0 so children keep their local layer z).
    """
    piv = empty(f"{name}_piv", cx, cy, 0.0)
    z0 = next_z()

    def zl():
        return z0

    base_col = "#C9C3B8" if warm else "#C3C9CE"
    top_col = "#E6DFD3" if warm else "#DDE2E5"
    inset_outer = "#ADA79C" if warm else "#AFB6BC"
    inset_inner = "#DDD6C9" if warm else "#D3D8DC"
    inset_top = "#F0EADF" if warm else "#E9EDEF"
    rrect(f"{name}_outline", 0, 0, w + 0.10, h + 0.10, 0.08, "#5A636B", parent=piv, z=zl(),
          grad="#4E565D")
    rrect(f"{name}_body", 0, 0, w + 0.04, h + 0.04, 0.05, base_col, parent=piv, z=zl(),
          grad=top_col, grad_mid=lerp_hex(base_col, top_col, 0.5), grad_axis="Y")
    for i, py in enumerate((-3.45, 0.0, 3.45)):
        rrect(f"{name}_in_o{i}", 0, py, 1.74, 3.08, 0.10, inset_outer, parent=piv, z=zl())
        rrect(f"{name}_in{i}", 0, py, 1.58, 2.92, 0.08, inset_inner, parent=piv, z=zl(),
              grad=inset_top, grad_mid=inset_inner, grad_axis="Y")
    rect(f"{name}_shine", -0.74, 0.4, 0.10, 10.2, "#FFFFFF", parent=piv, z=zl(), alpha=0.24)
    rect(f"{name}_edge", 0, 0, 0.035, 10.6, "#7B848C", parent=piv, z=zl(), alpha=0.55)
    rrect(f"{name}_kick", 0, -5.08, 2.12, 0.42, 0.05, "#9AA1A7", parent=piv, z=zl(), grad="#B9C0C5")
    return piv


def lift_frame(cx, y0, y1, opening_w=4.5, zbase_top=None):
    """Steel lift frame (two pillars + lintel) drawn at the current z layer."""
    xl, xr = cx - opening_w / 2, cx + opening_w / 2
    pw = 0.36
    ph = (y1 + 0.55) - (y0 - 0.1)
    for sgn, px in ((-1, xl - pw / 2 + 0.07), (1, xr + pw / 2 - 0.07)):
        rrect(f"lift_frame_p{sgn}", px, (y1 + 0.45 + y0) / 2, pw, ph + 0.5, 0.05, "#5B656E",
              grad="#7C8791", grad_mid="#65707A", grad_axis="X")
        rect(f"lift_frame_ph{sgn}", px - 0.07, (y1 + 0.45 + y0) / 2, 0.055, ph, "#C7D0D6", alpha=0.5)
    rrect("lift_frame_top", cx, y1 + 0.45 + 0.02, opening_w + 0.72 + 0.36, 0.74, 0.06, "#5B656E",
          grad="#7C8791", grad_mid="#65707A", grad_axis="X")
    rect("lift_frame_toph", cx, y1 + 0.74, opening_w + 0.95, 0.045, "#C7D0D6", alpha=0.55)
    rrect("lift_frame_inner", cx, y1 + 0.12, opening_w + 0.14, 0.14, 0.04, "#353C43", alpha=0.8)
    rect("lift_frame_thresh", cx, y0 - 0.02, opening_w - 0.05, 0.12, "#8B9198", grad="#C0C6CA")


def _cover_strip(name, x0, y0, x1, y1, top, bottom, seed, n=36):
    w, h = x1 - x0, y1 - y0
    rect(name, (x0 + x1) / 2, (y0 + y1) / 2, w, h, bottom, grad=top,
         grad_mid=lerp_hex(bottom, top, 0.5), grad_axis="Y")
    if n:
        polys = _speck_polys(x0 + 0.08, y0 + 0.08, x1 - 0.08, y1 - 0.08, n, 0.055, 0.042, seed)
        multipoly_world(name + "_sp", polys, "#D8C8AE", alpha=0.5)


def sconce(cx, cy, scale=1.0, glow=True):
    s = scale
    if glow:
        ellipse("sconce_glow", cx, cy + 0.15 * s, 2.6 * s, 2.1 * s, "#FFDFA0", alpha=0.16, seg=28)
        ellipse("sconce_glow2", cx, cy + 0.1 * s, 1.5 * s, 1.2 * s, "#FFEAC2", alpha=0.20, seg=24)
    rrect("sconce_plate", cx, cy - 0.34 * s, 0.34 * s, 0.52 * s, 0.06 * s, "#B98A3A", grad="#E5BD6A")
    line("sconce_arm", [(cx, cy - 0.15 * s), (cx, cy - 0.02 * s)], 0.09 * s, "#B98A3A")
    # shade (trapezoid)
    poly("sconce_shade", [(cx - 0.42 * s, cy + 0.36 * s), (cx + 0.42 * s, cy + 0.36 * s),
                          (cx + 0.26 * s, cy - 0.02 * s), (cx - 0.26 * s, cy - 0.02 * s)],
         "#FBE3A6", grad="#FFF6DA", grad_mid="#FFEFC4", grad_axis="Y")
    line("sconce_shade_o", [(cx - 0.42 * s, cy + 0.36 * s), (cx + 0.42 * s, cy + 0.36 * s)], 0.055 * s, "#A9752E")
    line("sconce_shade_b", [(cx - 0.26 * s, cy - 0.02 * s), (cx + 0.26 * s, cy - 0.02 * s)], 0.05 * s, "#A9752E")


def _skirting(x0, x1, y0=3.25, y1=4.62, seed=5):
    w = x1 - x0
    cx = (x0 + x1) / 2
    rect("skirt_base", cx, (y0 + y1) / 2, w, y1 - y0, "#6A3823", grad="#8C5036",
         grad_mid="#7C4429", grad_axis="Y")
    rnd = random.Random(seed)
    veins = []
    for k in range(5):
        vx = rnd.uniform(x0 + 0.3, x1 - 0.8)
        vy = rnd.uniform(y0 + 0.25, y1 - 0.3)
        veins.append([(vx, vy), (vx + rnd.uniform(0.3, 0.9), vy + rnd.uniform(-0.15, 0.2)),
                      (vx + rnd.uniform(0.8, 1.4), vy + rnd.uniform(-0.25, 0.3))])
    from draw import _curve_obj
    _curve_obj("skirt_veins", veins, 0.03, "#D8B48E", alpha=0.35)
    rect("skirt_top", cx, y1 - 0.035, w, 0.07, "#3F2317", alpha=0.85)
    rect("skirt_bottom", cx, y0 + 0.03, w, 0.06, "#2E1A11", alpha=0.7)


def _wainscot_block(x0, x1, y0=4.62, y1=8.40, seed=1, cell=0.84):
    cx = (x0 + x1) / 2
    w = x1 - x0
    # dark outer bevel + stone lip
    rrect("wains_o", cx, (y0 + y1) / 2, w, y1 - y0, 0.02, "#5C4A3A")
    zellige(x0 + 0.07, y0 + 0.07, x1 - 0.07, y1 - 0.07, cell=cell, seed=seed)
    # glossy band across the tiles
    rect("wains_gloss", cx, (y0 + y1) / 2, w - 0.14, y1 - y0 - 0.14, "#FFFFFF", alpha=0.06)
    # carved wood rail on top
    rrect("wains_rail_sh", cx, y1 + 0.24, w + 0.14, 0.34, 0.08, "#3D2516", alpha=0.28)
    rrect("wains_rail_o", cx, y1 + 0.16, w + 0.08, 0.36, 0.09, "#6E3D1F")
    rrect("wains_rail", cx, y1 + 0.165, w - 0.02, 0.28, 0.07, "#BC7642", grad="#E2A26C",
          grad_mid="#CD8952", grad_axis="Y")
    line("wains_rail_hi", [(x0 + 0.2, y1 + 0.25), (x1 - 0.2, y1 + 0.25)], 0.035, "#F4C899", alpha=0.75)
    line("wains_rail_lo", [(x0 + 0.2, y1 + 0.085), (x1 - 0.2, y1 + 0.085)], 0.03, "#7C4726", alpha=0.8)


def _painted_door(cx, y0, y1, w, base, top, panel_hi, name="door"):
    """Decorative panelled apartment/stairs door with brass handle."""
    cy = (y0 + y1) / 2
    h = y1 - y0
    rrect(f"{name}_frame_o", cx, cy, w + 0.52, h + 0.42, 0.26, "#3D2415", grad="#5E3A20")
    rrect(f"{name}_frame", cx, cy, w + 0.34, h + 0.30, 0.20, "#A55C33", grad="#D38C59",
          grad_mid="#BC7445", grad_axis="Y")
    rrect(f"{name}_gap", cx, cy, w + 0.08, h + 0.06, 0.06, "#2A1710")
    rrect(f"{name}_leaf", cx, cy, w, h, 0.04, base, grad=top, grad_mid=lerp_hex(base, top, 0.5),
          grad_axis="Y")
    # panels: two upper (medium) + two lower (large)
    pw = w * 0.36
    for sgn in (-1, 1):
        px = cx + sgn * w * 0.225
        for j, (py, ph_) in enumerate(((y0 + h * 0.72, h * 0.34), (y0 + h * 0.29, h * 0.40))):
            rrect(f"{name}_p_o{j}{sgn}", px, py, pw + 0.09, ph_ + 0.09, 0.07, lerp_hex(base, "#000000", 0.28))
            rrect(f"{name}_p{j}{sgn}", px, py, pw, ph_, 0.05, panel_hi, grad=lerp_hex(panel_hi, "#FFFFFF", 0.16),
                  grad_axis="Y")
    # stile shadow + brass handle
    line(f"{name}_split", [(cx, y0 + 0.25), (cx, y1 - 0.25)], 0.035, lerp_hex(base, "#000000", 0.25), alpha=0.7)
    hx = cx + w * 0.40 if w > 2.2 else cx + w * 0.34
    hy = cy - h * 0.05
    circle(f"{name}_plate", hx, hy, 0.22, "#C99B46", seg=24, grad="#F3D387")
    circle(f"{name}_knob", hx, hy, 0.14, "#F0C766", seg=22, grad="#FFF0BF")
    circle(f"{name}_knob_hi", hx - 0.04, hy + 0.05, 0.045, "#FFF9E3", seg=14)
    rrect(f"{name}_letter", cx, cy + h * 0.33, 0.26, 0.12, 0.03, "#D9B45A", grad="#F4D88C", alpha=0.95)
    return hx, hy


def make_stairs_door(cx=0.5, y0=3.3, y1=12.1, sign_y=13.05, label="STAIRS"):
    """Wooden stairwell door with brass 'STAIRS' sign (for lobby left wall)."""
    w = 3.3
    cy = (y0 + y1) / 2
    rrect("stairsdoor_sh", cx, cy - 0.05, w + 1.0, (y1 - y0) + 0.9, 0.24, "#000000", alpha=0.12)
    _painted_door(cx, y0, y1, w, "#B45F36", "#D48A58", "#C87A4A", name="stairsdoor")
    poly("stairsdoor_arrow", [(cx + w * 0.42, sign_y), (cx + w * 0.42 + 0.34, sign_y + 0.20),
                               (cx + w * 0.42 + 0.34, sign_y + 0.07), (cx + w * 0.42 + 0.7, sign_y + 0.07),
                               (cx + w * 0.42 + 0.7, sign_y - 0.07), (cx + w * 0.42 + 0.34, sign_y - 0.07),
                               (cx + w * 0.42 + 0.34, sign_y - 0.20)], "#D9B45A", alpha=0.0)
    # sign plate
    rrect("stairs_sign_o", cx, sign_y, 2.85, 0.78, 0.12, "#3A2A16")
    rrect("stairs_sign", cx, sign_y, 2.72, 0.66, 0.09, "#2A2016", grad="#3D2E1E")
    rrect("stairs_sign_g", cx, sign_y, 2.54, 0.50, 0.06, "#E3B94F", alpha=0.35)
    text("stairs_sign_t", label, cx, sign_y - 0.01, 0.40, "#FFE7A6", spacing=1.12)
    # down-arrow icon (to the left of text)
    ax = cx - 1.02
    line("stairs_arrow_s", [(ax, sign_y + 0.16), (ax, sign_y - 0.16)], 0.065, "#FFE7A6")
    line("stairs_arrow_h", [(ax - 0.12, sign_y - 0.04), (ax, sign_y - 0.16), (ax + 0.12, sign_y - 0.04)], 0.065, "#FFE7A6")


def make_lobby(floor_label="G", plaque_text="GROUND", time="day", left_feature="art",
               cab_style="warm", seed=1):
    """Ground / 7th / 10th floor lobby shared by many shots.

    Opening spans x 3.12..7.68, y 3.4..14.6; doors close the opening and slide
    behind the side walls / frame when opened via controls['set_door'](0..1).
    """
    palettes = {
        "day": ("#F7F0E3", "#ECE0CB"), "evening": ("#F3E5CE", "#E6D3B4"),
        "rain": ("#DCE5EE", "#C9D4E0"), "dusk": ("#EFE0CB", "#E2CEB2"),
    }
    top, bottom = palettes.get(time, palettes["day"])
    warm_cab = cab_style == "warm"
    with layer(0):
        wall_bg(-3.2, 3.2, 14.3, 22.7, top, bottom, seed=seed)
        terrazzo(3.25, x0=-3.6, x1=14.6, bottom=-6.0, wet=(time in ("rain", "evening")), seed=seed + 2)

    # ---- lift cab interior ----
    with layer(1):
        cx, cy = 5.40, 9.0
        if warm_cab:
            rect("cab_back", cx, 9.0, 4.56, 11.25, "#A85E30", grad="#D48B51",
                 grad_mid="#C07743", grad_axis="Y")
            # wood panelling + back bezel
            for k in range(5):
                px = 3.45 + k * 0.98
                line(f"cab_grain{k}", [(px, 4.3), (px + 0.06, 9.2), (px - 0.04, 13.7)], 0.035, "#9B5229", alpha=0.5)
            rrect("cab_bezel", cx, 9.45, 3.7, 8.6, 0.14, "#D89A64", alpha=0.55)
            rrect("cab_bezel_o", cx, 9.45, 3.9, 8.8, 0.16, "#8F4B25", alpha=0.55)
            rrect("cab_bezel_i", cx, 9.45, 3.5, 8.4, 0.10, "#C57B47", alpha=0.7)
            line("cab_rail", [(3.38, 7.55), (7.42, 7.55)], 0.16, "#7E4220")
            line("cab_rail_hi", [(3.42, 7.61), (7.38, 7.61)], 0.04, "#D9A06E", alpha=0.8)
            rect("cab_ceiling", cx, 14.30, 4.56, 0.42, "#F4EAD7", grad="#FFF8EA")
            rrect("cab_light", cx, 14.20, 2.7, 0.16, 0.06, "#FFF7E0")
            ellipse("cab_glow", cx, 13.1, 2.5, 1.8, "#FFE6B8", alpha=0.26, seg=28)
            rect("cab_floor", cx, 3.86, 4.56, 0.92, "#AFA08D", grad="#D9CDBD", grad_mid="#C6B9A8", grad_axis="Y")
            rect("cab_floor_line", cx, 3.43, 4.56, 0.10, "#7C8790")
        else:
            rect("cab_back", cx, 9.0, 4.56, 11.25, "#AEB4B8", grad="#DDE1E3",
                 grad_mid="#C6CBCF", grad_axis="Y")
            for k, px in enumerate((4.25, 5.40, 6.55)):
                line(f"cab_panel{k}", [(px, 4.2), (px, 13.8)], 0.04, "#8F979D", alpha=0.65)
            rrect("cab_bezel", cx, 9.45, 3.5, 8.7, 0.12, "#CDD2D5", alpha=0.65)
            rrect("cab_bezel_o", cx, 9.45, 3.7, 8.9, 0.14, "#98A0A6", alpha=0.7)
            rrect("cab_bezel_i", cx, 9.45, 3.3, 8.5, 0.10, "#DCE0E3", alpha=0.8)
            line("cab_rail", [(3.38, 7.55), (7.42, 7.55)], 0.15, "#7F888F")
            line("cab_rail_hi", [(3.42, 7.61), (7.38, 7.61)], 0.04, "#DDE3E6", alpha=0.8)
            rect("cab_ceiling", cx, 14.30, 4.56, 0.42, "#EDF1F3", grad="#FFFFFF")
            rrect("cab_light", cx, 14.20, 3.0, 0.18, 0.07, "#FFFFFF")
            ellipse("cab_glow", cx, 13.0, 2.6, 1.9, "#FFFFFF", alpha=0.22, seg=28)
            rect("cab_floor", cx, 3.86, 4.56, 0.92, "#A39E95", grad="#D2CCC2", grad_mid="#BFB9AE", grad_axis="Y")
            rect("cab_floor_line", cx, 3.43, 4.56, 0.10, "#7C8790")

    # ---- sliding doors ----
    with layer(10):
        door_l = door_leaf("lobby_doorL", 4.30, 9.0, warm=warm_cab)
        door_r = door_leaf("lobby_doorR", 6.50, 9.0, warm=warm_cab)

    # ---- cover wall strips (hide the doors when open) ----
    with layer(20):
        _cover_strip("cover_l", -3.2, 3.25, 3.06, 22.7, top, bottom, seed + 11, n=30)
        _cover_strip("cover_r", 7.74, 3.25, 14.3, 22.7, top, bottom, seed + 12, n=30)
        _cover_strip("cover_t", 3.0, 14.50, 7.8, 22.7, top, bottom, seed + 13, n=12)

    # ---- frame, indicator, wainscot, props ----
    with layer(30):
        lift_frame(5.40, 3.40, 14.56, opening_w=4.50)
        # floor indicator
        icx, icy = 5.40, 16.28
        rrect("ind_shadow", icx, icy - 0.08, 2.36, 1.10, 0.18, "#000000", alpha=0.25)
        rrect("ind_outer", icx, icy, 2.22, 1.02, 0.15, "#23282D", grad="#3D454C",
              grad_mid="#2E343A", grad_axis="Y")
        rrect("ind_inner", icx, icy, 1.92, 0.74, 0.09, "#08090B")
        text("ind_text", floor_label, icx, icy - 0.025, 0.56 if len(floor_label) < 2 else 0.52, ORANGE,
             alpha=0.28)
        text("ind_text_main", floor_label, icx, icy - 0.02, 0.56 if len(floor_label) < 2 else 0.52, "#F86A3C")
        line("ind_gloss", [(icx - 0.78, icy + 0.28), (icx + 0.2, icy + 0.28)], 0.035, "#FFFFFF", alpha=0.22)

        # right wainscot + skirting
        _skirting(8.02, 14.4, seed=seed + 3)
        _wainscot_block(8.02, 14.4, seed=seed + 4)
        # left side
        if left_feature == "stairs":
            _skirting(-3.2, 2.86, seed=seed + 5)
            make_stairs_door(cx=0.38, y0=3.32, y1=12.1, sign_y=13.1, label="STAIRS")
        else:
            _skirting(-3.2, 2.86, seed=seed + 5)
            _wainscot_block(-3.2, 2.86, seed=seed + 6)
            if left_feature == "art":
                art_frame(-1.05, 9.65, 2.25, 12.95, style="sunset", seed=seed)
                sconce(0.60, 14.15, 0.92)
            elif left_feature == "art_green":
                art_frame(-1.05, 9.65, 2.25, 12.95, style="green", seed=seed)
                sconce(0.60, 14.15, 0.92)
            elif left_feature == "window_rain":
                window_view(-0.95, 9.25, 2.25, 13.25, mode="rain", seed=seed + 3)
            elif left_feature == "window_dusk":
                window_view(-0.95, 9.25, 2.25, 13.25, mode="dusk", seed=seed + 3)

        # teal / gold floor plaque on the right wall
        pcx, pcy = 9.78, 11.70
        rrect("plaque_sh", pcx, pcy - 0.07, 3.26, 2.06, 0.14, "#000000", alpha=0.22)
        rrect("plaque_frame_o", pcx, pcy, 3.20, 2.00, 0.12, "#7A531C")
        rrect("plaque_frame", pcx, pcy, 3.06, 1.86, 0.10, "#D7A63C", grad="#F2CE6C",
              grad_mid="#E4B650", grad_axis="Y")
        rrect("plaque_in_o", pcx, pcy, 2.66, 1.46, 0.06, "#7A531C")
        rrect("plaque_in", pcx, pcy, 2.58, 1.38, 0.05, "#1E7F86", grad="#3BB0B2",
              grad_mid="#2A9A9E", grad_axis="Y")
        rect("plaque_gloss", pcx, pcy + 0.52, 2.2, 0.07, "#FFFFFF", alpha=0.18)
        psize = 0.46 if len(plaque_text) <= 6 else 0.38
        text("plaque_t_sh", plaque_text, pcx + 0.025, pcy - 0.045, psize, "#0F4C52", alpha=0.55, spacing=1.04)
        text("plaque_t", plaque_text, pcx, pcy - 0.01, psize, "#FFF8E6", spacing=1.04)

        # wall button panel beside the lift
        rrect("wallpanel_o", 8.36, 9.42, 0.58, 1.34, 0.11, "#2B3137")
        rrect("wallpanel", 8.36, 9.42, 0.50, 1.24, 0.08, "#4C555D", grad="#69737C")
        circle("wallpanel_btn_ring", 8.36, 9.72, 0.18, "#2B3137", seg=22)
        circle("wallpanel_btn", 8.36, 9.72, 0.135, AMBER, seg=22, grad="#FFE27A")
        circle("wallpanel_btn_hi", 8.32, 9.76, 0.04, "#FFF8DC", seg=12)
        circle("wallpanel_screw1", 8.36, 10.0, 0.03, "#2B3137", seg=10)
        circle("wallpanel_screw2", 8.36, 8.95, 0.03, "#2B3137", seg=10)
        line("wallpanel_arrow", [(8.30, 9.36), (8.42, 9.36)], 0.045, "#E8C468", alpha=0.9)
        line("wallpanel_arrow2", [(8.36, 9.42), (8.36, 9.30)], 0.045, "#E8C468", alpha=0.9)

    # ---- lighting / atmosphere tint ----
    with layer(40):
        if time == "evening":
            rect("tint_evening", 5.4, 9.9, 18.0, 23.0, "#2B2C58", alpha=0.10)
            ellipse("lamp_warm", 0.9, 13.6, 4.6, 3.4, "#FFD489", alpha=0.12, seg=30)
        elif time == "rain":
            rect("tint_rain", 5.4, 9.9, 18.0, 23.0, "#1E3A66", alpha=0.13)
        elif time == "dusk":
            rect("tint_dusk", 5.4, 9.9, 18.0, 23.0, "#3A2B52", alpha=0.07)

    def set_door(a):
        a = clamp(a)
        door_l.location.x = 4.30 - 2.20 * a
        door_r.location.x = 6.50 + 2.20 * a

    set_door(0.0)
    return {
        "kind": "lobby", "door_l": door_l, "door_r": door_r, "set_door": set_door,
        "cx": 5.40, "floor_y": 3.25, "door_y": 3.50,
    }


# ---------------------------------------------------------------------------
# Button panel close-up
# ---------------------------------------------------------------------------
PANEL_LABELS = ["10", "9", "8", "7", "6", "5", "4", "3", "2", "1", "G"]


def make_panel(indicator_text="OK", seed=2):
    """Full-height lift button panel.  Top = 10 ... bottom = G (RDC localised)."""
    btns = {}

    def by(i):
        return 13.85 - i * 1.12

    # background layers
    with layer(0):
        # outer wood upper region
        rect("panel_bg", 5.4, 8.5, 18.0, 26.0, "#D4CEC4", grad="#E6E1D8", grad_axis="Y")
        # side wooden panels (upper) + brushed steel (lower)
        for sgn, (x0, x1) in enumerate(((-4.0, 2.52), (8.28, 14.8))):
            cx, w = (x0 + x1) / 2, x1 - x0
            # wooden upper
            rect(f"panel_wood{sgn}", cx, 13.2, w, 17.6, "#C26A35", grad="#DC874C",
                 grad_mid="#D07A42", grad_axis="Y")
            rnd = random.Random(seed + sgn)
            grain = []
            for k in range(16):
                gx = rnd.uniform(x0 + 0.05, x1 - 0.05)
                grain.append([(gx, 4.6), (gx + rnd.uniform(-0.08, 0.08), 10.0),
                              (gx + rnd.uniform(-0.1, 0.1), 21.5)])
            from draw import _curve_obj
            _curve_obj(f"panel_grain{sgn}", grain, 0.040, "#A85428", alpha=0.5)
            rrect(f"panel_wood_trim{sgn}", cx, 4.58, w + 0.04, 0.34, 0.05, "#7A3F1E", grad="#9C5529")
            rect(f"panel_wood_hi{sgn}", cx, 4.76, w, 0.045, "#ECB789", alpha=0.65)
            # brushed steel lower
            rect(f"panel_steel{sgn}", cx, 0.6, w, 7.4, "#9EA4A8", grad="#CFD4D6",
                 grad_mid="#B9BEC2", grad_axis="Y")
            steel_lines = []
            for k in range(10):
                yy = -3.0 + k * 0.70
                steel_lines.append([(x0 + 0.1, yy), (x1 - 0.1, yy)])
            _curve_obj(f"panel_steel_l{sgn}", steel_lines, 0.035, "#7F878C", alpha=0.45)
            rect(f"panel_steel_hi{sgn}", cx, 4.26, w, 0.10, "#E9EDEF", alpha=0.6)
        # central brushed-metal strip
        rect("panel_strip", 5.40, 8.5, 5.76, 26.0, "#D8D6CF", grad="#EEEDE8",
             grad_mid="#E4E2DB", grad_axis="Y")
        strip_lines = []
        rnd = random.Random(seed + 9)
        for k in range(34):
            yy = -3.5 + k * 0.74
            strip_lines.append([(2.56, yy), (8.24, yy)])
        from draw import _curve_obj
        _curve_obj("panel_strip_lines", strip_lines, 0.035, "#B9B5AA", alpha=0.55)
        # darker brushed bands (like the reference)
        for k, (yy, hh, al) in enumerate(((7.6, 0.9, 0.10), (0.8, 1.4, 0.10), (12.2, 0.5, 0.06))):
            rect(f"panel_band{k}", 5.40, yy, 5.76, hh, "#8A8D8F", alpha=al)
        # strip borders
        rect("panel_edge_l", 2.52, 8.5, 0.10, 26.0, "#9E9B93")
        rect("panel_edge_r", 8.28, 8.5, 0.10, 26.0, "#9E9B93")
        line("panel_edge_lh", [(2.60, -4.0), (2.60, 21.0)], 0.05, "#F6F4EE", alpha=0.8)
        line("panel_edge_rh", [(8.20, -4.0), (8.20, 21.0)], 0.05, "#F6F4EE", alpha=0.8)
        # overall sheen
        poly("panel_sheen", [(2.6, 21.5), (4.4, 21.5), (3.1, -4.0), (2.6, -4.0)], "#FFFFFF", alpha=0.07)

    with layer(1):
        # indicator housing
        icx, icy = 5.40, 17.05
        rrect("pind_shadow", icx, icy - 0.09, 3.2, 1.6, 0.14, "#000000", alpha=0.28)
        rrect("pind_outer", icx, icy, 3.04, 1.46, 0.12, "#2A3036", grad="#48525A", grad_mid="#353C43")
        rrect("pind_inner", icx, icy, 2.62, 1.04, 0.07, "#060708")
        rect("pind_gloss", icx, icy + 0.44, 2.4, 0.05, "#FFFFFF", alpha=0.14)
        ind_ok = text("pind_ok", "OK", icx, icy - 0.02, 0.74, ORANGE)
        ind_q = text("pind_q", "?", icx, icy - 0.02, 0.82, "#FF7A45")
        # faint orange halo behind the active indicator text
        ellipse("pind_halo", icx, icy, 1.2, 0.5, "#FF6A3A", alpha=0.10, seg=24)

        # buttons
        for i, label in enumerate(PANEL_LABELS):
            cy = by(i)
            circle(f"pbtn_well{i}", icx, cy, 0.63, "#8E918E", alpha=0.9, seg=40, grad="#B9BCB8")
            # unlit group
            u_un = circle(f"pbtn_u_base{i}", icx, cy, 0.535, "#B7B9B6", seg=40, grad="#D7D8D4")
            u_face = circle(f"pbtn_u_face{i}", icx, cy, 0.47, "#F2F3F1", seg=40, grad="#FFFFFF",
                            grad_mid="#F5F5F3", grad_axis="Y")
            u_ring = ring(f"pbtn_u_ring{i}", icx, cy, 0.53, 0.055, "#8C8F8D", seg=44)
            u_hi = arc(f"pbtn_u_hi{i}", icx, cy, 0.40, 105, 165, 0.045, "#FFFFFF", alpha=0.9)
            u_sh = arc(f"pbtn_u_sh{i}", icx, cy, 0.40, 285, 345, 0.045, "#9C9F9C", alpha=0.8)
            size = 0.50 if len(label) == 1 else (0.46 if label == "10" else 0.40)
            u_txt = text(f"pbtn_u_txt{i}", label, icx, cy - 0.025, size, "#2A3138")
            unlit = [u_un, u_face, u_ring, u_hi, u_sh, u_txt]
            # lit group
            glow = ellipse(f"pbtn_l_glow{i}", icx, cy, 0.86, 0.86, "#FFD24A", alpha=0.26, seg=30)
            l_base = circle(f"pbtn_l_base{i}", icx, cy, 0.535, "#C7951F", seg=40, grad="#E9B93C")
            l_face = circle(f"pbtn_l_face{i}", icx, cy, 0.47, "#FFD64F", seg=40, grad="#FFE98A",
                            grad_mid="#FFDC5E", grad_axis="Y")
            l_ring = ring(f"pbtn_l_ring{i}", icx, cy, 0.53, 0.055, "#FFEDB0", seg=44)
            l_hi = arc(f"pbtn_l_hi{i}", icx, cy, 0.40, 105, 165, 0.045, "#FFF9DE", alpha=0.95)
            l_sh = arc(f"pbtn_l_sh{i}", icx, cy, 0.40, 285, 345, 0.045, "#D18F18", alpha=0.8)
            l_txt = text(f"pbtn_l_txt{i}", label, icx, cy - 0.025, size, "#6B2608")
            lit = [glow, l_base, l_face, l_ring, l_hi, l_sh, l_txt]
            btns[label] = {"lit": lit, "unlit": unlit, "y": cy, "x": icx}
            set_visible(lit, False)
            set_visible(unlit, True)

    def set_lit(label, on):
        b = btns[str(label)]
        set_visible(b["lit"], bool(on))
        set_visible(b["unlit"], not bool(on))

    def set_indicator(txt):
        set_visible([ind_ok], txt == "OK")
        set_visible([ind_q], txt != "OK")

    set_indicator(indicator_text)
    return {"kind": "panel", "btns": btns, "set_lit": set_lit, "set_indicator": set_indicator,
            "cx": 5.40, "top_y": by(0), "bottom_y": by(10)}


def set_visible(objs, visible):
    for o in objs:
        o.hide_render = not visible
        o.hide_viewport = not visible


# ---------------------------------------------------------------------------
# 10th-floor hallway with apartment door 10A
# ---------------------------------------------------------------------------
def make_hall10(open_angle=0.0, seed=4):
    """10th-floor hallway: lift on the left, wooden door 10A on the right."""
    with layer(0):
        wall_bg(-3.2, 3.5, 14.3, 22.7, WALL_TOP, WALL_BOT, seed=seed)
        terrazzo(3.50, x0=-3.6, x1=14.6, bottom=-6.0, seed=seed + 2)
    # dark interior of apartment 10A behind the hinged leaf
    with layer(1):
        rect("apt_inside", 8.15, 8.55, 3.60, 10.0, "#2E211D", grad="#5C3F31",
             grad_mid="#46302A", grad_axis="Y")
        ellipse("apt_insidelight", 8.6, 9.6, 1.3, 2.2, "#FFC97A", alpha=0.22, seg=24)
        rect("apt_insidefloor", 8.15, 3.85, 3.6, 0.7, "#6B4A34", grad="#8E6345")
        # hint of a warm room at the far right edge
        rrect("apt_roomdoor", 9.55, 7.9, 0.55, 6.0, 0.05, "#7C4D30", alpha=0.8)
        circle("apt_roomlamp", 9.55, 11.4, 0.22, "#FFDD9A", alpha=0.75, seg=18)
    # static lift doors on the left
    with layer(10):
        door_leaf("hall_liftL", -0.45, 9.0)
        door_leaf("hall_liftR", 1.75, 9.0)

    # door frame
    with layer(20):
        rrect("apt_frame_sh", 8.15, 8.58, 4.42, 10.96, 0.26, "#000000", alpha=0.22)
        rrect("apt_frame_o", 8.15, 8.68, 4.36, 10.90, 0.24, "#57361F", grad="#80502F")
        rrect("apt_frame", 8.15, 8.66, 4.16, 10.70, 0.20, "#A9633A", grad="#D08B58",
              grad_mid="#BE7647", grad_axis="Y")
        rrect("apt_reveal", 8.15, 8.58, 3.78, 10.30, 0.10, "#2A1710")
        # frame wood bevel highlights
        line("apt_frame_hi", [(6.15, 13.72), (6.06, 9.0), (6.15, 3.66)], 0.045, "#E7B183", alpha=0.6)
        rrect("apt_sill", 8.15, 3.50, 4.5, 0.20, 0.05, "#B7B0A4", grad="#D9D3C8")

    # hinged door leaf 10A (teal)
    with layer(30):
        hinge = empty("apt_door_hinge", 6.38, 8.55, 0.0)
        lw, lh = 3.48, 9.96
        rrect("apt_door_o", lw / 2, 0, lw + 0.08, lh + 0.08, 0.12, "#173E44", parent=hinge, rot=0)
        rrect("apt_door", lw / 2, 0, lw, lh, 0.10, "#2C6E76", parent=hinge, grad="#46939B",
              grad_mid="#39848C", grad_axis="Y")
        # wood-grain like vertical highlights
        rect("apt_door_hi", lw * 0.28, 0.4, 0.11, lh - 0.7, "#8FD0D3", parent=hinge, alpha=0.25)
        rect("apt_door_hi2", lw * 0.72, 0.2, 0.06, lh - 1.0, "#12393F", parent=hinge, alpha=0.22)
        pw, ph = lw * 0.34, 2.45
        for sgn in (-1, 1):
            px = lw / 2 + sgn * lw * 0.225
            for j, (py, phh) in enumerate(((3.05, 2.55), (-2.10, 4.30))):
                rrect(f"apt_dp_o{j}{sgn}", px, py, pw + 0.12, phh + 0.12, 0.09, "#1C5058", parent=hinge)
                rrect(f"apt_dp{j}{sgn}", px, py, pw, phh, 0.07, "#3A858D", parent=hinge,
                      grad="#57A3AA", grad_mid="#4897A0", grad_axis="Y")
                line(f"apt_dp_hi{j}{sgn}", [(px - pw * 0.30, py + phh * 0.40), (px - pw * 0.30, py - phh * 0.40)],
                     0.045, "#8ED2D6", parent=hinge, alpha=0.55)
        # brass handle + plate
        hx = lw - 0.36
        rrect("apt_handle_plate", hx, -0.45, 0.26, 0.95, 0.10, "#B58B3F", parent=hinge, grad="#E8C470")
        circle("apt_handle_rose", hx, -0.12, 0.17, "#D2A650", parent=hinge, seg=24, grad="#F2D388")
        line("apt_handle_lever", [(hx, -0.12), (hx - 0.44, -0.16)], 0.11, "#E3BD62", parent=hinge)
        circle("apt_handle_tip", hx - 0.44, -0.16, 0.07, "#F5DC97", parent=hinge, seg=16)
        rrect("apt_letter", lw / 2 + 0.0, lh * 0.405, 0.42, 0.16, 0.04, "#D8B258", parent=hinge,
              grad="#F2D68C")

    with layer(31):
        lift_frame(0.65, 3.50, 14.56, opening_w=4.46)
        # lift indicator sign
        icx, icy = 0.65, 16.20
        rrect("hall_ind_sh", icx, icy - 0.07, 1.72, 0.90, 0.14, "#000000", alpha=0.25)
        rrect("hall_ind_o", icx, icy, 1.62, 0.82, 0.12, "#23282D", grad="#424A51")
        rrect("hall_ind", icx, icy, 1.36, 0.58, 0.07, "#08090B")
        text("hall_ind_t", "10", icx, icy - 0.02, 0.44, "#F86A3C")
        # wainscot between lift and door + right of door
        _skirting(3.14, 5.96, y0=3.50, y1=4.55, seed=seed + 1)
        _wainscot_block(3.14, 5.96, y0=4.55, y1=7.95, seed=seed + 2, cell=0.70)
        _skirting(10.36, 14.4, y0=3.50, y1=4.55, seed=seed + 3)
        _wainscot_block(10.36, 14.4, y0=4.55, y1=7.95, seed=seed + 4, cell=0.70)
        # 10A plaque
        pcx, pcy = 4.55, 10.55
        rrect("hall_plaque_sh", pcx, pcy - 0.07, 2.36, 1.0, 0.16, "#000000", alpha=0.22)
        rrect("hall_plaque_o", pcx, pcy, 2.26, 0.92, 0.14, "#7A531C")
        rrect("hall_plaque", pcx, pcy, 2.14, 0.80, 0.11, "#2A3A44", grad="#3D5360", grad_mid="#324651")
        rrect("hall_plaque_in", pcx, pcy, 1.94, 0.62, 0.08, "#1D2B33")
        text("hall_plaque_t", "10A", pcx, pcy - 0.015, 0.47, "#FFE7A6", spacing=1.06)
        sconce(4.55, 12.55, 0.82)
        # sconce above the door frame
        sconce(8.15, 15.25, 0.95)
        # door mat
        rrect("hall_mat_o", 8.15, 3.74, 3.1, 0.58, 0.14, "#7E3A27")
        rrect("hall_mat", 8.15, 3.74, 2.98, 0.48, 0.11, "#BF5F42", grad="#DB8261", grad_mid="#CC6E50")
        line("hall_mat_l1", [(6.95, 3.86), (9.35, 3.86)], 0.035, "#F3B48F", alpha=0.8)
        line("hall_mat_l2", [(6.95, 3.62), (9.35, 3.62)], 0.035, "#8E4630", alpha=0.8)
        # wall switch beside the door
        rrect("hall_switch_o", 10.72, 7.15, 0.34, 0.52, 0.06, "#E4DCCB", grad="#F7F1E4")
        rrect("hall_switch", 10.72, 7.15, 0.20, 0.32, 0.04, "#D2C8B4")

    with layer(40):
        rect("hall_tint", 5.4, 9.9, 18.0, 23.0, "#3A2A52", alpha=0.045)
        ellipse("hall_warm", 8.2, 14.4, 4.8, 3.4, "#FFD489", alpha=0.10, seg=28)

    def set_door_open(a):
        hinge.scale.x = 1.0 - 0.86 * clamp(a)

    set_door_open(open_angle)
    return {"kind": "hall10", "door_hinge": hinge, "set_door_open": set_door_open,
            "cx": 8.15, "floor_y": 3.50}


# ---------------------------------------------------------------------------
# Stairwell
# ---------------------------------------------------------------------------
STAIR_TREAD = 0.90
STAIR_RISE = 0.55
STAIR_STEPS = 8
STAIR_BASE = 0.60
STAIR_X0 = 1.00


def stair_path(u):
    """Position (x, y) and facing (+1/-1) for progress u in [0, 3] flights."""
    u = clamp(u, 0.0, 3.0)
    fl = min(2, int(u))
    p = u - fl
    if fl == 0:
        return STAIR_X0 + 7.2 * p, STAIR_BASE + 4.4 * p, 1
    if fl == 1:
        return (STAIR_X0 + 7.2) - 7.2 * p, (STAIR_BASE + 4.4) + 4.4 * p, -1
    return STAIR_X0 + 7.2 * p, (STAIR_BASE + 8.8) + 4.4 * p, 1


def _stair_flight(name, x0, base, direction=1):
    n, run, rise = STAIR_STEPS, STAIR_TREAD, STAIR_RISE
    xe = x0 + direction * n * run
    top_pts = []
    for i in range(n):
        xa = x0 + direction * i * run
        xb = x0 + direction * (i + 1) * run
        ya = base + i * rise
        yb = base + (i + 1) * rise
        top_pts.append((xa, ya))
        top_pts.append((xb, ya))
        top_pts.append((xb, yb))
    deep = 9.0
    sil = top_pts + [(xe, base - deep), (x0, base - deep)]
    poly(f"{name}_fill", sil, "#A85D3A", grad="#CC7E55", grad_mid="#BC6C47", grad_axis="Y")
    # shaded underside strip
    under = []
    for i in range(n):
        xa = x0 + direction * i * run
        xb = x0 + direction * (i + 1) * run
        ya = base + i * rise
        under.append([(xa, ya - 0.30), (xb, ya - 0.30)])
        under.append([(xb, ya - 0.30), (xb, ya - 0.06)])
    from draw import _curve_obj
    _curve_obj(f"{name}_shade", under, 0.065, "#7E3F25", alpha=0.75)
    # nose highlight + outline
    line(f"{name}_outline", top_pts, 0.11, "#3A1F14")
    hi = []
    for i in range(n):
        xa = x0 + direction * i * run
        xb = x0 + direction * (i + 1) * run
        ya = base + i * rise
        hi.append([(xa + direction * 0.08, ya - 0.075), (xb - direction * 0.08, ya - 0.075)])
    _curve_obj(f"{name}_tread_hi", hi, 0.055, "#EDB48C", alpha=0.85)
    # little zellige-coloured diamonds on each riser/tread for Moroccan character
    cols = ["#2F8F94", "#2E63B8", "#F2C43B", "#4FA35E"]
    for i in range(n):
        xb = x0 + direction * (i + 1) * run
        ya = base + i * rise
        cx_ = xb - direction * run * 0.5
        cy_ = ya - 0.19
        poly(f"{name}_diam{i}", [(cx_, cy_ - 0.085), (cx_ + 0.13, cy_), (cx_, cy_ + 0.085), (cx_ - 0.13, cy_)],
             cols[i % len(cols)], alpha=0.9)


def _stair_rail(name, x0, base, direction=1):
    n, run, rise = STAIR_STEPS, STAIR_TREAD, STAIR_RISE
    xe = x0 + direction * n * run
    yb0 = base + 2.10
    yb1 = base + n * rise + 2.10
    slope = (yb1 - yb0) / (xe - x0)
    line(f"{name}_rail", [(x0, yb0), (xe, yb1)], 0.115, NAVY)
    line(f"{name}_rail_hi", [(x0 + 0.15, yb0 + 0.055), (xe - 0.15 * direction, yb1 + 0.055)], 0.035, "#7E8A98", alpha=0.7)
    k = 0.35
    while k < n:
        xb = x0 + direction * k * run
        yn = base + rise * k - 0.03
        yr = yb0 + slope * (xb - x0)
        line(f"{name}_bal{k:.1f}", [(xb, yn), (xb, yr)], 0.06, NAVY)
        k += 0.9
    # decorative curl at the top
    ex, ey = xe, yb1
    curl = [(ex, ey), (ex + direction * 0.28, ey + 0.20), (ex + direction * 0.48, ey + 0.05),
            (ex + direction * 0.32, ey - 0.06)]
    line(f"{name}_curl", curl, 0.09, NAVY)
    return xe, yb1


def _landing_rail(name, xa, xb, ytop):
    yr = ytop + 2.10
    line(f"{name}_rail", [(xa, yr), (xb, yr)], 0.115, NAVY)
    line(f"{name}_rail_hi", [(xa + 0.15, yr + 0.055), (xb - 0.15, yr + 0.055)], 0.035, "#7E8A98", alpha=0.7)
    x = xa
    while x <= xb + 0.01:
        line(f"{name}_bal{int(round(x * 10))}", [(x, ytop - 0.03), (x, yr)], 0.06, NAVY)
        x += 1.1


def make_stairs(seed=3):
    """Multi-flight stairwell at dusk with a tall window and floor medallions.

    Use stair_path(u) (u=0..3) to place characters; camera follows upward.
    """
    with layer(0):
        wall_bg(-3.5, -5.0, 14.6, 28.0, "#EFE4D2", "#E0D0B8", seed=seed, n_speck=150)
        rect("stairs_void", 5.4, -6.5, 20.0, 5.0, "#3B2A24", grad="#543A2E")
    # wall decor: big window, medallions, poster, lamps
    with layer(10):
        window_view(5.2, 10.05, 9.65, 16.05, mode="dusk", seed=seed + 2)
        sconce(2.35, 16.7, 1.0)
        sconce(11.98, 12.3, 0.95)
        # zellige dado strip on the far-left wall remnant
        zellige(-3.5, -1.0, -2.35, 5.2, cell=0.9, seed=seed + 5)
        _skirting(-3.5, -2.3, y0=-1.0, y1=5.2)
        # small framed picture on the bottom landing wall
        art_frame(-1.85, 0.6, 0.35, 2.9, style="arch", seed=seed)
        # wall lamp above medallion 8
        sconce(1.1, 8.3, 0.85)
        # simple top-floor arrow sign
        rrect("stair_sign_o", 11.8, 18.6, 1.9, 0.62, 0.12, "#3A2A16")
        rrect("stair_sign", 11.8, 18.6, 1.76, 0.50, 0.09, "#2A2016")
        text("stair_sign_t", "UP", 11.95, 18.60, 0.30, "#FFE7A6", spacing=1.1)
        poly("stair_sign_a", [(11.1, 18.6), (11.32, 18.76), (11.32, 18.44)], "#FFE7A6")

    # masonry under the landings (gives a solid zig-zag stair mass)
    with layer(15):
        for k, (xa, xb, ytop) in enumerate(((8.2, 12.9, 5.0), (0.75, 5.4, 9.4), (8.2, 12.9, 13.8))):
            rect(f"stair_mass{k}", (xa + xb) / 2, (ytop - 5.4) / 2, xb - xa, ytop + 5.4, "#94573A",
                 grad="#B47C5E", grad_mid="#A46A4E", grad_axis="Y")
            lines = [[(xa + 0.15, yy), (xb - 0.15, yy)] for yy in [ytop - 0.7 - 0.75 * i for i in range(1, 9)] if yy > -5.2]
            if lines:
                from draw import _curve_obj
                _curve_obj(f"stair_mass_l{k}", lines, 0.035, "#7C452D", alpha=0.35)

    # flights + landings + rails
    with layer(20):
        _stair_flight("fl1", STAIR_X0, STAIR_BASE, 1)
        # landing 1
        rrect("land1", 10.55, 4.74, 4.7, 0.52, 0.04, "#B96A45", grad="#D38A60")
        line("land1_hi", [(8.3, 4.98), (12.85, 4.98)], 0.06, "#EDB48C", alpha=0.85)
        _stair_flight("fl2", STAIR_X0 + 7.2, STAIR_BASE + 4.4, -1)
        rrect("land2", 3.075, 9.14, 4.7, 0.52, 0.04, "#B96A45", grad="#D38A60")
        line("land2_hi", [(0.78, 9.38), (5.35, 9.38)], 0.06, "#EDB48C", alpha=0.85)
        _stair_flight("fl3", STAIR_X0, STAIR_BASE + 8.8, 1)
        rrect("land3", 10.55, 13.54, 4.7, 0.52, 0.04, "#B96A45", grad="#D38A60")
        line("land3_hi", [(8.3, 13.78), (12.85, 13.78)], 0.06, "#EDB48C", alpha=0.85)

    with layer(25):
        # floor medallions on visible wall areas
        for k, (label, mx, my) in enumerate((("8", 10.9, 8.05), ("9", 3.2, 14.85), ("10", 10.9, 17.35))):
            circle(f"stair_med_o{label}", mx, my, 0.72, "#5B4633", seg=36)
            circle(f"stair_med{label}", mx, my, 0.64, "#F5ECD9", grad="#FFF9EC", seg=36)
            ring(f"stair_med_r{label}", mx, my, 0.55, 0.075, "#2A9A9E", seg=36)
            text(f"stair_med_t{label}", label, mx, my - 0.03, 0.52 if len(label) == 1 else 0.42, "#23414A")
            poly(f"stair_med_p{label}", [(mx, my - 0.94), (mx + 0.16, my - 0.74), (mx - 0.16, my - 0.74)], "#2A9A9E")

    with layer(30):
        # landing rails (first two flights) + flight rails
        _landing_rail("lr1", 8.25, 12.85, 5.0)
        _landing_rail("lr2", 0.78, 5.35, 9.4)
        _stair_rail("r1", STAIR_X0, STAIR_BASE, 1)
        _stair_rail("r2", STAIR_X0 + 7.2, STAIR_BASE + 4.4, -1)
        _stair_rail("r3", STAIR_X0, STAIR_BASE + 8.8, 1)
        _landing_rail("lr3", 8.25, 12.85, 13.8)

    with layer(40):
        rect("stairs_tint", 5.4, 11.0, 22.0, 40.0, "#2B2B5A", alpha=0.07)
        ellipse("stairs_window_glow", 7.4, 13.0, 3.8, 3.2, "#FFD9A0", alpha=0.10, seg=28)

    return {"kind": "stairs", "cx": 6.0, "stair_path": stair_path}


# ---------------------------------------------------------------------------
# Inside the lift
# ---------------------------------------------------------------------------
def make_elevator_interior(floor_label="10", seed=6):
    """Warm wood-panelled lift cab with ceiling light, handrail and indicator."""
    with layer(0):
        rect("elev_wall", 5.4, 10.6, 13.0, 19.0, "#B76A38", grad="#DA8D53",
             grad_mid="#CC7C46", grad_axis="Y")
        # wide alternating vertical panels
        for k in range(9):
            xa = -0.6 + k * 1.5
            rect(f"elev_plank{k}", xa + 0.75, 10.6, 1.44, 19.0,
                 "#E7A26A" if k % 2 else "#8F4B25", alpha=0.10)
            line(f"elev_plank_s{k}", [(xa, 2.2), (xa, 20.0)], 0.055, "#8E4A24", alpha=0.55)
        rnd = random.Random(seed)
        grain = []
        for k in range(28):
            gx = rnd.uniform(-0.5, 11.2)
            grain.append([(gx, 2.4), (gx + rnd.uniform(-0.15, 0.15), 10.0), (gx + rnd.uniform(-0.2, 0.2), 19.5)])
        from draw import _curve_obj
        _curve_obj("elev_grain", grain, 0.04, "#9A5229", alpha=0.42)
        # side pilasters
        for sgn, px in enumerate((0.15, 10.65)):
            rect(f"elev_pilaster{sgn}", px, 10.6, 0.95, 19.0, "#8E4A24", grad="#B4683A", grad_axis="X")
            line(f"elev_pilaster_hi{sgn}", [(px - 0.34, 1.6), (px - 0.34, 19.6)], 0.055, "#E3A26C", alpha=0.6)
        # ceiling
        rect("elev_ceiling", 5.4, 17.65, 13.0, 2.6, "#8A4A26", grad="#B56839")
        rrect("elev_ceiling_trim", 5.4, 16.42, 12.4, 0.24, 0.06, "#6B381C")
        line("elev_ceiling_hi", [(0.2, 16.55), (10.6, 16.55)], 0.045, "#E7B183", alpha=0.45)
        # light fixture
        rrect("elev_light_housing", 5.4, 17.25, 4.3, 1.05, 0.20, "#5E3219")
        rrect("elev_light", 5.4, 17.25, 3.95, 0.78, 0.16, "#FFF6DD", grad="#FFFFFF", grad_mid="#FFF9E8")
        rrect("elev_light_core", 5.4, 17.25, 3.1, 0.44, 0.12, "#FFFFFF")
        ellipse("elev_glow", 5.4, 16.95, 3.3, 1.15, "#FFE9BE", alpha=0.10, seg=28)
        # floor
        terrazzo(3.25, x0=-1.2, x1=12.0, bottom=-6.0, seed=seed + 2)

    with layer(10):
        # handrail
        rrect("elev_rail_sh", 5.4, 7.43, 9.9, 0.24, 0.1, "#3A1D0F", alpha=0.35)
        rrect("elev_rail", 5.4, 7.52, 9.8, 0.19, 0.09, "#8F979D", grad="#E1E6E9",
              grad_mid="#B4BCC1")
        line("elev_rail_hi", [(0.7, 7.59), (10.1, 7.59)], 0.04, "#FFFFFF", alpha=0.65)
        for k, bx in enumerate((1.1, 5.4, 9.7)):
            rrect(f"elev_bracket{k}", bx, 7.42, 0.26, 0.34, 0.05, "#6C747A", grad="#9AA2A8")
            circle(f"elev_bracket_s{k}", bx, 7.40, 0.045, "#3E454B", seg=12)
        # left tall mirror with golden frame
        rrect("elev_mirror_o", 1.55, 10.65, 2.15, 6.4, 0.14, "#6E4A1F")
        rrect("elev_mirror_f", 1.55, 10.65, 2.02, 6.27, 0.12, "#D8AE58", grad="#F0D086", grad_mid="#E2BD69")
        rrect("elev_mirror_g", 1.55, 10.65, 1.78, 6.03, 0.08, "#9FC0CE", grad="#D7E7EE", grad_mid="#BBD5E0")
        poly("elev_mirror_sh", [(0.78, 13.55), (1.30, 13.55), (0.98, 7.85), (0.72, 7.75)], "#FFFFFF", alpha=0.38)
        poly("elev_mirror_sh2", [(1.55, 13.55), (1.72, 13.55), (1.42, 7.82), (1.35, 7.78)], "#FFFFFF", alpha=0.24)

        # right control panel column
        rrect("elev_panel_o", 9.22, 11.25, 1.08, 7.1, 0.14, "#333B42")
        rrect("elev_panel", 9.22, 11.25, 0.92, 6.94, 0.10, "#B8BEC2", grad="#E1E5E7",
              grad_mid="#CBD0D3", grad_axis="Y")
        for k in range(7):
            gx = 8.92 + (k % 2) * 0.28
            gy = 14.0 - k * 0.18
            rect(f"elev_spk{k}", gx, gy, 0.14, 0.045, "#6E767C", alpha=0.8)
        for k, lab in enumerate(PANEL_LABELS[:10]):
            by_ = 12.75 - k * 0.47
            circle(f"elev_pbtn_o{k}", 9.22, by_, 0.19, "#3D444A", seg=20)
            circle(f"elev_pbtn{k}", 9.22, by_, 0.155, AMBER if lab == floor_label else "#F1F2F0", seg=20,
                   grad="#FFE27A" if lab == floor_label else "#FFFFFF")
            text(f"elev_pbtn_t{k}", lab, 9.22, by_ - 0.012, 0.15 if len(lab) < 2 else 0.12, "#26313A")
        # small emergency phone hatch
        rrect("elev_phone_o", 9.22, 8.2, 0.62, 0.52, 0.08, "#4A5259")
        rrect("elev_phone", 9.22, 8.2, 0.48, 0.38, 0.05, "#7B858C", grad="#9DA6AC")
        circle("elev_phone_led", 9.35, 8.28, 0.035, "#F25A2E", seg=10)

    with layer(20):
        # digital floor indicator at top centre
        icx, icy = 5.4, 15.35
        rrect("elev_ind_sh", icx, icy - 0.08, 2.65, 1.32, 0.18, "#000000", alpha=0.3)
        rrect("elev_ind_o", icx, icy, 2.5, 1.18, 0.15, "#1E2327", grad="#3D454C", grad_mid="#2B3137")
        rrect("elev_ind_in", icx, icy, 2.12, 0.84, 0.09, "#07080A")
        ellipse("elev_ind_glow", icx, icy, 1.2, 0.45, "#FF7A3A", alpha=0.12, seg=24)
        floor_txt = text("elev_floor_txt", floor_label, icx, icy - 0.025, 0.64 if len(floor_label) < 2 else 0.58, "#FF6A3C")
        # direction arrows beside the display
        for k, (px, sgn) in enumerate(((3.72, 1), (7.08, -1))):
            rrect(f"elev_arrow_plate{k}", px, icy, 0.62, 0.70, 0.10, "#2A3035", grad="#434B52")
            poly(f"elev_arrow{k}", [(px, icy + sgn * 0.20), (px + 0.17, icy - sgn * 0.10), (px - 0.17, icy - sgn * 0.10)],
                 "#FF9A5E")
        # ding sparkle group (hidden until arrival)
        ding = []
        cx_, cy_ = 7.55, 16.55
        ding.append(line("elev_ding_l1", [(cx_ - 0.15, cy_ + 0.15), (cx_ - 0.42, cy_ + 0.42)], 0.075, "#FFE08A"))
        ding.append(line("elev_ding_l2", [(cx_, cy_ + 0.22), (cx_, cy_ + 0.56)], 0.075, "#FFE08A"))
        ding.append(line("elev_ding_l3", [(cx_ + 0.15, cy_ + 0.15), (cx_ + 0.42, cy_ + 0.42)], 0.075, "#FFE08A"))
        ding.append(text("elev_ding_t", "DING!", cx_ + 0.02, cy_ - 0.12, 0.32, "#FFE08A", alpha=0.95))
        set_visible(ding, False)

    with layer(40):
        rect("elev_tint", 5.4, 9.9, 18.0, 24.0, "#FFB35C", alpha=0.06)

    def set_floor(label):
        floor_txt.data.body = str(label)

    def set_ding(on):
        set_visible(ding, bool(on))

    return {"kind": "elevator_in", "floor_txt": floor_txt, "set_floor": set_floor,
            "set_ding": set_ding, "cx": 5.4}


# ---------------------------------------------------------------------------
# Street (day + rain share one rich facade)
# ---------------------------------------------------------------------------
def arch_pts(cx, y0, w, y_spring, y_peak, n=12, scale=1.0, dy=0.0):
    """Closed Moorish-style pointed arch polygon (sits on y0)."""
    sw = w * scale
    sp = y_spring + dy * 0.6
    pk = y_peak + dy
    left = []
    for i in range(n + 1):
        t = i / n
        x = cx - sw / 2 + (sw / 2) * (t ** 0.72)
        y = sp + (pk - sp) * (t ** 1.32)
        left.append((x, y))
    right = [(2 * cx - x, y) for x, y in reversed(left[:-1])]
    return [(cx - sw / 2, y0 + dy)] + left + right + [(cx + sw / 2, y0 + dy)]


def awning(x0, x1, y_top, y_bot, drop=0.46, c1="#2F8F5B", c2="#EAF3DF", n=9, slant=0.32):
    """Scalloped market awning with alternating stripes."""
    d1, d2 = lerp_hex(c1, "#000000", 0.16), lerp_hex(c2, "#000000", 0.10)
    # shadow under awning
    poly("awn_shadow", [(x0 - slant, y_bot - drop), (x1 - slant, y_bot - drop),
                        (x1 - slant - 0.35, y_bot - drop - 0.55), (x0 - slant - 0.35, y_bot - drop - 0.55)],
         "#3B2A1A", alpha=0.16)
    for i in range(n):
        xt0, xt1 = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        xf0, xf1 = xt0 - slant, xt1 - slant
        col = c1 if i % 2 == 0 else c2
        poly(f"awn_stripe{i}", [(xt0, y_top), (xt1, y_top), (xf1, y_bot), (xf0, y_bot)], col)
        # valance stripe + scallop
        dcol = d1 if i % 2 == 0 else d2
        poly(f"awn_val{i}", [(xf0, y_bot), (xf1, y_bot), (xf1, y_bot - drop), (xf0, y_bot - drop)], dcol)
        cx_, rx_ = (xf0 + xf1) / 2, (xf1 - xf0) / 2
        pts = [(xf0, y_bot - drop), (xf1, y_bot - drop)]
        for a in range(0, 181, 20):
            pts.append((cx_ + rx_ * math.cos(math.radians(a)), y_bot - drop - 0.17 * math.sin(math.radians(a))))
        poly(f"awn_scal{i}", pts, dcol)
    # fold shadows
    folds = [[(lerp(x0, x1, i / n), y_top - 0.05), (lerp(x0 - slant, x1 - slant, i / n), y_bot + 0.02)] for i in range(1, n)]
    from draw import _curve_obj
    _curve_obj("awn_folds", folds, 0.035, "#1E4E35", alpha=0.35)
    # rod + outline
    rrect("awn_rod", (x0 + x1) / 2, y_top + 0.06, (x1 - x0) + 0.3, 0.16, 0.07, "#5C3A20", grad="#8A5A35")
    line("awn_topline", [(x0, y_top), (x1, y_top)], 0.075, "#1F4A33")
    line("awn_botline", [(x0 - slant, y_bot), (x1 - slant, y_bot)], 0.065, "#1F4A33", alpha=0.8)
    # diagonal bracket bars
    line("awn_arm_l", [(x0 + 0.15, y_top - 0.05), (x0 + 0.55, y_top - 0.62)], 0.07, "#4A3A2A")
    line("awn_arm_r", [(x1 - 0.15, y_top - 0.05), (x1 - 0.55, y_top - 0.62)], 0.07, "#4A3A2A")


def _shutter_window(cx, cy, w, h, shutter="#2F9A9B", name="sw"):
    rrect(f"{name}_frame", cx, cy, w + 0.28, h + 0.28, 0.07, "#F3E8D2", grad="#FFF8EA")
    rrect(f"{name}_glass", cx, cy, w, h, 0.03, "#3C5A78", grad="#76A5C7", grad_mid="#547A9C", grad_axis="Y")
    line(f"{name}_gl_v", [(cx, cy - h / 2), (cx, cy + h / 2)], 0.075, "#F3E8D2")
    line(f"{name}_gl_h", [(cx - w / 2, cy + h * 0.08), (cx + w / 2, cy + h * 0.08)], 0.075, "#F3E8D2")
    poly(f"{name}_gloss", [(cx - w / 2, cy + h / 2), (cx - w * 0.18, cy + h / 2),
                           (cx - w * 0.40, cy - h / 2), (cx - w / 2, cy - h / 2)], "#FFFFFF", alpha=0.14)
    shd = lerp_hex(shutter, "#000000", 0.22)
    for sgn in (-1, 1):
        sx = cx + sgn * (w / 2 + w * 0.24 + 0.10)
        rrect(f"{name}_sh_o{sgn}", sx, cy, w * 0.46 + 0.08, h + 0.2, 0.05, shd, grad=shutter,
              grad_axis="Y")
        slats = [[(sx - w * 0.17, cy - h / 2 + 0.14 + k * 0.17), (sx + w * 0.17, cy - h / 2 + 0.14 + k * 0.17)]
                 for k in range(int((h + 0.1) / 0.17))]
        from draw import _curve_obj
        _curve_obj(f"{name}_slats{sgn}", slats, 0.035, shd, alpha=0.8)


def _lantern(x, y, scale=1.0, name="lantern"):
    s = scale
    ellipse(f"{name}_glow", x, y, 1.3 * s, 1.3 * s, "#FFE2A0", alpha=0.18, seg=24)
    line(f"{name}_arm", [(x, y + 0.95 * s), (x, y + 0.45 * s)], 0.07 * s, "#3B3F45")
    poly(f"{name}_top", [(x - 0.30 * s, y + 0.46 * s), (x + 0.30 * s, y + 0.46 * s), (x, y + 0.72 * s)], "#3B3F45")
    poly(f"{name}_body", [(x - 0.26 * s, y + 0.40 * s), (x + 0.26 * s, y + 0.40 * s),
                          (x + 0.19 * s, y - 0.30 * s), (x - 0.19 * s, y - 0.30 * s)],
         "#FFE39A", grad="#FFF6D8", grad_mid="#FFEEB8", grad_axis="Y")
    line(f"{name}_bar1", [(x - 0.09 * s, y + 0.40 * s), (x - 0.06 * s, y - 0.30 * s)], 0.045 * s, "#5B4A2A")
    line(f"{name}_bar2", [(x + 0.09 * s, y + 0.40 * s), (x + 0.06 * s, y - 0.30 * s)], 0.045 * s, "#5B4A2A")
    poly(f"{name}_bot", [(x - 0.22 * s, y - 0.30 * s), (x + 0.22 * s, y - 0.30 * s), (x, y - 0.52 * s)], "#3B3F45")
    circle(f"{name}_finial", x, y + 0.80 * s, 0.07 * s, "#3B3F45", seg=14)


def _palm_silhouette(x, y, s=1.0, name="palm", col="#2F6F52", col2="#3F8A63", zroot=0.0):
    root = empty(f"{name}_root", x, y, zroot)
    root.scale = (s, s, 1.0)
    _zc = [0]

    def zl():
        _zc[0] += 1
        return _zc[0] * 0.0008
    trunk = [(0, 0), (0.18, 1.6), (0.30, 3.2), (0.28, 4.6)]
    line(f"{name}_trunk", [(p[0], p[1]) for p in trunk], 0.36, "#8A6240", parent=root, z=zl())
    for k in range(4):
        line(f"{name}_tr_{k}", [(-0.25, k * 1.1 + 0.3), (0.20, k * 1.1 + 0.55)], 0.07, "#6E4B2E", parent=root, z=zl(), alpha=0.75)
    fronds = [(-2.0, 5.2, 25), (-1.3, 6.0, 55), (-0.4, 6.35, 82), (0.5, 6.25, 98), (1.4, 5.85, 125), (2.05, 5.1, 155),
              (-1.5, 4.55, -18), (1.5, 4.5, 198)]
    for i, (dx, dy, ang) in enumerate(fronds):
        cx_, cy_ = 0.28 + dx * 0.5, 4.55 + (dy - 4.5) * 0.72
        ellipse(f"{name}_fr{i}", cx_, cy_, 1.05, 0.28, col if i % 2 == 0 else col2, parent=root, seg=20,
                rot=ang - 90 if abs(dx) > 1.2 else ang * 0.35, grad=lerp_hex(col, "#000000", 0.25), grad_axis="Y")
    return root


def make_street(rain=False, seed=8):
    """Side-scrolling Moroccan street: zellige portal, green awning, brick wall, palms."""
    sky_top = "#556F8F" if rain else "#3E90CF"
    sky_bot = "#A9B9C8" if rain else "#CDEBF8"
    with layer(0):
        rect("st_sky", 5.4, 14.0, 36.0, 34.0, sky_bot, grad=sky_top, grad_mid=lerp_hex(sky_bot, sky_top, 0.55),
             grad_axis="Y")
        if not rain:
            circle("st_sun_glow", 0.4, 17.4, 2.4, "#FFF3C4", alpha=0.35, seg=36)
            circle("st_sun", 0.4, 17.4, 1.05, "#FFF6D8", seg=40)
            for k, (cx_, cy_, s_) in enumerate(((-2.2, 15.6, 1.0), (4.6, 16.5, 0.8), (9.8, 15.3, 1.15),
                                                 (14.8, 16.3, 0.85))):
                ellipse(f"st_cloud{k}a", cx_, cy_, 1.3 * s_, 0.42 * s_, "#FFFFFF", alpha=0.9, seg=26)
                ellipse(f"st_cloud{k}b", cx_ - 0.55 * s_, cy_ + 0.2 * s_, 0.7 * s_, 0.36 * s_, "#FFFFFF", alpha=0.9, seg=24)
                ellipse(f"st_cloud{k}c", cx_ + 0.72 * s_, cy_ + 0.14 * s_, 0.62 * s_, 0.33 * s_, "#FFFFFF", alpha=0.9, seg=24)
            for k in range(4):
                bx = 5.6 + k * 0.7
                line(f"st_bird{k}", [(bx - 0.18, 17.5 + (k % 2) * 0.2), (bx, 17.42 + (k % 2) * 0.2),
                                     (bx + 0.18, 17.5 + (k % 2) * 0.2)], 0.045, "#31506E", alpha=0.8)
        else:
            for k, (cx_, cy_, s_) in enumerate(((-2.4, 16.2, 1.5), (2.2, 17.0, 1.25), (7.2, 16.4, 1.6),
                                                 (12.2, 17.1, 1.3), (16.2, 16.3, 1.4))):
                ellipse(f"st_rcloud{k}a", cx_, cy_, 1.7 * s_, 0.62 * s_, "#7B8DA3", alpha=0.85, seg=26)
                ellipse(f"st_rcloud{k}b", cx_ - 0.8 * s_, cy_ + 0.28 * s_, 0.95 * s_, 0.5 * s_, "#899BB0", alpha=0.85, seg=24)
                ellipse(f"st_rcloud{k}c", cx_ + 0.92 * s_, cy_ + 0.2 * s_, 0.85 * s_, 0.46 * s_, "#8EA1B6", alpha=0.85, seg=24)

    # distant skyline + palms (parallax-ish background, still part of set)
    with layer(5):
        cols = ["#D9B48C", "#E4C7A2", "#CFA47C", "#EAD3B0", "#D5AE88"]
        rnd = random.Random(seed + 4)
        x = -8.0
        k = 0
        while x < 25.0:
            bw_ = rnd.uniform(1.8, 3.0)
            bh_ = rnd.uniform(6.4, 9.6)
            col = cols[k % len(cols)]
            rect(f"st_far{k}", x + bw_ / 2, 4.0 + bh_ / 2, bw_, bh_, col, grad=lerp_hex(col, "#FFFFFF", 0.25),
                 grad_mid=col, grad_axis="Y")
            # flat roof + merlons
            rrect(f"st_far_roof{k}", x + bw_ / 2, 4.0 + bh_ + 0.06, bw_ + 0.18, 0.15, 0.04, lerp_hex(col, "#000000", 0.18))
            for j in range(3):
                rect(f"st_far_mr{k}_{j}", x + bw_ * (0.22 + j * 0.28), 4.0 + bh_ + 0.22, bw_ * 0.14, 0.2, col)
            # tiny windows
            for r_ in range(max(2, int(bh_ / 1.5))):
                for c_ in range(max(2, int(bw_ / 0.9))):
                    if rnd.random() < 0.78:
                        wx = x + (c_ + 0.55) * bw_ / max(2, int(bw_ / 0.9))
                        wy = 4.7 + r_ * 1.35
                        rrect(f"st_far_w{k}_{r_}_{c_}", wx, wy, 0.38, 0.62, 0.10, "#4E6A86" if not rain else "#3B4F68")
                        if rnd.random() < 0.3:
                            rect(f"st_far_wl{k}_{r_}_{c_}", wx, wy + 0.05, 0.26, 0.3, "#FFD887", alpha=0.85)
            x += bw_ + rnd.uniform(0.1, 0.5)
            k += 1
        # minaret far away
        rect("st_minaret", 13.4, 10.6, 1.25, 11.0, "#EAD3B0", grad="#F6E6C9")
        rect("st_minaret_band", 13.4, 13.6, 1.45, 0.24, "#2A9A9E")
        rect("st_minaret_band2", 13.4, 11.2, 1.38, 0.18, "#C99A58")
        poly("st_minaret_top", [(12.7, 16.1), (14.1, 16.1), (13.4, 17.2)], "#2E9B7E")
        circle("st_minaret_ball", 13.4, 17.32, 0.16, "#E7B642", seg=16)
        line("st_minaret_spike", [(13.4, 17.4), (13.4, 18.1)], 0.07, "#C99A58")
        rrect("st_minaret_arch", 13.4, 15.25, 0.5, 0.8, 0.25, "#3D5876")
        # palm tops behind the wall
        for k, (px, py, ps) in enumerate(((6.9, 9.6, 1.35), (12.2, 10.4, 1.2), (19.2, 9.8, 1.3), (-5.2, 9.9, 1.2))):
            _palm_silhouette(px, py, ps, name=f"farpalm{k}", zroot=5.5)

    # street ground: road, red curb, tiled sidewalk
    with layer(10):
        rect("st_road", 5.4, -3.0, 36.0, 9.0, "#C9B79E" if not rain else "#7C8794", grad="#DDCDB6" if not rain else "#93A0AE",
             grad_axis="Y")
        # big paving seams on road
        seams = [[(-8, -2.2 + k * 0.9), (26, -2.2 + k * 0.9)] for k in range(4)]
        from draw import _curve_obj
        _curve_obj("st_road_seams", seams, 0.05, "#A8957B" if not rain else "#65717E", alpha=0.55)
        # curb (terracotta red)
        rect("st_curb_sh", 5.4, 0.50, 36.0, 0.12, "#3B2A1A", alpha=0.22)
        rect("st_curb", 5.4, 0.68, 36.0, 0.36, "#B9472F" if not rain else "#96402F", grad="#DC6748" if not rain else "#B0533F",
             grad_mid="#CC5A3D" if not rain else "#A44A38", grad_axis="Y")
        rect("st_curb_hi", 5.4, 0.83, 36.0, 0.07, "#F09A78" if not rain else "#C97B68", alpha=0.7)
        # sidewalk tiles
        floor_tiles(-8.0, 0.86, 26.0, 3.50, size=1.35, seed=seed + 5,
                    base="#E4D2B2" if not rain else "#BCC0C2", warm=True)
        rect("st_side_edge", 5.4, 3.47, 36.0, 0.08, "#8A795F" if not rain else "#5F6B78", alpha=0.75)
        if rain:
            # wet sheen + puddles with reflections
            rect("st_wet_sheen", 5.4, 2.0, 36.0, 3.1, "#CFE0EC", alpha=0.18)
            for k, (px, py, rx_, ry_) in enumerate(((1.4, 3.05, 2.2, 0.22), (6.6, 2.55, 2.8, 0.26),
                                                     (11.8, 3.1, 1.9, 0.18), (15.6, 2.6, 2.4, 0.22))):
                ellipse(f"st_puddle{k}", px, py, rx_, ry_, "#9DBBD0", alpha=0.55, seg=28)
                ellipse(f"st_puddle_hi{k}", px - rx_ * 0.2, py + ry_ * 0.25, rx_ * 0.5, ry_ * 0.35, "#DCEAF3", alpha=0.6, seg=20)

    # main foreground facade: cafe building with zellige portal + awning
    with layer(20):
        _cover_strip("st_bldg", -6.0, 3.5, 6.55, 15.4, "#F4E3C6" if not rain else "#C9C9C2", "#E6CFAB" if not rain else "#B3B6B4",
                     seed + 21, n=46)
        # upper facade cornice with small arches
        rrect("st_cornice", 0.3, 15.15, 12.9, 0.48, 0.10, "#B9763F" if not rain else "#8D7A66", grad="#DDA064" if not rain else "#A8947C")
        arch_lines = []
        for k in range(14):
            ax = -5.6 + k * 0.88
            arch_lines.append([(ax + 0.32 * math.cos(math.radians(a)), 14.98 + 0.22 * math.sin(math.radians(a)))
                               for a in range(180, 361, 30)])
        _curve_obj("st_cornice_arches", arch_lines, 0.05, "#7A4A26" if not rain else "#5D5145", alpha=0.75)
        # upper floor shuttered windows
        _shutter_window(-3.35, 12.35, 1.05, 1.35, shutter="#2F9A9B", name="st_uw1")
        _shutter_window(4.15, 12.35, 1.05, 1.35, shutter="#3D7FBF", name="st_uw2")
        # roof edge tiles
        rrect("st_rooftrim", 0.3, 15.46, 13.0, 0.22, 0.06, "#2C817F" if not rain else "#3E6468")
        # green striped awning upper-left
        awning(-5.5, 0.2, 14.72, 12.95, drop=0.48, c1="#2F8F5B", c2="#EAF3DF", n=11, slant=0.30)
        # ---- zellige portal ----
        pcx = 2.55
        rrect("portal_sh", pcx, 6.95, 4.9, 7.34, 0.13, "#3B2A1A", alpha=0.18)
        rrect("portal_back", pcx, 7.02, 4.74, 7.12, 0.10, "#1C7F82" if not rain else "#276A70")
        zellige(pcx - 2.28, 3.56, pcx + 2.28, 10.48, cell=0.585, seed=seed + 3)
        # cream plaster arch surround
        poly("portal_arch_plaster", arch_pts(pcx, 3.52, 4.22, 8.05, 10.95, n=14), "#F6EEDD" if not rain else "#D8D5CC")
        poly("portal_arch_shadow", arch_pts(pcx, 3.52, 4.10, 8.02, 10.82, n=14), "#B9A88E" if not rain else "#9A9E9F")
        poly("portal_arch_recess_o", arch_pts(pcx, 3.52, 4.02, 7.98, 10.76, n=14), "#1D5A5C" if not rain else "#234C56")
        poly("portal_arch_recess", arch_pts(pcx, 3.52, 3.86, 7.92, 10.62, n=14), "#123E42" if not rain else "#183943")
        # fanlight (zellige half rosette)
        fcx, fcy = pcx, 8.22
        poly("portal_fan_glass", arch_pts(pcx, 8.10, 3.62, 8.25, 10.42, n=14), "#EFE9DB")
        radial = []
        for a in range(0, 181, 18):
            radial.append([(fcx, fcy), (fcx + 1.78 * math.cos(math.radians(a)), fcy + 1.95 * math.sin(math.radians(a)))])
        _curve_obj("portal_fan_rays", radial, 0.06, "#1C8E8B", alpha=0.9)
        for a in range(10, 180, 24):
            circle(f"portal_fan_dot{a}", fcx + 1.15 * math.cos(math.radians(a)), fcy + 1.25 * math.sin(math.radians(a)), 0.13,
                   "#2E63B8", seg=14)
        ellipse("portal_fan_c", fcx, fcy + 0.28, 0.34, 0.34, "#F2C43B", seg=20)
        ellipse("portal_fan_ci", fcx, fcy + 0.28, 0.19, 0.19, "#FBF6E9", seg=16)
        # wooden double doors
        for sgn in (-1, 1):
            dx = pcx + sgn * 0.93
            rrect(f"portal_door_o{sgn}", dx, 5.82, 1.9, 4.56, 0.05, "#4A2A16")
            rrect(f"portal_door{sgn}", dx, 5.82, 1.80, 4.46, 0.04, "#8E4E2A" if not rain else "#6F5145",
                  grad="#B86E3C" if not rain else "#8A6555", grad_mid="#A05B33" if not rain else "#7C5A4C", grad_axis="Y")
            for j, (py, ph_) in enumerate(((6.95, 1.62), (4.72, 2.35))):
                rrect(f"portal_dp_o{sgn}{j}", dx, py, 1.42, ph_ + 0.08, 0.07, "#5C321B")
                rrect(f"portal_dp{sgn}{j}", dx, py, 1.32, ph_, 0.05, "#A15C34" if not rain else "#7E5C4C",
                      grad="#C98250" if not rain else "#94705F", grad_axis="Y")
                line(f"portal_dp_hi{sgn}{j}", [(dx - 0.46, py + ph_ * 0.34), (dx - 0.46, py - ph_ * 0.34)], 0.045, "#E5AC7C", alpha=0.55)
            # brass studs
            for k in range(3):
                circle(f"portal_stud{sgn}{k}", dx + sgn * 0.64, 5.6 + k * 0.5, 0.055, "#E7B642", seg=12)
            ring(f"portal_ring{sgn}", dx - sgn * 0.52, 5.55, 0.21, 0.065, "#E7B642", seg=24)
        rect("portal_seam", pcx, 5.82, 0.06, 4.4, "#2E170D")
        # white marble steps
        rrect("portal_step1", pcx, 3.45, 5.3, 0.25, 0.06, "#EFE7D8" if not rain else "#C7C8C5", grad="#FFFFFF" if not rain else "#DEE0DE")
        rrect("portal_step2", pcx, 3.28, 5.8, 0.22, 0.06, "#DDD2BE" if not rain else "#B2B6B6", grad="#F6EEE0" if not rain else "#CFD3D2")
        line("portal_step_sh", [(pcx - 2.7, 3.18), (pcx + 2.7, 3.18)], 0.07, "#3B2A1A", alpha=0.25)
        # hanging lanterns flanking the portal
        _lantern(pcx - 2.62, 9.55, 0.95, name="st_lant1")
        _lantern(pcx + 2.62, 9.55, 0.95, name="st_lant2")
        # café sign board top right of portal
        rrect("st_cafe_o", 5.45, 10.9, 1.7, 0.74, 0.10, "#3D2A1A")
        rrect("st_cafe", 5.45, 10.9, 1.56, 0.60, 0.08, "#F1D9A8" if not rain else "#CBC5B6", grad="#FFF3D8" if not rain else "#DDD8CB")
        text("st_cafe_t", "CAFÉ", 5.45, 10.88, 0.30, "#5B3418" if not rain else "#4A4034", spacing=1.05)

        # ---- brick wall to the right ----
        brick_wall(6.55, 3.5, 25.5, 12.45, bw=1.0, bh=0.46, seed=seed + 7)
        rect("brick_top_cap", 16.0, 12.52, 19.0, 0.20, "#9C6A4C" if not rain else "#7F6E66", grad="#C18C68" if not rain else "#9A8980")
        # stepped merlons along the top
        for k in range(13):
            mx = 7.0 + k * 1.45
            rect(f"brick_merlon{k}", mx, 12.84, 0.82, 0.46, "#B87550" if not rain else "#8F756A",
                 grad="#D59A72" if not rain else "#A78C80", grad_mid="#C48660" if not rain else "#9B8176", grad_axis="Y")
            line(f"brick_merlon_hi{k}", [(mx - 0.38, 13.06), (mx + 0.38, 13.06)], 0.05, "#F0BE9B" if not rain else "#C9B2A6", alpha=0.7)
        # brick wall windows with zellige surrounds
        for k, (wx, wy, ws, sh) in enumerate(((9.6, 8.5, 1.0, "#2F9A9B"), (14.1, 8.7, 1.05, "#3D7FBF"), (18.6, 8.4, 1.0, "#C25A45"))):
            rrect(f"bw_zel_o{k}", wx, wy, 2.9, 3.5, 0.30, "#7A4A2C")
            rrect(f"bw_zel_back{k}", wx, wy, 2.76, 3.36, 0.26, "#1C7F82" if not rain else "#2A6A70")
            zellige(wx - 1.34, wy - 1.64, wx + 1.34, wy + 1.64, cell=0.44, seed=seed + 11 + k)
            poly(f"bw_arch_out{k}", arch_pts(wx, wy - 1.60, 2.58, wy + 0.1, wy + 1.88, n=10), "#F3E8D2" if not rain else "#D0CCC2")
            poly(f"bw_arch_in{k}", arch_pts(wx, wy - 1.58, 2.3, wy + 0.06, wy + 1.72, n=10), "#2A4A66" if not rain else "#273B50")
            poly(f"bw_arch_glass{k}", arch_pts(wx, wy - 1.55, 2.1, wy + 0.02, wy + 1.55, n=10), "#5F8FB5" if not rain else "#3F5C7A",
                 grad="#B9DAEA" if not rain else "#7E9CB2", grad_mid="#86B6D2" if not rain else "#5E7E99", grad_axis="Y")
            line(f"bw_arch_mv{k}", [(wx, wy - 1.5), (wx, wy + 1.5)], 0.07, "#F3E8D2" if not rain else "#C7C3BA")
            line(f"bw_arch_mh{k}", [(wx - 1.05, wy + 0.05), (wx + 1.05, wy + 0.05)], 0.07, "#F3E8D2" if not rain else "#C7C3BA")
            # flower box with red blossoms
            rrect(f"bw_flowerbox{k}", wx, wy - 1.72, 2.3, 0.34, 0.08, "#7A4226", grad="#A05C36")
            rnd = random.Random(seed + 40 + k)
            for j in range(7):
                fx = wx - 0.95 + j * 0.32
                ellipse(f"bw_leaf{k}_{j}", fx, wy - 1.50 + rnd.uniform(-0.04, 0.06), 0.19, 0.13, "#3E8E57" if j % 2 else "#4FA566", seg=12)
                circle(f"bw_flower{k}_{j}", fx + rnd.uniform(-0.08, 0.08), wy - 1.40 + rnd.uniform(0, 0.14), 0.085,
                       "#E0483D" if j % 2 else "#F26A52", seg=12)
        # wooden arched door set into the brick wall
        rrect("brickdoor_o", 12.05, 4.55, 2.05, 4.5, 0.10, "#4A2A16")
        poly("brickdoor_arch", arch_pts(12.05, 2.35, 1.9, 5.6, 6.80, n=10), "#7A4226")
        rrect("brickdoor", 12.05, 4.20, 1.72, 3.9, 0.05, "#3F6E78" if not rain else "#3C5C68", grad="#5A96A0" if not rain else "#547480",
              grad_mid="#4C8792" if not rain else "#486874", grad_axis="Y")
        for j in range(3):
            rrect(f"brickdoor_dp{j}", 12.05, 3.05 + j * 1.1, 1.15, 0.85, 0.08, "#33626C", grad="#4C8792")
        circle("brickdoor_knob", 12.66, 4.25, 0.11, "#E7B642", seg=16)
        # add a couple of extra brick bands near base for texture
        brick_wall(6.55, 1.72, 12.0, 2.9, bw=0.8, bh=0.38, seed=seed + 19) if False else None
        # drainpipe
        rrect("st_pipe", 6.68, 8.1, 0.20, 9.0, 0.05, "#8C8A80" if not rain else "#6F777D", grad="#B9B6AA" if not rain else "#98A1A8")
        for k in range(5):
            rrect(f"st_pipe_clamp{k}", 6.68, 4.3 + k * 1.75, 0.34, 0.13, 0.04, "#6A685F" if not rain else "#525B62")

    # street furniture / plants (in front of walls, behind characters)
    with layer(28):
        plant(6.35, 3.55, 0.82, style="palm", zroot=28.0, name="st_p1")
        plant(11.35, 3.55, 0.72, style="rubber", zroot=28.0, name="st_p2")
        plant(16.45, 3.55, 0.82, style="palm", zroot=28.0, name="st_p3")
        # bench beside the portal
        rrect("st_bench_seat", -0.45, 2.42, 2.1, 0.20, 0.06, "#A8653A", grad="#D08B58")
        rrect("st_bench_back", -0.45, 2.95, 2.1, 0.62, 0.10, "#8E4E2B", grad="#B36B3E")
        for k, bx in enumerate((-1.25, 0.35)):
            rrect(f"st_bench_leg{k}", bx, 2.20, 0.14, 0.46, 0.03, "#3C4046")
        # old-fashioned street lamp on the sidewalk edge (right side)
        lx, ly = 16.0, 0.95
        rrect("st_lamp_base", lx, ly + 0.35, 0.52, 0.72, 0.10, "#2F3940", grad="#4C5A64")
        rrect("st_lamp_pole", lx, ly + 4.1, 0.16, 6.9, 0.06, "#2F3940", grad="#54636E", grad_axis="X")
        rrect("st_lamp_collar", lx, ly + 7.35, 0.30, 0.20, 0.06, "#C9A24A", grad="#EDD086")
        poly("st_lamp_head", [(lx - 0.42, ly + 7.8), (lx + 0.42, ly + 7.8), (lx + 0.28, ly + 7.5), (lx - 0.28, ly + 7.5)], "#FFE7A8",
             grad="#FFF7DC")
        poly("st_lamp_cap", [(lx - 0.50, ly + 7.8), (lx + 0.50, ly + 7.8), (lx, ly + 8.25)], "#2F3940")
        line("st_lamp_frame", [(lx - 0.29, ly + 7.5), (lx - 0.42, ly + 7.8), (lx + 0.42, ly + 7.8), (lx + 0.29, ly + 7.5)], 0.055, "#2F3940")
        line("st_lamp_v1", [(lx, ly + 7.5), (lx, ly + 7.8)], 0.045, "#2F3940")

    # potted shrubs on the left too
    with layer(29):
        plant(-3.3, 3.55, 0.72, style="rubber", zroot=29.0, name="st_p4")

    # rain splash / tint layer hooks (streaks are animated by shots on layer 50)
    with layer(40):
        if rain:
            rect("st_tint_rain", 5.4, 9.6, 40.0, 26.0, "#1E3A66", alpha=0.24)
            ellipse("st_rain_haze", 6.0, 14.0, 10.0, 5.0, "#9FB9D2", alpha=0.10, seg=28)
        else:
            rect("st_tint_day", 5.4, 9.6, 40.0, 26.0, "#FFE2A0", alpha=0.045)
            ellipse("st_sun_wash", -1.5, 15.0, 8.0, 6.0, "#FFF0C2", alpha=0.08, seg=28)

    return {"kind": "street", "floor_y": 3.62, "cx": 5.4, "rain": rain}


# ---------------------------------------------------------------------------
# Opening establishing shot: colourful 10-storey apartment building
# ---------------------------------------------------------------------------
def make_building_ext(seed=5):
    """Full-height colourful apartment block with hero's terrace on floor 10.

    Returns anchors: hero_x, hero_y (terrace), cam_start=(cx, cy, scale),
    cam_end=(cx, cy, scale).
    """
    import random as _random
    FLOORS = 9
    FH = 2.28
    base_top = FLOORS * FH          # 20.52 : slab of the 10th floor terrace
    with layer(0):
        rect("ext_sky", 0.0, 14.0, 44.0, 46.0, "#D6EEF9", grad="#3E90CF", grad_mid="#7FC0EA", grad_axis="Y")
        circle("ext_sun_glow", -5.0, 26.3, 2.7, "#FFF3C4", alpha=0.38, seg=36)
        circle("ext_sun", -5.0, 26.3, 1.2, "#FFF6D8", seg=40)
        for k, (cx_, cy_, s_) in enumerate(((-7.4, 24.4, 1.15), (-2.4, 27.4, 0.95), (4.4, 25.8, 1.25),
                                             (8.4, 22.6, 0.9), (2.6, 23.0, 0.85), (-5.4, 17.0, 0.9))):
            ellipse(f"ext_cloud{k}a", cx_, cy_, 1.5 * s_, 0.46 * s_, "#FFFFFF", alpha=0.9, seg=26)
            ellipse(f"ext_cloud{k}b", cx_ - 0.62 * s_, cy_ + 0.22 * s_, 0.8 * s_, 0.38 * s_, "#FFFFFF", alpha=0.9, seg=24)
            ellipse(f"ext_cloud{k}c", cx_ + 0.80 * s_, cy_ + 0.16 * s_, 0.7 * s_, 0.34 * s_, "#FFFFFF", alpha=0.9, seg=24)
        for k in range(5):
            bx = -1.0 + k * 0.75
            line(f"ext_bird{k}", [(bx - 0.20, 25.4 + (k % 2) * 0.24), (bx, 25.31 + (k % 2) * 0.24),
                                  (bx + 0.20, 25.4 + (k % 2) * 0.24)], 0.05, "#31506E", alpha=0.8)

    # distant neighbourhood at street level
    with layer(5):
        for k, (x, w, h, col) in enumerate(((-7.2, 3.0, 5.2, "#E3C39F"), (-4.6, 1.5, 4.1, "#D6AE88"),
                                             (4.6, 2.4, 4.6, "#E8CCAA"), (6.6, 2.8, 5.8, "#DDBA94"))):
            rect(f"ext_nb{k}", x, -1.5 + h / 2, w, h, col, grad=lerp_hex(col, "#FFFFFF", 0.25), grad_mid=col, grad_axis="Y")
            for j in range(2):
                for i in range(2):
                    rrect(f"ext_nb_w{k}_{j}_{i}", x - w * 0.22 + i * w * 0.44, 0.5 + j * 1.7, 0.42, 0.72, 0.12, "#4E6A86")
        _palm_silhouette(-5.4, -0.9, 1.15, name="ext_palmL", zroot=5.5)
        _palm_silhouette(6.3, -0.9, 1.25, name="ext_palmR", zroot=5.5)

    # street + sidewalk
    with layer(10):
        rect("ext_road", 0.0, -3.4, 30.0, 5.2, "#C9B79E", grad="#DCCDB6", grad_axis="Y")
        seams = [[(-8, -2.4 + k * 0.8), (8, -2.4 + k * 0.8)] for k in range(3)]
        from draw import _curve_obj
        _curve_obj("ext_road_seams", seams, 0.05, "#A8957B", alpha=0.5)
        rect("ext_curb", 0.0, -0.86, 30.0, 0.32, "#C2543A", grad="#E17656", grad_axis="Y")
        floor_tiles(-9.0, -0.72, 9.0, 0.45, size=1.1, seed=seed + 2, base="#E5D4B5")
        rect("ext_side_edge", 0.0, 0.42, 30.0, 0.08, "#8A795F", alpha=0.75)
        rect("ext_slab_shadow", 0.0, 0.15, 8.2, 0.5, "#000000", alpha=0.16)

    # building facade
    with layer(20):
        rrect("ext_main_sh", 0.25, base_top / 2, 8.0, base_top + 0.2, 0.08, "#3B2A1A", alpha=0.2)
        rect("ext_main", 0.0, base_top / 2, 7.5, base_top, "#EACBA2", grad="#F6E1C0", grad_mid="#F0D6B2", grad_axis="Y")
        # central teal stairwell column + side wing tints
        rect("ext_col", 0.0, base_top / 2, 2.12, base_top, "#2B8A8A", grad="#3AA5A2", grad_mid="#319493", grad_axis="Y")
        rect("ext_col_hi", -0.92, base_top / 2, 0.10, base_top, "#7FD1CC", alpha=0.55)
        rect("ext_col_sh", 1.0, base_top / 2, 0.12, base_top, "#1B6B6D", alpha=0.6)
        # vertical zellige band on column edges (small teal/cream diamonds)
        for k in range(40):
            dy_ = 0.45 + k * 0.51
            for sgn in (-1, 1):
                px = sgn * 1.01
                circle(f"ext_cdot{sgn}_{k}", px, dy_, 0.055, "#F5E7C9" if k % 2 else "#F2C43B", seg=8)

        shutter_palettes = [
            ("#2F9A9B", "#3D7FBF"), ("#3D7FBF", "#C25A45"), ("#3E9A6A", "#E0A63A"),
            ("#C25A45", "#2F9A9B"), ("#6C6FC2", "#3E9A6A"), ("#2F9A9B", "#E0A63A"),
            ("#3D7FBF", "#3E9A6A"), ("#E0A63A", "#C25A45"), ("#3E9A6A", "#2F9A9B"),
        ]
        rnd = _random.Random(seed)
        for j in range(FLOORS):
            yb = j * FH
            dark = j % 2 == 1
            # floor band / slab shadow
            rect(f"ext_band{j}", 0.0, yb + 0.05, 7.5, 0.10, "#8E6B4A", alpha=0.25)
            rect(f"ext_slab{j}", 0.0, yb - 0.09, 8.15, 0.20, "#F2E3CA", grad="#FFF4E0", grad_mid="#F6EAD5", grad_axis="Y")
            line(f"ext_slab_sh{j}", [(-4.05, yb - 0.20), (4.05, yb - 0.20)], 0.07, "#6B4E33", alpha=0.35)
            # central stair window
            wx, wy = 0.0, yb + 1.34
            rrect(f"ext_cw_o{j}", wx, wy, 1.28, 1.62, 0.20, "#F6EBD5")
            poly(f"ext_cw_g{j}", arch_pts(wx, wy - 0.70, 1.06, wy + 0.20, wy + 1.02, n=8), "#2C5878" if not dark else "#234866",
                 grad="#6FA0C2" if not dark else "#4C7CA0", grad_mid="#44769A" if not dark else "#335E82", grad_axis="Y")
            line(f"ext_cw_v{j}", [(wx, wy - 1.08), (wx, wy + 1.0)], 0.055, "#F6EBD5")
            line(f"ext_cw_h{j}", [(wx - 0.53, wy + 0.12), (wx + 0.53, wy + 0.12)], 0.055, "#F6EBD5")
            # wings: two windows per floor (left x=-2.62, right x=2.62)
            for side, sgn, wcx in ((0, -1, -2.58), (1, 1, 2.58)):
                sh_col = shutter_palettes[j % len(shutter_palettes)][side]
                _shutter_window(wcx, yb + 1.30, 0.86, 1.18, shutter=sh_col, name=f"ext_w{side}_{j}")
                # tiny flower box / AC on some floors
                if (j + side) % 3 == 1:
                    rrect(f"ext_fbox_o{side}_{j}", wcx, yb + 0.50, 1.5, 0.28, 0.06, "#6E4024")
                    rrect(f"ext_fbox{side}_{j}", wcx, yb + 0.50, 1.38, 0.20, 0.04, "#9A5A34", grad="#C07A4A")
                    for q in range(4):
                        fx = wcx - 0.48 + q * 0.32
                        circle(f"ext_fl{side}_{j}_{q}", fx, yb + 0.66 + (q % 2) * 0.05, 0.075, "#E0483D" if q % 2 else "#F26A52", seg=10)
                        ellipse(f"ext_flf{side}_{j}_{q}", fx - 0.09, yb + 0.61, 0.11, 0.07, "#3E8E57", seg=10)
                if (j * 2 + side) % 4 == 2:
                    # air-conditioning box beside the window
                    acx = wcx + sgn * 0.86
                    rrect(f"ext_ac{side}_{j}", acx, yb + 0.95, 0.42, 0.36, 0.06, "#C7CBCB", grad="#ECEEEE")
                    ring(f"ext_acf{side}_{j}", acx - 0.04, yb + 0.95, 0.12, 0.04, "#7C858A", seg=16)
                    line(f"ext_acs{side}_{j}", [(acx + 0.10, yb + 0.86), (acx + 0.10, yb + 1.04)], 0.03, "#7C858A")
                # wrought-iron balcony on the lower half of each floor
                rail_y = yb + 0.94
                line(f"ext_rail_top{side}_{j}", [(wcx - 1.45, rail_y), (wcx + 1.45, rail_y)], 0.075, "#2C3138")
                line(f"ext_rail_bot{side}_{j}", [(wcx - 1.45, yb + 0.24), (wcx + 1.45, yb + 0.24)], 0.06, "#2C3138")
                bars = [[(wcx - 1.40 + q * 0.175, yb + 0.24), (wcx - 1.40 + q * 0.175, rail_y)] for q in range(17)]
                _curve_obj(f"ext_rail_bars{side}_{j}", bars, 0.038, "#39404A", alpha=0.92)
                # scrollwork hint in the middle
                line(f"ext_rail_scroll{side}_{j}", [(wcx - 0.5, yb + 0.60), (wcx - 0.3, yb + 0.78), (wcx, yb + 0.60),
                                                      (wcx + 0.3, yb + 0.78), (wcx + 0.5, yb + 0.60)], 0.04, "#39404A", alpha=0.9)
            # laundry line on some balconies
            if j % 2 == 1:
                ly_ = yb + 0.98
                line(f"ext_laundry_line{j}", [(1.35, ly_), (3.75, ly_)], 0.03, "#4E4034")
                cloth_cols = ["#E0483D", "#F2C43B", "#3D7FBF", "#F7F3E8", "#E07A3A", "#4FA35E"]
                for q in range(5):
                    cx_ = 1.65 + q * 0.44
                    hh_ = 0.42 + (q % 3) * 0.10
                    col = cloth_cols[(q + j) % len(cloth_cols)]
                    poly(f"ext_cloth{j}_{q}", [(cx_ - 0.17, ly_), (cx_ + 0.17, ly_), (cx_ + 0.19, ly_ - hh_),
                                                (cx_ - 0.15, ly_ - hh_)], col)
                    line(f"ext_cloth_f{j}_{q}", [(cx_ - 0.02, ly_ - 0.06), (cx_ - 0.02, ly_ - hh_ + 0.05)], 0.025,
                         lerp_hex(col, "#000000", 0.25), alpha=0.7)
            if j % 3 == 2:
                # hanging striped awning over left wing window
                awning(-3.95, -1.25, yb + 2.02, yb + 1.62, drop=0.20, c1=["#C25A45", "#2F9A9B", "#E0A63A"][(j // 3) % 3],
                       c2="#F7F1E2", n=7, slant=0.10)

        # ground floor shopfront (floor 1)
        rect("ext_shop_dark", 0.0, 1.15, 7.1, 2.15, "#8E4E2C", grad="#B56A3C", grad_axis="Y")
        # shop sign
        rrect("ext_shop_sign_o", -1.2, 1.98, 2.9, 0.55, 0.10, "#3D2A1A")
        rrect("ext_shop_sign", -1.2, 1.98, 2.76, 0.43, 0.07, "#F4DDA8", grad="#FFF1CF")
        text("ext_shop_sign_t", "ÉPICERIE", -1.2, 1.96, 0.25, "#5B3418", spacing=1.04)
        rrect("ext_shop_door", -1.5, 0.82, 1.5, 2.0, 0.05, "#2F6E76", grad="#4B9AA2", grad_mid="#3B858D", grad_axis="Y")
        line("ext_shop_door_v", [(-1.5, -0.12), (-1.5, 1.8)], 0.06, "#F2E3C8")
        rect("ext_shop_window", 1.05, 0.92, 3.1, 1.85, "#A9D2E2", grad="#E3F4FA", grad_mid="#C2E2EE", grad_axis="Y",
             alpha=0.95)
        # goods in window
        for q, (gx, gy, gcol) in enumerate(((-0.1, 0.28, "#E0A63A"), (0.32, 0.34, "#C25A45"), (0.74, 0.26, "#4FA35E"),
                                             (1.16, 0.36, "#E0483D"), (1.58, 0.28, "#8E5CC2"), (2.0, 0.33, "#2F9A9B"),
                                             (2.42, 0.27, "#E0A63A"))):
            rrect(f"ext_goods{q}", gx, gy, 0.34, 0.42, 0.08, gcol, grad=lerp_hex(gcol, "#FFFFFF", 0.25))
        rect("ext_shop_sill", 1.05, -0.08, 3.25, 0.16, "#6B4326", grad="#9A6238")
        # shop awning (terracotta stripes)
        awning(-3.75, 3.75, 2.42, 2.12, drop=0.26, c1="#C25A45", c2="#F7F1E2", n=12, slant=0.14)
        # door mat + step
        rrect("ext_shop_step", -1.5, -0.20, 2.1, 0.24, 0.06, "#E4D5BC", grad="#F6EAD5")
        # building number plaque
        rrect("ext_num_o", 3.28, 2.58, 0.68, 0.46, 0.08, "#173E44")
        rrect("ext_num", 3.28, 2.58, 0.58, 0.36, 0.06, "#2A9A9E")
        text("ext_num_t", "10", 3.28, 2.57, 0.22, "#FFF3D6")

    # 10th floor terrace apartment (set back)
    with layer(30):
        tx0, tx1 = -2.75, 2.75
        top_y = 25.15
        rect("ext_topwall", 0.0, (base_top + top_y) / 2, tx1 - tx0, top_y - base_top, "#F3D9B0", grad="#FBE7C6",
             grad_mid="#F7DFBC", grad_axis="Y")
        # wall texture specks
        polys = _speck_polys(tx0 + 0.15, base_top + 0.2, tx1 - 0.15, top_y - 0.2, 24, 0.055, 0.04, seed + 31)
        multipoly_world("ext_topwall_sp", polys, "#DCC09A", alpha=0.5)
        # parapet / roof trim
        rrect("ext_top_cornice", 0.0, top_y + 0.10, 6.1, 0.42, 0.10, "#B9763F", grad="#DDA064")
        rrect("ext_top_rooftrim", 0.0, top_y + 0.36, 6.2, 0.16, 0.05, "#2C817F")
        # roof terrace behind parapet: small clothes line + satellite dish
        line("ext_roofpole1", [(-2.55, top_y + 0.44), (-2.55, top_y + 1.05)], 0.07, "#5C4636")
        line("ext_roofpole2", [(-1.25, top_y + 0.44), (-1.25, top_y + 1.05)], 0.07, "#5C4636")
        line("ext_roofline", [(-2.55, top_y + 0.98), (-1.25, top_y + 0.98)], 0.035, "#4E4034")
        for q, cc in enumerate(("#E0483D", "#F2C43B", "#3D7FBF")):
            poly(f"ext_roofcloth{q}", [(-2.45 + q * 0.42, top_y + 0.98), (-2.15 + q * 0.42, top_y + 0.98),
                                       (-2.13 + q * 0.42, top_y + 0.62), (-2.43 + q * 0.42, top_y + 0.62)], cc)
        # satellite dish
        line("ext_dish_pole", [(1.95, top_y + 0.44), (1.95, top_y + 0.92)], 0.07, "#6E7680")
        ellipse("ext_dish", 2.02, top_y + 1.04, 0.42, 0.52, "#E9EDF0", grad="#B9C2C8", rot=-28, seg=26)
        ellipse("ext_dish_in", 2.06, top_y + 1.07, 0.28, 0.36, "#C7D0D6", grad="#F3F6F8", rot=-28, seg=22)
        line("ext_dish_arm", [(1.95, top_y + 0.92), (2.28, top_y + 1.14)], 0.05, "#6E7680")

        # top apartment door (wood) + windows
        _shutter_window(-1.62, base_top + 1.95, 1.0, 1.55, shutter="#2F9A9B", name="ext_topw1")
        _shutter_window(1.72, base_top + 1.95, 1.0, 1.55, shutter="#3D7FBF", name="ext_topw2")
        rrect("ext_topdoor_o", 0.05, base_top + 1.72, 1.22, 3.22, 0.08, "#4A2A16")
        rrect("ext_topdoor", 0.05, base_top + 1.70, 1.08, 3.08, 0.05, "#9A5630", grad="#C57B48", grad_mid="#B0673C", grad_axis="Y")
        for q, (py, ph_) in enumerate(((base_top + 2.52, 1.02), (base_top + 0.95, 1.62))):
            rrect(f"ext_topdoor_p_o{q}", 0.05, py, 0.80, ph_ + 0.08, 0.07, "#5C321B")
            rrect(f"ext_topdoor_p{q}", 0.05, py, 0.70, ph_, 0.05, "#B26A3D", grad="#D48E5C", grad_axis="Y")
        circle("ext_topdoor_knob", 0.45, base_top + 1.45, 0.085, "#E7B642", seg=14)
        # potted plants flanking the door
        # (planted later on the terrace layer)
        # striped canopy above the top door
        awning(-1.05, 1.15, base_top + 3.55, base_top + 3.22, drop=0.22, c1="#2F8F5B", c2="#EAF3DF", n=7, slant=0.10)

        # terrace slab
        rrect("ext_terrace_slab", 0.0, base_top + 0.0, 8.25, 0.30, 0.07, "#F2E3CA", grad="#FFF4E0",
              grad_mid="#F7EAD3", grad_axis="Y")
        rrect("ext_terrace_lip", 0.0, base_top - 0.22, 8.05, 0.14, 0.05, "#C9B08E")
        line("ext_terrace_sh", [(-4.05, base_top - 0.34), (4.05, base_top - 0.34)], 0.08, "#5A4029", alpha=0.35)
        # tiled terrace top strip
        floor_tiles(-4.05, base_top + 0.10, 4.05, base_top + 0.52, size=1.2, seed=seed + 8, base="#EAD8BA")
        # wrought-iron terrace railing
        ry = base_top + 1.34
        line("ext_tr_top", [(-3.98, ry), (3.98, ry)], 0.085, "#2C3138")
        line("ext_tr_bot", [(-3.98, base_top + 0.52), (3.98, base_top + 0.52)], 0.065, "#2C3138")
        bars = [[(-3.92 + q * 0.256, base_top + 0.52), (-3.92 + q * 0.256, ry)] for q in range(32)]
        _curve_obj("ext_tr_bars", bars, 0.042, "#39404A", alpha=0.95)
        # decorative diamond scroll motifs in the railing
        motifs = []
        for q in range(5):
            mx = -3.2 + q * 1.6
            motifs.append([(mx - 0.34, base_top + 0.93), (mx, base_top + 1.20), (mx + 0.34, base_top + 0.93), (mx, base_top + 0.66)])
        _curve_obj("ext_tr_motifs", motifs, 0.05, "#39404A", cyclic=True, alpha=0.95)
        # terrace potted plants
        plant(-2.05, base_top + 0.53, 0.44, style="palm", zroot=32.0, name="ext_tp1")
        plant(2.35, base_top + 0.53, 0.40, style="rubber", zroot=32.0, name="ext_tp2")
        # small bistro table + chair left side (behind the hero waving spot)
        rrect("ext_table_top", -2.85, base_top + 1.28, 1.0, 0.13, 0.05, "#8E4E2B", grad="#B86E3C")
        line("ext_table_leg", [(-2.85, base_top + 1.22), (-2.85, base_top + 0.55)], 0.10, "#3C4046")
        ellipse("ext_table_base", -2.85, base_top + 0.56, 0.34, 0.08, "#3C4046", seg=20)

    # street furniture in front of the shop
    with layer(28):
        plant(-3.72, 0.0, 0.62, style="rubber", zroot=28.0, name="ext_p1")
        plant(3.85, 0.0, 0.66, style="palm", zroot=28.0, name="ext_p2")
        # scooter parked at the far left street
        ellipse("ext_scoot_w1", -5.15, -0.95, 0.34, 0.34, "#2C3138", seg=22)
        ellipse("ext_scoot_w2", -3.95, -0.95, 0.34, 0.34, "#2C3138", seg=22)
        ellipse("ext_scoot_h1", -5.15, -0.95, 0.16, 0.16, "#9AA2A8", seg=16)
        ellipse("ext_scoot_h2", -3.95, -0.95, 0.16, 0.16, "#9AA2A8", seg=16)
        poly("ext_scoot_body", [(-5.0, -0.85), (-4.1, -0.85), (-4.0, -0.48), (-4.3, -0.30), (-4.75, -0.42), (-5.0, -0.55)],
             "#D9A23C", grad="#F0BC58")
        line("ext_scoot_seat", [(-4.9, -0.36), (-4.45, -0.36)], 0.14, "#3C2F28")
        line("ext_scoot_steer", [(-4.1, -0.50), (-3.95, -0.12), (-3.95, 0.05)], 0.07, "#3C3F45")
        line("ext_scoot_handle", [(-4.10, 0.08), (-3.78, 0.08)], 0.075, "#3C3F45")

    with layer(40):
        rect("ext_tint", 0.0, 14.0, 44.0, 48.0, "#FFE2A0", alpha=0.035)
        ellipse("ext_sun_wash", -5.2, 24.5, 9.0, 7.0, "#FFF0C2", alpha=0.09, seg=30)

    return {"kind": "building", "hero_x": 0.62, "hero_y": base_top + 0.56, "base_top": base_top,
            "cam_start": (0.15, 21.25, 13.4), "cam_end": (0.0, 9.25, 23.6)}


def rain_layer(name, x0, x1, y0, y1, n=30, seed=1, span=1.2, ln=0.62, color="#DCEBF7",
               alpha=0.55, width=0.05):
    """Create one slanted-rain streak object at the current layer.

    Returns (obj, span); animate obj.location.y = -((t*speed + phase) % span).
    """
    rnd = random.Random(seed)
    lines = []
    for _ in range(n):
        cx = rnd.uniform(x0, x1)
        cy = rnd.uniform(y0 - 0.5, y1 + span)
        l = ln * rnd.uniform(0.7, 1.25)
        lines.append([(cx, cy), (cx - l * 0.22, cy - l)])
    from draw import _curve_obj
    ob = _curve_obj(name, lines, width, color, alpha=alpha)
    return ob, span


# === APPEND ===
