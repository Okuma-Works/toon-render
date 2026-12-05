"""toon-10-paxton: "They rejected 245 plans. A gardener drew one in a meeting." (~57 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-10-paxton/story.md. Sources: sources/toon-10-paxton.md.
Voice: reels/toon-10-paxton/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Joseph Paxton, Charles Fox the builder, the committee chairman) and new sets (the Derby board room,
Hyde Park with the glass hall, the stage), props drawn for every noun. Light colour: jade.

Usage (from toon-render/toon):  python -P scenes/toon_10_paxton.py [stills|video]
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
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-10-paxton"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
STEEL, STEEL_L, STEEL_D = brand.STEEL, brand.STEEL_L, brand.STEEL_D
LIGHT = brand.LIGHTS["jade"]                                      # this story's one light colour
LIGHT_D = hexrgb("#1d8a52")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#161c2b"), hexrgb("#0f1320")
SKY = hexrgb("#0e1330")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
MOUTH = hexrgb("#d9576a")
RUBBER, RUBBER_D = hexrgb("#12142a"), hexrgb("#0a0b18")
# skins: (light, shade, highlight)
SK_PAX = (hexrgb("#e9a98c"), hexrgb("#8f5470"), hexrgb("#f4bea0"))
SK_FOX = (hexrgb("#d58f72"), hexrgb("#7a4668"), hexrgb("#e3a68b"))
SK_CHAIR = (hexrgb("#eab59b"), hexrgb("#94607a"), hexrgb("#f6c9b0"))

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

# Paxton: big lumpy head, long beard under the chin, swept wave of hair. Fox: flat cap, huge handlebar moustache, wide jaw.
# Chairman: long narrow face, spectacles, silver wave.

CFG = {
    "paxton": dict(sk=SK_PAX, fw=150, jw=108, hair="wave", hair_col=hexrgb("#3a2f6a"), hair_d=hexrgb("#241d4a"),
                   nose=(62, 30), brow=1.3, stache="beard", glasses=False, ears=40, seed=3011),
    "fox": dict(sk=SK_FOX, fw=168, jw=130, hair="cap", hair_col=hexrgb("#2a3a6e"), hair_d=hexrgb("#1a2550"),
                nose=(72, 40), brow=1.7, stache="handle", glasses=False, ears=30, seed=3041),
    "chair": dict(sk=SK_CHAIR, fw=136, jw=84, hair="wave", hair_col=STEEL_L, hair_d=STEEL_D,
                  nose=(86, 26), brow=1.1, stache=None, glasses=True, ears=34, seed=3071),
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
    if who in ("fox", "paxton"):
        p.ink([(-fw * 0.62, -170), (-fw * 0.55, -110), (-fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)      # jowl folds
        p.ink([(fw * 0.62, -170), (fw * 0.55, -110), (fw * 0.3, -56)], w=3.2, color=FINE, alpha=190)
    p.outline(face, w=5.4, gaps=3)
    return p.done()

COAT = {  # (cloth, shade)
    "paxton": (hexrgb("#2a4aa8"), hexrgb("#1a2f78")),
    "fox": (hexrgb("#4d5478"), hexrgb("#323859")),
    "chair": (hexrgb("#161a33"), hexrgb("#0d1022")),
}


def body(who: str, seed=0):
    """Torso from the neck down, ending near the waist (furniture hides the rest). Pivot = neck."""
    p = Part(860, 1000, 430, 100, seed=seed or CFG[who]["seed"] + 100, pivot=(0, 0))
    sk, sk_d, _ = CFG[who]["sk"]
    col, col_d = COAT[who]
    width = {"paxton": 290, "fox": 350, "chair": 270}[who]
    p.shape([(-52, -34), (52, -34), (62, 56), (-62, 56)], sk_d, w=4)
    coat = [(-50, 14), (-width * 0.6, 64), (-width * 0.92, 170), (-width, 940), (width, 940), (width * 0.92, 170), (width * 0.6, 64), (50, 14)]
    p.mask("coat", coat)
    p.fill(coat, col, jitter=0)
    p.fill([(70, -10), (340, -10), (340, 960), (30, 960), (110, 330)], col_d, clip="coat", jitter=1.0)
    p.outline(coat, w=5.4, gaps=3)
    if who == "paxton":                                                   # gardener: tweed jacket (check), jade waistcoat, kerchief, watch chain
        for x in range(-280, 300, 56):
            p.ink([(x, 90), (x, 930)], w=3, color=BLUE_L, alpha=100, taper=(0.05, 0.05))
        for y in range(190, 930, 64):
            p.ink([(-290, y), (290, y)], w=3, color=BLUE_L, alpha=100, taper=(0.05, 0.05))
        for sx in (-1, 1):
            p.shape([(sx * 54, 14), (sx * 160, 70), (sx * 180, 170), (sx * 96, 420), (sx * 80, 330)], col, w=4.5)
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 560), (-84, 320)], LIGHT, w=4.5)                   # waistcoat
        p.fill([(10, 20), (56, 20), (84, 320), (6, 540)], LIGHT_D, jitter=0.6, alpha=190)
        for y in (330, 400, 470):
            p.fill(ellipse(0, y, 12, 12, 10), INK, jitter=0)
        p.shape([(-60, 18), (0, 54), (60, 18), (50, 90), (0, 70), (-50, 90)], PALE, w=4)                  # neck kerchief
        p.ink([(-80, 320), (-20, 350), (60, 330), (88, 300)], w=4.5, color=PALE)                         # watch chain
        p.fill(ellipse(88, 300, 14, 14, 10), PALE, jitter=0)
        p.sparkle(90, 296, 10)
        p.shape([(150, 520), (230, 520), (226, 640), (154, 640)], PALE_D, w=4)                            # pocket with a trowel handle
        p.shape([(176, 440), (204, 440), (206, 530), (174, 530)], hexrgb("#c98f5d"), w=4)
    elif who == "fox":                                                    # builder: shirtsleeves, braces, rolled sleeves, a pencil behind the ear is on the head
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 400), (-84, 320)], PALE, w=4.5)
        p.shape([(-90, 6), (-20, 34), (-20, 70), (-90, 50)], PALE, w=4)
        p.shape([(90, 6), (20, 34), (20, 70), (90, 50)], PALE, w=4)
        for sx in (-1, 1):
            p.shape([(sx * 130, 70), (sx * 176, 70), (sx * 190, 940), (sx * 140, 940)], BLUE, w=4.5)       # braces
            p.fill(ellipse(sx * 150, 520, 14, 14, 10), LIGHT, jitter=0.2)
        ap = [(-230, 520), (230, 520), (250, 940), (-250, 940)]
        p.shape(ap, PALE_D, w=5.4)
        p.fill([(30, 530), (240, 530), (250, 940), (10, 940)], STEEL_D, jitter=0.8, alpha=170)
        p.shape([(-90, 640), (90, 640), (90, 760), (-90, 760)], PALE, w=4)                                # pocket with a rule
        p.shape([(-60, 560), (-40, 560), (-40, 650), (-60, 650)], LIGHT, w=3.4)
        p.sparkle(-52, 586, 8)
    else:                                                                 # the chairman: black frock coat, high white collar, cravat, medal
        for sx in (-1, 1):
            p.shape([(sx * 54, 14), (sx * 170, 70), (sx * 190, 170), (sx * 100, 460), (sx * 84, 330)], col, w=4.5)
        p.shape([(-54, 14), (54, 14), (84, 320), (0, 600), (-84, 320)], PALE, w=4.5)                    # shirt front
        p.shape([(-100, -6), (-22, 30), (-22, 90), (-100, 46)], PALE, w=4)                                # tall collar
        p.shape([(100, -6), (22, 30), (22, 90), (100, 46)], PALE, w=4)
        p.shape([(-50, 70), (0, 100), (50, 70), (46, 150), (0, 130), (-46, 150)], STEEL_L, w=4)          # cravat
        p.shape(ellipse(120, 280, 24, 24, 14), LIGHT, w=4.5)                                              # medal
        p.ink([(120, 256), (112, 190)], w=5, color=BLUE)
        p.sparkle(112, 272, 10)
        for y in (360, 440, 520):
            p.fill(ellipse(0, y, 11, 11, 10), STEEL_D, jitter=0)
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




# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

PINK = hexrgb("#e9b3c6")          # the blotting paper: the one pastel in the piece, because the story says pink
PINK_D = hexrgb("#b97c98")


def hall(p, cx, base, s=1.0, lit=True, seed=0):
    """The glass hall in elevation: a long barrel-vaulted nave with a taller arched transept, mullion grid. base = ground y."""
    p.reseed(seed or 77)
    W, H = 640 * s, 150 * s
    nave = [(cx - W, base), (cx + W, base), (cx + W, base - H), (cx - W, base - H)]
    p.shape(nave, STEEL_D if not lit else BLUE_D, w=4.5)
    if lit:
        p.fill([(cx - W + 8, base - 6), (cx + W - 8, base - 6), (cx + W - 8, base - H + 8), (cx - W + 8, base - H + 8)], LIGHT, jitter=0.4, alpha=110)
    for k in range(1, 26):                                    # mullions
        x = cx - W + k * (2 * W / 26)
        p.ink([(x, base - 4), (x, base - H + 6)], w=2.2 * max(0.6, s), color=INK, alpha=200)
    for y in (base - H * 0.34, base - H * 0.67):
        p.ink([(cx - W, y), (cx + W, y)], w=2.2 * max(0.6, s), color=INK, alpha=200)
    # transept: tall central block with a barrel-vault arch roof
    tw, th = 180 * s, 330 * s
    p.shape([(cx - tw, base), (cx + tw, base), (cx + tw, base - th), (cx - tw, base - th)], BLUE_D, w=4.5)
    arch = [(cx - tw, base - th)] + [(cx + math.cos(a) * tw, base - th - math.sin(a) * 120 * s) for a in np.linspace(math.pi, 0, 14)[1:-1]] + [(cx + tw, base - th)]
    p.shape(arch, BLUE_D, w=4.5)
    if lit:
        p.fill([(cx - tw + 8, base - 8), (cx + tw - 8, base - 8), (cx + tw - 8, base - th + 6), (cx - tw + 8, base - th + 6)], LIGHT, jitter=0.4, alpha=140)
        p.fill(arch, LIGHT, jitter=0.4, alpha=110)
    for k in range(1, 9):
        x = cx - tw + k * (2 * tw / 9)
        p.ink([(x, base - 4), (x, base - th - math.sqrt(max(0, 1 - ((x - cx) / tw) ** 2)) * 120 * s)], w=2.2 * max(0.6, s), color=INK, alpha=200)
    for k in range(1, 7):
        y = base - k * th / 6.5
        p.ink([(cx - tw, y), (cx + tw, y)], w=2.2 * max(0.6, s), color=INK, alpha=200)
    p.sparkle(cx - tw * 0.4, base - th - 70 * s, 18 * max(0.6, s))
    for sx in (-1, 1):                                        # flags
        p.ink([(cx + sx * 640 * s, base - H), (cx + sx * 640 * s, base - H - 90 * s)], w=3.4)
        p.fill([(cx + sx * 640 * s, base - H - 90 * s), (cx + sx * 640 * s + 50 * s, base - H - 74 * s), (cx + sx * 640 * s, base - H - 58 * s)], PALE, jitter=0.5)


def derby_room(seed=1601):
    """The Midland Railway board room at night: panelled wall, a window onto the line with a locomotive, framed plans, a lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-440, 1600, 120):                                      # tall wall panels with a lighter bead
        p.shape([(x, 60), (x + 90, 60), (x + 90, 1040), (x, 1040)], WALL_D if (x // 120) % 2 else WALL, w=3.4)
        p.ink([(x + 14, 90), (x + 14, 1010)], w=2.2, color=FINE, alpha=150)
    p.shape([(-520, 1040), (1620, 1040), (1620, 1600), (-520, 1600)], WOOD, w=5)                         # dado
    for x in range(-460, 1600, 250):
        p.shape([(x, 1100), (x + 190, 1100), (x + 190, 1500), (x, 1500)], WOOD_D, w=4)
    win = [(920, 120), (1420, 120), (1420, 880), (920, 880)]              # window to the engine shed
    p.shape([(896, 90), (1444, 90), (1444, 910), (896, 910)], BLUE_D, w=5)
    p.fill(win, SKY, jitter=0.3)
    p.shape(ellipse(1320, 250, 44, 44, 22), PALE, w=3)
    p.fill([(920, 740), (1420, 740), (1420, 880), (920, 880)], WALL_D, jitter=0.3)
    p.ink([(920, 742), (1420, 742)], w=4, color=BLUE_L, alpha=180)                                       # rail
    p.shape([(940, 600), (1250, 600), (1250, 700), (940, 700)], STEEL_D, w=4.5)                         # locomotive boiler
    p.shape([(1010, 520), (1060, 520), (1070, 600), (1000, 600)], STEEL_D, w=4)                         # chimney
    p.shape([(1180, 540), (1290, 540), (1290, 700), (1180, 700)], BLUE_D, w=4.5)                       # cab
    p.fill([(1200, 560), (1270, 560), (1270, 620), (1200, 620)], LIGHT, jitter=0.3)
    for wx in (990, 1090, 1230):
        p.shape(ellipse(wx, 712, 38, 38, 18), STEEL_D, w=4.5)
        p.ink([(wx, 712), (wx + 26, 712)], w=3.4, color=INK)
    p.fill(ellipse(1030, 470, 40, 34, 14), PALE, jitter=0.6, alpha=190)
    p.fill(ellipse(1070, 410, 56, 44, 14), PALE, jitter=0.6, alpha=140)
    p.ink([(1170, 120), (1170, 880)], w=7)
    p.ink([(920, 480), (1420, 480)], w=7)
    for fx, fy, fw_, fh in ((-380, 220, 280, 200), (-30, 250, 220, 160), (560, 230, 260, 190)):         # framed plans on the wall
        p.shape([(fx - 14, fy - 14), (fx + fw_ + 14, fy - 14), (fx + fw_ + 14, fy + fh + 14), (fx - 14, fy + fh + 14)], WOOD, w=5)
        p.fill([(fx, fy), (fx + fw_, fy), (fx + fw_, fy + fh), (fx, fy + fh)], BLUE_D, jitter=0.4)
        for r in range(4):
            p.ink([(fx + 20, fy + 30 + r * 40), (fx + fw_ - 20 - r * 30, fy + 30 + r * 40)], w=2.4, color=PALE, alpha=190)
    p.ink([(500, -100), (500, 160)], w=4)                                  # hanging lamp
    p.shape([(440, 160), (560, 160), (584, 270), (416, 270)], STEEL_D, w=4.5)
    p.fill([(452, 176), (548, 176), (564, 262), (436, 262)], LIGHT, jitter=0.3)
    p.sparkle(470, 196, 14)
    p.fill(ellipse(500, 240, 420, 360, 30), LIGHT, jitter=0, alpha=26)
    p.shape(ellipse(160, 140, 74, 74, 24), PALE, w=5)                    # wall clock
    p.ink([(160, 140), (160, 90)], w=4)
    p.ink([(160, 140), (200, 160)], w=4)
    return p.done()


def board_table(seed=1621):
    """A long polished boardroom table seen from the side, with a green-baize runner and turned legs."""
    p = Part(1500, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i in range(6):
        p.reseed(seed + i)
        p.ink([(-230, 160 + i * 80), (500, 162 + i * 80), (1230, 158 + i * 80)], w=2.6, color=FINE, alpha=170, taper=(0.03, 0.03))
    for x in range(-100, 1240, 330):                                       # turned legs
        p.shape([(x, 220), (x + 90, 220), (x + 70, 330), (x + 100, 420), (x + 70, 560), (x + 90, 640), (x, 640), (x + 20, 560), (x - 10, 420), (x + 20, 330)], WOOD_D, w=4.5)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], LIGHT_D, w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


def floor_front(seed=1631):
    p = Part(2100, 500, 500, 40, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 460), (-500, 460)], RUBBER_D, jitter=0, smooth=False)
    p.fill([(700, 0), (1600, 0), (1600, 460), (400, 460)], WALL_D, jitter=0.8)
    for k in range(7):
        y = 40 + k * 62
        p.reseed(seed + k)
        p.ink([(-490, y), (500, y + 2), (1590, y - 1)], w=3, taper=(0.02, 0.02))
    for x in range(-460, 1600, 200):
        p.ink([(x, 0), (x + 30, 460)], w=2.4, color=FINE, alpha=160)
    p.shape([(-520, -10), (1620, -10), (1620, 24), (-520, 24)], STEEL_D, w=4.5)
    return p.done()


def night_sky(seed=1641):
    p = Part(2100, 1500, 500, 100, seed=seed)
    p.fill([(-500, -100), (1600, -100), (1600, 1400), (-500, 1400)], SKY, jitter=0, smooth=False)
    p.reseed(seed + 1)
    for _ in range(46):
        x, y = p.rng.random() * 1900 - 400, p.rng.random() * 760
        p.fill(ellipse(x, y, 2.5, 2.5, 6), PALE, jitter=0, alpha=int(110 + 120 * p.rng.random()))
    p.shape(ellipse(240, 260, 62, 62, 30), PALE, w=3)
    p.fill(ellipse(258, 248, 20, 20, 12), PALE_D, jitter=0.3, alpha=120)
    p.fill(ellipse(240, 260, 200, 200, 40), BLUE, jitter=0, alpha=26)
    return p.done()


def park_row(seed=1651):
    """Hyde Park at night: tree masses, iron railings and the glass hall lit across the lawn. Base line y = 0."""
    p = Part(2100, 1000, 500, 800, seed=seed)
    for k in range(18):                                                    # tree clumps, back
        cx = -520 + k * 130 + (k * 47) % 40
        r = 90 + (k * 31) % 60
        p.shape(ellipse(cx, -r - 40, r, r * 1.1, 20), BLUE_D if k % 2 else WALL_D, w=4)
        p.ticks(ellipse(cx, -r - 40, r * 0.7, r * 0.7, 10), n=10, length=(4, 8), w=1.7, color=FINE, alpha=150)
        p.ink([(cx, -40), (cx, -r)], w=6)
    hall(p, 540, 0, 0.95, lit=True, seed=seed + 3)
    p.fill(ellipse(540, -160, 900, 320, 30), LIGHT, jitter=0, alpha=22)
    p.fill([(-500, 0), (1600, 0), (1600, 200), (-500, 200)], WALL_D, jitter=0, smooth=False)
    for x in range(-500, 1600, 70):                                        # iron railings in front
        p.ink([(x, 0), (x, -150)], w=3.2, color=INK)
        p.fill([(x - 6, -150), (x + 6, -150), (x, -176)], INK, jitter=0)
    p.ink([(-500, -110), (1600, -110)], w=4)
    return p.done()


def lawn(seed=1661):
    """Foreground grass with a gravel path, lit from the left. Origin = top-left of the grass."""
    p = Part(2100, 700, 500, 100, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 600), (-500, 600)], hexrgb("#12203a"), jitter=0, smooth=False)
    p.fill([(700, 0), (1600, 0), (1600, 600), (400, 600)], hexrgb("#0d1830"), jitter=0.8)
    p.fill([(240, 0), (800, 0), (1100, 600), (-80, 600)], hexrgb("#2b3354"), jitter=0.6)               # gravel path
    p.ticks([(300, 20), (760, 20), (1040, 580), (-20, 580)], n=70, length=(4, 9), w=1.6, color=STEEL_D, alpha=150)
    p.reseed(seed + 2)
    for _ in range(90):
        x, y = p.rng.random() * 2000 - 450, p.rng.random() * 560
        p.ink([(x, y), (x + 5, y - 22), (x + 14, y - 30)], w=2.2, color=BLUE_L, alpha=140, taper=(0.1, 0.4))
    p.shape([(-520, -8), (1620, -8), (1620, 22), (-520, 22)], STEEL_D, w=4)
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

def sketch(lines: int = 99, seed=1701):
    """Paxton's sketch on pink blotting paper: an elevation of the glass hall in ink, with blots. Origin = centre.
    `lines` = how many of the strokes are drawn so far (the pen is still moving)."""
    p = Part(900, 640, 450, 320, seed=seed, pivot=(0, 0))
    sheet = [(-400, -280), (390, -290), (404, 280), (-392, 290)]
    p.mask("sh", sheet, jitter=0.5)
    p.fill(sheet, PINK, jitter=0)
    p.fill([(100, -300), (420, -300), (420, 300), (40, 300)], PINK_D, clip="sh", jitter=0.9, alpha=150)
    p.ticks([(-380, -270), (380, -270), (390, 270), (-380, 270)], n=40, length=(3, 7), w=1.5, color=PINK_D, alpha=170)       # blotted fibres
    p.outline(sheet, w=6, gaps=3)
    strokes = [
        [(-320, 120), (320, 120)],                                       # ground line
        [(-320, 120), (-320, 10), (320, 10), (320, 120)],                # the nave
        [(-110, 10), (-110, -150), (110, -150), (110, 10)],             # the transept
        [(-110, -150), (-60, -210), (0, -230), (60, -210), (110, -150)],  # the arch
        [(-210, 10), (-210, 120)], [(-110, 10), (-110, 120)], [(0, 10), (0, 120)], [(110, 10), (110, 120)], [(210, 10), (210, 120)],
        [(-320, 65), (320, 65)], [(-110, -70), (110, -70)],
        [(-260, 10), (-260, 120)], [(-160, 10), (-160, 120)], [(-55, -150), (-55, 10)], [(55, -150), (55, 10)], [(160, 10), (160, 120)], [(260, 10), (260, 120)],
    ]
    for i, s in enumerate(strokes[:lines]):
        p.reseed(seed + i)
        p.ink(s, w=5.6, color=INK, wobble=0.5)
    for bx, by in ((-300, -220), (260, 200), (-250, 220)):               # ink blots
        p.fill(ellipse(bx, by, 14, 11, 10), INK, jitter=0.8)
    p.dash_row([(-330, -170), (-80, -176)], spacing=13, length=8, w=3.2, color=FINE, angle=1.4)
    p.sparkle(-180, -100, 12)
    return p.done()


def pen(seed=1711):
    """A dip pen with a light barrel, nib at the origin, pointing down-left."""
    p = Part(200, 520, 60, 480, seed=seed, pivot=(0, 0))
    p.shape([(0, 0), (22, -40), (46, -34)], STEEL_L, w=3.4)
    p.shape([(10, -34), (60, -400), (92, -392), (46, -26)], LIGHT, w=4.5)
    p.fill([(60, -400), (92, -392), (96, -330), (66, -340)], LIGHT_D, jitter=0.4)
    p.sparkle(60, -250, 12)
    return p.done()


def plans(n: int, rejected: bool = False, seed=1721):
    """A stack of drawings. n = 0..4 height steps. rejected = ultramarine cross over the top sheet. Origin = centre-bottom."""
    p = Part(760, 760, 380, 700, seed=seed, pivot=(0, 0))
    h = 60
    for k in range(3 + n * 3):
        y = -k * 28
        dx = ((k * 37) % 29) - 14
        col = PALE if k % 2 else PALE_D
        p.reseed(seed + k)
        p.shape([(-300 + dx, y), (300 + dx, y - 6), (306 + dx, y + 28), (-296 + dx, y + 30)], col, w=3.8)
        p.dash_row([(-250 + dx, y + 12), (-60 + dx, y + 10)], spacing=11, length=6, w=2, color=FINE, angle=1.4)
    top = -(2 + n * 3) * 28
    p.shape([(-250, top - 6), (260, top - 12), (270, top - 2), (-240, top + 2)], PALE, w=3.2)
    if rejected:
        p.ink([(-200, top - 50), (210, top + 10)], w=22, color=BLUE, taper=(0.1, 0.1))
        p.ink([(210, top - 60), (-200, top + 20)], w=22, color=BLUE, taper=(0.1, 0.1))
    p.sparkle(-200, top - 8, 12)
    return p.done()


def brick_dome(seed=1731):
    """The committee's own design: a squat brick hall under a sheet-iron dome, on a drawing board. Origin = centre of the base."""
    p = Part(1000, 800, 500, 600, seed=seed, pivot=(0, 0))
    wallp = [(-420, 0), (420, 0), (420, -300), (-420, -300)]
    p.mask("w", wallp, jitter=0.4)
    p.fill(wallp, hexrgb("#5a3a5a"), jitter=0)
    p.fill([(60, -310), (430, -310), (430, 10), (-20, 10)], hexrgb("#3a2742"), clip="w", jitter=0.8, alpha=220)
    for r in range(9):                                                      # brick courses
        y = -r * 34 - 6
        p.ink([(-420, y), (420, y)], w=2.4, color=INK, alpha=200, taper=(0.02, 0.02))
        for x in range(-420 + (r % 2) * 40, 420, 80):
            p.ink([(x, y), (x, y - 34)], w=2, color=INK, alpha=170)
    p.outline(wallp, w=5.4, gaps=3)
    p.shape([(-140, 0), (140, 0), (140, -150), (-140, -150)], WALL_D, w=5)                              # the door
    dome = [(-240, -300)] + [(math.cos(a) * 240, -300 - math.sin(a) * 250) for a in np.linspace(math.pi, 0, 18)[1:-1]] + [(240, -300)]
    p.shape(dome, STEEL_D, w=5.4)
    p.fill([(60, -300)] + [(math.cos(a) * 240, -300 - math.sin(a) * 250) for a in np.linspace(math.pi * 0.45, 0, 8)] + [(240, -300)], hexrgb("#6b7080"), jitter=0.6, alpha=190)
    for k in range(-3, 4):                                                  # iron ribs
        p.ink([(k * 70, -300), (k * 38, -520)], w=3.2, color=INK, alpha=200)
    p.shape([(-30, -540), (30, -540), (22, -590), (-22, -590)], STEEL_D, w=4)
    p.sparkle(-90, -470, 16)
    return p.done()


def newspaper(seed=1741):
    """A newspaper page: a banner of dashes, a cartoon of the brick dome with a gloomy cloud, columns. Origin = centre."""
    p = Part(700, 880, 350, 440, seed=seed, pivot=(0, 0))
    page = [(-300, -400), (300, -410), (310, 400), (-290, 410)]
    p.mask("pg", page)
    p.fill(page, PALE, jitter=0)
    p.fill([(60, -420), (320, -420), (320, 420), (10, 420)], PALE_D, clip="pg", jitter=0.8, alpha=170)
    p.outline(page, w=6, gaps=3)
    p.dash_row([(-250, -340), (250, -340)], spacing=21, length=14, w=6.4, color=INK, angle=1.4)
    p.ink([(-260, -290), (260, -290)], w=3.4)
    p.shape([(-250, -250), (250, -250), (250, 20), (-250, 20)], STEEL_L, w=4)
    p.shape([(-120, -60), (120, -60), (120, 0), (-120, 0)], hexrgb("#5a3a5a"), w=3.4)
    p.shape([(-70, -60)] + [(math.cos(a) * 70, -60 - math.sin(a) * 74) for a in np.linspace(math.pi, 0, 10)[1:-1]] + [(70, -60)], STEEL_D, w=3.4)
    p.shape(ellipse(110, -190, 84, 34, 14), PALE_D, w=3.4)                                            # a gloomy cloud
    p.ink([(60, -150), (60, -130)], w=3)
    p.ink([(100, -150), (100, -126)], w=3)
    p.ink([(140, -150), (140, -132)], w=3)
    for cx in (-250, 20):
        for y in range(70, 380, 36):
            p.ink([(cx, y), (cx + 230, y)], w=3.2, color=STEEL_D)
    p.sparkle(-210, -230, 12)
    return p.done()


def calendar(rows_lit: int, seed=1751):
    """A wall calendar page: a header band and a 7 x 5 grid; rows_lit rows glow in the light colour (weeks passing)."""
    p = Part(760, 820, 380, 410, seed=seed, pivot=(0, 0))
    page = [(-330, -370), (330, -376), (336, 370), (-324, 376)]
    p.mask("pg", page)
    p.fill(page, PALE, jitter=0)
    p.fill([(70, -380), (340, -380), (340, 380), (20, 380)], PALE_D, clip="pg", jitter=0.8, alpha=170)
    p.outline(page, w=6, gaps=3)
    p.shape([(-330, -370), (330, -376), (330, -250), (-330, -246)], BLUE, w=5)
    p.dash_row([(-200, -310), (200, -312)], spacing=22, length=13, w=6, color=PALE, angle=1.4)
    for r in range(5):
        for c in range(7):
            x0, y0 = -290 + c * 84, -200 + r * 112
            lit = r < rows_lit
            p.shape([(x0, y0), (x0 + 70, y0), (x0 + 70, y0 + 92), (x0, y0 + 92)], LIGHT if lit else PALE, w=3)
            p.dash_row([(x0 + 14, y0 + 30), (x0 + 50, y0 + 30)], spacing=10, length=5, w=2.4, color=INK if lit else STEEL_D, angle=1.4)
    p.ink([(-60, -380), (-60, -440)], w=6)
    p.ink([(60, -380), (60, -440)], w=6)
    return p.done()


def plan_roll(seed=1761):
    """A rolled drawing, half unrolled across the table, tied with a ribbon, a hall elevation in ink. Origin = centre."""
    p = Part(1100, 560, 550, 280, seed=seed, pivot=(0, 0))
    sheet = [(-380, -120), (500, -130), (510, 150), (-370, 160)]
    p.mask("sh", sheet, jitter=0.5)
    p.fill(sheet, PALE, jitter=0)
    p.fill([(120, -140), (520, -140), (520, 170), (60, 170)], PALE_D, clip="sh", jitter=0.9, alpha=170)
    p.outline(sheet, w=5.6, gaps=3)
    for s in ([(-300, 80), (440, 80)], [(-300, 80), (-300, 0), (440, 0), (440, 80)], [(40, 0), (40, -80), (220, -80), (220, 0)], [(60, -80), (100, -112), (160, -112), (200, -80)]):
        p.ink(s, w=4.6, color=INK, wobble=0.4)
    for x in range(-240, 440, 70):
        p.ink([(x, 0), (x, 80)], w=2.4, color=FINE, alpha=190)
    p.shape([(-470, -160), (-380, -170), (-366, 190), (-470, 200)], PALE_D, w=5.4)                  # the roll itself
    p.shape(ellipse(-470, 20, 36, 188, 20), PALE, w=5.4)
    p.ink(ellipse(-470, 20, 18, 100, 14)[:10], w=3, color=FINE)
    p.shape([(-452, -20), (-396, -24), (-392, 40), (-448, 44)], LIGHT, w=3.6)                          # ribbon
    p.sparkle(300, -90, 14)
    return p.done()


def bid_tag(seed=1771):
    """A luggage-style price tag on a string, with a fat down arrow (a low bid). No digits: the arrow says it. Origin = centre."""
    p = Part(520, 700, 260, 350, seed=seed, pivot=(0, 0))
    tag = [(-170, -150), (-110, -250), (110, -250), (170, -150), (170, 260), (-170, 260)]
    p.mask("tg", tag)
    p.fill(tag, PALE, jitter=0)
    p.fill([(40, -260), (180, -260), (180, 270), (0, 270)], PALE_D, clip="tg", jitter=0.8, alpha=170)
    p.outline(tag, w=6, gaps=3)
    p.shape(ellipse(0, -190, 22, 22, 12), WALL_D, w=4)
    p.ink([(0, -210), (-30, -310), (80, -330)], w=4.4)
    p.dash_row([(-110, -110), (110, -110)], spacing=16, length=9, w=3.6, color=INK, angle=1.4)
    p.shape([(-60, -50), (60, -50), (60, 80), (110, 80), (0, 210), (-110, 80), (-60, 80)], LIGHT, w=5)
    p.sparkle(-30, -20, 14)
    return p.done()


def hammer(seed=1781):
    """A builder's claw hammer lying at an angle. Origin = centre of the head."""
    p = Part(360, 700, 180, 120, seed=seed, pivot=(0, 0))
    p.shape([(-24, 0), (24, 0), (28, 520), (-28, 520)], hexrgb("#c98f5d"), w=5)
    p.fill([(6, 0), (28, 0), (30, 520), (4, 520)], hexrgb("#8f5b3d"), jitter=0.4, alpha=200)
    p.shape([(-130, -70), (110, -70), (118, 20), (-130, 20)], STEEL_D, w=5)
    p.shape([(-130, -70), (-190, -40), (-190, 10), (-130, 20)], STEEL_D, w=4.5)                     # the claw
    p.fill([(-120, -64), (100, -64), (100, -38), (-120, -38)], STEEL_L, jitter=0.4, alpha=210)
    p.sparkle(-60, -56, 14)
    return p.done()


def seal(seed=1791):
    """A letter with a big wax-style seal in the light colour stamped with a tick (yes). Origin = centre."""
    p = Part(760, 620, 380, 310, seed=seed, pivot=(0, 0))
    letter = [(-340, -250), (340, -260), (350, 250), (-330, 260)]
    p.mask("lt", letter)
    p.fill(letter, PALE, jitter=0)
    p.fill([(80, -270), (360, -270), (360, 270), (30, 270)], PALE_D, clip="lt", jitter=0.8, alpha=170)
    p.outline(letter, w=6, gaps=3)
    for y in (-170, -120, -70):
        p.ink([(-270, y), (270 - abs(y) * 0.5, y)], w=3.4, color=STEEL_D)
    p.shape(ellipse(0, 90, 120, 114, 28), LIGHT, w=6)
    p.shape(ellipse(0, 90, 86, 82, 24), LIGHT_D, w=3.4)
    p.ink([(-50, 90), (-14, 134), (58, 30)], w=15, color=INK, taper=(0.1, 0.1))
    p.sparkle(-70, 40, 16)
    return p.done()


def hall_model(seed=1801):
    """The finished glass hall, big, for the stage. Origin = centre of the base."""
    p = Part(1500, 800, 750, 700, seed=seed, pivot=(0, 0))
    hall(p, 0, 0, 1.0, lit=True, seed=seed + 3)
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
        "room": derby_room(), "table": board_table(), "floor": floor_front(),
        "sky": night_sky(), "row": park_row(), "lawn": lawn(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": glow_pool(LIGHT), "pool_ultra": glow_pool(BLUE), "pool_dim": glow_pool(BLUE_D, (520, 560)),
        "sketch": [sketch(n) for n in (3, 8, 14, 99)], "pen": pen(),
        "plans": [plans(n) for n in range(5)], "plans_x": plans(4, True),
        "dome": brick_dome(), "news": newspaper(), "cal": [calendar(n) for n in range(4)], "roll": plan_roll(),
        "tag": bid_tag(), "hammer": hammer(), "seal": seal(), "hall": hall_model(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("room", "sky", "row"):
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


def room_set(P, t, blurred=False):
    return [Draw(P["room_b"] if blurred else P["room"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(500, 330), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.2))]


def park_set(P, t, blurred=False):
    sky, row = (P["sky_b"], P["row_b"]) if blurred else (P["sky"], P["row"])
    return [Draw(sky, T(0, 0), depth=0.25), Draw(row, T(0, 1130), depth=0.5),
            Draw(P["pool_dim"], T(560, 1200), depth=0.6, alpha=0.45), Draw(P["lawn"], T(0, 1200), depth=0.9)]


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
    def floor():
        return [Draw(P["floor"], T(0, 1500), depth=1.0)]

    def nib(t, cx, cy, r=60):
        """Where the pen's nib is: a small scribble around (cx, cy)."""
        return cx + r * math.sin(t * 5.1), cy + r * 0.45 * math.sin(t * 7.3 + 1)

    def s_open(t, k):                   # frame 0: the pink sketch big on the table, directors arguing behind it
        items = room_set(P, t)
        items += person(P, "paxton", t, "smug", at=(250, 960), scale=0.84, phase=0.4, tilt=3, blinkable=False)
        items += person(P, "chair", t, "talk" if int(t * 5) % 2 == 0 else "shock", at=(880, 950), scale=0.82, flip=True, phase=2.2, blinkable=False,
                        tilt=-2)
        nx, ny = nib(t, 520, 1230, 50)
        items += [Draw(P["table"], T(120, 1250), depth=1.0), Draw(P["pool_light"], T(560, 1250), depth=1.0, alpha=0.4),
                  Draw(P["sketch"][1], T(560, 1330) @ Rot(-4) @ S(0.82), depth=1.0), Draw(P["pen"], T(nx, ny + 100) @ Rot(-10), depth=1.0)]
        return items

    def s_sketch(t, k):                 # insert: the pen at work, the hall appearing line by line
        n = 1 if k < 0.45 else 2
        nx, ny = nib(t, 520 + 160 * (k - 0.5), 1270, 80)
        return (room_set(P, t, blurred=True) +
                [Draw(P["table"], T(-60, 1500), depth=1.0), Draw(P["pool_light"], T(540, 1260), depth=1.0, alpha=0.4),
                 Draw(P["sketch"][n], T(540, 1250) @ Rot(-3 + 2 * math.sin(t * 1.2)) @ S(1.22), depth=1.0),
                 Draw(P["pen"], T(nx, ny + 150) @ Rot(-10) @ S(1.25), depth=1.0)])

    def s_chair_wide(t, k):
        items = room_set(P, t)
        items += person(P, "chair", t, "talk" if talking(t, 1) else "neutral", at=(540, 960), scale=0.84, phase=1.0, blinkable=False)
        items += person(P, "paxton", t, "neutral", at=(930, 990), scale=0.7, flip=True, phase=2.4)
        items += [Draw(P["table"], T(120, 1250), depth=1.0), Draw(P["plans"][2], T(190, 1300) @ S(0.5), depth=1.0),
                  Draw(P["plans"][1], T(900, 1300) @ S(0.42), depth=1.0)]
        return items

    def s_piles(t, k):
        n = min(4, int(k * 5))
        items = room_set(P, t, blurred=True) + [Draw(P["table"], T(-60, 1500), depth=1.0)]
        for i, (x, s_) in enumerate(((220, 0.7), (540, 0.95), (860, 0.7))):
            d = spring(max(0, k * 3 - i * 0.5))
            items.append(Draw(P["plans"][min(4, n + (1 if i == 1 else 0))], T(x, 1420 - 160 * (1 - d)) @ Rot(2 * math.sin(t * 1.3 + i)) @ S(s_), depth=1.0))
        return items

    def s_chair_no(t, k):
        return (room_set(P, t, blurred=True) +
                person(P, "chair", t, "talk" if talking(t, 1) else "shock", at=(540, 900), tilt=-3 * math.sin(k * 5), pop=pulse(k * 2, 0.04), blinkable=False) + floor())

    def s_rejected(t, k):
        d = spring(k * 3)
        return (room_set(P, t, blurred=True) + [Draw(P["table"], T(-60, 1500), depth=1.0), Draw(P["pool_light"], T(540, 1250), depth=1.0, alpha=0.35),
                Draw(P["plans_x"], T(540, 1450) @ Rot(-3 * (1 - d) + 2 * math.sin(t * 1.3)) @ S(1.0 + 0.2 * d), depth=1.0)])

    def s_dome(t, k):
        a = spring(k * 2.6)
        return (room_set(P, t, blurred=True) + [Draw(P["table"], T(-60, 1500), depth=1.0), Draw(P["pool_light"], T(540, 1150), depth=1.0, alpha=0.4),
                Draw(P["dome"], T(540, 1480 + (1 - a) * 700) @ Rot(-4 + 3 * math.sin(t * 1.4)) @ S(1.1), depth=1.0)])

    def s_news(t, k):
        a = spring(k * 2.4)
        return (room_set(P, t, blurred=True) + floor() +
                [Draw(P["pool_light"], T(540, 1050), depth=1.0, alpha=0.4),
                 Draw(P["news"], T(540, 1040 + (1 - a) * 900) @ Rot(8 - 12 * a + 2 * math.sin(t * 1.5)) @ S(1.25), depth=1.0)])

    def s_fox_sad(t, k):
        return (room_set(P, t, blurred=True) +
                person(P, "fox", t, "sad" if k < 0.7 else "shock", at=(540, 900), tilt=-4 * math.sin(k * 5), blinkable=False) + floor())

    def s_pax_calm(t, k):
        return (room_set(P, t, blurred=True) +
                person(P, "paxton", t, "neutral" if k < 0.55 else "smug", at=(540, 900), tilt=2 * spring(k * 2), pop=pulse(k * 2, 0.03)) + floor())

    def s_pen_draw(t, k):
        nx, ny = nib(t, 560 + 200 * math.sin(k * 5), 1180, 70)
        return (room_set(P, t, blurred=True) +
                [Draw(P["table"], T(-60, 1500), depth=1.0), Draw(P["pool_light"], T(540, 1180), depth=1.0, alpha=0.4),
                 Draw(P["sketch"][3 if k > 0.4 else 2], T(540, 1200) @ Rot(-2) @ S(1.3), depth=1.0),
                 Draw(P["pen"], T(nx, ny + 150) @ Rot(-10) @ S(1.3), depth=1.0)])

    def s_calendar(t, k):
        n = min(3, 1 + int(k * 3.2))
        a = spring(k * 2.6)
        return (stage_set(P, t, "pool_ultra") +
                [Draw(P["cal"][n], T(540, 1000 + (1 - a) * 900) @ Rot(-3 + 3 * a + 2 * math.sin(t * 1.4)) @ S(1.1), depth=1.0)])

    def s_roll_wide(t, k):
        items = room_set(P, t)
        items += person(P, "paxton", t, "smug", at=(240, 960), scale=0.84, phase=0.7, tilt=2, blinkable=False)
        items += person(P, "chair", t, "shock", at=(880, 950), scale=0.82, flip=True, phase=2.0, blinkable=False, pop=pulse(k * 2, 0.04))
        slide = ease(min(1, k * 2))
        items += [Draw(P["table"], T(120, 1250), depth=1.0), Draw(P["roll"], T(160 + 400 * slide, 1230) @ S(0.55), depth=1.0)]
        return items

    def s_fox_bid(t, k):
        items = room_set(P, t, blurred=True)
        items += person(P, "fox", t, "smug", at=(380, 900), tilt=-2, blinkable=False, pop=pulse(k * 2.2, 0.04))
        items += floor()
        items.append(Draw(P["tag"], T(850, 1330 - 30 * spring(k * 3)) @ Rot(8 + 6 * math.sin(t * 2.6)) @ S(0.8), depth=1.0))
        return items

    def s_tag_hammer(t, k):
        a, b = spring(k * 2.6), spring(max(0, k - 0.25) * 2.6)
        return (stage_set(P, t, "pool_light") +
                [Draw(P["tag"], T(430, 940 + (1 - a) * 1000) @ Rot(-8 + 8 * a + 3 * math.sin(t * 2)) @ S(1.1), depth=1.0),
                 Draw(P["hammer"], T(760, 880 + (1 - b) * 1000) @ Rot(-24 + 6 * math.sin(t * 1.5)) @ S(1.05), depth=1.0)])

    def s_seal_wide(t, k):
        items = room_set(P, t)
        items += person(P, "chair", t, "smug", at=(240, 960), scale=0.84, phase=0.9, tilt=2 + 3 * math.sin(k * 8), blinkable=False)
        items += person(P, "fox", t, "smug", at=(880, 950), scale=0.84, flip=True, phase=2.1, blinkable=False)
        a = spring(k * 3)
        items += [Draw(P["table"], T(120, 1250), depth=1.0), Draw(P["seal"], T(560, 1280 - 50 * a) @ Rot(-4) @ S(0.5 + 0.1 * a), depth=1.0)]
        return items

    def s_park_wide(t, k):
        items = park_set(P, t)
        items += person(P, "paxton", t, "smug", at=(330, 1390), scale=0.48, phase=0.5, blinkable=False)
        items += person(P, "fox", t, "smug", at=(740, 1390), scale=0.5, flip=True, phase=1.9, blinkable=False)
        return items

    def s_hall_stage(t, k):
        a = spring(k * 2.2)
        return (stage_set(P, t, "pool_light") + [Draw(P["plinth"], T(540, 1520), depth=1.0),
                Draw(P["hall"], T(540, 1470 - 40 * a) @ S(0.9 + 0.05 * a), depth=1.0)])

    def s_pile_wait(t, k):
        items = room_set(P, t, blurred=True) + [Draw(P["table"], T(-60, 1500), depth=1.0)]
        for i, x in enumerate((180, 420, 660, 900)):
            items.append(Draw(P["plans_x"] if i % 2 == 0 else P["plans"][4], T(x, 1440 + 8 * math.sin(t * 1.3 + i)) @ S(0.6), depth=1.0))
        return items

    def s_three(t, k):
        ts = (wt(7, "drawing"), wt(7, "price"), wt(7, "builder"))
        def pop(i):
            return spring(max(0, (t - ts[i]) * 3.2))
        a, b, c = pop(0), pop(1), pop(2)
        return (stage_set(P, t, "pool_light") +
                [Draw(P["sketch"][3], T(310, 760 + (1 - a) * 900) @ Rot(-8 + 3 * math.sin(t * 1.6)) @ S(0.52), depth=1.0),
                 Draw(P["tag"], T(790, 760 + (1 - b) * 1000) @ Rot(7 + 3 * math.sin(t * 1.8)) @ S(0.62), depth=1.0),
                 Draw(P["hammer"], T(540, 1250 + (1 - c) * 900) @ Rot(-70 + 4 * math.sin(t * 1.5)) @ S(0.9), depth=1.0)])

    def s_fox_stage(t, k):
        return (stage_set(P, t) + person(P, "fox", t, "talk" if talking(t, 8) else "smug", at=(540, 840), arm_k=1, arm_rot=-60 + 24 * math.sin(k * 6), tilt=2) +
                [Draw(P["plinth"], T(540, 1270))])

    def s_home(t, k):
        n = min(5, int(k * 8) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    raw = [
        (0.0, "board", s_open, (560, 1180, 1.0, 0), (580, 1240, 1.12, 0.5)),
        (wt(0, "pink"), "board", s_sketch, (540, 1100, 1.0, 0), (540, 1080, 1.12, -0.8)),
        (L[1][0], "board", s_chair_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (wt(1, "245"), "board", s_piles, (540, 1100, 1.0, 0), (540, 1080, 1.14, 0)),
        (wt(1, "committee"), "board", s_chair_no, (540, 700, 1.8, 1), (540, 720, 1.95, -1)),
        (wt(1, "rejects"), "board", s_rejected, (540, 1100, 1.0, -2), (540, 1080, 1.2, 2)),
        (L[2][0], "board", s_dome, (540, 1100, 1.0, 2), (540, 1080, 1.14, -1)),
        (wt(2, "critics"), "board", s_news, (540, 1040, 1.0, -2), (540, 1020, 1.14, 1)),
        (wt(2, "too"), "board", s_fox_sad, (540, 700, 1.8, -1), (540, 720, 1.95, 1)),
        (L[3][0], "board", s_pax_calm, (540, 700, 1.8, 1), (540, 720, 1.95, -1)),
        (wt(3, "he"), "board", s_pen_draw, (540, 1100, 1.0, 0), (540, 1080, 1.14, 0)),
        (L[4][0], "stage", s_calendar, (540, 1000, 1.0, 0), (540, 980, 1.15, 0)),
        (wt(4, "his"), "board", s_roll_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (L[5][0], "board", s_fox_bid, (540, 900, 1.5, 1), (540, 880, 1.65, -1)),
        (wt(5, "bid"), "stage", s_tag_hammer, (540, 1000, 1.0, -2), (540, 980, 1.2, 2)),
        (wt(5, "in"), "board", s_seal_wide, (540, 1060, 1.0, 0), (540, 1040, 1.12, 0)),
        (L[6][0], "park", s_park_wide, (540, 1180, 1.0, 0), (540, 1150, 1.1, 0)),
        (wt(6, "within"), "stage", s_hall_stage, (540, 1100, 1.0, 0), (540, 1080, 1.14, 0)),
        (L[7][0], "board", s_pile_wait, (540, 1100, 1.0, 0), (540, 1080, 1.14, 0)),
        (wt(7, "the"), "stage", s_three, (540, 960, 1.0, 0), (540, 940, 1.12, 0)),
        (L[8][0], "stage", s_fox_stage, (540, 740, 1.5, -1), (540, 730, 1.65, 1)),
        (wt(8, "make"), "stage", s_home, (540, 960, 1.0, 0), (540, 940, 1.12, 0)),
    ]
    ends = [r[0] for r in raw[1:]] + [CTA_START]
    return [(r[0], e, r[2], r[3], r[4], r[1]) for r, e in zip(raw, ends)]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"blotting", "palace", "245", "rejects", "draws.", "plans", "bid", "low", "yes.", "opens", "drawing,", "price,", "builder.", "pay", "homepage."}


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

