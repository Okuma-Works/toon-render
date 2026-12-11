"""toon-21-howe-hummel-v2 (redo: opens on the man behind bars): "Lawyers couldn't advertise. They lit a sign." (~53 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-21-howe-hummel/story.md. Sources: sources/toon-21-howe-hummel.md.
Voice: reels/toon-21-howe-hummel/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (William Howe, Abraham Hummel, a jail official and a nervous witness, the last two invented and unnamed), new sets (the jail
wall and street, the law office, the courtroom). Light colour of this story: saffron (the sign, the cell windows, the lamps).

Usage (from toon-render/toon):  python -P scenes/toon_21_howe_hummel.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-21-howe-hummel-v2"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#f0c2a0"), hexrgb("#8a5a86"), hexrgb("#f8dcc0")
SKIN2, SKIN2_D = hexrgb("#e8b08e"), hexrgb("#80528a")
SKIN3, SKIN3_D = hexrgb("#e2b394"), hexrgb("#7a4f84")
SKIN4, SKIN4_D = hexrgb("#c98f70"), hexrgb("#6f4678")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#a8730f")
GLOW = hexrgb("#fff0c2")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3a2c4e"), hexrgb("#221a34")
HAIR, HAIR_D = hexrgb("#1c1426"), hexrgb("#0e0a16")
GREYHAIR = hexrgb("#c9cbe0")
PAPER, PAPER_D = hexrgb("#e4ddc8"), hexrgb("#a9a38f")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
COAT, COAT_D = hexrgb("#1c2a8a"), hexrgb("#121b5e")
FROCK, FROCK_D = hexrgb("#10101c"), hexrgb("#07070e")
GREY, GREY_D = hexrgb("#4a5278"), hexrgb("#2f3558")
NAVY, NAVY_D = hexrgb("#1a2150"), hexrgb("#0f1433")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
TEAR = hexrgb("#bcd0ff")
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


def arch_window(p, x, y, w, h, sky=SKY, sill=STONE):
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], sky, w=5)
    for k in range(4):
        p.fill(ellipse(x + 20 + (k * 37) % (w - 40), y + 60 + (k * 53) % 120, 2.2, 2.2, 6), PALE, jitter=0, alpha=180)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4)
    p.ink([(x + 4, y + h * 0.55), (x + w - 4, y + h * 0.55)], w=4)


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


def cols(p, x0, x1, y0, rows, step=34, alpha=210, col=None):
    for k in range(rows):
        p.ink([(x0, y0 + k * step), (x1 - 40 * ((k * 7) % 3) * 0.4, y0 + k * step + 2)], w=4.4, color=col or BLUE_D, alpha=alpha)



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


def arm(sleeve, sleeve_d, reach=330, seed=541, skin=None, rings=False):
    """An arm reaching right with an open hand. Pivot = shoulder. rings: jewelled rings on the fingers."""
    p = Part(reach + 260, 360, 130, 180, seed=seed, pivot=(0, 0))
    s = tube([(0, 0), (reach * 0.4, 50), (reach, 36)], [118, 100, 84])
    p.shape(s, sleeve, w=4.5)
    p.fill(tube([(reach * 0.35, 60), (reach, 44)], [36, 26]), sleeve_d, jitter=0.5)
    p.shape([(reach - 12, 0), (reach + 44, -4), (reach + 58, 76), (reach - 4, 82)], (skin or (SKIN,))[0], w=4)
    hand_fingers(p, reach + 40, 2, 4, 74, 22, lit=True, angle=-0.05, spread=0.08, skin=skin)
    if rings:
        for i in range(4):
            x, y = reach + 40 + 26, 2 + i * 22 * 0.92 + 10
            p.shape(ellipse(x, y, 7, 13, 10), GOLD, w=2.6)
            p.shape(ellipse(x + 2, y - 11, 6, 6, 8), (GLOW, BLUE_L, TEAR, GLOW)[i], w=2)
        p.sparkle(reach + 70, 6, 14)
    return p.done()


# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def howe_head(expr, seed=611):
    """William Howe (historical, died 1902), caricature: huge round head, bulging eyes, a thick bulb nose, a wave of swept-back hair with
    curls, grey side whiskers flaring to the chin; when he weeps (shock) two streams of tears run down."""
    p = Part(900, 1200, 450, 1080, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.32, chin=6 + jaw * 30)
    _head_base(p, seed, face, SKIN2, SKIN2_D, 184)
    p.fill([(-150, -640), (-70, -690), (-50, -560), (-120, -520)], SKIN, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(70, -430), nose="long", mouth_y=-125, mw=48, jaw=jaw, skin=S2, brow_w=16)
    p.shape(ellipse(8, -262, 58, 50, 16), SKIN2, w=4.4)                                                   # bulb nose
    p.fill(ellipse(26, -252, 36, 32, 12), SKIN2_D, jitter=0.6, alpha=150)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 70, -430, 36, 30, 16)[:12], w=3, color=FINE, alpha=170)                        # bags under the bulging eyes
        p.ink([(sx * 40, -352), (sx * 70, -340), (sx * 110, -352)], w=3, color=FINE, alpha=200)
        p.ink([(sx * 130, -250), (sx * 164, -150), (sx * 124, -70)], w=3, color=FINE, alpha=200)           # jowls
    p.ticks(ellipse(120, -290, 40, 40, 12), n=10, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.8, gaps=3)
    if expr == "shock":                                                                                    # weeping
        for sx in (-1, 1):
            p.shape(tube([(sx * 78, -392), (sx * 92, -330), (sx * 100, -250)], [20, 16, 12]), TEAR, w=3)
            p.shape(ellipse(sx * 100, -226, 14, 20, 10), TEAR, w=3)
            p.shape(ellipse(sx * 64, -372, 11, 15, 10), TEAR, w=2.6)
            p.sparkle(sx * 96, -300, 10, color=PALE)
    p.reseed(seed + 40)
    p.shape([(-160, -460), (-150, -620), (-96, -706), (0, -732), (96, -706), (150, -620), (160, -460), (120, -540), (60, -668), (0, -684),
             (-60, -668), (-120, -540)], HAIR, w=5)                                                        # swept wave of hair
    for k in range(3):
        p.ink([(-110 + k * 50, -690 + k * 6), (-60 + k * 50, -720), (-20 + k * 50, -690)], w=3.6, color=BLUE_L, alpha=190)
    for sx in (-1, 1):                                                                                     # side whiskers
        p.shape([(sx * 150, -520), (sx * 230, -400), (sx * 250, -170), (sx * 170, -30), (sx * 110, -160), (sx * 140, -330)], GREYHAIR, w=5)
        p.dash_row([(sx * 160, -430), (sx * 200, -270), (sx * 160, -90)], spacing=11, length=8, w=2, color=BLUE_L, angle=0.2, alpha=170)
    p.sparkle(-56, -700, 14)
    return p.done()


def hummel_head(expr, seed=711):
    """Abraham Hummel (historical, died 1926), caricature: narrow sharp face, a long pointed nose and chin, round spectacles, a waxed
    moustache with up-turned tips, slick centre-parted hair under a small bowler."""
    p = Part(840, 1150, 420, 1050, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.92, y) for x, y in _face(0.92, chin=18 + jaw * 28)]
    _head_base(p, seed, face, SKIN, SKIN_D, 126)
    p.fill([(-120, -640), (-60, -690), (-44, -560), (-100, -520)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(48, -430), nose="long", mouth_y=-120, mw=34, jaw=jaw, skin=S1, brow_w=7)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 48, -430, 38, 34, 20), w=4.2, color=INK)                                        # spectacles
        p.ink([(sx * 86, -432), (sx * 126, -440)], w=3.2)
    p.ink([(-12, -432), (12, -432)], w=3.6)
    p.ink([(-84, -240), (-96, -150), (-60, -70)], w=3, color=FINE, alpha=190)
    p.ink([(84, -240), (96, -150), (60, -70)], w=3, color=FINE, alpha=190)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                     # waxed moustache
        p.shape([(sx * 6, -190), (sx * 70, -200), (sx * 130, -186), (sx * 168, -236), (sx * 150, -170), (sx * 80, -150), (sx * 6, -156)],
                HAIR, w=4.4)
    p.shape([(-92, -560), (-80, -650), (0, -680), (80, -650), (92, -560), (60, -600), (0, -616), (-60, -600)], HAIR, w=4.6)   # slick hair
    p.shape([(-104, -600), (-90, -716), (0, -764), (90, -716), (104, -600), (130, -590), (0, -566), (-130, -590)], hexrgb("#10122a"), w=5)  # bowler
    p.shape([(-100, -612), (100, -612), (96, -646), (-96, -646)], BLUE_D, w=3.4)
    p.dash_row([(-70, -730), (0, -748), (70, -730)], spacing=13, length=8, w=2, color=BLUE_L, angle=1.3, alpha=170)
    p.sparkle(-46, -716, 14)
    return p.done()


def witness_head(expr, seed=811):
    """A nervous witness (invented, nobody named): thin face, huge ears, a long nose, a flat cloth cap; sweat drops when he is shocked."""
    p = Part(780, 1250, 390, 1150, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = [(x * 0.9, y) for x, y in _face(0.9, chin=14 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 130, -420, 44, 70, 14), SKIN3 if sx < 0 else SKIN3_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN3, jitter=0)
    p.fill([(50, -780), (300, -780), (300, 80), (-20, 80), (40, -300)], SKIN3_D, clip="face", jitter=1.2)
    features(p, seed, expr, eye=(50, -430), nose="long", mouth_y=-140, mw=32, jaw=jaw, skin=S3, brow_w=8)
    p.ticks(ellipse(66, -250, 24, 26, 10), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.0, gaps=3)
    if expr in ("shock", "anger"):                                                                        # sweat
        for sx, y in ((-1, -600), (1, -540), (-1, -480)):
            p.shape([(sx * 120, y), (sx * 108, y + 36), (sx * 132, y + 36)], TEAR, w=2.6)
    p.reseed(seed + 40)
    p.shape([(-124, -620), (-120, -700), (0, -730), (120, -700), (124, -620), (60, -650), (-60, -650)], GREY, w=5)    # cloth cap
    p.shape([(-130, -630), (140, -640), (230, -610), (60, -590)], GREY_D, w=4.6)
    p.dots([(-100, -700), (100, -700), (100, -640), (-100, -640)], n=14, r=(1.6, 2.6), color=BLUE_L, alpha=170)
    p.sparkle(-60, -700, 12)
    return p.done()


def official_head(expr, seed=911):
    """A jail official (invented, nobody named): heavy square head, huge grey mutton chops, a bulb nose, a peaked cap with a gold badge."""
    p = Part(860, 1250, 430, 1130, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = _face(1.38, chin=4 + jaw * 30)
    _head_base(p, seed, face, SKIN4, SKIN4_D, 196)
    features(p, seed, expr, eye=(72, -430), nose="long", mouth_y=-125, mw=46, jaw=jaw, skin=S4, brow_w=12)
    p.shape(ellipse(10, -250, 54, 46, 16), SKIN4, w=4.4)
    p.fill(ellipse(26, -240, 32, 28, 12), SKIN4_D, jitter=0.6, alpha=150)
    p.ticks(ellipse(150, -270, 44, 46, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                     # mutton chops
        p.shape([(sx * 150, -500), (sx * 240, -400), (sx * 250, -160), (sx * 170, -40), (sx * 120, -170), (sx * 140, -330)], GREYHAIR, w=5)
        p.dash_row([(sx * 160, -420), (sx * 205, -280), (sx * 170, -100)], spacing=11, length=8, w=2, color=BLUE_L, angle=0.2, alpha=170)
    p.shape([(-150, -600), (-140, -730), (0, -760), (140, -730), (150, -600), (190, -560), (0, -520), (-190, -560)], NAVY, w=5.4)     # cap
    p.shape([(-190, -560), (190, -560), (200, -520), (0, -490), (-200, -520)], FROCK, w=4.6)
    p.shape(ellipse(0, -650, 30, 30, 12), GOLD, w=3.4)
    p.sparkle(-8, -660, 14)
    return p.done()


def body(col, col_d, kind, seed):
    """'waist' = Howe's blue coat over a loud waistcoat with a gold chain and a jewelled pin; 'frock' = Hummel's long black coat with a
    white wing collar and bow tie; 'coat' = the witness's patched grey coat; 'uniform' = the official's navy double-breasted coat.
    Pivot = neck."""
    p = Part(900, 940, 450, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "waist":
        b = [(-48, 20), (-240, 70), (-340, 190), (-380, 840), (380, 840), (340, 190), (240, 70), (48, 20)]
    elif kind == "frock":
        b = [(-48, 20), (-200, 70), (-270, 190), (-290, 420), (-330, 840), (330, 840), (290, 420), (270, 190), (200, 70), (48, 20)]
    else:
        b = [(-48, 20), (-230, 70), (-330, 190), (-340, 840), (340, 840), (330, 190), (230, 70), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (460, 0), (460, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "waist":
        p.shape([(-150, 40), (150, 40), (190, 760), (-190, 760)], LIGHT, w=4.8)                          # loud waistcoat
        for k in range(7):
            x = -150 + k * 50
            p.ink([(x, 60), (x + (k - 3) * 8, 750)], w=7, color=BLUE_D, alpha=210)
        p.dots([(-140, 80), (140, 80), (170, 740), (-170, 740)], n=26, r=(2, 3.4), color=PALE, alpha=220)
        p.shape([(-52, 14), (52, 14), (62, 100), (0, 76), (-62, 100)], PALE, w=3.6)                       # cravat
        p.shape(ellipse(0, 90, 16, 16, 10), GLOW, w=3)
        p.sparkle(-6, 82, 16)
        for y in (260, 400, 540):
            p.shape(ellipse(0, y, 15, 15, 10), GOLD, w=3)
        p.ink([(-120, 330), (-30, 390), (70, 370)], w=4, color=GOLD)                                       # watch chain
        p.shape(ellipse(80, 392, 20, 20, 12), GOLD, w=3.2)
        p.shape([(-130, 40), (-60, 40), (-70, 300), (-150, 280)], col_d, w=4.4)
    elif kind == "frock":
        p.shape([(-120, 40), (120, 40), (120, 600), (-120, 600)], PALE, w=4.6)
        p.shape([(-52, 14), (52, 14), (40, 96), (0, 70), (-40, 96)], PALE, w=3.6)
        p.shape([(-30, 40), (30, 40), (22, 84), (-22, 84)], BLUE, w=3)                                    # bow tie
        p.shape(ellipse(0, 62, 8, 8, 8), BLUE_D, w=2)
        for y in (200, 330, 460):
            p.shape(ellipse(0, y, 11, 11, 10), INK, w=2)
        p.dash_row([(-250, 130), (0, 100), (250, 130)], spacing=20, length=10, w=2.4, color=BLUE_L, angle=1.4, alpha=150)
    elif kind == "coat":
        p.shape([(-120, 40), (120, 40), (140, 700), (-140, 700)], PALE_D, w=4.6)
        p.shape([(-90, 14), (90, 14), (120, 170), (0, 120), (-120, 170)], BLUE_D, w=4.6)                  # scarf
        for q in range(6):
            p.ink([(-100 + q * 40, 40), (-90 + q * 40, 150)], w=3, color=BLUE_L, alpha=170)
        for px, py in ((-240, 420), (200, 600)):
            p.shape([(px, py), (px + 80, py), (px + 80, py + 80), (px, py + 80)], GREY_D, w=3.6)           # patches
            p.dash_row([(px - 4, py - 4), (px + 84, py - 4)], spacing=12, length=7, w=2, color=PALE, angle=1.4)
    else:
        p.shape([(-60, 40), (60, 40), (170, 800), (-170, 800)], col_d, w=4.6)
        for sx in (-1, 1):
            for y in (170, 300, 430, 560):
                p.shape(ellipse(sx * 86, y, 15, 15, 10), GOLD, w=3)
                p.sparkle(sx * 86 - 3, y - 4, 8)
        p.shape(box(-260, 650, 260, 700, 8), FROCK, w=5)                                                   # belt
        p.shape(ellipse(150, 690, 30, 30, 12), GOLD, w=4)
        p.sparkle(144, 680, 14)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def tombs_wall(seed=921):
    """The Tombs by night: one huge heavy stone wall with exactly 25 barred windows (5 x 5). 23 are lit saffron from the street, two are
    dark. A moon and a few stars above; a stone base and a pavement below."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.fill(wall, SKY, jitter=0, smooth=False)
    for i in range(30):
        p.fill(ellipse(-480 + p.rng.random() * 2040, -80 + p.rng.random() * 220, 2.6, 2.6, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(930, 60, 46, 46, 20), PALE, w=3)
    face = [(-480, 90), (1580, 90), (1580, 1160), (-480, 1160)]
    p.mask("wall", face, jitter=0.3)
    p.fill(face, STONE, jitter=0, smooth=False)
    p.fill([(820, 90), (1600, 90), (1600, 1160), (420, 1160)], STONE_D, clip="wall", jitter=1.0)
    for r in range(11):                                                                         # stone courses
        y = 130 + r * 100
        p.ink([(-470, y), (1570, y + 3)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
        for c in range(-3, 11):
            x = c * 230 + (115 if r % 2 else 0)
            p.ink([(x, y), (x + 2, y + 100)], w=2.2, color=FINE, alpha=110)
    p.shape(box(-500, 60, 1600, 130, 8), WALL_D, w=6)                                           # heavy cornice
    p.shape(box(-500, 1100, 1600, 1170, 8), WALL_D, w=6)                                        # base course
    dark = {(1, 3), (3, 0)}
    for r in range(5):
        for c in range(5):
            x, y = 70 + c * 188, 190 + r * 150
            lit = (r, c) not in dark
            p.shape(box(x, y, x + 110, y + 112, 8), LIGHT if lit else WALL_D, w=5)
            if lit:
                p.fill(ellipse(x + 55, y + 56, 40, 36, 14), GLOW, jitter=0, alpha=170)
                p.fill(ellipse(x + 55, y + 56, 120, 110, 20), LIGHT, jitter=0, alpha=22)
            for k in range(1, 4):
                p.ink([(x + k * 27.5, y + 4), (x + k * 27.5, y + 110)], w=5, color=INK)
            p.shape(box(x - 12, y + 112, x + 122, y + 130, 4), STONE_D, w=3.4)
    p.fill([(-500, 1170), (1600, 1170), (1600, 1580), (-500, 1580)], hexrgb("#0e1124"), jitter=0, smooth=False)
    p.sparkle(120, 230, 22)
    return p.done()


def law_office(seed=941):
    """The law office at night: a tall arched window with the saffron sign's glow outside, shelves of law books, a big desk with a lamp
    and a ledger, a hat stand."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1a1f4a"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#10143a"), clip="wall", jitter=1.0)
    p.dots([(-500, -100), (1600, -100), (1600, 1100), (-500, 1100)], n=120, r=(2.2, 4.0), color=BLUE_L, alpha=70)
    arch_window(p, 380, 160, 340, 700, sky=LIGHT_D)
    p.fill(ellipse(550, 480, 280, 330, 24), GLOW, jitter=0, alpha=90)
    for x0 in (-460, 840):                                                                       # bookcases
        p.shape(box(x0, 160, x0 + 380, 1100, 10), WOOD, w=6)
        for r in range(5):
            y = 200 + r * 180
            p.shape(box(x0 + 20, y, x0 + 360, y + 150, 4), WOOD_D, w=3.6)
            x = x0 + 32
            k = 0
            while x < x0 + 340:
                bw = 26 + (k * 7) % 22
                p.shape(box(x, y + 14 + (k % 3) * 8, x + bw, y + 146, 3), (BLUE_D, LIGHT_D, GREY, PAPER_D, STONE)[k % 5], w=2.8)
                x += bw + 4
                k += 1
    p.reseed(seed + 1)
    p.shape(box(-140, 880, 860, 940, 10), WOOD, w=6)                                             # desk
    p.shape(box(-100, 940, 820, 1180, 10), WOOD_D, w=6)
    p.shape(box(540, 760, 740, 880, 8), BLUE_D, w=5)                                             # ledger
    p.ink([(640, 764), (640, 878)], w=4)
    p.ink([(310, 880), (310, 790)], w=7, color=GOLD)                                             # lamp
    p.shape([(250, 790), (370, 790), (340, 720), (280, 720)], LIGHT_D, w=4.6)
    p.fill(ellipse(310, 800, 40, 12, 10), GLOW, jitter=0)
    p.sparkle(290, 740, 20)
    p.fill(ellipse(310, 820, 260, 220, 24), LIGHT, jitter=0, alpha=30)
    p.ink([(1300, 200), (1300, 900)], w=10, color=INK)                                           # hat stand
    p.ink([(1300, 900), (1220, 960)], w=8)
    p.ink([(1300, 900), (1380, 960)], w=8)
    for dx, hy in ((-70, 240), (70, 300)):
        p.shape(ellipse(1300 + dx, hy, 60, 26, 14), FROCK, w=4.4)
    return p.done()


def court_room(seed=961):
    """A courtroom at night: panelled wall, two tall arched windows, a raised witness stand with a rail on the right, a jury box with
    benches on the left, saffron lamps."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-480, 1600, 200):
        p.shape(box(x, 520, x + 160, 1200, 10), WALL_D, w=3.4)
    for x in (-130, 560):
        arch_window(p, x, 200, 240, 640, sill=WOOD)
    p.reseed(seed + 1)
    p.shape(box(500, 720, 1040, 1120, 10), WOOD, w=6)                                            # witness stand
    p.fill([(800, 720), (1040, 720), (1040, 1120), (740, 1120)], WOOD_D, jitter=0.7, alpha=200)
    p.shape(box(480, 680, 1060, 740, 8), GOLD_D, w=5)
    for x in range(520, 1040, 70):
        p.shape([(x, 740), (x + 30, 740), (x + 32, 900), (x - 2, 900)], WOOD_D, w=3)
    p.shape(box(-480, 920, 360, 1000, 8), WOOD, w=5.6)                                           # jury box rail
    for x in range(-460, 360, 80):
        p.shape([(x, 1000), (x + 36, 1000), (x + 40, 1130), (x - 4, 1130)], WOOD_D, w=3)
    p.shape(box(-480, 1130, 360, 1180, 8), WOOD, w=5)
    for x in (400, 1440):                                                                        # lamps
        p.ink([(x, 560), (x, 640)], w=5)
        p.shape([(x - 44, 560), (x + 44, 560), (x + 30, 500), (x - 30, 500)], hexrgb("#2d3560"), w=4.4)
        p.fill(ellipse(x, 566, 34, 12, 10), GLOW, jitter=0)
        p.sparkle(x - 14, 520, 14)
        p.fill(ellipse(x, 620, 220, 240, 24), LIGHT, jitter=0, alpha=28)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def sign_big(seed=1101):
    """The sign: a long saffron-lit board on iron posts above a roof ridge, bulbs round the edge, HOWE & HUMMEL in big dash letters and
    LAW OFFICES under it, glow all round. Lettering is dashes (no readable text), like every masthead in this kit."""
    p = Part(1400, 640, 700, 360, seed=seed)
    p.fill(ellipse(0, -60, 640, 260, 36), LIGHT, jitter=0, alpha=60)
    for x in (-440, 440):
        p.shape(box(x - 22, 40, x + 22, 260, 4), IRON, w=5.6)
    p.shape([(-640, 240), (640, 240), (690, 300), (-690, 300)], WALL_D, w=6)                  # roof ridge
    p.shape(box(-90, 150, -20, 250, 4), STONE, w=5)
    p.shape(box(-600, -230, 600, 70, 16), IRON_D, w=7.4)                                      # board
    p.shape(box(-570, -200, 570, 40, 12), NAVY, w=5)
    for k in range(25):                                                                       # bulbs
        x = -570 + k * 47.5
        for y in (-216, 54):
            p.shape(ellipse(x, y, 10, 10, 8), GLOW if k % 2 else LIGHT, w=2.2)
    p.dash_row([(-500, -120), (0, -128), (500, -120)], spacing=26, length=24, w=11, color=GLOW, angle=1.5)
    p.dash_row([(-500, -118), (0, -126), (500, -118)], spacing=26, length=24, w=11, color=LIGHT, angle=1.5, alpha=0)
    p.ink([(-400, -64), (400, -64)], w=4, color=LIGHT, taper=(0.02, 0.02))
    p.dash_row([(-340, -8), (0, -12), (340, -8)], spacing=22, length=16, w=7, color=LIGHT, angle=1.5)
    p.sparkle(-520, -170, 34, color=GLOW)
    return p.done()


def rulebook(seed=1111):
    """The bar's rulebook: a heavy blue book with a gold title in dashes, stamped across with a huge hand-drawn NO (N and O) in ink."""
    p = Part(900, 1000, 450, 500, seed=seed)
    nm = p.shape(box(-340, -420, 340, 420, 16, 6), BLUE_D, w=6.4)
    p.fill([(120, -420), (350, -420), (350, 420), (80, 420)], hexrgb("#121b5e"), clip=nm, jitter=0.6, alpha=210)
    p.shape(box(-340, -420, -280, 420, 6), hexrgb("#121b5e"), w=5)
    p.shape(box(-210, -340, 270, -200, 8), PAPER, w=5)
    p.dash_row([(-150, -270), (0, -276), (210, -270)], spacing=18, length=12, w=5, color=BLUE_D, angle=1.5)
    p.ink(box(-300, -380, 300, 380, 12) + [box(-300, -380, 300, 380, 12)[0]], w=4, color=GOLD, alpha=230)
    p.ink([(-190, 330), (-190, 0)], w=40, color=INK, taper=(0.1, 0.1), wobble=0.3)               # N
    p.ink([(-190, 0), (-30, 330)], w=40, color=INK, taper=(0.1, 0.1), wobble=0.3)
    p.ink([(-30, 330), (-30, 0)], w=40, color=INK, taper=(0.1, 0.1), wobble=0.3)
    oo = ellipse(170, 165, 100, 150, 28)
    p.ink(oo + [oo[0], oo[1]], w=40, color=INK, taper=(0.02, 0.02), wobble=0.3)                  # O
    p.ink([(-190, 330), (-190, 0)], w=14, color=PALE, taper=(0.1, 0.1), alpha=150)
    p.sparkle(250, -330, 26)
    return p.done()


def newspaper(seed=1121):
    """A broadsheet: masthead panel with dashes, a big headline in dashes, three columns of print."""
    p = Part(760, 960, 380, 480, seed=seed)
    nm = p.shape(box(-300, -420, 300, 420, 14, 6), PAPER, w=6)
    p.fill([(120, -420), (310, -420), (310, 420), (80, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-260, -380, 260, -270, 8), BLUE_D, w=4.8)
    p.dash_row([(-200, -325), (0, -332), (200, -325)], spacing=15, length=10, w=4.4, color=PALE, angle=1.5)
    p.dash_row([(-230, -220), (0, -226), (230, -220)], spacing=24, length=20, w=10, color=INK, angle=1.5)
    p.dash_row([(-230, -150), (0, -154), (120, -150)], spacing=24, length=20, w=10, color=INK, angle=1.5)
    p.ink([(-260, -100), (260, -100)], w=5)
    for x0, x1 in ((-260, -104), (-70, 70), (104, 260)):
        cols(p, x0, x1, -50, 11, 38)
    p.sparkle(-200, -330, 18)
    return p.done()


def rings_prop(seed=1131):
    """A close-up of a big hand wearing four jewelled rings, a saffron glint on each stone."""
    p = Part(1000, 800, 500, 400, seed=seed)
    p.shape([(-260, 120), (-100, -120), (180, -140), (260, 60), (200, 300), (-100, 330)], SKIN2, w=6.4)
    p.fill([(60, -130), (180, -140), (260, 60), (200, 300), (60, 250)], SKIN2_D, jitter=0.6, alpha=160)
    for i in range(4):
        x0, y0 = -170 + i * 100, -110 + abs(i - 1.5) * 18
        c = [(x0, y0 + 120), (x0 + 6, y0 - 40), (x0 + 4, y0 - 160)]
        p.reseed(seed + 10 + i)
        p.shape(tube(c, [78, 74, 62]), SKIN2, w=5)
        p.ink([(x0 - 22, y0 - 20), (x0 + 22, y0 - 14)], w=3, color=FINE)
        p.shape(box(x0 - 30, y0 - 60, x0 + 38, y0 - 28, 6), GOLD, w=4.4)                    # ring
        p.shape(ellipse(x0 + 4, y0 - 76, 22, 22, 12), (GLOW, BLUE_L, TEAR, GLOW)[i], w=4)   # stone
        p.sparkle(x0 - 6, y0 - 86, 26 - i * 2, color=PALE)
    p.fill(ellipse(0, -20, 420, 260, 30), LIGHT, jitter=0, alpha=24)
    return p.done()


def keyring(seed=1141):
    """A big iron ring of three jail keys with a saffron glint."""
    p = Part(800, 900, 400, 450, seed=seed)
    p.ink(ellipse(0, -250, 150, 150, 28), w=26, color=INK)
    p.ink(ellipse(0, -250, 150, 150, 28), w=16, color=IRON)
    for k, (dx, ln) in enumerate(((-70, 440), (0, 520), (70, 400))):
        p.reseed(seed + k)
        p.shape(box(dx - 22, -120, dx + 22, -120 + ln, 6), IRON, w=5.6)
        p.shape(ellipse(dx, -120, 40, 40, 14), GOLD_D if k % 2 else GOLD, w=4.4)
        p.shape(box(dx + 22, -120 + ln - 90, dx + 76, -120 + ln - 40, 4), IRON, w=4.4)
        p.shape(box(dx + 22, -120 + ln - 40, dx + 56, -120 + ln, 4), IRON, w=4.4)
    p.sparkle(-34, -260, 30)
    return p.done()


def calendar(seed=1151):
    """A calendar sheet showing a huge hand-drawn 1907 in ink, two binder rings on top."""
    p = Part(900, 900, 450, 450, seed=seed)
    nm = p.shape(box(-340, -380, 340, 380, 14, 6), PAPER, w=6)
    p.fill([(120, -380), (350, -380), (350, 380), (80, 380)], PAPER_D, clip=nm, jitter=0.6, alpha=170)
    p.shape(box(-340, -380, 340, -250, 10), BLUE_D, w=5)
    for x in (-150, 150):
        p.shape(ellipse(x, -390, 24, 24, 12), PAPER_D, w=4)
    p.ink([(-250, -60), (-220, -80), (-220, 160)], w=26, color=INK, taper=(0.1, 0.1), wobble=0.3)           # 1
    p.ink(ellipse(-80, -20, 42, 52, 20), w=26, color=INK, taper=(0.02, 0.02), wobble=0.3)                    # 9
    p.ink([(-40, -20), (-34, 140), (-90, 170)], w=24, color=INK, taper=(0.1, 0.1), wobble=0.3)
    p.ink(ellipse(100, 40, 44, 74, 20), w=26, color=INK, taper=(0.02, 0.02), wobble=0.3)                     # 0
    p.ink([(190, -30), (290, -30), (230, 150)], w=26, color=INK, taper=(0.1, 0.1), wobble=0.3)               # 7
    for y in (-230,):
        p.dash_row([(-200, y), (0, y - 6), (200, y)], spacing=18, length=12, w=5, color=PALE, angle=1.5)
    p.sparkle(250, 280, 22)
    return p.done()


def bars(seed=1161):
    """Foreground iron bars (a cell window), full height, to draw OVER a face."""
    p = Part(1400, 1800, 700, 900, seed=seed)
    for x in range(-560, 600, 190):
        p.shape(box(x - 18, -900, x + 18, 900, 4), IRON, w=6)
        p.fill([(x + 4, -900), (x + 18, -900), (x + 18, 900), (x, 900)], IRON_D, jitter=0.4, alpha=210)
        p.sparkle(x - 6, -300 + (x % 7) * 20, 16)
    p.shape(box(-700, -560, 700, -500, 6), IRON, w=6)
    p.shape(box(-700, 500, 700, 560, 6), IRON, w=6)
    return p.done()


def witness_stand(seed=1171):
    """The foreground face of the witness stand: carved wood, a gold rail, to draw over a standing witness's lower body."""
    p = Part(1000, 700, 500, 100, seed=seed)
    nm = p.shape([(-460, 60), (460, 60), (480, 640), (-480, 640)], WOOD, w=7)
    p.fill([(180, 60), (460, 60), (480, 640), (120, 640)], WOOD_D, clip=nm, jitter=0.7, alpha=200)
    for k in range(-1, 2):
        p.shape(box(k * 300 - 110, 160, k * 300 + 110, 560, 10), WOOD_D, w=4)
        p.ink(ellipse(k * 300, 360, 46, 46, 16), w=3, color=GOLD_D, alpha=210)
    p.shape([(-480, 30), (480, 30), (480, 80), (-480, 80)], GOLD_D, w=5.4)
    p.sparkle(-300, 54, 22)
    return p.done()


def street_sign(seed=1181):
    """A lamp-post street sign: a blue plate with CENTRE ST in dashes on an iron post."""
    p = Part(900, 1100, 450, 550, seed=seed)
    p.shape(box(-30, -280, 30, 520, 6), IRON, w=6)
    p.shape(box(-300, -420, 300, -240, 12), BLUE_D, w=6.4)
    p.ink(box(-270, -394, 270, -266, 8) + [box(-270, -394, 270, -266, 8)[0]], w=3.4, color=PALE)
    p.dash_row([(-200, -330), (0, -336), (200, -330)], spacing=24, length=20, w=9, color=PALE, angle=1.5)
    p.shape(ellipse(0, -460, 34, 34, 14), LIGHT, w=4.4)
    p.sparkle(-10, -470, 20, color=GLOW)
    p.fill(ellipse(0, -300, 340, 260, 28), LIGHT, jitter=0, alpha=22)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h_heads": {e: howe_head(e) for e in EXPRS}, "h_body": body(COAT, COAT_D, "waist", 631),
        "m_heads": {e: hummel_head(e) for e in EXPRS}, "m_body": body(FROCK, FROCK_D, "frock", 731),
        "w_heads": {e: witness_head(e) for e in EXPRS}, "w_body": body(GREY, GREY_D, "coat", 831),
        "o_heads": {e: official_head(e) for e in EXPRS}, "o_body": body(NAVY, NAVY_D, "uniform", 931),
        "arm_h": arm(COAT, COAT_D, seed=541, skin=S2, rings=True), "arm_m": arm(FROCK, FROCK_D, seed=542, skin=S1),
        "arm_w": arm(GREY, GREY_D, seed=543, skin=S3), "arm_o": arm(NAVY, NAVY_D, seed=544, skin=S4),
        "tombs": tombs_wall(), "tfloor": floor_part(951, "cobbles"), "office": law_office(), "ofloor": floor_part(971, "boards"),
        "court": court_room(), "cfloor": floor_part(991, "tiles"),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "sign": sign_big(), "rule": rulebook(), "news": newspaper(), "rings": rings_prop(), "keys": keyring(), "cal": calendar(),
        "bars": bars(), "stand": witness_stand(), "streetsign": street_sign(), "gavel": gavel(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("tombs", "office", "court"):
        P[k + "_b"] = P[k].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: h (Howe) | m (Hummel) | w (the witness) | o (the jail official). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"h": 1, "m": 2, "w": 3, "o": 4}[who]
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
            Draw(P[pool_key], T(540, py), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.2)),
            Draw(P[floor], T(0, 1380), depth=0.85)]


def tombs_set(P, t, blurred=False):
    return _set(P, "tombs", "tfloor", "pool_light", t, blurred, 1000)


def office_set(P, t, blurred=False):
    return _set(P, "office", "ofloor", "pool_light", t, blurred, 700)


def court_set(P, t, blurred=False):
    return _set(P, "court", "cfloor", "pool_glow", t, blurred, 640)


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def sign_on(P, t, x=540, y=1300, sc=0.78, glow=0.5):
    return [Draw(P["pool_light"], T(x, y - 80) @ S(1.5, 1.0), depth=0.95, alpha=glow + 0.08 * math.sin(t * 6)),
            Draw(P["sign"], T(x, y + 3 * math.sin(t * 5)) @ S(sc), depth=1.0)]


def drop_in(P, key, t, k, y=1000, sc=1.3, rot=-4):
    d = spring(k * 2.2)
    return [Draw(P[key], T(540, y + 520 * (1 - d)) @ Rot(rot + 4 * math.sin(t * 1.8)) @ S(sc + 0.12 * k), depth=1.0)]


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location), times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
LAST = len(VO["lines"]) - 1
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == LAST and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def shots(P):
    def s_hook(t, k):          # frame 0 (redo): the man behind the jail bars, the sign glowing across the road, already moving
        tt = t + 1.0
        return tombs_set(P, t) + figure(P, "w", tt, "shock", at=(540, 1010), tilt=-3 + 5 * k, pop=pulse(tt * 2.4, 0.05), blinkable=False, sc=0.8) + \
            [Draw(P["bars"], T(540, 1030), depth=1.0)] + sign_on(P, tt, 540, 1450, 0.62, 0.45)

    def s_sign_lit(t, k):      # the sign lighting up
        return stage_set(P, t, "pool_light") + sign_on(P, t, 540, 1000, 0.8 + 0.12 * k, 0.15 + 0.75 * min(1, k * 2.5))

    def s_sign(t, k):
        return stage_set(P, t, "pool_light") + sign_on(P, t, 540, 1000, 0.8 + 0.1 * k, 0.7)

    def s_pris(t, k):
        return tombs_set(P, t, blurred=True) + figure(P, "w", t, "shock", at=(540, 900), tilt=-2 + 4 * k, pop=pulse(k * 2.4, 0.05), blinkable=False) + \
            [Draw(P["bars"], T(540, 960), depth=1.0)]

    def s_street(t, k):
        return tombs_set(P, t) + [Draw(P["streetsign"], T(170, 1130) @ S(0.8), depth=1.0)] + \
            figure(P, "h", t, "neutral", at=(600 + 60 * k, 1120), sc=0.5, flip=True, blinkable=False) + \
            figure(P, "m", t, "smug", at=(880 + 40 * k, 1150), sc=0.46, flip=True, blinkable=False)

    def s_streetsign(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "streetsign", t, k, 1000, 1.0)

    def s_front(t, k):
        return tombs_set(P, t) + sign_on(P, t, 540, 930, 0.9, 0.55) + \
            figure(P, "m", t, "talk" if talking(t, 2) else "smug", at=(780, 1400), sc=0.34, flip=True, blinkable=False, arm_rot=-70) + \
            figure(P, "h", t, "joy", at=(300, 1410), sc=0.34, blinkable=False)

    def s_sign2(t, k):
        return stage_set(P, t, "pool_light") + sign_on(P, t, 540, 980, 1.0 + 0.16 * k, 0.8)

    def s_hummel(t, k):
        return office_set(P, t, blurred=True) + figure(P, "m", t, "talk" if talking(t, 3) else "smug", at=(540, 880), tilt=2 - 3 * k, pop=pulse(k * 2, 0.04),
                                                       blinkable=False)

    def s_rule(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "rule", t, k, 1000, 1.3, rot=5)

    def s_rule_react(t, k):
        return office_set(P, t) + figure(P, "o", t, "shock", at=(320, 1070), sc=0.5, blinkable=False) + \
            figure(P, "h", t, "joy", at=(820 - 40 * k, 1070), sc=0.5, flip=True, blinkable=False, arm_rot=-30)

    def s_howe_close(t, k):
        return office_set(P, t, blurred=True) + figure(P, "h", t, "talk" if talking(t, 4) else "smug", at=(540, 900), tilt=-2 + 3 * k,
                                                       pop=pulse(k * 2, 0.04), blinkable=False)

    def s_rings(t, k):
        return stage_set(P, t, "pool_light") + drop_in(P, "rings", t, k, 1000, 1.25, rot=-6)

    def s_weep(t, k):
        return court_set(P, t, blurred=True) + figure(P, "h", t, "shock", at=(430, 900), tilt=2 - 3 * k, pop=pulse(k * 3, 0.05), blinkable=False) + \
            figure(P, "w", t, "joy", at=(900, 1180), sc=0.42, flip=True, blinkable=False)

    def s_news(t, k):
        return stage_set(P, t, "pool_glow") + drop_in(P, "news", t, k, 1000, 1.5, rot=-5)

    def s_deal(t, k):
        return office_set(P, t) + figure(P, "h", t, "joy", at=(300, 1070), sc=0.52, blinkable=False, arm_rot=-20) + \
            figure(P, "o", t, "smug", at=(800, 1090), sc=0.5, flip=True, blinkable=False, arm_rot=-20) + \
            [Draw(P["keys"], T(540, 1640 + 10 * math.sin(t * 3)) @ Rot(8 * math.sin(t * 2)) @ S(0.5), depth=1.0)]

    def s_shrug(t, k):
        return tombs_set(P, t, blurred=True) + figure(P, "m", t, "talk" if talking(t, 6) else "neutral", at=(540, 880), tilt=3 - 5 * k,
                                                      blinkable=False, pop=pulse(k * 2, 0.04))

    def s_nobody(t, k):
        return tombs_set(P, t) + sign_on(P, t, 540, 930, 0.9, 0.5) + \
            figure(P, "h", t, "neutral", at=(320, 1400), sc=0.34, blinkable=False) + figure(P, "o", t, "neutral", at=(770, 1410), sc=0.32, flip=True, blinkable=False)

    def s_cal(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "cal", t, k, 1000, 1.3, rot=5)

    def s_witness(t, k):
        return court_set(P, t) + figure(P, "w", t, "shock", at=(780, 960), sc=0.5, blinkable=False) + \
            [Draw(P["stand"], T(770, 1150) @ S(0.82), depth=1.0)] + \
            figure(P, "m", t, "smug", at=(230, 1090 - 14 * k), sc=0.5, blinkable=False, arm_rot=8)

    def s_gavel(t, k):
        return court_set(P, t, blurred=True) + figure(P, "m", t, "shock", at=(500, 900), tilt=-2 + 3 * k, pop=pulse(k * 2.4, 0.05), blinkable=False) + \
            [Draw(P["gavel"], T(830, 480 + 100 * pulse(t * 2.2, 0.25)) @ Rot(-20) @ S(0.9), depth=1.0)]

    def s_night(t, k):
        return tombs_set(P, t) + sign_on(P, t, 540, 1060, 0.95 + 0.12 * k, 0.65)

    def s_howe_smug(t, k):
        return tombs_set(P, t, blurred=True) + figure(P, "h", t, "smug", at=(540, 880), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_proud(t, k):
        return stage_set(P, t) + figure(P, "h", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + \
            figure(P, "m", t, "joy", at=(940, 1390), sc=0.46, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    close = (540, 500, 1.6, -1.0)
    wide0, wide1 = (540, 1000, 1.0, 0), (540, 980, 1.12, 0)
    return [
        (0.0, 1.5, s_hook, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "tombs"),
        (1.5, 3.0, s_sign_lit, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (3.0, 4.5, s_front, wide0, wide1, "tombs"),
        (4.5, L[1][0], s_pris, close, (540, 500, 1.8, 1), "tombs"),
        (L[1][0], 8.0, s_street, wide0, wide1, "tombs"),
        (8.0, L[2][0], s_streetsign, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (L[2][0], 13.0, s_front, wide0, wide1, "tombs"),
        (13.0, 14.8, s_sign2, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (14.8, L[3][0], s_hummel, close, (540, 500, 1.8, 1), "office"),
        (L[3][0], 18.3, s_rule, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (18.3, L[4][0], s_rule_react, wide0, wide1, "office"),
        (L[4][0], 22.4, s_howe_close, close, (540, 500, 1.8, 1), "office"),
        (22.4, 24.2, s_rings, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (24.2, L[5][0], s_weep, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "court"),
        (L[5][0], 28.2, s_news, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (28.2, L[6][0], s_deal, wide0, wide1, "office"),
        (L[6][0], 32.6, s_shrug, close, (540, 500, 1.8, 1), "tombs"),
        (32.6, L[7][0], s_nobody, wide0, wide1, "tombs"),
        (L[7][0], 36.4, s_cal, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (36.4, 38.3, s_witness, wide0, wide1, "court"),
        (38.3, L[8][0], s_gavel, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "court"),
        (L[8][0], 42.3, s_night, (540, 1000, 1.0, 0), (540, 980, 1.18, 0), "tombs"),
        (42.3, L[9][0], s_howe_smug, close, (540, 500, 1.8, 1), "tombs"),
        (L[9][0], 47.6, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (47.6, CTA_START, s_proud, (540, 800, 1.2, 0), (540, 600, 1.5, 1), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"twentythree", "twentyfive", "murder", "lawyers", "jail", "sign", "howe", "hummel", "advertise", "lit", "weep", "jeweled",
       "newspapers", "officials", "1907", "convicted", "witness", "lie", "easy", "find", "centre", "giant", "clients"}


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
        band = Image.new("RGBA", img.size, (0, 0, 0, 0))                    # dark band so the card reads over any picture
        ImageDraw.Draw(band).rectangle((0, 205, img.width, 455), fill=(10, 10, 14, 215))
        img = Image.alpha_composite(img.convert("RGBA"), band).convert("RGB")
        img = brand.caption(img, "Can't advertise?\n*Light a sign.*", 9, y=250, size=76)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, 3 if st < 0.1 else int((t - st) * FPS))   # first subtitle at full opacity from frame 0
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", hit=CTA_HIT - CTA_START, length=END - CTA_START)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    if mode == "stills":
        ts = [min((s[0] + s[1]) / 2, CTA_START - 0.05) for s in SH] + [CTA_HIT + 1.5]
        ims = [frame_at(P, SH, card, fin, t).resize((270, 480), Image.LANCZOS) for t in ts]
        cols_ = 8
        sheet = Image.new("RGB", (cols_ * 280, ((len(ims) + cols_ - 1) // cols_) * 490), (25, 25, 30))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols_) * 280, (i // cols_) * 490))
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
