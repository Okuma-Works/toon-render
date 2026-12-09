"""toon-18-bradwell: "They wouldn't license her, so she printed the law" (~56 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-18-bradwell/story.md. Sources: sources/toon-18-bradwell.md.
Voice: reels/toon-18-bradwell/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Myra Bradwell, an Illinois judge, a young compositor, a legislator), new sets (the Chicago Legal News print shop,
the courtroom, the burning street, the legislature hall). Light colour of this story: tungsten (lamps, press-room glow, fire).

Usage (from toon-render/toon):  python -P scenes/toon_18_bradwell.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-18-bradwell"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (tungsten) + warm skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#f0c2a0"), hexrgb("#8a5a86"), hexrgb("#f8dcc0")
SKIN2, SKIN2_D = hexrgb("#dfa987"), hexrgb("#7f5282")
SKIN3, SKIN3_D = hexrgb("#e8b896"), hexrgb("#7a4f84")
SKIN4, SKIN4_D = hexrgb("#cf9374"), hexrgb("#744a78")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["tungsten"]
LIGHT_D = hexrgb("#a8530f")
GLOW = hexrgb("#ffe6c8")
SKY = hexrgb("#0b0f22")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1b2036"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2d3560"), hexrgb("#1c2244")
WOOD, WOOD_D = hexrgb("#3a2c4e"), hexrgb("#221a34")
HAIR, HAIR_D = hexrgb("#1c1426"), hexrgb("#0e0a16")
WHITEHAIR = hexrgb("#dfe1ee")
PAPER, PAPER_D = hexrgb("#e4ddc8"), hexrgb("#a9a38f")
BRICK, BRICK_D = hexrgb("#2a2f5e"), hexrgb("#1a1d3d")
IRON, IRON_D = hexrgb("#3b4268"), hexrgb("#222849")
DRESS, DRESS_D = hexrgb("#1c2a8a"), hexrgb("#121b5e")
ROBE, ROBE_D = hexrgb("#10101c"), hexrgb("#07070e")
GREY, GREY_D = hexrgb("#4a5278"), hexrgb("#2f3558")
APRON, APRON_D = hexrgb("#c9c4b4"), hexrgb("#8d8aa0")
GOLD, GOLD_D = hexrgb("#d9b25a"), hexrgb("#8a6a2a")
S1, S2, S3, S4 = (SKIN, SKIN_D), (SKIN2, SKIN2_D), (SKIN3, SKIN3_D), (SKIN4, SKIN4_D)
EXPRS = ("neutral", "blink", "talk", "smug", "shock", "joy", "anger")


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



def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


def box(x0, y0, x1, y1, r=16, skew=0.0):
    """A rectangle with bevelled corners, so the smoothing keeps it square-ish instead of a blob."""
    return [(x0 + r, y0), (x1 - r, y0 + skew), (x1, y0 + r + skew), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1 - skew), (x0, y1 - r), (x0, y0 + r)]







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
    """The first version of a homepage, built up block by block (a firm's page: headline, button, two panels)."""
    p = Part(860, 1180, 430, 590, seed=seed)
    p.shape([(-400, -560), (400, -560), (400, 560), (-400, 560)], brand.OFFWHITE, w=6)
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


# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def _head_base(p, seed, face, skin, sd, ear_x, ear_skin=None):
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * ear_x, -420, 28, 52, 14), skin if sx < 0 else sd, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, skin, jitter=0)
    p.fill([(60, -760), (330, -760), (330, 80), (-20, 80), (50, -300)], sd, clip="face", jitter=1.2)


def bradwell_head(expr, seed=611):
    """Myra Bradwell (historical, 1831-1894), caricature: strong square jaw, heavy straight dark brows, long straight nose, high
    forehead; hair centre-parted and smooth with two coils over the ears; white lace collar at the neck; an ink smudge on her cheek."""
    p = Part(780, 1100, 390, 1000, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.04, chin=6 + jaw * 30)
    _head_base(p, seed, face, SKIN, SKIN_D, 150)
    p.fill([(-130, -640), (-60, -690), (-50, -560), (-110, -520)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(56, -430), nose="long", mouth_y=-150, mw=40, jaw=jaw, skin=S1, brow_w=15)
    p.ink([(-96, -250), (-110, -150), (-80, -70)], w=3, color=FINE, alpha=190)                          # jaw line
    p.ink([(96, -250), (110, -150), (80, -70)], w=3, color=FINE, alpha=190)
    p.ticks(ellipse(86, -270, 24, 22, 10), n=9, length=(3, 6), w=2.0, color=INK, alpha=190)             # the ink smudge
    p.fill(ellipse(100, -280, 18, 12, 10, rot=0.4), INK, jitter=0.3, alpha=150)
    p.ink([(-60, -560), (0, -574), (60, -560)], w=3, color=FINE, alpha=170)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-150, -420), (-140, -610), (-90, -700), (0, -720), (90, -700), (140, -610), (150, -420), (118, -500), (70, -640), (0, -650),
             (-70, -640), (-118, -500)], HAIR, w=5)                                                    # smooth centre-parted hair
    p.ink([(0, -716), (0, -652)], w=3.4, color=SKIN_D)
    for sx in (-1, 1):                                                                                  # ringlets hanging beside the jaw
        for q in range(3):
            p.shape(ellipse(sx * (176 - q * 4), -330 + q * 70, 26, 38, 14), HAIR, w=4.4)
            p.dash_row([(sx * 166, -346 + q * 70), (sx * 186, -326 + q * 70)], spacing=9, length=6, w=2, color=BLUE_L, angle=0.4, alpha=170)
    p.dash_row([(-90, -690), (0, -712), (90, -690)], spacing=12, length=7, w=2, color=BLUE_L, angle=1.3, alpha=170)
    p.sparkle(-70, -660, 14)
    return p.done()


def judge_head(expr, seed=711):
    """An Illinois judge (invented, nobody named): huge domed bald head, white mutton-chop whiskers sweeping to the chin, small round
    spectacles, heavy jowls and a down-turned mouth."""
    p = Part(860, 1150, 430, 1050, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.28, chin=8 + jaw * 28)
    _head_base(p, seed, face, SKIN2, SKIN2_D, 176)
    p.fill([(-150, -680), (-60, -700), (-40, -580), (-120, -520)], SKIN, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(66, -430), nose="long", mouth_y=-130, mw=44, jaw=jaw, skin=S2, brow_w=12)
    for sx in (-1, 1):                                                                                  # spectacles
        p.ink(ellipse(sx * 66, -430, 40, 36, 20), w=4.4, color=INK)
    p.ink([(-26, -432), (26, -432)], w=3.6)
    for sx in (-1, 1):
        p.ink([(sx * 130, -240), (sx * 160, -150), (sx * 120, -70)], w=3, color=FINE, alpha=200)       # jowls
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                  # mutton chops
        p.shape([(sx * 140, -520), (sx * 220, -400), (sx * 230, -200), (sx * 150, -50), (sx * 100, -170), (sx * 128, -330)], WHITEHAIR, w=5)
        p.dash_row([(sx * 150, -420), (sx * 185, -280), (sx * 150, -120)], spacing=12, length=8, w=2, color=BLUE_L, angle=0.2, alpha=170)
    p.sparkle(-40, -650, 14)
    return p.done()


def printer_head(expr, seed=811):
    """A young compositor (invented): narrow face, huge ears, a long nose, a folded newsprint hat, ink smudges on forehead and chin."""
    p = Part(780, 1250, 390, 1150, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = [(x * 0.9, y) for x, y in _face(0.9, chin=14 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 130, -420, 44, 70, 14), SKIN3 if sx < 0 else SKIN3_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN3, jitter=0)
    p.fill([(50, -780), (300, -780), (300, 80), (-20, 80), (40, -300)], SKIN3_D, clip="face", jitter=1.2)
    features(p, seed, expr, eye=(50, -430), nose="long", mouth_y=-140, mw=32, jaw=jaw, skin=S3, brow_w=8)
    p.fill(ellipse(-40, -560, 20, 12, 10, rot=0.3), INK, jitter=0.3, alpha=170)                          # ink smudges
    p.fill(ellipse(40, -70, 22, 10, 10), INK, jitter=0.3, alpha=170)
    p.ticks(ellipse(66, -250, 24, 26, 10), n=6, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.0, gaps=3)
    p.reseed(seed + 40)
    p.shape([(-120, -640), (-110, -760), (0, -800), (110, -760), (120, -640), (60, -690), (-60, -690)], PAPER, w=5)   # paper hat
    p.shape([(-120, -640), (-130, -690), (130, -690), (120, -640)], PAPER_D, w=4.4)
    p.dash_row([(-90, -740), (0, -766), (90, -740)], spacing=14, length=9, w=2.4, color=INK, angle=1.5, alpha=200)
    p.sparkle(-60, -720, 12)
    return p.done()


def legis_head(expr, seed=911):
    """A legislator (invented): round face, enormous handlebar moustache, small eyes, a tall top hat with a gold band."""
    p = Part(820, 1350, 410, 1230, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.9, "shock": 1.0, "joy": 0.7}.get(expr, 0.0)
    face = _face(1.36, chin=4 + jaw * 30)
    _head_base(p, seed, face, SKIN4, SKIN4_D, 190)
    features(p, seed, expr, eye=(70, -430), nose="long", mouth_y=-125, mw=44, jaw=jaw, skin=S4, brow_w=11)
    p.shape(ellipse(10, -250, 56, 48, 16), SKIN4, w=4.4)                                                   # bulb nose
    p.fill(ellipse(26, -240, 34, 30, 12), SKIN4_D, jitter=0.6, alpha=150)
    p.ticks(ellipse(140, -270, 44, 46, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.6, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                                  # handlebar moustache
        p.shape([(sx * 10, -178), (sx * 100, -190), (sx * 170, -150), (sx * 200, -190), (sx * 176, -90), (sx * 90, -130), (sx * 10, -140)],
                HAIR_D, w=4.8)
        p.dash_row([(sx * 20, -170), (sx * 100, -170), (sx * 170, -140)], spacing=12, length=7, w=2, color=BLUE_L, angle=0.3, alpha=170)
    p.shape([(-130, -600), (-120, -1000), (120, -1000), (130, -600), (230, -560), (0, -520), (-230, -560)], hexrgb("#10122a"), w=5.4)   # top hat
    p.shape([(-125, -640), (125, -640), (128, -690), (-128, -690)], GOLD, w=4)
    p.shape(ellipse(0, -990, 120, 26, 16), hexrgb("#1c2048"), w=4.4)
    p.sparkle(-70, -820, 16)
    return p.done()


def body(col, col_d, kind, seed):
    """'dress' = Bradwell's dark day dress with a white lace collar and a cameo; 'robe' = judge's black robe with white bands;
    'apron' = the compositor in shirtsleeves and an inky apron; 'frock' = a legislator's grey frock coat. Pivot = neck."""
    p = Part(900, 940, 450, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D, w=4)
    if kind == "dress":
        b = [(-48, 20), (-210, 70), (-290, 170), (-320, 420), (-430, 840), (430, 840), (320, 420), (290, 170), (210, 70), (48, 20)]
    elif kind == "robe":
        b = [(-48, 20), (-250, 70), (-360, 200), (-380, 840), (380, 840), (360, 200), (250, 70), (48, 20)]
    else:
        b = [(-48, 20), (-230, 70), (-330, 190), (-340, 840), (340, 840), (330, 190), (230, 70), (48, 20)]
    p.mask("body", b)
    p.fill(b, col, jitter=0)
    p.fill([(70, 0), (460, 0), (460, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.outline(b, w=5.4, gaps=3)
    if kind == "dress":
        p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=40, r=(1.5, 2.8), color=BLUE_L, alpha=130)
        p.shape([(-90, 26), (90, 26), (110, 90), (0, 130), (-110, 90)], PALE, w=4.4)                    # lace collar
        p.dash_row([(-100, 70), (0, 110), (100, 70)], spacing=10, length=7, w=2, color=PALE_D, angle=1.4)
        p.shape(ellipse(0, 128, 22, 28, 12), GOLD, w=3.4)                                                  # cameo
        p.fill(ellipse(0, 128, 11, 15, 10), SKIN, jitter=0, alpha=240)
        for r_ in range(4):
            p.dash_row([(-400 + r_ * 24, 640 + r_ * 50), (0, 676 + r_ * 50), (400 - r_ * 24, 640 + r_ * 50)], spacing=22, length=10, w=2.4,
                       color=BLUE_L, angle=1.4, alpha=170)
        p.shape([(-300, 230), (-230, 230), (-240, 330), (-310, 330)], PALE, w=3.6)                         # ink-stained cuffs
        p.fill([(-296, 280), (-240, 280), (-244, 324), (-304, 324)], INK, jitter=0.4, alpha=190)
    elif kind == "robe":
        p.shape([(-60, 26), (60, 26), (46, 300), (-46, 300)], PALE, w=4.4)                                 # white bands
        p.ink([(-18, 60), (-14, 290)], w=2.6, color=PALE_D)
        p.ink([(18, 60), (14, 290)], w=2.6, color=PALE_D)
        p.dash_row([(-310, 110), (0, 90), (310, 110)], spacing=22, length=10, w=2.6, color=BLUE_L, angle=1.4, alpha=150)
        p.shape(ellipse(110, 400, 18, 18, 10), GOLD, w=3)
        p.sparkle(104, 392, 14)
    elif kind == "apron":
        p.shape([(-130, 40), (130, 40), (190, 840), (-190, 840)], APRON, w=4.6)                            # inky apron
        p.fill([(40, 40), (130, 40), (190, 840), (80, 840)], APRON_D, jitter=0.6, alpha=190)
        for _ in range(9):
            p.fill(ellipse(-120 + p.rng.random() * 240, 200 + p.rng.random() * 560, 18, 11, 8), INK, jitter=0.4, alpha=170)
        p.shape([(-50, 14), (50, 14), (60, 90), (0, 70), (-60, 90)], PALE, w=3.6)
        p.ink([(-120, 40), (-140, 200)], w=3.4, color=INK)
    else:
        p.shape([(-130, 40), (130, 40), (160, 760), (-160, 760)], hexrgb("#d9d4c0"), w=4.6)               # waistcoat
        p.shape([(-50, 14), (50, 14), (60, 90), (0, 70), (-60, 90)], PALE, w=3.6)
        for sx in (-1, 1):
            p.shape([(sx * 60, 40), (sx * 230, 100), (sx * 180, 460), (sx * 120, 300)], col_d if sx > 0 else col, w=4.5)
        p.ink([(-130, 380), (-30, 430), (70, 410)], w=4, color=GOLD)                                       # watch chain
        p.shape(ellipse(80, 430, 20, 20, 12), GOLD, w=3.2)
        p.sparkle(72, 422, 14)
        p.dots([(-300, 120), (300, 120), (300, 800), (-300, 800)], n=24, r=(1.5, 2.8), color=BLUE_L, alpha=110)
    return p.done()


def crowd_person(i):
    """A small lawyer or clerk for the courtroom gallery: bell body, round head, one of four hats."""
    p = Part(300, 460, 150, 420, seed=1300 + i)
    col = (GREY, BLUE_D, hexrgb("#33407f"), hexrgb("#14172c"))[i % 4]
    p.shape([(-80, 0), (-66, -210), (-32, -290), (0, -304), (32, -290), (66, -210), (80, 0)], col, w=4.6)
    p.dots([(-60, -200), (60, -200), (60, -40), (-60, -40)], n=6, r=(2, 3.4), color=PALE, alpha=190)
    p.shape(ellipse(0, -326, 32, 36, 14), SKIN if i % 2 else SKIN4, w=3.6)
    k = i % 4
    if k == 0:
        p.shape([(-30, -350), (30, -350), (26, -430), (-26, -430)], hexrgb("#10122a"), w=3.8)           # top hat
        p.shape(ellipse(0, -350, 50, 12, 12), hexrgb("#10122a"), w=3.4)
    elif k == 1:
        p.shape(ellipse(0, -362, 40, 24, 14), WHITEHAIR, w=3.8)
    elif k == 2:
        p.shape(ellipse(0, -358, 46, 18, 14), WOOD, w=3.8)
    else:
        p.shape([(-36, -352), (36, -352), (0, -420)], PAPER, w=3.8)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def arch_window(p, x, y, w, h, sky=SKY, sill=STONE):
    p.shape([(x, y + h), (x, y + w * 0.5), (x + w * 0.15, y + w * 0.12), (x + w / 2, y), (x + w * 0.85, y + w * 0.12), (x + w, y + w * 0.5),
             (x + w, y + h)], sky, w=5)
    for k in range(4):
        p.fill(ellipse(x + 20 + (k * 37) % (w - 40), y + 60 + (k * 53) % 120, 2.2, 2.2, 6), PALE, jitter=0, alpha=180)
    p.ink([(x + w / 2, y + 6), (x + w / 2, y + h)], w=4)
    p.ink([(x + 4, y + h * 0.55), (x + w - 4, y + h * 0.55)], w=4)
    p.shape([(x - 14, y + h), (x + w + 14, y + h), (x + w + 14, y + h + 22), (x - 14, y + h + 22)], sill, w=4)


def floor_part(seed, kind):
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#13162a"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    if kind == "boards":
        for k in range(6):
            y = 60 + k * 100
            p.ink([(-480, y), (400, y + 4), (1560, y - 3)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
        for x in range(-440, 1600, 260):
            p.ink([(x, 0), (x + 14, 660)], w=2.4, color=FINE, alpha=120)
    elif kind == "tiles":
        for r in range(4):
            y0, y1 = 10 + r * 150, 10 + (r + 1) * 150
            for c in range(-6, 12):
                x0 = c * 220 + (110 if r % 2 else 0)
                if (c + r) % 2:
                    p.fill([(x0, y0), (x0 + 220, y0), (x0 + 240, y1), (x0 - 20, y1)], hexrgb("#1d2348"), jitter=0.4)
        for r in range(5):
            p.ink([(-500, 10 + r * 150), (1600, 10 + r * 150 + 3)], w=3, color=FINE, alpha=170, taper=(0.02, 0.02))
    else:                                                                                    # cobbles
        for r in range(5):
            y = 20 + r * 125
            for c in range(-6, 14):
                x = c * 150 + (75 if r % 2 else 0)
                p.shape(ellipse(x, y + 40, 64 + r * 6, 22 + r * 3, 12), hexrgb("#1d2348") if (c + r) % 2 else hexrgb("#171b38"), w=2.8)
    p.sparkle(300, 80, 18)
    return p.done()


def press_shop(seed=921):
    """The Chicago Legal News print shop at night: brick wall, arched window, a big iron hand press with a screw and lever,
    type cases along the wall, a washing line of drying newspaper sheets, a hanging tungsten lantern."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, BRICK, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], BRICK_D, clip="wall", jitter=1.0)
    for r in range(14):                                                                         # brick courses
        y = -80 + r * 120
        p.ink([(-480, y), (1580, y + 3)], w=2.6, color=FINE, alpha=150, taper=(0.02, 0.02))
        for c in range(-4, 12):
            x = c * 190 + (95 if r % 2 else 0)
            p.ink([(x, y), (x + 2, y + 120)], w=2.2, color=FINE, alpha=120)
    arch_window(p, -120, 220, 300, 640)
    p.shape(ellipse(10, 340, 44, 44, 20), PALE, w=3)                                          # moon in the window
    p.reseed(seed + 1)
    p.shape(box(-460, 880, -60, 1180, 10), WOOD, w=5.4)                                        # type case cabinet
    for k in range(3):
        for j in range(4):
            p.shape(box(-440 + j * 96, 900 + k * 92, -370 + j * 96, 970 + k * 92, 4), WOOD_D if (j + k) % 2 else hexrgb("#4a3a72"), w=3)
            p.fill(ellipse(-405 + j * 96, 935 + k * 92, 5, 5, 6), GOLD, jitter=0, alpha=230)
    for x in (320, 720):                                                                        # the press: two posts, a platen, a screw
        p.shape(box(x - 50, 380, x + 50, 1180, 10), IRON, w=6)
        p.fill([(x + 10, 380), (x + 50, 380), (x + 50, 1180), (x, 1180)], IRON_D, jitter=0.5, alpha=220)
    p.shape(box(260, 340, 780, 460, 12), IRON, w=6)
    p.shape(box(460, 420, 560, 700, 8), IRON_D, w=5)
    p.ink([(470, 480), (550, 500)], w=3, color=PALE, alpha=170)
    p.ink([(470, 540), (550, 560)], w=3, color=PALE, alpha=170)
    p.ink([(510, 440), (510, 330), (640, 230)], w=14, color=INK)
    p.ink([(510, 440), (510, 330), (640, 230)], w=8, color=IRON)
    p.shape(ellipse(650, 220, 30, 30, 14), GOLD, w=4)
    p.sparkle(640, 208, 18)
    p.shape(box(230, 1050, 840, 1190, 10), WOOD, w=5.6)                                         # press bed
    p.shape(box(300, 960, 760, 1060, 8), hexrgb("#d9d4c0"), w=4.4)                              # a forme of type
    for k in range(5):
        p.dash_row([(320, 985 + k * 16), (740, 985 + k * 16)], spacing=10, length=6, w=3, color=INK, angle=1.5, alpha=200)
    p.reseed(seed + 2)                                                                          # washing line of sheets
    p.ink([(-480, 160), (400, 220), (1560, 140)], w=4, color=INK)
    for x, y, rr in ((900, 190, 3), (1030, 186, -2), (1160, 176, 2), (1290, 166, -3)):
        p.shape([(x, y), (x + 100, y - 2), (x + 106, y + 190), (x + 4, y + 196)], PAPER, w=4)
        for k in range(5):
            p.ink([(x + 14, y + 30 + k * 30), (x + 90, y + 30 + k * 30)], w=3, color=BLUE_D, alpha=200)
    p.ink([(1000, -100), (1000, 20)], w=4)                                                      # lantern
    p.shape([(960, 20), (1040, 20), (1052, 130), (948, 130)], hexrgb("#2d3560"), w=4.8)
    p.shape([(972, 40), (1028, 40), (1034, 120), (966, 120)], GLOW, w=3)
    p.sparkle(992, 62, 22)
    p.fill(ellipse(1000, 80, 360, 420, 30), LIGHT, jitter=0, alpha=34)
    return p.done()


def court_room(seed=941):
    """The Illinois Supreme Court at night: panelled walls, two tall arched windows, a raised judge's platform with a carved front,
    an eagle-and-scales plaque, green-shaded lamps (here tungsten), a rail."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for x in range(-480, 1600, 200):
        p.shape(box(x, 520, x + 160, 1200, 10), WALL_D, w=3.4)
    for x in (-330, 1190):
        arch_window(p, x, 200, 240, 640, sill=WOOD)
    p.reseed(seed + 1)
    p.shape([(180, 1000), (180, 640), (900, 640), (900, 1000)], WOOD, w=6)                       # judge's platform back panel
    p.fill([(560, 640), (900, 640), (900, 1000), (500, 1000)], WOOD_D, jitter=0.7, alpha=220)
    p.shape(ellipse(540, 330, 130, 130, 28), hexrgb("#2d3560"), w=6)                          # plaque
    p.ink(ellipse(540, 330, 100, 100, 24), w=3, color=GOLD)
    p.ink([(430, 300), (650, 300)], w=6, color=GOLD)                                           # the scales
    p.ink([(540, 250), (540, 400)], w=6, color=GOLD)
    for sx in (-1, 1):
        p.shape([(540 + sx * 110 - 40, 300), (540 + sx * 110 + 40, 300), (540 + sx * 110 + 30, 340), (540 + sx * 110 - 30, 340)], GOLD, w=3.6)
    p.sparkle(500, 270, 22)
    for x in (140, 940):                                                                        # lamps
        p.ink([(x, 560), (x, 640)], w=5)
        p.shape([(x - 44, 560), (x + 44, 560), (x + 30, 500), (x - 30, 500)], hexrgb("#2d3560"), w=4.4)
        p.fill(ellipse(x, 566, 34, 12, 10), GLOW, jitter=0)
        p.fill(ellipse(x, 620, 220, 240, 24), LIGHT, jitter=0, alpha=28)
    p.shape([(-500, 1040), (1600, 1040), (1600, 1080), (-500, 1080)], WOOD, w=5)                # rail
    for x in range(-460, 1600, 90):
        p.shape([(x, 1080), (x + 40, 1080), (x + 44, 1200), (x - 4, 1200)], WOOD_D, w=3.2)
    return p.done()


def fire_street(seed=961):
    """The Chicago fire at night, 1871: smoke-black sky, a row of brick fronts with the Legal News sign over the burning middle
    shop, flames out of every window, a hot tungsten glow, sparks."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    p.fill([(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)], SKY, jitter=0, smooth=False)
    p.fill(ellipse(540, 900, 1100, 720, 40), LIGHT_D, jitter=0, alpha=120)
    for k in range(7):                                                                          # smoke columns
        x = -300 + k * 300
        p.shape(ellipse(x, 120 + 90 * (k % 3), 240, 160, 20), hexrgb("#161a34"), w=4)
    for x0, x1, top in ((-440, 140, 420), (900, 1500, 340)):                                    # side buildings
        p.shape([(x0, 1120), (x0, top), (x1, top), (x1, 1120)], BRICK, w=5.4)
        p.fill([(x0 + (x1 - x0) * 0.55, top), (x1, top), (x1, 1120), (x0 + (x1 - x0) * 0.4, 1120)], BRICK_D, jitter=0.8, alpha=210)
        for r in range(3):
            for c in range(2):
                wx, wy = x0 + 70 + c * 250, top + 90 + r * 210
                p.shape(box(wx, wy, wx + 110, wy + 150, 6), LIGHT if (r + c) % 2 == 0 else hexrgb("#1b2144"), w=4)
    p.shape(box(160, 300, 880, 1120, 14), hexrgb("#2d3560"), w=5.6)                           # the Legal News office
    p.fill([(600, 300), (880, 300), (880, 1120), (500, 1120)], STONE_D, jitter=0.8, alpha=190)
    p.shape(box(140, 330, 900, 440, 10), hexrgb("#10122a"), w=5.4)
    p.dash_row([(200, 385), (540, 372), (840, 385)], spacing=18, length=11, w=4.4, color=PALE, angle=1.5)
    for wx in (230, 440, 650):                                                                  # flames out of the windows
        p.shape(box(wx, 560, wx + 150, 800, 6), hexrgb("#10122a"), w=4.4)
        for j, (dx, h) in enumerate(((-10, 330), (50, 440), (110, 300))):
            p.shape([(wx + dx - 20, 800), (wx + dx, 800 - h * 0.5), (wx + dx + 50, 800 - h * 0.8), (wx + dx + 72, 800 - h * 0.4), (wx + dx + 110, 800)],
                    LIGHT, w=4.6)
            p.shape([(wx + dx + 10, 800), (wx + dx + 44, 800 - h * 0.5), (wx + dx + 80, 800)], GLOW, w=3)
    for i in range(46):                                                                         # sparks
        p.fill(ellipse(-400 + p.rng.random() * 1900, 100 + p.rng.random() * 800, 3, 3, 6), GLOW, jitter=0, alpha=210)
    p.shape(box(500, 940, 580, 1120, 6), WOOD, w=4.4)
    p.fill(ellipse(540, 760, 700, 700, 30), LIGHT, jitter=0, alpha=30)
    p.sparkle(500, 560, 26)
    return p.done()


def hall_room(seed=1001):
    """The legislature hall: tall stone columns, a coffered arch, a high speaker's desk with a gilt lamp, benches in rows."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, hexrgb("#1a1f4a"), jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], hexrgb("#10143a"), clip="wall", jitter=1.0)
    p.dots([(-500, -100), (1600, -100), (1600, 1100), (-500, 1100)], n=150, r=(2.2, 4.0), color=BLUE_L, alpha=80)
    p.reseed(seed + 1)
    for k in range(5):                                                                          # coffers
        x = -300 + k * 380
        p.shape(box(x, -60, x + 300, 120, 10), hexrgb("#10143a"), w=4)
        p.ink(ellipse(x + 150, 30, 50, 34, 16), w=3, color=GOLD_D, alpha=220)
    for x in (-220, 220, 860, 1300):                                                            # columns
        p.shape([(x - 70, 140), (x + 70, 140), (x + 60, 1100), (x - 60, 1100)], STONE, w=6)
        p.fill([(x + 10, 140), (x + 70, 140), (x + 60, 1100), (x, 1100)], STONE_D, jitter=0.6, alpha=220)
        for q in (-30, 0, 30):
            p.ink([(x + q, 170), (x + q, 1080)], w=2.6, color=FINE, alpha=160)
        p.shape(box(x - 90, 110, x + 90, 160, 8), GOLD_D, w=4.6)
        p.shape(box(x - 90, 1080, x + 90, 1130, 8), GOLD_D, w=4.6)
    p.shape(box(300, 640, 780, 1130, 12), WOOD, w=6)                                            # speaker's desk
    p.fill([(560, 640), (780, 640), (780, 1130), (500, 1130)], WOOD_D, jitter=0.7, alpha=220)
    p.shape(box(250, 600, 830, 660, 8), hexrgb("#4a3a72"), w=5)
    p.ink([(540, 600), (540, 500)], w=6, color=GOLD)
    p.shape(ellipse(540, 480, 46, 40, 16), GLOW, w=4)
    p.sparkle(520, 460, 22)
    p.fill(ellipse(540, 520, 420, 400, 30), LIGHT, jitter=0, alpha=30)
    for r in range(2):                                                                          # benches
        p.shape(box(-480 + r * 60, 1000 + r * 60, 180, 1070 + r * 60, 8), WOOD, w=4.6)
        p.shape(box(900, 1000 + r * 60, 1560 - r * 60, 1070 + r * 60, 8), WOOD, w=4.6)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def cols(p, x0, x1, y0, rows, step=34, alpha=210, col=None):
    for k in range(rows):
        p.ink([(x0, y0 + k * step), (x1 - 40 * ((k * 7) % 3) * 0.4, y0 + k * step + 2)], w=4.4, color=col or BLUE_D, alpha=alpha)


def newspaper(seed=1101):
    """A broadsheet: a masthead panel with the title in dashes and a small gold scales mark, three columns of print, a headline rule."""
    p = Part(760, 960, 380, 480, seed=seed)
    nm = p.shape(box(-300, -420, 300, 420, 14, 6), PAPER, w=6)
    p.fill([(120, -420), (310, -420), (310, 420), (80, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-260, -380, 260, -250, 8), BLUE_D, w=4.8)
    p.dash_row([(-200, -310), (0, -318), (200, -310)], spacing=15, length=10, w=4.4, color=PALE, angle=1.5)
    p.shape(ellipse(-232, -345, 14, 14, 10), GOLD, w=2.6)
    p.ink([(-260, -230), (260, -230)], w=5)
    p.ink([(-86, -214), (-86, 380)], w=3, color=FINE, alpha=200)
    p.ink([(88, -214), (88, 380)], w=3, color=FINE, alpha=200)
    for x0, x1 in ((-260, -104), (-70, 70), (104, 260)):
        p.shape(box(x0, -200, x1, -140, 4), BLUE_D, w=3)
        cols(p, x0, x1, -100, 11, 38)
    p.sparkle(-200, -330, 18)
    return p.done()


def stack(seed=1111):
    """A tied bundle of newspapers, edges showing, string bow, a tungsten sparkle on the top sheet."""
    p = Part(1000, 760, 500, 380, seed=seed)
    for k in range(7):
        y = 200 - k * 56
        p.shape(box(-340 + (k % 3) * 8, y - 50, 340 - (k % 2) * 10, y + 6, 6), PAPER if k % 2 else PAPER_D, w=4.4)
        p.dash_row([(-300, y - 24), (0, y - 22), (300, y - 24)], spacing=22, length=12, w=3, color=BLUE_D, angle=1.5, alpha=200)
    p.ink([(-80, -200), (-80, 240)], w=6, color=GOLD_D)
    p.ink([(80, -200), (80, 240)], w=6, color=GOLD_D)
    p.shape([(-60, -214), (0, -190), (60, -214), (40, -170), (0, -190), (-40, -170)], GOLD, w=3.6)
    p.sparkle(-200, -190, 24)
    return p.done()


def licence(refused=True, seed=1121):
    """A licence to practise law: parchment with a gold-bordered heading, ruled lines, a gold seal; when refused, a huge hand-drawn NO
    is stamped across it in ink and the seal is cracked."""
    p = Part(1000, 800, 500, 400, seed=seed)
    nm = p.shape(box(-420, -330, 420, 330, 14, 6), PAPER, w=6)
    p.fill([(160, -330), (430, -330), (430, 330), (120, 330)], PAPER_D, clip=nm, jitter=0.6, alpha=170)
    p.ink(box(-380, -290, 380, 290, 10) + [box(-380, -290, 380, 290, 10)[0]], w=4, color=GOLD_D, alpha=230)
    p.dash_row([(-250, -220), (0, -230), (250, -220)], spacing=16, length=10, w=4.4, color=BLUE_D, angle=1.5)
    cols(p, -300, 300, -150, 5, 50)
    p.shape(ellipse(-250, 210, 56, 56, 20), GOLD, w=5)
    p.shape(ellipse(-250, 210, 30, 30, 14), GOLD_D, w=3)
    p.sparkle(-276, 184, 20)
    if refused:
        p.ink([(-240, 220), (-240, -40)], w=34, color=INK, taper=(0.1, 0.1), wobble=0.3)           # N
        p.ink([(-240, -40), (-90, 220)], w=34, color=INK, taper=(0.1, 0.1), wobble=0.3)
        p.ink([(-90, 220), (-90, -40)], w=34, color=INK, taper=(0.1, 0.1), wobble=0.3)
        oo = ellipse(130, 90, 90, 130, 28)
        p.ink(oo + [oo[0], oo[1]], w=34, color=INK, taper=(0.02, 0.02), wobble=0.3)                  # O
    return p.done()


def exam(seed=1131):
    """A bar-exam answer sheet: numbered lines of handwriting, ticks down the margin, a pencil lying across."""
    p = Part(760, 960, 380, 480, seed=seed)
    nm = p.shape(box(-300, -420, 300, 420, 14, 6), PAPER, w=6)
    p.fill([(120, -420), (310, -420), (310, 420), (80, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.dash_row([(-200, -350), (0, -356), (200, -350)], spacing=16, length=10, w=4, color=BLUE_D, angle=1.5)
    for k in range(8):
        y = -250 + k * 80
        p.ink([(-200, y), (240 - 50 * (k % 3), y + 2)], w=4.4, color=BLUE_D, alpha=210)
        p.ink([(-250, y + 6), (-232, y + 26), (-204, y - 22)], w=7, color=LIGHT_D)
    p.ink([(-240, 380), (260, 300)], w=18, color=INK)
    p.ink([(-240, 380), (260, 300)], w=11, color=GOLD)
    p.sparkle(100, 330, 20)
    return p.done()


def clock(seed=1141):
    """A wall clock beside a fresh newspaper: it says the press runs on time."""
    p = Part(900, 900, 450, 450, seed=seed)
    p.shape(ellipse(0, -60, 300, 300, 40), GOLD, w=6)
    p.shape(ellipse(0, -60, 262, 262, 36), PAPER, w=4.6)
    for k in range(12):
        a = k * math.pi / 6
        p.ink([(math.cos(a) * 220, -60 + math.sin(a) * 220), (math.cos(a) * 246, -60 + math.sin(a) * 246)], w=6)
    p.ink([(0, -60), (0, -250)], w=12)
    p.ink([(0, -60), (150, -20)], w=14)
    p.shape(ellipse(0, -60, 18, 18, 10), INK, w=3)
    p.shape(box(-80, 240, 80, 330, 8), PAPER_D, w=4.4)
    p.sparkle(-160, -190, 28)
    return p.done()


def notice(seed=1151):
    """A legal notice: a framed sheet headed NOTICE in dashes, ruled text, a ribbon and wax seal."""
    p = Part(700, 900, 350, 450, seed=seed)
    nm = p.shape(box(-250, -390, 250, 390, 16, 6), PAPER, w=5.6)
    p.fill([(90, -390), (260, -390), (260, 390), (50, 390)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-200, -340, 200, -240, 8), BLUE_D, w=4.4)
    p.dash_row([(-130, -290), (130, -290)], spacing=14, length=9, w=4, color=PALE, angle=1.5)
    cols(p, -200, 190, -170, 8, 46)
    p.shape(ellipse(110, 300, 54, 54, 20), LIGHT_D, w=5)
    p.shape(ellipse(110, 300, 30, 30, 14), LIGHT, w=3)
    p.ink([(60, 340), (30, 400)], w=14, color=BLUE)
    p.ink([(150, 340), (180, 400)], w=14, color=BLUE)
    p.sparkle(88, 276, 18)
    return p.done()


def evidence(seed=1161):
    """A printed statute page with a court's big seal and a tick of acceptance on it: the laws in her paper, offered as evidence."""
    p = Part(760, 960, 380, 480, seed=seed)
    nm = p.shape(box(-300, -420, 300, 420, 14, 6), PAPER, w=6)
    p.fill([(120, -420), (310, -420), (310, 420), (80, 420)], PAPER_D, clip=nm, jitter=0.6, alpha=180)
    p.shape(box(-250, -370, 250, -290, 8), BLUE_D, w=4.4)
    p.dash_row([(-170, -330), (0, -334), (170, -330)], spacing=14, length=9, w=4, color=PALE, angle=1.5)
    cols(p, -240, 240, -240, 9, 46)
    p.shape(ellipse(120, 250, 110, 110, 28), GOLD, w=6)
    p.shape(ellipse(120, 250, 78, 78, 24), GOLD_D, w=3.4)
    p.ink([(70, 250), (108, 290), (180, 200)], w=18, color=PALE)
    p.sparkle(60, 190, 24)
    return p.done()


def gavel(seed=1171):
    p = Part(900, 700, 450, 350, seed=seed)
    p.ink([(-300, 220), (120, -60)], w=44, color=INK)
    p.ink([(-300, 220), (120, -60)], w=34, color=WOOD)
    p.shape([(0, -190), (240, -110), (200, 30), (-40, -50)], WOOD, w=6)
    p.fill([(120, -150), (240, -110), (200, 30), (100, -10)], WOOD_D, jitter=0.5, alpha=220)
    p.shape([(-20, -150), (20, -140), (-18, -30), (-56, -42)], GOLD_D, w=4)
    p.shape([(200, -120), (236, -106), (200, 30), (170, 20)], GOLD_D, w=4)
    p.shape(box(-300, 260, 300, 330, 8), WOOD, w=5)
    p.sparkle(-140, 130, 22)
    return p.done()


def press_prop(seed=1181):
    """A close view of the iron hand press: frame, screw, platen, lever with a gold knob, a forme of type on the bed."""
    p = Part(1200, 1100, 600, 550, seed=seed)
    for x in (-260, 260):
        p.shape(box(x - 70, -420, x + 70, 400, 12), IRON, w=7)
        p.fill([(x + 20, -420), (x + 70, -420), (x + 70, 400), (x, 400)], IRON_D, jitter=0.5, alpha=220)
    p.shape(box(-340, -460, 340, -330, 14), IRON, w=7)
    p.shape(box(-70, -330, 70, 100, 8), IRON_D, w=6)
    for k in range(6):
        p.ink([(-60, -300 + k * 60), (60, -270 + k * 60)], w=4, color=PALE, alpha=170)
    p.shape(box(-240, 100, 240, 170, 8), IRON, w=6)
    p.ink([(0, -400), (0, -560), (230, -540)], w=26, color=INK)
    p.ink([(0, -400), (0, -560), (230, -540)], w=16, color=IRON)
    p.shape(ellipse(250, -540, 44, 44, 16), GOLD, w=5)
    p.sparkle(236, -556, 28)
    p.shape(box(-440, 170, 440, 330, 12), WOOD, w=7)
    p.shape(box(-210, 60, 210, 120, 6), hexrgb("#d9d4c0"), w=5)
    for k in range(3):
        p.dash_row([(-190, 80 + k * 12), (190, 80 + k * 12)], spacing=9, length=6, w=3, color=INK, angle=1.5, alpha=220)
    p.fill(ellipse(0, -60, 460, 400, 30), LIGHT, jitter=0, alpha=26)
    return p.done()


def bench_front(seed=1191):
    """The foreground face of the judge's bench: carved wood panels, a gold rail, to be drawn OVER the judge's body."""
    p = Part(2300, 900, 1150, 100, seed=seed)
    nm = p.shape([(-1100, 60), (1100, 60), (1180, 840), (-1180, 840)], WOOD, w=7)
    p.fill([(500, 60), (1100, 60), (1180, 840), (360, 840)], WOOD_D, clip=nm, jitter=0.7, alpha=200)
    for k in range(-3, 4):
        p.shape(box(k * 300 - 110, 180, k * 300 + 110, 700, 10), WOOD_D, w=4)
        p.ink(ellipse(k * 300, 440, 50, 50, 16), w=3, color=GOLD_D, alpha=210)
    p.shape([(-1120, 40), (1120, 40), (1120, 90), (-1120, 90)], GOLD_D, w=5.4)
    p.ink([(-1100, 56), (1060, 54)], w=3, color=GOLD, wobble=0.3)
    p.sparkle(-640, 64, 22)
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)


# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "b_heads": {e: bradwell_head(e) for e in EXPRS}, "b_body": body(DRESS, DRESS_D, "dress", 631),
        "j_heads": {e: judge_head(e) for e in EXPRS}, "j_body": body(ROBE, ROBE_D, "robe", 731),
        "c_heads": {e: printer_head(e) for e in EXPRS}, "c_body": body(GREY, GREY_D, "apron", 831),
        "l_heads": {e: legis_head(e) for e in EXPRS}, "l_body": body(GREY, GREY_D, "frock", 931),
        "arm_b": arm(DRESS, DRESS_D, seed=541, skin=S1), "arm_j": arm(ROBE, ROBE_D, seed=542, skin=S2),
        "arm_c": arm(hexrgb("#c9c4b4"), APRON_D, seed=543, skin=S3), "arm_l": arm(GREY, GREY_D, seed=544, skin=S4),
        "shop": press_shop(), "sfloor": floor_part(951, "boards"), "court": court_room(), "cfloor": floor_part(971, "tiles"),
        "fire": fire_street(), "ffloor": floor_part(991, "cobbles"), "hall": hall_room(), "hfloor": floor_part(1011, "tiles"),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "paper": newspaper(), "stack": stack(), "lic_no": licence(True), "lic": licence(False), "exam": exam(), "clock": clock(),
        "notice": notice(), "evid": evidence(), "gavel": gavel(), "press": press_prop(), "bench": bench_front(),
        "crowd": [crowd_person(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    for k in ("shop", "court", "fire", "hall"):
        P[k + "_b"] = P[k].blurred(7)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: b (Bradwell) | j (the judge) | c (the compositor) | l (the legislator). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"b": 1, "j": 2, "c": 3, "l": 4}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        out.append(Draw(P[f"arm_{who}"], bm @ T(240, 150) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        out.append(Draw(P[key], bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def _set(P, name, floor, pool_key, t, blurred, py):
    return [Draw(P[name + ("_b" if blurred else "")], T(0, 0), depth=0.6),
            Draw(P[pool_key], T(540, py), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.2)),
            Draw(P[floor], T(0, 1380), depth=0.85)]


def shop_set(P, t, blurred=False):
    return _set(P, "shop", "sfloor", "pool_light", t, blurred, 600)


def court_set(P, t, blurred=False):
    return _set(P, "court", "cfloor", "pool_glow", t, blurred, 640)


def fire_set(P, t, blurred=False):
    return _set(P, "fire", "ffloor", "pool_light", t, blurred, 760)


def hall_set(P, t, blurred=False):
    return _set(P, "hall", "hfloor", "pool_glow", t, blurred, 620)


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


def gallery(P, t, n=5, y=1500, sc=0.5, shock=0.0):
    items = []
    for i in range(n):
        x = 100 + i * (880 / max(1, n - 1))
        items.append(Draw(P["crowd"][i % 4], T(x, y + 8 * math.sin(t * 5 + i) - shock * 40 * pulse(t * 2 + i * 0.3, 0.2)) @ S(sc * (1.5 + 0.1 * (i % 2))), depth=1.0))
    return items


def bench(P, y=1500, sc=1.0):
    return [Draw(P["bench"], T(540, y) @ S(sc), depth=1.0)]


def drop_in(P, key, t, k, y=1000, sc=1.3, rot=-4):
    d = spring(k * 2.2)
    return [Draw(P[key], T(540, y + 520 * (1 - d)) @ Rot(rot + 4 * math.sin(t * 1.8)) @ S(sc + 0.12 * k), depth=1.0)]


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
    LICN = ("lic_no", 330, -330, 8, 0.34)

    def s_hook(t, k):          # frame 0: the judge brings the gavel down, Bradwell holds the refused licence, her paper stacked beside her
        return court_set(P, t) + figure(P, "j", t, "anger", at=(540, 960), sc=0.58, blinkable=False, arm_rot=-60, tilt=-2 + 3 * k) + bench(P, 1480, 0.95) + \
            figure(P, "b", t, "shock", at=(215, 1120), sc=0.46, blinkable=False, hold=LICN) + [Draw(P["stack"], T(850, 1500 - 8 * pulse(t * 2, 0.2)) @ S(0.55), depth=1.0)]

    def s_paper(t, k):
        return stage_set(P, t, "pool_light") + drop_in(P, "paper", t, k, 1000, 1.5)

    def s_brad_press(t, k):
        return shop_set(P, t, blurred=True) + figure(P, "b", t, "smug", at=(540, 860), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_shop_wide(t, k):
        return shop_set(P, t) + figure(P, "b", t, "talk" if talking(t, 1) else "neutral", at=(300 + 120 * k, 1060), sc=0.54, blinkable=False,
                                       arm_rot=-40) + figure(P, "c", t, "joy", at=(850, 1090), sc=0.46, flip=True, blinkable=False)

    def s_masthead(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["paper"], T(540, 1000) @ Rot(-6 + 10 * k) @ S(1.5 + 0.15 * k), depth=1.0)]

    def s_brad_name(t, k):
        return shop_set(P, t, blurred=True) + figure(P, "b", t, "talk" if talking(t, 1) else "smug", at=(540, 860), tilt=2 - 3 * k,
                                                      pop=pulse(k * 2, 0.04), blinkable=False)

    def s_compositor(t, k):
        return shop_set(P, t, blurred=True) + figure(P, "c", t, "talk" if talking(t, 2) else "joy", at=(540, 900), tilt=2 - 3 * k, blinkable=False,
                                                      pop=pulse(k * 2, 0.04))

    def s_press(t, k):
        return stage_set(P, t, "pool_light") + [Draw(P["press"], T(540, 1000) @ Rot(-3 + 6 * k) @ S(0.95 + 0.14 * k), depth=1.0)]

    def s_study(t, k):
        return court_set(P, t) + figure(P, "b", t, "neutral", at=(380 + 160 * k, 1070), sc=0.54, blinkable=False, arm_rot=-30) + \
            [Draw(P["crowd"][1], T(860, 1180) @ S(0.8), depth=1.0)] + gallery(P, t, 3, y=1620, sc=0.4)

    def s_exam(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["exam"], T(540, 1000) @ Rot(5 - 8 * k) @ S(1.5 + 0.12 * k), depth=1.0)]

    def s_judge_close(t, k):
        return court_set(P, t, blurred=True) + figure(P, "j", t, "anger" if k > 0.35 else "neutral", at=(540, 880), tilt=-2 + 3 * k,
                                                       pop=pulse(k * 2, 0.04), blinkable=False)

    def s_refused(t, k):
        return court_set(P, t, blurred=True) + figure(P, "b", t, "shock", at=(560, 900), tilt=2 - 3 * k, pop=pulse(k * 3, 0.05), blinkable=False,
                                                       chin=0)

    def s_lic(t, k):
        return stage_set(P, t, "pool_ultra") + [Draw(P["lic_no"], T(540, 1000) @ Rot(-5 + 8 * k) @ S(1.1 + 0.12 * k), depth=1.0),
                                                 Draw(P["gavel"], T(820, 520 + 80 * pulse(t * 2.4, 0.25)) @ Rot(-20) @ S(0.9), depth=1.0)]

    def s_fire(t, k):
        return fire_set(P, t) + gallery(P, t, 4, y=1560, sc=0.46, shock=1.0)

    def s_fire_brad(t, k):
        return fire_set(P, t, blurred=True) + figure(P, "b", t, "shock", at=(540, 900), tilt=-2 + 4 * k, pop=pulse(k * 2.4, 0.05), blinkable=False)

    def s_schedule(t, k):
        return stage_set(P, t, "pool_light") + [Draw(P["clock"], T(300, 1000) @ S(1.0 + 0.1 * k), depth=1.0),
                                                 Draw(P["paper"], T(740, 1060 + 520 * (1 - spring(k * 2.2))) @ Rot(6 - 6 * math.sin(t * 1.8)) @ S(1.1), depth=1.0)]

    def s_new_press(t, k):
        return shop_set(P, t) + figure(P, "b", t, "smug", at=(300, 1070), sc=0.52, blinkable=False, arm_rot=-30) + \
            figure(P, "c", t, "joy", at=(820 - 120 * k, 1100), sc=0.48, flip=True, blinkable=False) + [Draw(P["stack"], T(560, 1560) @ S(0.62), depth=1.0)]

    def s_hall(t, k):
        return hall_set(P, t) + figure(P, "l", t, "talk" if talking(t, 6) else "smug", at=(540, 1050), sc=0.54, blinkable=False, arm_rot=-60) + \
            [Draw(P["notice"], T(190 + 80 * k, 1000) @ Rot(-6) @ S(0.5), depth=1.0)] + gallery(P, t, 4, y=1620, sc=0.38)

    def s_notice(t, k):
        return stage_set(P, t, "pool_glow") + drop_in(P, "notice", t, k, 1000, 1.6)

    def s_evid(t, k):
        return stage_set(P, t, "pool_ultra") + drop_in(P, "evid", t, k, 1000, 1.5, rot=5)

    def s_judge_react(t, k):
        return court_set(P, t) + figure(P, "j", t, "shock", at=(540, 960), sc=0.58, blinkable=False, tilt=-2 + 3 * k) + bench(P, 1480, 0.95) + \
            figure(P, "l", t, "joy", at=(850, 1290), sc=0.5, flip=True, blinkable=False, hold=("evid", -330, -200, -6, 0.34))

    def s_admit(t, k):
        return court_set(P, t, blurred=True) + figure(P, "b", t, "joy" if k > 0.2 else "neutral", at=(540, 900), tilt=2 - 3 * k, pop=pulse(k * 2.4, 0.05),
                                                       blinkable=False)

    def s_wait(t, k):
        return shop_set(P, t, blurred=True) + figure(P, "b", t, "smug", at=(540, 860), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04), blinkable=False)

    def s_built(t, k):
        return court_set(P, t) + figure(P, "b", t, "talk" if talking(t, 8) else "smug", at=(300, 1090), sc=0.52, blinkable=False, arm_rot=-50) + \
            figure(P, "j", t, "neutral", at=(820, 1040), sc=0.5, flip=True, blinkable=False) + [Draw(P["stack"], T(560, 1580) @ S(0.62), depth=1.0)]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    def s_proud(t, k):
        return stage_set(P, t) + figure(P, "b", t, "smug", at=(430, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + \
            figure(P, "c", t, "joy", at=(940, 1390), sc=0.46, flip=True, blinkable=False) + [Draw(P["plinth"], T(540, 1270))]

    close = (540, 500, 1.6, -1.0)
    wide0, wide1 = (540, 1000, 1.0, 0), (540, 980, 1.12, 0)
    return [
        (0.0, 2.0, s_hook, (540, 1000, 0.95, 0), (540, 960, 1.06, 0), "court"),
        (2.0, 4.0, s_paper, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (4.0, L[1][0], s_brad_press, close, (540, 500, 1.8, 1), "shop"),
        (L[1][0], 8.6, s_shop_wide, wide0, wide1, "shop"),
        (8.6, 10.7, s_masthead, (540, 700, 1.3, -1), (540, 680, 1.5, 1), "stage"),
        (10.7, L[2][0], s_brad_name, close, (540, 500, 1.8, 1), "shop"),
        (L[2][0], 14.3, s_compositor, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "shop"),
        (14.3, L[3][0], s_press, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "stage"),
        (L[3][0], 18.3, s_study, wide0, wide1, "court"),
        (18.3, L[4][0], s_exam, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (L[4][0], 22.0, s_judge_close, close, (540, 500, 1.8, 1), "court"),
        (22.0, 23.2, s_refused, (540, 560, 1.3, -1), (540, 540, 1.6, 1), "court"),
        (23.2, L[5][0], s_lic, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (L[5][0], 27.0, s_fire, wide0, wide1, "fire"),
        (27.0, 28.6, s_fire_brad, close, (540, 500, 1.8, 1), "fire"),
        (28.6, 29.9, s_schedule, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (29.9, L[6][0], s_new_press, wide0, wide1, "shop"),
        (L[6][0], 34.2, s_hall, wide0, wide1, "hall"),
        (34.2, 36.4, s_notice, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "stage"),
        (36.4, 37.8, s_evid, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (37.8, L[7][0], s_judge_react, wide0, wide1, "court"),
        (L[7][0], L[8][0], s_admit, close, (540, 500, 1.8, 1), "court"),
        (L[8][0], 44.3, s_wait, close, (540, 500, 1.8, 1), "shop"),
        (44.3, L[9][0], s_built, wide0, wide1, "court"),
        (L[9][0], 51.2, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
        (51.2, CTA_START, s_proud, (540, 800, 1.2, 0), (540, 600, 1.5, 1), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"illinois", "lawyer", "newspaper", "1868", "bradwell", "legal", "news", "laws", "1869", "bar", "exam", "supreme", "court", "no", "woman",
       "1871", "fire", "schedule", "legislature", "evidence", "admits", "courts", "built", "accepted", "notices"}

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
    if t < 2.4:                                                             # the hook card: the first shot's own words
        img = brand.caption(img, "Refused a licence.\n*Printed the law.*", 9, y=250, size=76)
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
