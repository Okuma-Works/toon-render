"""toon-11-selfridge: "150,000 people came to see a plane in a shop" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-11-selfridge/story.md. Sources: sources/toon-11-selfridge.md.
Voice: reels/toon-11-selfridge/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Selfridge, a shopper, the pilot), new sets (Oxford Street front, shop floor, the sea, the stage).
Light colour of this story: jade.

Usage (from toon-render/toon):  python -P scenes/toon_11_selfridge.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-11-selfridge"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (jade) + one warm skin ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#e9a283"), hexrgb("#98607a"), hexrgb("#f3b79b")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]
LIGHT_D = hexrgb("#1f7a4a")
SKY = hexrgb("#0e1226")
VIOLET = hexrgb("#23307e")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#191d2e"), hexrgb("#10131f")
COAT, COAT_D = hexrgb("#1c2352"), hexrgb("#121738")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
LEATHER, LEATHER_D = hexrgb("#4a3328"), hexrgb("#2e2019")
HAIR = hexrgb("#b9bcc7")
CHALK = hexrgb("#d7d9e2")


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube(center, widths):
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def hand_fingers(p, x0, y0, n, length, thick, lit=True, spread=0.0, angle=0.0):
    tone, tone_d = (SKIN, SKIN_D) if lit else (SKIN_D, hexrgb("#7a4560"))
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


# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def features(p, seed, expr, eye=(58, -430), nose="long", mouth_y=-165, mw=44, jaw=0.0, lid=SKIN, lid_d=SKIN_D, brow_w=9):
    """Eyes, brows, nose and mouth shared by the three faces. expr: neutral|blink|talk|smug|shock|joy|grin."""
    dy = jaw * 30
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * eye[0], eye[1]
        p.ink([(cx - 26, cy + 26), (cx, cy + 32), (cx + 26, cy + 24)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 26, cy), (cx, cy + 8), (cx + 26, cy)], w=6.5)
        else:
            ry, rx = (24, 30) if expr == "shock" else ((9, 24) if expr == "smug" else (13, 24))
            p.shape(ellipse(cx, cy, rx, ry, 16), LILAC, w=3)
            pr = 3 if expr == "shock" else 6.5
            off = 8 if expr in ("smug", "grin") else 0
            p.fill(ellipse(cx + off, cy + 1, pr, pr, 10), INK, jitter=0)
            if expr != "shock":
                p.fill([(cx - rx - 5, cy - ry - 20), (cx + rx + 5, cy - ry - 20), (cx + rx + 5, cy - ry + 5),
                        (cx - rx - 5, cy - ry + 5)], lid if sx < 0 else lid_d, jitter=0.4)
            p.ink([(cx - rx - 4, cy - ry + 5), (cx, cy - ry + 9), (cx + rx + 4, cy - ry + 4)], w=6.5)
        lift = {"shock": -28, "smug": 6, "joy": -12}.get(expr, 0)
        p.ink([(cx - sx * 34, cy - 48 + lift), (cx, cy - 58 + lift - (7 if expr == "smug" and sx > 0 else 0)),
               (cx + sx * 36, cy - 50 + lift)], w=brow_w, taper=(0.15, 0.5))
    p.reseed(seed + 20)
    if nose == "long":
        n = [(-12, -410), (14, -410), (34, -310), (44, -250), (28, -226), (0, -224), (-26, -238), (-20, -300)]
    else:
        n = [(-10, -400), (12, -400), (30, -300), (40, -250), (24, -230), (0, -228), (-24, -240), (-16, -300)]
    p.mask("nose", n)
    p.fill(n, SKIN, jitter=0)
    p.fill([(14, -420), (80, -420), (80, -220), (10, -230)], SKIN_D, clip="nose", jitter=0.5)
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
    elif expr == "smug":
        p.ink([(-36, mouth_y + 6), (0, mouth_y + 8), (38, mouth_y - 4), (52, mouth_y - 16)], w=5)
    else:
        p.ink([(-38, mouth_y), (0, mouth_y + 6), (40, mouth_y - 2)], w=5)


def selfridge_head(expr, seed=611):
    """Harry Gordon Selfridge, caricature (historical, d. 1947): tall bony face, swept-back grey hair, trim waxed moustache."""
    p = Part(560, 900, 280, 800, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.1}.get(expr, 0.0)
    dy = jaw * 30
    face = [(-98, -660), (-135, -570), (-142, -440), (-136, -320), (-126, -200), (-104, -100), (-62, -34), (0, 4 + dy),
            (62, -34), (104, -100), (126, -200), (140, -320), (146, -440), (136, -570), (98, -660), (0, -700)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 146, -400, 24, 50, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -720), (260, -720), (260, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-120, -560), (-70, -600), (-56, -520), (-104, -470)], SKIN_L, clip="face", jitter=0.8)
    p.ink([(-100, -130), (-70, -60)], w=3, color=FINE, alpha=190)                      # cheek crease
    p.ink([(100, -130), (70, -60)], w=3, color=FINE, alpha=190)
    features(p, seed, expr, eye=(56, -430), nose="long", mouth_y=-150, mw=40, jaw=jaw)
    # trim waxed moustache with up-turned tips
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.fill([(0, -196), (sx * 44, -204), (sx * 88, -192), (sx * 112, -214), (sx * 104, -184), (sx * 62, -170),
                (0, -178)], INK, jitter=1.0)
    # hair: swept back, steel grey, with dash rows
    p.reseed(seed + 50)
    hair = [(-148, -470), (-150, -600), (-100, -700), (0, -742), (100, -706), (150, -604), (146, -470), (122, -560),
            (70, -640), (0, -668), (-70, -640), (-122, -570)]
    p.fill(hair, HAIR, jitter=0.8)
    p.dash_row([(-120, -610), (-40, -690), (60, -700), (120, -620)], spacing=11, length=12, w=2.2, color=INK, angle=2.4)
    p.ink(hair + [hair[0]], w=4, taper=(0.1, 0.1))
    p.ink([(-120, -540), (-142, -440)], w=3.5)
    p.ink([(120, -540), (142, -440)], w=3.5)
    p.outline(face, w=5, gaps=3)
    return p.done()


def selfridge_body(seed=631):
    """Morning coat, checked waistcoat, wing collar, a jade carnation. Pivot = chin (neck top)."""
    p = Part(760, 940, 380, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    coat = [(-50, 20), (-190, 70), (-262, 170), (-282, 840), (282, 840), (262, 170), (190, 70), (50, 20)]
    p.mask("coat", coat)
    p.fill(coat, COAT, jitter=0)
    p.fill([(60, 0), (330, 0), (330, 860), (20, 860), (100, 300)], COAT_D, clip="coat", jitter=1.0)
    p.dots([(-250, 120), (250, 120), (250, 800), (-250, 800)], n=30, r=(1.5, 3), color=BLUE, alpha=150)
    p.outline(coat, w=5.5, gaps=3)
    vest = [(-80, 50), (80, 50), (110, 820), (-110, 820)]
    p.mask("vest", vest)
    p.fill(vest, PALE, jitter=0)
    p.fill([(20, 40), (130, 40), (130, 830), (10, 830)], PALE_D, clip="vest", jitter=0.8)
    for gx in range(-80, 120, 40):                                          # check pattern on the waistcoat
        p.ink([(gx, 60), (gx + 10, 800)], w=2.0, color=BLUE_D, alpha=190, taper=(0.05, 0.05))
    for gy in range(110, 800, 54):
        p.ink([(-100, gy), (100, gy + 2)], w=2.0, color=BLUE_D, alpha=190, taper=(0.05, 0.05))
    p.outline(vest, w=4, gaps=2)
    for sx in (-1, 1):                                                       # lapels
        lap = [(sx * 44, 30), (sx * 150, 60), (sx * 118, 330), (sx * 40, 190)]
        p.shape(lap, COAT if sx < 0 else COAT_D, w=4.5)
    collar = [(-48, 6), (-6, 38), (-44, 76), (-72, 40)]
    p.shape(collar, PALE, w=3.5)
    p.shape([(48, 6), (6, 38), (44, 76), (72, 40)], PALE_D, w=3.5)
    p.shape([(-14, 40), (14, 40), (22, 150), (0, 170), (-22, 150)], LIGHT, w=3.5)               # tie in the light colour
    p.shape(ellipse(110, 230, 18, 18, 10), LIGHT, w=3)                                           # carnation
    p.sparkle(104, 222, 10)
    p.ink([(-60, 380), (0, 440), (60, 380)], w=3, color=BLUE_L, alpha=200)                         # watch chain
    p.ink([(-40, 8), (40, 8)], w=4, color=FINE)
    return p.done()


def woman_head(expr, seed=711):
    """A London shopper: round face, huge feathered hat, a pearl choker. Pivot = chin."""
    p = Part(920, 1220, 460, 1060, seed=seed, pivot=(0, -30))
    jaw = {"shock": 1.0, "joy": 0.5}.get(expr, 0.0)
    dy = jaw * 30
    face = [(-120, -560), (-170, -470), (-186, -340), (-176, -220), (-140, -110), (-80, -34), (0, 2 + dy), (80, -34),
            (140, -110), (176, -220), (186, -340), (170, -470), (120, -560), (0, -590)]
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -600), (260, -600), (260, 80), (-20, 80), (60, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-150, -470), (-100, -520), (-80, -440), (-130, -390)], SKIN_L, clip="face", jitter=0.8)
    p.ink([(-70, -60), (-30, -16)], w=2.6, color=FINE, alpha=170)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 112, -255, 40, 24, 12), hexrgb("#e07a8a"), clip="face", jitter=0.5, alpha=140)   # cheek blush
    features(p, seed, expr, eye=(62, -378), nose="short", mouth_y=-126, mw=36, jaw=jaw, brow_w=7)
    p.ticks(ellipse(120, -240, 40, 40, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5, gaps=3)
    # hair rolls at the sides under the hat
    p.reseed(seed + 60)
    for sx in (-1, 1):
        roll = ellipse(sx * 186, -470, 54, 82, 16)
        p.shape(roll, hexrgb("#6b4a3e"), w=4)
        p.dash_row([(sx * 186 - 30, -520), (sx * 186, -410)], spacing=9, length=10, w=2, color=INK, angle=1.2)
    # the hat: wide brim, crown, band, plume
    p.reseed(seed + 70)
    brim = ellipse(0, -560, 340, 72, 30, rot=-0.05)
    p.shape(brim, COAT, w=5)
    p.fill([(-300, -560), (-260, -536), (0, -508), (260, -536), (300, -560)], COAT_D, jitter=0.6)
    crown = [(-200, -580), (-170, -740), (-80, -830), (60, -840), (170, -760), (200, -580)]
    p.shape(crown, COAT, w=5)
    p.fill([(40, -840), (220, -840), (220, -570), (30, -600)], COAT_D, jitter=0.8, alpha=190)
    p.shape([(-204, -610), (204, -610), (210, -650), (-208, -652)], LIGHT, w=4)
    p.sparkle(-120, -632, 14)
    for k, (dx, ang) in enumerate(((0, -0.5), (30, -0.2), (60, 0.2))):                       # three plumes
        c = [(110 + dx * 0.4, -780), (170 + dx, -900 - k * 20), (230 + dx * 1.4, -1000 + k * 14)]
        p.shape(tube(c, [34, 56, 14]), PALE if k % 2 == 0 else LIGHT, w=3.5)
        p.ink([(c[0][0], c[0][1]), (c[1][0] + 4, c[1][1]), (c[2][0] - 6, c[2][1] + 6)], w=2.4, color=FINE)
    return p.done()


def woman_body(seed=731):
    """High-collared blouse with a floral print, a brooch. Pivot = chin."""
    p = Part(760, 900, 380, 80, seed=seed, pivot=(0, 0))
    p.shape([(-44, -30), (44, -30), (52, 40), (-52, 40)], SKIN_D, w=4)
    top = [(-46, 14), (-200, 70), (-290, 190), (-306, 820), (306, 820), (290, 190), (200, 70), (46, 14)]
    p.mask("top", top)
    p.fill(top, PALE, jitter=0)
    p.fill([(60, -10), (340, -10), (340, 840), (20, 840), (100, 300)], PALE_D, clip="top", jitter=1.0)
    for i in range(40):                                                    # floral print: little blossoms
        x, y = -280 + p.rng.random() * 560, 120 + p.rng.random() * 680
        col = (BLUE, LIGHT, BLUE_D)[i % 3]
        p.fill(ellipse(x, y, 11, 11, 8), col, clip="top", jitter=0)
        p.fill(ellipse(x, y, 4, 4, 6), PALE, clip="top", jitter=0)
    p.outline(top, w=5.2, gaps=3)
    p.shape([(-60, -6), (60, -6), (68, 90), (-68, 90)], PALE, w=3.5)                       # lace collar
    p.dots([(-56, 0), (56, 0), (60, 80), (-60, 80)], n=14, r=(1.5, 2.5), color=PALE_D)
    p.shape(ellipse(0, 130, 22, 22, 12), LIGHT, w=3.5)                                       # brooch
    p.sparkle(-6, 122, 12)
    return p.done()


def pilot_head(expr, seed=811):
    """Louis Blériot, caricature (historical, d. 1936): big drooping moustache, leather cap, goggles pushed up."""
    p = Part(580, 860, 290, 760, seed=seed, pivot=(0, -30))
    jaw = {"grin": 0.3, "talk": 0.5}.get(expr, 0.0)
    face = [(-120, -560), (-160, -470), (-172, -350), (-166, -230), (-142, -120), (-96, -40), (0, 2 + jaw * 30), (96, -40),
            (142, -120), (168, -230), (176, -350), (162, -470), (120, -560), (0, -586)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 172, -330, 24, 40, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -600), (260, -600), (260, 60), (-20, 60), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-140, -480), (-90, -520), (-76, -440), (-124, -400)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(60, -350), nose="short", mouth_y=-118, mw=40, jaw=jaw)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                  # big drooping moustache
        p.fill([(0, -168), (sx * 54, -182), (sx * 120, -160), (sx * 150, -110), (sx * 126, -118), (sx * 80, -132),
                (sx * 40, -128), (0, -140)], INK, jitter=1.4)
    p.ticks(ellipse(110, -170, 40, 36, 12), n=10, length=(3, 6), w=1.7, color=FINE, alpha=140)
    p.outline(face, w=5.2, gaps=3)
    # leather cap with ear flaps, goggles pushed up on the forehead
    p.reseed(seed + 50)
    cap = [(-176, -400), (-182, -520), (-130, -630), (0, -670), (130, -630), (182, -520), (176, -400), (140, -470), (0, -500),
           (-140, -470)]
    p.shape(cap, LEATHER, w=5)
    p.fill([(60, -690), (220, -690), (220, -420), (120, -480)], LEATHER_D, jitter=0.8, alpha=200)
    p.dash_row([(-150, -540), (0, -590), (150, -540)], spacing=12, length=9, w=2, color=INK, angle=1.3)
    p.shape([(-190, -410), (-150, -410), (-150, -270), (-198, -300)], LEATHER, w=4)              # ear flaps
    p.shape([(190, -410), (150, -410), (150, -270), (198, -300)], LEATHER_D, w=4)
    p.shape([(-150, -520), (150, -520), (150, -480), (-150, -480)], hexrgb("#2b3350"), w=4)     # goggle strap
    for sx in (-1, 1):
        p.shape(ellipse(sx * 62, -510, 48, 40, 18), PALE_D, w=5)
        p.fill(ellipse(sx * 62, -510, 34, 28, 14), BLUE, jitter=0.2)
        p.sparkle(sx * 62 - 12, -520, 12)
    return p.done()


def pilot_body(seed=831):
    p = Part(760, 900, 380, 80, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 40), (-54, 40)], SKIN_D, w=4)
    jacket = [(-50, 20), (-200, 74), (-280, 190), (-296, 820), (296, 820), (280, 190), (200, 74), (50, 20)]
    p.mask("j", jacket)
    p.fill(jacket, LEATHER, jitter=0)
    p.fill([(60, 0), (340, 0), (340, 840), (20, 840), (90, 300)], LEATHER_D, clip="j", jitter=1.0)
    p.ticks([(-260, 200), (260, 200), (260, 780), (-260, 780)], n=36, length=(8, 16), w=2, color=INK, alpha=150)
    p.outline(jacket, w=5.4, gaps=3)
    p.shape([(-190, 40), (-40, 10), (-30, 110), (-170, 130)], PALE_D, w=4)                       # fur collar
    p.shape([(190, 40), (40, 10), (30, 110), (170, 130)], PALE, w=4)
    p.dash_row([(-180, 80), (-100, 60), (-34, 70)], spacing=8, length=9, w=2, color=INK, angle=1.5)
    p.dash_row([(180, 80), (100, 60), (34, 70)], spacing=8, length=9, w=2, color=INK, angle=1.5)
    p.ink([(0, 40), (0, 800)], w=4)                                                                # zip
    p.shape(tube([(-60, 40), (-20, 120), (-60, 330)], [46, 42, 30]), LIGHT, w=4)                  # scarf in the light colour
    return p.done()


def arm(sleeve, sleeve_d, reach=330, seed=541):
    """An arm reaching right with an open hand. Pivot = shoulder."""
    p = Part(reach + 260, 360, 130, 180, seed=seed, pivot=(0, 0))
    s = tube([(0, 0), (reach * 0.4, 50), (reach, 36)], [118, 100, 84])
    p.shape(s, sleeve, w=4.5)
    p.fill(tube([(reach * 0.35, 60), (reach, 44)], [36, 26]), sleeve_d, jitter=0.5)
    p.shape([(reach - 12, 0), (reach + 44, -4), (reach + 58, 76), (reach - 4, 82)], SKIN, w=4)
    hand_fingers(p, reach + 40, 2, 4, 74, 22, lit=True, angle=-0.05, spread=0.08)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def sky_layer(seed=901):
    p = Part(1500, 1500, 200, 100, seed=seed)
    p.fill([(-200, -100), (1300, -100), (1300, 1400), (-200, 1400)], SKY, jitter=0, smooth=False)
    for i in range(60):
        x, y = -190 + p.rng.random() * 1480, -90 + p.rng.random() * 900
        p.fill(ellipse(x, y, 2.4, 2.4, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(860, 260, 70, 70, 26), PALE, w=3)
    p.fill(ellipse(886, 248, 62, 62, 26), SKY, jitter=0, alpha=120)
    return p.done()


def street_back(seed=911):
    """Far side of Oxford Street: dark rooftops, lit windows, chimneys."""
    p = Part(2100, 900, 500, 500, seed=seed)
    x = -500
    while x < 1600:
        w = 160 + p.rng.random() * 160
        h = 220 + p.rng.random() * 260
        b = [(x, 400), (x, 400 - h), (x + w, 400 - h), (x + w, 400)]
        p.shape(b, WALL if int(x) % 2 else WALL_D, w=4)
        for wx in range(int(x + 24), int(x + w - 40), 54):
            for wy in range(int(400 - h + 30), 360, 70):
                lit = p.rng.random() < 0.28
                p.fill([(wx, wy), (wx + 28, wy), (wx + 28, wy + 40), (wx, wy + 40)], LIGHT if lit else BLUE_D, jitter=0.3,
                       alpha=230 if lit else 150)
        p.shape([(x + w * 0.3, 400 - h), (x + w * 0.3, 400 - h - 46), (x + w * 0.3 + 26, 400 - h - 46), (x + w * 0.3 + 26, 400 - h)],
                WALL_D, w=3)
        x += w + 8
    return p.done()


def store_front(seed=921):
    """The store: columns, tall display windows glowing in the light colour, double doors, a flag on each end."""
    p = Part(2100, 1500, 500, 300, seed=seed)
    wall = [(-300, 100), (1380, 100), (1380, 1180), (-300, 1180)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(700, 80), (1400, 80), (1400, 1200), (400, 1200)], WALL_D, clip="wall", jitter=1.0)
    p.shape([(-340, 40), (1420, 40), (1420, 140), (-340, 140)], COAT, w=5)                         # sign band
    p.fill([(-300, 80), (1380, 80), (1380, 100), (-300, 100)], LIGHT, jitter=0.3, alpha=210)
    p.dash_row([(-300, 118), (1380, 118)], spacing=18, length=10, w=2, color=BLUE_L, angle=1.5)
    for k, cx in enumerate((60, 540, 1020)):                                                       # three display bays
        bx0, bx1 = cx - 190, cx + 190
        if k == 1:
            continue
        p.reseed(seed + k)
        p.shape([(bx0, 260), (bx1, 260), (bx1, 960), (bx0, 960)], BLUE_D, w=5)
        p.fill([(bx0 + 14, 274), (bx1 - 14, 274), (bx1 - 14, 946), (bx0 + 14, 946)], LIGHT, jitter=0.3, alpha=120)
        p.fill([(bx0 + 14, 274), (bx0 + 130, 274), (bx1 - 120, 946), (bx0 + 14, 946)], PALE, jitter=0.3, alpha=70)
        p.ink([(cx, 262), (cx, 958)], w=6)
        p.ink([(bx0, 620), (bx1, 620)], w=6)
        p.shape(ellipse(cx - 80, 880, 50, 70, 14), PALE, w=4)                                      # mannequin torso shapes
        p.shape(ellipse(cx + 90, 890, 44, 62, 14), LIGHT_D, w=4)
        p.sparkle(bx0 + 60, 320, 20)
    p.shape([(300, 200), (780, 200), (780, 1000), (300, 1000)], COAT_D, w=6)                      # the door bay
    p.shape([(330, 240), (530, 240), (530, 1000), (330, 1000)], hexrgb("#2b3350"), w=5)           # left door
    p.shape([(550, 240), (750, 240), (750, 1000), (550, 1000)], hexrgb("#222a47"), w=5)           # right door
    for dx in (330, 550):
        p.fill([(dx + 24, 270), (dx + 176, 270), (dx + 176, 680), (dx + 24, 680)], LIGHT, jitter=0.3, alpha=190)
    for hx in (508, 572):
        p.shape(ellipse(hx, 700, 10, 34, 10), hexrgb("#ffd27a"), w=3)
    for cx in (-150, 1180):                                                                         # columns
        p.shape([(cx - 70, 180), (cx + 70, 180), (cx + 60, 1100), (cx - 60, 1100)], PALE_D, w=5)
        p.fill([(cx + 10, 180), (cx + 74, 180), (cx + 64, 1100), (cx + 8, 1100)], WALL, jitter=0.5, alpha=180)
        for fx in (-30, 0, 30):
            p.ink([(cx + fx, 200), (cx + fx - 2, 1080)], w=2.2, color=FINE, alpha=200)
    p.ink([(-290, 1150), (1370, 1150)], w=5)
    for fx, side in ((-250, 1), (1330, -1)):                                                        # flags
        p.ink([(fx, 40), (fx, -240)], w=7)
        p.shape([(fx, -240), (fx + side * 150, -214), (fx + side * 130, -150), (fx, -160)], LIGHT, w=4)
        p.sparkle(fx + side * 40, -224, 14)
    return p.done()


def pavement(seed=941):
    p = Part(2100, 600, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 560), (-500, 560)], hexrgb("#12152a"), jitter=0, smooth=False)
    p.fill([(-500, -40), (1600, -40), (1600, 20), (-500, 20)], hexrgb("#2b3350"), jitter=0, smooth=False)
    p.ink([(-500, 20), (1600, 22)], w=5)
    for k in range(10):
        p.reseed(seed + k)
        y = 80 + k * 46
        p.ticks([(-490, y), (1590, y), (1590, y + 30), (-490, y + 30)], n=30, length=(10, 24), w=2, angle=0.02, color=FINE, alpha=170)
    for x in (-300, 340, 1000):                                                                      # lamp posts
        p.ink([(x, 20), (x, -520)], w=9)
        p.shape([(x - 34, -520), (x + 34, -520), (x + 24, -440), (x - 24, -440)], LIGHT, w=4)
        p.sparkle(x - 8, -500, 14)
    return p.done()


def shop_back(seed=951):
    """Ground floor: dark wall with arches, columns, a chandelier glowing in the light colour."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for k, cx in enumerate((-140, 270, 680, 1090)):                                                 # arches with glowing recesses
        p.reseed(seed + k)
        arch = [(cx - 150, 1000), (cx - 150, 500), (cx - 100, 380), (cx, 330), (cx + 100, 380), (cx + 150, 500), (cx + 150, 1000)]
        p.shape(arch, BLUE_D, w=5)
        p.fill([(cx - 128, 1000), (cx - 128, 510), (cx, 360), (cx + 128, 510), (cx + 128, 1000)], LIGHT, jitter=0.4, alpha=70)
        for sy in (560, 700, 840):
            p.ink([(cx - 120, sy), (cx + 120, sy)], w=4)
            for j in range(5):
                bx = cx - 100 + j * 48
                p.shape([(bx, sy - 44), (bx + 26, sy - 44), (bx + 26, sy - 2), (bx, sy - 2)], (PALE, LIGHT, BLUE)[(j + k) % 3], w=2.8)
    for cx in (70, 480, 890):                                                                       # columns
        p.shape([(cx - 40, -120), (cx + 40, -120), (cx + 34, 1050), (cx - 34, 1050)], PALE_D, w=4.5)
        p.fill([(cx + 4, -120), (cx + 44, -120), (cx + 38, 1050), (cx + 2, 1050)], WALL, jitter=0.4, alpha=170)
    p.fill(ellipse(540, 120, 560, 380, 30), LIGHT, jitter=0, alpha=36)                              # chandelier glow
    p.ink([(540, -120), (540, 60)], w=4)
    p.shape([(440, 60), (640, 60), (700, 140), (380, 140)], hexrgb("#ffd27a"), w=4)
    for k in range(5):
        x = 410 + k * 70
        p.shape(ellipse(x, 160, 22, 28, 10), LIGHT, w=3)
    p.sparkle(520, 90, 22)
    return p.done()


def shop_floor(seed=961):
    p = Part(2100, 800, 500, 20, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 760), (-500, 760)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 4), (1600, 4)], w=5)
    for r in range(5):                                                                              # diamond tiles in perspective
        y0 = 20 + r * 70
        for c in range(-6, 14):
            x0 = c * 120 + (60 if r % 2 else 0)
            tile = [(x0, y0 + 35), (x0 + 60, y0), (x0 + 120, y0 + 35), (x0 + 60, y0 + 70)]
            if (c + r) % 2 == 0:
                p.fill(tile, hexrgb("#1f2547"), jitter=0.3, smooth=False)
            p.ink(tile + [tile[0]], w=2.0, color=FINE, alpha=130, taper=(0.1, 0.1))
    return p.done()


def dais(seed=971):
    p = Part(900, 260, 450, 60, seed=seed)
    p.shape([(-400, 0), (400, 0), (430, 160), (-430, 160)], WOOD, w=5)
    p.fill([(120, -4), (440, -4), (440, 170), (60, 170)], WOOD_D, jitter=0.6)
    p.shape([(-410, -20), (410, -20), (410, 14), (-410, 14)], LIGHT, w=4)
    p.dash_row([(-380, 70), (380, 70)], spacing=24, length=10, w=2.2, color=BLUE_L, angle=1.5)
    return p.done()


def sea_back(seed=981):
    p = Part(2100, 1100, 500, 300, seed=seed)
    for k, (y, col) in enumerate(((560, hexrgb("#152052")), (660, hexrgb("#1a2663")), (760, COAT), (860, hexrgb("#2236b8")))):
        p.reseed(seed + k)
        pts = [(-500, y)]
        for x in range(-500, 1620, 60):
            pts.append((x, y + math.sin(x * 0.02 + k) * 12))
        pts += [(1600, 1000), (-500, 1000)]
        p.shape(pts, col, w=4, jitter=0.3)
        p.ticks([(-480, y + 20), (1580, y + 20), (1580, y + 90), (-480, y + 90)], n=34, length=(14, 30), w=2.2, angle=0.0,
                color=PALE if k == 3 else BLUE_L, alpha=140)
    p.fill(ellipse(300, 600, 260, 40, 20), PALE, jitter=0, alpha=50)                               # moon glitter
    return p.done()


def cliffs(seed=991):
    p = Part(1000, 1300, 100, 350, seed=seed)
    cl = [(900, 900), (900, 120), (760, 80), (640, 160), (560, 360), (480, 520), (400, 700), (330, 900)]
    p.shape(cl, CHALK, w=5)
    p.fill([(760, 60), (910, 60), (910, 910), (700, 910), (740, 400)], PALE_D, jitter=0.8, alpha=170)
    top = [(900, 120), (760, 80), (650, 150), (640, 190), (780, 150), (900, 170)]
    p.shape(top, LIGHT_D, w=4)
    p.dash_row([(660, 160), (780, 120), (890, 140)], spacing=10, length=10, w=2, color=INK, angle=-1.4)
    for i in range(12):
        y = 260 + i * 56
        p.ink([(480 + i * 20, y), (520 + i * 20, y + 18)], w=3, color=FINE, alpha=180)
    p.ticks([(420, 500), (880, 500), (880, 880), (420, 880)], n=26, length=(8, 18), w=2, color=FINE, alpha=130)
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


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def plane(seed=1101):
    """A 1909 monoplane seen from the side and a little from above: wire-braced wing, wooden frame, wheels."""
    p = Part(1500, 800, 760, 420, seed=seed)
    # tail
    p.shape([(-560, -10), (-610, -150), (-520, -150), (-470, -20)], PALE, w=4.5)                  # rudder
    p.shape([(-560, 10), (-690, 24), (-690, 44), (-540, 40)], PALE_D, w=4)                         # tail plane
    # fuselage
    fus = [(440, 10), (350, -64), (110, -88), (-300, -50), (-560, -10), (-560, 30), (-300, 62), (110, 100), (350, 64)]
    p.shape(fus, hexrgb("#c58f55"), w=5.5)
    p.fill([(-560, 20), (-300, 14), (110, 24), (440, 18), (350, 64), (110, 100), (-300, 62), (-560, 30)], hexrgb("#8a5a34"),
           jitter=0.6, alpha=200)
    for x in range(-500, 320, 80):                                                                  # bracing struts
        p.ink([(x, -30 + x * 0.02), (x + 50, 56 + x * 0.02)], w=2.6, color=FINE)
        p.ink([(x + 50, -30 + x * 0.02), (x, 56 + x * 0.02)], w=2.6, color=FINE)
    # cockpit cut
    p.shape([(-40, -88), (120, -88), (110, -40), (-30, -40)], WALL_D, w=4)
    # engine cowl and nose
    p.shape(ellipse(440, 12, 54, 66, 18), PALE_D, w=5)
    p.fill(ellipse(452, 12, 26, 48, 14), STEEL_FILL(), jitter=0.2)
    p.sparkle(430, -30, 18)
    # wing: big fabric panel seen from above-front, with ribs and a jade trim edge
    wing = [(300, -70), (170, -330), (-300, -320), (-190, -60)]
    p.shape(wing, PALE, w=5.5)
    p.fill([(120, -330), (310, -330), (310, -60), (0, -60)], PALE_D, jitter=0.8, alpha=150)
    for k in range(1, 8):
        t = k / 8
        p.ink([(lerp(-190, 300, t), -60), (lerp(-300, 170, t), -320)], w=2.4, color=FINE, alpha=190)
    p.shape([(300, -70), (170, -330), (150, -330), (280, -70)], LIGHT, w=3.5)
    p.dash_row([(-300, -316), (170, -326)], spacing=14, length=7, w=1.8, color=INK, angle=1.5)
    # wire bracing from wing to fuselage
    for x0, x1 in ((-120, -60), (60, 20), (210, 160)):
        p.ink([(x0, -64), (x1, -88)], w=2.4)
    # undercarriage
    for wx in (150, -60):
        p.ink([(wx - 10, 80), (wx - 40, 190)], w=6)
        p.ink([(wx + 24, 90), (wx + 4, 190)], w=6)
        p.shape(ellipse(wx - 16, 220, 56, 56, 22), hexrgb("#10131f"), w=5)
        p.fill(ellipse(wx - 16, 220, 26, 26, 14), PALE_D, jitter=0.2)
        for a in range(0, 360, 45):
            r = math.radians(a)
            p.ink([(wx - 16, 220), (wx - 16 + 52 * math.cos(r), 220 + 52 * math.sin(r))], w=2.0, color=PALE_D, alpha=200)
    p.ink([(-540, 40), (-560, 150)], w=5)
    p.shape(ellipse(-562, 160, 22, 22, 12), hexrgb("#10131f"), w=4)
    return p.done()


def STEEL_FILL():
    return brand.STEEL_L


def lerp(a, b, t):
    return a + (b - a) * t


def propeller(seed=1111):
    p = Part(160, 760, 80, 380, seed=seed, pivot=(0, 0))
    p.fill(ellipse(0, 0, 26, 330, 30), PALE, jitter=0, alpha=60)
    p.shape([(-18, -330), (18, -330), (14, 0), (-14, 0)], WOOD, w=4)
    p.shape([(-18, 330), (18, 330), (14, 0), (-14, 0)], WOOD_D, w=4)
    p.shape(ellipse(0, 0, 22, 22, 12), PALE_D, w=4)
    return p.done()


def top_hat(seed=1121):
    p = Part(300, 300, 150, 150, seed=seed)
    p.shape([(-70, -100), (70, -100), (74, 40), (-74, 40)], COAT_D, w=5)
    p.shape(ellipse(0, 44, 130, 26, 20), COAT, w=5)
    p.fill([(-74, 0), (74, 0), (74, 24), (-74, 24)], LIGHT, jitter=0.3)
    p.sparkle(-40, -70, 14)
    return p.done()


def boater(seed=1131):
    p = Part(300, 240, 150, 120, seed=seed)
    p.shape([(-70, -60), (70, -60), (74, 20), (-74, 20)], hexrgb("#d9cfa8"), w=5)
    p.shape(ellipse(0, 26, 130, 28, 20), hexrgb("#c9bf94"), w=5)
    p.fill([(-74, -10), (74, -10), (74, 14), (-74, 14)], BLUE, jitter=0.3)
    return p.done()


def crowd(seed, n, scale=1.0):
    """Backs of heads and shoulders packed together: top hats, bowlers, boaters, feathered hats."""
    p = Part(2300, 720, 100, 640, seed=seed)
    order = list(range(n))
    p.rng.shuffle(order)
    for idx in order:
        x = -20 + idx * (2160 / max(n - 1, 1)) + (p.rng.random() - 0.5) * 50
        yj = (p.rng.random() - 0.5) * 60
        s = scale * (0.9 + 0.2 * p.rng.random())
        p.reseed(seed * 7 + idx)
        coat = (COAT, COAT_D, WOOD, hexrgb("#2b3350"), VIOLET, hexrgb("#3a3f55"))[idx % 6]
        sh = [(x - 130 * s, 50), (x - 118 * s, -50 + yj), (x - 50 * s, -96 * s + yj), (x + 50 * s, -96 * s + yj),
              (x + 118 * s, -50 + yj), (x + 130 * s, 50)]
        p.shape(sh, coat, w=4.5)
        if idx % 4 == 0:
            p.dash_row([(x - 90 * s, -30 + yj), (x + 90 * s, -30 + yj)], spacing=10, length=6, w=1.8, color=BLUE_L, angle=1.3)
        else:
            p.dots([(x - 90 * s, -40 + yj), (x + 90 * s, -40 + yj), (x + 100 * s, 30), (x - 100 * s, 30)], n=8, r=(1.5, 2.6),
                   color=PALE, alpha=170)
        hy = -150 * s + yj
        p.shape(ellipse(x, hy, 62 * s, 72 * s, 16), (HAIR, hexrgb("#5c4034"), INK, hexrgb("#8a6a52"))[idx % 4], w=4.5)
        p.shape(ellipse(x - 64 * s, hy + 6, 14 * s, 22 * s, 8), SKIN_D, w=3)
        p.shape(ellipse(x + 64 * s, hy + 6, 14 * s, 22 * s, 8), SKIN_D, w=3)
        p.ink([(x - 30 * s, hy + 62 * s), (x, hy + 74 * s), (x + 30 * s, hy + 62 * s)], w=3, color=FINE, alpha=170)
        kind = idx % 5
        if kind == 0:                                                         # top hat
            p.shape([(x - 44 * s, hy - 10 * s), (x + 44 * s, hy - 10 * s), (x + 40 * s, hy - 130 * s), (x - 40 * s, hy - 130 * s)], COAT_D, w=4.5)
            p.shape(ellipse(x, hy - 8 * s, 78 * s, 14 * s, 14), COAT, w=4)
            p.fill([(x - 42 * s, hy - 30 * s), (x + 42 * s, hy - 30 * s), (x + 42 * s, hy - 48 * s), (x - 42 * s, hy - 48 * s)], LIGHT, jitter=0.3)
        elif kind == 1:                                                       # bowler
            p.shape([(x - 56 * s, hy - 6 * s), (x - 50 * s, hy - 64 * s), (x, hy - 88 * s), (x + 50 * s, hy - 64 * s), (x + 56 * s, hy - 6 * s)], COAT, w=4.5)
            p.shape(ellipse(x, hy - 4 * s, 76 * s, 12 * s, 14), COAT_D, w=4)
        elif kind == 2:                                                       # boater
            p.shape([(x - 52 * s, hy - 14 * s), (x + 52 * s, hy - 14 * s), (x + 50 * s, hy - 72 * s), (x - 50 * s, hy - 72 * s)], hexrgb("#d9cfa8"), w=4.5)
            p.shape(ellipse(x, hy - 12 * s, 84 * s, 14 * s, 14), hexrgb("#c9bf94"), w=4)
            p.fill([(x - 52 * s, hy - 30 * s), (x + 52 * s, hy - 30 * s), (x + 52 * s, hy - 44 * s), (x - 52 * s, hy - 44 * s)], BLUE, jitter=0.3)
        elif kind == 3:                                                       # lady's feathered hat
            p.shape(ellipse(x, hy - 22 * s, 118 * s, 30 * s, 18), COAT, w=4.5)
            p.shape([(x - 56 * s, hy - 26 * s), (x - 40 * s, hy - 90 * s), (x + 40 * s, hy - 90 * s), (x + 56 * s, hy - 26 * s)], COAT_D, w=4.5)
            p.shape(tube([(x + 20 * s, hy - 86 * s), (x + 70 * s, hy - 150 * s), (x + 96 * s, hy - 190 * s)], [20, 34, 8]), LIGHT if idx % 2 else PALE, w=3)
        else:                                                                 # bare head, hair bun
            p.shape(ellipse(x, hy - 66 * s, 30 * s, 28 * s, 12), HAIR, w=3.5)
    return p.done()


def calendar(n, seed=1201):
    """Four boxes, one for each day; n of them crossed off."""
    p = Part(1000, 360, 500, 180, seed=seed)
    p.shape([(-460, -150), (460, -150), (460, 150), (-460, 150)], PALE, w=6)
    p.fill([(-460, -150), (460, -150), (460, -90), (-460, -90)], LIGHT, jitter=0.3)
    for k in range(4):
        x0 = -420 + k * 220
        p.reseed(seed + k)
        p.shape([(x0, -60), (x0 + 190, -60), (x0 + 190, 120), (x0, 120)], brand.STEEL_L, w=4)
        if k < n:
            p.ink([(x0 + 24, -36), (x0 + 166, 98)], w=14, color=BLUE, taper=(0.1, 0.1))
            p.ink([(x0 + 166, -36), (x0 + 24, 98)], w=14, color=BLUE, taper=(0.1, 0.1))
    p.sparkle(-430, -130, 14)
    return p.done()


def counter(seed=1301):
    """Shop counter with perfume bottles, hat boxes and a till on top. Pivot top-left of the board."""
    p = Part(1500, 900, 250, 360)
    box = [(-240, 60), (1240, 60), (1240, 520), (-240, 520)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 540), (420, 540)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 520, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=22, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#ffd27a"), w=5)
    p.reseed(seed + 20)
    # perfume bottles
    for k, x in enumerate((-100, 0, 100, 200)):
        h = 130 + (k % 2) * 40
        p.shape([(x - 30, 30 - h), (x + 30, 30 - h), (x + 40, 30), (x - 40, 30)], (LIGHT, PALE, BLUE, LIGHT)[k], w=4)
        p.shape([(x - 12, 30 - h - 36), (x + 12, 30 - h - 36), (x + 12, 30 - h), (x - 12, 30 - h)], hexrgb("#ffd27a"), w=3.5)
        p.sparkle(x - 14, 30 - h + 20, 10)
    # hat boxes, striped
    for k, (x, y) in enumerate(((520, 30), (520, -110), (760, 30))):
        p.shape([(x - 110, y - 130), (x + 110, y - 130), (x + 110, y), (x - 110, y)], PALE if k != 1 else LIGHT, w=5)
        p.shape(ellipse(x, y - 130, 110, 20, 18), PALE_D, w=4)
        for sx in range(-90, 100, 40):
            p.ink([(x + sx, y - 126), (x + sx, y - 6)], w=3, color=BLUE, alpha=200)
    # the till
    p.shape([(960, -130), (1160, -130), (1180, 30), (940, 30)], hexrgb("#c58f55"), w=5)
    p.shape([(980, -220), (1140, -220), (1150, -130), (970, -130)], PALE_D, w=4)
    for r in range(3):
        for c in range(4):
            p.shape(ellipse(990 + c * 44, -86 + r * 40, 14, 14, 8), PALE, w=2.5)
    p.sparkle(1010, -200, 14)
    return p.done()


def door_close(seed=1401):
    """Prop insert: the big double doors swinging open, light spilling out."""
    p = Part(1100, 1300, 550, 100, seed=seed)
    p.shape([(-480, -60), (480, -60), (480, 1180), (-480, 1180)], COAT_D, w=7)
    p.fill([(-420, 0), (420, 0), (420, 1180), (-420, 1180)], LIGHT, jitter=0.3, alpha=210)
    p.fill([(-420, 0), (80, 0), (-150, 1180), (-420, 1180)], PALE, jitter=0.3, alpha=90)
    for sgn in (-1, 1):
        d = [(sgn * 420, 0), (sgn * 140, 40), (sgn * 140, 1100), (sgn * 420, 1180)]
        p.shape(d, hexrgb("#2b3350"), w=6)
        p.fill([(sgn * 380, 120), (sgn * 180, 130), (sgn * 180, 640), (sgn * 380, 680)], LIGHT, jitter=0.3, alpha=150)
        p.shape(ellipse(sgn * 170, 700, 14, 40, 10), hexrgb("#ffd27a"), w=3.5)
    p.sparkle(-300, 220, 26)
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


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "s_heads": {e: selfridge_head(e) for e in ("neutral", "blink", "talk", "smug", "shock")},
        "s_body": selfridge_body(),
        "w_heads": {e: woman_head(e) for e in ("neutral", "blink", "shock", "joy")},
        "w_body": woman_body(),
        "p_heads": {e: pilot_head(e) for e in ("neutral", "blink", "grin", "talk")},
        "p_body": pilot_body(),
        "s_arm": arm(COAT, COAT_D, reach=170), "p_arm": arm(LEATHER, LEATHER_D, reach=170, seed=551),
        "sky": sky_layer(), "sback": street_back(), "front": store_front(), "pave": pavement(),
        "shop": shop_back(), "floor": shop_floor(), "dais": dais(),
        "sea": sea_back(), "cliffs": cliffs(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "plane": plane(), "prop": propeller(), "tophat": top_hat(), "boater": boater(),
        "crowd_f": crowd(21, 12, 1.15), "crowd_m": crowd(22, 16, 0.85), "crowd_b": crowd(23, 20, 0.62),
        "cal": [calendar(n) for n in range(5)], "counter": counter(), "door": door_close(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["shop_b"] = P["shop"].blurred(7)
    P["floor_b"] = P["floor"].blurred(5)
    P["plane_b"] = P["plane"].blurred(6)
    P["front_b"], P["sback_b"] = P["front"].blurred(6), P["sback"].blurred(5)
    P["sea_b"], P["cliffs_b"] = P["sea"].blurred(5), P["cliffs"].blurred(5)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, arm=None,
           arm_rot=0.0):
    key = {"s": ("s_body", "s_heads", "s_arm"), "w": ("w_body", "w_heads", None), "p": ("p_body", "p_heads", "p_arm")}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + (1 if who == "s" else 2))
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + (0.7 if who == "w" else 0)) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[key[0]], bm), Draw(P[key[1]][expr], hm)]
    if arm and key[2]:
        out.append(Draw(P[key[2]], bm @ T(190, 110) @ Rot(arm_rot + 2 * math.sin(t * 2))))
    return out


def street_set(P, t, blurred=False):
    return [Draw(P["sky"], T(0, 0), depth=0.3),
            Draw(P["sback_b"] if blurred else P["sback"], T(0, 520), depth=0.5),
            Draw(P["front_b"] if blurred else P["front"], T(0, 520), depth=0.75),
            Draw(P["pool_light"], T(540, 1150), depth=0.7, alpha=0.30 + 0.04 * math.sin(t * 1.3)),
            Draw(P["pave"], T(0, 1380), depth=0.9)]


def shop_set(P, t, blurred=False, with_plane=False, plane_at=(540, 980), plane_scale=0.7):
    items = [Draw(P["shop_b"] if blurred else P["shop"], T(0, 0), depth=0.6),
             Draw(P["pool_light"], T(540, 300), depth=0.62, alpha=0.20 + 0.03 * math.sin(t * 2.2)),
             Draw(P["floor_b"] if blurred else P["floor"], T(0, 1100), depth=0.8)]
    if with_plane:
        pl = P["plane_b"] if blurred else P["plane"]
        wob = 2 * math.sin(t * 1.7)
        items += [Draw(P["dais"], T(plane_at[0], plane_at[1] + 250 * plane_scale + 60), depth=0.9),
                  Draw(pl, T(*plane_at) @ Rot(wob) @ S(plane_scale), depth=0.92)]
        if not blurred:
            items.append(Draw(P["prop"], T(plane_at[0] + 440 * plane_scale, plane_at[1] + 12 * plane_scale) @ Rot(t * 1500) @ S(plane_scale * 0.9),
                              depth=0.93, alpha=0.8))
    return items


def sea_set(P, t, blurred=False, cliffs=False):
    items = [Draw(P["sky"], T(0, 0), depth=0.3),
             Draw(P["pool_light"], T(540, 700), depth=0.4, alpha=0.18),
             Draw(P["sea_b"] if blurred else P["sea"], T(0, 900), depth=0.7)]
    if cliffs:
        items.append(Draw(P["cliffs_b"] if blurred else P["cliffs"], T(620, 560), depth=0.8))
    return items


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def flying_plane(P, t, x, y, scale, bank=0.0, blur=False):
    pl = P["plane_b"] if blur else P["plane"]
    return [Draw(pl, T(x, y) @ Rot(bank + 2 * math.sin(t * 2.3)) @ S(scale), depth=1.0),
            Draw(P["prop"], T(x + 440 * scale, y + 12 * scale) @ Rot(t * 1500) @ S(scale * 0.9), depth=1.0, alpha=0.8)]


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location), times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 8 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def shots(P):
    def crowd_layers(t, k, base=1500, press=0.0, front=True):
        sway = math.sin(t * 2.2)
        items = [Draw(P["crowd_b"], T(-100 + 4 * sway, base - 190), depth=0.88),
                 Draw(P["crowd_m"], T(-100 - 5 * sway, base - 90), depth=0.96)]
        if front:
            items.append(Draw(P["crowd_f"], T(-100 + 7 * math.sin(t * 2.7 + 1) - 40 * press, base + 70), depth=1.1))
        return items

    def hats(t, k, n=4):
        items = []
        for i in range(n):
            d = max(0, k * 2.4 - i * 0.35)
            if d <= 0 or d > 1.5:
                continue
            x = 220 + i * 210 + 30 * d
            y = 1250 - 700 * d + 700 * d * d
            items.append(Draw(P["tophat"] if i % 2 == 0 else P["boater"], T(x, y) @ Rot(d * 380 * (1 if i % 2 else -1)) @ S(0.8), depth=1.15))
        return items

    def s_hook(t, k):                                   # frame 0: the plane fills the shop, crowd pressed round it
        return shop_set(P, t, with_plane=True, plane_at=(560, 960), plane_scale=0.7) + crowd_layers(t, k, base=1540) + hats(t, k)

    def s_crowd(t, k):
        return shop_set(P, t, blurred=True, with_plane=True, plane_at=(520, 760), plane_scale=0.8) + crowd_layers(t, k, base=1560, press=k) + hats(t, k, 5)

    def s_woman_shock(t, k):
        return shop_set(P, t, blurred=True, with_plane=True, plane_at=(540, 560), plane_scale=0.9) + figure(
            P, "w", t, "shock" if k > 0.18 else "neutral", at=(560, 840), blinkable=False, pop=pulse(max(0, k - 0.18) * 2.5, 0.08),
            chin=5 if k > 0.18 else 0)

    def s_street_wide(t, k):
        return street_set(P, t)

    def s_selfridge_close(t, k):
        expr = "talk" if talking(t, 1) and k > 0.4 else "smug"
        return street_set(P, t, blurred=True) + figure(P, "s", t, expr, at=(540, 800), tilt=2 * math.sin(k * 3), pop=pulse(k * 2, 0.04))

    def s_door_insert(t, k):
        sw = ease(min(1, k * 1.6))
        return street_set(P, t, blurred=True) + [Draw(P["door"], T(540, 760) @ S(1.0 + 0.1 * k) @ Rot(-1 + 2 * sw))]

    def s_crowd_door(t, k):
        items = street_set(P, t)
        for i in range(8):                                                   # people stream into the doors
            d = (k * 1.6 + i * 0.125) % 1.0
            items.append(Draw(P["tophat"] if i % 2 else P["boater"], T(80 + d * 480 + (i % 3) * 20, 1270 - 40 * math.sin(d * 3.14 * 2)) @
                              Rot(8 * math.sin(d * 12 + i)) @ S(0.55 + 0.1 * (i % 2)), depth=1.0, alpha=min(1, d * 6)))
        items += crowd_layers(t, k, base=1700, press=k, front=False)
        return items

    def s_sea_wide(t, k):
        return sea_set(P, t) + flying_plane(P, t, -200 + 1000 * ease(k), 760 - 80 * k, 0.5, bank=-4)

    def s_pilot_close(t, k):
        expr = "grin" if k > 0.4 else "neutral"
        return sea_set(P, t, blurred=True) + figure(P, "p", t, expr, at=(540, 800), tilt=3 * math.sin(k * 4), lean=1.5 * math.sin(t * 5),
                                                    pop=pulse(k * 2.4, 0.05))

    def s_cliffs(t, k):
        return sea_set(P, t, cliffs=True) + flying_plane(P, t, 140 + 520 * ease(k), 960 + 120 * ease(k), 0.6 - 0.1 * k, bank=5 * k)

    def s_handshake(t, k):
        a = spring(max(0, k - 0.3) * 2.5)
        items = shop_set(P, t, with_plane=False) + figure(P, "s", t, "smug", at=(250, 880), blinkable=False)
        items += figure(P, "p", t, "grin" if k > 0.35 else "neutral", at=(840, 900), flip=True, blinkable=False)
        items += [Draw(P["s_arm"], T(250 + 190, 880 + 110) @ Rot(-22 + 22 * a) @ S(0.55 + 0.45 * a)),
                  Draw(P["p_arm"], T(840 - 190, 900 + 110) @ S(-1, 1) @ Rot(-22 + 22 * a) @ S(0.55 + 0.45 * a))]
        if a > 0.8:
            items.append(Draw(P["pool_light"], T(540, 1010), depth=1.05, alpha=0.16))
        return items

    def s_plane_in(t, k):
        roll = 1 - ease(min(1, k * 1.15))
        return shop_set(P, t, with_plane=True, plane_at=(540 - 700 * roll, 940), plane_scale=0.78) + [
            Draw(P["counter"], T(-40, 1340), depth=1.1)]

    def s_calendar(t, k):
        n = min(4, int(k * 5))
        return shop_set(P, t, blurred=True, with_plane=True, plane_at=(540, 500), plane_scale=0.6) + [
            Draw(P["cal"][n], T(540, 1000) @ Rot(-2 + 2 * math.sin(t * 1.6)) @ S(1.0 + 0.04 * pulse(k * 5 % 1, 1.0, decay=10)))]

    def s_crowd_door2(t, k):
        items = street_set(P, t)
        for i in range(8):
            d = (k * 1.3 + i * 0.125) % 1.0
            items.append(Draw(P["tophat"] if i % 2 else P["boater"], T(80 + d * 480 + (i % 3) * 30, 1250 - 40 * math.sin(d * 3.14 * 2)) @
                              Rot(8 * math.sin(d * 12 + i)) @ S(0.5 + 0.1 * (i % 2)), depth=1.0, alpha=min(1, d * 6)))
        items += crowd_layers(t, k, base=1700, press=k, front=False)
        return items

    def s_woman_joy(t, k):
        return shop_set(P, t, blurred=True, with_plane=True, plane_at=(480, 560), plane_scale=0.9) + figure(
            P, "w", t, "joy", at=(560, 840), blinkable=False, pop=pulse(k * 2.2, 0.06), tilt=-3 + 6 * k)

    def s_through(t, k):
        return shop_set(P, t, with_plane=True, plane_at=(540, 930), plane_scale=0.75) + crowd_layers(t, k, base=1560, press=-k * 0.3) + [
            Draw(P["counter"], T(-100, 1620), depth=1.2)]

    def s_self_proud(t, k):
        expr = "talk" if talking(t, 6) and k < 0.7 else "smug"
        return shop_set(P, t, blurred=True, with_plane=True, plane_at=(760, 620), plane_scale=0.7) + figure(
            P, "s", t, expr, at=(440, 820), tilt=2 + 3 * k, pop=pulse(k * 2, 0.04))

    def s_counter(t, k):
        return shop_set(P, t, blurred=True) + [Draw(P["counter"], T(150, 1160) @ S(1.15 + 0.1 * k), depth=1.0)] + figure(
            P, "w", t, "neutral" if k < 0.5 else "joy", at=(780, 940), blinkable=True)

    def s_street_look(t, k):
        return street_set(P, t) + [Draw(P["crowd_m"], T(-100, 1560), depth=1.05),
                                   Draw(P["crowd_f"], T(-100 + 10 * math.sin(t * 2), 1730), depth=1.15)]

    def s_stage_self(t, k):
        expr = "talk" if talking(t, 7) and k < 0.8 else "smug"
        return stage_set(P, t) + figure(P, "s", t, expr, at=(540, 840), tilt=2) + [Draw(P["plinth"], T(540, 1260))]

    def s_stage_plane(t, k):
        pl = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["plane"], T(540, 900 + (1 - pl) * 900) @ Rot(-3 + 3 * math.sin(t * 1.5)) @ S(0.7)),
                                  Draw(P["prop"], T(540 + 440 * 0.7, 900 + (1 - pl) * 900 + 8) @ Rot(t * 1500) @ S(0.62), alpha=0.8),
                                  Draw(P["plinth"], T(540, 1330))]

    def s_stage_close(t, k):
        return stage_set(P, t) + figure(P, "s", t, "smug", at=(540, 840), tilt=3 * spring(k * 2), chin=-4 * spring(k * 2),
                                        pop=pulse(k * 3, 0.03)) + [Draw(P["plinth"], T(540, 1260))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    close = (540, 500, 1.55, -1.0)
    return [
        (0.0, 2.4, s_hook, (540, 1000, 0.92, 0), (540, 980, 1.04, 0), "shop"),
        (2.4, 4.0, s_crowd, (560, 1180, 1.25, -1), (520, 1180, 1.4, 1), "shop"),
        (4.0, L[1][0], s_woman_shock, (540, 500, 1.3, -1), (540, 500, 1.4, 1), "shop"),
        (L[1][0], 8.7, s_street_wide, (540, 1000, 0.92, 0), (540, 960, 1.0, 0), "street"),
        (8.7, 11.2, s_selfridge_close, close, (540, 500, 1.7, 1), "street"),
        (11.2, 13.0, s_door_insert, (540, 880, 1.15, 0), (540, 880, 1.3, 1), "street"),
        (13.0, L[2][0], s_crowd_door, (540, 1100, 1.0, 0), (540, 1080, 1.15, 0), "street"),
        (L[2][0], 19.4, s_sea_wide, (440, 900, 1.0, 0), (640, 880, 1.1, 0), "sea"),
        (19.4, 21.8, s_pilot_close, close, (540, 500, 1.7, 1), "sea"),
        (21.8, L[3][0], s_cliffs, (540, 960, 1.0, 0), (580, 980, 1.12, 0), "sea"),
        (L[3][0], 26.9, s_handshake, (560, 1000, 1.0, 0), (560, 980, 1.2, 0), "shop"),
        (26.9, L[4][0], s_plane_in, (540, 1000, 0.95, 0), (540, 960, 1.05, 0), "shop"),
        (L[4][0], 31.7, s_calendar, (540, 960, 1.0, 0), (540, 960, 1.15, 0), "shop"),
        (31.7, L[5][0], s_crowd_door2, (540, 1100, 1.0, 0), (540, 1080, 1.15, 0), "street"),
        (L[5][0], 35.3, s_woman_joy, (540, 500, 1.3, 1), (540, 500, 1.4, -1), "shop"),
        (35.3, L[6][0], s_through, (540, 1180, 1.1, 0), (540, 1100, 1.25, -1), "shop"),
        (L[6][0], 41.2, s_self_proud, (460, 500, 1.45, -1), (480, 500, 1.6, 1), "shop"),
        (41.2, 43.0, s_counter, (560, 1000, 1.0, 0), (560, 990, 1.1, 1), "shop"),
        (43.0, L[7][0], s_street_look, (540, 1300, 1.0, 0), (540, 1250, 1.12, 0), "street"),
        (L[7][0], 48.4, s_stage_self, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (48.4, 49.9, s_stage_plane, (540, 960, 1.0, -1), (540, 940, 1.2, 1), "stage"),
        (49.9, 50.5, s_stage_close, close, (540, 500, 1.7, 1), "stage"),
        (50.5, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


# ══ captions from the voice ═══════════════════════════════════════════════════════════════════

KEY = {"aeroplane.", "1909.", "ninety", "plane", "deal", "four", "missed.", "hundred", "first"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 8]                       # the CTA card carries the last line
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
