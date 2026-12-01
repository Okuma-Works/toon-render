"""toon-03-sheffield: "The dentist who borrowed his best idea from painters" (~56 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-03-sheffield/story.md. Sources: sources/toon-03-sheffield.md.
Voice: reels/toon-03-sheffield/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Dr. Sheffield, his son Lucius, the Paris painter) and new sets (the surgery, the Paris studio, the factory
street, the stage). Light colour: saffron.

Usage (from toon-render/toon):  python -P scenes/toon_03_sheffield.py [stills|video]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402
import kit  # noqa: E402
import sfx  # noqa: E402
from cta import CTACard  # noqa: E402
from kit import Part, catmull, ellipse, hexrgb, normals  # noqa: E402
from render import FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose, ease, pulse, spring  # noqa: E402

kit.set_ink(brand.INK, brand.FINE)
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-03-sheffield"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
STEEL_L = brand.STEEL_L
LIGHT = brand.LIGHTS["saffron"]                                   # this story's one light colour
LIGHT_D = hexrgb("#b8822a")
SKIN, SKIN_D, SKIN_L = hexrgb("#ec9479"), hexrgb("#9a5470"), hexrgb("#f4a98c")
SKIN2, SKIN2_D = hexrgb("#d9a384"), hexrgb("#7f4d68")
LILAC = hexrgb("#dcd8ee")
VIOLET = hexrgb("#23307e")
WALL, WALL_D = hexrgb("#1a1e2e"), hexrgb("#11141f")
SKY = hexrgb("#10142a")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
HAIR = hexrgb("#1f1730")
COAT, COAT_D = hexrgb("#1c2a6e"), hexrgb("#121a47")
MOUTH = hexrgb("#d9576a")


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube_poly(center, widths):
    """Polygon around a centreline with a width per point (sleeves, limbs)."""
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def fingers(p, x0, y0, n, length, thick, lit=True, angle=0.0, spread=0.0, skin=None):
    """Padded fingers with knuckle creases and a short dark nail that stops at the tip."""
    tone, tone_d = skin or ((SKIN, SKIN_D) if lit else (SKIN_D, hexrgb("#7a3f5e")))
    for i in range(n):
        a = angle + spread * (i - (n - 1) / 2)
        L = length * (0.86 + 0.14 * math.sin(i * 1.7 + 1))
        y = y0 + i * thick * 0.92
        ca, sa = math.cos(a), math.sin(a)
        c = [(x0, y), (x0 + L * 0.5 * ca, y + L * 0.5 * sa), (x0 + L * ca, y + L * sa)]
        p.reseed(int(1000 + i * 7 + x0))
        p.shape(tube_poly(c, [thick, thick * 1.02, thick * 0.86]), tone, w=3.2)
        p.fill(tube_poly(c[1:], [thick * 0.4, thick * 0.3]), tone_d, jitter=0.3, alpha=160)
        for kx in (0.38, 0.68):
            cx, cy = x0 + L * kx * ca, y + L * kx * sa
            p.ink([(cx - 3 * sa, cy - 3 + 2 * ca), (cx + 2, cy + 2)], w=2.2, color=FINE)
        nx, ny = x0 + L * 0.9 * ca, y + L * 0.9 * sa
        p.fill(ellipse(nx, ny - thick * 0.12, thick * 0.17, thick * 0.12, 10, rot=a), FINE, jitter=0, alpha=230)


# ══ FACES (shared eye and mouth drawing, three different caricatures) ════════════════════════

def eyes(p, seed, expr, cy, sep, rx=24, ry=13, lid_tone=SKIN, lid_tone_d=SKIN_D, brow_col=INK, brow_w=9):
    """expr: neutral | blink | smug | shock | anger"""
    for sx in (-1, 1):
        p.reseed(seed + (sx > 0))
        cx = sx * sep
        p.ink([(cx - 26, cy + 26), (cx, cy + 32), (cx + 26, cy + 24)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 26, cy), (cx, cy + 8), (cx + 26, cy)], w=6.5)
        else:
            r_y, r_x = (ry + 12, rx + 6) if expr == "shock" else ((ry - 4, rx) if expr == "smug" else (ry, rx))
            p.shape(ellipse(cx, cy, r_x, r_y, 16), LILAC, w=3)
            pr = 3 if expr == "shock" else (5 if expr == "anger" else 6.5)
            p.fill(ellipse(cx + (6 if expr == "smug" else 0), cy + 1, pr, pr, 10), INK, jitter=0)
            if expr != "shock":
                drop = 5 if expr in ("smug", "anger") else 0
                p.fill([(cx - r_x - 5, cy - r_y - 20), (cx + r_x + 5, cy - r_y - 20), (cx + r_x + 5, cy - r_y + 5 + drop),
                        (cx - r_x - 5, cy - r_y + 5 + drop)], lid_tone if sx < 0 else lid_tone_d, jitter=0.4)
            p.ink([(cx - r_x - 4, cy - r_y + 5 + (5 if expr in ("smug", "anger") else 0)), (cx, cy - r_y + 9),
                   (cx + r_x + 4, cy - r_y + 4 + (5 if expr in ("smug", "anger") else 0))], w=6.5)
        inner, outer, mid = -48, -50, -58
        if expr == "anger":
            inner, outer, mid = -30, -66, -46
        elif expr == "shock":
            inner, outer, mid = -74, -76, -84
        elif expr == "smug" and sx > 0:
            inner, outer, mid = -56, -52, -66
        p.ink([(cx - sx * 34, cy + inner), (cx, cy + mid), (cx + sx * 36, cy + outer)], w=brow_w, color=brow_col,
              taper=(0.15, 0.5))


def mouth(p, seed, expr, cy, w=40, jaw_px=0.0, teeth=True):
    """neutral: closed line; smug: curl; shock: wide open (rim, interior, tongue, teeth); anger: gritted teeth."""
    p.reseed(seed)
    if expr in ("neutral", "blink"):
        p.ink([(-w, cy), (0, cy + 6), (w, cy - 2)], w=5)
    elif expr == "smug":
        p.ink([(-w, cy - 4), (-w * 0.3, cy + 8), (w * 0.6, cy + 6), (w * 1.1, cy - 18)], w=5.5)
        p.ink([(w * 1.1, cy - 18), (w * 1.18, cy - 26)], w=3.5)
    else:
        if expr == "shock":
            m = [(-w, cy - 6), (0, cy - 12), (w, cy - 6), (w * 0.8, cy + 24 + jaw_px * 0.6), (0, cy + 40 + jaw_px),
                 (-w * 0.8, cy + 24 + jaw_px * 0.6)]
        else:
            m = [(-w, cy - 8), (0, cy - 12), (w, cy - 8), (w * 0.9, cy + 14), (0, cy + 20), (-w * 0.9, cy + 14)]
        p.mask("mouth", m, jitter=0.3)
        p.fill(m, FINE, jitter=0)
        if expr == "shock":
            p.fill(ellipse(0, cy + 26 + jaw_px, w * 0.55, 13, 12), MOUTH, clip="mouth", jitter=0)
        for x in np.linspace(-w * 0.8, w * 0.8, 6)[:-1]:
            p.fill([(x + 2, cy - 11), (x + w * 0.31, cy - 11), (x + w * 0.31, cy + (4 if expr == "shock" else 8)),
                    (x + 2, cy + (4 if expr == "shock" else 8))], PALE, clip="mouth", jitter=0.2)
        if expr == "anger":
            p.ink([(-w * 0.9, cy + 4), (0, cy + 6), (w * 0.9, cy + 4)], w=2.5, color=FINE)
        p.ink(m + [m[0]], w=5, taper=(0.1, 0.1))


# ══ CAST 1: Dr. Washington Sheffield (round bald dome, white mutton-chop whiskers, spectacles, big nose) ═════

def sheff_head(expr="neutral", seed=611):
    p = Part(640, 820, 320, 760, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "smug": 0.15}.get(expr, 0.0)
    face = [(-60, -668), (-150, -640), (-215, -560), (-238, -440), (-232, -320), (-218, -200), (-190, -110), (-120, -42),
            (0, -8 + jaw * 30), (120, -42), (190, -110), (220, -200), (234, -320), (240, -440), (216, -560), (150, -640),
            (60, -668)]
    for sx in (-1, 1):                                              # ears under the whiskers
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 240, -380, 30, 56, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(70, -700), (260, -700), (260, 60), (-30, 60), (50, -330)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-170, -600), (-90, -640), (-60, -560), (-140, -500)], SKIN_L, clip="face", jitter=0.8)
    p.sparkle(-110, -590, 14)                                       # a glint on the bald dome
    # white whiskers from the temples round the jaw, with barbed ink edges and ticks
    p.reseed(seed + 5)
    for sx in (-1, 1):
        chop = [(sx * 205, -470), (sx * 250, -430), (sx * 262, -300), (sx * 240, -170), (sx * 190, -70), (sx * 120, -30),
                (sx * 150, -110), (sx * 170, -190), (sx * 165, -300), (sx * 175, -400)]
        p.fill(chop, PALE if sx < 0 else PALE_D, jitter=1.6)
        p.ticks(chop, n=16, length=(6, 12), w=1.8, angle=1.5, color=FINE, alpha=170)
        p.ink([(sx * 250, -430), (sx * 262, -300), (sx * 240, -170), (sx * 190, -70)], w=4)
    p.fill([(-120, -34), (0, 6 + jaw * 30), (120, -34), (60, -60), (0, -50), (-60, -60)], PALE, jitter=1.2)
    # spectacles: two round rims with a glint, perched on a big round nose
    eyes(p, seed + 10, expr, -430, 78, rx=26, ry=15)
    for sx in (-1, 1):
        p.reseed(seed + 14 + (sx > 0))
        p.ink(ellipse(sx * 78, -430, 50, 46, 22) + [ellipse(sx * 78, -430, 50, 46, 22)[0]], w=4, color=LIGHT_D, taper=(0.05, 0.05))
    p.ink([(-28, -438), (0, -450), (28, -438)], w=4, color=LIGHT_D)
    p.sparkle(-108, -454, 11)
    p.reseed(seed + 20)
    nose = [(-30, -420), (30, -420), (60, -330), (68, -270), (40, -226), (0, -216), (-40, -226), (-70, -270), (-60, -330)]
    p.mask("nose", nose)
    p.fill(nose, SKIN, jitter=0)
    p.fill([(10, -430), (90, -430), (90, -200), (6, -218)], SKIN_D, clip="nose", jitter=0.5)
    p.fill(ellipse(-28, -300, 20, 24, 10), SKIN_L, clip="nose", jitter=0.4, alpha=200)
    p.ink([(-60, -300), (-70, -268), (-40, -226), (0, -216), (40, -226), (68, -270)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 22, -234, 9, 5, 8), INK, jitter=0)
    mouth(p, seed + 30, expr, -140, w=44, jaw_px=jaw * 30)
    # white moustache over the lip
    p.reseed(seed + 40)
    for sx in (-1, 1):
        st = [(0, -204), (sx * 60, -214), (sx * 120, -190), (sx * 150, -160), (sx * 100, -170), (sx * 50, -166), (0, -178)]
        p.fill(st, PALE if sx < 0 else PALE_D, jitter=1.4)
        p.ink([(0, -178), (sx * 50, -166), (sx * 100, -170), (sx * 150, -160)], w=3.5)
        for k in range(5):
            p.ink([(sx * (14 + k * 24), -196 + k * 4), (sx * (20 + k * 24), -176 + k * 3)], w=2.2, color=FINE, alpha=190)
    p.reseed(seed + 50)
    p.ticks(ellipse(-130, -240, 36, 36, 12), n=8, length=(3, 6), w=1.7, color=FINE, alpha=140)
    p.outline(face, w=5.2, gaps=3)
    return p.done()


def coat_body(seed, big=1.0, coat=COAT, coat_d=COAT_D, collar=PALE, neckw=50, pattern=None):
    """Torso: coat with lapels, white shirt front, waistcoat, collar. Pivot = neck."""
    p = Part(760, 960, 380, 80, seed=seed, pivot=(0, 0))
    k = big
    p.shape([(-neckw, -30), (neckw, -30), (neckw + 8, 50), (-neckw - 8, 50)], SKIN_D, w=4)
    body = [(-60, 14), (-190 * k, 70), (-255 * k, 170), (-285 * k, 880), (285 * k, 880), (255 * k, 170), (190 * k, 70), (60, 14)]
    p.mask("coat", body)
    p.fill(body, coat, jitter=0)
    p.fill([(70, -10), (330, -10), (330, 900), (20, 900), (110, 340)], coat_d, clip="coat", jitter=1.0)
    vest = [(-70, 30), (70, 30), (84 * k, 880), (-84 * k, 880)]
    p.mask("vest", vest)
    p.fill(vest, PALE, clip="coat", jitter=0.6)
    p.fill([(10, 30), (90, 30), (90, 900), (0, 900)], PALE_D, clip="vest", jitter=0.5)
    if pattern == "plaid":
        for xx in range(-60, 100, 26):
            p.ink([(xx, 60), (xx + 3, 860)], w=2.4, color=FINE, alpha=150)
        for yy in range(120, 860, 44):
            p.ink([(-80, yy), (80, yy + 2)], w=2.4, color=FINE, alpha=150)
    p.outline(vest, w=4)
    p.outline(body, w=5, gaps=3)
    p.ink([(-60, 20), (-30, 300), (-18, 380)], w=4.5)                       # lapels
    p.ink([(60, 20), (30, 300), (18, 380)], w=4.5)
    for yy in (430, 560, 690):                                              # buttons with a glint
        p.shape(ellipse(0, yy, 11, 11, 10), LIGHT, w=2.5)
    p.shape([(-62, -20), (-50, 40), (0, 54), (50, 40), (62, -20), (36, -34), (-36, -34)], collar, w=4)     # collar
    p.shape([(-18, 56), (18, 56), (22, 100), (-22, 100)], BLUE, w=3)                                      # cravat knot
    return p.done()


def arm(seed, prop=None, sleeve=COAT, sleeve_d=COAT_D, skin=None):
    """A lit arm reaching forward holding `prop` (tube | brush | jar | palette | None). Pivot = shoulder."""
    p = Part(660, 600, 150, 160, seed=seed, pivot=(0, 0))
    sk = skin or (SKIN, SKIN_D)
    p.shape(tube_poly([(0, 0), (90, 120), (200, 170), (330, 160)], [110, 100, 90, 80]), sleeve, w=4.5)
    p.fill(tube_poly([(150, 150), (330, 164)], [36, 30]), sleeve_d, jitter=0.5)
    p.shape([(300, 140), (350, 134), (360, 192), (318, 202)], PALE, w=3.5)                                    # cuff
    p.shape([(340, 124), (392, 118), (408, 198), (350, 208)], sk[0], w=4)
    if prop == "tube":
        p.shape([(330, 70), (350, 62), (360, 84), (352, 100)], PALE_D, w=3)
        p.shape([(380, 62), (400, 60), (580, 90), (580, 134), (400, 140), (380, 110)], STEEL_L, w=4)                 # tube body
        p.fill([(480, 72), (540, 82), (540, 128), (480, 134)], LIGHT, jitter=0.3)
        p.fill([(500, 80), (524, 84), (524, 126), (500, 128)], BLUE, jitter=0.3)
        p.shape([(570, 86), (606, 90), (606, 130), (570, 130)], PALE_D, w=3)
        p.ticks([(572, 90), (604, 92), (604, 128), (572, 128)], n=5, length=(8, 14), w=1.8, angle=1.57, color=FINE)
        p.sparkle(414, 76, 12)
    elif prop == "brush":
        p.shape([(380, 140), (630, 150), (632, 168), (382, 164)], PALE, w=3.5)
        p.shape([(600, 128), (660, 134), (660, 154), (600, 150)], BLUE, w=3)
        p.ticks([(604, 128), (656, 134), (656, 152), (604, 150)], n=10, length=(5, 10), w=1.6, angle=-1.5, color=PALE)
    elif prop == "jar":
        p.shape([(380, 60), (520, 56), (526, 200), (378, 206)], PALE_D, w=4)
        p.fill([(392, 90), (512, 88), (516, 192), (388, 196)], PALE, jitter=0.6)
        p.shape([(374, 30), (528, 28), (528, 62), (374, 64)], LIGHT, w=4)
        p.sparkle(396, 46, 11)
    elif prop == "palette":
        p.shape(ellipse(480, 120, 120, 80, 20, rot=-0.3), WOOD, w=4.5)
        for k, col in enumerate((BLUE, LIGHT, PALE, BLUE_L, LIGHT_D)):
            p.fill(ellipse(400 + k * 42, 100 - 18 * math.sin(k * 1.4), 18, 14, 10), col, jitter=0.5)
        p.sparkle(410, 92, 9)
    fingers(p, 352, 120, 4, 74, 22, lit=True, skin=sk)
    return p.done()


# ══ CAST 2: Lucius Sheffield (young, long face, swept dark hair, thin moustache, big ears, cap) ══════════════

def luc_head(expr="neutral", seed=711):
    p = Part(620, 820, 310, 760, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "smug": 0.2}.get(expr, 0.0)
    face = [(-110, -650), (-150, -580), (-160, -460), (-150, -340), (-130, -220), (-100, -110), (-60, -40), (0, -4 + jaw * 34),
            (60, -40), (100, -110), (130, -220), (150, -340), (160, -460), (150, -580), (110, -650), (0, -676)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 164, -400, 40, 66, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)         # big ears
        p.ink([(sx * 164, -440), (sx * 172, -400), (sx * 160, -360)], w=2.6, color=FINE)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(50, -700), (230, -700), (230, 60), (-20, 60), (30, -320)], SKIN2_D, clip="face", jitter=1.2)
    p.fill([(-130, -560), (-70, -600), (-50, -500), (-110, -460)], SKIN_L, clip="face", jitter=0.8)
    # swept-over dark hair with a big quiff, and a flat cap pushed back
    p.reseed(seed + 6)
    hair = [(-170, -520), (-150, -640), (-70, -716), (50, -730), (150, -690), (180, -600), (150, -520), (120, -560), (30, -600),
            (-60, -570), (-120, -520)]
    p.fill(hair, HAIR, jitter=1.4)
    for k in range(7):
        p.ink([(-120 + k * 40, -700 + abs(k - 3) * 8), (-90 + k * 40, -620), (-70 + k * 36, -580)], w=2.6, color=BLUE_L, alpha=150)
    cap = [(-120, -690), (-60, -742), (60, -756), (150, -722), (170, -680), (60, -700), (-60, -690)]
    p.shape(cap, BLUE_D, w=4.5)
    p.ink([(-60, -700), (40, -716), (140, -696)], w=3, color=BLUE, alpha=180)
    p.fill([(150, -690), (230, -660), (196, -648), (140, -670)], COAT_D, jitter=0.8)
    p.ink([(150, -690), (230, -660), (196, -648)], w=4)
    eyes(p, seed + 10, expr, -440, 56, rx=28, ry=16, lid_tone=SKIN2, lid_tone_d=SKIN2_D, brow_col=HAIR)
    p.reseed(seed + 20)
    nose = [(-12, -430), (14, -430), (34, -310), (50, -260), (34, -232), (0, -228), (-34, -244), (-24, -310)]
    p.mask("nose", nose)
    p.fill(nose, SKIN2, jitter=0)
    p.fill([(14, -440), (80, -440), (80, -220), (10, -230)], SKIN2_D, clip="nose", jitter=0.5)
    p.ink([(-24, -310), (-34, -246), (0, -228), (34, -232), (50, -262)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 14 + 6, -238, 6, 4, 8), INK, jitter=0)
    mouth(p, seed + 30, expr, -150, w=40, jaw_px=jaw * 34)
    p.reseed(seed + 40)                                                                    # thin moustache
    for sx in (-1, 1):
        p.fill([(0, -186), (sx * 44, -194), (sx * 90, -178), (sx * 96, -190), (sx * 50, -170), (0, -176)], HAIR, jitter=1.2)
    p.ink([(-50, -90 + jaw * 30), (0, -80 + jaw * 30), (50, -92 + jaw * 30)], w=3.2, color=FINE)
    p.reseed(seed + 50)
    p.dots(ellipse(-90, -280, 26, 26, 10), n=7, r=(1.5, 2.6), color=SKIN2_D)               # freckles
    p.outline(face, w=5.2, gaps=3)
    return p.done()


# ══ CAST 3: the Paris painter (huge beard, beret, paint-spattered smock) ═════════════════════════════════════

def pnt_head(expr="neutral", seed=811):
    p = Part(680, 860, 340, 780, seed=seed, pivot=(0, -30))
    jaw = {"shock": 0.8, "smug": 0.1}.get(expr, 0.0)
    face = [(-110, -640), (-190, -590), (-232, -490), (-236, -370), (-210, -250), (-150, -160), (-80, -110), (0, -100),
            (80, -110), (150, -160), (210, -250), (236, -370), (232, -490), (190, -590), (110, -640), (0, -660)]
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -700), (260, -700), (260, 60), (-30, 60), (20, -320)], SKIN_D, clip="face", jitter=1.2)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 236, -390, 26, 44, 14), SKIN if sx < 0 else SKIN_D, w=4)
    # beard: a great dark cloud with ticks, hiding the jaw, mouth cut into it
    p.reseed(seed + 5)
    beard = [(-232, -380), (-250, -240), (-230, -80), (-150, 30 + jaw * 20), (-60, 70 + jaw * 30), (0, 80 + jaw * 36),
             (60, 70 + jaw * 30), (150, 30 + jaw * 20), (230, -80), (250, -240), (232, -380), (170, -300), (110, -230),
             (0, -210), (-110, -230), (-170, -300)]
    p.fill(beard, hexrgb("#2b2540"), jitter=2.0)
    p.fill([(60, -300), (250, -300), (250, 80), (0, 80)], hexrgb("#1a1428"), jitter=1.6)
    p.ticks(beard, n=40, length=(8, 16), w=2.0, angle=1.5, color=BLUE_L, alpha=140)
    p.ink([(-232, -380), (-250, -240), (-230, -80), (-150, 30), (-60, 70), (0, 80), (60, 70), (150, 30), (230, -80), (250, -240),
           (232, -380)], w=5)
    eyes(p, seed + 10, expr, -430, 64, rx=24, ry=14, brow_col=hexrgb("#2b2540"), brow_w=13)
    p.reseed(seed + 20)
    nose = [(-20, -420), (20, -420), (50, -320), (60, -266), (30, -236), (0, -230), (-40, -246), (-34, -320)]
    p.mask("nose", nose)
    p.fill(nose, SKIN, jitter=0)
    p.fill([(14, -430), (80, -430), (80, -220), (8, -232)], SKIN_D, clip="nose", jitter=0.5)
    p.fill(ellipse(-12, -320, 16, 20, 10), hexrgb("#d9576a"), clip="nose", jitter=0.4, alpha=110)
    p.ink([(-34, -320), (-40, -248), (0, -230), (30, -238), (60, -268)], w=4.5)
    if expr in ("shock", "anger"):
        mouth(p, seed + 30, expr, -150, w=44, jaw_px=jaw * 30)
    else:
        p.ink([(-44, -150), (0, -142), (46, -154)], w=5, color=hexrgb("#d9576a"))
        p.ink([(-44, -158), (0, -150), (46, -162)], w=3.5)
    # beret with a stalk, pushed to one side
    p.reseed(seed + 60)
    beret = [(-250, -590), (-190, -690), (-60, -740), (120, -750), (230, -716), (270, -660), (170, -620), (0, -600), (-120, -604)]
    p.shape(beret, BLUE_D, w=4.8)
    p.shape([(-6, -748), (34, -758), (40, -722), (0, -716)], BLUE, w=3.5)
    p.ticks(beret, n=18, length=(6, 12), w=1.8, angle=0.4, color=FINE, alpha=170)
    p.sparkle(-120, -712, 11)
    p.outline(face, w=5.2, gaps=3)
    return p.done()


def smock_body(seed=831):
    """The painter's broad torso: a loose off-white smock with daubs of paint, a scarf at the neck."""
    p = Part(820, 940, 410, 80, seed=seed, pivot=(0, 0))
    p.shape([(-60, -30), (60, -30), (66, 50), (-66, 50)], SKIN_D, w=4)
    body = [(-70, 20), (-230, 80), (-320, 190), (-350, 900), (350, 900), (320, 190), (230, 80), (70, 20)]
    p.mask("s", body)
    p.fill(body, PALE_D, jitter=0)
    p.fill([(80, -10), (380, -10), (380, 920), (10, 920), (110, 360)], hexrgb("#6b7080"), clip="s", jitter=1.2)
    for k, (x, y, col) in enumerate(((-180, 330, BLUE), (120, 480, LIGHT), (-60, 640, BLUE_L), (210, 300, LIGHT_D), (-240, 560, LIGHT))):
        p.reseed(seed + k)
        p.fill(ellipse(x, y, 34 + 6 * k % 3, 26, 10, lump=0.2, rng=p.rng), col, clip="s", jitter=1.2)
    for k, yy in enumerate((250, 400, 560, 720)):
        p.ink([(-300, yy), (-150, yy + 10), (0, yy + 4), (170, yy + 12), (320, yy + 2)], w=2.5, color=FINE, alpha=150)
    p.outline(body, w=5.2, gaps=3)
    p.shape([(-120, 10), (120, 10), (150, 70), (0, 110), (-150, 70)], LIGHT, w=4)                      # scarf in the light colour
    p.dash_row([(-110, 40), (0, 62), (110, 40)], spacing=14, length=6, w=2.5, color=FINE, angle=1.3)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════════════════════

def surgery_back(seed=901):
    """Dr. Sheffield's surgery at night: dark wall, moon window, cabinet of glass jars, a frame, a dentist's chair, a lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1580, 90):                                            # wallpaper dashes
        p.dash_row([(x, 60), (x + 30, 1500)], spacing=60, length=10, w=2.2, color=FINE, angle=1.57)
    p.shape([(1010, 120), (1440, 120), (1440, 780), (1010, 780)], BLUE_D, w=5)                                  # window
    p.fill([(1030, 140), (1420, 140), (1420, 760), (1030, 760)], SKY, jitter=0.3)
    p.shape(ellipse(1310, 290, 52, 52, 26), PALE, w=3)
    p.ink([(1225, 140), (1225, 760)], w=6)
    p.ink([(1030, 450), (1420, 450)], w=6)
    p.shape([(-420, 60), (200, 60), (200, 420), (-420, 420)], WOOD_D, w=5)                                  # a framed diploma (no text)
    p.fill([(-390, 90), (170, 90), (170, 390), (-390, 390)], hexrgb("#2d3250"), jitter=0.5)
    for yy in (160, 230, 300):
        p.ink([(-340, yy), (-100, yy + 3), (120, yy)], w=4, color=BLUE_L, alpha=150)
    p.sparkle(-370, 110, 14)
    for row, y in enumerate((760, 1020)):                                      # cabinet shelves of jars
        p.reseed(seed + row)
        p.shape([(-480, y), (400, y), (400, y + 30), (-480, y + 30)], WOOD, w=4)
        x = -460
        while x < 360:
            h = 90 + p.rng.random() * 60
            w = 64 + p.rng.random() * 26
            p.shape([(x, y - h), (x + w, y - h), (x + w + 4, y), (x - 4, y)], PALE_D, w=3)
            p.fill([(x + 6, y - h * 0.62), (x + w - 6, y - h * 0.62), (x + w, y - 4), (x, y - 4)], PALE, jitter=0.4)
            p.fill([(x - 2, y - h - 18), (x + w + 2, y - h - 18), (x + w + 2, y - h), (x - 2, y - h)], LIGHT, jitter=0.3)
            x += w + 18 + p.rng.random() * 22
    p.shape([(480, 1180), (600, 1180), (640, 1240), (440, 1240)], BLUE_D, w=5)                                  # dentist's chair, right
    p.shape([(780, 900), (900, 900), (940, 1300), (700, 1300)], BLUE, w=5)
    p.shape([(700, 1300), (940, 1300), (940, 1360), (700, 1360)], BLUE_D, w=5)
    p.shape(ellipse(840, 860, 70, 56, 16), BLUE, w=4.5)
    p.ink([(940, 1260), (1060, 1480)], w=10, color=PALE_D)
    p.reseed(seed + 9)
    p.fill(ellipse(240, 160, 330, 260, 30), LIGHT, jitter=0, alpha=40)
    p.ink([(500, -120), (500, 70)], w=4)
    p.shape([(450, 70), (550, 70), (580, 150), (420, 150)], BLUE_D, w=4)
    p.shape(ellipse(500, 170, 30, 26, 14), LIGHT, w=3)
    p.sparkle(492, 162, 18)
    return p.done()


def bench(seed=921, light=LIGHT):
    """A work bench front layer (wood boards) with a light edge."""
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=26, length=(6, 14), w=1.6, angle=0.02,
                color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], light, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], VIOLET, jitter=0.5, alpha=170)
    return p.done()


def atelier_back(seed=941):
    """A Paris artists' studio at night: skylight on the roofs, canvases against the wall, a lamp, floor boards."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#181b2c"), jitter=0, smooth=False)
    p.fill([(700, -140), (1620, -140), (1620, 1600), (380, 1600)], WALL_D, clip="wall", jitter=1.0)
    sk = [(-60, -80), (700, -80), (900, 700), (-160, 700)]                                                      # a big slanted skylight
    p.shape([(-90, -100), (720, -100), (930, 720), (-190, 720)], BLUE_D, w=6)
    p.fill(sk, SKY, jitter=0.3)
    p.shape(ellipse(520, 150, 60, 60, 26), PALE, w=3)
    for k, (x, hgt) in enumerate(((-100, 180), (60, 250), (230, 150), (400, 220), (560, 160), (700, 260))):          # rooftops and chimney pots
        p.reseed(seed + k)
        p.shape([(x, 560), (x + 110, 560), (x + 110, 700 - hgt * 0.2 - 60 + 120), (x, 700 - hgt * 0.2 - 60 + 120)], WALL_D, w=3)
        p.shape([(x + 20, 500), (x + 56, 500), (x + 56, 566), (x + 20, 566)], WALL, w=3)
    p.ink([(-90, 360), (840, 360)], w=6)
    p.ink([(300, -100), (420, 720)], w=6)
    for k, (x, y, w_, h_) in enumerate(((900, 640, 320, 460), (1200, 760, 260, 360), (1400, 700, 180, 420))):       # canvases on the wall
        p.reseed(seed + 20 + k)
        p.shape([(x, y), (x + w_, y), (x + w_, y + h_), (x, y + h_)], WOOD_D, w=5)
        p.fill([(x + 18, y + 18), (x + w_ - 18, y + 18), (x + w_ - 18, y + h_ - 18), (x + 18, y + h_ - 18)],
               (hexrgb("#2d3a78"), hexrgb("#27304f"), hexrgb("#3a2d58"))[k], jitter=0.5)
        p.ink([(x + 40, y + h_ * 0.7), (x + w_ * 0.5, y + h_ * 0.55), (x + w_ - 40, y + h_ * 0.72)], w=8, color=LIGHT, alpha=190)
        p.fill(ellipse(x + w_ * 0.7, y + h_ * 0.28, 30, 30, 14), PALE, jitter=0.5)
    p.fill(ellipse(300, 400, 360, 280, 30), LIGHT, jitter=0, alpha=22)
    p.ink([(1060, -120), (1060, 120)], w=4)                                                                    # a hanging lamp
    p.shape([(1010, 120), (1110, 120), (1140, 200), (980, 200)], BLUE_D, w=4)
    p.shape(ellipse(1060, 220, 30, 26, 14), LIGHT, w=3)
    p.sparkle(1052, 212, 18)
    return p.done()


def easel(seed=961):
    p = Part(700, 1000, 350, 120, seed=seed)
    p.ink([(-200, 880), (-60, 20)], w=12)
    p.ink([(200, 880), (60, 20)], w=12)
    p.ink([(0, 880), (0, 120)], w=10)
    p.shape([(-250, 100), (250, 100), (250, 600), (-250, 600)], PALE_D, w=5)
    p.fill([(-232, 118), (232, 118), (232, 582), (-232, 582)], hexrgb("#262c58"), jitter=0.5)
    p.ink([(-200, 480), (-60, 400), (80, 440), (200, 380)], w=14, color=LIGHT, alpha=220)
    p.fill(ellipse(110, 220, 44, 44, 16), PALE, jitter=0.6)
    p.ink([(-210, 300), (-130, 260), (-60, 300), (30, 250)], w=10, color=BLUE_L, alpha=200)
    p.shape([(-270, 560), (270, 560), (270, 600), (-270, 600)], WOOD, w=4)
    return p.done()


def street_back(seed=981):
    """A factory street at night: brick works with rows of lit windows, a chimney, a gas lamp, cobbles."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    sky = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.fill(sky, SKY, jitter=0, smooth=False)
    p.shape(ellipse(1180, 220, 70, 70, 28), PALE, w=3)
    p.dots([(-400, 0), (1500, 0), (1500, 500), (-400, 500)], n=40, r=(1.5, 3), color=BLUE_L)
    works = [(-140, 330), (1000, 330), (1000, 1580), (-140, 1580)]
    p.mask("w", works)
    p.fill(works, hexrgb("#1c2140"), clip=None, jitter=0)
    p.fill([(520, 300), (1020, 300), (1020, 1600), (380, 1600)], hexrgb("#12162c"), clip="w", jitter=1.0)
    p.outline(works, w=5.5, gaps=3)
    p.shape([(780, -60), (900, -60), (920, 340), (760, 340)], hexrgb("#1c2140"), w=5)                          # chimney
    p.ticks([(780, -50), (900, -50), (910, 330), (770, 330)], n=30, length=(6, 12), w=1.7, angle=0.0, color=FINE, alpha=160)
    for r in range(4):
        for c in range(6):
            x, y = -60 + c * 150, 420 + r * 190
            lit = (r * 3 + c * 5) % 4 != 0
            p.shape([(x, y), (x + 90, y), (x + 90, y + 130), (x, y + 130)], LIGHT if lit else BLUE_D, w=4)
            p.ink([(x + 45, y), (x + 45, y + 130)], w=3.5)
            p.ink([(x, y + 62), (x + 90, y + 62)], w=3.5)
    p.shape([(300, 1120), (420, 1120), (420, 1380), (300, 1380)], WOOD, w=5)                                    # a loading door
    p.fill(ellipse(1180, 1000, 260, 220, 30), LIGHT, jitter=0, alpha=30)
    p.ink([(1180, 520), (1180, 1300)], w=8)                                                                    # gas lamp
    p.shape([(1130, 440), (1230, 440), (1210, 530), (1150, 530)], LIGHT_D, w=4)
    p.shape(ellipse(1180, 480, 32, 30, 14), LIGHT, w=3)
    p.sparkle(1170, 470, 16)
    return p.done()


def cobbles(seed=991):
    p = Part(1700, 520, 400, 40, seed=seed)
    box = [(-400, 40), (1300, 40), (1300, 480), (-400, 480)]
    p.mask("g", box, jitter=0.3)
    p.fill(box, hexrgb("#161a2e"), jitter=0, smooth=False)
    p.fill([(500, 20), (1320, 20), (1320, 500), (300, 500)], hexrgb("#0f1220"), clip="g", jitter=1.0)
    for r in range(4):
        for c in range(14):
            x, y = -380 + c * 124 + (r % 2) * 60, 70 + r * 100
            p.shape(ellipse(x + 50, y + 30, 54, 28, 14, lump=0.12, rng=p.rng), hexrgb("#262c4a") if (r + c) % 2 else hexrgb("#1d2240"), w=3)
    p.ink([(-400, 40), (1300, 40)], w=5)
    return p.done()


def stage(seed=341):
    """The Okuma stage: studio black, a floor ellipse, the light pooling behind the object."""
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=361):
    """A studio-black block with a machined ultramarine edge."""
    p = Part(1000, 900, 500, 60, seed=seed)
    p.shape([(-400, 20), (400, 20), (420, 840), (-420, 840)], hexrgb("#151827"), w=5)
    p.fill([(120, 10), (440, 10), (440, 860), (60, 860)], brand.BLACK, jitter=0.6)
    p.shape([(-420, -10), (420, -10), (420, 26), (-420, 26)], BLUE, w=4)
    p.ink([(-400, 2), (380, 0)], w=3, color=BLUE_L, wobble=0.3)
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════════════════════

def jar(seed=1001, cream=True):
    """A glass jar of toothpaste with a saffron lid and a plain paper label (no text)."""
    p = Part(330, 400, 165, 210, seed=seed)
    body = [(-110, -120), (110, -120), (122, 150), (-122, 150)]
    p.shape(body, PALE_D, w=4.8)
    p.fill([(-98, -60), (98, -60), (110, 140), (-110, 140)], PALE if cream else STEEL_L, jitter=0.6)
    p.fill([(40, -110), (118, -110), (118, 150), (50, 150)], PALE_D, jitter=0.5, alpha=150)
    p.shape([(-80, 20), (80, 20), (80, 100), (-80, 100)], hexrgb("#d9d2c3"), w=3)
    p.ink([(-56, 48), (54, 48)], w=3, color=FINE)
    p.ink([(-56, 72), (30, 72)], w=3, color=FINE)
    p.shape([(-124, -160), (124, -160), (124, -118), (-124, -118)], LIGHT, w=4.8)
    p.ticks([(-120, -156), (120, -156), (120, -122), (-120, -122)], n=12, length=(4, 8), w=1.6, angle=1.57, color=LIGHT_D)
    p.sparkle(-90, -146, 13)
    return p.done()


def tube_prop(seed=1011, paint=None):
    """A collapsible metal tube, nozzle left, crimped end right. paint = None (toothpaste) or a colour (paint tube)."""
    p = Part(520, 220, 260, 110, seed=seed)
    p.shape([(-250, -26), (-180, -34), (-170, 34), (-250, 26)], PALE_D, w=4)                    # cap
    p.ticks([(-246, -24), (-184, -30), (-176, 30), (-246, 24)], n=5, length=(6, 10), w=1.6, angle=1.57, color=FINE)
    body = [(-180, -54), (150, -80), (150, 80), (-180, 54)]
    p.shape(body, STEEL_L, name="b", w=5)
    p.fill([(-180, 10), (150, 10), (150, 82), (-180, 56)], PALE_D, clip="b", jitter=0.6)
    band = paint or LIGHT
    p.fill([(-60, -66), (60, -72), (60, 72), (-60, 66)], band, clip="b", jitter=0.5)
    p.fill([(-30, -69), (30, -71), (30, 70), (-30, 68)], BLUE if paint is None else PALE, clip="b", jitter=0.4)
    p.shape([(150, -84), (200, -86), (200, 86), (150, 84)], PALE_D, w=4)                        # crimp
    p.ticks([(154, -80), (196, -82), (196, 82), (154, 80)], n=8, length=(8, 16), w=1.8, angle=1.57, color=FINE)
    p.sparkle(-140, -34, 13)
    return p.done()


def ribbon(frac, seed=1021):
    """A thick, curling ribbon of toothpaste leaving a nozzle at (0,0) and falling; frac = 0..1 of its length."""
    p = Part(420, 600, 210, 40, seed=seed)
    n = max(3, int(16 * frac))
    pts = [(math.sin(i * 0.8) * 34 + i * -2, i * 34) for i in range(n + 1)]
    wid = [54] * (n + 1)
    wid[-1] = 66
    poly = tube_poly(pts, wid)
    p.shape(poly, PALE, w=4.2)
    p.fill(tube_poly([(x + 14, y) for x, y in pts], [14] * (n + 1)), PALE_D, jitter=0.4, alpha=150)
    for i in range(1, n, 3):
        x, y = pts[i]
        p.ink([(x - 18, y - 6), (x + 14, y + 8)], w=2.4, color=BLUE_L, alpha=150)
    return p.done()


def toothbrush(seed=1031):
    p = Part(640, 200, 320, 100, seed=seed)
    p.shape([(-300, -22), (160, -30), (180, 8), (-300, 20)], PALE, w=4.5)
    p.shape([(140, -52), (300, -56), (300, 12), (150, 14)], BLUE, w=4)
    p.ticks([(150, -66), (296, -70), (296, -52), (150, -50)], n=26, length=(8, 16), w=2.2, angle=-1.57, color=PALE)
    p.ink([(-280, -10), (100, -14)], w=3, color=BLUE_L, alpha=160)
    return p.done()


def palette_prop(seed=1041):
    p = Part(560, 420, 280, 210, seed=seed)
    p.shape(ellipse(0, 0, 250, 160, 24, lump=0.06, rng=p.rng), hexrgb("#4b3a52"), w=5)
    p.shape(ellipse(-110, -20, 36, 28, 12), hexrgb("#1a1622"), w=3)
    for k, (x, y, col) in enumerate(((-30, -90, BLUE), (60, -70, LIGHT), (120, -10, PALE), (90, 70, BLUE_L), (-10, 90, LIGHT_D), (-120, 70, BLUE_D))):
        p.reseed(seed + k)
        p.shape(ellipse(x, y, 34, 24, 12, lump=0.2, rng=p.rng), col, w=3)
    p.sparkle(50, -80, 11)
    return p.done()


def mortar(seed=1051):
    """A steel mortar of cream with a pestle: where the dentist makes his toothpaste."""
    p = Part(480, 440, 240, 260, seed=seed)
    p.shape([(30, -250), (80, -250), (110, -60), (60, -50)], PALE, w=4)                          # pestle
    p.shape(ellipse(110, -270, 34, 34, 14), PALE_D, w=4)
    p.shape([(-190, -60), (190, -60), (150, 120), (80, 170), (-80, 170), (-150, 120)], PALE_D, w=5)
    p.shape(ellipse(0, -60, 190, 36, 24), hexrgb("#f1efea"), w=4)
    p.fill(ellipse(0, -62, 150, 22, 20), hexrgb("#e6e3da"), jitter=0.5)
    p.fill([(60, -50), (190, -50), (150, 120), (80, 170), (30, 170)], hexrgb("#6b7080"), jitter=0.8, alpha=150)
    p.sparkle(-140, -20, 14)
    p.dash_row([(-160, 40), (0, 62), (160, 40)], spacing=14, length=6, w=2.4, color=FINE, angle=1.5)
    return p.done()


def homepage(stage_n: int, seed=451):
    """'The first version of your homepage', built up in blocks (0..5 blocks shown)."""
    p = Part(860, 1180, 430, 590, seed=seed)
    frame = [(-400, -560), (400, -560), (400, 560), (-400, 560)]
    p.shape(frame, brand.OFFWHITE, w=6)
    p.fill([(-400, -560), (400, -560), (400, -490), (-400, -490)], brand.STEEL_L, jitter=0.4)
    for k, x in enumerate((-360, -326, -292)):
        p.shape(ellipse(x, -525, 11, 11, 10), (LIGHT, BLUE, brand.STEEL_D)[k], w=2.5)
    blocks = [
        ([(-360, -450), (360, -450), (360, -170), (-360, -170)], BLUE),
        ([(-330, -410), (120, -410), (120, -370), (-330, -370)], brand.OFFWHITE),
        ([(-330, -330), (40, -330), (40, -300), (-330, -300)], brand.STEEL_L),
        ([(-330, -250), (-130, -250), (-130, -195), (-330, -195)], LIGHT),
        ([(-360, -130), (-20, -130), (-20, 160), (-360, 160)], brand.STEEL_D),
        ([(20, -130), (360, -130), (360, 160), (20, 160)], brand.STEEL_D),
    ]
    for i, (poly, col) in enumerate(blocks[:stage_n + 1] if stage_n >= 0 else []):
        p.reseed(seed + i)
        p.shape(poly, col, w=3.5)
    if stage_n >= 5:
        for y in (220, 270, 320):
            p.ink([(-340, y), (300, y)], w=5, color=brand.STEEL_D)
    return p.done()


def reaching_hand(seed, lit=True, prop=None):
    p = Part(560, 320, 60, 150, seed=seed, pivot=(0, 0))
    p.shape(tube_poly([(-60, 0), (120, -10), (300, 0)], [90, 84, 78]), COAT if lit else COAT_D, w=4)
    p.shape([(290, -40), (350, -44), (366, 40), (300, 44)], SKIN if lit else SKIN_D, w=4)
    fingers(p, 340, -30, 4, 86, 22, lit=lit, angle=-0.25, spread=0.08)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    E = ("neutral", "blink", "smug", "shock", "anger")
    P = {
        "sh_heads": {e: sheff_head(e) for e in E}, "sh_body": coat_body(621, pattern="plaid"),
        "sh_arm": arm(631), "sh_arm_tube": arm(632, "tube"), "sh_arm_jar": arm(633, "jar"), "sh_arm_brush": arm(634, "brush"),
        "lu_heads": {e: luc_head(e) for e in ("neutral", "blink", "smug", "shock")},
        "lu_body": coat_body(721, 0.85, coat=hexrgb("#31407f"), coat_d=hexrgb("#1c2656"), neckw=40, pattern=None),
        "lu_arm": arm(731, None, sleeve=hexrgb("#31407f"), sleeve_d=hexrgb("#1c2656"), skin=(SKIN2, SKIN2_D)),
        "pn_heads": {e: pnt_head(e) for e in ("neutral", "blink", "smug", "shock")}, "pn_body": smock_body(),
        "pn_arm_pal": arm(841, "palette", sleeve=PALE_D, sleeve_d=hexrgb("#6b7080")),
        "pn_arm": arm(842, None, sleeve=PALE_D, sleeve_d=hexrgb("#6b7080")),
        "surgery": surgery_back(), "bench": bench(), "atelier": atelier_back(), "easel": easel(),
        "street": street_back(), "cobbles": cobbles(), "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "jar": jar(), "jar_empty": jar(1002, False), "tube": tube_prop(), "ptube": tube_prop(1012, paint=BLUE_L),
        "ptube_b": tube_prop(1013, paint=LIGHT), "brush": toothbrush(), "palette": palette_prop(), "mortar": mortar(),
        "ribbons": [ribbon(f) for f in (0.15, 0.3, 0.45, 0.6, 0.8, 1.0)],
        "home": [homepage(n) for n in range(-1, 6)],
        "hands": [reaching_hand(501 + i, lit=i % 2 == 0) for i in range(4)],
    }
    P["surgery_b"], P["atelier_b"], P["street_b"] = P["surgery"].blurred(6), P["atelier"].blurred(6), P["street"].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════════════════════

def sheffield(P, t, expr="neutral", arm=None, at=(560, 790), blinkable=True, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, raise_k=0.0):
    breathe = math.sin(t * 2 * math.pi / 3.2)
    bm = T(*at) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and (t % 3.7) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.5 * math.sin(t * 1.1) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["sh_body"], bm), Draw(P["sh_heads"][expr], hm)]
    if arm:
        out.append(Draw(P[arm], bm @ T(210, 150) @ Rot(-40 + 40 * (1 - raise_k) * 0 - 10 * raise_k + 3 * math.sin(t * 2))))
    return out


def lucius(P, t, expr="neutral", arm=None, at=(560, 800), blinkable=True, pop=0.0, tilt=0.0, chin=0.0):
    breathe = math.sin(t * 2 * math.pi / 3.0 + 1)
    bm = T(*at) @ S(1, 1 + 0.01 * breathe)
    if blinkable and expr in ("neutral", "smug") and (t % 3.3) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.2 * math.sin(t * 1.3) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["lu_body"], bm), Draw(P["lu_heads"][expr], hm)]
    if arm:
        out.append(Draw(P[arm], bm @ T(190, 150) @ Rot(-14 + 4 * math.sin(t * 2))))
    return out


def painter(P, t, expr="neutral", arm=None, at=(560, 810), blinkable=True, pop=0.0, tilt=0.0, lean=0.0):
    breathe = math.sin(t * 2 * math.pi / 3.4 + 2)
    bm = T(*at) @ Rot(lean) @ S(1, 1 + 0.01 * breathe)
    if blinkable and expr in ("neutral", "smug") and (t % 4.1) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.2 * math.sin(t * 1.2)) @ S(1 + pop)
    out = [Draw(P["pn_body"], bm), Draw(P["pn_heads"][expr], hm)]
    if arm:
        out.append(Draw(P[arm], bm @ T(250, 180) @ Rot(-20 + 5 * math.sin(t * 1.8))))
    return out


def surgery_set(P, t, blurred=False):
    return [Draw(P["surgery_b"] if blurred else P["surgery"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 300), depth=0.62, alpha=0.16 + 0.03 * math.sin(t * 2.2))]


def atelier_set(P, t, blurred=False):
    return [Draw(P["atelier_b"] if blurred else P["atelier"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(900, 330), depth=0.62, alpha=0.15 + 0.03 * math.sin(t * 2.0))]


def street_set(P, t, blurred=False):
    return [Draw(P["street_b"] if blurred else P["street"], T(0, 0), depth=0.6),
            Draw(P["cobbles"], T(0, 1380), depth=0.85)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location) — times from the voice ═══════════════════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
LAST = len(VO["lines"]) - 1                                          # "Comment FIRST, and we'll make yours."
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == LAST and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8
BREAK = [0.0, 2.2, 4.5, 7.0, 9.8, 11.4, 13.1, 15.76, 18.0, 20.42, 22.5, 24.3, 26.2, 27.8, 29.18, 31.0, 33.04, 35.5, 38.66,
         41.24, 44.0, 47.02, 49.5, CTA_START]


def shots(P):
    def s_hook_squeeze(t, k):
        r = P["ribbons"][min(5, int(k * 7))]
        return surgery_set(P, t, blurred=True) + [Draw(P["bench"], T(200, 1400)),
                Draw(P["palette"], T(200, 1130) @ Rot(-8) @ S(0.7)), Draw(P["ptube"], T(170, 1020) @ Rot(14) @ S(0.45)),
                Draw(P["jar"], T(930, 1130) @ S(0.8)),
                Draw(P["brush"], T(430, 1230) @ Rot(-2)),
                Draw(r, T(620, 1035) @ S(0.38)),
                Draw(P["tube"], T(620, 805 + 6 * math.sin(t * 3)) @ Rot(-90) @ S(0.9)),
                Draw(P["hands"][0], T(950, 790) @ Rot(180) @ S(1.1))]

    def s_hook_wide(t, k):
        return surgery_set(P, t) + sheffield(P, t, "neutral", "sh_arm_tube", at=(560, 800), raise_k=k) + [
            Draw(P["bench"], T(200, 1160)), Draw(P["jar"], T(190, 1080) @ S(0.7)), Draw(P["palette"], T(850, 1110) @ S(0.6) @ Rot(8)),
            Draw(P["brush"], T(560, 1130) @ S(0.55))]

    def s_new_london(t, k):
        return surgery_set(P, t) + sheffield(P, t, "neutral", "sh_arm", at=(600, 850)) + [
            Draw(P["bench"], T(200, 1220)), Draw(P["mortar"], T(250, 1130) @ S(0.8))]

    def s_mortar(t, k):
        stir = math.sin(k * 14) * 14
        return surgery_set(P, t, blurred=True) + [Draw(P["bench"], T(200, 1120)),
                Draw(P["mortar"], T(540 + stir, 930) @ S(1.5) @ Rot(stir * 0.2))]

    def s_jars(t, k):
        items = surgery_set(P, t, blurred=True) + [Draw(P["bench"], T(200, 1240))]
        for i in range(4):                                       # a row of jars lands along the bench, one by one
            d = spring(max(0, k * 4 - i * 0.7) * 0.8)
            items.append(Draw(P["jar"], T(210 + i * 220, 1130 - (1 - min(1, d)) * 700) @ S(0.8) @ Rot((i - 1.5) * 3)))
        return items

    def s_jar_react(t, k):
        return surgery_set(P, t, blurred=True) + sheffield(P, t, "smug" if k > 0.5 else "neutral", "sh_arm_jar", at=(540, 900),
                                                           raise_k=0.6, tilt=-3) + [Draw(P["bench"], T(200, 1340))]

    def s_paris_luc(t, k):
        return atelier_set(P, t) + lucius(P, t, "neutral", "lu_arm", at=(560, 830)) + [Draw(P["easel"], T(880, 880) @ S(0.8))]

    def s_painter_wide(t, k):
        sq = k > 0.35
        return atelier_set(P, t) + painter(P, t, "smug" if sq else "neutral", "pn_arm_pal", at=(780, 850), lean=-1) + \
            lucius(P, t, "neutral", None, at=(270, 910)) + [Draw(P["easel"], T(1030, 900) @ S(0.5))]

    def s_paint_tube(t, k):
        return atelier_set(P, t, blurred=True) + [Draw(P["palette"], T(540, 1190) @ S(1.4) @ Rot(-4)),
                Draw(P["ptube"], T(640, 640) @ Rot(-32 + 10 * math.sin(k * 6)) @ S(1.1)),
                Draw(P["ptube_b"], T(300, 1000) @ Rot(18) @ S(0.8))]

    def s_luc_idea(t, k):
        return atelier_set(P, t, blurred=True) + lucius(P, t, "shock" if k < 0.7 else "smug", None, at=(580, 880), blinkable=False,
                                                        pop=pulse(k * 2.4, 0.07), chin=5 if k < 0.7 else -4, tilt=3 * spring(k * 2))

    def s_tube_brush(t, k):
        r = P["ribbons"][min(5, int(k * 8))]
        return surgery_set(P, t, blurred=True) + [Draw(P["bench"], T(200, 1290)), Draw(P["brush"], T(540, 1180) @ S(1.3) @ Rot(-3)),
                Draw(r, T(380, 920) @ S(1.1) @ Rot(8)), Draw(P["tube"], T(280, 790) @ Rot(-70) @ S(1.1))]

    def s_jar_tube(t, k):
        a, b = spring(k * 2.0), spring(max(0, k - 0.25) * 2.2)
        return stage_set(P, t) + [Draw(P["jar"], T(330, 1000 + (1 - a) * 900) @ S(1.25) @ Rot(-5 + 3 * math.sin(t * 2))),
                                  Draw(P["tube"], T(790, 960 + (1 - b) * 900) @ S(1.25) @ Rot(-24 + 3 * math.sin(t * 2 + 1)))]

    def s_lab_tubes(t, k):
        items = surgery_set(P, t) + sheffield(P, t, "smug", "sh_arm_tube", at=(560, 820), raise_k=0.7) + [Draw(P["bench"], T(200, 1180))]
        for i in range(6):                                       # empty tubes drop onto the bench, one by one
            d = k * 6 - i * 0.55
            if d > 0:
                y = 1100 - (1 - min(1, spring(d * 0.8))) * 520
                items.append(Draw(P["tube"], T(200 + i * 130, y) @ Rot(-4 + i * 2) @ S(0.5)))
        return items

    def s_sh_proud(t, k):
        return surgery_set(P, t, blurred=True) + sheffield(P, t, "smug", None, at=(560, 840), blinkable=False,
                                                           pop=pulse(k * 2.5, 0.05), tilt=3 * spring(k * 2))

    def s_rival(t, k):
        slide = ease(min(1, k * 2.0))
        return surgery_set(P, t) + sheffield(P, t, "neutral", "sh_arm_tube", at=(380, 870), raise_k=0.3) + [
            Draw(P["bench"], T(200, 1240)), Draw(P["tube"], T(900 - 260 * slide, 1150) @ Rot(-6) @ S(0.8)),
            Draw(P["hands"][1], T(1180 - 260 * slide, 1230) @ Rot(180) @ S(0.8))]

    def s_sh_glare(t, k):
        return surgery_set(P, t, blurred=True) + sheffield(P, t, "anger" if k < 0.65 else "smug", None, at=(560, 860), blinkable=False,
                                                           pop=pulse(k * 2.2, 0.06), chin=4 if k < 0.65 else -4)

    def s_tubes_stage(t, k):
        items = stage_set(P, t) + [Draw(P["plinth"], T(540, 1450))]
        for i in range(5):                                       # tubes drop onto the plinth, standing on their caps
            d = spring(max(0, k * 3.2 - i * 0.45))
            x = 540 + (i - 2) * 170
            items.append(Draw(P["tube"], T(x, 1210 - (1 - min(1, d)) * 900) @ Rot(-90 + (i - 2) * 3) @ S(1.0)))
        return items

    def s_factory(t, k):
        return street_set(P, t) + [Draw(P["pool_light"], T(560, 1100), depth=0.7, alpha=0.2)]

    def s_borrow(t, k):
        return stage_set(P, t) + painter(P, t, "smug", "pn_arm_pal", at=(780, 860)) + sheffield(P, t, "neutral", "sh_arm_tube", at=(300, 880)) + [
            Draw(P["plinth"], T(540, 1450))]

    def s_sh_stage(t, k):
        return stage_set(P, t) + sheffield(P, t, "smug", "sh_arm_tube", at=(540, 830), raise_k=0.8, tilt=3) + [Draw(P["plinth"], T(540, 1260)),
                Draw(P["jar"], T(240, 1170) @ S(0.55)), Draw(P["tube"], T(850, 1190) @ S(0.6) @ Rot(-10))]

    def s_compare(t, k):
        return stage_set(P, t) + [Draw(P["jar_empty"], T(330, 1000) @ S(1.25) @ Rot(-3 * math.sin(t * 1.4)), alpha=0.55 + 0.45 * (k < 0.5)),
                                  Draw(P["tube"], T(790, 960) @ S(1.3) @ Rot(-24 + 4 * math.sin(t * 1.4)))]

    def s_sh_close(t, k):
        return stage_set(P, t) + sheffield(P, t, "smug", None, at=(560, 850), tilt=-3 + 2 * spring(k * 2), pop=pulse(k * 3, 0.03),
                                           chin=-3 * spring(k * 2))

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    wide, mid = (560, 1060, 0.9, 0), (580, 860, 1.5, -0.6)
    close = (590, 610, 1.7, -1.2)
    FN = [  # (fn, cam_from, cam_to, location)
        (s_hook_squeeze, (560, 960, 1.25, -1), (540, 950, 1.4, 1), "surgery"),            # 0: frame 0, the strangest moment
        (s_hook_wide, wide, (560, 1030, 1.0, 0), "surgery"),                               # 1
        (s_new_london, mid, (620, 880, 1.35, 0.5), "surgery"),                             # 2
        (s_mortar, (540, 960, 1.4, 0), (540, 940, 1.6, 1), "surgery"),                     # 3
        (s_jars, (560, 1060, 1.1, 0), (560, 1040, 1.25, 0), "surgery"),                    # 4
        (s_jar_react, (560, 640, 1.6, 1), (560, 630, 1.75, -1), "surgery"),                 # 5
        (s_paris_luc, mid, (580, 840, 1.4, 0.6), "atelier"),                               # 6
        (s_painter_wide, (540, 1000, 0.95, 0), (560, 980, 1.08, 0), "atelier"),            # 7
        (s_paint_tube, (540, 1000, 1.2, 0), (540, 960, 1.4, -1), "atelier"),               # 8
        (s_luc_idea, close, (600, 620, 1.85, 1), "atelier"),                                # 9
        (s_tube_brush, (480, 1000, 1.5, 0), (500, 980, 1.7, 1), "surgery"),               # 10
        (s_jar_tube, (540, 980, 1.0, -1), (540, 960, 1.2, 1), "stage"),                    # 11
        (s_lab_tubes, wide, (560, 1030, 1.0, 0), "surgery"),                               # 12
        (s_sh_proud, close, (580, 620, 1.85, -1), "surgery"),                              # 13
        (s_rival, (560, 1020, 1.0, 0), (480, 1000, 1.15, 0), "surgery"),                   # 14
        (s_sh_glare, close, (590, 620, 1.85, 1), "surgery"),                                # 15
        (s_tubes_stage, (540, 1000, 1.0, 0), (540, 980, 1.2, 0), "stage"),                 # 16
        (s_factory, (560, 900, 1.0, 0), (560, 880, 1.12, 0), "street"),                    # 17
        (s_borrow, (540, 1000, 0.98, 0), (540, 980, 1.1, 0), "stage"),                     # 18
        (s_sh_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),                    # 19
        (s_compare, (540, 980, 1.0, -2), (540, 960, 1.25, 2), "stage"),                    # 20
        (s_sh_close, (560, 620, 1.65, -1), (560, 620, 1.8, 1), "stage"),                    # 21
        (s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),                     # 22
    ]
    out = []
    for i, (fn, c0, c1, loc) in enumerate(FN):
        out.append((BREAK[i], BREAK[i + 1], fn, c0, c1, loc))
    return out


# ══ captions from the voice: 1-3 word chunks, key words light up ═════════════════════════════════════════════

KEY = {"Connecticut", "jars.", "tubes.", "paint", "tube.", "cleaner.", "painters.", "century", "Colgate"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < LAST]                    # the CTA card carries the last line
    for w in words:
        cur.append(w)
        end = w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13
        if end:
            out.append((cur[0]["s"], " ".join(f"*{x['w']}*" if x["w"] in KEY else x["w"] for x in cur)))
            cur = []
    if cur:
        out.append((cur[0]["s"], " ".join(x["w"] for x in cur)))
    return out


CAPS = chunks()
WHIP = 5 / FPS


def frame_at(P, SH, card, fin, t):
    if t >= CTA_START:
        return card.frame(t - CTA_START)
    i = next(j for j, s in enumerate(SH) if s[0] <= t < s[1] or j == len(SH) - 1)
    a, b, fn, c0, c1, loc = SH[i]
    k = (t - a) / (b - a)
    e = ease(k)
    cam = Cam(*(c0[j] + (c1[j] - c0[j]) * e for j in range(4)))
    prev_loc = SH[i - 1][5] if i else loc
    if t - a < 0.25 and prev_loc == loc and i:
        cam.zoom *= 1 + pulse(t - a, 0.035, decay=12)
    img = compose(fn(t, k), cam, bg=brand.BLACK)
    if i and prev_loc != loc and t - a < WHIP:          # blur whip into a new location
        img = img.filter(ImageFilter.GaussianBlur(14 * (1 - (t - a) / WHIP)))
    img = fin(img, t)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, int((t - st) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", hit=CTA_HIT - CTA_START, length=END - CTA_START)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    if mode == "stills":
        ts = [(s[0] + s[1]) / 2 for s in SH] + [CTA_HIT + 1.5]
        ims = [frame_at(P, SH, card, fin, t).resize((270, 480), Image.LANCZOS) for t in ts]
        cols = 8
        sheet = Image.new("RGB", (cols * 280, ((len(ims) + cols - 1) // cols) * 490), (25, 25, 30))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 280, (i // cols) * 490))
        sheet.save(REEL / "contact.jpg", quality=86)
        frame_at(P, SH, card, fin, 0.0).save(REEL / "frame0.jpg", quality=90)
        print("wrote", REEL / "contact.jpg")
        return
    n = int(END * FPS)
    if mode == "chunk":                                   # one worker's slice: frames [a, b) -> part file
        a_, b_, part = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
        enc = Encoder(part)
        for f in range(a_, b_):
            enc.write(frame_at(P, SH, card, fin, f / FPS))
        enc.close()
        return
    workers = int(os.environ.get("TOON_WORKERS") or max(1, (os.cpu_count() or 2) - 0))
    parts_dir = REEL / "parts"
    parts_dir.mkdir(exist_ok=True)
    bounds = [round(n * i / workers) for i in range(workers + 1)]
    print(f"rendering {n} frames on {workers} workers", flush=True)
    procs = [subprocess.Popen([sys.executable, "-P", __file__, "chunk", str(bounds[i]), str(bounds[i + 1]),
                               str(parts_dir / f"p{i:02d}.mp4")]) for i in range(workers)]
    if any(pr.wait() != 0 for pr in procs):
        raise SystemExit("a render worker failed")
    (parts_dir / "list.txt").write_text("".join(f"file 'p{i:02d}.mp4'" + "\n" for i in range(workers)), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(parts_dir / "list.txt"),
                    "-c", "copy", str(REEL / "silent.mp4")], check=True)
    # the voice plus sound effects on the natural hits (whips, the CTA card, the keyword; overrides in render.json)
    sfx.mux(REEL, [(s[0], s[1], s[5]) for s in shots(None)], cta_start=CTA_START, cta_hit=CTA_HIT)
    print("wrote", REEL / "out.mp4")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stills")
