"""toon-15-heinz: "He gave away a million tiny pickles" (~49 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-15-heinz/story.md. Sources: sources/toon-15-heinz.md.
Voice: reels/toon-15-heinz/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Henry Heinz, a fairgoer in a feathered hat, a tag boy, a policeman), new sets (a fair gallery booth,
a long staircase, the fair at night, the Okuma stage). Light colour of this story: lime (pickle green).

Usage (from toon-render/toon):  python -P scenes/toon_15_heinz.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-15-heinz"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (lime) + pale peach skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#e8b08e"), hexrgb("#8d5f86"), hexrgb("#f3c9a8")
SKIN2, SKIN2_D = hexrgb("#d89a78"), hexrgb("#7d5078")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["lime"]
LIGHT_D = hexrgb("#7a9a1c")
GLOW = hexrgb("#f1ffc4")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
COAT, COAT_D = hexrgb("#1c2a8a"), hexrgb("#121b5e")
DARK, DARK_D = hexrgb("#15182f"), hexrgb("#0d0f1f")
WOOD, WOOD_D = hexrgb("#34284a"), hexrgb("#201832")
HAIR_D = hexrgb("#1a1624")
WHISKER = hexrgb("#d9dbe6")
PAPER = hexrgb("#d8d2c0")
HAT = hexrgb("#3b2f7a")
S1, S2 = (SKIN, SKIN_D), (SKIN2, SKIN2_D)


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

EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy")
MUST = hexrgb("#a3a7c2")


def heinz_head(expr, seed=611):
    """Henry Heinz (historical, 1844-1919): round heavy face, big grey handlebar moustache, side-parted hair, jowls."""
    p = Part(700, 1100, 350, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.28, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 178, -430, 26, 50, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -760), (320, -760), (320, 80), (-20, 80), (50, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-150, -580), (-80, -630), (-66, -540), (-120, -490)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(66, -440), nose="short", mouth_y=-128, mw=44, jaw=jaw, skin=S1, brow_w=11)
    for sx in (-1, 1):                                                                 # jowls and cheek folds
        p.ink([(sx * 120, -230), (sx * 150, -150), (sx * 118, -80)], w=3, color=FINE, alpha=200)
    p.ticks(ellipse(120, -260, 40, 44, 10), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    mo = [(-26, -205), (-90, -230), (-170, -200), (-206, -150), (-190, -105), (-170, -150), (-110, -170), (-30, -170), (0, -178),
          (30, -170), (110, -170), (170, -150), (190, -105), (206, -150), (170, -200), (90, -230), (26, -205), (0, -214)]
    p.shape(mo, MUST, w=4.6)
    p.dash_row([(-150, -190), (-80, -205), (-20, -190)], spacing=11, length=8, w=2, color=INK, angle=1.45)
    p.dash_row([(150, -190), (80, -205), (20, -190)], spacing=11, length=8, w=2, color=INK, angle=1.45)
    hair = [(-150, -440), (-160, -600), (-110, -690), (-30, -715), (-90, -650), (-124, -560), (-126, -440)]
    p.shape(hair, HAIR_D, w=5)
    p.shape([(-x, y) for x, y in hair], HAIR_D, w=5)
    p.ink([(-90, -690), (-20, -670), (60, -640), (120, -610)], w=3.4, color=BLUE_L, alpha=210)           # a comb-over strand
    p.sparkle(20, -690, 14)
    return p.done()


def fair_head(expr, seed=711):
    """A fairgoer (invented): soft round face, huge eyes, an enormous purple hat with a lime feather and a lime band."""
    p = Part(760, 1100, 380, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.96, y * 0.98) for x, y in _face(1.08, chin=4 + jaw * 30)]
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -740), (290, -740), (290, 80), (-20, 80), (50, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-120, -560), (-70, -600), (-56, -520), (-100, -470)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(58, -430), nose="short", mouth_y=-140, mw=34, jaw=jaw, skin=S1, brow_w=8)
    p.fill(ellipse(-66, -250, 26, 14, 10), hexrgb("#d9576a"), jitter=0, alpha=120)     # a touch of rouge
    p.fill(ellipse(70, -250, 26, 14, 10), hexrgb("#d9576a"), jitter=0, alpha=120)
    p.ticks(ellipse(100, -250, 34, 40, 10), n=7, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5, gaps=3)
    p.reseed(seed + 50)
    for sx in (-1, 1):                                                                 # curls at the sides
        for k in range(3):
            p.shape(ellipse(sx * (150 + k * 6), -470 + k * 70, 26, 34, 12), HAIR_D, w=4)
    p.shape([(-130, -620), (130, -620), (110, -700), (-110, -700)], HAIR_D, w=4)
    p.shape(ellipse(0, -650, 330, 58, 30), HAT, w=5.4)                                # brim
    p.fill([(40, -620), (320, -640), (300, -610), (60, -594)], hexrgb("#251d52"), jitter=0.5, alpha=220)
    p.shape([(-130, -664), (-110, -820), (0, -870), (110, -820), (130, -664)], HAT, w=5.4)
    p.fill([(40, -690), (130, -690), (110, -820), (40, -850)], hexrgb("#251d52"), jitter=0.6, alpha=220)
    p.shape([(-132, -690), (132, -690), (130, -730), (-130, -730)], LIGHT, w=4.4)       # band
    p.ink([(70, -740), (170, -880), (210, -1000), (160, -1060)], w=14, color=LIGHT, taper=(0.1, 0.1))   # feather
    p.ink([(70, -740), (170, -880), (210, -1000)], w=4, color=LIGHT_D, alpha=220)
    p.dash_row([(-90, -790), (0, -840), (80, -800)], spacing=12, length=8, w=2, color=BLUE_L, angle=1.3, alpha=200)
    p.sparkle(-70, -800, 14)
    return p.done()


def boy_head(expr, seed=811):
    """The tag boy (invented): narrow face, jug ears, freckles, a flat newsboy cap."""
    p = Part(700, 1000, 350, 880, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = [(x * 0.95, y * 0.96) for x, y in _face(0.96, chin=4 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 150, -400, 36, 58, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(40, -740), (260, -740), (260, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-100, -560), (-56, -600), (-44, -520), (-84, -470)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(50, -420), nose="short", mouth_y=-130, mw=40, jaw=jaw, skin=S1, brow_w=8)
    p.dots(ellipse(0, -300, 100, 30, 12), n=22, r=(2, 3.4), color=SKIN2_D, alpha=200)       # freckles
    p.outline(face, w=5, gaps=3)
    p.reseed(seed + 50)
    p.shape([(-136, -560), (-140, -640), (-80, -700), (80, -700), (140, -640), (136, -560), (60, -600), (-60, -600)], WOOD, w=5)   # cap
    p.shape([(-150, -620), (-40, -700), (60, -740), (170, -700), (190, -620), (110, -580), (-100, -590)], WOOD, w=5.4)
    p.fill([(60, -740), (190, -700), (190, -620), (110, -580)], WOOD_D, jitter=0.7, alpha=220)
    p.shape([(60, -610), (260, -600), (280, -570), (50, -566)], WOOD_D, w=4.4)           # peak
    p.shape(ellipse(10, -735, 14, 14, 10), LIGHT, w=3)                                    # a lime button
    p.dash_row([(-100, -650), (0, -700), (100, -670)], spacing=12, length=8, w=2, color=BLUE_L, angle=1.3, alpha=190)
    p.sparkle(-60, -690, 12)
    return p.done()


def cop_head(expr, seed=911):
    """The policeman (invented): square jaw, huge grey walrus moustache and sideburns, a tall dark helmet with a lime badge."""
    p = Part(780, 1100, 390, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.2, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 168, -420, 24, 46, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(70, -740), (330, -740), (330, 80), (-20, 80), (60, -300)], SKIN2_D, clip="face", jitter=1.2)
    features(p, seed, expr, eye=(62, -430), nose="long", mouth_y=-120, mw=40, jaw=jaw, skin=S2, brow_w=14)
    for sx in (-1, 1):                                                                 # heavy grey brows
        p.fill([(sx * 24, -498), (sx * 100, -520), (sx * 114, -482), (sx * 34, -470)], MUST, jitter=1.0)
    p.ticks(ellipse(130, -250, 40, 40, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                 # sideburns
        p.shape([(sx * 130, -520), (sx * 190, -470), (sx * 200, -260), (sx * 150, -150), (sx * 120, -280)], MUST, w=4.4)
    p.shape([(-190, -220), (-100, -240), (0, -216), (100, -240), (190, -220), (210, -150), (150, -118), (60, -170), (0, -160),
             (-60, -170), (-150, -118), (-210, -150)], MUST, w=4.8)
    p.dash_row([(-150, -200), (-80, -214), (-20, -196)], spacing=11, length=8, w=2, color=INK, angle=1.45)
    p.dash_row([(150, -200), (80, -214), (20, -196)], spacing=11, length=8, w=2, color=INK, angle=1.45)
    p.shape([(-190, -590), (190, -590), (210, -620), (-210, -620)], DARK_D, w=5)          # helmet brim
    p.shape([(-160, -610), (-150, -740), (-70, -840), (0, -870), (70, -840), (150, -740), (160, -610)], DARK, w=5.6)
    p.fill([(40, -870), (170, -740), (160, -610), (30, -620)], DARK_D, jitter=0.8, alpha=220)
    p.shape(ellipse(0, -880, 20, 20, 10), LIGHT, w=3.4)
    p.shape([(-44, -760), (44, -760), (44, -690), (0, -660), (-44, -690)], LIGHT, w=4)
    p.ink([(-18, -730), (0, -700), (20, -736)], w=3, color=INK)
    p.dash_row([(-120, -680), (-60, -800), (-20, -840)], spacing=12, length=8, w=2, color=BLUE_L, angle=1.2, alpha=190)
    p.sparkle(-70, -780, 14)
    return p.done()


def body(col, col_d, kind, seed):
    """Heinz's coat and waistcoat ('coat'), a long dress ('dress'), a boy's plaid jacket ('boy'), a police greatcoat ('cop'). Pivot = neck."""
    p = Part(800, 940, 400, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "coat":
        b = [(-48, 20), (-240, 70), (-330, 180), (-350, 840), (350, 840), (330, 180), (240, 70), (48, 20)]
    elif kind == "dress":
        b = [(-48, 20), (-200, 60), (-300, 150), (-250, 500), (-340, 840), (340, 840), (250, 500), (300, 150), (200, 60), (48, 20)]
    elif kind == "boy":
        b = [(-48, 20), (-180, 70), (-240, 170), (-250, 840), (250, 840), (240, 170), (180, 70), (48, 20)]
    else:
        b = [(-48, 20), (-250, 60), (-340, 170), (-330, 840), (330, 840), (340, 170), (250, 60), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (360, 0), (360, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=22, r=(1.5, 2.8), color=BLUE_L, alpha=120)
    p.outline(b, w=5.4, gaps=3)
    if kind == "coat":
        p.shape([(-120, 40), (120, 40), (160, 760), (-160, 760)], PALE, w=4.6)           # waistcoat
        p.fill([(40, 40), (130, 40), (160, 760), (60, 760)], PALE_D, jitter=0.5, alpha=170)
        for k in range(5):
            p.shape(ellipse(0, 200 + k * 120, 10, 10, 8), LIGHT_D, w=2.6)
        p.shape([(-52, 14), (52, 14), (58, 56), (-58, 56)], PALE, w=3.6)                   # collar
        p.shape([(-60, 60), (0, 90), (60, 60), (60, 120), (0, 100), (-60, 120)], BLUE_D, w=4)    # bow tie
        p.ink([(-110, 300), (-40, 380), (50, 360)], w=4, color=LIGHT)                       # watch chain with a pickle charm
        p.shape(ellipse(60, 400, 14, 36, 12, rot=-0.2), LIGHT, w=3.4)
        for sx in (-1, 1):
            p.shape([(sx * 50, 40), (sx * 200, 100), (sx * 150, 420), (sx * 100, 300)], col_d if sx > 0 else col, w=4.5)
    elif kind == "dress":
        for sx in (-1, 1):
            p.shape(ellipse(sx * 260, 150, 80, 100, 16), col, w=5)                           # puffed sleeves
        p.shape([(-40, 20), (0, 90), (40, 20), (80, 40), (0, 130), (-80, 40)], PALE, w=3.6)   # lace collar
        p.shape([(-250, 500), (250, 500), (260, 540), (-260, 540)], LIGHT, w=4.4)            # belt
        p.dash_row([(-260, 660), (0, 700), (260, 660)], spacing=16, length=8, w=2, color=PALE, angle=1.4, alpha=190)
        p.dots([(-80, 150), (80, 150), (80, 480), (-80, 480)], n=7, r=(4, 5), color=PALE, alpha=230)
    elif kind == "boy":
        for k in range(-5, 6):                                                               # plaid
            p.ink([(k * 50, 80), (k * 50 + 4, 840)], w=3, color=PALE, alpha=130, taper=(0.02, 0.02))
        for y in range(160, 840, 90):
            p.ink([(-240, y), (240, y + 2)], w=3, color=LIGHT_D, alpha=170, taper=(0.02, 0.02))
        p.shape([(-52, 14), (52, 14), (58, 50), (-58, 50)], PALE, w=3.4)
        p.ink([(-90, 40), (-100, 840)], w=10, color=BLUE_D)
        p.ink([(90, 40), (100, 840)], w=10, color=BLUE_D)
    else:
        p.ink([(0, 40), (0, 840)], w=6)
        for sy in (-1, 1):
            for k in range(6):
                p.shape(ellipse(sy * 60, 140 + k * 100, 13, 13, 10), LIGHT, w=3)
        p.shape([(-330, 560), (330, 560), (330, 610), (-330, 610)], DARK_D, w=4.4)
        p.shape(box(-30, 556, 30, 614, 6), LIGHT, w=3.4)
        p.shape([(-52, 14), (52, 14), (58, 56), (-58, 56)], PALE, w=3.4)
    return p.done()


def crowd_person(i):
    """A small fairgoer seen from behind-ish, for the climbing crowd: bell body, round head, one of four hats."""
    p = Part(300, 460, 150, 420, seed=1300 + i)
    col = (COAT, BLUE_D, hexrgb("#2b3fb0"), hexrgb("#4a3a90"))[i % 4]
    p.shape([(-80, 0), (-66, -210), (-32, -290), (0, -304), (32, -290), (66, -210), (80, 0)], col, w=4.6)
    p.dots([(-60, -200), (60, -200), (60, -40), (-60, -40)], n=6, r=(2, 3.4), color=PALE, alpha=190)
    p.shape(ellipse(0, -326, 32, 36, 14), SKIN if i % 2 else SKIN2, w=3.6)
    k = i % 4
    if k == 0:                                                                                # top hat
        p.shape([(-30, -350), (-26, -430), (26, -430), (30, -350)], DARK, w=3.8)
        p.shape([(-50, -350), (50, -350), (46, -338), (-46, -338)], DARK, w=3.6)
    elif k == 1:                                                                              # feathered hat
        p.shape(ellipse(0, -352, 62, 14, 14), HAT, w=3.8)
        p.ink([(20, -360), (60, -420), (70, -450)], w=6, color=LIGHT)
    elif k == 2:                                                                              # bowler
        p.shape(ellipse(0, -362, 40, 28, 14), DARK_D, w=3.8)
        p.shape([(-52, -346), (52, -346), (48, -334), (-48, -334)], DARK_D, w=3.4)
    else:                                                                                     # bonnet
        p.shape(ellipse(0, -350, 44, 30, 14), PALE_D, w=3.8)
        p.ink([(-36, -330), (-20, -296)], w=4, color=LIGHT)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def gallery_back(seed=921):
    """The upstairs gallery at night: dark panelled wall, a tall arched window with the moon, a hanging pickle banner,
    shelves of jars, lamps, and a wooden booth counter."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-500, 1600, 150):                                                      # wall panels
        p.ink([(x, -100), (x + 4, 1500)], w=2.4, color=FINE, alpha=130, taper=(0.02, 0.02))
    p.reseed(seed + 1)
    p.shape([(-60, 900), (-60, 380), (0, 240), (90, 190), (180, 240), (240, 380), (240, 900)], DARK_D, w=5.4)    # window
    p.fill([(-30, 890), (-30, 390), (90, 230), (210, 390), (210, 890)], SKY, jitter=0.3)
    p.shape(ellipse(120, 400, 46, 46, 22), PALE, w=3)
    p.ink([(90, 230), (90, 890)], w=5)
    p.ink([(-30, 560), (210, 560)], w=5)
    p.sparkle(100, 380, 16)
    p.reseed(seed + 2)
    for k, (x0, y0) in enumerate(((760, 520), (760, 760))):                               # shelves of jars
        p.shape([(x0, y0), (x0 + 560, y0), (x0 + 560, y0 + 22), (x0, y0 + 22)], WOOD, w=4.6)
        for j in range(6):
            jx = x0 + 40 + j * 88
            p.shape(box(jx, y0 - 100, jx + 62, y0, 10), LIGHT_D if (j + k) % 2 else LIGHT, w=3.6)
            p.shape(box(jx + 6, y0 - 124, jx + 56, y0 - 100, 4), PALE_D, w=3)
            p.shape(ellipse(jx + 31, y0 - 50, 16, 24, 10), GLOW, w=2.4, jitter=0.3)
    p.reseed(seed + 3)
    p.ink([(480, -120), (480, 300)], w=4)                                                  # hanging banner
    p.ink([(300, 300), (660, 300)], w=6, color=WOOD)
    ban = [(310, 300), (650, 300), (650, 760), (480, 820), (310, 760)]
    p.shape(ban, BLUE, w=5.4)
    p.fill([(480, 300), (650, 300), (650, 760), (480, 820)], BLUE_D, jitter=0.7, alpha=210)
    p.shape(ellipse(480, 520, 46, 120, 18, rot=0.15), LIGHT, w=4.4)                         # a pickle emblem
    p.dots(ellipse(480, 520, 34, 100, 10, rot=0.15), n=14, r=(3, 4.4), color=LIGHT_D)
    p.sparkle(462, 450, 16)
    for tx in (330, 480, 630):
        p.ink([(tx, 770), (tx, 810)], w=6, color=LIGHT)
    p.fill(ellipse(540, 330, 520, 360, 30), LIGHT, jitter=0, alpha=22)
    for cx in (-220, 1260):                                                                  # lamps
        p.ink([(cx, -120), (cx, 280)], w=4)
        p.shape([(cx - 40, 280), (cx + 40, 280), (cx + 56, 360), (cx - 56, 360)], LIGHT_D, w=4.4)
        p.shape(ellipse(cx, 380, 26, 22, 12), GLOW, w=3)
        p.sparkle(cx - 10, 374, 16)
    return p.done()


def gallery_floor(seed=941):
    """Dark boards with a counter front and a low balustrade rail."""
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for k in range(6):
        y = 60 + k * 100
        p.ink([(-480, y), (400, y + 4), (1560, y - 3)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
    p.shape([(-500, 120), (1600, 120), (1600, 190), (-500, 190)], WOOD, w=5.4)               # rail top
    for x in range(-460, 1600, 90):
        p.shape([(x, 190), (x + 34, 190), (x + 40, 500), (x - 6, 500)], WOOD_D, w=4)
        p.shape(ellipse(x + 17, 340, 22, 40, 10), WOOD, w=3.4, jitter=0.4)
    p.shape([(-500, 500), (1600, 500), (1600, 560), (-500, 560)], WOOD, w=5)
    p.sparkle(-420, 140, 16)
    return p.done()


def stairs(seed=951):
    """A long flight of stairs seen from the front, narrowing to a lit landing at the top, with balustrades each side."""
    p = Part(2100, 2000, 500, 60, seed=seed)
    p.fill([(-500, -60), (1600, -60), (1600, 1940), (-500, 1940)], SKY, jitter=0, smooth=False)
    top, bot = 520, 1700
    n = 16
    for i in range(n):                                                                       # steps, far (top) to near (bottom)
        a, b = i / n, (i + 1) / n
        ya, yb = top + (bot - top) * a ** 1.35, top + (bot - top) * b ** 1.35
        wa, wb = 330 + 530 * a ** 1.35, 330 + 530 * b ** 1.35
        p.shape([(540 - wa, ya), (540 + wa, ya), (540 + wb, yb), (540 - wb, yb)], hexrgb("#1b2150") if i % 2 else hexrgb("#151a3e"), w=3.6)
        p.ink([(540 - wb, yb), (540 + wb, yb + 2)], w=4, color=BLUE_L, alpha=170, wobble=0.3)
    for sx in (-1, 1):                                                                       # balustrades
        p.shape([(540 + sx * 330, top - 160), (540 + sx * 372, top - 160), (540 + sx * 930, bot + 40), (540 + sx * 860, bot + 40)], WOOD, w=5.4)
        for j in range(8):
            u = j / 7
            x = 540 + sx * (350 + u * 560)
            y = top - 140 + u * (bot - top + 160)
            p.shape([(x - 8, y), (x + 8, y), (x + 12 + sx * 6, y + 70 + 60 * u), (x - 12 + sx * 6, y + 70 + 60 * u)], WOOD_D, w=3.4)
    p.fill([(240, top - 400), (840, top - 400), (840, top), (240, top)], LIGHT, jitter=0, alpha=60)      # lit landing
    p.shape([(240, top - 420), (840, top - 420), (840, top - 150), (240, top - 150)], WALL_D, w=5)
    p.fill([(300, top - 380), (780, top - 380), (780, top - 160), (300, top - 160)], GLOW, jitter=0.4, alpha=210)
    p.sparkle(380, top - 330, 24)
    return p.done()


def fair_back(seed=961):
    """The fair at night: a great pale domed hall with columns, lit windows, string lights, lamp posts."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    for i in range(70):
        x, y = -490 + p.rng.random() * 2080, -110 + p.rng.random() * 800
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(1180, 300, 66, 66, 26), PALE, w=3)
    p.fill(ellipse(1204, 288, 60, 60, 26), SKY, jitter=0, alpha=120)
    hall = [(-300, 1000), (-300, 560), (1380, 560), (1380, 1000)]
    p.shape(hall, hexrgb("#2a3158"), w=5.4)
    p.fill([(700, 560), (1380, 560), (1380, 1000), (500, 1000)], hexrgb("#1c2140"), jitter=0.8, alpha=200)
    p.shape([(180, 560), (180, 440), (300, 300), (540, 220), (780, 300), (900, 440), (900, 560)], hexrgb("#323a68"), w=5.4)   # dome
    p.shape(ellipse(540, 210, 18, 26, 10), LIGHT, w=3.4)
    for x in range(-260, 1360, 130):                                                          # columns and lit windows
        p.shape([(x, 1000), (x + 40, 1000), (x + 36, 600), (x + 4, 600)], hexrgb("#3b4478"), w=3.6)
        p.shape(box(x + 56, 700, x + 104, 900, 14), GLOW, w=3.2, jitter=0.3)
    p.fill([(-300, 560), (1380, 560), (1380, 640), (-300, 640)], hexrgb("#3b4478"), jitter=0.4)
    p.ink([(-300, 640), (1380, 640)], w=5)
    p.sparkle(60, 800, 20)
    p.reseed(seed + 5)
    for k in range(3):                                                                         # string lights
        pts = [(-480 + k * 40, 340 + k * 60), (300, 420 + k * 60), (1100, 400 + k * 60), (1600, 340 + k * 60)]
        p.ink(pts, w=2.6, color=FINE)
        for q in range(14):
            u = q / 13
            x = -480 + u * 2080
            y = 360 + k * 60 + 70 * math.sin(u * math.pi * 3)
            p.shape(ellipse(x, y, 9, 9, 8), LIGHT if q % 2 else GLOW, w=2)
    for cx in (60, 1020):                                                                      # lamp posts
        p.shape([(cx - 8, 1010), (cx + 8, 1010), (cx + 6, 560), (cx - 6, 560)], DARK, w=3.6)
        p.shape(ellipse(cx, 540, 28, 24, 12), GLOW, w=3)
        p.sparkle(cx - 8, 534, 16)
        p.fill(ellipse(cx, 560, 200, 240, 24), LIGHT, jitter=0, alpha=26)
    return p.done()


def fair_ground(seed=971):
    p = Part(2100, 900, 500, 20, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 860), (-500, 860)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 4), (1600, 4)], w=5.4)
    p.dots([(-500, 60), (1600, 60), (1600, 800), (-500, 800)], n=90, r=(2, 4), color=BLUE_L, alpha=120)
    for r in range(5):
        y = 60 + r * 150
        p.ink([(-500, y), (1600, y + 4)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def pickle(p, cx, cy, sx=1.0, sy=1.0, rot=0.0, sparkle=True, ring=True):
    body_ = ellipse(cx, cy, 52 * sx, 130 * sy, 24, rot=rot)
    p.shape(body_, LIGHT, w=5)
    p.fill(ellipse(cx + 20 * sx, cy + 10 * sy, 24 * sx, 100 * sy, 18, rot=rot), LIGHT_D, jitter=0.4, alpha=190)
    for k in range(7):                                                                       # warts
        yy = cy - 100 * sy + k * 34 * sy
        p.shape(ellipse(cx + (-20 if k % 2 else 18) * sx, yy, 6 * sx, 5 * sy, 8), LIGHT_D, w=2, jitter=0.3)
    if ring:
        p.ink(ellipse(cx, cy - 150 * sy, 18, 18, 14), w=5, color=PALE_D)
    if sparkle:
        p.sparkle(cx - 22 * sx, cy - 66 * sy, 18)


def charm(seed=1101, big=True):
    p = Part(400, 600, 200, 300, seed=seed)
    pickle(p, 0, 20, 1.0, 1.0, rot=0.1)
    return p.done()


def tag(seed=1111):
    """A printed tag: cream card, lime band, a pickle drawn on it, string loop."""
    p = Part(600, 760, 300, 380, seed=seed)
    p.ink([(0, -250), (-40, -350), (40, -350), (0, -250)], w=5, color=PALE_D)
    p.shape(box(-230, -250, 230, 300, 22, 6), PAPER, w=5.6)
    p.fill([(100, -250), (240, -250), (240, 300), (60, 300)], hexrgb("#a9a38f"), jitter=0.6, alpha=180)
    p.shape(box(-210, -230, 210, -150, 10), LIGHT_D, w=4.4)
    p.shape(box(-170, -214, 170, -166, 6), GLOW, w=3)
    pickle(p, 0, 50, 0.9, 0.8, rot=0.0, ring=False)
    for r in range(3):
        p.ink([(-170, 220 + r * 20), (-30 + 60 * ((r * 3) % 4), 221 + r * 20)], w=5, color=BLUE_D, alpha=210)
    p.sparkle(-190, -210, 18)
    return p.done()


def watch(seed=1121):
    """A pocket watch with a chain and a pickle charm hanging from it."""
    p = Part(700, 1100, 350, 300, seed=seed)
    p.shape(ellipse(0, 0, 200, 200, 30), PALE_D, w=6)
    p.shape(ellipse(0, 0, 162, 162, 30), PALE, w=4.4)
    p.fill(ellipse(40, 20, 100, 130, 20), hexrgb("#c6c8da"), jitter=0.5, alpha=150)
    for k in range(12):
        a = k * math.pi / 6
        p.ink([(math.cos(a) * 136, math.sin(a) * 136), (math.cos(a) * 154, math.sin(a) * 154)], w=4)
    p.ink([(0, 0), (0, -100)], w=6)
    p.ink([(0, 0), (70, 40)], w=6)
    p.shape(box(-18, -250, 18, -196, 6), PALE_D, w=4.4)
    p.ink(ellipse(0, -300, 40, 54, 16), w=7, color=PALE_D)
    p.ink([(0, -350), (-110, -430), (-70, -540), (60, -480)], w=5, color=LIGHT, wobble=0.2)
    p.sparkle(-90, -90, 20)
    return p.done()


def watch_charm(seed=1122):
    p = Part(700, 900, 350, 200, seed=seed)
    p.ink([(0, -120), (-60, -40), (30, 10)], w=5, color=LIGHT)
    pickle(p, 30, 200, 1.2, 1.2, rot=0.1)
    return p.done()


def crate(seed=1131):
    """An open wooden crate heaped with pickle charms."""
    p = Part(900, 760, 450, 380, seed=seed)
    for k in range(34):
        x = -300 + p.rng.random() * 600
        y = -260 + p.rng.random() * 200
        pickle(p, x, y, 0.32, 0.32, rot=p.rng.random() * 3, sparkle=False, ring=False)
    p.shape(box(-380, -60, 380, 280, 16), WOOD, w=6)
    p.fill([(100, -60), (390, -60), (390, 290), (50, 290)], WOOD_D, jitter=0.7, alpha=210)
    for y in (20, 110, 200):
        p.ink([(-360, y), (360, y + 3)], w=3, color=FINE, alpha=180)
    p.shape(box(-380, -80, 380, -20, 10), WOOD, w=5.4)
    p.sparkle(-120, -230, 24)
    return p.done()


def whistle(seed=1141):
    p = Part(500, 400, 250, 200, seed=seed)
    p.shape(ellipse(0, 20, 90, 70, 22), LIGHT_D, w=5)
    p.shape(box(60, -20, 200, 40, 10), LIGHT, w=5)
    p.fill(ellipse(-10, 10, 28, 20, 12), brand.BLACK, jitter=0)
    p.ink([(-80, -50), (-130, -120), (-60, -150)], w=4.4, color=LIGHT)
    p.sparkle(-40, -10, 18)
    return p.done()


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "h_heads": {e: heinz_head(e) for e in EXPRS}, "h_body": body(COAT, COAT_D, "coat", 631),
        "f_heads": {e: fair_head(e) for e in EXPRS}, "f_body": body(hexrgb("#2b3fb0"), hexrgb("#1a2670"), "dress", 731),
        "b_heads": {e: boy_head(e) for e in EXPRS}, "b_body": body(WOOD, WOOD_D, "boy", 831),
        "p_heads": {e: cop_head(e) for e in EXPRS}, "p_body": body(DARK, DARK_D, "cop", 931),
        "arm_h": arm(COAT, COAT_D, seed=541, skin=S1), "arm_f": arm(hexrgb("#2b3fb0"), hexrgb("#1a2670"), seed=542, skin=S1),
        "arm_b": arm(WOOD, WOOD_D, seed=543, skin=S1, reach=300), "arm_p": arm(DARK, DARK_D, seed=544, skin=S2),
        "gal": gallery_back(), "gal_f": gallery_floor(), "stairs": stairs(),
        "fair": fair_back(), "fair_g": fair_ground(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "charm": charm(), "tag": tag(), "watch": watch(), "watch_charm": watch_charm(), "crate": crate(), "whistle": whistle(),
        "crowd": [crowd_person(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["gal_b"], P["stairs_b"], P["fair_b"] = P["gal"].blurred(7), P["stairs"].blurred(6), P["fair"].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: h (Heinz) | f (fairgoer) | b (tag boy) | p (policeman). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"h": 1, "f": 2, "b": 3, "p": 4}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        sh = {"h": (250, 150), "f": (250, 150), "b": (200, 150), "p": (260, 160)}[who]
        out.append(Draw(P[f"arm_{who}"], bm @ T(*sh) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        out.append(Draw(P[key], bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def gal_set(P, t, blurred=False):
    return [Draw(P["gal_b"] if blurred else P["gal"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 420), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.3)),
            Draw(P["gal_f"], T(0, 1380), depth=0.85)]


def stair_set(P, t, blurred=False):
    return [Draw(P["stairs_b"] if blurred else P["stairs"], T(0, 0), depth=0.6),
            Draw(P["pool_glow"], T(540, 330), depth=0.62, alpha=0.3 + 0.05 * math.sin(t * 2.0))]


def fair_set(P, t, blurred=False):
    return [Draw(P["fair_b"] if blurred else P["fair"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 760), depth=0.62, alpha=0.16 + 0.03 * math.sin(t * 2.0)),
            Draw(P["fair_g"], T(0, 1380), depth=0.85)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def climbers(P, t, n=12, speed=0.16, gap=0.083, depth=1.0):
    """People climbing the flight toward the lit landing: far ones small and high, near ones big and low."""
    items = []
    spots = []
    for i in range(n):
        u = (t * speed + i * gap) % 1.0
        lane = ((i * 7) % 5 - 2) / 2.2
        y = 1560 - 1000 * u ** 0.8
        sc = 0.92 - 0.58 * u
        x = 540 + lane * (560 - 300 * u)
        spots.append((y, x, sc, i, u))
    for y, x, sc, i, u in sorted(spots):
        bob = 8 * math.sin(t * 7 + i)
        items.append(Draw(P["crowd"][i % 4], T(x, y + bob) @ S(sc * 1.15), depth=depth, alpha=min(1.0, u * 8 + 0.15) if u < 0.1 else 1.0))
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
    def s_hook(t, k):                                # frame 0: a river of fairgoers climbs the stairs toward one huge glowing pickle charm
        up = 0.5 + 0.5 * math.sin(t * 3)
        return stair_set(P, t) + [Draw(P["charm"], T(540, 640) @ Rot(6 * math.sin(t * 2.4)) @ S(1.5 + 0.08 * up), depth=0.66)] + climbers(P, t + 3, n=16)

    def s_charm(t, k):
        return gal_set(P, t, blurred=True) + [Draw(P["pool_glow"], T(540, 940), depth=0.9, alpha=0.5),
                                              Draw(P["charm"], T(540, 1000 - 40 * k) @ Rot(14 * math.sin(t * 3.0)) @ S(1.9 + 0.2 * k), depth=1.0)]

    def s_booth_wide(t, k):
        return gal_set(P, t) + figure(P, "h", t, "smug", at=(540, 1060), sc=0.62, tilt=2) + [
            Draw(P["crate"], T(540, 1300) @ S(0.5), depth=1.0)] + figure(P, "f", t, "neutral", at=(140, 1300), sc=0.5, lean=-2) + figure(
            P, "f", t, "joy", at=(940, 1300), sc=0.5, flip=True, lean=2)

    def s_heinz_close(t, k):
        return gal_set(P, t, blurred=True) + figure(P, "h", t, "talk" if talking(t, 1) else "neutral", at=(540, 860), tilt=-2 + 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False)

    def s_stairs_empty(t, k):
        lone = 0.15 + 0.5 * k
        return stair_set(P, t) + figure(P, "f", t, "neutral", at=(240 + 120 * k, 1380), sc=0.52, tilt=3 - 6 * k, blinkable=False,
                                         flip=False)

    def s_gallery_empty(t, k):
        return gal_set(P, t) + figure(P, "h", t, "neutral", at=(540, 1100), sc=0.55, tilt=-2 + 4 * math.sin(t * 1.4)) + [
            Draw(P["crate"], T(250, 1290) @ S(0.4), depth=1.0)]

    def s_walk_past(t, k):
        return fair_set(P, t, blurred=True) + figure(P, "f", t, "neutral" if k < 0.6 else "shock", at=(300 + 380 * k, 880), tilt=-2 + 4 * k,
                                                      blinkable=False, pop=pulse(max(0, k - 0.6) * 2, 0.04), flip=False) + figure(
            P, "f", t, "neutral", at=(950, 1380), sc=0.4, flip=True, blinkable=False)

    def s_boy_close(t, k):
        return fair_set(P, t, blurred=True) + figure(P, "b", t, "talk" if talking(t, 2) else "smug", at=(540, 880), tilt=-2 + 4 * k,
                                                       pop=pulse(k * 2, 0.05), blinkable=False)

    def s_tags_fly(t, k):
        items = fair_set(P, t, blurred=True)
        for i in range(9):
            d = ease(min(1, max(0, k * 1.5 - i * 0.07)))
            x = 100 + i * 110 + 60 * math.sin(t * 3 + i)
            y = 1500 - 1100 * d + 80 * math.sin(i * 1.7)
            items.append(Draw(P["tag"], T(x, y) @ Rot(40 * math.sin(t * 4 + i) + i * 20) @ S(0.55 + 0.1 * (i % 3)), depth=1.0 + 0.04 * (i % 3)))
        items += figure(P, "b", t, "joy", at=(160, 1380), sc=0.45, tilt=-4, blinkable=False)
        return items

    def s_tag_close(t, k):
        up = spring(k * 2.4)
        return fair_set(P, t, blurred=True) + [Draw(P["tag"], T(540, 1350 - 400 * up) @ Rot(-8 + 6 * math.sin(t * 2.0)) @ S(1.5 + 0.2 * k), depth=1.0)]

    def s_woman_read(t, k):
        expr = "joy" if k > 0.55 else ("shock" if k > 0.2 else "neutral")
        return fair_set(P, t, blurred=True) + figure(P, "f", t, expr, at=(400, 880), tilt=-3 + 5 * k, pop=pulse(max(0, k - 0.2) * 2.2, 0.05),
                                                      blinkable=False, arm_rot=-70, hold=("tag", 390, -270, 10, 0.5))

    def s_watch(t, k):
        return gal_set(P, t, blurred=True) + [Draw(P["watch"], T(540, 1000) @ Rot(-6 + 5 * math.sin(t * 2.0)) @ S(1.3 + 0.15 * k), depth=1.0),
                                              Draw(P["watch_charm"], T(540, 1260 + 30 * math.sin(t * 3.0)) @ Rot(8 * math.sin(t * 3.0)) @ S(0.95 + 0.1 * k), depth=1.02)]

    def s_heinz_charm(t, k):
        return gal_set(P, t, blurred=True) + figure(P, "h", t, "smug", at=(430, 880), tilt=2 - 3 * k, arm_rot=-70, pop=pulse(k * 2.5, 0.04),
                                                     hold=("charm", 400, -260, 8, 0.55)) + figure(P, "f", t, "joy", at=(960, 1380), sc=0.5, flip=True, blinkable=False)

    def s_stairs_crowd(t, k):
        return stair_set(P, t) + climbers(P, t, n=20, speed=0.2, gap=0.05)

    def s_gal_crowd(t, k):
        items = gal_set(P, t) + figure(P, "h", t, "shock", at=(540, 1050), sc=0.6, blinkable=False, pop=pulse(k * 2, 0.05))
        for i in range(6):
            d = spring(max(0, k * 2.6 - i * 0.12))
            items += figure(P, "f" if i % 2 else "b", t, "joy" if i % 3 == 0 else "neutral", at=(110 + i * 170, 1250 + (1 - d) * 400 + 20 * (i % 2)), sc=0.46,
                            flip=i > 2, blinkable=False, tilt=3 * math.sin(t * 3 + i))
        return items

    def s_cop(t, k):
        return gal_set(P, t, blurred=True) + figure(P, "p", t, "talk" if talking(t, 5) else "neutral", at=(420, 860), tilt=-2 + 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False, arm_rot=-60, hold=("whistle", 390, -250, 0, 0.5)) + figure(
            P, "h", t, "shock", at=(980, 1380), sc=0.42, flip=True, blinkable=False)

    def s_crate(t, k):
        d = spring(k * 2.2)
        items = stage_set(P, t) + [Draw(P["crate"], T(540, 1300 + 300 * (1 - d)) @ Rot(-2 + 2 * math.sin(t * 1.6)) @ S(1.5 + 0.12 * k), depth=1.0)]
        for i in range(6):
            q = ease(min(1, max(0, k * 1.6 - i * 0.12)))
            items.append(Draw(P["charm"], T(300 + i * 100, 1000 - 500 * q) @ Rot(60 * q + i * 40) @ S(0.4), depth=1.04, alpha=1 - max(0, q - 0.7) * 3))
        return items

    def s_heinz_smug(t, k):
        return stage_set(P, t) + figure(P, "h", t, "smug", at=(540, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + [Draw(P["plinth"], T(540, 1270))]

    def s_heinz_stage(t, k):
        return stage_set(P, t) + figure(P, "h", t, "talk" if talking(t, 7) and k < 0.95 else "smug", at=(540, 840), tilt=2) + [Draw(P["plinth"], T(540, 1270))]

    def s_found(t, k):
        return stair_set(P, t) + climbers(P, t + 1.5, n=14, speed=0.2, gap=0.07) + figure(
            P, "f", t, "joy", at=(220, 1380), sc=0.55, tilt=-3, blinkable=False) + figure(
            P, "b", t, "smug", at=(860, 1380), sc=0.55, flip=True, tilt=3, blinkable=False)

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_proud(t, k):
        return stage_set(P, t) + figure(P, "h", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + figure(
            P, "b", t, "joy", at=(930, 1380), sc=0.5, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    close = (540, 500, 1.6, -1.0)
    return [
        (0.0, 2.0, s_hook, (540, 1000, 0.95, 0), (540, 960, 1.06, 0), "stairs"),
        (2.0, 3.6, s_charm, (540, 960, 1.0, -1), (540, 950, 1.1, 1), "gallery"),
        (3.6, L[1][0], s_booth_wide, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "gallery"),
        (L[1][0], 7.4, s_heinz_close, close, (540, 500, 1.8, 1), "gallery"),
        (7.4, 9.6, s_stairs_empty, (540, 1000, 1.0, 0), (540, 1020, 1.1, 0), "stairs"),
        (9.6, 11.4, s_gallery_empty, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "gallery"),
        (11.4, L[2][0], s_walk_past, (540, 600, 1.3, 1), (540, 580, 1.45, -1), "fair"),
        (L[2][0], 15.3, s_boy_close, (540, 560, 1.3, 1), (540, 540, 1.6, -1), "fair"),
        (15.3, L[3][0], s_tags_fly, (540, 1000, 1.0, 0), (540, 960, 1.12, 0), "fair"),
        (L[3][0], 19.7, s_tag_close, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "fair"),
        (19.7, L[4][0], s_woman_read, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "fair"),
        (L[4][0], 23.9, s_watch, (540, 900, 1.0, 0), (540, 880, 1.14, 0), "gallery"),
        (23.9, L[5][0], s_heinz_charm, (540, 700, 1.3, -1), (540, 680, 1.5, 1), "gallery"),
        (L[5][0], 27.8, s_stairs_crowd, (540, 1000, 1.0, 0), (540, 960, 1.12, 0), "stairs"),
        (27.8, 29.6, s_gal_crowd, (540, 1020, 1.0, 0), (540, 1000, 1.12, 0), "gallery"),
        (29.6, L[6][0], s_cop, (540, 560, 1.3, 1), (540, 540, 1.6, -1), "gallery"),
        (L[6][0], 33.5, s_crate, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
        (33.5, L[7][0], s_heinz_smug, close, (540, 500, 1.8, 1), "stage"),
        (L[7][0], 37.8, s_heinz_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (37.8, L[8][0], s_found, (540, 1000, 1.0, 0), (540, 960, 1.12, 0), "stairs"),
        (L[8][0], 42.6, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (42.6, CTA_START, s_proud, (540, 800, 1.2, 0), (540, 600, 1.5, 1), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"million", "pickles", "pickle", "1893", "heinz", "upstairs", "nobody", "free", "tags", "souvenir", "thousands", "police",
       "stairs", "first", "charm", "charms"}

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
