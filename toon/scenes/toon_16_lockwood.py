"""toon-16-lockwood: "She changed the law to get through the door" (~49 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-16-lockwood/story.md. Sources: sources/toon-16-lockwood.md.
Voice: reels/toon-16-lockwood/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Belva Lockwood, a Supreme Court justice, a senator, a courtroom crowd), new sets (the court's night front
with its shut doors, the courtroom, a Capitol hall, the Okuma stage). Light colour of this story: saffron (brass and lamps).

Usage (from toon-render/toon):  python -P scenes/toon_16_lockwood.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-16-lockwood"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#efbd9a"), hexrgb("#8a5a86"), hexrgb("#f7d5b5")
SKIN2, SKIN2_D = hexrgb("#e2ab8c"), hexrgb("#7f5282")
SKIN3, SKIN3_D = hexrgb("#d6977a"), hexrgb("#774a78")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#a67a12")
GLOW = hexrgb("#fff0c2")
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




# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy", "anger")


def lock_head(expr, seed=611):
    """Belva Lockwood (historical, 1830-1917): narrow strong-chinned face, hair drawn back to a high bun with a saffron comb,
    steady level brows, drop earrings."""
    p = Part(700, 1100, 350, 1000, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.94, y) for x, y in _face(1.0, chin=14 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 140, -420, 24, 46, 14), SKIN if sx < 0 else SKIN_D, w=4)
        p.shape(ellipse(sx * 142, -350, 9, 22, 10), LIGHT, w=3)                               # drop earring
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -760), (300, -760), (300, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-110, -580), (-60, -620), (-50, -540), (-90, -490)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(54, -430), nose="long", mouth_y=-150, mw=36, jaw=jaw, skin=S1, brow_w=9)
    p.ticks(ellipse(96, -240, 30, 36, 10), n=6, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.ink([(-86, -250), (-100, -190)], w=2.6, color=FINE, alpha=190)                          # a strong chin line
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-136, -440), (-150, -600), (-100, -700), (0, -745), (100, -700), (150, -600), (136, -440), (110, -600), (60, -660),
             (0, -672), (-60, -660), (-110, -600)], HAIR, w=5)                                    # hair drawn back
    p.shape(ellipse(0, -790, 84, 62, 20), HAIR, w=5.2)                                          # the bun
    p.dash_row([(-70, -800), (0, -840), (70, -800)], spacing=11, length=8, w=2, color=BLUE_L, angle=1.3, alpha=200)
    p.ink([(-110, -690), (-40, -720), (30, -716)], w=3.2, color=BLUE_L, alpha=200)
    p.shape([(40, -840), (110, -840), (116, -760), (46, -756)], LIGHT, w=3.6)                  # comb
    for x in (60, 80, 100):
        p.ink([(x, -840), (x + 2, -762)], w=2.4, color=LIGHT_D)
    p.sparkle(78, -830, 15)
    return p.done()


def judge_head(expr, seed=711):
    """A Supreme Court justice (invented, an 1870s type): huge bald dome, white side-hair, bushy white brows, mutton chops, goatee."""
    p = Part(780, 1100, 390, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.22, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 172, -430, 30, 56, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(70, -760), (320, -760), (320, 80), (-20, 80), (60, -300)], SKIN2_D, clip="face", jitter=1.2)
    p.fill([(-150, -600), (-80, -650), (-66, -560), (-120, -500)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(62, -430), nose="long", mouth_y=-140, mw=40, jaw=jaw, skin=S2, brow_w=8)
    for sx in (-1, 1):                                                                       # bushy white brows
        p.shape([(sx * 24, -498), (sx * 110, -540), (sx * 124, -494), (sx * 36, -470)], WHITEHAIR, w=3.8)
    p.ticks(ellipse(120, -260, 40, 40, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                       # white side-hair and chops
        p.shape([(sx * 128, -560), (sx * 184, -520), (sx * 196, -300), (sx * 156, -190), (sx * 130, -300)], WHITEHAIR, w=4.6)
        p.dash_row([(sx * 140, -540), (sx * 176, -400), (sx * 150, -240)], spacing=14, length=8, w=2, color=BLUE_L, angle=1.3, alpha=180)
    p.shape([(-52, -70), (52, -70), (66, -10), (0, 60 + jaw * 30), (-66, -10)], WHITEHAIR, w=4.4)      # goatee
    p.shape([(-120, -218), (-40, -204), (0, -212), (40, -204), (120, -218), (96, -178), (0, -190), (-96, -178)], WHITEHAIR, w=4)
    p.sparkle(-150, -620, 14)
    return p.done()


def sen_head(expr, seed=811):
    """A senator (invented): round heavy face, big bulb nose, dark mutton chops, double chin, tall silk hat with a saffron band."""
    p = Part(800, 1250, 400, 1090, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = _face(1.38, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 190, -430, 24, 48, 14), SKIN3 if sx < 0 else SKIN3_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN3, jitter=0)
    p.fill([(80, -780), (340, -780), (340, 80), (-20, 80), (60, -300)], SKIN3_D, clip="face", jitter=1.2)
    p.fill([(-170, -600), (-90, -650), (-76, -560), (-130, -500)], SKIN2, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(70, -430), nose="long", mouth_y=-130, mw=48, jaw=jaw, skin=S3, brow_w=12)
    p.fill(ellipse(20, -250, 58, 46, 16), SKIN3_D, jitter=0.6, alpha=120)                      # nose bulb shade
    for sx in (-1, 1):
        p.ink([(sx * 130, -230), (sx * 160, -150), (sx * 120, -70)], w=3, color=FINE, alpha=200)   # jowls
    p.ink([(-70, -30), (0, -10), (70, -30)], w=3, color=FINE, alpha=180)                       # double chin
    p.ticks(ellipse(140, -270, 44, 46, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                       # mutton chops
        p.shape([(sx * 142, -520), (sx * 214, -450), (sx * 220, -250), (sx * 170, -150), (sx * 136, -280)], HAIR_D, w=4.6)
    p.shape([(-130, -210), (-60, -230), (0, -214), (60, -230), (130, -210), (110, -168), (0, -180), (-110, -168)], HAIR_D, w=4.4)  # moustache
    p.shape([(-210, -600), (210, -600), (236, -640), (-236, -640)], DARK_HAT, w=5)             # hat brim
    p.shape([(-150, -630), (-142, -1000), (142, -1000), (150, -630)], DARK_HAT, w=5.6)          # tall silk hat
    p.fill([(50, -1000), (150, -1000), (150, -630), (40, -640)], ROBE_D, jitter=0.8, alpha=220)
    p.shape([(-150, -690), (150, -690), (148, -750), (-148, -750)], LIGHT, w=4.4)               # band
    p.shape(box(-26, -742, 26, -698, 4), LIGHT_D, w=3)
    p.sparkle(-90, -940, 18)
    return p.done()


DARK_HAT = hexrgb("#10122a")


def body(col, col_d, kind, seed):
    """'dress' = Lockwood's high-collared dark dress, 'robe' = a justice's black robe, 'coat' = a senator's frock coat. Pivot = neck."""
    p = Part(800, 940, 400, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "dress":
        b = [(-48, 20), (-200, 60), (-290, 150), (-250, 500), (-350, 840), (350, 840), (250, 500), (290, 150), (200, 60), (48, 20)]
    elif kind == "robe":
        b = [(-48, 20), (-260, 60), (-360, 190), (-380, 840), (380, 840), (360, 190), (260, 60), (48, 20)]
    else:
        b = [(-48, 20), (-230, 70), (-320, 180), (-330, 840), (330, 840), (320, 180), (230, 70), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (380, 0), (380, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=22, r=(1.5, 2.8), color=BLUE_L, alpha=120)
    p.outline(b, w=5.4, gaps=3)
    if kind == "dress":
        for k in range(7):                                                                   # buttons down the bodice
            p.shape(ellipse(0, 90 + k * 56, 9, 9, 8), LIGHT_D, w=2.6)
        p.shape([(-60, 8), (60, 8), (64, 90), (0, 70), (-64, 90)], PALE, w=3.8)                # high lace collar
        p.dash_row([(-56, 74), (0, 62), (56, 74)], spacing=12, length=7, w=2, color=PALE_D, angle=1.4)
        p.shape(ellipse(0, 108, 18, 22, 12), LIGHT, w=3.6)                                   # cameo brooch
        p.shape(ellipse(0, 108, 9, 12, 10), PALE, w=2)
        p.ink([(-250, 560), (0, 600), (250, 560)], w=4, color=LIGHT_D, alpha=210)             # trim at the hip
        p.dash_row([(-300, 760), (0, 800), (300, 760)], spacing=16, length=8, w=2, color=PALE, angle=1.4, alpha=190)
        for k in range(-3, 4):                                                               # skirt pleats
            p.ink([(k * 80, 620), (k * 100, 840)], w=3, color=FINE, alpha=150, taper=(0.02, 0.02))
    elif kind == "robe":
        p.shape([(-90, 30), (90, 30), (70, 260), (0, 300), (-70, 260)], PALE, w=4.4)           # white jabot
        for y in (90, 150, 210):
            p.ink([(-60, y), (60, y)], w=3, color=PALE_D, alpha=190)
        for sx in (-1, 1):
            p.ink([(sx * 100, 40), (sx * 120, 840)], w=5, color=BLUE_D, alpha=230)
        p.dash_row([(-350, 800), (0, 830), (350, 800)], spacing=14, length=8, w=2, color=BLUE_L, angle=1.4, alpha=170)
    else:
        p.shape([(-120, 40), (120, 40), (170, 760), (-170, 760)], PALE, w=4.6)               # waistcoat
        p.fill([(40, 40), (130, 40), (170, 760), (60, 760)], PALE_D, jitter=0.5, alpha=170)
        for k in range(5):
            p.shape(ellipse(0, 190 + k * 120, 10, 10, 8), LIGHT_D, w=2.6)
        p.shape([(-52, 14), (52, 14), (58, 56), (-58, 56)], PALE, w=3.6)
        p.shape([(-60, 60), (0, 90), (60, 60), (60, 120), (0, 100), (-60, 120)], LIGHT_D, w=4)
        p.ink([(-120, 330), (-30, 400), (60, 380)], w=4, color=LIGHT)                         # watch chain
        p.shape(ellipse(70, 400, 22, 22, 12), LIGHT, w=3.4)
        p.sparkle(62, 392, 14)
        for sx in (-1, 1):
            p.shape([(sx * 50, 40), (sx * 210, 100), (sx * 160, 440), (sx * 110, 300)], col_d if sx > 0 else col, w=4.5)
    return p.done()


def crowd_person(i):
    """A small courtroom spectator for the benches: bell body, round head, one of four hats."""
    p = Part(300, 460, 150, 420, seed=1300 + i)
    col = (DRESS, BLUE_D, COATB, hexrgb("#4a3a90"))[i % 4]
    p.shape([(-80, 0), (-66, -210), (-32, -290), (0, -304), (32, -290), (66, -210), (80, 0)], col, w=4.6)
    p.dots([(-60, -200), (60, -200), (60, -40), (-60, -40)], n=6, r=(2, 3.4), color=PALE, alpha=190)
    p.shape(ellipse(0, -326, 32, 36, 14), SKIN if i % 2 else SKIN3, w=3.6)
    k = i % 4
    if k == 0:                                                                                # top hat
        p.shape([(-30, -350), (-26, -440), (26, -440), (30, -350)], DARK_HAT, w=3.8)
        p.shape([(-50, -350), (50, -350), (46, -338), (-46, -338)], DARK_HAT, w=3.6)
    elif k == 1:                                                                              # derby
        p.shape(ellipse(0, -362, 40, 28, 14), ROBE_D, w=3.8)
        p.shape([(-52, -346), (52, -346), (48, -334), (-48, -334)], ROBE_D, w=3.4)
    elif k == 2:                                                                              # flat cap with a saffron pin
        p.shape(ellipse(0, -356, 48, 18, 14), WOOD, w=3.8)
        p.shape(ellipse(18, -358, 6, 6, 8), LIGHT, w=2)
    else:                                                                                     # bonnet with a ribbon
        p.shape(ellipse(0, -350, 44, 30, 14), PALE_D, w=3.8)
        p.ink([(-36, -330), (-20, -296)], w=4, color=LIGHT)
    return p.done()



# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def court_front(seed=921):
    """The Supreme Court's front at night: moon, a stone facade with pediment and columns, two huge shut doors with ring pulls,
    a line of saffron light under them, brass lamps."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    for i in range(70):
        x, y = -490 + p.rng.random() * 2080, -110 + p.rng.random() * 700
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(1180, 220, 66, 66, 26), PALE, w=3)
    p.fill(ellipse(1204, 208, 60, 60, 26), SKY, jitter=0, alpha=120)
    p.reseed(seed + 1)
    p.shape([(-360, 380), (1440, 380), (1440, 1100), (-360, 1100)], STONE, w=5.6)               # facade
    p.fill([(760, 380), (1440, 380), (1440, 1100), (560, 1100)], STONE_D, jitter=0.8, alpha=200)
    p.shape([(-400, 380), (1480, 380), (1480, 340), (-400, 340)], STONE_D, w=5)                 # cornice
    p.shape([(-60, 340), (540, 100), (1140, 340)], STONE, w=5.6)                                # pediment
    p.fill([(540, 100), (1140, 340), (700, 340)], STONE_D, jitter=0.8, alpha=210)
    p.shape(ellipse(540, 250, 58, 58, 22), BLUE_D, w=4.4)                                       # a roundel with a brass scale beam
    p.ink([(500, 240), (580, 240)], w=5, color=LIGHT)
    p.ink([(540, 210), (540, 290)], w=4, color=LIGHT)
    p.sparkle(520, 232, 16)
    for x in (-250, -90, 120, 880, 1000, 1160):                                                  # columns
        p.shape([(x, 1100), (x + 90, 1100), (x + 80, 400), (x + 10, 400)], hexrgb("#3a4478"), w=4.6)
        p.fill([(x + 50, 1100), (x + 90, 1100), (x + 80, 400), (x + 40, 400)], STONE_D, jitter=0.6, alpha=190)
        p.shape([(x - 10, 400), (x + 100, 400), (x + 100, 440), (x - 10, 440)], hexrgb("#3a4478"), w=3.6)
    p.reseed(seed + 2)
    door = [(250, 1100), (250, 640), (300, 540), (400, 480), (540, 460), (680, 480), (780, 540), (830, 640), (830, 1100)]
    p.shape(door, ROBE_D, w=6)                                                                  # door recess
    for sx, x0 in ((-1, 270), (1, 550)):
        p.shape([(x0, 1096), (x0, 650), (x0 + 12, 580), (x0 + 270, 580), (x0 + 270, 1096)] if sx < 0 else
                [(x0, 1096), (x0, 580), (x0 + 258, 580), (x0 + 270, 650), (x0 + 270, 1096)], WOOD, w=5.4)
        p.fill([(x0 + 150, 580), (x0 + 270, 580), (x0 + 270, 1096), (x0 + 120, 1096)], WOOD_D, jitter=0.7, alpha=210)
        for ry in (700, 880):
            p.shape(box(x0 + 40, ry, x0 + 230, ry + 130, 10), WOOD_D, w=3.6)
        p.ink(ellipse(x0 + (230 if sx < 0 else 40), 860, 24, 24, 16), w=6, color=LIGHT)         # ring pull
        p.shape(ellipse(x0 + (230 if sx < 0 else 40), 830, 11, 11, 8), LIGHT_D, w=3)
    p.shape([(256, 1090), (824, 1090), (824, 1108), (256, 1108)], LIGHT, w=3.4)                  # light under the doors
    p.fill([(260, 1100), (820, 1100), (900, 1250), (180, 1250)], LIGHT, jitter=0, alpha=70)
    p.sparkle(300, 1094, 20)
    for cx in (-300, 1380):                                                                      # lamps
        p.ink([(cx, 420), (cx, 520)], w=4)
        p.shape([(cx - 30, 520), (cx + 30, 520), (cx + 40, 600), (cx - 40, 600)], LIGHT_D, w=4.4)
        p.shape(ellipse(cx, 620, 22, 20, 12), GLOW, w=3)
        p.sparkle(cx - 8, 612, 16)
        p.fill(ellipse(cx, 640, 220, 260, 24), LIGHT, jitter=0, alpha=28)
    return p.done()


def court_steps(seed=941):
    """Wide stone steps in the foreground."""
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    for k in range(4):
        y = k * 150
        p.shape([(-500, y), (1600, y), (1600, y + 56), (-500, y + 56)], STONE if k % 2 else STONE_D, w=5)
        p.ink([(-480, y + 4), (1580, y)], w=3.6, color=BLUE_L, alpha=170, wobble=0.3)
        p.dots([(-500, y + 56), (1600, y + 56), (1600, y + 150), (-500, y + 150)], n=40, r=(1.6, 2.8), color=BLUE_L, alpha=110)
    p.sparkle(-420, 20, 16)
    return p.done()


def court_back(seed=961):
    """The courtroom: dark panelled wall, heavy drapes, a scale of justice on the wall, a high bench with three tall chairs and lamps."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-500, 1600, 150):
        p.ink([(x, -100), (x + 4, 1500)], w=2.4, color=FINE, alpha=130, taper=(0.02, 0.02))
    p.reseed(seed + 1)
    for sx, x0 in ((-1, -200), (1, 1060)):                                                       # drapes
        p.shape([(x0, -120), (x0 + 220, -120), (x0 + 240, 1000), (x0 - 20, 1000)], BLUE_D, w=5.4)
        for q in range(5):
            p.ink([(x0 + 20 + q * 44, -100), (x0 + 10 + q * 50, 980)], w=3.4, color=FINE, alpha=190, taper=(0.03, 0.03))
        p.shape([(x0 - 10, -120), (x0 + 230, -120), (x0 + 230, -40), (x0 - 10, -40)], LIGHT_D, w=4.6)
    p.shape(ellipse(540, 240, 120, 120, 28), BLUE_D, w=5.4)                                      # scales emblem
    p.ink([(430, 230), (650, 230)], w=6, color=LIGHT)
    p.ink([(540, 150), (540, 340)], w=5, color=LIGHT)
    for cx in (440, 640):
        p.ink([(cx, 230), (cx - 30, 300), (cx + 30, 300), (cx, 230)], w=2.6, color=LIGHT_D)
        p.shape([(cx - 40, 300), (cx + 40, 300), (cx + 24, 322), (cx - 24, 322)], LIGHT, w=3.4)
    p.sparkle(500, 222, 18)
    p.fill(ellipse(540, 300, 480, 340, 30), LIGHT, jitter=0, alpha=22)
    p.reseed(seed + 2)
    for x0 in (100, 440, 780):                                                                    # tall chairs behind the bench
        p.shape([(x0, 900), (x0, 460), (x0 + 30, 400), (x0 + 130, 380), (x0 + 220, 400), (x0 + 250, 460), (x0 + 250, 900)], hexrgb("#2c2252"), w=5.4)
        p.fill([(x0 + 140, 400), (x0 + 250, 460), (x0 + 250, 900), (x0 + 110, 900)], WOOD_D, jitter=0.7, alpha=220)
        for k in range(4):
            p.shape(ellipse(x0 + 30 + k * 62, 480, 8, 8, 8), LIGHT, w=2.4)
    p.shape([(-300, 800), (1380, 800), (1380, 1080), (-300, 1080)], WOOD, w=6)                    # the bench
    p.fill([(700, 800), (1380, 800), (1380, 1080), (560, 1080)], WOOD_D, jitter=0.8, alpha=210)
    p.shape([(-320, 780), (1400, 780), (1400, 820), (-320, 820)], hexrgb("#4a3a72"), w=5.4)
    for x in range(-240, 1380, 160):
        p.shape(box(x, 850, x + 110, 1040, 10), WOOD_D, w=3.8)
        p.sparkle(x + 24, 870, 12) if x % 480 == 0 else None
    for cx in (-120, 1200):                                                                       # bench lamps
        p.shape([(cx - 40, 780), (cx + 40, 780), (cx + 30, 700), (cx - 30, 700)], LIGHT_D, w=4.4)
        p.shape(ellipse(cx, 690, 34, 28, 14), GLOW, w=3)
        p.sparkle(cx - 10, 682, 16)
        p.fill(ellipse(cx, 700, 240, 260, 24), LIGHT, jitter=0, alpha=30)
    return p.done()


def court_floor(seed=981):
    """Floorboards and a low brass rail."""
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for k in range(6):
        y = 60 + k * 100
        p.ink([(-480, y), (400, y + 4), (1560, y - 3)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
    p.shape([(-500, 120), (1600, 120), (1600, 150), (-500, 150)], LIGHT_D, w=5)                    # brass rail
    for x in range(-460, 1600, 120):
        p.shape([(x, 150), (x + 22, 150), (x + 22, 330), (x, 330)], LIGHT_D, w=3.4)
        p.shape(ellipse(x + 11, 140, 16, 14, 10), LIGHT, w=3)
    p.shape([(-500, 330), (1600, 330), (1600, 366), (-500, 366)], LIGHT_D, w=5)
    p.sparkle(-420, 130, 18)
    return p.done()


def hall_back(seed=1001):
    """A Capitol corridor at night: nested arches receding to a round window, marble pillars, brass lamps, a chandelier glow."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], WALL_D, jitter=0, smooth=False)
    for i, (hw, top, bot, col) in enumerate(((620, 120, 1180, STONE), (470, 260, 1180, STONE_D), (330, 390, 1180, STONE), (210, 500, 1180, STONE_D))):
        arch = [(540 - hw, bot), (540 - hw, top + hw * 0.6), (540 - hw * 0.8, top + hw * 0.2), (540, top), (540 + hw * 0.8, top + hw * 0.2),
                (540 + hw, top + hw * 0.6), (540 + hw, bot)]
        p.reseed(seed + i)
        p.shape(arch, col, w=5.4)
        p.ink([(540 - hw + 14, top + hw * 0.62), (540, top + 16), (540 + hw - 14, top + hw * 0.62)], w=3, color=BLUE_L, alpha=170)
    p.shape(ellipse(540, 760, 130, 130, 28), hexrgb("#3b4478"), w=5.4)                            # round window at the end
    p.shape(ellipse(540, 760, 96, 96, 24), GLOW, w=3.4)
    p.ink([(540, 664), (540, 856)], w=4)
    p.ink([(444, 760), (636, 760)], w=4)
    p.sparkle(500, 720, 20)
    p.fill(ellipse(540, 780, 420, 520, 30), LIGHT, jitter=0, alpha=34)
    for sx in (-1, 1):                                                                            # pillars each side
        for x in (540 + sx * 640, 540 + sx * 800):
            p.shape([(x - 44, 1180), (x + 44, 1180), (x + 34, 300), (x - 34, 300)], hexrgb("#3a4478"), w=5)
            p.fill([(x + 10, 1180), (x + 44, 1180), (x + 34, 300), (x + 6, 300)], STONE_D, jitter=0.6, alpha=200)
        cx = 540 + sx * 700
        p.shape([(cx - 30, 420), (cx + 30, 420), (cx + 40, 500), (cx - 40, 500)], LIGHT_D, w=4.4)
        p.shape(ellipse(cx, 520, 24, 22, 12), GLOW, w=3)
        p.sparkle(cx - 8, 512, 16)
    return p.done()


def hall_floor(seed=1021):
    """A polished checker floor under the hall."""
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


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def bill(seed=1101):
    """A bill: a tall cream sheet with a printed heading, ruled lines, a saffron ribbon and a wax seal."""
    p = Part(700, 900, 350, 450, seed=seed)
    nm = p.shape(box(-230, -380, 230, 380, 20, 6), PAPER, w=5.6)
    p.fill([(90, -380), (240, -380), (240, 380), (50, 380)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-170, -330, 170, -270, 8), BLUE_D, w=4.4)                                         # heading band
    p.ink([(-120, -300), (120, -300)], w=6, color=PALE)
    for k in range(8):
        p.ink([(-170, -210 + k * 46), (150 - 50 * (k % 3), -208 + k * 46)], w=5, color=BLUE_D, alpha=210)
    p.shape([(-60, 260), (-20, 260), (-20, 400), (-40, 380), (-60, 400)], LIGHT, w=3.6)             # ribbon tails
    p.shape([(20, 260), (60, 260), (60, 400), (40, 380), (20, 400)], LIGHT, w=3.6)
    p.shape(ellipse(0, 250, 54, 54, 20), LIGHT_D, w=5)                                             # wax seal
    p.shape(ellipse(0, 250, 30, 30, 16), LIGHT, w=3)
    p.sparkle(-26, 226, 18)
    return p.done()


def diploma(seed=1111):
    """A rolled diploma lying flat: parchment with curled ends, a blue ribbon bow and a seal."""
    p = Part(1100, 560, 550, 280, seed=seed)
    nm = p.shape(box(-400, -150, 400, 150, 14, 6), PAPER, w=5.6)
    p.fill([(160, -150), (410, -150), (410, 150), (120, 150)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=170)
    for sx in (-1, 1):                                                                              # curled ends
        p.shape(ellipse(sx * 400, 0, 40, 160, 20), hexrgb("#c5bfa9"), w=5)
        p.ink([(sx * 400, -110), (sx * 392, 0), (sx * 400, 110)], w=3, color=FINE, alpha=190)
    for k in range(5):
        p.ink([(-300, -100 + k * 40), (260 - 60 * (k % 2), -100 + k * 40)], w=5, color=BLUE_D, alpha=200)
    p.shape([(-30, -160), (30, -160), (30, 160), (-30, 160)], BLUE, w=4.4)                         # ribbon around it
    p.shape([(-50, 130), (0, 100), (50, 130), (30, 220), (0, 180), (-30, 220)], BLUE, w=4)
    p.shape(ellipse(0, 100, 36, 36, 16), LIGHT, w=4)
    p.sparkle(-12, 90, 16)
    return p.done()


def letter(seed=1121):
    """A letter: folded sheet with lines of handwriting, a quill lying across it."""
    p = Part(800, 900, 400, 450, seed=seed)
    nm = p.shape(box(-250, -330, 250, 330, 16, 6), PAPER, w=5.6)
    p.fill([(100, -330), (260, -330), (260, 330), (60, 330)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=180)
    for k in range(9):
        p.ink([(-180, -240 + k * 52), (160 - 70 * (k % 4 == 3), -238 + k * 52)], w=4.4, color=BLUE_D, alpha=200, wobble=1.4)
    p.ink([(-180, 250), (-60, 262)], w=6, color=BLUE_D)                                            # a signature
    p.ink([(160, 380), (260, 120), (330, -220)], w=10, color=PALE)                                 # the quill
    p.ink([(330, -220), (370, -380), (300, -460)], w=26, color=PALE_D, taper=(0.05, 0.5))
    p.ink([(160, 380), (150, 420)], w=8, color=INK)
    p.sparkle(250, 140, 16)
    return p.done()


def envelope(seed=1131):
    p = Part(800, 600, 400, 300, seed=seed)
    nm = p.shape(box(-300, -190, 300, 190, 14, 4), PAPER, w=5.6)
    p.fill([(120, -190), (310, -190), (310, 190), (80, 190)], hexrgb("#a9a38f"), clip=nm, jitter=0.6, alpha=170)
    p.ink([(-300, -180), (0, 40), (300, -180)], w=5)
    p.shape(ellipse(0, 40, 36, 36, 16), LIGHT_D, w=4.4)
    p.shape(ellipse(0, 40, 18, 18, 12), LIGHT, w=2.6)
    p.sparkle(-12, 28, 14)
    return p.done()


def gavel(seed=1141):
    """A wooden gavel on a sound block."""
    p = Part(900, 700, 450, 350, seed=seed)
    p.shape(box(-300, 150, 300, 260, 18), WOOD, w=6)                                                # sound block
    p.shape(box(-300, 130, 300, 170, 10), hexrgb("#4a3a72"), w=5)
    p.shape(box(-200, -80, 190, -250, 14), WOOD, w=6)                                               # head
    p.fill([(60, -250), (200, -250), (200, -80), (30, -80)], WOOD_D, jitter=0.6, alpha=210)
    for x in (-200, 190):
        p.shape([(x - 12, -240), (x + 12, -240), (x + 12, -90), (x - 12, -90)], LIGHT, w=4)
    p.shape([(-20, -80), (20, -80), (20, 130), (-20, 130)], WOOD, w=5)                              # handle
    p.sparkle(-150, -210, 22)
    return p.done()


def lectern(seed=1151):
    p = Part(800, 1000, 400, 120, seed=seed)
    p.shape([(-90, 160), (90, 160), (110, 800), (-110, 800)], WOOD, w=5.6)
    p.shape([(-250, 800), (250, 800), (250, 850), (-250, 850)], WOOD_D, w=5)
    p.shape([(-300, 40), (300, 40), (230, 170), (-230, 170)], WOOD, w=6)                            # slanted top
    p.fill([(90, 40), (300, 40), (230, 170), (60, 170)], WOOD_D, jitter=0.6, alpha=210)
    p.shape([(-230, 18), (230, 18), (270, 48), (-270, 48)], LIGHT_D, w=4.4)
    p.shape(box(-120, -20, 120, 30, 6, 2), PAPER, w=3.6)                                            # papers on top
    p.ink([(-90, 0), (90, 2)], w=3, color=BLUE_D)
    p.sparkle(-190, 14, 18)
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)



# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "l_heads": {e: lock_head(e) for e in EXPRS}, "l_body": body(DRESS, DRESS_D, "dress", 631),
        "j_heads": {e: judge_head(e) for e in EXPRS}, "j_body": body(ROBE, ROBE_D, "robe", 731),
        "s_heads": {e: sen_head(e) for e in EXPRS}, "s_body": body(COATB, COATB_D, "coat", 831),
        "arm_l": arm(DRESS, DRESS_D, seed=541, skin=S1), "arm_j": arm(ROBE, ROBE_D, seed=542, skin=S2),
        "arm_s": arm(COATB, COATB_D, seed=543, skin=S3),
        "door": court_front(), "steps": court_steps(), "court": court_back(), "cfloor": court_floor(),
        "hall": hall_back(), "hfloor": hall_floor(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "bill": bill(), "diploma": diploma(), "letter": letter(), "envelope": envelope(), "gavel": gavel(), "lectern": lectern(),
        "crowd": [crowd_person(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["door_b"], P["court_b"], P["hall_b"] = P["door"].blurred(7), P["court"].blurred(7), P["hall"].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: l (Lockwood) | j (justice) | s (senator). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"l": 1, "j": 2, "s": 3}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        sh = {"l": (230, 150), "j": (270, 160), "s": (240, 160)}[who]
        out.append(Draw(P[f"arm_{who}"], bm @ T(*sh) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        out.append(Draw(P[key], bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def door_set(P, t, blurred=False):
    return [Draw(P["door_b"] if blurred else P["door"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 1050), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.3)),
            Draw(P["steps"], T(0, 1380), depth=0.85)]


def court_set(P, t, blurred=False):
    return [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 480), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 2.0)),
            Draw(P["cfloor"], T(0, 1380), depth=0.85)]


def hall_set(P, t, blurred=False):
    return [Draw(P["hall_b"] if blurred else P["hall"], T(0, 0), depth=0.6),
            Draw(P["pool_glow"], T(540, 780), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.0)),
            Draw(P["hfloor"], T(0, 1380), depth=0.85)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def bench_crowd(P, t, n=6, y=1500, sc=0.5, shock=0.0):
    """A row of spectators across the foreground, bobbing."""
    items = []
    for i in range(n):
        x = 100 + i * (880 / max(1, n - 1))
        items.append(Draw(P["crowd"][i % 4], T(x, y + 8 * math.sin(t * 5 + i) - shock * 40 * pulse(t * 2 + i * 0.3, 0.2)) @ S(sc * (1.5 + 0.1 * (i % 2))), depth=1.0))
    return items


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
    BILL = ("bill", 380, -250, 12, 0.5)

    def s_hook(t, k):          # frame 0: Lockwood glares at two huge shut doors, bill raised, light leaking under them
        return door_set(P, t) + figure(P, "l", t, "anger", at=(540, 1180), sc=0.62, tilt=-2 + 4 * k, blinkable=False,
                                       arm_rot=-72, hold=BILL, pop=pulse(k * 2, 0.03))

    def s_hall_two(t, k):
        return hall_set(P, t) + figure(P, "l", t, "talk" if talking(t, 0) else "smug", at=(310, 1010), sc=0.56, blinkable=False,
                                       arm_rot=-68, hold=BILL, tilt=2) + figure(P, "s", t, "shock" if k > 0.5 else "neutral", at=(800, 1020),
                                                                              sc=0.56, flip=True, blinkable=False, tilt=-2)

    def s_bill_in(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["bill"], T(540, 1020 + 520 * (1 - d)) @ Rot(-5 + 5 * math.sin(t * 1.8)) @ S(1.35 + 0.12 * k), depth=1.0)]

    def s_steps_wide(t, k):
        return door_set(P, t) + figure(P, "l", t, "neutral", at=(180 + 330 * k, 1260), sc=0.5, tilt=-2 + 3 * k, blinkable=False)

    def s_lock_close(t, k):
        return door_set(P, t, blurred=True) + figure(P, "l", t, "smug" if k > 0.5 else "neutral", at=(540, 860), tilt=-2 + 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False)

    def s_diploma(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["diploma"], T(540, 1000) @ Rot(-8 + 12 * k) @ S(1.0 + 0.2 * k), depth=1.0),
                                                Draw(P["plinth"], T(540, 1450))]

    def s_court_wide(t, k):
        return court_set(P, t) + figure(P, "j", t, "smug", at=(540, 1010), sc=0.6, tilt=2, blinkable=False) + figure(
            P, "l", t, "shock" if k > 0.3 else "neutral", at=(190, 1330), sc=0.46, blinkable=False, pop=pulse(max(0, k - 0.3) * 2, 0.05))

    def s_judge_close(t, k):
        return court_set(P, t, blurred=True) + figure(P, "j", t, "talk" if talking(t, 2) else "smug", at=(540, 860), tilt=-2 + 4 * k,
                                                       pop=pulse(k * 2, 0.04), blinkable=False)

    def s_gavel(t, k):
        hit = 0.55
        ang = -50 * (1 - ease(min(1, k / hit))) if k < hit else 8 * math.exp(-(k - hit) * 12) * math.sin((k - hit) * 40)
        return court_set(P, t, blurred=True) + [Draw(P["pool_light"], T(540, 1000), depth=0.9, alpha=0.4),
                                                Draw(P["gavel"], T(540, 1000) @ Rot(ang * 0.3) @ S(1.6 + 0.05 * pulse(max(0, k - hit) * 3, 0.5)), depth=1.0)]

    def s_school(t, k):
        return stage_set(P, t) + figure(P, "l", t, "anger", at=(400, 880), tilt=-2 + 3 * k, blinkable=False, pop=pulse(k * 2.4, 0.05)) + [
            Draw(P["diploma"], T(870 + 120 * k, 960 - 90 * k) @ Rot(-14 + 10 * k) @ S(0.5), depth=1.0)]

    def s_letter(t, k):
        return stage_set(P, t, "pool_glow") + [Draw(P["letter"], T(540, 1000) @ Rot(-4 + 3 * math.sin(t * 2)) @ S(1.5 + 0.1 * k), depth=1.0)]

    def s_envelope(t, k):
        d = ease(min(1, k * 1.3))
        return stage_set(P, t) + [Draw(P["envelope"], T(300 + 560 * d, 1250 - 700 * d) @ Rot(-20 + 50 * d) @ S(1.3 - 0.5 * d), depth=1.0)] + figure(
            P, "l", t, "smug", at=(250, 1500), sc=0.4, blinkable=False)

    def s_lobby(t, k):
        return hall_set(P, t) + figure(P, "l", t, "talk" if talking(t, 4) else "neutral", at=(300, 1010), sc=0.56, blinkable=False,
                                       arm_rot=-60, tilt=2) + figure(P, "s", t, "neutral" if k < 0.6 else "smug", at=(800, 1020), sc=0.56,
                                                                      flip=True, blinkable=False, tilt=-2)

    def s_new_law(t, k):
        d = spring(k * 2.4)
        return stage_set(P, t, "pool_glow") + [Draw(P["bill"], T(540, 1020 + 480 * (1 - d)) @ Rot(5 - 5 * math.sin(t * 1.8)) @ S(1.5 + 0.1 * k), depth=1.0)]

    def s_hall_wide(t, k):
        return hall_set(P, t) + figure(P, "s", t, "neutral", at=(250, 1030), sc=0.52, blinkable=False) + figure(
            P, "s", t, "neutral", at=(830, 1030), sc=0.52, flip=True, blinkable=False) + figure(
            P, "l", t, "neutral", at=(540, 1330), sc=0.5, blinkable=False, tilt=1)

    def s_sen_close(t, k):
        return hall_set(P, t, blurred=True) + figure(P, "s", t, "joy" if k > 0.2 else "neutral", at=(540, 870), tilt=2 - 3 * k, blinkable=False,
                                                      pop=pulse(k * 2.5, 0.05), arm_rot=-70, hold=("bill", 400, -260, 8, 0.42))

    def s_sworn(t, k):
        return court_set(P, t) + figure(P, "j", t, "neutral", at=(700, 1010), sc=0.56, flip=True, blinkable=False) + figure(
            P, "l", t, "joy" if k > 0.5 else "neutral", at=(330, 1290), sc=0.5, blinkable=False, arm_rot=-95, tilt=2) + bench_crowd(P, t, 5, y=1600, sc=0.45)

    def s_lock_joy(t, k):
        return court_set(P, t, blurred=True) + figure(P, "l", t, "joy", at=(540, 860), tilt=-2 + 4 * k, pop=pulse(k * 2.2, 0.05), blinkable=False)

    def s_argue(t, k):
        return court_set(P, t) + figure(P, "j", t, "shock" if k > 0.6 else "neutral", at=(840, 1000), sc=0.5, flip=True, blinkable=False) + [
            Draw(P["lectern"], T(300 + 100 * min(1, k * 2), 1150) @ S(0.9), depth=1.0)] + figure(
            P, "l", t, "talk" if talking(t, 6) or k < 0.4 else "smug", at=(300 + 100 * min(1, k * 2), 1000), sc=0.6, blinkable=False,
            arm_rot=-30 + 20 * math.sin(t * 3))

    def s_first(t, k):
        return court_set(P, t) + figure(P, "j", t, "shock", at=(540, 1000), sc=0.55, blinkable=False, pop=pulse(k * 2, 0.06)) + bench_crowd(
            P, t, 6, y=1560, sc=0.5, shock=1.0)

    def s_stage_smug(t, k):
        return stage_set(P, t) + figure(P, "l", t, "smug", at=(540, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + [Draw(P["plinth"], T(540, 1270))]

    def s_look(t, k):
        return court_set(P, t, blurred=True) + figure(P, "j", t, "shock" if k < 0.5 else "neutral", at=(540, 880), tilt=2 - 4 * k, blinkable=False,
                                                       pop=pulse(k * 2, 0.04)) + figure(P, "l", t, "smug", at=(960, 1400), sc=0.42, flip=True, blinkable=False)

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_proud(t, k):
        return stage_set(P, t) + figure(P, "l", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + figure(
            P, "s", t, "joy", at=(940, 1390), sc=0.46, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    close = (540, 500, 1.6, -1.0)
    return [
        (0.0, 2.0, s_hook, (540, 1000, 0.95, 0), (540, 960, 1.06, 0), "door"),
        (2.0, 3.4, s_hall_two, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "hall"),
        (3.4, L[1][0], s_bill_in, (540, 960, 1.0, -1), (540, 950, 1.1, 1), "stage"),
        (L[1][0], 8.8, s_steps_wide, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "door"),
        (8.8, 11.0, s_lock_close, close, (540, 500, 1.8, 1), "door"),
        (11.0, L[2][0], s_diploma, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (L[2][0], 14.5, s_court_wide, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "court"),
        (14.5, 16.4, s_judge_close, close, (540, 500, 1.8, 1), "court"),
        (16.4, L[3][0], s_gavel, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "court"),
        (L[3][0], 20.75, s_school, (540, 700, 1.3, -1), (540, 680, 1.5, 1), "stage"),
        (20.75, 21.8, s_letter, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (21.8, L[4][0], s_envelope, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (L[4][0], 24.9, s_lobby, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "hall"),
        (24.9, L[5][0], s_new_law, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
        (L[5][0], 28.18, s_hall_wide, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "hall"),
        (28.18, 29.94, s_sen_close, (540, 330, 1.35, -1), (540, 350, 1.55, 1), "hall"),
        (29.94, 32.0, s_sworn, (540, 1020, 1.0, 0), (540, 1000, 1.14, 0), "court"),
        (32.0, L[6][0], s_lock_joy, close, (540, 500, 1.8, 1), "court"),
        (L[6][0], 37.85, s_argue, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "court"),
        (37.85, L[7][0], s_first, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "court"),
        (L[7][0], 41.4, s_stage_smug, close, (540, 500, 1.8, 1), "stage"),
        (41.4, L[8][0], s_look, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "court"),
        (L[8][0], 47.0, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (47.0, CTA_START, s_proud, (540, 800, 1.2, 0), (540, 600, 1.5, 1), "stage"),
    ]



# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"congress", "law", "court", "1876", "belva", "lockwood", "practice", "supreme", "men", "diploma", "grant", "1879",
       "first", "1880", "qualified", "look", "bar", "lawyer"}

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
