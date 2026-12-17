"""toon-29-cardini: "Out of food, he sold a show" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-29-cardini-v2/story.md. Sources: sources/toon-29-cardini.md.
Voice: reels/toon-29-cardini-v2/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Caesar Cardini, a caricature of the long-dead Tijuana restaurant owner; a boater-hatted American guest; Alex Cardini, his brother,
long dead), new sets (a Tijuana alley at night with the CAESAR'S sign, a dining room under paper bunting, a bare kitchen). Light colour:
saffron (lamps, sign, bunting, croutons). Nobody speaks but the narrator.

Usage (from toon-render/toon):  python -P scenes/toon_29_cardini_v2.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-29-cardini-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_C, SK_C_D = hexrgb("#ecb38e"), hexrgb("#73508c")          # Cardini: warm, round
SK_G, SK_G_D = hexrgb("#f6c9b0"), hexrgb("#8c6aa0")          # the guest: pale, sunburnt nose
SK_A, SK_A_D = hexrgb("#d89c78"), hexrgb("#654488")          # Alex: darker, lean
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#8f6414")
GLOW = hexrgb("#fff1c4")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1a1f47"), hexrgb("#0e122c")
STONE, STONE_D = hexrgb("#2b3263"), hexrgb("#1a2046")
WOOD, WOOD_D = hexrgb("#4a3358"), hexrgb("#2b1d3d")
HAIR, HAIR_D = hexrgb("#17121f"), hexrgb("#0a0810")
GREY, GREY_D = hexrgb("#8a8fb0"), hexrgb("#575c82")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")
SHIRT, SHIRT_D = hexrgb("#3550d8"), hexrgb("#1e2f94")
COAT, COAT_D = hexrgb("#e9e6f0"), hexrgb("#9a98bd")
LETT, LETT_D = hexrgb("#a6e57a"), hexrgb("#3f7a3a")
EGG, EGG_D = hexrgb("#fff4d6"), hexrgb("#e0a83a")
CHEESE, CHEESE_D = hexrgb("#ffd978"), hexrgb("#b88a2a")
BOTTLE, BOTTLE_D = hexrgb("#7ad0a0"), hexrgb("#2f7a5c")
SAUCE, SAUCE_D = hexrgb("#6a3a2a"), hexrgb("#3a1e1c")
BRICK, BRICK_D = hexrgb("#272f63"), hexrgb("#171d44")
CLOTH, CLOTH_D = hexrgb("#f1efea"), hexrgb("#a9a8d0")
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

def cardini_head(expr, seed=611):
    """Caesar Cardini (1896-1956), caricature: a big round bald head with a shiny dome, a ring of dark hair over the ears, thick dark brows,
    a huge handlebar moustache curling up at the tips, a round soft nose, a double chin."""
    p = Part(1000, 1300, 500, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.8}.get(expr, 0.0)
    face = _face(1.16, chin=34 + jaw * 28)
    for sx in (-1, 1):                                                                                            # hair ring behind the ears
        p.reseed(seed + 5 + sx)
        p.shape([(sx * 130, -600), (sx * 190, -520), (sx * 196, -380), (sx * 150, -330), (sx * 138, -460)], HAIR, w=4)
    head_base(p, seed, face, (SK_C, SK_C_D), ear=(30, 54), ear_x=152)
    p.fill([(-120, -650), (-30, -700), (-20, -600), (-100, -560)], hexrgb("#fbd6b6"), clip="face", jitter=0.8)         # shiny dome
    features(p, seed, expr, (SK_C, SK_C_D), eye=(58, -430), mouth_y=-132, mw=36, jaw=jaw, brow_w=15, nose_w=1.3)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 104, -265, 40, 30, 14), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=80)
        p.ticks(ellipse(sx * 58, -392, 34, 15, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=150)
        p.ink([(sx * 118, -180), (sx * 96, -110), (sx * 56, -66)], w=3, color=FINE, alpha=170)
    p.ink([(-70, -62), (0, -46), (70, -62)], w=3.4, color=FINE, alpha=160)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    mo = [(-12, -182), (-70, -196), (-150, -186), (-200, -222), (-190, -250), (-160, -226), (-90, -214), (0, -214), (90, -214), (160, -226),
          (190, -250), (200, -222), (150, -186), (70, -196), (12, -182)]
    p.shape(mo, HAIR, w=3.6)                                                                                     # handlebar moustache
    p.ink([(-120, -204), (-60, -200)], w=2.4, color=BLUE_L, alpha=140)
    p.sparkle(-70, -650, 14)
    return p.done()


def guest_head(expr, seed=711):
    """An American guest, caricature: a long narrow face, a sunburnt nose, big front teeth, small round ears, a flat straw boater with a
    saffron band set low over the brow."""
    p = Part(900, 1300, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.84, chin=44 + jaw * 28)
    head_base(p, seed, face, (SK_G, SK_G_D), ear=(22, 40), ear_x=116)
    features(p, seed, expr, (SK_G, SK_G_D), eye=(44, -420), mouth_y=-118, mw=26, jaw=jaw, brow_w=8, nose_w=1.2)
    p.fill(ellipse(8, -258, 36, 30, 14), hexrgb("#ff9a8a"), clip="face", jitter=0.6, alpha=170)                  # sunburnt nose
    for sx in (-1, 1):
        p.fill(ellipse(sx * 74, -270, 26, 18, 12), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=90)
    if expr in ("neutral", "blink", "smug", "anger"):
        p.shape([(-18, -126), (18, -126), (16, -82), (-16, -82)], PALE, w=3)                                    # buck tooth
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-92, -640), (-96, -730), (-60, -760), (60, -760), (96, -730), (92, -640), (40, -660), (-40, -660)], PALE, w=5)   # boater crown
    p.fill([(24, -650), (96, -730), (60, -760), (20, -764)], PALE_D, jitter=0.6, alpha=190)
    p.ink([(-94, -664), (0, -678), (94, -664)], w=22, color=LIGHT)
    for x in range(-70, 80, 28):
        p.ink([(x, -742), (x + 2, -690)], w=2.2, color=GREY_D, alpha=160)
    p.shape([(-170, -632), (-120, -654), (120, -654), (170, -632), (120, -610), (-120, -610)], PALE, w=5)       # flat brim
    p.sparkle(-52, -736, 12)
    return p.done()


def alex_head(expr, seed=811):
    """Alex Cardini (died 1980s; the brother), caricature: a tall narrow head, a great slicked pompadour with a shine, a hooked beak of a
    nose, a cleft chin, big jug ears, heavy brows."""
    p = Part(900, 1300, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.92, chin=18 + jaw * 28)
    head_base(p, seed, face, (SK_A, SK_A_D), ear=(40, 66), ear_x=132)
    features(p, seed, expr, (SK_A, SK_A_D), eye=(50, -430), mouth_y=-128, mw=30, jaw=jaw, brow_w=15, nose_w=1.75)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 82, -262, 28, 20, 12), hexrgb("#e88a8a"), clip="face", jitter=0.6, alpha=80)
        p.ink([(sx * 90, -190), (sx * 78, -120), (sx * 52, -80)], w=3, color=FINE, alpha=150)
    p.ink([(-4, -56), (2, -30)], w=3.4, color=FINE, alpha=190)                                                   # chin cleft
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-110, -620), (-120, -740), (-100, -860), (-30, -930), (70, -920), (130, -850), (122, -740), (110, -620), (50, -690), (-50, -690)],
            HAIR, w=5)                                                                                           # pompadour
    p.ink([(-80, -840), (-10, -900), (70, -880)], w=8, color=BLUE_L, alpha=150)
    p.ink([(-70, -760), (0, -800), (80, -770)], w=5, color=BLUE_L, alpha=120)
    p.sparkle(-40, -880, 14)
    for sx in (-1, 1):
        p.shape([(sx * 108, -600), (sx * 126, -520), (sx * 120, -400), (sx * 104, -440)], HAIR, w=3.4)           # sideburns
    return p.done()


def body(kind, seed):
    """'cardini' = a wide man in a double-breasted white chef's jacket, two rows of buttons, a saffron neckerchief; 'guest' = a slim man
    in an ultramarine-striped blazer with a bow tie; 'alex' = a lean man in a black waistcoat over a white shirt, a towel on the arm.
    Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"cardini": (SK_C, SK_C_D), "guest": (SK_G, SK_G_D), "alex": (SK_A, SK_A_D)}[kind]
    p.shape([(-50, -30), (50, -30), (58, 50), (-58, 50)], sk[1], w=4)
    if kind == "cardini":
        b = [(-48, 20), (-230, 70), (-330, 190), (-370, 700), (-390, 1000), (390, 1000), (370, 700), (330, 190), (230, 70), (48, 20)]
        col, col_d = COAT, COAT_D
    elif kind == "guest":
        b = [(-40, 20), (-200, 70), (-250, 190), (-260, 700), (-280, 1000), (280, 1000), (260, 700), (250, 190), (200, 70), (40, 20)]
        col, col_d = SHIRT, SHIRT_D
    else:
        b = [(-40, 20), (-190, 70), (-240, 190), (-250, 700), (-270, 1000), (270, 1000), (250, 700), (240, 190), (190, 70), (40, 20)]
        col, col_d = BLACKC, BLACKC_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "cardini":
        p.shape([(-60, 40), (60, 40), (40, 150), (-40, 150)], LIGHT, w=4)                                       # neckerchief
        p.ink([(-40, 80), (40, 80)], w=2.4, color=LIGHT_D, alpha=200)
        p.ink([(0, 150), (0, 1000)], w=4.5, color=GREY_D, alpha=200)                                            # the double-breasted front
        for sx in (-1, 1):
            p.ink([(sx * 150, 80), (sx * 120, 420), (sx * 130, 1000)], w=3.4, color=GREY_D, alpha=150)
            for y in (260, 420, 580, 740):
                p.shape(ellipse(sx * 70, y, 14, 14, 10), PALE, w=3)
        p.dash_row([(-300, 300), (-290, 700)], spacing=22, length=6, w=2, color=BLUE_D, angle=1.4, alpha=110)
        p.dots([(-300, 500), (300, 500), (320, 900), (-320, 900)], n=20, r=(3, 6), color=GREY, alpha=120)
        p.shape([(150, 280), (270, 270), (280, 420), (160, 430)], LIGHT, w=3.6)                                 # a saffron napkin tucked in
        p.sparkle(220, 300, 12)
    elif kind == "guest":
        for x in range(-200, 240, 60):
            p.ink([(x, 90), (x - 6, 980)], w=7, color=PALE, alpha=210)
        p.shape([(-90, 30), (90, 30), (90, 380), (-90, 380)], PALE, w=3.6)                                      # shirt front
        p.shape([(-50, 54), (-6, 74), (-50, 100)], BLACKC, w=3.6)                                               # bow tie
        p.shape([(50, 54), (6, 74), (50, 100)], BLACKC, w=3.6)
        p.shape(ellipse(0, 76, 12, 12, 10), BLUE_D, w=3)
        for y in (480, 640, 800):
            p.shape(ellipse(0, y, 12, 12, 10), PALE, w=2)
    else:
        p.shape([(-110, 30), (110, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-200, 80), (-96, 36), (-110, 700), (-240, 720)], col_d, w=4.4)
        p.shape([(200, 80), (96, 36), (110, 700), (240, 720)], col_d, w=4.4)
        p.shape([(-40, 54), (-4, 76), (-40, 104)], LIGHT, w=3.6)                                                # saffron bow tie
        p.shape([(40, 54), (4, 76), (40, 104)], LIGHT, w=3.6)
        p.shape([(160, 300), (250, 290), (260, 560), (170, 570)], PALE, w=4)                                    # towel
        p.dash_row([(180, 330), (240, 324)], spacing=14, length=7, w=2, color=BLUE_D, angle=1.4)
        for y in (460, 600, 740):
            p.shape(ellipse(0, y, 12, 12, 10), LIGHT, w=2)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def bunting(p, x0, y0, x1, y1, n, sag=60, seed=0):
    """A line of paper pennants hung between two points."""
    p.reseed(seed)
    pts = [(x0 + (x1 - x0) * i / 20, y0 + (y1 - y0) * i / 20 + sag * math.sin(math.pi * i / 20)) for i in range(21)]
    p.ink(pts, w=4, color=IRON, wobble=0.4)
    cols = [LIGHT, PALE, BLUE]
    for k in range(n):
        i = int(2 + k * 16 / max(1, n - 1))
        a, b = pts[i], pts[i + 1]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        p.shape([(mx - 26, my), (mx + 26, my + 3), (mx + 2, my + 66)], cols[k % 3], w=3.6)


def street(seed=301):
    """A Tijuana alley at night: adobe fronts with dark arches and a few lit windows, a pale moon, bunting across the alley, agave plants, and
    CAESAR'S, a two-storey front with a striped awning, a saffron sign and a glowing door; a line of waiting guests at the door; cobbles."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 500), (-480, 500)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    p.shape(ellipse(1180, 130, 70, 70, 30), PALE, w=4)
    for bx, bw, bh in ((-480, 400, 640), (1120, 460, 720)):
        p.reseed(seed + abs(bx))
        p.shape([(bx, 880), (bx, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880)], BRICK, w=5)
        p.fill([(bx + bw * 0.55, 880 - bh), (bx + bw, 880 - bh), (bx + bw, 880), (bx + bw * 0.4, 880)], BRICK_D, jitter=0.6, alpha=200)
        for wx in (bx + 50, bx + bw - 150):
            for wy in (880 - bh + 60, 880 - bh + 280):
                lit = ((wx + wy) // 7) % 3 == 0
                p.shape([(wx, wy + 120), (wx, wy + 40), (wx + 38, wy), (wx + 76, wy + 40), (wx + 76, wy + 120)], LIGHT if lit else SKY, w=4)
    bunting(p, -480, 260, 1580, 220, 7, sag=90, seed=seed + 9)
    bunting(p, -480, 460, 1580, 420, 7, sag=70, seed=seed + 11)
    bx0 = 200                                                                                                   # CAESAR'S
    p.shape([(bx0, 420), (bx0 + 760, 420), (bx0 + 780, 880), (bx0 - 20, 880)], WALL, w=6.4)
    p.fill([(bx0 + 400, 420), (bx0 + 770, 420), (bx0 + 790, 880), (bx0 + 340, 880)], WALL_D, jitter=0.7, alpha=230)
    p.shape([(bx0 - 40, 420), (bx0 + 380, 360), (bx0 + 800, 420), (bx0 + 780, 440), (bx0 - 20, 440)], WOOD, w=6)  # cornice
    p.shape(box(bx0 + 120, 470, bx0 + 640, 590, 12), BLACKC, w=6)                                                # sign board
    label(p, bx0 + 380, 532, "CAESAR'S", 78, LIGHT)
    p.ink([(bx0 + 150, 496), (bx0 + 610, 496)], w=3.4, color=GLOW, alpha=180)
    p.sparkle(bx0 + 150, 490, 18)
    for k in range(7):                                                                                           # striped awning
        x = bx0 + 20 + k * 106
        p.shape([(x, 640), (x + 106, 640), (x + 126, 740), (x - 20, 740)], LIGHT if k % 2 == 0 else PALE, w=4)
    p.shape(box(bx0 + 290, 760, bx0 + 480, 880, 10), LIGHT, w=5.4)                                              # glowing door
    p.fill(ellipse(bx0 + 385, 830, 80, 70, 20), GLOW, jitter=0, alpha=210)
    p.fill(ellipse(bx0 + 385, 840, 600, 300, 30), LIGHT, jitter=0, alpha=30)
    for wx in (bx0 + 40, bx0 + 560):
        p.shape([(wx, 840), (wx, 790), (wx + 80, 780), (wx + 160, 790), (wx + 160, 840)], LIGHT, w=5)
    for i, hx in enumerate((bx0 - 10, bx0 - 110, bx0 + 560, bx0 + 640, bx0 + 720)):                          # guests waiting
        p.reseed(seed + 70 + i)
        p.shape([(hx - 40, 960), (hx - 34, 860), (hx + 34, 860), (hx + 40, 960)], BLUE_D if i % 2 else COAT_D, w=4)
        p.shape(ellipse(hx, 836, 30, 34, 14), SK_G, w=4)
        p.shape([(hx - 44, 820), (hx - 28, 790), (hx + 28, 790), (hx + 44, 820)], PALE, w=3.6)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    p.ink([(-480, 884), (1580, 886)], w=6, color=GREY_D)
    for r in range(4):                                                                                           # cobbles
        y = 940 + r * 130
        p.dash_row([(-480, y), (1580, y)], spacing=60 + r * 20, length=26 + r * 8, w=5, color=PALE_D, angle=0.0, alpha=110)
    for ax in (-300, 1400):                                                                                      # agave
        for a in range(-3, 4):
            p.shape([(ax, 960), (ax + a * 46 - 20, 800 - abs(a) * 10), (ax + a * 46 + 20, 960)], LETT_D, w=3.6)
    p.fill(ellipse(560, 1100, 520, 90, 30), LIGHT, jitter=0, alpha=26)
    return p.done()


def dining(seed=321):
    """The dining room at night: a dark plaster wall, three arched windows with the moon, paper bunting along the wall, saffron lamps hanging
    from the ceiling, round tables with white cloths and candles, and on the right the open kitchen doorway with its bare shelves visible."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL_D, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#0a0d20"), clip="wall", jitter=1.0)
    for x in range(-480, 1600, 160):
        p.ink([(x, 340), (x + 3, 880)], w=2.6, color=FINE, alpha=110, taper=(0.02, 0.02))
    for k, wx in enumerate((-260, 60)):
        p.shape([(wx, 700), (wx, 440), (wx + 60, 360), (wx + 120, 330), (wx + 180, 360), (wx + 240, 440), (wx + 240, 700)], SKY, w=6)
        p.shape(ellipse(wx + 160, 450, 34, 34, 20), PALE, w=3.4)
        p.ink([(wx + 120, 340), (wx + 120, 700)], w=4, color=WOOD)
        p.ink([(wx, 540), (wx + 240, 540)], w=4, color=WOOD)
    bunting(p, -480, 180, 1580, 150, 9, sag=80, seed=seed + 4)
    for lx in (-60, 380, 820):                                                                                    # saffron lamps
        p.ink([(lx, -120), (lx, 120)], w=4, color=IRON)
        p.shape([(lx - 70, 190), (lx - 34, 120), (lx + 34, 120), (lx + 70, 190)], LIGHT, w=5)
        p.fill(ellipse(lx, 200, 150, 120, 24), LIGHT, jitter=0, alpha=34)
        p.sparkle(lx - 24, 150, 14)
    dx = 430                                                                                                     # the kitchen doorway, bare shelves
    p.shape([(dx, 380), (dx + 460, 380), (dx + 480, 900), (dx - 20, 900)], WOOD, w=7)
    p.shape([(dx + 30, 410), (dx + 430, 410), (dx + 450, 890), (dx + 10, 890)], BLACKC, w=5)
    p.fill([(dx + 30, 410), (dx + 430, 410), (dx + 450, 890), (dx + 10, 890)], LIGHT, jitter=0, alpha=50)
    for y in (560, 700, 840):
        p.shape([(dx + 36, y), (dx + 436, y), (dx + 440, y + 18), (dx + 34, y + 18)], WOOD, w=4)
    p.shape(ellipse(dx + 150, 540, 26, 20, 12), LETT_D, w=3.4)                                                  # one lone onion on a shelf
    p.ink([(dx + 120, 424), (dx + 120, 300)], w=3, color=GREY_D, alpha=160)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    p.ink([(-480, 884), (1580, 886)], w=6, color=GREY_D)
    for r in range(5):                                                                                           # tile rows
        y = 960 + r * 120
        p.ink([(-480, y), (1580, y + 2)], w=3, color=FINE, alpha=130, taper=(0.03, 0.03))
    for tx, ty, sc in ((120, 930, 0.9), (620, 960, 1.0)):                                                      # tables in the mid-ground
        p.reseed(seed + tx)
        p.shape([(tx - 150, ty), (tx + 150, ty), (tx + 190, ty + 190), (tx - 190, ty + 190)], CLOTH, w=4.4)
        p.fill([(tx + 20, ty), (tx + 150, ty), (tx + 190, ty + 190), (tx - 10, ty + 190)], CLOTH_D, jitter=0.6, alpha=190)
        p.shape(ellipse(tx, ty, 160, 28, 24), PALE, w=4.4)
        p.shape(box(tx - 14, ty - 70, tx + 14, ty - 10, 4), LIGHT, w=3.4)
        p.fill(ellipse(tx, ty - 90, 22, 30, 12), GLOW, jitter=0, alpha=230)
        p.shape(ellipse(tx - 90, ty + 2, 40, 12, 12), PALE_D, w=3)
    p.fill(ellipse(540, 1100, 520, 90, 30), LIGHT, jitter=0, alpha=22)
    return p.done()


def kitchen(seed=341):
    """The kitchen with almost nothing left: dark tiled wall, three bare wooden shelves with one tin and a cobweb, empty crates stacked with a
    little straw, a collapsed flour sack, a cold stove with a pot on the hook, a window with the moon, one saffron lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL_D, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#0a0d20"), clip="wall", jitter=1.0)
    for x in range(-480, 1600, 120):
        p.ink([(x, -100), (x + 4, 1560)], w=2.6, color=FINE, alpha=120, taper=(0.02, 0.02))
    for y in range(-60, 1500, 120):
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=120, taper=(0.02, 0.02))
    p.ink([(500, -100), (500, 120)], w=4, color=IRON)                                                           # the lamp
    p.shape([(430, 200), (470, 120), (530, 120), (570, 200)], LIGHT, w=5)
    p.fill(ellipse(500, 220, 260, 200, 24), LIGHT, jitter=0, alpha=34)
    p.sparkle(468, 160, 16)
    p.shape([(960, 480), (960, 260), (1020, 190), (1080, 170), (1140, 190), (1200, 260), (1200, 480)], SKY, w=6)   # the window
    p.shape(ellipse(1100, 280, 34, 34, 20), PALE, w=3.4)
    for k, y in enumerate((420, 700, 980)):                                                                      # bare shelves
        p.shape([(-60, y), (860, y), (870, y + 30), (-70, y + 30)], WOOD, w=5.4)
        p.fill([(400, y), (860, y), (870, y + 30), (380, y + 30)], WOOD_D, jitter=0.5, alpha=200)
        for bx in (-40, 300, 820):
            p.ink([(bx, y + 30), (bx - 10, y + 120)], w=6, color=IRON)
    p.shape(box(120, 340, 220, 420, 8), GREY, w=4.4)                                                            # a single tin
    p.ink([(130, 360), (210, 360)], w=3, color=BLUE_D)
    p.sparkle(140, 354, 12)
    p.ink([(-50, 420), (60, 500), (-50, 560)], w=2.6, color=PALE_D, alpha=190, taper=(0.1, 0.1))               # cobweb
    p.ink([(-50, 440), (40, 470)], w=2, color=PALE_D, alpha=160)
    p.ink([(-50, 500), (50, 500)], w=2, color=PALE_D, alpha=160)
    floor = [(-500, 1080, ), (1600, 1080), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 1080), (1620, 1080), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    p.ink([(-480, 1084), (1580, 1086)], w=6, color=GREY_D)
    for k, (cx, cy) in enumerate(((100, 980), (330, 1010), (210, 880))):                                         # empty crates
        p.reseed(seed + 40 + k)
        p.shape(box(cx - 90, cy - 70, cx + 90, cy + 80, 6), WOOD, w=5)
        for y in (cy - 30, cy + 20):
            p.ink([(cx - 86, y), (cx + 86, y + 2)], w=4, color=WOOD_D)
        p.dash_row([(cx - 60, cy - 66), (cx + 60, cy - 68)], spacing=16, length=12, w=3, color=GOLD_D, angle=1.0)
    p.shape([(560, 1090), (700, 1010), (820, 1060), (790, 1130), (590, 1140)], PALE, w=5)                        # a flat flour sack
    p.fill([(700, 1030), (820, 1060), (790, 1130), (680, 1130)], PALE_D, jitter=0.6, alpha=180)
    p.shape([(1000, 560), (1400, 560), (1420, 1100), (980, 1100)], IRON_D, w=6)                                  # the cold stove
    p.fill([(1220, 560), (1400, 560), (1420, 1100), (1180, 1100)], BLACKC, jitter=0.7, alpha=200)
    p.shape(box(1060, 700, 1340, 820, 10), BLACKC, w=5)
    p.ink([(1200, 560), (1200, 420)], w=6, color=IRON)
    p.shape(ellipse(1200, 400, 90, 60, 22), IRON, w=5.4)
    p.fill(ellipse(540, 1160, 520, 90, 30), LIGHT, jitter=0, alpha=18)
    return p.done()


def table(seed=391):
    """A round dining table in front of the figures: a white cloth to the floor with an ultramarine hem, a candle, a bread plate, a cart with a
    big wooden bowl stand at one end."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 140), (1240, 140), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, CLOTH, jitter=0, smooth=False)
    p.fill([(640, 130), (1260, 130), (1260, 660), (420, 660)], CLOTH_D, clip="c", jitter=0.8)
    for i, x in enumerate(range(-120, 1240, 190)):
        p.reseed(seed + i)
        p.ink([(x, 190), (x + 8, 620)], w=3, color=CLOTH_D, alpha=190, taper=(0.03, 0.03))
    p.outline(top, w=5.5)
    p.shape([(-260, 110), (1260, 110), (1260, 154), (-260, 154)], PALE, w=5)
    p.fill([(-250, 560), (1250, 560), (1240, 640), (-230, 640)], BLUE, jitter=0.5, alpha=200)
    p.shape(box(60, -20, 94, 120, 4), LIGHT, w=3.6)                                                              # candle
    p.fill(ellipse(77, -44, 18, 28, 12), GLOW, jitter=0, alpha=240)
    p.sparkle(77, -48, 12)
    p.shape(ellipse(1000, 98, 120, 28, 20), PALE, w=4.4)                                                         # a plate
    p.shape(ellipse(1000, 90, 78, 16, 18), PALE_D, w=2.6)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def leaf(p, x, y, rot, size=1.0, col=None, col_d=None):
    col, col_d = col or LETT, col_d or LETT_D
    c, s = math.cos(rot), math.sin(rot)
    pts = [(-70, 0), (-30, -34), (30, -40), (74, -4), (34, 34), (-30, 30)]
    pts = [(x + size * (a * c - b * s), y + size * (a * s + b * c)) for a, b in pts]
    p.shape(pts, col, w=3.6)
    p.ink([(x - size * 62 * c, y - size * 62 * s), (x + size * 54 * c, y + size * 54 * s)], w=3, color=col_d)


def crouton(p, x, y, rot=0.0, s=1.0):
    c, sn = math.cos(rot), math.sin(rot)
    pts = [(-16, -14), (16, -16), (18, 14), (-14, 16)]
    pts = [(x + s * (a * c - b * sn), y + s * (a * sn + b * c)) for a, b in pts]
    p.shape(pts, hexrgb("#f0b84a"), w=3)
    p.dots(pts, n=3, r=(1, 2), color=GOLD_D, alpha=220)


def salad_bowl(seed=1101):
    """A big wooden bowl heaped with romaine leaves, croutons and a shaving of Parmesan, leaves and croutons flying out of it, a sparkle."""
    p = Part(900, 760, 450, 440, seed=seed)
    p.shape([(-340, 40), (340, 40), (290, 220), (180, 270), (-180, 270), (-290, 220)], WOOD, w=7)
    p.fill([(60, 44), (340, 40), (290, 220), (180, 270), (40, 270)], WOOD_D, jitter=0.7, alpha=200)
    for i, (x, y, r) in enumerate(((-230, -30, -0.5), (-120, -70, 0.2), (0, -90, -0.2), (120, -70, 0.4), (230, -30, 0.6), (-60, -10, 0.1), (80, -10, -0.3))):
        p.reseed(seed + i)
        leaf(p, x, y, r, 1.25)
    for x, y, r in ((-150, -50, 0.3), (-20, -110, 0.9), (110, -100, 0.1), (200, -60, 0.6)):
        crouton(p, x, y, r, 1.3)
    p.shape([(-30, -150), (60, -170), (80, -126), (0, -110)], CHEESE, w=3.6)                                    # a shaving of Parmesan
    p.ink([(-340, 40), (340, 40)], w=9, color=WOOD_D)
    for x, y, r, s_ in ((-300, -190, 0.7, 0.8), (300, -230, -0.8, 0.9), (-110, -280, 1.2, 0.7)):                 # flying leaves
        leaf(p, x, y, r, s_)
    for x, y, r in ((200, -210, 0.4), (-220, -130, 1.0), (60, -300, 0.2)):
        crouton(p, x, y, r, 1.2)
    p.sparkle(-190, -160, 22)
    p.sparkle(240, -120, 14)
    return p.done()


def plate_salad(seed=1181):
    """The salad on a pale plate, leaves overlapping, croutons on top, a dash of saffron under it."""
    p = Part(760, 600, 380, 300, seed=seed)
    p.shape(ellipse(0, 200, 350, 70, 36), PALE, w=6)
    p.shape(ellipse(0, 190, 270, 46, 30), PALE_D, w=3.4)
    p.fill(ellipse(0, 150, 160, 40, 20), LIGHT, jitter=0, alpha=60)
    for i, (x, y, r) in enumerate(((-130, 140, -0.3), (-30, 110, 0.1), (80, 120, 0.3), (160, 150, 0.6), (0, 80, 0.0))):
        p.reseed(seed + i)
        leaf(p, x, y, r, 1.2)
    for x, y, r in ((-70, 60, 0.4), (60, 50, 0.1), (120, 80, 0.7)):
        crouton(p, x, y, r, 1.2)
    p.sparkle(-120, -10, 16)
    return p.done()


def ingredients(seed=1121):
    """A wooden board with the six things he finds: a head of romaine, an olive-oil bottle, an egg, a bowl of croutons, a wedge of Parmesan,
    a bottle of Worcestershire sauce."""
    p = Part(1000, 760, 500, 380, seed=seed)
    p.shape([(-440, 80), (440, 70), (470, 320), (-470, 330)], WOOD, w=7)
    p.fill([(120, 72), (450, 70), (474, 322), (60, 330)], WOOD_D, jitter=0.7, alpha=220)
    for i, (x, y, r) in enumerate(((-340, 0, -0.6), (-290, -40, 0.2), (-250, 20, -0.1), (-310, 40, 0.4))):    # romaine
        p.reseed(seed + i)
        leaf(p, x, y, r, 1.25)
    p.shape([(-190, 70), (-170, -120), (-120, -120), (-100, 70)], BOTTLE, w=5)                                  # olive oil
    p.shape([(-166, -120), (-154, -190), (-136, -190), (-124, -120)], BOTTLE, w=4)
    p.shape(box(-176, -190, -114, -176, 3), GOLD, w=3)
    p.shape(box(-182, -50, -108, 10, 3), PALE, w=3)
    p.fill(ellipse(-145, -20, 14, 14, 10), GOLD_D, jitter=0, smooth=False)
    p.sparkle(-170, -90, 14)
    p.shape(ellipse(-20, 20, 42, 54, 18), EGG, w=5)                                                              # an egg
    p.fill(ellipse(-4, 14, 12, 18, 10), PALE, jitter=0.3, alpha=200)
    p.shape([(60, 70), (70, -10), (230, -10), (240, 70)], WOOD_D, w=5)                                          # croutons bowl
    for i, (x, y, r) in enumerate(((100, -30, 0.2), (150, -50, 0.8), (200, -30, 0.4), (130, -10, 1.0), (180, -10, 0.1))):
        crouton(p, x, y, r, 1.2)
    p.shape([(290, 70), (440, 70), (380, -90)], CHEESE, w=5)                                                    # Parmesan
    p.shape([(380, -90), (440, 70), (410, 70)], CHEESE_D, w=3)
    for x, y in ((340, 40), (380, 20), (400, 50), (360, -10)):
        p.fill(ellipse(x, y, 7, 6, 8), CHEESE_D, jitter=0, smooth=False)
    p.shape([(250, -140), (270, -60), (300, -60), (320, -140), (310, -190), (260, -190)], SAUCE, w=5)          # Worcestershire
    p.shape(box(256, -240, 314, -190, 3), BLACKC, w=3.6)
    p.shape(box(256, -120, 314, -70, 3), PALE, w=3.6)
    label(p, 285, -96, "W", 16, BLACKC)
    p.sparkle(268, -150, 12)
    return p.done()


def empty_shelf(seed=1131):
    """Three bare shelves in close-up: dust and a cobweb, one lonely onion, an empty jar, a crumb, and a clear patch where a sack once stood."""
    p = Part(900, 900, 450, 450, seed=seed)
    p.shape(box(-400, -400, 400, 420, 10), WALL, w=8)
    for y in (-180, 60, 300):
        p.shape([(-380, y), (380, y), (390, y + 36), (-390, y + 36)], WOOD, w=6)
        p.fill([(100, y), (380, y), (390, y + 36), (80, y + 36)], WOOD_D, jitter=0.5, alpha=200)
        p.dots([(-360, y + 4), (360, y + 4), (360, y + 30), (-360, y + 30)], n=6, r=(2, 3), color=GREY, alpha=200)
    p.shape(ellipse(-200, -226, 44, 40, 16), LETT, w=5)                                                          # one onion
    p.ink([(-206, -266), (-196, -310)], w=5, color=LETT_D)
    p.shape([(120, -330), (240, -330), (250, -200), (110, -200)], hexrgb("#c6d8f2"), w=5)                      # an empty jar
    p.fill([(140, -310), (170, -310), (170, -220), (140, -220)], PALE, jitter=0.2, alpha=140)
    p.shape(box(110, -352, 250, -326, 4), GOLD, w=4)
    p.ink([(-370, 60), (-200, 150), (-120, 60)], w=3, color=PALE_D, alpha=200, taper=(0.1, 0.1))               # cobweb
    p.ink([(-370, 90), (-250, 110)], w=2.2, color=PALE_D, alpha=170)
    p.shape(ellipse(100, 40, 10, 6, 8), GOLD, w=2)                                                               # a crumb
    p.shape(ellipse(-80, 280, 26, 14, 10), PALE_D, w=3)
    p.sparkle(-330, -360, 18)
    p.fill(ellipse(0, 0, 420, 420, 30), LIGHT, jitter=0, alpha=14)
    return p.done()


def calendar(seed=1141):
    """A wall calendar page hanging on a nail: JULY, a giant 4, 1924, a saffron header, little stars."""
    p = Part(700, 900, 350, 80, seed=seed, pivot=(0, 0))
    p.shape(ellipse(0, 6, 14, 14, 10), IRON, w=3)
    p.ink([(0, 8), (-150, 240)], w=4, color=IRON)
    p.ink([(0, 8), (150, 240)], w=4, color=IRON)
    p.shape([(-300, 220), (300, 214), (310, 740), (-290, 748)], PALE, w=8)
    p.fill([(60, 216), (306, 214), (310, 740), (20, 746)], PALE_D, jitter=0.7, alpha=190)
    p.shape([(-300, 220), (300, 214), (302, 340), (-298, 346)], LIGHT, w=6)
    label(p, 0, 282, "JULY", 84, BLACKC)
    label(p, 0, 520, "4", 340, BLUE)
    label(p, 0, 690, "1924", 76, BLACKC)
    for sx, sy in ((-230, 400), (230, 640), (-220, 640), (240, 400)):
        p.sparkle(sx, sy, 22, color=GOLD)
    p.sparkle(-260, 250, 18)
    return p.done()


def sign_board(seed=1161):
    """A hanging wooden restaurant sign: CAESAR'S in saffron letters, TIJUANA under it, a saffron rim, chains."""
    p = Part(900, 760, 450, 40, seed=seed, pivot=(0, 0))
    p.ink([(-300, 0), (-300, 140)], w=8, color=IRON)
    p.ink([(300, 0), (300, 140)], w=8, color=IRON)
    p.shape([(-400, 140), (400, 134), (410, 640), (-390, 650)], WOOD, w=8)
    p.fill([(100, 136), (404, 134), (410, 640), (60, 648)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(-360, 180), (360, 176), (368, 600), (-350, 608)], BLACKC, w=5)
    label(p, 0, 330, "CAESAR'S", 120, LIGHT)
    p.ink([(-290, 410), (290, 412)], w=4, color=LIGHT)
    label(p, 0, 500, "TIJUANA", 88, GLOW)
    p.sparkle(-330, 200, 18)
    p.sparkle(320, 220, 12)
    return p.done()


def menu_card(seed=1151):
    """A big standing menu card: CAESAR'S in saffron, SALAD in off-white, a chalk underline, two grey dashes."""
    p = Part(700, 860, 350, 430, seed=seed)
    p.shape([(-300, -380), (300, -390), (310, 380), (-290, 390)], WOOD, w=8)
    p.shape([(-260, -340), (260, -350), (270, 340), (-250, 350)], BLACKC, w=5)
    p.fill([(60, -346), (270, -350), (270, 340), (20, 346)], hexrgb("#1c1c30"), jitter=0.6, alpha=210)
    label(p, 0, -250, "TIJUANA", 64, PALE)
    p.ink([(-200, -200), (200, -196)], w=5, color=LIGHT)
    label(p, 0, -70, "CAESAR", 120, LIGHT)
    label(p, 0, 60, "SALAD", 120, GLOW)
    p.ink([(-210, 130), (210, 134)], w=4, color=PALE_D)
    p.dash_row([(-200, 210), (200, 210)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.dash_row([(-170, 280), (170, 280)], spacing=16, length=8, w=3, color=PALE_D, angle=1.4)
    p.sparkle(-230, -330, 18)
    return p.done()


def steam_pale(seed=1201):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), PALE, jitter=0, alpha=130)
    return p.done().blurred(14)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {"cardini": {e: cardini_head(e) for e in EXPRS}, "guest": {e: guest_head(e) for e in EXPRS},
              "alex": {e: alex_head(e) for e in EXPRS}},
        "b": {k: body(k, 231 + i) for i, k in enumerate(("cardini", "guest", "alex"))},
        "a": {
            "cardini": arm(COAT, COAT_D, (SK_C, SK_C_D), seed=541, cuff=True),
            "guest": arm(SHIRT, SHIRT_D, (SK_G, SK_G_D), seed=551, cuff=True),
            "alex": arm(BLACKC, BLACKC_D, (SK_A, SK_A_D), seed=561, cuff=True),
        },
        "street": street(), "dining": dining(), "kitchen": kitchen(), "table": table(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "bowl": salad_bowl(), "plate": plate_salad(), "ing": ingredients(), "shelf": empty_shelf(), "cal": calendar(),
        "sign": sign_board(), "menu": menu_card(), "steam": steam_pale(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("street", "dining", "kitchen"):
        P[k + "_b"] = P[k].blurred(6)
    return P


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


def dining_set(P, t, blurred=False):
    return [Draw(P["dining_b"] if blurred else P["dining"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 700), depth=0.62, alpha=0.26 + 0.04 * math.sin(t * 3.1))]


def street_set(P, t, blurred=False):
    return [Draw(P["street_b"] if blurred else P["street"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(700, 640), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.6))]


def kitchen_set(P, t, blurred=False):
    return [Draw(P["kitchen_b"] if blurred else P["kitchen"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(500, 800), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 3.1))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location) — times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}


def wt(line, word, n=1):
    """Start time of the n-th word of a line starting with `word`."""
    hits = [w for w in VO["words"] if w["line"] == line and w["w"].lower().strip('.,?!"').startswith(word.lower())]
    return hits[n - 1]["s"]


CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 9 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    CA, GA = (270, 1000), (910, 1010)

    def tossing(t, k, who_expr="smug", guest="shock"):
        swing = 0.45 + 0.4 * abs(math.sin(t * 7))
        return person(P, "cardini", t, who_expr, at=CA, scale=0.76, arm_pose=swing, lean=-1 + 2 * math.sin(t * 7) * 0.5, blinkable=False) + \
            person(P, "guest", t, guest, at=GA, scale=0.64, flip=True, arm_pose=0.15, lean=1, blinkable=False)

    def s_hook(t, k):            # frame 0: Cardini tossing at the table, a guest staring, the bare kitchen shelves through the door
        return dining_set(P, t) + tossing(t, k) + [
            Draw(P["table"], T(250, 1390), depth=0.95),
            Draw(P["bowl"], T(430, 1230 + 14 * math.sin(t * 14)) @ Rot(5 * math.sin(t * 7)) @ S(0.56), depth=1.1)]

    def s_toss_prop(t, k):       # the salad in the air
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["bowl"], T(540, 1000 + (1 - a) * 700 + 10 * math.sin(t * 9)) @ Rot(-4 + 7 * math.sin(t * 6)) @ S(1.35 + 0.1 * k))]

    def s_shelf(t, k):           # the kitchen is empty
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["shelf"], T(540, 980 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.4)) @ S(1.05 + 0.08 * k))]

    def s_street(t, k):          # Tijuana: a guest strolls up to the lit door
        at = (140 + 380 * ease(k), 1010)
        return street_set(P, t) + person(P, "guest", t, "neutral", at=at, scale=0.6, arm_pose=0.1, lean=3 * math.sin(t * 6))

    def s_cal(t, k):             # July 4th, 1924
        return stage_set(P, t) + [Draw(P["cal"], T(540, 420) @ Rot(4 * math.sin(t * 2.6) * math.exp(-k * 0.7)) @ S(1.05 + 0.05 * k), depth=1.0)]

    def s_sign(t, k):            # CAESAR'S, Tijuana
        return stage_set(P, t) + [Draw(P["sign"], T(540, 520) @ Rot(5 * math.sin(t * 2.6) * math.exp(-k * 0.6)) @ S(1.3 + 0.06 * k), depth=1.0)]

    def s_cardini_close(t, k):   # the owner
        return dining_set(P, t, blurred=True) + person(P, "cardini", t, "smug" if k > 0.6 else "neutral", at=(540, 790), chin=2 * k,
                                                       lean=-1 + 2 * k, pop=pulse(k * 2.0, 0.03))

    def s_packed(t, k):          # a packed room: guests at both ends, Cardini in the middle
        return dining_set(P, t) + person(P, "guest", t, "joy" if k > 0.5 else "neutral", at=(190, 1010), scale=0.6, arm_pose=0.3, lean=-1) + \
            person(P, "cardini", t, "shock" if k > 0.4 else "neutral", at=(560, 1030), scale=0.7, arm_pose=0.2, lean=1 - k, blinkable=False) + \
            person(P, "alex", t, "neutral", at=(900, 1010), scale=0.62, flip=True, arm_pose=0.2, lean=1) + [Draw(P["table"], T(250, 1400), depth=0.95)]

    def s_kitchen_bare(t, k):    # Cardini stares at the bare kitchen
        return kitchen_set(P, t) + person(P, "cardini", t, "shock" if k > 0.3 else "neutral", at=(540 - 60 * ease(k), 1000), scale=0.78,
                                          arm_pose=0.5 + 0.2 * math.sin(t * 4), lean=-2 + 2 * k, blinkable=False)

    def s_turn_away(t, k):       # the street door: guests outside, Cardini can say no
        return street_set(P, t) + person(P, "cardini", t, "anger" if k > 0.5 else "neutral", at=(280, 1000), scale=0.72, arm_pose=0.55,
                                         lean=-1 + k, blinkable=False) + \
            person(P, "guest", t, "shock", at=(790, 1010), scale=0.62, flip=True, arm_pose=0.2, lean=2 - 2 * k, blinkable=False)

    def s_gather(t, k):          # he gathers what's left
        a = ease(min(1, k * 1.4))
        return kitchen_set(P, t) + person(P, "cardini", t, "smug" if k > 0.5 else "neutral", at=(300 + 240 * a, 1000), scale=0.78,
                                          arm_pose=0.2 + 0.6 * a, lean=-2 + 3 * a, blinkable=False)

    def s_ing(t, k):             # the things he finds
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["ing"], T(540 + 120 * ease(k), 980 + (1 - a) * 700) @ Rot(-2 + 2 * math.sin(t * 1.3)) @ S(1.15 + 0.1 * k))]

    def s_ing2(t, k):            # close on the right half
        return stage_set(P, t) + [Draw(P["ing"], T(300 - 120 * ease(k), 980) @ Rot(-1 + math.sin(t * 1.3)) @ S(1.7 + 0.08 * k))]

    def s_carry(t, k):           # he doesn't carry it out: Cardini at the cart, the guests waiting
        return dining_set(P, t) + person(P, "cardini", t, "smug", at=CA, scale=0.76, arm_pose=0.3 + 0.2 * k, lean=-1, blinkable=False) + \
            person(P, "guest", t, "neutral", at=GA, scale=0.64, flip=True, arm_pose=0.15, lean=1) + [
            Draw(P["table"], T(250, 1390), depth=0.95), Draw(P["bowl"], T(430, 1235) @ S(0.56), depth=1.1)]

    def s_toss_close(t, k):      # tosses it right at the table
        swing = 0.5 + 0.4 * abs(math.sin(t * 9))
        return stage_set(P, t) + [Draw(P["bowl"], T(540, 1000 + 40 * math.sin(t * 9)) @ Rot(8 * math.sin(t * 9)) @ S(1.45 + 0.12 * k))]

    def s_show(t, k):            # a show: Cardini tossing, guests watching
        return dining_set(P, t) + tossing(t, k, "joy", "joy") + [
            Draw(P["table"], T(250, 1390), depth=0.95),
            Draw(P["bowl"], T(430, 1230 + 24 * math.sin(t * 9)) @ Rot(8 * math.sin(t * 9)) @ S(0.56), depth=1.1)]

    def s_hit(t, k):             # a hit
        return dining_set(P, t, blurred=True) + person(P, "guest", t, "joy", at=(540, 790), blinkable=False, pop=pulse(k * 2.4, 0.06),
                                                       lean=1 - 2 * k)

    def s_menu(t, k):            # carries his first name
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["menu"], T(540, 980 + (1 - a) * 700) @ Rot(-3 + 3 * a + math.sin(t * 1.4)) @ S(1.3 + 0.08 * k))]

    def s_alex(t, k):            # his brother says it was his
        return dining_set(P, t, blurred=True) + person(P, "alex", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                       blinkable=False)

    def s_brothers(t, k):        # the brothers, one bowl
        return dining_set(P, t) + person(P, "cardini", t, "anger", at=(260, 1010), scale=0.72, arm_pose=0.6 + 0.2 * math.sin(t * 5), lean=-1,
                                         blinkable=False) + \
            person(P, "alex", t, "smug", at=(820, 1010), scale=0.66, flip=True, arm_pose=0.5 + 0.2 * math.sin(t * 4.2), lean=1, blinkable=False) + [
            Draw(P["table"], T(250, 1400), depth=0.95), Draw(P["bowl"], T(540, 1240) @ S(0.5), depth=1.1)]

    def s_room(t, k):            # the packed room is served
        a = ease(min(1, k * 1.5))
        return dining_set(P, t) + person(P, "guest", t, "joy", at=(220, 1010), scale=0.62, arm_pose=0.4, lean=-1, blinkable=False) + \
            person(P, "cardini", t, "joy", at=(600, 1000), scale=0.72, arm_pose=0.4 + 0.3 * a, lean=-1 + 2 * a, blinkable=False) + \
            person(P, "alex", t, "joy", at=(930, 1010), scale=0.6, flip=True, arm_pose=0.3, lean=1, blinkable=False) + [
            Draw(P["table"], T(250, 1400), depth=0.95), Draw(P["plate"], T(380 + 200 * a, 1300) @ S(0.34), depth=1.1)]

    def s_smug(t, k):            # the answer, from what the kitchen had left
        return kitchen_set(P, t, blurred=True) + person(P, "cardini", t, "smug", at=(540, 790), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                        blinkable=False)

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["plate"], T(540, 1180 + (1 - a) * 700) @ S(0.36) @ Rot(-2))]

    close = (560, 500, 1.7, -1)
    t = [L[i][0] for i in range(10)]
    return [
        (0.0, 3.0, s_hook, (540, 1020, 1.0, 0), (480, 1060, 1.25, 0), "dining"),
        (3.0, 3.7, s_toss_prop, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (3.7, t[1], s_shelf, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (t[1], 6.0, s_street, (500, 1000, 0.95, 0), (560, 980, 1.06, 0), "street"),
        (6.0, 8.0, s_cal, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (8.0, t[1] + 5.2, s_sign, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (t[1] + 5.2, 11.3, s_cardini_close, close, (580, 500, 1.8, 1), "dining"),
        (11.3, 12.95, s_packed, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "dining"),
        (12.95, t[2], s_kitchen_bare, (520, 1000, 0.98, 0), (460, 980, 1.1, 0), "kitchen"),
        (t[2], 17.3, s_turn_away, (520, 1000, 0.98, 0), (560, 980, 1.08, 0), "street"),
        (17.3, t[3], s_gather, (520, 1000, 0.98, 0), (480, 980, 1.1, 0), "kitchen"),
        (t[3], 22.4, s_ing, (540, 960, 1.0, 1), (540, 940, 1.1, -1), "stage"),
        (22.4, t[4], s_ing2, (540, 960, 1.0, -1), (540, 940, 1.1, 1), "stage"),
        (t[4], 27.8, s_carry, (520, 1000, 0.98, 0), (480, 980, 1.1, 0), "dining"),
        (27.8, 29.8, s_toss_close, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (29.8, t[5], s_show, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "dining"),
        (t[5], 34.4, s_hit, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "dining"),
        (34.4, t[6], s_menu, (540, 960, 1.0, 1), (540, 940, 1.15, -1), "stage"),
        (t[6], 38.4, s_alex, close, (570, 500, 1.8, 1), "dining"),
        (38.4, t[7] + 1.9, s_brothers, (520, 1000, 0.98, 0), (560, 980, 1.08, 0), "dining"),
        (t[7] + 1.9, 43.3, s_room, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "dining"),
        (43.3, t[8], s_smug, (550, 500, 1.65, 1), (550, 490, 1.8, -1), "kitchen"),
        (t[8], t[8] + 3.1, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (t[8] + 3.1, CTA_START, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"caesar", "salad", "kitchen", "1924", "supplies", "left", "lettuce", "table", "show", "hit", "alex", "first", "packed", "answer",
       "tijuana", "food", "homepage"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 8]                    # the CTA card carries the last line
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
CARD_END = 3.0
SUB_Y, SUB_SIZE = 1330, 108             # bigger, on a dark band, inside the phone safe zone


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
        img = brand.caption(img, "*Out of food,*\nhe sold a show", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:                                                                # subtitles run from the first word, card on top, subs low
        st, text = cur[-1]
        band = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(band).rectangle((0, SUB_Y - 30, img.width, SUB_Y + SUB_SIZE + 40), fill=(10, 10, 14, 200))
        img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS), y=SUB_Y, size=SUB_SIZE)
    return img if t < CARD_END else brand.logo_bug(img)               # no mark on frame 0


LEAD_SIZE = 72


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead_size=LEAD_SIZE, sub_size=LEAD_SIZE,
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
