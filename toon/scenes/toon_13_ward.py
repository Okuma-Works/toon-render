"""toon-13-ward: "The storekeepers burned his price list" (~58 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-13-ward/story.md. Sources: sources/toon-13-ward.md.
Voice: reels/toon-13-ward/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Aaron Montgomery Ward, a rural storekeeper, a farmer), new sets (a false-front town street at night, the
Chicago warehouse, a farm kitchen, the Okuma stage). Light colour of this story: saffron (lamp and fire light).

Usage (from toon-render/toon):  python -P scenes/toon_13_ward.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-13-ward"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (saffron) + one warm skin ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#e3a583"), hexrgb("#8f5d7c"), hexrgb("#f0bd9f")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]
LIGHT_D = hexrgb("#b87a22")
GLOW = hexrgb("#ffe2a0")
SKY = hexrgb("#0d1124")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1a1e30"), hexrgb("#10131f")
COAT, COAT_D = hexrgb("#1b2150"), hexrgb("#111636")
WOOD, WOOD_D = hexrgb("#2d2638"), hexrgb("#1c1725")
HAIR_D = hexrgb("#1f1a2a")
HAIR = hexrgb("#b9bcc7")
BEARD = hexrgb("#d9dbe6")
DENIM, DENIM_D = hexrgb("#27399a"), hexrgb("#1a2670")
BRICK, BRICK_D = hexrgb("#2a2440"), hexrgb("#1a1630")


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


def _face(w, top=-660, chin=4):
    """Head outline scaled sideways by w (1 = narrow bony, 1.3 = round and heavy)."""
    base = [(-98, -660), (-135, -570), (-142, -440), (-136, -320), (-126, -200), (-104, -100), (-62, -34), (0, chin),
            (62, -34), (104, -100), (126, -200), (140, -320), (146, -440), (136, -570), (98, -660), (0, -700)]
    return [(x * w, y if y > -700 else top - 40) for x, y in base]


def arm(sleeve, sleeve_d, reach=330, seed=541):
    """An arm reaching right with an open hand. Pivot = shoulder."""
    p = Part(reach + 260, 360, 130, 180, seed=seed, pivot=(0, 0))
    s = tube([(0, 0), (reach * 0.4, 50), (reach, 36)], [118, 100, 84])
    p.shape(s, sleeve, w=4.5)
    p.fill(tube([(reach * 0.35, 60), (reach, 44)], [36, 26]), sleeve_d, jitter=0.5)
    p.shape([(reach - 12, 0), (reach + 44, -4), (reach + 58, 76), (reach - 4, 82)], SKIN, w=4)
    hand_fingers(p, reach + 40, 2, 4, 74, 22, lit=True, angle=-0.05, spread=0.08)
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




# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy")


def ward_head(expr, seed=611):
    """Aaron Montgomery Ward at 28 (historical, d. 1913): tall domed forehead, big ears, a fat dark brush moustache, side-parted hair."""
    p = Part(700, 1000, 350, 880, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.98, y * (1.07 if y < -300 else 1.0)) for x, y in _face(1.0, chin=4 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 140, -430, 34, 62, 14), SKIN if sx < 0 else SKIN_D, w=4)
        p.ink([(sx * 136, -470), (sx * 150, -430), (sx * 134, -390)], w=2.6, color=FINE, alpha=200)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -760), (260, -760), (260, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-120, -600), (-70, -650), (-56, -560), (-100, -510)], SKIN_L, clip="face", jitter=0.8)
    p.ink([(-96, -130), (-70, -60)], w=3, color=FINE, alpha=190)
    features(p, seed, expr, eye=(54, -450), nose="short", mouth_y=-140, mw=40, jaw=jaw, brow_w=10)
    p.ticks(ellipse(86, -250, 34, 40, 10), n=7, length=(3, 6), w=1.6, color=FINE, alpha=140)
    # the brush moustache: heavy, drooping at the corners
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.fill([(0, -196), (sx * 48, -208), (sx * 100, -192), (sx * 128, -150), (sx * 108, -148), (sx * 70, -172), (0, -168)], HAIR_D, jitter=1.4)
    for k in range(6):
        x = 16 + k * 18
        p.ink([(-x, -176), (-x - 3, -164)], w=2.2, color=BLUE_L, alpha=140)
        p.ink([(x, -176), (x + 3, -164)], w=2.2, color=BLUE_L, alpha=140)
    p.outline(face, w=5.2, gaps=3)
    # hair: a dark mass with a hard side parting and a curl over the brow
    p.reseed(seed + 50)
    hair = [(-146, -540), (-156, -700), (-90, -800), (30, -830), (140, -770), (156, -640), (140, -540), (104, -640),
            (30, -700), (-40, -690), (-110, -620)]
    p.shape(hair, HAIR_D, w=5)
    p.ink([(-40, -690), (-60, -770), (-30, -820)], w=3.4, color=BLUE_L, alpha=200)
    p.dash_row([(-110, -740), (0, -800), (110, -740)], spacing=14, length=9, w=2, color=BLUE_L, angle=1.3, alpha=190)
    p.sparkle(-80, -730, 12)
    return p.done()


def ward_body(seed=631):
    """Dark frock coat over a check waistcoat, tall stiff collar, a bow tie in the light colour. Pivot = chin."""
    p = Part(760, 940, 380, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    coat = [(-48, 20), (-200, 70), (-280, 170), (-300, 840), (300, 840), (280, 170), (200, 70), (48, 20)]
    p.mask("coat", coat)
    p.fill(coat, COAT, jitter=0)
    p.fill([(70, 0), (340, 0), (340, 860), (20, 860), (100, 300)], COAT_D, clip="coat", jitter=1.0)
    p.dots([(-260, 120), (260, 120), (260, 800), (-260, 800)], n=24, r=(1.5, 2.8), color=BLUE, alpha=140)
    p.outline(coat, w=5.4, gaps=3)
    vest = [(-86, 50), (86, 50), (120, 820), (-120, 820)]
    p.mask("vest", vest)
    p.fill(vest, PALE, jitter=0)
    p.fill([(20, 40), (140, 40), (140, 830), (10, 830)], PALE_D, clip="vest", jitter=0.8)
    for gx in range(-80, 100, 40):                                                   # check waistcoat
        p.ink([(gx, 60), (gx + 4, 810)], w=1.8, color=BLUE_D, alpha=190, taper=(0.05, 0.05))
    for gy in range(110, 800, 50):
        p.ink([(-110, gy), (110, gy + 2)], w=1.8, color=BLUE_D, alpha=190, taper=(0.05, 0.05))
    p.outline(vest, w=4, gaps=2)
    for sx in (-1, 1):
        p.shape([(sx * 44, 30), (sx * 150, 60), (sx * 120, 330), (sx * 42, 180)], COAT if sx < 0 else COAT_D, w=4.5)
    p.shape([(-52, 14), (52, 14), (58, 70), (-58, 70)], PALE, w=3.6)                              # tall stiff collar
    p.shape([(-6, 52), (-66, 24), (-66, 84)], LIGHT, w=3.6)
    p.shape([(6, 52), (66, 24), (66, 84)], LIGHT, w=3.6)
    p.shape(ellipse(0, 54, 11, 11, 8), LIGHT_D, w=2.8)
    p.ink([(50, 330), (110, 380), (60, 420)], w=3.2, color=GLOW, alpha=240)                         # pencil stub in the pocket
    p.sparkle(54, 334, 9)
    return p.done()


def keeper_head(expr, seed=711):
    """A rural storekeeper (invented): huge round bald head, heavy jowls, a white chin-curtain beard, small hard eyes, bulb nose."""
    p = Part(760, 1000, 380, 860, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.42, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 196, -400, 24, 46, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(70, -740), (330, -740), (330, 80), (-20, 80), (60, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-170, -600), (-100, -650), (-84, -560), (-140, -500)], SKIN_L, clip="face", jitter=0.8)
    p.sparkle(-110, -620, 16)                                                                 # shine on the bald head
    features(p, seed, expr, eye=(78, -420), nose="short", mouth_y=-120, mw=48, jaw=jaw, brow_w=12)
    p.fill(ellipse(8, -240, 38, 32, 14), SKIN_L, jitter=0.4)                                  # bulb nose, drawn over
    p.ink(ellipse(8, -240, 38, 32, 14)[1:13], w=3.6)
    p.ticks(ellipse(140, -240, 40, 40, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    for sx in (-1, 1):                                                                         # jowl folds
        p.ink([(sx * 120, -170), (sx * 150, -100), (sx * 110, -50)], w=3.2, color=FINE, alpha=200)
    p.reseed(seed + 40)
    beard = [(-206, -330), (-218, -150), (-160, 30), (0, 120 + jaw * 30), (160, 30), (218, -150), (206, -330),
             (176, -220), (130, -100 + jaw * 20), (0, -46 + jaw * 28), (-130, -100 + jaw * 20), (-176, -220)]
    p.shape(beard, BEARD, w=4.5)
    p.dash_row([(-190, -300), (-190, -100), (-120, 30), (0, 100)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.dash_row([(190, -300), (190, -100), (120, 30), (0, 100)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.outline(face, w=5.4, gaps=3)
    for sx in (-1, 1):                                                                         # fringe of white hair over the ears
        p.fill([(sx * 170, -560), (sx * 214, -500), (sx * 214, -380), (sx * 186, -430), (sx * 176, -500)], BEARD, jitter=1.2)
        p.ink([(sx * 190, -520), (sx * 206, -420)], w=2.6)
    return p.done()


def keeper_body(seed=731):
    """Big belly in shirtsleeves, canvas apron with a pocket, sleeve garters in the light colour. Pivot = neck."""
    p = Part(900, 940, 450, 90, seed=seed, pivot=(0, 0))
    p.shape([(-60, -30), (60, -30), (68, 50), (-68, 50)], SKIN_D, w=4)
    shirt = [(-56, 20), (-250, 80), (-350, 190), (-390, 840), (390, 840), (350, 190), (250, 80), (56, 20)]
    p.mask("shirt", shirt)
    p.fill(shirt, PALE, jitter=0)
    p.fill([(80, 0), (420, 0), (420, 860), (20, 860), (120, 300)], PALE_D, clip="shirt", jitter=1.0)
    p.outline(shirt, w=5.4, gaps=3)
    apron = [(-210, 250), (210, 250), (260, 840), (-260, 840)]
    p.mask("apron", apron)
    p.fill(apron, hexrgb("#c7b690"), jitter=0)
    p.fill([(60, 240), (300, 240), (300, 860), (0, 860)], hexrgb("#8f8168"), clip="apron", jitter=0.8)
    p.dash_row([(-190, 290), (0, 296), (190, 290)], spacing=10, length=5, w=2, color=BLUE_D, angle=1.4)
    p.outline(apron, w=4.8)
    p.shape(box(-80, 540, 80, 640, 8), hexrgb("#a89a78"), w=4)         # apron pocket
    p.ink([(-210, 252), (-110, 60)], w=4)
    p.ink([(210, 252), (110, 60)], w=4)
    for sx in (-1, 1):
        p.fill([(sx * 300, 330), (sx * 386, 316), (sx * 388, 358), (sx * 300, 372)], LIGHT, jitter=0.4)    # garters
        p.ink([(sx * 300, 330), (sx * 386, 316)], w=2.5, color=FINE)
    for k in range(3):                                                                         # shirt buttons
        p.shape(ellipse(0, 90 + k * 64, 9, 9, 8), PALE_D, w=2.6)
    return p.done()


def farmer_head(expr, seed=811):
    """A farmer (invented): long, lean, weathered face, big straw hat with a saffron band, long sideburns, gap-toothed."""
    p = Part(760, 1000, 380, 880, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "joy": 0.5, "shock": 1.0}.get(expr, 0.0)
    face = [(x * 0.9, y * 1.02) for x, y in _face(1.0, chin=4 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 128, -400, 22, 46, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -740), (270, -740), (270, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-110, -560), (-60, -600), (-48, -520), (-92, -470)], SKIN_L, clip="face", jitter=0.8)
    for y in (-520, -490):                                                                     # forehead creases
        p.ink([(-70, y), (0, y + 8), (70, y)], w=2.8, color=FINE, alpha=200)
    p.ink([(-86, -140), (-60, -70)], w=3, color=FINE, alpha=190)
    features(p, seed, expr, eye=(48, -430), nose="long", mouth_y=-140, mw=34, jaw=jaw)
    p.ticks([(-80, -90), (80, -90), (70, -20), (-70, -20)], n=26, length=(3, 6), w=1.6, color=FINE, alpha=170)   # stubble
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                         # long sideburns
        p.fill([(sx * 114, -560), (sx * 134, -470), (sx * 132, -230), (sx * 100, -120), (sx * 92, -250), (sx * 104, -460)], HAIR, jitter=1.0)
        p.dash_row([(sx * 120, -520), (sx * 118, -300), (sx * 98, -160)], spacing=9, length=7, w=1.8, color=INK, angle=1.5)
    p.outline(face, w=5, gaps=3)
    p.reseed(seed + 50)                                                                        # straw hat: wide brim, low crown
    p.shape(ellipse(0, -600, 270, 56, 26), hexrgb("#6a5a46"), w=5)
    p.shape([(-136, -610), (-120, -760), (-50, -820), (50, -820), (120, -760), (136, -610)], hexrgb("#7d6c52"), w=5)
    p.fill([(40, -830), (150, -830), (140, -610), (30, -620)], hexrgb("#4f4334"), jitter=0.7, alpha=200)
    p.shape([(-138, -640), (138, -640), (134, -690), (-132, -690)], LIGHT, w=4)
    p.dash_row([(-250, -600), (0, -560), (250, -600)], spacing=14, length=9, w=2, color=INK, angle=1.5)
    p.dash_row([(-120, -740), (0, -790), (120, -740)], spacing=14, length=9, w=2, color=INK, angle=1.5)
    p.sparkle(-80, -664, 12)
    return p.done()


def farmer_body(seed=831):
    """Denim overalls over a check shirt, a saffron neckerchief. Pivot = neck."""
    p = Part(780, 900, 390, 80, seed=seed, pivot=(0, 0))
    p.shape([(-44, -30), (44, -30), (52, 40), (-52, 40)], SKIN_D, w=4)
    shirt = [(-48, 18), (-200, 74), (-290, 190), (-300, 820), (300, 820), (290, 190), (200, 74), (48, 18)]
    p.mask("shirt", shirt)
    p.fill(shirt, PALE, jitter=0)
    p.fill([(60, 0), (340, 0), (340, 840), (20, 840), (90, 300)], PALE_D, clip="shirt", jitter=1.0)
    for gx in range(-270, 290, 54):                                                            # plaid
        p.ink([(gx, 120), (gx + 5, 800)], w=2.4, color=BLUE, alpha=170, taper=(0.05, 0.05))
    for gy in range(150, 800, 58):
        p.ink([(-290, gy), (290, gy + 2)], w=2.4, color=BLUE, alpha=170, taper=(0.05, 0.05))
    p.outline(shirt, w=5.2, gaps=3)
    bib = [(-130, 330), (130, 330), (160, 830), (-160, 830)]
    p.mask("bib", bib)
    p.fill(bib, DENIM, jitter=0)
    p.fill([(30, 320), (200, 320), (200, 850), (10, 850)], DENIM_D, clip="bib", jitter=0.8)
    p.dash_row([(-120, 345), (0, 350), (120, 345)], spacing=11, length=6, w=2, color=PALE, angle=1.4)
    p.outline(bib, w=4.6)
    for sx in (-1, 1):
        p.shape([(sx * 100, 330), (sx * 150, 326), (sx * 70, 70), (sx * 30, 80)], DENIM, w=4.5)   # straps
        p.shape(ellipse(sx * 118, 340, 15, 15, 8), LIGHT, w=3)                                      # buttons
    p.shape([(-60, 420), (60, 420), (60, 520), (-60, 520)], DENIM_D, w=3.6)                     # patch pocket
    p.dash_row([(-56, 424), (56, 424), (56, 516), (-56, 516)], spacing=10, length=5, w=1.8, color=PALE, angle=1.4)
    p.shape(tube([(-110, 50), (0, 100), (110, 50)], [46, 60, 46]), LIGHT, w=4)                  # neckerchief
    p.shape([(-30, 90), (30, 90), (0, 190)], LIGHT, w=4)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def sky_layer(seed=901):
    p = Part(1500, 1500, 200, 100, seed=seed)
    p.fill([(-200, -100), (1300, -100), (1300, 1400), (-200, 1400)], SKY, jitter=0, smooth=False)
    for i in range(80):
        x, y = -190 + p.rng.random() * 1480, -90 + p.rng.random() * 900
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(900, 300, 70, 70, 26), PALE, w=3)
    p.fill(ellipse(924, 288, 62, 62, 26), SKY, jitter=0, alpha=120)
    return p.done()


def town_back(seed=921):
    """A prairie main street: four false-front stores, plank signs, lit windows, awnings. Unlit stores drab, the general store lit."""
    p = Part(2100, 1500, 500, 300, seed=seed)
    x = -330
    for k, (w, top) in enumerate(((440, 160), (400, 330), (460, 120), (420, 280))):
        p.reseed(seed + k)
        col = (WALL, WALL_D, WALL, WALL_D)[k]
        body = [(x, top), (x + w, top), (x + w, 1180), (x, 1180)]
        p.mask(f"b{k}", body, jitter=0.3)
        p.fill(body, col, jitter=0, smooth=False)
        p.fill([(x + w * 0.6, top - 20), (x + w + 20, top - 20), (x + w + 20, 1200), (x + w * 0.3, 1200)], BLUE_D, clip=f"b{k}", jitter=1.0, alpha=70)
        p.ticks(body, n=30, length=(10, 18), w=1.8, angle=0.02, color=FINE, alpha=150)               # clapboard ticks
        for yy in range(top + 80, 1100, 70):
            p.ink([(x + 4, yy), (x + w - 4, yy + 1)], w=2.2, color=FINE, alpha=150, taper=(0.02, 0.02))
        p.outline(body, w=5.4, gaps=3)
        p.shape([(x - 18, top - 56), (x + w + 18, top - 56), (x + w + 18, top + 10), (x - 18, top + 10)], WOOD, w=5)      # cornice
        p.shape([(x + w / 2 - 130, top + 40), (x + w / 2 + 130, top + 40), (x + w / 2 + 130, top + 140), (x + w / 2 - 130, top + 140)],
                LIGHT_D if k == 2 else WOOD_D, w=4.5)                                                  # blank sign board
        p.dash_row([(x + w / 2 - 110, top + 90), (x + w / 2 + 110, top + 90)], spacing=22, length=10, w=3, color=PALE if k == 2 else PALE_D, angle=1.5)
        lit = k == 2
        for wx in (x + 50, x + w - 190):
            p.shape([(wx, 560), (wx + 140, 560), (wx + 140, 820), (wx, 820)], BLUE_D, w=4.8)
            p.fill([(wx + 10, 570), (wx + 130, 570), (wx + 130, 810), (wx + 10, 810)], GLOW if lit else BLUE, jitter=0.3, alpha=210 if lit else 70)
            p.ink([(wx + 70, 560), (wx + 70, 820)], w=4.5)
            p.ink([(wx, 690), (wx + 140, 690)], w=4.5)
        p.shape([(x + w / 2 - 54, 760), (x + w / 2 + 54, 760), (x + w / 2 + 54, 1180), (x + w / 2 - 54, 1180)], COAT_D, w=5)
        p.shape(ellipse(x + w / 2 + 32, 980, 8, 8, 8), GLOW if lit else PALE_D, w=2.6)
        p.shape([(x - 10, 470), (x + w + 10, 470), (x + w - 24, 540), (x + 24, 540)], COAT if k % 2 else COAT_D, w=4.6)    # awning
        p.dash_row([(x + 20, 520), (x + w - 20, 520)], spacing=16, length=8, w=2, color=BLUE_L, angle=1.4)
        x += w + 6
    p.sparkle(480, 700, 20)
    return p.done()


def dirt_road(seed=941):
    p = Part(2100, 600, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 560), (-500, 560)], hexrgb("#17152a"), jitter=0, smooth=False)
    p.fill([(-500, -40), (1600, -40), (1600, 60), (-500, 60)], hexrgb("#2f2e48"), jitter=0, smooth=False)      # plank boardwalk
    for x in range(-480, 1600, 150):
        p.ink([(x, -36), (x - 10, 58)], w=3, color=FINE, alpha=200)
    p.ink([(-500, 60), (1600, 62)], w=5)
    for k in range(6):                                                                         # wheel ruts and pebbles
        p.reseed(seed + k)
        y = 130 + k * 70
        p.ink([(-480, y), (400, y + 10), (1560, y - 6)], w=3.2, color=FINE, alpha=170, taper=(0.05, 0.05))
        p.dots([(-480, y - 20), (1560, y - 20), (1560, y + 30), (-480, y + 30)], n=14, r=(2, 5), color=hexrgb("#2f2e48"))
    for x in (-210, 1010):                                                                      # hitching post and a lantern post
        p.shape([(x - 14, 60), (x + 14, 60), (x + 12, -240), (x - 12, -240)], WOOD, w=4.4)
    p.shape([(60, 30), (660, 30), (660, 54), (60, 54)], WOOD, w=4)
    for x in (80, 640):
        p.shape([(x - 14, 54), (x + 14, 54), (x + 12, -170), (x - 12, -170)], WOOD, w=4)
    p.ink([(60, -150), (660, -150)], w=7)
    return p.done()


def warehouse_back(seed=951):
    """Chicago warehouse, 1872: brick wall, tall arched windows, shelves of parcels and barrels, one big hanging lamp."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, BRICK, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], BRICK_D, clip="wall", jitter=1.0)
    for r in range(0, 1560, 60):                                                                # brick courses
        p.ink([(-500, r), (1600, r + 2)], w=2.2, color=FINE, alpha=130, taper=(0.02, 0.02))
        for c in range(-500 + (60 if (r // 60) % 2 else 0), 1600, 120):
            p.ink([(c, r), (c + 2, r + 60)], w=1.8, color=FINE, alpha=110, taper=(0.05, 0.05))
    for k, cx in enumerate((-60, 460, 980)):                                                    # tall arched windows onto the night
        p.reseed(seed + k)
        p.shape([(cx - 120, 740), (cx - 120, 280), (cx, 170), (cx + 120, 280), (cx + 120, 740)], COAT_D, w=5)
        p.fill([(cx - 100, 740), (cx - 100, 290), (cx, 196), (cx + 100, 290), (cx + 100, 740)], SKY, jitter=0.3)
        p.ink([(cx, 190), (cx, 740)], w=5)
        p.ink([(cx - 108, 480), (cx + 108, 480)], w=5)
        p.fill([(cx - 100, 740), (cx - 100, 290), (cx - 30, 230), (cx + 20, 740)], PALE, jitter=0.3, alpha=40)
        p.sparkle(cx + 50, 330, 12)
    for row, y in enumerate((960, 1220)):                                                       # shelves of parcels and barrels
        p.reseed(seed + 9 + row)
        p.shape([(-480, y), (1560, y), (1560, y + 30), (-480, y + 30)], WOOD, w=4)
        x = -460
        while x < 1540:
            kind = int(p.rng.random() * 3)
            h, w = 90 + p.rng.random() * 70, 90 + p.rng.random() * 50
            if kind == 0:                                                                       # string-tied parcel
                p.shape([(x, y - h), (x + w, y - h), (x + w, y), (x, y)], hexrgb("#8f7e66"), w=3.2)
                p.ink([(x + w / 2, y - h), (x + w / 2, y)], w=3, color=BLUE_D)
                p.ink([(x, y - h / 2), (x + w, y - h / 2)], w=3, color=BLUE_D)
            elif kind == 1:                                                                     # barrel
                p.shape([(x, y), (x + 8, y - h), (x + w - 8, y - h), (x + w, y)], WOOD_D, w=3.2)
                for fy in (0.25, 0.7):
                    p.ink([(x + 2, y - h * fy), (x + w - 2, y - h * fy)], w=3, color=LIGHT_D)
            else:                                                                               # light crate
                p.shape([(x, y - h * 0.8), (x + w, y - h * 0.8), (x + w, y), (x, y)], LIGHT_D, w=3.2)
                p.ink([(x, y - h * 0.8), (x + w, y)], w=2.4, color=FINE)
            x += w + 14 + p.rng.random() * 26
    p.reseed(seed + 20)                                                                         # hanging lamp
    p.fill(ellipse(540, 220, 360, 280, 30), LIGHT, jitter=0, alpha=36)
    p.ink([(540, -120), (540, 60)], w=4)
    p.shape([(490, 60), (590, 60), (624, 140), (456, 140)], COAT_D, w=4)
    p.shape(ellipse(540, 160, 30, 26, 14), LIGHT, w=3)
    p.sparkle(532, 152, 18)
    return p.done()


def warehouse_floor(seed=961):
    p = Part(2100, 800, 500, 20, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 760), (-500, 760)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 4), (1600, 4)], w=5)
    for r in range(7):                                                                          # long plank floor
        y = 40 + r * 56
        p.ink([(-500, y), (1600, y + 3)], w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
        for c in range(-6, 14):
            x0 = c * 170 + (85 if r % 2 else 0)
            p.ink([(x0, y), (x0 - 6, y + 56)], w=2, color=FINE, alpha=120, taper=(0.05, 0.05))
    return p.done()


def kitchen_back(seed=971):
    """A farm kitchen at night: plank wall, one small window with the moon, a stove, hanging pans, a shelf of jars."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-460, 1600, 140):                                                            # vertical planks
        p.ink([(x, -100), (x + 4, 1560)], w=2.8, color=FINE, alpha=170, taper=(0.02, 0.02))
    p.ticks([(-480, -100), (1580, -100), (1580, 1500), (-480, 1500)], n=90, length=(10, 22), w=1.8, angle=1.55, color=FINE, alpha=130)
    p.shape([(740, 200), (1060, 200), (1060, 660), (740, 660)], WOOD_D, w=6)                      # window
    p.fill([(760, 220), (1040, 220), (1040, 640), (760, 640)], SKY, jitter=0.3)
    p.shape(ellipse(960, 330, 40, 40, 22), PALE, w=3)
    p.ink([(900, 220), (900, 640)], w=5)
    p.ink([(760, 430), (1040, 430)], w=5)
    p.shape([(-420, 360), (500, 360), (500, 392), (-420, 392)], WOOD, w=4.6)                       # shelf of jars
    for k in range(7):
        x = -390 + k * 130
        h = 90 + (k * 37) % 50
        p.shape([(x, 360 - h), (x + 80, 360 - h), (x + 84, 360), (x - 4, 360)], PALE_D, w=3.2)
        p.fill([(x - 2, 360 - h - 16), (x + 82, 360 - h - 16), (x + 82, 360 - h), (x - 2, 360 - h)], LIGHT if k % 2 else BLUE, jitter=0.3)
    for k, x in enumerate((-300, -120, 60)):                                                      # hanging pans
        p.ink([(x, -120), (x, 520)], w=3)
        p.shape(ellipse(x, 600, 80, 80, 20), WOOD_D, w=4.8)
        p.sparkle(x - 30, 570, 12)
    stove = [(1180, 520), (1520, 520), (1540, 1260), (1160, 1260)]
    p.shape(stove, hexrgb("#1b1f38"), w=6)
    p.shape([(1220, 760), (1480, 760), (1480, 980), (1220, 980)], LIGHT, w=5)                     # glowing stove door
    p.fill([(1240, 780), (1460, 780), (1460, 960), (1240, 960)], GLOW, jitter=0.3, alpha=210)
    p.ink([(1350, 760), (1350, 980)], w=4)
    p.shape([(1380, 380), (1420, 380), (1420, 520), (1380, 520)], WOOD_D, w=4.4)                  # stove pipe
    p.fill(ellipse(1350, 870, 380, 340, 30), LIGHT, jitter=0, alpha=40)
    return p.done()


def kitchen_table(seed=981):
    p = Part(1800, 600, 300, 40, seed=seed)
    top = [(-260, 0), (1460, 0), (1460, 70), (-260, 70)]
    p.shape(top, hexrgb("#c7b690"), w=5.4)
    p.fill([(-250, 70), (1450, 70), (1430, 120), (-230, 120)], hexrgb("#8f8168"), jitter=0.6, alpha=210)
    p.dash_row([(-240, 38), (1440, 38)], spacing=20, length=10, w=2.4, color=BLUE_D, angle=1.5)
    p.shape([(-120, 120), (-60, 120), (-70, 560), (-130, 560)], WOOD, w=4.4)
    p.shape([(1260, 120), (1320, 120), (1330, 560), (1270, 560)], WOOD, w=4.4)
    return p.done()


def desk_front(seed=991):
    """Ward's counter in the warehouse: a dark wood desk front with a brass edge."""
    p = Part(1600, 700, 250, 60, seed=seed)
    box = [(-240, 60), (1340, 60), (1340, 640), (-240, 640)]
    p.mask("c", box, jitter=0.3)
    p.fill(box, WOOD, jitter=0, smooth=False)
    p.fill([(640, 40), (1360, 40), (1360, 660), (420, 660)], WOOD_D, clip="c", jitter=0.8)
    for i, y in enumerate(range(130, 640, 90)):
        p.reseed(seed + i)
        p.ink([(-230, y), (500, y + 2), (1330, y - 1)], w=3.2, taper=(0.03, 0.03))
        p.ticks([(-220, y + 8), (1320, y + 8), (1320, y + 76), (-220, y + 76)], n=26, length=(6, 14), w=1.6, angle=0.02, color=FINE, alpha=160)
    p.outline(box, w=5.5)
    p.shape([(-260, 30), (1360, 30), (1360, 74), (-260, 74)], hexrgb("#ffd27a"), w=5)
    p.fill([(-250, 74), (1350, 74), (1330, 104), (-230, 104)], BLUE_D, jitter=0.5, alpha=170)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def box(x0, y0, x1, y1, r=16, skew=0.0):
    """A rectangle with bevelled corners, so the smoothing keeps it square-ish instead of a blob."""
    return [(x0 + r, y0), (x1 - r, y0 + skew), (x1, y0 + r + skew), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 - skew), (x0, y1 - r), (x0, y0 + r)]


def flame(p, cx, base, w, h, seed, color=None, inner=None):
    rng = np.random.default_rng(seed)
    pts = [(cx - w / 2, base)]
    n = 6
    for i in range(n + 1):
        u = i / n
        x = cx - w / 2 + w * u
        top = base - h * (0.35 + 0.65 * math.sin(u * math.pi)) * (0.7 + 0.5 * rng.random())
        pts.append((x, top))
        if i < n:
            pts.append((x + w / n / 2, base - h * (0.25 + 0.2 * rng.random()) * math.sin(u * math.pi + 0.3)))
    pts.append((cx + w / 2, base))
    p.shape(pts, color or LIGHT, w=3.8, jitter=1.4)
    p.fill([(cx - w * 0.25, base), (cx, base - h * 0.55), (cx + w * 0.25, base)], inner or GLOW, jitter=1.0, alpha=230)


def price_sheet(burn=-1, seed=1101):
    """The one-page price list: a letterhead block and rows of tiny items and prices. burn >= 0: the lower corner is charred, flames lick up (3 frames)."""
    p = Part(700, 900, 350, 450, seed=seed)
    page = box(-250, -340, 260, 345, 12, 6)
    p.shape(page, PALE, w=5.4)
    p.fill([(100, -340), (270, -340), (270, 350), (60, 350)], PALE_D, jitter=0.7, alpha=130)
    p.fill([(-200, -290), (150, -290), (150, -230), (-200, -230)], BLUE, jitter=0.4)                  # letterhead block
    p.fill([(160, -290), (210, -290), (210, -230), (160, -230)], LIGHT, jitter=0.3)
    for r in range(11):
        y = -170 + r * 44
        p.ink([(-200, y), (-60, y + 1)], w=5, color=BLUE_D, alpha=220)                                 # item name
        p.dash_row([(-40, y), (130, y)], spacing=14, length=3, w=2, color=PALE_D, angle=0.0)
        p.ink([(150, y), (205, y)], w=5, color=BLUE_D, alpha=220)                                     # price
    if burn >= 0:
        char = [(-262, 120), (-120, 60), (0, 130), (130, 70), (270, 150), (270, 360), (-262, 360)]
        p.fill(char, INK, jitter=1.6)
        p.fill([(-262, 150), (-120, 90), (0, 160), (130, 100), (270, 180), (270, 200), (-262, 200)], LIGHT_D, jitter=1.2, alpha=230)
        for k, cx in enumerate((-170, -40, 90, 200)):
            flame(p, cx, 150 + 20 * math.sin(k * 2), 130, 190 + 50 * ((k + burn) % 3), seed + burn * 11 + k)
        p.sparkle(-30, 40, 16)
    return p.done()


def catalog_book(seed=1111):
    """The catalog grown into a fat book: a thick stack of pages, a blue cover with a saffron band."""
    p = Part(900, 900, 450, 450, seed=seed)
    p.shape(box(-300, -270, 310, 310, 14), hexrgb("#262c63"), w=6)                # back cover
    for k in range(9):                                                                                    # page block edge
        o = k * 9
        p.shape(box(-280, -255 + o, 288, 275, 10), PALE if k % 2 else PALE_D, w=2.6)
    p.shape(box(-310, -290, 310, 290, 14), BLUE, w=6)                              # cover
    p.fill([(60, -290), (320, -290), (320, 290), (30, 290)], BLUE_D, jitter=0.6, alpha=200)
    p.shape(box(-250, -206, 250, -90, 10), LIGHT, w=4.6)                          # title band
    p.dash_row([(-220, -150), (220, -154)], spacing=26, length=14, w=4, color=INK, angle=1.5)
    for r in range(5):                                                                                    # little pictures
        p.shape([(-230 + r * 100, 10), (-150 + r * 100, 10), (-150 + r * 100, 90), (-230 + r * 100, 90)], PALE, w=3)
    p.ink([(-240, 160), (240, 160)], w=4, color=PALE_D)
    p.ink([(-240, 200), (140, 200)], w=4, color=PALE_D)
    p.sparkle(-220, -240, 18)
    return p.done()


def parcel(seed=1121):
    """A brown-paper parcel tied with string, with a saffron label."""
    p = Part(700, 560, 350, 280, seed=seed)
    p.shape([(-250, -60), (210, -60), (260, -120), (-200, -120)], hexrgb("#a38f72"), w=5)             # top face
    p.shape([(-250, -60), (210, -60), (210, 180), (-250, 180)], hexrgb("#8f7e66"), w=5.4)
    p.shape([(210, -60), (260, -120), (260, 120), (210, 180)], hexrgb("#6d5f4c"), w=5)
    p.ink([(-40, -60), (-40, 180)], w=5, color=BLUE_D)
    p.ink([(-250, 60), (210, 60)], w=5, color=BLUE_D)
    p.ink([(-40, -120), (-10, -100), (20, -120)], w=4, color=BLUE_D)                                    # knot ends
    p.shape([(60, 90), (170, 90), (170, 150), (60, 150)], LIGHT, w=3.6)
    p.dash_row([(70, 120), (160, 120)], spacing=12, length=6, w=2.4, color=INK, angle=1.5)
    p.dots([(-240, -50), (200, -50), (200, 170), (-240, 170)], n=10, r=(2, 4), color=hexrgb("#6d5f4c"))
    p.sparkle(-190, -90, 12)
    return p.done()


def coin_flat(seed=1141):
    p = Part(200, 200, 100, 100, seed=seed)
    p.shape(ellipse(0, 0, 70, 70, 22), LIGHT, w=5)
    p.ink(ellipse(0, 0, 44, 44, 18)[2:16], w=3, color=FINE)
    p.sparkle(-24, -26, 16)
    return p.done()


def coin_stack(seed=1131):
    """A little stack of coins."""
    p = Part(400, 420, 200, 300, seed=seed)
    for k in range(6):
        y = 100 - k * 34
        p.shape(ellipse(0, y, 110, 34, 20), GLOW if k % 2 else LIGHT, w=4.4)
        p.ink([(-108, y), (-106, y + 30)], w=3)
        p.ink([(108, y), (106, y + 30)], w=3)
    p.sparkle(-50, -100, 18)
    return p.done()


def seal(seed=1151):
    """A round guarantee seal in the light colour: ringed edge and a check mark. No words."""
    p = Part(700, 700, 350, 350, seed=seed)
    pts = []
    for i in range(32):
        a = 2 * math.pi * i / 32
        r = 300 if i % 2 == 0 else 268
        pts.append((r * math.cos(a), r * math.sin(a)))
    p.shape(pts, LIGHT, w=5.4)
    p.shape(ellipse(0, 0, 220, 220, 30), LIGHT_D, w=4.4)
    p.shape(ellipse(0, 0, 190, 190, 30), LIGHT, w=3.6)
    p.ink([(-90, 10), (-30, 80), (100, -80)], w=26, color=INK, taper=(0.1, 0.1))
    p.ink([(-90, 10), (-30, 80), (100, -80)], w=10, color=GLOW, taper=(0.1, 0.1))
    p.sparkle(-120, -130, 24)
    return p.done()


def crates_fire(frame=0, seed=1161):
    """Prop insert: Ward's first stock, a stack of crates and barrels burning."""
    p = Part(1100, 1000, 550, 560, seed=seed)
    p.shape([(-460, 60), (460, 60), (460, 120), (-460, 120)], WOOD_D, w=5)
    for k, (x, y, w, h) in enumerate(((-380, -40, 220, 200), (-140, -120, 240, 280), (120, -20, 230, 180), (-60, -300, 200, 180))):
        p.reseed(seed + k)
        p.shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], hexrgb("#6a5a46") if k % 2 else hexrgb("#4a3f36"), w=5)
        p.ink([(x, y), (x + w, y + h)], w=3, color=FINE, alpha=230)
        p.ink([(x + w, y), (x, y + h)], w=3, color=FINE, alpha=230)
        p.fill([(x, y + h * 0.5), (x + w, y + h * 0.4), (x + w, y + h), (x, y + h)], INK, jitter=1.4, alpha=210)           # charred
    p.shape(ellipse(380, -10, 70, 100, 18), WOOD_D, w=5)                                                  # barrel
    for k in range(7):
        flame(p, -400 + k * 130, -60 - 90 * math.sin(k * 0.9 + 0.5) - 40, 170, 300 + 60 * ((k + frame) % 3), seed + frame * 5 + k)
    p.fill(ellipse(0, -120, 520, 380, 30), LIGHT, jitter=0, alpha=34)
    p.sparkle(-210, -200, 22)
    return p.done()


def bundle_burn(frame=0, seed=1171):
    """Prop: a pile of catalogs burning on the ground."""
    p = Part(800, 700, 400, 380, seed=seed)
    for k in range(4):
        y = 80 - k * 40
        p.shape([(-200 + k * 12, y), (220 - k * 8, y - 6), (224 - k * 8, y + 34), (-196 + k * 12, y + 38)], PALE if k % 2 else PALE_D, w=4)
        p.fill([(-200 + k * 12, y + 14), (220 - k * 8, y + 8), (220 - k * 8, y + 36), (-196 + k * 12, y + 38)], INK, jitter=1.2, alpha=220)
    for k in range(5):
        flame(p, -170 + k * 85, 0 - 20 * math.sin(k * 1.4), 130, 260 + 50 * ((k + frame) % 3), seed + frame * 7 + k)
    p.fill(ellipse(0, -80, 360, 260, 30), LIGHT, jitter=0, alpha=40)
    p.sparkle(-110, -150, 18)
    return p.done()





# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "w_heads": {e: ward_head(e) for e in EXPRS}, "w_body": ward_body(),
        "k_heads": {e: keeper_head(e) for e in EXPRS}, "k_body": keeper_body(),
        "f_heads": {e: farmer_head(e) for e in EXPRS}, "f_body": farmer_body(),
        "arm_w": arm(COAT, COAT_D, seed=541), "arm_k": arm(PALE, PALE_D, seed=542), "arm_f": arm(PALE, PALE_D, seed=543),
        "sky": sky_layer(), "town": town_back(), "road": dirt_road(),
        "ware": warehouse_back(), "wfloor": warehouse_floor(), "desk": desk_front(),
        "kit": kitchen_back(), "table": kitchen_table(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "sheet": price_sheet(), "sheet_burn": [price_sheet(burn=b) for b in range(3)],
        "book": catalog_book(), "parcel": parcel(), "coin": coin_flat(), "coins": coin_stack(), "seal": seal(),
        "fire": [crates_fire(b) for b in range(3)], "bundle": [bundle_burn(b) for b in range(3)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["town_b"], P["ware_b"], P["kit_b"] = P["town"].blurred(6), P["ware"].blurred(7), P["kit"].blurred(7)
    P["wfloor_b"] = P["wfloor"].blurred(5)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: w (Ward) | k (storekeeper) | f (farmer). arm_rot: degrees for the lit arm (None = hidden). hold: (prop key, dx, dy, deg, scale)."""
    breathe = math.sin(t * 2 * math.pi / 3.2 + {"w": 1, "k": 2, "f": 3}[who])
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + {"w": 0, "k": 0.7, "f": 1.3}[who]) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        sh = {"w": (230, 150), "k": (310, 160), "f": (240, 150)}[who]
        out.append(Draw(P[f"arm_{who}"], bm @ T(*sh) @ Rot(arm_rot)))
    out.append(Draw(P[f"{who}_heads"][expr], hm))
    if hold:
        key, dx, dy, deg, k = hold
        part = P[key[0]][key[1]] if isinstance(key, tuple) else P[key]
        out.append(Draw(part, bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def street_set(P, t, blurred=False, fire=0.0):
    return [Draw(P["sky"], T(0, 0), depth=0.3),
            Draw(P["town_b"] if blurred else P["town"], T(0, 520), depth=0.7),
            Draw(P["pool_light"], T(560, 640), depth=0.7, alpha=0.18 + 0.05 * math.sin(t * 2.1)),
            Draw(P["pool_ultra"], T(300, 1250), depth=0.8, alpha=0.18),
            Draw(P["road"], T(0, 1380), depth=0.9)] + (
        [Draw(P["pool_light"], T(540, 1180), depth=0.85, alpha=fire * (0.42 + 0.1 * math.sin(t * 17)))] if fire else [])


def ware_set(P, t, blurred=False):
    return [Draw(P["ware_b"] if blurred else P["ware"], T(-120, 0), depth=0.6),
            Draw(P["pool_light"], T(420, 300), depth=0.62, alpha=0.2 + 0.03 * math.sin(t * 2.2)),
            Draw(P["wfloor_b"] if blurred else P["wfloor"], T(0, 1200), depth=0.8)]


def kit_set(P, t, blurred=False):
    return [Draw(P["kit_b"] if blurred else P["kit"], T(-380, 0), depth=0.6),
            Draw(P["pool_light"], T(780, 900), depth=0.62, alpha=0.3 + 0.05 * math.sin(t * 6.3))]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def burn_i(t):
    return int(t * 9) % 3


# ══ SHOTS: (start, end, fn, cam_from, cam_to, location), times from the voice ═════════════════

L = {i: line_t(i) for i in range(len(VO["lines"]))}
CTA_HIT = next(w["s"] for w in VO["words"] if w["line"] == 11 and w["w"].upper().startswith("FIRST"))
CTA_START = CTA_HIT - 1.15
END = CTA_START + 4.8


def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False


def shots(P):
    def hold_sheet(k_up=1.0):
        return ("sheet_burn", 0), 464, -330, 6, 0.5

    def s_hook(t, k):                                    # frame 0: a storekeeper holds a burning sheet up in the dark street, Ward watches
        b = burn_i(t)
        return street_set(P, t, fire=1.0) + figure(P, "w", t, "neutral", at=(170, 1340), sc=0.46, blinkable=False, tilt=3) + figure(
            P, "k", t, "talk" if talking(t, 0) else "smug", at=(940, 1330), sc=0.46, flip=True, blinkable=False) + figure(
            P, "k", t, "smug", at=(500, 1270), sc=0.62, blinkable=False, arm_rot=-70, hold=(("sheet_burn", b), 464, -420, 6, 0.8))

    def s_burn_insert(t, k):
        return street_set(P, t, blurred=True, fire=1.0) + [
            Draw(P["sheet_burn"][burn_i(t)], T(540, 1000 - 30 * k) @ Rot(-4 + 3 * math.sin(t * 3)) @ S(1.25 + 0.1 * k), depth=1.0)]

    def s_ward_close(t, k):
        expr = "smug" if k > 0.5 else "neutral"
        return ware_set(P, t, blurred=True) + figure(P, "w", t, expr, at=(540, 840), tilt=-2 + 4 * k, pop=pulse(k * 2, 0.04))

    def s_ware_wide(t, k):
        return ware_set(P, t) + figure(P, "w", t, "neutral", at=(430, 830), arm_rot=-20) + [
            Draw(P["desk"], T(200, 1180)), Draw(P["sheet"], T(760 - 60 * ease(min(1, k * 1.5)), 1080) @ Rot(-90 + 90 * ease(min(1, k * 1.4))) @ S(0.34)),
            Draw(P["parcel"], T(930, 1100) @ S(0.4)), Draw(P["parcel"], T(130, 1130) @ S(0.3))]

    def s_sheet_insert(t, k):
        up = spring(k * 2.2)
        return ware_set(P, t, blurred=True) + [Draw(P["sheet"], T(540, 1250 - 270 * up) @ Rot(-3 + 4 * math.sin(t * 2.2)) @ S(1.32 + 0.1 * k), depth=1.0)]

    def s_keeper_talk(t, k):
        expr = "talk" if talking(t, 2) else "shock"
        return street_set(P, t, blurred=True) + figure(P, "k", t, expr, at=(540, 880), tilt=2 - 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_farmer_react(t, k):
        return street_set(P, t, blurred=True) + figure(P, "f", t, "shock" if 0.2 < k < 0.8 else "neutral", at=(540, 840), blinkable=False,
                                                       pop=pulse(max(0, k - 0.2) * 2.4, 0.07), chin=4 if 0.2 < k < 0.8 else 0, tilt=-3 + 4 * k)

    def s_crates(t, k):
        return ware_set(P, t, blurred=True) + [Draw(P["pool_light"], T(540, 1000), depth=0.9, alpha=0.5),
                                               Draw(P["fire"][burn_i(t)], T(540, 1100 - 30 * k) @ S(1.1 + 0.12 * k), depth=1.0)]

    def s_ward_shock(t, k):
        return ware_set(P, t, blurred=True) + [Draw(P["pool_light"], T(540, 1000), depth=0.9, alpha=0.2 + 0.08 * math.sin(t * 15))] + figure(
            P, "w", t, "shock", at=(540, 840), blinkable=False, pop=pulse(k * 2.4, 0.08), chin=5, tilt=-4 + 3 * k)

    def s_street_burn(t, k):
        return street_set(P, t, fire=1.0) + figure(P, "k", t, "smug", at=(240, 1290), sc=0.6, blinkable=False, arm_rot=-30) + figure(
            P, "k", t, "smug", at=(860, 1310), sc=0.54, flip=True, blinkable=False) + [
            Draw(P["bundle"][burn_i(t)], T(540, 1420) @ S(0.8), depth=1.0)]

    def s_farmer_sheet(t, k):
        return kit_set(P, t, blurred=True) + figure(P, "f", t, "shock" if k < 0.45 else "neutral", at=(540, 900), blinkable=False,
                                                    arm_rot=-60, hold=("sheet", 420, -330, 4, 0.5), tilt=3 * math.sin(k * 3), pop=pulse(k * 2, 0.04))

    def s_ward_resolve(t, k):
        return ware_set(P, t, blurred=True) + figure(P, "w", t, "smug", at=(540, 840), tilt=3 * k - 1, pop=pulse(k * 2.2, 0.04), chin=-3 * spring(k * 2))

    def s_seal(t, k):
        d = spring(k * 2.6)
        return stage_set(P, t) + [Draw(P["seal"], T(540, 960) @ Rot(-8 + 8 * d + 2 * math.sin(t * 2)) @ S(0.6 + 0.9 * d + 0.08 * k), depth=1.0)]

    def s_coins(t, k):
        items = stage_set(P, t) + [Draw(P["coins"], T(540, 1180) @ S(1.5), depth=1.0)]
        for i in range(5):                                                         # coins fly back up and out, one by one
            d = max(0, k * 3.2 - i * 0.35)
            items.append(Draw(P["coin"], T(380 + i * 80 + d * 60, 1000 - 640 * d + 500 * d * d) @ Rot(d * 400) @ S(0.9), depth=1.05))
        return items

    def s_two_shot(t, k):
        return street_set(P, t) + figure(P, "k", t, "talk" if talking(t, 6) else "shock", at=(300, 1300), sc=0.62, blinkable=False,
                                         pop=pulse(k * 2.2, 0.04)) + figure(P, "w", t, "smug", at=(780, 1320), sc=0.56, flip=True, tilt=2)

    def s_farmer_joy(t, k):
        drop = spring(k * 2.0)
        return kit_set(P, t, blurred=True) + figure(P, "f", t, "joy", at=(540, 840), blinkable=False, pop=pulse(max(0, k - 0.2) * 2.2, 0.06),
                                                    tilt=-3 + 6 * k) + [Draw(P["table"], T(-100, 1240), depth=1.0),
                                                                        Draw(P["parcel"], T(720, 700 + 480 * drop) @ Rot(-14 * (1 - drop)) @ S(0.8), depth=1.02)]

    def s_parcel_back(t, k):
        sl = ease(min(1, k * 1.5))
        return kit_set(P, t) + figure(P, "f", t, "neutral" if k < 0.5 else "joy", at=(400, 880), blinkable=False, arm_rot=-12 + 18 * sl) + [
            Draw(P["table"], T(-100, 1180), depth=1.0),
            Draw(P["parcel"], T(560 + 520 * sl, 1150 - 160 * math.sin(sl * math.pi)) @ Rot(30 * sl) @ S(0.62), depth=1.0),
            Draw(P["coins"], T(250, 1180 + 320 * (1 - ease(min(1, max(0, k - 0.5) * 2)))) @ S(0.5), depth=1.02)]

    def s_book(t, k):
        grow = spring(k * 2.4)
        return kit_set(P, t, blurred=True) + [Draw(P["book"], T(540, 1000) @ Rot(-5 + 4 * math.sin(t * 1.8)) @ S(0.5 + 0.8 * grow + 0.06 * k), depth=1.0)]

    def s_ware_stack(t, k):
        items = ware_set(P, t) + figure(P, "w", t, "smug", at=(540, 800), arm_rot=-14, tilt=2)
        items.append(Draw(P["desk"], T(200, 1180)))
        for i in range(5):                                                         # catalogs stack up on the desk one by one
            d = spring(max(0, k * 4 - i * 0.55))
            items.append(Draw(P["book"], T(360 + (i % 2) * 40 + 200 * (i // 2), 1150 - 60 * (i % 3) - 380 * (1 - d)) @ Rot(-4 + 3 * i) @ S(0.34)))
        return items

    def s_ward_calm(t, k):
        return street_set(P, t, blurred=True) + figure(P, "k", t, "shock", at=(180, 1010), sc=0.6, blinkable=False, tilt=-3) + figure(
            P, "w", t, "smug", at=(580, 880), tilt=2 * math.sin(k * 3), pop=pulse(k * 2, 0.03))

    def s_farmer_coins(t, k):
        return kit_set(P, t, blurred=True) + figure(P, "f", t, "joy", at=(540, 840), blinkable=False, pop=pulse(k * 2, 0.05), tilt=-2 + 4 * k) + [
            Draw(P["table"], T(-100, 1240), depth=1.0), Draw(P["coins"], T(760, 1200 - 40 * spring(k * 2)) @ S(1.0), depth=1.05)]

    def s_ward_stage(t, k):
        return stage_set(P, t) + figure(P, "w", t, "talk" if talking(t, 10) and k < 0.9 else "smug", at=(540, 840), tilt=2) + [Draw(P["plinth"], T(540, 1270))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    close = (540, 500, 1.6, -1.0)
    return [
        (0.0, 2.0, s_hook, (560, 1060, 0.94, 0), (560, 1020, 1.04, 0), "street"),
        (2.0, L[1][0], s_burn_insert, (540, 960, 1.0, -1), (540, 950, 1.12, 1), "street"),
        (L[1][0], 6.9, s_ward_close, close, (540, 500, 1.75, 1), "ware"),
        (6.9, 9.3, s_ware_wide, (540, 1000, 0.96, 0), (540, 980, 1.08, 0), "ware"),
        (9.3, L[2][0], s_sheet_insert, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "ware"),
        (L[2][0], 13.4, s_keeper_talk, (540, 540, 1.5, -1), (540, 520, 1.7, 1), "street"),
        (13.4, L[3][0], s_farmer_react, (540, 500, 1.4, 1), (540, 500, 1.6, -1), "street"),
        (L[3][0], 17.6, s_crates, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "ware"),
        (17.6, 19.6, s_ward_shock, (540, 500, 1.4, -1), (540, 500, 1.6, 1), "ware"),
        (19.6, L[4][0], s_street_burn, (540, 1100, 0.96, 0), (540, 1070, 1.1, 0), "street"),
        (L[4][0], 24.7, s_farmer_sheet, (540, 760, 1.2, 0), (540, 720, 1.4, -1), "kitchen"),
        (24.7, L[5][0], s_ward_resolve, close, (540, 500, 1.75, -1), "ware"),
        (L[5][0], 29.7, s_seal, (540, 960, 1.0, 0), (540, 950, 1.12, 0), "ware"),
        (29.7, L[6][0], s_coins, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "ware"),
        (L[6][0], L[7][0], s_two_shot, (540, 1100, 1.0, 0), (540, 1070, 1.14, 0), "street"),
        (L[7][0], 36.6, s_farmer_joy, (540, 520, 1.3, 1), (540, 500, 1.5, -1), "kitchen"),
        (36.6, L[8][0], s_parcel_back, (540, 1000, 1.0, 0), (560, 990, 1.1, 0), "kitchen"),
        (L[8][0], 41.6, s_book, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "kitchen"),
        (41.6, L[9][0], s_ware_stack, (540, 1000, 0.98, 0), (540, 980, 1.08, 0), "ware"),
        (L[9][0], 46.7, s_ward_calm, (540, 560, 1.4, -1), (540, 540, 1.6, 1), "street"),
        (46.7, L[10][0], s_farmer_coins, (540, 520, 1.3, 1), (540, 500, 1.5, -1), "kitchen"),
        (L[10][0], 52.2, s_ward_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (52.2, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"burning", "1872", "price", "fire", "burn", "guaranteed", "money", "back", "240", "risk", "pages", "first", "nobody", "return"}
KEY_RAW = {"1883,"}


def chunks():
    out, cur = [], []
    words = [w for w in VO["words"] if w["line"] < 11]                       # the CTA card carries the last line
    norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
    for w in words:
        cur.append(w)
        end = w["w"][-1] in ".,?!:" or len(cur) == 3 or sum(len(x["w"]) for x in cur) > 13
        if end:
            out.append((cur[0]["s"], " ".join(f"*{x['w']}*" if norm(x["w"]) in KEY or x["w"] in KEY_RAW else x["w"] for x in cur)))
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
