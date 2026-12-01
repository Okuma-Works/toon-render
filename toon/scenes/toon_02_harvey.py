"""toon-02-harvey: "He cooked the dinner before the train arrived" (~50 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-02-harvey/story.md. Sources: sources/toon-02-harvey.md (content repo).
Voice: reels/toon-02-harvey/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Harvey, the cook, the crewman), new sets (depot, kitchen, carriage), light colour: jade.

Usage (from toon-render/toon):  python -P scenes/toon_02_harvey.py [stills|video]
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

kit.set_ink(brand.INK, brand.FINE)


def _dense(pts):
    """Few-point polygons (rectangles, slabs) get extra points on each edge so the smoothing keeps their corners."""
    if not isinstance(pts, (list, tuple)) or len(pts) > 10 or isinstance(pts[0], (int, float)):
        return pts
    out = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        out += [a, (a[0] + (b[0] - a[0]) / 3, a[1] + (b[1] - a[1]) / 3), (a[0] + 2 * (b[0] - a[0]) / 3, a[1] + 2 * (b[1] - a[1]) / 3)]
    return out


for _n in ("mask", "shape", "outline"):
    _f = getattr(Part, _n)
    setattr(Part, _n, (lambda f: lambda self, pts, *a, **k: f(self, _dense(pts), *a, **k))(_f))
_ff = Part.fill
Part.fill = lambda self, pts, color, *a, **k: _ff(self, _dense(pts), color, *a, **k)
REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-02-harvey"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE

# ── locked palette: Okuma core + ONE light colour (jade) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]
LIGHT_D = hexrgb("#1c7a49")
LIGHT_DD = hexrgb("#0f3b2a")
LILAC = hexrgb("#dcd8ee")
SKY = hexrgb("#10142a")
SKY_2 = hexrgb("#161c3c")
WALL, WALL_D = hexrgb("#1a1e2e"), hexrgb("#11141f")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
IRON, IRON_D = hexrgb("#242a40"), hexrgb("#151a2b")
SK_H = (hexrgb("#ec9479"), hexrgb("#9a5470"), hexrgb("#f4a98c"))      # Harvey
SK_C = (hexrgb("#b9704f"), hexrgb("#74406a"), hexrgb("#cf8a66"))      # the cook
SK_R = (hexrgb("#f0b090"), hexrgb("#a05c72"), hexrgb("#f7c4a6"))      # the crewman
GREY_FOOD, GREY_FOOD_D = hexrgb("#7d8190"), hexrgb("#575b6b")


def line_t(i):
    ws = [w for w in VO["words"] if w["line"] == i]
    return ws[0]["s"], ws[-1]["e"]


def tube(center, widths):
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


def hand_fingers(p, x0, y0, n, length, thick, skin, lit=True, angle=0.0, spread=0.0):
    """Padded fingers with knuckle creases and a short dark nail that stops at the tip."""
    tone, tone_d = (skin[0], skin[1]) if lit else (skin[1], hexrgb("#5c2f5a"))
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


# ══ CAST: heads (one factory, three very different people) ═══════════════════════════════════

def head(spec, expr, seed):
    """expr: neutral | blink | talk | smug | shock | joy | angry. Pivot = neck; chin sits at y ~ 0."""
    p = Part(700, 1180, 350, 1100, seed=seed, pivot=(0, -30))
    fw, ft, jw = spec["fw"], spec["ft"], spec["jw"]
    sk, sk_d, sk_l = spec["skin"]
    jaw = {"talk": 0.7, "shock": 1.2, "joy": 1.0, "angry": 0.25}.get(expr, 0.0)
    dy = jaw * 30
    ey, yn, my, ex = -ft * 0.64, -ft * 0.34, -ft * 0.24, fw * 0.34
    face = [(-fw * .55, -ft), (-fw * .9, -ft * .84), (-fw, -ft * .58), (-fw * .97, -ft * .32), (-jw * 1.12, -ft * .17),
            (-jw * .72, -ft * .07), (-jw * .3, dy - 4), (0, dy), (jw * .3, dy - 4), (jw * .72, -ft * .07),
            (jw * 1.12, -ft * .17), (fw * .97, -ft * .32), (fw, -ft * .58), (fw * .9, -ft * .84), (fw * .55, -ft),
            (0, -ft - 24)]
    ear = spec.get("ear", 24)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * fw * 1.0, ey + 36, ear, ear * 1.9, 14), sk if sx < 0 else sk_d, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, sk, jitter=0)
    p.fill([(fw * .35, -ft - 60), (fw * 1.3, -ft - 60), (fw * 1.3, 60), (-fw * .1, 60), (fw * .2, -ft * .4)], sk_d,
           clip="face", jitter=1.2)
    p.fill([(-fw * .75, -ft * .85), (-fw * .4, -ft * .95), (-fw * .3, -ft * .8), (-fw * .65, -ft * .7)], sk_l,
           clip="face", jitter=0.8)
    # eyes: hooded, bags, lilac whites, thick lash line
    ry0, rx0 = spec.get("eye", (13, 24))[0], spec.get("eye", (13, 24))[1]
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * ex, ey
        p.ink([(cx - 26, cy + 28), (cx, cy + 34), (cx + 26, cy + 26)], w=2.6, color=FINE, alpha=210)
        if expr == "blink":
            p.ink([(cx - 26, cy), (cx, cy + 8), (cx + 26, cy)], w=6.5)
        elif expr == "joy":
            p.ink([(cx - 28, cy + 6), (cx, cy - 16), (cx + 28, cy + 6)], w=7)
        else:
            ry = {"shock": 26, "smug": 9, "angry": 11}.get(expr, ry0)
            rx = 31 if expr == "shock" else rx0
            p.shape(ellipse(cx, cy, rx, ry, 16), LILAC, w=3)
            pr = 3.2 if expr == "shock" else 6.5
            off = {"smug": 9, "angry": 0}.get(expr, 0)
            p.fill(ellipse(cx + off, cy + 1, pr, pr, 10), INK, jitter=0)
            if expr != "shock":
                p.fill([(cx - rx - 5, cy - ry - 20), (cx + rx + 5, cy - ry - 20), (cx + rx + 5, cy - ry + 5),
                        (cx - rx - 5, cy - ry + 5)], sk if sx < 0 else sk_d, jitter=0.4)
            p.ink([(cx - rx - 4, cy - ry + 5), (cx, cy - ry + 9), (cx + rx + 4, cy - ry + 4)], w=6.5)
        lift_o, lift_i = {"shock": (-26, -26), "angry": (-4, 20), "smug": (0, 0), "joy": (-12, -12)}.get(expr, (0, 0))
        extra = -8 if (expr == "smug" and sx > 0) else 0
        p.ink([(cx + sx * 36, cy - 50 + lift_o + extra), (cx, cy - 58 + (lift_o + lift_i) / 2 + extra),
               (cx - sx * 34, cy - 48 + lift_i + extra)], w=spec.get("brow", 9), color=spec.get("browc"), taper=(0.15, 0.5))
    # nose
    p.reseed(seed + 20)
    ns = spec.get("nose", 1.0)
    nose = [(-14, ey + 22), (14, ey + 22), (30 * ns, yn - 70), (46 * ns, yn - 24), (32 * ns, yn + 2), (0, yn + 6),
            (-30 * ns, yn - 4), (-22 * ns, yn - 70)]
    p.mask("nose", nose)
    p.fill(nose, sk, jitter=0)
    p.fill([(16, ey), (90, ey), (90, yn + 10), (12, yn + 6)], sk_d, clip="nose", jitter=0.5)
    p.ink([(-22 * ns, yn - 70), (-30 * ns, yn - 6), (0, yn + 6), (32 * ns, yn + 2), (46 * ns, yn - 26)], w=4.5)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 14 * ns + 8, yn - 2, 6, 4, 8), INK, jitter=0)
    # mouth: open shapes drop the jaw
    p.reseed(seed + 30)
    if expr in ("talk", "shock", "joy"):
        mw = {"talk": 46, "shock": 40, "joy": 74}[expr]
        mouth = [(-mw, my - 6), (0, my), (mw, my - 6), (mw * .7, my + 26 + dy * .6), (0, my + 38 + dy),
                 (-mw * .7, my + 26 + dy * .6)]
        p.mask("mouth", mouth, jitter=0.3)
        p.fill(mouth, FINE, jitter=0)
        p.fill(ellipse(0, my + 34 + dy, mw * 0.6, 12, 12), hexrgb("#d9576a"), clip="mouth", jitter=0)
        for x in np.linspace(-mw * .7, mw * .7, 5)[:-1]:
            p.fill([(x + 2, my - 4), (x + mw * .33, my - 4), (x + mw * .33, my + 10), (x + 2, my + 10)], PALE,
                   clip="mouth", jitter=0.2)
        p.ink(mouth + [mouth[0]], w=5, taper=(0.1, 0.1))
    elif expr == "smug":
        p.ink([(-44, my + 4), (0, my + 10), (50, my - 12)], w=5.5)
        p.ink([(54, my - 16), (64, my - 4)], w=3.5)
    elif expr == "angry":
        p.ink([(-46, my + 12), (0, my - 2), (46, my + 12)], w=6)
        p.ink([(-30, my + 14), (30, my + 14)], w=3, color=FINE)
    else:
        p.ink([(-40, my + 2), (0, my + 8), (42, my)], w=5)
    p.ink([(-46, -ft * .08 + dy), (0, -ft * .04 + dy), (46, -ft * .08 + dy)], w=3.5, color=FINE)  # chin crease
    p.reseed(seed + 50)
    p.ticks(ellipse(-fw * .45, -ft * .4, 40, 40, 12), n=10, length=(3, 6), w=1.7, color=FINE, alpha=140)
    spec["deco"](p, expr, dict(fw=fw, ft=ft, jw=jw, ey=ey, ex=ex, yn=yn, my=my, dy=dy), seed)
    p.outline(face, w=5.2, gaps=3)
    return p.done()


def harvey_deco(p, expr, c, seed):
    """Fred Harvey: bald dome, white mutton-chop whiskers, bushy moustache, round spectacles."""
    fw, ft, jw, ey, ex, my, dy = c["fw"], c["ft"], c["jw"], c["ey"], c["ex"], c["my"], c["dy"]
    for sx in (-1, 1):
        p.reseed(seed + 60 + sx)
        hair = [(sx * fw * .96, -ft * .78), (sx * (fw + 36), -ft * .64), (sx * (fw + 42), -ft * .44), (sx * fw * .98, -ft * .32),
                (sx * fw * .88, -ft * .52)]
        p.shape(hair, PALE if sx < 0 else PALE_D, w=4, jitter=1.4)
        chop = [(sx * fw * .94, -ft * .46), (sx * (fw + 50), -ft * .30), (sx * (fw + 60), -ft * .12), (sx * jw * .95, dy * .8 + 16),
                (sx * jw * .42, dy - 6), (sx * jw * .62, -ft * .10), (sx * fw * .66, -ft * .30)]
        p.shape(chop, PALE if sx < 0 else PALE_D, w=4.5, jitter=1.6)
        p.dash_row([(sx * fw * .9, -ft * .42), (sx * (fw + 40), -ft * .2), (sx * jw * .9, dy * .6 + 6)], spacing=11, length=9,
                   w=2, color=FINE, angle=1.3)
    p.reseed(seed + 66)
    stache = [(-fw * .62, my - 30), (-fw * .3, my - 52), (0, my - 40), (fw * .3, my - 52), (fw * .62, my - 30),
              (fw * .74, my + 12), (fw * .38, my - 4), (0, my - 14), (-fw * .38, my - 4), (-fw * .74, my + 12)]
    p.shape(stache, PALE, w=4.5, jitter=1.4)
    p.dash_row([(-fw * .6, my - 20), (0, my - 34), (fw * .6, my - 20)], spacing=10, length=8, w=2, color=FINE, angle=1.2)
    for sx in (-1, 1):                                                     # round spectacles
        p.reseed(seed + 70 + sx)
        p.ink(ellipse(sx * ex, ey, 52, 47, 22), w=4.5, closed=True)
        p.ink([(sx * (ex + 50), ey - 6), (sx * (ex + 92), ey - 14)], w=3.5)
    p.ink([(-ex + 52, ey - 6), (-8, ey - 20), (8, ey - 20), (ex - 52, ey - 6)], w=4)
    p.sparkle(-ex - 22, ey - 24, 10)
    p.sparkle(ex - 20, ey - 26, 8)


def cook_deco(p, expr, c, seed):
    """The cook: round cheeks, double chin, droopy moustache, tall pleated toque."""
    fw, ft, jw, ey, ex, my, dy = c["fw"], c["ft"], c["jw"], c["ey"], c["ex"], c["my"], c["dy"]
    for sx in (-1, 1):                                                     # cheek apples
        p.reseed(seed + 80 + sx)
        p.fill(ellipse(sx * fw * .62, ey + 80, 54, 40, 14), SK_C[2] if sx < 0 else SK_C[0], jitter=0.6, alpha=190)
    p.reseed(seed + 82)
    p.ink([(-jw * .8, dy + 6), (0, dy + 28), (jw * .8, dy + 6)], w=4)           # double chin
    p.ink([(-jw * .55, dy + 24), (0, dy + 40), (jw * .55, dy + 24)], w=3, color=FINE)
    stache = [(0, my - 32), (-50, my - 44), (-110, my - 20), (-150, my + 40), (-124, my + 26), (-80, my - 6), (0, my - 14),
              (80, my - 6), (124, my + 26), (150, my + 40), (110, my - 20), (50, my - 44)]
    p.fill(stache, INK, jitter=1.6)
    for k in range(5):
        x = 18 + k * 20
        p.ink([(-x, my - 18), (-x - 6, my - 6)], w=2.4, color=PALE_D, alpha=120)
    p.reseed(seed + 90)                                                    # toque
    for i, (x, y, rx, ry) in enumerate(((-130, -ft * 1.2, 120, 130), (120, -ft * 1.22, 130, 130), (0, -ft * 1.46, 150, 150),
                                         (-190, -ft * 1.05, 80, 90), (190, -ft * 1.06, 84, 90))):
        p.shape(ellipse(x, y, rx, ry, 22), brand.OFFWHITE, w=4.5)
    band = [(-fw * .9, -ft * .92), (fw * .9, -ft * .92), (fw * .86, -ft * 1.16), (-fw * .86, -ft * 1.16)]
    p.shape(band, brand.OFFWHITE, w=5, jitter=0.8)
    p.fill([(fw * .3, -ft * .9), (fw * .92, -ft * .9), (fw * .88, -ft * 1.18), (fw * .3, -ft * 1.18)], PALE_D, jitter=0.6, alpha=170)
    for x in (-fw * .5, -fw * .1, fw * .3, fw * .66):
        p.ink([(x, -ft * .94), (x + 8, -ft * 1.14)], w=3, color=FINE)


def crew_deco(p, expr, c, seed):
    """The crewman: long thin face, big ears, stubble, railway peaked cap with a jade badge."""
    fw, ft, jw, ey, ex, my, dy = c["fw"], c["ft"], c["jw"], c["ey"], c["ex"], c["my"], c["dy"]
    p.reseed(seed + 80)
    p.ticks([(-jw * .9, -ft * .24), (jw * .9, -ft * .24), (jw * .5, -8), (-jw * .5, -8)], n=46, length=(3, 6), w=1.8, color=FINE, alpha=200)
    p.ticks([(-jw * .5, my - 34), (jw * .5, my - 34), (jw * .45, my - 6), (-jw * .45, my - 6)], n=14, length=(3, 5), w=1.6, color=FINE, alpha=170)
    p.reseed(seed + 90)
    crown = [(-fw * 1.0, -ft * .80), (fw * 1.0, -ft * .80), (fw * .92, -ft * 1.0), (fw * .4, -ft * 1.12), (-fw * .4, -ft * 1.12),
             (-fw * .92, -ft * 1.0)]
    p.shape(crown, BLUE_D, w=5, jitter=1.0)
    p.fill([(fw * .2, -ft * 1.14), (fw * 1.05, -ft * 1.0), (fw * 1.05, -ft * .78), (fw * .15, -ft * .78)], hexrgb("#161e6e"), jitter=0.5)
    p.shape([(-fw * 1.04, -ft * .80), (fw * 1.04, -ft * .80), (fw * 1.04, -ft * .88), (-fw * 1.04, -ft * .88)], BLUE, w=4)
    visor = [(-fw * 1.08, -ft * .79), (fw * 1.08, -ft * .79), (fw * 1.3, -ft * .74), (fw * .6, -ft * .70), (-fw * .6, -ft * .70),
             (-fw * 1.3, -ft * .74)]
    p.shape(visor, INK, w=4, jitter=0.8)
    p.shape(ellipse(0, -ft * .94, 48, 36, 16), LIGHT, w=3.5)
    p.ink([(-22, -ft * .94), (22, -ft * .94)], w=4, color=LIGHT_DD)
    p.sparkle(-18, -ft * .94 - 14, 12)


HEADS = {
    "harvey": dict(fw=210, ft=610, jw=150, skin=SK_H, nose=1.35, ear=26, brow=10, browc=PALE_D, deco=harvey_deco),
    "cook": dict(fw=250, ft=540, jw=222, skin=SK_C, nose=0.85, ear=22, eye=(11, 20), deco=cook_deco),
    "crew": dict(fw=165, ft=670, jw=118, skin=SK_R, nose=1.15, ear=42, eye=(15, 22), deco=crew_deco),
}
EXPRS = {"harvey": ("neutral", "blink", "smug", "shock", "angry", "joy"),
         "cook": ("neutral", "blink", "shock", "joy", "smug"),
         "crew": ("neutral", "blink", "smug", "shock", "talk")}


# ══ CAST: bodies and arms ═══════════════════════════════════════════════════════════════════

BODY_W = {"harvey": 1.0, "cook": 1.3, "crew": 0.88}
SKINS = {"harvey": SK_H, "cook": SK_C, "crew": SK_R}


def body(kind, seed=231):
    """Torso from the neck down. Pivot = neck. harvey: frock coat, brocade vest, bow tie; cook: double-breasted whites;
    crew: ultramarine railway jacket with jade buttons and a watch chain."""
    bw = BODY_W[kind]
    sk = SKINS[kind]
    p = Part(800, 900, 400, 80, seed=seed, pivot=(0, 0))
    p.shape([(-52, -30), (52, -30), (60, 50), (-60, 50)], sk[1], w=4)
    shirt = [(-46, 14), (-170 * bw, 70), (-230 * bw, 170), (-252 * bw, 820), (252 * bw, 820), (230 * bw, 170), (170 * bw, 70), (46, 14)]
    base, shade = {"harvey": (BLUE_D, hexrgb("#161e6e")), "cook": (brand.OFFWHITE, PALE_D), "crew": (BLUE, BLUE_D)}[kind]
    p.mask("shirt", shirt)
    p.fill(shirt, base, jitter=0)
    p.fill([(60, -10), (320, -10), (320, 840), (20, 840), (90 * bw, 300)], shade, clip="shirt", jitter=1.0)
    p.outline(shirt, w=5, gaps=3)
    if kind == "harvey":
        vest = [(-50, 16), (50, 16), (130, 320), (110, 840), (-110, 840), (-130, 320)]
        p.shape(vest, PALE_D, w=4.5)
        for i in range(-2, 3):                                             # brocade: jade lozenges on the vest
            for j in range(6):
                x, y = i * 44 + (22 if j % 2 else 0), 120 + j * 100
                p.fill([(x, y - 22), (x + 16, y), (x, y + 22), (x - 16, y)], LIGHT_D, jitter=0.4)
        p.ink([(-60, 16), (-130, 330)], w=4)
        p.ink([(60, 16), (130, 330)], w=4)
        p.ink([(-100, 360), (0, 420), (96, 380)], w=3.5, color=LIGHT)           # watch chain
        p.shape(ellipse(100, 380, 14, 14, 10), LIGHT, w=3)
        p.shape([(-44, 10), (0, 30), (44, 10), (44, 52), (0, 36), (-44, 52)], brand.OFFWHITE, w=3.5)   # bow tie
        p.fill(ellipse(0, 28, 10, 10, 8), BLUE, jitter=0)
    elif kind == "cook":
        for sx in (-1, 1):
            for k in range(5):
                p.shape(ellipse(sx * 70, 150 + k * 110, 14, 14, 10), PALE_D, w=3.5)
        p.ink([(0, 40), (0, 840)], w=3.5, color=FINE)
        p.shape([(-70, 14), (70, 14), (40, 120), (-40, 120)], LIGHT, w=4)
        p.dash_row([(-60, 40), (0, 60), (60, 40)], spacing=10, length=6, w=2, color=LIGHT_DD, angle=1.3)
        p.fill([(0, 250), (200, 250), (210, 470), (0, 470)], PALE_D, clip="shirt", jitter=0.8, alpha=120)
        p.ink([(-160, 500), (-60, 480), (60, 500), (160, 480)], w=3, color=FINE)       # an apron stain (a tick row)
    else:
        for k in range(4):
            for sx in (-1, 1):
                p.shape(ellipse(sx * 46, 180 + k * 100, 13, 13, 10), LIGHT, w=3)
        p.ink([(0, 40), (0, 840)], w=3.5, color=BLUE_D)
        p.ink([(-60, 16), (-40, 300)], w=4)
        p.ink([(60, 16), (40, 300)], w=4)
        p.ink([(-130, 300), (-60, 360), (40, 330), (110, 300)], w=3.5, color=LIGHT)    # watch chain
        p.shape([(-60, 70), (-14, 14), (14, 14), (60, 70), (0, 90)], brand.OFFWHITE, w=3.5)  # neckerchief
        p.sparkle(100, 296, 12)
    return p.done()


def arm(kind, prop, seed=241):
    """The lit arm reaching forward (+x) from the shoulder, holding `prop` (None | pan | mallet | menu | key). Pivot = shoulder."""
    sleeve_c, sleeve_d = {"harvey": (BLUE_D, hexrgb("#161e6e")), "cook": (brand.OFFWHITE, PALE_D), "crew": (BLUE, BLUE_D)}[kind]
    sk = SKINS[kind]
    wid = [120 * BODY_W[kind] ** 0.5, 108, 96, 84]
    p = Part(760, 640, 140, 220, seed=seed, pivot=(0, 0))
    p.shape(tube([(0, 0), (90, 120), (200, 170), (330, 160)], wid), sleeve_c, w=4.5)
    p.fill(tube([(150, 150), (330, 164)], [36, 30]), sleeve_d, jitter=0.5)
    p.shape([(320, 120), (376, 116), (392, 200), (330, 208)], sk[0], w=4)
    if kind == "cook":
        p.shape([(300, 108), (346, 104), (350, 208), (304, 212)], brand.OFFWHITE, w=3.5)       # cuff
    if prop == "pan":
        p.shape(tube([(380, 164), (520, 156)], [26, 22]), IRON, w=4)                        # handle
        p.shape(ellipse(660, 160, 130, 30, 24), IRON, w=5)
        p.fill(ellipse(660, 154, 114, 20, 22), IRON_D, jitter=0.4)
        p.shape(ellipse(650, 138, 80, 24, 18), PALE, w=3.5)
        for (x, y, c) in ((620, 120, LIGHT), (680, 126, SK_H[2]), (650, 112, LIGHT)):
            p.shape(ellipse(x, y, 20, 14, 10), c, w=3)
        p.sparkle(560, 136, 12)
    elif prop == "mallet":
        p.shape(tube([(360, 170), (470, 60), (540, 0)], [22, 20, 18]), WOOD, w=4)
        p.shape(ellipse(566, -20, 52, 44, 18), LIGHT_D, w=4.5)
        p.sparkle(548, -34, 12)
    elif prop == "menu":
        p.shape([(380, 0), (520, 8), (532, 250), (376, 244)], brand.OFFWHITE, w=4.5)
        p.fill([(392, 18), (508, 22), (508, 56), (392, 52)], LIGHT, jitter=0.4)
        for y in (88, 120, 152, 184, 214):
            p.ink([(396, y), (500, y + 2)], w=3.4, color=BLUE_D)
            p.dots([(396, y - 3), (410, y + 3)], n=2, r=(2, 3), color=BLUE_D)
    elif prop == "key":
        p.shape(tube([(380, 150), (470, 120)], [14, 12]), LIGHT, w=3.5)
        p.shape(ellipse(520, 112, 34, 34, 16), LIGHT, w=4)
        p.fill(ellipse(520, 112, 14, 14, 10), brand.BLACK, jitter=0)
        p.shape([(400, 140), (400, 176), (426, 176), (426, 140)], LIGHT, w=3)
        p.sparkle(510, 98, 14)
    hand_fingers(p, 352, 112, 4, 70, 22, sk, lit=True)
    return p.done()


def rest_arm(kind, seed=251):
    sleeve_c, sleeve_d = {"harvey": (BLUE_D, hexrgb("#161e6e")), "cook": (brand.OFFWHITE, PALE_D), "crew": (BLUE, BLUE_D)}[kind]
    sk = SKINS[kind]
    p = Part(500, 760, 140, 160, seed=seed, pivot=(0, 0))
    p.shape(tube([(0, 0), (20, 220), (40, 420), (50, 540)], [120 * BODY_W[kind] ** 0.5, 106, 94, 82]), sleeve_c, w=4.5)
    p.fill(tube([(30, 200), (50, 540)], [34, 28]), sleeve_d, jitter=0.5)
    p.shape(ellipse(52, 580, 54, 46, 16), sk[1], w=4)                                  # a loose fist in shade
    for x in (24, 50, 76):
        p.ink([(x, 560), (x + 2, 596)], w=2.6, color=FINE)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def gong_stand(seed=401):
    """A big brass gong hung in a wooden frame (the disc is drawn separately so it can swing and ring)."""
    p = Part(760, 900, 380, 80, seed=seed)
    for sx in (-1, 1):
        p.shape([(sx * 300 - 24, 0), (sx * 300 + 24, 0), (sx * 320 + 30, 800), (sx * 320 - 30, 800)], WOOD, w=5)
        p.ticks([(sx * 300 - 20, 20), (sx * 300 + 20, 20), (sx * 320 + 24, 780), (sx * 320 - 24, 780)], n=14, length=(6, 12),
                w=1.8, angle=1.5, color=FINE, alpha=170)
    p.shape([(-340, -10), (340, -10), (340, 36), (-340, 36)], WOOD, w=5)
    p.ink([(0, 36), (0, 90)], w=4)
    return p.done()


def gong_disc(seed=411):
    p = Part(640, 640, 320, 320, seed=seed)
    p.shape(ellipse(0, 0, 270, 270, 36), LIGHT_D, w=6)
    p.shape(ellipse(0, 0, 220, 220, 32), LIGHT, w=4)
    p.fill([(60, -240), (260, -140), (260, 160), (-40, 240), (80, 40)], LIGHT_D, clip=None, jitter=1.0, alpha=140)
    p.shape(ellipse(0, 0, 70, 70, 20), LIGHT_D, w=4.5)
    p.ink(ellipse(0, 0, 150, 150, 28)[2:20], w=3, color=LIGHT_DD)
    p.dash_row([(-170, -60), (-100, -150), (0, -180)], spacing=16, length=8, w=2.4, color=LIGHT_DD, angle=1.4)
    p.sparkle(-120, -110, 24)
    return p.done()


def ring_wave(seed=421):
    p = Part(700, 700, 350, 350, seed=seed)
    p.ink(ellipse(0, 0, 300, 300, 40)[:30], w=7, color=LIGHT, alpha=170, taper=(0.15, 0.15))
    p.ink(ellipse(0, 0, 330, 330, 40)[8:34], w=4, color=LIGHT, alpha=110, taper=(0.15, 0.15))
    return p.done()


def wheel(seed=431):
    p = Part(300, 300, 150, 150, seed=seed)
    p.shape(ellipse(0, 0, 130, 130, 28), IRON, w=6)
    p.shape(ellipse(0, 0, 100, 100, 26), IRON_D, w=3.5, line=False)
    for a in range(0, 360, 45):
        r = math.radians(a)
        p.ink([(0, 0), (112 * math.cos(r), 112 * math.sin(r))], w=6, color=PALE_D, taper=(0.1, 0.1))
    p.shape(ellipse(0, 0, 26, 26, 12), PALE_D, w=4)
    p.sparkle(60, -70, 14)
    return p.done()


def loco(seed=441):
    """A steam locomotive in side view, facing left, with a jade headlamp. Wheels are separate parts."""
    p = Part(1700, 1000, 850, 760, seed=seed)
    p.shape([(-760, -60), (560, -60), (560, 160), (-760, 160)], hexrgb("#3a3f66"), w=6)                    # frame
    boiler = [(-740, -300), (200, -300), (200, 60), (-740, 60)]
    p.mask("boiler", boiler)
    p.fill(boiler, BLUE_D, jitter=0)
    p.fill([(-300, -320), (220, -320), (220, 80), (-420, 80)], hexrgb("#161e6e"), clip="boiler", jitter=1.0)
    p.fill([(-740, -300), (-640, -300), (-640, 60), (-740, 60)], PALE_D, clip="boiler", jitter=0.5, alpha=180)
    p.outline(boiler, w=6)
    for x in (-560, -380, -200):
        p.ink([(x, -300), (x, 60)], w=4, color=BLUE_D)
    p.shape([(-730, -420), (-620, -420), (-590, -300), (-760, -300)], IRON, w=5)             # funnel
    p.shape([(-770, -440), (-580, -440), (-590, -410), (-760, -410)], IRON_D, w=4)
    p.shape(ellipse(-400, -340, 70, 40, 18), LIGHT_D, w=4.5)                                  # dome
    p.shape([(200, -480), (560, -480), (560, 100), (200, 100)], BLUE_D, w=6)                     # cab
    p.shape([(180, -500), (600, -500), (600, -460), (180, -460)], IRON_D, w=5)
    p.shape([(250, -400), (400, -400), (400, -200), (250, -200)], LIGHT, w=5)                  # lit cab window
    p.ink([(325, -400), (325, -200)], w=4)
    p.sparkle(280, -380, 16)
    p.shape([(-800, -250), (-740, -280), (-740, -120), (-800, -100)], LIGHT, w=5)             # headlamp (face left)
    p.sparkle(-785, -230, 16)
    p.shape([(-840, 60), (-740, 40), (-740, 170), (-820, 200)], IRON_D, w=5)                  # cowcatcher
    for k in range(5):
        p.ink([(-830 + k * 18, 60 + k * 26), (-745, 60 + k * 14)], w=3, color=PALE_D)
    return p.done()


def puff(seed):
    p = Part(300, 260, 150, 130, seed=seed)
    for i, (x, y, r) in enumerate(((-50, 10, 56), (20, -10, 66), (70, 20, 48), (0, 34, 52))):
        p.fill(ellipse(x, y, r, r * 0.86, 18), PALE if i % 2 else PALE_D, jitter=0.6, alpha=235)
    p.outline(ellipse(10, 6, 100, 76, 18), w=3.5, gaps=3)
    return p.done()


def plate(kind, seed=451):
    """A dinner plate seen from the front-above. kind: sad (grey scraps, a bone) | good (roast, mash, jade peas)."""
    p = Part(700, 460, 350, 230, seed=seed)
    p.shape(ellipse(0, 40, 320, 120, 30), brand.OFFWHITE, w=5)
    p.fill(ellipse(40, 56, 250, 70, 26), PALE_D, jitter=0.5, alpha=160)
    p.shape(ellipse(0, 30, 210, 70, 26), PALE, w=3.5, line=False)
    if kind == "sad":
        p.shape(ellipse(-60, 20, 90, 34, 16), GREY_FOOD, w=4)
        p.shape(ellipse(70, 28, 70, 26, 14), GREY_FOOD_D, w=4)
        p.shape([(-30, 0), (60, -6), (66, 10), (-20, 14)], PALE, w=3.5)
        p.shape(ellipse(80, -2, 12, 12, 8), PALE, w=3)
        p.ticks(ellipse(0, 20, 120, 30, 12), n=10, length=(4, 8), w=2, color=FINE)
    else:
        p.shape([(-130, -10), (10, -50), (110, -20), (90, 40), (-100, 50)], SK_H[1], w=5)
        p.fill([(-110, -8), (0, -38), (90, -16)], SK_H[0], jitter=0.6)
        p.shape(ellipse(120, 20, 80, 42, 16), brand.OFFWHITE, w=4)
        for (x, y) in ((-110, 40), (-80, 56), (-140, 54), (-60, 36)):
            p.shape(ellipse(x, y, 18, 16, 10), LIGHT, w=3)
        p.sparkle(-20, -34, 16)
    return p.done()


def steam_curl(seed=461):
    p = Part(160, 400, 80, 380, seed=seed)
    p.ink([(0, 0), (30, -80), (-26, -160), (24, -240), (-10, -330)], w=14, color=PALE, alpha=190, taper=(0.1, 0.9), wobble=2)
    return p.done()


def telegraph_key(seed=471):
    p = Part(900, 560, 400, 300, seed=seed)
    p.shape([(-360, -10), (360, -10), (400, 220), (-400, 220)], hexrgb("#3c3560"), w=6)
    p.fill([(100, -20), (380, -20), (420, 230), (60, 230)], hexrgb("#2a2548"), jitter=0.8)
    p.ticks([(-340, 20), (340, 20), (380, 200), (-380, 200)], n=24, length=(8, 16), w=1.8, angle=0.05, color=FINE, alpha=170)
    p.shape([(-200, -40), (200, -40), (230, 0), (-230, 0)], LIGHT_D, w=4.5)               # brass base plate
    p.shape([(-190, -150), (210, -190), (222, -158), (-180, -116)], LIGHT, w=5)           # the lever
    p.shape(ellipse(-190, -170, 60, 46, 18), IRON, w=5)                                   # the knob
    p.sparkle(-200, -190, 18)
    p.shape(ellipse(210, -150, 24, 24, 12), LIGHT_D, w=4)
    p.shape([(-60, -20), (80, -20), (80, 6), (-60, 6)], LIGHT_D, w=3)
    p.ink([(400, 180), (500, 150), (640, 150)], w=5)                                      # wire away to the right
    return p.done()


def wire_spark(seed=481):
    p = Part(120, 120, 60, 60, seed=seed)
    p.fill(ellipse(0, 0, 50, 50, 20), LIGHT, jitter=0, alpha=90)
    p.fill(ellipse(0, 0, 22, 22, 14), LIGHT, jitter=0)
    p.fill(ellipse(0, 0, 9, 9, 10), brand.OFFWHITE, jitter=0)
    return p.done().blurred(2)


def pan_prop(seed=491):
    p = Part(900, 380, 450, 190, seed=seed)
    p.shape(tube([(120, 20), (420, 20)], [34, 26]), IRON, w=5)
    p.shape(ellipse(-100, 30, 280, 70, 28), IRON, w=6)
    p.fill(ellipse(-100, 14, 240, 48, 26), IRON_D, jitter=0.5)
    p.shape(ellipse(-110, 6, 160, 34, 22), PALE, w=3.5)
    for k, (x, y) in enumerate(((-200, 0), (-100, -4), (-20, 4), (-150, 12))):
        p.shape(ellipse(x, y, 40, 22, 12), SK_H[1] if k % 2 else SK_H[0], w=3.5)
    p.shape(ellipse(-60, -4, 18, 14, 10), LIGHT, w=3)
    p.sparkle(-300, 0, 18)
    return p.done()


def homepage(stage_n: int, seed=501):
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


# ══ SETS: the depot at night, the kitchen, the carriage ═══════════════════════════════════════

def sky_layer(seed=301):
    p = Part(1900, 1800, 400, 300, seed=seed)
    p.fill([(-400, -300), (1500, -300), (1500, 1500), (-400, 1500)], SKY, jitter=0, smooth=False)
    p.fill([(-400, -300), (1500, -300), (1500, 380), (-400, 900)], SKY_2, jitter=0, smooth=False)       # a hard diagonal
    p.dots([(-380, -280), (1480, -280), (1480, 800), (-380, 800)], n=70, r=(1.4, 3.0), color=brand.OFFWHITE, alpha=210)
    p.shape(ellipse(850, 300, 70, 70, 28), PALE, w=3.5)
    p.fill(ellipse(880, 290, 52, 56, 22), PALE_D, jitter=0.4, alpha=120)
    p.sparkle(830, 270, 22)
    for k, (x, y, w) in enumerate(((100, 520, 420), (700, 640, 520), (300, 760, 360))):                   # flat cloud bands
        p.reseed(seed + k)
        p.fill([(x, y), (x + w, y - 10), (x + w - 40, y + 34), (x + 30, y + 40)], hexrgb("#1b2246"), jitter=1.2)
    return p.done()


def back_layer(seed=311):
    """The prairie at night: dark hills on the horizon (y 1000), telegraph poles and wire, a rail line."""
    p = Part(2100, 1000, 500, -500, seed=seed)
    p.fill([(-500, 960), (1600, 960), (1600, 1500), (-500, 1500)], hexrgb("#0e1124"), jitter=0, smooth=False)
    p.fill([(-500, 960), (-200, 900), (200, 940), (500, 880), (900, 950), (1300, 900), (1600, 940), (1600, 1010),
            (-500, 1010)], hexrgb("#151a33"), jitter=1.0)
    p.fill([(1200, 960), (1600, 930), (1600, 1500), (800, 1500)], hexrgb("#0a0c1a"), jitter=0.8)         # shade, hard diagonal
    p.ink([(-480, 1040), (1580, 1040)], w=4.5, color=PALE_D)                                              # rails
    p.ink([(-480, 1064), (1580, 1064)], w=5.5, color=PALE_D)
    for k, x in enumerate(range(-460, 1600, 56)):
        p.ink([(x, 1062), (x + 14, 1088)], w=3.2, color=FINE)
    xs = [-300 + i * 330 for i in range(7)]
    for k, x in enumerate(xs):                                                                            # telegraph poles
        p.reseed(seed + 10 + k)
        p.shape([(x - 10, 760), (x + 10, 760), (x + 14, 1030), (x - 14, 1030)], WOOD, w=4)
        p.shape([(x - 70, 790), (x + 70, 790), (x + 70, 808), (x - 70, 808)], WOOD, w=4)
        for dx in (-56, 56):
            p.shape(ellipse(x + dx, 780, 9, 11, 8), LIGHT_D, w=2.5)
    for k in range(len(xs) - 1):
        for dx in (-56, 56):
            a, b = xs[k] + dx, xs[k + 1] + dx
            p.ink([(a, 780), ((a + b) / 2, 828), (b, 780)], w=4.5, color=PALE, taper=(0.05, 0.05))
    return p.done()


def station_layer(seed=321):
    """The restaurant end of the depot: clapboard wall, lit door and windows, a sign with a plate and fork."""
    p = Part(1100, 900, -480, -480, seed=seed)                          # world x 480..1580, y 480..1380
    wall = [(480, 600), (1580, 600), (1580, 1380), (480, 1380)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(1180, 560), (1600, 560), (1600, 1400), (900, 1400)], WALL_D, clip="wall", jitter=1.0)
    for i, y in enumerate(range(640, 1380, 40)):
        p.reseed(seed + i)
        p.ink([(484, y), (1000, y + 2), (1576, y - 1)], w=3, taper=(0.03, 0.03))
        p.ticks([(490, y + 6), (1570, y + 6), (1570, y + 34), (490, y + 34)], n=14, length=(6, 12), w=1.5, angle=0.02,
                color=FINE, alpha=150)
    roof = [(440, 500), (1600, 500), (1600, 640), (440, 680)]                                          # roof overhang
    p.shape(roof, BLUE_D, w=5.5)
    p.fill([(1000, 490), (1600, 490), (1600, 640), (940, 660)], hexrgb("#161e6e"), jitter=0.8)
    door = [(690, 780), (960, 780), (960, 1380), (690, 1380)]                                          # the lit doorway
    p.shape([(668, 756), (984, 756), (984, 1380), (668, 1380)], WOOD_D, w=6)
    p.fill(door, LIGHT_D, jitter=0.4)
    p.fill([(700, 790), (950, 790), (950, 1380), (700, 1380)], LIGHT, jitter=0.4, alpha=200)
    p.fill([(820, 790), (950, 790), (950, 1380), (760, 1380)], LIGHT_D, jitter=0.5, alpha=120)
    for (x, w) in ((740, 80), (880, 70)):                                                              # tables inside, in silhouette
        p.fill([(x, 1080), (x + w, 1080), (x + w, 1100), (x, 1100)], INK, jitter=0.4)
        p.fill([(x + 8, 1100), (x + 20, 1100), (x + 20, 1380), (x + 8, 1380)], INK, jitter=0.3)
    p.shape(ellipse(770, 1070, 26, 8, 10), PALE, w=2.5)
    sign = [(670, 650), (980, 650), (980, 736), (670, 736)]                                            # sign: pictures only
    p.shape(sign, WOOD, w=5)
    p.shape(ellipse(770, 694, 32, 22, 14), PALE, w=3)
    p.ink([(840, 666), (840, 722)], w=4, color=PALE)
    p.ink([(826, 666), (826, 684), (840, 690), (854, 684), (854, 666)], w=3, color=PALE)
    p.ink([(900, 666), (900, 722)], w=5, color=PALE)
    p.fill([(900, 666), (916, 668), (914, 698), (900, 696)], PALE, jitter=0.3)
    for x0 in (1040, 1280):                                                                            # lit windows
        p.shape([(x0 - 14, 800), (x0 + 206, 800), (x0 + 206, 1050), (x0 - 14, 1050)], WOOD_D, w=5)
        p.fill([(x0, 814), (x0 + 192, 814), (x0 + 192, 1036), (x0, 1036)], LIGHT, jitter=0.3)
        p.fill([(x0 + 90, 814), (x0 + 192, 814), (x0 + 192, 1036), (x0 + 30, 1036)], LIGHT_D, jitter=0.4, alpha=130)
        p.ink([(x0 + 96, 814), (x0 + 96, 1036)], w=5)
        p.ink([(x0, 925), (x0 + 192, 925)], w=5)
        p.sparkle(x0 + 30, 840, 16)
    p.shape([(560, 650), (580, 650), (580, 720), (560, 720)], IRON, w=3)                               # a lamp bracket
    p.shape(ellipse(570, 750, 28, 24, 12), LIGHT, w=3.5)
    p.sparkle(562, 742, 14)
    return p.done()


def platform_layer(seed=331):
    p = Part(1900, 1000, 400, 0, seed=seed)
    box = [(-400, 0), (1500, 0), (1500, 1000), (-400, 1000)]
    p.mask("b", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(700, -20), (1520, -20), (1520, 1020), (460, 1020)], WOOD_D, clip="b", jitter=0.8)
    for i, y in enumerate(range(80, 1000, 90)):
        p.reseed(seed + i)
        p.ink([(-390, y), (500, y + 2), (1490, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-380, y + 8), (1480, y + 8), (1480, y + 76), (-380, y + 76)], n=24, length=(6, 14), w=1.6, angle=0.02,
                color=FINE, alpha=160)
    p.shape([(-420, -24), (1520, -24), (1520, 22), (-420, 22)], hexrgb("#33406e"), w=5.5)
    p.fill([(-410, 22), (1510, 22), (1480, 50), (-380, 50)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


def kitchen_back(seed=341):
    """The depot kitchen at night: iron range under a hood, pans on a rail, shelves of plates, a hanging lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(800, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for i, x in enumerate(range(-480, 1600, 70)):                                                       # tile joints
        p.reseed(seed + i)
        p.ink([(x, 400), (x + 3, 1560)], w=2.4, color=FINE, alpha=150)
    p.shape([(520, 880), (1100, 880), (1100, 1560), (520, 1560)], IRON, w=6)                           # the range
    p.fill([(860, 870), (1110, 870), (1110, 1570), (700, 1570)], IRON_D, jitter=0.8)
    p.shape([(500, 850), (1120, 850), (1120, 900), (500, 900)], IRON_D, w=5)
    for x in (610, 800, 990):
        p.shape([(x - 70, 1000), (x + 70, 1000), (x + 70, 1180), (x - 70, 1180)], LIGHT_DD, w=5)         # firebox doors, glowing
        p.fill([(x - 54, 1016), (x + 54, 1016), (x + 54, 1164), (x - 54, 1164)], LIGHT, jitter=0.4, alpha=210)
        p.ink([(x - 54, 1090), (x + 54, 1090)], w=4)
        p.sparkle(x - 30, 1040, 14)
    hood = [(560, 300), (1060, 300), (1140, 780), (480, 780)]
    p.shape(hood, IRON, w=6)
    p.fill([(900, 290), (1070, 290), (1150, 790), (840, 790)], IRON_D, jitter=0.6)
    p.shape([(720, 120), (900, 120), (900, 320), (720, 320)], IRON_D, w=5)                             # flue
    p.shape([(-480, 600), (480, 600), (480, 630), (-480, 630)], IRON, w=5)                            # pan rail
    for k, x in enumerate((-400, -270, -140, -10, 120, 250, 380)):
        p.reseed(seed + 20 + k)
        p.ink([(x, 630), (x, 690)], w=3.5)
        p.shape(ellipse(x, 760, 56 + (k % 3) * 8, 62 + (k % 3) * 8, 20), IRON_D if k % 2 else IRON, w=4.5)
        p.shape(ellipse(x, 780, 36, 40, 14), IRON, w=3.5, line=False)
        p.sparkle(x - 22, 740, 10)
    for row, y in enumerate((880, 1120)):                                                              # shelves of plates
        p.reseed(seed + 50 + row)
        p.shape([(-480, y), (400, y), (400, y + 26), (-480, y + 26)], WOOD, w=4)
        x = -440
        while x < 380:
            for j in range(4):
                p.shape(ellipse(x + 40, y - 12 - j * 14, 44, 12, 14), brand.OFFWHITE if j % 2 else PALE_D, w=3)
            x += 120
    p.fill(ellipse(240, 420, 260, 220, 30), LIGHT, jitter=0, alpha=34)                                 # lamp light on the wall
    p.ink([(240, -120), (240, 270)], w=4)
    p.shape([(190, 270), (290, 270), (320, 350), (160, 350)], BLUE_D, w=4)
    p.shape(ellipse(240, 372, 30, 26, 14), LIGHT, w=3)
    p.sparkle(232, 364, 18)
    return p.done()


def kitchen_counter(seed=351):
    p = Part(1500, 1100, 250, 60, seed=seed)
    box = [(-240, 60), (1240, 60), (1240, 1040), (-240, 1040)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1260, 40), (1260, 1060), (420, 1060)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 1040, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1230, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1220, y + 8), (1220, y + 76), (-220, y + 76)], n=24, length=(6, 14), w=1.6, angle=0.02,
                color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1260, 30), (1260, 74), (-260, 74)], hexrgb("#8aa1c8"), w=5)
    p.fill([(-250, 74), (1250, 74), (1230, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


def carriage_view(seed=361):
    """What the carriage window shows: night sky, a moon, hills; the poles slide past separately."""
    p = Part(1500, 900, 200, 100, seed=seed)
    p.fill([(-200, -100), (1300, -100), (1300, 800), (-200, 800)], SKY, jitter=0, smooth=False)
    p.fill([(-200, -100), (1300, -100), (1300, 150), (-200, 420)], SKY_2, jitter=0, smooth=False)
    p.dots([(-190, -90), (1290, -90), (1290, 300), (-190, 300)], n=40, r=(1.4, 3.0), color=brand.OFFWHITE, alpha=210)
    p.shape(ellipse(700, 120, 50, 50, 24), PALE, w=3)
    p.fill([(-200, 560), (200, 500), (600, 540), (1000, 490), (1300, 540), (1300, 800), (-200, 800)], hexrgb("#151a33"), jitter=1.0)
    return p.done()


def carriage_pole(seed=371):
    p = Part(300, 1000, 150, 40, seed=seed)
    p.shape([(-12, 0), (12, 0), (16, 900), (-16, 900)], WOOD, w=4)
    p.shape([(-80, 60), (80, 60), (80, 82), (-80, 82)], WOOD, w=4)
    p.ink([(-80, 100), (80, 100)], w=2.5, color=PALE_D)
    return p.done()


def carriage_wall(seed=381):
    """Wood-panelled carriage wall with a window cut out (four slabs round a hole), a lamp and a luggage rack."""
    p = Part(1400, 1700, 160, 300, seed=seed)
    hole = (250, 420, 850, 1060)                                        # window x0 y0 x1 y1 (world)
    x0, y0, x1, y1 = hole
    slabs = [[(-160, -300), (1240, -300), (1240, y0), (-160, y0)], [(-160, y1), (1240, y1), (1240, 1400), (-160, 1400)],
             [(-160, y0), (x0, y0), (x0, y1), (-160, y1)], [(x1, y0), (1240, y0), (1240, y1), (x1, y1)]]
    for i, sl in enumerate(slabs):
        p.reseed(seed + i)
        p.shape(sl, WALL, w=5, jitter=0.4)
        p.fill([(sl[0][0] + (sl[1][0] - sl[0][0]) * .6, sl[0][1]), sl[1], sl[2], (sl[3][0] + (sl[2][0] - sl[3][0]) * .3, sl[3][1])],
               WALL_D, jitter=0.6)
    for x in range(-100, 1240, 130):
        p.ink([(x, 40), (x + 2, 380)], w=3, color=FINE, alpha=190)
        p.ink([(x, 1100), (x + 2, 1380)], w=3, color=FINE, alpha=190)
    p.shape([(x0 - 24, y0 - 24), (x1 + 24, y0 - 24), (x1 + 24, y0 + 6), (x0 - 24, y0 + 6)], WOOD, w=5)
    p.shape([(x0 - 24, y1 - 6), (x1 + 24, y1 - 6), (x1 + 24, y1 + 24), (x0 - 24, y1 + 24)], WOOD, w=5)
    p.shape([(x0 - 24, y0), (x0 + 6, y0), (x0 + 6, y1), (x0 - 24, y1)], WOOD, w=5)
    p.shape([(x1 - 6, y0), (x1 + 24, y0), (x1 + 24, y1), (x1 - 6, y1)], WOOD, w=5)
    p.fill(ellipse(850, 140, 300, 220, 30), LIGHT, jitter=0, alpha=30)                                # lamp light
    p.ink([(850, -300), (850, 100)], w=4)
    p.shape([(800, 100), (900, 100), (930, 190), (770, 190)], BLUE_D, w=4)
    p.shape(ellipse(850, 208, 30, 26, 14), LIGHT, w=3)
    p.sparkle(842, 200, 18)
    p.shape([(-160, 150), (400, 150), (400, 176), (-160, 176)], WOOD, w=4)                           # luggage rack
    for x in (-100, 0, 100, 200, 300):
        p.ink([(x, 150), (x - 20, 100)], w=3.5)
    return p.done()


def bench(seed=391):
    p = Part(1700, 760, 300, 80, seed=seed)
    seat = [(-300, 220), (1400, 220), (1400, 700), (-300, 700)]
    p.mask("s", seat, jitter=0.3)
    p.fill(seat, hexrgb("#1c2c6e"), jitter=0, smooth=False)
    p.fill([(700, 200), (1420, 200), (1420, 720), (380, 720)], hexrgb("#111a48"), clip="s", jitter=0.8)
    for i in range(7):                                                                                # buttoned upholstery
        for j in range(3):
            x, y = -240 + i * 240 + (120 if j % 2 else 0), 300 + j * 140
            p.shape(ellipse(x, y, 11, 11, 8), LIGHT, w=2.5)
            p.dash_row([(x - 50, y + 40), (x + 50, y + 40)], spacing=10, length=6, w=2, color=FINE, angle=1.3)
    p.outline(seat, w=5.5)
    p.shape([(-320, 160), (1420, 160), (1420, 230), (-320, 230)], WOOD, w=5)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...", flush=True)
    P = {
        "heads": {w: {e: head(HEADS[w], e, 11 + 40 * i) for e in EXPRS[w]} for i, w in enumerate(("harvey", "cook", "crew"))},
        "body": {w: body(w, 231 + i) for i, w in enumerate(("harvey", "cook", "crew"))},
        "rest": {w: rest_arm(w, 251 + i) for i, w in enumerate(("harvey", "cook", "crew"))},
        "arm": {("harvey", None): arm("harvey", None), ("harvey", "key"): arm("harvey", "key"),
                ("cook", None): arm("cook", None), ("cook", "pan"): arm("cook", "pan"), ("cook", "mallet"): arm("cook", "mallet"),
                ("crew", None): arm("crew", None), ("crew", "menu"): arm("crew", "menu")},
        "sky": sky_layer(), "back": back_layer(), "station": station_layer(), "platform": platform_layer(),
        "kitchen": kitchen_back(), "kcounter": kitchen_counter(),
        "cview": carriage_view(), "cpole": carriage_pole(), "cwall": carriage_wall(), "bench": bench(),
        "stage": stage(), "plinth": plinth(), "pool_light": pool(LIGHT), "pool_ultra": pool(BLUE),
        "gstand": gong_stand(), "gdisc": gong_disc(), "ring": ring_wave(),
        "loco": loco(), "wheel": wheel(), "puffs": [puff(s) for s in (91, 92, 93)],
        "plate_sad": plate("sad"), "plate_good": plate("good", 452), "curl": steam_curl(),
        "key": telegraph_key(), "spark": wire_spark(), "pan": pan_prop(),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["sky_b"], P["back_b"], P["station_b"] = P["sky"].blurred(5), P["back"].blurred(5), P["station"].blurred(5)
    P["kitchen_b"], P["cview_b"], P["cwall_b"] = P["kitchen"].blurred(6), P["cview"].blurred(6), P["cwall"].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def person(P, who, t, expr="neutral", at=(540, 800), sc=1.0, prop=None, arm_rot=8.0, flip=False, pop=0.0, tilt=0.0,
           lean=0.0, ph=0.0, blinkable=True, chin=0.0):
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ S(-sc if flip else sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph) % 3.7) < 0.12 and "blink" in P["heads"][who]:
        expr = "blink"
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt - 1.5 * math.sin(t * 1.1 + ph)) @ T(0, chin) @ S(1 + pop)
    sh = 215 * BODY_W[who]
    return [Draw(P["rest"][who], bm @ T(-sh, 160) @ Rot(-2 + 0.6 * breathe)),
            Draw(P["body"][who], bm),
            Draw(P["heads"][who][expr], hm),
            Draw(P["arm"][(who, prop)], bm @ T(sh, 160) @ Rot(arm_rot))]


def wobble(t, a=1.0, f=2.0):
    return a * math.sin(t * f * 2 * math.pi)


# ── locations ──
GONG_AT = (360, 700)


def depot_back(P, t, blurred=False, train_x=None):
    sky, back, st = (P["sky_b"], P["back_b"], P["station_b"]) if blurred else (P["sky"], P["back"], P["station"])
    items = [Draw(sky, T(0, 0), depth=0.3), Draw(back, T(0, 0), depth=0.6)]
    if train_x is not None:                                              # the far train, headlamp on, heading right
        items.append(Draw(P["pool_light"], T(train_x + 290, 975) @ S(0.33), depth=0.6, alpha=0.5))
        items.append(Draw(P["loco"], T(train_x, 1010) @ S(-0.3, 0.3), depth=0.6))
        for i, x in enumerate((-90, -50)):
            ph = (t * 0.7 + i * 0.5) % 1
            items.append(Draw(P["puffs"][i], T(train_x - 30 + x * 1.5 - ph * 90, 830 - ph * 150) @ S(0.4 + ph * 0.4), depth=0.6, alpha=max(0, 1 - ph)))
    items.append(Draw(st, T(0, 0), depth=0.8))
    items.append(Draw(P["pool_light"], T(820, 1000) @ S(1.6), depth=0.78, alpha=0.2 + 0.03 * math.sin(t * 2.2)))
    return items


def depot_front(P):
    return [Draw(P["platform"], T(0, 1180))]


def gong(P, t, hit_t=None, at=GONG_AT, sc=0.75, shake=0.0):
    """The gong on its stand. hit_t = time of the strike; it swings and rings after it."""
    k = (t - hit_t) if hit_t is not None else -1
    amp = (math.exp(-4 * k) * math.sin(k * 40) if k >= 0 else 0.0) * shake
    items = [Draw(P["gstand"], T(at[0], at[1] - 280 * sc) @ S(sc))]
    items.append(Draw(P["gdisc"], T(at[0] + 14 * amp, at[1]) @ Rot(2.2 * amp) @ S(sc * (1 + 0.012 * amp))))
    if k >= 0:
        for j in range(3):
            d = (k - j * 0.16)
            if 0 < d < 0.9:
                items.append(Draw(P["ring"], T(*at) @ S(sc * (0.8 + 0.8 * d)), alpha=max(0, 1 - d / 0.9) * 0.9))
    return items


def kitchen_set(P, t, blurred=False):
    items = [Draw(P["kitchen_b"] if blurred else P["kitchen"], T(0, 0), depth=0.6),
             Draw(P["pool_light"], T(740, 1000) @ S(1.4), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.6))]
    return items


def kitchen_front(P, y=1250):
    return [Draw(P["kcounter"], T(200, y))]


def steam(P, t, x, y, n=3, sc=1.0, depth=1.0):
    out = []
    for i in range(n):
        ph = (t * 0.6 + i / n) % 1
        out.append(Draw(P["curl"], T(x + 22 * i + 10 * math.sin(t * 3 + i), y - ph * 160 * sc) @ S(sc * (0.8 + ph * 0.5)),
                        depth=depth, alpha=max(0, 1 - ph) * 0.9))
    return out


def carriage_set(P, t, blurred=False):
    items = [Draw(P["cview_b"] if blurred else P["cview"], T(250, 500), depth=0.6)]
    for i in range(3):                                                    # poles whip past the window
        x = 1000 - ((t * 700 + i * 420) % 1260)
        items.append(Draw(P["cpole"], T(x, 440), depth=0.6))
    items.append(Draw(P["cwall_b"] if blurred else P["cwall"], T(0, 0), depth=0.6))
    return items


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False



def checks(n, seed=511):
    """Jade tick marks ticked down the menu (same frame as the crewman's lit arm), n of them."""
    p = Part(760, 640, 140, 220, seed=seed, pivot=(0, 0))
    for i, y in enumerate((88, 120, 152, 184, 214)[:n]):
        p.reseed(seed + i)
        p.ink([(506, y - 4), (516, y + 8), (540, y - 20)], w=6, color=LIGHT, taper=(0.1, 0.3))
    return p.done()


# ══ SHOTS: (start, end, location, items(t, k), cam_from, cam_to): times from the voice ══════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 10 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def train_x(t):
    return 30 + 45 * t


def shots(P):
    def pose_hit(t):                      # the cook's mallet: back, strike, back; strikes at 0.35, 1.25, 2.15 ...
        u = ((t - 0.35) % 0.9) / 0.9
        return -78 + 24 * math.exp(-(u * 9) ** 2) - 6 * u

    def last_hit(t):
        return 0.35 + 0.9 * math.floor((t - 0.35) / 0.9) if t >= 0.35 else None

    def s_gong_wide(t, k):
        return (depot_back(P, t, train_x=train_x(t)) + gong(P, t, last_hit(t), shake=1.0) +
                person(P, "cook", t, "joy" if k > 0.5 else "neutral", at=(860, 830), sc=0.72, prop="mallet", flip=True,
                       arm_rot=pose_hit(t), blinkable=False) + depot_front(P))

    def s_gong_insert(t, k):
        ht = 2.25 if t < 3.15 else 3.15
        sw = -62 + 40 * math.exp(-((t - ht) * 7) ** 2) if t > 2.1 else -62
        return (depot_back(P, t, blurred=True, train_x=train_x(t)) + gong(P, t, ht, at=(500, 900), sc=1.1, shake=1.0) +
                [Draw(P["arm"][("cook", "mallet")], T(1180, 1080) @ S(-1.25, 1.25) @ Rot(sw))])

    def s_train_wide(t, k):
        return (depot_back(P, t, train_x=train_x(t)) +
                person(P, "harvey", t, "neutral", at=(760, 890), sc=0.62, ph=0.7) +
                person(P, "cook", t, "shock" if k > 0.4 else "neutral", at=(1010, 905), sc=0.55, flip=True, blinkable=False, ph=0.2,
                       pop=pulse(max(0, k - 0.4) * 2.5, 0.06)) + depot_front(P))

    def s_kitchen_wide(t, k):
        return (kitchen_set(P, t) + person(P, "harvey", t, "neutral", at=(230, 860), sc=0.72, ph=1.0) +
                person(P, "cook", t, "neutral", at=(760, 840), sc=0.78, prop="pan", arm_rot=-10 + 12 * math.sin(t * 7), blinkable=False) +
                steam(P, t, 640, 1000, 3, 1.0) + kitchen_front(P))

    def s_pan_insert(t, k):
        tilt = -8 + 5 * math.sin(t * 9)
        return (kitchen_set(P, t, blurred=True) + [Draw(P["pool_light"], T(540, 1000) @ S(0.8), alpha=0.5),
                Draw(P["pan"], T(480, 1040 + 4 * math.sin(t * 12)) @ Rot(tilt) @ S(1.5))] + steam(P, t, 380, 960, 4, 1.5))

    def s_sad_plate(t, k):
        drop = spring(min(1, k * 3))
        return (depot_back(P, t, blurred=True) + [Draw(P["platform"], T(0, 1060)),
                Draw(P["plate_sad"], T(540, 1000 - (1 - drop) * 700) @ Rot(-6 + 4 * math.sin(t * 2)) @ S(1.5))])

    def s_crew_queasy(t, k):
        ex = "shock" if k < 0.6 else "talk"
        return (carriage_set(P, t, blurred=True) + person(P, "crew", t, ex, at=(540, 690), sc=1.0, blinkable=False,
                pop=pulse(k * 2, 0.05), chin=3 * math.sin(t * 9)))

    def s_carriage_wide(t, k):
        return (carriage_set(P, t) + person(P, "crew", t, "neutral", at=(300 + 90 * k, 880), sc=0.9, prop="menu", arm_rot=-6) +
                [Draw(P["bench"], T(0, 1300))])

    def s_harvey_door(t, k):
        return (depot_back(P, t, train_x=train_x(t)) +
                person(P, "harvey", t, "smug", at=(470, 850), sc=0.85, prop="key", arm_rot=-30 * spring(k * 2.2), ph=0.4) +
                person(P, "cook", t, "shock" if k < 0.6 else "joy", at=(880, 880), sc=0.72, flip=True, blinkable=False,
                       pop=pulse(max(0, k - 0.6) * 2.5, 0.06)) + depot_front(P))

    def s_harvey_close(t, k):
        return (depot_back(P, t, blurred=True) + person(P, "harvey", t, "smug" if k > 0.4 else "neutral", at=(540, 660), sc=1.0,
                pop=pulse(max(0, k - 0.4) * 2.2, 0.04)))

    def s_key_insert(t, k):
        j = 3 * math.sin(t * 8)
        return (depot_back(P, t, blurred=True) + [Draw(P["arm"][("harvey", "key")], T(-130 + 40 * k, 840 + j) @ Rot(-14 + 3 * math.sin(t * 2)) @ S(1.7)),
                Draw(P["pool_light"], T(780, 960), alpha=0.35)])

    def s_crew_walk(t, k):
        return (carriage_set(P, t) + person(P, "crew", t, "talk" if talking(t, 4) else "neutral", at=(260 + 520 * ease(k), 880), sc=0.9,
                                           prop="menu", arm_rot=-6 + 4 * math.sin(t * 3)) + [Draw(P["bench"], T(0, 1300))])

    def s_menu_insert(t, k):
        n = min(5, int(k * 6.5))
        sh = [Draw(P["arm"][("crew", "menu")], T(60, 700) @ Rot(-12) @ S(1.55))]
        if n:
            sh.append(Draw(P["checks"][n - 1], T(60, 700) @ Rot(-12) @ S(1.55)))
        return carriage_set(P, t, blurred=True) + sh

    def s_crew_close(t, k):
        return carriage_set(P, t, blurred=True) + person(P, "crew", t, "smug" if k > 0.3 else "neutral", at=(540, 690), sc=1.0,
                                                         pop=pulse(max(0, k - 0.3) * 2, 0.04))

    def s_key_telegraph(t, k):
        tap = 4 * max(0, math.sin(t * 14)) if k > 0.15 else 0
        items = depot_back(P, t, blurred=True) + [Draw(P["key"], T(420, 1020 + tap) @ S(1.2))]
        for i in range(3):
            u = (k * 1.6 - i * 0.18)
            if 0 < u < 1:
                items.append(Draw(P["spark"], T(690 + u * 520, 1050 - 70 * math.sin(u * math.pi)), alpha=1 - u * 0.5))
        return items

    def s_wires(t, k):
        items = depot_back(P, t, train_x=train_x(28) + 80 * k)
        for i in range(4):
            u = (k * 1.5 - i * 0.12)
            if 0 < u < 1:
                x = -300 + u * 1700
                sidx = (x + 300) % 330 / 330
                items.append(Draw(P["spark"], T(x + 56, 780 + 48 * 4 * sidx * (1 - sidx)) @ S(1.3), depth=0.6))
        return items + depot_front(P)

    def s_loco(t, k):
        x = -260 + 1000 * ease(min(1, k * 1.15))
        M = T(x, 1030) @ S(-0.62, 0.62)
        items = depot_back(P, t) + [Draw(P["loco"], M)]
        for wx, r in ((-560, 1.0), (-360, 1.0), (-160, 1.0), (350, 1.3)):
            items.append(Draw(P["wheel"], M @ T(wx, 115) @ Rot(x * 0.9) @ S(r)))
        for i in range(3):
            ph = (t * 0.9 + i / 3) % 1
            items.append(Draw(P["puffs"][i], T(x + 170 - ph * 30, 640 - ph * 260) @ S(0.9 + ph * 1.1), alpha=max(0, 1 - ph)))
        return items + depot_front(P)

    def s_kitchen_two(t, k):
        return (kitchen_set(P, t) + person(P, "harvey", t, "smug", at=(250, 870), sc=0.72, ph=0.3) +
                person(P, "cook", t, "joy" if k > 0.35 else "shock", at=(740, 850), sc=0.8, prop="pan",
                       arm_rot=-14 + 14 * math.sin(t * 6), blinkable=False) + steam(P, t, 620, 1000, 3) + kitchen_front(P))

    def s_plate_land(t, k):
        a = spring(min(1, k * 4.5))
        return (kitchen_set(P, t, blurred=True) + [Draw(P["kcounter"], T(200, 1130)),
                Draw(P["plate_good"], T(540, 1060 - (1 - a) * 760) @ S(1.5))] + (steam(P, t, 460, 980, 4, 1.4) if k > 0.2 else []))

    def s_cook_close(t, k):
        return kitchen_set(P, t, blurred=True) + person(P, "cook", t, "joy", at=(540, 600), sc=1.0, blinkable=False,
                                                        pop=pulse(k * 2.2, 0.05), tilt=3 * math.sin(k * 5))

    def s_harvey_two(t, k):
        return (kitchen_set(P, t) + person(P, "harvey", t, "smug", at=(400, 850), sc=0.9, arm_rot=8, ph=0.9) +
                person(P, "cook", t, "joy" if k > 0.4 else "neutral", at=(860, 890), sc=0.75, flip=True, blinkable=False,
                       pop=pulse(max(0, k - 0.4) * 2.5, 0.05)) + kitchen_front(P, 1270))

    def s_harvey_close2(t, k):
        ex = "blink" if 0.45 < k < 0.58 else "smug"
        return kitchen_set(P, t, blurred=True) + person(P, "harvey", t, ex, at=(540, 660), sc=1.0, blinkable=False,
                                                        pop=pulse(k * 2, 0.035), tilt=-3 * math.sin(k * 3))

    def s_stage_pair(t, k):
        return (stage_set(P, t) + person(P, "harvey", t, "smug", at=(350, 840), sc=0.88, ph=0.2) +
                person(P, "cook", t, "joy", at=(790, 880), sc=0.74, flip=True, blinkable=False, ph=0.8) +
                [Draw(P["plinth"], T(540, 1270))])

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    cl_h, cl_c = (540, 430, 1.5, -0.6), (540, 300, 1.38, -0.6)
    return [
        (0.0, 2.0, s_gong_wide, (540, 1000, 0.9, 0), (560, 980, 1.0, 0), "depot"),
        (2.0, 3.6, s_gong_insert, (520, 900, 1.15, 0), (520, 900, 1.3, 1), "depot"),
        (3.6, 5.3, s_train_wide, (440, 1020, 0.85, 0), (520, 1000, 0.95, 0), "depot"),
        (5.3, 6.9, s_kitchen_wide, (540, 1000, 0.95, 0), (560, 990, 1.06, 0), "kitchen"),
        (6.9, 8.44, s_pan_insert, (500, 1000, 1.2, 0), (500, 990, 1.35, 1), "kitchen"),
        (8.44, 11.0, s_sad_plate, (540, 1000, 1.2, 0), (540, 1000, 1.35, -1), "depot"),
        (11.0, 12.6, s_crew_queasy, (540, 440, 1.45, 0.5), (540, 440, 1.52, -0.5), "carriage"),
        (12.6, 14.3, s_carriage_wide, (540, 1000, 0.95, 0), (560, 1000, 1.05, 0), "carriage"),
        (14.3, 16.5, s_harvey_door, (560, 1020, 0.95, 0), (560, 1000, 1.05, 0), "depot"),
        (16.5, 18.3, s_harvey_close, cl_h, (540, 430, 1.62, 0.6), "depot"),
        (18.3, 20.0, s_key_insert, (540, 980, 1.1, 0), (540, 970, 1.25, 1), "depot"),
        (20.0, 22.2, s_crew_walk, (540, 1000, 0.95, 0), (560, 1000, 1.05, 0), "carriage"),
        (22.2, 23.8, s_menu_insert, (520, 900, 1.15, 0), (520, 900, 1.3, 1), "carriage"),
        (23.8, 25.54, s_crew_close, (540, 440, 1.45, -0.6), (540, 440, 1.52, 0.6), "carriage"),
        (25.54, 27.1, s_key_telegraph, (560, 1020, 1.2, 0), (580, 1020, 1.3, 1), "depot"),
        (27.1, 28.76, s_wires, (540, 960, 1.0, 0), (560, 960, 1.04, 0), "depot"),
        (28.76, 30.6, s_loco, (560, 1000, 0.92, 0), (560, 1000, 1.0, 0), "depot"),
        (30.6, 32.62, s_kitchen_two, (540, 1000, 0.98, 0), (560, 990, 1.08, 0), "kitchen"),
        (32.62, 34.8, s_plate_land, (540, 1000, 1.15, 0), (540, 1000, 1.3, 1), "kitchen"),
        (34.8, 37.04, s_cook_close, cl_c, (540, 300, 1.45, 0.6), "kitchen"),
        (37.04, 39.2, s_harvey_two, (540, 1000, 0.98, 0), (560, 990, 1.08, 0), "kitchen"),
        (39.2, 41.14, s_harvey_close2, cl_h, (540, 430, 1.62, 0.6), "kitchen"),
        (41.14, 43.7, s_stage_pair, (540, 1000, 0.98, 0), (540, 980, 1.1, 0), "stage"),
        (43.7, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"gong", "mile", "away.", "1876,", "poor.", "telegraphed", "already", "cooking", "first."}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 10]                    # the CTA card carries the last line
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
    P = build() if mode != "video" else None             # the parent only coordinates; workers draw
    if P is not None:
        P["checks"] = [checks(n) for n in range(1, 6)]
    SH = shots(P) if P else None
    card = CTACard(keyword="FIRST", hit=CTA_HIT - CTA_START, length=END - CTA_START)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    if mode == "stills":
        only = [float(x) for x in sys.argv[2:]]
        ts = only or [(s[0] + s[1]) / 2 for s in SH] + [CTA_HIT + 1.5]
        if only:
            for x in only:
                frame_at(P, SH, card, fin, x).save(f"/tmp/still_{x:.2f}.png")
            return
        ims = [frame_at(P, SH, card, fin, t).resize((270, 480), Image.LANCZOS) for t in ts]
        cols = 8
        sheet = Image.new("RGB", (cols * 280, ((len(ims) + cols - 1) // cols) * 490), (25, 25, 30))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 280, (i // cols) * 490))
        sheet.save(REEL / "contact.jpg", quality=86)
        print("wrote", REEL / "contact.jpg")
        return
    if mode == "chunk":
        a_, b_, part = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
        enc = Encoder(part)
        for f in range(a_, b_):
            enc.write(frame_at(P, SH, card, fin, f / FPS))
        enc.close()
        return
    n = int(END * FPS)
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
