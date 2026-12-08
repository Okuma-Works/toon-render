"""toon-17-wedgwood: "He put an empress's dinner set on show before he sent it" (~52 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-17-wedgwood/story.md. Sources: sources/toon-17-wedgwood.md.
Voice: reels/toon-17-wedgwood/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Josiah Wedgwood, Queen Charlotte, a lady and a gentleman visitor), new sets (the Greek Street showroom, a Soho street,
the Queen's drawing room, a quay). Light colour of this story: teal (porcelain glaze and lamps).

Usage (from toon-render/toon):  python -P scenes/toon_17_wedgwood.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-17-wedgwood"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#efbd9a"), hexrgb("#8a5a86"), hexrgb("#f7d5b5")
SKIN2, SKIN2_D = hexrgb("#e2ab8c"), hexrgb("#7f5282")
SKIN3, SKIN3_D = hexrgb("#d6977a"), hexrgb("#774a78")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["teal"]
LIGHT_D = hexrgb("#127a70")
GLOW = hexrgb("#d2fff6")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
DRESS, DRESS_D = hexrgb("#1c2a8a"), hexrgb("#121b5e")
ROBE, ROBE_D = hexrgb("#14172c"), hexrgb("#0b0d1b")
COATB, COATB_D = hexrgb("#33407f"), hexrgb("#222b5a")
WOOD, WOOD_D = hexrgb("#34284a"), hexrgb("#201832")
HAIR, HAIR_D = hexrgb("#241c33"), hexrgb("#150f20")
WHITEHAIR = hexrgb("#dfe1ee")
PAPER = hexrgb("#d8d2c0")
S1, S2, S3 = (SKIN, SKIN_D), (SKIN2, SKIN2_D), (SKIN3, SKIN3_D)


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
    p = Part(860, 1180, 430, 590, seed=seed)
    frame = [(-400, -560), (400, -560), (400, 560), (-400, 560)]
    p.shape(frame, brand.OFFWHITE, w=6)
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


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


def box(x0, y0, x1, y1, r=16, skew=0.0):
    """A rectangle with bevelled corners, so the smoothing keeps it square-ish instead of a blob."""
    return [(x0 + r, y0), (x1 - r, y0 + skew), (x1, y0 + r + skew), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 - skew), (x0, y1 - r), (x0, y0 + r)]






# ══ NEW COLOURS for this story ═══════════════════════════════════════════════════════════════
CREAM, CREAM_D = hexrgb("#efe2c0"), hexrgb("#b9a97f")
FROG, FROG_D = brand.LIGHTS["jade"], hexrgb("#1c7a47")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
BRICK, BRICK_D = hexrgb("#2a2f5e"), hexrgb("#1a1d3d")
DARK_HAT = hexrgb("#10122a")
PLUM, PLUM_D = hexrgb("#4a3a90"), hexrgb("#2f2560")


# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy", "anger")


def curls(p, cx, cy, n, r, col, step=34, sign=1):
    """A column of powdered side curls."""
    for k in range(n):
        p.shape(ellipse(cx, cy + k * step, r, r * 0.72, 14), col, w=3.8)


def wedge_head(expr, seed=611):
    """Josiah Wedgwood (historical, 1730-1795): big domed forehead, heavy dark brows, strong long nose, solid jaw, jowls,
    grey-powdered hair swept back with two rolls of side curls and a black ribbon."""
    p = Part(760, 1100, 380, 1000, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.2, chin=10 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 170, -420, 28, 52, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -760), (320, -760), (320, 80), (-20, 80), (50, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-140, -640), (-60, -680), (-50, -560), (-110, -520)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(62, -430), nose="long", mouth_y=-140, mw=42, jaw=jaw, skin=S1, brow_w=14)
    for sx in (-1, 1):
        p.ink([(sx * 130, -240), (sx * 150, -150), (sx * 110, -70)], w=3, color=FINE, alpha=200)       # jowls
    p.ink([(-70, -34), (0, -18), (70, -34)], w=3, color=FINE, alpha=170)
    p.ticks(ellipse(120, -250, 40, 40, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.ink([(-70, -560), (0, -580), (70, -560)], w=3, color=FINE, alpha=170)                            # forehead creases
    p.ink([(-90, -590), (0, -612), (90, -590)], w=2.6, color=FINE, alpha=150)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-140, -600), (-110, -690), (-40, -740), (0, -736), (40, -740), (110, -690), (140, -600), (126, -690), (60, -700), (0, -690),
             (-60, -700), (-126, -690)], WHITEHAIR, w=5)                                               # receding powdered hair
    for sx in (-1, 1):
        curls(p, sx * 176, -560, 3, 34, WHITEHAIR, step=44)
    p.dash_row([(-100, -720), (0, -736), (100, -720)], spacing=12, length=7, w=2, color=BLUE_L, angle=1.3, alpha=180)
    p.sparkle(-90, -650, 14)
    return p.done()


def queen_head(expr, seed=711):
    """Queen Charlotte (historical caricature): broad flat nose, wide mouth, small chin, tall powdered hair with a teal ribbon
    and a string of pearls, drop earrings."""
    p = Part(780, 1250, 390, 1150, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.96, y) for x, y in _face(1.12, chin=0 + jaw * 28)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 150, -420, 24, 46, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)
        p.shape(ellipse(sx * 150, -352, 9, 22, 10), PALE, w=3)                                         # pearl drop
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(60, -760), (320, -760), (320, 80), (-20, 80), (50, -300)], SKIN2_D, clip="face", jitter=1.2)
    p.fill([(-120, -600), (-60, -640), (-50, -540), (-90, -490)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(58, -430), nose="flat", mouth_y=-140, mw=58, jaw=jaw, skin=S2, brow_w=8)
    p.fill(ellipse(0, -250, 62, 28, 16), SKIN2_D, jitter=0.5, alpha=110)                               # broad nose base
    p.ticks(ellipse(100, -250, 34, 36, 10), n=6, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-150, -520), (-170, -700), (-120, -840), (0, -900), (120, -840), (170, -700), (150, -520), (110, -640), (60, -690), (0, -700),
             (-60, -690), (-110, -640)], WHITEHAIR, w=5)                                               # the tall powdered hair
    p.shape(ellipse(0, -960, 120, 100, 20), WHITEHAIR, w=5.2)
    p.dash_row([(-100, -960), (0, -1020), (100, -960)], spacing=11, length=8, w=2, color=BLUE_L, angle=1.3, alpha=190)
    for k in range(7):                                                                                  # pearls across the hair
        p.shape(ellipse(-120 + k * 40, -850 + 24 * math.sin(k * 0.52 + 0.4) * -1 + 30, 10, 10, 8), PALE, w=2.6)
    p.shape([(-30, -1050), (30, -1050), (60, -1000), (0, -980), (-60, -1000)], LIGHT, w=3.6)           # teal ribbon bow
    p.sparkle(-90, -980, 16)
    return p.done()


def lady_head(expr, seed=811):
    """A visitor (invented): long narrow face, sharp nose, arched brows, an absurd tower of powdered hair with a tiny
    teapot perched on top."""
    p = Part(780, 1400, 390, 1300, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = [(x * 0.9, y) for x, y in _face(1.0, chin=20 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 126, -420, 22, 44, 14), SKIN3 if sx < 0 else SKIN3_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN3, jitter=0)
    p.fill([(50, -780), (300, -780), (300, 80), (-20, 80), (40, -300)], SKIN3_D, clip="face", jitter=1.2)
    p.fill([(-100, -600), (-50, -640), (-40, -540), (-80, -490)], SKIN2, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(52, -430), nose="long", mouth_y=-140, mw=32, jaw=jaw, skin=S3, brow_w=7)
    p.fill(ellipse(-50, -190, 14, 10, 8), LIGHT, jitter=0, alpha=210)                                   # a beauty patch
    p.ticks(ellipse(80, -250, 30, 36, 10), n=5, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    for i, (w_, top, bot) in enumerate(((150, -540, -720), (130, -700, -900), (110, -880, -1060))):    # the tower
        p.shape([(-w_, bot), (-w_ + 10, top), (w_ - 10, top), (w_, bot)] if False else
                [(-w_, top), (-w_ * 0.8, bot), (w_ * 0.8, bot), (w_, top)], WHITEHAIR, w=5)
        p.dash_row([(-w_ * 0.7, top - 20), (0, top - 30), (w_ * 0.7, top - 20)], spacing=12, length=7, w=2, color=BLUE_L, angle=1.3, alpha=180)
    p.shape(ellipse(0, -1090, 90, 40, 16), WHITEHAIR, w=4.6)
    p.shape([(-50, -1100), (50, -1100), (60, -1170), (-60, -1170)], CREAM, w=4)                         # tiny teapot
    p.shape([(-18, -1170), (18, -1170), (14, -1196), (-14, -1196)], CREAM, w=3)
    p.ink([(54, -1150), (96, -1140), (62, -1114)], w=4)
    p.sparkle(-26, -1150, 12)
    return p.done()


def gent_head(expr, seed=911):
    """A visitor (invented): round face, huge bulb nose, mutton chops, small eyes, a tricorn hat with a teal cockade."""
    p = Part(800, 1250, 400, 1090, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = _face(1.36, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 190, -430, 24, 48, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(80, -780), (340, -780), (340, 80), (-20, 80), (60, -300)], SKIN2_D, clip="face", jitter=1.2)
    features(p, seed, expr, eye=(70, -430), nose="long", mouth_y=-130, mw=48, jaw=jaw, skin=S2, brow_w=11)
    p.shape(ellipse(14, -248, 66, 56, 16), SKIN2, w=4.4)                                                 # the bulb nose
    p.fill(ellipse(34, -234, 40, 36, 12), SKIN2_D, jitter=0.6, alpha=150)
    p.sparkle(-16, -276, 12)
    for sx in (-1, 1):
        p.ink([(sx * 130, -230), (sx * 160, -150), (sx * 120, -70)], w=3, color=FINE, alpha=200)
    p.ticks(ellipse(140, -270, 44, 46, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.shape([(sx * 142, -520), (sx * 214, -450), (sx * 220, -250), (sx * 170, -150), (sx * 136, -280)], WHITEHAIR, w=4.6)
    p.shape([(-250, -620), (0, -700), (250, -620), (150, -560), (-150, -560)], DARK_HAT, w=5.4)         # tricorn
    p.shape([(-250, -620), (-210, -760), (-30, -800), (0, -700)], DARK_HAT, w=5)
    p.shape([(250, -620), (210, -760), (30, -800), (0, -700)], DARK_HAT, w=5)
    p.ink([(-240, -622), (0, -698), (240, -622)], w=4, color=GOLD)
    p.shape(ellipse(0, -700, 22, 22, 12), LIGHT, w=3.4)                                                  # cockade
    p.sparkle(-6, -708, 14)
    return p.done()


def body2(col, col_d, kind, seed):
    """'coat' = Wedgwood's frock coat with cream waistcoat and cravat; 'gown' = a wide stiff gown with a stomacher; 'gcoat' = a gent's coat.
    Pivot = neck."""
    p = Part(900, 940, 450, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "gown":
        b = [(-48, 20), (-210, 70), (-300, 160), (-330, 440), (-440, 840), (440, 840), (330, 440), (300, 160), (210, 70), (48, 20)]
    else:
        b = [(-48, 20), (-230, 70), (-330, 190), (-340, 840), (340, 840), (330, 190), (230, 70), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (460, 0), (460, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=22, r=(1.5, 2.8), color=BLUE_L, alpha=120)
    p.outline(b, w=5.4, gaps=3)
    if kind == "gown":
        p.shape([(-120, 30), (120, 30), (90, 520), (0, 560), (-90, 520)], CREAM, w=4.4)                 # stomacher
        for k in range(5):
            p.shape([(-90 + k * 6, 100 + k * 90), (0, 130 + k * 90), (90 - k * 6, 100 + k * 90)], LIGHT, w=3.2)  # teal bows
        p.dash_row([(-120, 40), (0, 20), (120, 40)], spacing=11, length=7, w=2, color=PALE_D, angle=1.4)          # lace
        for sx in (-1, 1):
            p.shape(ellipse(sx * 250, 190, 40, 28, 12), PALE, w=3.6)
        for r_ in range(4):
            p.dash_row([(-400 + r_ * 20, 700 + r_ * 36), (0, 740 + r_ * 36), (400 - r_ * 20, 700 + r_ * 36)], spacing=22, length=10, w=2.4,
                       color=PALE if r_ % 2 else BLUE_L, angle=1.4, alpha=180)                           # brocade rows
    else:
        p.shape([(-130, 40), (130, 40), (160, 760), (-160, 760)], CREAM, w=4.6)                          # waistcoat
        p.fill([(40, 40), (140, 40), (160, 760), (60, 760)], CREAM_D, jitter=0.5, alpha=170)
        for k in range(6):
            p.shape(ellipse(0, 150 + k * 100, 11, 11, 8), LIGHT_D, w=2.6)                                # teal buttons
        p.shape([(-50, 14), (50, 14), (60, 90), (0, 70), (-60, 90)], PALE, w=3.6)                        # cravat
        for sx in (-1, 1):
            p.shape([(sx * 60, 40), (sx * 230, 100), (sx * 180, 460), (sx * 120, 300)], col_d if sx > 0 else col, w=4.5)
        p.ink([(-130, 380), (-30, 430), (70, 410)], w=4, color=GOLD)
        p.shape(ellipse(80, 430, 20, 20, 12), GOLD, w=3.2)
        p.sparkle(72, 422, 14)
    return p.done()


def crowd_person(i):
    """A small visitor for the street queue: bell body, round head, one of four hats."""
    p = Part(300, 460, 150, 420, seed=1300 + i)
    col = (PLUM, BLUE_D, COATB, hexrgb("#33407f"))[i % 4]
    p.shape([(-80, 0), (-66, -210), (-32, -290), (0, -304), (32, -290), (66, -210), (80, 0)], col, w=4.6)
    p.dots([(-60, -200), (60, -200), (60, -40), (-60, -40)], n=6, r=(2, 3.4), color=PALE, alpha=190)
    p.shape(ellipse(0, -326, 32, 36, 14), SKIN if i % 2 else SKIN3, w=3.6)
    k = i % 4
    if k == 0:
        p.shape([(-50, -352), (50, -352), (0, -430)], DARK_HAT, w=3.8)                                  # tricorn
    elif k == 1:
        p.shape(ellipse(0, -380, 34, 56, 12), WHITEHAIR, w=3.8)                                         # tall wig
    elif k == 2:
        p.shape(ellipse(0, -358, 46, 18, 14), WOOD, w=3.8)
        p.shape(ellipse(18, -360, 6, 6, 8), LIGHT, w=2)
    else:
        p.shape(ellipse(0, -350, 44, 30, 14), PALE_D, w=3.8)
        p.ink([(-36, -330), (-20, -296)], w=4, color=LIGHT)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def window(p, x, y, w, h, sky=SKY):
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], sky, w=5)
    for k in range(4):
        p.fill(ellipse(x + 20 + (k * 37) % (w - 40), y + 60 + (k * 53) % 120, 2.2, 2.2, 6), PALE, jitter=0, alpha=180)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4)
    p.ink([(x + 4, y + h * 0.55), (x + w - 4, y + h * 0.55)], w=4)
    p.shape([(x - 14, y + h), (x + w + 14, y + h), (x + w + 14, y + h + 22), (x - 14, y + h + 22)], STONE, w=4)


def plate_row(p, x0, x1, y, r, n, col=CREAM):
    for k in range(n):
        x = x0 + (x1 - x0) * k / max(1, n - 1)
        p.shape(ellipse(x, y, r, r, 16), col, w=3.4)
        p.ink(ellipse(x, y, r * 0.72, r * 0.72, 14), w=2.6, color=LIGHT_D, alpha=220)
        p.fill(ellipse(x, y - r * 0.12, r * 0.18, r * 0.12, 8), FROG, jitter=0, alpha=240)


def showroom_back(seed=921):
    """The Greek Street showroom at night: panelled wall, tall arched windows, shelves of plates on edge, chandelier of teal candles."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-480, 1600, 190):
        p.shape(box(x, 380, x + 150, 1100, 10), WALL_D, w=3.4)
    p.reseed(seed + 1)
    for x in (-60, 440, 800):
        window(p, x, 280, 240, 560)
    for sx, x0 in ((-1, -420), (1, 1130)):                                                              # shelf units either side
        p.shape(box(x0, 180, x0 + 340, 1140, 10), WOOD, w=5.4)
        p.fill([(x0 + 200, 180), (x0 + 340, 180), (x0 + 340, 1140), (x0 + 170, 1140)], WOOD_D, jitter=0.7, alpha=210)
        for k in range(5):
            y = 280 + k * 190
            p.shape([(x0 - 6, y + 60), (x0 + 346, y + 60), (x0 + 346, y + 82), (x0 - 6, y + 82)], hexrgb("#4a3a72"), w=3.6)
            plate_row(p, x0 + 50, x0 + 290, y, 38, 3)
    p.reseed(seed + 2)                                                                                    # chandelier
    p.ink([(540, -100), (540, 80)], w=5)
    p.ink(ellipse(540, 120, 260, 44, 30), w=7, color=GOLD)
    for k in range(7):
        x = 300 + k * 80
        y = 120 + 40 * math.sin(math.pi * (x - 280) / 520) * 0.9
        p.shape([(x - 7, y), (x + 7, y), (x + 7, y - 50), (x - 7, y - 50)], PALE, w=3)
        p.shape(ellipse(x, y - 64, 12, 20, 10), GLOW, w=2.6)
    p.fill(ellipse(540, 120, 520, 360, 30), LIGHT, jitter=0, alpha=26)
    p.sparkle(380, 70, 20)
    return p.done()


def show_floor(seed=941):
    """Polished boards with a teal runner."""
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for k in range(6):
        y = 60 + k * 100
        p.ink([(-480, y), (400, y + 4), (1560, y - 3)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
    p.shape([(100, 30), (980, 30), (1100, 640), (-20, 640)], hexrgb("#15557a") if False else BLUE_D, w=5)
    p.dash_row([(120, 60), (990, 60)], spacing=16, length=8, w=2.2, color=LIGHT, angle=1.4, alpha=210)
    p.sparkle(150, 70, 18)
    return p.done()


def street_back(seed=961):
    """A Soho street at night: Georgian brick fronts with lit sash windows, the shop in the middle with a big bow window of plates
    and a sign board, lamp posts, pale moon."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    for i in range(70):
        x, y = -490 + p.rng.random() * 2080, -110 + p.rng.random() * 600
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(1260, 200, 66, 66, 26), PALE, w=3)
    p.fill(ellipse(1284, 188, 60, 60, 26), SKY, jitter=0, alpha=120)
    p.reseed(seed + 1)
    for x0, x1, top in ((-420, 180, 300), (880, 1480, 360)):                                              # side houses
        p.shape([(x0, 1120), (x0, top), (x1, top), (x1, 1120)], BRICK, w=5.4)
        p.fill([(x0 + (x1 - x0) * 0.55, top), (x1, top), (x1, 1120), (x0 + (x1 - x0) * 0.4, 1120)], BRICK_D, jitter=0.8, alpha=210)
        p.shape([(x0 - 20, top), (x1 + 20, top), (x1 + 20, top - 40), (x0 - 20, top - 40)], STONE_D, w=4.6)
        for r in range(3):
            for c in range(2):
                wx, wy = x0 + 90 + c * 270, top + 70 + r * 250
                p.shape(box(wx, wy, wx + 120, wy + 180, 6), GLOW if (r + c) % 2 == 0 else hexrgb("#1b2144"), w=4)
                p.ink([(wx + 60, wy), (wx + 60, wy + 180)], w=3)
                p.ink([(wx, wy + 90), (wx + 120, wy + 90)], w=3)
        p.dots([(x0, top), (x1, top), (x1, 1100), (x0, 1100)], n=60, r=(1.4, 2.4), color=BLUE_L, alpha=100)
    p.shape(box(180, 240, 880, 1120, 14), hexrgb("#33407f"), w=5.6)                  # the shop
    p.fill([(600, 240), (880, 240), (880, 1120), (520, 1120)], STONE_D, jitter=0.8, alpha=190)
    p.shape(box(160, 240, 900, 330, 10), hexrgb("#10122a"), w=5.4)                    # sign board
    p.dash_row([(220, 290), (540, 276), (860, 290)], spacing=18, length=11, w=4, color=LIGHT, angle=1.5)
    p.sparkle(250, 270, 18)
    p.shape(box(230, 520, 850, 1050, 12), hexrgb("#1d2348"), w=5.4)                  # big shop window
    p.fill([(230, 1050), (850, 1050), (850, 520), (230, 520)], LIGHT, jitter=0, alpha=60)
    for k in range(3):
        y = 640 + k * 150
        p.shape([(230, y + 40), (850, y + 40), (850, y + 58), (230, y + 58)], hexrgb("#4a3a72"), w=3.6)
        plate_row(p, 290, 800, y, 40, 6)
    p.shape([(450, 1120), (450, 1050), (630, 1050), (630, 1120)], WOOD, w=4.4)                             # door
    p.reseed(seed + 2)
    for cx in (130, 930):                                                                                   # lamp posts
        p.ink([(cx, 1120), (cx, 640)], w=7)
        p.shape([(cx - 30, 640), (cx + 30, 640), (cx + 40, 560), (cx - 40, 560)], GOLD_D, w=4.4)
        p.shape(ellipse(cx, 560, 26, 24, 12), GLOW, w=3)
        p.sparkle(cx - 8, 552, 16)
        p.fill(ellipse(cx, 640, 230, 280, 24), LIGHT, jitter=0, alpha=30)
    return p.done()


def street_floor(seed=981):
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


def palace_back(seed=1001):
    """The Queen's drawing room: gold-trimmed wall, tall mirror, heavy drapes, a chair, chandelier glow."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1a1f4a"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#10143a"), clip="wall", jitter=1.0)
    p.dots([(-500, -100), (1600, -100), (1600, 1100), (-500, 1100)], n=160, r=(2.2, 4.0), color=BLUE_L, alpha=90)
    p.reseed(seed + 1)
    for x in range(-440, 1600, 260):                                                                         # gilt panels
        p.ink(box(x, 340, x + 200, 1000, 20)[:] + [box(x, 340, x + 200, 1000, 20)[0]], w=4.4, color=GOLD_D, alpha=230)
    for sx, x0 in ((-1, -200), (1, 1060)):
        p.shape([(x0, -120), (x0 + 220, -120), (x0 + 240, 1040), (x0 - 20, 1040)], BLUE_D, w=5.4)
        for q in range(5):
            p.ink([(x0 + 20 + q * 44, -100), (x0 + 10 + q * 50, 1020)], w=3.4, color=FINE, alpha=190, taper=(0.03, 0.03))
        p.shape([(x0 - 10, -120), (x0 + 230, -120), (x0 + 230, -40), (x0 - 10, -40)], GOLD_D, w=4.6)
    p.shape([(300, 1000), (300, 300), (340, 220), (540, 180), (740, 220), (780, 300), (780, 1000)], GOLD_D, w=6)       # mirror frame
    p.shape([(330, 980), (330, 310), (360, 250), (540, 212), (720, 250), (750, 310), (750, 980)], hexrgb("#27306a"), w=4.4)
    p.ink([(400, 400), (560, 300)], w=6, color=PALE, alpha=200)
    p.ink([(420, 500), (640, 330)], w=3.6, color=PALE, alpha=150)
    p.sparkle(430, 420, 24)
    p.fill(ellipse(540, 300, 500, 360, 30), LIGHT, jitter=0, alpha=22)
    return p.done()


def palace_floor(seed=1021):
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for r in range(4):
        y0, y1 = 10 + r * 150, 10 + (r + 1) * 150
        for c in range(-6, 12):
            x0 = c * 220 + (110 if r % 2 else 0)
            if (c + r) % 2:
                p.fill([(x0, y0), (x0 + 220, y0), (x0 + 240, y1), (x0 - 20, y1)], hexrgb("#1d2348"), jitter=0.4)
    for r in range(5):
        p.ink([(-500, 10 + r * 150), (1600, 10 + r * 150 + 3)], w=3, color=FINE, alpha=170, taper=(0.02, 0.02))
    p.sparkle(300, 90, 20)
    return p.done()


def harbour_back(seed=1041):
    """A night quay: moon over the water, a tall ship with three masts and square sails, a lantern at the stern, crates on the quay."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    for i in range(80):
        x, y = -490 + p.rng.random() * 2080, -110 + p.rng.random() * 700
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(-60, 240, 70, 70, 26), PALE, w=3)
    p.fill(ellipse(-36, 228, 64, 64, 26), SKY, jitter=0, alpha=120)
    p.fill([(-500, 820), (1600, 820), (1600, 1580), (-500, 1580)], hexrgb("#101a44"), jitter=0, smooth=False)
    for k in range(10):
        y = 860 + k * 70
        p.dash_row([(-480, y), (400, y + 8), (1560, y - 6)], spacing=44, length=26, w=3, color=BLUE_L, angle=0.0, alpha=110)
    p.reseed(seed + 1)
    p.shape(box(60, 760, 1060, 940, 30), hexrgb("#2a2150"), w=6)                          # hull
    p.fill([(600, 760), (1060, 760), (940, 940), (520, 940)], WOOD_D, jitter=0.7, alpha=220)
    p.dash_row([(100, 810), (540, 830), (1020, 810)], spacing=20, length=11, w=3, color=GOLD_D, angle=1.4)
    for x in (300, 560, 820):
        p.ink([(x, 760), (x, 130)], w=9)
        for k, (ww, y) in enumerate(((110, 170), (140, 380), (120, 580))):
            p.shape(box(x - ww, y, x + ww, y + 170, 18), CREAM, w=4.8)
            p.fill([(x + ww * 0.1, y), (x + ww, y), (x + ww * 0.9, y + 170), (x + ww * 0.0, y + 170)], CREAM_D, jitter=0.6, alpha=190)
            p.ink([(x - ww - 10, y), (x + ww + 10, y)], w=5)
    p.shape([(940, 740), (1080, 740), (1080, 700), (940, 700)], WOOD, w=4.4)
    p.shape(ellipse(1010, 670, 20, 26, 12), GLOW, w=3)
    p.sparkle(1000, 660, 18)
    p.fill(ellipse(1010, 680, 260, 280, 24), LIGHT, jitter=0, alpha=44)
    return p.done()


def quay_floor(seed=1061):
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for k in range(7):
        y = 40 + k * 90
        p.ink([(-480, y), (1560, y + 3)], w=3, color=FINE, alpha=170, taper=(0.03, 0.03))
    for x in range(-420, 1600, 190):
        p.ink([(x, 0), (x + 10, 660)], w=2.4, color=FINE, alpha=130)
    p.shape(ellipse(1000, 120, 70, 24, 16), PALE_D, w=3.6)                                                    # coiled rope
    p.dash_row([(950, 120), (1000, 130), (1050, 120)], spacing=10, length=7, w=2, color=PALE, angle=0.0)
    p.sparkle(-420, 60, 16)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def frog(p, x, y, s=1.0):
    p.shape([(x - 70 * s, y + 20 * s), (x, y - 40 * s), (x + 70 * s, y + 20 * s), (x + 50 * s, y + 70 * s), (x - 50 * s, y + 70 * s)], FROG, w=4)
    for sx in (-1, 1):
        p.shape(ellipse(x + sx * 28 * s, y - 40 * s, 20 * s, 20 * s, 12), FROG, w=3.6)
        p.fill(ellipse(x + sx * 28 * s, y - 40 * s, 11 * s, 11 * s, 10), PALE, jitter=0)
        p.fill(ellipse(x + sx * 28 * s + 2, y - 38 * s, 5 * s, 5 * s, 8), INK, jitter=0)
        p.shape([(x + sx * 40 * s, y + 60 * s), (x + sx * 100 * s, y + 70 * s), (x + sx * 96 * s, y + 90 * s), (x + sx * 36 * s, y + 80 * s)], FROG_D, w=3.4)
    p.ink([(x - 30 * s, y + 20 * s), (x, y + 32 * s), (x + 30 * s, y + 20 * s)], w=3.4)


def plate(view=False, seed=1101):
    """A dinner plate seen from the front: cream rim with a teal band; the well holds the frog in a shield, or a painted
    view of Britain (hill, tree, house, a sky)."""
    p = Part(700, 700, 350, 350, seed=seed)
    nm = p.shape(ellipse(0, 0, 320, 320, 40), CREAM, w=6)
    p.fill([(60, -330), (330, -330), (330, 330), (20, 330)], CREAM_D, clip=nm, jitter=0.6, alpha=170)
    p.shape(ellipse(0, 0, 268, 268, 36), LIGHT_D, w=3.4)
    p.shape(ellipse(0, 0, 252, 252, 36), CREAM, w=2.6)
    p.dash_row([(-230, -100), (0, -240), (230, -100)], spacing=22, length=12, w=3.4, color=LIGHT, angle=1.5)
    p.dash_row([(-230, 100), (0, 240), (230, 100)], spacing=22, length=12, w=3.4, color=LIGHT, angle=1.5)
    if view:
        w = p.shape(ellipse(0, 0, 200, 200, 32), hexrgb("#bfd7f2"), w=3.6)
        p.fill([(-200, 40), (-90, -30), (40, 20), (200, -20), (200, 200), (-200, 200)], hexrgb("#6fb58a"), clip=w, jitter=0.7)
        p.fill([(-200, 110), (0, 60), (200, 100), (200, 200), (-200, 200)], FROG_D, clip=w, jitter=0.7, alpha=230)
        p.shape([(-40, 20), (-40, -50), (0, -90), (40, -50), (40, 20)], BRICK, w=3.4)                       # a small country house
        p.shape(box(-12, -20, 12, 20, 2), GLOW, w=2.4)
        p.ink([(110, 40), (110, -20)], w=7)                                                                  # a tree
        p.shape(ellipse(110, -50, 38, 34, 12), FROG, w=3.4)
        p.sparkle(-90, -100, 14)
    else:
        p.shape([(-90, -120), (90, -120), (90, 20), (0, 100), (-90, 20)], hexrgb("#10122a"), w=4.6)           # shield
        frog(p, 0, -50, 0.8)
        p.sparkle(-190, -190, 22)
    return p.done()


def teaset(seed=1111):
    """A cream tea set on a tray: pot with a lid knob, a handle and spout, two cups with saucers, teal band, gold sparkle."""
    p = Part(1100, 760, 550, 380, seed=seed)
    p.shape(box(-480, 160, 480, 220, 14), GOLD, w=5.6)                                                       # tray
    p.fill([(160, 160), (480, 160), (480, 220), (120, 220)], GOLD_D, jitter=0.6, alpha=200)
    pot = p.shape([(-190, 130), (-210, -20), (-150, -120), (0, -150), (150, -120), (210, -20), (190, 130)], CREAM, w=6)
    p.fill([(60, -150), (210, -150), (190, 130), (30, 130)], CREAM_D, clip=pot, jitter=0.6, alpha=180)
    p.shape([(-210, 20), (210, 20), (210, 44), (-210, 44)], LIGHT, w=4)
    p.shape([(-80, -150), (80, -150), (60, -190), (-60, -190)], CREAM, w=5)
    p.shape(ellipse(0, -208, 22, 22, 12), LIGHT_D, w=3.6)
    p.shape([(-200, -20), (-310, -90), (-330, -50), (-210, 40)], CREAM, w=5.2)                                # spout
    p.ink(ellipse(250, 0, 70, 90, 18)[2:14], w=12, color=CREAM)
    p.ink(ellipse(250, 0, 70, 90, 18)[2:14], w=5, color=INK)
    for cx in (-400, 390):
        p.shape([(cx - 90, 160), (cx + 90, 160), (cx + 60, 180), (cx - 60, 180)], CREAM, w=4.6)
        p.shape([(cx - 70, 40), (cx + 70, 40), (cx + 50, 150), (cx - 50, 150)], CREAM, w=5)
        p.shape([(cx - 70, 70), (cx + 70, 70), (cx + 66, 92), (cx - 66, 92)], LIGHT, w=3.6)
        p.ink(ellipse(cx + 74, 94, 24, 30, 12)[2:10], w=5)
    p.sparkle(-110, -80, 26)
    return p.done()


def invoice(seed=1121):
    """An invoice: a cream sheet with a printed crown heading in teal, ruled lines of figures and a wax seal."""
    p = Part(700, 900, 350, 450, seed=seed)
    nm = p.shape(box(-230, -380, 230, 380, 20, 6), PAPER, w=5.6)
    p.fill([(90, -380), (240, -380), (240, 380), (50, 380)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-180, -330, 180, -230, 8), BLUE_D, w=4.4)                                                    # heading panel
    p.shape([(-60, -250), (-60, -296), (-34, -276), (0, -310), (34, -276), (60, -296), (60, -250)], GOLD, w=3.6)   # crown
    p.dash_row([(-130, -250), (130, -250)], spacing=14, length=9, w=2.6, color=PALE, angle=1.5)
    for k in range(8):
        y = -170 + k * 46
        p.ink([(-170, y), (150 - 50 * (k % 3), y + 2)], w=5, color=BLUE_D, alpha=210)
        p.ink([(110, y - 8), (170, y - 8)], w=4, color=BLUE_D, alpha=230)
    p.shape(ellipse(100, 290, 50, 50, 20), LIGHT_D, w=5)
    p.shape(ellipse(100, 290, 28, 28, 14), LIGHT, w=3)
    p.sparkle(78, 266, 18)
    return p.done()


def order(seed=1131):
    """A scroll with a ribbon and a wax seal stamped with a crown: the empress's order."""
    p = Part(1100, 600, 550, 300, seed=seed)
    nm = p.shape(box(-400, -150, 400, 150, 14, 6), PAPER, w=5.6)
    p.fill([(160, -150), (410, -150), (410, 150), (120, 150)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=170)
    for sx in (-1, 1):
        p.shape(ellipse(sx * 400, 0, 40, 160, 20), hexrgb("#c5bfa9"), w=5)
        p.ink([(sx * 400, -110), (sx * 392, 0), (sx * 400, 110)], w=3, color=FINE, alpha=190)
    for k in range(5):
        p.ink([(-300, -100 + k * 40), (260 - 60 * (k % 2), -100 + k * 40)], w=5, color=BLUE_D, alpha=200)
    p.shape(ellipse(0, 90, 60, 60, 20), LIGHT_D, w=5)
    p.shape([(-30, 110), (-30, 70), (-15, 86), (0, 56), (15, 86), (30, 70), (30, 110)], GOLD, w=3.2)          # crown stamp
    p.sparkle(-30, 70, 18)
    return p.done()


def crown(seed=1141):
    """A gold crown on a blue velvet cushion with tassels."""
    p = Part(900, 760, 450, 380, seed=seed)
    p.shape([(-360, 200), (-320, 110), (320, 110), (360, 200), (300, 270), (-300, 270)], BLUE, w=6)
    p.fill([(100, 110), (320, 110), (360, 200), (300, 270), (60, 270)], BLUE_D, jitter=0.7, alpha=220)
    p.dash_row([(-300, 190), (0, 200), (300, 190)], spacing=18, length=9, w=2.4, color=GOLD, angle=1.5)
    for sx in (-1, 1):
        p.ink([(sx * 340, 220), (sx * 380, 300)], w=8, color=GOLD)
        p.shape(ellipse(sx * 382, 316, 14, 22, 10), GOLD, w=3)
    p.shape([(-210, 110), (-230, -60), (-130, -10), (-70, -150), (0, -20), (70, -150), (130, -10), (230, -60), (210, 110)], GOLD, w=6)
    p.fill([(60, -60), (230, -60), (210, 110), (40, 110)], GOLD_D, jitter=0.6, alpha=200)
    for x, c in ((-130, LIGHT), (0, PALE), (130, LIGHT)):
        p.shape(ellipse(x, 40, 22, 22, 12), c, w=3.4)
    for x, y in ((-230, -70), (-70, -160), (70, -160), (230, -70)):
        p.shape(ellipse(x, y, 14, 14, 10), PALE, w=3)
    p.sparkle(-160, -20, 28)
    return p.done()


def table(seed=1151):
    """A long showroom table, white cloth to the floor, heaped with stacks of plates and a tureen. Drawn big: drop it low in frame."""
    p = Part(2300, 900, 1150, 100, seed=seed)
    cloth = p.shape([(-1100, 120), (1100, 120), (1180, 840), (-1180, 840)], hexrgb("#d9d8e8"), w=6)
    p.fill([(500, 120), (1100, 120), (1180, 840), (360, 840)], hexrgb("#9ea4cc"), clip=cloth, jitter=0.7, alpha=190)
    for k in range(-5, 6):
        p.ink([(k * 190, 140), (k * 210, 820)], w=3, color=FINE, alpha=130, taper=(0.02, 0.02))
    p.dash_row([(-1100, 780), (0, 800), (1100, 780)], spacing=20, length=10, w=2.6, color=LIGHT, angle=1.5, alpha=220)
    p.shape([(-1120, 100), (1120, 100), (1120, 140), (-1120, 140)], hexrgb("#bfc3e0"), w=5)
    for x, n in ((-780, 5), (-380, 7), (60, 6), (480, 8), (860, 4)):                                         # stacks of plates
        for k in range(n):
            y = 90 - k * 22
            p.shape(ellipse(x, y, 130, 24, 20), CREAM, w=4)
            p.ink([(x - 120, y + 4), (x + 120, y + 4)], w=2.6, color=LIGHT_D, alpha=220)
        p.shape(ellipse(x, 90 - n * 22, 100, 18, 16), CREAM, w=3.6)
        p.fill(ellipse(x, 90 - n * 22, 30, 8, 8), FROG, jitter=0, alpha=240)
        p.sparkle(x - 70, 90 - n * 22 - 6, 16)
    p.shape([(-120, 70), (120, 70), (150, -20), (60, -80), (-60, -80), (-150, -20)], CREAM, w=5)               # a tureen
    p.shape(ellipse(0, -96, 26, 20, 12), LIGHT_D, w=3.4)
    return p.done()


def crate(seed=1161):
    """A wooden shipping crate with straw poking out, rope handles and stencil dashes."""
    p = Part(800, 760, 400, 380, seed=seed)
    nm = p.shape(box(-300, -240, 300, 260, 10, 4), hexrgb("#3d2f5c"), w=6)
    p.fill([(100, -240), (300, -240), (300, 260), (60, 260)], WOOD_D, clip=nm, jitter=0.7, alpha=220)
    for y in (-100, 40, 160):
        p.ink([(-290, y), (290, y + 2)], w=4.4)
    for x in (-230, 230):
        p.shape([(x - 18, -240), (x + 18, -240), (x + 18, 260), (x - 18, 260)], WOOD, w=4)
    p.dash_row([(-150, -170), (0, -176), (150, -170)], spacing=24, length=14, w=5, color=LIGHT, angle=1.5)
    for k in range(9):
        p.ink([(-240 + k * 60, -240), (-250 + k * 60 + 30, -310 - 14 * (k % 3))], w=4, color=GOLD_D)
    p.sparkle(-210, -190, 18)
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "w_heads": {e: wedge_head(e) for e in EXPRS}, "w_body": body2(COATB, COATB_D, "coat", 631),
        "q_heads": {e: queen_head(e) for e in EXPRS}, "q_body": body2(DRESS, DRESS_D, "gown", 731),
        "v_heads": {e: lady_head(e) for e in EXPRS}, "v_body": body2(PLUM, PLUM_D, "gown", 831),
        "g_heads": {e: gent_head(e) for e in EXPRS}, "g_body": body2(ROBE, ROBE_D, "coat", 931),
        "arm_w": arm(COATB, COATB_D, seed=541, skin=S1), "arm_q": arm(DRESS, DRESS_D, seed=542, skin=S2),
        "arm_v": arm(PLUM, PLUM_D, seed=543, skin=S3), "arm_g": arm(ROBE, ROBE_D, seed=544, skin=S2),
        "show": showroom_back(), "sfloor": show_floor(), "street": street_back(), "tfloor": street_floor(),
        "palace": palace_back(), "pfloor": palace_floor(), "harbour": harbour_back(), "qfloor": quay_floor(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "plate": plate(False), "plate_v": plate(True), "teaset": teaset(), "invoice": invoice(), "order": order(), "crown": crown(),
        "table": table(), "crate": crate(),
        "crowd": [crowd_person(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("show", "street", "palace", "harbour"):
        P[k + "_b"] = P[k].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: w (Wedgwood) | q (Queen Charlotte) | v (lady visitor) | g (gentleman visitor). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"w": 1, "q": 2, "v": 3, "g": 4}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        sh = {"w": (230, 150), "q": (250, 160), "v": (250, 160), "g": (240, 160)}[who]
        out.append(Draw(P[f"arm_{who}"], bm @ T(*sh) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        out.append(Draw(P[key], bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def show_set(P, t, blurred=False):
    return [Draw(P["show_b"] if blurred else P["show"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 480), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.3)),
            Draw(P["sfloor"], T(0, 1380), depth=0.85)]


def street_set(P, t, blurred=False):
    return [Draw(P["street_b"] if blurred else P["street"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 760), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.0)),
            Draw(P["tfloor"], T(0, 1380), depth=0.85)]


def palace_set(P, t, blurred=False):
    return [Draw(P["palace_b"] if blurred else P["palace"], T(0, 0), depth=0.6),
            Draw(P["pool_glow"], T(540, 640), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.0)),
            Draw(P["pfloor"], T(0, 1380), depth=0.85)]


def harbour_set(P, t, blurred=False):
    return [Draw(P["harbour_b"] if blurred else P["harbour"], T(0, 0), depth=0.6),
            Draw(P["pool_ultra"], T(540, 900), depth=0.62, alpha=0.25 + 0.04 * math.sin(t * 2.0)),
            Draw(P["qfloor"], T(0, 1380), depth=0.85)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def queue(P, t, n=6, y=1500, sc=0.5, shock=0.0):
    """A row of visitors across the foreground, bobbing."""
    items = []
    for i in range(n):
        x = 100 + i * (880 / max(1, n - 1))
        items.append(Draw(P["crowd"][i % 4], T(x, y + 8 * math.sin(t * 5 + i) - shock * 40 * pulse(t * 2 + i * 0.3, 0.2)) @ S(sc * (1.5 + 0.1 * (i % 2))), depth=1.0))
    return items


def tab(P, y=1560, sc=1.0, x=540):
    return [Draw(P["table"], T(x, y) @ S(sc), depth=1.0)]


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
    PL = ("plate", 400, -250, 12, 0.45)
    INV = ("invoice", 380, -250, 12, 0.5)

    def s_hook(t, k):          # frame 0: Wedgwood among tables of frog plates, plate raised, two visitors leaning in
        return show_set(P, t) + figure(P, "w", t, "smug", at=(540, 1010), sc=0.6, blinkable=False, arm_rot=-72, hold=PL, tilt=-2 + 3 * k) + \
            figure(P, "v", t, "shock", at=(210, 1090), sc=0.4, blinkable=False) + figure(P, "g", t, "joy", at=(880, 1100), sc=0.4, flip=True, blinkable=False) + \
            tab(P, 1560)

    def s_crown(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t, "pool_glow") + [Draw(P["crown"], T(540, 1000 + 500 * (1 - d)) @ Rot(-4 + 4 * math.sin(t * 1.8)) @ S(1.2 + 0.12 * k), depth=1.0)]

    def s_shopfront(t, k):
        return street_set(P, t) + queue(P, t, 5, y=1480, sc=0.5)

    def s_wedge_close(t, k):
        return show_set(P, t, blurred=True) + figure(P, "w", t, "smug" if k > 0.4 else "neutral", at=(540, 860), tilt=-2 + 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False)

    def s_rooms_wide(t, k):
        return show_set(P, t) + figure(P, "w", t, "talk" if talking(t, 1) else "neutral", at=(320 + 300 * k, 1030), sc=0.54, blinkable=False,
                                       arm_rot=-40) + figure(P, "v", t, "joy", at=(900, 1090), sc=0.42, flip=True, blinkable=False) + tab(P, 1580)

    def s_wedge_name(t, k):
        return show_set(P, t, blurred=True) + figure(P, "w", t, "talk" if talking(t, 1) else "smug", at=(540, 860), tilt=2 - 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False)

    def s_tables(t, k):
        return show_set(P, t) + tab(P, 1300, 1.0 + 0.15 * k) + [Draw(P["pool_light"], T(540, 1000), depth=0.9, alpha=0.2)]

    def s_frog(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["plate"], T(540, 1000) @ Rot(-8 + 12 * k) @ S(1.4 + 0.25 * k), depth=1.0)]

    def s_order(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["order"], T(540, 1000 + 520 * (1 - d)) @ Rot(-5 + 5 * math.sin(t * 1.8)) @ S(1.25 + 0.1 * k), depth=1.0)]

    def s_view(t, k):
        return stage_set(P, t, "pool_glow") + [Draw(P["plate_v"], T(540, 1000) @ Rot(8 - 10 * k) @ S(1.4 + 0.2 * k), depth=1.0)]

    def s_visitors(t, k):
        return show_set(P, t, blurred=True) + figure(P, "v", t, "shock" if k < 0.5 else "joy", at=(400, 1040), sc=0.72, tilt=2 - 3 * k, blinkable=False,
                                                      pop=pulse(k * 2, 0.04)) + figure(P, "g", t, "joy", at=(880, 1250), sc=0.55, flip=True, blinkable=False)

    def s_done_close(t, k):
        return palace_set(P, t, blurred=True) + figure(P, "w", t, "smug", at=(540, 860), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_palace_wide(t, k):
        return palace_set(P, t) + figure(P, "q", t, "smug", at=(700, 1010), sc=0.54, flip=True, blinkable=False, tilt=2) + figure(
            P, "w", t, "neutral", at=(250, 1100), sc=0.5, blinkable=False, tilt=-6 + 8 * k, lean=-6 * (1 - k))

    def s_teaset(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t, "pool_glow") + [Draw(P["teaset"], T(540, 1000 + 500 * (1 - d)) @ Rot(-3 + 3 * math.sin(t * 2)) @ S(1.0 + 0.12 * k), depth=1.0)]

    def s_queen_joy(t, k):
        return palace_set(P, t, blurred=True) + figure(P, "q", t, "joy" if k > 0.2 else "neutral", at=(540, 1010), sc=0.82, tilt=2 - 3 * k, blinkable=False,
                                                        pop=pulse(k * 2.4, 0.05))

    def s_cream(t, k):
        return stage_set(P, t) + [Draw(P["teaset"], T(540, 1020) @ Rot(5 - 10 * k) @ S(1.4 + 0.25 * k), depth=1.0), Draw(P["plinth"], T(540, 1500))]

    def s_queens_ware(t, k):
        return palace_set(P, t) + figure(P, "q", t, "talk" if talking(t, 4) else "smug", at=(680, 1010), sc=0.56, flip=True, blinkable=False,
                                         arm_rot=-60) + figure(P, "w", t, "joy", at=(250, 1090), sc=0.5, blinkable=False)

    def s_invoice(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t, "pool_ultra") + [Draw(P["invoice"], T(540, 1000 + 520 * (1 - d)) @ Rot(5 - 5 * math.sin(t * 1.8)) @ S(1.5 + 0.1 * k), depth=1.0)]

    def s_wedge_inv(t, k):
        return show_set(P, t, blurred=True) + figure(P, "w", t, "smug", at=(540, 880), tilt=-2 + 3 * k, blinkable=False, pop=pulse(k * 2, 0.04),
                                                      arm_rot=-80, hold=("invoice", 400, -300, 6, 0.4))

    def s_harbour(t, k):
        return harbour_set(P, t) + [Draw(P["crate"], T(250 + 120 * k, 1500) @ S(0.8), depth=1.0), Draw(P["crate"], T(850 - 100 * k, 1520) @ S(0.7), depth=1.0)] + figure(
            P, "w", t, "neutral", at=(540, 1330), sc=0.42, blinkable=False)

    def s_london(t, k):
        return street_set(P, t) + figure(P, "v", t, "smug", at=(250, 1100), sc=0.5, blinkable=False) + figure(
            P, "g", t, "joy", at=(830, 1110), sc=0.5, flip=True, blinkable=False) + queue(P, t, 4, y=1600, sc=0.45)

    def s_smug(t, k):
        return show_set(P, t, blurred=True) + figure(P, "w", t, "smug", at=(540, 860), tilt=2 - 3 * k, blinkable=False, pop=pulse(k * 2.5, 0.04))

    def s_seen(t, k):
        return show_set(P, t, blurred=True) + figure(P, "v", t, "joy", at=(330, 1060), sc=0.66, tilt=2 - 3 * k, blinkable=False, pop=pulse(k * 2, 0.04)) + figure(
            P, "g", t, "joy", at=(850, 980), sc=0.76, flip=True, blinkable=False)

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_proud(t, k):
        return stage_set(P, t) + figure(P, "w", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + figure(
            P, "v", t, "joy", at=(940, 1390), sc=0.46, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    close = (540, 500, 1.6, -1.0)
    return [
        (0.0, 1.9, s_hook, (540, 1000, 0.95, 0), (540, 960, 1.06, 0), "show"),
        (1.9, 3.5, s_crown, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (3.5, 5.0, s_shopfront, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "street"),
        (5.0, L[1][0], s_wedge_close, close, (540, 500, 1.8, 1), "show"),
        (L[1][0], 9.0, s_rooms_wide, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "show"),
        (9.0, 10.8, s_wedge_name, close, (540, 500, 1.8, 1), "show"),
        (10.8, 15.1, s_tables, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "show"),
        (15.1, L[2][0], s_frog, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "stage"),
        (L[2][0], 19.0, s_order, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (19.0, 21.4, s_view, (540, 700, 1.3, -1), (540, 680, 1.5, 1), "stage"),
        (21.4, L[3][0], s_visitors, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "show"),
        (L[3][0], 25.4, s_done_close, close, (540, 500, 1.8, 1), "palace"),
        (25.4, 27.2, s_palace_wide, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "palace"),
        (27.2, 28.6, s_teaset, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (28.6, L[4][0], s_queen_joy, close, (540, 500, 1.8, 1), "palace"),
        (L[4][0], 32.1, s_cream, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "stage"),
        (32.1, L[5][0], s_queens_ware, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "palace"),
        (L[5][0], 35.4, s_invoice, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
        (35.4, L[6][0], s_wedge_inv, (540, 330, 1.35, -1), (540, 350, 1.55, 1), "show"),
        (L[6][0], 39.8, s_harbour, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "harbour"),
        (39.8, L[7][0], s_london, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "street"),
        (L[7][0], 43.8, s_smug, close, (540, 500, 1.8, 1), "show"),
        (43.8, L[8][0], s_seen, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "show"),
        (L[8][0], 49.4, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (49.4, CTA_START, s_proud, (540, 800, 1.2, 0), (540, 600, 1.5, 1), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"potter","empress","london","1774","josiah","wedgwood","catherine","frog","britain","1765","queen","charlotte","queen's","ware","majesty","invoices","russia","good","seen","saw"}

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
