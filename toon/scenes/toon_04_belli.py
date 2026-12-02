"""toon-04-belli: "The lawyer who fired a cannon every time he won" (~54 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-04-belli/story.md. Sources: sources/toon-04-belli.md.
Voice: reels/toon-04-belli/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Belli, the gripman, a juror, onlookers) and new sets (the roof, the street, the office, the court, the stage).
Light colour: saffron.

Usage (from toon-render/toon):  python -P scenes/toon_04_belli.py [stills|video]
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402
import kit  # noqa: E402
import sfx  # noqa: E402
from cta import CTACard  # noqa: E402
from kit import Part, catmull, ellipse, hexrgb, normals  # noqa: E402
from render import FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose, ease, pulse, spring  # noqa: E402

kit.set_ink(brand.INK, brand.FINE)
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-04-belli"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
STEEL, STEEL_L, STEEL_D = brand.STEEL, brand.STEEL_L, brand.STEEL_D
LIGHT = brand.LIGHTS["saffron"]                                   # this story's one light colour
LIGHT_D = hexrgb("#b8822a")
LILAC = hexrgb("#dcd8ee")
VIOLET = hexrgb("#23307e")
WALL, WALL_D = hexrgb("#1a1e2e"), hexrgb("#11141f")
SKY = hexrgb("#10142a")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
MOUTH = hexrgb("#d9576a")
SILVER, SILVER_D = hexrgb("#d6d9e6"), hexrgb("#8f95b3")
# skins: (light, shade, highlight)
SK_BELLI = (hexrgb("#ec9479"), hexrgb("#9a5470"), hexrgb("#f4a98c"))
SK_GRIP = (hexrgb("#d9a384"), hexrgb("#7f4d68"), hexrgb("#e8b9a0"))
SK_JUROR = (hexrgb("#e9b49a"), hexrgb("#8e5370"), hexrgb("#f3c6af"))


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube(center, widths):
    """Polygon around a centreline with a width per point (sleeves, limbs, barrels)."""
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def fingers(p, x0, y0, n, length, thick, sk, angle=0.0, spread=0.0, lit=True):
    """Padded fingers with knuckle creases and a short dark nail that stops at the tip."""
    tone, tone_d = (sk[0], sk[1]) if lit else (sk[1], hexrgb("#6d3a5c"))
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
# Belli: huge square jaw, a silver wave of hair swept up and back, wolfish brows, a wide showman's grin.
# Gripman: long drooping moustache, flat cap, one arm in a sling.  Juror: bald dome, round spectacles, big ears.

CFG = {
    "belli": dict(sk=SK_BELLI, fw=168, jw=120, hair="wave", hair_col=SILVER, hair_d=SILVER_D, nose=(70, 30), brow=1.5,
                  stache=None, glasses=False, ears=34, seed=611),
    "grip": dict(sk=SK_GRIP, fw=140, jw=84, hair="cap", hair_col=hexrgb("#27337a"), hair_d=hexrgb("#1a2354"),
                 nose=(52, 26), brow=1.1, stache="droop", glasses=False, ears=26, seed=641),
    "juror": dict(sk=SK_JUROR, fw=158, jw=104, hair="bald", hair_col=SILVER_D, hair_d=SILVER_D, nose=(40, 36), brow=0.8,
                  stache=None, glasses=True, ears=44, seed=671),
}


def head(who: str, expr: str):
    """expr: neutral | blink | talk | smug | shock | sad"""
    c = CFG[who]
    sk, sk_d, sk_l = c["sk"]
    fw, jw, seed = c["fw"], c["jw"], c["seed"]
    p = Part(700, 860, 350, 740, seed=seed, pivot=(0, -20))
    jaw = {"talk": 0.7, "shock": 1.25, "smug": 0.15, "sad": 0.0}.get(expr, 0.0)
    face = [(-fw * 0.78, -380), (-fw, -300), (-fw * 1.03, -200), (-fw * 0.92, -110), (-jw, -42), (-jw * 0.45, -8 + jaw * 20),
            (0, 4 + jaw * 34), (jw * 0.45, -8 + jaw * 20), (jw, -42), (fw * 0.92, -110), (fw * 1.03, -200), (fw, -300),
            (fw * 0.78, -380), (0, -408)]
    for sx in (-1, 1):                                                   # ears
        p.reseed(seed + sx)
        p.shape(ellipse(sx * (fw + 8), -230, c["ears"] * 0.8, c["ears"] * 1.5, 14), sk if sx < 0 else sk_d, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, sk, jitter=0)
    p.fill([(40, -440), (240, -440), (240, 60), (-20, 60), (30, -260)], sk_d, clip="face", jitter=1.2)
    p.fill([(-fw * 0.9, -330), (-fw * 0.4, -360), (-fw * 0.3, -280), (-fw * 0.8, -240)], sk_l, clip="face", jitter=0.8)
    # hair
    p.reseed(seed + 4)
    hc, hd = c["hair_col"], c["hair_d"]
    if c["hair"] == "wave":                                              # swept-up silver wave, side tufts
        wave = [(-fw * 0.98, -300), (-fw * 1.12, -400), (-fw * 0.95, -470), (-fw * 0.5, -510), (-fw * 0.1, -545), (fw * 0.4, -565),
                (fw * 0.9, -520), (fw * 1.12, -440), (fw * 1.06, -350), (fw * 0.9, -330), (fw * 0.5, -430), (fw * 0.1, -440),
                (-fw * 0.4, -420), (-fw * 0.75, -370)]
        p.shape(wave, hc, w=5)
        p.fill([(0, -530), (fw * 1.1, -530), (fw * 1.1, -320), (fw * 0.5, -430)], hd, jitter=1.0, alpha=200)
        for k in range(6):                                               # strands swept up and back
            x0 = -fw * 0.7 + k * fw * 0.26
            p.ink([(x0, -420 - k * 4), (x0 + 30, -470 - k * 8), (x0 + 90, -520 - k * 6)], w=3.4, color=FINE, taper=(0.3, 0.5))
        p.ink([(-fw * 0.3, -430), (-fw * 0.05, -490), (fw * 0.05, -545)], w=4.5)                   # the side part
        p.sparkle(fw * 0.35, -540, 14)
    elif c["hair"] == "cap":                                             # flat cap, brim over the brow
        cap = [(-fw * 1.05, -330), (-fw * 0.9, -440), (-fw * 0.2, -500), (fw * 0.7, -470), (fw * 1.08, -380), (fw * 1.0, -318),
               (-fw * 0.2, -340)]
        p.shape(cap, hc, w=5)
        p.fill([(0, -500), (fw * 1.1, -480), (fw * 1.1, -310), (fw * 0.2, -350)], hd, jitter=0.8, alpha=230)
        p.shape([(fw * 0.1, -340), (fw * 1.18, -336), (fw * 1.05, -306), (fw * 0.1, -318)], hd, w=4)
        p.dash_row([(-fw * 0.8, -440), (0, -478), (fw * 0.8, -450)], spacing=11, length=6, w=2, color=BLUE_L, angle=1.2)
        p.fill(ellipse(0, -498, 10, 9, 8), BLUE, jitter=0)
        p.shape([(-fw * 1.0, -280), (-fw * 0.92, -240), (-fw * 1.06, -230)], hexrgb("#5c5a72"), w=3)    # grey side hair
    elif c["hair"] == "bald":                                            # a few strands over a bald dome
        for y in (-390, -368):
            p.ink([(-fw * 0.5, y + 6), (0, y - 16), (fw * 0.5, y + 4)], w=3, color=FINE, alpha=170)
        for sx in (-1, 1):
            p.fill([(sx * fw * 0.98, -330), (sx * fw * 1.1, -290), (sx * fw * 1.06, -230), (sx * fw * 0.98, -260)], hc, jitter=1.2)
        p.fill(ellipse(-fw * 0.3, -372, 36, 14, 12, rot=-0.3), sk_l, jitter=0.6)
        p.sparkle(-fw * 0.3, -376, 12)
    # brows (thick, caricature)
    bt = c["brow"]
    eyes_y = -250
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * fw * 0.4, eyes_y
        p.ink([(cx - sx * 36, cy + 28), (cx, cy + 36), (cx + sx * 36, cy + 28)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 32, cy), (cx, cy + 10), (cx + 32, cy)], w=7)
        else:
            rx, ry = (34, 30) if expr == "shock" else (30, 17 if expr != "smug" else 12)
            p.shape(ellipse(cx, cy, rx, ry, 16), LILAC, w=3)
            pr = 4 if expr == "shock" else 7.5
            off = {"smug": 8, "sad": 0}.get(expr, 0) * sx
            p.fill(ellipse(cx + off, cy + (6 if expr == "sad" else 1), pr, pr, 10), INK, jitter=0)
            p.sparkle(cx + off - 3, cy - 3, 4, color=PALE)
            lid = [(cx - rx - 6, cy - ry - 22), (cx + rx + 6, cy - ry - 22), (cx + rx + 6, cy - ry + (9 if expr == "smug" else 4)),
                   (cx - rx - 6, cy - ry + (9 if expr == "smug" else 4))]
            if expr != "shock":
                p.fill(lid, sk if sx < 0 else sk_d, jitter=0.4)
            p.ink([(cx - rx - 5, cy - ry + 5), (cx, cy - ry + 10), (cx + rx + 5, cy - ry + 4)], w=7)
        lift = {"shock": -30, "sad": -6, "smug": 4}.get(expr, 0)
        slant = {"sad": -sx * 26, "smug": (-14 if sx > 0 else 4)}.get(expr, 0)
        p.ink([(cx - sx * 42, cy - 52 + lift + (slant if sx < 0 else 0)), (cx, cy - 66 + lift),
               (cx + sx * 44, cy - 56 + lift + (slant if sx > 0 else 0) * (-1 if expr == "sad" else 1))], w=10 * bt, taper=(0.15, 0.5))
        if c["glasses"]:
            p.ink(ellipse(cx, cy, 48, 44, 20) + [ellipse(cx, cy, 48, 44, 20)[0]], w=4.5, color=INK)
            p.sparkle(cx - 26, cy - 28, 9)
    if c["glasses"]:
        p.ink([(-fw * 0.4 + 46, eyes_y - 4), (0, eyes_y - 14), (fw * 0.4 - 46, eyes_y - 4)], w=4)
    # nose: big, lumpy, lit on one side
    p.reseed(seed + 20)
    nl, ns = c["nose"]
    nose = [(-16, -250), (16, -250), (ns + 6, -170 - nl * 0.2), (ns + 20, -150), (ns, -120 + 0), (0, -112), (-ns, -122), (-ns + 6, -158)]
    nose = [(x, y) for x, y in nose]
    p.mask("nose", nose)
    p.fill(nose, sk, jitter=0)
    p.fill([(10, -260), (ns + 40, -260), (ns + 40, -100), (6, -112)], sk_d, clip="nose", jitter=0.5)
    p.ink([(-ns + 6, -158), (-ns, -122), (0, -112), (ns, -120), (ns + 18, -152)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * ns * 0.45, -122, 7, 4.5, 8), INK, jitter=0)
    # mouth
    p.reseed(seed + 30)
    dy = jaw * 34
    my = -62
    if expr in ("talk", "shock"):
        mw = {"talk": 62, "shock": 46}[expr]
        mouth = [(-mw, my), (0, my + 8), (mw, my), (mw * 0.75, my + 36 + dy * 0.6), (0, my + 48 + dy), (-mw * 0.75, my + 36 + dy * 0.6)]
        p.mask("mouth", mouth, jitter=0.3)
        p.fill(mouth, FINE, jitter=0)
        p.fill(ellipse(0, my + 40 + dy, mw * 0.6, 16 + dy * 0.3, 12), MOUTH, clip="mouth", jitter=0)
        for x in np.linspace(-mw * 0.8, mw * 0.8, 6)[:-1]:               # upper teeth, one by one
            p.fill([(x + 2, my - 2), (x + mw * 0.3, my - 2), (x + mw * 0.3, my + 18), (x + 2, my + 18)], PALE, clip="mouth", jitter=0.2)
        p.ink(mouth + [mouth[0]], w=5, taper=(0.1, 0.1))
    elif expr == "smug":                                                 # the showman's grin, teeth showing
        grin = [(-92, my - 16), (-40, my + 14), (40, my + 14), (96, my - 24), (70, my + 34), (0, my + 44), (-66, my + 32)]
        p.mask("mouth", grin, jitter=0.3)
        p.fill(grin, FINE, jitter=0)
        for x in np.linspace(-72, 72, 8)[:-1]:
            p.fill([(x + 2, my - 6), (x + 21, my - 4), (x + 21, my + 22), (x + 2, my + 22)], PALE, clip="mouth", jitter=0.2)
        p.ink(grin + [grin[0]], w=5, taper=(0.1, 0.1))
        p.ink([(96, my - 24), (112, my - 44)], w=3.5)
    elif expr == "sad":
        p.ink([(-52, my + 20), (0, my - 6), (54, my + 22)], w=5.5)
    else:
        p.ink([(-56, my + 4), (0, my + 12), (58, my + 2)], w=5.5)
    p.ink([(-58, -20 + dy), (0, -6 + dy), (58, -22 + dy)], w=3.5, color=FINE)      # chin crease
    if c["stache"] == "droop":                                          # long drooping moustache
        st = [(0, -100), (-60, -112), (-120, -92), (-150, -20), (-130, -40), (-86, -76), (-30, -78), (0, -86),
              (30, -78), (86, -76), (130, -40), (150, -20), (120, -92), (60, -112)]
        p.fill(st, INK, jitter=1.6)
        for k in range(5):
            x = 14 + k * 20
            p.ink([(x, -84), (x + 5, -72)], w=2.4, color=BLUE_L, alpha=160)
            p.ink([(-x, -84), (-x - 5, -72)], w=2.4, color=BLUE_L, alpha=160)
    p.reseed(seed + 50)
    p.ticks(ellipse(-fw * 0.6, -120, 44, 40, 12), n=12, length=(3, 6), w=1.7, color=FINE, alpha=140)       # jowl ticks
    if who == "belli":
        p.ink([(-fw * 0.62, -170), (-fw * 0.55, -110), (-fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)      # jowl folds
        p.ink([(fw * 0.62, -170), (fw * 0.55, -110), (fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)
    p.outline(face, w=5.4, gaps=3)
    return p.done()


def body(who: str, seed=0):
    """Torso from the neck down, ending near the waist (furniture hides the rest). Pivot = neck."""
    p = Part(860, 1000, 430, 100, seed=seed or CFG[who]["seed"] + 100, pivot=(0, 0))
    sk, sk_d, _ = CFG[who]["sk"]
    p.shape([(-52, -34), (52, -34), (62, 56), (-62, 56)], sk_d, w=4)
    if who == "belli":                                                    # pinstripe jacket, wide lapels, cravat, pocket square
        coat = [(-50, 14), (-190, 64), (-290, 170), (-320, 940), (320, 940), (290, 170), (190, 64), (50, 14)]
        col, col_d = hexrgb("#243aa8"), hexrgb("#16246f")
    elif who == "grip":                                                   # wool check coat, scarf
        coat = [(-50, 14), (-170, 60), (-250, 170), (-270, 940), (270, 940), (250, 170), (170, 60), (50, 14)]
        col, col_d = hexrgb("#47517f"), hexrgb("#2d3357")
    else:                                                                 # waistcoat, bow tie
        coat = [(-50, 14), (-180, 66), (-270, 170), (-290, 940), (290, 940), (270, 170), (180, 66), (50, 14)]
        col, col_d = hexrgb("#5a4a86"), hexrgb("#392e60")
    p.mask("coat", coat)
    p.fill(coat, col, jitter=0)
    p.fill([(70, -10), (340, -10), (340, 960), (30, 960), (110, 330)], col_d, clip="coat", jitter=1.0)
    if who == "belli":
        for x in range(-300, 320, 38):                                    # pinstripes
            p.ink([(x, 120 + abs(x) * 0.25), (x * 1.04, 920)], w=2.2, color=BLUE_L, alpha=150, taper=(0.1, 0.1))
    elif who == "grip":
        for x in range(-260, 270, 54):                                    # plaid
            p.ink([(x, 90), (x, 930)], w=3, color=BLUE_L, alpha=120, taper=(0.05, 0.05))
        for y in range(190, 930, 70):
            p.ink([(-270, y), (270, y)], w=3, color=BLUE_L, alpha=120, taper=(0.05, 0.05))
    p.outline(coat, w=5.4, gaps=3)
    # shirt V
    vee = [(-54, 14), (54, 14), (84, 320), (0, 440), (-84, 320)]
    p.shape(vee, PALE, w=4.5)
    if who == "belli":
        p.shape([(-110, 90), (0, 70), (110, 90), (60, 330), (0, 270), (-60, 330)], LIGHT, w=4.5)       # flamboyant saffron cravat
        p.dash_row([(-80, 130), (0, 120), (80, 130)], spacing=10, length=5, w=2, color=BLUE_D, angle=1.4)
        p.shape([(150, 300), (240, 290), (232, 350), (160, 360)], LIGHT, w=3.5)                         # pocket square
        p.sparkle(190, 310, 10)
        for sx in (-1, 1):                                               # wide lapels
            p.shape([(sx * 54, 14), (sx * 190, 64), (sx * 220, 150), (sx * 110, 360), (sx * 84, 320)], col, w=4.5)
    elif who == "grip":
        p.shape([(-150, 60), (150, 60), (130, 170), (0, 220), (-130, 170)], LIGHT, w=4.5)               # scarf
        p.dash_row([(-120, 90), (0, 110), (120, 90)], spacing=9, length=5, w=2, color=BLUE_D, angle=1.4)
        sling = tube([(150, 140), (200, 380), (60, 560)], [60, 120, 100])                               # sling across the chest
        p.shape([(-250, 240), (-90, 640), (-30, 590), (-230, 190)], PALE, w=4.5)
        p.dash_row([(-220, 250), (-70, 600)], spacing=14, length=8, w=2, color=BLUE_D, angle=1.0)
    else:
        p.shape([(-40, 40), (0, 70), (40, 40), (40, 100), (0, 76), (-40, 100)], BLUE, w=3.5)
        p.fill(ellipse(0, 70, 14, 12, 10), BLUE_D, jitter=0)
        for y in (300, 420, 540):
            p.fill(ellipse(0, y, 12, 12, 10), PALE, jitter=0)
    return p.done()


def arm(who: str, prop: str | None = None, seed=0):
    """Lit arm reaching forward from the shoulder (pivot), holding `prop` (glass | gavel | None)."""
    seed = seed or CFG[who]["seed"] + 200
    sk = CFG[who]["sk"]
    sleeve_c = {"belli": hexrgb("#243aa8"), "grip": hexrgb("#47517f"), "juror": hexrgb("#5a4a86")}[who]
    p = Part(640, 560, 150, 150, seed=seed, pivot=(0, 0))
    p.shape(tube([(0, 0), (90, 120), (200, 170), (330, 160)], [120, 108, 94, 84]), sleeve_c, w=4.8)
    p.fill(tube([(150, 150), (330, 164)], [34, 28]), BLUE_D, jitter=0.5, alpha=200)
    p.shape([(318, 124), (372, 118), (390, 198), (328, 208)], PALE, w=4)                  # cuff
    p.shape([(366, 126), (404, 120), (414, 196), (372, 202)], sk[0], w=4)
    if prop == "glass":
        p.shape([(400, 20), (470, 20), (460, 100), (432, 130), (408, 100)], LILAC, w=3.5)            # champagne coupe
        p.fill([(410, 48), (466, 48), (458, 98), (434, 124), (412, 98)], LIGHT, jitter=0.4, alpha=210)
        p.ink([(434, 130), (434, 190)], w=4)
        p.sparkle(418, 34, 11)
    elif prop == "gavel":
        p.shape(tube([(398, 170), (470, 60)], [20, 20]), WOOD, w=3.5)
        p.shape([(430, 8), (510, 36), (484, 90), (404, 62)], LIGHT_D, w=4)
    fingers(p, 392, 118, 4, 74, 22, sk, lit=True)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def city_sky(seed=701):
    p = Part(2100, 1500, 500, 100, seed=seed)
    p.fill([(-500, -100), (1600, -100), (1600, 1400), (-500, 1400)], SKY, jitter=0, smooth=False)
    p.reseed(seed + 1)
    for _ in range(46):                                                   # stars: dots and a few sparkles
        x, y = p.rng.random() * 1900 - 400, p.rng.random() * 800
        p.fill(ellipse(x, y, 2.5, 2.5, 6), PALE, jitter=0, alpha=int(110 + 120 * p.rng.random()))
    p.shape(ellipse(1240, 330, 70, 70, 30), PALE, w=3)                      # the moon
    p.fill(ellipse(1262, 316, 24, 24, 12), PALE_D, jitter=0.3, alpha=120)
    p.fill(ellipse(1240, 330, 190, 190, 40), BLUE, jitter=0, alpha=26)
    return p.done()


def skyline(seed=711):
    """Far buildings, San Francisco hills: lit windows in the light colour."""
    p = Part(2100, 900, 500, 700, seed=seed)
    x = -480
    while x < 1580:
        w = 110 + p.rng.random() * 120
        h = 220 + p.rng.random() * 380 - 60 * math.sin(x / 300)
        b = [(x, 0), (x, -h), (x + w, -h - 20 * p.rng.random()), (x + w, 0)]
        p.shape(b, WALL if p.rng.random() < 0.5 else WALL_D, w=3.5)
        for wy in np.arange(-h + 40, -30, 56):
            for wx in np.arange(x + 22, x + w - 26, 40):
                if p.rng.random() < 0.34:
                    p.fill([(wx, wy), (wx + 18, wy), (wx + 18, wy + 26), (wx, wy + 26)], LIGHT, jitter=0.2)
        x += w + 12
    p.fill([(-500, 0), (1600, 0), (1600, 180), (-500, 180)], WALL_D, jitter=0, smooth=False)
    return p.done()


def roof_front(seed=721):
    """The Belli rooftop: parapet, brick ticks, a flagpole base and a wooden cannon platform."""
    p = Part(2100, 700, 500, 100, seed=seed)
    wall = [(-500, 300), (1600, 300), (1600, 600), (-500, 600)]
    p.mask("wall", wall, jitter=0.2)
    p.fill(wall, WALL_D, jitter=0, smooth=False)
    p.fill([(700, 280), (1600, 280), (1600, 640), (400, 640)], hexrgb("#0b0d19"), clip="wall", jitter=0.8)
    for row, y in enumerate(range(320, 600, 52)):                         # brick courses
        p.reseed(seed + row)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=3, taper=(0.02, 0.02))
        for x in range(-480 + (row % 2) * 60, 1600, 120):
            p.ink([(x, y), (x + 2, y + 52)], w=2.4, color=FINE, alpha=190)
    p.ticks([(-490, 320), (1590, 320), (1590, 590), (-490, 590)], n=60, length=(5, 12), w=1.6, color=FINE, alpha=150)
    p.shape([(-520, 270), (1620, 270), (1620, 312), (-520, 312)], STEEL_D, w=5)                       # coping stone
    p.fill([(-510, 276), (1610, 276), (1610, 290), (-510, 290)], STEEL_L, jitter=0.4)
    return p.done()


def pole(seed=731):
    p = Part(160, 1100, 80, 1050, seed=seed, pivot=(0, 0))
    p.shape([(-12, 0), (12, 0), (8, -1020), (-8, -1020)], STEEL_L, w=4)
    p.fill([(2, 0), (12, 0), (8, -1020), (2, -1020)], STEEL_D, jitter=0.4)
    p.shape(ellipse(0, -1030, 17, 17, 14), LIGHT, w=4)
    p.sparkle(-5, -1036, 10)
    p.shape([(-40, 0), (40, 0), (28, -50), (-28, -50)], STEEL_D, w=4)
    return p.done()


def flag(phase: int, seed=741):
    """A black pirate flag: skull and crossbones, with a wave in the cloth (3 phases). Pivot = pole edge, top."""
    p = Part(620, 420, 20, 40, seed=seed, pivot=(0, 0))
    amp = (10, 0, -10)[phase]
    top = [(0, 0), (150, 6 + amp), (300, -4 - amp), (450, 8 + amp), (560, 2)]
    bot = [(560, 330 + amp), (450, 336 - amp), (300, 330 + amp), (150, 338 - amp), (0, 330)]
    cloth = top + bot
    p.shape(cloth, hexrgb("#0e1032"), w=5.4)
    p.fill([(0, 0), (560, 2), (560, 330), (0, 330)], BLUE_D, jitter=0.6, alpha=0)
    cx, cy = 290, 160 + amp * 0.3
    for sx in (-1, 1):                                                    # crossbones
        p.ink([(cx - sx * 170, cy - 90), (cx + sx * 170, cy + 90)], w=26, color=PALE, taper=(0.04, 0.04))
        for e in (-1, 1):
            p.fill(ellipse(cx + sx * e * 178, cy + e * 96 * sx * -1 * -1, 20, 17, 10), PALE, jitter=0.5)
    p.shape(ellipse(cx, cy - 14, 96, 84, 22), PALE, w=4.5)                # skull
    p.shape([(cx - 52, cy + 40), (cx + 52, cy + 40), (cx + 44, cy + 110), (cx - 44, cy + 110)], PALE, w=4.5)
    p.fill(ellipse(cx - 38, cy - 18, 24, 28, 12), INK, jitter=0)
    p.fill(ellipse(cx + 38, cy - 18, 24, 28, 12), INK, jitter=0)
    p.fill([(cx - 7, cy + 18), (cx + 7, cy + 18), (cx + 12, cy + 38), (cx - 12, cy + 38)], INK, jitter=0)
    for k in range(4):
        p.ink([(cx - 33 + k * 22, cy + 66), (cx - 33 + k * 22, cy + 104)], w=3.2)
    p.ink([(cx - 44, cy + 66), (cx + 44, cy + 66)], w=3.2)
    p.dash_row([(14, 18), (546, 14)], spacing=12, length=6, w=2, color=BLUE_L, angle=1.3)
    p.dash_row([(14, 312), (546, 316)], spacing=12, length=6, w=2, color=BLUE_L, angle=1.3)
    p.sparkle(60, 60, 12)
    return p.done()


def cannon(seed=751):
    """A little brass cannon on a wooden carriage, mouth pointing right. Pivot = the muzzle."""
    p = Part(900, 560, 700, 260, seed=seed, pivot=(0, 0))
    p.shape(tube([(-580, 40), (-300, 8), (0, 0)], [200, 160, 110]), hexrgb("#1c2a6e"), w=5.4)            # barrel
    p.fill(tube([(-560, 70), (-10, 22)], [60, 40]), BLUE_D, jitter=0.5, alpha=200)
    p.fill(tube([(-520, -40), (-20, -28)], [26, 14]), BLUE_L, jitter=0.4, alpha=170)
    for x in (-420, -250):
        p.shape([(x - 12, -62), (x + 12, -62), (x + 16, 106), (x - 16, 106)], LIGHT_D, w=3.5)            # bands
    p.shape(ellipse(0, 0, 30, 62, 18), LIGHT, w=4.5)                                                      # muzzle ring
    p.shape(ellipse(-610, 44, 50, 54, 16), LIGHT_D, w=4.5)                                                # cascabel
    p.sparkle(-120, -44, 16)
    car = [(-460, 90), (-60, 90), (-20, 190), (-480, 190)]
    p.shape(car, WOOD, w=5)
    p.ticks(car, n=12, length=(8, 14), w=1.8, angle=0.05, color=FINE, alpha=170)
    for cx in (-380, -140):                                              # spoked wheels
        p.shape(ellipse(cx, 200, 82, 82, 24), WOOD_D, w=5.5)
        p.shape(ellipse(cx, 200, 56, 56, 20), WOOD, w=3.5)
        for a in range(0, 360, 45):
            p.ink([(cx, 200), (cx + 70 * math.cos(math.radians(a)), 200 + 70 * math.sin(math.radians(a)))], w=4.5, taper=(0.1, 0.1))
        p.fill(ellipse(cx, 200, 14, 14, 8), LIGHT, jitter=0)
    return p.done()


def flash(seed=761):
    """Muzzle flash: a ragged starburst in the light colour, off-white core. Pivot = muzzle."""
    p = Part(900, 760, 100, 380, seed=seed, pivot=(0, 0))
    pts = []
    for i in range(18):
        a = -math.pi / 2 + math.pi * i / 17
        r = 420 if i % 2 == 0 else 170
        r *= 0.8 + 0.35 * p.rng.random()
        pts.append((r * math.cos(a) * 1.6 if abs(a) < 1.4 else r * math.cos(a), r * math.sin(a)))
    pts = [(0, -250)] + pts + [(0, 250)]
    p.shape(pts, LIGHT, w=4.5)
    p.fill(ellipse(60, 0, 150, 120, 20), PALE, jitter=2.0)
    p.sparkle(40, -10, 40)
    return p.done()


def smoke(seed=771):
    p = Part(400, 400, 200, 200, seed=seed, pivot=(0, 0))
    for k, (cx, cy, r) in enumerate(((-60, 20, 90), (50, -10, 110), (0, -80, 80), (10, 70, 90))):
        p.shape(ellipse(cx, cy, r, r * 0.86, 20, lump=0.2, rng=p.rng), STEEL_D if k % 2 else SILVER_D, w=4.5)
    return p.done()


def street_front(seed=781):
    """Night street below the roof: the Belli building's door and nameplate, lamp posts, kerb. Pivot = top-left."""
    p = Part(2100, 1100, 500, 100, seed=seed)
    wall = [(-500, 0), (1600, 0), (1600, 760), (-500, 760)]
    p.mask("w", wall, jitter=0.2)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(700, -20), (1600, -20), (1600, 780), (420, 780)], WALL_D, clip="w", jitter=0.8)
    for row, y in enumerate(range(40, 740, 60)):
        p.reseed(seed + row)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=2.6, taper=(0.02, 0.02))
    # lit windows, door with a brass nameplate
    for wx in (-380, 140, 880, 1220):
        p.shape([(wx, 120), (wx + 230, 120), (wx + 230, 420), (wx, 420)], BLUE_D, w=5)
        p.fill([(wx + 10, 130), (wx + 220, 130), (wx + 220, 410), (wx + 10, 410)], LIGHT, jitter=0.4, alpha=210)
        p.ink([(wx + 115, 120), (wx + 115, 420)], w=5)
        p.ink([(wx, 270), (wx + 230, 270)], w=5)
    p.shape([(440, 240), (700, 240), (700, 760), (440, 760)], WOOD, w=6)
    p.shape([(470, 270), (670, 270), (670, 480), (470, 480)], WOOD_D, w=4)
    p.shape([(490, 150), (650, 150), (650, 205), (490, 205)], LIGHT, w=4.5)                      # the nameplate (no text: a picture)
    p.dash_row([(504, 178), (636, 178)], spacing=12, length=6, w=2.2, color=BLUE_D, angle=1.5)
    p.sparkle(512, 160, 12)
    p.shape(ellipse(656, 520, 11, 11, 8), LIGHT, w=3)
    p.fill([(-500, 760), (1600, 760), (1600, 1100), (-500, 1100)], hexrgb("#0b0d19"), jitter=0, smooth=False)
    p.shape([(-520, 760), (1620, 760), (1620, 810), (-520, 810)], STEEL_D, w=5)                    # kerb
    return p.done()


def lamp_post(seed=791):
    p = Part(200, 900, 100, 860, seed=seed, pivot=(0, 0))
    p.shape([(-9, 0), (9, 0), (6, -700), (-6, -700)], STEEL_D, w=4)
    p.shape([(-30, 0), (30, 0), (20, -40), (-20, -40)], STEEL_D, w=4)
    p.shape([(-40, -700), (40, -700), (50, -770), (-50, -770)], BLUE_D, w=4)
    p.shape(ellipse(0, -740, 30, 32, 14), LIGHT, w=3.5)
    p.sparkle(-8, -746, 14)
    return p.done()


def glow_pool(color, r=(430, 520), a=1.0):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), color, jitter=0)
    return p.done().blurred(120)


def newsstand(seed=801):
    """A newsstand counter hides the onlookers' legs: stacked papers, a striped awning edge."""
    p = Part(1500, 640, 250, 40, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 600), (-240, 600)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 620), (420, 620)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 600, 84)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
    p.outline(box, w=5.5)
    p.shape([(-260, 36), (1260, 36), (1260, 78), (-260, 78)], PALE_D, w=5)
    for k in range(6):                                                    # newspapers piled on top
        x = -140 + k * 230
        p.shape([(x, 36), (x + 160, 30), (x + 168, -12), (x + 6, -6)], PALE, w=3.5)
        p.dash_row([(x + 20, 12), (x + 150, 8)], spacing=9, length=4, w=1.8, color=BLUE_D, angle=1.5)
    return p.done()


def office_back(seed=811):
    """Belli's office at night: dark wall, diplomas in ultramarine frames, a window to the street, a lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1600, 120):                                      # wainscot panelling
        p.ink([(x, 760), (x, 1560)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
    p.shape([(-500, 740), (1600, 740), (1600, 790), (-500, 790)], WOOD, w=4.5)
    win = [(900, 140), (1380, 140), (1380, 700), (900, 700)]
    p.shape([(880, 120), (1400, 120), (1400, 720), (880, 720)], BLUE_D, w=5)
    p.fill(win, SKY, jitter=0.3)
    p.shape(ellipse(1260, 270, 46, 46, 22), PALE, w=3)
    for k in range(6):
        p.fill([(920 + k * 70, 700), (920 + k * 70, 560 - (k % 3) * 40), (970 + k * 70, 560 - (k % 3) * 40), (970 + k * 70, 700)],
               WALL_D, jitter=0.3)
    p.ink([(1140, 140), (1140, 700)], w=6)
    p.ink([(900, 420), (1380, 420)], w=6)
    for i, (x, y, w_, h_) in enumerate(((-380, 160, 200, 260), (-120, 220, 200, 200), (140, 150, 180, 280), (420, 220, 200, 200))):
        p.reseed(seed + 30 + i)
        p.shape([(x, y), (x + w_, y), (x + w_, y + h_), (x, y + h_)], BLUE, w=5)
        p.shape([(x + 16, y + 16), (x + w_ - 16, y + 16), (x + w_ - 16, y + h_ - 16), (x + 16, y + h_ - 16)], PALE_D, w=3)
        for yy in range(int(y + 50), int(y + h_ - 30), 28):
            p.ink([(x + 36, yy), (x + w_ - 36, yy)], w=3, color=BLUE_D)
        p.fill(ellipse(x + w_ - 50, y + h_ - 44, 20, 20, 12), LIGHT, jitter=0.4)
    p.reseed(seed + 9)
    p.fill(ellipse(300, 760, 330, 260, 30), LIGHT, jitter=0, alpha=30)
    return p.done()


def desk(seed=821):
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=26, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#ffd27a"), w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], VIOLET, jitter=0.5, alpha=170)
    return p.done()


def phone(seed=831):
    p = Part(360, 320, 180, 220, seed=seed, pivot=(0, 0))
    p.shape([(-130, -40), (130, -40), (150, 70), (-150, 70)], WOOD_D, w=4.5)
    p.shape(ellipse(0, 12, 46, 40, 20), STEEL_L, w=4)
    p.ink(ellipse(0, 12, 22, 20, 12), w=3, color=BLUE_D)
    p.shape(tube([(-120, -84), (0, -126), (120, -84)], [30, 34, 30]), BLUE_D, w=4.5)               # handset on its cradle
    for sx in (-1, 1):
        p.shape(ellipse(sx * 124, -78, 34, 30, 14), BLUE_D, w=4.5)
    p.sparkle(-20, -138, 12)
    return p.done()


def court_back(seed=841):
    """Courtroom: panelled wall, judge's bench, a jury box with a row of watching jurors."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1600, 220):                                      # tall panels
        p.shape([(x, 80), (x + 180, 80), (x + 180, 760), (x, 760)], WALL_D, w=4)
        p.ink([(x + 20, 100), (x + 160, 100)], w=3, color=FINE, alpha=170)
    # judge's bench, high on the left
    p.shape([(-420, 360), (260, 360), (260, 780), (-420, 780)], WOOD, w=6)
    p.ticks([(-410, 380), (250, 380), (250, 760), (-410, 760)], n=24, length=(8, 14), w=1.8, angle=0.03, color=FINE, alpha=170)
    p.shape([(-440, 330), (280, 330), (280, 372), (-440, 372)], LIGHT_D, w=4.5)
    p.shape(ellipse(-80, 250, 74, 80, 18), SK_JUROR[0], w=4.5)           # the judge's head (small, distant), white wig
    p.shape([(-150, 220), (-10, 220), (0, 320), (-160, 320)], PALE, w=4)
    p.shape([(-160, 310), (0, 310), (0, 372), (-160, 372)], hexrgb("#16246f"), w=4)
    # jury box on the right: three jurors
    p.shape([(420, 420), (1300, 420), (1300, 800), (420, 800)], WOOD_D, w=6)
    for i, x in enumerate((540, 840, 1130)):
        p.reseed(seed + 20 + i)
        p.shape([(x - 110, 440), (x + 110, 440), (x + 130, 590), (x - 130, 590)], (hexrgb("#392e60"), hexrgb("#47517f"), hexrgb("#5a4a86"))[i], w=4.5)
        p.shape(ellipse(x, 360, 66, 76, 18), SK_JUROR[0] if i != 1 else SK_GRIP[0], w=4.5)
        p.fill(ellipse(x + 26, 372, 40, 66, 14), SK_JUROR[1], jitter=0.5, alpha=130)
        p.fill([(x - 10, 366), (x + 4, 366), (x + 4, 374), (x - 10, 374)], INK, jitter=0)
        p.fill([(x + 24, 366), (x + 40, 366), (x + 40, 374), (x + 24, 374)], INK, jitter=0)
        if i == 1:
            p.shape([(x - 90, 306), (x + 90, 306), (x + 60, 250), (x - 60, 250)], hexrgb("#2d3357"), w=4)
    p.shape([(400, 780), (1320, 780), (1320, 830), (400, 830)], LIGHT_D, w=5)
    p.fill(ellipse(540, 800, 520, 300, 30), LIGHT, jitter=0, alpha=18)
    return p.done()


def court_rail(seed=851):
    """The lawyers' table in the foreground."""
    return desk(seed)


def stage(seed=861):
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=871):
    p = Part(1000, 900, 500, 60, seed=seed)
    p.shape([(-400, 20), (400, 20), (420, 840), (-420, 840)], hexrgb("#151827"), w=5)
    p.fill([(120, 10), (440, 10), (440, 860), (60, 860)], brand.BLACK, jitter=0.6)
    p.shape([(-420, -10), (420, -10), (420, 26), (-420, 26)], BLUE, w=4)
    p.ink([(-400, 2), (380, 0)], w=3, color=BLUE_L, wobble=0.3)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def cable_car(seed=881, scale=1.0):
    """A San Francisco cable car, side on: open sides, striped roof, the grip lever. Pivot = middle of the wheels."""
    p = Part(760, 460, 380, 300, seed=seed, pivot=(0, 150))
    p.shape([(-330, -20), (330, -20), (350, 130), (-350, 130)], LIGHT, w=5.5)                        # body
    p.fill([(120, -30), (360, -30), (360, 140), (60, 140)], LIGHT_D, jitter=0.6, alpha=170)
    for x in (-250, -100, 50, 200):                                       # windows
        p.shape([(x, 10), (x + 100, 10), (x + 100, 70), (x, 70)], SKY, w=4)
        p.sparkle(x + 22, 24, 9)
    p.shape([(-350, -80), (350, -80), (336, -20), (-336, -20)], BLUE, w=5)                           # roof
    p.dash_row([(-320, -50), (320, -50)], spacing=18, length=8, w=2.5, color=PALE, angle=1.4)
    for x in (-310, 310):
        p.shape([(x - 8, -20), (x + 8, -20), (x + 8, 130), (x - 8, 130)], BLUE_D, w=3.5)
    for cx in (-230, 230):
        p.shape(ellipse(cx, 160, 42, 42, 16), WOOD_D, w=5)
        p.shape(ellipse(cx, 160, 16, 16, 10), STEEL, w=3)
    p.ink([(-250, 210), (250, 210)], w=5, color=STEEL_D)
    p.ink([(340, 130), (400, -90)], w=9)                                  # the grip lever
    p.shape(ellipse(404, -96, 14, 14, 8), LIGHT_D, w=3.5)
    return p.done()


def model_board(seed=891):
    """A big courtroom model of the cable-car intersection: a table-top street grid, tracks, slot, little houses."""
    p = Part(1100, 700, 550, 300, seed=seed, pivot=(0, 0))
    top = [(-520, -40), (520, -40), (540, 110), (-540, 110)]
    p.shape(top, hexrgb("#2b3157"), w=6)
    p.shape([(-540, 110), (540, 110), (540, 150), (-540, 150)], WOOD, w=5)
    p.fill([(-520, -40), (520, -40), (540, 110), (-540, 110)], BLUE_D, jitter=0, alpha=0)
    for y, a in ((-6, 0), (74, 0)):                                       # one street east-west
        p.shape([(-520, y - 28), (520, y - 28), (530, y + 28), (-530, y + 28)], hexrgb("#12152a"), w=4)
    p.shape([(-90, -40), (90, -40), (110, 110), (-110, 110)], hexrgb("#12152a"), w=4)                # cross street
    for yy in (-6, 74):
        p.ink([(-500, yy - 6), (500, yy - 6)], w=3, color=STEEL)
        p.ink([(-500, yy + 8), (500, yy + 8)], w=3, color=STEEL)
    p.ink([(0, -34), (0, 106)], w=3, color=STEEL)
    p.ink([(-8, -34), (-8, 106)], w=3, color=STEEL)
    for x, h, c in ((-420, 150, PALE_D), (-300, 190, LIGHT_D), (-190, 130, STEEL_L), (230, 170, PALE_D), (350, 140, STEEL_L), (440, 200, LIGHT_D)):
        p.shape([(x, -40), (x + 90, -40), (x + 90, -40 - h), (x, -40 - h)], c, w=4.5)
        for wy in np.arange(-40 - h + 26, -50, 44):
            p.fill([(x + 14, wy), (x + 34, wy), (x + 34, wy + 22), (x + 14, wy + 22)], SKY, jitter=0.2)
            p.fill([(x + 54, wy), (x + 74, wy), (x + 74, wy + 22), (x + 54, wy + 22)], SKY, jitter=0.2)
    gear = [(-170, -40), (-110, -40), (-110, 20), (-170, 20)]             # the gearbox and chain beneath the street
    p.shape(ellipse(-140, 130, 50, 50, 16), STEEL_D, w=4)
    p.shape(ellipse(-140, 130, 20, 20, 10), STEEL_L, w=3)
    p.shape(ellipse(150, 130, 36, 36, 14), STEEL_D, w=4)
    p.ink([(-140, 82), (150, 96)], w=4, color=STEEL_L)
    p.ink([(-140, 178), (150, 166)], w=4, color=STEEL_L)
    return p.done()


def verdict(seed=901):
    p = Part(420, 560, 210, 280, seed=seed, pivot=(0, 0))
    p.shape([(-170, -220), (170, -220), (180, 230), (-180, 230)], PALE, w=5)
    p.fill([(40, -230), (190, -230), (190, 240), (-10, 240)], PALE_D, jitter=0.7, alpha=190)
    for y in range(-170, 90, 36):
        p.ink([(-130, y), (130 - (y % 3) * 24, y + 2)], w=4.5, color=BLUE_D)
    p.shape(ellipse(0, 150, 54, 54, 16), LIGHT, w=4.5)
    p.sparkle(-20, 130, 14)
    p.ink([(-24, 190), (-50, 250)], w=14, color=BLUE)
    p.ink([(24, 190), (50, 250)], w=14, color=BLUE)
    return p.done()


def confetti(i, seed=911):
    p = Part(60, 60, 30, 30, seed=seed + i, pivot=(0, 0))
    col = (LIGHT, BLUE, PALE, BLUE_L)[i % 4]
    p.shape([(-16, -9), (16, -12), (14, 10), (-14, 12)], col, w=2.8)
    return p.done()


def magazine(seed=921):
    """A glossy magazine cover: ultramarine masthead band, a caricature portrait (pompadour, grin), a saffron banner."""
    p = Part(560, 760, 280, 380, seed=seed, pivot=(0, 0))
    page = [(-230, -340), (230, -340), (236, 340), (-236, 340)]
    p.mask("pg", page)
    p.fill(page, PALE, jitter=0)
    p.fill([(60, -350), (250, -350), (250, 350), (0, 350)], PALE_D, clip="pg", jitter=0.8, alpha=200)
    p.fill([(-230, -340), (230, -340), (230, -240), (-230, -240)], BLUE, clip="pg", jitter=0.4)
    p.fill(ellipse(-130, -290, 30, 30, 12), PALE, jitter=0.3)
    p.dash_row([(-70, -290), (190, -290)], spacing=16, length=8, w=3, color=PALE, angle=1.4)
    p.outline(page, w=6, gaps=3)
    p.shape(ellipse(0, -10, 128, 160, 24), SK_BELLI[0], w=5)                        # portrait
    p.fill([(30, -170), (140, -170), (140, 150), (0, 150)], SK_BELLI[1], jitter=0.6, alpha=170)
    p.shape([(-130, -80), (-120, -190), (0, -230), (110, -190), (130, -80), (60, -150), (-60, -150)], SILVER, w=4.5)
    for sx in (-1, 1):
        p.shape(ellipse(sx * 50, -50, 28, 16, 12), LILAC, w=3)
        p.fill(ellipse(sx * 50, -50, 6, 6, 8), INK, jitter=0)
        p.ink([(sx * 20, -86), (sx * 50, -96), (sx * 82, -84)], w=9)
    p.shape([(-60, 50), (0, 66), (60, 40), (40, 90), (0, 96), (-40, 90)], FINE, w=3.5)
    for x in np.linspace(-46, 46, 6)[:-1]:
        p.fill([(x + 1, 56), (x + 17, 58), (x + 17, 76), (x + 1, 74)], PALE, jitter=0.2)
    p.shape([(-230, 190), (230, 190), (230, 280), (-230, 280)], LIGHT, w=5)         # banner
    p.dash_row([(-190, 235), (190, 235)], spacing=16, length=9, w=3.5, color=BLUE_D, angle=1.4)
    p.sparkle(-210, 200, 14)
    return p.done()


def crown(seed=931):
    p = Part(520, 360, 260, 300, seed=seed, pivot=(0, 0))
    c = [(-200, 0), (-210, -170), (-110, -90), (-50, -210), (0, -100), (50, -210), (110, -90), (210, -170), (200, 0)]
    p.shape(c, LIGHT, w=5.5)
    p.fill([(20, -100), (210, -170), (200, 0), (10, 0)], LIGHT_D, jitter=0.5, alpha=190)
    p.shape([(-204, -20), (204, -20), (204, 30), (-204, 30)], LIGHT_D, w=5)
    for k, x in enumerate((-110, 0, 110)):
        p.shape(ellipse(x, 6, 18, 14, 10), (BLUE, PALE, BLUE)[k], w=3)
    for x, y in ((-210, -176), (-50, -216), (50, -216), (210, -176)):
        p.fill(ellipse(x, y, 12, 12, 8), PALE, jitter=0.2)
    p.sparkle(-120, -70, 22)
    return p.done()


def champagne(seed=941):
    p = Part(220, 480, 110, 380, seed=seed, pivot=(0, 0))
    p.shape([(-50, -10), (50, -10), (60, -300), (-60, -300)], hexrgb("#16246f"), w=5)
    p.fill([(10, -10), (60, -10), (60, -300), (20, -300)], BLUE_D, jitter=0.5, alpha=220)
    p.shape([(-18, -300), (18, -300), (14, -400), (-14, -400)], hexrgb("#16246f"), w=4.5)
    p.shape([(-22, -396), (22, -396), (24, -420), (-24, -420)], LIGHT, w=4)
    p.shape([(-50, -170), (50, -170), (50, -80), (-50, -80)], PALE, w=3.5)
    p.sparkle(-34, -250, 14)
    return p.done()


def gavel(seed=951):
    p = Part(360, 260, 180, 130, seed=seed, pivot=(0, 0))
    p.shape(tube([(-120, 80), (80, -20)], [24, 24]), WOOD, w=4)
    p.shape([(30, -80), (130, -40), (100, 20), (0, -20)], LIGHT_D, w=4.5)
    p.sparkle(60, -50, 12)
    return p.done()


def homepage(stage_n: int, seed=961):
    """'The first version of your homepage', built up in blocks (0..5 blocks shown)."""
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
        "heads": {w: {e: head(w, e) for e in (("neutral", "blink", "talk", "smug", "shock", "sad") if w != "juror"
                                              else ("neutral", "blink", "shock", "smug"))} for w in CFG},
        "bodies": {w: body(w) for w in CFG},
        "arms": {"belli": arm("belli"), "belli_glass": arm("belli", "glass", 5), "belli_gavel": arm("belli", "gavel", 6),
                 "grip": arm("grip"), "juror": arm("juror")},
        "sky": city_sky(), "skyline": skyline(), "roof": roof_front(), "pole": pole(),
        "flags": [flag(i) for i in range(3)], "cannon": cannon(), "flash": flash(), "smoke": smoke(),
        "street": street_front(), "lamp": lamp_post(), "stand": newsstand(),
        "office": office_back(), "desk": desk(), "phone": phone(),
        "court": court_back(), "table": court_rail(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": glow_pool(LIGHT), "pool_ultra": glow_pool(BLUE), "pool_dim": glow_pool(BLUE_D, (520, 560)),
        "car": cable_car(), "model": model_board(), "verdict": verdict(), "magazine": magazine(), "crown": crown(),
        "champagne": champagne(), "gavel": gavel(), "confetti": [confetti(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("sky", "skyline", "street", "office", "court"):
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


def person(P, who, t, expr="neutral", at=(560, 800), arm_k=None, arm_rot=-10, pop=0.0, tilt=0.0, chin=0.0, blinkable=True,
           scale=1.0, flip=False, lean=0.0, phase=0.0):
    """One character: body, head (breathing, blinking), a lit arm. arm_k = which arm part (key in P['arms'])."""
    breathe = math.sin(t * 2 * math.pi / 3.1 + phase)
    sx = -1 if flip else 1
    bm = T(*at) @ Rot(lean) @ S(scale * sx, scale * (1 + 0.009 * breathe))
    if blinkable and expr in ("neutral", "smug") and ((t + phase) % 3.6) < 0.12:
        expr = "blink"
    if expr not in P["heads"][who]:
        expr = "neutral"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.15 + phase)) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["bodies"][who], bm), Draw(P["heads"][who][expr], hm)]
    if arm_k:
        out.append(Draw(P["arms"][arm_k], bm @ T(240, 150) @ Rot(arm_rot + 3 * math.sin(t * 2 + phase))))
    return out


def city(P, t, blurred=False):
    sky, sl = (P["sky_b"], P["skyline_b"]) if blurred else (P["sky"], P["skyline"])
    return [Draw(sky, T(0, 0), depth=0.25), Draw(sl, T(0, 1230), depth=0.45)]


def roof_set(P, t, blurred=False):
    return city(P, t, blurred) + [Draw(P["pool_dim"], T(560, 700), depth=0.6, alpha=0.5), Draw(P["roof"], T(0, 1180), depth=0.9)]


def street_set(P, t, blurred=False):
    st = P["street_b"] if blurred else P["street"]
    return city(P, t, blurred)[:1] + [Draw(st, T(0, 640), depth=0.8), Draw(P["lamp"], T(60, 1500), depth=0.85),
                                      Draw(P["pool_light"], T(120, 880), depth=0.8, alpha=0.2 + 0.03 * math.sin(t * 2))]


def office_set(P, t, blurred=False):
    return [Draw(P["office_b"] if blurred else P["office"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(300, 520), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2))]


def court_set(P, t, blurred=False):
    return [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def wave(P, t, at, s=1.0, rot=0.0):
    """The flag on its pole: a wave cycling through three drawn phases."""
    ph = int(t * 5) % 4
    ph = (0, 1, 2, 1)[ph]
    return [Draw(P["pole"], T(*at), depth=0.9), Draw(P["flags"][ph], T(at[0] + 4, at[1] - 1010) @ Rot(rot) @ S(s), depth=0.9)]


# ══ SHOTS: (start, end, location, items(t, k), cam_from, cam_to) — times from the voice ══════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 11 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def wt(line, word, n=1):
    ws = [w for w in VO["words"] if w["line"] == line and w["w"].lower().strip(".,?!").startswith(word)]
    return ws[n - 1]["s"]


def shots(P):
    # key beats
    t_cannon = wt(2, "cannon")
    t_flag = wt(2, "jolly")

    def s_roof_open(t, k):                                  # frame 0: flag mid-air, cannon already blasting
        up = ease(min(1, 0.55 + k * 0.45))
        flash_a = max(0.0, 1 - k * 2.2)
        items = roof_set(P, t) + wave(P, t, (660, 1190), 1.0)
        items[-1] = Draw(P["flags"][int(t * 5) % 3], T(664, 1190 - 1010 * 0.5 - 520 * up) @ S(0.62), depth=0.9)
        items += [Draw(P["cannon"], T(400, 1160), depth=0.9)]
        if flash_a > 0:
            items.append(Draw(P["flash"], T(420, 1060), depth=0.9, alpha=flash_a))
            items.append(Draw(P["pool_light"], T(440, 1000), depth=0.9, alpha=0.5 * flash_a))
        for i in range(3):
            ph = min(1, k * 1.3 + i * 0.1)
            items.append(Draw(P["smoke"], T(480 + i * 70 + ph * 160, 1070 - ph * 150) @ S(0.4 + ph * 0.7), depth=0.9, alpha=0.7 * (1 - ph)))
        return items

    def s_street_up(t, k):                                  # "the whole street": onlookers look up at the roof
        items = street_set(P, t) + person(P, "grip", t, "shock" if k > 0.2 else "neutral", at=(300, 1010), phase=1, tilt=-5, scale=0.9)
        items += person(P, "juror", t, "shock" if k > 0.35 else "neutral", at=(800, 1020), phase=2, tilt=5, scale=0.9, flip=True)
        items.append(Draw(P["stand"], T(0, 1210), depth=1.0))
        return items

    def s_court_wide(t, k):
        return (court_set(P, t) + person(P, "belli", t, "smug", at=(540, 1010), phase=0.5, scale=1.05, arm_k="belli_gavel", arm_rot=-30 + 28 * spring(k * 2)) +
                [Draw(P["table"], T(200, 1250))])

    def s_belli_joy(t, k):
        return court_set(P, t, blurred=True) + person(P, "belli", t, "smug", at=(540, 900), pop=pulse(k * 2.4, 0.05), tilt=3 * spring(k * 2), blinkable=False) + [
            Draw(P["table"], T(200, 1340))]

    def s_flag_insert(t, k):                                # the Jolly Roger goes up the pole
        up = ease(min(1, k * 1.6))
        return (city(P, t) + [Draw(P["pool_dim"], T(560, 900), depth=0.6, alpha=0.7)] + wave(P, t, (540, 1750))[:1] +
                [Draw(P["flags"][int(t * 5) % 3], T(544, 1750 - 150 - 760 * up) @ S(1.0), depth=0.9)])

    def s_hoist(t, k):                                      # Belli hauls the rope on the roof
        return (roof_set(P, t) + wave(P, t, (860, 1200)) +
                person(P, "belli", t, "smug", at=(400, 1000), arm_k="belli", arm_rot=-60 + 40 * math.sin(k * 14), scale=0.92, blinkable=False) +
                [Draw(P["roof"], T(0, 1260), depth=0.95)])

    def s_cannon_fire(t, k):
        fired = max(0.0, k - 0.45)
        kick = spring(max(0, k - 0.45) * 2.6) if k > 0.45 else 0
        items = roof_set(P, t, blurred=True) + [Draw(P["cannon"], T(760 - 28 * kick, 1100) @ S(1.35) @ Rot(-4 * kick), depth=1.0)]
        if k > 0.45:
            fa = max(0.0, 1 - (k - 0.45) * 3.6)
            items.append(Draw(P["flash"], T(790, 1100) @ S(1.4), depth=1.0, alpha=fa))
            items.append(Draw(P["pool_light"], T(780, 1050), depth=1.0, alpha=0.6 * fa))
            for i in range(4):
                ph = min(1, fired * 2.4 + i * 0.08)
                items.append(Draw(P["smoke"], T(840 + i * 60 + ph * 200, 1080 - ph * 220 + i * 20) @ S(0.5 + ph * 0.9), depth=1.0, alpha=0.8 * (1 - ph)))
        return items

    def s_street_cheer(t, k):
        items = street_set(P, t)
        items += person(P, "grip", t, "smug", at=(300, 1010), phase=1, pop=pulse(k * 2.5, 0.05), tilt=-4, scale=0.9, arm_k="grip", arm_rot=-95 + 12 * math.sin(t * 9))
        items += person(P, "juror", t, "shock" if k < 0.5 else "smug", at=(800, 1020), phase=2, pop=pulse(k * 3, 0.05), scale=0.9, flip=True)
        items.append(Draw(P["stand"], T(0, 1210), depth=1.0))
        for i in range(10):                                  # confetti falling from the roof
            d = (k * 1.2 + i * 0.1) % 1
            items.append(Draw(P["confetti"][i % 4], T(80 + i * 100, 80 + d * 1500) @ Rot(d * 600 + i * 40), depth=1.0))
        return items

    def s_verdict(t, k):
        a = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["verdict"], T(540, 940 + (1 - a) * 900) @ Rot(-6 + 6 * a + 3 * math.sin(t * 1.5)) @ S(1.55), depth=1.0)]

    def s_party(t, k):
        items = office_set(P, t, blurred=True) + person(P, "belli", t, "smug", at=(540, 900), arm_k="belli_glass", arm_rot=-80 + 14 * math.sin(t * 5), blinkable=False,
                                                       pop=pulse(k * 2.6, 0.04), tilt=4 * math.sin(t * 2))
        items.append(Draw(P["desk"], T(200, 1340)))
        for i in range(9):
            d = (k * 1.1 + i * 0.11) % 1
            items.append(Draw(P["confetti"][i % 4], T(100 + i * 110, 100 + d * 1500) @ Rot(d * 500 + i * 30), depth=1.1))
        return items

    def s_office_wide(t, k):
        walk = ease(min(1, k * 1.5))
        return (office_set(P, t) + person(P, "belli", t, "neutral", at=(760, 1000), phase=3, scale=1.0, flip=True) +
                person(P, "grip", t, "sad", at=(-60 + 400 * walk, 1030), phase=1, scale=0.95) + [Draw(P["desk"], T(200, 1250))])

    def s_grip_close(t, k):
        return office_set(P, t, blurred=True) + person(P, "grip", t, "sad", at=(540, 880), pop=pulse(k * 2, 0.03), tilt=2 * math.sin(k * 3), blinkable=False,
                                                       chin=3) + [Draw(P["desk"], T(200, 1300))]

    def s_belli_talk(t, k):
        gest = math.sin(k * 8)
        expr = "talk" if talking(t, 5) else "neutral"
        return (office_set(P, t, blurred=True) + person(P, "belli", t, expr, at=(540, 900), arm_k="belli", arm_rot=-55 + 22 * gest, lean=-2 * math.sin(k * 3)) +
                [Draw(P["desk"], T(200, 1300))])

    def s_model_in(t, k):
        slide = ease(min(1, k * 1.7))
        return court_set(P, t, blurred=True) + [Draw(P["table"], T(200, 1180)), Draw(P["model"], T(1500 - 960 * slide, 1090) @ S(1.1))]

    def s_court_model(t, k):
        return (court_set(P, t) + person(P, "belli", t, "smug", at=(330, 960), phase=0.5, scale=1.0, arm_k="belli", arm_rot=-30 + 20 * math.sin(k * 5)) +
                [Draw(P["table"], T(200, 1260)), Draw(P["model"], T(760, 1130) @ S(0.82)),
                 Draw(P["car"], T(620 + 260 * ease(k), 1000) @ S(0.34), depth=1.0)])

    def s_juror_see(t, k):
        look = math.sin(k * 3.5) * 2
        return (court_set(P, t, blurred=True) + person(P, "juror", t, "shock" if k > 0.45 else "neutral", at=(540, 880), tilt=look, chin=-4 * spring(max(0, k - 0.45) * 2),
                                                       blinkable=False, pop=pulse(max(0, k - 0.45) * 2, 0.05)) +
                [Draw(P["table"], T(200, 1330))])

    def s_model_run(t, k):
        run = ease(k)
        return (court_set(P, t, blurred=True) + [Draw(P["pool_light"], T(540, 1000), depth=0.7, alpha=0.3),
                Draw(P["model"], T(540, 1220) @ S(1.5)), Draw(P["car"], T(150 + 800 * run, 1110) @ S(0.55) @ Rot(-1.5 * math.sin(run * 20)), depth=1.0)])

    def s_magazine(t, k):
        a = spring(k * 2.4)
        return stage_set(P, t, "pool_ultra") + [Draw(P["magazine"], T(540, 940 + (1 - a) * 1000) @ Rot(-10 + 10 * a + 2 * math.sin(t * 1.6)) @ S(1.6), depth=1.0)]

    def s_crown(t, k):
        drop = spring(max(0, k - 0.22) * 2.2)
        items = stage_set(P, t) + person(P, "belli", t, "smug", at=(540, 880), blinkable=False, pop=pulse(max(0, k - 0.22) * 2.5, 0.04))
        items.append(Draw(P["plinth"], T(540, 1250)))
        items.append(Draw(P["crown"], T(556, 880 - 470 - (1 - min(1, drop)) * 700) @ Rot(8 - 8 * min(1, drop)) @ S(0.88), depth=1.0))
        return items

    def s_trio(t, k):
        items = stage_set(P, t) + [Draw(P["plinth"], T(540, 1250))]
        a = spring(max(0, (t - wt(8, "flag")) * 2.0))
        b = spring(max(0, (t - wt(8, "cannon")) * 2.0))
        c = spring(max(0, (t - wt(8, "model")) * 2.0))
        items += [Draw(P["flags"][int(t * 5) % 3], T(210, 560 + (1 - a) * 1000) @ S(0.55), depth=1.0),
                  Draw(P["pole"], T(205, 1130 + (1 - a) * 1000) @ S(0.5), depth=1.0),
                  Draw(P["cannon"], T(900 + (1 - b) * 900, 1150) @ S(0.62), depth=1.0),
                  Draw(P["model"], T(540, 1050 - 440 * 0 + (1 - c) * 900) @ S(0.62), depth=1.0),
                  Draw(P["car"], T(540, 930 + (1 - c) * 900) @ S(0.3), depth=1.0)]
        return items

    def s_belli_point(t, k):
        return (stage_set(P, t) + person(P, "belli", t, "talk" if talking(t, 8) else "smug", at=(540, 840), arm_k="belli", arm_rot=-70 + 24 * math.sin(k * 6),
                                         tilt=2) + [Draw(P["plinth"], T(540, 1270))])

    def s_dark_office(t, k):                                # good work nobody sees: a dark office, a silent phone
        items = [Draw(P["office_b"], T(0, 0), depth=0.6), Draw(P["pool_dim"], T(540, 1000), depth=0.7, alpha=0.45)]
        items += [Draw(P["desk"], T(200, 1180)), Draw(P["phone"], T(560 + 4 * math.sin(t * 30) * (0 if k < 0.5 else 0), 1150) @ S(1.6), depth=1.0)]
        return items

    def s_pass_by(t, k):                                    # people walk past the dark door without looking
        items = street_set(P, t, blurred=False)
        x1 = -200 + 1500 * ease(k)
        x2 = 1300 - 1500 * ease(k)
        items += person(P, "grip", t, "neutral", at=(x1, 1015), phase=k * 6, scale=0.9, blinkable=False, tilt=2 * math.sin(t * 6))
        items += person(P, "juror", t, "neutral", at=(x2, 1025), phase=k * 4, scale=0.9, flip=True, blinkable=False, tilt=2 * math.sin(t * 6 + 1))
        items.append(Draw(P["stand"], T(0, 1210), depth=1.0))
        return items

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    wide, mid, close = (560, 1060, 0.9, 0), (560, 880, 1.45, -0.6), (560, 640, 2.0, -1.2)
    return [
        (0.0, 2.3, s_roof_open, (560, 1100, 1.0, 0), (560, 1020, 1.15, 0.6), "roof"),
        (2.3, 5.0, s_street_up, (560, 1000, 1.0, 0), (560, 960, 1.2, -0.5), "street"),
        (5.0, 6.7, s_court_wide, (540, 1020, 1.0, 0), (540, 1000, 1.12, 0), "court"),
        (6.7, 8.44, s_belli_joy, (560, 690, 1.8, -1), (560, 710, 1.95, 1), "court"),
        (8.44, 10.2, s_flag_insert, (560, 960, 1.0, 0), (560, 760, 1.3, 1), "roof"),
        (10.2, 11.6, s_hoist, (560, 1040, 1.1, 0), (600, 1000, 1.25, -0.6), "roof"),
        (11.6, 13.34, s_cannon_fire, (700, 1060, 1.3, 0), (740, 1060, 1.5, -1.2), "roof"),
        (13.34, 15.3, s_street_cheer, (560, 1000, 1.0, 0), (560, 960, 1.2, 0.6), "street"),
        (15.3, 16.5, s_verdict, (540, 980, 1.0, 0), (540, 960, 1.18, 0), "stage"),
        (16.5, 18.24, s_party, (560, 730, 1.8, 0), (560, 750, 1.95, 1), "office"),
        (18.24, 20.2, s_office_wide, (560, 1040, 0.95, 0), (560, 1020, 1.08, 0), "office"),
        (20.2, 22.02, s_grip_close, (540, 690, 1.8, 1), (540, 710, 1.95, -1), "office"),
        (22.02, 24.0, s_belli_talk, (540, 730, 1.8, -1), (540, 710, 1.95, 1), "office"),
        (24.0, 25.9, s_model_in, (700, 1120, 1.1, 0), (640, 1100, 1.3, 1), "court"),
        (25.9, 28.6, s_court_model, (560, 1050, 1.0, 0), (580, 1030, 1.15, 0), "court"),
        (28.6, 30.4, s_juror_see, (540, 710, 1.8, 1), (540, 730, 1.95, -1), "court"),
        (30.4, 31.74, s_model_run, (540, 1060, 1.1, 0), (560, 1040, 1.3, 1), "court"),
        (31.74, 33.4, s_magazine, (540, 980, 1.0, -2), (540, 960, 1.2, 2), "stage"),
        (33.4, 35.28, s_crown, (540, 700, 1.45, 0), (540, 690, 1.6, 0), "stage"),
        (35.28, 38.2, s_trio, (540, 980, 1.0, 0), (540, 960, 1.12, 0), "stage"),
        (38.2, 40.9, s_belli_point, (540, 720, 1.55, -1), (540, 710, 1.7, 1), "stage"),
        (40.9, 42.9, s_dark_office, (540, 1000, 1.05, 0), (540, 1060, 1.35, 0), "office"),
        (42.9, 44.76, s_pass_by, (560, 1000, 1.0, 0), (560, 980, 1.1, 0), "street"),
        (44.76, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"wins.", "Jolly", "cannon", "cannon,", "fires.", "verdict,", "party", "model", "King", "Torts.", "see", "hired.", "nobody"}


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
    if i and prev_loc != loc and t - a < WHIP:          # blur whip into a new location
        img = img.filter(ImageFilter.GaussianBlur(14 * (1 - (t - a) / WHIP)))
    img = fin(img, t)
    cur = [c for c in CAPS if c[0] <= t]
    if cur:
        st, text = cur[-1]
        img = brand.caption(img, text, int((t - st) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", hit=CTA_HIT - CTA_START, length=END - CTA_START)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    if mode == "stills":
        ts = [(s[0] + s[1]) / 2 for s in SH] + [CTA_HIT + 1.5]
        ims = [frame_at(P, SH, card, fin, t).resize((270, 480), Image.LANCZOS) for t in ts]
        cols = 8
        sheet = Image.new("RGB", (cols * 280, ((len(ims) + cols - 1) // cols) * 490), (25, 25, 30))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 280, (i // cols) * 490))
        sheet.save(REEL / "contact.jpg", quality=86)
        frame_at(P, SH, card, fin, 0.05).save(REEL / "frame0.jpg", quality=90)
        print("wrote", REEL / "contact.jpg")
        return
    if mode == "shot":                                    # debug: one full-size frame at t
        frame_at(P, SH, card, fin, float(sys.argv[2])).save(REEL / "debug.jpg", quality=90)
        return
    n = int(END * FPS)
    if mode == "chunk":                                   # one worker's slice: frames [a, b) -> part file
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
