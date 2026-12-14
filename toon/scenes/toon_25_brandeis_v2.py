"""toon-25-brandeis-v2 (redo of toon-25-brandeis): "He answered the Supreme Court before it asked" (~58 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-25-brandeis/story.md. Sources: sources/toon-25-brandeis.md.
Voice: reels/toon-25-brandeis/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Louis Brandeis, a white-bearded justice in the spirit of Justice Brewer, a court clerk; the nine on the bench are invented
silhouettes; all long dead or invented), new sets (the Supreme Court chamber, a steaming laundry). Light colour: saffron (brass
lamps, the clock hand, the gilt on the reports).

Usage (from toon-render/toon):  python -P scenes/toon_25_brandeis_v2.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-25-brandeis-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_B, SK_B_D = hexrgb("#e2b48c"), hexrgb("#76508a")          # Brandeis: sallow, lean
SK_J, SK_J_D = hexrgb("#f0c3a8"), hexrgb("#8a6094")          # the justice: pink and well fed
SK_C, SK_C_D = hexrgb("#f4dcc6"), hexrgb("#8c6e9a")          # the clerk: pale from the archive
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#9a6a14")
GLOW = hexrgb("#fff2c9")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161b3d"), hexrgb("#0d1028")
MARBLE, MARBLE_D = hexrgb("#aab0cf"), hexrgb("#656c97")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3d2f52"), hexrgb("#241a37")
HAIR, HAIR_D = hexrgb("#14101c"), hexrgb("#0a0810")
WHITEHAIR = hexrgb("#e9eaf5")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
COPPER, COPPER_D = hexrgb("#d9965a"), hexrgb("#8a5230")
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")
GOWN, GOWN_D = hexrgb("#3550d8"), hexrgb("#1e2f94")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
CLOTH, CLOTH_D = hexrgb("#ece9e1"), hexrgb("#a7a9c4")
BRICK, BRICK_D = hexrgb("#242c5c"), hexrgb("#161b3f")
EXPRS = ("neutral", "blink", "smug", "shock", "joy", "anger")


def label(p, x, y, text, size, color):
    f = brand.font(int(size * p.k), 700)
    xy = p.px([(x, y)])[0]
    p.draw.text(xy, text, font=f, fill=tuple(color) + (255,), anchor="mm")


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
        p.reseed(seed + abs(sx))
        p.shape(ellipse(sx * ear_x, -420, ear[0], ear[1], 14), sk if sx < 0 else sd, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, sk, jitter=0)
    p.fill([(60, -760), (330, -760), (330, 80), (-20, 80), (50, -300)], sd, clip="face", jitter=1.2)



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



# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def brandeis_head(expr, seed=611):
    """Louis Brandeis (1856-1941), caricature: a long, craggy, hollow-cheeked face, a very high forehead under a swept dark crest, huge
    drooping brows over deep-set sad eyes, a long nose, big ears, a thin straight mouth."""
    p = Part(900, 1250, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.6}.get(expr, 0.0)
    face = _face(0.84, chin=30 + jaw * 30)
    head_base(p, seed, face, (SK_B, SK_B_D), ear=(36, 66), ear_x=124)
    p.fill([(-100, -640), (-50, -690), (-40, -560), (-90, -520)], hexrgb("#f4cfa8"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_B, SK_B_D), eye=(46, -430), mouth_y=-132, mw=34, jaw=jaw, brow_w=17, nose_w=1.4)
    for sx in (-1, 1):
        p.ink([(sx * 104, -330), (sx * 84, -230), (sx * 56, -150)], w=3.8, color=FINE, alpha=210)             # hollow cheeks
        p.ink([(sx * 36, -330), (sx * 56, -290)], w=2.6, color=FINE, alpha=170)
        p.ticks(ellipse(sx * 48, -392, 34, 14, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=150)       # bags
        p.ink([(sx * 30, -196), (sx * 50, -150), (sx * 40, -92)], w=2.8, color=FINE, alpha=170)             # the lines by the mouth
    p.ink([(-30, -56), (0, -40), (30, -56)], w=3.2, color=FINE, alpha=180)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-120, -610), (-132, -720), (-90, -810), (-10, -846), (80, -830), (132, -750), (126, -640), (92, -690), (44, -740), (-10, -730),
             (-50, -690), (-96, -650)], HAIR, w=4.4)                                                              # the swept crest
    for k in range(5):
        p.ink([(-90 + k * 38, -820 + (k % 2) * 8), (-70 + k * 38, -740)], w=2.6, color=BLUE_L, alpha=140)
    p.sparkle(20, -820, 12)
    return p.done()


def judge_head(expr, seed=711):
    """A white-bearded justice (in the spirit of Justice Brewer), caricature: a round pink face, a bald dome with two white wings of hair, a
    great white beard down to the chest, a white moustache, small round gold spectacles, bushy white brows."""
    p = Part(1000, 1300, 500, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(1.16, chin=20 + jaw * 26)
    head_base(p, seed, face, (SK_J, SK_J_D), ear=(28, 46), ear_x=156)
    p.fill([(-150, -640), (-70, -690), (-60, -560), (-130, -520)], hexrgb("#fbd9c4"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_J, SK_J_D), eye=(62, -430), mouth_y=-132, mw=38, jaw=jaw, brow_w=9, nose_w=1.05)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 108, -262, 40, 30, 14), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=100)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 62, -430, 44, 40, 20), w=3.8, color=GOLD)                                              # spectacles
        p.shape([(sx * 128, -600), (sx * 164, -540), (sx * 164, -430), (sx * 140, -480), (sx * 120, -560)], WHITEHAIR, w=3.6)   # wings
        p.shape([(sx * 60, -520), (sx * 110, -540), (sx * 112, -498), (sx * 62, -486)], WHITEHAIR, w=3.4)       # bushy brows
        p.shape([(sx * 4, -178), (sx * 60, -196), (sx * 112, -172), (sx * 122, -128), (sx * 70, -150), (sx * 6, -150)], WHITEHAIR, w=3.8)  # moustache
        p.shape([(sx * 130, -400), (sx * 152, -300), (sx * 150, -150), (sx * 116, -50), (sx * 90, -150), (sx * 100, -300)], WHITEHAIR, w=4)   # whiskers
    p.ink([(-30, -436), (30, -436)], w=3, color=GOLD)
    p.shape([(-110, -50), (-124, 120), (-70, 260), (0, 300), (70, 260), (124, 120), (110, -50), (60, -70), (0, -64), (-60, -70)], WHITEHAIR, w=4.8)  # beard
    for k in range(5):
        p.ink([(-70 + k * 35, -40 + (k % 2) * 10), (-76 + k * 38, 200 + (k % 3) * 10)], w=2.6, color=PALE_D, alpha=190)
    p.dash_row([(-90, -640), (-60, -668)], spacing=10, length=6, w=2, color=BLUE_L, angle=1.3, alpha=150)
    p.sparkle(-10, -710, 14)
    p.sparkle(-72, -444, 9)
    return p.done()


def clerk_head(expr, seed=811):
    """The court clerk (invented), caricature: a narrow head, an enormous forehead with three strands of hair, huge round glasses, giant
    ears, a tiny moustache and a pinched mouth."""
    p = Part(900, 1250, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.7, chin=28 + jaw * 28)
    head_base(p, seed, face, (SK_C, SK_C_D), ear=(46, 78), ear_x=104)
    p.fill([(-80, -640), (-40, -690), (-30, -560), (-70, -520)], hexrgb("#fff0e2"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_C, SK_C_D), eye=(40, -430), mouth_y=-112, mw=28, jaw=jaw, brow_w=7, nose_w=1.1)
    p.ticks(ellipse(46, -280, 28, 26, 12), n=7, length=(3, 6), w=1.6, color=FINE, alpha=130)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 40, -430, 50, 48, 22), w=4.2, color=GOLD)                                              # the big round glasses
        p.fill(ellipse(sx * 40, -430, 48, 46, 22), GLOW, jitter=0, alpha=26)
    p.ink([(-8, -436), (8, -436)], w=3.4, color=GOLD)
    p.sparkle(-62, -452, 10)
    p.shape([(-24, -170), (0, -178), (24, -170), (30, -150), (0, -158), (-30, -150)], HAIR, w=3.2)
    for k, x in enumerate((-30, 0, 30)):
        p.ink([(x, -690), (x + (k - 1) * 14, -770 - k % 2 * 12)], w=3.2, color=HAIR)
    return p.done()


def body(kind, seed):
    """'brandeis' = a black frock coat with long lapels, a white shirt and high collar, a dark blue tie, a saffron watch chain; 'judge' = a
    wide black robe, a white jabot, a gold clasp; 'clerk' = a narrow grey-blue waistcoat over white sleeves with garters, a blue bow tie.
    Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"brandeis": (SK_B, SK_B_D), "judge": (SK_J, SK_J_D), "clerk": (SK_C, SK_C_D)}[kind]
    p.shape([(-40, -30), (40, -30), (48, 50), (-48, 50)], sk[1], w=4)
    if kind == "brandeis":
        b = [(-44, 20), (-220, 70), (-300, 190), (-320, 700), (-340, 1000), (340, 1000), (320, 700), (300, 190), (220, 70), (44, 20)]
        col, col_d = BLACKC, BLACKC_D
    elif kind == "judge":
        b = [(-40, 20), (-300, 80), (-410, 200), (-440, 700), (-470, 1000), (470, 1000), (440, 700), (410, 200), (300, 80), (40, 20)]
        col, col_d = BLACKC, BLACKC_D
    else:
        b = [(-40, 20), (-200, 70), (-250, 190), (-250, 700), (-270, 1000), (270, 1000), (250, 700), (250, 190), (200, 70), (40, 20)]
        col, col_d = hexrgb("#2a3a78"), hexrgb("#1b2655")
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "brandeis":
        p.shape([(-90, 30), (90, 30), (70, 900), (-70, 900)], PALE, w=4.4)                                    # the shirt front
        p.shape([(-62, 8), (62, 8), (56, 70), (-56, 70)], PALE, w=3.6)                                         # the high collar
        p.shape([(-18, 70), (18, 70), (30, 330), (0, 360), (-30, 330)], BLUE, w=3.6)                           # the tie
        p.shape([(-200, 80), (-96, 36), (-110, 640), (-230, 660)], col_d, w=4.4)                               # lapels
        p.shape([(200, 80), (96, 36), (110, 640), (230, 660)], col_d, w=4.4)
        p.ink([(-70, 470), (-40, 520), (0, 530), (40, 520), (70, 470)], w=5, color=LIGHT)                     # the watch chain
        p.sparkle(-30, 524, 12)
        for y in (560, 700, 840):
            p.shape(ellipse(0, y, 12, 12, 10), INK, w=2)
        p.dash_row([(-300, 300), (-290, 900)], spacing=18, length=8, w=2, color=BLUE_L, angle=1.4, alpha=110)
    elif kind == "judge":
        p.shape([(-90, 40), (90, 40), (130, 340), (0, 280), (-130, 340)], PALE, w=4.4)                         # the jabot
        for k in range(4):
            p.ink([(-70 + k * 46, 80), (-80 + k * 54, 300 - (k % 2) * 20)], w=2.6, color=PALE_D, alpha=190)
        p.shape(ellipse(0, 280, 18, 18, 10), GOLD, w=3.4)
        p.sparkle(-6, 272, 11)
        p.ink([(-250, 150), (-340, 900)], w=3.2, color=FINE, alpha=170)
        p.ink([(250, 150), (340, 900)], w=3.2, color=FINE, alpha=170)
        p.dots([(-400, 400), (400, 400), (430, 960), (-430, 960)], n=50, r=(2.6, 4), color=BLUE_L, alpha=100)
    else:
        p.shape([(-110, 30), (110, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-54, 70), (-6, 90), (-54, 130)], BLUE, w=3.2)                                              # bow tie
        p.shape([(54, 70), (6, 90), (54, 130)], BLUE, w=3.2)
        p.shape(ellipse(0, 92, 12, 12, 8), BLUE_D, w=2.6)
        p.shape([(-240, 100), (-100, 40), (-110, 700), (-250, 720)], col_d, w=4.4)                           # waistcoat panels
        p.shape([(240, 100), (100, 40), (110, 700), (250, 720)], col_d, w=4.4)
        for y in (260, 400, 540):
            p.shape(ellipse(0, y, 11, 11, 10), LIGHT, w=2)
        p.dash_row([(-240, 560), (0, 566), (240, 560)], spacing=16, length=8, w=2, color=BLUE_L, angle=1.4, alpha=130)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def mini_judge(p, x, y, s, beard, seed):
    """A small justice seated behind the bench: head, robe, beard or moustache."""
    p.reseed(seed)
    p.shape([(x - 120 * s, y + 360 * s), (x - 90 * s, y + 130 * s), (x, y + 90 * s), (x + 90 * s, y + 130 * s), (x + 120 * s, y + 360 * s)],
            BLACKC, w=4)
    p.shape([(x - 26 * s, y + 90 * s), (x + 26 * s, y + 90 * s), (x + 14 * s, y + 170 * s), (x - 14 * s, y + 170 * s)], PALE, w=2.8)
    p.shape(ellipse(x, y, 56 * s, 70 * s, 16), SK_J_D, w=4)
    p.fill(ellipse(x + 14 * s, y + 6 * s, 40 * s, 56 * s, 14), hexrgb("#5a4278"), jitter=0.6, alpha=120)
    for sx in (-1, 1):
        p.shape(ellipse(sx * 24 * s + x, y - 10 * s, 11 * s, 7 * s, 10), LILAC, w=2)
        p.fill(ellipse(sx * 24 * s + x, y - 9 * s, 3 * s, 3 * s, 6), INK, jitter=0)
        p.ink([(sx * 40 * s + x, y - 28 * s), (sx * 10 * s + x, y - 24 * s)], w=3.4)
    if beard:
        p.shape([(x - 56 * s, y + 10 * s), (x - 46 * s, y + 100 * s), (x, y + 140 * s), (x + 46 * s, y + 100 * s), (x + 56 * s, y + 10 * s),
                 (x + 20 * s, y + 40 * s), (x - 20 * s, y + 40 * s)], WHITEHAIR, w=3.4)
    else:
        p.shape([(x - 34 * s, y + 38 * s), (x, y + 30 * s), (x + 34 * s, y + 38 * s), (x + 20 * s, y + 52 * s), (x - 20 * s, y + 52 * s)],
                WHITEHAIR, w=3)
        p.shape([(x - 50 * s, y - 56 * s), (x, y - 80 * s), (x + 50 * s, y - 56 * s), (x + 40 * s, y - 36 * s), (x - 40 * s, y - 36 * s)],
                WHITEHAIR, w=3)


def court(seed=301):
    """The Supreme Court chamber at night: a dark wall, four fluted marble columns, a vast ultramarine drape behind the bench with a gilt seal,
    nine justices seated behind a long raised bench with two brass lamps, a marble floor."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 900), (-480, 900)], n=100, r=(2, 3.6), color=BLUE_L, alpha=60)
    p.shape([(60, -140), (1020, -140), (1060, 640), (20, 640)], BLUE_D, w=5.4)                             # the drape
    for x in range(100, 1000, 90):
        p.ink([(x, -120), (x + 10 * ((x // 90) % 3 - 1), 620)], w=4.4, color=BLUE, alpha=210)
        p.fill([(x, -120), (x + 44, -120), (x + 50, 620), (x + 6, 620)], BLUE, jitter=0.5, alpha=70)
    p.shape(ellipse(540, 100, 150, 150, 36), GOLD, w=6)                                                      # the gilt seal
    p.shape(ellipse(540, 100, 110, 110, 30), GOLD_D, w=3.6)
    p.dash_row([(440, 100), (540, 40), (640, 100)], spacing=14, length=8, w=3, color=GLOW, angle=1.4)
    p.dash_row([(450, 140), (630, 140)], spacing=14, length=8, w=3, color=GLOW, angle=1.4)
    p.sparkle(480, 50, 20)
    for cx in (-300, -20, 1060, 1380):                                                                       # columns
        p.shape([(cx - 80, -100), (cx + 80, -100), (cx + 76, 800), (cx - 76, 800)], MARBLE, w=5.4)
        p.fill([(cx + 10, -100), (cx + 84, -100), (cx + 80, 800), (cx + 6, 800)], MARBLE_D, jitter=0.5, alpha=210)
        for dx in (-44, -8, 28, 60):
            p.ink([(cx + dx, -80), (cx + dx + 2, 780)], w=2.6, color=FINE, alpha=170, taper=(0.02, 0.02))
        p.shape(box(cx - 110, -140, cx + 110, -80, 6), MARBLE, w=5)
        p.shape(box(cx - 108, 780, cx + 108, 840, 6), MARBLE_D, w=5)
    for i in range(9):                                                                                       # nine justices
        x = -330 + i * 233
        mini_judge(p, x if i % 2 == 0 else x, 420 + (i % 2) * 14, 0.78, beard=i % 3 != 1, seed=seed + 31 * i)
    p.shape([(-480, 640), (1580, 640), (1580, 880), (-480, 880)], WOOD, w=6)                                 # the bench
    p.fill([(700, 640), (1590, 640), (1590, 890), (560, 890)], WOOD_D, jitter=0.8, alpha=220)
    p.ink([(-470, 650), (1570, 650)], w=9, color=GOLD)
    for k in range(9):
        p.shape(box(-440 + k * 230, 690, -280 + k * 230, 850, 8), WOOD_D, w=3.6)
        p.dash_row([(-428 + k * 230, 720), (-292 + k * 230, 720)], spacing=14, length=7, w=2, color=GOLD_D, angle=1.4, alpha=170)
    for lx in (200, 900):                                                                                    # brass lamps
        p.ink([(lx, 640), (lx, 520)], w=9, color=GOLD)
        p.shape(ellipse(lx, 500, 52, 40, 16), GLOW, w=4)
        p.fill(ellipse(lx, 500, 190, 150, 24), LIGHT, jitter=0, alpha=40)
        p.sparkle(lx - 18, 490, 16)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    for k in range(10):
        y = 920 + k * k * 8 + k * 20
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=160, taper=(0.02, 0.02))
    for x in range(-480, 1600, 190):
        p.ink([(x, 880), (x + (x - 540) * 0.5, 1580)], w=2.6, color=FINE, alpha=140, taper=(0.02, 0.02))
    return p.done()


def laundry(seed=321):
    """An Oregon laundry: brick wall, an arched window with moon, lines of hung sheets, a copper boiler with a glowing firebox, washtubs
    of suds, steam."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, BRICK, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], BRICK_D, clip="wall", jitter=1.0)
    for r, y in enumerate(range(-80, 1560, 70)):
        p.ink([(-480, y), (1580, y + 2)], w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
        for x in range(-480 + (r % 2) * 90, 1580, 180):
            p.ink([(x, y), (x + 1, y + 70)], w=2.2, color=FINE, alpha=130, taper=(0.02, 0.02))
    x, y, w, h = 80, 120, 360, 640                                                                          # the arched window
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], SKY, w=5.6)
    p.shape(ellipse(x + 240, y + 230, 54, 54, 24), PALE, w=3.6)
    p.dots([(x + 20, y + 100), (x + w - 20, y + 100), (x + w - 20, y + 330), (x + 20, y + 330)], n=16, r=(1.4, 2.6), color=PALE, alpha=190)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4.6)
    p.ink([(x + 4, y + h * 0.5), (x + w - 4, y + h * 0.5)], w=4.6)
    p.shape(box(x - 20, y + h - 4, x + w + 20, y + h + 24, 4), IRON, w=4)
    for ly, sag in ((420, 60), (610, 50)):                                                                  # lines of sheets
        p.ink([(-480, ly), (550, ly + sag), (1580, ly)], w=4, color=IRON)
        for sx in range(-360, 1500, 190):
            sy = ly + sag * (1 - ((sx - 550) / 1030) ** 2)
            p.reseed(seed + abs(sx))
            p.shape([(sx, sy), (sx + 130, sy + 4), (sx + 124, sy + 210), (sx + 64, sy + 232), (sx + 4, sy + 206)], PALE, w=4)
            p.fill([(sx + 70, sy), (sx + 134, sy), (sx + 128, sy + 210), (sx + 64, sy + 236)], PALE_D, jitter=0.6, alpha=170)
            p.ink([(sx + 8, sy + 52), (sx + 124, sy + 56)], w=5, color=BLUE)
            p.ink([(sx + 8, sy + 70), (sx + 124, sy + 74)], w=3, color=BLUE)
    bx = 1000                                                                                               # the copper boiler
    p.shape([(bx, 520), (bx + 430, 520), (bx + 460, 1400), (bx - 30, 1400)], COPPER, w=6.4)
    p.fill([(bx + 230, 520), (bx + 440, 520), (bx + 466, 1410), (bx + 190, 1410)], COPPER_D, jitter=0.6, alpha=200)
    p.shape(ellipse(bx + 215, 520, 215, 44, 24), COPPER_D, w=5)
    for k in range(6):
        p.shape(ellipse(bx + 20 + k * 80, 700, 10, 10, 8), GOLD, w=2.4)
        p.shape(ellipse(bx + 8 + k * 84, 1250, 10, 10, 8), GOLD, w=2.4)
    p.shape(box(bx + 90, 900, bx + 340, 1170, 20), IRON_D, w=6)                                             # the firebox
    p.shape(box(bx + 120, 930, bx + 310, 1140, 14), LIGHT, w=4.4)
    p.fill(ellipse(bx + 215, 1050, 80, 70, 20), GLOW, jitter=0, alpha=230)
    p.fill(ellipse(bx + 215, 1050, 330, 260, 30), LIGHT, jitter=0, alpha=26)
    p.sparkle(bx + 140, 960, 18)
    p.ink([(bx + 215, 480), (bx + 215, -100)], w=34, color=IRON)
    for tx, ty in ((-300, 1180), (160, 1220), (560, 1190)):                                                 # washtubs
        p.reseed(seed + abs(tx))
        p.shape([(tx - 140, ty), (tx + 140, ty), (tx + 120, ty + 260), (tx - 120, ty + 260)], WOOD, w=5.4)
        for k in (-60, 0, 60):
            p.ink([(tx + k, ty + 8), (tx + k * 0.9, ty + 254)], w=2.8, color=FINE, alpha=190)
        p.ink([(tx - 134, ty + 80), (tx + 128, ty + 80)], w=6, color=IRON)
        p.ink([(tx - 128, ty + 190), (tx + 124, ty + 190)], w=6, color=IRON)
        p.shape(ellipse(tx, ty, 140, 30, 20), PALE, w=4.4)
        for q in range(7):
            p.shape(ellipse(tx - 100 + q * 34, ty - 14 - (q % 3) * 8, 26, 22, 10), PALE, w=2.8)
    return p.done()


def tub_front(seed=981):
    """A big wooden washtub in the foreground with suds and a washboard."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 200), (1240, 200), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, WOOD, jitter=0, smooth=False)
    p.fill([(640, 190), (1260, 190), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, x in enumerate(range(-140, 1240, 160)):
        p.reseed(seed + i)
        p.ink([(x, 210), (x + 8, 640)], w=3.2, taper=(0.04, 0.04))
    p.outline(top, w=5.5)
    p.ink([(-240, 300), (1240, 300)], w=12, color=IRON)
    p.ink([(-240, 540), (1240, 540)], w=12, color=IRON)
    p.shape(ellipse(500, 190, 760, 56, 40), PALE, w=5)
    for q in range(16):
        p.shape(ellipse(-100 + q * 90, 160 - (q % 3) * 14, 44, 34, 12), PALE, w=3)
        p.shape(ellipse(-60 + q * 90, 140 - (q % 4) * 12, 26, 22, 10), CLOTH, w=2.6)
    p.sparkle(100, 140, 14)
    return p.done()


def court_table(seed=391):
    """A long dark table in front of the bench: a gilt edge, a blotter, an inkwell with a saffron lamp glint."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=20, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(top, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], GOLD, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    p.shape(box(60, -10, 320, 40, 4), BLUE_D, w=3.6)
    p.shape(ellipse(1000, 30, 36, 20, 12), IRON, w=3.4)
    p.ink([(1010, 20), (1100, -110), (1130, -120)], w=6, color=PALE)
    p.sparkle(120, 40, 16)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def sheets2(seed=1101):
    """Two thin sheets of paper, ruled with a few lines of law, one curling."""
    p = Part(560, 700, 280, 350, seed=seed)
    for k, (dx, dy, r) in enumerate(((20, 10, 0.05), (-14, 0, -0.04))):
        p.reseed(seed + k)
        pg = [(dx - 200, dy - 280), (dx + 200, dy - 270), (dx + 210, dy + 280), (dx - 190, dy + 290)]
        p.shape(pg, PALE, w=5.4)
        p.fill([(dx + 80, dy - 276), (dx + 206, dy - 270), (dx + 210, dy + 280), (dx + 40, dy + 288)], PALE_D, jitter=0.7, alpha=170)
        for y in range(-220, 240, 52):
            p.ink([(dx - 150, dy + y), (dx + 150 - (y % 3) * 30, dy + y + 3)], w=3.6, color=FINE if k else BLUE_D, alpha=220)
    label(p, -8, -190, "1", 74, BLUE_D)
    p.sparkle(-150, -250, 14)
    return p.done()


def tower(seed=1111):
    """A tall, leaning tower of bound reports: ultramarine, steel and charcoal spines with saffron gilt bands, loose pages sticking out."""
    p = Part(620, 1500, 310, 1400, seed=seed)
    cols = [(BLUE_D, BLUE), (hexrgb("#2a3158"), IRON), (BLUE, BLUE_L), (hexrgb("#222849"), STONE)]
    y = 0
    for k in range(13):
        p.reseed(seed + k)
        h = 86 + (k * 17) % 22
        w = 460 - (k * 41) % 90
        dx = ((k * 53) % 80) - 40 + (12 if k % 2 else -12)
        c, c2 = cols[k % 4]
        p.shape(box(dx - w / 2, y - h, dx + w / 2, y, 8), c, w=5.4)
        p.fill([(dx + w * 0.1, y - h), (dx + w / 2, y - h), (dx + w / 2, y), (dx, y)], c2, jitter=0.6, alpha=120)
        for gx in (-0.36, -0.12, 0.2, 0.4):
            p.ink([(dx + w * gx, y - h + 8), (dx + w * gx, y - 8)], w=6, color=LIGHT, alpha=230)
        p.dash_row([(dx - w * 0.3, y - h * 0.5), (dx + w * 0.3, y - h * 0.5)], spacing=18, length=8, w=3, color=GLOW, angle=1.5, alpha=190)
        p.ink([(dx + w / 2 - 6, y - h * 0.7), (dx + w / 2 + 30 + (k % 3) * 14, y - h * 0.7 + 6)], w=8, color=PALE, alpha=240)   # sheets poke out
        y -= h
    p.sparkle(-150, -1000, 22)
    return p.done()


def clock_face(seed=1121):
    """A big wall clock: gold ring, off-white face, a saffron wedge for a ten-hour day, numerals."""
    p = Part(700, 700, 350, 350, seed=seed)
    p.shape(ellipse(0, 0, 320, 320, 48), GOLD, w=7)
    p.shape(ellipse(0, 0, 276, 276, 48), PALE, w=4.4)
    wedge = [(0, 0)] + [(270 * math.sin(a), -270 * math.cos(a)) for a in np.linspace(0, math.radians(300), 26)]
    p.fill(wedge, LIGHT, jitter=0.4, alpha=190)
    p.fill(ellipse(60, 70, 140, 150, 24), PALE_D, jitter=0.6, alpha=70)
    for h in range(12):
        a = math.radians(h * 30)
        r0, r1 = 236, 270
        p.ink([(r0 * math.sin(a), -r0 * math.cos(a)), (r1 * math.sin(a), -r1 * math.cos(a))], w=6 if h % 3 == 0 else 3.6, color=INK)
    for n, h in ((12, 0), (3, 3), (6, 6), (9, 9), (10, 10)):
        a = math.radians(h * 30)
        label(p, 200 * math.sin(a), -200 * math.cos(a), str(n), 46 if n == 10 else 40, BLUE_D if n != 10 else INK)
    p.sparkle(-140, -200, 20)
    return p.done()


def clock_hand(seed=1122):
    p = Part(100, 600, 50, 540, seed=seed, pivot=(0, 0))
    p.shape([(-12, 30), (12, 30), (6, -230), (0, -250), (-6, -230)], INK, w=3)
    p.shape(ellipse(0, 0, 22, 22, 14), GOLD_D, w=3.4)
    return p.done()


def bag(seed=1131):
    """A doctor's black leather bag with brass clasps and a stethoscope looped over it."""
    p = Part(760, 560, 380, 280, seed=seed)
    p.shape([(-280, -30), (280, -30), (330, 220), (-330, 220)], BLACKC, w=6)
    p.fill([(60, -30), (290, -30), (334, 224), (40, 224)], hexrgb("#2a2a46"), jitter=0.6, alpha=210)
    p.shape([(-250, -30), (-190, -140), (190, -140), (250, -30)], hexrgb("#1c1c34"), w=5.4)
    p.ink([(-160, -140), (-140, -250), (140, -250), (160, -140)], w=14, color=GOLD_D)                            # the handle
    p.shape(box(-60, -50, 60, 40, 6), GOLD, w=4.4)                                                              # clasp
    p.shape(ellipse(0, -4, 12, 12, 8), LIGHT, w=2.6)
    p.shape([(-30, 200), (30, 200), (20, 226), (-20, 226)], GOLD_D, w=2)
    p.ink([(-230, 60), (-100, 190), (120, 190), (240, 60)], w=3.6, color=FINE, alpha=190)
    p.ink([(-240, -10), (-300, 100), (-220, 190), (-110, 110)], w=9, color=IRON)                                # stethoscope
    p.shape(ellipse(-110, 112, 30, 30, 14), GOLD, w=4)
    p.shape(ellipse(-110, 112, 14, 14, 10), PALE, w=2.4)
    p.sparkle(-120, 100, 14)
    p.sparkle(-40, -60, 14)
    return p.done()


def folder(seed=1141):
    """A thick ultramarine report folder tied with a saffron ribbon, a label, pages bulging out of the top."""
    p = Part(700, 700, 350, 350, seed=seed)
    for k in range(5):
        p.reseed(seed + k)
        p.shape([(-250 + k * 14, -250 - k * 6), (230 + k * 12, -256 - k * 8), (240 + k * 10, -80), (-240 + k * 8, -70)], PALE, w=3.6)
    p.shape(box(-300, -190, 300, 290, 14), BLUE_D, w=7)
    p.fill([(100, -190), (310, -190), (310, 300), (50, 300)], hexrgb("#16205e"), jitter=0.6, alpha=170)
    p.shape(box(-260, -150, 260, 250, 8), BLUE, w=4.4)
    p.ink([(-300, 60), (300, 60)], w=24, color=LIGHT)                                                           # the ribbon
    p.ink([(-26, -190), (-26, 290)], w=24, color=LIGHT)
    p.shape(ellipse(-26, 60, 34, 34, 16), GOLD, w=4)
    p.shape(box(-200, -120, 150, -20, 4), PALE, w=3.6)                                                          # label
    label(p, -25, -92, "BRANDEIS BRIEF", 38, BLUE_D)
    p.dash_row([(-190, -50), (140, -50)], spacing=16, length=8, w=2.4, color=PALE_D, angle=1.4)
    p.sparkle(-230, -170, 18)
    return p.done()


def calendar(seed=1151):
    """A tear-off wall calendar: FEBRUARY 1908 above a big 24, rings at the top, a saffron ring round the date."""
    p = Part(600, 760, 300, 380, seed=seed)
    p.shape([(-250, -310), (250, -310), (260, 330), (-260, 330)], PALE, w=7)
    p.fill([(100, -310), (260, -310), (260, 330), (50, 330)], PALE_D, jitter=0.6, alpha=150)
    p.shape(box(-250, -310, 250, -170, 6), BLUE, w=5)
    for x in (-170, -60, 60, 170):
        p.shape(ellipse(x, -330, 14, 24, 10), IRON, w=3.6)
    label(p, 0, -250, "FEBRUARY", 58, PALE)
    label(p, 0, -196, "1908", 36, BLUE_L)
    p.shape(ellipse(0, 40, 170, 150, 30), LIGHT, w=5, line=True)
    p.fill(ellipse(0, 40, 160, 140, 30), PALE, jitter=0)
    label(p, 0, 40, "24", 210, BLUE_D)
    p.ink([(-200, 250), (200, 250)], w=4, color=FINE, alpha=190)
    p.sparkle(-190, -130, 18)
    return p.done()


def gavel(seed=1161):
    """A wooden gavel and its block, with brass bands and a saffron glint."""
    p = Part(800, 600, 400, 300, seed=seed)
    p.shape([(-200, 140), (200, 140), (240, 240), (-240, 240)], WOOD, w=6)
    p.fill([(40, 140), (240, 140), (244, 244), (20, 244)], WOOD_D, jitter=0.6, alpha=210)
    p.shape(ellipse(0, 140, 200, 30, 24), WOOD, w=5)
    p.shape([(-150, -80), (110, -250), (190, -130), (-70, 40)], WOOD, w=6)                                      # the head
    p.fill([(0, -160), (110, -250), (190, -130), (80, -50)], WOOD_D, jitter=0.6, alpha=200)
    p.shape([(-120, -50), (-80, -100), (-10, -60), (-40, -10)], GOLD, w=4)
    p.shape([(100, -240), (150, -270), (200, -150), (170, -120)], GOLD, w=4)
    p.dash_row([(-60, -50), (90, -170)], spacing=20, length=8, w=2, color=GOLD_D, angle=0.9)
    p.shape(tube([(-190, 190), (-60, 20)], [44, 40]), WOOD, w=5)                                                # the handle
    p.sparkle(-90, -80, 18)
    return p.done()


def ruling(seed=1171):
    """A page of the Court's opinion: a heading, a block of lines and one saffron-lit line quoting 'In the brief filed by Mr. Louis D.
    Brandeis'."""
    p = Part(800, 900, 400, 450, seed=seed)
    p.shape([(-340, -410), (340, -420), (350, 410), (-330, 420)], PALE, w=7)
    p.fill([(120, -416), (350, -420), (350, 410), (70, 416)], PALE_D, jitter=0.7, alpha=150)
    p.ink([(-250, -330), (250, -330)], w=9, color=BLUE_D)
    p.ink([(-170, -280), (170, -280)], w=5, color=BLUE_D)
    for y in list(range(-210, -70, 46)) + list(range(110, 380, 46)):
        p.ink([(-270, y), (270 - (y % 3) * 40, y + 2)], w=3.8, color=FINE, alpha=220)
    p.fill([(-290, -60), (290, -60), (290, 90), (-290, 90)], LIGHT, jitter=0.4, alpha=200)
    label(p, 0, -22, "In the brief filed by", 44, INK)
    label(p, 0, 36, "Mr. Louis D. Brandeis", 52, INK)
    p.sparkle(-300, -40, 20)
    return p.done()


def lectern(seed=1181):
    """The advocate's lectern: a slanted desk of dark wood, a gilt rim, a small brass lamp with a saffron globe."""
    p = Part(760, 640, 380, 320, seed=seed)
    p.shape([(-300, -150), (300, -150), (340, 300), (-340, 300)], WOOD, w=7)
    p.fill([(80, -150), (300, -150), (344, 304), (40, 304)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(-320, -190), (320, -190), (310, -140), (-310, -140)], GOLD, w=5)
    p.shape(box(-230, 10, 230, 250, 12), WOOD_D, w=4.4)
    p.dash_row([(-200, 60), (200, 60)], spacing=16, length=8, w=2, color=GOLD_D, angle=1.4, alpha=180)
    p.dash_row([(-200, 200), (200, 200)], spacing=16, length=8, w=2, color=GOLD_D, angle=1.4, alpha=180)
    p.ink([(250, -190), (250, -300)], w=8, color=GOLD)
    p.shape(ellipse(250, -320, 36, 30, 14), GLOW, w=3.4)
    p.fill(ellipse(250, -320, 130, 110, 20), LIGHT, jitter=0, alpha=40)
    p.sparkle(240, -330, 14)
    return p.done()


def sheet_hang(seed=1191):
    """A hanging sheet with blue stripes, pivot at the top."""
    p = Part(300, 420, 150, 20, seed=seed, pivot=(0, 0))
    p.shape([(-130, 0), (130, 6), (124, 340), (60, 372), (-4, 340), (-60, 372), (-124, 338)], PALE, w=5)
    p.fill([(40, 0), (136, 6), (130, 340), (60, 372)], PALE_D, jitter=0.6, alpha=170)
    p.ink([(-124, 60), (124, 66)], w=7, color=BLUE)
    p.ink([(-124, 90), (124, 96)], w=4, color=BLUE)
    return p.done()


def steam_pale(seed=1201):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), PALE, jitter=0, alpha=130)
    return p.done().blurred(14)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {
            "brandeis": {e: brandeis_head(e) for e in EXPRS},
            "judge": {e: judge_head(e) for e in EXPRS},
            "clerk": {e: clerk_head(e) for e in EXPRS},
        },
        "b": {k: body(k, 231 + i) for i, k in enumerate(("brandeis", "judge", "clerk"))},
        "a": {
            "brandeis": arm(BLACKC, BLACKC_D, (SK_B, SK_B_D), seed=541, cuff=True),
            "judge": arm(BLACKC, BLACKC_D, (SK_J, SK_J_D), seed=551),
            "clerk": arm(hexrgb("#2a3a78"), hexrgb("#1b2655"), (SK_C, SK_C_D), seed=561, cuff=True),
        },
        "court": court(), "laundry": laundry(), "tub": tub_front(), "ctable": court_table(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "sheets": sheets2(), "tower": tower(), "clock": clock_face(), "hand": clock_hand(), "bag": bag(), "folder": folder(),
        "cal": calendar(), "gavel": gavel(), "ruling": ruling(), "lectern": lectern(), "sheet": sheet_hang(),
        "steam": steam_pale(), "steam_g": steam_pale(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("court", "laundry"):
        P[k + "_b"] = P[k].blurred(6)
    return P

# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def talking(t, line):
    """Lip flap from the word times of a spoken line: open in the middle of each word."""
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def person(P, who, t, expr="neutral", at=(540, 800), pop=0.0, lean=0.0, scale=1.0, flip=False, arm_pose=0.0, blinkable=True, chin=0.0,
           rest=0.0):
    """One figure: rest arm, body, head, raised arm. arm_pose lifts the right arm (0 hangs, 1 reaches out). flip mirrors the figure."""
    breathe = math.sin(t * 2 * math.pi / 3.0 + len(who))
    sx = -1 if flip else 1
    bm = T(*at) @ Rot(lean) @ S(sx * scale, scale * (1 + 0.008 * breathe))
    if blinkable and expr in ("neutral", "smug") and (t % 3.4) < 0.12:
        expr = "blink"
    heads = P["h"][who]
    if expr not in heads:
        expr = "neutral"
    hm = bm @ T(0, -6 + 2 * breathe + chin) @ Rot(-1.4 * math.sin(t * 1.1 + len(who))) @ S(1 + pop)
    a = P["a"][who]
    return [Draw(a, bm @ T(-250, 150) @ S(-1, 1) @ Rot(80 + 1.0 * breathe - 50 * rest)),
            Draw(P["b"][who], bm),
            Draw(heads[expr], hm),
            Draw(a, bm @ T(250, 160) @ Rot(80 - 120 * arm_pose))]




def court_set(P, t, blurred=False):
    return [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 560), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2))]


def laundry_set(P, t, blurred=False):
    return [Draw(P["laundry_b"] if blurred else P["laundry"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(1200, 1100), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.6))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def steam_on(P, t, x, y, n=4, s=1.0):
    out = []
    for i in range(n):
        ph = (t * 0.45 + i / n) % 1
        out.append(Draw(P["steam"], T(x + 40 * math.sin(ph * 6 + i) * s + (i - n / 2) * 60 * s, y - ph * 340 * s) @ S((0.6 + ph) * s),
                        depth=1.1, alpha=max(0.0, 0.55 * (1 - ph))))
    return out


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location) — times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 9 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    def s_hook(t, k):            # frame 0: Brandeis at the lectern with two thin sheets; a tower of reports beside him; nine justices above
        return court_set(P, t) + person(P, "brandeis", t, "neutral", at=(310, 960), scale=0.72, arm_pose=0.55 + 0.03 * math.sin(t * 3),
                                        lean=-1) + [
            Draw(P["lectern"], T(300, 1440) @ S(0.98), depth=1.05),
            Draw(P["tower"], T(810 + 14 * math.exp(-(t + 0.5) * 2.5) * math.sin((t + 0.5) * 14),
                               1560 - 300 * math.exp(-(t + 0.5) * 2.8) * abs(math.cos((t + 0.5) * 9)) + 3 * math.sin(t * 1.4))
                 @ Rot(3.0 * math.exp(-(t + 0.5) * 2.0) * math.sin((t + 0.5) * 12) + 0.8 * math.sin(t * 1.2)) @ S(0.9), depth=1.08),
            Draw(P["sheets"], T(470 + 9 * math.sin(t * 38), 1180 + 14 * math.sin(t * 31)) @ Rot(-10 + 4 * math.sin(t * 29)) @ S(0.46), depth=1.1)]

    def s_sheets(t, k):          # the two thin pages, up close, trembling slightly
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["sheets"], T(540, 1000 + (1 - a) * 700) @ Rot(-4 + 3 * math.sin(t * 2.4)) @ S(1.5 + 0.1 * k))]

    def s_judge_shock(t, k):     # a justice stares down at the thin pages
        return court_set(P, t, blurred=True) + person(P, "judge", t, "neutral" if k < 0.45 else "shock", at=(540, 800), blinkable=False,
                                                      pop=pulse(max(0, k - 0.45) * 2.2, 0.05), lean=-2 + 3 * k)

    def s_laundry(t, k):         # the laundry: steam, sheets swaying, a wash tub in front
        return laundry_set(P, t) + steam_on(P, t, 1330, 1040, 5, 1.1) + [Draw(P["tub"], T(260, 1330), depth=0.95)]

    def s_clock(t, k):           # the clock face: the saffron wedge is the ten-hour day
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["clock"], T(540, 980 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.4)) @ S(1.5 + 0.1 * k))]

    def s_bran_close(t, k):
        return court_set(P, t, blurred=True) + person(P, "brandeis", t, "neutral", at=(540, 790), chin=2 * k, lean=-1 + 2 * k)

    def s_stack_drop(t, k):      # the whole tower drops onto the stage
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["tower"], T(540, 1700 - 900 * (1 - min(1, a))) @ Rot(-3 * (1 - a) + 1) @ S(1.0), depth=1.0)]

    def s_clerk_haul(t, k):      # the clerk stumbles in with a tower of reports; a justice watches
        x = 220 + 560 * ease(k)
        return court_set(P, t) + person(P, "clerk", t, "shock" if k > 0.35 else "neutral", at=(x, 1010), scale=0.62, arm_pose=0.5,
                                        lean=4 * math.sin(t * 6), blinkable=False) + [
            Draw(P["tower"], T(x + 170, 1640) @ Rot(2 * math.sin(t * 5)) @ S(0.5), depth=1.05),
            Draw(P["ctable"], T(250, 1380), depth=0.95)]

    def s_doctor(t, k):          # a doctor's bag and a folder of reports
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["bag"], T(540, 1180 + (1 - a) * 700) @ Rot(-3 + 2 * math.sin(t * 1.5)) @ S(1.05 + 0.06 * k)),
                                  Draw(P["folder"], T(420 + 120 * ease(k), 640) @ Rot(-8) @ S(0.62), depth=1.1, alpha=min(1, k * 4))]

    def s_clock_spin(t, k):      # the clock hand whirls round: long hours
        return stage_set(P, t) + [Draw(P["clock"], T(540, 980) @ S(1.5 + 0.06 * k)),
                                  Draw(P["hand"], T(540, 980) @ S(1.5 + 0.06 * k) @ Rot(-60 + 900 * ease(k)), depth=1.0)]

    def s_judge_think(t, k):     # the justice weighs it
        return court_set(P, t, blurred=True) + person(P, "judge", t, "smug" if k > 0.55 else "neutral", at=(540, 800), blinkable=False,
                                                      lean=1 - 2 * k)

    def s_bran_smug(t, k):       # Brandeis, calm: he answers before anyone asks
        return court_set(P, t, blurred=True) + person(P, "brandeis", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                      blinkable=False)

    def s_slide(t, k):           # he slides the tower of reports onto the lectern; justices lean forward
        a = ease(min(1, k * 1.4))
        return court_set(P, t) + person(P, "brandeis", t, "neutral", at=(300, 960), scale=0.72, arm_pose=0.75 * a, lean=-1 + 2 * a) + [
            Draw(P["lectern"], T(300, 1440) @ S(0.98), depth=1.05),
            Draw(P["tower"], T(1000 - 520 * a, 1560) @ S(0.9), depth=1.08)]

    def s_calendar(t, k):
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["cal"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + 1.5 * math.sin(t * 1.4)) @ S(1.55 + 0.08 * k))]

    def s_bench_nod(t, k):       # three justices nod, one after another
        out = court_set(P, t)
        for i, (x, ph) in enumerate(((220, 0.0), (540, 0.15), (860, 0.3))):
            nod = max(0.0, math.sin((k * 2.0 - ph) * math.pi * 2)) * 7
            out += person(P, "judge", t, "joy" if k > 0.45 + ph else "neutral", at=(x, 830 + nod), scale=0.42, blinkable=False, lean=nod * 0.3)
        return out + [Draw(P["ctable"], T(250, 1380), depth=0.95)]

    def s_gavel(t, k):           # the gavel comes down
        hit = max(0.0, 1 - abs(k - 0.55) * 7)
        return stage_set(P, t) + [Draw(P["gavel"], T(540, 1000) @ Rot(-14 + 14 * ease(min(1, k * 1.7)) + 3 * math.sin(t * 2)) @ S(1.55 + 0.08 * hit),
                                       depth=1.0)]

    def s_ruling(t, k):          # the Court's opinion names his brief
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["ruling"], T(540, 980 + (1 - a) * 700) @ Rot(-2 + 2 * a + math.sin(t * 1.5)) @ S(1.1 + 0.08 * k))]

    def s_judge_writes(t, k):    # the justice nods, pleased
        return court_set(P, t, blurred=True) + person(P, "judge", t, "joy" if k > 0.4 else "neutral", at=(540, 800), blinkable=False,
                                                      pop=pulse(max(0, k - 0.4) * 2.2, 0.05), lean=1 - 2 * k)

    def s_folder(t, k):          # the folder with its name on it
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["folder"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.5)) @ S(1.6 + 0.08 * k))]

    def s_bran_joy(t, k):
        return court_set(P, t, blurred=True) + person(P, "brandeis", t, "joy", at=(540, 790), pop=pulse(k * 2.4, 0.06), blinkable=False,
                                                      arm_pose=0.5 * spring(k * 2.0))

    def s_clerk_judges(t, k):    # the clerk watches the justices lean back, nothing left to ask
        return court_set(P, t) + person(P, "clerk", t, "joy" if k > 0.3 else "neutral", at=(300, 1010), scale=0.62, blinkable=False,
                                        arm_pose=0.4) + person(P, "judge", t, "smug", at=(800, 960), scale=0.6, flip=True, blinkable=False) + [
            Draw(P["ctable"], T(250, 1380), depth=0.95)]

    def s_answer_table(t, k):    # his answer, already on the table
        a = spring(k * 2.0)
        return court_set(P, t, blurred=True) + [Draw(P["ctable"], T(-100, 1000) @ S(1.5), depth=1.0),
                                                Draw(P["folder"], T(540, 760 + (1 - a) * 700) @ Rot(-4 + 3 * a) @ S(0.95 + 0.06 * k), depth=1.1)]

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["folder"], T(540, 1160 + (1 - a) * 700) @ S(0.42) @ Rot(-2))]

    wide, close = (540, 1000, 0.95, 0), (560, 500, 1.7, -1)
    t = [L[i][0] for i in range(10)]
    return [
        (0.0, 1.3, s_hook, (540, 1020, 1.0, 0), (440, 1060, 1.3, 0), "court"),
        (1.3, 4.3, s_sheets, (540, 960, 1.1, -1), (540, 940, 1.25, 1), "stage"),
        (4.3, t[1], s_judge_shock, (540, 560, 1.6, 1), (540, 540, 1.75, -1), "court"),
        (t[1], 8.6, s_laundry, (500, 1000, 1.0, 0), (540, 980, 1.1, 0), "laundry"),
        (8.6, 10.2, s_clock, (540, 980, 1.0, 1), (540, 960, 1.15, -1), "stage"),
        (10.2, t[2], s_bran_close, close, (580, 500, 1.8, 1), "court"),
        (t[2], 13.8, s_stack_drop, (540, 980, 0.92, 1), (540, 960, 1.05, -1), "stage"),
        (13.8, 15.6, s_clerk_haul, (500, 1000, 0.95, 0), (560, 980, 1.08, 0), "court"),
        (15.6, t[3], s_doctor, (540, 960, 1.0, -1), (540, 940, 1.18, 1), "stage"),
        (t[3], 19.0, s_clock_spin, (540, 980, 1.0, 0), (540, 960, 1.12, 0), "stage"),
        (19.0, t[4], s_judge_think, (540, 560, 1.6, 1), (540, 540, 1.75, -1), "court"),
        (t[4], 23.0, s_bran_smug, close, (570, 500, 1.8, 1), "court"),
        (23.0, t[5], s_slide, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "court"),
        (t[5], 28.8, s_calendar, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (28.8, 31.0, s_bench_nod, (540, 1000, 0.95, 0), (560, 980, 1.06, 0), "court"),
        (31.0, t[6], s_gavel, (540, 960, 1.0, -1), (540, 940, 1.2, 1), "stage"),
        (t[6], 35.8, s_ruling, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (35.8, t[7], s_judge_writes, (550, 560, 1.6, 1), (550, 540, 1.78, -1), "court"),
        (t[7], 41.0, s_folder, (540, 960, 1.0, -1), (540, 940, 1.18, 1), "stage"),
        (41.0, t[8], s_bran_joy, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "court"),
        (t[8], t[8] + 3.2, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (t[8] + 3.2, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"two", "hundred", "reports", "hurt", "answers", "unanimous", "disagrees", "copious", "brief", "answer", "first", "homepage",
       "facts", "law"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 9]                    # the CTA card carries the last line
    for w in words:
        cur.append(w)
        end = w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13
        if end:
            out.append((cur[0]["s"], " ".join(f"*{x['w']}*" if x["w"].strip('.,?!:"').lower() in KEY else x["w"] for x in cur)))
            cur = []
    if cur:
        out.append((cur[0]["s"], " ".join(x["w"] for x in cur)))
    return out


CAPS = chunks()
WHIP = 5 / FPS
CARD_END = 1.5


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
    if t < CARD_END:                                                        # the hook card: says something different from the voice
        band = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(band).rectangle((0, 205, img.width, 455), fill=(10, 10, 14, 215))
        img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
        img = brand.caption(img, "Brought *facts*\nto a law fight", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur and t >= CARD_END:                                              # subtitles start after the card, which stands alone
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))
    return img if t < CARD_END else brand.logo_bug(img)               # no mark on frame 0


LEAD_SIZE = 72


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to a firm owner", "who answers before clients ask"), lead_size=LEAD_SIZE, sub_size=LEAD_SIZE,
                   sub=("We'll make the first version", "of your homepage.", "Free, in 48 hours."), hit=CTA_HIT - CTA_START,
                   length=END - CTA_START)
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
