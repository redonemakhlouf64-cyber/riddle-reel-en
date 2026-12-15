"""Cut-out style characters (hero + neighbour) made from flat vector shapes.

Local coordinates: feet on y = 0, character height ~6.35 units at scale 1.
Every character is a hierarchy of empties (root -> head pivot, arm/leg pivots)
so shots can animate limbs, head tilts, blinks and expressions procedurally.
"""
from __future__ import annotations

import math

from draw import (arc, circle, ellipse, empty, line, multilines, next_z, poly,
                  rect, ring, rrect, set_hidden)

NAVY = "#1B1D2A"
HERO_SKIN = "#F8F7F3"
HERO_SKIN_SHADE = "#E4E1DA"
HAIR = "#4A2A1B"
HAIR_HI = "#7C4B2E"
JACKET = "#58B7D6"
JACKET_DARK = "#3B95B6"
JACKET_LIGHT = "#8AD2E8"
SHIRT = "#E9572C"
SHIRT_DARK = "#C33C1C"
CREAM = "#F7F3E8"
BRIEF = "#AE6032"
BRIEF_DARK = "#7E4322"
GOLD = "#E8B53E"

NEIGH_SKIN = "#E9C8A2"
NEIGH_SKIN_SHADE = "#D4AE86"
BEARD = "#F4F1E9"
BEARD_SHADE = "#D8D2C6"
CAP_GREEN = "#55AE61"
DJELLABA = "#F2E4C6"
DJELLABA_SHADE = "#E0CFAC"
STRIPE = "#C7953A"
SLIPPER = "#6B3A22"


def _eye_set(parent, name, kind, z):
    """Return list of objects for one eye-expression variant of the hero."""
    objs = []
    ex = 0.37
    ey = 0.94
    if kind == "normal":
        for s in (-1, 1):
            objs.append(ellipse(f"{name}_w{s}", s * ex, ey, 0.20, 0.245, "#FFFFFF", parent=parent, z=next_z()))
            objs.append(ring(f"{name}_wo{s}", s * ex, ey, 0.225, 0.05, NAVY, parent=parent, z=next_z(), ry=0.27))
            objs.append(circle(f"{name}_p{s}", s * ex + 0.025, ey - 0.015, 0.088, NAVY, parent=parent, z=next_z()))
            objs.append(circle(f"{name}_h{s}", s * ex + 0.058, ey + 0.03, 0.028, "#FFFFFF", parent=parent, z=next_z(), seg=16))
    elif kind == "wide":
        for s in (-1, 1):
            objs.append(ellipse(f"{name}_w{s}", s * ex, ey, 0.215, 0.275, "#FFFFFF", parent=parent, z=next_z()))
            objs.append(ring(f"{name}_wo{s}", s * ex, ey, 0.24, 0.05, NAVY, parent=parent, z=next_z(), ry=0.30))
            objs.append(circle(f"{name}_p{s}", s * ex, ey, 0.062, NAVY, parent=parent, z=next_z()))
            objs.append(circle(f"{name}_h{s}", s * ex + 0.03, ey + 0.035, 0.024, "#FFFFFF", parent=parent, z=next_z(), seg=16))
    elif kind == "tired":
        for s in (-1, 1):
            objs.append(ellipse(f"{name}_w{s}", s * ex, ey - 0.02, 0.20, 0.225, "#FFFFFF", parent=parent, z=next_z()))
            objs.append(ring(f"{name}_wo{s}", s * ex, ey - 0.02, 0.225, 0.05, NAVY, parent=parent, z=next_z(), ry=0.25))
            objs.append(circle(f"{name}_p{s}", s * ex, ey - 0.07, 0.075, NAVY, parent=parent, z=next_z()))
            # heavy upper eyelid
            objs.append(line(f"{name}_lid{s}", [(s * ex - 0.19, ey + 0.055), (s * ex + 0.19, ey + 0.055)],
                             0.085, NAVY, parent=parent, z=next_z()))
    elif kind == "closed":
        for s in (-1, 1):
            objs.append(line(f"{name}_c{s}", [(s * ex - 0.135, ey - 0.02), (s * ex + 0.135, ey - 0.02)],
                             0.08, NAVY, parent=parent, z=next_z()))
    elif kind == "happy":
        for s in (-1, 1):
            pts = [(s * ex + 0.155 * math.cos(math.radians(a)), ey - 0.04 + 0.12 * math.sin(math.radians(a)))
                   for a in range(15, 166, 15)]
            objs.append(line(f"{name}_a{s}", pts, 0.085, NAVY, parent=parent, z=next_z()))
    return objs


def _mouth_set(parent, name):
    """Return dict kind -> list of objects (all hidden initially)."""
    out = {}

    def add(kind, obj):
        out.setdefault(kind, []).append(obj)

    # neutral
    add("neutral", line(f"{name}_n", [(-0.12, 0.40), (0.12, 0.40)], 0.075, NAVY, parent=parent, z=next_z()))
    # smile
    add("smile", line(f"{name}_s", [(0.20 * math.cos(math.radians(a)), 0.40 + 0.17 * math.sin(math.radians(a)))
                                    for a in range(200, 341, 14)], 0.08, NAVY, parent=parent, z=next_z()))
    # grin (teeth)
    add("grin", ellipse(f"{name}_go", 0, 0.34, 0.30, 0.165, NAVY, parent=parent, z=next_z(), seg=28))
    add("grin", poly(f"{name}_gt", [(-0.205, 0.325), (-0.19, 0.455), (0.19, 0.455), (0.205, 0.325)],
                     "#FFFFFF", parent=parent, z=next_z()))
    for k in (-1, 0, 1):
        add("grin", line(f"{name}_gl{k}", [(k * 0.10, 0.325), (k * 0.10, 0.455)], 0.028, NAVY, parent=parent, z=next_z()))
    add("grin", line(f"{name}_gb", [(-0.20, 0.325), (0.20, 0.325)], 0.05, NAVY, parent=parent, z=next_z()))
    # talk
    add("talk", ellipse(f"{name}_to", 0, 0.35, 0.17, 0.13, NAVY, parent=parent, z=next_z(), seg=24))
    add("talk", ellipse(f"{name}_tt", 0, 0.305, 0.10, 0.055, "#D55B52", parent=parent, z=next_z(), seg=16))
    # tired wavy
    add("tired", line(f"{name}_ti", [(-0.23, 0.40), (-0.12, 0.355), (0, 0.405), (0.12, 0.355), (0.23, 0.40)],
                      0.075, NAVY, parent=parent, z=next_z()))
    # sigh / o
    add("o", ellipse(f"{name}_oo", 0, 0.34, 0.105, 0.135, NAVY, parent=parent, z=next_z(), seg=24))
    add("o", ellipse(f"{name}_ot", 0, 0.30, 0.06, 0.05, "#D55B52", parent=parent, z=next_z(), seg=14))
    # hmm (asymmetric)
    add("hmm", line(f"{name}_hm", [(-0.14, 0.385), (0.11, 0.345)], 0.075, NAVY, parent=parent, z=next_z()))
    return out


def make_hero(x=0.0, y=0.0, scale=1.0, zroot=60.0, with_briefcase=True):
    root = empty("hero_root", x, y, zroot)
    root.scale = (scale, scale, 1.0)
    z = next_z
    # soft contact shadow (local)
    ellipse("hero_shadow", 0, 0.03, 0.95, 0.15, "#000000", parent=root, z=z(), alpha=0.16, seg=24)

    # ---------------- legs ----------------
    legs = {}
    for side, s in (("L", -1), ("R", 1)):
        piv = empty(f"hero_leg{side}_pivot", s * 0.28, 2.42, 0.0, parent=root)
        line(f"hero_leg{side}", [(0, 0), (s * -0.015, -1.15), (s * -0.03, -2.28)], 0.20, NAVY, parent=piv, z=z())
        ellipse(f"hero_shoe{side}", s * -0.12, -2.33, 0.30, 0.145, NAVY, parent=piv, z=z(), rot=0, seg=24)
        legs[side] = piv

    # ---------------- torso ----------------
    rrect("hero_body_outline", 0, 3.32, 1.60, 1.94, 0.50, NAVY, parent=root, z=z())
    rrect("hero_body_jacket", 0, 3.32, 1.42, 1.78, 0.42, JACKET, parent=root, z=z())
    # shirt panel
    poly("hero_shirt", [(-0.37, 4.10), (0.37, 4.10), (0.32, 2.54), (-0.32, 2.54)], SHIRT, parent=root, z=z())
    for k in (-2, -1, 0, 1, 2):
        line(f"hero_stripe{k}", [(k * 0.075, 4.02), (k * 0.062, 2.60)], 0.026, SHIRT_DARK, parent=root, z=z())
    # jacket left / right panels on top of shirt
    poly("hero_jpanelL", [(-0.745, 4.04), (-0.07, 4.06), (-0.30, 3.56), (-0.23, 2.54), (-0.745, 2.54)],
         JACKET, parent=root, z=z())
    poly("hero_jpanelR", [(0.745, 4.04), (0.07, 4.06), (0.30, 3.56), (0.23, 2.54), (0.745, 2.54)],
         JACKET, parent=root, z=z())
    # panel seam lines
    line("hero_seamL", [(-0.07, 4.04), (-0.30, 3.56), (-0.23, 2.56)], 0.05, JACKET_DARK, parent=root, z=z())
    line("hero_seamR", [(0.07, 4.04), (0.30, 3.56), (0.23, 2.56)], 0.05, JACKET_DARK, parent=root, z=z())
    # lapels
    poly("hero_lapelL", [(-0.56, 4.08), (-0.10, 4.10), (-0.34, 3.62)], JACKET_LIGHT, parent=root, z=z())
    poly("hero_lapelR", [(0.56, 4.08), (0.10, 4.10), (0.34, 3.62)], JACKET_LIGHT, parent=root, z=z())
    line("hero_lapelL_line", [(-0.56, 4.08), (-0.34, 3.62)], 0.04, JACKET_DARK, parent=root, z=z())
    line("hero_lapelR_line", [(0.56, 4.08), (0.34, 3.62)], 0.04, JACKET_DARK, parent=root, z=z())
    # collar
    poly("hero_collar", [(-0.24, 4.11), (0, 4.23), (0.24, 4.11), (0, 3.86)], CREAM, parent=root, z=z())
    line("hero_collar_v", [(-0.24, 4.11), (0, 3.86), (0.24, 4.11)], 0.045, NAVY, parent=root, z=z())
    # pocket square, buttons, pocket
    rect("hero_pocket_sq", -0.47, 3.63, 0.21, 0.11, CREAM, parent=root, z=z(), rot=0)
    ring_obj = ring("hero_pocket_sq_o", -0.47, 3.63, 0.12, 0.03, JACKET_DARK, parent=root, z=z())
    for k, by in enumerate((3.24, 2.86)):
        circle(f"hero_btn{k}", 0.47, by, 0.055, GOLD, parent=root, z=z(), seg=18)
    line("hero_pocket", [(0.32, 2.78), (0.66, 2.78)], 0.04, JACKET_DARK, parent=root, z=z())
    # bottom hem shading
    line("hero_hem", [(-0.43, 3.06), (0.43, 3.06)], 0.018, JACKET_LIGHT, parent=root, z=z(), alpha=0.0)

    # ---------------- arms ----------------
    arms = {}
    for side, s in (("L", -1), ("R", 1)):
        piv = empty(f"hero_arm{side}_pivot", s * 0.76, 3.95, 0.0, parent=root)
        line(f"hero_arm{side}", [(0, 0), (s * 0.10, -0.62), (s * 0.035, -1.24)], 0.19, NAVY, parent=piv, z=z())
        circle(f"hero_hand{side}", s * 0.035, -1.31, 0.145, NAVY, parent=piv, z=z(), seg=22)
        arms[side] = piv

    # briefcase hanging from the hero's right hand (screen-left when not flipped)
    brief = None
    if with_briefcase:
        ap = arms["R"]
        ax = 0.035  # R arm (s=+1) -> hand at local x = +0.035
        brief = empty("hero_brief_pivot", ax, -1.36, 0.0, parent=ap)
        line("hero_brief_handle", [(-0.24, -0.06), (-0.20, 0.10), (0.20, 0.10), (0.24, -0.06)], 0.085, BRIEF_DARK,
             parent=brief, z=z())
        rrect("hero_brief_outline", 0.0, -0.62, 1.04, 0.86, 0.14, NAVY, parent=brief, z=z())
        rrect("hero_brief_body", 0.0, -0.62, 0.92, 0.74, 0.10, BRIEF, parent=brief, z=z(), grad=BRIEF_DARK, grad_axis="Y")
        rrect("hero_brief_band", 0.0, -0.30, 0.92, 0.10, 0.04, BRIEF_DARK, parent=brief, z=z())
        rect("hero_brief_shine", -0.30, -0.70, 0.07, 0.44, "#D28A58", parent=brief, z=z(), alpha=0.55)
        for k, cx in enumerate((-0.29, 0.29)):
            rrect(f"hero_brief_clasp{k}", cx, -0.27, 0.17, 0.15, 0.04, GOLD, parent=brief, z=z())
            rrect(f"hero_brief_claspo{k}", cx, -0.27, 0.21, 0.19, 0.05, BRIEF_DARK, parent=brief, z=z())
            rrect(f"hero_brief_claspi{k}", cx, -0.27, 0.16, 0.14, 0.04, GOLD, parent=brief, z=z())

    # ---------------- head ----------------
    head = empty("hero_head_pivot", 0, 4.15, 0.0, parent=root)
    # back hair (outline + fill)
    ellipse("hero_hair_outline", 0, 1.17, 1.22, 1.09, NAVY, parent=head, z=z())
    ellipse("hero_hair_back", 0, 1.17, 1.14, 1.01, HAIR, parent=head, z=z())
    ellipse("hero_hair_tuft", -0.58, 1.93, 0.36, 0.24, HAIR, parent=head, z=z(), rot=18)
    ellipse("hero_hair_tuft2", 0.10, 2.06, 0.34, 0.20, HAIR, parent=head, z=z(), rot=-8)
    line("hero_hair_hi", [(0.62 * math.cos(math.radians(a)), 1.25 + 0.62 * math.sin(math.radians(a)))
                          for a in range(104, 146, 8)], 0.075, HAIR_HI, parent=head, z=z(), alpha=0.9)
    # ears
    for s in (-1, 1):
        circle(f"hero_ear_o{s}", s * 1.01, 0.62, 0.225, NAVY, parent=head, z=z(), seg=24)
        circle(f"hero_ear{s}", s * 1.01, 0.62, 0.17, HERO_SKIN, parent=head, z=z(), seg=24)
    # face
    ellipse("hero_face_outline", 0, 0.73, 1.09, 1.00, NAVY, parent=head, z=z())
    ellipse("hero_face", 0, 0.73, 1.02, 0.93, HERO_SKIN, parent=head, z=z())
    # subtle shade on the right side of the face (crescent)
    ellipse("hero_face_shade", 0.60, 0.62, 0.36, 0.70, HERO_SKIN_SHADE, parent=head, z=z(), alpha=0.55)
    ellipse("hero_face_centre", -0.08, 0.72, 0.92, 0.86, HERO_SKIN, parent=head, z=z())
    # blush + nose
    ellipse("hero_blushL", -0.66, 0.56, 0.17, 0.09, "#F19B8E", parent=head, z=z(), alpha=0.42, seg=20)
    ellipse("hero_blushR", 0.66, 0.56, 0.17, 0.09, "#F19B8E", parent=head, z=z(), alpha=0.42, seg=20)
    ellipse("hero_nose", 0, 0.71, 0.065, 0.05, "#E2A58F", parent=head, z=z(), alpha=0.85, seg=16)

    # eyes (all variants)
    eyes = {k: _eye_set(head, f"hero_eye_{k}", k, z()) for k in ("normal", "wide", "tired", "closed", "happy")}
    # glasses (over the eyes)
    gy = 0.94
    for s in (-1, 1):
        ring(f"hero_glass{s}", s * 0.37, gy, 0.30, 0.075, NAVY, parent=head, z=z(), seg=48, ry=0.31)
        line(f"hero_temple{s}", [(s * 0.665, gy + 0.01), (s * 1.0, gy + 0.08)], 0.07, NAVY, parent=head, z=z())
    line("hero_bridge", [(-0.075, gy + 0.01), (0.075, gy + 0.01)], 0.07, NAVY, parent=head, z=z())
    # eyebrows (pivots for rotation)
    brows = []
    for s in (-1, 1):
        bp = empty(f"hero_brow_pivot{s}", s * 0.37, 1.40, 0.0, parent=head)
        line(f"hero_brow{s}", [(-0.17, 0), (0.17, 0)], 0.095, "#2A1A13", parent=bp, z=z())
        brows.append(bp)
    # mouths
    mouths = _mouth_set(head, "hero_mouth")

    ctrl = {
        "kind": "hero", "root": root, "head": head, "legs": legs, "arms": arms,
        "brief": brief, "eyes": eyes, "mouths": mouths, "brows": brows,
        "scale": scale, "base_x": x, "base_y": y,
    }
    set_face(ctrl, "normal", "neutral")
    return ctrl


def make_neighbor(x=0.0, y=0.0, scale=1.0, zroot=60.0):
    root = empty("neigh_root", x, y, zroot)
    root.scale = (scale, scale, 1.0)
    z = next_z
    ellipse("neigh_shadow", 0, 0.03, 0.95, 0.15, "#000000", parent=root, z=z(), alpha=0.16, seg=24)

    # legs + slippers
    legs = {}
    for side, s in (("L", -1), ("R", 1)):
        piv = empty(f"neigh_leg{side}_pivot", s * 0.32, 1.02, 0.0, parent=root)
        line(f"neigh_leg{side}", [(0, 0), (0, -0.95)], 0.19, NAVY, parent=piv, z=z())
        ellipse(f"neigh_slipper{side}", s * 0.10, -1.00, 0.28, 0.125, SLIPPER, parent=piv, z=z(), seg=22)
        ring(f"neigh_slipper_o{side}", s * 0.10, -1.00, 0.29, 0.055, NAVY, parent=piv, z=z(), ry=0.145)
        legs[side] = piv

    # djellaba (robe)
    poly("neigh_robe_outline", [(-0.66, 4.30), (0.66, 4.30), (1.08, 0.66), (0.0, 0.58), (-1.08, 0.66)],
         NAVY, parent=root, z=z())
    poly("neigh_robe", [(-0.58, 4.24), (0.58, 4.24), (0.98, 0.74), (0.0, 0.66), (-0.98, 0.74)],
         DJELLABA, parent=root, z=z(), grad=DJELLABA_SHADE, grad_axis="X", grad_mid=DJELLABA)
    # vertical mustard stripes, tapered with the robe
    for k in range(-3, 4):
        xt = k * 0.155
        xb = k * 0.268
        line(f"neigh_stripe{k}", [(xt, 4.17), (xb, 0.79)], 0.058, STRIPE, parent=root, z=z(), alpha=0.95, strength=1.0)
    # placket + buttons
    line("neigh_placket", [(0.0, 4.20), (0.0, 0.80)], 0.045, "#A8782B", parent=root, z=z())
    for k, by in enumerate((3.78, 3.18, 2.58, 1.98, 1.38)):
        circle(f"neigh_btn{k}", 0, by, 0.058, GOLD, parent=root, z=z(), seg=18)
    # collar
    ellipse("neigh_collar_o", 0, 4.22, 0.44, 0.20, NAVY, parent=root, z=z(), seg=28)
    ellipse("neigh_collar", 0, 4.23, 0.38, 0.15, CREAM, parent=root, z=z(), seg=28)
    # hem highlight
    line("neigh_hem", [(-0.86, 0.86), (0, 0.79), (0.86, 0.86)], 0.035, "#CBB686", parent=root, z=z(), alpha=0.8)

    # arms
    arms = {}
    for side, s in (("L", -1), ("R", 1)):
        piv = empty(f"neigh_arm{side}_pivot", s * 0.64, 3.98, 0.0, parent=root)
        line(f"neigh_arm{side}", [(0, 0), (s * 0.16, -0.62), (s * 0.06, -1.24)], 0.19, NAVY, parent=piv, z=z())
        circle(f"neigh_hand{side}", s * 0.06, -1.31, 0.145, NAVY, parent=piv, z=z(), seg=22)
        arms[side] = piv

    # head
    head = empty("neigh_head_pivot", 0, 4.20, 0.0, parent=root)
    for s in (-1, 1):
        circle(f"neigh_ear_o{s}", s * 1.0, 0.62, 0.22, NAVY, parent=head, z=z(), seg=22)
        circle(f"neigh_ear{s}", s * 1.0, 0.62, 0.165, NEIGH_SKIN, parent=head, z=z(), seg=22)
    ellipse("neigh_face_outline", 0, 0.64, 1.07, 0.97, NAVY, parent=head, z=z())
    ellipse("neigh_face", 0, 0.64, 1.0, 0.90, NEIGH_SKIN, parent=head, z=z())
    ellipse("neigh_face_shade", 0.58, 0.54, 0.36, 0.66, NEIGH_SKIN_SHADE, parent=head, z=z(), alpha=0.5)
    ellipse("neigh_face_centre", -0.08, 0.64, 0.90, 0.82, NEIGH_SKIN, parent=head, z=z())
    # forehead wrinkles
    line("neigh_wrinkle1", [(-0.30, 1.19), (0.30, 1.19)], 0.035, NEIGH_SKIN_SHADE, parent=head, z=z(), alpha=0.9)
    line("neigh_wrinkle2", [(-0.22, 1.29), (0.22, 1.29)], 0.030, NEIGH_SKIN_SHADE, parent=head, z=z(), alpha=0.8)
    # beard
    ellipse("neigh_beard_outline", 0, 0.10, 1.03, 0.60, NAVY, parent=head, z=z(), seg=36)
    ellipse("neigh_beard", 0, 0.11, 0.96, 0.53, BEARD, parent=head, z=z(), seg=36)
    # beard texture strokes
    for k, (bx, ang) in enumerate(((-0.55, 78), (-0.32, 86), (0.0, 90), (0.32, 94), (0.55, 102))):
        line(f"neigh_beard_t{k}", [(bx, 0.0), (bx * 1.08, -0.28)], 0.045, BEARD_SHADE, parent=head, z=z(), alpha=0.9)
    # nose + cheeks
    ellipse("neigh_nose", 0, 0.62, 0.10, 0.075, "#C58E67", parent=head, z=z(), seg=20)
    ellipse("neigh_nose_hi", -0.025, 0.645, 0.035, 0.025, "#E7BC98", parent=head, z=z(), alpha=0.8, seg=12)
    # eyes
    eyes = {}
    eyes["normal"] = []
    for s in (-1, 1):
        eyes["normal"].append(circle(f"neigh_eye{s}", s * 0.34, 0.83, 0.083, NAVY, parent=head, z=z(), seg=20))
        eyes["normal"].append(circle(f"neigh_eyehi{s}", s * 0.34 + 0.028, 0.858, 0.024, "#FFFFFF", parent=head, z=z(), seg=12))
    eyes["wide"] = []
    for s in (-1, 1):
        eyes["wide"].append(ellipse(f"neigh_eyew{s}", s * 0.34, 0.84, 0.19, 0.225, "#FFFFFF", parent=head, z=z(), seg=24))
        eyes["wide"].append(ring(f"neigh_eyewo{s}", s * 0.34, 0.84, 0.21, 0.05, NAVY, parent=head, z=z(), ry=0.25, seg=28))
        eyes["wide"].append(circle(f"neigh_eyep{s}", s * 0.34, 0.835, 0.065, NAVY, parent=head, z=z(), seg=18))
        eyes["wide"].append(circle(f"neigh_eyehiw{s}", s * 0.34 + 0.028, 0.865, 0.022, "#FFFFFF", parent=head, z=z(), seg=12))
    eyes["happy"] = []
    for s in (-1, 1):
        pts = [(s * 0.34 + 0.15 * math.cos(math.radians(a)), 0.80 + 0.11 * math.sin(math.radians(a)))
               for a in range(15, 166, 15)]
        eyes["happy"].append(line(f"neigh_eyea{s}", pts, 0.085, NAVY, parent=head, z=z()))
    eyes["closed"] = []
    for s in (-1, 1):
        eyes["closed"].append(line(f"neigh_eyec{s}", [(s * 0.34 - 0.13, 0.82), (s * 0.34 + 0.13, 0.82)], 0.08, NAVY,
                                   parent=head, z=z()))
    eyes["tired"] = eyes["closed"]
    # bushy white eyebrows
    brows = []
    for s in (-1, 1):
        bp = empty(f"neigh_brow_pivot{s}", s * 0.34, 1.09, 0.0, parent=head)
        ellipse(f"neigh_brow{s}", 0, 0, 0.24, 0.10, BEARD, parent=bp, z=z(), seg=22, rot=-8 * s)
        ring(f"neigh_brow_o{s}", 0, 0, 0.25, 0.04, NAVY, parent=bp, z=z(), seg=22, ry=0.115)
        brows.append(bp)
    # moustache
    for s in (-1, 1):
        pts = [(s * 0.02 + s * 0.30 * t, 0.50 - 0.12 * t * t) for t in (0.0, 0.3, 0.6, 0.85, 1.0)]
        line(f"neigh_moust{s}", pts, 0.14, BEARD, parent=head, z=z())
    line("neigh_moust_shade", [(-0.30, 0.39), (0, 0.43), (0.30, 0.39)], 0.03, BEARD_SHADE, parent=head, z=z())
    # mouths (sit on the beard)
    mouths = _mouth_set(head, "neigh_mouth")
    for kind in ("neutral", "smile", "grin", "talk", "tired", "o", "hmm"):
        for ob in mouths.get(kind, []):
            ob.location.y += 0.06
    # small round glasses? none.  cap:
    ellipse("neigh_cap_outline", 0, 1.12, 1.14, 0.60, NAVY, parent=head, z=z(), seg=40)
    ellipse("neigh_cap_dome", 0, 1.12, 1.07, 0.53, "#F6F2E9", parent=head, z=z(), seg=40)
    ellipse("neigh_cap_shade", 0.38, 1.10, 0.55, 0.40, "#DDD6C8", parent=head, z=z(), alpha=0.55, seg=28)
    for k, cxx in enumerate((-0.55, -0.2, 0.2, 0.55)):
        line(f"neigh_cap_seam{k}", [(cxx * 0.25, 1.66 - abs(cxx) * 0.22), (cxx, 1.30)], 0.03, "#CFC7B8", parent=head, z=z(),
             alpha=0.85)
    rrect("neigh_cap_band_o", 0, 0.875, 2.14, 0.30, 0.12, NAVY, parent=head, z=z())
    rrect("neigh_cap_band", 0, 0.875, 2.02, 0.20, 0.08, CAP_GREEN, parent=head, z=z())
    line("neigh_cap_band_hi", [(-0.85, 0.93), (0.85, 0.93)], 0.035, "#86D18C", parent=head, z=z(), alpha=0.85)

    ctrl = {
        "kind": "neighbor", "root": root, "head": head, "legs": legs, "arms": arms,
        "brief": None, "eyes": eyes, "mouths": mouths, "brows": brows,
        "scale": scale, "base_x": x, "base_y": y,
    }
    set_face(ctrl, "normal", "smile")
    return ctrl


# ---------------------------------------------------------------------------
# Expression / limb helpers
# ---------------------------------------------------------------------------
def set_face(ctrl, eyes=None, mouth=None):
    if eyes is not None:
        for kind, objs in ctrl["eyes"].items():
            hide = kind != eyes
            for o in objs:
                o.hide_render = hide
                o.hide_viewport = hide
    if mouth is not None:
        for kind, objs in ctrl["mouths"].items():
            hide = kind != mouth
            for o in objs:
                o.hide_render = hide
                o.hide_viewport = hide


def only_eyes(ctrl, show=("normal",)):
    for kind, objs in ctrl["eyes"].items():
        hide = kind not in show
        for o in objs:
            o.hide_render = hide
            o.hide_viewport = hide


def set_brows(ctrl, deg_l=0.0, deg_r=0.0, raise_l=0.0, raise_r=0.0):
    bl, br = ctrl["brows"]
    bl.rotation_euler[2] = math.radians(deg_l)
    br.rotation_euler[2] = math.radians(deg_r)
    # stored base y in custom prop on creation
    if "by_l" not in ctrl:
        ctrl["by_l"], ctrl["by_r"] = bl.location.y, br.location.y
    bl.location.y = ctrl["by_l"] + raise_l
    br.location.y = ctrl["by_r"] + raise_r


def place(ctrl, x, y, scale=None, rot=0.0, flip=False):
    s = ctrl["scale"] if scale is None else scale
    ctrl["root"].location.x = x
    ctrl["root"].location.y = y
    sx = -abs(s) if flip else abs(s)
    ctrl["root"].scale = (sx, abs(s), 1.0)
    ctrl["root"].rotation_euler[2] = math.radians(rot)


def limb(ctrl, arm_l=0.0, arm_r=0.0, leg_l=0.0, leg_r=0.0, head_tilt=0.0):
    c = ctrl
    c["arms"]["L"].rotation_euler[2] = math.radians(arm_l)
    c["arms"]["R"].rotation_euler[2] = math.radians(arm_r)
    c["legs"]["L"].rotation_euler[2] = math.radians(leg_l)
    c["legs"]["R"].rotation_euler[2] = math.radians(leg_r)
    c["head"].rotation_euler[2] = math.radians(head_tilt)


def walk(ctrl, phase, amp=1.0, briefcase=True, free_arm_lift=0.0):
    """Simple cartoon walk cycle. phase in cycles (1.0 = full L+R step)."""
    w = 2.0 * math.pi * phase
    s = math.sin(w)
    leg_amp = 27.0 * amp
    leg_l = leg_amp * s
    leg_r = -leg_amp * s
    if ctrl["kind"] == "hero":
        arm_l = -22.0 * amp * s + free_arm_lift
        arm_r = (11.0 * amp * s) if briefcase else (-22.0 * amp * s)
    else:
        arm_l = -18.0 * amp * s
        arm_r = 18.0 * amp * s
    limb(ctrl, arm_l=arm_l, arm_r=arm_r, leg_l=leg_l, leg_r=leg_r, head_tilt=2.0 * s)
    bob = abs(math.cos(w)) * 0.10 * amp
    ctrl["root"].location.y += bob
    return bob


def blink(t, period=3.2, offset=0.0, duration=0.11):
    ph = ((t + offset) % period)
    return ph < duration


def talking(t, seed=0):
    """Pseudo-random mouth open/close while a line is being spoken."""
    v = math.sin(t * 19.0 + seed * 1.7) + 0.6 * math.sin(t * 31.0 + seed * 0.9) + 0.35 * math.sin(t * 47.0 + seed)
    return v > -0.15


def make_umbrella(ctrl, open_=True):
    """Attach a red umbrella to the hero's root.  Returns a dict of controls."""
    root = ctrl["root"]
    z = next_z
    parts = {}
    if open_:
        # canopy dome (local coords relative to hero root, held in the free left hand)
        cx, cy = -0.25, 7.15
        holder = empty("umb_holder", cx, cy, 0.0, parent=root)
        # outline dome
        pts_o = arc_pts_local(0, 0, 1.62, 0, 180, 28, ry=0.98) + [(1.62, -0.10), (-1.62, -0.10)]
        poly("umb_dome_outline", pts_o, NAVY, parent=holder, z=z())
        pts = arc_pts_local(0, 0, 1.54, 0, 180, 28, ry=0.90) + [(1.54, -0.04), (-1.54, -0.04)]
        poly("umb_dome", pts, "#D63A31", parent=holder, z=z(), grad="#A3211D", grad_axis="Y", grad_mid="#D63A31")
        # gores / ribs
        for k, x in enumerate((-0.78, 0.0, 0.78)):
            top_y = 0.90 * math.sqrt(max(0.0, 1 - (x / 1.54) ** 2)) - 0.04
            rib = [(x, top_y), (x * 1.12, -0.05)]
            line(f"umb_rib{k}", rib, 0.045, "#8E1B18", parent=holder, z=z())
        # scalloped lower edge (four downward bulges)
        for k, sx in enumerate((-1.17, -0.39, 0.39, 1.17)):
            scallop = [(sx + 0.39 * math.cos(math.radians(a)), -0.05 - 0.10 * math.sin(math.radians(a)))
                       for a in range(0, 181, 20)]
            line(f"umb_scallop{k}", scallop, 0.05, "#8E1B18", parent=holder, z=z())
        circle("umb_tip", 0, 0.97, 0.085, GOLD, parent=holder, z=z(), seg=18)
        pole = line("umb_pole", [(cx, cy - 0.30), (cx - 0.35, 4.4), (-0.795, 2.66), (-0.74, 2.46), (-0.60, 2.50)],
                    0.075, NAVY, parent=root, z=z())
        parts.update({"holder": holder, "pole": pole, "cx": cx, "cy": cy})
    else:
        # folded umbrella held in the free hand at about (1.02, 3.4) local
        holder = empty("umb_fold", -0.95, 2.20, 0.0, parent=root)
        poly("umbf_outline", [(-0.20, 0.0), (0.20, 0.0), (0.13, 1.55), (-0.13, 1.55)], NAVY, parent=holder, z=z(), origin=(0, 0))
        poly("umbf_body", [(-0.15, 0.04), (0.15, 0.04), (0.09, 1.50), (-0.09, 1.50)], "#D63A31", parent=holder, z=z(), origin=(0, 0))
        line("umbf_seam", [(0.0, 0.08), (0.0, 1.46)], 0.035, "#8E1B18", parent=holder, z=z())
        rrect("umbf_band", 0, 1.02, 0.26, 0.10, 0.03, "#8E1B18", parent=holder, z=z())
        line("umbf_handle", [(0, 0.04), (0, -0.22), (0.16, -0.34)], 0.08, NAVY, parent=holder, z=z())
        circle("umbf_tip", 0, 1.56, 0.06, GOLD, parent=holder, z=z(), seg=14)
        parts.update({"holder": holder})
    return parts


def arc_pts_local(cx, cy, rx, a0, a1, n=24, ry=None):
    ry = rx if ry is None else ry
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def make_finger(ctrl, side="R"):
    """Add an extended index finger to one of the hero's hands ('Aha!' pose).

    The finger extends along the arm's local -Y axis, so it points beyond the
    hand when the arm is raised.  Use an arm without a briefcase attached
    (make_hero(..., with_briefcase=False)).
    """
    ap = ctrl["arms"][side]
    hp = 0.035 if side == "R" else -0.035
    z = next_z
    piv = empty(f"hero_finger_pivot_{side}", hp, -1.31, 0.0, parent=ap)
    line(f"hero_finger_{side}", [(0, -0.04), (0, -0.60)], 0.15, NAVY, parent=piv, z=z())
    circle(f"hero_finger_tip_{side}", 0, -0.64, 0.075, NAVY, parent=piv, z=z(), seg=18)
    return piv
