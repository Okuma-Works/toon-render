"""toon-27-gandhi-turban-v2 (redo of toon-27-gandhi-turban): "He won't take the turban off" (~53 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-27-gandhi-turban-v2/story.md. Sources: sources/toon-27-gandhi-turban.md.
Voice: reels/toon-27-gandhi-turban/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (young Gandhi in 1893, a caricature: a lean face, big ears, thin moustache, a white turban; a stout Durban magistrate, invented;
a newspaper editor, invented), new sets (a Durban courtroom with shafts of window light, the street outside the court, a newsroom).
Light colour: saffron (the window light, the lamps, the print-room glow). Nobody speaks but the narrator.

Usage (from toon-render/toon):  python -P scenes/toon_27_gandhi_turban_v2.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-27-gandhi-turban-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SK_G, SK_G_D = hexrgb("#c08a62"), hexrgb("#5f4380")          # Gandhi: warm brown
SK_J, SK_J_D = hexrgb("#f0b9a2"), hexrgb("#82608f")          # the magistrate: florid, pink
SK_E, SK_E_D = hexrgb("#dca682"), hexrgb("#6f5489")          # the editor: weathered tan
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#9a6a14")
GLOW = hexrgb("#fff0c4")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161b3d"), hexrgb("#0d1028")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3d2f52"), hexrgb("#241a37")
HAIR, HAIR_D = hexrgb("#14101c"), hexrgb("#0a0810")
WHISK = hexrgb("#d9d6ea")
GREY, GREY_D = hexrgb("#8a8fb0"), hexrgb("#575c82")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
BLACKC, BLACKC_D = hexrgb("#12121e"), hexrgb("#08080f")
COAT, COAT_D = hexrgb("#2b2f66"), hexrgb("#181b40")
ROBE, ROBE_D = hexrgb("#1a1a2c"), hexrgb("#0c0c18")
VEST, VEST_D = hexrgb("#3550d8"), hexrgb("#1e2f94")
SAND, SAND_D = hexrgb("#4a4678"), hexrgb("#2c2850")
PAPER, PAPER_D = hexrgb("#ecebf5"), hexrgb("#b4b3d0")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
SEA, SEA_D = hexrgb("#1a2a6e"), hexrgb("#0e1744")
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

def turban(p, seed, w=150, top=-640):
    """A wound white turban: stacked cloth bands, a dark shadow fold, a loose tail, sparkle."""
    p.reseed(seed)
    p.shape([(-w, top + 10), (-w - 14, top - 80), (-w + 20, top - 200), (-70, top - 280), (40, top - 290), (w - 10, top - 220),
             (w + 18, top - 100), (w + 4, top + 10), (0, top + 36)], PALE, w=5.4)
    p.fill([(30, top - 290), (w - 10, top - 220), (w + 18, top - 100), (w + 4, top + 10), (20, top + 30)], PALE_D, jitter=0.8, alpha=200)
    for k in range(4):
        y = top - 20 - k * 66
        p.ink([(-w + 6 - k * 4, y + 10), (-w * 0.3, y - 30 - k * 4), (w * 0.4, y - 16), (w + 6 - k * 6, y - 44)], w=4.4, color=PALE_D if k % 2 else INK,
              alpha=230 if k % 2 == 0 else 200)
    p.dash_row([(-w + 24, top - 150), (0, top - 190), (w - 24, top - 170)], spacing=14, length=6, w=2, color=BLUE_L, angle=1.2, alpha=110)
    p.ink([(-w + 4, top + 12), (0, top + 38), (w + 2, top + 10)], w=6.5)
    p.shape([(w - 30, top - 60), (w + 70, top - 20), (w + 100, top + 80), (w + 60, top + 70), (w + 30, top + 6)], PALE, w=4.4)    # the tail
    p.sparkle(-50, top - 240, 13)


def gandhi_head(expr, seed=611):
    """Young Gandhi, 1893, caricature: a lean face, huge ears, a thin moustache, large dark eyes, a tall white wound turban."""
    p = Part(1000, 1500, 500, 1300, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.8}.get(expr, 0.0)
    face = _face(0.74, chin=24 + jaw * 28)
    head_base(p, seed, face, (SK_G, SK_G_D), ear=(50, 92), ear_x=118)
    p.fill([(-70, -640), (-30, -690), (-24, -560), (-60, -520)], hexrgb("#e2ae84"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_G, SK_G_D), eye=(44, -430), mouth_y=-128, mw=28, jaw=jaw, brow_w=10, nose_w=1.25)
    p.ticks(ellipse(50, -290, 26, 24, 12), n=7, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                          # the thin moustache
        p.shape([(0, -186), (sx * 40, -198), (sx * 84, -186), (sx * 104, -164), (sx * 56, -170), (0, -170)], HAIR, w=3.4)
    p.fill(ellipse(0, -168, 70, 12, 14), SK_G_D, clip="face", jitter=0, alpha=60)
    turban(p, seed + 60, w=150, top=-630)
    return p.done()


def judge_head(expr, seed=711):
    """The magistrate (invented): a broad florid face, white mutton-chop whiskers, a bald dome with a white fringe, bushy brows, a
    monocle on a cord, a heavy jaw and a double chin."""
    p = Part(1000, 1300, 500, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.1, "joy": 0.8}.get(expr, 0.0)
    face = _face(1.14, chin=34 + jaw * 28)
    head_base(p, seed, face, (SK_J, SK_J_D), ear=(30, 54), ear_x=150)
    p.fill([(-140, -640), (-60, -690), (-50, -560), (-120, -520)], hexrgb("#ffd6c4"), clip="face", jitter=0.8)
    features(p, seed, expr, (SK_J, SK_J_D), eye=(60, -430), mouth_y=-120, mw=40, jaw=jaw, brow_w=16, nose_w=1.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 104, -280, 40, 30, 14), hexrgb("#e88a9a"), clip="face", jitter=0.6, alpha=100)
        p.ticks(ellipse(sx * 60, -390, 36, 16, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=150)
    p.ink([(-70, -60), (0, -40), (70, -60)], w=3.6, color=FINE, alpha=170)                                    # the double chin
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 130, -610), (sx * 170, -520), (sx * 190, -380), (sx * 186, -200), (sx * 150, -120), (sx * 140, -170), (sx * 150, -320),
                 (sx * 148, -480)], WHISK, w=4.4)                                                              # white mutton chops
        for k in range(4):
            p.ink([(sx * (146 + k * 10), -430 + k * 70), (sx * (156 + k * 7), -390 + k * 76)], w=2.4, color=BLUE_L, alpha=130)
        p.shape([(sx * 6, -170), (sx * 70, -190), (sx * 130, -156), (sx * 150, -108), (sx * 90, -118), (sx * 6, -132)], WHISK, w=3.8)
    p.shape([(-152, -590), (-146, -650), (-104, -630), (-100, -580)], WHISK, w=3.6)                            # the white fringe
    p.shape([(152, -590), (146, -650), (104, -630), (100, -580)], WHISK, w=3.6)
    p.ink(ellipse(60, -430, 40, 38, 18), w=4.2, color=GOLD)                                                    # monocle
    p.ink([(98, -420), (150, -260), (130, -100)], w=3, color=GOLD, alpha=210)
    p.sparkle(48, -444, 11)
    p.sparkle(-30, -690, 12)
    return p.done()


def editor_head(expr, seed=811):
    """The newspaper editor (invented): a long, tired face, a big beaked nose, grey stubble, a green-blue eyeshade, a pencil behind the ear."""
    p = Part(900, 1300, 450, 1100, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.9}.get(expr, 0.0)
    face = _face(0.86, chin=28 + jaw * 28)
    head_base(p, seed, face, (SK_E, SK_E_D), ear=(36, 64), ear_x=124)
    features(p, seed, expr, (SK_E, SK_E_D), eye=(50, -420), mouth_y=-116, mw=32, jaw=jaw, brow_w=9, nose_w=1.9)
    p.dots([(-80, -180), (80, -180), (90, -60), (-90, -60)], n=34, r=(1.6, 3), color=FINE, alpha=150)       # stubble
    p.ticks(ellipse(52, -270, 28, 24, 12), n=7, length=(3, 6), w=1.6, color=FINE, alpha=130)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-136, -560), (-120, -640), (0, -660), (120, -640), (136, -560), (0, -520)], BLUE_D, w=4.6)     # the eyeshade
    p.fill([(30, -640), (126, -640), (138, -560), (30, -524)], BLUE, jitter=0.7, alpha=180)
    p.ink([(-120, -600), (0, -578), (122, -600)], w=3, color=BLUE_L, alpha=160)
    p.shape([(-142, -560), (-176, -420), (-150, -330), (-126, -360), (-130, -480)], HAIR, w=3.6)              # grey side hair
    p.ink([(-146, -440), (-190, -520)], w=7, color=GOLD)                                                      # the pencil
    p.sparkle(-60, -634, 11)
    return p.done()


def body(kind, seed):
    """'gandhi' = a lean dark frock coat with a white shirt and thin tie; 'judge' = a wide black coat, a stiff high white collar, a watch
    chain; 'editor' = shirt-sleeves, a striped waistcoat, sleeve garters and an ink-stained apron. Pivot = neck."""
    p = Part(900, 1100, 450, 90, seed=seed, pivot=(0, 0))
    sk = {"gandhi": (SK_G, SK_G_D), "judge": (SK_J, SK_J_D), "editor": (SK_E, SK_E_D)}[kind]
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], sk[1], w=4)
    if kind == "gandhi":
        b = [(-40, 20), (-200, 70), (-260, 190), (-270, 700), (-290, 1000), (290, 1000), (270, 700), (260, 190), (200, 70), (40, 20)]
        col, col_d = COAT, COAT_D
    elif kind == "judge":
        b = [(-48, 20), (-240, 70), (-340, 190), (-370, 700), (-390, 1000), (390, 1000), (370, 700), (340, 190), (240, 70), (48, 20)]
        col, col_d = ROBE, ROBE_D
    else:
        b = [(-44, 20), (-220, 70), (-300, 190), (-320, 700), (-340, 1000), (340, 1000), (320, 700), (300, 190), (220, 70), (44, 20)]
        col, col_d = PALE, PALE_D
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (470, 0), (470, 1020), (20, 1020), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "gandhi":
        p.shape([(-90, 30), (90, 30), (80, 900), (-80, 900)], PALE, w=4.4)                                        # the shirt front
        p.shape([(-64, 8), (64, 8), (60, 70), (-60, 70)], PALE, w=3.6)                                           # collar
        p.shape([(-14, 70), (14, 70), (22, 320), (0, 346), (-22, 320)], BLACKC, w=3.6)                           # thin tie
        p.shape([(-200, 80), (-96, 36), (-110, 760), (-236, 790)], col_d, w=4.4)                                 # long lapels
        p.shape([(200, 80), (96, 36), (110, 760), (236, 790)], col_d, w=4.4)
        for k in range(5):
            p.ink([(-250, 200 + k * 140), (250, 204 + k * 140)], w=2.2, color=BLUE_L, alpha=70)
        for y in (520, 640, 760):
            p.shape(ellipse(0, y, 11, 11, 10), INK, w=2)
        p.sparkle(150, 170, 11)
    elif kind == "judge":
        p.shape([(-110, 30), (110, 30), (100, 900), (-100, 900)], PALE, w=4.4)
        p.shape([(-76, 4), (76, 4), (70, 86), (-70, 86)], PALE, w=3.8)                                           # stiff high collar
        p.shape([(-30, 84), (30, 84), (0, 130)], BLUE, w=3.4)                                                    # cravat
        p.shape([(-250, 80), (-110, 36), (-120, 720), (-300, 760)], col_d, w=4.4)
        p.shape([(250, 80), (110, 36), (120, 720), (300, 760)], col_d, w=4.4)
        p.dash_row([(-280, 300), (-200, 300), (-170, 560)], spacing=14, length=7, w=2, color=BLUE_L, angle=1.3, alpha=90)
        p.ink([(-70, 480), (-30, 540), (14, 548), (54, 538), (82, 480)], w=5, color=LIGHT)                       # watch chain
        p.sparkle(-20, 544, 13)
        for y in (580, 720, 860):
            p.shape(ellipse(0, y, 13, 13, 10), GOLD, w=2.4)
    else:
        for k in range(8):                                                                                       # striped waistcoat
            x = -150 + k * 42
            p.ink([(x, 100), (x * 1.05, 900)], w=3, color=BLUE_L, alpha=140)
        p.shape([(-170, 60), (-60, 36), (-70, 700), (-190, 720)], VEST, w=4.4)
        p.shape([(170, 60), (60, 36), (70, 700), (190, 720)], VEST_D, w=4.4)
        p.shape([(-200, 360), (200, 360), (230, 1000), (-230, 1000)], WOOD, w=4.6)                              # the apron
        p.dots([(-190, 420), (190, 420), (210, 940), (-210, 940)], n=40, r=(2.4, 5), color=BLACKC, alpha=170)
        p.ink([(-200, 362), (-110, 70)], w=5, color=LIGHT)
        p.ink([(200, 362), (110, 70)], w=5, color=LIGHT)
        for sx in (-1, 1):
            p.ink([(sx * 300, 440), (sx * 336, 450)], w=14, color=GOLD)                                          # sleeve garters
        p.sparkle(-90, 120, 11)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def courtroom(seed=301):
    """A Durban courtroom: dark panelled wall, three tall arched windows throwing saffron shafts, a gilt crest over the bench, pews on the
    right, a heavy door at the far right standing open on bright light, plank floor."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 500), (-480, 500)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    for wx in (-300, 300, 900):                                                                                 # tall arched windows
        p.reseed(seed + wx)
        p.shape([(wx, 640), (wx, 160), (wx + 40, 70), (wx + 130, 30), (wx + 220, 70), (wx + 260, 160), (wx + 260, 640)], SKY, w=6)
        p.fill([(wx + 14, 620), (wx + 14, 170), (wx + 130, 60), (wx + 246, 170), (wx + 246, 620)], GLOW, jitter=0, alpha=210)
        p.ink([(wx + 130, 40), (wx + 130, 636)], w=4)
        p.ink([(wx + 6, 330), (wx + 254, 330)], w=4)
        p.sparkle(wx + 60, 150, 14)
        p.fill([(wx + 20, 640), (wx + 240, 640), (wx + 520, 1380), (wx + 180, 1380)], LIGHT, clip="wall", jitter=0, alpha=34)   # the shaft
    p.shape([(-500, 700), (1600, 700), (1600, 900), (-500, 900)], WOOD_D, w=5)                                  # the panelling
    for x in range(-460, 1600, 130):
        p.ink([(x, 706), (x + 4, 896)], w=3, color=FINE, alpha=160)
    p.ink([(-500, 700), (1600, 704)], w=9, color=WOOD)
    p.shape([(40, 220), (320, 220), (320, 400), (180, 470), (40, 400)], GOLD, w=6)                              # the crest over the bench
    p.shape([(66, 246), (294, 246), (294, 390), (180, 446), (66, 390)], BLUE_D, w=4)
    p.ink([(180, 246), (180, 446)], w=5, color=GOLD)
    p.ink([(66, 316), (294, 316)], w=5, color=GOLD)
    p.sparkle(110, 276, 16)
    for r, y in enumerate((760, 840)):                                                                          # pews
        p.shape(box(820 + r * 40, y, 1180 + r * 40, y + 80, 8), WOOD, w=5)
        p.ink([(830 + r * 40, y + 12), (1170 + r * 40, y + 12)], w=3, color=FINE, alpha=170)
    p.shape([(1260, 400), (1260, 900), (1520, 900), (1520, 400), (1400, 340)], BLACKC, w=7)                     # the open door
    p.shape([(1280, 420), (1280, 900), (1380, 900), (1380, 420), (1330, 390)], LIGHT, w=5)
    p.fill([(1290, 440), (1370, 440), (1370, 900), (1290, 900)], GLOW, jitter=0, alpha=210)
    p.shape([(1380, 400), (1500, 430), (1500, 900), (1380, 900)], WOOD, w=6)
    p.sparkle(1320, 480, 18)
    floor = [(-500, 880), (1600, 880), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 880), (1620, 880), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    for r in range(8):
        y = 920 + r * r * 9 + r * 20
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
    for x in range(-420, 1600, 190):
        p.ink([(x, 884), (x * 1.5 - 220, 1580)], w=2.4, color=FINE, alpha=120, taper=(0.02, 0.02))
    p.fill([(1260, 880), (1520, 880), (1100, 1400), (700, 1400)], LIGHT, clip="floor", jitter=0, alpha=28)     # door light on the floor
    return p.done()


def durban_street(seed=321):
    """The street outside the court: a pale-stone court front with a grand arched door and steps under a COURT sign, palms, a gas lamp,
    a pale moon, cobbles."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    p.dots([(-480, -100), (1580, -100), (1580, 500), (-480, 500)], n=90, r=(2, 3.4), color=BLUE_L, alpha=60)
    p.shape(ellipse(1180, 110, 70, 70, 30), PALE, w=4)
    cx = 300                                                                                                    # the court front
    p.shape([(cx - 300, 880), (cx - 300, 260), (cx + 760, 260), (cx + 760, 880)], SAND, w=6.4)
    p.fill([(cx + 380, 260), (cx + 770, 260), (cx + 770, 880), (cx + 240, 880)], SAND_D, jitter=0.7, alpha=210)
    p.shape([(cx - 340, 260), (cx + 230, 150), (cx + 800, 260)], SAND_D, w=6)                                   # pediment
    for k in range(5):
        x = cx - 220 + k * 220
        p.shape([(x, 880), (x, 330), (x + 60, 330), (x + 60, 880)], PALE_D, w=4.6)                              # columns
        p.ink([(x + 14, 340), (x + 16, 870)], w=3, color=FINE, alpha=140)
    p.shape([(cx + 100, 880), (cx + 100, 520), (cx + 160, 450), (cx + 330, 450), (cx + 390, 520), (cx + 390, 880)], BLACKC, w=6)   # the door
    p.fill([(cx + 120, 870), (cx + 120, 530), (cx + 170, 470), (cx + 320, 470), (cx + 370, 530), (cx + 370, 870)], LIGHT, jitter=0, alpha=230)
    p.fill(ellipse(cx + 245, 700, 250, 360, 24), LIGHT, jitter=0, alpha=30)
    p.ink([(cx + 245, 470), (cx + 245, 870)], w=5)
    p.sparkle(cx + 160, 560, 18)
    p.shape(box(cx + 120, 360, cx + 370, 420, 6), WOOD_D, w=4)
    label(p, cx + 245, 392, "COURT", 46, GLOW)
    for k in range(4):                                                                                          # steps
        p.shape([(cx + 60 - k * 36, 880 + k * 28), (cx + 430 + k * 36, 880 + k * 28), (cx + 430 + k * 36, 908 + k * 28),
                 (cx + 60 - k * 36, 908 + k * 28)], PALE_D if k % 2 else PALE, w=4)
    for px in (-250, 1250):                                                                                     # palms
        p.ink([(px, 900), (px + 30, 540), (px + 10, 330)], w=26, color=GREY_D)
        for a in (-2.6, -2.0, -1.2, -0.5, 0.3, 1.0):
            e = (px + 10 + 190 * math.cos(a), 330 + 150 * math.sin(a) + 60)
            p.shape(tube([(px + 10, 330), ((px + 10 + e[0]) / 2, 280), e], [30, 26, 4]), BLUE_D, w=3.4)
    p.ink([(1520, 880), (1520, 290)], w=14, color=IRON)                                                         # the gas lamp
    p.shape(box(1480, 210, 1560, 300, 8), GLOW, w=5)
    p.fill(ellipse(1520, 260, 230, 190, 24), LIGHT, jitter=0, alpha=44)
    p.sparkle(1504, 244, 16)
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


def newsroom(seed=341):
    """A newsroom: a dark wall of pigeonholes stuffed with paper, a big iron press with a wheel and a lever, a drying line of printed
    sheets, a desk lamp glowing saffron, plank floor."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WOOD_D, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#150f24"), clip="wall", jitter=1.0)
    for x in range(-440, 1600, 110):
        p.ink([(x, -100), (x + 6, 1560)], w=3, color=FINE, alpha=130, taper=(0.02, 0.02))
    for r in range(3):                                                                                          # the pigeonholes
        for c in range(7):
            x, y = -60 + c * 120, 140 + r * 130
            p.reseed(seed + r * 9 + c)
            p.shape(box(x, y, x + 100, y + 110, 6), BLACKC, w=4)
            p.shape([(x + 12, y + 30), (x + 84, y + 24), (x + 88, y + 100), (x + 10, y + 104)], PAPER if (r + c) % 2 else PAPER_D, w=3)
            p.ink([(x + 22, y + 50), (x + 76, y + 46)], w=2, color=FINE, alpha=170)
    p.ink([(-400, 560), (1500, 600)], w=4, color=IRON)                                                          # the drying line
    for k in range(6):
        x = -280 + k * 280
        p.shape([(x, 590 + k * 6), (x + 130, 590 + k * 6), (x + 126, 770 + k * 6), (x + 4, 774 + k * 6)], PAPER if k % 2 else PAPER_D, w=4)
        p.dash_row([(x + 14, 640 + k * 6), (x + 112, 640 + k * 6)], spacing=10, length=6, w=2.2, color=BLACKC, angle=1.4, alpha=200)
        p.dash_row([(x + 14, 690 + k * 6), (x + 112, 690 + k * 6)], spacing=10, length=6, w=2.2, color=BLACKC, angle=1.4, alpha=200)
    px = 640                                                                                                    # the iron press
    p.shape([(px, 760), (px + 560, 760), (px + 600, 1240), (px - 40, 1240)], IRON, w=7)
    p.fill([(px + 300, 760), (px + 560, 760), (px + 604, 1240), (px + 260, 1240)], IRON_D, jitter=0.7, alpha=220)
    p.shape(box(px - 20, 700, px + 580, 790, 10), IRON_D, w=6)
    p.ink([(px + 60, 760), (px + 60, 400)], w=36, color=IRON)
    p.ink([(px + 500, 760), (px + 500, 400)], w=36, color=IRON)
    p.shape(box(px + 20, 360, px + 540, 440, 10), IRON_D, w=6)
    p.shape(ellipse(px + 280, 400, 80, 80, 30), IRON, w=6)
    for k in range(6):
        a = k * math.pi / 3
        p.ink([(px + 280, 400), (px + 280 + 150 * math.cos(a), 400 + 150 * math.sin(a))], w=9, color=GREY_D)
    p.sparkle(px + 90, 740, 16)
    lx = 200                                                                                                    # the desk lamp
    p.shape([(lx - 130, 1240), (lx + 130, 1240), (lx + 160, 1360), (lx - 160, 1360)], WOOD, w=6)
    p.ink([(lx, 1240), (lx + 30, 1020), (lx + 90, 940)], w=12, color=GOLD)
    p.shape([(lx + 40, 900), (lx + 160, 900), (lx + 200, 990), (lx + 20, 990)], LIGHT, w=5)
    p.fill(ellipse(lx + 110, 990, 70, 40, 14), GLOW, jitter=0, alpha=220)
    p.fill(ellipse(lx + 110, 1100, 420, 380, 30), LIGHT, jitter=0, alpha=30)
    p.sparkle(lx + 90, 920, 18)
    floor = [(-500, 1240), (1600, 1240), (1600, 1580), (-500, 1580)]
    p.mask("floor", floor, jitter=0.3)
    p.fill(floor, STONE, jitter=0, smooth=False)
    p.fill([(760, 1240), (1620, 1240), (1620, 1600), (420, 1600)], STONE_D, clip="floor", jitter=1.0)
    for r in range(4):
        y = 1280 + r * 70
        p.ink([(-480, y), (1580, y + 2)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
    return p.done()


def bench(seed=391):
    """The judge's bench, in front of the magistrate: a heavy panelled desk front, a gilt rail, saffron on the top edge."""
    p = Part(1500, 700, 250, 60, seed=seed)
    top = [(-240, 140), (1240, 140), (1240, 640), (-240, 640)]
    p.mask("c", top, jitter=0.3)
    p.fill(top, WOOD, jitter=0, smooth=False)
    p.fill([(640, 130), (1260, 130), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, x in enumerate(range(-160, 1240, 280)):
        p.reseed(seed + i)
        p.shape(box(x, 220, x + 220, 580, 14), WOOD_D, w=4.6)
        p.ticks([(x + 10, 230), (x + 210, 230), (x + 210, 570), (x + 10, 570)], n=16, length=(6, 14), w=1.6, angle=0.05, color=FINE, alpha=160)
    p.outline(top, w=5.5)
    p.shape([(-260, 110), (1260, 110), (1260, 154), (-260, 154)], GOLD, w=5)
    p.fill([(-250, 154), (1250, 154), (1230, 184), (-230, 184)], BLUE_D, jitter=0.5, alpha=170)
    p.fill(ellipse(400, 128, 380, 14, 18), GLOW, jitter=0, alpha=70)
    p.sparkle(120, 126, 14)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def turban_prop(seed=1101):
    """The turban alone: a big wound white cloth with a loose tail, dark folds, a sparkle."""
    p = Part(900, 760, 450, 520, seed=seed)
    turban(p, seed, w=260, top=-20)
    p.dash_row([(-200, -60), (200, -80)], spacing=14, length=7, w=2.6, color=BLUE_D, angle=1.3, alpha=150)
    return p.done()


def gavel(seed=1111):
    """A wooden gavel on its block: a barrel head, a short handle, a round block, a saffron glint."""
    p = Part(900, 640, 450, 320, seed=seed, pivot=(0, 0))
    p.shape(box(-300, 200, 300, 300, 18), WOOD, w=7)
    p.shape(ellipse(0, 170, 190, 40, 24), WOOD_D, w=5)
    p.shape(box(-200, -140, 200, 20, 24), WOOD, w=7.4)
    p.fill([(60, -140), (200, -140), (202, 20), (30, 20)], WOOD_D, jitter=0.7, alpha=220)
    for x in (-150, 150):
        p.ink([(x, -138), (x, 18)], w=8, color=GOLD)
    p.ink([(0, 20), (0, 220)], w=40, color=WOOD)
    p.ink([(-18, 24), (-18, 216)], w=5, color=FINE, alpha=150)
    p.ticks([(-180, -120), (180, -120), (180, 0), (-180, 0)], n=14, length=(5, 12), w=1.6, angle=0.05, color=FINE, alpha=170)
    p.sparkle(-190, -110, 18)
    return p.done()


def ship(seed=1121):
    """A steamship on dark water: black hull with a saffron stripe, two funnels with smoke, a bridge, lit portholes, a mast and flag."""
    p = Part(1100, 760, 550, 420, seed=seed)
    p.shape([(-460, 100), (460, 100), (400, 260), (-380, 260)], BLACKC, w=7)
    p.fill([(100, 100), (462, 100), (402, 262), (40, 262)], BLACKC_D, jitter=0.5, alpha=220)
    p.ink([(-440, 130), (440, 130)], w=10, color=LIGHT)
    for k in range(9):
        p.shape(ellipse(-340 + k * 82, 184, 14, 14, 10), GLOW, w=3)
    p.shape(box(-300, -60, 300, 100, 12), PALE, w=6)
    p.shape(box(-200, -150, 180, -60, 10), PALE_D, w=5.4)
    for x in (-260, -140, -20, 100, 220):
        p.shape(box(x, -30, x + 46, 40, 6), SKY if x % 2 else LIGHT, w=3.4)
    for fx in (-120, 60):
        p.shape([(fx, -150), (fx + 76, -150), (fx + 70, -290), (fx + 6, -290)], BLUE, w=5.4)
        p.ink([(fx + 4, -270), (fx + 72, -270)], w=8, color=LIGHT)
    p.ink([(250, -60), (250, -330)], w=7, color=IRON)
    p.shape([(254, -326), (360, -300), (254, -270)], LIGHT, w=4)
    p.fill(ellipse(-60, -340, 90, 60, 16), PALE_D, jitter=0, alpha=120)
    p.fill(ellipse(90, -380, 100, 70, 16), PALE_D, jitter=0, alpha=90)
    p.shape([(-540, 250), (-420, 220), (-300, 270), (-180, 224), (-60, 272), (60, 226), (180, 270), (300, 224), (420, 268), (540, 232), (540, 330),
             (-540, 330)], SEA, w=5)
    p.dash_row([(-500, 300), (500, 300)], spacing=22, length=10, w=3, color=BLUE_L, angle=0.1, alpha=150)
    p.sparkle(-380, -90, 16)
    return p.done()


def letter(seed=1131):
    """A handwritten letter: a pale sheet of ruled lines and a heading scrawl, a quill pen leaning on a glinting inkwell."""
    p = Part(900, 860, 450, 430, seed=seed)
    p.shape([(-300, -380), (260, -390), (290, 340), (-280, 360)], PAPER, w=7)
    p.fill([(60, -386), (262, -390), (290, 340), (20, 352)], PAPER_D, jitter=0.7, alpha=170)
    p.ink([(-230, -300), (-110, -310), (20, -296)], w=7, color=BLUE_D)
    for k in range(9):
        y = -210 + k * 62
        p.ink([(-230, y), (-60 + (k % 3) * 40, y - 6), (180 - (k % 2) * 70, y + 2)], w=5, color=BLUE_D if k % 2 else INK, alpha=220)
    p.ink([(-230, 330), (-60, 300), (90, 324)], w=8, color=BLUE_D)
    p.shape(ellipse(260, 260, 90, 86, 24), BLACKC, w=6)
    p.fill(ellipse(260, 240, 52, 30, 16), BLUE, jitter=0, alpha=230)
    p.sparkle(232, 226, 16)
    p.shape([(240, 230), (400, -200), (440, -230), (300, 250)], PALE, w=5)
    p.fill([(380, -210), (440, -230), (430, -330)], PALE_D, jitter=0, alpha=200)
    return p.done()


def newspaper(seed=1141, head=True):
    """A front page: a masthead, a screaming headline UNWELCOME VISITOR, a woodcut of a turban, ruled columns of small type."""
    p = Part(800, 1000, 400, 500, seed=seed)
    p.shape([(-330, -460), (320, -470), (340, 460), (-320, 470)], PAPER, w=7)
    p.fill([(60, -466), (322, -470), (340, 460), (30, 468)], PAPER_D, jitter=0.7, alpha=150)
    label(p, 0, -400, "THE DAILY NEWS", 52, INK)
    p.ink([(-290, -350), (290, -354)], w=6, color=INK)
    if head:
        label(p, 0, -270, "UNWELCOME", 84, INK)
        label(p, 0, -170, "VISITOR", 98, BLUE_D)
        p.ink([(-290, -100), (290, -96)], w=4, color=INK)
    else:
        p.shape(box(-290, -320, 290, -130, 4), INK, w=4)
    p.shape(box(-290, -70, -40, 150, 4), PAPER_D, w=4.4)
    p.shape(ellipse(-165, 40, 70, 74, 20), SK_G, w=4)
    p.shape([(-230, -10), (-200, -90), (-110, -92), (-90, -6), (-130, 10)], PALE, w=4)
    for k in range(9):
        y = -60 + k * 30
        p.dash_row([(-8, y), (290, y)], spacing=9, length=5, w=2.2, color=BLACKC, angle=1.4, alpha=210)
    for k in range(7):
        y = 190 + k * 36
        p.dash_row([(-290, y), (290, y)], spacing=9, length=5, w=2.2, color=BLACKC, angle=1.4, alpha=210)
    p.sparkle(-280, -440, 14)
    return p.done()


def sign_arrow(seed=1151):
    """A hand-lettered wooden board COURT with an ultramarine arrow pointing out and a saffron rim (for the walk-out)."""
    p = Part(800, 520, 400, 260, seed=seed)
    p.shape([(-340, -200), (320, -210), (350, 200), (-330, 210)], WOOD, w=8)
    p.shape([(-300, -160), (290, -170), (310, 160), (-290, 170)], BLACKC, w=5)
    label(p, -40, -50, "OUT", 150, GLOW)
    p.shape([(60, 80), (180, 80), (180, 30), (300, 110), (180, 190), (180, 140), (60, 140)], LIGHT, w=5)
    p.sparkle(-270, -140, 16)
    return p.done()


def shade(seed=1201):
    p = Part(240, 320, 120, 200, seed=seed)
    p.fill(ellipse(0, 0, 54, 100, 20), PALE, jitter=0, alpha=130)
    return p.done().blurred(14)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h": {"gandhi": {e: gandhi_head(e) for e in EXPRS}, "judge": {e: judge_head(e) for e in EXPRS},
              "editor": {e: editor_head(e) for e in EXPRS}},
        "b": {k: body(k, 231 + i) for i, k in enumerate(("gandhi", "judge", "editor"))},
        "a": {
            "gandhi": arm(COAT, COAT_D, (SK_G, SK_G_D), seed=541, cuff=True),
            "judge": arm(ROBE, ROBE_D, (SK_J, SK_J_D), seed=551, cuff=True),
            "editor": arm(PALE, PALE_D, (SK_E, SK_E_D), seed=561, cuff=False),
        },
        "court": courtroom(), "street": durban_street(), "news": newsroom(), "bench": bench(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "turban": turban_prop(), "gavel": gavel(), "ship": ship(), "letter": letter(), "paper": newspaper(), "paper2": newspaper(1161, False),
        "out": sign_arrow(), "steam": shade(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("court", "street", "news"):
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


def court_set(P, t, blurred=False):
    return [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(560, 700), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.6))]


def street_set(P, t, blurred=False):
    return [Draw(P["street_b"] if blurred else P["street"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(700, 640), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.6))]


def news_set(P, t, blurred=False):
    return [Draw(P["news_b"] if blurred else P["news"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(420, 1000), depth=0.62, alpha=0.26 + 0.04 * math.sin(t * 3.1))]


def hand_pos(at, scale=1.0, flip=False, pose=0.0):
    """Where the open hand of person() ends up on the canvas (for a held prop)."""
    th = math.radians(80 - 120 * pose)
    bx, by = 250 + 370 * math.cos(th), 160 + 370 * math.sin(th)
    return (at[0] + (-1 if flip else 1) * scale * bx, at[1] + scale * by)


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def bench_on(P, x=-120, y=960, s=0.6):
    return Draw(P["bench"], T(x, y) @ S(s), depth=0.95)


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location) — times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 9 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8
JA, GA = (310, 850), (800, 1000)                        # the magistrate behind his bench; Gandhi standing before it


def shots(P):
    def s_hook(t, k):            # frame 0: the magistrate's finger jabs at the turban, the gavel up, Gandhi still
        j = 0.9 + 0.08 * math.sin(t * 14)
        h = hand_pos(JA, 0.74, False, j)
        return court_set(P, t) + person(P, "judge", t, "anger", at=JA, scale=0.74, arm_pose=j, blinkable=False, lean=-1 + 2 * math.sin(t * 12)) + \
            person(P, "gandhi", t, "shock" if t > 0.8 else "neutral", at=GA, scale=0.66, flip=True, blinkable=False, lean=1 - 2 * pulse(t, 1.0)) + \
            [bench_on(P), Draw(P["gavel"], T(h[0] - 170, h[1] - 330 + 20 * math.sin(t * 14)) @ Rot(-30 + 14 * math.sin(t * 14)) @ S(0.3), depth=1.1)]

    def s_turban(t, k):          # the turban alone, a saffron glint, wobbling like it is being stared at
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["turban"], T(540, 1000 + (1 - a) * 700) @ Rot(2 * math.sin(t * 3.2)) @ S(1.1 + 0.12 * k))]

    def s_judge_stare(t, k):     # the magistrate's close stare, monocle glinting
        return court_set(P, t, blurred=True) + person(P, "judge", t, "anger" if k > 0.5 else "neutral", at=(540, 800), blinkable=False,
                                                       lean=-1 + 2 * math.sin(k * 5), pop=pulse(k * 2.0, 0.025))

    def s_gavel(t, k):           # the gavel comes down
        a = ease(min(1, k * 2.5))
        return stage_set(P, t) + [Draw(P["gavel"], T(540, 960) @ Rot(-18 + 22 * ease(min(1, k * 2.5))) @ S(1.3 + 0.1 * k)),
                                  Draw(P["steam"], T(540, 940) @ S(1.5 + 4 * a), depth=1.1, alpha=0.5 * (1 - a))]

    def s_order(t, k):           # wide: he orders it off; Gandhi does not move
        return court_set(P, t) + person(P, "judge", t, "anger", at=JA, scale=0.74, arm_pose=0.95 - 0.1 * math.sin(k * 8), blinkable=False,
                                         lean=-2 + 3 * k) + \
            person(P, "gandhi", t, "neutral" if k < 0.6 else "shock", at=GA, scale=0.66, flip=True, blinkable=False, lean=1) + [bench_on(P)]

    def s_gandhi_calm(t, k):     # Gandhi close, the turban tall, taking it in
        return court_set(P, t, blurred=True) + person(P, "gandhi", t, "neutral" if k < 0.5 else "shock", at=(540, 940), blinkable=False,
                                                       pop=pulse(max(0, k - 0.5) * 2.2, 0.04), lean=1 - 2 * k)

    def s_ship(t, k):            # the steamship that brought him
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["ship"], T(540 - 90 + 180 * k, 980 + (1 - a) * 700 + 8 * math.sin(t * 2.2)) @ Rot(2 * math.sin(t * 1.6))
                                       @ S(0.95 + 0.06 * k))]

    def s_no(t, k):              # "He says no": firm, one palm up
        return court_set(P, t, blurred=True) + person(P, "gandhi", t, "anger" if k > 0.2 else "neutral", at=(540, 940), blinkable=False,
                                                       arm_pose=0.9 * ease(min(1, k * 3)), pop=pulse(k * 2.4, 0.04), lean=-2 + 4 * k)

    def s_walkout(t, k):         # he walks out through the door, turban on; the magistrate stands shocked
        at = (420 + 880 * ease(k), 1000)
        return court_set(P, t) + person(P, "judge", t, "shock", at=JA, scale=0.74, arm_pose=0.9, blinkable=False, lean=-2) + [bench_on(P)] + \
            person(P, "gandhi", t, "anger" if k < 0.5 else "neutral", at=at, scale=0.66, blinkable=False, lean=3 * math.sin(t * 7))

    def s_letter(t, k):          # the letter, written line by line
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["letter"], T(540, 980 + (1 - a) * 700) @ Rot(-4 + 4 * a + math.sin(t * 2)) @ S(1.15 + 0.08 * k))]

    def s_hand_over(t, k):       # newsroom wide: Gandhi hands his letter to the editor
        a = ease(min(1, k * 1.6))
        EA, GA2 = (280, 980), (800, 1000)
        h = hand_pos(GA2, 0.66, True, 0.6)
        return news_set(P, t) + person(P, "editor", t, "neutral" if k < 0.5 else "shock", at=EA, scale=0.7, arm_pose=0.15, blinkable=False,
                                       lean=1) + \
            person(P, "gandhi", t, "neutral", at=GA2, scale=0.66, flip=True, arm_pose=0.6, blinkable=False, lean=-1) + [
            Draw(P["letter"], T(h[0] - 330 * a * 0.6, h[1] - 20) @ Rot(-14) @ S(0.22), depth=1.1)]

    def s_paper(t, k):           # the headline lands
        a = spring(k * 2.4)
        return stage_set(P, t) + [Draw(P["paper"], T(540, 980 + (1 - a) * 760) @ Rot(-6 + 6 * a + math.sin(t * 1.8)) @ S(1.1 + 0.08 * k))]

    def s_editor(t, k):          # the editor, pleased with the headline
        return news_set(P, t, blurred=True) + person(P, "editor", t, "smug" if k < 0.6 else "joy", at=(540, 820), blinkable=False,
                                                      pop=pulse(max(0, k - 0.5) * 2.0, 0.05), lean=-2 + 3 * k)

    def s_gandhi_surprise(t, k):  # Gandhi reads it: shock, then a flicker of a smile
        return street_set(P, t, blurred=True) + person(P, "gandhi", t, "shock" if k < 0.55 else "joy", at=(540, 940), blinkable=False,
                                                        pop=pulse(max(0, k - 0.5) * 2.4, 0.05), lean=2 - 3 * k)

    def s_fan(t, k):             # the headline, on copy after copy
        a = spring(k * 2.0)
        out = stage_set(P, t)
        for i, (dx, rot) in enumerate(((-300, -24), (-150, -12), (0, 0), (150, 12), (300, 24))):
            d = ease(min(1, max(0, k * 3 - i * 0.25)))
            out.append(Draw(P["paper" if i % 2 == 0 else "paper2"], T(540 + dx * d, 1000 + (1 - d) * 760 + 18 * abs(dx) / 300) @ Rot(rot * d)
                            @ S(0.62), depth=1.0 + i * 0.01))
        return out

    def s_street_wide(t, k):     # wide: one cheers, one scowls, Gandhi between them
        a = spring(k * 2.0)
        return street_set(P, t) + person(P, "editor", t, "joy", at=(190, 1000), scale=0.62, arm_pose=0.6 + 0.2 * math.sin(t * 5), blinkable=False,
                                         lean=2) + \
            person(P, "judge", t, "anger", at=(900, 1000), scale=0.64, flip=True, arm_pose=0.5, blinkable=False, lean=-2) + \
            person(P, "gandhi", t, "neutral", at=(545, 1030), scale=0.66, blinkable=True, lean=0.5 * math.sin(t * 2))

    def s_judge_mad(t, k):       # "has a nerve"
        return street_set(P, t, blurred=True) + person(P, "judge", t, "anger", at=(540, 800), blinkable=False,
                                                        pop=pulse(k * 2.2, 0.05), lean=2 - 3 * k)

    def s_gandhi_smug(t, k):     # he keeps the turban on
        return street_set(P, t, blurred=True) + person(P, "gandhi", t, "smug", at=(540, 940), pop=pulse(k * 2.2, 0.04), lean=-2 + 3 * k,
                                                        blinkable=False)

    def s_ship_leave(t, k):      # the end of the stay: the ship sails on
        a = spring(k * 2.0)
        return stage_set(P, t) + [Draw(P["ship"], T(540 + 500 * ease(k) - 120, 980 + (1 - a) * 700 + 8 * math.sin(t * 2.2)) @ Rot(2 * math.sin(t * 1.6))
                                       @ S(0.9))]

    def s_judged(t, k):          # wide courtroom: judged before a word
        return court_set(P, t) + person(P, "judge", t, "smug" if k > 0.35 else "neutral", at=JA, scale=0.74, arm_pose=0.3, blinkable=False,
                                         lean=-1 + 2 * k) + \
            person(P, "gandhi", t, "smug", at=GA, scale=0.66, flip=True, blinkable=False, lean=1) + [bench_on(P)]

    def s_homepage(t, k):
        n = min(5, int(k * 8))
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_pair(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["plinth"], T(540, 1270)), Draw(P["home"][6], T(540, 880) @ S(0.62 + 0.04 * k)),
                                                Draw(P["turban"], T(540, 1180 + (1 - a) * 700) @ S(0.34) @ Rot(-2))]

    def s_home_close(t, k):
        a = spring(k * 2.0)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][6], T(540, 900 + (1 - a) * 500 + 6 * math.sin(t * 2)) @ Rot(-1.5 + 1.5 * math.sin(t * 1.4)) @ S(0.78))]

    close = (560, 540, 1.65, 1)
    t = [L[i][0] for i in range(10)]
    return [
        (0.0, 1.8, s_hook, (600, 800, 1.12, 0), (520, 800, 1.3, 0), "court"),
        (1.8, 3.6, s_gandhi_calm, (540, 700, 1.3, -1), (540, 680, 1.4, 1), "court"),
        (3.6, t[1], s_judge_stare, close, (540, 520, 1.82, -1), "court"),
        (t[1], 7.5, s_gavel, (540, 980, 1.0, 1), (540, 960, 1.12, -1), "stage"),
        (7.5, t[2], s_order, (540, 1000, 1.0, 0), (580, 960, 1.14, 0), "court"),
        (t[2], 10.6, s_gandhi_calm, (540, 700, 1.3, -1), (540, 680, 1.4, 1), "court"),
        (10.6, t[3], s_ship, (540, 960, 1.0, 1), (540, 940, 1.14, -1), "stage"),
        (t[3], 14.8, s_no, (540, 700, 1.3, 1), (560, 680, 1.42, -1), "court"),
        (14.8, t[4], s_walkout, (500, 1000, 1.0, 0), (860, 960, 1.1, 0), "court"),
        (t[4], 18.4, s_letter, (540, 960, 1.0, -1), (540, 940, 1.15, 1), "stage"),
        (18.4, t[5], s_hand_over, (540, 1000, 0.98, 0), (560, 980, 1.1, 0), "news"),
        (t[5], 22.5, s_paper, (540, 960, 1.0, 1), (540, 940, 1.14, -1), "stage"),
        (22.5, t[6], s_editor, (550, 560, 1.6, -1), (550, 540, 1.78, 1), "news"),
        (t[6], 27.0, s_gandhi_surprise, (540, 700, 1.3, 1), (540, 680, 1.42, -1), "street"),
        (27.0, t[7], s_fan, (540, 980, 1.0, -1), (540, 960, 1.16, 1), "stage"),
        (t[7], 33.4, s_judged, (520, 1000, 0.98, 0), (560, 980, 1.1, 0), "court"),
        (33.4, t[8], s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (t[8], 40.3, s_pair, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (40.3, CTA_START, s_home_close, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"turban", "gandhi", "durban", "1893", "no", "unwelcome", "visitor", "advertisement", "newspapers", "papers", "orders", "walks",
       "judged", "homepage", "first", "nerve"}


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
SUB_Y, SUB_SIZE = 1440, 112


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
        ImageDraw.Draw(band).rectangle((0, 70, img.width, 320), fill=(10, 10, 14, 215))
        img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
        img = brand.caption(img, "He won't take\nthe *turban* off", 9, y=115, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur and t >= CARD_END:                                              # subtitles start after the card, which stands alone
        st, text = cur[-1]
        back = Image.new("RGBA", img.size, (0, 0, 0, 0))                    # a clear backing so the words read over busy art
        ImageDraw.Draw(back).rounded_rectangle((60, SUB_Y - 22, img.width - 60, SUB_Y + SUB_SIZE + 38), radius=40, fill=(10, 10, 14, 200))
        img = Image.alpha_composite(img.convert("RGBA"), back).convert("RGB")
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS), y=SUB_Y, size=SUB_SIZE)
    return img if t < CARD_END else brand.logo_bug(img)               # no mark on frame 0


LEAD_SIZE = 72


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", lead=("Send this to the lawyer whose", "website still looks like 2012"), lead_size=LEAD_SIZE, sub_size=LEAD_SIZE,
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
