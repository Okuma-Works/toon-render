"""toon-19-lloyd: "The coffee shop that answered first" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-19-lloyd/story.md. Sources: sources/toon-19-lloyd.md.
Voice: reels/toon-19-lloyd/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (a soaked merchant, Edward Lloyd, a one-eyed captain, the crowd), new sets (Lloyd's coffee house, the river at night, Lombard
Street). Light colour of this story: saffron (lanterns, copper pots, windows, the pool behind the lead).

Usage (from toon-render/toon):  python -P scenes/toon_19_lloyd.py [stills|video]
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
import brand  # noqa: E402
import kit  # noqa: E402
import sfx  # noqa: E402
from cta import CTACard  # noqa: E402
from kit import Part, catmull, ellipse, hexrgb, normals  # noqa: E402
from render import FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose, ease, pulse, spring  # noqa: E402

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-19-lloyd"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (tungsten) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#f0c2a0"), hexrgb("#8a5a86"), hexrgb("#f8dcc0")
SKIN2, SKIN2_D = hexrgb("#dfa987"), hexrgb("#7f5282")
SKIN3, SKIN3_D = hexrgb("#e8b896"), hexrgb("#7a4f84")
SKIN4, SKIN4_D = hexrgb("#cf9374"), hexrgb("#744a78")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#a87a12")
GLOW = hexrgb("#ffe6c8")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3a2c4e"), hexrgb("#221a34")
HAIR, HAIR_D = hexrgb("#1c1426"), hexrgb("#0e0a16")
WHITEHAIR = hexrgb("#dfe1ee")
PAPER, PAPER_D = hexrgb("#e4ddc8"), hexrgb("#a9a38f")
BRICK, BRICK_D = hexrgb("#2a2f5e"), hexrgb("#1a1d3d")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
DRESS, DRESS_D = hexrgb("#1c2a8a"), hexrgb("#121b5e")
ROBE, ROBE_D = hexrgb("#10101c"), hexrgb("#07070e")
GREY, GREY_D = hexrgb("#4a5278"), hexrgb("#2f3558")
APRON, APRON_D = hexrgb("#c9c4b4"), hexrgb("#8d8aa0")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
S1, S2, S3, S4 = (SKIN, SKIN_D), (SKIN2, SKIN2_D), (SKIN3, SKIN3_D), (SKIN4, SKIN4_D)
EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy", "anger")



def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def word_t(line, prefix, which="s", n=1):
    hits = [w for w in VO["words"] if w["line"] == line and "".join(c for c in w["w"].lower() if c.isalnum()).startswith(prefix)]
    return hits[n - 1][which]


def tube(center, widths):
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def hand_fingers(p, x0, y0, n, length, thick, lit=True, spread=0.0, angle=0.0, skin=None):
    sk, sd = skin or (SKIN, SKIN_D)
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


def features(p, seed, expr, eye=(58, -430), nose="long", mouth_y=-165, mw=44, jaw=0.0, skin=None, brow_w=9):
    """Eyes, brows, nose and mouth shared by the three faces. expr: neutral|blink|talk|smug|shock|joy|grin."""
    skin = skin or (SKIN, SKIN_D)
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
            off = 8 if expr in ("smug", "grin") else 0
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
    if nose == "long":
        n = [(-12, -410), (14, -410), (34, -310), (44, -250), (28, -226), (0, -224), (-26, -238), (-20, -300)]
    else:
        n = [(-10, -400), (12, -400), (30, -300), (40, -250), (24, -230), (0, -228), (-24, -240), (-16, -300)]
    p.mask("nose", n)
    p.fill(n, skin[0], jitter=0)
    p.fill([(14, -420), (80, -420), (80, -220), (10, -230)], skin[1], clip="nose", jitter=0.5)
    p.ink([(-20, -300), (-26, -244), (0, -226), (28, -228), (44, -252)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 13 + 8, -234, 6, 4, 8), INK, jitter=0)
    p.reseed(seed + 30)
    open_ = expr in ("talk", "shock", "joy", "grin")
    if open_:
        w = {"talk": mw, "shock": mw * 0.8, "joy": mw * 1.4, "grin": mw * 1.5}[expr]
        h = {"talk": 20, "shock": 44, "joy": 36, "grin": 26}[expr]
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


def _face(w, top=-660, chin=4):
    """Head outline scaled sideways by w (1 = narrow bony, 1.3 = round and heavy)."""
    base = [(-98, -660), (-135, -570), (-142, -440), (-136, -320), (-126, -200), (-104, -100), (-62, -34), (0, chin),
            (62, -34), (104, -100), (126, -200), (140, -320), (146, -440), (136, -570), (98, -660), (0, -700)]
    return [(x * w, y if y > -700 else top - 40) for x, y in base]


def arm(sleeve, sleeve_d, reach=330, seed=541, skin=None):
    """An arm reaching right with an open hand. Pivot = shoulder."""
    p = Part(reach + 260, 360, 130, 180, seed=seed, pivot=(0, 0))
    s = tube([(0, 0), (reach * 0.4, 50), (reach, 36)], [118, 100, 84])
    p.shape(s, sleeve, w=4.5)
    p.fill(tube([(reach * 0.35, 60), (reach, 44)], [36, 26]), sleeve_d, jitter=0.5)
    p.shape([(reach - 12, 0), (reach + 44, -4), (reach + 58, 76), (reach - 4, 82)], (skin or (SKIN,))[0], w=4)
    hand_fingers(p, reach + 40, 2, 4, 74, 22, lit=True, angle=-0.05, spread=0.08, skin=skin)
    return p.done()


def R(pts, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


def box(x0, y0, x1, y1, r=16, skew=0.0):
    """A rectangle with bevelled corners, so the smoothing keeps it square-ish instead of a blob."""
    return [(x0 + r, y0), (x1 - r, y0 + skew), (x1, y0 + r + skew), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 - skew), (x0, y1 - r), (x0, y0 + r)]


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
    """The first version of a homepage, built up block by block (a firm's page: headline, button, two panels)."""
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


def _head_base(p, seed, face, skin, sd, ear_x, ear_skin=None):
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * ear_x, -420, 28, 52, 14), skin if sx < 0 else sd, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, skin, jitter=0)
    p.fill([(60, -760), (330, -760), (330, 80), (-20, 80), (50, -300)], sd, clip="face", jitter=1.2)


def body(col, col_d, kind, seed):
    """'dress' = Bradwell's dark day dress with a white lace collar and a cameo; 'robe' = judge's black robe with white bands;
    'apron' = the compositor in shirtsleeves and an inky apron; 'frock' = a legislator's grey frock coat. Pivot = neck."""
    p = Part(900, 940, 450, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "dress":
        b = [(-48, 20), (-210, 70), (-290, 170), (-320, 420), (-430, 840), (430, 840), (320, 420), (290, 170), (210, 70), (48, 20)]
    elif kind == "robe":
        b = [(-48, 20), (-250, 70), (-360, 200), (-380, 840), (380, 840), (360, 200), (250, 70), (48, 20)]
    else:
        b = [(-48, 20), (-230, 70), (-330, 190), (-340, 840), (340, 840), (330, 190), (230, 70), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (460, 0), (460, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "dress":
        p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=40, r=(1.5, 2.8), color=BLUE_L, alpha=130)
        p.shape([(-90, 26), (90, 26), (110, 90), (0, 130), (-110, 90)], PALE, w=4.4)                    # lace collar
        p.dash_row([(-100, 70), (0, 110), (100, 70)], spacing=10, length=7, w=2, color=PALE_D, angle=1.4)
        p.shape(ellipse(0, 128, 22, 28, 12), GOLD, w=3.4)                                                  # cameo
        p.fill(ellipse(0, 128, 11, 15, 10), SKIN, jitter=0, alpha=240)
        for r_ in range(4):
            p.dash_row([(-400 + r_ * 24, 640 + r_ * 50), (0, 676 + r_ * 50), (400 - r_ * 24, 640 + r_ * 50)], spacing=22, length=10, w=2.4,
                       color=BLUE_L, angle=1.4, alpha=170)
        p.shape([(-300, 230), (-230, 230), (-240, 330), (-310, 330)], PALE, w=3.6)                         # ink-stained cuffs
        p.fill([(-296, 280), (-240, 280), (-244, 324), (-304, 324)], INK, jitter=0.4, alpha=190)
    elif kind == "robe":
        p.shape([(-60, 26), (60, 26), (46, 300), (-46, 300)], PALE, w=4.4)                                 # white bands
        p.ink([(-18, 60), (-14, 290)], w=2.6, color=PALE_D)
        p.ink([(18, 60), (14, 290)], w=2.6, color=PALE_D)
        p.dash_row([(-310, 110), (0, 90), (310, 110)], spacing=22, length=10, w=2.6, color=BLUE_L, angle=1.4, alpha=150)
        p.shape(ellipse(110, 400, 18, 18, 10), GOLD, w=3)
        p.sparkle(104, 392, 14)
    elif kind == "apron":
        p.shape([(-130, 40), (130, 40), (190, 840), (-190, 840)], APRON, w=4.6)                            # inky apron
        p.fill([(40, 40), (130, 40), (190, 840), (80, 840)], APRON_D, jitter=0.6, alpha=190)
        for _ in range(9):
            p.fill(ellipse(-120 + p.rng.random() * 240, 200 + p.rng.random() * 560, 18, 11, 8), INK, jitter=0.4, alpha=170)
        p.shape([(-50, 14), (50, 14), (60, 90), (0, 70), (-60, 90)], PALE, w=3.6)
        p.ink([(-120, 40), (-140, 200)], w=3.4, color=INK)
    else:
        p.shape([(-130, 40), (130, 40), (160, 760), (-160, 760)], hexrgb("#d9d4c0"), w=4.6)               # waistcoat
        p.shape([(-50, 14), (50, 14), (60, 90), (0, 70), (-60, 90)], PALE, w=3.6)
        for sx in (-1, 1):
            p.shape([(sx * 60, 40), (sx * 230, 100), (sx * 180, 460), (sx * 120, 300)], col_d if sx > 0 else col, w=4.5)
        p.ink([(-130, 380), (-30, 430), (70, 410)], w=4, color=GOLD)                                       # watch chain
        p.shape(ellipse(80, 430, 20, 20, 12), GOLD, w=3.2)
        p.sparkle(72, 422, 14)
        p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=24, r=(1.5, 2.8), color=BLUE_L, alpha=110)
    return p.done()


def arch_window(p, x, y, w, h, sky=SKY, sill=STONE):
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], sky, w=5)
    for k in range(4):
        p.fill(ellipse(x + 20 + (k * 37) % (w - 40), y + 60 + (k * 53) % 120, 2.2, 2.2, 6), PALE, jitter=0, alpha=180)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4)
    p.ink([(x + 4, y + h * 0.55), (x + w - 4, y + h * 0.55)], w=4)
    p.shape([(x - 14, y + h), (x + w + 14, y + h), (x + w + 14, y + h + 22), (x - 14, y + h + 22)], sill, w=4)


def floor_part(seed, kind):
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    if kind == "boards":
        for k in range(6):
            y = 60 + k * 100
            p.ink([(-480, y), (400, y + 4), (1560, y - 3)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
        for x in range(-440, 1600, 260):
            p.ink([(x, 0), (x + 14, 660)], w=2.4, color=FINE, alpha=120)
    elif kind == "tiles":
        for r in range(4):
            y0, y1 = 10 + r * 150, 10 + (r + 1) * 150
            for c in range(-6, 12):
                x0 = c * 220 + (110 if r % 2 else 0)
                if (c + r) % 2:
                    p.fill([(x0, y0), (x0 + 220, y0), (x0 + 240, y1), (x0 - 20, y1)], hexrgb("#1d2348"), jitter=0.4)
        for r in range(5):
            p.ink([(-500, 10 + r * 150), (1600, 10 + r * 150 + 3)], w=3, color=FINE, alpha=170, taper=(0.02, 0.02))
    else:                                                                                    # cobbles
        for r in range(5):
            y = 20 + r * 125
            for c in range(-6, 14):
                x = c * 150 + (75 if r % 2 else 0)
                p.shape(ellipse(x, y + 40, 64 + r * 6, 22 + r * 3, 12), hexrgb("#1d2348") if (c + r) % 2 else hexrgb("#171b38"), w=2.8)
    p.sparkle(300, 80, 18)
    return p.done()




# ══ CAST: a soaked merchant, Edward Lloyd, a one-eyed sea captain, and the crowd ═════════════

def merchant_head(expr, seed=2011):
    """A soaked ship-merchant (invented): long horse face, huge drooping nose, a sodden curly periwig, a broad hat with a drooping
    feather, water beading on the nose and brim."""
    p = Part(960, 1400, 480, 1230, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.1, "joy": 0.7, "anger": 0.6}.get(expr, 0.0)
    face = _face(0.92, chin=14 + jaw * 30)
    for sx in (-1, 1):                                                           # long wet wig behind the face
        for q in range(5):
            p.reseed(seed + 50 + q + sx)
            p.shape(ellipse(sx * (160 + (q % 2) * 18), -560 + q * 120, 56, 70, 14), HAIR, w=4.6)
    _head_base(p, seed, face, SKIN, SKIN_D, 128)
    p.fill([(-130, -640), (-60, -690), (-50, -560), (-110, -520)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(52, -430), nose="long", mouth_y=-140, mw=36, jaw=jaw, skin=S1, brow_w=10)
    p.shape(ellipse(14, -232, 52, 42, 16), SKIN, w=4.4)                         # a bulb on the long nose
    p.fill(ellipse(28, -224, 30, 26, 12), SKIN_D, jitter=0.6, alpha=150)
    p.fill(ellipse(20, -190, 6, 9, 8), PALE, jitter=0, alpha=230)                # water drop on the nose tip
    p.ink([(-80, -250), (-96, -160), (-70, -80)], w=3, color=FINE, alpha=190)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-150, -560), (-130, -690), (0, -730), (130, -690), (150, -560), (80, -640), (0, -660), (-80, -640)], HAIR, w=4.6)   # wig fringe
    p.shape([(-190, -690), (190, -690), (210, -750), (-210, -750)], PALE, w=3, line=False)
    hat = [(-150, -700), (-140, -860), (0, -900), (140, -860), (150, -700), (300, -660), (0, -620), (-300, -660)]
    p.shape(hat, BLUE_D, w=5.4)                                                  # broad hat
    p.shape([(-146, -720), (146, -720), (150, -770), (-150, -770)], LIGHT_D, w=3.6)
    p.shape([(100, -860), (230, -980), (330, -900), (250, -940), (180, -840)], PAPER, w=4)   # drooping feather
    p.dash_row([(130, -870), (240, -960), (320, -900)], spacing=12, length=6, w=2, color=PALE_D, angle=0.8)
    for x, y in ((-200, -650), (-80, -634), (60, -628), (190, -646), (250, -660)):           # drips along the brim
        p.fill(ellipse(x, y + 22, 7, 13, 8), BLUE_L, jitter=0, alpha=230)
    p.sparkle(-80, -820, 16)
    return p.done()


def lloyd_head(expr, seed=2111):
    """Edward Lloyd (c.1648-1713), caricature: huge round face, rosy cheeks, thick sideburns, a tall puffed linen cap, tiny eyes
    under heavy brows, a double chin."""
    p = Part(900, 1300, 450, 1180, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.7, "anger": 0.6}.get(expr, 0.0)
    face = _face(1.34, chin=6 + jaw * 30)
    _head_base(p, seed, face, SKIN2, SKIN2_D, 184)
    features(p, seed, expr, eye=(62, -430), nose="short", mouth_y=-136, mw=46, jaw=jaw, skin=S2, brow_w=14)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 110, -280, 44, 34, 14), hexrgb("#e29a8c"), clip="face", jitter=0.5, alpha=150)   # rosy cheeks
        p.ticks(ellipse(sx * 110, -280, 40, 30, 12), n=7, length=(3, 6), w=1.7, color=FINE, alpha=150)
    p.ink([(-90, -70 - jaw * 4), (0, -48 - jaw * 4), (90, -70 - jaw * 4)], w=3.4, color=FINE, alpha=200)   # double chin
    p.ink([(-60, -34), (0, -14), (60, -34)], w=3, color=FINE, alpha=170)
    p.outline(face, w=5.8, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                       # sideburns
        p.shape([(sx * 150, -560), (sx * 210, -440), (sx * 214, -250), (sx * 170, -190), (sx * 150, -330)], HAIR_D, w=4.8)
        p.dash_row([(sx * 164, -500), (sx * 192, -360), (sx * 170, -240)], spacing=12, length=7, w=2, color=BLUE_L, angle=0.2, alpha=150)
    cap = [(-190, -600), (-210, -760), (-120, -890), (0, -930), (120, -890), (210, -760), (190, -600), (0, -650)]
    p.shape(cap, PAPER, w=5.4)                                                               # tall puffed linen cap
    p.fill([(60, -930), (230, -800), (200, -600), (40, -640)], PAPER_D, jitter=0.7, alpha=200)
    p.shape([(-196, -610), (196, -610), (200, -660), (-200, -660)], PAPER_D, w=4.4)           # band
    p.dash_row([(-150, -720), (0, -770), (150, -720)], spacing=14, length=8, w=2, color=BLUE_D, angle=1.3, alpha=170)
    p.sparkle(-90, -850, 16)
    return p.done()


def captain_head(expr, seed=2211):
    """A sea captain (invented): craggy square head, a black eyepatch, a huge grey beard, a tricorn hat, one gold earring."""
    p = Part(900, 1300, 450, 1150, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.6, "anger": 0.5}.get(expr, 0.0)
    face = _face(1.1, chin=6 + jaw * 20)
    _head_base(p, seed, face, SKIN4, SKIN4_D, 160)
    features(p, seed, expr, eye=(58, -430), nose="long", mouth_y=-150, mw=38, jaw=jaw, skin=S4, brow_w=15)
    p.shape(ellipse(-58, -432, 42, 36, 18), INK, w=3.6)                                      # eyepatch
    p.ink([(-100, -450), (-146, -540)], w=4, color=INK)
    p.ink([(-18, -436), (140, -520)], w=4, color=INK)
    p.ticks(ellipse(120, -270, 40, 40, 12), n=9, length=(3, 6), w=1.7, color=FINE, alpha=150)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    beard = [(-150, -230), (-180, -120), (-130, 40), (0, 90), (130, 40), (180, -120), (150, -230), (90, -190), (0, -170 + jaw * 6), (-90, -190)]
    p.shape(beard, WHITEHAIR, w=5)                                                           # grey beard framing the mouth
    p.dash_row([(-130, -150), (-100, -20), (0, 40), (100, -20), (130, -150)], spacing=12, length=8, w=2, color=GREY, angle=1.4, alpha=190)
    p.shape([(-60, -190), (0, -176), (60, -190), (40, -150 + jaw * 40), (-40, -150 + jaw * 40)], FINE, w=3, line=False)
    p.shape(ellipse(168, -300, 10, 14, 8), GOLD, w=3)                                        # earring
    hat = [(-250, -560), (-120, -700), (0, -730), (120, -700), (250, -560), (130, -610), (0, -630), (-130, -610)]
    p.shape([(-300, -540), (-180, -760), (0, -690), (180, -760), (300, -540), (0, -580)], INK, w=5.4)   # tricorn
    p.shape([(-290, -560), (-170, -740), (-150, -700), (-260, -540)], GREY_D, w=3.4)
    p.dash_row([(-250, -580), (0, -604), (250, -580)], spacing=14, length=8, w=2.4, color=GOLD, angle=1.5, alpha=200)
    p.sparkle(60, -690, 16)
    return p.done()


def crowd_person(i):
    """A small figure for the room: a bell-bodied customer with one of four looks (periwig, sailor's cap, broad hat, bald and bearded)."""
    p = Part(300, 480, 150, 440, seed=2300 + i)
    col = (GREY, BLUE_D, hexrgb("#33407f"), hexrgb("#3a2c4e"))[i % 4]
    p.shape([(-84, 0), (-70, -210), (-34, -290), (0, -304), (34, -290), (70, -210), (84, 0)], col, w=4.6)
    p.dots([(-60, -200), (60, -200), (60, -40), (-60, -40)], n=6, r=(2, 3.4), color=PALE, alpha=190)
    p.shape(ellipse(0, -326, 34, 38, 14), SKIN if i % 2 else SKIN4, w=3.6)
    k = i % 4
    if k == 0:
        for sx in (-1, 1):
            for q in range(3):
                p.shape(ellipse(sx * 40, -340 + q * 24, 18, 22, 10), HAIR, w=3.2)
        p.shape(ellipse(0, -368, 40, 22, 12), HAIR, w=3.4)
    elif k == 1:
        p.shape([(-36, -352), (36, -352), (30, -392), (-30, -392)], BLUE, w=3.6)
        p.shape(ellipse(0, -352, 42, 10, 12), BLUE_D, w=3.2)
    elif k == 2:
        p.shape(ellipse(0, -352, 56, 14, 14), INK, w=3.4)
        p.shape([(-30, -354), (30, -354), (24, -412), (-24, -412)], INK, w=3.4)
    else:
        p.shape([(-30, -318), (30, -318), (24, -270), (0, -258), (-24, -270)], WHITEHAIR, w=3.4)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def lantern(p, x, y, glow=True):
    p.ink([(x, y - 160), (x, y)], w=4)
    p.shape([(x - 44, y), (x + 44, y), (x + 54, y + 110), (x - 54, y + 110)], WOOD_D, w=4.8)
    p.shape([(x - 32, y + 16), (x + 32, y + 16), (x + 38, y + 100), (x - 38, y + 100)], GLOW, w=3)
    p.sparkle(x - 10, y + 44, 22)
    if glow:
        p.fill(ellipse(x, y + 60, 340, 400, 30), LIGHT, jitter=0, alpha=30)


def ship_draw(p, x, y, s=1.0, sail=PAPER, hull=WOOD, flag=True, lean=0.0):
    """A three-masted merchantman side-on. (x, y) is the waterline centre."""
    def P_(pts):
        return [(x + px * s + lean * (-py) * s * 0.4, y + py * s) for px, py in pts]
    for k, (mx, mh) in enumerate(((-110, 520), (20, 640), (140, 480))):
        p.ink(P_([(mx, 0), (mx, -mh)]), w=11 * s, color=INK)
        for j, (sy, sw) in enumerate(((-mh * 0.32, 112), (-mh * 0.66, 92))):
            bot = sy + 150 - j * 30
            sailp = [(mx - sw, sy - 140 + j * 30), (mx + sw, sy - 140 + j * 30), (mx + sw + 16, bot), (mx, bot + 34), (mx - sw - 16, bot)]
            p.shape(P_(sailp), sail if (k + j) % 2 == 0 else PAPER_D, w=4.4 * s)
            p.ink(P_([(mx - sw - 8, sy - 140 + j * 30), (mx + sw + 8, sy - 140 + j * 30)]), w=7 * s, color=INK)
            p.ink(P_([(mx, sy - 130 + j * 30), (mx, bot + 24)]), w=2.6 * s, color=FINE, alpha=170)
    p.ink(P_([(-110, -520), (-250, -30)]), w=3 * s, color=FINE, alpha=190)                   # rigging
    p.ink(P_([(140, -480), (260, -40)]), w=3 * s, color=FINE, alpha=190)
    p.ink(P_([(20, -640), (-250, -50)]), w=3 * s, color=FINE, alpha=170)
    p.shape(P_([(-250, -50), (270, -50), (320, -110), (250, 30), (-210, 50)]), hull, w=5.6 * s)
    p.fill(P_([(-200, -50), (250, -50), (230, -30), (-190, -30)]), LIGHT, jitter=0.4)
    p.dash_row(P_([(-210, -2), (0, 6), (240, -2)]), spacing=22 * s, length=10 * s, w=2.4, color=PALE_D, angle=1.5, alpha=190)
    if flag:
        p.shape(P_([(20, -640), (150, -660), (120, -620)]), LIGHT, w=3.4 * s)


def harbour_night(seed=2401):
    """The London river at night: moon, ships at anchor in silhouette, a quay with a lantern, black water with dash-row glints."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    sky = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("sky", sky, jitter=0.3)
    p.fill(sky, SKY, jitter=0, smooth=False)
    p.fill([(-500, 900), (1600, 900), (1600, 1580), (-500, 1580)], hexrgb("#0f1530"), clip="sky", jitter=0.2)
    for k in range(40):
        p.reseed(seed + k)
        p.fill(ellipse(-440 + (k * 211) % 2000, 20 + (k * 97) % 420, 2.6, 2.6, 6), PALE, jitter=0, alpha=190)
    p.shape(ellipse(860, 240, 70, 70, 28), PALE, w=3)
    p.fill(ellipse(880, 228, 60, 60, 24), SKY, jitter=0, alpha=90)
    p.fill(ellipse(860, 260, 380, 300, 30), BLUE, jitter=0, alpha=30)
    ship_draw(p, 120, 920, 0.62, sail=GREY, hull=IRON_D, flag=False)
    ship_draw(p, 760, 930, 0.5, sail=GREY_D, hull=IRON_D, flag=False)
    for j in range(5):                                                                        # the far bank, a row of roofs
        p.shape([(-480 + j * 440, 920), (-440 + j * 440, 840), (-300 + j * 440, 840), (-260 + j * 440, 920)], STONE_D, w=4)
    p.reseed(seed + 5)
    p.shape([(-500, 1010), (1600, 1010), (1600, 1060), (-500, 1060)], STONE, w=5.4)         # quay edge
    for x in range(-460, 1600, 180):
        p.ink([(x, 1060), (x + 6, 1190)], w=4, color=FINE, alpha=170)
    p.ink([(300, 1010), (300, 790)], w=10, color=INK)                                         # lantern post
    p.shape([(262, 700), (338, 700), (346, 800), (254, 800)], WOOD_D, w=4.8)
    p.shape([(274, 714), (326, 714), (332, 790), (268, 790)], GLOW, w=3)
    p.sparkle(290, 736, 24)
    p.fill(ellipse(300, 760, 380, 440, 30), LIGHT, jitter=0, alpha=34)
    for r in range(6):
        y = 1100 + r * 80
        p.dash_row([(-480, y), (400, y + 6), (1560, y - 4)], spacing=34, length=18, w=3, color=BLUE_L, angle=1.5, alpha=110)
    p.sparkle(520, 1150, 20)
    return p.done()


def waves_front(seed=2411):
    p = Part(2100, 500, 500, 40, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 460), (-500, 460)], hexrgb("#101842"), jitter=0, smooth=False)
    for r in range(4):
        y = 30 + r * 100
        pts = [(-480 + k * 110, y + 16 * math.sin(k * 1.2 + r)) for k in range(20)]
        p.ink(pts, w=5, color=BLUE_L, alpha=190, taper=(0.02, 0.02))
        p.dash_row([(q[0], q[1] + 38) for q in pts], spacing=40, length=16, w=2.6, color=BLUE_L, angle=1.5, alpha=110)
    return p.done()


def coffee_house(seed=2501):
    """Lloyd's coffee house at night: dark oak panelling, heavy beams, a bow window with rain and masts beyond, shelves of cups and copper
    pots, two hanging saffron lanterns."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WOOD, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WOOD_D, clip="wall", jitter=1.0)
    for x in range(-440, 1600, 150):                                                          # oak panelling
        p.ink([(x, 560), (x + 4, 1580)], w=3, color=FINE, alpha=140)
    p.ink([(-480, 560), (1580, 566)], w=6)
    p.shape(box(-500, -80, 1600, 60, 8), WOOD_D, w=6)                                         # a heavy beam
    p.shape(box(-500, 300, 1600, 380, 8), WOOD_D, w=5)
    p.shape([(-60, 140), (400, 140), (400, 700), (-60, 700)], BLUE_D, w=6)                    # bow window: night, masts and rain
    p.fill([(-40, 160), (380, 160), (380, 680), (-40, 680)], SKY, jitter=0.3)
    p.shape(ellipse(300, 260, 36, 36, 20), PALE, w=3)
    p.ink([(40, 680), (40, 330)], w=6, color=IRON)
    p.ink([(200, 680), (200, 250)], w=6, color=IRON)
    p.ink([(40, 410), (200, 350), (330, 440)], w=3, color=IRON, alpha=200)
    for k in range(14):
        x = -30 + k * 28
        p.ink([(x, 180 + (k * 37) % 120), (x - 16, 250 + (k * 37) % 120)], w=2.6, color=BLUE_L, alpha=190)
    p.ink([(170, 160), (170, 680)], w=6)
    p.ink([(-60, 420), (400, 420)], w=6)
    p.shape(box(-80, 690, 420, 730, 6), WOOD_D, w=5)
    for row, y in enumerate((300, 520)):                                                      # shelves of cups and pots, right
        p.reseed(seed + row)
        p.shape(box(560, y, 1560, y + 28, 6), WOOD_D, w=5)
        x = 590
        while x < 1480:
            kind = int(p.rng.random() * 3)
            if kind == 0:                                                                     # copper coffee pot
                p.shape([(x, y), (x + 70, y), (x + 62, y - 100), (x + 8, y - 100)], LIGHT_D, w=3.6)
                p.shape([(x + 70, y - 90), (x + 110, y - 70), (x + 70, y - 40)], LIGHT_D, w=3)
                p.fill([(x + 6, y - 102), (x + 64, y - 102), (x + 60, y - 118), (x + 10, y - 118)], LIGHT, jitter=0.3)
                p.sparkle(x + 16, y - 70, 12)
            elif kind == 1:                                                                   # stack of cups
                for j in range(3):
                    p.shape([(x, y - j * 34), (x + 54, y - j * 34), (x + 46, y - j * 34 - 30), (x + 8, y - j * 34 - 30)], PALE, w=3)
            else:                                                                             # a jar
                p.shape([(x, y), (x + 60, y), (x + 64, y - 120), (x - 4, y - 120)], PALE_D, w=3.4)
                p.fill([(x - 2, y - 140), (x + 62, y - 140), (x + 62, y - 120), (x - 2, y - 120)], LIGHT, jitter=0.3)
            x += 120 + p.rng.random() * 40
    lantern(p, 480, -20)
    lantern(p, 1160, 20)
    return p.done()


def lombard_street(seed=2601):
    """Lombard Street at night: tall jettied timber houses, lit diamond-pane windows, a hanging sign, cobbles in front."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    sky = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("sky", sky, jitter=0.3)
    p.fill(sky, SKY, jitter=0, smooth=False)
    for k in range(30):
        p.reseed(seed + k)
        p.fill(ellipse(-440 + (k * 197) % 2000, 20 + (k * 89) % 300, 2.6, 2.6, 6), PALE, jitter=0, alpha=190)
    p.shape(ellipse(1100, 220, 60, 60, 28), PALE, w=3)
    x = -460
    for i in range(5):
        w = 420
        h = 900 + (i % 3) * 120
        col, cold = (BRICK, BRICK_D) if i % 2 == 0 else (STONE, STONE_D)
        top = 1100 - h
        p.shape(box(x, top, x + w, 1180, 8), col, w=5.6)
        p.fill([(x + w * 0.6, top), (x + w, top), (x + w, 1180), (x + w * 0.4, 1180)], cold, jitter=0.6, alpha=200)
        p.shape([(x - 20, top), (x + w / 2, top - 130), (x + w + 20, top)], cold, w=5.4)
        for r in range(3):
            for c in range(2):
                wx, wy = x + 60 + c * 190, top + 80 + r * 220
                lit = (i + r + c) % 3 != 0
                p.shape(box(wx, wy, wx + 110, wy + 150, 6), GLOW if lit else SKY, w=4.4)
                p.ink([(wx + 55, wy), (wx + 55, wy + 150)], w=3.2)
                p.ink([(wx, wy + 75), (wx + 110, wy + 75)], w=3.2)
                if lit:
                    p.fill(ellipse(wx + 55, wy + 75, 150, 170, 20), LIGHT, jitter=0, alpha=26)
        x += w + 8
    p.ink([(560, 820), (560, 740), (720, 740)], w=8)                                          # hanging sign bracket
    p.ink([(620, 740), (620, 790)], w=3)
    p.ink([(690, 740), (690, 790)], w=3)
    p.shape(box(590, 790, 730, 930, 8), WOOD, w=5.4)
    p.shape(ellipse(660, 860, 38, 28, 14), PALE, w=3.4)
    p.ink([(630, 830), (690, 830)], w=3, color=FINE)
    p.sparkle(606, 806, 16)
    lantern(p, 1060, 600)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def ship_prop(sail=PAPER, hull=WOOD, seed=2701, lean=0.0):
    p = Part(900, 900, 450, 700, seed=seed)
    ship_draw(p, 0, 0, 1.0, sail=sail, hull=hull, lean=lean)
    return p.done()


def wreck_prop(seed=2711):
    """A ship going under: tipped hull, a snapped mast, waves over the bow."""
    p = Part(900, 800, 450, 420, seed=seed)
    p.shape([(-300, -20), (260, -140), (330, -200), (300, 80), (-260, 120)], WOOD, w=5.6)
    p.fill([(-280, -10), (250, -120), (250, -90), (-270, 20)], LIGHT, jitter=0.4)
    p.ink([(-60, -60), (-90, -340), (-30, -380)], w=14, color=INK)                          # the snapped mast
    p.shape([(-90, -330), (-200, -300), (-170, -170), (-80, -190)], PAPER_D, w=4.4)          # torn sail
    p.ink([(40, -90), (140, -420)], w=11, color=INK)
    p.shape([(140, -410), (280, -380), (262, -260), (130, -280)], PAPER_D, w=4.4)
    p.ink([(-250, 130), (-120, 100), (0, 140), (150, 100), (300, 150)], w=7, color=BLUE_L, alpha=220)
    p.dash_row([(-260, 170), (0, 180), (300, 170)], spacing=30, length=14, w=3, color=BLUE_L, angle=1.5, alpha=140)
    return p.done()


def crate(seed=2721):
    p = Part(300, 280, 150, 140, seed=seed)
    p.shape(box(-120, -100, 120, 100, 6), WOOD, w=5)
    p.fill([(40, -100), (120, -100), (120, 100), (10, 100)], WOOD_D, jitter=0.5, alpha=200)
    p.ink([(-120, -100), (120, 100)], w=5)
    p.ink([(120, -100), (-120, 100)], w=5)
    p.shape(box(-110, -24, 110, 24, 4), PALE_D, w=3.4)
    p.dash_row([(-90, 0), (90, 0)], spacing=16, length=9, w=3, color=INK, angle=1.5)
    p.sparkle(-90, -80, 14)
    return p.done()


def ledger(seed=2731):
    """An open ledger of ruled ship lines with a quill and ink pot."""
    p = Part(900, 640, 450, 320, seed=seed)
    p.shape([(-380, -170), (-10, -200), (-10, 190), (-380, 220)], PAPER, w=6)
    p.shape([(10, -200), (380, -170), (380, 220), (10, 190)], PAPER_D, w=6)
    for k in range(6):
        y = -120 + k * 56
        p.dash_row([(-340, y), (-50, y - 8)], spacing=14, length=9, w=3.6, color=INK, angle=1.5, alpha=210)
        p.dash_row([(50, y - 6), (340, y + 4)], spacing=14, length=9, w=3.6, color=BLUE_D, angle=1.5, alpha=210)
    p.ink([(-10, -200), (-10, 190)], w=6)
    p.shape(box(210, 160, 330, 300, 8), BLUE_D, w=5)                                          # ink pot
    p.shape(ellipse(270, 160, 60, 16, 14), INK, w=3.4)
    p.ink([(290, 160), (400, -120)], w=8, color=INK)                                          # quill
    p.shape([(290, 150), (410, -150), (440, -110), (330, 160)], PALE, w=3.6)
    p.sparkle(250, 190, 18)
    return p.done()


def pulpit(seed=2741):
    """An oak reading pulpit: a tall square post on a stepped base, a sloped desk with a lip, and a big sheet of news standing on it."""
    p = Part(700, 1100, 350, 1000, seed=seed)
    p.shape(box(-300, -60, 300, 0, 6), WOOD_D, w=6)                                           # stepped base
    p.shape(box(-230, -120, 230, -60, 6), WOOD, w=6)
    nm = p.shape(box(-130, -560, 130, -120, 8), WOOD, w=6.4)                                  # the post
    p.fill([(30, -560), (130, -560), (130, -120), (10, -120)], WOOD_D, clip=nm, jitter=0.6, alpha=200)
    p.shape(box(-80, -480, 80, -200, 8), WOOD_D, w=4.4)
    p.ink(ellipse(0, -340, 36, 36, 16), w=3.4, color=LIGHT_D, alpha=220)
    p.shape([(-290, -560), (290, -560), (240, -660), (-240, -660)], WOOD, w=6.4)              # sloped desk
    p.shape([(-300, -540), (300, -540), (300, -580), (-300, -580)], LIGHT_D, w=5)
    p.shape(box(-200, -940, 200, -640, 10, 6), PAPER, w=5.6)                                  # the sheet, standing up
    p.fill([(60, -940), (200, -940), (200, -640), (40, -640)], PAPER_D, jitter=0.5, alpha=180)
    p.shape(box(-170, -910, 170, -860, 4), INK, w=3.4)
    for k in range(5):
        p.dash_row([(-170, -820 + k * 36), (170, -818 + k * 36)], spacing=10, length=6, w=3.2, color=BLUE_D if k % 2 else INK, angle=1.5, alpha=200)
    p.sparkle(-250, -600, 20)
    return p.done()


def cup_pot(seed=2751):
    """A copper coffee pot beside a steaming cup, on a saucer."""
    p = Part(800, 600, 400, 300, seed=seed)
    p.shape([(-300, 0), (-120, 0), (-150, -300), (-280, -300)], LIGHT_D, w=5.4)
    p.fill([(-200, -300), (-150, -300), (-120, 0), (-190, 0)], LIGHT, jitter=0.4, alpha=220)
    p.shape([(-290, -300), (-140, -300), (-150, -360), (-280, -360)], LIGHT, w=4.4)
    p.shape([(-300, -220), (-420, -250), (-380, -150)], LIGHT_D, w=4)
    p.shape([(-120, -220), (-60, -170), (-120, -80)], LIGHT_D, w=4.4)
    p.sparkle(-260, -240, 22)
    p.shape(ellipse(160, 20, 190, 36, 20), PALE_D, w=5)
    p.shape([(60, -10), (260, -10), (230, -190), (90, -190)], PALE, w=5.4)
    p.shape(ellipse(160, -190, 70, 18, 14), hexrgb("#3a2410"), w=4)
    p.shape([(262, -140), (330, -150), (330, -60), (250, -50)], PALE, w=4)
    p.dash_row([(120, -240), (110, -300), (140, -360)], spacing=14, length=9, w=3, color=PALE, angle=1.5, alpha=170)
    p.dash_row([(190, -240), (200, -310), (170, -380)], spacing=14, length=9, w=3, color=PALE, angle=1.5, alpha=170)
    return p.done()


def news_sheet(seed=2761):
    """Lloyd's News: a masthead block with a ship woodcut, ruled columns of print, two ship-list boxes."""
    p = Part(720, 940, 360, 470, seed=seed)
    nm = p.shape(box(-290, -420, 290, 420, 12, 6), PAPER, w=6)
    p.fill([(110, -420), (300, -420), (300, 420), (70, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-250, -380, 250, -260, 8), INK, w=4.4)
    p.dash_row([(-200, -320), (0, -324), (200, -320)], spacing=14, length=10, w=6, color=PAPER, angle=1.5)
    p.shape(box(-250, -230, -20, -70, 6), PALE_D, w=4)
    ship_draw(p, -135, -90, 0.2, sail=PAPER, hull=INK, flag=False)
    for col in (0, 1):
        x0 = -250 + col * 270
        for k in range(10):
            y = -30 + k * 40 if col else -20 + k * 36 + 130 if False else -30 + k * 40
            p.dash_row([(x0, y), (x0 + 220, y + 2)], spacing=10, length=6, w=3.2, color=BLUE_D if k % 4 == 0 else INK, angle=1.5, alpha=200)
    for k in range(4):
        p.dash_row([(-250, -40 + k * 40 + 100), (-30, -38 + k * 40 + 100)], spacing=10, length=6, w=3.2, color=INK, angle=1.5, alpha=200)
    p.shape(ellipse(180, -150, 54, 54, 20), LIGHT_D, w=4.4)
    p.shape(ellipse(180, -150, 28, 28, 14), LIGHT, w=3)
    p.sparkle(160, -170, 18)
    return p.done()


def policy(seed=2771):
    """A ship-insurance slip: ruled lines, a ship stamp, a signature, a gold seal with a tick."""
    p = Part(760, 940, 380, 470, seed=seed)
    nm = p.shape(box(-300, -420, 300, 420, 14, 6), PAPER, w=6)
    p.fill([(120, -420), (310, -420), (310, 420), (80, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-250, -370, 250, -290, 8), BLUE_D, w=4.4)
    p.dash_row([(-170, -330), (0, -334), (170, -330)], spacing=14, length=9, w=4, color=PALE, angle=1.5)
    ship_draw(p, 0, -100, 0.3, sail=PAPER_D, hull=INK, flag=False)
    for k in range(6):
        p.dash_row([(-240, 40 + k * 40), (240, 42 + k * 40)], spacing=10, length=6, w=3.2, color=INK, angle=1.5, alpha=200)
    p.ink([(-200, 320), (-140, 280), (-90, 330), (-30, 280), (60, 330)], w=5, color=BLUE_D)  # signatures
    p.shape(ellipse(150, 300, 84, 84, 26), LIGHT_D, w=5.4)
    p.shape(ellipse(150, 300, 56, 56, 22), LIGHT, w=3.4)
    p.ink([(116, 300), (142, 328), (190, 270)], w=12, color=PALE)
    p.sparkle(112, 258, 20)
    return p.done()


def hanging_sign(seed=2781):
    """The sign over the door: an oak board, a cup of coffee and a small ship, gold border."""
    p = Part(700, 800, 350, 140, seed=seed)
    p.ink([(-300, -120), (300, -120)], w=12, color=INK)
    p.ink([(-200, -120), (-200, 0)], w=5)
    p.ink([(200, -120), (200, 0)], w=5)
    nm = p.shape(box(-260, 0, 260, 520, 12), WOOD, w=7)
    p.fill([(100, 0), (260, 0), (260, 520), (60, 520)], WOOD_D, clip=nm, jitter=0.6, alpha=200)
    p.shape(box(-230, 30, 230, 490, 8), WOOD_D, w=4, line=True)
    p.ink(box(-230, 30, 230, 490, 8) + [box(-230, 30, 230, 490, 8)[0]], w=5, color=LIGHT_D)
    p.shape([(-120, 180), (40, 180), (20, 320), (-100, 320)], PALE, w=5)
    p.shape(ellipse(-40, 180, 80, 14, 14), hexrgb("#3a2410"), w=3.6)
    p.shape([(40, 210), (100, 220), (84, 280), (30, 280)], PALE, w=3.6)
    ship_draw(p, 60, 460, 0.28, sail=PAPER, hull=INK, flag=False)
    p.dash_row([(-70, 150), (-76, 100), (-50, 60)], spacing=14, length=9, w=3, color=PALE, angle=1.5, alpha=170)
    p.sparkle(-190, 70, 22)
    return p.done()


def table_front(seed=2791):
    """A long coffee-house table across the bottom of a shot, with cups and a paper on it."""
    p = Part(2000, 500, 1000, 40, seed=seed)
    nm = p.shape([(-1000, 20), (1000, 20), (1000, 440), (-1000, 440)], WOOD, w=7)
    p.fill([(400, 20), (1000, 20), (1000, 440), (200, 440)], WOOD_D, clip=nm, jitter=0.6, alpha=200)
    for k in range(4):
        p.ink([(-980, 80 + k * 100), (0, 84 + k * 100), (980, 78 + k * 100)], w=3, color=FINE, alpha=160, taper=(0.02, 0.02))
    p.shape([(-1000, 0), (1000, 0), (1000, 50), (-1000, 50)], LIGHT_D, w=5.4)
    for x in (-600, -150, 420, 760):
        p.shape(ellipse(x, 30, 56, 12, 12), PALE_D, w=3.6)
        p.shape([(x - 34, 26), (x + 34, 26), (x + 26, -50), (x - 26, -50)], PALE, w=4)
    return p.done()




# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def drops(seed=2801):
    """Spilled coffee and rain: a spray of droplets."""
    p = Part(500, 500, 250, 250, seed=seed)
    for k in range(16):
        a = k * 2.4
        r = 40 + (k * 37) % 170
        p.fill(ellipse(math.cos(a) * r, math.sin(a) * r * 0.8, 7 + k % 4, 11 + k % 5, 8), BLUE_L if k % 2 else hexrgb("#6b4a2c"), jitter=0, alpha=230)
    return p.done()


def build():
    print("drawing cast, sets and props ...")
    P = {
        "m_heads": {e: merchant_head(e) for e in EXPRS}, "m_body": body(DRESS, DRESS_D, "frock", 2031),
        "l_heads": {e: lloyd_head(e) for e in EXPRS}, "l_body": body(hexrgb("#4b3a63"), hexrgb("#2c2140"), "apron", 2131),
        "c_heads": {e: captain_head(e) for e in EXPRS}, "c_body": body(GREY, GREY_D, "frock", 2231),
        "arm_m": arm(DRESS, DRESS_D, seed=2541, skin=S1), "arm_l": arm(hexrgb("#c9c4b4"), APRON_D, seed=2542, skin=S2),
        "arm_c": arm(GREY, GREY_D, seed=2543, skin=S4),
        "cafe": coffee_house(), "cfloor": floor_part(2511, "boards"),
        "harb": harbour_night(), "hfloor": waves_front(),
        "street": lombard_street(), "sfloor": floor_part(2611, "cobbles"),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "ship": ship_prop(), "ship_lean": ship_prop(sail=PAPER_D, lean=0.5, seed=2702), "wreck": wreck_prop(), "crate": crate(), "ledger": ledger(),
        "pulpit": pulpit(), "cup": cup_pot(), "news": news_sheet(), "policy": policy(), "sign": hanging_sign(), "table": table_front(),
        "drops": drops(),
        "crowd": [crowd_person(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("cafe", "harb", "street"):
        P[k + "_b"] = P[k].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: m (merchant) | l (Lloyd) | c (the captain). arm_rot: degrees for the lit arm (None = hidden). hold: (prop key, dx, dy, deg, scale)."""
    ph = {"m": 1, "l": 2, "c": 3}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        out.append(Draw(P[f"arm_{who}"], bm @ T(240, 150) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        out.append(Draw(P[key], bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def _set(P, name, floor, pool_key, t, blurred, py):
    return [Draw(P[name + ("_b" if blurred else "")], T(0, 0), depth=0.6),
            Draw(P[pool_key], T(540, py), depth=0.62, alpha=0.22 + 0.04 * math.sin(t * 2.2)),
            Draw(P[floor], T(0, 1380), depth=0.85)]


def cafe_set(P, t, blurred=False):
    return _set(P, "cafe", "cfloor", "pool_light", t, blurred, 640)


def harb_set(P, t, blurred=False):
    return [Draw(P["harb_b" if blurred else "harb"], T(0, 0), depth=0.6),
            Draw(P["hfloor"], T(0, 1420 + 6 * math.sin(t * 2.0)), depth=0.85)]


def street_set(P, t, blurred=False):
    return _set(P, "street", "sfloor", "pool_light", t, blurred, 700)


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def gallery(P, t, n=5, y=1500, sc=0.5, shock=0.0):
    items = []
    for i in range(n):
        x = 100 + i * (880 / max(1, n - 1))
        items.append(Draw(P["crowd"][i % 4], T(x, y + 8 * math.sin(t * 5 + i) - shock * 40 * pulse(t * 2 + i * 0.3, 0.2)) @ S(sc * (1.5 + 0.1 * (i % 2))), depth=1.0))
    return items


def drop_in(P, key, t, k, y=1000, sc=1.3, rot=-4, x=540):
    d = spring(k * 2.2)
    return [Draw(P[key], T(x, y + 520 * (1 - d)) @ Rot(rot + 4 * math.sin(t * 1.8)) @ S(sc + 0.12 * k), depth=1.0)]


def table(P, y=1560, sc=1.0):
    return [Draw(P["table"], T(540, y) @ S(sc), depth=1.0)]


def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location), times from the voice ═════════════════
L = {i: line_t(i) for i in range(len(VO["lines"]))}
LAST = len(VO["lines"]) - 1
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == LAST and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    POT = ("cup", 330, 40, -35, 0.34)

    def s_hook(t, k):          # frame 0: the merchant bursts in, soaked and shouting; Lloyd's pot spills over the table
        return cafe_set(P, t) + figure(P, "l", t, "shock", at=(260, 1030), sc=0.46, blinkable=False, arm_rot=-70, hold=POT) + \
            figure(P, "m", t, "shock", at=(680, 1000 + 30 * (1 - ease(min(1, k * 3)))), sc=0.6, blinkable=False, tilt=-6 + 10 * k, pop=pulse(k * 3, 0.04)) + \
            [Draw(P["drops"], T(520, 900 + 90 * k) @ S(1.6), depth=1.0, alpha=0.9)] + table(P, 1580, 0.95)

    def s_mclose(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "m", t, "shock" if k < 0.6 else "anger", at=(540, 900), tilt=-3 + 6 * k, pop=pulse(k * 2.5, 0.05), blinkable=False) + \
            [Draw(P["drops"], T(480, 560 + 360 * k) @ S(1.3), depth=1.0, alpha=0.8)]

    def s_cup(t, k):
        return stage_set(P, t, "pool_light") + drop_in(P, "cup", t, k, 1000, 1.5)

    def s_mask(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "m", t, "talk" if talking(t, 1) else "anger", at=(540, 900), tilt=2 - 4 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_lloyd(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "l", t, "smug" if k > 0.3 else "neutral", at=(540, 900), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04))

    def s_captain(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "c", t, "talk" if k > 0.4 else "neutral", at=(540, 900), tilt=2 - 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_room(t, k):
        return cafe_set(P, t) + figure(P, "l", t, "smug", at=(230, 1040), sc=0.48, arm_rot=-40) + figure(P, "c", t, "neutral", at=(560, 1060), sc=0.5, blinkable=False) + \
            figure(P, "m", t, "neutral", at=(880, 1050), sc=0.48, flip=True) + table(P, 1590, 0.95)

    def s_ledger(t, k):
        return stage_set(P, t, "pool_light") + drop_in(P, "ledger", t, k, 1000, 1.2, rot=3)

    def s_ship_in(t, k):
        return harb_set(P, t) + [Draw(P["ship"], T(150 + 560 * ease(k), 1330 + 8 * math.sin(t * 2.6)) @ Rot(2 * math.sin(t * 1.6)) @ S(0.82), depth=1.0)]

    def s_crates(t, k):
        items = harb_set(P, t, blurred=True)
        for i in range(4):
            d = k * 4 - i * 0.7
            if d > 0:
                items.append(Draw(P["crate"], T(220 + i * 210, 1180 - (1 - min(1, spring(d * 0.9))) * 640) @ Rot(-6 + i * 4) @ S(1.0), depth=1.0))
        return items

    def s_wreck(t, k):
        return harb_set(P, t, blurred=True) + [Draw(P["wreck"], T(540 + 6 * math.sin(t * 3), 1260 + 60 * k + 10 * math.sin(t * 2.4)) @ Rot(-4 + 8 * k) @ S(1.4), depth=1.0)]

    def s_pulpit(t, k):
        return stage_set(P, t, "pool_light") + drop_in(P, "pulpit", t, k, 1250, 1.2, rot=1)

    def s_reading(t, k):
        return cafe_set(P, t) + figure(P, "l", t, "talk" if talking(t, 4) else "smug", at=(540, 1050), sc=0.52, arm_rot=-50, blinkable=False) + \
            [Draw(P["pulpit"], T(540, 1620) @ S(0.62), depth=1.0)] + gallery(P, t, 5, y=1750, sc=0.34)

    def s_crowd_react(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "c", t, "joy", at=(300, 1000), sc=0.55, blinkable=False, pop=pulse(k * 3, 0.04)) + \
            figure(P, "m", t, "shock", at=(790, 1010), sc=0.55, flip=True, blinkable=False, pop=pulse(k * 3, 0.04)) + table(P, 1600, 1.0)

    def s_mjoy(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "m", t, "joy" if not talking(t, 5) else "talk", at=(540, 900), tilt=-3 + 6 * k, pop=pulse(k * 2.4, 0.05), blinkable=False)

    def s_coffee(t, k):
        return stage_set(P, t, "pool_light") + [Draw(P["cup"], T(540, 1000) @ Rot(-4 + 8 * k) @ S(1.5 + 0.1 * k), depth=1.0)]

    def s_lloyd_print(t, k):
        return cafe_set(P, t, blurred=True) + figure(P, "l", t, "joy" if k > 0.3 else "smug", at=(540, 900), tilt=2 - 3 * k, pop=pulse(k * 2.4, 0.05), blinkable=False)

    def s_news(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "news", t, k, 1000, 1.45, rot=-5)

    def s_under(t, k):
        return cafe_set(P, t) + figure(P, "c", t, "neutral", at=(250, 1050), sc=0.5, blinkable=False, arm_rot=-30) + \
            figure(P, "m", t, "smug", at=(820, 1040), sc=0.5, flip=True, arm_rot=-30) + [Draw(P["ledger"], T(540, 1450) @ S(0.62), depth=1.0)] + table(P, 1650, 1.0)

    def s_policy(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "policy", t, k, 1000, 1.45, rot=5)

    def s_sign(t, k):
        return street_set(P, t) + [Draw(P["sign"], T(540, 560 + 20 * math.sin(t * 1.5)) @ Rot(2 * math.sin(t * 1.5)) @ S(1.5), depth=1.0)]

    def s_lloyd_stage(t, k):
        return stage_set(P, t, "pool_light") + figure(P, "l", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + \
            [Draw(P["sign"], T(830, 1130) @ S(0.62), depth=1.0), Draw(P["plinth"], T(540, 1270))]

    def s_full(t, k):
        return cafe_set(P, t) + figure(P, "l", t, "talk" if talking(t, 8) else "joy", at=(540, 1040), sc=0.5, arm_rot=-50, blinkable=False) + \
            [Draw(P["pulpit"], T(540, 1620) @ S(0.6), depth=1.0)] + gallery(P, t, 7, y=1750, sc=0.34, shock=1.0)

    def s_pair(t, k):
        return stage_set(P, t) + figure(P, "l", t, "smug", at=(380, 860), tilt=2 - 3 * k) + \
            figure(P, "m", t, "joy", at=(900, 1330), sc=0.46, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    close = (540, 500, 1.6, -1.0)
    wide0, wide1 = (540, 1000, 1.0, 0), (540, 980, 1.12, 0)
    ins0, ins1 = (540, 960, 1.0, 0), (540, 940, 1.1, 0)
    return [
        (0.0, 2.6, s_hook, (540, 1000, 0.95, 0), (540, 960, 1.06, 0), "cafe"),
        (2.6, 4.4, s_mclose, close, (540, 500, 1.8, 1), "cafe"),
        (4.4, L[1][0], s_cup, ins0, ins1, "stage"),
        (L[1][0], 9.9, s_mask, close, (540, 500, 1.8, 1), "cafe"),
        (9.9, 11.9, s_lloyd, close, (540, 500, 1.8, 1), "cafe"),
        (11.9, 13.7, s_captain, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "cafe"),
        (13.7, L[3][0], s_room, wide0, wide1, "cafe"),
        (L[3][0], 17.8, s_ledger, ins0, ins1, "stage"),
        (17.8, 19.1, s_ship_in, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "harb"),
        (19.1, 20.3, s_crates, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "harb"),
        (20.3, L[4][0], s_wreck, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "harb"),
        (L[4][0], 23.0, s_pulpit, ins0, ins1, "stage"),
        (23.0, 25.1, s_reading, wide0, wide1, "cafe"),
        (25.1, L[5][0], s_crowd_react, (540, 560, 1.3, -1), (540, 540, 1.5, 1), "cafe"),
        (L[5][0], 28.1, s_mjoy, close, (540, 500, 1.8, 1), "cafe"),
        (28.1, L[6][0], s_coffee, ins0, ins1, "stage"),
        (L[6][0], 31.6, s_lloyd_print, close, (540, 500, 1.8, 1), "cafe"),
        (31.6, L[7][0], s_news, ins0, ins1, "stage"),
        (L[7][0], 37.0, s_under, wide0, wide1, "cafe"),
        (37.0, 39.0, s_policy, ins0, ins1, "stage"),
        (39.0, L[8][0], s_sign, (540, 800, 1.1, 0), (540, 780, 1.25, 0), "street"),
        (L[8][0], 43.1, s_lloyd_stage, (540, 1000, 0.95, 0), (540, 960, 1.1, 0), "stage"),
        (43.1, L[9][0], s_full, wide0, wide1, "cafe"),
        (L[9][0], 47.8, s_pair, (540, 1000, 0.95, 0), (540, 960, 1.1, 0), "stage"),
        (47.8, CTA_START, s_homepage, ins0, ins1, "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════
KEY = {"1688", "ship", "news", "pulpit", "1696", "lloyds", "london", "insurers", "first", "coffee", "answered", "lost", "arriving"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < LAST]                    # the CTA card carries the last line
    norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
    for w in words:
        cur.append(w)
        end = w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13
        if end:
            out.append((cur[0]["s"], " ".join(f"*{x['w']}*" if norm(x["w"]) in KEY else x["w"] for x in cur)))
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
    if t < 2.4:                                                             # the hook card: the first shot's own words
        img = brand.caption(img, "*Where's my ship?*", 9, y=250, size=84)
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
        ts = [min((s[0] + s[1]) / 2, CTA_START - 0.05) for s in SH] + [CTA_HIT + 1.5]
        ims = [frame_at(P, SH, card, fin, t).resize((270, 480), Image.LANCZOS) for t in ts]
        cols = 8
        sheet = Image.new("RGB", (cols * 280, ((len(ims) + cols - 1) // cols) * 490), (25, 25, 30))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 280, (i // cols) * 490))
        sheet.save(REEL / "contact.jpg", quality=86)
        frame_at(P, SH, card, fin, 0.1).save(REEL / "frame0.png")
        print("wrote", REEL / "contact.jpg")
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
