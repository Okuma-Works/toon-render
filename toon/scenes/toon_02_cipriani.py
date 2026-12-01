"""toon-02-cipriani: "The countess who ordered a dish that didn't exist" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-02-cipriani/story.md. Sources: sources/toon-02-cipriani.md.
Voice: reels/toon-02-cipriani/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (the Countess, Giuseppe Cipriani) and new sets (the Venice bar, the kitchen, the stage). Light colour: jade.

Usage (from toon-render/toon):  python -P scenes/toon_02_cipriani.py [stills|video]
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
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-02-cipriani"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]                               # this story's one light colour
LIGHT_D = hexrgb("#1f7a52")
LILAC = hexrgb("#dcd8ee")
VIOLET = hexrgb("#23307e")
WALL, WALL_D = hexrgb("#17202b"), hexrgb("#0f1520")
WOOD, WOOD_D = hexrgb("#2b2230"), hexrgb("#1a1522")
SKY = hexrgb("#10142a")
# countess: pale, powdered; Cipriani: olive, warm
CSK, CSK_D, CSK_L = hexrgb("#f1c5b0"), hexrgb("#a0678c"), hexrgb("#f8d9c8")
GSK, GSK_D, GSK_L = hexrgb("#d9946a"), hexrgb("#8a4f6a"), hexrgb("#e8aa82")
BEEF, BEEF_D, FAT = hexrgb("#c64560"), hexrgb("#7a2a58"), hexrgb("#f0d0d4")
GOWN, GOWN_D = hexrgb("#2d3fa8"), hexrgb("#1b2670")
COPPER = hexrgb("#d98a4e")


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube(center, widths):
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def fingers(p, x0, y0, n, length, thick, tone, tone_d, angle=0.0, spread=0.0):
    """Padded fingers, knuckle creases, short dark nail stopping at the tip."""
    for i in range(n):
        a = angle + spread * (i - (n - 1) / 2)
        L = length * (0.86 + 0.14 * math.sin(i * 1.7 + 1))
        y = y0 + i * thick * 0.92
        ca, sa = math.cos(a), math.sin(a)
        c = [(x0, y), (x0 + L * 0.5 * ca, y + L * 0.5 * sa), (x0 + L * ca, y + L * sa)]
        p.reseed(int(2000 + i * 7 + x0))
        p.shape(tube(c, [thick, thick * 1.02, thick * 0.86]), tone, w=3.2)
        p.fill(tube(c[1:], [thick * 0.4, thick * 0.3]), tone_d, jitter=0.3, alpha=160)
        for kx in (0.38, 0.68):
            cx, cy = x0 + L * kx * ca, y + L * kx * sa
            p.ink([(cx - 3 * sa, cy - 3 + 2 * ca), (cx + 2, cy + 2)], w=2.2, color=FINE)
        p.fill(ellipse(x0 + L * 0.9 * ca, y + L * 0.9 * sa - thick * 0.12, thick * 0.17, thick * 0.12, 10, rot=a), FINE,
               jitter=0, alpha=230)


def mouth(p, cx, cy, mw, dy, tongue=hexrgb("#d9576a")):
    """Open mouth fully drawn: lip rim, interior, tongue, teeth one by one."""
    m = [(cx - mw, cy), (cx, cy + 6), (cx + mw, cy), (cx + mw * 0.7, cy + 28 + dy * 0.6), (cx, cy + 40 + dy),
         (cx - mw * 0.7, cy + 28 + dy * 0.6)]
    p.mask("mouth", m, jitter=0.3)
    p.fill(m, FINE, jitter=0)
    p.fill(ellipse(cx, cy + 34 + dy, mw * 0.6, 12, 12), tongue, clip="mouth", jitter=0)
    for x in np.linspace(-mw * 0.7, mw * 0.7, 6)[:-1]:
        p.fill([(cx + x + 2, cy + 2), (cx + x + mw * 0.28, cy + 2), (cx + x + mw * 0.28, cy + 16), (cx + x + 2, cy + 16)],
               PALE, clip="mouth", jitter=0.2)
    p.ink(m + [m[0]], w=5, taper=(0.1, 0.1))


def eyes(p, seed, y, dx, expr, skin, skin_d, rx=24, ry=14, brow=1.0, droop=0):
    for sx in (-1, 1):
        p.reseed(seed + (sx > 0))
        cx, cy = sx * dx, y
        p.ink([(cx - rx, cy + ry + 8), (cx, cy + ry + 14), (cx + rx, cy + ry + 6)], w=2.6, color=FINE, alpha=210)   # bag
        if expr == "blink":
            p.ink([(cx - rx, cy), (cx, cy + 8), (cx + rx, cy)], w=6.5)
        else:
            shock = expr == "shock"
            ex, ey = (rx + 4, ry + 12) if shock else (rx, ry)
            p.shape(ellipse(cx, cy, ex, ey, 16), LILAC, w=3)
            p.fill(ellipse(cx, cy + 1, 3 if shock else 6.5, 3 if shock else 6.5, 10), INK, jitter=0)
            if not shock:                                       # hooded lid
                p.fill([(cx - ex - 5, cy - ey - 20), (cx + ex + 5, cy - ey - 20), (cx + ex + 5, cy - ey + 5 + droop),
                        (cx - ex - 5, cy - ey + 5 + droop)], skin if sx < 0 else skin_d, jitter=0.4)
            p.ink([(cx - ex - 4, cy - ey + 5 + droop), (cx, cy - ey + 9 + droop), (cx + ex + 4, cy - ey + 4 + droop)], w=6.5)
        lift = {"shock": -28, "joy": -6, "smug": -4, "talk": -8}.get(expr, 0) * brow
        p.ink([(cx - sx * 34, cy - 46 + lift), (cx, cy - 58 + lift), (cx + sx * 36, cy - 48 + lift + (6 if sx > 0 and expr == "smug" else 0))],
              w=9, taper=(0.15, 0.5))


# ══ CAST 1: the Countess (long, powdered, a plumed hat, pearls) ═════════════════════════════════

def countess_head(expr: str, seed=511):
    """expr: neutral | blink | talk | shock | joy"""
    p = Part(760, 1060, 380, 820, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "shock": 1.2, "joy": 0.7}.get(expr, 0.0)
    face = [(-100, -560), (-148, -490), (-162, -380), (-152, -260), (-124, -150), (-76, -62), (0, -22 + jaw * 28),
            (76, -62), (124, -150), (152, -260), (162, -380), (148, -490), (100, -560), (0, -585)]
    p.reseed(seed + 1)
    for sx in (-1, 1):                                                   # ears with pearl drops
        p.shape(ellipse(sx * 162, -330, 22, 38, 14), CSK if sx < 0 else CSK_D, w=4)
        p.shape(ellipse(sx * 166, -282, 12, 12, 10), PALE, w=2.5)
    p.mask("face", face)
    p.fill(face, CSK, jitter=0)
    p.fill([(50, -600), (240, -600), (240, 40), (-20, 40), (40, -300)], CSK_D, clip="face", jitter=1.2)
    p.fill([(-130, -520), (-70, -560), (-50, -470), (-110, -430)], CSK_L, clip="face", jitter=0.8)
    p.ticks(ellipse(-100, -190, 34, 28, 12), n=10, length=(3, 6), w=1.7, color=FINE, alpha=140)          # powder/rouge ticks
    p.fill(ellipse(-96, -250, 28, 16, 12), hexrgb("#e58aa0"), clip="face", jitter=0.6, alpha=150)       # cheek
    eyes(p, seed + 10, -380, 54, expr, CSK, CSK_D, rx=26, ry=15, droop=4 if expr in ("neutral", "talk") else 0)
    # long nose with a light ridge
    p.reseed(seed + 20)
    nose = [(-10, -380), (12, -380), (30, -290), (44, -236), (24, -214), (-8, -212), (-30, -226), (-18, -290)]
    p.mask("nose", nose)
    p.fill(nose, CSK, jitter=0)
    p.fill([(10, -390), (60, -390), (60, -210), (6, -216)], CSK_D, clip="nose", jitter=0.5)
    p.ink([(-18, -290), (-30, -226), (-8, -212), (24, -214), (44, -238)], w=4.5)
    p.fill(ellipse(-4, -218, 6, 4, 8), INK, jitter=0)
    p.fill(ellipse(24, -220, 6, 4, 8), INK, jitter=0)
    p.fill(ellipse(66, -228, 7, 7, 8), INK, jitter=0)                                                    # beauty mark
    # mouth: small, pursed in neutral; painted lips
    p.reseed(seed + 30)
    if expr in ("talk", "shock", "joy"):
        mouth(p, 0, -164, {"talk": 36, "shock": 30, "joy": 52}[expr], jaw * 28)
    else:
        p.shape([(-34, -158), (0, -170), (34, -158), (0, -138)], hexrgb("#d9586e"), w=4)
        p.ink([(-34, -158), (0, -154), (34, -158)], w=3.5)
    p.ink([(-40, -84 + jaw * 28), (0, -72 + jaw * 28), (40, -84 + jaw * 28)], w=3.2, color=FINE)       # chin crease
    p.outline(face, w=5, gaps=3)
    # hair rolls under the hat, then the hat: wide tilted brim, jade band, big plume
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 150, -540), (sx * 200, -470), (sx * 190, -380), (sx * 150, -430), (sx * 120, -520)], hexrgb("#d9d2c3"), w=4)
        p.ticks([(sx * 150, -520), (sx * 196, -470), (sx * 186, -390), (sx * 150, -440)], n=8, length=(4, 8), w=1.8, color=FINE, alpha=170)
    brim = [(-250, -560), (-120, -600), (130, -620), (270, -590), (250, -540), (60, -540), (-150, -530)]
    crown = [(-120, -590), (-100, -770), (-20, -810), (100, -780), (130, -610)]
    p.shape(crown, GOWN, w=5)
    p.fill([(30, -820), (160, -820), (140, -600), (20, -610)], GOWN_D, jitter=0.6)
    p.shape(brim, GOWN_D, w=5)
    p.shape([(-124, -620), (132, -640), (130, -668), (-120, -648)], LIGHT, w=3.5)
    p.dash_row([(-100, -700), (0, -730), (90, -705)], spacing=11, length=5, w=2, color=BLUE_L, angle=1.2)
    plume = [(100, -770), (210, -900), (330, -930), (290, -850), (340, -800), (270, -790), (300, -730), (200, -740), (140, -680)]
    p.shape(plume, LIGHT, w=4.5)
    p.ink([(110, -760), (240, -870), (320, -905)], w=3, color=FINE)
    p.sparkle(320, -895, 16)
    return p.done()


def countess_body(seed=531):
    """Long neck, high lace collar, pearl rope, brocade gown. Pivot = neck."""
    p = Part(760, 960, 380, 90, seed=seed, pivot=(0, 0))
    p.shape([(-36, -40), (36, -40), (44, 60), (-44, 60)], CSK_D, w=4)
    gown = [(-40, 20), (-170, 70), (-230, 180), (-250, 860), (250, 860), (230, 180), (170, 70), (40, 20)]
    p.mask("gown", gown)
    p.fill(gown, GOWN, jitter=0)
    p.fill([(70, 0), (300, 0), (300, 880), (20, 880), (100, 300)], GOWN_D, clip="gown", jitter=1.0)
    for r in range(8):                                                   # brocade: rows of florets
        for c in range(7):
            x, y = -180 + c * 56 + (r % 2) * 28, 220 + r * 78
            p.dots([(x - 8, y - 8), (x + 8, y - 8), (x + 8, y + 8), (x - 8, y + 8)], n=3, r=(2.5, 4), color=LIGHT, alpha=200)
    p.outline(gown, w=5, gaps=3)
    p.shape([(-62, 6), (62, 6), (80, 70), (0, 100), (-80, 70)], PALE, w=3.5)                            # lace collar
    p.dots([(-70, 10), (70, 10), (70, 80), (-70, 80)], n=26, r=(1.8, 3.2), color=PALE_D)
    for k in range(12):                                                  # pearl rope in a long swag
        t = k / 11
        x = -90 + 180 * t
        y = 90 + 190 * math.sin(math.pi * t) ** 0.8 + 6 * k * 0
        p.shape(ellipse(x, y, 11, 11, 10), PALE, w=2.4)
    p.sparkle(-60, 190, 12)
    return p.done()


def countess_arm(prop: str | None, seed=541):
    """Her lit arm. prop: None (hand resting on the bar) | 'point' (raised, one finger up)."""
    p = Part(640, 600, 160, 200, seed=seed, pivot=(0, 0))
    path = [(0, 0), (90, 120), (200, 170), (320, 170)] if prop is None else [(0, 0), (40, 110), (120, 40), (170, -80)]
    p.shape(tube(path, [100, 90, 80, 66]), GOWN, w=4.5)
    p.fill(tube(path[1:], [30, 24, 18]), GOWN_D, jitter=0.5)
    ex, ey = path[-1]
    glove = PALE
    if prop is None:
        p.shape([(ex - 10, ey - 38), (ex + 54, ey - 40), (ex + 70, ey + 40), (ex - 10, ey + 44)], glove, w=4)
        fingers(p, ex + 46, ey - 32, 4, 70, 20, glove, PALE_D, spread=0.05)
    else:
        p.shape(ellipse(ex + 8, ey - 34, 36, 40, 14), glove, w=4)
        fingers(p, ex - 22, ey - 100, 1, 90, 20, glove, PALE_D, angle=-1.5)
        fingers(p, ex + 4, ey - 52, 3, 40, 18, glove, PALE_D, angle=0.9, spread=0.08)
    return p.done()


# ══ CAST 2: Giuseppe Cipriani (round, slicked hair, heavy brows, pencil moustache, white bar jacket) ═════

def cipriani_head(expr: str, seed=611):
    """expr: neutral | blink | talk | shock | smug"""
    p = Part(780, 1000, 390, 780, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.3, "smug": 0.0}.get(expr, 0.0)
    face = [(-140, -560), (-186, -480), (-200, -360), (-196, -250), (-176, -150), (-120, -66), (0, -24 + jaw * 30),
            (120, -66), (176, -150), (196, -250), (200, -360), (186, -480), (140, -560), (0, -586)]
    p.reseed(seed + 1)
    for sx in (-1, 1):
        p.shape(ellipse(sx * 204, -330, 28, 52, 14), GSK if sx < 0 else GSK_D, w=4)             # big ears
        p.ink([(sx * 200, -350), (sx * 210, -320)], w=2.6, color=FINE)
    p.mask("face", face)
    p.fill(face, GSK, jitter=0)
    p.fill([(60, -600), (260, -600), (260, 40), (-30, 40), (50, -300)], GSK_D, clip="face", jitter=1.2)
    p.fill([(-170, -520), (-100, -560), (-80, -460), (-150, -420)], GSK_L, clip="face", jitter=0.8)
    # slicked hair: a black cap with a widow's peak, comb lines
    p.reseed(seed + 5)
    hair = [(-150, -540), (-190, -480), (-186, -440), (-120, -500), (-30, -450), (0, -480), (30, -450), (120, -500), (186, -440),
            (190, -480), (146, -545), (0, -590)]
    p.fill(hair, INK, jitter=1.2)
    for k in range(5):
        p.ink([(-120 + k * 60, -560 + abs(k - 2) * 6), (-100 + k * 60, -500 + abs(k - 2) * 3)], w=2.4, color=BLUE_L, alpha=170)
    eyes(p, seed + 10, -380, 74, expr, GSK, GSK_D, rx=28, ry=15, droop=6 if expr in ("neutral", "talk") else 0)
    # heavy brows over the eyes
    for sx in (-1, 1):
        p.reseed(seed + 12 + (sx > 0))
        p.fill([(sx * 30, -444), (sx * 120, -470 + (-18 if expr == "shock" else 0)), (sx * 126, -442), (sx * 34, -428)], INK, jitter=1.2)
    # big bulb nose
    p.reseed(seed + 20)
    nose = [(-22, -400), (22, -400), (50, -300), (70, -240), (40, -196), (0, -190), (-40, -198), (-62, -240), (-36, -300)]
    p.mask("nose", nose)
    p.fill(nose, GSK, jitter=0)
    p.fill([(18, -410), (90, -410), (90, -180), (10, -190)], GSK_D, clip="nose", jitter=0.5)
    p.fill(ellipse(-14, -250, 18, 14, 10), GSK_L, clip="nose", jitter=0.4, alpha=200)
    p.ink([(-36, -300), (-62, -240), (-40, -198), (0, -190), (40, -196), (70, -240)], w=4.8)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 20 + 4, -204, 8, 5, 8), INK, jitter=0)
    # mouth and pencil moustache
    p.reseed(seed + 30)
    dy = jaw * 30
    if expr in ("talk", "shock"):
        mouth(p, 0, -150, {"talk": 52, "shock": 44}[expr], dy)
    elif expr == "smug":
        p.ink([(-50, -140), (0, -128), (60, -150), (76, -166)], w=5)
        p.ink([(70, -160), (78, -172)], w=3)
    else:
        p.ink([(-46, -140), (0, -134), (48, -142)], w=5)
    p.fill([(-80, -176), (-30, -168), (0, -172), (30, -168), (80, -176), (84, -160), (30, -156), (0, -160), (-30, -156), (-84, -160)],
           INK, jitter=0.8)
    p.ink([(-60, -80 + dy), (0, -66 + dy), (60, -82 + dy)], w=3.6, color=FINE)                           # double chin
    p.ink([(-90, -52 + dy), (0, -36 + dy), (90, -54 + dy)], w=3, color=FINE, alpha=190)
    p.fill(ellipse(0, -100 + dy, 6, 8, 8), GSK_D, jitter=0.3)                                            # chin dimple
    p.ticks(ellipse(-120, -190, 40, 40, 12), n=12, length=(3, 6), w=1.7, color=FINE, alpha=150)          # stubble
    p.outline(face, w=5.2, gaps=3)
    return p.done()


def cipriani_body(seed=631):
    """Broad, short torso in a white bar jacket with an ultramarine bow tie and a folded napkin. Pivot = neck."""
    p = Part(800, 920, 400, 80, seed=seed, pivot=(0, 0))
    p.shape([(-62, -30), (62, -30), (78, 50), (-78, 50)], GSK_D, w=4)
    jacket = [(-60, 14), (-200, 70), (-290, 190), (-310, 860), (310, 860), (290, 190), (200, 70), (60, 14)]
    p.mask("jacket", jacket)
    p.fill(jacket, PALE, jitter=0)
    p.fill([(70, -10), (340, -10), (340, 880), (30, 880), (110, 300)], PALE_D, clip="jacket", jitter=1.0, alpha=210)
    p.ink([(0, 40), (0, 860)], w=3.6)
    for y in (200, 330, 460):
        p.shape(ellipse(-26, y, 11, 11, 10), PALE_D, w=3)
        p.shape(ellipse(26, y, 11, 11, 10), PALE_D, w=3)
    for sx in (-1, 1):                                                   # lapels
        p.ink([(sx * 60, 20), (sx * 130, 200), (sx * 20, 260)], w=4)
    p.shape([(-190, 340), (-100, 330), (-96, 360), (-186, 372)], LIGHT, w=3)                             # napkin in the pocket
    p.outline(jacket, w=5, gaps=3)
    p.shape([(0, 50), (-70, 18), (-74, 84)], BLUE, w=3.6)
    p.shape([(0, 50), (70, 18), (74, 84)], BLUE, w=3.6)
    p.shape(ellipse(0, 50, 15, 15, 10), BLUE_D, w=3)
    return p.done()


def cipriani_arm(prop: str | None, seed=641):
    """Right arm forward in a white sleeve. prop: None | 'knife' | 'plate' | 'shrug'."""
    p = Part(700, 640, 140, 220, seed=seed, pivot=(0, 0))
    path = [(0, 0), (100, 120), (210, 170), (330, 160)]
    if prop == "shrug":
        path = [(0, 0), (80, 90), (150, 20), (230, -30)]
    p.shape(tube(path, [130, 118, 104, 90]), PALE, w=4.5)
    p.fill(tube(path[1:], [40, 30, 24]), PALE_D, jitter=0.5, alpha=200)
    p.shape(tube([(path[-2][0] + 30, path[-2][1] + 4), (path[-1][0] + 10, path[-1][1])], [92, 70]), PALE, w=4)
    ex, ey = path[-1]
    p.shape([(ex - 16, ey - 38), (ex + 46, ey - 42), (ex + 60, ey + 44), (ex - 12, ey + 48)], GSK, w=4)
    fingers(p, ex + 40, ey - 34, 4, 70, 22, GSK, GSK_D, spread=0.06)
    if prop == "knife":
        p.shape([(ex + 40, ey - 6), (ex + 330, ey - 2), (ex + 340, ey + 4), (ex + 40, ey + 28)], PALE_D, w=3.5)
        p.shape([(ex + 20, ey - 20), (ex + 120, ey - 20), (ex + 120, ey + 22), (ex + 20, ey + 22)], WOOD, w=4)
        p.sparkle(ex + 320, ey - 2, 16)
    elif prop == "plate":
        p.shape(ellipse(ex + 90, ey + 30, 150, 28, 24), PALE, w=4.5)
        p.shape(ellipse(ex + 90, ey + 22, 110, 18, 24), PALE_D, w=2.5)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def bar_back(seed=701):
    """A Venice bar at night: dark wall, a tall arched window onto the canal and moon, shelves of bottles, a lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    arch = [(960, 780), (960, 300), (1010, 190), (1100, 120), (1200, 100), (1300, 120), (1390, 190), (1440, 300), (1440, 780)]
    p.shape([(940, 800), (940, 290), (1000, 170), (1100, 100), (1200, 80), (1300, 100), (1400, 170), (1460, 290), (1460, 800)], BLUE_D, w=5)
    p.fill(arch, SKY, jitter=0.3)
    p.shape(ellipse(1320, 300, 46, 46, 26), PALE, w=3)
    for k in range(5):                                                   # canal ripples under the moon
        p.ink([(1060 + k * 40, 640 + k * 14), (1140 + k * 40, 644 + k * 14)], w=3, color=BLUE_L, alpha=190)
    p.fill([(960, 520), (1440, 520), (1440, 780), (960, 780)], hexrgb("#0e1b3f"), jitter=0.3)
    p.ink([(1200, 100), (1200, 780)], w=6)
    p.ink([(960, 470), (1440, 470)], w=6)
    for row, y in enumerate((330, 600, 870)):                           # shelves of bottles
        p.reseed(seed + row)
        p.shape([(-480, y), (880, y), (880, y + 30), (-480, y + 30)], WOOD, w=4)
        p.ticks([(-470, y + 4), (870, y + 4), (870, y + 26), (-470, y + 26)], n=28, length=(6, 12), w=1.6, angle=0.03, color=FINE, alpha=170)
        x = -460
        while x < 840:
            h = 110 + p.rng.random() * 90
            w = 44 + p.rng.random() * 28
            col = (LIGHT_D, BLUE_D, PALE_D, hexrgb("#6b3a64"))[int(p.rng.random() * 4)]
            neck = [(x + w * 0.35, y - h - 36), (x + w * 0.65, y - h - 36), (x + w * 0.7, y - h), (x + w, y - h * 0.7), (x + w, y), (x, y),
                    (x, y - h * 0.7), (x + w * 0.3, y - h)]
            p.shape(neck, col, w=3)
            p.fill([(x + w * 0.1, y - h * 0.5), (x + w * 0.9, y - h * 0.5), (x + w * 0.9, y - h * 0.2), (x + w * 0.1, y - h * 0.2)], PALE, jitter=0.3)
            p.ink([(x + w * 0.22, y - h * 0.7), (x + w * 0.22, y - h * 0.9)], w=2.5, color=PALE, alpha=180)
            x += w + 14 + p.rng.random() * 26
    p.reseed(seed + 9)
    p.fill(ellipse(240, 170, 320, 250, 30), LIGHT, jitter=0, alpha=36)
    p.ink([(240, -120), (240, 70)], w=4)
    p.shape([(190, 70), (290, 70), (330, 160), (150, 160)], LIGHT_D, w=4)
    p.shape(ellipse(240, 178, 30, 24, 14), PALE, w=3)
    p.sparkle(232, 168, 18)
    return p.done()


def bar_counter(seed=721):
    """Marble-topped bar with an arched wooden front."""
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, x in enumerate((-80, 280, 640, 1000)):
        p.reseed(seed + i)
        arch = [(x - 130, 600), (x - 130, 260), (x - 100, 190), (x, 150), (x + 100, 190), (x + 130, 260), (x + 130, 600)]
        p.shape(arch, WOOD_D, w=4.5)
        p.ticks(arch, n=18, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#e6e2f0"), w=5)                   # marble top
    p.ink([(-100, 44), (220, 66), (400, 40), (800, 64)], w=2.6, color=BLUE_L, alpha=170)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], VIOLET, jitter=0.5, alpha=170)
    return p.done()


def kitchen_back(seed=741):
    """The kitchen: tiled wall, a hanging rack of copper pots, a steel shelf, a hood lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1b2431"), jitter=0, smooth=False)
    p.fill([(700, -140), (1620, -140), (1620, 1600), (380, 1600)], WALL_D, clip="wall", jitter=1.0)
    for r in range(18):                                                  # tile grid in light and shade
        for c in range(14):
            x, y = -480 + c * 150, -100 + r * 100
            p.reseed(seed + r * 20 + c)
            p.ink([(x, y), (x + 150, y)], w=2.4, color=FINE, alpha=120)
            p.ink([(x, y), (x, y + 100)], w=2.4, color=FINE, alpha=120)
            if (r + c) % 5 == 0:
                p.dots([(x + 10, y + 10), (x + 140, y + 10), (x + 140, y + 90), (x + 10, y + 90)], n=5, r=(1.5, 2.6), color=BLUE_L, alpha=140)
    p.ink([(-400, 140), (1300, 140)], w=8)
    for k in range(7):                                                   # copper pots on a rail
        x = -380 + k * 230
        h = 100 + (k % 3) * 40
        p.ink([(x, 140), (x, 190)], w=4)
        p.shape([(x - 70, 190), (x + 70, 190), (x + 84, 190 + h), (x - 84, 190 + h)], COPPER, w=4.5)
        p.fill([(x + 20, 190), (x + 80, 190), (x + 90, 190 + h), (x + 30, 190 + h)], hexrgb("#8a4a3c"), jitter=0.5, alpha=180)
        p.shape(ellipse(x, 190, 70, 14, 16), hexrgb("#f3b27c"), w=3.5)
        p.sparkle(x - 40, 210, 12)
    p.shape([(-480, 760), (1000, 760), (1000, 800), (-480, 800)], PALE_D, w=4)
    for k in range(8):
        x = -440 + k * 180
        p.shape([(x, 760), (x, 640), (x + 90, 640), (x + 90, 760)], LIGHT_D if k % 2 else BLUE_D, w=3.5)
        p.fill([(x + 4, 680), (x + 86, 680), (x + 86, 710), (x + 4, 710)], PALE, jitter=0.3)
    p.fill(ellipse(300, 400, 360, 280, 30), LIGHT, jitter=0, alpha=30)
    return p.done()


def block(seed=761):
    """A butcher's block, the kitchen's front layer."""
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, hexrgb("#33283a"), jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(150, 640, 80)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 3), (1230, y)], w=3, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 70), (-220, y + 70)], n=22, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=150)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 80), (-260, 80)], hexrgb("#6d5246"), w=5)
    return p.done()


def stage(seed=781):
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=791):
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


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def empty_plate(seed=801):
    p = Part(460, 200, 230, 100, seed=seed)
    p.shape(ellipse(0, 20, 200, 44, 28), PALE, w=4.5)
    p.shape(ellipse(0, 12, 140, 26, 28), PALE_D, w=2.5)
    p.sparkle(-110, 8, 14)
    return p.done()


def note(seed=811):
    """The doctor's order: a sheet with a stethoscope, a steak drawn as a picture, a seal, dash-row lines."""
    p = Part(520, 640, 260, 320, seed=seed)
    sheet = [(-200, -290), (200, -290), (210, 290), (-210, 290)]
    p.shape(sheet, PALE, w=5)
    p.fill([(60, -300), (230, -300), (230, 300), (80, 300)], PALE_D, jitter=0.6, alpha=120)
    p.ink(tube([(-120, -230), (-120, -170), (-60, -130), (0, -170), (0, -230)], [8, 8, 8, 8, 8]) and [(-120, -230), (-120, -170), (-60, -130), (0, -170), (0, -230)], w=6, color=BLUE_D)
    p.shape(ellipse(-60, -112, 18, 18, 12), BLUE, w=3.5)
    p.shape([(-120, -60), (120, -60), (140, 80), (60, 130), (-100, 120), (-150, 20)], BEEF, w=4.5)           # a steak, drawn
    p.fill([(-60, -40), (60, -40), (70, 20), (-40, 30)], FAT, jitter=0.7, alpha=200)
    p.fill(ellipse(70, 60, 20, 16, 12), PALE, jitter=0.4)
    for y in (170, 205, 240):
        p.dash_row([(-150, y), (60 + (y % 3) * 20, y + 2)], spacing=12, length=8, w=3, color=BLUE_D)
    p.shape(ellipse(110, 230, 28, 28, 16), LIGHT, w=3.5)
    p.sparkle(100, 220, 12)
    return p.done()


def menu(n_new: int, seed=821):
    """A menu card: dash-row dishes with small drawn pictures; n_new=1 adds a jade-lit new line at the bottom."""
    p = Part(560, 760, 280, 380, seed=seed)
    card = [(-240, -350), (240, -350), (250, 350), (-250, 350)]
    p.shape(card, hexrgb("#e9e2d2"), w=5)
    p.fill([(60, -360), (260, -360), (260, 360), (90, 360)], hexrgb("#bdb4a3"), jitter=0.6, alpha=170)
    p.shape([(-210, -320), (210, -320), (210, -250), (-210, -250)], BLUE_D, w=3.5)
    for i in range(5):
        y = -170 + i * 110
        p.reseed(seed + i)
        p.shape(ellipse(-170, y, 26, 26, 14), (PALE, LIGHT_D, BLUE_D)[i % 3], w=3)
        p.dash_row([(-120, y - 8), (170, y - 8)], spacing=13, length=9, w=3.2, color=BLUE_D)
        p.dash_row([(-120, y + 18), (70 + (i % 3) * 30, y + 18)], spacing=13, length=9, w=3, color=PALE_D)
    if n_new:
        y = 410 - 60
        p.shape([(-230, y - 36), (230, y - 36), (230, y + 40), (-230, y + 40)], LIGHT, w=4)
        p.shape(ellipse(-170, y + 2, 26, 26, 14), BEEF, w=3)
        p.dash_row([(-120, y), (170, y)], spacing=13, length=9, w=3.4, color=brand.BLACK)
        p.sparkle(190, y - 20, 16)
    return p.done()


def beef(seed=831):
    """A fresh slab of beef on a wooden board, with marbling."""
    p = Part(700, 420, 350, 210, seed=seed)
    p.shape([(-320, 70), (320, 70), (330, 160), (-330, 160)], hexrgb("#6d5246"), w=5)
    slab = [(-260, 60), (-250, -50), (-150, -110), (60, -120), (200, -80), (270, 20), (250, 80)]
    p.mask("b", slab)
    p.fill(slab, BEEF, jitter=0.6)
    p.fill([(60, -140), (300, -140), (300, 100), (0, 100)], BEEF_D, clip="b", jitter=0.8, alpha=200)
    for k in range(5):
        p.ink([(-220 + k * 70, 30 - k * 12), (-160 + k * 70, -20), (-110 + k * 70, 10)], w=4, color=FAT, alpha=230)
    p.fill([(-200, -60), (-120, -90), (-110, -50), (-190, -30)], FAT, clip="b", jitter=0.6, alpha=200)
    p.outline(slab, w=5, gaps=2)
    p.sparkle(-120, -70, 15)
    return p.done()


def slicing(seed=841):
    """Close-up on the board: the slab, the knife blade across it, thin slices curling away."""
    p = Part(900, 560, 450, 280, seed=seed)
    p.shape([(-420, 120), (420, 120), (430, 240), (-430, 240)], hexrgb("#6d5246"), w=5)
    p.shape([(-330, 130), (-320, -20), (-200, -80), (10, -90), (120, -60), (140, 130)], BEEF, w=5)
    p.fill([(-40, -100), (160, -100), (160, 130), (-60, 130)], BEEF_D, jitter=0.8, alpha=200)
    for k in range(4):
        p.ink([(-290 + k * 70, 80 - k * 20), (-230 + k * 70, 30), (-180 + k * 70, 60)], w=4, color=FAT, alpha=230)
    for k in range(3):                                                   # slices peeling off to the right
        x = 150 + k * 80
        p.shape([(x, 100 - k * 30), (x + 90, 70 - k * 30), (x + 100, 100 - k * 30), (x + 10, 128 - k * 30)], BEEF if k % 2 else hexrgb("#d9627a"), w=3.5)
        p.fill([(x + 20, 100 - k * 30), (x + 70, 86 - k * 30), (x + 76, 100 - k * 30)], FAT, jitter=0.4, alpha=200)
    return p.done()


def knife_blade(seed=851):
    p = Part(900, 200, 120, 100, seed=seed, pivot=(0, 0))
    p.shape([(0, -30), (620, -34), (760, 10), (0, 40)], PALE_D, w=4)
    p.fill([(0, 0), (700, 0), (740, 10), (0, 30)], PALE, jitter=0.4, alpha=210)
    p.shape([(-120, -34), (10, -38), (10, 46), (-120, 44)], WOOD, w=4.5)
    p.sparkle(560, -14, 20)
    return p.done()


def dish(n: int, sauce: bool, seed=861):
    """The plate with n overlapping slices laid in a ring, and (sauce) criss-crossed lines of sauce over them."""
    p = Part(560, 300, 280, 150, seed=seed)
    p.shape(ellipse(0, 20, 250, 56, 30), PALE, w=4.5)
    p.shape(ellipse(0, 16, 196, 40, 30), PALE_D, w=2.5)
    for i in range(n):
        a = i / 9 * 2 * math.pi
        cx, cy = 118 * math.cos(a), 16 + 24 * math.sin(a)
        p.reseed(seed + i)
        p.shape(ellipse(cx, cy, 64, 18, 14, rot=a * 0.2), BEEF if i % 2 else hexrgb("#d9627a"), w=3)
        p.fill(ellipse(cx + 10, cy - 2, 26, 6, 10), FAT, jitter=0.3, alpha=200)
    if sauce:
        for k in range(7):
            p.ink([(-150 + k * 36, 4), (-120 + k * 36, 36)], w=4.5, color=hexrgb("#f7e8b8"))
            p.ink([(150 - k * 36, 0), (110 - k * 36, 40)], w=4.5, color=hexrgb("#f7e8b8"))
    p.sparkle(-160, 4, 14)
    return p.done()


def sauce_bag(seed=871):
    """A piping bag of sauce, tip down; drops fall from it."""
    p = Part(300, 520, 150, 80, seed=seed, pivot=(0, 0))
    p.shape([(-90, 0), (90, 0), (30, 340), (0, 400), (-30, 340)], hexrgb("#f7e8b8"), w=4.5)
    p.fill([(20, 0), (100, 0), (40, 340), (14, 340)], hexrgb("#c9b987"), jitter=0.5, alpha=200)
    p.ink([(-70, 30), (-12, 300)], w=3, color=PALE, alpha=200)
    p.shape([(-30, 340), (30, 340), (10, 420), (-10, 420)], LIGHT_D, w=4)
    p.sparkle(-50, 60, 14)
    return p.done()


def painting(seed=881):
    """A framed old-master painting: two robed figures in red and white under a green sky, ultramarine shade."""
    p = Part(620, 760, 310, 380, seed=seed)
    frame = [(-280, -340), (280, -340), (280, 340), (-280, 340)]
    p.shape(frame, hexrgb("#8a5a2e"), w=6)
    p.ticks(frame, n=40, length=(6, 12), w=1.8, color=FINE, alpha=170)
    inner = [(-230, -290), (230, -290), (230, 290), (-230, 290)]
    p.shape(inner, hexrgb("#1c3f4a"), w=4)
    p.fill([(-230, 100), (230, 100), (230, 290), (-230, 290)], hexrgb("#17283a"), jitter=0.4)
    for sx, col in ((-1, BEEF), (1, PALE)):                              # one robe red, one white
        cx = sx * 90
        p.shape([(cx - 60, 40), (cx + 60, 40), (cx + 100, 290), (cx - 100, 290)], col, w=4)
        p.fill([(cx + 10, 40), (cx + 70, 40), (cx + 100, 290), (cx + 20, 290)], BEEF_D if sx < 0 else PALE_D, jitter=0.5, alpha=190)
        p.shape(ellipse(cx, -10, 44, 52, 16), GSK, w=4)
        p.shape([(cx - 52, -30), (cx, -78), (cx + 54, -30), (cx + 40, -10), (cx - 40, -10)], INK if sx < 0 else WOOD, w=3.5)
    p.shape(ellipse(0, -200, 50, 50, 20), LIGHT, w=3.5)
    p.sparkle(-18, -218, 18)
    return p.done()


def homepage(stage_n: int, seed=901):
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


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "c_heads": {e: countess_head(e) for e in ("neutral", "blink", "talk", "shock", "joy")},
        "c_body": countess_body(), "c_arm": countess_arm(None), "c_point": countess_arm("point"),
        "g_heads": {e: cipriani_head(e) for e in ("neutral", "blink", "talk", "shock", "smug")},
        "g_body": cipriani_body(), "g_arm": cipriani_arm(None), "g_knife": cipriani_arm("knife"),
        "g_plate": cipriani_arm("plate"), "g_shrug": cipriani_arm("shrug"),
        "bar": bar_back(), "counter": bar_counter(), "kitchen": kitchen_back(), "block": block(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "plate0": empty_plate(), "note": note(), "menu0": menu(0), "menu1": menu(1), "beef": beef(),
        "slicing": slicing(), "knife": knife_blade(), "bag": sauce_bag(), "painting": painting(),
        "dish": [dish(n, False) for n in range(0, 10)], "dish_s": dish(9, True),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["bar_b"], P["kitchen_b"] = P["bar"].blurred(6), P["kitchen"].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def countess(P, t, expr="neutral", arm=None, at=(560, 790), pop=0.0, tilt=0.0, chin=0.0, blinkable=True):
    breathe = math.sin(t * 2 * math.pi / 3.4)
    bm = T(*at) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr == "neutral" and (t % 3.6) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.1)) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["c_body"], bm), Draw(P["c_heads"][expr], hm)]
    if arm:
        out.append(Draw(P[arm], bm @ T(150, 120) @ Rot(-4 + 3 * math.sin(t * 1.6))))
    return out


def cipriani(P, t, expr="neutral", arm=None, at=(560, 800), pop=0.0, lean=0.0, blinkable=True):
    breathe = math.sin(t * 2 * math.pi / 2.9 + 1)
    bm = T(*at) @ Rot(lean) @ S(1, 1 + 0.01 * breathe)
    if blinkable and expr == "neutral" and (t % 3.1) < 0.11:
        expr = "blink"
    out = [Draw(P["g_body"], bm), Draw(P["g_heads"][expr], bm @ T(0, -4 + 2 * breathe) @ Rot(-1.2 * math.sin(t * 1.3)) @ S(1 + pop))]
    if arm:
        out.append(Draw(P[arm], bm @ T(230, 130) @ Rot(-6 + 3 * math.sin(t * 2))))
    return out


def bar_set(P, t, blurred=False):
    return [Draw(P["bar_b"] if blurred else P["bar"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 300), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 2.2))]


def kitchen_set(P, t, blurred=False):
    return [Draw(P["kitchen_b"] if blurred else P["kitchen"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(320, 360), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS ═════════════════════════════════════════════════════════════════════════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
LAST = len(VO["lines"]) - 1
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == LAST and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    CT = lambda y=1180: Draw(P["counter"], T(200, y))
    BL = lambda y=1180: Draw(P["block"], T(200, y))

    def s_wide_order(t, k):                              # frame 0: both at the bar, empty plate, barman frozen with a glass
        return bar_set(P, t) + countess(P, t, "neutral", "c_point", at=(270, 900), blinkable=False) + cipriani(
            P, t, "shock" if k < 0.5 else "neutral", at=(800, 900), blinkable=False) + [CT(1260),
            Draw(P["plate0"], T(330, 1240))]

    def s_c_order(t, k):
        return bar_set(P, t, True) + countess(P, t, "talk" if talking(t, 0) else "neutral", "c_point", at=(540, 980), pop=pulse(k * 2, 0.04),
                                              blinkable=False) + [CT(1330)]

    def s_note(t, k):
        a = spring(k * 2.4)
        return bar_set(P, t, True) + [CT(1050), Draw(P["note"], T(540, 760 + (1 - a) * 900) @ Rot(-6 + 7 * a) @ S(0.95))]

    def s_menu(t, k):
        sl = ease(min(1, k * 2))
        return bar_set(P, t, True) + [CT(1050), Draw(P["menu0"], T(540 + 600 * (1 - sl), 700) @ Rot(-4 + 4 * math.sin(t * 2) * 0.3) @ S(1.15))]

    def s_g_think(t, k):
        return bar_set(P, t, True) + cipriani(P, t, "shock" if k < 0.3 else "neutral", at=(540, 900), pop=pulse(k * 2.4, 0.05),
                                              blinkable=False) + [CT(1330)]

    def s_two_shrug(t, k):
        return bar_set(P, t) + countess(P, t, "neutral", "c_arm", at=(250, 920)) + cipriani(P, t, "talk" if talking(t, 2) else "neutral",
                                                                                              "g_shrug", at=(790, 920)) + [CT(1290)]

    def s_c_react(t, k):
        return bar_set(P, t, True) + countess(P, t, "shock" if k < 0.7 else "neutral", at=(540, 980), blinkable=False,
                                              pop=pulse(k * 2, 0.06), chin=4 if k < 0.7 else 0) + [CT(1330)]

    def s_kitchen_wide(t, k):
        return kitchen_set(P, t) + cipriani(P, t, "neutral", "g_knife", at=(560, 800)) + [BL(1150), Draw(P["beef"], T(430, 1130) @ S(0.9))]

    def s_slicing(t, k):
        sw = math.sin(k * 14) * 0.5 + 0.5
        return kitchen_set(P, t, True) + [BL(1000), Draw(P["slicing"], T(540, 820) @ S(1.1)),
                                         Draw(P["knife"], T(250 + 40 * sw, 560 + 80 * sw) @ Rot(8 + 6 * sw) @ S(1.05))]

    def s_laying(t, k):
        n = min(9, int(k * 11))
        return kitchen_set(P, t, True) + [BL(1000), Draw(P["dish"][n], T(540, 820) @ S(1.65))]

    def s_g_sauce(t, k):
        return kitchen_set(P, t, True) + cipriani(P, t, "talk" if talking(t, 4) else "neutral", at=(540, 900), pop=pulse(k * 2, 0.03)) + [
            BL(1330), Draw(P["dish_s"] if k > 0.55 else P["dish"][9], T(620, 1260) @ S(0.8)),
            Draw(P["bag"], T(760 + 30 * math.sin(k * 6), 990 + 30 * k) @ Rot(18 + 6 * math.sin(k * 6)) @ S(0.7))]

    def s_g_idea(t, k):
        return kitchen_set(P, t, True) + cipriani(P, t, "smug" if k > 0.4 else "neutral", "g_plate", at=(520, 910), blinkable=False,
                                                  pop=pulse(max(0, k - 0.4) * 2, 0.05)) + [BL(1340)]

    def s_painting(t, k):
        a = spring(k * 2.2)
        return bar_set(P, t, True) + [Draw(P["painting"], T(540, 720 + (1 - a) * 700) @ Rot(-3 + 3 * a + 1.5 * math.sin(t * 1.2)) @ S(1.35)),
                                      Draw(P["dish"][9], T(240 + 700 * (1 - a), 1160) @ S(0.8))] + [CT(1500)]

    def s_g_plate_up(t, k):
        return bar_set(P, t) + cipriani(P, t, "smug", "g_plate", at=(540, 880), blinkable=False, lean=-2 + 2 * math.sin(k * 3)) + [
            Draw(P["painting"], T(860, 560) @ S(0.6) @ Rot(3)), CT(1250), Draw(P["dish_s"], T(780, 1160) @ S(0.62))]

    def s_name_stage(t, k):
        a = spring(k * 2)
        return stage_set(P, t) + [Draw(P["dish_s"], T(540, 1000 - 40 * a + 10 * math.sin(t * 2)) @ Rot(4 * math.sin(t * 1.3)) @ S(1.25 + 0.2 * k))]

    def s_c_taste(t, k):
        return bar_set(P, t, True) + countess(P, t, "joy" if k > 0.35 else "neutral", at=(540, 980), blinkable=False,
                                              pop=pulse(max(0, k - 0.35) * 2.4, 0.07), tilt=3 * spring(k * 2)) + [
            CT(1330), Draw(P["dish_s"], T(540, 1250) @ S(0.8))]

    def s_two_toast(t, k):
        return bar_set(P, t) + countess(P, t, "joy", "c_arm", at=(250, 920), blinkable=False) + cipriani(
            P, t, "smug", "g_plate", at=(790, 920), blinkable=False, pop=pulse(k * 2, 0.03)) + [CT(1290),
            Draw(P["dish_s"], T(330, 1230) @ S(0.7))]

    def s_many(t, k):
        items = stage_set(P, t)
        for i in range(7):
            d = spring(max(0, k * 3.2 - i * 0.28))
            row, col = divmod(i, 3)
            items.append(Draw(P["dish_s"], T(540 + (col - 1) * 330 * d, 760 + row * 330 * d + (1 - d) * 900) @ S(0.62)))
        return items

    def s_g_stage(t, k):
        return stage_set(P, t) + cipriani(P, t, "smug", at=(540, 840), blinkable=False, pop=pulse(k * 3, 0.03)) + [
            Draw(P["plinth"], T(540, 1250)), Draw(P["dish_s"], T(300, 1190) @ S(0.55)), Draw(P["dish_s"], T(790, 1190) @ S(0.55))]

    def s_menu_new(t, k):
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["menu1"] if k > 0.35 else P["menu0"], T(540, 800 + (1 - a) * 800) @ Rot(-2 + 2 * math.sin(t * 1.4)) @ S(1.15))]

    def s_home1(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_home2(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][6], T(540, 960) @ Rot(-1 + 2 * math.sin(t * 1.2)) @ S(0.78 + 0.05 * k))]

    wide, mid = (560, 1060, 0.88, 0), (600, 820, 1.5, -0.6)
    close = (560, 600, 2.05, -1.2)
    a8 = L[8][0]
    return [
        (0.0, 2.3, s_wide_order, (540, 1090, 0.9, 0), (540, 1070, 1.0, 0), "bar"),
        (2.3, L[0][1] + 0.05, s_c_order, (560, 660, 2.0, -1), (560, 690, 2.2, 1), "bar"),
        (L[1][0], 6.4, s_note, (540, 800, 1.3, -1), (540, 780, 1.45, 1), "bar"),
        (6.4, L[2][0] + 0.0, s_menu, (540, 800, 1.3, 1), (540, 790, 1.5, -1), "bar"),
        (L[2][0], 11.0, s_g_think, close, (560, 610, 2.25, 1), "bar"),
        (11.0, 12.8, s_two_shrug, (540, 1040, 1.0, 0), (540, 1020, 1.12, 0), "bar"),
        (12.8, L[3][0], s_c_react, (570, 660, 1.95, 1), (560, 680, 2.2, -1), "bar"),
        (L[3][0], 16.8, s_kitchen_wide, (560, 1000, 0.95, 0), (560, 980, 1.05, 0), "kitchen"),
        (16.8, L[4][0], s_slicing, (540, 940, 1.05, 0), (540, 920, 1.3, -1), "kitchen"),
        (L[4][0], 21.5, s_laying, (540, 920, 1.1, 0), (540, 900, 1.3, 0), "kitchen"),
        (21.5, L[5][0], s_g_sauce, (540, 800, 1.5, -1), (540, 800, 1.8, 1), "kitchen"),
        (L[5][0], 25.4, s_g_idea, close, (540, 620, 2.2, 1), "kitchen"),
        (25.4, 27.2, s_painting, (540, 900, 1.05, 0), (540, 880, 1.2, 0), "bar"),
        (27.2, L[6][0], s_g_plate_up, (540, 1000, 1.0, 0), (540, 960, 1.15, 0), "bar"),
        (L[6][0], 31.2, s_name_stage, (540, 980, 1.0, -1), (540, 960, 1.15, 1), "stage"),
        (31.2, 33.2, s_c_taste, (560, 660, 2.0, -1), (560, 680, 2.2, 1), "bar"),
        (33.2, L[7][0], s_two_toast, (540, 1040, 1.0, 0), (540, 1020, 1.1, 0), "bar"),
        (L[7][0], L[8][0], s_many, (540, 1000, 0.9, 0), (540, 960, 1.05, 0), "stage"),
        (L[8][0], 40.9, s_g_stage, (540, 1000, 0.95, 0), (540, 960, 1.1, 0), "stage"),
        (40.9, L[9][0], s_menu_new, (540, 960, 1.0, 0), (540, 940, 1.15, 0), "stage"),
        (L[9][0], L[9][0] + 3.2, s_home1, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (L[9][0] + 3.2, CTA_START, s_home2, (540, 940, 1.05, 0), (540, 930, 1.12, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"countess", "raw", "meat.", "Cipriani.", "paper", "Carpaccio.", "Carpaccio,", "name.", "answer", "one"}


def chunks():
    out, cur = [], []
    for w in [w for w in VO["words"] if w["line"] < LAST]:
        cur.append(w)
        if w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13:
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
    cam = Cam(*(c0[j] + (c1[j] - c0[j]) * ease(k) for j in range(4)))
    prev_loc = SH[i - 1][5] if i else loc
    if t - a < 0.25 and prev_loc == loc:
        cam.zoom *= 1 + pulse(t - a, 0.035, decay=12)
    img = compose(fn(t, k), cam, bg=brand.BLACK)
    if i and prev_loc != loc and t - a < WHIP:
        img = img.filter(ImageFilter.GaussianBlur(14 * (1 - (t - a) / WHIP)))
    img = fin(img, t)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, int((t - st) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None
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
        print("wrote", REEL / "contact.jpg", len(SH), "shots")
        return
    n = int(END * FPS)
    if mode == "chunk":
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
    sfx.mux(REEL, [(s[0], s[1], s[5]) for s in shots(None)], cta_start=CTA_START, cta_hit=CTA_HIT)
    print("wrote", REEL / "out.mp4")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stills")
