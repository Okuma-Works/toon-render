"""toon-24-antoines: "No snails? He named oysters after Rockefeller" (~57 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-24-antoines/story.md. Sources: sources/toon-24-antoines.md.
Voice: reels/toon-24-antoines/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Jules Alciatore the young chef, a lanky waiter, a plumed diner; the Rockefeller portrait is a prop; all historical or
invented bystanders), new sets (the Antoine's kitchen, the dining room, the quay, the Gulf). Light colour: jade (gas lamps, flames,
the green sauce).

Usage (from toon-render/toon):  python -P scenes/toon_24_antoines.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-24-antoines"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (jade) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_J, SK_J_D = hexrgb("#d9a070"), hexrgb("#7a4a78")          # Jules: olive-tan, cheeks flushed from the stove
SK_W, SK_W_D = hexrgb("#f1d4bc"), hexrgb("#8c6a94")          # the waiter: pale
SK_D, SK_D_D = hexrgb("#efb7a2"), hexrgb("#8a5a86")          # the diner: rosy
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]
LIGHT_D = hexrgb("#1c6e44")
GLOW = hexrgb("#d6ffe6")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
TILE, TILE_D = hexrgb("#1d2552"), hexrgb("#121838")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3a2c4e"), hexrgb("#221a34")
HAIR, HAIR_D = hexrgb("#14101c"), hexrgb("#0a0810")
GREYHAIR = hexrgb("#c9cbe0")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
COPPER, COPPER_D = hexrgb("#d9965a"), hexrgb("#8a5230")
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")
GOWN, GOWN_D = hexrgb("#3550d8"), hexrgb("#1e2f94")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
BUTTER, BUTTER_D = hexrgb("#f0e2a0"), hexrgb("#b9a65e")
SHELL, SHELL_D = hexrgb("#8d93b5"), hexrgb("#575d86")
CLOTH, CLOTH_D = hexrgb("#ece9e1"), hexrgb("#a7a9c4")
EXPRS = ("neutral", "blink", "smug", "shock", "joy", "anger")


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

def jules_head(expr, seed=611):
    """Jules Alciatore (1874-1934, chef at his father's Antoine's), caricature: a big round flushed face, a tall floppy toque, thick arched
    brows, a pencil moustache, a double chin and a nose like a dumpling."""
    p = Part(900, 1250, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.16, chin=40 + jaw * 30)
    head_base(p, seed, face, (SK_J, SK_J_D), ear=(30, 52), ear_x=166)
    p.fill([(-150, -620), (-80, -680), (-60, -560), (-130, -500)], hexrgb("#efc79a"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_J, SK_J_D), eye=(62, -430), mouth_y=-150, mw=50, jaw=jaw, brow_w=14, nose_w=1.15)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 112, -262, 46, 34, 14), hexrgb("#e08a7a"), clip="face", jitter=0.6, alpha=110)
    p.ink([(-86, -60), (0, -26), (86, -62)], w=3.8, color=FINE, alpha=200)
    p.ink([(-62, -16), (0, 12), (62, -18)], w=3.4, color=FINE, alpha=170)
    p.ticks(ellipse(-110, -200, 34, 40, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-96, -204), (-44, -218), (0, -206), (44, -218), (96, -204), (62, -188), (0, -196), (-62, -188)], HAIR, w=3.4)
    tq = [(-150, -600), (-172, -720), (-152, -830), (-90, -900), (-20, -884), (42, -936), (112, -892), (160, -820), (172, -720),
          (150, -600), (0, -572)]
    p.shape(tq, PALE, w=5.2)
    p.fill([(60, -940), (200, -940), (200, -580), (30, -580)], PALE_D, clip="m%d" % (len(p.masks) - 1), jitter=0.8)
    for x in (-110, -50, 20, 90):
        p.ink([(x, -840), (x + 8, -700), (x - 6, -610)], w=3, color=FINE, alpha=190)
    p.shape([(-154, -640), (154, -640), (150, -584), (-150, -584)], PALE_D, w=4.4)
    p.dots([(-140, -630), (140, -630), (140, -596), (-140, -596)], n=14, r=(1.6, 2.4), color=LIGHT_D)
    p.sparkle(-56, -860, 12)
    return p.done()


def waiter_head(expr, seed=711):
    """The waiter (invented bystander), caricature: a long sad horse face, a bald dome with two combed wings of hair, mutton-chop whiskers,
    huge ears, a drooping moustache, brows that climb his forehead."""
    p = Part(840, 1150, 420, 1000, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = [(x * 0.96, y) for x, y in _face(0.78, chin=34 + jaw * 28)]
    head_base(p, seed, face, (SK_W, SK_W_D), ear=(42, 72), ear_x=116)
    p.fill([(-100, -640), (-50, -690), (-40, -560), (-90, -520)], hexrgb("#fbe9da"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_W, SK_W_D), eye=(44, -430), mouth_y=-120, mw=34, jaw=jaw, brow_w=8, nose_w=1.5)
    p.ink([(-82, -230), (-90, -140), (-60, -66)], w=3, color=FINE, alpha=190)
    p.ink([(82, -230), (90, -140), (60, -66)], w=3, color=FINE, alpha=190)
    p.ticks(ellipse(60, -300, 30, 30, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=130)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 6, -170), (sx * 50, -176), (sx * 100, -160), (sx * 122, -90), (sx * 100, -118), (sx * 56, -134), (sx * 6, -140)],
                HAIR, w=3.8)                                                                                # drooping moustache
        p.shape([(sx * 86, -560), (sx * 118, -460), (sx * 116, -250), (sx * 90, -300), (sx * 78, -420)], HAIR, w=4.2)   # chops
        p.shape([(sx * 76, -560), (sx * 92, -640), (sx * 40, -684), (sx * 34, -640), (sx * 56, -590)], HAIR, w=4)       # hair wings
    p.dash_row([(-80, -640), (-60, -668)], spacing=10, length=6, w=2, color=BLUE_L, angle=1.3, alpha=150)
    p.sparkle(-10, -700, 14)
    return p.done()


def diner_head(expr, seed=811):
    """The plumed diner (invented bystander), caricature: a wide powdered face with jowls, a pince-nez, a vast hat with a jade plume, grey
    ringlets, a tiny pursed mouth."""
    p = Part(1100, 1400, 550, 1200, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.3, chin=24 + jaw * 28)
    head_base(p, seed, face, (SK_D, SK_D_D), ear=(26, 40), ear_x=182)
    p.fill([(-160, -640), (-80, -690), (-60, -560), (-140, -520)], hexrgb("#f8d0c0"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_D, SK_D_D), eye=(70, -430), mouth_y=-130, mw=34, jaw=jaw, brow_w=9, nose_w=0.9)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 120, -250, 40, 30, 14), hexrgb("#e87f86"), clip="face", jitter=0.6, alpha=120)
        p.ink([(sx * 150, -150), (sx * 110, -70), (sx * 50, -30)], w=3.4, color=FINE, alpha=190)
    p.ink(ellipse(-70, -430, 38, 32, 18), w=3.6, color=GOLD)
    p.ink(ellipse(70, -430, 38, 32, 18), w=3.6, color=GOLD)
    p.ink([(-32, -436), (32, -436)], w=3, color=GOLD)
    p.sparkle(-84, -444, 10)
    p.ticks(ellipse(110, -170, 36, 30, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=130)
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        for k in range(4):
            p.shape(ellipse(sx * (186 + k * 6), -560 + k * 70, 32, 28, 10), GREYHAIR, w=3.4)                  # ringlets
    p.shape([(-190, -660), (-150, -740), (-60, -770), (60, -770), (150, -740), (190, -660), (120, -690), (0, -706), (-120, -690)],
            GREYHAIR, w=4)
    p.shape(ellipse(0, -770, 270, 60, 30), BLACKC, w=5.6)                                                       # the hat brim
    p.shape([(-130, -790), (-110, -940), (-40, -1010), (60, -1000), (120, -930), (130, -790)], BLACKC, w=5.4)    # crown
    p.shape([(-132, -800), (132, -800), (130, -840), (-130, -840)], GOWN, w=4.4)                                 # band
    for k in range(5):
        p.shape(ellipse(-96 + k * 48, -820, 15, 15, 8), PALE if k % 2 else LIGHT, w=2.6)
    p.shape(tube([(80, -860), (190, -1040), (260, -1150), (300, -1100)], [38, 62, 40, 6]), LIGHT, w=4.4)       # the jade plume
    for k in range(6):
        p.ink([(150 + k * 26, -1010 - k * 26), (200 + k * 26, -990 - k * 26)], w=2.4, color=LIGHT_D)
    p.sparkle(230, -1090, 16)
    return p.done()


def body(kind, seed):
    """'jules' = a stout white chef's jacket, a jade neckerchief, a blue apron splashed with green; 'waiter' = a slim black tailcoat, a white
    shirt front, a blue bow tie, a napkin over the arm; 'diner' = a wide ultramarine gown, a lace collar, pearls and a jade brooch.
    Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"jules": (SK_J, SK_J_D), "waiter": (SK_W, SK_W_D), "diner": (SK_D, SK_D_D)}[kind]
    p.shape([(-40, -30), (40, -30), (48, 50), (-48, 50)], sk[1], w=4)
    if kind == "jules":
        b = [(-44, 20), (-260, 70), (-370, 190), (-400, 700), (-400, 1000), (400, 1000), (400, 700), (370, 190), (260, 70), (44, 20)]
        col, col_d = PALE, PALE_D
    elif kind == "waiter":
        b = [(-40, 20), (-210, 70), (-270, 190), (-280, 700), (-300, 1000), (300, 1000), (280, 700), (270, 190), (210, 70), (40, 20)]
        col, col_d = BLACKC, BLACKC_D
    else:
        b = [(-40, 20), (-300, 80), (-410, 200), (-440, 700), (-460, 1000), (460, 1000), (440, 700), (410, 200), (300, 80), (40, 20)]
        col, col_d = GOWN, GOWN_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "jules":
        p.shape([(-60, 20), (60, 20), (36, 130), (0, 100), (-36, 130)], LIGHT, w=4)                          # jade neckerchief
        p.sparkle(-20, 40, 10)
        for x in (-60, 60):
            for y in (230, 340, 450):
                p.shape(ellipse(x, y, 13, 13, 10), BLUE_D, w=2.6)
        p.ink([(0, 130), (0, 700)], w=3.4, color=FINE)
        ap = [(-250, 520), (250, 520), (300, 1000), (-300, 1000)]
        p.shape(ap, BLUE_D, w=4.8)
        p.ink([(-250, 524), (-130, 70)], w=3.4)
        p.ink([(250, 524), (130, 70)], w=3.4)
        p.shape(box(-130, 640, 20, 760, 4), BLUE, w=3.6)                                                     # pocket
        p.dots([(-230, 560), (230, 560), (260, 980), (-260, 980)], n=26, r=(3, 6), color=LIGHT, alpha=230)   # green splashes
        p.dash_row([(-250, 540), (0, 546), (250, 540)], spacing=16, length=8, w=2, color=BLUE_L, angle=1.4, alpha=150)
    elif kind == "waiter":
        p.shape([(-110, 30), (110, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-70, 16), (70, 16), (60, 76), (-60, 76)], PALE, w=3.6)
        p.shape([(-60, 70), (-8, 90), (-60, 130)], BLUE, w=3.2)                                              # bow tie
        p.shape([(60, 70), (8, 90), (60, 130)], BLUE, w=3.2)
        p.shape(ellipse(0, 92, 12, 12, 8), BLUE_D, w=2.6)
        for y in (240, 380, 520):
            p.shape(ellipse(0, y, 11, 11, 10), INK, w=2)
        p.shape([(-210, 80), (-110, 40), (-120, 600), (-250, 620)], col_d, w=4.4)                            # lapels
        p.shape(box(-290, 560, -150, 780, 4), PALE, w=3.6)                                                   # napkin over the arm
        p.dash_row([(-282, 600), (-158, 604)], spacing=18, length=8, w=2, color=PALE_D, angle=1.4)
    else:
        p.shape([(-200, 30), (200, 30), (260, 190), (-260, 190)], PALE, w=4.4)                               # lace collar
        p.dots([(-230, 50), (230, 50), (250, 180), (-250, 180)], n=40, r=(2.4, 4), color=PALE_D, alpha=200)
        for k in range(11):                                                                                  # pearls
            a = k / 10
            p.shape(ellipse(-150 + a * 300, 200 + 70 * math.sin(a * math.pi), 11, 11, 8), PALE, w=2.4)
        p.shape(ellipse(0, 330, 28, 28, 12), LIGHT, w=3.6)                                                   # jade brooch
        p.sparkle(-10, 320, 12)
        p.dots([(-400, 300), (400, 300), (420, 900), (-420, 900)], n=50, r=(2.6, 4), color=BLUE_L, alpha=110)
        p.dash_row([(-420, 560), (0, 580), (420, 560)], spacing=18, length=9, w=2.4, color=BLUE_L, angle=1.4, alpha=130)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def pot(p, x, y, s=1.0, rope=True):
    if rope:
        p.ink([(x, 170), (x, y)], w=3.4)
    p.shape([(x - 60 * s, y), (x + 60 * s, y), (x + 72 * s, y + 96 * s), (x - 72 * s, y + 96 * s)], COPPER, w=4.4)
    p.fill([(x + 20 * s, y), (x + 70 * s, y), (x + 76 * s, y + 100 * s), (x + 6 * s, y + 100 * s)], COPPER_D, jitter=0.5, alpha=200)
    p.shape(ellipse(x, y, 62 * s, 12 * s, 14), COPPER_D, w=3.4)
    p.ink([(x + 62 * s, y + 20 * s), (x + 118 * s, y + 6 * s)], w=7, color=IRON)
    p.sparkle(x - 34 * s, y + 38 * s, 12 * s)


def kitchen(seed=301):
    """The Antoine's kitchen at night: tiled wall, a rack of copper pots, braids of garlic, a shelf of jars, a cast-iron range with a jade
    flame and an oven whose window glows, a hanging lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, TILE, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], TILE_D, clip="wall", jitter=1.0)
    for x in range(-480, 1600, 120):
        p.ink([(x, -100), (x + 2, 1560)], w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
    for y in range(-60, 1560, 120):
        p.ink([(-480, y), (1580, y + 2)], w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
    p.dots([(-480, -100), (1580, -100), (1580, 1400), (-480, 1400)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    p.ink([(-300, 170), (1300, 178)], w=9)                                                                    # the rack and its pots
    for i, (x, y, s) in enumerate(((-200, 250, 1.0), (-20, 250, 0.8), (150, 250, 1.1), (360, 250, 0.9), (560, 250, 1.0),
                                   (760, 250, 0.8), (960, 250, 1.0))):
        p.reseed(seed + i)
        pot(p, x, y, s)
    for gx in (1060, 1180):                                                                                    # garlic braids
        p.ink([(gx, 170), (gx, 560)], w=5, color=WOOD)
        for k in range(6):
            p.shape(ellipse(gx + (k % 2) * 12 - 6, 230 + k * 58, 30, 34, 12), PALE, w=3)
            p.ink([(gx - 8, 214 + k * 58), (gx + 4, 250 + k * 58)], w=2, color=FINE, alpha=190)
    p.shape([(-460, 560), (700, 560), (700, 596), (-460, 596)], WOOD, w=4.6)                                  # the shelf of jars
    x = -440
    while x < 660:
        p.reseed(int(x) + 1000 + seed)
        h = 100 + (x * 7 % 60)
        w = 70 + (x * 3 % 24)
        p.shape([(x, 560 - h), (x + w, 560 - h), (x + w + 4, 560), (x - 4, 560)], PALE_D, w=3)
        p.fill([(x, 560 - h - 20), (x + w, 560 - h - 20), (x + w, 560 - h), (x, 560 - h)], LIGHT if int(x) % 3 == 0 else BLUE, jitter=0.3)
        p.fill([(x + 8, 560 - h * 0.6), (x + w - 8, 560 - h * 0.6), (x + w - 8, 556), (x + 8, 556)], LIGHT_D, jitter=0.3, alpha=120)
        x += w + 26
    p.shape([(740, -140), (940, -140), (900, 700), (780, 700)], IRON_D, w=5)                                  # flue
    rng = [(700, 720), (1560, 720), (1580, 1450), (680, 1450)]
    p.shape(rng, IRON, w=6)
    p.shape([(680, 690), (1580, 690), (1580, 740), (680, 740)], IRON_D, w=5)                                  # top plate
    p.shape(box(800, 960, 1480, 1380, 14), IRON_D, w=5.6)                                                     # the oven
    p.shape(box(840, 1000, 1440, 1340, 10), LIGHT_D, w=4.4)
    p.fill(ellipse(1140, 1170, 240, 130, 24), LIGHT, jitter=0, alpha=210)
    p.fill(ellipse(1140, 1170, 120, 66, 20), GLOW, jitter=0, alpha=230)
    p.ink([(820, 940), (1460, 940)], w=9, color=GOLD)
    p.sparkle(860, 930, 16)
    for fx in (780, 1010, 1240):                                                                               # jade flames
        p.shape([(fx - 40, 690), (fx - 20, 640), (fx - 4, 600), (fx + 8, 640), (fx + 30, 570), (fx + 44, 690)], LIGHT, w=3.4)
        p.fill([(fx - 14, 690), (fx, 640), (fx + 22, 690)], GLOW, jitter=0.3)
    p.reseed(seed + 9)
    p.fill(ellipse(300, 640, 420, 320, 30), LIGHT, jitter=0, alpha=22)
    p.ink([(300, -120), (300, 380)], w=4)
    p.shape([(240, 380), (360, 380), (390, 450), (210, 450)], IRON, w=4.4)
    p.shape(ellipse(300, 466, 34, 28, 14), GLOW, w=3)
    p.sparkle(290, 458, 18)
    return p.done()


def dining(seed=961):
    """Antoine's dining room at night, packed: dark wall, three tall arched windows with iron balconies and jade street lamps, a jade
    chandelier, rows of round tables with candles and silhouettes of seated guests."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1a1f4a"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#10143a"), clip="wall", jitter=1.0)
    p.dots([(-500, -100), (1600, -100), (1600, 1000), (-500, 1000)], n=140, r=(2.2, 4.0), color=BLUE_L, alpha=70)
    p.shape([(-480, 760), (1580, 760), (1580, 800), (-480, 800)], WOOD, w=5)
    for x0 in (-120, 400, 920):
        x, y, w, h = x0, 140, 300, 640
        p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
                 (x + w, y + h)], SKY, w=5.4)
        p.fill(ellipse(x + w * 0.78, y + 220, 50, 50, 20), LIGHT, jitter=0, alpha=60)
        p.shape(ellipse(x + w * 0.78, y + 220, 14, 18, 10), GLOW, w=2.4)                                       # the street lamp outside
        p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4.4)
        p.ink([(x + 4, y + h * 0.5), (x + w - 4, y + h * 0.5)], w=4.4)
        for k in range(8):
            p.ink([(x + k * 38, y + h), (x + k * 38 + 19, y + h - 60), (x + k * 38 + 38, y + h)], w=4, color=IRON)
        p.shape(box(x - 20, y + h - 4, x + w + 20, y + h + 20, 4), IRON, w=4)
    p.ink([(450, -120), (450, 70)], w=5)                                                                       # the chandelier
    p.shape([(300, 70), (600, 70), (560, 150), (340, 150)], GOLD_D, w=5)
    for k in range(5):
        cx = 330 + k * 60
        p.shape(ellipse(cx, 160, 14, 20, 8), GLOW, w=2.4)
        p.fill(ellipse(cx, 160, 50, 60, 14), LIGHT, jitter=0, alpha=34)
    p.sparkle(430, 90, 20)
    for tx, ty, s in ((-60, 1020, 1.0), (500, 1040, 1.1), (1080, 1020, 1.0), (240, 920, 0.7), (800, 930, 0.7)):
        p.reseed(seed + 1000 + int(tx))
        for gx in (-130, 130):                                                                                  # seated silhouettes
            p.shape(ellipse(tx + gx * s, ty - 190 * s, 46 * s, 54 * s, 14), IRON_D, w=3.6)
            p.shape([(tx + gx * s - 90 * s, ty - 110 * s), (tx + gx * s + 90 * s, ty - 110 * s), (tx + gx * s + 110 * s, ty + 40 * s),
                     (tx + gx * s - 110 * s, ty + 40 * s)], IRON, w=4)
        p.shape(ellipse(tx, ty, 190 * s, 40 * s, 24), CLOTH, w=4.4)
        p.fill([(tx - 190 * s, ty), (tx + 190 * s, ty), (tx + 150 * s, ty + 210 * s), (tx - 150 * s, ty + 210 * s)], CLOTH_D, jitter=0.6)
        p.shape(ellipse(tx, ty - 6 * s, 10 * s, 14 * s, 8), GLOW, w=2)
        p.fill(ellipse(tx, ty - 8 * s, 70 * s, 60 * s, 16), LIGHT, jitter=0, alpha=40)
    return p.done()


def table_front(seed=981, cloth=True):
    """A white-clothed table in front: plates, a bread roll, a candle, a glass."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, CLOTH, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], CLOTH_D, clip="c", jitter=0.8)
    for i, x in enumerate(range(-120, 1240, 200)):
        p.reseed(seed + i)
        p.ink([(x, 90), (x + 30, 640)], w=3, color=CLOTH_D, taper=(0.1, 0.1))
    p.outline(top, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#f4f1ea"), w=5)
    for px in (140, 700, 1020):
        p.shape(ellipse(px, 40, 130, 20, 20), PALE, w=4)
        p.shape(ellipse(px, 36, 80, 11, 16), CLOTH_D, w=2.6)
    p.shape(ellipse(400, 30, 40, 24, 10), COPPER, w=3.2)
    p.shape([(850, -90), (884, -90), (884, 36), (850, 36)], PALE, w=3.4)                                        # the candle
    p.shape([(858, -150), (876, -150), (886, -92), (848, -92)], LIGHT, w=2.8)
    p.fill(ellipse(867, -100, 120, 140, 20), LIGHT, jitter=0, alpha=44)
    p.sparkle(860, -124, 14)
    return p.done()


def dock_back(seed=321):
    """The New Orleans quay at night: a big moon, warehouses with jade windows, a dark river with moon ticks, mooring posts."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    sky = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.fill(sky, SKY, jitter=0, smooth=False)
    p.dots([(-500, -100), (1600, -100), (1600, 700), (-500, 700)], n=70, r=(1.4, 3.0), color=PALE, alpha=190)
    p.shape(ellipse(820, 330, 110, 110, 30), PALE, w=4)
    p.fill(ellipse(790, 300, 40, 36, 12), PALE_D, jitter=0.8, alpha=120)
    p.fill(ellipse(820, 330, 330, 330, 30), PALE, jitter=0, alpha=14)
    for i, (x0, w, h) in enumerate(((-480, 380, 460), (-60, 300, 380), (1020, 380, 520))):                    # warehouses
        p.reseed(seed + i)
        p.shape([(x0, 900 - h), (x0 + w, 900 - h - 60), (x0 + w, 900), (x0, 900)], WALL, w=5)
        p.fill([(x0 + w * 0.5, 840 - h), (x0 + w, 840 - h), (x0 + w, 900), (x0 + w * 0.4, 900)], WALL_D, jitter=0.6)
        for r in range(3):
            for c in range(3):
                wx, wy = x0 + 40 + c * (w - 80) / 3, 900 - h + 50 + r * 110
                p.shape(box(wx, wy, wx + 56, wy + 70, 4), LIGHT if (r + c) % 2 else IRON_D, w=3)
    p.shape([(-500, 900), (1600, 900), (1600, 1580), (-500, 1580)], BLUE_D, w=0.1, line=False)
    p.fill([(-500, 900), (1600, 900), (1600, 1580), (-500, 1580)], hexrgb("#101a5e"), jitter=0, smooth=False)
    for k in range(18):
        y = 940 + k * 34
        p.ink([(-480 + (k * 211) % 700, y), (-200 + (k * 211) % 700, y + 2)], w=3.2, color=BLUE_L, alpha=110)
        p.ink([(700 + (k * 97) % 400, y), (960 + (k * 97) % 400, y + 2)], w=3.2, color=BLUE_L, alpha=110)
    for k in range(9):
        p.ink([(760 + (k % 3) * 40, 1000 + k * 40), (900 + (k % 3) * 20, 1004 + k * 40)], w=8, color=PALE, alpha=110)
    return p.done()


def quay(seed=331):
    """The planked quay in front: boards, bollards, a jade lantern post."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("q", top, jitter=0.3)
    p.fill(top, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="q", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=20, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(top, w=5.5)
    for bx in (60, 980):
        p.shape([(bx - 36, -60), (bx + 36, -60), (bx + 50, 70), (bx - 50, 70)], IRON, w=4.6)
        p.shape(ellipse(bx, -60, 50, 14, 14), IRON_D, w=4)
    p.ink([(500, 60), (500, -400)], w=9, color=IRON)
    p.shape([(450, -400), (550, -400), (570, -330), (430, -330)], IRON, w=4.4)
    p.shape(ellipse(500, -314, 34, 28, 14), GLOW, w=3)
    p.fill(ellipse(500, -314, 150, 150, 20), LIGHT, jitter=0, alpha=40)
    p.sparkle(490, -322, 16)
    return p.done()


def ship(seed=341):
    """A steamer leaving: hull, two decks of jade portholes, one funnel and a smoke trail."""
    p = Part(1300, 700, 650, 520, seed=seed)
    p.shape([(-560, 0), (560, -20), (480, 220), (-470, 220)], IRON_D, w=6)
    p.fill([(100, -10), (560, -20), (480, 220), (60, 220)], WALL_D, jitter=0.8, alpha=200)
    p.shape(box(-380, -170, 340, -10, 6), STONE, w=5.4)
    p.shape(box(-250, -290, 200, -170, 6), STONE, w=5.4)
    p.shape([(-120, -520), (-30, -520), (-10, -290), (-140, -290)], IRON, w=5.4)
    p.shape([(-124, -540), (-26, -540), (-26, -500), (-124, -500)], BLUE, w=4)
    for x in range(-340, 320, 70):
        p.shape(ellipse(x, -90, 18, 18, 10), LIGHT, w=3)
    for x in range(-210, 180, 70):
        p.shape(ellipse(x, -230, 16, 16, 10), LIGHT, w=3)
    p.sparkle(-330, -94, 14)
    p.dash_row([(-540, 100), (500, 90)], spacing=24, length=10, w=2, color=BLUE_L, angle=1.5, alpha=140)
    return p.done()


def smoke(seed=351):
    p = Part(500, 400, 250, 200, seed=seed)
    for k, (x, y, r) in enumerate(((-120, 40, 70), (-30, 0, 90), (60, -20, 100), (150, 20, 70))):
        p.shape(ellipse(x, y, r, r * 0.8, 18), PALE_D, w=3.4)
    return p.done()


def gulf_back(seed=371):
    """The Gulf at night: a low moon, a long moon-road on dark water, a far shore with a jade light."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    p.dots([(-500, -100), (1600, -100), (1600, 800), (-500, 800)], n=90, r=(1.4, 3.0), color=PALE, alpha=190)
    p.shape(ellipse(540, 560, 150, 150, 30), PALE, w=4)
    p.fill(ellipse(510, 530, 50, 44, 12), PALE_D, jitter=0.8, alpha=120)
    p.fill(ellipse(540, 560, 420, 420, 30), PALE, jitter=0, alpha=14)
    p.fill([(-500, 860), (1600, 860), (1600, 1580), (-500, 1580)], hexrgb("#101a5e"), jitter=0, smooth=False)
    p.shape([(-500, 820), (-100, 780), (300, 820), (700, 790), (1100, 830), (1600, 800), (1600, 870), (-500, 870)], WALL_D, w=4.4)
    p.shape(ellipse(900, 800, 12, 12, 8), GLOW, w=2)
    p.fill(ellipse(900, 800, 70, 60, 14), LIGHT, jitter=0, alpha=60)
    for k in range(16):
        y = 900 + k * 32
        w = 200 - k * 6
        p.ink([(540 - w / 2 + (k % 3) * 20, y), (540 + w / 2 - (k % 2) * 20, y + 2)], w=6, color=PALE, alpha=130, taper=(0.3, 0.3))
        p.ink([(-480 + (k * 233) % 700, y + 14), (-240 + (k * 233) % 700, y + 16)], w=3, color=BLUE_L, alpha=100)
        p.ink([(900 + (k * 131) % 500, y + 8), (1100 + (k * 131) % 500, y + 10)], w=3, color=BLUE_L, alpha=100)
    return p.done()


def lugger(seed=381):
    """An oyster boat: a low hull, one mast, a jade lantern, baskets heaped with oysters."""
    p = Part(1100, 800, 550, 560, seed=seed)
    p.shape([(-460, 0), (460, -30), (360, 160), (-340, 160)], WOOD, w=6)
    p.fill([(60, -20), (460, -30), (360, 160), (30, 160)], WOOD_D, jitter=0.8, alpha=220)
    p.ink([(-60, -20), (-60, -520)], w=12, color=WOOD)
    p.shape([(-52, -500), (260, -120), (-52, -120)], PALE_D, w=5)
    p.dash_row([(-40, -300), (150, -140)], spacing=18, length=8, w=2, color=FINE, angle=1.4)
    p.ink([(-60, -520), (-60, -580)], w=5)
    p.shape([(-420, -20), (-300, -20), (-290, 40), (-430, 40)], IRON, w=4)
    for k in range(7):
        p.shape(ellipse(-420 + k * 18, -34 - (k % 3) * 8, 30, 20, 10, rot=0.3 * k), SHELL, w=3)
    p.ink([(300, -20), (300, -140)], w=5)
    p.shape(ellipse(300, -152, 24, 22, 12), GLOW, w=3)
    p.fill(ellipse(300, -152, 100, 90, 16), LIGHT, jitter=0, alpha=60)
    p.sparkle(292, -160, 14)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def crate(seed=1101):
    """The empty shipping crate from France: slats, rope handles, a blue-and-white stencil, loose straw, nothing inside."""
    p = Part(620, 480, 310, 250, seed=seed)
    p.shape([(-260, -60), (-190, -140), (190, -140), (260, -60)], WOOD_D, w=4.6)                              # the dark inside
    for k in range(9):
        p.ink([(-200 + k * 46, -128), (-190 + k * 44, -70)], w=5, color=hexrgb("#d9b25a"))                    # straw
    p.shape(box(-260, -70, 260, 200, 8), WOOD, w=6)
    for y in (-10, 60, 130):
        p.ink([(-250, y), (250, y + 2)], w=4, taper=(0.02, 0.02))
    p.fill([(60, -70), (270, -70), (270, 210), (10, 210)], WOOD_D, jitter=0.6, alpha=150)
    p.shape(box(-180, 0, 40, 100, 4), PALE, w=3.6)                                                           # stencil plate
    p.fill([(-176, 4), (-110, 4), (-110, 96), (-176, 96)], BLUE, jitter=0.2)
    p.dash_row([(-100, 30), (30, 30)], spacing=14, length=8, w=3.4, color=BLUE_D, angle=1.5)
    p.dash_row([(-100, 66), (10, 66)], spacing=14, length=8, w=3.4, color=BLUE_D, angle=1.5)
    for sx in (-1, 1):
        p.ink([(sx * 250, -20), (sx * 300, 10), (sx * 250, 50)], w=8, color=hexrgb("#c9a86a"))
    for q in range(5):
        p.dots([(-250 + q * 100, 140), (-180 + q * 100, 140), (-180 + q * 100, 190), (-250 + q * 100, 190)], n=2, r=(2, 3), color=IRON_D)
    p.sparkle(-230, -40, 12)
    return p.done()


def snail(seed=1111):
    """One lone snail: a striped shell, a pale body, two eyestalks."""
    p = Part(300, 240, 150, 130, seed=seed)
    p.shape([(-120, 60), (110, 60), (130, 30), (150, -10), (140, -40), (118, -20), (100, 10), (-100, 20)], PALE_D, w=4.4)
    p.ink([(130, -20), (150, -76)], w=3.4)
    p.ink([(150, -10), (176, -66)], w=3.4)
    p.shape(ellipse(150, -78, 8, 8, 8), INK, w=2)
    p.shape(ellipse(177, -68, 8, 8, 8), INK, w=2)
    p.shape(ellipse(-20, -20, 80, 76, 26), COPPER, w=5)
    p.shape(ellipse(-20, -20, 52, 50, 20), COPPER_D, w=3.4)
    p.ink([(-20, -20), (-8, -30), (0, -14), (-14, -2), (-36, -12), (-30, -44), (4, -50), (30, -20)], w=3.6)
    p.sparkle(-52, -52, 14)
    return p.done()


def pan(green: float, seed=1121):
    """A copper saucepan from above: butter (0) or green sauce (1) in it, a wooden handle."""
    p = Part(760, 520, 380, 260, seed=seed)
    p.shape(ellipse(0, 20, 290, 200, 36), COPPER, w=6)
    p.fill(ellipse(0, 12, 250, 164, 32), COPPER_D, jitter=0.5)
    p.shape(tube([(260, 20), (520, 10)], [60, 50]), WOOD, w=5)
    p.dots([(260, 0), (500, 0), (500, 30), (260, 30)], n=6, r=(2, 3), color=WOOD_D)
    col = BUTTER if green < 0.5 else LIGHT
    col_d = BUTTER_D if green < 0.5 else LIGHT_D
    p.shape(ellipse(0, 14, 232, 148, 32), col, w=4.4)
    p.fill(ellipse(-60, 30, 120, 70, 20), col_d, jitter=0.6, alpha=170)
    for k in range(7):
        a = k * 0.9
        p.ink([(-150 + 40 * k, -40 + 20 * math.sin(a)), (-100 + 40 * k, -30 + 24 * math.cos(a))], w=4, color=col_d, taper=(0.3, 0.3))
    p.sparkle(-120, -60, 16)
    if green > 0.5:
        p.fill(ellipse(0, 14, 150, 90, 24), GLOW, jitter=0.6, alpha=70)
    return p.done()


def garlic(seed=1131):
    p = Part(420, 320, 210, 170, seed=seed)
    for k, (x, y, r) in enumerate(((-90, 20, 62), (30, 40, 70), (130, 10, 54))):
        p.shape([(x - r, y + r * 0.5), (x - r * 0.7, y - r * 0.5), (x, y - r * 1.5), (x + r * 0.7, y - r * 0.5), (x + r, y + r * 0.5), (x, y + r)], PALE, w=4.2)
        p.fill([(x + r * 0.2, y - r), (x + r, y - r * 0.2), (x + r, y + r * 0.5), (x, y + r)], PALE_D, jitter=0.6, alpha=190)
        p.ink([(x, y - r * 1.4), (x - 4, y + r * 0.9)], w=2.6, color=FINE)
        p.ink([(x - r * 0.4, y - r * 0.5), (x - r * 0.45, y + r * 0.7)], w=2.4, color=FINE)
    p.sparkle(-120, -20, 14)
    return p.done()


def oyster_pile(seed=1141):
    """A heap of grey, ridged oysters from the Gulf, two open."""
    p = Part(760, 460, 380, 250, seed=seed)
    spots = ((-200, 80, 0.2), (-60, 100, -0.1), (90, 90, 0.15), (220, 70, -0.2), (-130, -10, -0.15), (20, -10, 0.2), (160, -20, -0.1),
             (-50, -100, 0.1), (90, -110, -0.25))
    for k, (x, y, r) in enumerate(spots):
        p.reseed(seed + k)
        p.shape(ellipse(x, y, 112, 74, 20, rot=r), SHELL, w=4.6)
        p.fill(ellipse(x + 18, y + 10, 80, 44, 16, rot=r), SHELL_D, jitter=0.8, alpha=200)
        for q in range(3):
            p.ink([(x - 80 + q * 20, y - 20 + q * 22), (x + 60 - q * 12, y - 30 + q * 26)], w=2.8, color=FINE, alpha=190)
        if k in (1, 5):
            p.shape(ellipse(x, y - 8, 76, 42, 18, rot=r), PALE, w=3.4)
            p.shape(ellipse(x, y - 8, 46, 22, 14, rot=r), hexrgb("#d9d4ea"), w=2.4)
            p.sparkle(x - 24, y - 20, 11)
    return p.done()


def tray(baked: bool, seed=1151):
    """A baking tray of six half-shell oysters: bare (pale meat) or baked under a bright green crust."""
    p = Part(900, 520, 450, 280, seed=seed)
    p.shape(ellipse(0, 20, 400, 200, 36), IRON, w=6)
    p.fill(ellipse(20, 40, 340, 150, 30), IRON_D, jitter=0.6, alpha=200)
    pos = ((-220, -20), (0, -50), (220, -20), (-220, 100), (0, 120), (220, 100))
    for k, (x, y) in enumerate(pos):
        p.reseed(seed + k)
        p.shape(ellipse(x, y, 108, 62, 20, rot=0.1 * (k % 3 - 1)), SHELL, w=4.4)
        p.shape(ellipse(x, y - 4, 86, 46, 18, rot=0.1 * (k % 3 - 1)), LIGHT if baked else PALE, w=3.4)
        if baked:
            p.fill(ellipse(x + 14, y + 6, 48, 22, 14), LIGHT_D, jitter=0.6, alpha=190)
            p.dots(ellipse(x, y - 6, 70, 34, 10), n=7, r=(2.6, 4.2), color=GLOW, alpha=230)
            p.sparkle(x - 36, y - 18, 11)
        else:
            p.fill(ellipse(x + 8, y + 2, 50, 24, 14), hexrgb("#d9d4ea"), jitter=0.6, alpha=220)
    return p.done()


def steam(seed=1161):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), GLOW, jitter=0, alpha=120)
    return p.done().blurred(14)


def portrait(seed=1171):
    """A framed oil portrait of an old, bald, white-moustached man in a high collar (John D. Rockefeller, d. 1937): a gilded frame, a
    jade lamp glint. Painted, not photographed."""
    p = Part(560, 720, 280, 360, seed=seed)
    p.shape(box(-240, -320, 240, 320, 14), GOLD, w=7)
    p.shape(box(-200, -280, 200, 280, 8), hexrgb("#1c2244"), w=5)
    p.dots([(-232, -312), (232, -312), (232, -290), (-232, -290)], n=10, r=(2, 3), color=GOLD_D)
    p.shape([(-190, 280), (-150, 100), (-60, 60), (60, 60), (150, 100), (190, 280)], BLACKC, w=5)             # coat
    p.shape([(-50, 60), (50, 60), (36, 130), (0, 108), (-36, 130)], PALE, w=3.6)
    p.shape([(-90, -200), (-100, -80), (-70, 30), (0, 70), (70, 30), (100, -80), (90, -200), (40, -250), (-40, -250)], SK_W, w=5)
    p.fill([(30, -240), (100, -200), (96, -80), (70, 30), (10, 60)], SK_W_D, jitter=0.8, alpha=200)
    for sx in (-1, 1):
        p.ink([(sx * 70, -92), (sx * 40, -100)], w=6)
        p.shape(ellipse(sx * 44, -76, 14, 8, 10), LILAC, w=2.4)
        p.fill(ellipse(sx * 44, -76, 4, 4, 6), INK, jitter=0)
    p.shape([(-70, -10), (0, -20), (70, -10), (84, 30), (40, 14), (0, 18), (-40, 14), (-84, 30)], PALE, w=3.6)  # the white moustache
    p.ink([(-18, 44), (0, 50), (22, 44)], w=3.4)
    p.shape(box(-70, -270, 70, -230, 4), SK_W, w=3)
    p.sparkle(-200, -290, 20)
    return p.done()


def recipe_book(seed=1181):
    """The secret recipe: a thick ultramarine leather book, gilt corners, a heavy brass padlock on a clasp, jade glint."""
    p = Part(700, 560, 350, 290, seed=seed)
    p.shape(box(-300, -220, 300, 220, 12), BLUE_D, w=7)
    p.shape(box(-300, 200, 300, 250, 6), PALE, w=5)                                                           # page edges
    for k in range(6):
        p.ink([(-290, 208 + k * 7), (290, 208 + k * 7)], w=2, color=FINE, alpha=180)
    p.fill([(100, -220), (310, -220), (310, 230), (60, 230)], BLUE_D, jitter=0.6, alpha=170)
    p.shape(box(-260, -180, 260, 180, 8), BLUE, w=4.4)
    p.dash_row([(-230, -150), (230, -150), (230, 150), (-230, 150), (-230, -150)], spacing=16, length=8, w=2.4, color=GOLD, angle=1.4)
    p.shape(ellipse(0, -30, 70, 70, 20), GOLD, w=4.4)                                                         # medallion
    p.shape(ellipse(0, -30, 44, 44, 16), LIGHT, w=3.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.shape([(sx * 300, sy * 220), (sx * 220, sy * 220), (sx * 300, sy * 140)], GOLD, w=3.4)
    p.ink([(-300, 40), (300, 40)], w=26, color=IRON_D)                                                         # strap
    p.shape(box(-60, 20, 60, 160, 12), GOLD, w=5.4)                                                           # padlock
    p.ink([(-34, 30), (-34, -30), (0, -56), (34, -30), (34, 30)], w=14, color=PALE_D)
    p.shape(ellipse(0, 88, 14, 14, 10), IRON_D, w=3)
    p.sparkle(-30, 54, 18)
    return p.done()


def prep_table(seed=391):
    p = Part(1500, 700, 250, 60, seed=seed)
    box_ = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box_, jitter=0.3)
    p.fill(box_, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=20, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(box_, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], COPPER, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    p.sparkle(120, 44, 16)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {
            "jules": {e: jules_head(e) for e in EXPRS},
            "waiter": {e: waiter_head(e) for e in EXPRS},
            "diner": {e: diner_head(e) for e in EXPRS},
        },
        "b": {k: body(k, 231 + i) for i, k in enumerate(("jules", "waiter", "diner"))},
        "a": {
            "jules": arm(PALE, PALE_D, (SK_J, SK_J_D), seed=541, cuff=True),
            "waiter": arm(BLACKC, BLACKC_D, (SK_W, SK_W_D), seed=551, cuff=True),
            "diner": arm(GOWN, GOWN_D, (SK_D, SK_D_D), seed=561),
        },
        "kitchen": kitchen(), "dining": dining(), "tfront": table_front(), "ptable": prep_table(),
        "dock": dock_back(), "quay": quay(), "ship": ship(), "smoke": smoke(), "gulf": gulf_back(), "lugger": lugger(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "crate": crate(), "snail": snail(), "pan0": pan(0), "pan1": pan(1), "garlic": garlic(), "oysters": oyster_pile(),
        "tray0": tray(False), "tray1": tray(True), "steam": steam(), "portrait": portrait(), "book": recipe_book(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("kitchen", "dining", "dock", "gulf"):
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


def kitchen_set(P, t, blurred=False):
    return [Draw(P["kitchen_b"] if blurred else P["kitchen"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 560), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2))]


def dining_set(P, t, blurred=False):
    return [Draw(P["dining_b"] if blurred else P["dining"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(450, 300), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.0))]


def dock_set(P, t, blurred=False):
    return [Draw(P["dock_b"] if blurred else P["dock"], T(0, 0), depth=0.55), Draw(P["quay"], T(0, 1300), depth=0.85)]


def gulf_set(P, t, blurred=False):
    return [Draw(P["gulf_b"] if blurred else P["gulf"], T(0, 0), depth=0.55)]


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
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 11 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    def s_hook(t, k):            # frame 0: Jules holds out a tray of steaming green oysters beside the empty FRANCE crate; the waiter gapes
        return kitchen_set(P, t) + person(P, "waiter", t, "shock", at=(920, 1000), scale=0.55, flip=True, blinkable=False) + person(
            P, "jules", t, "smug", at=(300, 900), scale=0.75, arm_pose=0.78 + 0.03 * math.sin(t * 3), lean=-1) + [
            Draw(P["tray1"], T(740, 1010 + 6 * math.sin(t * 2.4)) @ Rot(-3) @ S(0.5), depth=1.05)] + steam_on(P, t, 740, 940, 4, 0.8) + [
            Draw(P["ptable"], T(200, 1330)), Draw(P["crate"], T(250, 1340) @ Rot(-3) @ S(0.82), depth=1.1),
            Draw(P["snail"], T(160, 1190) @ S(0.5) @ Rot(-4), depth=1.1)]

    def s_snail(t, k):           # one lone snail crawls across the bottom of the empty crate
        return stage_set(P, t) + [Draw(P["crate"], T(540, 1000) @ Rot(-4) @ S(1.55)),
                                  Draw(P["snail"], T(300 + 380 * ease(k), 820 + 10 * math.sin(t * 6)) @ S(0.95) @ Rot(-4), depth=1.1)]

    def s_dock(t, k):            # the quay at night: the steamer slides away, taking the snails with it
        return dock_set(P, t) + [Draw(P["ship"], T(780 + 330 * ease(k), 930), depth=0.6, alpha=1 - 0.3 * k)] + [
            Draw(P["smoke"], T(640 + 330 * ease(k) + i * 90, 560 - i * 70 - 60 * k) @ S(0.8 + 0.2 * i), depth=0.62, alpha=0.5 - 0.12 * i)
            for i in range(3)]

    def s_crate_empty(t, k):     # the crate drops onto the stage, empty
        a = spring(k * 2.6)
        return stage_set(P, t) + [Draw(P["crate"], T(540, 1010 - 680 * (1 - min(1, a))) @ Rot(-6 * (1 - a) + 2) @ S(1.6)),
                                  Draw(P["pool_light"], T(540, 1250), depth=0.6, alpha=0.2)]

    def s_dining_wide(t, k):     # the full dining room; the waiter hurries across, a plumed guest waves a hand
        x = 160 + 620 * ease(k)
        return dining_set(P, t) + person(P, "waiter", t, "neutral", at=(x, 1010), scale=0.62, lean=2 * math.sin(t * 5)) + [
            Draw(P["tfront"], T(250, 1380), depth=0.95)]

    def s_kitchen_wide(t, k):    # Jules at the range, back to us
        return kitchen_set(P, t) + person(P, "jules", t, "neutral", at=(480, 880), scale=0.82, arm_pose=0.15 + 0.1 * math.sin(t * 2.5)) + [
            Draw(P["ptable"], T(200, 1300)), Draw(P["pan0"], T(760, 1250) @ S(0.55), depth=1.1)]

    def s_jules_close(t, k):
        return kitchen_set(P, t, blurred=True) + person(P, "jules", t, "neutral", at=(540, 790), chin=2 * k, lean=-1 + 2 * k)

    def s_waiter_talk(t, k):
        expr = "joy" if talking(t, 3) else "neutral"
        return kitchen_set(P, t, blurred=True) + person(P, "waiter", t, expr, at=(540, 800), blinkable=False, lean=-2 + 3 * k)

    def s_diner_demand(t, k):    # the plumed guest wants her snails
        return dining_set(P, t, blurred=True) + person(P, "diner", t, "anger" if k > 0.2 else "neutral", at=(540, 800),
                                                       pop=pulse(max(0, k - 0.2) * 2.4, 0.04), blinkable=False)

    def s_jules_think(t, k):     # eyes scan: shock-lite pop, then a lightbulb of jade
        return kitchen_set(P, t, blurred=True) + person(P, "jules", t, "smug" if k > 0.6 else "neutral", at=(540, 790),
                                                         pop=pulse(max(0, k - 0.6) * 2.2, 0.05), lean=1 - 2 * k, blinkable=False)

    def s_pantry(t, k):          # Jules turns his head along the shelves, the waiter fretting beside him
        return kitchen_set(P, t) + person(P, "waiter", t, "shock" if k > 0.4 else "neutral", at=(820, 940), scale=0.7, flip=True,
                                          blinkable=False) + person(P, "jules", t, "smug" if k > 0.55 else "neutral", at=(330, 880),
                                                                    scale=0.88, arm_pose=0.35 * ease(k)) + [Draw(P["ptable"], T(200, 1330))]

    def s_oysters(t, k):
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["oysters"], T(540, 1000 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.4)) @ S(1.25 + 0.1 * k))]

    def s_gulf(t, k):            # the Gulf at night, an oyster boat riding the swell
        return gulf_set(P, t) + [Draw(P["lugger"], T(560 + 40 * k, 1060 + 18 * math.sin(t * 1.8)) @ Rot(2 * math.sin(t * 1.6)) @ S(1.0), depth=0.8)]

    def s_butter(t, k):          # garlic and butter melt in the pan
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["pan0"], T(540, 1000) @ Rot(-3 + 2 * math.sin(t * 2)) @ S(1.5)),
                                  Draw(P["garlic"], T(840 - 70 * (1 - a) + 20, 480 - 400 * (1 - a)) @ Rot(-20 + 12 * a) @ S(0.8), depth=1.1)]

    def s_green(t, k):           # the butter turns bright green
        g = ease(min(1, max(0, k - 0.15) * 1.8))
        return stage_set(P, t, "pool_light") + [Draw(P["pan0"], T(540, 1000) @ S(1.5 + 0.1 * k)),
                                                Draw(P["pan1"], T(540, 1000) @ S(1.5 + 0.1 * k), alpha=g)] + steam_on(P, t, 540, 900, 3, 1.2)

    def s_oven(t, k):            # the tray slides into the oven; the jade window glows
        x = 420 + 330 * ease(min(1, k * 1.5))
        return kitchen_set(P, t) + person(P, "jules", t, "smug", at=(250, 860), scale=0.85, arm_pose=0.78) + [
            Draw(P["tray1"], T(x + 270, 1000 + 4 * math.sin(t * 3)) @ S(0.45), depth=1.05), Draw(P["ptable"], T(200, 1330))]

    def s_jules_smug(t, k):
        return kitchen_set(P, t, blurred=True) + person(P, "jules", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                        blinkable=False)

    def s_portrait(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["portrait"], T(540, 940 + (1 - a) * 800) @ Rot(-3 + 3 * a + 1.5 * math.sin(t * 1.4)) @ S(1.5 + 0.1 * k))]

    def s_jules_joy(t, k):
        return kitchen_set(P, t, blurred=True) + person(P, "jules", t, "joy", at=(540, 790), pop=pulse(k * 2.4, 0.06), blinkable=False,
                                                       arm_pose=0.6 * spring(k * 2.0)) + [
            Draw(P["tray1"], T(780, 1060) @ S(0.45), depth=1.05, alpha=min(1, k * 4))]

    def s_tray_spot(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["tray1"], T(540, 1000 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.3)) @ S(1.15 + 0.1 * k))] + steam_on(
            P, t, 540, 860, 5, 1.3)

    def s_diner_taste(t, k):
        return dining_set(P, t, blurred=True) + person(P, "diner", t, "shock" if k < 0.3 else "joy", at=(540, 800), pop=pulse(k * 2.2, 0.06),
                                                       blinkable=False)

    def s_book(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["book"], T(540, 1000 + (1 - a) * 700) @ Rot(-3 + 2 * a + math.sin(t * 1.5)) @ S(1.35 + 0.1 * k))]

    def s_serve(t, k):           # Jules and the waiter carry trays into the dining room
        return dining_set(P, t) + person(P, "diner", t, "joy", at=(260, 960), scale=0.62, blinkable=False) + person(
            P, "jules", t, "smug", at=(760, 900), scale=0.8, flip=True, arm_pose=0.78) + [
            Draw(P["tray1"], T(430 + 60 * k, 1040) @ S(0.42), depth=1.05), Draw(P["tfront"], T(250, 1380), depth=0.95)]

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["tray1"], T(540, 1180 + (1 - a) * 700) @ S(0.55) @ Rot(-2))]

    wide, mid, close = (540, 1000, 0.95, 0), (560, 820, 1.4, 0.5), (560, 500, 1.7, -1)
    t = [L[i][0] for i in range(12)]
    return [
        (0.0, 2.4, s_hook, (540, 1020, 1.0, 0), (540, 1000, 1.08, 0), "kitchen"),
        (2.4, t[1], s_snail, (540, 960, 1.1, -1), (540, 940, 1.25, 1), "stage"),
        (t[1], 6.2, s_dock, (560, 1040, 0.92, 0), (600, 1000, 1.02, 0), "dock"),
        (6.2, 8.2, s_crate_empty, (540, 980, 1.0, 1), (540, 960, 1.12, -1), "stage"),
        (8.2, t[2], s_dining_wide, (540, 1000, 0.95, 0), (560, 980, 1.05, 0), "dining"),
        (t[2], 13.7, s_kitchen_wide, (500, 1000, 1.0, 0), (520, 960, 1.12, 0), "kitchen"),
        (13.7, t[3], s_jules_close, close, (580, 500, 1.8, 1), "kitchen"),
        (t[3], t[4], s_waiter_talk, (540, 560, 1.6, 1), (540, 540, 1.75, -1), "kitchen"),
        (t[4], 21.2, s_jules_think, close, (570, 500, 1.8, 1), "kitchen"),
        (21.2, t[5], s_pantry, wide, (520, 980, 1.1, 0), "kitchen"),
        (t[5], 24.6, s_oysters, (540, 980, 1.05, -1), (540, 960, 1.2, 1), "stage"),
        (24.6, t[6], s_gulf, (560, 1060, 0.95, 0), (560, 1020, 1.08, 0), "gulf"),
        (t[6], 28.4, s_butter, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (28.4, 30.3, s_green, (540, 960, 1.1, 0), (540, 940, 1.25, 0), "stage"),
        (30.3, t[7], s_oven, (520, 1000, 1.0, 0), (560, 980, 1.12, 0), "kitchen"),
        (t[7], 34.4, s_jules_smug, close, (580, 500, 1.8, 1), "kitchen"),
        (34.4, 36.2, s_portrait, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (36.2, t[8], s_jules_joy, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "kitchen"),
        (t[8], 40.4, s_tray_spot, (540, 960, 1.0, -1), (540, 940, 1.18, 1), "stage"),
        (40.4, 42.4, s_diner_taste, (540, 560, 1.65, -1), (540, 540, 1.8, 1), "dining"),
        (42.4, t[9], s_book, (540, 960, 1.0, 1), (540, 940, 1.2, -1), "stage"),
        (t[9], t[10], s_serve, (540, 1000, 0.95, 0), (560, 980, 1.08, 0), "dining"),
        (t[10], 50.2, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (50.2, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"snails", "1899.", "France", "answer", "Oysters.", "green,", "Rockefeller:", "Rockefeller.", "richest", "secret.", "answer.", "first",
       "homepage."}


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
        img = brand.caption(img, "No snails?\nServe *green oysters.*", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to a restaurant owner", "who never says no to a guest"), hit=CTA_HIT - CTA_START,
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
