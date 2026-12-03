"""toon-05-michelin: "The tyre maker whose free book held up a workbench" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-05-michelin/story.md. Sources: sources/toon-05-michelin.md.
Voice: reels/toon-05-michelin/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Andre Michelin, his brother Edouard, a tyre dealer, a motorist) and new sets (the garage, the night road,
the print room, the stage). Light colour: jade.

Usage (from toon-render/toon):  python -P scenes/toon_05_michelin.py [stills|video]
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
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-05-michelin"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
STEEL, STEEL_L, STEEL_D = brand.STEEL, brand.STEEL_L, brand.STEEL_D
LIGHT = brand.LIGHTS["jade"]                                      # this story's one light colour
LIGHT_D = hexrgb("#1f7f4f")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161c2b"), hexrgb("#0f1320")
SKY = hexrgb("#0e1330")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
MOUTH = hexrgb("#d9576a")
RUBBER, RUBBER_D = hexrgb("#12142a"), hexrgb("#0a0b18")
# skins: (light, shade, highlight)
SK_ANDRE = (hexrgb("#efa088"), hexrgb("#9a5470"), hexrgb("#f7b59c"))
SK_EDOU = (hexrgb("#e3a07f"), hexrgb("#885070"), hexrgb("#f0b697"))
SK_DEAL = (hexrgb("#d6977a"), hexrgb("#7d4a68"), hexrgb("#e6ad92"))
SK_DRIVE = (hexrgb("#ebb095"), hexrgb("#905572"), hexrgb("#f5c4ab"))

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
# André: bald egg of a head, round pince-nez, waxed handlebar moustache, high white collar.
# Édouard: wavy hair, full dark beard, soft round face.  Dealer: flat cap, huge nose, heavy jowls.
# Motorist: cap with goggles pushed up, drooping moustache.

CFG = {
    "andre": dict(sk=SK_ANDRE, fw=146, jw=100, hair="bald", hair_col=STEEL_D, hair_d=STEEL_D, nose=(44, 30), brow=1.2,
                  stache="handle", glasses=True, ears=38, seed=1011),
    "edou": dict(sk=SK_EDOU, fw=156, jw=116, hair="wave", hair_col=hexrgb("#2b3470"), hair_d=hexrgb("#1b2252"),
                 nose=(46, 26), brow=1.0, stache="beard", glasses=False, ears=26, seed=1041),
    "dealer": dict(sk=SK_DEAL, fw=172, jw=134, hair="cap", hair_col=hexrgb("#3a3f66"), hair_d=hexrgb("#262a4a"),
                   nose=(78, 40), brow=1.4, stache=None, glasses=False, ears=34, seed=1071),
    "driver": dict(sk=SK_DRIVE, fw=138, jw=92, hair="cap", hair_col=hexrgb("#3b4a8c"), hair_d=hexrgb("#27326a"),
                   nose=(50, 24), brow=1.1, stache="droop", glasses=False, ears=28, seed=1101),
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
    if who in ("dealer", "andre"):
        p.ink([(-fw * 0.62, -170), (-fw * 0.55, -110), (-fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)      # jowl folds
        p.ink([(fw * 0.62, -170), (fw * 0.55, -110), (fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)
    p.outline(face, w=5.4, gaps=3)
    return p.done()

COAT = {  # (cloth, shade, sleeve)
    "andre": (hexrgb("#1b2a73"), hexrgb("#121b4d")),
    "edou": (hexrgb("#4a5688"), hexrgb("#2f3860")),
    "dealer": (hexrgb("#5b5f7e"), hexrgb("#3c3f5a")),
    "driver": (hexrgb("#6f7898"), hexrgb("#474e6e")),
}


def body(who: str, seed=0):
    """Torso from the neck down, ending near the waist (furniture hides the rest). Pivot = neck."""
    p = Part(860, 1000, 430, 100, seed=seed or CFG[who]["seed"] + 100, pivot=(0, 0))
    sk, sk_d, _ = CFG[who]["sk"]
    col, col_d = COAT[who]
    width = {"andre": 280, "edou": 300, "dealer": 330, "driver": 270}[who]
    p.shape([(-52, -34), (52, -34), (62, 56), (-62, 56)], sk_d, w=4)
    coat = [(-50, 14), (-width * 0.6, 64), (-width * 0.92, 170), (-width, 940), (width, 940), (width * 0.92, 170), (width * 0.6, 64), (50, 14)]
    p.mask("coat", coat)
    p.fill(coat, col, jitter=0)
    p.fill([(70, -10), (340, -10), (340, 960), (30, 960), (110, 330)], col_d, clip="coat", jitter=1.0)
    p.outline(coat, w=5.4, gaps=3)
    if who == "andre":                                                    # frock coat, stiff white collar, watch chain
        for sx in (-1, 1):
            p.shape([(sx * 54, 14), (sx * 170, 70), (sx * 190, 170), (sx * 100, 400), (sx * 84, 320)], col, w=4.5)
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 440), (-84, 320)], PALE, w=4.5)                   # shirt front
        p.shape([(-90, 6), (-20, 34), (-20, 74), (-90, 52)], PALE, w=4)                                # collar wings
        p.shape([(90, 6), (20, 34), (20, 74), (90, 52)], PALE, w=4)
        p.shape([(-30, 70), (30, 70), (22, 150), (0, 164), (-22, 150)], LIGHT, w=4)                    # silk tie
        p.ink([(-90, 330), (-30, 350), (40, 330), (110, 300)], w=4.5, color=LIGHT_D)                  # watch chain
        p.fill(ellipse(110, 300, 14, 14, 10), LIGHT, jitter=0)
        p.sparkle(112, 296, 10)
        for y in (330, 400):
            p.fill(ellipse(0, y, 11, 11, 10), BLUE_L, jitter=0)
    elif who == "edou":                                                   # tweed with a real check, scarf
        for x in range(-290, 300, 50):
            p.ink([(x, 90), (x, 930)], w=3, color=BLUE_L, alpha=120, taper=(0.05, 0.05))
        for y in range(190, 930, 64):
            p.ink([(-290, y), (290, y)], w=3, color=BLUE_L, alpha=120, taper=(0.05, 0.05))
        p.shape([(-150, 50), (150, 50), (130, 170), (0, 230), (-130, 170)], PALE, w=4.5)
        p.dash_row([(-120, 90), (0, 120), (120, 90)], spacing=9, length=5, w=2, color=BLUE_D, angle=1.4)
    elif who == "dealer":                                                 # rolled shirt, leather apron with a tool pocket
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 400), (-84, 320)], PALE, w=4.5)
        ap = [(-190, 220), (190, 220), (210, 940), (-210, 940)]
        p.shape(ap, WOOD, w=5.4)
        p.fill([(40, 230), (200, 230), (210, 940), (10, 940)], WOOD_D, jitter=0.8, alpha=200)
        p.shape([(-120, 480), (120, 480), (120, 620), (-120, 620)], WOOD_D, w=4)                          # pocket
        for k, x in enumerate((-70, -10, 50)):
            p.ink([(x, 480), (x + 6, 380)], w=11, color=STEEL_L if k % 2 else LIGHT_D)                    # tools poking out
        p.ink([(-150, 220), (-60, 130)], w=6)
        p.ink([(150, 220), (60, 130)], w=6)
        p.ticks(ap, n=26, length=(6, 12), w=1.6, color=FINE, alpha=150)
    else:                                                                 # long motoring duster, buckled belt
        p.shape([(-54, 14), (54, 14), (70, 700), (-70, 700)], col_d, w=4.5)
        for sx in (-1, 1):
            p.shape([(sx * 54, 14), (sx * 200, 80), (sx * 180, 190), (sx * 80, 120)], STEEL_L, w=4.5)       # wide collar
        for y in (260, 400, 540):
            p.fill(ellipse(0, y, 14, 14, 10), STEEL_L, jitter=0)
            p.ink([(-24, y), (24, y)], w=3)
        p.shape([(-250, 640), (250, 640), (250, 690), (-250, 690)], WOOD_D, w=4.5)
        p.shape([(-30, 636), (30, 636), (30, 694), (-30, 694)], LIGHT_D, w=4)
        p.dash_row([(-240, 150), (-230, 620)], spacing=14, length=7, w=2, color=BLUE_L, angle=1.2)
    return p.done()


def arm(who: str, prop: str | None = None, seed=0):
    """Lit arm reaching forward from the shoulder (pivot), holding `prop` (book | None)."""
    seed = seed or CFG[who]["seed"] + 200
    sk = CFG[who]["sk"]
    sleeve_c = COAT[who][0]
    p = Part(640, 560, 150, 150, seed=seed, pivot=(0, 0))
    p.shape(tube([(0, 0), (90, 120), (200, 170), (330, 160)], [120, 108, 94, 84]), sleeve_c, w=4.8)
    p.fill(tube([(150, 150), (330, 164)], [34, 28]), BLUE_D, jitter=0.5, alpha=200)
    p.shape([(318, 124), (372, 118), (390, 198), (328, 208)], PALE, w=4)                  # cuff
    p.shape([(366, 126), (404, 120), (414, 196), (372, 202)], sk[0], w=4)
    if prop == "book":                                                    # the guide, held out
        p.shape([(400, -40), (500, -50), (512, 100), (410, 112)], BLUE, w=4.5)
        p.shape([(404, -34), (418, -36), (428, 106), (412, 108)], BLUE_D, w=3)
        p.shape([(440, 20), (500, 14), (502, 50), (442, 58)], LIGHT, w=3.5)
        p.sparkle(470, -20, 10)
    fingers(p, 392, 118, 4, 74, 22, sk, lit=True)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def night_sky(seed=1201):
    p = Part(2100, 1500, 500, 100, seed=seed)
    p.fill([(-500, -100), (1600, -100), (1600, 1400), (-500, 1400)], SKY, jitter=0, smooth=False)
    p.reseed(seed + 1)
    for _ in range(50):
        x, y = p.rng.random() * 1900 - 400, p.rng.random() * 800
        p.fill(ellipse(x, y, 2.5, 2.5, 6), PALE, jitter=0, alpha=int(110 + 120 * p.rng.random()))
    p.shape(ellipse(240, 360, 66, 66, 30), PALE, w=3)                      # the moon
    p.fill(ellipse(262, 346, 22, 22, 12), PALE_D, jitter=0.3, alpha=120)
    p.fill(ellipse(240, 360, 190, 190, 40), BLUE, jitter=0, alpha=26)
    return p.done()


def hills(seed=1211):
    """Far hills and a hill village of lit windows (Auvergne at night)."""
    p = Part(2100, 900, 500, 700, seed=seed)
    far = [(-500, 0)]
    for i in range(13):
        far.append((-500 + i * 175, -200 - 90 * math.sin(i * 0.9) - 40 * math.sin(i * 2.3)))
    far += [(1600, 0)]
    p.shape(far, WALL, w=4)
    near = [(-500, 0)]
    for i in range(10):
        near.append((-500 + i * 240, -90 - 50 * math.sin(i * 1.4 + 1)))
    near += [(1600, 0)]
    p.shape(near, WALL_D, w=4)
    for x in range(-300, 1500, 190):                                      # cottages with lit windows
        h = 70 + (x * 7) % 40
        p.shape([(x, -40), (x + 110, -40), (x + 110, -40 - h), (x + 55, -60 - h), (x, -40 - h)], WALL, w=3.5)
        p.fill([(x + 24, -80), (x + 44, -80), (x + 44, -56), (x + 24, -56)], LIGHT, jitter=0.2)
    p.fill([(-500, 0), (1600, 0), (1600, 180), (-500, 180)], WALL_D, jitter=0, smooth=False)
    return p.done()


def road_front(seed=1221):
    """A country road at night: verge, ruts, a white-washed milestone and a signpost with arms. Origin = top-left."""
    p = Part(2100, 700, 500, 100, seed=seed)
    verge = [(-500, 0), (1600, 0), (1600, 140), (-500, 140)]
    p.fill(verge, WALL_D, jitter=0, smooth=False)
    p.ticks([(-490, 20), (1590, 20), (1590, 120), (-490, 120)], n=90, length=(6, 14), w=1.6, color=FINE, alpha=150)
    road = [(-500, 140), (1600, 140), (1600, 520), (-500, 520)]
    p.fill(road, hexrgb("#1c2038"), jitter=0, smooth=False)
    p.fill([(700, 140), (1600, 140), (1600, 520), (400, 520)], hexrgb("#141830"), jitter=0.8)
    for k in range(10):
        x = -460 + k * 220
        p.ink([(x, 330), (x + 110, 332)], w=7, color=PALE_D, alpha=200, taper=(0.1, 0.1))                # dashes
    p.ticks([(-490, 160), (1590, 160), (1590, 510), (-490, 510)], n=120, length=(5, 12), w=1.5, color=FINE, alpha=130)
    p.shape([(-520, 130), (1620, 130), (1620, 156), (-520, 156)], STEEL_D, w=4.5)
    p.fill([(-500, 520), (1600, 520), (1600, 700), (-500, 700)], RUBBER_D, jitter=0, smooth=False)
    return p.done()


def signpost(seed=1231):
    p = Part(420, 760, 210, 700, seed=seed, pivot=(0, 0))
    p.shape([(-14, 0), (14, 0), (10, -600), (-10, -600)], STEEL_D, w=4.5)
    for i, (y, d) in enumerate(((-560, 1), (-470, -1))):
        arm_ = [(0, y - 30), (d * 170, y - 30), (d * 210, y), (d * 170, y + 30), (0, y + 30)]
        p.shape(arm_, PALE if i == 0 else PALE_D, w=4.5)
        p.dash_row([(d * 20, y), (d * 150, y)], spacing=14, length=7, w=2.4, color=BLUE_D, angle=1.4)
    p.sparkle(60, -586, 10)
    return p.done()


def garage_back(seed=1241):
    """The tyre dealer's shop at night: plank wall, a shelf of tyres, a lantern, a window to the moon."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1600, 130):                                      # vertical planks
        p.ink([(x, -100), (x + 3, 1560)], w=3.2, color=FINE, alpha=190, taper=(0.04, 0.04))
    p.ticks([(-490, -80), (1590, -80), (1590, 1500), (-490, 1500)], n=140, length=(6, 14), w=1.6, color=FINE, alpha=130)
    win = [(940, 120), (1360, 120), (1360, 640), (940, 640)]
    p.shape([(920, 100), (1380, 100), (1380, 660), (920, 660)], BLUE_D, w=5)
    p.fill(win, SKY, jitter=0.3)
    p.shape(ellipse(1260, 260, 42, 42, 22), PALE, w=3)
    p.ink([(1150, 120), (1150, 640)], w=6)
    p.ink([(940, 380), (1360, 380)], w=6)
    for r, y in enumerate((300, 640)):                                    # two shelves of stacked tyres
        p.shape([(-460, y + 150), (760, y + 150), (760, y + 190), (-460, y + 190)], WOOD, w=5)
        for k in range(5):
            cx = -360 + k * 220
            p.shape(ellipse(cx, y + 20, 108, 128, 24), RUBBER, w=5)
            p.shape(ellipse(cx, y + 20, 56, 70, 18), WALL_D, w=4)
            p.sparkle(cx - 60, y - 50, 10)
    # hanging lantern with a jade glow
    p.ink([(500, -100), (500, 180)], w=4)
    p.shape([(450, 180), (550, 180), (560, 300), (440, 300)], STEEL_D, w=4.5)
    p.fill([(462, 196), (538, 196), (546, 290), (454, 290)], LIGHT, jitter=0.3)
    p.sparkle(480, 214, 14)
    p.fill(ellipse(500, 250, 380, 330, 30), LIGHT, jitter=0, alpha=26)
    return p.done()


def bench(seed=1251, tilt=0):
    """The workbench: a thick slab on stout legs. The right leg stands on a stack of little guides. Origin = top-left of slab."""
    p = Part(1700, 900, 300, 60, seed=seed)
    top = [(-240, 0), (1360, 0), (1380, 80), (-260, 80)]
    p.shape(top, WOOD, w=6)
    p.fill([(520, 4), (1360, 4), (1376, 76), (380, 76)], WOOD_D, jitter=0.8, alpha=200)
    p.ticks(top, n=30, length=(8, 16), w=1.8, angle=0.03, color=FINE, alpha=170)
    p.shape([(-240, 80), (1360, 80), (1340, 150), (-220, 150)], WOOD_D, w=5)
    p.shape([(-200, 150), (-110, 150), (-110, 700), (-200, 700)], WOOD, w=5)             # left leg (full length)
    p.shape([(1200, 150), (1290, 150), (1290, 560), (1200, 560)], WOOD, w=5)             # right leg (short)
    p.ink([(-110, 560), (1200, 540)], w=5, color=FINE)
    for i in range(6):                                                   # the stack of guides under the right leg
        y = 560 + i * 24
        dx = (3, -5, 4, -3, 5, -2)[i]
        p.shape([(1120 + dx, y), (1370 + dx, y), (1374 + dx, y + 24), (1116 + dx, y + 24)], BLUE if i % 2 == 0 else BLUE_D, w=3.8)
        p.ink([(1130 + dx, y + 12), (1360 + dx, y + 12)], w=2.4, color=LIGHT, alpha=220)
    p.sparkle(1180, 570, 12)
    return p.done()


def vise_and_tools(seed=1261):
    """Things on the bench top (drawn above the slab): a vice, a wrench, a pump."""
    p = Part(900, 380, 200, 300, seed=seed, pivot=(0, 0))
    p.shape([(0, 0), (140, 0), (150, -90), (-10, -90)], STEEL_D, w=4.5)
    p.shape([(-30, -90), (170, -90), (170, -120), (-30, -120)], STEEL, w=4.5)
    p.ink([(150, -60), (260, -80)], w=9, color=STEEL_L)
    p.shape(ellipse(270, -82, 18, 18, 10), STEEL_L, w=4)
    p.ink([(380, -10), (560, -40)], w=20, color=STEEL_L, taper=(0.1, 0.1))
    p.shape(ellipse(580, -42, 34, 30, 14), STEEL_L, w=4.5)
    p.fill(ellipse(582, -42, 14, 12, 10), WALL_D, jitter=0)
    p.sparkle(396, -20, 10)
    return p.done()


def floor_front(seed=1271):
    p = Part(2100, 500, 500, 40, seed=seed)
    f = [(-500, 0), (1600, 0), (1600, 460), (-500, 460)]
    p.fill(f, RUBBER_D, jitter=0, smooth=False)
    p.fill([(700, 0), (1600, 0), (1600, 460), (400, 460)], WALL_D, jitter=0.8)
    for k in range(8):
        y = 60 + k * 54
        p.reseed(seed + k)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=3, taper=(0.02, 0.02))
    p.shape([(-520, -10), (1620, -10), (1620, 24), (-520, 24)], STEEL_D, w=4.5)
    return p.done()


def counter(seed=1281):
    """The dealer's counter: planks, a brass edge, ticks."""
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
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], LIGHT_D, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


def print_back(seed=1291):
    """The print room: dark wall, a big iron press with a flywheel, racks of paper, a jade work lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for row, y in enumerate(range(0, 700, 110)):                         # brick courses
        p.reseed(seed + row)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=2.8, taper=(0.02, 0.02))
    # the press
    p.shape([(60, 260), (700, 260), (700, 760), (60, 760)], STEEL_D, w=6)
    p.fill([(380, 260), (700, 260), (700, 760), (300, 760)], BLUE_D, jitter=0.8, alpha=170)
    p.shape([(120, 330), (640, 330), (640, 480), (120, 480)], STEEL, w=5)
    p.shape(ellipse(840, 480, 190, 190, 30), STEEL_D, w=6)                      # flywheel
    p.shape(ellipse(840, 480, 140, 140, 26), STEEL, w=4)
    for a in range(0, 360, 60):
        p.ink([(840, 480), (840 + 170 * math.cos(math.radians(a)), 480 + 170 * math.sin(math.radians(a)))], w=8, taper=(0.1, 0.1))
    p.fill(ellipse(840, 480, 30, 30, 12), LIGHT, jitter=0)
    p.sparkle(760, 400, 16)
    p.shape([(180, 520), (580, 520), (580, 700), (180, 700)], WOOD, w=4.5)       # paper tray
    for k in range(4):
        p.shape([(190, 640 - k * 28), (570, 636 - k * 28), (570, 664 - k * 28), (190, 668 - k * 28)], PALE if k % 2 else PALE_D, w=3.5)
    # paper racks on the left
    for r, y in enumerate((120, 320, 520)):
        p.shape([(-460, y + 120), (-60, y + 120), (-60, y + 150), (-460, y + 150)], WOOD, w=5)
        for k in range(4):
            p.shape([(-440 + k * 100, y + 20), (-370 + k * 100, y + 20), (-370 + k * 100, y + 120), (-440 + k * 100, y + 120)],
                    BLUE if (k + r) % 2 else BLUE_D, w=4)
    p.ink([(1200, -100), (1200, 220)], w=4)
    p.shape([(1130, 220), (1270, 220), (1250, 300), (1150, 300)], LIGHT_D, w=4.5)
    p.fill(ellipse(1200, 340, 300, 280, 30), LIGHT, jitter=0, alpha=30)
    p.sparkle(1180, 240, 12)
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

def guide_closed(seed=1401):
    """The little guide: ultramarine cover, jade band, a dash-row title, a sparkle. Origin = centre."""
    p = Part(520, 700, 260, 350, seed=seed, pivot=(0, 0))
    page = [(-200, -300), (200, -300), (210, 300), (-210, 300)]
    p.mask("pg", page)
    p.fill(page, BLUE, jitter=0)
    p.fill([(40, -310), (220, -310), (220, 310), (0, 310)], BLUE_D, clip="pg", jitter=0.8, alpha=200)
    p.outline(page, w=6, gaps=3)
    p.shape([(-200, -300), (-170, -300), (-176, 300), (-210, 300)], BLUE_D, w=4)               # spine
    p.shape([(-130, -200), (150, -200), (150, -90), (-130, -90)], LIGHT, w=5)
    p.dash_row([(-100, -145), (120, -145)], spacing=16, length=9, w=3.5, color=BLUE_D, angle=1.4)
    p.shape(ellipse(10, 90, 78, 78, 24), PALE, w=5)                                           # a little tyre on the cover
    p.shape(ellipse(10, 90, 36, 36, 16), BLUE, w=4)
    p.ticks(ellipse(10, 90, 78, 78, 24), n=14, length=(6, 12), w=2, color=BLUE_D)
    p.sparkle(-120, -250, 18)
    return p.done()


def guide_open(n: int, seed=1411):
    """The open guide: left page a road map, right page a spanner and a bed; icons appear one by one (n = 0..3)."""
    p = Part(1100, 760, 550, 380, seed=seed, pivot=(0, 0))
    left = [(-520, -330), (-10, -340), (-10, 330), (-520, 320)]
    right = [(10, -340), (520, -330), (520, 320), (10, 330)]
    p.shape(left, PALE, w=6)
    p.shape(right, PALE, w=6)
    p.fill([(-200, -330), (-10, -340), (-10, 330), (-250, 320)], PALE_D, jitter=0.8, alpha=130)
    p.ink([(0, -340), (0, 330)], w=7)
    for y in range(-260, 260, 46):
        p.ink([(-480, y), (-60, y + 2)], w=2.4, color=STEEL_L, alpha=140)
        p.ink([(50, y), (480, y + 2)], w=2.4, color=STEEL_L, alpha=140)
    if n >= 1:                                                           # a road map: a winding road, a river, two towns
        p.ink([(-470, 200), (-330, 80), (-250, 130), (-150, -40), (-60, -90)], w=14, color=LIGHT_D)
        p.ink([(-470, -200), (-360, -120), (-300, -190), (-120, -150)], w=8, color=BLUE_L)
        for x, y in ((-330, 80), (-150, -40)):
            p.shape(ellipse(x, y, 28, 28, 14), LIGHT, w=4.5)
        p.sparkle(-320, 70, 12)
    if n >= 2:                                                           # a spanner
        p.ink([(110, 160), (330, -40)], w=34, color=STEEL_D, taper=(0.1, 0.1))
        p.shape(ellipse(350, -60, 62, 54, 16), STEEL_D, w=5)
        p.fill(ellipse(360, -66, 26, 22, 10), PALE, jitter=0)
        p.sparkle(190, 100, 12)
    if n >= 3:                                                           # a bed under a roof (somewhere to sleep)
        p.shape([(100, 250), (440, 250), (440, 310), (100, 310)], LIGHT_D, w=4.5)
        p.shape([(110, 190), (300, 190), (300, 252), (110, 252)], PALE, w=4.5)
        p.shape(ellipse(140, 170, 34, 26, 12), PALE_D, w=4)
        p.sparkle(250, 205, 10)
    return p.done()


def tyre(wear: int = 0, seed=1421):
    """A motor-car tyre, side on: black rubber with tread ticks, a spoked wheel. wear=1: bald patch and a crack. Origin = hub."""
    p = Part(560, 560, 280, 280, seed=seed, pivot=(0, 0))
    p.shape(ellipse(0, 0, 250, 250, 40), RUBBER, w=6)
    p.fill(ellipse(40, 40, 230, 230, 40), RUBBER_D, jitter=0.6, alpha=200)
    p.ticks(ellipse(0, 0, 232, 232, 40), n=60, length=(8, 16), w=2.4, color=STEEL, alpha=200)
    p.shape(ellipse(0, 0, 150, 150, 32), WOOD, w=5)
    p.shape(ellipse(0, 0, 118, 118, 28), STEEL, w=4)
    for a in range(0, 360, 36):
        p.ink([(0, 0), (112 * math.cos(math.radians(a)), 112 * math.sin(math.radians(a)))], w=5, taper=(0.1, 0.1))
    p.shape(ellipse(0, 0, 30, 30, 14), LIGHT, w=4.5)
    p.sparkle(-22, -22, 12)
    if wear:
        p.shape([(150, 120), (220, 90), (240, 150), (190, 200), (130, 180)], STEEL_L, w=4)
        p.ink([(160, 140), (230, 126)], w=3, color=FINE)
        p.ink([(150, 164), (206, 176)], w=3, color=FINE)
        p.ink([(-230, -40), (-200, -20), (-215, 10)], w=4, color=STEEL_L)
    return p.done()


def car(seed=1431):
    """An open motor-car of 1900, side on: tall spoked wheels, a bench seat, a brass lamp. Origin = middle of the axles."""
    p = Part(1000, 600, 500, 380, seed=seed, pivot=(0, 0))
    body = [(-330, -10), (330, -10), (360, -70), (260, -110), (-120, -100), (-330, -100)]
    p.shape(body, BLUE, w=6)
    p.fill([(60, -100), (360, -70), (330, -10), (20, -10)], BLUE_D, jitter=0.6, alpha=200)
    p.shape([(-330, -100), (-60, -100), (-60, -230), (-330, -230)], hexrgb("#27337a"), w=5)              # seat back
    p.shape([(-80, -110), (180, -110), (180, -150), (-80, -150)], WOOD, w=4.5)
    p.ink([(-80, -230), (-80, -380)], w=8)                                                              # steering column
    p.ink([(-120, -380), (-40, -380)], w=9)
    p.shape(ellipse(380, -90, 24, 30, 12), LIGHT, w=4.5)                                                 # brass lamp
    p.fill(ellipse(470, -90, 120, 100, 20), LIGHT, jitter=0, alpha=40)
    p.sparkle(372, -102, 12)
    for cx, r in ((-220, 150), (240, 124)):
        p.shape(ellipse(cx, 0, r, r, 32), RUBBER, w=5.5)
        p.shape(ellipse(cx, 0, r - 26, r - 26, 28), WOOD, w=3.5)
        p.shape(ellipse(cx, 0, r - 44, r - 44, 24), STEEL, w=3.5)
        for a in range(0, 360, 30):
            p.ink([(cx, 0), (cx + (r - 40) * math.cos(math.radians(a)), (r - 40) * math.sin(math.radians(a)))], w=3.6, taper=(0.1, 0.1))
        p.fill(ellipse(cx, 0, 14, 14, 8), LIGHT, jitter=0)
    return p.done()


def booklet_flat(seed=1441):
    """One loose guide, flat on the floor or flying: small, for throwing and stacking. Origin = centre."""
    p = Part(220, 280, 110, 140, seed=seed, pivot=(0, 0))
    p.shape([(-90, -120), (90, -120), (96, 120), (-96, 120)], BLUE, w=4.5)
    p.shape([(-90, -120), (-72, -120), (-78, 120), (-96, 120)], BLUE_D, w=3)
    p.shape([(-56, -80), (64, -80), (64, -30), (-56, -30)], LIGHT, w=3.5)
    p.sparkle(-50, -100, 9)
    return p.done()


def tower(seed=1451):
    """A tall tower of bundled guides, taller than a man: rows of blue bundles tied with jade string. Origin = bottom centre."""
    p = Part(700, 1500, 350, 1440, seed=seed, pivot=(0, 0))
    for r in range(12):
        y = -r * 112
        dx = (6, -8, 10, -6, 8, -10, 5, -7, 9, -5, 7, -9)[r]
        w_ = 300 - r * 4
        p.shape([(-w_ + dx, y - 110), (w_ + dx, y - 110), (w_ + 6 + dx, y), (-w_ - 6 + dx, y)], BLUE if r % 2 == 0 else BLUE_D, w=4.5)
        p.ink([(-w_ + 30 + dx, y - 56), (w_ - 30 + dx, y - 56)], w=3, color=BLUE_L, alpha=160)
        p.ink([(-60 + dx, y - 110), (-60 + dx, y)], w=7, color=LIGHT)
        p.ink([(60 + dx, y - 110), (60 + dx, y)], w=7, color=LIGHT)
    p.sparkle(-200, -1200, 18)
    return p.done()


def pad(seed=1461):
    """A tear-off calendar pad: a block of pages, a binding strip. Origin = centre."""
    p = Part(620, 720, 310, 360, seed=seed, pivot=(0, 0))
    p.shape([(-240, -300), (240, -300), (250, 300), (-250, 300)], PALE, w=6)
    p.shape([(-240, -300), (240, -300), (240, -190), (-240, -190)], BLUE, w=5)
    for x in (-150, 0, 150):
        p.shape(ellipse(x, -300, 14, 16, 10), STEEL_D, w=3.5)
    p.shape(ellipse(0, 0, 100, 100, 24), PALE_D, w=4)                    # a clock face on the page
    p.ink([(0, 0), (0, -70)], w=7)
    p.ink([(0, 0), (50, 20)], w=7)
    for a in range(0, 360, 30):
        p.ink([(80 * math.cos(math.radians(a)), 80 * math.sin(math.radians(a))), (94 * math.cos(math.radians(a)), 94 * math.sin(math.radians(a)))], w=3.5)
    p.dash_row([(-180, 200), (180, 200)], spacing=16, length=8, w=3, color=BLUE_D, angle=1.4)
    return p.done()


def page_leaf(seed=1471):
    p = Part(500, 600, 250, 300, seed=seed, pivot=(0, 0))
    p.shape([(-220, -260), (210, -270), (230, 250), (-210, 260)], PALE, w=5)
    p.shape(ellipse(0, 0, 90, 90, 24), PALE_D, w=4)
    p.ink([(0, 0), (0, -60)], w=6)
    p.ink([(0, 0), (44, 20)], w=6)
    return p.done()


def price_tag(seed=1481):
    """A hanging price tag: seven jade tally marks, and a short string. Origin = the hole."""
    p = Part(520, 700, 260, 120, seed=seed, pivot=(0, 0))
    p.ink([(0, -100), (0, 0)], w=5)
    tag = [(-190, 10), (190, 10), (210, 420), (-210, 420)]
    p.shape([(-60, -20), (60, -20), (200, 20), (-200, 20)], LIGHT_D, w=4)
    p.shape(tag, PALE, w=6)
    p.fill([(40, 20), (200, 20), (210, 420), (10, 420)], PALE_D, jitter=0.7, alpha=190)
    p.shape(ellipse(0, 60, 22, 22, 12), WALL_D, w=4)
    for i in range(7):
        x = -140 + i * 46
        p.ink([(x, 140), (x + 3, 330)], w=14, color=BLUE, taper=(0.1, 0.1))
    p.ink([(-170, 300), (170, 170)], w=6, color=LIGHT_D)
    p.sparkle(-150, 40, 12)
    return p.done()


def coins(n=5, seed=1491):
    p = Part(500, 500, 250, 400, seed=seed, pivot=(0, 0))
    for stack, x in enumerate((-100, 70)):
        h = n if stack == 0 else max(1, n - 2)
        for i in range(h):
            y = -i * 34
            p.shape([(x - 80, y), (x + 80, y), (x + 80, y - 30), (x - 80, y - 30)], LIGHT_D, w=3.5)
            p.shape(ellipse(x, y - 30, 80, 20, 20), LIGHT, w=3.5)
        p.sparkle(x - 40, -h * 34 - 12, 12)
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


def smoke(seed=1511):
    p = Part(400, 400, 200, 200, seed=seed, pivot=(0, 0))
    for k, (cx, cy, r) in enumerate(((-60, 20, 90), (50, -10, 110), (0, -80, 80), (10, 70, 90))):
        p.shape(ellipse(cx, cy, r, r * 0.86, 20, lump=0.2, rng=p.rng), STEEL_D if k % 2 else STEEL, w=4.5)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "heads": {w: {e: head(w, e) for e in ("neutral", "blink", "talk", "smug", "shock", "sad")} for w in CFG},
        "bodies": {w: body(w) for w in CFG},
        "arms": {w: arm(w) for w in CFG},
        "arms_book": {w: arm(w, "book", CFG[w]["seed"] + 7) for w in CFG},
        "sky": night_sky(), "hills": hills(), "road": road_front(), "sign": signpost(),
        "garage": garage_back(), "bench": bench(), "tools": vise_and_tools(), "floor": floor_front(), "counter": counter(),
        "print": print_back(), "stage": stage(), "plinth": plinth(),
        "pool_light": glow_pool(LIGHT), "pool_ultra": glow_pool(BLUE), "pool_dim": glow_pool(BLUE_D, (520, 560)),
        "guide": guide_closed(), "open": [guide_open(n) for n in range(4)],
        "tyre": tyre(0), "tyre_worn": tyre(1), "car": car(), "flat": booklet_flat(), "tower": tower(),
        "pad": pad(), "leaf": page_leaf(), "tag": price_tag(), "coins": [coins(n) for n in range(1, 7)],
        "home": [homepage(n) for n in range(-1, 6)], "smoke": smoke(),
    }
    for k in ("sky", "hills", "garage", "print"):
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
           scale=1.0, flip=False, lean=0.0, phase=0.0, book=False):
    """One character: body, head (breathing, blinking), a lit arm (with the guide in hand when book=True)."""
    breathe = math.sin(t * 2 * math.pi / 3.1 + phase)
    sx = -1 if flip else 1
    bm = T(*at) @ Rot(lean) @ S(scale * sx, scale * (1 + 0.009 * breathe))
    if blinkable and expr in ("neutral", "smug") and ((t + phase) % 3.6) < 0.12:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.15 + phase)) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P["bodies"][who], bm), Draw(P["heads"][who][expr], hm)]
    if arm_k:
        out.append(Draw(P["arms_book" if book else "arms"][who], bm @ T(240, 150) @ Rot(arm_rot + 3 * math.sin(t * 2 + phase))))
    return out


def garage_set(P, t, blurred=False):
    return [Draw(P["garage_b"] if blurred else P["garage"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(500, 330), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.2))]


def road_set(P, t, blurred=False):
    sky, hl = (P["sky_b"], P["hills_b"]) if blurred else (P["sky"], P["hills"])
    return [Draw(sky, T(0, 0), depth=0.25), Draw(hl, T(0, 1230), depth=0.45),
            Draw(P["pool_dim"], T(560, 1200), depth=0.6, alpha=0.45), Draw(P["road"], T(0, 1260), depth=0.9)]


def print_set(P, t, blurred=False):
    return [Draw(P["print_b"] if blurred else P["print"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(1200, 340), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.4))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5), Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


# ══ SHOTS: (start, end, location, items(t, k), cam_from, cam_to) — times from the voice ══════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 11 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def wt(line, word, n=1):
    ws = [w for w in VO["words"] if w["line"] == line and w["w"].lower().strip(".,?!:").startswith(word)]
    return ws[n - 1]["s"]


def shots(P):
    t_stack = wt(0, "stack")

    def bench_set(t, k, blurred=False):
        return garage_set(P, t, blurred=blurred) + [Draw(P["floor"], T(0, 1500), depth=1.0)]

    def s_open(t, k):                                       # frame 0: the bench on its stack of guides, the dealer pleased with himself
        items = garage_set(P, t) + [Draw(P["pool_light"], T(780, 1380), depth=0.9, alpha=0.4)]
        items += person(P, "dealer", t, "smug", at=(150, 960), scale=0.8, phase=0.4, tilt=3, blinkable=False,
                        arm_k="dealer", arm_rot=-40 + 10 * math.sin(t * 3))
        items += [Draw(P["bench"], T(260, 1030) @ S(0.55), depth=1.0), Draw(P["tools"], T(300, 1030) @ S(0.55), depth=1.0),
                  Draw(P["tyre"], T(560, 1450) @ S(0.4), depth=1.0), Draw(P["floor"], T(0, 1560), depth=1.0)]
        return items

    def s_books(t, k):                                      # insert: the little guides under the bench leg
        items = bench_set(t, k, blurred=True)
        items.append(Draw(P["bench"], T(-1310 + 40 * k, 45 + 20 * k) @ S(1.5), depth=1.0))
        d = max(0.0, 1 - (t - t_stack) * 3.2) if t >= t_stack else 1.0
        if t < t_stack + 0.32:
            items.append(Draw(P["flat"], T(520, 640 + 400 * (1 - d) + 40 * pulse(0, 0)) @ Rot(30 * d) @ S(0.7), depth=1.0, alpha=min(1.0, 0.2 + 3 * (1 - d))))
        return items

    def s_door(t, k):                                       # André walks in, close, and sees
        walk = ease(min(1, k * 1.6))
        return (garage_set(P, t, blurred=True) +
                person(P, "andre", t, "shock" if k > 0.5 else "neutral", at=(540, 940 - 40 * (1 - walk)), scale=0.9 + 0.14 * walk,
                       blinkable=False, tilt=-3 * (1 - walk), pop=pulse(max(0, k - 0.5) * 2.2, 0.05)) +
                [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_bench_two(t, k):
        items = garage_set(P, t)
        items += person(P, "andre", t, "talk" if talking(t, 1) else "neutral", at=(200, 960), scale=0.85, phase=1.2, tilt=-3,
                        arm_k="andre", arm_rot=-30 + 18 * math.sin(k * 4))
        items += person(P, "dealer", t, "shock" if k > 0.55 else "smug", at=(880, 940), scale=0.8, flip=True, phase=2.2, blinkable=False)
        items += [Draw(P["bench"], T(120, 1060) @ S(0.62), depth=1.0), Draw(P["tools"], T(180, 1060) @ S(0.62), depth=1.0),
                  Draw(P["floor"], T(0, 1500), depth=1.0)]
        return items

    def s_print_pair(t, k):                                 # the brothers hand the guide out at a counter
        items = print_set(P, t)
        items += person(P, "andre", t, "smug", at=(300, 1000), scale=0.9, phase=0.6, arm_k="andre", book=True, arm_rot=-30 + 14 * math.sin(t * 5))
        items += person(P, "edou", t, "talk" if talking(t, 2) else "smug", at=(800, 1020), scale=0.9, flip=True, phase=1.7, blinkable=False)
        items.append(Draw(P["counter"], T(200, 1250), depth=1.0))
        for i in range(3):
            d = (k * 1.2 + i * 0.33) % 1
            items.append(Draw(P["flat"], T(300 + d * 520, 1170 - 140 * math.sin(d * math.pi)) @ Rot(d * 160 - 20) @ S(0.55), depth=1.0, alpha=1))
        return items

    def s_guide_in(t, k):
        a = spring(k * 2.4)
        items = stage_set(P, t, "pool_ultra") + [Draw(P["guide"], T(540, 960 + (1 - a) * 1000) @ Rot(-8 + 8 * a + 3 * math.sin(t * 1.5)) @ S(1.45), depth=1.0)]
        for i in range(5):
            d = (k * 1.0 + i * 0.2) % 1
            items.append(Draw(P["flat"], T(90 + i * 230, 100 + d * 1700) @ Rot(d * 400 + i * 50) @ S(0.5), depth=1.1))
        return items

    def s_road_car(t, k):
        x = -520 + 1700 * ease(k)
        items = road_set(P, t) + [Draw(P["sign"], T(120, 1290), depth=0.9)]
        items.append(Draw(P["car"], T(x, 1500) @ Rot(-1.2 * math.sin(t * 14)) @ S(0.62), depth=1.0))
        items += person(P, "driver", t, "smug", at=(x - 12, 1360), scale=0.36, blinkable=False)
        items.append(Draw(P["car"], T(x, 1500) @ S(0.001), depth=1.0, alpha=0))
        for i in range(4):
            ph = (k * 3 + i * 0.25) % 1
            items.append(Draw(P["smoke"], T(x - 360 - ph * 180, 1470 - ph * 70) @ S(0.22 + ph * 0.4), depth=1.0, alpha=0.6 * (1 - ph)))
        return items

    def s_driver_close(t, k):
        return (road_set(P, t, blurred=True) +
                person(P, "driver", t, "smug", at=(540, 900), pop=pulse(k * 2.4, 0.05), tilt=3 * spring(k * 2), blinkable=False) +
                [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_tower(t, k):
        items = print_set(P, t, blurred=True)
        for i, (x, d) in enumerate(((220, 0.0), (560, 0.18), (900, 0.36))):
            g = spring(max(0, k - d) * 1.8)
            items.append(Draw(P["tower"], T(x, 1640) @ S(0.62 + 0.08 * i, 0.15 + 0.62 * min(1.0, g) + 0.08 * i), depth=1.0))
        return items

    def s_open_guide(t, k):
        n = 0
        for j, w in enumerate(("maps,", "mechanics,", "hotels.")):
            if t >= wt(4, w[:-1]):
                n = j + 1
        a = spring(min(1, k * 3.0))
        return stage_set(P, t, "pool_ultra") + [Draw(P["open"][n], T(540, 960 + (1 - a) * 900) @ Rot(-3 + 3 * a + 1.5 * math.sin(t * 1.5)) @ S(0.92), depth=1.0)]

    def s_tyre(t, k):                                       # a tyre rolls, and wears
        roll = k * 500
        worn = t >= wt(5, "wears")
        return (road_set(P, t, blurred=True) +
                [Draw(P["tyre_worn" if worn else "tyre"], T(540, 1330) @ Rot(roll) @ S(1.3), depth=1.0)])

    def s_cars_pass(t, k):
        x = 1500 - 1900 * ease(k)
        items = road_set(P, t) + [Draw(P["sign"], T(940, 1290), depth=0.9)]
        items.append(Draw(P["car"], T(x, 1500) @ S(-0.62, 0.62), depth=1.0))
        items += person(P, "driver", t, "smug", at=(x + 12, 1360), scale=0.36, flip=True, blinkable=False)
        items += person(P, "dealer", t, "shock", at=(150, 1260), scale=0.6, phase=3, blinkable=False)
        items.append(Draw(P["road"], T(0, 1700), depth=1.0))
        return items

    def s_pad(t, k):
        items = stage_set(P, t, "pool_ultra") + [Draw(P["pad"], T(540, 1000) @ Rot(-3 + 2 * math.sin(t * 1.4)) @ S(1.0), depth=1.0)]
        for i in range(4):
            d = (k * 1.6 + i * 0.25) % 1
            items.append(Draw(P["leaf"], T(560 + d * 520, 800 + d * 700) @ Rot(d * 260 + i * 30) @ S(0.8 - 0.3 * d), depth=1.0, alpha=1 - d * 0.7))
        return items

    def s_edou_close(t, k):
        return (print_set(P, t, blurred=True) +
                person(P, "edou", t, "talk" if talking(t, 6) else "smug", at=(540, 900), arm_k="edou", book=True, arm_rot=-40 + 12 * math.sin(k * 5),
                       lean=-2 * math.sin(k * 3)) + [Draw(P["counter"], T(200, 1300), depth=1.0)])

    def s_andre_see(t, k):
        look = math.sin(k * 3.5) * 2
        return (garage_set(P, t, blurred=True) +
                person(P, "andre", t, "shock" if k > 0.4 else "neutral", at=(540, 880), tilt=look, chin=-4 * spring(max(0, k - 0.4) * 2),
                       blinkable=False, pop=pulse(max(0, k - 0.4) * 2, 0.05)) + [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_books2(t, k):
        items = garage_set(P, t, blurred=True) + [Draw(P["floor"], T(0, 1500), depth=1.0)]
        items.append(Draw(P["bench"], T(-1230 + 30 * k, 30 - 40 * k) @ S(1.4), depth=1.0))
        return items

    def s_andre_think(t, k):
        expr = "talk" if talking(t, 7) else "smug"
        return (garage_set(P, t, blurred=True) +
                person(P, "andre", t, expr, at=(540, 900), arm_k="andre", arm_rot=-75 + 15 * math.sin(k * 6), tilt=2, lean=-1.5 * math.sin(k * 3)) +
                [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_tag(t, k):
        a = spring(k * 2.2)
        return stage_set(P, t, "pool_ultra") + [Draw(P["tag"], T(540, 330 + (1 - a) * -800) @ Rot(8 * math.sin(t * 3.2) * (1 - 0.5 * k)) @ S(1.3), depth=1.0)]

    def s_coins(t, k):
        n = min(5, int(k * 8))  # P["coins"] holds 6 piles: index 0-5
        items = garage_set(P, t)
        items += person(P, "dealer", t, "smug", at=(200, 1000), scale=0.85, phase=0.9, arm_k="dealer", arm_rot=-20 + 10 * math.sin(t * 4), tilt=2)
        items += person(P, "andre", t, "smug", at=(860, 1000), scale=0.85, flip=True, phase=2.1, blinkable=False)
        items += [Draw(P["counter"], T(200, 1260), depth=1.0), Draw(P["coins"][n], T(540, 1250), depth=1.0)]
        return items

    def s_andre_grin(t, k):
        return (garage_set(P, t, blurred=True) +
                person(P, "andre", t, "smug", at=(540, 900), pop=pulse(k * 2.2, 0.05), tilt=3 * spring(k * 2), blinkable=False) +
                [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_dealer_react(t, k):
        return (garage_set(P, t, blurred=True) +
                person(P, "dealer", t, "smug" if k < 0.5 else "shock", at=(540, 900), pop=pulse(k * 2, 0.04), arm_k="dealer", book=True,
                       arm_rot=-60 + 8 * math.sin(t * 4), blinkable=False) + [Draw(P["floor"], T(0, 1500), depth=1.0)])

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_andre_point(t, k):
        return (stage_set(P, t) + person(P, "andre", t, "talk" if talking(t, 10) else "smug", at=(540, 840), arm_k="andre", arm_rot=-70 + 24 * math.sin(k * 6), tilt=2) +
                [Draw(P["plinth"], T(540, 1270))])

    TB = t_stack
    return [
        (0.0, 2.2, s_open, (560, 1180, 1.0, 0), (600, 1230, 1.12, 0.5), "garage"),
        (2.2, L[0][1] + 0.05, s_books, (540, 1000, 1.0, 0), (540, 980, 1.14, -0.8), "garage"),
        (L[1][0], 7.1, s_door, (540, 760, 1.55, 0.6), (540, 720, 1.8, -0.5), "garage"),
        (7.1, L[1][1] + 0.05, s_bench_two, (540, 1060, 1.0, 0), (540, 1040, 1.1, 0), "garage"),
        (L[2][0], 12.4, s_print_pair, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0), "print"),
        (12.4, L[2][1] + 0.05, s_guide_in, (540, 980, 1.0, -2), (540, 960, 1.2, 2), "stage"),
        (L[3][0], 17.5, s_road_car, (540, 1300, 1.0, 0), (540, 1280, 1.08, 0), "road"),
        (17.5, L[3][1] + 0.05, s_driver_close, (540, 700, 1.75, -1), (540, 720, 1.9, 1), "road"),
        (L[4][0], 23.2, s_tower, (540, 1050, 1.0, 0), (540, 1000, 1.15, 0), "print"),
        (23.2, L[4][1] + 0.05, s_open_guide, (540, 980, 1.0, 0), (540, 960, 1.18, 0), "stage"),
        (L[5][0], 28.3, s_tyre, (540, 1250, 1.0, 0), (540, 1220, 1.25, 0.8), "road"),
        (28.3, L[5][1] + 0.05, s_cars_pass, (540, 1300, 1.0, 0), (540, 1280, 1.08, 0), "road"),
        (L[6][0], 31.7, s_pad, (540, 980, 1.0, 0), (540, 960, 1.15, 0), "stage"),
        (31.7, L[6][1] + 0.05, s_edou_close, (540, 700, 1.8, -1), (540, 720, 1.95, 1), "print"),
        (L[7][0], 36.3, s_andre_see, (540, 700, 1.8, 1), (540, 720, 1.95, -1), "garage"),
        (36.3, 38.2, s_books2, (540, 1000, 1.0, 0), (540, 980, 1.12, 0.6), "garage"),
        (38.2, L[7][1] + 0.05, s_andre_think, (540, 730, 1.75, -1), (540, 710, 1.9, 1), "garage"),
        (L[8][0], 41.9, s_tag, (540, 960, 1.0, 0), (540, 940, 1.18, 0), "stage"),
        (41.9, L[8][1] + 0.05, s_coins, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0), "garage"),
        (L[9][0], 45.3, s_andre_grin, (540, 710, 1.8, -1), (540, 730, 1.95, 1), "garage"),
        (45.3, L[9][1] + 0.05, s_dealer_react, (540, 730, 1.75, 1), (540, 710, 1.9, -1), "garage"),
        (L[10][0], 49.8, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
        (49.8, CTA_START, s_andre_point, (540, 740, 1.5, -1), (540, 730, 1.65, 1), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"tyre", "free", "workbench", "books.", "guide", "1900.", "thirty-five", "hotels.", "price", "seven", "francs.", "pay", "wears", "twenty"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 11]                    # the CTA card carries the last line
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

