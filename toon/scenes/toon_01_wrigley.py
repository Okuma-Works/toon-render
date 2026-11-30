"""toon-01-wrigley: "He gave away the thing that made him rich" (~62 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-01-wrigley/story.md. Sources: sources/toon-01-wrigley.md.
Voice: reels/toon-01-wrigley/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.

Usage (from repos/content/toon):  python -P scenes/toon_01_wrigley.py [stills|video]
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
import test_wrigley as W  # noqa: E402  (the Wrigley cast, street set and palette from the approved style test)
from cta import CTACard  # noqa: E402
from kit import Part, ellipse, hexrgb  # noqa: E402
from render import FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose, ease, pulse, spring  # noqa: E402

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-01-wrigley"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = W.BLUE, W.BLUE_D, W.BLUE_L
SKIN, SKIN_D, SKIN_L = W.SKIN, W.SKIN_D, W.SKIN_L
PALE, PALE_D, LIGHT, GOLD_D = W.PALE, W.PALE_D, W.LIGHT, W.GOLD_D
VIOLET, LILAC, WALL, WALL_D = W.VIOLET, W.LILAC, W.WALL, W.WALL_D
APRON = brand.WARM_WHITE
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


# ══ CAST: the shopkeeper (thin, tall, long nose, handlebar moustache, comb-over) ══════════════

def sk_head(expr: str, seed=211):
    """expr: neutral | blink | talk | greedy | shock"""
    p = Part(560, 820, 280, 760, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.2, "greedy": 0.5}.get(expr, 0.0)
    face = [(-120, -640), (-160, -560), (-175, -440), (-170, -320), (-160, -200), (-140, -110), (-95, -40),
            (0, 0 + jaw * 30), (95, -40), (140, -112), (162, -204), (172, -322), (176, -440), (160, -560),
            (120, -640), (0, -668)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 176, -400, 26, 46, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -700), (240, -700), (240, 60), (-30, 60), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-150, -560), (-90, -600), (-70, -520), (-130, -480)], SKIN_L, clip="face", jitter=0.8)
    # comb-over: three strands across a bald dome, side tufts with barbed edges
    for k, y in enumerate((-640, -615, -590)):
        p.ink([(-130, y + 20), (-40, y - 8), (60, y - 4), (120, y + 14)], w=4.5, wobble=0.4)
    for sx in (-1, 1):
        p.fill([(sx * 150, -560), (sx * 178, -520), (sx * 180, -440), (sx * 160, -470), (sx * 150, -520)], INK, jitter=1.4)
    # eyes: hooded, bags; greedy = small pupils locked sideways; shock = big lilac discs
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * 58, -430
        p.ink([(cx - 26, cy + 26), (cx, cy + 32), (cx + 26, cy + 24)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 26, cy), (cx, cy + 8), (cx + 26, cy)], w=6.5)
        else:
            ry, rx = (24, 30) if expr == "shock" else (13, 24)
            p.shape(ellipse(cx, cy, rx, ry, 16), LILAC, w=3)
            pr = 3 if expr == "shock" else 6.5
            off = 9 if expr == "greedy" else 0
            p.fill(ellipse(cx + off, cy + 1, pr, pr, 10), INK, jitter=0)
            if expr != "shock":
                p.fill([(cx - rx - 5, cy - ry - 20), (cx + rx + 5, cy - ry - 20), (cx + rx + 5, cy - ry + 5),
                        (cx - rx - 5, cy - ry + 5)], SKIN if sx < 0 else SKIN_D, jitter=0.4)
            p.ink([(cx - rx - 4, cy - ry + 5), (cx, cy - ry + 9), (cx + rx + 4, cy - ry + 4)], w=6.5)
        lift = {"shock": -26, "greedy": 8}.get(expr, 0)
        p.ink([(cx - sx * 34, cy - 48 + lift), (cx, cy - 58 + lift - (6 if expr == "greedy" and sx > 0 else 0)),
               (cx + sx * 36, cy - 50 + lift)], w=9, taper=(0.15, 0.5))
    # the long nose, hooked, with a light ridge
    p.reseed(seed + 20)
    nose = [(-14, -410), (14, -410), (40, -300), (58, -250), (40, -228), (0, -226), (-30, -240), (-24, -300)]
    p.mask("nose", nose)
    p.fill(nose, SKIN, jitter=0)
    p.fill([(16, -420), (80, -420), (80, -220), (12, -230)], SKIN_D, clip="nose", jitter=0.5)
    p.ink([(-24, -300), (-30, -242), (0, -226), (40, -228), (58, -252)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 14 + 8, -232, 6, 4, 8), INK, jitter=0)
    # mouth (under the moustache): open shapes drop the jaw
    p.reseed(seed + 30)
    dy = jaw * 30
    if expr in ("talk", "shock", "greedy"):
        mw = {"talk": 46, "shock": 40, "greedy": 70}[expr]
        mouth = [(-mw, -176), (0, -170), (mw, -176), (mw * 0.7, -150 + dy * 0.6), (0, -138 + dy), (-mw * 0.7, -150 + dy * 0.6)]
        p.mask("mouth", mouth, jitter=0.3)
        p.fill(mouth, FINE, jitter=0)
        p.fill(ellipse(0, -142 + dy, mw * 0.6, 12, 12), hexrgb("#d9576a"), clip="mouth", jitter=0)
        for x in np.linspace(-mw * 0.7, mw * 0.7, 5)[:-1]:
            p.fill([(x + 2, -174), (x + mw * 0.33, -174), (x + mw * 0.33, -160), (x + 2, -160)], PALE, clip="mouth", jitter=0.2)
        p.ink(mouth + [mouth[0]], w=5, taper=(0.1, 0.1))
    else:
        p.ink([(-40, -166), (0, -160), (42, -168)], w=5)
    p.ink([(-46, -110 + dy), (0, -98 + dy), (46, -112 + dy)], w=3.5, color=FINE)            # chin crease
    # handlebar moustache: solid ink, barbed, curling up at the tips
    p.reseed(seed + 40)
    for sx in (-1, 1):
        stache = [(0, -214), (sx * 50, -222), (sx * 100, -206), (sx * 130, -226), (sx * 136, -252), (sx * 120, -238),
                  (sx * 96, -186), (sx * 46, -180), (0, -192)]
        p.fill(stache, INK, jitter=1.6)
        for k in range(6):
            x = sx * (16 + k * 18)
            p.ink([(x, -186 + abs(x) * 0.02), (x + sx * 6, -176)], w=2.6)
    p.reseed(seed + 50)
    p.ticks(ellipse(-110, -260, 40, 40, 12), n=10, length=(3, 6), w=1.7, color=FINE, alpha=140)
    p.outline(face, w=5.2, gaps=3)
    return p.done()


def sk_body(seed=231):
    """Thin, long torso behind his counter: shirt with sleeve garters, apron, string tie. Pivot = neck."""
    p = Part(700, 900, 350, 80, seed=seed, pivot=(0, 0))
    p.shape([(-50, -30), (50, -30), (58, 50), (-58, 50)], SKIN_D, w=4)
    shirt = [(-46, 14), (-170, 70), (-230, 170), (-250, 820), (250, 820), (230, 170), (170, 70), (46, 14)]
    p.mask("shirt", shirt)
    p.fill(shirt, PALE, jitter=0)
    p.fill([(60, -10), (300, -10), (300, 840), (20, 840), (90, 300)], PALE_D, clip="shirt", jitter=1.0)
    for sx in (-1, 1):                                                    # sleeve garters in the light colour
        p.fill([(sx * 180, 330), (sx * 252, 316), (sx * 252, 352), (sx * 180, 366)], LIGHT, clip="shirt", jitter=0.4)
        p.ink([(sx * 180, 330), (sx * 252, 316)], w=2.5, color=FINE)
    p.outline(shirt, w=5, gaps=3)
    apron = [(-150, 260), (150, 260), (175, 840), (-175, 840)]
    p.mask("apron", apron)
    p.fill(apron, APRON, jitter=0)
    p.fill([(40, 240), (220, 240), (220, 860), (0, 860)], PALE_D, clip="apron", jitter=0.8)
    p.dash_row([(-140, 280), (0, 284), (140, 280)], spacing=10, length=5, w=2, color=BLUE_D, angle=1.4)
    p.outline(apron, w=4.5)
    p.ink([(-150, 262), (-60, 70)], w=3.5)
    p.ink([(150, 262), (60, 70)], w=3.5)
    p.ink([(0, 40), (-10, 200)], w=4)                                     # string tie
    p.ink([(0, 40), (12, 190)], w=4)
    p.shape(ellipse(0, 40, 14, 12, 10), BLUE, w=3)
    return p.done()


def sk_arm(prop: str | None, seed=241):
    """Shopkeeper's lit arm reaching forward, holding `prop` (tin | gum | None). Pivot = shoulder."""
    p = Part(620, 560, 140, 140, seed=seed, pivot=(0, 0))
    sleeve = W.tube([(0, 0), (90, 120), (200, 170), (330, 160)], [110, 100, 90, 80])
    p.shape(sleeve, PALE, w=4.5)
    p.fill(W.tube([(150, 150), (330, 164)], [36, 30]), PALE_D, jitter=0.5)
    p.fill([(70, 96), (120, 74), (134, 112), (84, 134)], LIGHT, jitter=0.4)          # garter
    p.shape([(320, 120), (372, 116), (388, 196), (330, 206)], SKIN, w=4)
    if prop == "tin":
        p.shape([(360, 40), (440, 40), (444, 200), (356, 200)], LIGHT, w=4)
        p.fill([(352, 96), (448, 96), (448, 150), (352, 150)], BLUE, jitter=0.4)
        p.shape(ellipse(400, 40, 42, 12, 16), PALE, w=3.5)
        p.sparkle(372, 34, 12)
    elif prop == "gum":
        for k in range(4):
            p.shape([(360 + k * 6, 60 + k * 22), (470 + k * 6, 56 + k * 22), (472 + k * 6, 76 + k * 22), (362 + k * 6, 80 + k * 22)],
                    PALE if k % 2 else LIGHT, w=3)
    W.hand_fingers(p, 352, 110, 4, 74, 22, lit=True)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def shop_back(seed=301):
    """General store at night: dark wall, shelves of jars and tins, a hanging lamp, a window with the moon."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    # window, right: night sky and a moon
    win = [(1010, 140), (1420, 140), (1420, 760), (1010, 760)]
    p.shape([(990, 120), (1440, 120), (1440, 780), (990, 780)], BLUE_D, w=5)
    p.fill(win, W.SKY, jitter=0.3)
    p.shape(ellipse(1300, 290, 52, 52, 26), PALE, w=3)
    p.ink([(1215, 140), (1215, 760)], w=6)
    p.ink([(1010, 450), (1420, 450)], w=6)
    # shelves with jars and tins
    for row, y in enumerate((300, 560, 820)):
        p.reseed(seed + row)
        p.shape([(-480, y), (940, y), (940, y + 30), (-480, y + 30)], WOOD, w=4)
        p.ticks([(-470, y + 4), (930, y + 4), (930, y + 26), (-470, y + 26)], n=30, length=(6, 12), w=1.6, angle=0.03,
                color=FINE, alpha=170)
        x = -460
        while x < 900:
            kind = int(p.rng.random() * 3)
            h = 90 + p.rng.random() * 70
            w = 60 + p.rng.random() * 30
            if kind == 0:                                     # glass jar with a light lid
                p.shape([(x, y - h), (x + w, y - h), (x + w + 4, y), (x - 4, y)], PALE_D, w=3)
                p.fill([(x, y - h - 18), (x + w, y - h - 18), (x + w, y - h), (x, y - h)], LIGHT, jitter=0.3)
            elif kind == 1:                                   # ultramarine tin
                p.shape([(x, y - h * 0.8), (x + w, y - h * 0.8), (x + w, y), (x, y)], BLUE_D, w=3)
                p.fill([(x, y - h * 0.5), (x + w, y - h * 0.5), (x + w, y - h * 0.3), (x, y - h * 0.3)], PALE, jitter=0.3)
            else:                                             # sack
                p.shape([(x, y), (x + w * 0.2, y - h * 0.9), (x + w * 0.8, y - h * 0.95), (x + w, y)], APRON, w=3)
                p.dash_row([(x + 8, y - h * 0.6), (x + w - 8, y - h * 0.62)], spacing=8, length=4, w=1.8, color=FINE)
            x += w + 20 + p.rng.random() * 30
    # hanging lamp with a glint, and its light on the wall
    p.reseed(seed + 9)
    p.fill(ellipse(240, 160, 330, 260, 30), LIGHT, jitter=0, alpha=40)
    p.ink([(240, -120), (240, 70)], w=4)
    p.shape([(190, 70), (290, 70), (320, 150), (160, 150)], BLUE_D, w=4)
    p.shape(ellipse(240, 170, 30, 26, 14), LIGHT, w=3)
    p.sparkle(232, 162, 18)
    return p.done()


def shop_counter(seed=321):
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
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#ffd27a"), w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], VIOLET, jitter=0.5, alpha=170)
    return p.done()


def stage(seed=341, light=LIGHT):
    """The Okuma stage: studio black, a floor ellipse, the light pooling behind the object."""
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=361):
    """What Wrigley stands behind on the stage: a studio-black block with a machined ultramarine edge."""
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

def soap_box(seed=401):
    p = Part(360, 260, 180, 130, seed=seed)
    p.shape([(-150, -60), (110, -60), (150, -100), (-110, -100)], PALE, w=4)
    p.shape([(-150, -60), (110, -60), (110, 90), (-150, 90)], APRON, w=4.5)
    p.shape([(110, -60), (150, -100), (150, 50), (110, 90)], PALE_D, w=4)
    p.shape([(-110, -30), (70, -30), (70, 50), (-110, 50)], BLUE, w=3.5)
    p.dots([(-100, -20), (60, -20), (60, 40), (-100, 40)], n=14, r=(2.5, 4.5), color=PALE)
    return p.done()


def tin(seed=411, scale=1.0):
    p = Part(220, 300, 110, 160, seed=seed)
    p.shape([(-70, -110), (70, -110), (74, 110), (-74, 110)], LIGHT, w=4.5)
    p.fill([(30, -120), (90, -120), (90, 120), (34, 120)], GOLD_D, jitter=0.4, alpha=170)
    p.fill([(-80, -40), (80, -40), (80, 30), (-80, 30)], BLUE, jitter=0.4)
    p.ink([(-46, -12), (40, -12)], w=4, color=PALE)
    p.ink([(-50, 10), (46, 10)], w=3, color=PALE)
    p.shape(ellipse(0, -110, 72, 18, 18), PALE, w=4)
    p.sparkle(-40, -118, 15)
    return p.done()


def gum_bundle(seed=421):
    p = Part(340, 200, 170, 100, seed=seed)
    for k in range(5):
        y = -60 + k * 26
        p.shape([(-130 + k * 4, y), (120 + k * 4, y - 4), (124 + k * 4, y + 20), (-126 + k * 4, y + 24)],
                PALE if k % 2 else LIGHT, w=3)
        p.ink([(-80 + k * 4, y + 6), (-80 + k * 4, y + 18)], w=2, color=BLUE_D)
    p.ink([(-20, -70), (-30, 80)], w=5, color=BLUE)                                 # string tie round the bundle
    p.ink([(-10, -72), (0, 80)], w=5, color=BLUE)
    return p.done()


def pack(kind: str, seed=431):
    """An 1893-style gum pack, no brand text (props are pictures): 'fruit' = saffron, 'mint' = off-white + arrow."""
    p = Part(300, 520, 150, 260, seed=seed)
    body = [(-110, -220), (110, -220), (114, 220), (-114, 220)]
    p.mask("b", body)
    p.fill(body, LIGHT if kind == "fruit" else PALE, jitter=0)
    p.fill([(40, -240), (140, -240), (140, 240), (50, 240)], GOLD_D if kind == "fruit" else PALE_D, clip="b", jitter=0.5, alpha=180)
    if kind == "fruit":
        for k, (cx, cy) in enumerate(((-30, -40), (34, -10), (-10, 50))):
            p.shape(ellipse(cx, cy, 34, 30, 14), BLUE if k == 1 else PALE, w=3)
        p.fill([(-90, -190), (90, -190), (90, -150), (-90, -150)], BLUE_D, jitter=0.3)
    else:
        p.ink([(-70, 120), (60, -110)], w=12, color=BLUE)
        p.fill([(60, -110), (24, -84), (78, -72)], BLUE, jitter=0.3)
        p.fill([(-90, -190), (90, -190), (90, -150), (-90, -150)], BLUE, jitter=0.3)
    p.outline(body, w=5)
    p.sparkle(-80, -200, 16)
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
        ([(-360, -450), (360, -450), (360, -170), (-360, -170)], BLUE),                       # hero
        ([(-330, -410), (120, -410), (120, -370), (-330, -370)], brand.OFFWHITE),            # headline
        ([(-330, -330), (40, -330), (40, -300), (-330, -300)], brand.STEEL_L),
        ([(-330, -250), (-130, -250), (-130, -195), (-330, -195)], LIGHT),                     # button
        ([(-360, -130), (-20, -130), (-20, 160), (-360, 160)], brand.STEEL_D),               # cards
        ([(20, -130), (360, -130), (360, 160), (20, 160)], brand.STEEL_D),
    ]
    for i, (poly, col) in enumerate(blocks[:stage_n + 1] if stage_n >= 0 else []):
        p.reseed(seed + i)
        p.shape(poly, col, w=3.5)
    if stage_n >= 5:
        for y in (220, 270, 320):
            p.ink([(-340, y), (300, y)], w=5, color=brand.STEEL_D)
    return p.done()


def reaching_hand(seed, lit=True):
    p = Part(520, 300, 60, 150, seed=seed, pivot=(0, 0))
    p.shape(W.tube([(-60, 0), (120, -10), (300, 0)], [90, 84, 78]), PALE if lit else PALE_D, w=4)
    p.shape([(290, -40), (350, -44), (366, 40), (300, 44)], SKIN if lit else SKIN_D, w=4)
    W.hand_fingers(p, 340, -30, 4, 86, 22, lit=lit, angle=-0.25, spread=0.08)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "w_heads": {e: W.head(e) for e in ("neutral", "blink", "smug", "shock")},
        "w_body": W.body(), "w_arm_tin": W.arm_tin(), "w_arm_rest": W.arm_rest(),
        "sky": W.sky_layer(), "back": W.back_layer(), "awning": W.awning(), "cart": W.cart(), "street": W.street(),
        "pool_street": W.light_pool(), "puffs": [W.smoke_puff(s) for s in (91, 92, 93)],
        "sk_heads": {e: sk_head(e) for e in ("neutral", "blink", "talk", "greedy", "shock")},
        "sk_body": sk_body(), "sk_arm_tin": sk_arm("tin"), "sk_arm_gum": sk_arm("gum"), "sk_arm": sk_arm(None),
        "shop": shop_back(), "counter": shop_counter(), "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "soap": soap_box(), "tin": tin(), "gum": gum_bundle(), "pack_fruit": pack("fruit"), "pack_mint": pack("mint", 433),
        "home": [homepage(n) for n in range(-1, 6)],
        "hands": [reaching_hand(501 + i, lit=i % 2 == 0) for i in range(4)],
    }
    P["shop_b"] = P["shop"].blurred(6)
    P["back_b"], P["sky_b"] = P["back"].blurred(5), P["sky"].blurred(5)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def wrigley(P, t, expr="neutral", raise_k=0.0, at=(560, 770), blinkable=True, pop=0.0, tilt=0.0, chin=0.0):
    breathe = math.sin(t * 2 * math.pi / 3.2)
    bm = T(*at) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and (t % 3.7) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.5 * math.sin(t * 1.1) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    return [Draw(P["w_arm_rest"], bm @ T(-262, 150) @ Rot(-2 + 0.6 * breathe)),
            Draw(P["w_body"], bm),
            Draw(P["w_heads"][expr], hm),
            Draw(P["w_arm_tin"], bm @ T(262, 160) @ Rot(-50 + 50 * raise_k))]


def talking(t, line):
    """Lip flap from the word times of a spoken line: open in the middle of each word."""
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def shopkeeper(P, t, expr="neutral", arm=None, at=(560, 800), pop=0.0, lean=0.0):
    breathe = math.sin(t * 2 * math.pi / 2.9 + 1)
    bm = T(*at) @ Rot(lean) @ S(1, 1 + 0.01 * breathe)
    if expr == "neutral" and (t % 3.1) < 0.11:
        expr = "blink"
    out = [Draw(P["sk_body"], bm), Draw(P["sk_heads"][expr], bm @ T(0, -4 + 2 * breathe) @ Rot(-1.2 * math.sin(t * 1.3)) @ S(1 + pop))]
    if arm:
        out.append(Draw(P[arm], bm @ T(200, 140) @ Rot(-8 + 4 * math.sin(t * 2))))
    return out


def street_set(P, t, blurred=False):
    sky, back = (P["sky_b"], P["back_b"]) if blurred else (P["sky"], P["back"])
    items = [Draw(sky, T(0, 0), depth=0.3)]
    for i, puff in enumerate(P["puffs"]):
        ph = (t * 0.22 + i / 3) % 1
        items.append(Draw(puff, T(1030 + ph * 90, 300 - ph * 260) @ S(0.6 + ph * 0.8), depth=0.3, alpha=max(0, 1 - ph)))
    items += [Draw(back, T(0, 0), depth=0.65), Draw(P["street"], T(0, 1380), depth=0.8),
              Draw(P["pool_street"], T(560, 760), depth=0.7, alpha=0.42 + 0.04 * math.sin(t * 1.3)),
              Draw(P["awning"], T(0, 250 + math.sin(t * 3.1) * 2.5), depth=0.68)]
    return items


def shop_set(P, t, blurred=False):
    return [Draw(P["shop_b"] if blurred else P["shop"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 300), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 2.2))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, end, location, items(t, k), cam_from, cam_to) — times from the voice ══════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 11 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    def s_street_wide(t, k):
        return street_set(P, t) + wrigley(P, t) + [Draw(P["cart"], T(160, 1150))]

    def s_props_soap_tin(t, k):
        slide = ease(min(1, k * 2.2))
        return shop_set(P, t, blurred=True) + [Draw(P["counter"], T(200, 1040)),
                Draw(P["soap"], T(380, 1000)), Draw(P["tin"], T(1200 - 480 * slide, 930) @ Rot(-8 * (1 - slide)))]

    def s_wrigley_tin(t, k):
        rk = spring(k * 3.2) if k > 0 else 0
        return street_set(P, t, blurred=True) + wrigley(P, t, "smug" if k > 0.35 else "neutral", raise_k=rk) + [Draw(P["cart"], T(160, 1150))]

    def s_shop_wide(t, k):
        return shop_set(P, t) + shopkeeper(P, t, "neutral", "sk_arm") + [Draw(P["counter"], T(200, 1180)),
                Draw(P["soap"], T(420, 1150)), Draw(P["tin"], T(720, 1090))]

    def s_sk_greedy(t, k):
        push = ease(min(1, max(0, k - 0.3) * 2.5))
        return shop_set(P, t, blurred=True) + shopkeeper(P, t, "greedy", at=(540, 880), pop=pulse(k * 2.2, 0.05)) + [
            Draw(P["counter"], T(200, 1280)), Draw(P["soap"], T(380 - 520 * push, 1250) @ Rot(-20 * push)),
            Draw(P["tin"], T(720, 1190))]

    def s_sk_talk1(t, k):
        expr = "talk" if talking(t, 2) else "greedy"
        return shop_set(P, t, blurred=True) + shopkeeper(P, t, expr, "sk_arm_tin", at=(520, 900), lean=-3 * math.sin(k * 3)) + [
            Draw(P["counter"], T(200, 1300))]

    def s_w_shock(t, k):
        return street_set(P, t, blurred=True) + wrigley(P, t, "shock" if k < 0.75 else "smug", blinkable=False,
                                                         pop=pulse(k * 2.5, 0.08), chin=4 if k < 0.75 else -5) + [Draw(P["cart"], T(160, 1150))]

    def s_w_idea(t, k):
        expr = "smug"
        return street_set(P, t) + wrigley(P, t, expr, raise_k=spring(k * 2.5), tilt=4 * spring(k * 2)) + [Draw(P["cart"], T(160, 1150))]

    def s_cart_tins(t, k):
        items = street_set(P, t) + wrigley(P, t, "smug") + [Draw(P["cart"], T(160, 1150))]
        for i in range(6):                                      # tins drop onto the cart one by one
            d = k * 6 - i * 0.6
            if d > 0:
                y = 1100 - (1 - min(1, spring(d * 0.8))) * 500
                items.append(Draw(P["tin"], T(280 + i * 110, y) @ S(0.55)))
        return items

    def s_w_wink(t, k):
        return street_set(P, t, blurred=True) + wrigley(P, t, "blink" if 0.35 < k < 0.55 else "smug", blinkable=False,
                                                         pop=pulse(max(0, k - 0.35) * 2, 0.05)) + [Draw(P["cart"], T(160, 1150))]

    def s_gum_insert(t, k):
        drop = spring(max(0, k - 0.15) * 2.4)
        return shop_set(P, t, blurred=True) + [Draw(P["counter"], T(200, 1040)), Draw(P["tin"], T(540, 930) @ S(1.4)),
                Draw(P["gum"], T(560, 640 + 230 * drop) @ Rot(10 * (1 - drop)) @ S(1.3))]

    def s_handover(t, k):
        return shop_set(P, t) + shopkeeper(P, t, "neutral", "sk_arm_gum", at=(760, 820)) + wrigley(P, t, "smug", raise_k=0.8, at=(250, 860)) + [
            Draw(P["counter"], T(200, 1220))]

    def s_sk_talk2(t, k):
        expr = "talk" if talking(t, 5) else "greedy"
        toss = ease(min(1, k * 2))
        return shop_set(P, t, blurred=True) + shopkeeper(P, t, expr, "sk_arm_gum", at=(520, 900)) + [
            Draw(P["counter"], T(200, 1300)), Draw(P["tin"], T(300 - 400 * toss, 1200 - 300 * math.sin(toss * math.pi)) @ Rot(-200 * toss) @ S(0.8))]

    def s_w_react2(t, k):
        return street_set(P, t, blurred=True) + wrigley(P, t, "shock" if k < 0.5 else "smug", blinkable=False,
                                                         pop=pulse(k * 2, 0.07) + (pulse((k - 0.5) * 2, 0.06) if k > 0.5 else 0)) + [Draw(P["cart"], T(160, 1150))]

    def s_hands_gum(t, k):
        items = shop_set(P, t, blurred=True) + [Draw(P["counter"], T(200, 1180)), Draw(P["gum"], T(540, 1100) @ S(1.4))]
        for i, h in enumerate(P["hands"]):                       # hands rise from below the counter and grab at the gum
            d = spring(max(0, k * 1.6 - i * 0.16))
            x0 = (200, 900, 380, 720)[i]
            ang = (-62, -118, -78, -102)[i]
            y = 1950 - 560 * d
            items.append(Draw(h, T(x0, y) @ Rot(ang) @ S(0.8)))
        return items

    def s_drop_tins(t, k):
        items = street_set(P, t) + wrigley(P, t, "smug", raise_k=0.0) + [Draw(P["cart"], T(160, 1150))]
        for i in range(5):                                       # tins fly off the cart
            d = max(0, k * 3 - i * 0.25)
            items.append(Draw(P["tin"], T(300 + i * 120 + d * (200 + i * 60), 1100 - 600 * d + 900 * d * d) @ Rot(d * 300) @ S(0.55)))
        return items

    def s_cart_gum(t, k):
        items = street_set(P, t) + wrigley(P, t, "smug", raise_k=spring(k * 2) * 0.4) + [Draw(P["cart"], T(160, 1150))]
        for i in range(5):
            d = k * 5 - i * 0.5
            if d > 0:
                items.append(Draw(P["gum"], T(300 + i * 130, 1110 - (1 - min(1, spring(d * 0.8))) * 400) @ S(0.6)))
        return items

    def s_packs(t, k):
        a, b = spring(k * 2.2), spring(max(0, k - 0.3) * 2.2)
        return stage_set(P, t) + [Draw(P["pack_fruit"], T(360, 900 + (1 - a) * 900) @ Rot(-8 + 4 * math.sin(t * 2))),
                                  Draw(P["pack_mint"], T(720, 900 + (1 - b) * 900) @ Rot(7 + 4 * math.sin(t * 2 + 1)))]

    def s_w_proud(t, k):
        return stage_set(P, t) + wrigley(P, t, "smug", raise_k=0.0, at=(540, 820), tilt=3) + [Draw(P["plinth"], T(540, 1250)),
            Draw(P["pack_fruit"], T(330, 1140) @ S(0.6) @ Rot(-6)), Draw(P["pack_mint"], T(760, 1140) @ S(0.6) @ Rot(6))]

    def s_pack_spot(t, k):
        return stage_set(P, t) + [Draw(P["pack_mint"], T(540, 960) @ Rot(5 * math.sin(t * 1.4)) @ S(1.35 + 0.05 * k))]

    def s_w_stage(t, k):
        items = stage_set(P, t) + wrigley(P, t, "smug", raise_k=spring(k * 2) * 0.9, at=(540, 840)) + [Draw(P["plinth"], T(540, 1270))]
        for i in range(6):                                       # gum fans out across the plinth, one by one
            d = spring(max(0, k * 3 - i * 0.35))
            items.append(Draw(P["gum"], T(540 + (i - 2.5) * 130 * d, 1230 - 40 * d) @ Rot((i - 2.5) * 8 * d) @ S(0.45)))
        return items

    def s_w_close(t, k):
        return stage_set(P, t) + wrigley(P, t, "smug", raise_k=0.6, at=(540, 840), chin=-4 * spring(k * 2), pop=pulse(k * 3, 0.03)) + [
            Draw(P["plinth"], T(540, 1270))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    # (start, end, fn, cam_from, cam_to, location)  cams: (x, y, zoom, rot)
    wide_st, mid_st = (560, 1060, 0.88, 0), (600, 820, 1.5, -0.6)
    close_w = (600, 560, 2.05, -1.5)
    return [
        (0.0, 2.3, s_street_wide, wide_st, (560, 1020, 0.97, 0), "street"),
        (2.3, 4.3, s_props_soap_tin, (700, 1000, 1.7, 0), (680, 980, 1.85, 1), "shop"),
        (4.3, 6.2, s_wrigley_tin, mid_st, (630, 800, 1.6, 0.6), "street"),
        (6.2, 8.3, s_shop_wide, (560, 1000, 0.95, 0), (560, 980, 1.05, 0), "shop"),
        (8.3, 10.35, s_sk_greedy, (560, 600, 1.8, -1), (560, 620, 2.0, 1), "shop"),
        (10.35, 12.0, s_sk_talk1, (540, 520, 2.1, 1), (520, 540, 2.3, -1), "shop"),
        (12.0, 13.55, s_w_shock, close_w, (600, 560, 2.3, 1), "street"),
        (13.55, 16.0, s_w_idea, mid_st, (620, 820, 1.4, 0.5), "street"),
        (16.0, 18.7, s_cart_tins, (560, 1080, 0.9, 0), (560, 1060, 1.0, 0), "street"),
        (18.7, 20.5, s_w_wink, close_w, (590, 560, 2.2, -1), "street"),
        (20.5, 22.8, s_gum_insert, (560, 900, 1.6, 0), (560, 900, 1.8, 1), "shop"),
        (22.8, 24.7, s_handover, (540, 1000, 1.0, 0), (540, 980, 1.08, 0), "shop"),
        (24.7, 26.3, s_sk_talk2, (540, 540, 2.1, -1), (520, 560, 2.25, 1), "shop"),
        (26.3, 27.7, s_w_react2, close_w, (610, 560, 2.25, 1), "street"),
        (27.7, 30.3, s_hands_gum, (540, 1060, 1.1, 0), (540, 1060, 1.25, -1), "shop"),
        (30.3, 32.3, s_drop_tins, (560, 1000, 0.95, 0), (560, 1000, 1.02, 0), "street"),
        (32.3, 34.35, s_cart_gum, (560, 1060, 0.9, 0), (580, 1040, 1.05, 0), "street"),
        (34.35, 37.5, s_packs, (540, 980, 1.05, 0), (540, 960, 1.2, 0), "stage"),
        (37.5, 40.45, s_w_proud, (540, 1000, 0.95, 0), (540, 960, 1.1, 0), "stage"),
        (40.45, 45.3, s_pack_spot, (540, 960, 1.0, -2), (540, 940, 1.25, 2), "stage"),
        (45.3, 48.6, s_w_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (48.6, 51.5, s_w_close, (560, 560, 2.0, -1), (560, 560, 2.2, 1), "stage"),
        (51.5, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"1891.", "free", "gum.", "gum?", "1893,", "first,", "130"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 11]                    # the CTA card carries the last line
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
    # punch-in at the very start of each shot (snap, overshoot) unless it's a location change (whip)
    prev_loc = SH[i - 1][5] if i else loc
    if t - a < 0.25 and prev_loc == loc:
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
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(REEL / "silent.mp4"), "-i", str(REEL / "vo.mp3"),
                    "-filter_complex", "[1:a]apad,aformat=channel_layouts=stereo,volume=1.0[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(REEL / "out.mp4")], check=True)
    print("wrote", REEL / "out.mp4")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stills")
