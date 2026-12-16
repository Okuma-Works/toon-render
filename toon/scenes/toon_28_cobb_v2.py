"""toon-28-cobb-v2 (redo of toon-28-cobb): "Midnight, hungry friend, open fridge" (~51 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-28-cobb-v2/story.md. Sources: sources/toon-28-cobb.md.
Voice: reels/toon-28-cobb/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Bob Cobb, a caricature of the long-dead Brown Derby owner; Sid Grauman, long dead, a small round showman), new sets (a Hollywood
street at night with the derby-hat restaurant, the steel kitchen with a glowing fridge). Light colour: teal (the fridge, the neon, the
lettuce). Nobody speaks but the narrator.

Usage (from toon-render/toon):  python -P scenes/toon_28_cobb_v2.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-28-cobb-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (tungsten) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_L, SK_L_D = hexrgb("#e2ac86"), hexrgb("#6c4c88")          # Cobb: tanned, heavy-jawed
SK_M, SK_M_D = hexrgb("#f4cbbb"), hexrgb("#8a6a9c")          # Grauman: pale pink, round
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["teal"]
LIGHT_D = hexrgb("#0d6a66")
GLOW = hexrgb("#d6fff6")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161b3d"), hexrgb("#0d1028")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3d2f52"), hexrgb("#241a37")
HAIR, HAIR_D = hexrgb("#14101c"), hexrgb("#0a0810")
GREY, GREY_D = hexrgb("#8a8fb0"), hexrgb("#575c82")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")
SHIRT, SHIRT_D = hexrgb("#3550d8"), hexrgb("#1e2f94")
COAT, COAT_D = hexrgb("#3a2f55"), hexrgb("#221a38")
LETT, LETT_D = hexrgb("#9fe070"), hexrgb("#3f7a3a")
TOMATO, TOMATO_D = hexrgb("#ff6a5a"), hexrgb("#a63a46")
AVO, AVO_D = hexrgb("#c9e46a"), hexrgb("#5f8a2e")
EGG, EGG_D = hexrgb("#fff4d6"), hexrgb("#e0a83a")
BACON, BACON_D = hexrgb("#d9604e"), hexrgb("#7a2a34")
CHICK, CHICK_D = hexrgb("#e8b57a"), hexrgb("#9a6a3a")
BRICK, BRICK_D = hexrgb("#242c5c"), hexrgb("#161b3f")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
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

def cobb_head(expr, seed=611):
    """Bob Cobb (1900-1970), caricature: a heavy square jaw with a double chin, a slicked, glossy dark part, thick brows, a pencil
    moustache, a wide flat nose, and a brown derby hat set square on his head (the restaurant's shape)."""
    p = Part(1000, 1300, 500, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.8}.get(expr, 0.0)
    face = _face(1.18, chin=30 + jaw * 28)
    head_base(p, seed, face, (SK_L, SK_L_D), ear=(30, 56), ear_x=156)
    p.fill([(-150, -640), (-70, -690), (-60, -560), (-130, -520)], hexrgb("#f6c8a4"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_L, SK_L_D), eye=(62, -430), mouth_y=-125, mw=38, jaw=jaw, brow_w=14, nose_w=1.4)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 108, -260, 40, 30, 14), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=80)
        p.ticks(ellipse(sx * 62, -392, 36, 15, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=150)
        p.ink([(sx * 120, -170), (sx * 100, -100), (sx * 60, -60)], w=3, color=FINE, alpha=170)          # jowl fold
    p.ink([(-70, -60), (0, -44), (70, -60)], w=3.4, color=FINE, alpha=160)                                # double chin
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-90, -178), (-10, -192), (0, -178), (10, -192), (90, -178), (86, -166), (0, -170), (-86, -166)], HAIR, w=3.4)   # pencil moustache
    for sx in (-1, 1):                                                                                           # glossy sideburns
        p.shape([(sx * 124, -640), (sx * 150, -540), (sx * 146, -380), (sx * 126, -420)], HAIR, w=3.6)
    p.shape([(-124, -650), (-132, -770), (-100, -850), (0, -884), (100, -850), (132, -770), (124, -650), (60, -672), (-60, -672)], WOOD, w=5.4)  # derby
    p.fill([(30, -660), (124, -770), (100, -850), (24, -872)], WOOD_D, jitter=0.6, alpha=220)
    p.ink([(-128, -694), (0, -710), (128, -694)], w=14, color=LIGHT)
    p.shape([(-210, -640), (-150, -678), (150, -678), (210, -640), (150, -616), (-150, -616)], WOOD, w=5.4)
    p.sparkle(-66, -840, 13)
    return p.done()


def grauman_head(expr, seed=711):
    """Sid Grauman (1879-1950), caricature: a small round head, huge round tortoiseshell glasses, a white fedora with a teal band set back,
    bushy white brows, a tiny pointed goatee, big ears, a white silk scarf."""
    p = Part(900, 1300, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.86, chin=24 + jaw * 28)
    head_base(p, seed, face, (SK_M, SK_M_D), ear=(46, 76), ear_x=122)
    p.fill([(-80, -640), (-40, -690), (-30, -560), (-70, -520)], hexrgb("#fff0e2"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_M, SK_M_D), eye=(46, -430), mouth_y=-120, mw=28, jaw=jaw, brow_w=8, nose_w=1.1)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 78, -280, 30, 22, 12), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=90)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                           # glasses
        p.ink(ellipse(sx * 46, -430, 48, 46, 20), w=6, color=hexrgb("#3a2410"))
        p.fill(ellipse(sx * 46 - 14, -444, 14, 9, 10), PALE, jitter=0, alpha=170)
        p.shape([(sx * 24, -480), (sx * 80, -490), (sx * 96, -466), (sx * 40, -462)], PALE, w=3.2)                # bushy brows
    p.ink([(-4, -432), (4, -432)], w=5, color=hexrgb("#3a2410"))
    p.shape([(-30, -76), (30, -76), (14, 10), (0, 40), (-14, 10)], PALE, w=3.4)                                  # goatee
    p.sparkle(-70, -456, 10)
    p.shape([(-110, -640), (-110, -740), (-70, -800), (0, -820), (70, -800), (110, -740), (110, -640), (60, -664), (-60, -664)], PALE, w=5)   # fedora
    p.fill([(30, -650), (110, -740), (70, -800), (20, -810)], PALE_D, jitter=0.6, alpha=190)
    p.ink([(-112, -672), (0, -688), (112, -672)], w=16, color=LIGHT)
    p.shape([(-190, -630), (-130, -664), (130, -664), (190, -630), (130, -604), (-130, -604)], PALE, w=5)
    p.sparkle(-56, -780, 12)
    return p.done()


def body(kind, seed):
    """'cobb' = a wide man in a long white apron over an ultramarine shirt, a teal bow tie, rolled sleeves; 'grauman' = a slim dark
    evening coat, a white silk scarf, a teal pocket square. Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"cobb": (SK_L, SK_L_D), "grauman": (SK_M, SK_M_D)}[kind]
    p.shape([(-50, -30), (50, -30), (58, 50), (-58, 50)], sk[1], w=4)
    if kind == "cobb":
        b = [(-48, 20), (-230, 70), (-330, 190), (-360, 700), (-380, 1000), (380, 1000), (360, 700), (330, 190), (230, 70), (48, 20)]
        col, col_d = SHIRT, SHIRT_D
    else:
        b = [(-40, 20), (-200, 70), (-250, 190), (-260, 700), (-280, 1000), (280, 1000), (260, 700), (250, 190), (200, 70), (40, 20)]
        col, col_d = COAT, COAT_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "cobb":
        apron = [(-250, 220), (250, 220), (290, 1000), (-290, 1000)]
        p.mask("ap", apron)
        p.fill(apron, PALE, clip="body", jitter=0)
        p.fill([(60, 200), (300, 200), (300, 1000), (20, 1000)], PALE_D, clip="ap", jitter=0.8, alpha=180)
        p.dash_row([(-230, 262), (0, 268), (230, 262)], spacing=12, length=6, w=2, color=BLUE_D, angle=1.4, alpha=170)
        p.dots([(-220, 420), (220, 420), (250, 900), (-250, 900)], n=26, r=(3, 6), color=GREY, alpha=120)
        for sx in (-1, 1):
            p.ink([(sx * 250, 222), (sx * 120, 60)], w=5, color=LIGHT)
        p.outline(apron, w=4.8)
        p.shape([(-52, 54), (-6, 74), (-52, 100)], LIGHT, w=3.6)                                                 # bow tie
        p.shape([(52, 54), (6, 74), (52, 100)], LIGHT, w=3.6)
        p.shape(ellipse(0, 76, 12, 12, 10), BLUE_D, w=3)
        p.sparkle(150, 90, 11)
    else:
        p.shape([(-120, 30), (120, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-200, 80), (-96, 36), (-110, 700), (-240, 720)], col_d, w=4.4)                                 # lapels
        p.shape([(200, 80), (96, 36), (110, 700), (240, 720)], col_d, w=4.4)
        p.shape([(-130, 30), (130, 30), (150, 110), (60, 150), (-60, 150), (-150, 110)], PALE, w=5)             # silk scarf
        p.dash_row([(-120, 70), (0, 90), (120, 70)], spacing=12, length=6, w=2, color=GREY, angle=1.3, alpha=170)
        p.shape([(100, 330), (176, 320), (180, 364), (106, 372)], LIGHT, w=3.6)                                  # pocket square
        for y in (520, 660, 800):
            p.shape(ellipse(0, y, 12, 12, 10), INK, w=2)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def palm(p, x, y, h, seed):
    p.reseed(seed)
    p.ink([(x, y), (x + 14, y - h * 0.5), (x - 6, y - h)], w=22, color=IRON)
    for k in range(7):
        a = -math.pi * (0.1 + 0.8 * k / 6)
        ex, ey = x - 6 + 190 * math.cos(a), y - h + 120 * math.sin(a) * -1 + 90
        p.shape(tube([(x - 6, y - h), ((x - 6 + ex) / 2, y - h - 60 + 40 * abs(math.cos(a))), (ex, ey)], [26, 22, 4]), IRON_D, w=3.4)


def street(seed=301):
    """A Hollywood street at night: dark fronts with a few lit windows, a pale moon, two palms, and the Brown Derby, a building with a
    great derby-hat dome, a teal neon BROWN DERBY, a glowing doorway; a wet road with a dashed line."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 500), (-480, 500)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    p.shape(ellipse(1180, 130, 70, 70, 30), PALE, w=4)
    for bx, bw, bh in ((-480, 400, 620), (1100, 480, 700), (-100, 260, 480)):
        p.reseed(seed + abs(bx))
        p.shape([(bx, 880), (bx, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880)], BRICK, w=5)
        p.fill([(bx + bw * 0.55, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880), (bx + bw * 0.4, 880)], BRICK_D, jitter=0.6, alpha=200)
        for wx in (bx + 50, bx + bw - 130):
            for wy in (880 - bh + 60, 880 - bh + 260):
                lit = ((wx + wy) // 7) % 3 == 0
                p.shape(box(wx, wy, wx + 76, wy + 120, 6), LIGHT if lit else SKY, w=4)
    palm(p, -230, 880, 600, seed + 2)
    palm(p, 1020, 880, 520, seed + 3)
    bx0 = 180                                                                                                   # the Brown Derby
    p.shape([(bx0, 520), (bx0 + 760, 520), (bx0 + 780, 880), (bx0 - 20, 880)], WALL, w=6.4)
    p.fill([(bx0 + 400, 520), (bx0 + 770, 520), (bx0 + 790, 880), (bx0 + 340, 880)], WALL_D, jitter=0.7, alpha=230)
    dome = [(bx0 - 30, 520), (bx0 + 20, 370), (bx0 + 160, 270), (bx0 + 380, 232), (bx0 + 600, 270), (bx0 + 740, 370), (bx0 + 790, 520)]
    p.shape(dome, WOOD, w=7)                                                                                    # the derby dome
    p.fill([(bx0 + 420, 236), (bx0 + 600, 270), (bx0 + 740, 370), (bx0 + 794, 520), (bx0 + 380, 520)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(bx0 - 90, 520), (bx0 - 40, 484), (bx0 + 820, 484), (bx0 + 870, 520), (bx0 + 820, 552), (bx0 - 40, 552)], WOOD, w=6)  # brim
    p.ink([(bx0 + 10, 440), (bx0 + 380, 410), (bx0 + 760, 440)], w=22, color=LIGHT)                              # hatband
    p.sparkle(bx0 + 220, 330, 20)
    p.shape(box(bx0 + 250, 585, bx0 + 520, 700, 10), BLACKC, w=5)                                                # sign board
    label(p, bx0 + 385, 625, "BROWN", 54, GLOW)
    label(p, bx0 + 385, 677, "DERBY", 50, LIGHT)
    p.shape(box(bx0 + 300, 730, bx0 + 470, 880, 10), LIGHT, w=5.4)                                              # glowing door
    p.fill(ellipse(bx0 + 385, 820, 80, 90, 20), GLOW, jitter=0, alpha=210)
    p.fill(ellipse(bx0 + 385, 820, 560, 300, 30), LIGHT, jitter=0, alpha=30)
    for wx in (bx0 + 40, bx0 + 600):
        p.shape(box(wx, 720, wx + 130, 830, 8), LIGHT, w=5)
        p.ink([(wx + 65, 720), (wx + 65, 830)], w=3.4)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    p.ink([(-480, 884), (1580, 886)], w=6, color=GREY_D)
    for r in range(4):
        y = 1040 + r * 120
        p.dash_row([(-480, y), (1580, y)], spacing=90 + r * 18, length=40 + r * 12, w=5, color=PALE_D, angle=0.0, alpha=140)
    p.fill(ellipse(560, 1100, 520, 90, 30), LIGHT, jitter=0, alpha=26)
    return p.done()


def kitchen(seed=321):
    """The Brown Derby kitchen at night: dark tiled wall, a rail of order tickets, pans on hooks, a wall clock at midnight, a steel shelf, and
    the big steel fridge standing open on the left, full of teal light and food."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL_D, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#0a0d20"), clip="wall", jitter=1.0)
    for x in range(-480, 1600, 120):
        p.ink([(x, -100), (x + 4, 1560)], w=2.6, color=FINE, alpha=120, taper=(0.02, 0.02))
    for y in range(-60, 1500, 120):
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=120, taper=(0.02, 0.02))
    p.shape(ellipse(900, 190, 130, 130, 36), PALE, w=6.4)                                                       # clock at midnight
    p.shape(ellipse(900, 190, 108, 108, 32), PALE_D, w=3)
    for h in range(12):
        a = math.radians(h * 30)
        p.ink([(900 + 84 * math.sin(a), 190 - 84 * math.cos(a)), (900 + 100 * math.sin(a), 190 - 100 * math.cos(a))], w=4, color=INK)
    p.ink([(900, 190), (900, 100)], w=7, color=INK)
    p.ink([(900, 190), (902, 120)], w=5, color=INK)
    p.sparkle(850, 140, 14)
    p.shape(box(560, 380, 1300, 420, 6), IRON, w=5)                                                             # ticket rail
    for k in range(6):
        p.reseed(seed + k)
        p.shape([(600 + k * 115, 420), (680 + k * 115, 420), (684 + k * 115, 540 + 20 * (k % 2)), (596 + k * 115, 536)], PALE, w=3.6)
        p.dash_row([(612 + k * 115, 450), (668 + k * 115, 450)], spacing=12, length=6, w=2, color=GREY_D, angle=1.4)
    for k, (hx, hy) in enumerate(((1160, 560), (1280, 620))):                                                  # pans on hooks
        p.ink([(hx, hy - 120), (hx, hy)], w=6, color=IRON)
        p.shape(ellipse(hx, hy + 100, 76, 76, 24), IRON, w=5.4)
        p.shape(ellipse(hx, hy + 100, 52, 52, 20), IRON_D, w=3)
    fx = -120                                                                                                   # the fridge
    p.shape([(fx, 200), (fx + 620, 200), (fx + 640, 1500), (fx - 20, 1500)], GREY, w=7)
    p.fill([(fx + 360, 200), (fx + 620, 200), (fx + 644, 1500), (fx + 320, 1500)], GREY_D, jitter=0.7, alpha=200)
    p.shape(box(fx + 40, 250, fx + 580, 1440, 14), BLACKC, w=6.4)                                               # the dark inside
    p.shape(box(fx + 60, 270, fx + 560, 1420, 10), LIGHT, w=4.6)                                                # teal-lit interior
    p.fill(ellipse(fx + 310, 800, 230, 560, 28), GLOW, jitter=0, alpha=120)
    for k, y in enumerate((540, 800, 1060, 1300)):
        p.shape(box(fx + 60, y, fx + 560, y + 22, 4), GREY_D, w=4)
    items = [(380, 0, LETT), (480, 1, TOMATO), (330, 1, EGG), (440, 2, AVO), (360, 2, BACON), (470, 3, CHICK)]
    for x, row, col in items:
        y = (540, 800, 1060, 1300)[row] - 4
        p.reseed(seed + x)
        p.shape(ellipse(fx + x - 300, y - 38, 52, 38, 18), col, w=4.4)
    p.sparkle(fx + 140, 340, 24)
    p.shape([(fx + 640, 200), (fx + 820, 260), (fx + 820, 1500), (fx + 640, 1500)], GREY_D, w=6)                # the open door
    p.ink([(fx + 700, 340), (fx + 700, 700)], w=14, color=IRON)
    p.fill(ellipse(fx + 300, 800, 700, 760, 30), LIGHT, jitter=0, alpha=28)
    return p.done()


def table(seed=391):
    """A steel prep table in front of the figures: a pale steel top with a bright edge, a wooden chopping board and a big cleaver on it."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 140), (1240, 140), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, GREY, jitter=0, smooth=False)
    p.fill([(640, 130), (1260, 130), (1260, 660), (420, 660)], GREY_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(210, 640, 110)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3, color=FINE, alpha=120, taper=(0.03, 0.03))
    p.outline(top, w=5.5)
    p.shape([(-260, 110), (1260, 110), (1260, 154), (-260, 154)], PALE, w=5)
    p.fill([(-250, 154), (1250, 154), (1230, 184), (-230, 184)], BLUE_D, jitter=0.5, alpha=170)
    p.shape(box(100, 10, 640, 120, 14), WOOD, w=6)                                                              # chopping board
    p.ink([(130, 40), (610, 44)], w=3, color=WOOD_D)
    p.shape([(300, 4), (440, -28), (520, -22), (520, 40), (300, 50)], PALE, w=4.4)                              # cleaver
    p.ink([(520, 6), (620, 8)], w=18, color=WOOD_D)
    p.sparkle(380, -6, 14)
    p.shape(ellipse(820, 66, 90, 50, 20), LETT, w=4.4)                                                          # a lettuce on the table
    p.ink([(780, 40), (840, 70)], w=3, color=LETT_D)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def rows(p, cx, cy, w, h):
    """Six neat chopped rows (lettuce, bacon, avocado, egg, tomato, chicken) across a bowl of width 2w."""
    cols = [LETT, BACON, AVO, EGG, TOMATO, CHICK]
    dark = [LETT_D, BACON_D, AVO_D, EGG_D, TOMATO_D, CHICK_D]
    n = len(cols)
    for i in range(n):
        x0 = cx - w + i * (2 * w / n)
        x1 = x0 + 2 * w / n
        p.reseed(1300 + i)
        p.shape([(x0, cy - h), (x1, cy - h), (x1 + 4, cy + h * 0.3), (x0 - 2, cy + h * 0.3)], cols[i], w=3.6)
        p.dots([(x0 + 6, cy - h + 8), (x1 - 6, cy - h + 8), (x1 - 6, cy + h * 0.2), (x0 + 6, cy + h * 0.2)], n=7, r=(2.5, 5), color=dark[i], alpha=230)


def salad_bowl(seed=1101):
    """A big wooden bowl of chopped salad in six colour rows, a sprig, a sparkle."""
    p = Part(760, 560, 380, 280, seed=seed)
    p.shape([(-340, 20), (340, 20), (290, 200), (180, 250), (-180, 250), (-290, 200)], WOOD, w=7)
    p.fill([(60, 24), (340, 20), (290, 200), (180, 250), (40, 250)], WOOD_D, jitter=0.7, alpha=200)
    rows(p, 0, -60, 320, 90)
    p.ink([(-330, 18), (330, 18)], w=9, color=WOOD_D)
    p.shape(ellipse(-150, 20, 160, 14, 20), PALE, w=3, )
    p.sparkle(-150, -150, 20)
    p.sparkle(190, -30, 12)
    return p.done()


def plate_salad(seed=1181):
    """The salad on a pale plate, the rows set neatly, a dash of teal under it."""
    p = Part(760, 600, 380, 300, seed=seed)
    p.shape(ellipse(0, 200, 350, 70, 36), PALE, w=6)
    p.shape(ellipse(0, 190, 270, 46, 30), PALE_D, w=3.4)
    p.fill(ellipse(0, 150, 160, 40, 20), LIGHT, jitter=0, alpha=60)
    rows(p, 0, 130, 230, 70)
    p.shape(ellipse(0, 70, 230, 24, 20), LETT, w=3.4)
    p.sparkle(-120, -20, 16)
    return p.done()


def fridge_open(seed=1111):
    """The open fridge, close: a steel frame, a teal glow, shelves with a lettuce, tomatoes, eggs in a tray, a lump of bacon, a chicken."""
    p = Part(900, 1100, 450, 550, seed=seed)
    p.shape(box(-380, -500, 380, 520, 20), GREY, w=8)
    p.shape(box(-330, -450, 330, 470, 14), LIGHT, w=5.4)
    p.fill(ellipse(0, 0, 250, 440, 30), GLOW, jitter=0, alpha=150)
    for y in (-190, 70, 320):
        p.shape(box(-330, y, 330, y + 20, 4), GREY_D, w=4)
    p.shape(ellipse(-190, -240, 120, 56, 20), LETT, w=5)
    p.ink([(-250, -250), (-130, -230)], w=3, color=LETT_D)
    for k in range(3):
        p.shape(ellipse(40 + k * 80, -230, 38, 34, 14), TOMATO, w=4.4)
    p.shape(box(-250, -70, -40, -30, 6), EGG_D, w=4)
    for k in range(4):
        p.shape(ellipse(-220 + k * 50, -102, 22, 28, 12), EGG, w=3.6)
    p.shape([(60, -30), (320, -34), (310, 10), (70, 14)], BACON, w=4.4)
    p.dash_row([(80, -14), (300, -16)], spacing=30, length=14, w=3, color=BACON_D, angle=0.0)
    p.shape(ellipse(-170, 200, 130, 60, 22), CHICK, w=5)
    p.shape(ellipse(150, 190, 60, 56, 16), AVO, w=4.4)
    p.shape(ellipse(150, 200, 18, 18, 10), AVO_D, w=3)
    p.sparkle(-280, -420, 22)
    return p.done()


def ingredients(seed=1121):
    """A chopping board in close-up: a pile of chopped lettuce, tomato, avocado, egg, bacon and chicken in little heaps, a cleaver."""
    p = Part(900, 640, 450, 320, seed=seed)
    p.shape([(-400, 60), (400, 50), (430, 260), (-430, 270)], WOOD, w=7)
    p.fill([(100, 52), (410, 50), (434, 262), (50, 268)], WOOD_D, jitter=0.7, alpha=220)
    heaps = [(-290, -10, LETT, LETT_D), (-100, -20, TOMATO, TOMATO_D), (80, -10, AVO, AVO_D), (250, 0, EGG, EGG_D),
             (-190, 120, BACON, BACON_D), (140, 130, CHICK, CHICK_D)]
    for i, (x, y, c, cd) in enumerate(heaps):
        p.reseed(seed + i)
        p.shape([(x - 90, y + 60), (x - 70, y - 20), (x, y - 70), (x + 70, y - 20), (x + 90, y + 60)], c, w=5)
        p.dots([(x - 60, y + 40), (x + 60, y + 40), (x + 40, y - 10), (x - 40, y - 10)], n=14, r=(3, 6), color=cd, alpha=230)
    p.shape([(220, -170), (380, -190), (400, -120), (240, -100)], PALE, w=5)
    p.ink([(380, -160), (450, -150)], w=14, color=WOOD_D)
    p.sparkle(-120, -90, 18)
    return p.done()


def closed_sign(seed=1131):
    """A hanging cardboard sign on string: KITCHEN CLOSED, a clock-hand at midnight, a teal rim."""
    p = Part(800, 900, 400, 120, seed=seed, pivot=(0, 0))
    p.ink([(-120, 0), (-80, 200)], w=6, color=IRON)
    p.ink([(120, 0), (80, 200)], w=6, color=IRON)
    p.shape([(-330, 200), (330, 190), (340, 640), (-320, 650)], PALE, w=8)
    p.fill([(60, 196), (334, 190), (340, 640), (20, 648)], PALE_D, jitter=0.7, alpha=190)
    p.shape([(-290, 240), (290, 232), (298, 600), (-280, 608)], BLACKC, w=5)
    label(p, 0, 330, "KITCHEN", 96, PALE)
    label(p, 0, 450, "CLOSED", 112, LIGHT)
    p.ink([(-220, 540), (220, 542)], w=5, color=PALE_D)
    label(p, 0, 580, "12:00", 40, GLOW)
    p.sparkle(-270, 270, 18)
    return p.done()


def menu_board(seed=1141):
    """A chalk board of the menu: BROWN DERBY, a line, COBB SALAD in big teal letters, a chalk underline, two grey dashes."""
    p = Part(700, 860, 350, 430, seed=seed)
    p.shape([(-300, -380), (300, -390), (310, 380), (-290, 390)], WOOD, w=8)
    p.shape([(-260, -340), (260, -350), (270, 340), (-250, 350)], BLACKC, w=5)
    p.fill([(60, -346), (270, -350), (270, 340), (20, 346)], hexrgb("#1c1c30"), jitter=0.6, alpha=210)
    label(p, 0, -250, "BROWN DERBY", 64, PALE)
    p.ink([(-200, -200), (200, -196)], w=5, color=LIGHT)
    label(p, 0, -90, "COBB", 120, LIGHT)
    label(p, 0, 40, "SALAD", 110, GLOW)
    p.ink([(-210, 110), (210, 114)], w=4, color=PALE_D)
    p.dash_row([(-200, 200), (200, 200)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.dash_row([(-170, 270), (170, 270)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.sparkle(-230, -330, 18)
    return p.done()


def chef_question(seed=1151):
    """A tall white chef's toque on a hook, with a big ultramarine question mark beside it."""
    p = Part(900, 760, 450, 380, seed=seed)
    p.shape([(-300, 230), (-290, 100), (-340, 40), (-330, -60), (-260, -160), (-120, -190), (-20, -140), (30, -50), (-10, 40), (-30, 100),
             (-30, 230)], PALE, w=6)
    p.fill([(-120, -190), (-20, -140), (30, -50), (-10, 40), (-30, 100), (-30, 230), (-130, 230)], PALE_D, jitter=0.7, alpha=170)
    for x in (-250, -170, -90):
        p.ink([(x, -130), (x - 4, 80)], w=3, color=GREY, alpha=170)
    p.shape(box(-300, 150, -30, 240, 8), PALE, w=5)
    p.ink([(-300, 196), (-30, 198)], w=8, color=LIGHT)
    p.sparkle(-240, -130, 18)
    label(p, 220, -10, "?", 560, BLUE_L)
    return p.done()


def wrist_watch(seed=1211):
    """A big cartoon wristwatch (read at a glance): a teal strap, a pale round face, hands at midnight."""
    p = Part(500, 500, 250, 250, seed=seed)
    p.shape([(-40, -230), (40, -230), (46, 230), (-46, 230)], LIGHT_D, w=5)
    p.shape(ellipse(0, 0, 150, 150, 30), PALE, w=7)
    p.shape(ellipse(0, 0, 118, 118, 26), PALE_D, w=3)
    for h in range(12):
        a = math.radians(h * 30)
        p.ink([(98 * math.sin(a), -98 * math.cos(a)), (118 * math.sin(a), -118 * math.cos(a))], w=5, color=INK)
    p.ink([(0, 0), (0, -92)], w=9, color=INK)
    p.ink([(0, 0), (4, -64)], w=7, color=INK)
    p.sparkle(-60, -70, 16)
    return p.done()


def derby_sign(seed=1161):
    """A hanging wooden restaurant sign: a drawn derby hat over BROWN DERBY, 1937, a teal rim, chains."""
    p = Part(900, 760, 450, 40, seed=seed, pivot=(0, 0))
    p.ink([(-300, 0), (-300, 140)], w=8, color=IRON)
    p.ink([(300, 0), (300, 140)], w=8, color=IRON)
    p.shape([(-400, 140), (400, 134), (410, 640), (-390, 650)], WOOD, w=8)
    p.fill([(100, 136), (404, 134), (410, 640), (60, 648)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(-360, 180), (360, 176), (368, 600), (-350, 608)], BLACKC, w=5)
    p.shape([(-110, 300), (-120, 220), (-60, 190), (60, 190), (120, 220), (110, 300)], WOOD, w=5)               # the derby
    p.shape([(-190, 300), (-130, 280), (130, 280), (190, 300), (130, 320), (-130, 320)], WOOD, w=5)
    p.ink([(-114, 270), (114, 270)], w=12, color=LIGHT)
    label(p, 0, 400, "BROWN DERBY", 84, GLOW)
    p.ink([(-280, 450), (280, 452)], w=4, color=LIGHT)
    label(p, 0, 530, "1937", 70, PALE)
    p.sparkle(-330, 200, 18)
    return p.done()


def sore_tooth(seed=1171):
    """A big white tooth with a bandage cross and little pain stars, on a teal glow."""
    p = Part(700, 700, 350, 350, seed=seed)
    p.fill(ellipse(0, 0, 300, 300, 30), LIGHT, jitter=0, alpha=60)
    p.shape([(-150, -160), (-60, -190), (0, -150), (60, -190), (150, -160), (130, 0), (100, 170), (50, 190), (20, 40), (-20, 40), (-50, 190),
             (-100, 170), (-130, 0)], PALE, w=7)
    p.fill([(30, -170), (150, -160), (130, 0), (100, 170), (50, 190), (20, 40)], PALE_D, jitter=0.7, alpha=160)
    p.shape(box(-90, -40, 90, 10, 6), BLUE, w=4.4)
    for k in range(5):
        p.shape(ellipse(-60 + k * 30, -15, 4, 4, 8), PALE, w=1)
    for a in (0.8, 2.4, 4.0):
        p.sparkle(260 * math.cos(a), 250 * math.sin(a), 20)
    return p.done()


def steam_pale(seed=1201):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), PALE, jitter=0, alpha=130)
    return p.done().blurred(14)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {"cobb": {e: cobb_head(e) for e in EXPRS}, "grauman": {e: grauman_head(e) for e in EXPRS}},
        "b": {k: body(k, 231 + i) for i, k in enumerate(("cobb", "grauman"))},
        "a": {
            "cobb": arm(SHIRT, SHIRT_D, (SK_L, SK_L_D), seed=541, cuff=False),
            "grauman": arm(COAT, COAT_D, (SK_M, SK_M_D), seed=551, cuff=True),
        },
        "street": street(), "kitchen": kitchen(), "table": table(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "bowl": salad_bowl(), "plate": plate_salad(), "fridge": fridge_open(), "ing": ingredients(), "closed": closed_sign(),
        "menu": menu_board(), "chef": chef_question(), "dsign": derby_sign(), "tooth": sore_tooth(),
        "steam": steam_pale(), "watch": wrist_watch(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("street", "kitchen"):
        P[k + "_b"] = P[k].blurred(6)
    return P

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




def street_set(P, t, blurred=False):
    return [Draw(P["street_b"] if blurred else P["street"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(700, 640), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.6))]


def kitchen_set(P, t, blurred=False):
    return [Draw(P["kitchen_b"] if blurred else P["kitchen"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(900, 900), depth=0.62, alpha=0.26 + 0.04 * math.sin(t * 3.1))]


def hand_pos(at, scale=1.0, flip=False, pose=0.0):
    """Where the open hand of person() ends up on the canvas (for a held prop)."""
    th = math.radians(80 - 120 * pose)
    bx, by = 250 + 370 * math.cos(th), 160 + 370 * math.sin(th)
    return (at[0] + (-1 if flip else 1) * scale * bx, at[1] + scale * by)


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
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 8 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    CA, GA = (330, 960), (830, 990)

    def s_hook(t, k):            # frame 0 (redo): Cobb's head in the glowing fridge, Grauman in his tall hat tapping his watch at midnight
        dip = 0.5 + 0.5 * math.sin(t * 5.0)
        tap = 0.78 + 0.07 * math.sin(t * 17)
        gp = hand_pos(GA, 0.66, True, tap)
        return kitchen_set(P, t) + person(P, "cobb", t, "neutral", at=(250 + 20 * dip, 1030), scale=0.7, arm_pose=0.9, lean=-9 - 3 * dip,
                                          chin=30 * dip, blinkable=False) + \
            person(P, "grauman", t, "anger" if t > 0.5 else "shock", at=GA, scale=0.66, flip=True, arm_pose=tap, blinkable=False,
                   lean=1 + 1.5 * math.sin(t * 17)) + [
            Draw(P["table"], T(250, 1380), depth=0.95),
            Draw(P["watch"], T(gp[0] - 20, gp[1] - 10) @ S(0.36) @ Rot(8 * math.sin(t * 17)), depth=1.2)]

    def s_bowl(t, k):            # the finished salad, close
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["bowl"], T(540, 1000 + (1 - a) * 700) @ Rot(-3 + 3 * math.sin(t * 2.2)) @ S(1.6 + 0.1 * k))]

    def s_street(t, k):          # Hollywood, 1937: Grauman strolls up to the derby-shaped restaurant
        at = (140 + 360 * ease(k), 1010)
        return street_set(P, t) + person(P, "grauman", t, "neutral", at=at, scale=0.62, arm_pose=0.1, lean=3 * math.sin(t * 6))

    def s_dsign(t, k):           # the Brown Derby sign
        return stage_set(P, t) + [Draw(P["dsign"], T(540, 520) @ Rot(5 * math.sin(t * 2.6) * math.exp(-k * 0.6)) @ S(1.3 + 0.06 * k), depth=1.0)]

    def s_cobb_close(t, k):      # Cobb, owner, behind his kitchen
        return kitchen_set(P, t, blurred=True) + person(P, "cobb", t, "smug" if k > 0.6 else "neutral", at=(540, 790), chin=2 * k,
                                                        lean=-1 + 2 * k, pop=pulse(k * 2.0, 0.03))

    def s_grauman_hungry(t, k):  # Grauman, hungry
        return street_set(P, t, blurred=True) + person(P, "grauman", t, "shock" if k > 0.35 else "neutral", at=(540, 790), blinkable=False,
                                                       lean=2 - 3 * k, pop=pulse(max(0, k - 0.35) * 2.2, 0.05))

    def s_closed(t, k):          # the sign: kitchen closed, midnight
        return stage_set(P, t) + [Draw(P["closed"], T(540, 440) @ Rot(5 * math.sin(t * 2.4) * math.exp(-k * 0.5)) @ S(1.35 + 0.06 * k), depth=1.0)]

    def s_fridge_wide(t, k):     # Cobb walks to the glowing fridge and swings the door
        a = ease(min(1, k * 1.4))
        return kitchen_set(P, t) + person(P, "cobb", t, "smug" if k > 0.5 else "neutral", at=(340 + 40 * a, 960), scale=0.74,
                                          arm_pose=0.2 + 0.7 * a, lean=-2 + 3 * a, blinkable=False) + \
            person(P, "grauman", t, "neutral", at=GA, scale=0.66, flip=True, arm_pose=0.1, lean=1) + [Draw(P["table"], T(250, 1380), depth=0.95)]

    def s_fridge_prop(t, k):     # the open fridge, full of light and food
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["fridge"], T(540, 960 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.4)) @ S(1.05 + 0.06 * k))]

    def s_ing(t, k):             # what he finds
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["ing"], T(540, 1000 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.3)) @ S(1.25 + 0.08 * k))]

    def s_chop(t, k):            # Cobb chops, Grauman waits
        chop = 0.5 + 0.35 * abs(math.sin(t * 11))
        return kitchen_set(P, t) + person(P, "cobb", t, "anger" if k > 0.6 else "neutral", at=CA, scale=0.74, arm_pose=chop, lean=-1,
                                          blinkable=False) + \
            person(P, "grauman", t, "neutral", at=GA, scale=0.66, flip=True, arm_pose=0.1, lean=1) + [
            Draw(P["table"], T(250, 1380), depth=0.95)]

    def s_tooth(t, k):           # one version: a sore mouth
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["tooth"], T(540, 960 + (1 - a) * 700) @ Rot(6 * math.sin(t * 9)) @ S(1.55 + 0.1 * k))]

    def s_grauman_eats(t, k):    # Grauman, happy
        return kitchen_set(P, t, blurred=True) + person(P, "grauman", t, "joy", at=(540, 790), blinkable=False, pop=pulse(k * 2.4, 0.05),
                                                        lean=1 - 2 * k)

    def s_next_day(t, k):        # next day: he asks for it by name, Cobb listens
        a = ease(min(1, k * 1.5))
        return street_set(P, t) + person(P, "grauman", t, "joy", at=(260, 1000), scale=0.66, arm_pose=0.5 + 0.3 * a, lean=-1 + 2 * a,
                                         blinkable=False) + \
            person(P, "cobb", t, "smug" if k > 0.5 else "neutral", at=(770, 980), scale=0.7, flip=True, arm_pose=0.1, lean=1)

    def s_menu(t, k):            # the chalk board: COBB SALAD
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["menu"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.4)) @ S(1.3 + 0.08 * k))]

    def s_chef(t, k):            # some say his chef made it first
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["chef"], T(540, 980 + (1 - a) * 700) @ Rot(-2 + 2 * a + 2 * math.sin(t * 2)) @ S(1.15 + 0.06 * k))]

    def s_cobb_smug(t, k):       # the name stayed his
        return kitchen_set(P, t, blurred=True) + person(P, "cobb", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                        blinkable=False)

    def s_serve(t, k):           # Cobb slides the plate over, right then
        a = ease(min(1, k * 1.5))
        return kitchen_set(P, t) + person(P, "cobb", t, "joy" if k > 0.4 else "neutral", at=(400, 980), scale=0.74, arm_pose=0.4 + 0.3 * a,
                                          lean=-1 + 2 * a, blinkable=False) + \
            person(P, "grauman", t, "joy", at=GA, scale=0.66, flip=True, arm_pose=0.1, lean=1, blinkable=False) + [
            Draw(P["table"], T(250, 1380), depth=0.95),
            Draw(P["plate"], T(380 + 220 * a, 1290) @ S(0.36), depth=1.1)]

    def s_cobb_joy(t, k):
        return kitchen_set(P, t, blurred=True) + person(P, "cobb", t, "joy", at=(540, 790), pop=pulse(k * 2.4, 0.06), blinkable=False,
                                                        arm_pose=0.5 + 0.2 * spring(k * 2.0))

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["plate"], T(540, 1180 + (1 - a) * 700) @ S(0.36) @ Rot(-2))]

    close = (560, 500, 1.7, -1)
    t = [L[i][0] for i in range(9)]
    return [
        (0.0, 1.4, s_hook, (540, 1020, 1.0, 0), (480, 1060, 1.25, 0), "kitchen"),
        (1.4, t[1], s_bowl, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (t[1], 5.4, s_street, (500, 1000, 0.95, 0), (560, 980, 1.06, 0), "street"),
        (5.4, 7.6, s_dsign, (540, 960, 1.0, -1), (540, 940, 1.2, 1), "stage"),
        (7.6, 9.9, s_cobb_close, close, (580, 500, 1.8, 1), "kitchen"),
        (9.9, t[2], s_grauman_hungry, (540, 560, 1.6, 1), (540, 540, 1.75, -1), "street"),
        (t[2], 14.6, s_closed, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (14.6, t[3], s_fridge_wide, (520, 1000, 0.98, 0), (460, 980, 1.1, 0), "kitchen"),
        (t[3], 19.8, s_fridge_prop, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (19.8, 22.2, s_ing, (540, 960, 1.0, 1), (540, 940, 1.18, -1), "stage"),
        (22.2, 24.2, s_chop, (520, 1000, 0.98, 0), (480, 980, 1.1, 0), "kitchen"),
        (24.2, t[4], s_tooth, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (t[4], 28.2, s_grauman_eats, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "kitchen"),
        (28.2, t[5], s_next_day, (500, 1000, 0.95, 0), (560, 980, 1.08, 0), "street"),
        (t[5], 33.1, s_menu, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (33.1, 35.9, s_chef, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (35.9, t[6], s_cobb_smug, close, (570, 500, 1.8, 1), "kitchen"),
        (t[6], 40.0, s_serve, (520, 1000, 0.98, 0), (560, 980, 1.08, 0), "kitchen"),
        (40.0, t[7], s_cobb_joy, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "kitchen"),
        (t[7], t[7] + 3.1, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (t[7] + 3.1, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"cobb", "salad", "leftovers", "hungry", "fridge", "1937", "chops", "menu", "chef", "first", "wait", "answered", "homepage"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 7]                    # the CTA card carries the last line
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
        return card_frame(card, SH, P, fin, t)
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
        img = brand.caption(img, "*Leftovers* became\na famous salad", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur and t >= CARD_END:                                              # subtitles start after the card, which stands alone
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))
    return img if t < CARD_END else brand.logo_bug(img)               # no mark on frame 0


LEAD_SIZE = 72
SKIP = 0.5            # the card's first half second is plates dropping onto black: start it already in motion (no dead frame)


def card_frame(card, SH, P, fin, t):
    """The CTA card with no dark gap (it opens on a cross-fade from the last picture) and a change at least every 1.2 s: the FIRST plate
    pulses on a beat and the comment bubble rides with it."""
    u = t - CTA_START
    img = card.frame(u + SKIP)
    if u < 0.3 and SH is not None:                                         # cross-fade from the last shot, so 48 s is never blank
        last = SH[-1]
        prev = fin(compose(last[2](CTA_START - 0.02, 1.0), Cam(*last[4]), bg=brand.BLACK), CTA_START - 0.02)
        img = Image.blend(prev.convert("RGB"), img, ease(u / 0.3))
    tk = u + SKIP - card.hit
    if tk > 0.9:
        ph = (tk - 0.9) % 1.1
        pz = 0.09 * math.exp(-ph * 6) * math.cos(ph * 14)
        kw = card.kw_img
        cx, cy = 1080 // 2 + 40, 1265
        w, h = kw.width, kw.height
        box_ = (int(cx - w / 2 - 20), int(cy - h / 2 - 20), int(cx + w / 2 + 20), int(cy + h / 2 + 20))
        crop = img.crop(box_)
        z = 1 + pz
        crop = crop.resize((int(crop.width * z), int(crop.height * z)), Image.BICUBIC)
        img = img.copy()
        img.paste(crop, (int(cx - crop.width / 2), int(cy - crop.height / 2)))
    return img


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to the restaurant owner", "who never says no"), lead_size=LEAD_SIZE, sub_size=LEAD_SIZE,
                   sub=("We'll make the first version", "of your homepage.", "Free, in 48 hours."), hit=CTA_HIT - CTA_START + SKIP,
                   length=END - CTA_START + SKIP)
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
