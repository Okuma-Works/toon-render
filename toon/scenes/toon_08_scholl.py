"""toon-08-scholl: "The shoe clerk who put a skeleton foot on the counter" (~56 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-08-scholl/story.md. Sources: sources/toon-08-scholl.md.
Voice: reels/toon-08-scholl/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (William Scholl, a shop manager, a customer) and new sets (the Chicago shoe shop, Madison Street at night,
the magazine and banner inserts). Light colour: saffron.

Usage (from toon-render/toon):  python -P scenes/toon_08_scholl.py [stills|video]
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
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-08-scholl"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
STEEL, STEEL_L, STEEL_D = brand.STEEL, brand.STEEL_L, brand.STEEL_D
LIGHT = brand.LIGHTS["saffron"]                                   # this story's one light colour
LIGHT_D = hexrgb("#b8801a")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161c2b"), hexrgb("#0f1320")
SKY = hexrgb("#0e1330")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
MOUTH = hexrgb("#d9576a")
RUBBER, RUBBER_D = hexrgb("#12142a"), hexrgb("#0a0b18")
# skins: (light, shade, highlight)
SK_SCHOLL = (hexrgb("#efa088"), hexrgb("#9a5470"), hexrgb("#f7b59c"))
SK_MGR = (hexrgb("#d6977a"), hexrgb("#7d4a68"), hexrgb("#e6ad92"))
SK_CUST = (hexrgb("#e3a07f"), hexrgb("#885070"), hexrgb("#f0b697"))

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
# Scholl: young, tall quiff of dark hair, huge ears, stiff winged collar. Manager: bald dome, heavy jowls, drooping moustache.
# Customer: hair in a big bun, round soft face.

CFG = {
    "scholl": dict(sk=SK_SCHOLL, fw=140, jw=96, hair="wave", hair_col=hexrgb("#232a5c"), hair_d=hexrgb("#161b40"),
                   nose=(52, 28), brow=1.2, stache=None, glasses=False, ears=42, seed=2011),
    "mgr": dict(sk=SK_MGR, fw=170, jw=136, hair="bald", hair_col=STEEL_D, hair_d=STEEL_D,
                nose=(78, 40), brow=1.5, stache="droop", glasses=False, ears=34, seed=2041),
    "cust": dict(sk=SK_CUST, fw=148, jw=104, hair="bun", hair_col=hexrgb("#3b4a8c"), hair_d=hexrgb("#27326a"),
                 nose=(40, 22), brow=0.9, stache=None, glasses=False, ears=26, seed=2071),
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
        if who == "driver":                                              # motoring goggles pushed up on the cap
            for gx in (-62, 62):
                p.shape(ellipse(gx, -432, 50, 42, 18), STEEL_D, w=4.5)
                p.shape(ellipse(gx, -432, 32, 26, 14), LILAC, w=3)
                p.sparkle(gx - 10, -440, 8)
            p.ink([(-12, -432), (12, -432)], w=6)
    elif c["hair"] == "bun":                                             # swept-back hair with a big bun on top
        p.shape(ellipse(0, -520, 92, 74, 20), hc, w=5)
        p.shape([(-fw * 1.0, -300), (-fw * 1.06, -420), (-fw * 0.6, -500), (0, -520), (fw * 0.6, -500), (fw * 1.06, -420),
                 (fw * 1.0, -300), (fw * 0.8, -340), (fw * 0.4, -430), (0, -440), (-fw * 0.4, -430), (-fw * 0.8, -340)], hc, w=5)
        p.fill([(0, -520), (fw * 1.1, -480), (fw * 1.1, -310), (fw * 0.4, -420)], hd, jitter=1.0, alpha=200)
        for k in range(5):
            p.ink([(-fw * 0.7 + k * fw * 0.3, -440), (-fw * 0.7 + k * fw * 0.3 + 20, -490)], w=3, color=FINE, taper=(0.3, 0.5))
        p.sparkle(-30, -540, 12)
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
    if c["stache"] == "handle":                                         # waxed handlebar moustache, ends curled up
        st = [(0, -98), (-70, -108), (-140, -90), (-176, -122), (-168, -64), (-130, -66), (-70, -78), (0, -84),
              (70, -78), (130, -66), (168, -64), (176, -122), (140, -90), (70, -108)]
        p.fill(st, INK, jitter=1.2)
        p.ink([(-60, -92), (-130, -82)], w=2.4, color=BLUE_L, alpha=170)
        p.ink([(60, -92), (130, -82)], w=2.4, color=BLUE_L, alpha=170)
    if c["stache"] == "beard":                                          # full beard framing the jaw
        bd = [(-fw * 0.95, -150), (-jw, -42), (-jw * 0.45, 40), (0, 80), (jw * 0.45, 40), (jw, -42), (fw * 0.95, -150),
              (fw * 0.6, -80), (0, -96), (-fw * 0.6, -80)]
        if expr in ("talk", "shock"):
            bd = [(x, y + 26 if y > -60 else y) for x, y in bd]
        p.fill(bd, hexrgb("#2b3470"), jitter=1.6)
        for k in range(7):
            p.ink([(-90 + k * 30, -8), (-84 + k * 30, 36)], w=2.4, color=BLUE_L, alpha=150)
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
    if who in ("mgr", "scholl"):
        p.ink([(-fw * 0.62, -170), (-fw * 0.55, -110), (-fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)      # jowl folds
        p.ink([(fw * 0.62, -170), (fw * 0.55, -110), (fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)
    p.outline(face, w=5.4, gaps=3)
    return p.done()

COAT = {  # (cloth, shade)
    "scholl": (hexrgb("#1b2a73"), hexrgb("#121b4d")),
    "mgr": (hexrgb("#5b5f7e"), hexrgb("#3c3f5a")),
    "cust": (hexrgb("#4a5688"), hexrgb("#2f3860")),
}


def body(who: str, seed=0):
    """Torso from the neck down, ending near the waist (furniture hides the rest). Pivot = neck."""
    p = Part(860, 1000, 430, 100, seed=seed or CFG[who]["seed"] + 100, pivot=(0, 0))
    sk, sk_d, _ = CFG[who]["sk"]
    col, col_d = COAT[who]
    width = {"scholl": 270, "mgr": 340, "cust": 300}[who]
    p.shape([(-52, -34), (52, -34), (62, 56), (-62, 56)], sk_d, w=4)
    coat = [(-50, 14), (-width * 0.6, 64), (-width * 0.92, 170), (-width, 940), (width, 940), (width * 0.92, 170), (width * 0.6, 64), (50, 14)]
    p.mask("coat", coat)
    p.fill(coat, col, jitter=0)
    p.fill([(70, -10), (340, -10), (340, 960), (30, 960), (110, 330)], col_d, clip="coat", jitter=1.0)
    p.outline(coat, w=5.4, gaps=3)
    if who == "scholl":                                                   # tailcoat, tall stiff winged collar, bow tie, watch chain
        for sx in (-1, 1):
            p.shape([(sx * 54, 14), (sx * 170, 70), (sx * 190, 170), (sx * 100, 400), (sx * 84, 320)], col, w=4.5)
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 440), (-84, 320)], PALE, w=4.5)
        p.shape([(-96, -4), (-22, 30), (-22, 84), (-96, 40)], PALE, w=4)                                # winged collar, tall
        p.shape([(96, -4), (22, 30), (22, 84), (96, 40)], PALE, w=4)
        p.shape([(-62, 78), (0, 96), (62, 78), (62, 130), (0, 112), (-62, 130)], LIGHT, w=4)             # bow tie
        p.fill(ellipse(0, 104, 14, 14, 10), LIGHT_D, jitter=0)
        p.ink([(-90, 300), (-30, 322), (40, 300), (110, 270)], w=4.5, color=LIGHT_D)
        p.fill(ellipse(110, 270, 14, 14, 10), LIGHT, jitter=0)
        p.sparkle(112, 266, 10)
        for y in (330, 400):
            p.fill(ellipse(0, y, 11, 11, 10), BLUE_L, jitter=0)
    elif who == "mgr":                                                    # check waistcoat, rolled sleeves, long shop apron
        for x in range(-300, 310, 50):
            p.ink([(x, 90), (x, 930)], w=3, color=BLUE_L, alpha=110, taper=(0.05, 0.05))
        for y in range(190, 930, 60):
            p.ink([(-300, y), (300, y)], w=3, color=BLUE_L, alpha=110, taper=(0.05, 0.05))
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 400), (-84, 320)], PALE, w=4.5)
        p.shape([(-90, 6), (-20, 34), (-20, 70), (-90, 50)], PALE, w=4)
        p.shape([(90, 6), (20, 34), (20, 70), (90, 50)], PALE, w=4)
        ap = [(-210, 380), (210, 380), (230, 940), (-230, 940)]
        p.shape(ap, PALE_D, w=5.4)
        p.fill([(40, 390), (220, 390), (230, 940), (10, 940)], STEEL_D, jitter=0.8, alpha=170)
        p.ink([(-150, 380), (-60, 120)], w=6)
        p.ink([(150, 380), (60, 120)], w=6)
        p.shape([(-90, 560), (90, 560), (90, 660), (-90, 660)], PALE, w=4)                               # pocket with a tape measure
        p.shape(ellipse(-30, 530, 24, 24, 12), LIGHT, w=4)
        p.sparkle(-36, 524, 8)
    else:                                                                 # customer: floral dress, lace collar, cameo brooch
        for cx, cy in ((-180, 200), (-60, 280), (90, 180), (190, 320), (-150, 420), (20, 460), (170, 560), (-190, 640), (-30, 700), (140, 760)):
            p.fill(ellipse(cx, cy, 20, 20, 10), LIGHT, jitter=0.3)
            p.fill(ellipse(cx, cy, 8, 8, 8), LIGHT_D, jitter=0)
            p.ink([(cx + 10, cy + 12), (cx + 40, cy + 40)], w=2.6, color=BLUE_L, alpha=180)
        p.shape([(-120, 20), (120, 20), (150, 100), (0, 200), (-150, 100)], PALE, w=4.5)                # lace collar
        p.dash_row([(-120, 70), (0, 150), (120, 70)], spacing=10, length=6, w=2.4, color=BLUE_D, angle=1.4)
        p.shape(ellipse(0, 190, 28, 34, 14), LIGHT, w=4.5)
        p.sparkle(-8, 180, 9)
    return p.done()


def arm(who: str, seed=0):
    """Lit arm reaching forward from the shoulder (pivot)."""
    seed = seed or CFG[who]["seed"] + 200
    sk = CFG[who]["sk"]
    sleeve_c = COAT[who][0]
    p = Part(640, 560, 150, 150, seed=seed, pivot=(0, 0))
    p.shape(tube([(0, 0), (90, 120), (200, 170), (330, 160)], [120, 108, 94, 84]), sleeve_c, w=4.8)
    p.fill(tube([(150, 150), (330, 164)], [34, 28]), BLUE_D, jitter=0.5, alpha=200)
    p.shape([(318, 124), (372, 118), (390, 198), (328, 208)], PALE, w=4)                  # cuff
    p.shape([(366, 126), (404, 120), (414, 196), (372, 202)], sk[0], w=4)
    fingers(p, 392, 118, 4, 74, 22, sk, lit=True)
    return p.done()


# ══ BONES ════════════════════════════════════════════════════════════════════════════════════

BONE, BONE_D = hexrgb("#ece8f2"), hexrgb("#a9a6c4")


def bones(p, ox=0, oy=0, s=1.0, rot=0.0):
    """A foot skeleton from above: heel at the bottom, toes up. Part.shape on every bone; ox,oy = the heel centre."""
    def T_(x, y):
        c, sn = math.cos(rot), math.sin(rot)
        return (ox + s * (x * c - y * sn), oy + s * (x * sn + y * c))

    def bone(cx, cy, rx, ry, rr=0.0):
        pts = ellipse(0, 0, rx, ry, 18, rot=rr)
        q = [T_(cx + x, cy + y) for x, y in pts]
        p.shape(q, BONE, w=4.2)
        p.fill([T_(cx + x * 0.5 + rx * 0.3, cy + y * 0.6 + ry * 0.2) for x, y in ellipse(0, 0, rx * 0.5, ry * 0.5, 10)], BONE_D, jitter=0.4, alpha=170)

    def shaft(x0, y0, x1, y1, w0, w1):
        pts = tube([T_(x0, y0), T_((x0 + x1) / 2, (y0 + y1) / 2), T_(x1, y1)], [w0 * s, (w0 + w1) / 2 * s * 0.8, w1 * s])
        p.shape(pts, BONE, w=3.8)
    bone(0, 0, 52, 66)                                                   # heel
    bone(-6, -92, 42, 40)                                                # ankle
    bone(-4, -150, 54, 34)
    for i, (bx, tx) in enumerate(((-56, -104), (-24, -52), (6, -2), (34, 48), (58, 96))):   # five long bones, fanning to the toes
        y0, y1 = -178, -410 + abs(i - 1.5) * 18
        shaft(bx, y0, tx, y1, 26 if i == 0 else 20, 22 if i == 0 else 16)
        bone(tx * 1.06, y1 - 30, 14 if i else 20, 24)                    # toe joints
        if i == 0:
            bone(tx * 1.1, y1 - 80, 16, 30)
        else:
            bone(tx * 1.12, y1 - 76, 11, 20)
            bone(tx * 1.15, y1 - 112, 9, 14)
    p.sparkle(*T_(-30, -250), 14)


def skeleton(arrows: int = 0, seed=1401):
    """The foot skeleton, flat on its own (no hand). Origin = the heel. arrows: weight arrows pressing down (0-3)."""
    p = Part(700, 1000, 350, 760, seed=seed, pivot=(0, 0))
    bones(p, 0, 0)
    for k in range(arrows):
        x = (-70, 20, 90)[k]
        p.ink([(x, -620 - k * 20), (x, -470)], w=14, color=LIGHT, taper=(0.1, 0.1))
        p.shape([(x - 34, -470), (x + 34, -470), (x, -410)], LIGHT, w=4)
    return p.done()


def skeleton_held(seed=1411):
    """The skeleton gripped by a hand coming up from below: a sleeve and a lit fist. Origin = the heel."""
    p = Part(760, 1300, 380, 1000, seed=seed, pivot=(0, 0))
    bones(p, 0, 0)
    sk = SK_SCHOLL
    p.shape(tube([(30, 420), (20, 260), (10, 90)], [210, 200, 190]), COAT["scholl"][0], w=5)
    p.shape([(-90, 40), (110, 40), (110, 130), (-90, 130)], PALE, w=4.5)                    # cuff
    p.shape([(-70, -40), (100, -40), (110, 44), (-80, 44)], sk[0], w=4.5)                  # fist round the heel
    for i in range(4):
        x = -52 + i * 40
        p.shape([(x, -60), (x + 34, -60), (x + 36, 0), (x - 2, 0)], sk[0], w=3.4)
        p.ink([(x + 6, -22), (x + 28, -20)], w=2.2, color=FINE)
    p.shape([(-100, -30), (-60, -50), (-60, 20), (-96, 24)], sk[1], w=3.4)                  # thumb
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def night_sky(seed=1201):
    p = Part(2100, 1500, 500, 100, seed=seed)
    p.fill([(-500, -100), (1600, -100), (1600, 1400), (-500, 1400)], SKY, jitter=0, smooth=False)
    p.reseed(seed + 1)
    for _ in range(40):
        x, y = p.rng.random() * 1900 - 400, p.rng.random() * 800
        p.fill(ellipse(x, y, 2.5, 2.5, 6), PALE, jitter=0, alpha=int(110 + 120 * p.rng.random()))
    p.shape(ellipse(820, 300, 60, 60, 30), PALE, w=3)
    p.fill(ellipse(838, 288, 20, 20, 12), PALE_D, jitter=0.3, alpha=120)
    p.fill(ellipse(820, 300, 190, 190, 40), BLUE, jitter=0, alpha=26)
    return p.done()


def madison_row(seed=1211):
    """A row of Chicago shopfronts at night, three storeys, lit windows, striped awnings. Base line y = 0."""
    p = Part(2100, 1000, 500, 800, seed=seed)
    x = -520
    k = 0
    while x < 1600:
        wd = 260 + (k * 53) % 90
        h = 520 + (k * 71) % 160
        col = WALL if k % 2 == 0 else WALL_D
        p.shape([(x, 0), (x + wd, 0), (x + wd, -h), (x, -h)], col, w=4.5)
        p.shape([(x - 8, -h), (x + wd + 8, -h), (x + wd + 8, -h - 28), (x - 8, -h - 28)], STEEL_D, w=4)          # cornice
        for fl in range(2):
            for wx in (x + 40, x + wd * 0.55):
                yy = -h + 70 + fl * 150
                p.shape([(wx, yy), (wx + 70, yy), (wx + 70, yy + 100), (wx, yy + 100)], LIGHT if (k + fl) % 3 else BLUE_D, w=3.5)
                p.ink([(wx + 35, yy), (wx + 35, yy + 100)], w=3)
        for a in range(7):                                                  # striped shop awning on the ground floor
            ax = x + 10 + a * (wd - 20) / 7
            p.shape([(ax, -250), (ax + (wd - 20) / 7, -250), (ax + (wd - 20) / 7 + 6, -190), (ax + 4, -190)], PALE if a % 2 else BLUE, w=3)
        p.shape([(x + 30, -180), (x + wd - 30, -180), (x + wd - 30, 0), (x + 30, 0)], WALL_D, w=4)               # shop window
        p.fill([(x + 40, -170), (x + wd - 40, -170), (x + wd - 40, -10), (x + 40, -10)], LIGHT, jitter=0.4, alpha=90)
        k += 1
        x += wd + 6
    p.fill([(-500, 0), (1600, 0), (1600, 200), (-500, 200)], WALL_D, jitter=0, smooth=False)
    return p.done()


def pavement(seed=1221):
    """Kerb, paving slabs and the cobbled street at night. Origin = top-left of the paving."""
    p = Part(2100, 700, 500, 100, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 300), (-500, 300)], hexrgb("#1c2038"), jitter=0, smooth=False)
    p.fill([(700, 0), (1600, 0), (1600, 300), (400, 300)], hexrgb("#141830"), jitter=0.8)
    for x in range(-480, 1600, 150):
        p.ink([(x, 0), (x - 40, 300)], w=3, color=FINE, alpha=200, taper=(0.02, 0.02))
    p.ink([(-500, 150), (1600, 152)], w=3, color=FINE, alpha=200)
    p.ticks([(-490, 10), (1590, 10), (1590, 290), (-490, 290)], n=80, length=(5, 11), w=1.5, color=FINE, alpha=130)
    p.shape([(-520, 296), (1620, 296), (1620, 340), (-520, 340)], STEEL_D, w=4.5)                              # kerb
    p.fill([(-500, 340), (1600, 340), (1600, 700), (-500, 700)], RUBBER_D, jitter=0, smooth=False)
    for r in range(4):
        for c in range(14):
            cx, cy = -480 + c * 160 + (r % 2) * 80, 380 + r * 80
            p.ink(ellipse(cx, cy, 64, 26, 14)[:9], w=2.4, color=FINE, alpha=170)
    return p.done()


def gaslamp(seed=1231):
    p = Part(500, 1100, 250, 1000, seed=seed, pivot=(0, 0))
    p.shape([(-16, 0), (16, 0), (10, -700), (-10, -700)], STEEL_D, w=4.5)
    p.shape([(-40, 0), (40, 0), (30, -50), (-30, -50)], STEEL_D, w=4.5)
    p.shape([(-60, -700), (60, -700), (80, -830), (-80, -830)], STEEL_D, w=5)
    p.fill([(-50, -710), (50, -710), (66, -820), (-66, -820)], LIGHT, jitter=0.3)
    p.shape([(-90, -830), (90, -830), (0, -900)], STEEL_D, w=5)
    p.sparkle(-26, -790, 14)
    p.fill(ellipse(0, -770, 220, 220, 30), LIGHT, jitter=0, alpha=30)
    return p.done()


def shop_back(seed=1241):
    """Ruppert's at night: striped wallpaper, a panelled dado, shelves of shoe boxes, a row of shoes, a hanging lamp, a shop window."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1600, 90):                                       # wallpaper stripes with a dot between
        p.ink([(x, -100), (x + 2, 1100)], w=3, color=FINE, alpha=170, taper=(0.04, 0.04))
        for y in range(-40, 1100, 120):
            p.fill(ellipse(x + 45, y, 4, 4, 6), BLUE_D, jitter=0, alpha=180)
    p.shape([(-520, 1080), (1620, 1080), (1620, 1600), (-520, 1600)], WOOD, w=5)                        # panelled dado
    for x in range(-460, 1600, 250):
        p.shape([(x, 1130), (x + 190, 1130), (x + 190, 1500), (x, 1500)], WOOD_D, w=4)
    # shelves of boxes on the left, shoes on the top shelf
    for r, y in enumerate((200, 430, 660)):
        p.shape([(-480, y + 150), (700, y + 150), (700, y + 186), (-480, y + 186)], WOOD, w=5)
        for k in range(7):
            x = -460 + k * 168
            bw = 150
            col = BLUE if (k + r) % 2 else BLUE_D
            p.shape([(x, y + 20), (x + bw, y + 20), (x + bw, y + 150), (x, y + 150)], col, w=4.5)
            p.shape([(x - 6, y + 4), (x + bw + 6, y + 4), (x + bw + 6, y + 36), (x - 6, y + 36)], PALE_D, w=4)
            p.shape([(x + 40, y + 70), (x + bw - 40, y + 70), (x + bw - 40, y + 100), (x + 40, y + 100)], LIGHT, w=3.4)
    for k in range(5):                                                     # shoes on a rail
        x = -400 + k * 220
        p.shape([(x, -10), (x + 150, -10), (x + 170, 40), (x + 150, 66), (x - 10, 66), (x - 12, 24)], WOOD_D, w=4.5)
        p.ink([(x + 90, -6), (x + 120, 24)], w=3, color=BLUE_L)
    p.shape([(-480, 70), (700, 70), (700, 90), (-480, 90)], WOOD, w=5)
    win = [(960, 100), (1380, 100), (1380, 760), (960, 760)]               # window to Madison Street
    p.shape([(940, 80), (1400, 80), (1400, 780), (940, 780)], BLUE_D, w=5)
    p.fill(win, SKY, jitter=0.3)
    p.shape(ellipse(1280, 250, 40, 40, 22), PALE, w=3)
    p.ink([(1170, 100), (1170, 760)], w=6)
    p.ink([(960, 430), (1380, 430)], w=6)
    p.ink([(500, -100), (500, 180)], w=4)                                  # hanging lamp
    p.shape([(440, 180), (560, 180), (580, 290), (420, 290)], STEEL_D, w=4.5)
    p.fill([(452, 196), (548, 196), (562, 282), (438, 282)], LIGHT, jitter=0.3)
    p.sparkle(470, 214, 14)
    p.fill(ellipse(500, 250, 400, 340, 30), LIGHT, jitter=0, alpha=26)
    return p.done()


def counter(seed=1281):
    """The shop counter: polished top, a glass front with a shelf of shoes inside, brass rail."""
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for x in range(-200, 1240, 240):                                      # panelled front
        p.shape([(x, 150), (x + 200, 150), (x + 200, 560), (x, 560)], WOOD_D, w=4)
        p.sparkle(x + 30, 180, 8)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], LIGHT_D, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


def floor_front(seed=1271):
    p = Part(2100, 500, 500, 40, seed=seed)
    f = [(-500, 0), (1600, 0), (1600, 460), (-500, 460)]
    p.fill(f, RUBBER_D, jitter=0, smooth=False)
    p.fill([(700, 0), (1600, 0), (1600, 460), (400, 460)], WALL_D, jitter=0.8)
    for k in range(8):                                                   # herringbone-ish boards
        y = 60 + k * 54
        p.reseed(seed + k)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=3, taper=(0.02, 0.02))
    for x in range(-460, 1600, 180):
        p.ink([(x, 0), (x + 30, 460)], w=2.6, color=FINE, alpha=170)
    p.shape([(-520, -10), (1620, -10), (1620, 24), (-520, 24)], STEEL_D, w=4.5)
    return p.done()


def stage(seed=1301):
    p = Part(1700, 2300, 310, 180, seed=seed)
    p.fill([(-310, -180), (1390, -180), (1390, 2120), (-310, 2120)], brand.BLACK, jitter=0, smooth=False)
    p.fill(ellipse(540, 1480, 520, 120, 40), hexrgb("#15182a"), jitter=0)
    p.ink(ellipse(540, 1480, 520, 120, 40)[2:18], w=3, color=BLUE_D, alpha=200)
    return p.done()


def plinth(seed=1311):
    p = Part(1000, 900, 500, 60, seed=seed)
    p.shape([(-400, 20), (400, 20), (420, 840), (-420, 840)], hexrgb("#151827"), w=5)
    p.fill([(120, 10), (440, 10), (440, 860), (60, 860)], brand.BLACK, jitter=0.6)
    p.shape([(-420, -10), (420, -10), (420, 26), (-420, 26)], BLUE, w=4)
    p.ink([(-400, 2), (380, 0)], w=3, color=BLUE_L, wobble=0.3)
    return p.done()


def glow_pool(color, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), color, jitter=0)
    return p.done().blurred(120)


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def foot_print(p, x, y, s, col, w=4):
    """A flat footprint icon: a sole and five toes."""
    p.shape(ellipse(x, y + 20 * s, 46 * s, 90 * s, 22), col, w=w)
    for i, (dx, dy, r) in enumerate(((-44, -92, 18), (-18, -112, 13), (8, -112, 12), (32, -100, 11), (52, -80, 10))):
        p.shape(ellipse(x + dx * s, y + dy * s - 20 * s, r * s, r * s * 1.1, 10), col, w=w * 0.8)


def shoe(seed=1401):
    """A lace-up shoe, side on, toe to the right. Origin = centre of the sole."""
    p = Part(700, 500, 350, 280, seed=seed, pivot=(0, 0))
    upper = [(-280, -20), (-290, -160), (-200, -190), (-110, -160), (-60, -80), (60, -60), (200, -60), (290, -10), (300, 40), (-280, 40)]
    p.mask("sh", upper, jitter=0.4)
    p.fill(upper, hexrgb("#2d3a86"), jitter=0)
    p.fill([(-60, -80), (300, -60), (300, 40), (-40, 40)], BLUE_D, clip="sh", jitter=0.8, alpha=200)
    p.outline(upper, w=5.4, gaps=3)
    p.shape([(-290, 30), (310, 30), (320, 76), (-290, 76)], WOOD, w=5)                        # sole
    p.shape([(-290, 60), (-210, 60), (-210, 110), (-290, 110)], WOOD_D, w=4.5)                # heel
    for i in range(5):                                                                        # laces
        x = -50 + i * 50
        p.ink([(x, -70 + i * 3), (x + 40, -80 + i * 3)], w=4.5, color=LIGHT)
    p.ink([(150, -60), (220, -20), (270, -10)], w=3, color=BLUE_L, alpha=170)                  # toe cap seam
    p.sparkle(220, -44, 12)
    return p.done()


def shoebox(seed=1411):
    """A shoe box with its lid half off, a shoe inside. Origin = centre."""
    p = Part(800, 560, 400, 300, seed=seed, pivot=(0, 0))
    p.shape([(-300, -40), (300, -40), (320, 220), (-320, 220)], BLUE, w=6)
    p.fill([(60, -36), (310, -36), (322, 218), (10, 218)], BLUE_D, jitter=0.8, alpha=200)
    p.shape([(-220, 60), (220, 60), (220, 130), (-220, 130)], LIGHT, w=4)                      # label
    p.dash_row([(-170, 96), (170, 96)], spacing=15, length=8, w=3.4, color=BLUE_D, angle=1.4)
    p.shape([(-130, -150), (330, -190), (340, -90), (-120, -50)], BLUE_D, w=5)                 # lid tilted off
    p.shape([(-130, -150), (330, -190), (330, -170), (-130, -130)], BLUE, w=3.5)
    p.sparkle(250, -150, 12)
    return p.done()


def plate(seed=1421):
    """The arch support: a small curved metal plate under a stitched leather cover. Origin = centre."""
    p = Part(700, 460, 350, 230, seed=seed, pivot=(0, 0))
    shape_ = [(-280, 70), (-240, -10), (-130, -80), (20, -110), (160, -80), (260, 10), (300, 70), (200, 90), (100, 20), (0, -4), (-110, 24), (-200, 90)]
    p.shape([(x, y + 26) for x, y in shape_], STEEL_D, w=5)                                       # steel plate beneath
    p.mask("pl", shape_, jitter=0.4)
    p.fill(shape_, hexrgb("#c98f5d"), jitter=0)                                                   # tan leather
    p.fill([(0, -130), (320, -130), (320, 100), (60, 100)], hexrgb("#8f5b3d"), clip="pl", jitter=0.8, alpha=200)
    p.outline(shape_, w=5.4, gaps=3)
    p.dash_row([(-220, 40), (-120, -30), (20, -64), (160, -36), (240, 36)], spacing=12, length=6, w=2.6, color=FINE, angle=1.2)   # stitching
    p.sparkle(-40, -70, 16)
    return p.done()


def till(seed=1431):
    """A brass cash register with a bell on top. Origin = centre of the base."""
    p = Part(560, 640, 280, 460, seed=seed, pivot=(0, 0))
    p.shape([(-200, 0), (200, 0), (220, -90), (-220, -90)], LIGHT_D, w=5)
    p.shape([(-190, -90), (190, -90), (170, -250), (-170, -250)], LIGHT, w=5)
    p.fill([(30, -90), (190, -90), (170, -250), (10, -250)], LIGHT_D, jitter=0.7, alpha=200)
    for r in range(3):
        for c in range(5):
            p.fill(ellipse(-110 + c * 55, -140 - r * 36, 14, 12, 8), PALE if (r + c) % 2 else BLUE, jitter=0)
    p.shape([(-120, -250), (120, -250), (90, -380), (-90, -380)], hexrgb("#27337a"), w=4.5)
    p.shape(ellipse(0, -396, 34, 26, 14), LIGHT, w=4.5)
    p.sparkle(-20, -408, 10)
    return p.done()


def magazine(seed=1441):
    """A magazine cover: a big footprint and a band of title letters (dashes), plus a bone below. Origin = centre."""
    p = Part(620, 820, 310, 410, seed=seed, pivot=(0, 0))
    page = [(-260, -370), (260, -370), (270, 370), (-270, 370)]
    p.mask("pg", page)
    p.fill(page, PALE, jitter=0)
    p.fill([(60, -380), (280, -380), (280, 380), (20, 380)], PALE_D, clip="pg", jitter=0.8, alpha=170)
    p.outline(page, w=6, gaps=3)
    p.shape([(-260, -370), (260, -370), (260, -240), (-260, -240)], BLUE, w=5)
    p.dash_row([(-200, -305), (200, -305)], spacing=17, length=11, w=4.4, color=PALE, angle=1.4)
    foot_print(p, -60, 20, 1.6, LIGHT)
    p.dash_row([(-220, 250), (220, 250)], spacing=14, length=7, w=3.2, color=BLUE_D, angle=1.4)
    p.dash_row([(-220, 296), (120, 296)], spacing=14, length=7, w=3.2, color=STEEL_D, angle=1.4)
    p.sparkle(150, -170, 16)
    return p.done()


def banner(seed=1451):
    """A cloth banner strung across the street: a big footprint and painted dash letters. Origin = centre-top."""
    p = Part(1300, 600, 650, 60, seed=seed, pivot=(0, 0))
    cloth = [(-600, 0), (600, 10), (590, 330), (-590, 340)]
    p.mask("cl", cloth)
    p.fill(cloth, PALE, jitter=0)
    p.fill([(80, 0), (610, 10), (600, 330), (0, 340)], PALE_D, clip="cl", jitter=0.8, alpha=150)
    p.outline(cloth, w=6, gaps=3)
    p.shape([(-600, 0), (-560, 0), (-570, 340), (-590, 340)], BLUE, w=4)
    p.shape([(560, 6), (600, 10), (590, 330), (562, 334)], BLUE, w=4)
    foot_print(p, -430, 170, 0.8, LIGHT)
    foot_print(p, 430, 170, 0.8, LIGHT)
    p.dash_row([(-300, 120), (300, 120)], spacing=24, length=14, w=6.4, color=BLUE, angle=1.4)
    p.dash_row([(-240, 230), (240, 230)], spacing=24, length=14, w=6.4, color=BLUE_D, angle=1.4)
    p.ink([(-600, 0), (-640, -60)], w=4)
    p.ink([(600, 10), (640, -50)], w=4)
    p.sparkle(-150, 90, 14)
    return p.done()


def shelf_boxes(seed=1461):
    """A dusty shelf of shut boxes, one with the corner of a plate poking out, a cobweb, dust ticks. Origin = centre."""
    p = Part(1100, 640, 550, 360, seed=seed, pivot=(0, 0))
    p.shape([(-520, 160), (520, 160), (520, 210), (-520, 210)], WOOD, w=6)
    for k in range(5):
        x = -500 + k * 200
        col = BLUE if k % 2 else BLUE_D
        p.shape([(x, -130), (x + 180, -130), (x + 180, 160), (x, 160)], col, w=5)
        p.shape([(x - 8, -160), (x + 188, -160), (x + 188, -110), (x - 8, -110)], PALE_D, w=4)
        p.shape([(x + 40, -20), (x + 140, -20), (x + 140, 30), (x + 40, 30)], LIGHT, w=3.4)
        p.ticks([(x + 6, -150), (x + 176, -150), (x + 176, -112), (x + 6, -112)], n=8, length=(3, 8), w=1.6, color=STEEL_L, alpha=190)   # dust
    p.shape([(100, -168), (260, -190), (270, -150), (110, -128)], hexrgb("#c98f5d"), w=4)                 # the plate, tucked in the lid
    for k in range(4):                                                                                   # cobweb in the corner
        p.ink([(-520, -300), (-520 + 120 * math.cos(0.3 + k * 0.35), -300 + 120 * math.sin(0.3 + k * 0.35) + 60)], w=2.2, color=PALE_D, alpha=190)
    p.ink([(-440, -300), (-420, -250), (-380, -220)], w=2.2, color=PALE_D, alpha=190)
    p.ink([(-360, -300), (-340, -230), (-290, -190)], w=2.2, color=PALE_D, alpha=190)
    return p.done()


def homepage(stage_n: int, seed=1501):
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
        "heads": {w: {e: head(w, e) for e in ("neutral", "blink", "talk", "smug", "shock", "sad")} for w in CFG},
        "bodies": {w: body(w) for w in CFG},
        "arms": {w: arm(w) for w in CFG},
        "sky": night_sky(), "row": madison_row(), "pave": pavement(), "lamp": gaslamp(),
        "shop": shop_back(), "counter": counter(), "floor": floor_front(), "stage": stage(), "plinth": plinth(),
        "pool_light": glow_pool(LIGHT), "pool_ultra": glow_pool(BLUE), "pool_dim": glow_pool(BLUE_D, (520, 560)),
        "skel": [skeleton(n) for n in range(4)], "held": skeleton_held(),
        "shoe": shoe(), "box": shoebox(), "plate": plate(), "till": till(), "mag": magazine(), "banner": banner(),
        "shelf": shelf_boxes(), "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("sky", "row", "shop"):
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
    """One character: body, head (breathing, blinking), optionally a lit arm."""
    breathe = math.sin(t * 2 * math.pi / 3.1 + phase)
    sx = -1 if flip else 1
    bm = T(*at) @ Rot(lean) @ S(scale * sx, scale * (1 + 0.009 * breathe))
    if blinkable and expr in ("neutral", "smug") and ((t + phase) % 3.6) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.15 + phase)) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["bodies"][who], bm), Draw(P["heads"][who][expr], hm)]
    if arm_k:
        out.append(Draw(P["arms"][who], bm @ T(240, 150) @ Rot(arm_rot + 3 * math.sin(t * 2 + phase))))
    return out


def shop_set(P, t, blurred=False):
    return [Draw(P["shop_b"] if blurred else P["shop"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(500, 330), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.2))]


def street_set(P, t, blurred=False):
    sky, row = (P["sky_b"], P["row_b"]) if blurred else (P["sky"], P["row"])
    return [Draw(sky, T(0, 0), depth=0.25), Draw(row, T(0, 1130), depth=0.5),
            Draw(P["pool_dim"], T(560, 1200), depth=0.6, alpha=0.45), Draw(P["pave"], T(0, 1200), depth=0.9)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, location, items(t, k), cam_from, cam_to); each shot runs to the next one's start ═══════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 9 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def wt(line, word, n=1):
    ws = [w for w in VO["words"] if w["line"] == line and w["w"].lower().strip(".,?!:").startswith(word)]
    return ws[n - 1]["s"]


def shots(P):
    t_set = wt(0, "set")

    def floor(t=0):
        return [Draw(P["floor"], T(0, 1500), depth=1.0)]

    def s_open(t, k):                   # frame 0: bones on the counter, the manager frozen, Scholl with his coat open
        items = shop_set(P, t)
        items += person(P, "scholl", t, "smug", at=(220, 960), scale=0.86, phase=0.4, tilt=3, blinkable=False, arm_k=1, arm_rot=18 + 6 * math.sin(t * 3))
        items += person(P, "mgr", t, "shock", at=(880, 950), scale=0.8, flip=True, phase=2.2, blinkable=False, pop=pulse(k * 3, 0.04))
        items += [Draw(P["counter"], T(120, 1250), depth=1.0), Draw(P["pool_light"], T(560, 1240), depth=1.0, alpha=0.35),
                  Draw(P["skel"][0], T(560, 1250) @ Rot(-14) @ S(0.85), depth=1.0), Draw(P["till"], T(930, 1250) @ S(0.5), depth=1.0)]
        return items

    def s_skel_close(t, k):              # insert: the bones lit on the wood
        drop = spring(k * 3.0)
        return (shop_set(P, t, blurred=True) +
                [Draw(P["counter"], T(-60, 1380), depth=1.0), Draw(P["pool_light"], T(540, 1150), depth=1.0, alpha=0.4),
                 Draw(P["skel"][0], T(540, 1330 - (1 - drop) * 500) @ Rot(-14 + 6 * (1 - drop) + 2 * math.sin(t * 1.4)) @ S(1.25), depth=1.0)])

    def s_street(t, k):
        x = 80 + 620 * ease(k)
        items = street_set(P, t) + [Draw(P["lamp"], T(160, 1250), depth=0.9), Draw(P["lamp"], T(960, 1250), depth=0.9)]
        items += person(P, "scholl", t, "smug", at=(x, 1280), scale=0.5, blinkable=False, tilt=2 * math.sin(t * 6))
        return items

    def s_mgr_look(t, k):                # he looks at the skeleton, then at the man
        look = -4 if k < 0.5 else 4
        return (shop_set(P, t, blurred=True) +
                person(P, "mgr", t, "shock", at=(540, 900), tilt=look * spring(k * 3), blinkable=False, pop=pulse(k * 2, 0.04)) + floor())

    def s_scholl_hold(t, k):
        items = shop_set(P, t, blurred=True)
        items += person(P, "scholl", t, "smug", at=(380, 900), tilt=2, blinkable=False, pop=pulse(k * 2.2, 0.04))
        items += [Draw(P["floor"], T(0, 1500), depth=1.0), Draw(P["held"], T(800, 1300 - 40 * spring(k * 3)) @ Rot(8 + 3 * math.sin(t * 2)) @ S(0.95), depth=1.0)]
        return items

    def s_sell_wide(t, k):
        items = shop_set(P, t)
        items += person(P, "scholl", t, "talk" if talking(t, 2) else "neutral", at=(200, 960), scale=0.85, phase=1.2, tilt=-3)
        items += person(P, "cust", t, "neutral", at=(880, 950), scale=0.84, flip=True, phase=2.0)
        items += [Draw(P["counter"], T(120, 1250), depth=1.0), Draw(P["box"], T(540, 1180) @ S(0.55), depth=1.0), Draw(P["till"], T(960, 1260) @ S(0.5), depth=1.0)]
        return items

    def s_shoe(t, k):
        a = spring(k * 2.6)
        return (stage_set(P, t, "pool_ultra") +
                [Draw(P["shoe"], T(540, 1000 + (1 - a) * 900) @ Rot(-10 + 10 * a + 3 * math.sin(t * 1.6)) @ S(1.05), depth=1.0),
                 Draw(P["box"], T(560, 1420) @ Rot(2) @ S(0.8), depth=1.0)])

    def s_cust_sad(t, k):
        return (shop_set(P, t, blurred=True) +
                person(P, "cust", t, "sad", at=(540, 900), tilt=-3 * math.sin(k * 7), pop=pulse(k * 2.5, 0.03), blinkable=False) + floor())

    def s_plate(t, k):
        a = spring(k * 2.6)
        return (stage_set(P, t, "pool_light") +
                [Draw(P["plate"], T(540, 960 + (1 - a) * 900) @ Rot(-6 + 6 * a + 2 * math.sin(t * 1.5)) @ S(1.5), depth=1.0)])

    def s_cust_happy(t, k):
        items = shop_set(P, t)
        items += person(P, "cust", t, "smug", at=(240, 960), scale=0.85, phase=0.9, tilt=2, arm_k=1, arm_rot=-5 + 6 * math.sin(t * 3))
        items += person(P, "scholl", t, "smug", at=(860, 950), scale=0.84, flip=True, phase=2.1, blinkable=False)
        items += [Draw(P["counter"], T(120, 1250), depth=1.0), Draw(P["plate"], T(560, 1190) @ S(0.5), depth=1.0)]
        return items

    def s_box_shelf(t, k):
        sh = shop_set(P, t, blurred=True)
        return sh + [Draw(P["shelf"], T(540, 1080 + 30 * k) @ S(1.0 + 0.12 * k), depth=1.0), Draw(P["floor"], T(0, 1700), depth=1.0)]

    def s_scholl_talk(t, k):
        return (shop_set(P, t, blurred=True) +
                person(P, "scholl", t, "talk" if talking(t, 5) else "smug", at=(380, 900), tilt=2, lean=-1.5 * math.sin(k * 3), blinkable=False) +
                [Draw(P["floor"], T(0, 1500), depth=1.0), Draw(P["held"], T(800, 1300) @ Rot(8 + 5 * math.sin(k * 6)) @ S(0.95), depth=1.0)])

    def s_weight(t, k):
        n = min(3, 1 + int(k * 3.2))
        return (stage_set(P, t, "pool_ultra") +
                [Draw(P["skel"][n], T(540, 1300) @ Rot(-4 + 3 * math.sin(t * 1.3)) @ S(1.1), depth=1.0)])

    def s_demo_wide(t, k):
        items = shop_set(P, t)
        items += person(P, "scholl", t, "talk" if talking(t, 5) else "smug", at=(200, 960), scale=0.85, phase=1.2, tilt=-3, blinkable=False,
                        arm_k=1, arm_rot=14 + 10 * math.sin(k * 6))
        items += person(P, "mgr", t, "shock" if k < 0.5 else "smug", at=(880, 950), scale=0.8, flip=True, phase=2.2, blinkable=False)
        items += [Draw(P["counter"], T(120, 1250), depth=1.0), Draw(P["skel"][2 if k > 0.4 else 0], T(560, 1235) @ Rot(-12) @ S(0.6), depth=1.0)]
        return items

    def s_magazine(t, k):
        a = spring(k * 2.2)
        items = stage_set(P, t, "pool_ultra")
        items.append(Draw(P["mag"], T(700, 1000 + (1 - a) * 1000) @ Rot(14 - 4 * a) @ S(0.8), depth=1.0))
        items.append(Draw(P["mag"], T(400, 960 + (1 - spring(max(0, k - 0.15) * 2.2)) * 1100) @ Rot(-10 + 3 * math.sin(t * 1.4)) @ S(0.9), depth=1.0))
        return items

    def s_banner(t, k):
        items = street_set(P, t) + [Draw(P["lamp"], T(110, 1250), depth=0.9), Draw(P["lamp"], T(970, 1250), depth=0.9)]
        a = spring(k * 2.2)
        items.append(Draw(P["banner"], T(540, 520 + (1 - a) * -500 + 6 * math.sin(t * 2)) @ Rot(1.2 * math.sin(t * 1.8)) @ S(0.9), depth=1.0))
        items += person(P, "cust", t, "smug", at=(300, 1300), scale=0.5, phase=1.0, blinkable=False)
        items += person(P, "scholl", t, "smug", at=(760, 1300), scale=0.5, flip=True, phase=2.0, blinkable=False)
        return items

    def s_shelf_wide(t, k):
        items = shop_set(P, t)
        items += person(P, "mgr", t, "neutral", at=(820, 960), scale=0.82, flip=True, phase=1.6)
        items += [Draw(P["counter"], T(120, 1250), depth=1.0), Draw(P["shelf"], T(300, 780) @ S(0.55), depth=1.0), Draw(P["till"], T(960, 1260) @ S(0.5), depth=1.0)]
        return items

    def s_mgr_nod(t, k):
        return (shop_set(P, t, blurred=True) +
                person(P, "mgr", t, "smug" if k > 0.35 else "shock", at=(540, 900), tilt=2 * spring(k * 2), pop=pulse(k * 2, 0.04), blinkable=False) + floor())

    def s_skel_stage(t, k):
        return (stage_set(P, t, "pool_light") +
                [Draw(P["plinth"], T(540, 1530), depth=1.0),
                 Draw(P["skel"][3], T(540, 1300) @ Rot(-8 + 14 * k) @ S(1.1), depth=1.0)])

    def s_home(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_point(t, k):
        return (stage_set(P, t) + person(P, "scholl", t, "talk" if talking(t, 8) else "smug", at=(540, 840), arm_k=1, arm_rot=-60 + 24 * math.sin(k * 6), tilt=2) +
                [Draw(P["plinth"], T(540, 1270))])

    m = lambda i, f=0.5: L[i][0] + f * (L[i][1] - L[i][0])
    raw = [
        (0.0, "shop", s_open, (560, 1180, 1.0, 0), (600, 1230, 1.12, 0.5)),
        (2.5, "shop", s_skel_close, (540, 1100, 1.0, 0), (540, 1080, 1.14, -0.8)),
        (L[1][0], "street", s_street, (540, 1300, 1.0, 0), (540, 1280, 1.08, 0)),
        (m(1, 0.36), "shop", s_mgr_look, (540, 700, 1.8, 1), (540, 720, 1.95, -1)),
        (m(1, 0.7), "shop", s_scholl_hold, (540, 900, 1.5, -1), (540, 880, 1.65, 1)),
        (L[2][0], "shop", s_sell_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (m(2, 0.5), "stage", s_shoe, (540, 1100, 1.0, -2), (540, 1080, 1.2, 2)),
        (L[3][0], "shop", s_cust_sad, (540, 700, 1.8, -1), (540, 720, 1.95, 1)),
        (m(3, 0.5), "stage", s_plate, (540, 980, 1.0, 0), (540, 960, 1.2, 0)),
        (L[4][0], "shop", s_cust_happy, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (m(4, 0.5), "shop", s_box_shelf, (540, 1000, 1.0, 0), (540, 980, 1.14, -0.8)),
        (L[5][0], "shop", s_scholl_talk, (540, 900, 1.5, 1), (540, 880, 1.65, -1)),
        (m(5, 0.38), "stage", s_weight, (540, 1100, 1.0, 0), (540, 1080, 1.16, 0)),
        (m(5, 0.74), "shop", s_demo_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (L[6][0], "stage", s_magazine, (540, 1000, 1.0, 0), (540, 980, 1.15, 0)),
        (m(6, 0.5), "street", s_banner, (540, 900, 1.0, 0), (540, 940, 1.12, 0)),
        (L[7][0], "shop", s_shelf_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (m(7, 0.4), "shop", s_mgr_nod, (540, 700, 1.8, 1), (540, 720, 1.95, -1)),
        (m(7, 0.7), "stage", s_skel_stage, (540, 1100, 1.0, 0), (540, 1080, 1.14, 0)),
        (L[8][0], "stage", s_home, (540, 960, 1.0, 0), (540, 940, 1.12, 0)),
        (m(8, 0.5), "stage", s_point, (540, 740, 1.5, -1), (540, 730, 1.65, 1)),
    ]
    ends = [r[0] for r in raw[1:]] + [CTA_START]
    return [(r[0], e, r[2], r[3], r[4], r[1]) for r, e in zip(raw, ends)]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"bones", "skeleton", "counter", "1904.", "arch", "visible.", "shelf.", "shows", "magazines,", "foot", "pay", "weight", "sore"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 9]                     # the CTA card carries the last line
    for w in words:
        cur.append(w)
        end = w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13
        if end:
            out.append((cur[0]["s"], " ".join(f"*{x['w']}*" if x["w"].lower().strip(",") in KEY else x["w"] for x in cur)))
            cur = []
    if cur:
        out.append((cur[0]["s"], " ".join(x["w"] for x in cur)))
    return out


CAPS = chunks()
WHIP = 5 / FPS


def frame_at(P, SH, card, fin, t):
    if t >= CTA_START:
        return card.frame(t - CTA_START)
    i = max(j for j, s in enumerate(SH) if s[0] <= t)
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

