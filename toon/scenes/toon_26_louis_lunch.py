"""toon-26-louis-lunch: "A man in a rush. A slice of toast." (~52 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-26-louis-lunch/story.md. Sources: sources/toon-26-louis-lunch.md.
Voice: reels/toon-26-louis-lunch/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Louis Lassen, a caricature of a heavy, whiskered lunch-counter owner; a rushed customer in a bowler hat, invented; both long dead
or invented), new sets (a New Haven street at night with a lunch wagon, the glowing grill inside). Light colour: tungsten (the grill fire,
the gas lamp, the toast's glow). The customer is never named and nobody speaks but the narrator.

Usage (from toon-render/toon):  python -P scenes/toon_26_louis_lunch.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-26-louis-lunch"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (tungsten) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_L, SK_L_D = hexrgb("#e6b088"), hexrgb("#74508a")          # Louis: ruddy, heavy
SK_M, SK_M_D = hexrgb("#f1cdb4"), hexrgb("#8c6c98")          # the customer: pale, pinched
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["tungsten"]
LIGHT_D = hexrgb("#9a4a14")
GLOW = hexrgb("#ffe2c4")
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
TOAST, TOAST_D = hexrgb("#e0a860"), hexrgb("#8a5a2a")
CRUST = hexrgb("#a8702e")
PATTY, PATTY_D = hexrgb("#4a2a2c"), hexrgb("#24121a")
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

def louis_head(expr, seed=611):
    """Louis Lassen (1865-1935), caricature: a wide, heavy, ruddy face, a bald dome with a dark fringe, huge mutton-chop whiskers,
    a thick walrus moustache, a round potato nose, bushy brows, a small white paper cook's cap perched on top."""
    p = Part(1000, 1300, 500, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.8}.get(expr, 0.0)
    face = _face(1.22, chin=26 + jaw * 28)
    head_base(p, seed, face, (SK_L, SK_L_D), ear=(30, 54), ear_x=160)
    p.fill([(-150, -640), (-70, -690), (-60, -560), (-130, -520)], hexrgb("#f6c8a4"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_L, SK_L_D), eye=(64, -430), mouth_y=-120, mw=40, jaw=jaw, brow_w=15, nose_w=1.6)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 112, -270, 42, 32, 14), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=90)
        p.ticks(ellipse(sx * 64, -390, 38, 16, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=150)       # bags
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 140, -600), (sx * 176, -520), (sx * 196, -380), (sx * 196, -200), (sx * 170, -110), (sx * 150, -150), (sx * 156, -300),
                 (sx * 158, -450)], HAIR, w=4.4)                                                              # the mutton chops
        for k in range(4):
            p.ink([(sx * (150 + k * 12), -420 + k * 70), (sx * (160 + k * 8), -380 + k * 80)], w=2.4, color=BLUE_L, alpha=130)
        p.shape([(sx * 4, -170), (sx * 70, -196), (sx * 140, -160), (sx * 170, -96), (sx * 100, -112), (sx * 6, -128)], HAIR, w=4)   # the walrus
    p.dash_row([(-100, -150), (100, -150)], spacing=12, length=6, w=2, color=BLUE_L, angle=1.3, alpha=110)
    p.shape([(-90, -700), (-100, -790), (-60, -850), (0, -866), (60, -850), (100, -790), (90, -700), (0, -724)], PALE, w=4.4)      # paper cap
    p.fill([(20, -700), (100, -790), (60, -850), (30, -850)], PALE_D, jitter=0.6, alpha=170)
    p.ink([(-90, -716), (0, -732), (90, -716)], w=3.4, color=PALE_D)
    p.sparkle(-30, -816, 11)
    return p.done()


def man_head(expr, seed=711):
    """The rushed customer (invented), caricature: a long narrow head, a sharp nose, a waxed moustache with pointed tips, a pince-nez on a
    ribbon, a tall-crowned bowler hat pulled low, a stiff high collar."""
    p = Part(900, 1300, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.74, chin=28 + jaw * 28)
    head_base(p, seed, face, (SK_M, SK_M_D), ear=(40, 70), ear_x=110)
    p.fill([(-80, -640), (-40, -690), (-30, -560), (-70, -520)], hexrgb("#fff0e2"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_M, SK_M_D), eye=(42, -430), mouth_y=-112, mw=26, jaw=jaw, brow_w=8, nose_w=1.5)
    p.ticks(ellipse(46, -280, 28, 26, 12), n=7, length=(3, 6), w=1.6, color=FINE, alpha=130)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                         # waxed moustache
        p.shape([(0, -176), (sx * 44, -190), (sx * 96, -176), (sx * 130, -208), (sx * 120, -160), (sx * 60, -148), (0, -154)], HAIR, w=3.6)
        p.ink(ellipse(sx * 42, -430, 34, 32, 16), w=3.6, color=GOLD)                                           # pince-nez
    p.ink([(-8, -436), (8, -436)], w=3.4, color=GOLD)
    p.ink([(-76, -420), (-130, -240), (-120, -80)], w=3, color=FINE, alpha=170)                               # ribbon
    p.sparkle(-52, -450, 9)
    p.shape([(-120, -650), (-132, -770), (-96, -850), (0, -882), (96, -850), (132, -770), (120, -650), (60, -672), (-60, -672)], BLACKC, w=5)   # bowler
    p.fill([(30, -660), (120, -770), (96, -850), (20, -870)], BLACKC_D, jitter=0.6, alpha=220)
    p.ink([(-124, -690), (0, -706), (124, -690)], w=14, color=BLUE)
    p.shape([(-210, -640), (-150, -676), (150, -676), (210, -640), (150, -616), (-150, -616)], BLACKC, w=5)
    p.sparkle(-70, -840, 12)
    return p.done()


def body(kind, seed):
    """'louis' = a wide man in a long white apron over an ultramarine shirt with suspenders and rolled sleeves; 'man' = a narrow
    plum-and-check overcoat, a stiff white collar, a tie, a tungsten watch chain. Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"louis": (SK_L, SK_L_D), "man": (SK_M, SK_M_D)}[kind]
    p.shape([(-50, -30), (50, -30), (58, 50), (-58, 50)], sk[1], w=4)
    if kind == "louis":
        b = [(-48, 20), (-230, 70), (-330, 190), (-360, 700), (-380, 1000), (380, 1000), (360, 700), (330, 190), (230, 70), (48, 20)]
        col, col_d = SHIRT, SHIRT_D
    else:
        b = [(-40, 20), (-210, 70), (-270, 190), (-280, 700), (-300, 1000), (300, 1000), (280, 700), (270, 190), (210, 70), (40, 20)]
        col, col_d = COAT, COAT_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "louis":
        apron = [(-250, 260), (250, 260), (290, 1000), (-290, 1000)]
        p.mask("ap", apron)
        p.fill(apron, PALE, clip="body", jitter=0)
        p.fill([(60, 240), (300, 240), (300, 1000), (20, 1000)], PALE_D, clip="ap", jitter=0.8, alpha=180)
        p.dash_row([(-230, 300), (0, 306), (230, 300)], spacing=12, length=6, w=2, color=BLUE_D, angle=1.4, alpha=170)
        p.dots([(-220, 420), (220, 420), (250, 900), (-250, 900)], n=26, r=(3, 6), color=GREY, alpha=120)
        p.ink([(-250, 262), (-120, 60)], w=5, color=LIGHT)                                                      # apron strings and suspenders
        p.ink([(250, 262), (120, 60)], w=5, color=LIGHT)
        for sx in (-1, 1):
            p.shape([(sx * 90, 40), (sx * 130, 40), (sx * 150, 280), (sx * 110, 280)], BLUE_D, w=3.6)
        p.outline(apron, w=4.8)
        p.sparkle(150, 90, 11)
    else:
        p.shape([(-110, 30), (110, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-64, 8), (64, 8), (60, 72), (-60, 72)], PALE, w=3.6)                                         # stiff collar
        p.shape([(-18, 72), (18, 72), (28, 300), (0, 330), (-28, 300)], BLUE, w=3.6)                           # tie
        p.shape([(-210, 80), (-100, 36), (-112, 700), (-250, 720)], col_d, w=4.4)                              # lapels
        p.shape([(210, 80), (100, 36), (112, 700), (250, 720)], col_d, w=4.4)
        for k in range(6):                                                                                      # the check
            p.ink([(-270, 200 + k * 130), (270, 200 + k * 130 + 4)], w=2.4, color=BLUE_L, alpha=80)
            p.ink([(-240 + k * 100, 100), (-236 + k * 100, 1000)], w=2.4, color=BLUE_L, alpha=80)
        p.ink([(-60, 470), (-30, 520), (10, 530), (46, 520), (70, 470)], w=5, color=LIGHT)                     # watch chain
        p.sparkle(-26, 524, 12)
        for y in (560, 700, 840):
            p.shape(ellipse(0, y, 12, 12, 10), INK, w=2)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def street(seed=301):
    """A New Haven street at night: dark brick fronts with a few lit windows, a pale moon, a gas lamp, a small lunch wagon with a striped
    awning, a serving hatch glowing tungsten and a LUNCH board, big wooden wheels, cobbles."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 500), (-480, 500)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    p.shape(ellipse(900, 110, 70, 70, 30), PALE, w=4)
    for bx, bw, bh in ((-480, 420, 760), (-20, 330, 640), (840, 380, 700), (1260, 340, 820)):                 # brick fronts
        p.reseed(seed + abs(bx))
        p.shape([(bx, 880), (bx, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880)], BRICK, w=5)
        p.fill([(bx + bw * 0.55, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880), (bx + bw * 0.4, 880)], BRICK_D, jitter=0.6, alpha=200)
        for r in range(6):
            p.ink([(bx + 4, 880 - bh + 80 + r * 110), (bx + bw - 4, 880 - bh + 82 + r * 110)], w=2.2, color=FINE, alpha=120)
        for wx in (bx + 50, bx + bw - 130):
            for wy in (880 - bh + 60, 880 - bh + 280):
                lit = ((wx + wy) // 7) % 3 == 0
                p.shape(box(wx, wy, wx + 76, wy + 130, 6), LIGHT if lit else SKY, w=4)
                p.ink([(wx + 38, wy), (wx + 38, wy + 130)], w=3)
    wx0 = 120                                                                                                   # the lunch wagon
    p.shape([(wx0, 420), (wx0 + 760, 420), (wx0 + 780, 860), (wx0 - 20, 860)], WOOD, w=6.4)
    p.fill([(wx0 + 400, 420), (wx0 + 770, 420), (wx0 + 790, 870), (wx0 + 340, 870)], WOOD_D, jitter=0.7, alpha=220)
    for k in range(9):
        p.ink([(wx0 + 6 + k * 85, 430), (wx0 + 4 + k * 87, 855)], w=2.8, color=FINE, alpha=170)
    p.shape([(wx0 - 40, 420), (wx0 + 40, 330), (wx0 + 720, 330), (wx0 + 800, 420)], BLUE_D, w=6)              # the arched roof
    p.shape([(wx0 + 40, 330), (wx0 + 380, 290), (wx0 + 720, 330)], BLUE, w=5)
    p.shape(box(wx0 + 130, 500, wx0 + 640, 740, 10), LIGHT, w=6)                                                # the glowing hatch
    p.fill(ellipse(wx0 + 385, 620, 110, 90, 24), GLOW, jitter=0, alpha=230)
    p.fill(ellipse(wx0 + 385, 640, 520, 330, 30), LIGHT, jitter=0, alpha=30)
    p.sparkle(wx0 + 220, 540, 20)
    for k in range(8):                                                                                          # the striped awning
        x = wx0 + 100 + k * 78
        p.shape([(x, 450), (x + 78, 450), (x + 84, 520), (x - 6, 520)], PALE if k % 2 else BLUE, w=3.6)
    p.shape(box(wx0 + 290, 380, wx0 + 480, 430, 6), WOOD_D, w=4)
    label(p, wx0 + 385, 405, "LUNCH", 38, GLOW)
    p.shape(box(wx0 + 110, 740, wx0 + 660, 790, 6), WOOD_D, w=4.4)                                              # the ledge
    for wxx in (wx0 + 170, wx0 + 600):                                                                         # wheels
        p.shape(ellipse(wxx, 870, 118, 118, 36), WOOD_D, w=7)
        p.shape(ellipse(wxx, 870, 24, 24, 14), IRON, w=4)
        for k in range(8):
            a = k * math.pi / 4
            p.ink([(wxx + 24 * math.cos(a), 870 + 24 * math.sin(a)), (wxx + 112 * math.cos(a), 870 + 112 * math.sin(a))], w=5, color=GREY_D)
    p.ink([(-120, 880), (-120, 290)], w=14, color=IRON)                                                         # the gas lamp
    p.shape(box(-160, 210, -80, 300, 8), GLOW, w=5)
    p.fill(ellipse(-120, 260, 230, 190, 24), LIGHT, jitter=0, alpha=44)
    p.sparkle(-136, 244, 16)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    for r in range(8):
        y = 920 + r * r * 9 + r * 20
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
        for x in range(-480 + (r % 2) * 60, 1580, 120 + r * 14):
            p.shape(ellipse(x, y + 18, 40 + r * 4, 14 + r * 2, 12), STONE_D if (x // 60) % 2 else STONE, w=2.4)
    return p.done()


def grill_room(seed=321):
    """Inside the lunch wagon, close: a dark wooden wall, an iron stove with a glowing firebox and a flat griddle, pans and a ladle on
    hooks, a shelf of bread loaves, a lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WOOD_D, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#150f24"), clip="wall", jitter=1.0)
    for x in range(-440, 1600, 110):
        p.ink([(x, -100), (x + 6, 1560)], w=3, color=FINE, alpha=150, taper=(0.02, 0.02))
    p.shape(box(-60, 120, 760, 160, 6), WOOD, w=5)                                                              # shelf of bread
    for k in range(5):
        p.reseed(seed + k)
        p.shape(ellipse(20 + k * 150, 60, 66, 50, 18), TOAST, w=4.4)
        p.ink([(-10 + k * 150, 50), (10 + k * 150, 76)], w=3, color=CRUST)
        p.ink([(30 + k * 150, 40), (50 + k * 150, 66)], w=3, color=CRUST)
    for k, (hx, hy) in enumerate(((880, 80), (1020, 120), (1160, 70))):                                       # pans and ladle on hooks
        p.ink([(hx, hy - 80), (hx, hy)], w=6, color=IRON)
        p.shape(ellipse(hx, hy + 110, 80, 80, 24), IRON, w=5.4)
        p.shape(ellipse(hx, hy + 110, 56, 56, 20), IRON_D, w=3)
    p.sparkle(900, 160, 14)
    sx = 380                                                                                                    # the stove
    p.shape([(sx, 640), (sx + 900, 640), (sx + 940, 1500), (sx - 40, 1500)], IRON, w=7)
    p.fill([(sx + 480, 640), (sx + 900, 640), (sx + 944, 1500), (sx + 420, 1500)], IRON_D, jitter=0.7, alpha=220)
    p.shape(box(sx - 20, 600, sx + 920, 660, 10), IRON_D, w=6)                                                  # the griddle plate
    p.shape(box(sx + 200, 820, sx + 700, 1240, 24), BLACKC, w=6.4)                                              # the firebox
    p.shape(box(sx + 240, 860, sx + 660, 1200, 18), LIGHT, w=4.6)
    p.fill(ellipse(sx + 450, 1060, 150, 150, 24), GLOW, jitter=0, alpha=230)
    p.fill(ellipse(sx + 450, 900, 640, 480, 30), LIGHT, jitter=0, alpha=30)
    p.sparkle(sx + 320, 920, 22)
    p.ink([(sx + 470, 600), (sx + 470, -120)], w=44, color=IRON)                                               # the flue
    p.ink([(sx - 20, 1420), (sx + 920, 1420)], w=7, color=GREY_D)
    return p.done()


def counter(seed=391):
    """The wagon's counter, in front of the figures: a worn plank ledge, a black iron griddle with a patty and a slice of toast on it,
    a tungsten glint, a spatula."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 140), (1240, 140), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, WOOD, jitter=0, smooth=False)
    p.fill([(640, 130), (1260, 130), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(210, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=18, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(top, w=5.5)
    p.shape([(-260, 110), (1260, 110), (1260, 154), (-260, 154)], GREY_D, w=5)
    p.fill([(-250, 154), (1250, 154), (1230, 184), (-230, 184)], BLUE_D, jitter=0.5, alpha=170)
    p.shape(box(120, 20, 620, 120, 14), BLACKC, w=6)                                                            # the griddle
    p.fill(ellipse(400, 70, 210, 28, 18), LIGHT, jitter=0, alpha=80)
    p.shape(ellipse(260, 64, 76, 26, 16), PATTY, w=4.4)                                                         # the patty
    p.fill(ellipse(250, 58, 40, 10, 10), PATTY_D, jitter=0.4, alpha=200)
    p.shape(box(380, 20, 520, 100, 12), TOAST, w=5)                                                             # the toast
    p.ink([(396, 40), (506, 40)], w=3, color=CRUST)
    p.sparkle(330, 36, 14)
    p.ink([(700, 110), (880, 60)], w=10, color=GREY)
    p.shape(box(860, 40, 960, 90, 6), GREY, w=4)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def toast_slice(p, cx, cy, w, h, seed):
    p.reseed(seed)
    p.shape([(cx - w, cy + h), (cx - w, cy - h * 0.3), (cx - w * 0.8, cy - h * 0.85), (cx - w * 0.3, cy - h), (cx + w * 0.3, cy - h),
             (cx + w * 0.8, cy - h * 0.85), (cx + w, cy - h * 0.3), (cx + w, cy + h)], TOAST, w=5.4)
    p.fill([(cx + w * 0.3, cy - h), (cx + w * 0.8, cy - h * 0.85), (cx + w, cy - h * 0.3), (cx + w, cy + h), (cx + w * 0.2, cy + h)],
           TOAST_D, jitter=0.6, alpha=120)
    p.ink([(cx - w + 14, cy + h - 12), (cx + w - 14, cy + h - 10)], w=7, color=CRUST)
    p.dots([(cx - w * 0.8, cy - h * 0.6), (cx + w * 0.8, cy - h * 0.6), (cx + w * 0.8, cy + h * 0.7), (cx - w * 0.8, cy + h * 0.7)],
           n=16, r=(2, 3.6), color=CRUST, alpha=200)


def sandwich(seed=1101):
    """Two slices of toast with a ragged steak patty pressed between them: the hamburger on toast. Steam rises elsewhere."""
    p = Part(640, 520, 320, 280, seed=seed)
    toast_slice(p, 0, 90, 240, 100, seed)
    p.reseed(seed + 5)
    p.shape([(-250, 10), (-180, -40), (-100, -20), (0, -60), (100, -24), (190, -48), (260, 6), (230, 70), (100, 52), (-40, 76), (-190, 64)],
            PATTY, w=5.4)
    p.fill([(40, -40), (260, 6), (230, 70), (0, 74)], PATTY_D, jitter=0.7, alpha=200)
    p.dash_row([(-200, 20), (-60, 0), (80, 10), (200, 20)], spacing=14, length=7, w=2.6, color=CRUST, angle=1.2, alpha=190)
    toast_slice(p, 0, -80, 240, 100, seed + 9)
    p.sparkle(-130, -150, 18)
    p.sparkle(150, 10, 12)
    return p.done()


def watch(seed=1111):
    """A pocket watch on its chain, swinging: a tungsten-gold case, white face, two hands, a ring."""
    p = Part(500, 760, 250, 130, seed=seed, pivot=(0, -20))
    p.ink([(0, 0), (0, 200), (20, 300)], w=10, color=LIGHT)
    p.shape(ellipse(0, 230, 160, 160, 40), GOLD, w=7)
    p.shape(ellipse(0, 230, 130, 130, 36), PALE, w=4.4)
    p.fill(ellipse(40, 270, 80, 80, 20), PALE_D, jitter=0.6, alpha=70)
    for h in range(12):
        a = math.radians(h * 30)
        p.ink([(104 * math.sin(a), 230 - 104 * math.cos(a)), (122 * math.sin(a), 230 - 122 * math.cos(a))], w=5 if h % 3 == 0 else 3, color=INK)
    p.ink([(0, 230), (0, 150)], w=7, color=INK)
    p.ink([(0, 230), (60, 262)], w=6, color=INK)
    p.shape(ellipse(0, 230, 10, 10, 10), LIGHT, w=2.6)
    p.shape(ellipse(0, 52, 22, 22, 14), GOLD, w=5)
    p.sparkle(-90, 150, 18)
    return p.done()


def trimmings(seed=1121):
    """A wooden board of steak trimmings: ragged dark chunks, a cleaver, a tungsten glint on the fat."""
    p = Part(900, 640, 450, 320, seed=seed)
    p.shape([(-400, 60), (400, 50), (430, 260), (-430, 270)], WOOD, w=7)
    p.fill([(100, 52), (410, 50), (434, 262), (50, 268)], WOOD_D, jitter=0.7, alpha=220)
    for k in range(5):
        p.ink([(-390 + k * 8, 100 + k * 40), (400, 96 + k * 40)], w=2.8, color=FINE, alpha=150)
    for i, (x, y, r) in enumerate(((-260, 10, 0.2), (-100, -10, -0.3), (60, 0, 0.1), (230, 10, -0.2), (-150, -80, 0.4), (90, -90, -0.1),
                                    (-10, -150, 0.3))):
        p.reseed(seed + i)
        a = r
        pts = [(-80, 10), (-60, -40), (0, -56), (60, -30), (84, 20), (40, 52), (-30, 48)]
        pts = [(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
        p.shape(pts, PATTY, w=5)
        p.fill([(x - 30, y - 40), (x + 40, y - 30), (x + 60, y - 4), (x - 10, y - 6)], hexrgb("#8a5a58"), jitter=0.6, alpha=170)
        p.fill(ellipse(x + 10, y - 24, 20, 8, 10), PALE, jitter=0, alpha=170)
    p.shape([(220, -170), (360, -190), (380, -120), (240, -100)], GREY, w=5)
    p.ink([(360, -160), (440, -150)], w=14, color=WOOD_D)
    p.sparkle(-120, -90, 18)
    return p.done()


def menu_board(seed=1131):
    """A hand-lettered chalk board: STEAK SANDWICH and two more lines, a chalk underline."""
    p = Part(700, 860, 350, 430, seed=seed)
    p.shape([(-300, -380), (300, -390), (310, 380), (-290, 390)], WOOD, w=8)
    p.shape([(-260, -340), (260, -350), (270, 340), (-250, 350)], BLACKC, w=5)
    p.fill([(60, -346), (270, -350), (270, 340), (20, 346)], hexrgb("#1c1c30"), jitter=0.6, alpha=210)
    label(p, 0, -260, "LUNCH", 78, PALE)
    p.ink([(-200, -200), (200, -196)], w=5, color=LIGHT)
    label(p, 0, -100, "STEAK", 70, GLOW)
    label(p, 0, -10, "SANDWICH", 62, GLOW)
    p.ink([(-210, 40), (210, 44)], w=4, color=PALE_D)
    p.dash_row([(-200, 130), (200, 130)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.dash_row([(-170, 210), (170, 210)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.sparkle(-230, -330, 18)
    return p.done()


def bun_toast(seed=1141):
    """A round bun on the left, a slice of toast on the right, a big ultramarine question mark between."""
    p = Part(900, 600, 450, 300, seed=seed)
    p.shape([(-380, 40), (-360, -80), (-280, -150), (-170, -160), (-90, -100), (-70, 40), (-100, 130), (-340, 130)], TOAST, w=6)
    p.fill([(-200, -150), (-90, -100), (-70, 40), (-100, 130), (-210, 130)], TOAST_D, jitter=0.6, alpha=140)
    p.ink([(-360, 20), (-80, 20)], w=7, color=CRUST)
    p.dots([(-330, -80), (-120, -80), (-100, 20), (-340, 20)], n=12, r=(2, 3.6), color=CRUST, alpha=210)
    toast_slice(p, 250, 20, 130, 150, seed)
    label(p, 0, 10, "?", 280, BLUE_L)
    p.sparkle(-250, -140, 16)
    return p.done()


def plaque(seed=1151):
    """A framed certificate on a wall: LIBRARY OF CONGRESS, a gilt rim, a ribbon seal, the year 2000."""
    p = Part(700, 820, 350, 410, seed=seed)
    p.shape([(-300, -370), (300, -380), (310, 370), (-290, 380)], GOLD, w=8)
    p.shape([(-260, -330), (262, -340), (270, 332), (-250, 340)], PALE, w=5)
    p.fill([(60, -336), (270, -340), (270, 332), (20, 338)], PALE_D, jitter=0.7, alpha=150)
    label(p, 0, -250, "LIBRARY OF", 52, BLUE_D)
    label(p, 0, -190, "CONGRESS", 62, BLUE_D)
    p.ink([(-200, -140), (200, -136)], w=5, color=BLUE_D)
    p.dash_row([(-200, -60), (200, -60)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.dash_row([(-170, 0), (170, 0)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    label(p, 0, 120, "2000", 120, INK)
    p.shape(ellipse(0, 250, 54, 54, 24), LIGHT, w=5)
    p.shape([(-30, 290), (-52, 350), (-20, 326)], BLUE, w=3.6)
    p.shape([(30, 290), (52, 350), (20, 326)], BLUE, w=3.6)
    p.sparkle(-240, -320, 18)
    return p.done()


def sign(seed=1161):
    """A hanging wooden shop sign: LOUIS' LUNCH over 1895, a tungsten rim, chains."""
    p = Part(900, 620, 450, 40, seed=seed, pivot=(0, 0))
    p.ink([(-300, 0), (-300, 140)], w=8, color=IRON)
    p.ink([(300, 0), (300, 140)], w=8, color=IRON)
    p.shape([(-400, 140), (400, 134), (410, 470), (-390, 480)], WOOD, w=8)
    p.fill([(100, 136), (404, 134), (410, 470), (60, 478)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(-360, 180), (360, 176), (368, 430), (-350, 438)], BLACKC, w=5)
    label(p, 0, 270, "LOUIS' LUNCH", 100, GLOW)
    p.ink([(-280, 330), (280, 332)], w=4, color=LIGHT)
    label(p, 0, 390, "1895", 70, PALE)
    p.sparkle(-330, 200, 18)
    return p.done()


def family(seed=1171):
    """A framed row of four generations: four little caricature portraits (a whiskered man, a bowler, a cap, a boy), a wide dark frame."""
    p = Part(1000, 640, 500, 320, seed=seed)
    p.shape([(-460, -280), (460, -290), (470, 280), (-450, 290)], WOOD, w=8)
    p.shape([(-420, -240), (420, -250), (430, 240), (-410, 250)], hexrgb("#15182a"), w=5)
    for k in range(4):
        cx = -300 + k * 200
        p.reseed(seed + k)
        p.shape(ellipse(cx, 20, 80, 110, 24), SK_L if k % 2 == 0 else SK_M, w=4.4)
        p.shape([(cx - 100, 240), (cx - 70, 120), (cx + 70, 120), (cx + 100, 240)], (SHIRT, COAT, PALE, SHIRT_D)[k], w=4.4)
        for sx in (-1, 1):
            p.fill(ellipse(cx + sx * 30, 0, 8, 6, 8), INK, jitter=0)
        p.ink([(cx - 26, 60), (cx, 68), (cx + 26, 60)], w=4)
        if k == 0:
            p.shape([(cx - 70, 40), (cx - 90, 120), (cx - 40, 100)], HAIR, w=3.4)
            p.shape([(cx + 70, 40), (cx + 90, 120), (cx + 40, 100)], HAIR, w=3.4)
            p.shape([(cx - 60, 40), (cx, 50), (cx + 60, 40), (cx + 40, 76), (cx - 40, 76)], HAIR, w=3.4)
        elif k == 1:
            p.shape([(cx - 90, -70), (cx - 60, -150), (cx + 60, -150), (cx + 90, -70), (cx, -90)], BLACKC, w=4)
        elif k == 2:
            p.shape([(cx - 60, -70), (cx - 50, -130), (cx + 50, -130), (cx + 60, -70)], PALE, w=3.6)
        else:
            p.shape([(cx - 60, -70), (cx, -120), (cx + 60, -70)], HAIR, w=3.4)
    p.sparkle(-420, -230, 16)
    return p.done()


def plate_burger(seed=1181):
    """The sandwich on a pale plate, a dash of tungsten under it."""
    p = Part(760, 600, 380, 300, seed=seed)
    p.shape(ellipse(0, 200, 350, 70, 36), PALE, w=6)
    p.shape(ellipse(0, 190, 270, 46, 30), PALE_D, w=3.4)
    p.fill(ellipse(0, 150, 160, 40, 20), LIGHT, jitter=0, alpha=60)
    toast_slice(p, 0, 90, 200, 80, seed)
    p.reseed(seed + 5)
    p.shape([(-210, 16), (-150, -26), (-70, -10), (20, -44), (110, -14), (180, -30), (214, 18), (190, 66), (90, 50), (-30, 70), (-160, 56)],
            PATTY, w=5)
    toast_slice(p, 0, -60, 200, 80, seed + 9)
    p.sparkle(-120, -120, 16)
    return p.done()


def steam_pale(seed=1201):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), PALE, jitter=0, alpha=130)
    return p.done().blurred(14)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {"louis": {e: louis_head(e) for e in EXPRS}, "man": {e: man_head(e) for e in EXPRS}},
        "b": {k: body(k, 231 + i) for i, k in enumerate(("louis", "man"))},
        "a": {
            "louis": arm(SHIRT, SHIRT_D, (SK_L, SK_L_D), seed=541, cuff=True),
            "man": arm(COAT, COAT_D, (SK_M, SK_M_D), seed=551, cuff=True),
        },
        "street": street(), "grill": grill_room(), "counter": counter(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "sandwich": sandwich(), "watch": watch(), "trim": trimmings(), "menu": menu_board(), "bun": bun_toast(), "plaque": plaque(),
        "sign": sign(), "family": family(), "plate": plate_burger(),
        "steam": steam_pale(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("street", "grill"):
        P[k + "_b"] = P[k].blurred(6)
    return P

# ══ the cast in their places ═══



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


def grill_set(P, t, blurred=False):
    return [Draw(P["grill_b"] if blurred else P["grill"], T(0, 0), depth=0.6),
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
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 10 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    LA, MA = (330, 960), (830, 990)

    def s_hook(t, k):            # frame 0: Louis slaps a patty between toast over the counter; the customer dangles a swinging watch
        sw = 12 * math.sin(t * 7)
        h = hand_pos(MA, 0.66, True, 0.8)
        return street_set(P, t) + person(P, "louis", t, "neutral", at=LA, scale=0.72, arm_pose=0.7 + 0.06 * math.sin(t * 9), lean=-1) + \
            person(P, "man", t, "anger", at=MA, scale=0.66, flip=True, arm_pose=0.8, blinkable=False, lean=1) + [
            Draw(P["counter"], T(250, 1380), depth=0.95),
            Draw(P["sandwich"], T(520 + 10 * math.sin(t * 20), 1230 + 22 * math.sin(t * 18)) @ Rot(-8 + 4 * math.sin(t * 16)) @ S(0.5), depth=1.1),
            Draw(P["watch"], T(h[0], h[1]) @ Rot(sw) @ S(0.4), depth=1.1)]

    def s_watch(t, k):           # the watch, swinging, up close
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["watch"], T(540, 700 + (1 - a) * 700) @ Rot(20 * math.sin(t * 4.5)) @ S(1.55 + 0.1 * k))]

    def s_man_hurry(t, k):       # the rushed customer, impatient
        return street_set(P, t, blurred=True) + person(P, "man", t, "anger" if k > 0.3 else "neutral", at=(540, 790), blinkable=False,
                                                       lean=-2 + 4 * math.sin(k * 9), pop=pulse(k * 2.0, 0.03))

    def s_louis_close(t, k):     # Louis behind the grill, steady
        return grill_set(P, t, blurred=True) + person(P, "louis", t, "neutral", at=(540, 790), chin=2 * k, lean=-1 + 2 * k)

    def s_menu(t, k):            # the chalk board: nothing on it is a sandwich to go
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["menu"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.4)) @ S(1.3 + 0.08 * k))]

    def s_trim(t, k):            # the trimmings on the board
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["trim"], T(540, 1000 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.3)) @ S(1.25 + 0.08 * k))]

    def s_press(t, k):           # wide: Louis presses the toast down, the customer waits
        a = ease(min(1, k * 1.5))
        return street_set(P, t) + person(P, "louis", t, "smug" if k > 0.5 else "neutral", at=LA, scale=0.72, arm_pose=0.55 + 0.2 * a,
                                         lean=-1 + 2 * a, blinkable=False) + person(P, "man", t, "neutral", at=MA, scale=0.66, flip=True,
                                                                                   arm_pose=0.1) + [
            Draw(P["counter"], T(250, 1380), depth=0.95),
            Draw(P["sandwich"], T(500, 1240 - 50 * a) @ Rot(-6) @ S(0.5), depth=1.1)]

    def s_sandwich_drop(t, k):   # the sandwich lands
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["sandwich"], T(540, 1000 + (1 - a) * 700) @ Rot(-4 + 3 * math.sin(t * 2.2)) @ S(1.7 + 0.1 * k))] + \
            steam_on(P, t, 540, 940, 3, 1.0)

    def s_walk(t, k):            # the man walks out with the sandwich in his hand
        at = (260 + 640 * ease(k), 1000)
        h = hand_pos(at, 0.62, False, 0.5)
        return street_set(P, t) + person(P, "man", t, "joy", at=at, scale=0.62, arm_pose=0.5, blinkable=False, lean=3 * math.sin(t * 7)) + [
            Draw(P["sandwich"], T(h[0] + 10, h[1] - 30) @ Rot(-10 + 5 * math.sin(t * 7)) @ S(0.3), depth=1.1),
            Draw(P["counter"], T(-330, 1400), depth=0.95)]

    def s_man_eats(t, k):        # close: he bites, content
        return street_set(P, t, blurred=True) + person(P, "man", t, "joy", at=(540, 790), blinkable=False, pop=pulse(k * 2.4, 0.05),
                                                       lean=1 - 2 * k) + [Draw(P["sandwich"], T(690, 1400 - 80 * k) @ Rot(-12) @ S(0.62), depth=1.1)]

    def s_louis_smug(t, k):
        return grill_set(P, t, blurred=True) + person(P, "louis", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                      blinkable=False)

    def s_plate(t, k):           # the first hamburger, on a plate, steaming
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["plate"], T(540, 1000 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.5)) @ S(1.5 + 0.08 * k))] + \
            steam_on(P, t, 540, 860, 3, 1.1)

    def s_bun(t, k):             # whether toast counts
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["bun"], T(540, 980 + (1 - a) * 700) @ Rot(-2 + 2 * a + 2 * math.sin(t * 2)) @ S(1.1 + 0.06 * k))]

    def s_man_puzzled(t, k):     # a bystander frowns at the toast
        return street_set(P, t, blurred=True) + person(P, "man", t, "shock" if k > 0.35 else "neutral", at=(540, 790), blinkable=False,
                                                       pop=pulse(max(0, k - 0.35) * 2.2, 0.05), lean=2 - 3 * k)

    def s_plaque(t, k):          # the Library of Congress credit
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["plaque"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.5)) @ S(1.35 + 0.06 * k))]

    def s_sign(t, k):            # the shop sign, swinging
        return stage_set(P, t) + [Draw(P["sign"], T(540, 460) @ Rot(5 * math.sin(t * 2.6) * math.exp(-k * 0.6)) @ S(1.25 + 0.06 * k), depth=1.0)]

    def s_family(t, k):          # four generations
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["family"], T(540, 960 + (1 - a) * 700) @ Rot(-2 + 2 * a + math.sin(t * 1.3)) @ S(1.0 + 0.06 * k))]

    def s_serve(t, k):           # wide: Louis serves the next one off the counter, a plate on the ledge
        a = ease(min(1, k * 1.5))
        return street_set(P, t) + person(P, "louis", t, "joy" if k > 0.4 else "neutral", at=(540, 960), scale=0.74, arm_pose=0.4 + 0.3 * a,
                                         lean=-1 + 2 * a, blinkable=False) + [
            Draw(P["counter"], T(250, 1380), depth=0.95),
            Draw(P["plate"], T(250 + 40 * a, 1290) @ S(0.34), depth=1.1)]

    def s_louis_joy(t, k):       # he hands it over right then
        h = hand_pos((540, 790), 1.0, False, 0.5 + 0.2 * spring(k * 2.0))
        return grill_set(P, t, blurred=True) + person(P, "louis", t, "joy", at=(540, 790), pop=pulse(k * 2.4, 0.06), blinkable=False,
                                                      arm_pose=0.5 + 0.2 * spring(k * 2.0))

    def s_walk_eat(t, k):        # the man, already eating down the street
        at = (330 + 460 * ease(k), 1010)
        h = hand_pos(at, 0.6, False, 0.55)
        return street_set(P, t) + person(P, "man", t, "smug", at=at, scale=0.6, arm_pose=0.55, blinkable=False, lean=3 * math.sin(t * 7)) + [
            Draw(P["sandwich"], T(h[0] + 10, h[1] - 30) @ Rot(-10 + 5 * math.sin(t * 7)) @ S(0.28), depth=1.1),
            Draw(P["counter"], T(-330, 1400), depth=0.95)]

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["plate"], T(540, 1180 + (1 - a) * 700) @ S(0.36) @ Rot(-2))]

    close = (560, 500, 1.7, -1)
    t = [L[i][0] for i in range(11)]
    return [
        (0.0, 1.3, s_hook, (540, 1020, 1.0, 0), (480, 1060, 1.25, 0), "street"),
        (1.3, 3.6, s_watch, (540, 960, 1.1, -1), (540, 940, 1.25, 1), "stage"),
        (3.6, t[1], s_man_hurry, (540, 560, 1.6, 1), (540, 540, 1.75, -1), "street"),
        (t[1], 8.6, s_louis_close, close, (580, 500, 1.8, 1), "grill"),
        (8.6, t[2], s_menu, (540, 980, 1.0, 1), (540, 960, 1.15, -1), "stage"),
        (t[2], 13.6, s_trim, (540, 960, 1.0, -1), (540, 940, 1.18, 1), "stage"),
        (13.6, 15.8, s_press, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "street"),
        (15.8, t[3], s_sandwich_drop, (540, 980, 0.92, 1), (540, 960, 1.05, -1), "stage"),
        (t[3], 19.2, s_walk, (500, 1000, 0.95, 0), (560, 980, 1.06, 0), "street"),
        (19.2, t[4], s_man_eats, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "street"),
        (t[4], 23.0, s_louis_smug, close, (570, 500, 1.8, 1), "grill"),
        (23.0, t[5], s_plate, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (t[5], 27.2, s_bun, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (27.2, t[6], s_man_puzzled, (550, 560, 1.6, 1), (550, 540, 1.78, -1), "street"),
        (t[6], 31.5, s_plaque, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (31.5, t[7], s_sign, (540, 960, 1.0, -1), (540, 940, 1.2, 1), "stage"),
        (t[7], 36.0, s_family, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (36.0, t[8], s_serve, (540, 1000, 0.95, 0), (560, 980, 1.06, 0), "street"),
        (t[8], 40.5, s_louis_joy, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "grill"),
        (40.5, t[9], s_walk_eat, (520, 1000, 0.95, 0), (560, 980, 1.08, 0), "street"),
        (t[9], t[9] + 3.1, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (t[9] + 3.1, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"rush", "lunch", "toast", "walks", "steak", "trimmings", "say", "no", "first", "hamburger", "dispute", "2000", "library", "congress",
       "family", "perfect", "answer", "something", "homepage"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 10]                    # the CTA card carries the last line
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
        img = brand.caption(img, "Rushed customer\ngets *steak* on toast", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur and t >= CARD_END:                                              # subtitles start after the card, which stands alone
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))
    return img if t < CARD_END else brand.logo_bug(img)               # no mark on frame 0


LEAD_SIZE = 72


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to an owner", "who never says no first"), lead_size=LEAD_SIZE, sub_size=LEAD_SIZE,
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
