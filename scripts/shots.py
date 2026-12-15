"""22 shot builders: set + characters + procedural per-frame animation.

Every builder has the signature ``build_XX(scene, cam, shot) -> update(f)``
where ``f`` is the shot-local frame (0 .. shot['frames']-1).  ``build_shot``
resets the scene, configures render + camera and runs the builder.
"""
from __future__ import annotations

import math

import draw
from config import FPS, SHOT_BY_ID
from characters import (JACKET, JACKET_DARK, JACKET_LIGHT, make_finger, make_hero,
                        make_neighbor, make_umbrella, place, set_brows, set_face,
                        talking, walk, blink, limb)
from sets import (PANEL_LABELS, ease, lerp, pulse, seg, set_visible, smooth,
                  make_building_ext, make_elevator_interior, make_hall10,
                  make_lobby, make_panel, make_stairs, make_street, stair_path,
                  rain_layer)
from draw import (circle, ellipse, empty, layer, line, poly, rect, ring, rrect,
                  set_cam, set_hidden, text)

BUILDERS = {}


def shot(sid):
    def deco(fn):
        BUILDERS[sid] = fn
        return fn
    return deco


def visible(objs, on):
    for o in objs:
        o.hide_render = not on
        o.hide_viewport = not on


# ---------------------------------------------------------------------------
# Close-up pointing hand (S03)
# ---------------------------------------------------------------------------
def make_pointing_hand(scale=1.05, zroot=65.0):
    """Cartoon pointing hand with denim sleeve; fingertip at local (0, 0.20)."""
    root = empty("hand_root", 0.0, 0.0, zroot)
    root.scale = (scale, scale, 1.0)
    zc = [0]

    def zl():
        zc[0] += 1
        return zc[0] * 0.0008

    skin, skin_sh, out = "#F8F7F3", "#E0DCD3", "#1B1D2A"

    def rr(name, x, y, w, h, r, col, **kw):
        return rrect(name, x, y, w, h, r, col, parent=root, z=zl(), **kw)

    # sleeve
    rr("hand_sleeve_o", -2.05, -0.06, 1.85, 1.16, 0.26, out)
    rr("hand_sleeve", -2.05, -0.05, 1.74, 1.04, 0.22, "#4FA9C9", grad="#8AD2E8", grad_mid="#63BBD8",
       grad_axis="Y")
    line("hand_sleeve_seam", [(-1.72, -0.52), (-1.68, 0.44)], 0.055, JACKET_DARK, parent=root, z=zl())
    poly("hand_sleeve_hi", [(-2.45, 0.12), (-2.02, 0.44), (-1.88, 0.44), (-2.35, 0.05)], "#FFFFFF",
         parent=root, z=zl(), alpha=0.22)
    # cuff
    rr("hand_cuff_o", -1.29, -0.04, 0.36, 1.20, 0.12, out)
    rr("hand_cuff", -1.29, -0.04, 0.25, 1.08, 0.09, "#F7F3E8", grad="#FFFFFF", grad_mid="#F4EFE2")
    line("hand_cuff_hi", [(-1.20, -0.45), (-1.20, 0.38)], 0.04, "#D8D2C4", parent=root, z=zl(), alpha=0.8)
    # fist
    rr("hand_fist_o", -0.92, -0.08, 0.96, 1.16, 0.42, out)
    rr("hand_fist", -0.92, -0.07, 0.84, 1.02, 0.37, skin, grad="#FFFFFF", grad_mid="#F6F4EF", grad_axis="Y")
    ellipse("hand_fold1", -0.78, 0.0, 0.26, 0.13, skin_sh, parent=root, z=zl(), alpha=0.55, seg=18, rot=25)
    ellipse("hand_fold2", -0.86, -0.26, 0.30, 0.20, skin_sh, parent=root, z=zl(), alpha=0.45, seg=18, rot=8)
    # thumb over the top of the fist
    ellipse("hand_thumb_o", -0.93, 0.43, 0.39, 0.22, out, parent=root, z=zl(), rot=18, seg=26)
    ellipse("hand_thumb", -0.93, 0.42, 0.33, 0.165, skin, parent=root, z=zl(), rot=18, seg=26)
    line("hand_thumb_hi", [(-1.10, 0.48), (-0.86, 0.58)], 0.04, "#FFFFFF", parent=root, z=zl(), alpha=0.8)
    # index finger pointing right (tip centre at local (0, 0.20))
    rr("hand_finger_o", -0.52, 0.20, 1.05, 0.46, 0.23, out)
    rr("hand_finger", -0.51, 0.20, 0.98, 0.35, 0.175, skin, grad="#FFFFFF", grad_mid="#F7F5F0")
    ellipse("hand_finger_pad", -0.10, 0.20, 0.11, 0.085, "#F3DCD2", parent=root, z=zl(), alpha=0.8, seg=16)
    line("hand_finger_hi", [(-0.78, 0.31), (-0.26, 0.31)], 0.04, "#FFFFFF", parent=root, z=zl(), alpha=0.85)
    line("hand_finger_knuckle", [(-0.78, 0.055), (-0.78, 0.345)], 0.045, skin_sh, parent=root, z=zl(), alpha=0.85)
    return {"root": root, "scale": scale, "tip_off": 0.20 * scale}


# ---------------------------------------------------------------------------
# Sparkles for emphasis (S16, S22)
# ---------------------------------------------------------------------------
def make_sparkle(name, x, y, r=0.4, z=45.0, color="#FFF4C8"):
    objs = []
    for k, (ang, ln, wd) in enumerate(((90, 1.0, 0.08), (0, 0.82, 0.075), (45, 0.42, 0.05), (135, 0.42, 0.05))):
        rad = math.radians(ang)
        dx, dy = math.cos(rad) * r * ln, math.sin(rad) * r * ln
        objs.append(line(f"{name}_l{k}", [(x - dx, y - dy), (x + dx, y + dy)], wd, color, z=z + k * 0.0006))
    objs.append(circle(f"{name}_c", x, y, r * 0.16, "#FFFFFF", z=z + 0.004, seg=16, alpha=0.95))
    return objs


def wink_eyes(hero, closed_left=True):
    """Show a wink: one happy '^' eye + one open normal eye (independent toggles)."""
    for objs in hero["eyes"].values():
        for o in objs:
            o.hide_render = True
            o.hide_viewport = True
    happy = hero["eyes"]["happy"]      # [arc s=-1, arc s=+1]
    normal = hero["eyes"]["normal"]    # 4 objects per eye: s=-1 then s=+1
    show = ([happy[0]] + normal[4:8]) if closed_left else (normal[0:4] + [happy[1]])
    for o in show:
        o.hide_render = False
        o.hide_viewport = False


# ===========================================================================
# S01 - Opening establishing: colourful building, hero waves from 10th floor
# ===========================================================================
@shot("s01")
def build_s01(scene, cam, sh):
    ext = make_building_ext(seed=5)
    hero = make_hero(ext["hero_x"], ext["hero_y"], scale=0.62, with_briefcase=False)
    c0, c1 = ext["cam_start"], ext["cam_end"]

    def update(f):
        t = f / FPS
        k = ease(seg(t, 0.03, 2.38))
        set_cam(cam, lerp(c0[0], c1[0], k), lerp(c0[1], c1[1], k), lerp(c0[2], c1[2], k))
        bounce = 0.045 * abs(math.sin(2 * math.pi * 1.15 * t))
        arm_l = -138.0 + 17.0 * math.sin(2 * math.pi * 2.2 * t + 0.3)
        arm_r = -20.0 + 4.0 * math.sin(2 * math.pi * 1.15 * t)
        place(hero, ext["hero_x"], ext["hero_y"] + bounce, flip=False,
              rot=2.2 * math.sin(2 * math.pi * 1.15 * t))
        limb(hero, arm_l=arm_l, arm_r=arm_r, leg_l=0.0, leg_r=0.0,
             head_tilt=4.5 * math.sin(2 * math.pi * 1.15 * t + 0.4))
        set_brows(hero, deg_l=-6, deg_r=6, raise_l=0.04, raise_r=0.04)
        if blink(t, 1.35, 0.55):
            set_face(hero, "closed", "grin")
        elif t < 0.42:
            set_face(hero, "normal", "smile")
        else:
            set_face(hero, "happy", "grin")
    update(0)
    return update


# ===========================================================================
# S02 - Ground floor lobby: hero walks to the lift, doors slide open
# ===========================================================================
@shot("s02")
def build_s02(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="day", left_feature="art",
                       cab_style="warm", seed=1)
    hero = make_hero(0.6, lobby["floor_y"] + 0.025, scale=0.80)

    def update(f):
        t = f / FPS
        op = ease(seg(t, 0.28, 1.28))
        lobby["set_door"](op)
        k = seg(t, 0.0, dur - 0.18)
        x = lerp(0.55, 4.85, k)
        phase = (x - 0.55) / 1.28
        set_cam(cam, 5.40 - 0.08 * k, 9.60, 19.2 - 0.35 * k)
        place(hero, x, lobby["floor_y"] + 0.03, flip=False)
        if t < dur - 0.32:
            walk(hero, phase, amp=0.95, briefcase=True)
            leg_res = 0.0
        else:
            leg_res = 7.0 * (1.0 - seg(t, dur - 0.32, dur))
            limb(hero, arm_l=-4.0, arm_r=3.0, leg_l=leg_res, leg_r=-leg_res, head_tilt=2.5)
        set_brows(hero, deg_l=-3, deg_r=3, raise_l=0.03, raise_r=0.03)
        if blink(t, 1.9, 0.25):
            set_face(hero, "closed", "smile")
        elif t > 1.95:
            set_face(hero, "normal", "grin")
        else:
            set_face(hero, "normal", "smile")
    update(0)
    return update


# ===========================================================================
# S03 - Button panel close-up: finger presses 7, button lights, OK confirms
# ===========================================================================
@shot("s03")
def build_s03(scene, cam, sh):
    dur = sh["frames"] / FPS
    panel = make_panel(indicator_text="OK", seed=2)
    hand = make_pointing_hand(scale=1.06, zroot=65.0)
    flash = ring("btn7_flash", 5.40, panel["btns"]["7"]["y"], 0.66, 0.09, "#FFF6C4", z=66.0, alpha=0.95, seg=48)
    flash2 = circle("btn7_glint", 5.40, panel["btns"]["7"]["y"], 0.60, "#FFF2A8", z=65.8, alpha=0.35, seg=40)
    visible([flash, flash2], False)
    b7y = panel["btns"]["7"]["y"]
    t_press = 1.12

    def update(f):
        t = f / FPS
        k = ease(seg(t, 0.0, dur))
        # full panel in view: indicator OK at the top, buttons 10..7..G below
        set_cam(cam, lerp(5.40, 5.43, k), lerp(9.72, 9.40, k), lerp(16.15, 15.55, k))
        # hand approach / press / withdraw
        approach = ease(seg(t, 0.30, 1.00))
        push = ease(seg(t, 1.04, 1.13)) * (1.0 - ease(seg(t, 1.30, 1.60)))
        withdraw = ease(seg(t, 1.72, 2.50))
        tx = lerp(1.6, 4.82, approach) + 0.66 * push
        ty = lerp(8.6, b7y, approach)
        tx = lerp(tx, 2.8, withdraw)
        ty = lerp(ty, 8.4, withdraw)
        hand["root"].location.x = tx
        hand["root"].location.y = ty - hand["tip_off"]
        hand["root"].rotation_euler[2] = math.radians(-7.0 * (1 - approach) - 2.0 * push)
        lit = t >= t_press
        panel["set_lit"]("7", lit)
        # 7 button glows steadily; other buttons unlit
        fl = pulse(t, t_press - 0.02, t_press + 0.42, 0.10)
        visible([flash, flash2], fl > 0.03)
        visible([flash], fl > 0.25)
        # indicator: OK throughout, quick glint when confirmed
        visible([flash], fl > 0.25)
        # subtle button 7 pop is conveyed by the flash ring
    # make sure only 7 is lit once pressed
    update(0)
    return update


# ===========================================================================
# S04 - 10th floor hallway: hero leaves apartment 10A, walks past the lift
# ===========================================================================
@shot("s04")
def build_s04(scene, cam, sh):
    dur = sh["frames"] / FPS
    hall = make_hall10(seed=4)
    hero = make_hero(9.0, hall["floor_y"] + 0.03, scale=0.82)

    def update(f):
        t = f / FPS
        open_ = 0.95 * (1.0 - ease(seg(t, 0.45, 1.45))) + 0.04
        hall["set_door_open"](open_)
        k = ease(seg(t, 0.0, dur - 0.15))
        x = lerp(9.05, 3.05, k)
        set_cam(cam, lerp(5.90, 5.15, ease(seg(t, 0.0, dur))), 9.60, 19.2)
        place(hero, x, hall["floor_y"] + 0.03, flip=True)
        if k < 0.985:
            walk(hero, (9.05 - x) / 1.18, amp=0.95, briefcase=True)
        else:
            limb(hero, arm_l=-4, arm_r=3, leg_l=0, leg_r=0, head_tilt=3)
        set_brows(hero, deg_l=2, deg_r=-2, raise_l=0.02, raise_r=0.02)
        if blink(t, 2.0, 0.4):
            set_face(hero, "closed", "smile")
        elif t > 2.55:
            set_face(hero, "normal", "smile")
        else:
            set_face(hero, "normal", "neutral")
    update(0)
    return update


# ===========================================================================
# S05 - Sunny street: zellige portal, green awning, brick wall; tracking walk
# ===========================================================================
@shot("s05")
def build_s05(scene, cam, sh):
    dur = sh["frames"] / FPS
    st = make_street(rain=False, seed=8)
    hero = make_hero(0.6, st["floor_y"] + 0.04, scale=0.80)

    def update(f):
        t = f / FPS
        k = seg(t, 0.0, dur - 0.08)
        x = lerp(0.55, 13.1, k)
        phase = (x - 0.55) / 1.36
        cy = 9.55 + 0.045 * math.sin(2 * math.pi * phase)
        set_cam(cam, x + 2.05, cy, 19.2)
        place(hero, x, st["floor_y"] + 0.045, flip=False)
        walk(hero, phase, amp=1.0, briefcase=True)
        set_brows(hero, deg_l=-4, deg_r=4, raise_l=0.03, raise_r=0.03)
        if blink(t, 1.7, 0.35):
            set_face(hero, "closed", "smile")
        elif t > 2.9:
            set_face(hero, "happy", "smile")
        else:
            set_face(hero, "normal", "smile")
    update(0)
    return update


# ===========================================================================
# S06 - Evening ground-floor lobby: returning from work, doors open, steps in
# ===========================================================================
@shot("s06")
def build_s06(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="evening", left_feature="art",
                       cab_style="warm", seed=2)
    hero = make_hero(0.9, lobby["floor_y"] + 0.03, scale=0.80)

    def update(f):
        t = f / FPS
        op = ease(seg(t, 0.02, 0.42))
        lobby["set_door"](op)
        k = seg(t, 0.0, dur - 0.05)
        x = lerp(0.85, 5.05, k)
        phase = (x - 0.85) / 1.25
        set_cam(cam, 5.42, 9.60, 19.2 - 0.55 * ease(seg(t, 0.0, dur)))
        place(hero, x, lobby["floor_y"] + 0.03, flip=False)
        walk(hero, phase, amp=0.92, briefcase=True)
        set_brows(hero, deg_l=3, deg_r=-3, raise_l=0.01, raise_r=0.01)
        if blink(t, 1.6, 0.2):
            set_face(hero, "closed", "neutral")
        elif t > 0.9:
            set_face(hero, "normal", "smile")
        else:
            set_face(hero, "normal", "neutral")
    update(0)
    return update


# ===========================================================================
# S07 - 7th-floor lobby: hero steps out of the lift, doors close behind him
# ===========================================================================
@shot("s07")
def build_s07(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="7", plaque_text="FLOOR 7", time="day", left_feature="art",
                       cab_style="warm", seed=3)
    hero = make_hero(5.15, lobby["floor_y"] + 0.03, scale=0.80)

    def update(f):
        t = f / FPS
        op = 1.0 - ease(seg(t, 0.22, 1.38))
        lobby["set_door"](op)
        k = ease(seg(t, 0.05, 1.52))
        x = lerp(5.15, 7.55, k)
        if t > 1.92:
            x += 0.42 * ease(seg(t, 1.92, dur))
        set_cam(cam, 5.45, 9.60, 19.2 - 0.6 * ease(seg(t, 0.0, dur)))
        place(hero, x, lobby["floor_y"] + 0.03, flip=False)
        if t < 1.52:
            walk(hero, (x - 5.15) / 1.25, amp=0.92, briefcase=True)
        elif t > 1.92:
            kk = seg(t, 1.92, dur)
            w = 2 * math.pi * kk * 0.9
            limb(hero, arm_l=-18 * math.sin(w), arm_r=9 * math.sin(w), leg_l=20 * math.sin(w),
                 leg_r=-20 * math.sin(w), head_tilt=2.0 * math.sin(w))
            hero["root"].location.y += 0.05 * abs(math.cos(w))
        else:
            s_ = 1.0 - ease(seg(t, 1.52, 1.78))
            limb(hero, arm_l=-3, arm_r=2, leg_l=5 * s_, leg_r=-5 * s_, head_tilt=2.5)
        set_brows(hero, deg_l=-3, deg_r=3, raise_l=0.04, raise_r=0.04)
        if blink(t, 1.5, 0.55):
            set_face(hero, "closed", "smile")
        elif 1.55 < t < 1.92:
            set_face(hero, "normal", "grin")
        else:
            set_face(hero, "normal", "smile")
    update(0)
    return update


# ===========================================================================
# S08 - Stairwell: hero climbs flight after flight, camera follows upward
# ===========================================================================
@shot("s08")
def build_s08(scene, cam, sh):
    dur = sh["frames"] / FPS
    stairs = make_stairs(seed=3)
    hero = make_hero(4.2, 2.6, scale=0.74)

    def update(f):
        t = f / FPS
        u = lerp(0.45, 2.62, seg(t, 0.0, dur))
        x, y, dr = stair_path(u)
        phase = (u * 8.44) / 2.55
        w = 2 * math.pi * phase
        sw = math.sin(w)
        bob = abs(math.cos(w)) * 0.065
        place(hero, x, y + 0.06 + bob, flip=False, rot=dr * 5.0)
        limb(hero, arm_l=-17.0 * sw, arm_r=9.0 * sw, leg_l=25.0 * sw, leg_r=-25.0 * sw,
             head_tilt=5.0 + 2.5 * math.sin(w))
        set_brows(hero, deg_l=8, deg_r=-8, raise_l=0.0, raise_r=0.0)
        if blink(t, 1.25, 0.25):
            set_face(hero, "closed", "tired")
        elif int(t * 3.4 + 0.4) % 3 == 0:
            set_face(hero, "tired", "neutral")
        else:
            set_face(hero, "tired", "tired")
        cy = max(7.4, min(17.2, y + 4.35))
        set_cam(cam, 6.0, cy, 19.2)
    update(0)
    return update


# ===========================================================================
# S09 - 10th floor arrive: reaches door 10A, wipes brow, opens the door
# ===========================================================================
@shot("s09")
def build_s09(scene, cam, sh):
    dur = sh["frames"] / FPS
    hall = make_hall10(seed=4)
    hero = make_hero(11.45, hall["floor_y"] + 0.03, scale=0.82)

    def update(f):
        t = f / FPS
        a = ease(seg(t, 1.88, dur - 0.06))
        hall["set_door_open"](a)
        k = seg(t, 0.0, 1.25)
        x = lerp(11.45, 8.62, ease(k))
        set_cam(cam, lerp(5.78, 5.28, ease(seg(t, 0.0, 2.2))), 9.60, 19.2)
        wipe_w = ease(seg(t, 1.26, 1.42)) * (1.0 - ease(seg(t, 1.84, 2.04)))
        if t < 1.25:
            place(hero, x, hall["floor_y"] + 0.03, flip=True)
            walk(hero, (11.45 - x) / 1.18, amp=0.95, briefcase=True)
        else:
            place(hero, x, hall["floor_y"] + 0.03, flip=True)
            walk_phase = (11.45 - 8.62) / 1.18
            w = 2 * math.pi * walk_phase
            stop_w = 1.0 - ease(seg(t, 1.25, 1.48))
            sw = math.sin(w) * stop_w
            wipe_arm = 142.0 + 7.0 * math.sin(2 * math.pi * 3.2 * t)
            arm_l = lerp(-17.0 * sw, wipe_arm, wipe_w)
            limb(hero, arm_l=arm_l, arm_r=9.0 * sw, leg_l=25.0 * sw, leg_r=-25.0 * sw,
                 head_tilt=lerp(2.0 * sw, -4.0, wipe_w) + 2.0 * a)
        set_brows(hero, deg_l=6, deg_r=-6, raise_l=0.0, raise_r=0.0)
        if wipe_w > 0.25:
            set_face(hero, "tired", "tired" if int(t * 6) % 2 == 0 else "o")
        elif t > 1.95:
            if blink(t, 0.9, 0.2):
                set_face(hero, "closed", "smile")
            else:
                set_face(hero, "normal", "smile")
        elif blink(t, 2.1, 0.35):
            set_face(hero, "closed", "neutral")
        else:
            set_face(hero, "tired" if t < 0.9 else "normal", "neutral")
    update(0)
    return update


# ===========================================================================
# S10 - Close-up at door 10A: sighs, wipes brow, glances at camera, shrugs
# ===========================================================================
@shot("s10")
def build_s10(scene, cam, sh):
    dur = sh["frames"] / FPS
    hall = make_hall10(open_angle=0.0, seed=4)
    hero = make_hero(7.90, hall["floor_y"] + 0.04, scale=1.35)

    def update(f):
        t = f / FPS
        k = ease(seg(t, 0.0, dur))
        set_cam(cam, 6.95 + 0.05 * k, 8.55, 9.15 - 0.55 * k)
        wipe_w = ease(seg(t, 0.04, 0.20)) * (1.0 - ease(seg(t, 0.46, 0.72)))
        shrug_w = ease(seg(t, 0.90, 1.12)) * (1.0 - ease(seg(t, 1.66, 1.94)))
        base_l = -5.0
        wipe_arm = 143.0 + 7.0 * math.sin(2 * math.pi * 3.0 * t)
        arm_l = base_l + wipe_w * (wipe_arm - base_l) + shrug_w * (-60.0 - base_l + 3.5 * math.sin(2 * math.pi * 2.3 * t))
        arm_r = 3.0 + shrug_w * (60.0 - 3.0 + 3.5 * math.sin(2 * math.pi * 2.3 * t + 0.5)) + 1.5 * math.sin(2 * math.pi * 0.5 * t)
        head_tilt = 1.5 + 3.5 * wipe_w + shrug_w * (6.0 + 2.5 * math.sin(2 * math.pi * 0.85 * t))
        bob = 0.055 * shrug_w * abs(math.sin(2 * math.pi * 1.6 * t)) + 0.02 * math.sin(2 * math.pi * 0.6 * t)
        place(hero, 7.90, hall["floor_y"] + 0.04 + bob, flip=False,
              rot=-1.2 + 2.2 * shrug_w * math.sin(2 * math.pi * 0.8 * t + 0.3))
        limb(hero, arm_l=arm_l, arm_r=arm_r, leg_l=0.0, leg_r=0.0, head_tilt=head_tilt)
        raise_ = 0.02 + 0.05 * wipe_w + 0.15 * shrug_w
        set_brows(hero, deg_l=-2 - 6 * shrug_w, deg_r=2 + 6 * shrug_w, raise_l=raise_, raise_r=raise_)
        if wipe_w > 0.30:
            set_face(hero, "tired", "tired" if int(t * 6.0) % 2 == 0 else "o")
        elif shrug_w > 0.20:
            if blink(t, 1.2, 0.1) and shrug_w < 0.75:
                set_face(hero, "closed", "hmm")
            else:
                set_face(hero, "normal", "talk" if talking(t * 1.25 + 0.3, 6) else "hmm")
        else:
            if blink(t, 1.15, 0.35):
                set_face(hero, "closed", "neutral")
            else:
                set_face(hero, "normal", "smile" if t > 1.9 else "neutral")
    update(0)
    return update


# ===========================================================================
# S11 - Rainy street: cool palette, falling rain, hero under a red umbrella
# ===========================================================================
@shot("s11")
def build_s11(scene, cam, sh):
    dur = sh["frames"] / FPS
    st = make_street(rain=True, seed=8)
    hero = make_hero(1.4, st["floor_y"] + 0.04, scale=0.80)
    make_umbrella(hero, open_=True)
    rain = []
    with layer(50):
        for i, (n, seed, sp, ph) in enumerate(((34, 11, 24.0, 0.0), (34, 12, 31.0, 0.35), (30, 13, 39.0, 0.7))):
            ob, span = rain_layer(f"rain_bg{i}", -4.0, 19.0, 0.0, 20.0, n=n, seed=seed, span=1.2,
                                  ln=0.68, alpha=0.40, width=0.05)
            rain.append((ob, span, sp, ph))
    with layer(70):
        for i, (n, seed, sp, ph) in enumerate(((18, 21, 33.0, 0.15), (16, 22, 42.0, 0.55))):
            ob, span = rain_layer(f"rain_fg{i}", -4.0, 19.0, 0.0, 20.0, n=n, seed=seed, span=1.2,
                                  ln=0.86, alpha=0.50, width=0.058)
            rain.append((ob, span, sp, ph))

    def update(f):
        t = f / FPS
        for ob, span, sp, ph in rain:
            ob.location.y = -((t * sp + ph * span) % span)
        k = seg(t, 0.0, dur - 0.06)
        x = lerp(1.40, 7.55, k)
        phase = (x - 1.40) / 1.20
        w = 2 * math.pi * phase
        sw = math.sin(w) * 0.90
        bob = abs(math.cos(w)) * 0.07
        set_cam(cam, x + 1.65, 9.52 + 0.03 * math.sin(w), 19.2)
        place(hero, x, st["floor_y"] + 0.045 + bob, flip=False)
        limb(hero, arm_l=0.0, arm_r=9.5 * sw, leg_l=25.5 * sw, leg_r=-25.5 * sw,
             head_tilt=3.0 + 2.0 * math.sin(w))
        set_brows(hero, deg_l=5, deg_r=-4, raise_l=0.0, raise_r=0.0)
        if blink(t, 1.55, 0.3):
            set_face(hero, "closed", "neutral")
        else:
            set_face(hero, "normal", "tired" if t > 1.1 else "neutral")
    update(0)
    return update


# ===========================================================================
# S12 - Rainy ground-floor lobby: arrives dripping, doors open, steps in
# ===========================================================================
@shot("s12")
def build_s12(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="rain", left_feature="art",
                       cab_style="warm", seed=5)
    hero = make_hero(10.6, lobby["floor_y"] + 0.03, scale=0.80)
    make_umbrella(hero, open_=True)

    def update(f):
        t = f / FPS
        op = ease(seg(t, 1.22, 1.96))
        lobby["set_door"](op)
        x1 = lerp(10.6, 6.95, seg(t, 0.0, 1.35))
        x2 = lerp(6.95, 6.12, ease(seg(t, 1.55, 2.62)))
        x = x1 + (x2 - 6.95)
        if t < 1.35:
            amp = 0.92
        elif t < 1.55:
            amp = 0.0
        else:
            amp = 0.82 * ease(seg(t, 1.55, 1.72))
        phase = (10.6 - x) / 1.15
        w = 2 * math.pi * phase
        sw = math.sin(w) * amp
        bob = abs(math.cos(w)) * 0.075 * amp
        set_cam(cam, 5.40, 9.60, 19.2 - 0.55 * ease(seg(t, 0.0, dur)))
        place(hero, x, lobby["floor_y"] + 0.03 + bob, flip=True)
        limb(hero, arm_l=0.0, arm_r=9.5 * sw, leg_l=25.5 * sw, leg_r=-25.5 * sw,
             head_tilt=3.0 * ease(seg(t, 0.0, 1.0)) + 1.0)
        set_brows(hero, deg_l=4, deg_r=-4, raise_l=0.0, raise_r=0.0)
        if blink(t, 1.45, 0.4):
            set_face(hero, "closed", "neutral")
        elif t > 2.25:
            set_face(hero, "normal", "smile")
        else:
            set_face(hero, "normal", "neutral")
    update(0)
    return update


# ===========================================================================
# S13 - Lift opens on the neighbour (behind the doors); hero looks up, waves
# ===========================================================================
@shot("s13")
def build_s13(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="rain", left_feature="art",
                       cab_style="warm", seed=6)
    hero = make_hero(3.55, lobby["floor_y"] + 0.03, scale=0.78)
    make_umbrella(hero, open_=True)
    # neighbour stands INSIDE the cab: z=5 is above the cab interior (layer 1)
    # and below the sliding doors (layer 10), so he is revealed as they open.
    nb = make_neighbor(6.35, lobby["floor_y"] + 0.08, scale=1.06, zroot=5.0)

    def update(f):
        t = f / FPS
        op = ease(seg(t, 0.22, 0.80))
        lobby["set_door"](op)
        k = ease(seg(t, 0.0, dur))
        set_cam(cam, 5.45 + 0.08 * k, 9.60, 19.2 - 0.75 * k)
        # ---- neighbour: waves hello and chats ----
        wave_w = ease(seg(t, 0.70, 1.00))
        nb_bob = 0.05 * math.sin(2 * math.pi * 0.9 * t)
        place(nb, 6.35, lobby["floor_y"] + 0.08 + nb_bob, flip=False, rot=0.0)
        arm_r = 6.0 + wave_w * (124.0 + 16.0 * math.sin(2 * math.pi * 2.2 * t - 0.3))
        arm_l = -6.0 - 4.0 * wave_w + 4.0 * wave_w * math.sin(2 * math.pi * 1.1 * t + 0.4)
        limb(nb, arm_l=arm_l, arm_r=arm_r, leg_l=0.0, leg_r=0.0,
             head_tilt=4.0 * math.sin(2 * math.pi * 0.9 * t) + 2.0 * wave_w)
        set_brows(nb, deg_l=-4, deg_r=4, raise_l=0.05, raise_r=0.05)
        if blink(t, 1.55, 0.15):
            set_face(nb, "closed", "smile")
        elif t > 0.82:
            set_face(nb, "happy", "talk" if talking(t * 1.15 + 0.3, 2) else "smile")
        else:
            set_face(nb, "normal", "smile")
        # ---- hero: surprise then a warm smile; steps back a touch ----
        back = 0.16 * ease(seg(t, 0.62, 1.00))
        hop = 0.10 * (math.sin(math.pi * seg(t, 0.62, 0.84)) ** 2)
        hx = 3.55 - back
        place(hero, hx, lobby["floor_y"] + 0.03 + hop + 0.02 * math.sin(2 * math.pi * 1.1 * t),
              flip=False, rot=-1.6 * ease(seg(t, 0.60, 0.85)))
        look = ease(seg(t, 0.60, 0.86))
        limb(hero, arm_l=0.0, arm_r=2.0 + 1.5 * math.sin(2 * math.pi * 0.6 * t) - 5.0 * look,
             leg_l=0.0, leg_r=0.0, head_tilt=5.0 * look + 1.5 * math.sin(2 * math.pi * 0.5 * t))
        raise_ = 0.02 + 0.11 * look
        set_brows(hero, deg_l=-5 * look, deg_r=5 * look, raise_l=raise_, raise_r=raise_)
        if t < 0.60:
            if blink(t, 1.9, 0.3):
                set_face(hero, "closed", "neutral")
            else:
                set_face(hero, "normal", "neutral")
        elif t < 1.10:
            set_face(hero, "wide", "o")
        else:
            if blink(t, 1.3, 0.5):
                set_face(hero, "closed", "grin")
            else:
                set_face(hero, "normal", "grin" if (t > 1.75 and talking(t * 0.9, 9)) else "smile")
    update(0)
    return update


# ===========================================================================
# S14 - Neighbour and hero walk into the lift together; doors start closing
# ===========================================================================
@shot("s14")
def build_s14(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="rain", left_feature="art",
                       cab_style="warm", seed=7)
    hero = make_hero(4.25, lobby["floor_y"] + 0.03, scale=0.78)
    nb = make_neighbor(2.15, lobby["floor_y"] + 0.05, scale=1.06, zroot=62.0)

    def update(f):
        t = f / FPS
        s = 2.35 * ease(seg(t, 0.0, 1.86))
        w = 2 * math.pi * (s / 1.22)
        sw = math.sin(w)
        sw_eff = sw * (1.0 - ease(seg(t, 1.84, 2.10)))
        cos_eff = abs(math.cos(w)) * (1.0 - ease(seg(t, 1.84, 2.10)))
        gest_w = ease(seg(t, 1.82, 2.05))
        a = 1.0 - 0.88 * ease(seg(t, 1.72, dur - 0.04))
        lobby["set_door"](a)
        kk = ease(seg(t, 0.0, dur))
        set_cam(cam, 5.52 + 0.18 * kk, 9.60 + 0.04 * math.sin(2 * math.pi * 0.6 * t), 19.2 - 0.70 * kk)
        # ---- neighbour ----
        nx = 2.15 + s
        ny = lobby["floor_y"] + 0.05 + 0.075 * cos_eff + 0.03 * math.sin(2 * math.pi * 1.1 * t) * gest_w
        place(nb, nx, ny, flip=False, rot=0.8 * math.sin(2 * math.pi * 0.8 * t) * gest_w)
        n_arm_l = -16.0 * sw_eff - 8.0 * gest_w + 3.0 * gest_w * math.sin(2 * math.pi * 1.7 * t)
        n_arm_r = 16.0 * sw_eff + gest_w * (30.0 + 6.0 * math.sin(2 * math.pi * 2.0 * t))
        limb(nb, arm_l=n_arm_l, arm_r=n_arm_r, leg_l=25.0 * sw_eff, leg_r=-25.0 * sw_eff,
             head_tilt=3.0 * sw_eff + gest_w * 5.0 * math.sin(2 * math.pi * 1.3 * t))
        set_brows(nb, deg_l=-4, deg_r=4, raise_l=0.05, raise_r=0.05)
        if blink(t, 1.45, 0.2):
            set_face(nb, "closed", "smile")
        else:
            set_face(nb, "happy", "talk" if talking(t * 1.2 + 0.2, 2) else "smile")
        # ---- hero ----
        hx = 4.25 + s
        hy = lobby["floor_y"] + 0.03 + 0.07 * cos_eff + 0.025 * math.sin(2 * math.pi * 1.3 * t) * gest_w
        sw_h = math.sin(w + 0.45) * (1.0 - ease(seg(t, 1.84, 2.10)))
        cos_h = abs(math.cos(w + 0.45)) * (1.0 - ease(seg(t, 1.84, 2.10)))
        place(hero, hx, hy, flip=False, rot=0.7 * math.sin(2 * math.pi * 0.9 * t) * gest_w)
        h_arm_l = -20.0 * sw_h + gest_w * (-6.0 + 2.0 * math.sin(2 * math.pi * 1.5 * t))
        h_arm_r = 9.5 * sw_h + gest_w * 4.0
        limb(hero, arm_l=h_arm_l, arm_r=h_arm_r, leg_l=24.0 * sw_h, leg_r=-24.0 * sw_h,
             head_tilt=2.0 * sw_h + gest_w * (-4.0 + 2.0 * math.sin(2 * math.pi * 1.6 * t)))
        set_brows(hero, deg_l=-4, deg_r=4, raise_l=0.05, raise_r=0.05)
        if blink(t, 1.5, 0.35):
            set_face(hero, "closed", "smile")
        else:
            set_face(hero, "happy", "grin" if talking(t * 1.0 + 0.6, 8) else "smile")
    update(0)
    return update


# ===========================================================================
# S15 - Quick insert: hero alone trudging up the stairs
# ===========================================================================
@shot("s15")
def build_s15(scene, cam, sh):
    dur = sh["frames"] / FPS
    stairs = make_stairs(seed=3)
    hero = make_hero(4.9, 3.1, scale=0.66)

    def update(f):
        t = f / FPS
        u = lerp(0.55, 1.25, seg(t, 0.0, dur))
        x, y, dr = stair_path(u)
        w = 2 * math.pi * (u * 8.44) / 2.6
        sw = math.sin(w) * 0.85
        bob = abs(math.cos(w)) * 0.055
        set_cam(cam, 5.90, 8.90, 19.2 - 0.2 * ease(seg(t, 0.0, dur)))
        place(hero, x, y + 0.06 + bob, flip=False, rot=dr * 5.0)
        limb(hero, arm_l=-15.0 * sw, arm_r=8.0 * sw, leg_l=22.0 * sw, leg_r=-22.0 * sw,
             head_tilt=6.0 + 2.0 * math.sin(w))
        set_brows(hero, deg_l=9, deg_r=-9, raise_l=0.0, raise_r=0.0)
        if blink(t, 0.9, 0.4):
            set_face(hero, "closed", "tired")
        else:
            set_face(hero, "tired", "tired" if int(t * 5.0) % 2 == 0 else "neutral")
    update(0)
    return update


# ===========================================================================
# S16 - Closed lift doors, indicator G: slow push-in with working-lift sparkles
# ===========================================================================
@shot("s16")
def build_s16(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="G", plaque_text="GROUND", time="day", left_feature="art",
                       cab_style="warm", seed=8)
    specs = [(4.22, 12.45, 0.46, 45.0), (6.62, 8.35, 0.34, 45.02), (5.95, 15.60, 0.30, 45.04),
             (3.42, 10.35, 0.26, 45.06), (7.25, 11.20, 0.24, 45.08)]
    sparkles = [make_sparkle(f"s16_sp{i}", x, y, r=r, z=z) for i, (x, y, r, z) in enumerate(specs)]
    windows = [(0.25, 0.95), (0.62, 1.30), (0.98, 1.68), (1.32, 2.02), (1.60, dur - 0.04)]

    def update(f):
        t = f / FPS
        k = ease(seg(t, 0.0, dur))
        set_cam(cam, 5.40, lerp(9.80, 9.62, k), lerp(19.2, 15.7, k))
        lobby["set_door"](0.0)
        for i, grp in enumerate(sparkles):
            w0, w1 = windows[i]
            on = pulse(t, w0, w1, 0.20) > 0.06
            visible(grp, on)
    update(0)
    return update


# ===========================================================================
# S17 - Button panel: every button G..10 lights in sequence; OK flips to ?
# ===========================================================================
@shot("s17")
def build_s17(scene, cam, sh):
    dur = sh["frames"] / FPS
    panel = make_panel(indicator_text="OK", seed=2)
    light_times = {lab: 0.55 + i * 0.25 for i, lab in enumerate(PANEL_LABELS)}
    t_flip = 4.08

    def update(f):
        t = f / FPS
        # keep the camera drifting through the button sequence (no frozen beat)
        k = ease(seg(t, 0.0, 3.90))
        cx_, cy_, sc_ = 5.40, lerp(10.45, 9.85, k), lerp(18.5, 19.8, k)
        k2 = ease(seg(t, 4.02, dur - 0.03))
        cx_ = lerp(cx_, 5.40, k2)
        cy_ = lerp(cy_, 12.35, k2)
        sc_ = lerp(sc_, 17.3, k2)
        set_cam(cam, cx_, cy_, sc_)
        for lab in PANEL_LABELS:
            panel["set_lit"](lab, t >= light_times[lab])
        panel["set_indicator"]("OK" if t < t_flip else "?")
    update(0)
    return update


# ===========================================================================
# S18 - Inside the lift: hero alone with briefcase, thinking; reaches 7 - ding!
# ===========================================================================
@shot("s18")
def build_s18(scene, cam, sh):
    dur = sh["frames"] / FPS
    elev = make_elevator_interior(floor_label="10", seed=6)
    hero = make_hero(4.60, 3.28, scale=0.92)
    ding_start = 2.28

    def update(f):
        t = f / FPS
        if t < 0.78:
            lab = "10"
        elif t < 1.50:
            lab = "9"
        elif t < 2.22:
            lab = "8"
        else:
            lab = "7"
        elev["set_floor"](lab)
        ding_w = seg(t, ding_start, dur)
        elev["set_ding"](t >= ding_start and t < 3.08)
        set_cam(cam, 5.40 + 0.04 * math.sin(2 * math.pi * 0.35 * t),
                9.60 + 0.055 * math.sin(2 * math.pi * 0.8 * t), 19.2 - 0.75 * ease(seg(t, 0.0, dur)))
        think_w = ease(seg(t, 0.10, 0.55)) * (1.0 - ease(seg(t, 2.30, 2.64)))
        step_w = ease(seg(t, 2.68, dur - 0.02))
        hx = 4.60 + 0.26 * step_w
        hy = 3.28 + 0.025 * math.sin(2 * math.pi * 1.1 * t) + 0.05 * pulse(t, 2.28, 2.62, 0.10)
        place(hero, hx, hy, flip=False, rot=1.2 * think_w * math.sin(2 * math.pi * 0.55 * t))
        arm_l = think_w * (140.0 + 4.0 * math.sin(2 * math.pi * 1.15 * t))
        arm_r = 2.0 + 1.2 * math.sin(2 * math.pi * 0.6 * t) - 4.0 * step_w
        limb(hero, arm_l=arm_l, arm_r=arm_r, leg_l=-10.0 * step_w, leg_r=9.0 * step_w,
             head_tilt=-4.0 * think_w + 5.0 * ease(seg(t, 2.45, 2.95)))
        # brows & face
        if t < ding_start:
            set_brows(hero, deg_l=-8 * think_w, deg_r=5 * think_w, raise_l=0.05 + 0.07 * think_w,
                      raise_r=0.05 + 0.02 * think_w)
            if blink(t, 1.7, 0.35) and think_w > 0.6:
                set_face(hero, "closed", "hmm")
            elif t > 1.30 and talking(t * 1.35 + 0.2, 3):
                set_face(hero, "normal", "talk")
            else:
                set_face(hero, "normal", "hmm")
        elif t < 2.62:
            set_brows(hero, deg_l=-4, deg_r=4, raise_l=0.14, raise_r=0.14)
            set_face(hero, "wide", "o")
        else:
            set_brows(hero, deg_l=-3, deg_r=3, raise_l=0.06, raise_r=0.06)
            if blink(t, 1.1, 0.18):
                set_face(hero, "closed", "smile")
            else:
                set_face(hero, "normal", "smile")
    update(0)
    return update


# ===========================================================================
# S19 - 7th-floor lobby: hero steps out and walks off to the STAIRS door
# ===========================================================================
@shot("s19")
def build_s19(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="7", plaque_text="FLOOR 7", time="day", left_feature="stairs",
                       cab_style="warm", seed=9)
    hero = make_hero(6.45, lobby["floor_y"] + 0.03, scale=0.78)

    def update(f):
        t = f / FPS
        a = 0.55 * (1.0 - ease(seg(t, 0.10, 0.84)))
        lobby["set_door"](a)
        k = seg(t, 0.16, 3.16)
        x = lerp(6.45, -1.15, k)
        kk = ease(seg(t, 0.0, dur))
        set_cam(cam, lerp(5.65, 4.82, kk), 9.60, 19.2 - 0.25 * kk)
        place(hero, x, lobby["floor_y"] + 0.03, flip=True)
        if 0.0 < k < 1.0:
            walk(hero, (6.45 - x) / 1.20, amp=0.95, briefcase=True)
        else:
            limb(hero, arm_l=-3, arm_r=2, leg_l=0, leg_r=0, head_tilt=3.0)
        set_brows(hero, deg_l=-3, deg_r=3, raise_l=0.03, raise_r=0.03)
        if blink(t, 1.9, 0.4):
            set_face(hero, "closed", "smile")
        elif t > 1.9:
            set_face(hero, "normal", "smile")
        else:
            set_face(hero, "normal", "neutral")
    update(0)
    return update


# ===========================================================================
# S20 - 10th-floor lobby, rainy window: neighbour and hero arrive chatting
# ===========================================================================
@shot("s20")
def build_s20(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="10", plaque_text="FLOOR 10", time="rain", left_feature="window_rain",
                       cab_style="warm", seed=10)
    hero = make_hero(6.50, lobby["floor_y"] + 0.03, scale=0.78)
    nb = make_neighbor(4.55, lobby["floor_y"] + 0.05, scale=1.04, zroot=62.0)

    def update(f):
        t = f / FPS
        s = 2.30 * ease(seg(t, 0.0, 1.88))
        w = 2 * math.pi * (s / 1.22)
        sw = math.sin(w)
        stop_w = 1.0 - ease(seg(t, 1.84, 2.12))
        sw_eff = sw * stop_w
        cos_eff = abs(math.cos(w)) * stop_w
        gest_w = ease(seg(t, 1.86, 2.12))
        a = 1.0 - 0.90 * ease(seg(t, 1.88, 2.64))
        lobby["set_door"](a)
        kk = ease(seg(t, 0.0, dur))
        # keep the FLOOR 10 plaque fully in frame while the pair walks in
        set_cam(cam, 5.55 + 0.72 * kk, 9.60, 19.2 - 0.45 * kk)
        # hero
        hx = 6.50 + s
        hy = lobby["floor_y"] + 0.03 + 0.07 * cos_eff + 0.025 * math.sin(2 * math.pi * 1.25 * t) * gest_w
        place(hero, hx, hy, flip=False, rot=0.7 * math.sin(2 * math.pi * 0.9 * t) * gest_w)
        sw_h = math.sin(w + 0.4) * stop_w
        h_arm_l = -20.0 * sw_h + gest_w * (-5.0 + 2.0 * math.sin(2 * math.pi * 1.5 * t))
        h_arm_r = 9.5 * sw_h + gest_w * 4.0
        limb(hero, arm_l=h_arm_l, arm_r=h_arm_r, leg_l=24.0 * sw_h, leg_r=-24.0 * sw_h,
             head_tilt=2.0 * sw_h + gest_w * (-4.5 + 2.0 * math.sin(2 * math.pi * 1.5 * t)))
        set_brows(hero, deg_l=-4, deg_r=4, raise_l=0.06, raise_r=0.06)
        if blink(t, 1.45, 0.3):
            set_face(hero, "closed", "smile")
        else:
            set_face(hero, "happy", "grin" if (talking(t * 1.0 + 0.6, 8) and t > 0.8) else "smile")
        # neighbour
        nx = 4.55 + s
        ny = lobby["floor_y"] + 0.05 + 0.075 * cos_eff + 0.03 * math.sin(2 * math.pi * 1.1 * t) * gest_w
        place(nb, nx, ny, flip=False, rot=0.8 * math.sin(2 * math.pi * 0.8 * t) * gest_w)
        n_arm_l = -16.0 * sw_eff - 8.0 * gest_w + 3.0 * gest_w * math.sin(2 * math.pi * 1.7 * t)
        n_arm_r = 16.0 * sw_eff + gest_w * (28.0 + 6.0 * math.sin(2 * math.pi * 1.9 * t))
        limb(nb, arm_l=n_arm_l, arm_r=n_arm_r, leg_l=25.0 * sw_eff, leg_r=-25.0 * sw_eff,
             head_tilt=3.0 * sw_eff + gest_w * 4.0 * math.sin(2 * math.pi * 1.25 * t))
        set_brows(nb, deg_l=-4, deg_r=4, raise_l=0.05, raise_r=0.05)
        if blink(t, 1.5, 0.2):
            set_face(nb, "closed", "smile")
        else:
            set_face(nb, "happy", "talk" if (talking(t * 1.2 + 0.25, 2) and t > 0.45) else "smile")
    update(0)
    return update


# ===========================================================================
# S21 - 10th-floor lobby: hero alone before the closed lift, thinking hard
# ===========================================================================
@shot("s21")
def build_s21(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="10", plaque_text="FLOOR 10", time="rain", left_feature="window_rain",
                       cab_style="warm", seed=11)
    hero = make_hero(5.38, lobby["floor_y"] + 0.03, scale=0.92)
    t_aha = 2.02

    def update(f):
        t = f / FPS
        lobby["set_door"](0.0)
        k = ease(seg(t, 0.0, dur))
        set_cam(cam, 5.40, 9.60 - 0.25 * k, 19.2 - 4.2 * k)
        think_w = 1.0 - ease(seg(t, t_aha, t_aha + 0.28))
        bob = 0.03 * math.sin(2 * math.pi * 0.7 * t) * think_w + 0.05 * pulse(t, t_aha, t_aha + 0.32, 0.08)
        place(hero, 5.38, lobby["floor_y"] + 0.03 + bob, flip=False,
              rot=1.2 * think_w * math.sin(2 * math.pi * 0.5 * t))
        arm_l = think_w * (138.0 + 4.0 * math.sin(2 * math.pi * 1.25 * t))
        arm_r = 2.0 + 1.3 * math.sin(2 * math.pi * 0.6 * t)
        limb(hero, arm_l=arm_l, arm_r=arm_r, leg_l=0.0, leg_r=0.0,
             head_tilt=think_w * (-5.0 + 2.5 * math.sin(2 * math.pi * 0.6 * t)))
        if t < t_aha:
            set_brows(hero, deg_l=-8, deg_r=5, raise_l=0.15, raise_r=0.09)
            if 1.50 < t < 1.60:
                set_face(hero, "closed", "hmm")
            else:
                set_face(hero, "normal", "hmm")
        else:
            set_brows(hero, deg_l=-4, deg_r=4, raise_l=0.16, raise_r=0.16)
            set_face(hero, "wide", "o")
    update(0)
    return update


# ===========================================================================
# S22 - Close-up: hero grins, raises a finger with a wink - Aha! No cheating!
# ===========================================================================
@shot("s22")
def build_s22(scene, cam, sh):
    dur = sh["frames"] / FPS
    lobby = make_lobby(floor_label="10", plaque_text="FLOOR 10", time="day", left_feature="art",
                       cab_style="warm", seed=12)
    hero = make_hero(5.15, lobby["floor_y"] + 0.02, scale=1.70, with_briefcase=False)
    make_finger(hero, side="R")
    sparks = [make_sparkle("s22_sp0", 8.30, 12.93, r=0.44, z=66.0),
              make_sparkle("s22_sp1", 9.10, 13.55, r=0.22, z=66.02),
              make_sparkle("s22_sp2", 7.42, 13.48, r=0.18, z=66.04),
              make_sparkle("s22_sp3", 2.92, 12.55, r=0.17, z=66.06)]
    for grp in sparks:
        visible(grp, False)

    def update(f):
        t = f / FPS
        k = ease(seg(t, 0.0, dur))
        set_cam(cam, 5.40, lerp(9.55, 9.35, k), lerp(11.75, 11.05, k))
        raise_w = ease(seg(t, 0.0, 0.32))
        shake_w = ease(seg(t, 0.62, 0.82)) * (1.0 - ease(seg(t, 1.32, 1.58)))
        arm_r = (lerp(64.0, 148.0, raise_w) + 3.0 * math.sin(2 * math.pi * 1.4 * t)
                 + 5.5 * math.sin(2 * math.pi * 4.0 * t) * shake_w)
        arm_l = -10.0 + 3.0 * math.sin(2 * math.pi * 1.4 * t)
        bounce = 0.045 * abs(math.sin(2 * math.pi * 1.4 * t)) * (0.4 + 0.6 * raise_w)
        place(hero, 5.15, lobby["floor_y"] + 0.02 + bounce, flip=False,
              rot=1.2 * shake_w * math.sin(2 * math.pi * 2.0 * t))
        limb(hero, arm_l=arm_l, arm_r=arm_r, leg_l=0.0, leg_r=0.0,
             head_tilt=4.0 + 2.2 * math.sin(2 * math.pi * 0.9 * t + 0.3))
        set_brows(hero, deg_l=-7, deg_r=7, raise_l=0.11, raise_r=0.11)
        if 0.28 <= t < 0.98:
            wink_eyes(hero, closed_left=True)
            set_face(hero, None, "grin")
        elif 0.98 <= t < 1.11:
            if t < 1.04:
                set_face(hero, "closed", "grin")
            else:
                set_face(hero, "normal", "grin")
        elif t < 0.28:
            set_face(hero, "happy", "grin")
        elif t >= 1.40 and blink(t, 0.75, 0.42):
            set_face(hero, "closed", "grin")
        else:
            set_face(hero, "happy", "grin")
        for grp in sparks:
            visible(grp, t >= 0.27)
    update(0)
    return update


# ---------------------------------------------------------------------------
# Registry / entry points
# ---------------------------------------------------------------------------
def build_shot(shot_id, scene, cam):
    """Instantiate the set + characters for one shot; returns update(f)."""
    if shot_id not in BUILDERS:
        raise KeyError(f"unknown shot {shot_id}")
    return BUILDERS[shot_id](scene, cam, SHOT_BY_ID[shot_id])

