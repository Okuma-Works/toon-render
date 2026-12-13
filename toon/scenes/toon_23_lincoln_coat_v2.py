"""toon-23-lincoln-coat-v2 (redo: opens on the three lawyers, a send line on the card, the mock broken up): "Judged by his coat, brief unread" (~57 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-23-lincoln-coat/story.md. Sources: sources/toon-23-lincoln-coat.md.
Voice: reels/toon-23-lincoln-coat/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Abraham Lincoln in 1855 and as president, George Harding, Edwin Stanton; all historical, all long dead), new sets (a hotel
corridor, Cincinnati by night, a courtroom, the War Office). Light colour of this story: jade (gas lamps, windows, the brief's seal).

Usage (from toon-render/toon):  python -P scenes/toon_23_lincoln_coat.py [stills|video]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand  # noqa: E402
import kit  # noqa: E402
import sfx  # noqa: E402
from cta import CTACard  # noqa: E402
from kit import Part, catmull, ellipse, hexrgb, normals  # noqa: E402
from render import FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose, ease, pulse, spring  # noqa: E402

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-23-lincoln-coat-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (jade) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_L, SK_L_D = hexrgb("#dba684"), hexrgb("#7a4a78")          # Lincoln: weathered, darker
SK_S, SK_S_D = hexrgb("#f0c2a0"), hexrgb("#8a5a86")          # Stanton: ruddy
SK_H, SK_H_D = hexrgb("#f6d9c2"), hexrgb("#8c6492")          # Harding: pale
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]
LIGHT_D = hexrgb("#1c6e44")
GLOW = hexrgb("#d6ffe6")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3a2c4e"), hexrgb("#221a34")
HAIR, HAIR_D = hexrgb("#14101c"), hexrgb("#0a0810")
GREYHAIR = hexrgb("#c9cbe0")
PAPER, PAPER_D = hexrgb("#e4ddc8"), hexrgb("#a9a38f")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
RUFF, RUFF_D = hexrgb("#5b5a72"), hexrgb("#3a3a54")           # Lincoln's rough grey-brown coat
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")       # Stanton's frock coat
SMART, SMART_D = hexrgb("#243aa8"), hexrgb("#16246c")         # Harding's tailored blue coat
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
CARPET, CARPET_D = hexrgb("#1d2348"), hexrgb("#12163a")
EXPRS = ("neutral", "blink", "smug", "shock", "joy", "anger")
WHO = {"lincoln": (SK_L, SK_L_D), "stanton": (SK_S, SK_S_D), "harding": (SK_H, SK_H_D)}


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube(center, widths):
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def box(x0, y0, x1, y1, r=16, skew=0.0):
    return [(x0 + r, y0), (x1 - r, y0 + skew), (x1, y0 + r + skew), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 - skew), (x0, y1 - r), (x0, y0 + r)]


def hand_fingers(p, x0, y0, n, length, thick, skin, lit=True, spread=0.0, angle=0.0):
    sk, sd = skin
    tone, tone_d = (sk, sd) if lit else (sd, hexrgb("#7a4560"))
    for i in range(n):
        a = angle + spread * (i - (n - 1) / 2)
        L = length * (0.86 + 0.14 * math.sin(i * 1.7 + 1))
        y = y0 + i * thick * 0.92
        ca, sa = math.cos(a), math.sin(a)
        c = [(x0, y), (x0 + L * 0.5 * ca, y + L * 0.5 * sa), (x0 + L * ca, y + L * sa)]
        p.reseed(int(1000 + i * 7 + x0))
        p.shape(tube(c, [thick, thick * 1.02, thick * 0.86]), tone, w=3.2)
        p.fill(tube(c[1:], [thick * 0.4, thick * 0.3]), tone_d, jitter=0.3, alpha=160)
        for kx in (0.38, 0.68):
            cx, cy = x0 + L * kx * ca, y + L * kx * sa
            p.ink([(cx - 3 * sa, cy - 3 + 2 * ca), (cx + 2, cy + 2)], w=2.2, color=FINE)
        nx, ny = x0 + L * 0.9 * ca, y + L * 0.9 * sa
        p.fill(ellipse(nx, ny - thick * 0.12, thick * 0.17, thick * 0.12, 10, rot=a), FINE, jitter=0, alpha=230)


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


def _face(w, chin=4):
    base = [(-98, -660), (-135, -570), (-142, -440), (-136, -320), (-126, -200), (-104, -100), (-62, -34), (0, chin),
            (62, -34), (104, -100), (126, -200), (140, -320), (146, -440), (136, -570), (98, -660), (0, -700)]
    return [(x * w, y) for x, y in base]


def features(p, seed, expr, skin, eye=(58, -430), mouth_y=-165, mw=44, jaw=0.0, brow_w=9, nose_w=1.0):
    """Eyes, brows, nose, mouth. expr: neutral|blink|smug|shock|joy|anger."""
    lid, lid_d = skin
    dy = jaw * 30
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * eye[0], eye[1]
        p.ink([(cx - 26, cy + 26), (cx, cy + 32), (cx + 26, cy + 24)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 26, cy), (cx, cy + 8), (cx + 26, cy)], w=6.5)
        else:
            ry, rx = (24, 30) if expr == "shock" else ((9, 24) if expr in ("smug", "anger") else (13, 24))
            p.shape(ellipse(cx, cy, rx, ry, 16), LILAC, w=3)
            pr = 3 if expr == "shock" else 6.5
            off = 8 if expr == "smug" else 0
            p.fill(ellipse(cx + off, cy + 1, pr, pr, 10), INK, jitter=0)
            if expr != "shock":
                p.fill([(cx - rx - 5, cy - ry - 20), (cx + rx + 5, cy - ry - 20), (cx + rx + 5, cy - ry + 5),
                        (cx - rx - 5, cy - ry + 5)], lid if sx < 0 else lid_d, jitter=0.4)
            p.ink([(cx - rx - 4, cy - ry + 5), (cx, cy - ry + 9), (cx + rx + 4, cy - ry + 4)], w=6.5)
        lift = {"shock": -28, "smug": 6, "joy": -12}.get(expr, 0)
        inner = 26 if expr == "anger" else 0
        p.ink([(cx - sx * 34, cy - 48 + lift + inner), (cx, cy - 58 + lift - (7 if expr == "smug" and sx > 0 else 0) + inner * 0.3),
               (cx + sx * 36, cy - 50 + lift - inner * 0.3)], w=brow_w, taper=(0.15, 0.5))
    p.reseed(seed + 20)
    n = [(-12, -410), (14, -410), (34 * nose_w, -310), (44 * nose_w, -250), (28, -226), (0, -224), (-26, -238), (-20, -300)]
    p.mask("nose", n)
    p.fill(n, lid, jitter=0)
    p.fill([(14, -420), (80, -420), (80, -220), (10, -230)], lid_d, clip="nose", jitter=0.5)
    p.ink([(-20, -300), (-26, -244), (0, -226), (28, -228), (44 * nose_w, -252)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 13 + 8, -234, 6, 4, 8), INK, jitter=0)
    p.reseed(seed + 30)
    if expr in ("shock", "joy"):
        w = mw * (0.8 if expr == "shock" else 1.4)
        h = 44 if expr == "shock" else 36
        mouth = [(-w, mouth_y - 4), (0, mouth_y), (w, mouth_y - 4), (w * 0.7, mouth_y + h * 0.7 + dy * 0.6), (0, mouth_y + h + dy),
                 (-w * 0.7, mouth_y + h * 0.7 + dy * 0.6)]
        p.mask("mouth", mouth, jitter=0.3)
        p.fill(mouth, FINE, jitter=0)
        p.fill(ellipse(0, mouth_y + h + dy - 2, w * 0.55, 12, 12), hexrgb("#d9576a"), clip="mouth", jitter=0)
        for x in np.linspace(-w * 0.7, w * 0.7, 6)[:-1]:
            p.fill([(x + 2, mouth_y - 3), (x + w * 0.28, mouth_y - 3), (x + w * 0.28, mouth_y + 12), (x + 2, mouth_y + 12)],
                   PALE, clip="mouth", jitter=0.2)
        p.ink(mouth + [mouth[0]], w=5, taper=(0.1, 0.1))
    elif expr == "anger":
        p.ink([(-40, mouth_y + 12), (-10, mouth_y), (30, mouth_y), (44, mouth_y + 14)], w=6)
        for x in (-20, 0, 20):
            p.ink([(x, mouth_y + 2), (x, mouth_y + 12)], w=2.4, color=FINE, alpha=200)
    elif expr == "smug":
        p.ink([(-36, mouth_y + 6), (0, mouth_y + 8), (38, mouth_y - 4), (52, mouth_y - 16)], w=5)
    else:
        p.ink([(-38, mouth_y), (0, mouth_y + 6), (40, mouth_y - 2)], w=5)


def head_base(p, seed, face, skin, ear=(28, 52), ear_x=140):
    sk, sd = skin
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * ear_x, -420, ear[0], ear[1], 14), sk if sx < 0 else sd, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, sk, jitter=0)
    p.fill([(60, -760), (330, -760), (330, 80), (-20, 80), (50, -300)], sd, clip="face", jitter=1.2)


# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def lincoln_head(expr, pres=False, seed=611):
    """Abraham Lincoln (died 1865), caricature: a long gaunt face, a huge jug-ear pair, heavy brows, a big nose, a deep-set stare, a
    long lantern jaw, a mole, and a wild tuft of black hair. As president (pres) he wears the chin beard, no moustache."""
    p = Part(900, 1100, 450, 960, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.6}.get(expr, 0.0)
    face = _face(0.84, chin=52 + jaw * 30)
    head_base(p, seed, face, (SK_L, SK_L_D), ear=(44, 74), ear_x=126)
    p.fill([(-120, -640), (-60, -690), (-44, -560), (-100, -520)], hexrgb("#ecc5a6"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_L, SK_L_D), eye=(46, -430), mouth_y=-150, mw=50, jaw=jaw, brow_w=15, nose_w=1.2)
    for sx in (-1, 1):
        p.ink([(sx * 20, -352), (sx * 52, -336), (sx * 90, -350)], w=3, color=FINE, alpha=200)               # deep eye hollows
        p.ink([(sx * 84, -300), (sx * 96, -200), (sx * 62, -100)], w=3.4, color=FINE, alpha=200)            # hollow cheeks
    p.shape(ellipse(76, -250, 7, 7, 8), HAIR, w=2)                                                          # the mole
    p.ticks(ellipse(-70, -200, 34, 40, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-140, -520), (-150, -640), (-96, -720), (-20, -760), (40, -730), (110, -740), (150, -650), (140, -520), (110, -600),
             (50, -650), (-20, -640), (-90, -610)], HAIR, w=5)                                               # wild black hair
    for k in range(4):
        p.ink([(-110 + k * 56, -720 + (k % 2) * 8), (-90 + k * 56, -790 - (k % 3) * 8)], w=6, taper=(0.1, 0.8))
    p.dash_row([(-120, -700), (0, -742), (110, -714)], spacing=14, length=8, w=2, color=BLUE_L, angle=1.3, alpha=150)
    if pres:
        p.shape([(-120, -250), (-110, -120), (-60, 0), (0, 70), (60, 0), (110, -120), (120, -250), (92, -120), (50, -40), (0, -20),
                 (-50, -40), (-92, -120)], HAIR, w=4.6)
        p.shape([(-30, -50), (30, -50), (22, 90), (-22, 90)], HAIR, w=4)
        p.dash_row([(-100, -160), (-60, -60), (0, 40)], spacing=12, length=8, w=2, color=BLUE_L, angle=0.4, alpha=150)
    p.sparkle(-46, -742, 12)
    return p.done()


def stanton_head(expr, seed=711):
    """Edwin Stanton (died 1869), caricature: a short round head, a huge dark chin beard and bushy side whiskers, small round spectacles
    that flash jade, a bald dome with two combed wings of hair, a scowl built in."""
    p = Part(920, 1250, 460, 1000, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = _face(1.22, chin=6 + jaw * 30)
    head_base(p, seed, face, (SK_S, SK_S_D), ear_x=172)
    p.fill([(-150, -640), (-70, -690), (-50, -560), (-120, -520)], SK_S, clip="face", jitter=0.8)
    features(p, seed, expr, (SK_S, SK_S_D), eye=(62, -430), mouth_y=-135, mw=48, jaw=jaw, brow_w=14, nose_w=0.9)
    p.shape(ellipse(6, -258, 48, 42, 16), SK_S, w=4.4)
    p.fill(ellipse(20, -250, 28, 26, 12), SK_S_D, jitter=0.6, alpha=150)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 62, -430, 40, 36, 20), w=4.4, color=INK)                                           # round spectacles
        p.fill(ellipse(sx * 62 - 14, -440, 9, 6, 8), GLOW, jitter=0, alpha=210)
        p.ink([(sx * 100, -432), (sx * 150, -440)], w=3.2)
    p.ink([(-24, -432), (24, -432)], w=3.6)
    p.ticks(ellipse(110, -300, 36, 36, 12), n=10, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.8, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-150, -300), (-200, -180), (-170, -20), (-100, 60), (0, 130), (100, 60), (170, -20), (200, -180), (150, -300), (130, -200),
             (80, -90), (0, -62), (-80, -90), (-130, -200)], HAIR, w=5)                                       # the huge beard, mouth left clear
    p.shape([(-60, -66), (60, -66), (40, 150), (0, 190), (-40, 150)], HAIR, w=4.6)
    p.dash_row([(-170, -220), (-150, -60), (-60, 80), (0, 170)], spacing=12, length=8, w=2, color=BLUE_L, angle=0.3, alpha=160)
    p.shape([(-142, -520), (-124, -620), (-84, -676), (-70, -636), (-104, -560)], HAIR, w=4.2)                # combed side hair, flat to the dome
    p.shape([(142, -520), (124, -620), (84, -676), (70, -636), (104, -560)], HAIR, w=4.2)
    p.sparkle(-30, -690, 14)
    return p.done()


def harding_head(expr, seed=811):
    """George Harding (died 1902), caricature: a long pale face, a high stiff collar, slick centre-parted hair, a monocle on a chain
    that catches the jade lamp, a waxed moustache and a chin held up like a shelf."""
    p = Part(840, 1150, 420, 1050, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = [(x * 0.92, y) for x, y in _face(0.92, chin=22 + jaw * 28)]
    head_base(p, seed, face, (SK_H, SK_H_D), ear_x=128)
    p.fill([(-120, -640), (-60, -690), (-44, -560), (-100, -520)], hexrgb("#fbe9da"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_H, SK_H_D), eye=(48, -430), mouth_y=-125, mw=34, jaw=jaw, brow_w=7, nose_w=1.0)
    p.ink(ellipse(48, -430, 40, 36, 20), w=4.4, color=GOLD)                                                  # monocle on a chain
    p.fill(ellipse(36, -442, 10, 7, 8), GLOW, jitter=0, alpha=230)
    p.ink([(86, -410), (132, -300), (120, -150), (150, 10)], w=2.8, color=GOLD)
    p.sparkle(34, -446, 12)
    p.ink([(-84, -240), (-96, -150), (-60, -70)], w=3, color=FINE, alpha=190)
    p.ink([(84, -240), (96, -150), (60, -70)], w=3, color=FINE, alpha=190)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 6, -186), (sx * 66, -194), (sx * 120, -180), (sx * 150, -226), (sx * 134, -164), (sx * 76, -148), (sx * 6, -152)],
                HAIR, w=4.4)                                                                                # waxed moustache
        p.shape([(sx * 118, -520), (sx * 150, -380), (sx * 136, -250), (sx * 110, -320), (sx * 108, -440)], HAIR, w=4.2)  # short side whiskers
    p.shape([(-96, -560), (-90, -660), (0, -700), (90, -660), (96, -560), (60, -610), (0, -640), (-60, -610)], HAIR, w=4.6)
    p.ink([(0, -690), (6, -630)], w=3, color=BLUE_L, alpha=190)                                              # centre parting
    p.dash_row([(-70, -670), (0, -690), (70, -670)], spacing=13, length=8, w=2, color=BLUE_L, angle=1.3, alpha=170)
    return p.done()


def body(kind, seed):
    """'lincoln' = a rough grey-brown coat too short in the body and the sleeves, crooked collar, string tie; 'stanton' = a stout black
    frock coat, white shirt, a heavy watch chain; 'harding' = a tailored blue coat, a jade silk waistcoat, a stiff collar and a gold pin.
    Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"lincoln": (SK_L, SK_L_D), "stanton": (SK_S, SK_S_D), "harding": (SK_H, SK_H_D)}[kind]
    p.shape([(-40, -30), (40, -30), (48, 50), (-48, 50)], sk[1], w=4)
    if kind == "lincoln":
        b = [(-40, 20), (-200, 80), (-290, 200), (-310, 700), (-290, 1000), (290, 1000), (310, 700), (290, 200), (200, 80), (40, 20)]
        col, col_d = RUFF, RUFF_D
    elif kind == "stanton":
        b = [(-44, 20), (-250, 70), (-350, 190), (-390, 700), (-400, 1000), (400, 1000), (390, 700), (350, 190), (250, 70), (44, 20)]
        col, col_d = BLACKC, BLACKC_D
    else:
        b = [(-40, 20), (-220, 70), (-300, 190), (-300, 700), (-320, 1000), (320, 1000), (300, 700), (300, 190), (220, 70), (40, 20)]
        col, col_d = SMART, SMART_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (460, 0), (460, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "lincoln":
        p.shape([(-100, 40), (100, 40), (130, 800), (-130, 800)], PALE_D, w=4.6)                              # grubby shirt
        p.shape([(-70, 14), (70, 14), (110, 120), (0, 80), (-110, 130)], PALE, w=4)                          # crooked collar
        p.ink([(-8, 70), (-20, 230)], w=5)                                                                    # string tie
        p.ink([(8, 70), (24, 210)], w=5)
        for q in range(7):                                                                                    # wrinkles and creases in the rough cloth
            p.ink([(-260 + q * 14, 420 + q * 70), (-180 + q * 6, 450 + q * 70)], w=3, color=FINE, alpha=190)
            p.ink([(270 - q * 12, 380 + q * 80), (200 - q * 4, 400 + q * 80)], w=3, color=FINE, alpha=190)
        p.shape(box(-250, 520, -130, 640, 4), PAPER_D, w=3.6)                                                 # a patch, stitched
        p.dash_row([(-254, 516), (-126, 516), (-126, 644)], spacing=12, length=7, w=2, color=PALE, angle=1.4)
        p.shape(box(120, 760, 240, 860, 4), RUFF_D, w=3.6)
        p.dots([(-280, 220), (280, 220), (280, 900), (-280, 900)], n=40, r=(1.8, 3), color=BLUE_L, alpha=120)
    elif kind == "stanton":
        p.shape([(-140, 40), (140, 40), (150, 800), (-150, 800)], PALE, w=4.6)
        p.shape([(-60, 14), (60, 14), (44, 100), (0, 70), (-44, 100)], PALE, w=3.6)
        p.shape([(-26, 40), (26, 40), (20, 86), (-20, 86)], BLUE, w=3)
        for y in (250, 380, 510):
            p.shape(ellipse(0, y, 12, 12, 10), INK, w=2)
        p.ink([(-120, 330), (-20, 420), (110, 390)], w=4, color=GOLD)                                         # watch chain
        p.shape(ellipse(110, 404, 20, 20, 12), GOLD, w=3.2)
        p.sparkle(104, 396, 12)
        p.dash_row([(-300, 150), (0, 100), (300, 150)], spacing=20, length=10, w=2.4, color=BLUE_L, angle=1.4, alpha=150)
    else:
        p.shape([(-150, 40), (150, 40), (190, 860), (-190, 860)], LIGHT_D, w=4.8)                            # jade silk waistcoat
        for k in range(7):
            x = -140 + k * 46
            p.ink([(x, 60), (x + (k - 3) * 8, 850)], w=6, color=LIGHT, alpha=180)
        p.shape([(-70, 14), (70, 14), (70, 80), (-70, 80)], PALE, w=4)                                       # tall stiff collar
        p.shape([(-30, 70), (30, 70), (36, 190), (0, 150), (-36, 190)], PALE_D, w=3.6)                       # cravat
        p.shape(ellipse(0, 130, 11, 11, 10), GOLD, w=2.6)
        p.sparkle(-4, 124, 12)
        for y in (320, 460, 600):
            p.shape(ellipse(0, y, 12, 12, 10), GOLD, w=3)
        p.shape([(-150, 40), (-70, 40), (-80, 360), (-170, 330)], col_d, w=4.4)                              # lapels
    return p.done()


def arm(sleeve, sleeve_d, skin, reach=330, seed=541, short=False, cuff=False):
    """An arm reaching right with an open hand. Pivot = shoulder. short: the sleeve stops well above the wrist (Lincoln's)."""
    p = Part(reach + 260, 360, 130, 180, seed=seed, pivot=(0, 0))
    sl_end = reach * (0.62 if short else 1.0)
    s = tube([(0, 0), (sl_end * 0.45, 40), (sl_end, 34)], [118, 100, 90 if short else 84])
    p.shape(s, sleeve, w=4.5)
    p.fill(tube([(sl_end * 0.35, 50), (sl_end, 40)], [36, 26]), sleeve_d, jitter=0.5)
    if short:                                                                                                # bare, bony forearm
        p.shape(tube([(sl_end - 10, 34), (reach + 10, 38)], [58, 44]), skin[0], w=4)
        p.fill(tube([(sl_end + 20, 52), (reach, 52)], [14, 10]), skin[1], jitter=0.4, alpha=200)
    if cuff:
        p.shape(box(sl_end - 20, -14, sl_end + 12, 84, 4), PALE, w=3.6)
    p.shape([(reach - 12, 0), (reach + 44, -4), (reach + 58, 76), (reach - 4, 82)], skin[0], w=4)
    hand_fingers(p, reach + 40, 2, 4, 74, 22, skin, lit=True, angle=-0.05, spread=0.08)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def stage(seed=341):
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=361):
    p = Part(1000, 900, 500, 60, seed=seed)
    p.shape([(-400, 20), (400, 20), (420, 840), (-420, 840)], hexrgb("#151827"), w=5)
    p.fill([(120, 10), (440, 10), (440, 860), (60, 860)], brand.BLACK, jitter=0.6)
    p.shape([(-420, -10), (420, -10), (420, 26), (-420, 26)], BLUE, w=4)
    p.ink([(-400, 2), (380, 0)], w=3, color=BLUE_L, wobble=0.3)
    return p.done()


def homepage(stage_n: int, seed=451):
    """The first version of a homepage, built up block by block."""
    p = Part(860, 1180, 430, 590, seed=seed)
    p.shape([(-400, -560), (400, -560), (400, 560), (-400, 560)], brand.OFFWHITE, w=6)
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


def lamp_sconce(p, x, y, seed_k=0):
    p.ink([(x, y - 60), (x, y)], w=5)
    p.shape([(x - 34, y), (x + 34, y), (x + 22, y - 56), (x - 22, y - 56)], IRON, w=4.4)
    p.fill(ellipse(x, y + 4, 26, 10, 10), GLOW, jitter=0)
    p.sparkle(x - 12, y - 30, 12)
    p.fill(ellipse(x, y + 60, 190, 230, 24), LIGHT, jitter=0, alpha=26)


def corridor(seed=301):
    """A Cincinnati hotel corridor at night: dark panelled wall, wainscot, three numbered doors (dash numbers), jade gas sconces."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1a1f4a"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#10143a"), clip="wall", jitter=1.0)
    p.dots([(-500, -100), (1600, -100), (1600, 1100), (-500, 1100)], n=140, r=(2.2, 4.0), color=BLUE_L, alpha=70)   # wallpaper
    for x0 in (-300, 360, 1020):
        p.shape(box(x0, 120, x0 + 300, 1040, 12), WOOD, w=6)
        p.shape(box(x0 + 30, 160, x0 + 270, 520, 6), WOOD_D, w=4)
        p.shape(box(x0 + 30, 560, x0 + 270, 1000, 6), WOOD_D, w=4)
        p.shape(ellipse(x0 + 250, 600, 14, 14, 10), GOLD, w=3)
        p.sparkle(x0 + 244, 594, 10)
        p.shape(box(x0 + 110, 200, x0 + 190, 250, 4), GOLD_D, w=3.4)
        p.dash_row([(x0 + 120, 226), (x0 + 180, 226)], spacing=18, length=10, w=4, color=GLOW, angle=1.5)
    for x in (230, 890):
        lamp_sconce(p, x, 330)
    p.shape(box(-500, 1040, 1600, 1100, 6), WOOD_D, w=5)                                                       # skirting
    p.fill([(-500, 1100), (1600, 1100), (1600, 1580), (-500, 1580)], CARPET, jitter=0, smooth=False)
    for k in range(9):                                                                                         # patterned carpet
        p.ink([(-480 + k * 270, 1110), (-440 + k * 270, 1570)], w=3, color=FINE, alpha=130)
    p.dots([(-500, 1110), (1600, 1110), (1600, 1570), (-500, 1570)], n=90, r=(2, 3.4), color=LIGHT_D, alpha=190)
    return p.done()


def city_back(seed=321):
    """Cincinnati by night: starry sky and moon, a jagged skyline with church steeples and chimneys, a hotel front with lit windows, the
    river with a paddle steamer, all in layers."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    for i in range(46):
        p.fill(ellipse(-480 + p.rng.random() * 2040, -80 + p.rng.random() * 520, 2.6, 2.6, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(1180, 150, 56, 56, 20), PALE, w=3)
    p.fill(ellipse(1180, 150, 150, 150, 24), BLUE, jitter=0, alpha=28)
    sky = [(-500, 780), (-500, 560), (-260, 520), (-200, 380), (-170, 520), (80, 500), (140, 300), (200, 500), (480, 540), (560, 440),
           (900, 440), (1000, 520), (1100, 190), (1170, 520), (1400, 560), (1600, 520), (1600, 780)]
    p.shape(sky, hexrgb("#161b3a"), w=5)                                                                         # skyline with spires
    p.fill([(900, 440), (1000, 520), (1100, 190), (1170, 520), (1400, 560), (1600, 520), (1600, 780), (900, 780)], hexrgb("#10143a"),
           jitter=0.8)
    p.shape(box(-60, 600, 560, 1180, 8), STONE, w=6)                                                              # the hotel
    p.fill([(380, 600), (560, 600), (560, 1180), (260, 1180)], STONE_D, jitter=0.8)
    p.shape(box(-90, 560, 590, 640, 8), WALL_D, w=6)
    for r in range(4):
        for c in range(5):
            x, y = -20 + c * 112, 680 + r * 120
            p.shape(box(x, y, x + 70, y + 86, 6), LIGHT if (r * 5 + c) % 3 else WALL_D, w=4)
            if (r * 5 + c) % 3:
                p.fill(ellipse(x + 35, y + 43, 26, 26, 12), GLOW, jitter=0, alpha=150)
            p.ink([(x + 35, y + 2), (x + 35, y + 84)], w=3.4)
    p.shape(box(180, 1000, 360, 1180, 8), WOOD_D, w=5)                                                            # hotel door
    p.fill(ellipse(270, 990, 230, 120, 24), LIGHT, jitter=0, alpha=40)
    p.fill([(-500, 1180), (1600, 1180), (1600, 1580), (-500, 1580)], hexrgb("#0e1124"), jitter=0, smooth=False)  # river bank / street
    p.fill([(620, 940), (1600, 940), (1600, 1180), (560, 1180)], BLUE_D, jitter=0.6, alpha=180)                  # river
    p.shape([(760, 980), (1380, 980), (1330, 1060), (800, 1060)], WALL_D, w=5)                                   # steamboat hull
    p.shape(box(860, 900, 1200, 984, 6), PALE_D, w=4.4)
    for k in range(4):
        p.shape(box(884 + k * 78, 920, 920 + k * 78, 960, 3), LIGHT, w=3)
    for x in (940, 1100):
        p.shape(box(x, 760, x + 30, 900, 4), IRON, w=4.4)
        p.fill(ellipse(x + 15, 756, 18, 8, 8), BLUE_D, jitter=0)
    p.shape(ellipse(1360, 1020, 70, 70, 14), IRON, w=4.4)                                                         # paddle wheel
    for a in range(8):
        p.ink([(1360, 1020), (1360 + 70 * math.cos(a * 0.785), 1020 + 70 * math.sin(a * 0.785))], w=3.6)
    p.sparkle(1100, 880, 18)
    return p.done()


def cobbles(seed=331):
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for r in range(5):
        y = 20 + r * 125
        for c in range(-6, 14):
            x = c * 150 + (75 if r % 2 else 0)
            p.shape(ellipse(x, y + 40, 64 + r * 6, 22 + r * 3, 12), hexrgb("#1d2348") if (c + r) % 2 else hexrgb("#171b38"), w=2.8)
    p.sparkle(300, 80, 18)
    return p.done()


def arch_window(p, x, y, w, h, sky=SKY):
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], sky, w=5)
    for k in range(4):
        p.fill(ellipse(x + 20 + (k * 37) % (w - 40), y + 60 + (k * 53) % 120, 2.2, 2.2, 6), PALE, jitter=0, alpha=180)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4)
    p.ink([(x + 4, y + h * 0.55), (x + w - 4, y + h * 0.55)], w=4)


def courtroom(seed=961):
    """A federal courtroom at night: tall panelled wall, two arched windows, the judge's high bench on the right with a canopy, the
    bar rail in the middle, spectators' benches in front, jade lamps."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-480, 1600, 200):
        p.shape(box(x, 520, x + 160, 1200, 10), WALL_D, w=3.4)
    for x in (-150, 400):
        arch_window(p, x, 160, 240, 640)
        p.fill(ellipse(x + 120, 480, 120, 280, 24), BLUE, jitter=0, alpha=26)
    p.reseed(seed + 1)
    p.shape(box(780, 700, 1360, 1180, 10), WOOD, w=6)                                                              # the bench
    p.fill([(1100, 700), (1360, 700), (1360, 1180), (1000, 1180)], WOOD_D, jitter=0.7, alpha=200)
    p.shape(box(760, 660, 1380, 724, 8), GOLD_D, w=5)
    p.shape([(840, 660), (1300, 660), (1260, 420), (880, 420)], WOOD_D, w=5.6)                                      # canopy and backboard
    p.shape(box(860, 380, 1280, 440, 8), WOOD, w=5)
    p.sparkle(900, 700, 18)
    p.shape(box(-480, 1020, 700, 1090, 8), WOOD, w=5.6)                                                            # the bar rail
    for x in range(-460, 700, 90):
        p.shape([(x, 1090), (x + 34, 1090), (x + 38, 1200), (x - 4, 1200)], WOOD_D, w=3)
    for x in (360, 1500):
        lamp_sconce(p, x, 560)
    p.fill([(-500, 1200), (1600, 1200), (1600, 1580), (-500, 1580)], hexrgb("#13162a"), jitter=0, smooth=False)
    return p.done()


def bench_front(seed=981):
    """A spectators' bench in the foreground, so a tiny Lincoln sits behind it."""
    p = Part(1700, 400, 300, 40, seed=seed)
    p.shape(box(-260, 20, 1360, 120, 10), WOOD, w=6)
    p.fill([(700, 20), (1360, 20), (1360, 120), (500, 120)], WOOD_D, jitter=0.7, alpha=200)
    for x in range(-200, 1340, 260):
        p.shape([(x, 120), (x + 50, 120), (x + 56, 330), (x - 6, 330)], WOOD_D, w=4)
    p.sparkle(120, 50, 14)
    return p.done()


def war_office(seed=1021):
    """The War Office at night: a huge map of dash-drawn borders and pins, a flag on a pole (blue canton with dots, steel stripes), a tall
    window, a desk with a jade lamp, a stack of papers and an inkwell."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#161c44"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#0e1334"), clip="wall", jitter=1.0)
    p.shape(box(-300, 140, 560, 860, 10), PAPER_D, w=6)                                                           # the map
    p.fill([(180, 140), (560, 140), (560, 860), (60, 860)], PAPER, jitter=0.6, alpha=90)
    p.ink([(-240, 300), (-100, 360), (40, 330), (200, 420), (360, 380)], w=3.6, color=FINE)
    p.ink([(-200, 560), (-20, 520), (140, 600), (330, 560), (490, 640)], w=3.6, color=FINE)
    p.shape([(-120, 380), (80, 360), (150, 500), (20, 620), (-140, 540)], hexrgb("#c9c2aa"), w=3.6)
    p.shape([(140, 300), (440, 280), (470, 520), (230, 600)], hexrgb("#c9c2aa"), w=3.6)
    for k, (x, y) in enumerate(((-40, 460), (240, 420), (330, 700), (-180, 700), (420, 360))):
        p.shape(ellipse(x, y, 11, 11, 8), LIGHT if k % 2 else BLUE, w=2.4)
    p.ink([(1160, -100), (1160, 1100)], w=14, color=INK)                                                          # flag pole
    p.shape([(1160, 80), (1560, 120), (1520, 520), (1160, 480)], PALE, w=5.4)                                      # flag: stripes and canton
    for k in range(4):
        p.ink([(1170, 150 + k * 90), (1520, 170 + k * 88)], w=18, color=PALE_D, taper=(0.02, 0.02))
    p.shape([(1160, 80), (1360, 100), (1350, 290), (1160, 270)], BLUE_D, w=4.6)
    for r in range(3):
        for c in range(4):
            p.sparkle(1190 + c * 44, 130 + r * 52, 8, color=PALE)
    arch_window(p, 740, 120, 280, 720)
    p.fill(ellipse(880, 480, 150, 330, 24), BLUE, jitter=0, alpha=26)
    p.shape(box(-200, 960, 1000, 1030, 10), WOOD, w=6)                                                            # the desk
    p.shape(box(-160, 1030, 960, 1260, 10), WOOD_D, w=6)
    p.shape(box(540, 880, 720, 962, 4), PAPER, w=4.4)                                                              # papers
    p.shape(box(560, 866, 740, 946, 4), PAPER_D, w=4.4)
    p.dash_row([(580, 900), (700, 900)], spacing=14, length=8, w=2, color=FINE)
    p.shape([(100, 960), (140, 960), (132, 910), (108, 910)], BLUE_D, w=3.6)                                       # inkwell and pen
    p.ink([(120, 910), (150, 820)], w=4, color=PALE)
    p.ink([(300, 960), (300, 860)], w=7, color=GOLD)                                                              # lamp
    p.shape([(240, 860), (360, 860), (330, 790), (270, 790)], LIGHT_D, w=4.6)
    p.fill(ellipse(300, 870, 40, 12, 10), GLOW, jitter=0)
    p.sparkle(280, 806, 20)
    p.fill(ellipse(300, 900, 260, 220, 24), LIGHT, jitter=0, alpha=30)
    p.fill([(-500, 1260), (1600, 1260), (1600, 1580), (-500, 1580)], hexrgb("#0e1124"), jitter=0, smooth=False)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def brief(seed=1101, opened=False):
    """The written argument: a thick bundle of pages tied with a ribbon, a jade wax seal that catches the light. Never opened."""
    p = Part(560, 420, 280, 210, seed=seed)
    for k in range(5):                                                                                           # stacked sheets
        p.shape(box(-230 + k * 6, -150 + k * 12, 210 + k * 6, 120 + k * 12, 6), PAPER if k % 2 else PAPER_D, w=4.2)
    p.shape(box(-236, -170, 204, 100, 6), PAPER, w=5)
    p.dash_row([(-190, -110), (-20, -112), (150, -108)], spacing=16, length=10, w=3, color=BLUE_D, angle=1.45)
    p.dash_row([(-190, -70), (-20, -72), (150, -68)], spacing=16, length=10, w=3, color=BLUE_D, angle=1.45)
    p.dash_row([(-190, -30), (-20, -32), (80, -28)], spacing=16, length=10, w=3, color=BLUE_D, angle=1.45)
    p.ink([(-30, -176), (-30, 108)], w=16, color=BLUE)                                                           # ribbon
    p.ink([(-230, -34), (210, -26)], w=16, color=BLUE)
    p.shape(ellipse(-30, -30, 40, 36, 14), LIGHT, w=4)                                                           # the seal
    p.ink([(-46, -34), (-14, -26)], w=3, color=LIGHT_D)
    p.sparkle(-46, -46, 14)
    return p.done()


def reaper(seed=1121):
    """The reaping machine: a big wheel, a slatted reel with paddles, a long cutting bar with teeth, a driver's seat and a tongue for
    the horses; ultramarine and iron, one jade lamp-glint."""
    p = Part(1100, 760, 550, 400, seed=seed)
    p.shape(ellipse(-60, 150, 190, 190, 30), IRON_D, w=7)                                                         # drive wheel
    p.shape(ellipse(-60, 150, 150, 150, 26), STONE, w=4.6)
    for a in range(10):
        p.ink([(-60, 150), (-60 + 150 * math.cos(a * 0.628), 150 + 150 * math.sin(a * 0.628))], w=7)
    p.shape(ellipse(-60, 150, 30, 30, 12), GOLD_D, w=4)
    p.shape([(-300, 40), (260, 40), (300, 110), (-260, 110)], BLUE_D, w=6.4)                                      # frame
    p.shape(box(-380, 190, 420, 250, 6), IRON, w=6)                                                               # cutting bar
    for k in range(18):
        x = -370 + k * 44
        p.shape([(x, 250), (x + 40, 250), (x + 20, 296)], PALE, w=3)
    p.shape([(180, -120), (330, -120), (330, 30), (180, 30)], BLUE, w=6)                                          # seat
    p.shape(box(170, -180, 340, -110, 8), BLUE_D, w=5)
    p.ink([(300, 80), (520, 60), (520, 30)], w=14, color=WOOD)                                                    # tongue
    p.ink([(-330, 40), (-330, -200)], w=10)                                                                       # reel
    p.shape(ellipse(-330, -180, 150, 150, 24), IRON_D, w=5.6, line=True)
    for a in range(6):
        ax, ay = -330 + 150 * math.cos(a * 1.047), -180 + 150 * math.sin(a * 1.047)
        p.ink([(-330, -180), (ax, ay)], w=7)
        p.shape(box(ax - 36, ay - 12, ax + 36, ay + 12, 4), WOOD, w=3.4)
    p.sparkle(-120, 30, 22)
    return p.done()


def patent(seed=1131):
    """A patent paper: a big sheet with a line drawing of a wheel, dash text, a jade wax seal and a ribbon tail."""
    p = Part(520, 660, 260, 330, seed=seed)
    p.shape(box(-220, -290, 220, 290, 6), PAPER, w=5.4)
    p.dash_row([(-170, -230), (0, -234), (170, -230)], spacing=20, length=12, w=4, color=BLUE_D, angle=1.45)
    p.dash_row([(-170, -190), (0, -192), (120, -188)], spacing=16, length=10, w=3, color=BLUE_D, angle=1.45)
    p.ink(ellipse(0, -20, 90, 90, 20), w=5, color=BLUE_D, closed=True)
    for a in range(6):
        p.ink([(0, -20), (90 * math.cos(a * 1.047), -20 + 90 * math.sin(a * 1.047))], w=3.4, color=BLUE_D)
    p.ink([(-110, 120), (110, 120)], w=4, color=BLUE_D)
    p.dash_row([(-170, 170), (0, 168), (150, 172)], spacing=16, length=10, w=3, color=BLUE_D, angle=1.45)
    p.shape(ellipse(120, 230, 34, 34, 14), LIGHT, w=4)
    p.ink([(110, 256), (96, 300)], w=10, color=BLUE)
    p.ink([(130, 256), (148, 300)], w=10, color=BLUE)
    p.sparkle(106, 218, 12)
    return p.done()


def gavel(seed=1171):
    p = Part(900, 700, 450, 350, seed=seed)
    p.ink([(-300, 220), (120, -60)], w=44, color=INK)
    p.ink([(-300, 220), (120, -60)], w=34, color=WOOD)
    p.shape([(0, -190), (240, -110), (200, 30), (-40, -50)], WOOD, w=6)
    p.fill([(120, -150), (240, -110), (200, 30), (100, -10)], WOOD_D, jitter=0.5, alpha=220)
    p.shape([(-20, -150), (20, -140), (-18, -30), (-56, -42)], GOLD_D, w=4)
    p.shape([(200, -120), (236, -106), (200, 30), (170, 20)], GOLD_D, w=4)
    p.shape(box(-300, 260, 300, 330, 8), WOOD, w=5)
    p.sparkle(-140, 130, 22)
    return p.done()


def coat_hung(seed=1181):
    """The coat on its own: a rough grey-brown coat on a wooden hanger and a peg, short sleeves, a patch, ragged cuffs, stitched seams."""
    p = Part(760, 1100, 380, 120, seed=seed)
    p.ink([(0, -60), (0, 40)], w=8)
    p.ink([(-170, 130), (0, 40), (170, 130)], w=14, color=WOOD)
    b = [(-60, 110), (-210, 150), (-290, 260), (-250, 520), (-230, 500), (-250, 640), (-250, 900), (250, 900), (250, 640), (230, 500),
         (250, 520), (290, 260), (210, 150), (60, 110), (0, 160)]
    p.mask("coat", b)
    p.fill(b, RUFF, jitter=0)
    p.fill([(60, 100), (320, 100), (320, 920), (0, 920), (80, 400)], RUFF_D, clip="coat", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    p.ink([(0, 160), (-10, 900)], w=4, color=FINE)
    p.shape(box(-200, 420, -80, 540, 4), PAPER_D, w=3.8)                                                          # patch
    p.dash_row([(-204, 416), (-76, 416), (-76, 544)], spacing=12, length=7, w=2, color=PALE, angle=1.4)
    for q in range(7):
        p.ink([(-190 + q * 12, 620 + q * 38), (-120 + q * 6, 640 + q * 38)], w=3, color=FINE, alpha=190)
        p.ink([(190 - q * 10, 600 + q * 40), (130 - q * 4, 620 + q * 40)], w=3, color=FINE, alpha=190)
    for sx in (-1, 1):                                                                                           # frayed cuffs
        for k in range(6):
            p.ink([(sx * (230 + k * 4), 640 + k * 8), (sx * (236 + k * 5), 690 + k * 8)], w=3, color=FINE)
    p.dots([(-240, 160), (240, 160), (240, 880), (-240, 880)], n=36, r=(1.8, 3), color=BLUE_L, alpha=120)
    p.sparkle(-120, 190, 14)
    return p.done()


def commission(seed=1191):
    """A commission: a sheet with a big gold-and-jade seal and ribbon, dash text, a flourish."""
    p = Part(520, 660, 260, 330, seed=seed)
    p.shape(box(-220, -290, 220, 290, 6), PAPER, w=5.4)
    p.dash_row([(-150, -220), (0, -224), (150, -220)], spacing=22, length=14, w=5, color=BLUE_D, angle=1.45)
    for y in (-150, -100, -50, 0):
        p.dash_row([(-170, y), (0, y - 2), (150, y + 2)], spacing=15, length=9, w=3, color=BLUE_D, angle=1.45)
    p.ink([(-120, 150), (-40, 110), (30, 160), (110, 120)], w=6, color=BLUE)
    p.shape(ellipse(0, 210, 54, 54, 18), GOLD, w=5)
    p.shape(ellipse(0, 210, 34, 34, 14), LIGHT, w=3.6)
    p.sparkle(-26, 190, 16)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {
            "lincoln": {e: lincoln_head(e) for e in EXPRS},
            "lincoln_pres": {e: lincoln_head(e, pres=True, seed=621) for e in ("neutral", "blink", "smug", "joy")},
            "stanton": {e: stanton_head(e) for e in EXPRS},
            "harding": {e: harding_head(e) for e in EXPRS},
        },
        "b": {k: body(k, 231 + i) for i, k in enumerate(("lincoln", "stanton", "harding"))},
        "a": {
            "lincoln": arm(RUFF, RUFF_D, (SK_L, SK_L_D), short=True, seed=541),
            "stanton": arm(BLACKC, BLACKC_D, (SK_S, SK_S_D), seed=551, cuff=True),
            "harding": arm(SMART, SMART_D, (SK_H, SK_H_D), seed=561, cuff=True),
        },
        "corridor": corridor(), "city": city_back(), "cobbles": cobbles(), "court": courtroom(), "bench": bench_front(),
        "war": war_office(), "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "brief": brief(), "reaper": reaper(), "patent": patent(), "gavel": gavel(), "coat": coat_hung(), "commission": commission(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("corridor", "city", "court", "war"):
        P[k + "_b"] = P[k].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def person(P, who, t, expr="neutral", at=(540, 800), pop=0.0, lean=0.0, scale=1.0, flip=False, arm_pose=0.0, pres=False, blinkable=True,
           chin=0.0):
    """One figure: rest arm, body, head, raised arm. arm_pose lifts the right arm (0 hangs, 1 reaches out). flip mirrors the figure."""
    breathe = math.sin(t * 2 * math.pi / 3.0 + len(who))
    sx = -1 if flip else 1
    bm = T(*at) @ Rot(lean) @ S(sx * scale, scale * (1 + 0.008 * breathe))
    if blinkable and expr in ("neutral", "smug") and (t % 3.4) < 0.12:
        expr = "blink"
    hk = "lincoln_pres" if (who == "lincoln" and pres) else who
    heads = P["h"][hk]
    if expr not in heads:
        expr = "neutral"
    hm = bm @ T(0, -6 + 2 * breathe + chin) @ Rot(-1.4 * math.sin(t * 1.1 + len(who))) @ S(1 + pop)
    a = P["a"][who]
    return [Draw(a, bm @ T(-250, 150) @ S(-1, 1) @ Rot(80 + 1.0 * breathe)),
            Draw(P["b"][who], bm),
            Draw(heads[expr], hm),
            Draw(a, bm @ T(250, 160) @ Rot(80 - 120 * arm_pose))]


def corridor_set(P, t, blurred=False):
    return [Draw(P["corridor_b"] if blurred else P["corridor"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 400), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2))]


def city_set(P, t, blurred=False):
    return [Draw(P["city_b"] if blurred else P["city"], T(0, 0), depth=0.55), Draw(P["cobbles"], T(0, 1300), depth=0.8),
            Draw(P["pool_light"], T(270, 1050), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 1.7))]


def court_set(P, t, blurred=False):
    return [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(360, 560), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 2.0))]


def war_set(P, t, blurred=False):
    return [Draw(P["war_b"] if blurred else P["war"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 900), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.4))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location) — times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 10 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    def s_hook(t, k):            # frame 0: Harding's pale hand pushes the tied brief back at Lincoln's bony wrist, jade seal glinting
        slide = ease(min(1, k * 1.6))
        return corridor_set(P, t, blurred=True) + [
            Draw(P["brief"], T(600 + 40 * slide, 960 + 8 * math.sin(t * 2)) @ Rot(-6 + 4 * slide) @ S(1.5), depth=1.1),
            Draw(P["a"]["harding"], T(-150 + 120 * slide, 940) @ Rot(-2) @ S(1.25), depth=1.1),
            Draw(P["a"]["lincoln"], T(1260 - 200 * slide, 1130) @ S(-1, 1) @ Rot(-4) @ S(1.25), depth=1.1)]

    def s_judge_wide(t, k):      # the two lawyers look up and down at a very tall Lincoln
        return corridor_set(P, t) + person(P, "harding", t, "neutral", at=(250, 880), scale=0.82, lean=2) + person(
            P, "stanton", t, "smug" if k > 0.4 else "neutral", at=(520, 920), scale=0.8, flip=True) + person(
            P, "lincoln", t, "neutral", at=(850, 800), scale=1.0, lean=-1 + 2 * k)

    def s_brief_drop(t, k):      # the tied bundle slides onto a desk and stays shut
        return corridor_set(P, t, blurred=True) + [
            Draw(P["brief"], T(540, 960 + 30 * spring(k * 1.8) - 120 * (1 - spring(k * 2.2))) @ Rot(-8 + 6 * k) @ S(1.9), depth=1.1)]

    def s_city_wide(t, k):
        return city_set(P, t) + person(P, "lincoln", t, "neutral", at=(760, 960), scale=0.62, lean=-1 + 2 * k)

    def s_reaper(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["reaper"], T(480, 1080 + (1 - a) * 700) @ Rot(-3 + 2 * math.sin(t * 1.3)) @ S(0.72)),
                                  Draw(P["patent"], T(850 - 20 * a, 760 + (1 - spring(k * 1.6)) * 800) @ Rot(8 - 4 * a) @ S(0.62))]

    def s_lincoln_med(t, k):
        return corridor_set(P, t, blurred=True) + person(P, "lincoln", t, "neutral", at=(520, 760), scale=1.0, arm_pose=0.15,
                                                          lean=1 - 2 * k) + [
            Draw(P["brief"], T(380, 1180) @ Rot(-12) @ S(0.9), depth=1.1)]

    def s_two_look(t, k):        # Harding and Stanton turn their heads to the coat
        return city_set(P, t, blurred=True) + person(P, "harding", t, "smug" if k > 0.3 else "neutral", at=(300, 860), scale=0.95) + person(
            P, "stanton", t, "anger" if k > 0.5 else "neutral", at=(780, 880), scale=0.95, flip=True, pop=pulse(max(0, k - 0.5) * 2, 0.04))

    def s_coat_detail(t, k):
        sway = math.sin(t * 2.2) * 2
        return stage_set(P, t) + [Draw(P["coat"], T(540, 380) @ Rot(sway) @ S(1.1 + 0.05 * k))]

    def s_stanton_close(t, k):
        return corridor_set(P, t, blurred=True) + person(P, "stanton", t, "anger" if k > 0.3 else "smug", at=(560, 790),
                                                         pop=pulse(k * 2.4, 0.05), blinkable=False)

    def s_harding_hand(t, k):    # Harding holds the brief out and away
        out = ease(min(1, k * 2.0))
        return corridor_set(P, t) + person(P, "harding", t, "smug", at=(500, 850), arm_pose=0.1 + 0.8 * out, scale=1.0) + [
            Draw(P["brief"], T(860 + 20 * out, 1010 - 60 * out) @ Rot(-10) @ S(0.8), depth=1.1)]

    def s_brief_back(t, k):      # the bundle slides back across the desk, ribbon still tied
        x = 880 - 460 * ease(min(1, k * 1.5))
        return corridor_set(P, t, blurred=True) + [Draw(P["brief"], T(x, 1000) @ Rot(-4 + 8 * k) @ S(1.7), depth=1.1)]

    def s_lincoln_react(t, k):
        return corridor_set(P, t, blurred=True) + person(P, "lincoln", t, "shock" if 0.15 < k < 0.7 else "neutral", at=(540, 800),
                                                         pop=pulse(k * 2.4, 0.06), blinkable=False)

    def s_court_wide(t, k):      # tiny Lincoln behind the benches, Stanton far off, arguing
        return court_set(P, t) + person(P, "stanton", t, "anger", at=(1000, 880), scale=0.6, arm_pose=0.7 * math.sin(t * 2.5) ** 2) + [
            Draw(P["bench"], T(250, 1100), depth=0.9)] + person(P, "lincoln", t, "neutral", at=(380, 1020), scale=0.55) + [
            Draw(P["bench"], T(120, 1280), depth=1.05)]

    def s_lincoln_listen(t, k):
        return court_set(P, t, blurred=True) + person(P, "lincoln", t, "neutral", at=(520, 790), lean=-1.5 + 3 * k)

    def s_stanton_argue(t, k):
        return court_set(P, t, blurred=True) + person(P, "stanton", t, "anger", at=(560, 800), arm_pose=0.5 + 0.4 * math.sin(t * 3), chin=2,
                                                      pop=pulse(k * 4, 0.03), blinkable=False)

    def s_gavel(t, k):
        hit = 0.0 if k < 0.35 else min(1, (k - 0.35) * 6)
        ang = -35 + 35 * spring(max(0, k - 0.2) * 3.0) if k > 0.2 else -35
        return court_set(P, t, blurred=True) + [Draw(P["gavel"], T(560, 960 + 8 * hit) @ Rot(ang) @ S(1.2), depth=1.1)]

    def s_war_wide(t, k):        # President Lincoln (chin beard) and Stanton in the War Office
        return war_set(P, t) + person(P, "stanton", t, "smug", at=(760, 960), scale=0.85, flip=True, arm_pose=0.3) + person(
            P, "lincoln", t, "joy" if k > 0.5 else "neutral", at=(300, 880), scale=0.95, pres=True)

    def s_stanton_war(t, k):
        return war_set(P, t, blurred=True) + person(P, "stanton", t, "shock" if k < 0.5 else "joy", at=(560, 790), pop=pulse(k * 2.2, 0.06),
                                                    blinkable=False)

    def s_commission(t, k):
        a = spring(k * 2.0)
        return war_set(P, t, blurred=True) + [Draw(P["commission"], T(540, 940 + (1 - a) * 800) @ Rot(-3 + 3 * a) @ S(1.55), depth=1.1)]

    def s_coat_hook(t, k):
        return stage_set(P, t) + [Draw(P["coat"], T(540, 380 + 20 * math.sin(t * 1.6)) @ Rot(math.sin(t * 2) * 2) @ S(1.1))]

    def s_brief_lamp(t, k):
        return stage_set(P, t) + [Draw(P["brief"], T(540, 940) @ Rot(-4 + 3 * math.sin(t * 1.4)) @ S(1.9 + 0.12 * k))]

    def s_coat_and_brief(t, k):
        a, b = spring(k * 2.0), spring(max(0, k - 0.25) * 2.0)
        return stage_set(P, t) + [Draw(P["plinth"], T(540, 1270)), Draw(P["coat"], T(300, 440 + (1 - a) * 900) @ S(0.6) @ Rot(-4)),
                                  Draw(P["brief"], T(780, 1130 + (1 - b) * 800) @ S(1.05) @ Rot(5))]

    def s_homepage(t, k):
        n = min(5, int(k * 7))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_homepage_done(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][6], T(540, 960) @ Rot(-1.5 + 1.5 * math.sin(t * 1.3)) @ S(0.76 + 0.06 * k))]

    def s_side(t, k):            # the coat and the finished page side by side
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["coat"], T(250, 520 + (1 - a) * 700) @ S(0.5) @ Rot(-3 + math.sin(t * 2) * 2)),
                                                Draw(P["home"][6], T(740, 1000) @ Rot(1.5 - 1.5 * math.sin(t * 1.3)) @ S(0.55 + 0.04 * k))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["brief"], T(540, 1180 + (1 - a) * 700) @ S(0.8) @ Rot(-3))]

    wide, mid = (540, 1000, 0.95, 0), (560, 820, 1.4, 0.5)
    close = (560, 600, 2.0, -1)
    t0, t1, t2, t3, t4, t5, t6, t7, t8, t9 = (L[i][0] for i in range(10))
    return [
        (0.0, 3.0, s_judge_wide, (540, 1000, 1.0, 0), (580, 940, 1.2, 0), "corridor"),
        (3.0, 3.9, s_hook, (560, 1000, 1.0, 0), (560, 960, 1.12, 0), "corridor"),
        (3.9, t1, s_brief_drop, (540, 1000, 1.1, 0), (540, 980, 1.25, 1), "corridor"),
        (t1, 8.9, s_city_wide, (560, 1040, 0.9, 0), (600, 1000, 1.02, 0), "city"),
        (8.9, 11.9, s_reaper, (540, 980, 1.0, -1), (540, 960, 1.1, 1), "stage"),
        (11.9, t2, s_lincoln_med, (540, 760, 1.5, 0), (540, 800, 1.35, 1), "corridor"),
        (t2, 17.2, s_two_look, (540, 1000, 0.95, 0), (540, 980, 1.05, 0), "city"),
        (17.2, 18.9, s_coat_detail, (540, 900, 1.0, -1), (540, 900, 1.1, 1), "stage"),
        (18.9, t3, s_stanton_close, close, (580, 580, 2.2, 1), "corridor"),
        (t3, 22.6, s_harding_hand, mid, (620, 840, 1.55, 0.6), "corridor"),
        (22.6, 24.4, s_brief_back, (540, 1000, 1.2, 0), (540, 980, 1.35, -1), "corridor"),
        (24.4, t4, s_lincoln_react, close, (540, 560, 2.3, 1), "corridor"),
        (t4, 27.6, s_court_wide, (540, 1000, 0.95, 0), (560, 980, 1.08, 0), "court"),
        (27.6, 29.2, s_lincoln_listen, (540, 540, 2.0, 1), (520, 560, 2.2, -1), "court"),
        (29.2, t5, s_stanton_argue, (560, 560, 2.0, -1), (580, 580, 2.2, 1), "court"),
        (t5, t6, s_gavel, (560, 960, 1.15, 0), (560, 940, 1.35, 1), "court"),
        (t6, 37.4, s_war_wide, (540, 1000, 0.95, 0), (560, 980, 1.08, 0), "war"),
        (37.4, t7, s_stanton_war, close, (570, 570, 2.25, 1), "war"),
        (t7, 41.8, s_coat_hook, (540, 900, 1.0, -1), (540, 900, 1.08, 1), "stage"),
        (41.8, t8, s_brief_lamp, (540, 960, 1.0, 1), (540, 940, 1.22, -1), "stage"),
        (t8, 45.7, s_coat_and_brief, (540, 980, 1.0, 0), (540, 960, 1.15, 0), "stage"),
        (45.7, 48.0, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (48.0, 49.8, s_side, (540, 980, 1.0, 0), (540, 960, 1.12, 0), "stage"),
        (49.8, 51.5, s_homepage_done, (540, 960, 0.95, 0), (540, 940, 1.3, 0), "stage"),
        (51.5, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"coat,", "brief.", "1855.", "clothes,", "snub", "unopened", "unread.", "wins.", "coat.", "work.", "first", "homepage"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 10]                    # the CTA card carries the last line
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
    if t - a < 0.25 and prev_loc == loc:
        cam.zoom *= 1 + pulse(t - a, 0.035, decay=12)
    img = compose(fn(t, k), cam, bg=brand.BLACK)
    if i and prev_loc != loc and t - a < WHIP:
        img = img.filter(ImageFilter.GaussianBlur(14 * (1 - (t - a) / WHIP)))
    img = fin(img, t)
    if t < 2.4:                                                             # the hook card: says something different from the voice
        band = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(band).rectangle((0, 205, img.width, 455), fill=(10, 10, 14, 215))
        img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
        img = brand.caption(img, "They never opened\n*his brief.*", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to whoever is judging", "your business by its homepage"), hit=CTA_HIT - CTA_START, length=END - CTA_START)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    if mode == "stills":
        ts = [min(s[0] + 0.05 if i == 0 else (s[0] + s[1]) / 2, s[1] - 0.02) for i, s in enumerate(SH)] + [CTA_HIT + 1.5]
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
