"""toon-14-sorabji: "She couldn't plead in court, so she went to the women" (~55 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-14-sorabji/story.md. Sources: sources/toon-14-sorabji.md.
Voice: reels/toon-14-sorabji/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Cornelia Sorabji, a secluded landowner, a court magistrate, barristers in black), new sets (a zenana room
behind a carved stone screen, the court hall, a night train, the Okuma stage). Light colour of this story: jade.

Usage (from toon-render/toon):  python -P scenes/toon_14_sorabji.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-14-sorabji"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (jade) + warm brown skins with ultramarine-leaning shade ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#c98e6b"), hexrgb("#7d4a6c"), hexrgb("#dfa684")
SKIN2, SKIN2_D = hexrgb("#e6aa88"), hexrgb("#94607e")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["jade"]
LIGHT_D = hexrgb("#1c7c4b")
GLOW = hexrgb("#c9ffe2")
SKY = hexrgb("#0d1124")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1a1e30"), hexrgb("#10131f")
STONE, STONE_D = hexrgb("#2a2c46"), hexrgb("#1a1c30")
COAT, COAT_D = hexrgb("#15182f"), hexrgb("#0d0f1f")
WOOD, WOOD_D = hexrgb("#2d2638"), hexrgb("#1c1725")
HAIR_D = hexrgb("#1a1624")
WHISKER = hexrgb("#d9dbe6")
VIOLET, VIOLET_D = hexrgb("#3b2f7a"), hexrgb("#251d52")
PAPER = hexrgb("#d8d2c0")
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


def sora_head(expr, seed=611):
    """Cornelia Sorabji (historical, 1866-1954): strong straight brows, a high forehead, hair parted in the middle and
    pulled up into a tall bun, jade earrings."""
    p = Part(700, 1100, 350, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 1.02, y * 1.04) for x, y in _face(1.0, chin=4 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 142, -430, 28, 54, 14), SKIN if sx < 0 else SKIN_D, w=4)
        p.shape(ellipse(sx * 144, -352, 10, 18, 10), LIGHT, w=3)                    # jade earring
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -760), (270, -760), (270, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-110, -600), (-60, -640), (-46, -560), (-90, -510)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(54, -450), nose="short", mouth_y=-140, mw=42, jaw=jaw, skin=S1, brow_w=15)
    p.ticks(ellipse(86, -250, 34, 40, 10), n=7, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.ink([(-70, -100), (-50, -52)], w=3, color=FINE, alpha=190)
    p.outline(face, w=5.2, gaps=3)
    p.reseed(seed + 50)                                                             # hair: centre parting, swept over the ears, a tall bun
    p.shape(ellipse(0, -905, 84, 70, 22), HAIR_D, w=5)
    p.dash_row([(-50, -930), (0, -960), (50, -930)], spacing=12, length=8, w=2, color=BLUE_L, angle=1.2, alpha=190)
    hair = [(-148, -400), (-160, -560), (-150, -700), (-90, -800), (0, -840), (90, -800), (150, -700), (160, -560), (148, -400),
            (122, -520), (100, -640), (40, -706), (0, -690), (-40, -706), (-100, -640), (-122, -520)]
    p.shape(hair, HAIR_D, w=5)
    p.ink([(0, -690), (0, -840)], w=3, color=BLUE_L, alpha=210)
    p.dash_row([(-110, -700), (-60, -770), (-60, -700)], spacing=12, length=8, w=2, color=BLUE_L, angle=1.3, alpha=190)
    p.sparkle(60, -770, 12)
    return p.done()


def woman_head(expr, seed=711):
    """A secluded landowner (invented): round soft face, huge eyes, a deep violet shawl over her head with a jade border, nose stud."""
    p = Part(700, 1000, 350, 880, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = [(x * 0.97, y * 0.98) for x, y in _face(1.12, chin=4 + jaw * 30)]
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -740), (290, -740), (290, 80), (-20, 80), (50, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-130, -560), (-80, -600), (-60, -520), (-110, -470)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(60, -430), nose="short", mouth_y=-140, mw=34, jaw=jaw, skin=S1, brow_w=8)
    p.shape(ellipse(30, -246, 6, 6, 8), LIGHT, w=2.4)                                # nose stud
    p.fill(ellipse(0, -560, 9, 11, 10), LIGHT, jitter=0)                              # bindi
    p.ticks(ellipse(100, -250, 34, 40, 10), n=7, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5, gaps=3)
    p.reseed(seed + 50)
    shawl = [(-200, -240), (-214, -620), (-130, -800), (0, -850), (130, -800), (214, -620), (200, -240), (170, -60), (130, -280),
             (128, -540), (74, -690), (0, -716), (-74, -690), (-128, -540), (-130, -280), (-170, -60)]
    p.shape(shawl, VIOLET, w=5.4)
    p.fill([(60, -850), (230, -850), (210, -60), (120, -280), (130, -600)], VIOLET_D, jitter=0.8, alpha=200)
    for k in range(6):
        p.dots([(-190 + k * 4, -700 + k * 70), (-132, -700 + k * 70), (-132, -640 + k * 70), (-190, -640 + k * 70)], n=2, r=(3, 5), color=LIGHT)
    p.ink([(-128, -540), (-74, -690), (0, -716), (74, -690), (128, -540)], w=5, color=LIGHT, taper=(0.1, 0.1))     # jade border
    p.dash_row([(-160, -760), (0, -830), (160, -760)], spacing=16, length=8, w=2, color=BLUE_L, angle=1.3, alpha=200)
    p.sparkle(-100, -770, 13)
    return p.done()


def judge_head(expr, seed=811):
    """The magistrate (invented): huge bald dome, enormous white mutton-chop whiskers, bushy white brows, a monocle on a chain."""
    p = Part(780, 1000, 390, 860, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0, "joy": 0.6}.get(expr, 0.0)
    face = _face(1.38, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 192, -400, 24, 46, 14), SKIN2 if sx < 0 else SKIN2_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN2, jitter=0)
    p.fill([(70, -740), (330, -740), (330, 80), (-20, 80), (60, -300)], SKIN2_D, clip="face", jitter=1.2)
    p.fill([(-160, -600), (-90, -650), (-76, -560), (-130, -500)], SKIN_L, clip="face", jitter=0.8)
    p.sparkle(-100, -630, 16)                                                        # shine on the bald dome
    features(p, seed, expr, eye=(76, -420), nose="long", mouth_y=-130, mw=44, jaw=jaw, skin=S2, brow_w=12)
    for sx in (-1, 1):                                                                # bushy white brows
        p.fill([(sx * 40, -500), (sx * 110, -520), (sx * 120, -480), (sx * 50, -466)], WHISKER, jitter=1.2)
    p.ink(ellipse(76, -420, 40, 40, 20)[0:20], w=4.4)                                  # monocle
    p.ink([(116, -400), (150, -300), (170, -140)], w=2.6, color=FINE)
    p.ticks(ellipse(150, -240, 40, 40, 12), n=9, length=(3, 6), w=1.6, color=FINE, alpha=140)
    p.outline(face, w=5.4, gaps=3)
    p.reseed(seed + 40)
    for sx in (-1, 1):                                                                # mutton chops
        ch = [(sx * 150, -480), (sx * 220, -440), (sx * 250, -260), (sx * 210, -90), (sx * 120, -40), (sx * 120, -150), (sx * 160, -260)]
        p.shape(ch, WHISKER, w=4.5)
        p.dash_row([(sx * 190, -440), (sx * 205, -240), (sx * 160, -80)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.fill([(-60, -196), (0, -206), (60, -196), (40, -170), (0, -176), (-40, -170)], WHISKER, jitter=1.0)    # a little moustache
    return p.done()


def lawyer_back(seed=911):
    """The back of a barrister's head: dark hair, ears, a stiff collar. Used for the row of men who turn away."""
    p = Part(640, 900, 320, 800, seed=seed, pivot=(0, -30))
    p.shape(ellipse(0, -400, 150, 200, 24), HAIR_D, w=5.2)
    for sx in (-1, 1):
        p.shape(ellipse(sx * 150, -380, 22, 44, 12), SKIN if sx < 0 else SKIN_D, w=4)
    p.dash_row([(-100, -520), (0, -580), (100, -520)], spacing=12, length=9, w=2, color=BLUE_L, angle=1.3, alpha=190)
    p.dash_row([(-120, -400), (0, -440), (120, -400)], spacing=12, length=9, w=2, color=BLUE_L, angle=1.3, alpha=150)
    p.sparkle(-70, -560, 12)
    p.shape([(-120, -250), (120, -250), (110, -170), (-110, -170)], SKIN_D, w=4)
    return p.done()


def robe(col, col_d, kind, seed):
    """A black gown with white bands (kind 'band'), a sari (kind 'sari'), or a wrap (kind 'wrap'). Pivot = neck."""
    p = Part(800, 940, 400, 90, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 50), (-54, 50)], SKIN_D if kind != "band" else SKIN2_D, w=4)
    body = [(-48, 20), (-210, 70), (-290, 170), (-310, 840), (310, 840), (290, 170), (210, 70), (48, 20)]
    p.mask("body", body)
    p.fill(body, col, jitter=0)
    p.fill([(70, 0), (340, 0), (340, 860), (20, 860), (100, 300)], col_d, clip="body", jitter=1.0)
    p.dots([(-270, 120), (270, 120), (270, 800), (-270, 800)], n=22, r=(1.5, 2.8), color=BLUE, alpha=140)
    p.outline(body, w=5.4, gaps=3)
    if kind == "band":
        for sx in (-1, 1):                                                       # gown lapels and two white bands
            p.shape([(sx * 40, 30), (sx * 150, 70), (sx * 120, 560), (sx * 36, 420)], col_d if sx > 0 else col, w=4.5)
        p.shape([(-30, 24), (-6, 24), (-10, 200), (-34, 190)], PALE, w=3.4)
        p.shape([(6, 24), (30, 24), (34, 190), (10, 200)], PALE, w=3.4)
        p.shape([(-52, 14), (52, 14), (58, 50), (-58, 50)], PALE, w=3.4)
        p.dash_row([(-250, 700), (0, 720), (250, 700)], spacing=16, length=8, w=2, color=BLUE_L, angle=1.4, alpha=170)
    elif kind == "sari":
        blouse = [(-50, 20), (-200, 70), (-250, 170), (-240, 300), (-120, 260), (0, 120), (50, 120)]
        p.shape(blouse, hexrgb("#e5e1f3"), w=4.4)
        pallu = [(110, 10), (200, 70), (270, 180), (300, 840), (-90, 840), (-200, 420), (-60, 250), (30, 90)]       # the draped end, shoulder to hip
        p.mask("pallu", pallu)
        p.fill(pallu, BLUE, jitter=0)
        p.fill([(150, 0), (330, 0), (330, 860), (60, 860), (90, 400)], BLUE_D, clip="pallu", jitter=0.8)
        for k in range(5):                                                       # woven border bands
            p.ink([(-180 + k * 26, 380 + k * 70), (60 + k * 26, 150 + k * 80), (140 + k * 20, 60 + k * 90)], w=4, color=LIGHT, alpha=220,
                  taper=(0.05, 0.05))
        p.ink([(-60, 252), (30, 92), (110, 12)], w=14, color=LIGHT, taper=(0.05, 0.05))
        p.dots([(-80, 300), (280, 300), (280, 800), (-80, 800)], n=26, r=(2.5, 4.5), color=PALE, alpha=210)
        p.outline(pallu, w=5, gaps=3)
        p.sparkle(150, 160, 11)
    else:
        p.shape([(-40, 40), (-210, 120), (-300, 500), (-120, 840), (0, 520)], VIOLET_D, w=4.5)
        p.ink([(-210, 130), (-120, 500), (-110, 830)], w=8, color=LIGHT, taper=(0.1, 0.1), alpha=230)
        p.dots([(-250, 200), (260, 200), (260, 800), (-250, 800)], n=22, r=(3, 5), color=LIGHT, alpha=210)
    return p.done()


def sora_body(): return robe(hexrgb("#243a9e"), hexrgb("#1a2670"), "sari", 631)
def woman_body(): return robe(VIOLET, VIOLET_D, "wrap", 731)
def judge_body(): return robe(COAT, COAT_D, "band", 831)
def lawyer_body(): return robe(COAT, COAT_D, "band", 931)


def crowd_woman(i):
    """A small shawled woman for the crowd of six hundred: bell of shawl, a face, jade border."""
    p = Part(300, 420, 150, 380, seed=1300 + i)
    col = (VIOLET, BLUE_D, hexrgb("#243a9e"), hexrgb("#4a3a90"))[i % 4]
    p.shape([(-90, 0), (-70, -220), (-34, -300), (0, -318), (34, -300), (70, -220), (90, 0)], col, w=4.6)
    p.ink([(-90, 0), (-70, -220), (-34, -300), (0, -318), (34, -300), (70, -220), (90, 0)], w=5, color=LIGHT, alpha=0)
    p.shape(ellipse(0, -270, 30, 38, 14), SKIN, w=3.6)
    p.shape([(-40, -280), (-30, -318), (30, -318), (40, -280), (26, -296), (0, -306), (-26, -296)], col, w=3.6)
    p.ink([(-80, -40), (80, -40)], w=5, color=LIGHT, taper=(0.1, 0.1))
    p.dots([(-70, -200), (70, -200), (70, -60), (-70, -60)], n=6, r=(2, 3.5), color=PALE, alpha=200)
    return p.done()


# ══ SETS ═════════════════════════════════════════════════════════════════════════════════════

def sky_layer(seed=901):
    p = Part(1500, 1500, 200, 100, seed=seed)
    p.fill([(-200, -100), (1300, -100), (1300, 1400), (-200, 1400)], SKY, jitter=0, smooth=False)
    for i in range(70):
        x, y = -190 + p.rng.random() * 1480, -90 + p.rng.random() * 900
        p.fill(ellipse(x, y, 2.0, 2.0, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(260, 330, 70, 70, 26), PALE, w=3)
    p.fill(ellipse(284, 318, 62, 62, 26), SKY, jitter=0, alpha=120)
    return p.done()


def zenana_back(seed=921):
    """The women's rooms at night: dark painted wall, a scalloped arch, a hanging brass lamp, a stone window the moon shines through."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for k, cx in enumerate((-60, 540, 1140)):                                            # niches with a pot and a lamp
        p.reseed(seed + k)
        arch = [(cx - 150, 900), (cx - 150, 420), (cx - 100, 300), (cx, 240), (cx + 100, 300), (cx + 150, 420), (cx + 150, 900)]
        p.shape(arch, WALL_D, w=5)
        p.fill([(cx - 120, 890), (cx - 120, 430), (cx, 280), (cx + 120, 430), (cx + 120, 890)], hexrgb("#0b0d19"), jitter=0.3)
        for yy in range(300, 880, 40):
            p.dash_row([(cx - 110, yy + 4), (cx + 110, yy + 4)], spacing=14, length=6, w=1.8, color=FINE, angle=0.0, alpha=140)
        p.shape(ellipse(cx, 840, 54, 18, 14), LIGHT_D, w=4)
        p.shape([(cx - 44, 840), (cx - 56, 740), (cx - 24, 700), (cx + 24, 700), (cx + 56, 740), (cx + 44, 840)], LIGHT_D, w=4.6)
        p.sparkle(cx - 20, 760, 12)
    p.reseed(seed + 9)
    p.fill(ellipse(540, 330, 520, 360, 30), LIGHT, jitter=0, alpha=30)
    p.ink([(540, -120), (540, 20)], w=4)                                                  # hanging brass lamp
    p.shape([(470, 20), (610, 20), (640, 120), (440, 120)], LIGHT_D, w=4.6)
    p.shape(ellipse(540, 140, 38, 32, 14), GLOW, w=3)
    p.sparkle(528, 130, 20)
    return p.done()


def zenana_floor(seed=941):
    """A woven rug in ultramarine and jade, seen head-on."""
    p = Part(2100, 700, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 660), (-500, 660)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 0), (1600, 4)], w=5)
    for k in range(7):
        y = 50 + k * 80
        p.ink([(-480, y), (400, y + 6), (1560, y - 4)], w=3, color=FINE, alpha=170, taper=(0.05, 0.05))
    for k, x in enumerate(range(-380, 1500, 220)):                                         # medallions
        p.reseed(seed + k)
        p.shape([(x, 280), (x + 70, 210), (x + 140, 280), (x + 70, 350)], BLUE_D if k % 2 else LIGHT_D, w=4)
        p.fill([(x + 40, 280), (x + 70, 250), (x + 100, 280), (x + 70, 310)], PALE, jitter=0.4, alpha=210)
    p.dots([(-480, 400), (1560, 400), (1560, 640), (-480, 640)], n=40, r=(2, 4), color=BLUE_L, alpha=140)
    return p.done()


def jali(seed=951):
    """A carved stone screen (jali), a lattice of diamonds in a heavy frame, drawn in front of the room. Transparent in the holes."""
    p = Part(1500, 1600, 750, 800, seed=seed)
    fr = box(-690, -760, 690, 760, 24)
    for k in range(-14, 15):                                                                # diagonal lattice
        p.reseed(seed + k)
        x0 = k * 100
        p.ink([(x0 - 760, -760), (x0 + 760, 760)], w=7, color=STONE_D, taper=(0.02, 0.02), wobble=0.3)
        p.ink([(x0 + 760, -760), (x0 - 760, 760)], w=7, color=STONE_D, taper=(0.02, 0.02), wobble=0.3)
    for kx in range(-6, 7):
        for ky in range(-7, 8):
            if (kx + ky) % 2 == 0:
                p.shape(ellipse(kx * 100, ky * 100, 18, 18, 8), STONE, w=3, jitter=0.4)
    for sx in (-1, 1):
        p.shape([(sx * 700 - 50, -780), (sx * 700 + 50, -780), (sx * 700 + 50, 780), (sx * 700 - 50, 780)], STONE, w=6)
    for sy in (-1, 1):
        p.shape([(-740, sy * 770 - 50), (740, sy * 770 - 50), (740, sy * 770 + 50), (-740, sy * 770 + 50)], STONE, w=6)
    p.ticks(fr, n=0, length=(3, 6))
    p.sparkle(-640, -700, 22)
    return p.done()


def court_back(seed=961):
    """A colonial court hall at night: sandstone wall, tall pointed arches, big closed double doors with brass studs and a lit lamp each side."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, STONE, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], STONE_D, clip="wall", jitter=1.0)
    for r in range(0, 1560, 70):                                                          # stone courses
        p.ink([(-500, r), (1600, r + 2)], w=2.2, color=FINE, alpha=130, taper=(0.02, 0.02))
    for k, cx in enumerate((-180, 1260)):                                                  # side arches
        p.reseed(seed + k)
        p.shape([(cx - 130, 900), (cx - 130, 360), (cx, 200), (cx + 130, 360), (cx + 130, 900)], COAT_D, w=5.4)
        p.fill([(cx - 108, 900), (cx - 108, 370), (cx, 232), (cx + 108, 370), (cx + 108, 900)], SKY, jitter=0.3)
        p.ink([(cx, 232), (cx, 900)], w=5)
        p.sparkle(cx + 40, 380, 12)
    p.reseed(seed + 5)                                                                     # the great doors
    p.shape([(180, 1180), (180, 340), (300, 160), (540, 90), (780, 160), (900, 340), (900, 1180)], COAT_D, w=6)
    for sx in (0, 1):
        x0 = 200 + sx * 340
        d = [(x0, 1170), (x0, 360), (x0 + 100, 220), (x0 + 340, 160), (x0 + 340, 1170)] if sx == 0 else \
            [(x0, 1170), (x0, 160), (x0 + 240, 220), (x0 + 340, 360), (x0 + 340, 1170)]
        p.shape(d, WOOD, w=5.4)
        p.fill([(x0 + 200, 150), (x0 + 360, 150), (x0 + 360, 1180), (x0 + 120, 1180)], WOOD_D, jitter=0.8, alpha=200)
        for gx in range(int(x0) + 60, int(x0) + 320, 70):
            for gy in range(260, 1160, 100):
                p.shape(ellipse(gx, gy, 9, 9, 8), LIGHT_D, w=2.4)
        p.ink([(x0 + 4, 700), (x0 + 336, 700)], w=5)
    p.ink([(540, 150), (540, 1170)], w=7)
    for cx in (60, 1020):                                                                  # a lamp each side of the doors
        p.ink([(cx, -120), (cx, 400)], w=4)
        p.shape([(cx - 40, 400), (cx + 40, 400), (cx + 56, 480), (cx - 56, 480)], LIGHT_D, w=4.4)
        p.shape(ellipse(cx, 500, 26, 22, 12), GLOW, w=3)
        p.sparkle(cx - 10, 494, 16)
        p.fill(ellipse(cx, 520, 220, 250, 24), LIGHT, jitter=0, alpha=30)
    return p.done()


def court_steps(seed=971):
    p = Part(2100, 900, 500, 20, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 860), (-500, 860)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 4), (1600, 4)], w=5.4)
    for r in range(6):                                                                     # flagstones
        y = 40 + r * 120
        p.ink([(-500, y), (1600, y + 3)], w=2.6, color=FINE, alpha=160, taper=(0.02, 0.02))
        for c in range(-6, 14):
            x0 = c * 220 + (110 if r % 2 else 0)
            p.ink([(x0, y), (x0 - 6, y + 120)], w=2.2, color=FINE, alpha=130, taper=(0.05, 0.05))
    return p.done()


def door_open(seed=981):
    """The great doors swung open: jade-white light pours out of the doorway. Overlays the closed doors."""
    p = Part(800, 1300, 400, 120, seed=seed)
    p.fill([(-20, 1080), (-20, 240), (100, 70), (340, 10), (580, 70), (700, 240), (700, 1080)], GLOW, jitter=0.5)
    p.fill([(60, 1080), (60, 300), (340, 80), (620, 300), (620, 1080)], PALE, jitter=0.5, alpha=220)
    p.shape([(-20, 1090), (-20, 250), (60, 330), (60, 1080)], WOOD, w=5.4)
    p.shape([(700, 1090), (700, 250), (620, 330), (620, 1080)], WOOD_D, w=5.4)
    for y in range(400, 1060, 100):
        p.shape(ellipse(20, y, 8, 8, 8), LIGHT_D, w=2.4)
        p.shape(ellipse(660, y, 8, 8, 8), LIGHT_D, w=2.4)
    p.sparkle(340, 300, 28)
    return p.done()


def rail_back(seed=991):
    """Night country: far hills, telegraph poles, a station lamp. The train runs in front."""
    p = Part(2100, 1200, 500, 200, seed=seed)
    p.fill([(-500, 700), (-200, 560), (100, 640), (420, 500), (760, 640), (1100, 540), (1400, 620), (1600, 560), (1600, 1100), (-500, 1100)],
           hexrgb("#161a33"), jitter=1.6)
    p.fill([(-500, 860), (-80, 760), (320, 840), (700, 740), (1100, 840), (1600, 770), (1600, 1100), (-500, 1100)], hexrgb("#10132a"), jitter=1.6)
    p.dots([(-480, 900), (1560, 900), (1560, 1060), (-480, 1060)], n=40, r=(2, 4), color=BLUE_D, alpha=160)
    for x in (80, 700, 1320):                                                              # little town lights
        p.shape(ellipse(x, 800, 12, 12, 8), GLOW, w=2.4)
    return p.done()


def poles(seed=992):
    p = Part(700, 1000, 100, 900, seed=seed)
    for x in (0, 300, 600):
        p.shape([(x - 12, 0), (x + 12, 0), (x + 10, -800), (x - 10, -800)], WOOD, w=4.4)
        p.shape([(x - 90, -770), (x + 90, -770), (x + 90, -740), (x - 90, -740)], WOOD, w=4)
        for dx in (-70, 70):
            p.shape(ellipse(x + dx, -780, 10, 10, 8), LIGHT_D, w=2.4)
    for dx in (-70, 70):
        p.ink([(-70 + (dx + 70) * 0, -770), (300 + dx, -772), (630 + dx, -770)], w=2.4, color=FINE, taper=(0.02, 0.02))
    return p.done()


def carriage(seed=993):
    """A railway carriage wall with ONE big window; the window is left open so the figure shows through. Wood slats, jade-lit edge."""
    p = Part(2000, 1500, 1000, 100, seed=seed)
    win = (-330, 80, 330, 640)                                                             # x0 y0 x1 y1 of the opening
    wall = [(-1000, -100), (1000, -100), (1000, 1380), (-1000, 1380)]
    p.mask("wall", wall, jitter=0.3)
    for (a, b, c, d) in ((-1000, -100, 1000, win[1]), (-1000, win[3], 1000, 1380), (-1000, win[1], win[0], win[3]), (win[2], win[1], 1000, win[3])):
        poly = [(a, b), (c, b), (c, d), (a, d)]
        p.fill(poly, hexrgb("#1b2150"), jitter=0, smooth=False)
        p.fill([(a + (c - a) * 0.55, b), (c, b), (c, d), (a + (c - a) * 0.3, d)], hexrgb("#10143a"), jitter=0.6, alpha=210)
    for y in range(-60, 1380, 70):
        p.ink([(-1000, y), (-340 if win[1] < y < win[3] else 0, y + 2)] if win[1] < y < win[3] else [(-1000, y), (1000, y + 2)],
              w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
        if win[1] < y < win[3]:
            p.ink([(win[2] + 10, y), (1000, y + 2)], w=2.4, color=FINE, alpha=150, taper=(0.02, 0.02))
    p.shape([(win[0] - 24, win[1] - 24), (win[2] + 24, win[1] - 24), (win[2] + 24, win[1]), (win[0] - 24, win[1])], WOOD, w=5)
    p.shape([(win[0] - 24, win[3]), (win[2] + 24, win[3]), (win[2] + 24, win[3] + 40), (win[0] - 24, win[3] + 40)], WOOD, w=5)
    p.ink([(win[0], win[1]), (win[0], win[3])], w=7)
    p.ink([(win[2], win[1]), (win[2], win[3])], w=7)
    p.ink([(win[0], win[3]), (win[2], win[3])], w=7)
    p.shape(box(win[0] - 6, win[1] - 6, win[2] + 6, win[1] + 36, 8), LIGHT_D, w=4)         # a jade blind roller
    p.sparkle(-250, 170, 18)
    return p.done()


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def deed(seed=1101, seal=True):
    """A rolled land deed: a long scroll, string-tied, a jade wax seal."""
    p = Part(800, 560, 400, 280, seed=seed)
    p.shape(box(-340, -150, 340, 150, 40), PAPER, w=5.4)
    p.fill([(160, -150), (340, -150), (340, 150), (110, 150)], hexrgb("#a9a38f"), jitter=0.7, alpha=190)
    for r in range(6):
        y = -100 + r * 36
        p.ink([(-290, y), (-80 + 40 * ((r * 7) % 5), y + 1)], w=5, color=BLUE_D, alpha=210)
    p.shape(ellipse(-340, 0, 34, 150, 16), hexrgb("#bfb9a4"), w=5)
    p.shape(ellipse(340, 0, 34, 150, 16), hexrgb("#a9a38f"), w=5)
    p.ink([(60, -150), (60, 150)], w=5, color=BLUE_D)
    if seal:
        p.shape(ellipse(180, 70, 54, 54, 16), LIGHT, w=4.4)
        p.shape(ellipse(180, 70, 30, 30, 12), LIGHT_D, w=3)
        p.sparkle(160, 50, 14)
    return p.done()


def law_book(seed=1111):
    """A fat law book: leather cover, ribbon marker, gilt bands."""
    p = Part(800, 760, 400, 380, seed=seed)
    p.shape(box(-300, -240, 310, 280, 14), hexrgb("#1a2670"), w=6)
    for k in range(7):
        o = k * 8
        p.shape(box(-280, -230 + o, 290, 262, 8), PALE if k % 2 else PALE_D, w=2.6)
    p.shape(box(-310, -270, 310, 250, 14), BLUE_D, w=6)
    p.fill([(60, -270), (320, -270), (320, 250), (20, 250)], hexrgb("#10185a"), jitter=0.6, alpha=210)
    for y in (-200, -120, 120, 190):
        p.shape([(-290, y - 8), (290, y - 8), (290, y + 8), (-290, y + 8)], LIGHT, w=3)
    p.shape(box(-90, -70, 90, 70, 10), LIGHT_D, w=4.4)
    p.shape(ellipse(0, 0, 40, 40, 14), LIGHT, w=3.6)
    p.shape([(180, 240), (210, 240), (210, 400), (195, 380), (180, 400)], LIGHT, w=3.4)       # ribbon
    p.sparkle(-240, -220, 20)
    return p.done()


def coin_flat(seed=1141):
    p = Part(200, 200, 100, 100, seed=seed)
    p.shape(ellipse(0, 0, 70, 70, 22), LIGHT, w=5)
    p.ink(ellipse(0, 0, 44, 44, 18)[2:16], w=3, color=FINE)
    p.sparkle(-24, -26, 16)
    return p.done()


def purse(seed=1121):
    """A little cloth purse of coins, tied at the neck."""
    p = Part(500, 520, 250, 300, seed=seed)
    p.shape([(-150, 200), (-190, 40), (-110, -60), (-60, -120), (60, -120), (110, -60), (190, 40), (150, 200)], VIOLET, w=5.4)
    p.fill([(40, -120), (210, -120), (160, 210), (60, 210)], VIOLET_D, jitter=0.8, alpha=220)
    p.shape([(-70, -120), (70, -120), (80, -90), (-80, -90)], LIGHT, w=4)
    p.ink([(-60, -110), (-100, -170), (-30, -200)], w=5, color=LIGHT)
    p.ink([(60, -110), (100, -170), (30, -200)], w=5, color=LIGHT)
    p.dots([(-130, 0), (130, 0), (110, 180), (-110, 180)], n=12, r=(3, 5), color=PALE, alpha=210)
    for k in range(3):
        p.shape(ellipse(-40 + k * 40, -130 - k * 4, 24, 12, 12), GLOW, w=3)
    p.sparkle(-90, 40, 14)
    return p.done()


def letter(kind, seed=1151):
    """kind 'petition' = a plain folded petition, jade ribbon; 'appointment' = a grander sheet with a big jade seal and ribbon."""
    p = Part(700, 900, 350, 450, seed=seed)
    p.shape(box(-250, -340, 260, 345, 12, 6), PAPER, w=5.4)
    p.fill([(100, -340), (270, -340), (270, 350), (60, 350)], hexrgb("#a9a38f"), jitter=0.7, alpha=170)
    if kind == "appointment":
        p.fill([(-200, -290), (210, -290), (210, -240), (-200, -240)], BLUE, jitter=0.4)
        p.fill([(-150, -280), (0, -280), (0, -250), (-150, -250)], PAPER, jitter=0.3, alpha=230)
    for r in range(9):
        y = -170 + r * 46
        p.ink([(-200, y), (-40 + 30 * ((r * 5) % 7), y + 1)], w=5, color=BLUE_D, alpha=220)
        p.dash_row([(30, y), (200, y)], spacing=14, length=3, w=2, color=PALE_D, angle=0.0, alpha=140) if r % 2 else None
    p.ink([(-230, 280), (-70, 300)], w=6, color=BLUE_D)                                   # a signature scrawl
    p.shape(ellipse(150, 250, 62 if kind == "appointment" else 40, 62 if kind == "appointment" else 40, 18), LIGHT, w=4.6)
    p.shape(ellipse(150, 250, 34 if kind == "appointment" else 20, 34 if kind == "appointment" else 20, 12), LIGHT_D, w=3)
    p.ink([(130, 300), (110, 400)], w=9, color=LIGHT)
    p.ink([(170, 300), (190, 400)], w=9, color=LIGHT)
    p.sparkle(-210, -300, 18)
    return p.done()


def statute(seed=1161):
    """The new law: a tall document with a jade ribbon seal and a bold jade rule across the top. No words."""
    p = Part(700, 900, 350, 450, seed=seed)
    p.shape(box(-260, -350, 260, 350, 12, 4), PAPER, w=5.4)
    p.fill([(110, -350), (270, -350), (270, 350), (70, 350)], hexrgb("#a9a38f"), jitter=0.7, alpha=170)
    p.shape(box(-210, -300, 210, -220, 8), LIGHT_D, w=4.4)
    p.shape(box(-170, -280, 170, -240, 6), GLOW, w=3)
    for r in range(8):
        y = -170 + r * 46
        p.ink([(-210, y), (200, y + 1)], w=5, color=BLUE_D, alpha=210)
    p.shape(ellipse(0, 260, 70, 70, 18), LIGHT, w=5)
    p.ink([(-30, 262), (-8, 288), (36, 232)], w=12, color=INK, taper=(0.1, 0.1))
    p.sparkle(-210, -320, 20)
    return p.done()


def chain(broken=False, seed=1171):
    """A chain and padlock across the doors; broken = the links split and the lock hangs open."""
    p = Part(1200, 400, 600, 200, seed=seed)
    def link(x, y, rot=0.0):
        p.shape(ellipse(x, y, 48, 24, 14, rot=rot), hexrgb("#8e939b"), w=5)
        p.fill(ellipse(x, y, 26, 8, 10, rot=rot), brand.BLACK, jitter=0)
    xs = list(range(-520, -60, 70)) + list(range(110, 560, 70)) if broken else list(range(-520, 560, 70))
    for k, x in enumerate(xs):
        link(x, 8 * math.sin(k * 0.9) + (46 if broken and x > 0 else 0), 0.3 * math.sin(k))
    if broken:
        p.shape(box(-60, 40, 60, 160, 10), hexrgb("#8e939b"), w=5)
        p.ink([(-30, 40), (-34, -10), (0, -30)], w=9, color=hexrgb("#8e939b"))
    else:
        p.shape(box(-60, -30, 60, 90, 10), hexrgb("#8e939b"), w=5)
        p.ink([(-30, -30), (-30, -80), (30, -80), (30, -30)], w=9, color=hexrgb("#8e939b"))
        p.shape(ellipse(0, 30, 12, 12, 8), INK, w=2.4)
    p.sparkle(-70, 0, 14)
    return p.done()


def files(seed=1181):
    """A tall stack of case files tied with jade ribbon."""
    p = Part(700, 700, 350, 600, seed=seed)
    for k in range(6):
        y = 20 - k * 80
        w = 280 - (k % 3) * 20
        p.shape(box(-w, y - 70, w, y + 10, 8), PAPER if k % 2 else PALE_D, w=4.6)
        p.fill([(w * 0.4, y - 70), (w, y - 70), (w, y + 10), (w * 0.2, y + 10)], hexrgb("#a9a38f"), jitter=0.5, alpha=160)
        p.ink([(-w + 20, y - 30), (w - 20, y - 30)], w=3, color=BLUE_D, alpha=190)
    p.ink([(-40, -470), (-40, 10)], w=7, color=LIGHT)
    p.ink([(40, -470), (40, 10)], w=7, color=LIGHT)
    p.shape([(0, -470), (-60, -520), (-20, -500)], LIGHT, w=3.6)
    p.shape([(0, -470), (60, -520), (20, -500)], LIGHT, w=3.6)
    p.sparkle(-200, -420, 16)
    return p.done()


def satchel(seed=1191):
    p = Part(600, 480, 300, 260, seed=seed)
    p.shape(box(-240, -80, 240, 200, 24), hexrgb("#3a2f48"), w=5.6)
    p.fill([(60, -80), (250, -80), (250, 200), (20, 200)], hexrgb("#251d32"), jitter=0.8, alpha=220)
    p.shape([(-240, -80), (240, -80), (200, -10), (-200, -10)], hexrgb("#4a3d5c"), w=5)
    p.shape(box(-30, -30, 30, 40, 6), LIGHT, w=3.6)
    p.ink([(-140, -80), (-110, -180), (110, -180), (140, -80)], w=9, color=hexrgb("#4a3d5c"))
    p.sparkle(-170, 10, 13)
    return p.done()




# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "s_heads": {e: sora_head(e) for e in EXPRS}, "s_body": sora_body(),
        "w_heads": {e: woman_head(e) for e in EXPRS}, "w_body": woman_body(),
        "m_heads": {e: judge_head(e) for e in EXPRS}, "m_body": judge_body(),
        "l_heads": {"neutral": lawyer_back()}, "l_body": lawyer_body(),
        "arm_s": arm(hexrgb("#243a9e"), hexrgb("#1a2670"), seed=541, skin=S1), "arm_w": arm(VIOLET, VIOLET_D, seed=542, skin=S1),
        "arm_m": arm(COAT, COAT_D, seed=543, skin=S2), "arm_l": arm(COAT, COAT_D, seed=544, skin=S2),
        "sky": sky_layer(), "zen": zenana_back(), "rug": zenana_floor(), "jali": jali(),
        "court": court_back(), "steps": court_steps(), "door_open": door_open(),
        "rail": rail_back(), "poles": poles(), "carriage": carriage(),
        "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "deed": deed(), "book": law_book(), "coin": coin_flat(), "purse": purse(),
        "petition": letter("petition"), "appoint": letter("appointment"), "statute": statute(),
        "chain": chain(), "chain_b": chain(True), "files": files(), "satchel": satchel(),
        "crowd": [crowd_woman(i) for i in range(4)],
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["zen_b"], P["court_b"], P["rail_b"] = P["zen"].blurred(7), P["court"].blurred(7), P["rail"].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0,
           arm_rot=None, hold=None):
    """who: s (Sorabji) | w (landowner) | m (magistrate) | l (barrister, seen from behind). arm_rot: degrees for the lit arm (None = hidden).
    hold: (prop key, dx, dy, deg, scale)."""
    ph = {"s": 1, "w": 2, "m": 3, "l": 4}[who]
    breathe = math.sin(t * 2 * math.pi / 3.2 + ph)
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + ph * 0.6) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2 + ph) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    out = [Draw(P[f"{who}_body"], bm)]
    if arm_rot is not None:
        sh = {"s": (230, 150), "w": (230, 150), "m": (260, 160), "l": (260, 160)}[who]
        out.append(Draw(P[f"arm_{who}"], bm @ T(*sh) @ Rot(arm_rot)))
    heads = P[f"{who}_heads"]
    out.append(Draw(heads.get(expr, heads["neutral"]), hm))
    if hold:
        key, dx, dy, deg, k = hold
        part = P[key[0]][key[1]] if isinstance(key, tuple) else P[key]
        out.append(Draw(part, bm @ T(dx, dy) @ Rot(deg) @ S(k)))
    return out


def zen_set(P, t, blurred=False):
    return [Draw(P["zen_b"] if blurred else P["zen"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 420), depth=0.62, alpha=0.2 + 0.04 * math.sin(t * 2.3)),
            Draw(P["rug"], T(0, 1380), depth=0.85)]


def court_set(P, t, blurred=False, open_=0.0):
    items = [Draw(P["court_b"] if blurred else P["court"], T(0, 0), depth=0.6),
             Draw(P["pool_light"], T(540, 700), depth=0.62, alpha=0.18 + 0.03 * math.sin(t * 2.0))]
    if open_ > 0:
        items.append(Draw(P["door_open"], T(540, 560) @ S(1.0, 0.7 + 0.3 * open_), depth=0.64, alpha=min(1.0, open_ * 1.6)))
        items.append(Draw(P["pool_glow"], T(540, 900), depth=0.66, alpha=0.5 * open_))
    items.append(Draw(P["steps"], T(0, 1380), depth=0.85))
    return items


def rail_set(P, t, blurred=False):
    off = (t * 260) % 300
    return [Draw(P["sky"], T(0, 0), depth=0.3),
            Draw(P["rail_b"] if blurred else P["rail"], T(-((t * 30) % 100), 380), depth=0.45),
            Draw(P["poles"], T(-off - 100, 1350), depth=0.6), Draw(P["poles"], T(500 - off, 1350), depth=0.6)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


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
    def s_hook(t, k):                                # frame 0: she sits behind the carved screen with a deed; two barristers stand outside, backs to her
        return zen_set(P, t) + figure(P, "w", t, "neutral", at=(540, 1080), sc=0.72, tilt=2, arm_rot=None,
                                       hold=("deed", 0, 560, -6, 0.5)) + [
            Draw(P["jali"], T(540, 940) @ S(0.82), depth=1.0)] + figure(
            P, "l", t, "neutral", at=(130, 1320), sc=0.55, blinkable=False, tilt=-3) + figure(
            P, "l", t, "neutral", at=(950, 1330), sc=0.55, flip=True, blinkable=False, tilt=3)

    def s_deed(t, k):
        return zen_set(P, t, blurred=True) + [Draw(P["deed"], T(540, 1060 - 30 * k) @ Rot(-4 + 3 * math.sin(t * 2.2)) @ S(1.18 + 0.1 * k), depth=1.0),
                                               Draw(P["jali"], T(540, 940) @ S(1.3), depth=1.05, alpha=0.55)]

    def s_woman_close(t, k):
        expr = "shock" if 0.55 < k < 0.8 else "neutral"
        return zen_set(P, t, blurred=True) + figure(P, "w", t, expr, at=(540, 860), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.04), blinkable=False) + [
            Draw(P["jali"], T(540, 720) @ S(1.5), depth=1.0, alpha=0.55)]

    def s_men(t, k):
        turn = ease(min(1, k * 2))
        return zen_set(P, t) + figure(P, "w", t, "neutral", at=(540, 1090), sc=0.7) + [Draw(P["jali"], T(540, 940) @ S(0.82), depth=1.0)] + figure(
            P, "l", t, "neutral", at=(250 - 40 * (1 - turn), 1340), sc=0.6, blinkable=False, tilt=-3) + figure(
            P, "l", t, "neutral", at=(840 + 40 * (1 - turn), 1330), sc=0.58, flip=True, blinkable=False, tilt=3)

    def s_court_row(t, k):
        items = court_set(P, t)
        for i, x in enumerate((130, 330, 540, 750, 950)):
            d = spring(max(0, k * 3 - i * 0.28))
            items += figure(P, "l", t, "neutral", at=(x, 1330 + (1 - d) * 400), sc=0.5 + 0.03 * (i % 2), blinkable=False, tilt=2 * math.sin(i + t))
        return items

    def s_sora_close(t, k):
        return court_set(P, t, blurred=True) + figure(P, "s", t, "talk" if talking(3, 3) else "neutral", at=(540, 840), tilt=-2 + 3 * k,
                                                        pop=pulse(k * 2, 0.04))

    def s_book(t, k):
        up = spring(k * 2.2)
        return court_set(P, t, blurred=True) + [Draw(P["book"], T(540, 1250 - 270 * up) @ Rot(-4 + 4 * math.sin(t * 2.0)) @ S(1.0 + 0.12 * k), depth=1.0)]

    def s_judge_no(t, k):
        return court_set(P, t, blurred=True) + figure(P, "m", t, "talk" if talking(t, 3) else ("smug" if k > 0.4 else "neutral"), at=(540, 860),
                                                        tilt=3 * math.sin(k * 6), pop=pulse(k * 2, 0.04), blinkable=False)

    def s_train(t, k):
        return rail_set(P, t) + figure(P, "s", t, "neutral" if k < 0.5 else "smug", at=(540, 1010), sc=0.78, tilt=1.5 * math.sin(t * 5)) + [
            Draw(P["carriage"], T(540 + 2 * math.sin(t * 9), 500 + 3 * math.sin(t * 13)), depth=1.0),
            Draw(P["satchel"], T(330, 1200) @ S(0.8), depth=1.02)]

    def s_purse(t, k):
        slide = ease(min(1, max(0, k - 0.25) * 2))
        items = zen_set(P, t, blurred=True) + [Draw(P["purse"], T(540 + 700 * slide, 1100) @ Rot(8 * slide) @ S(1.25), depth=1.0)]
        for i in range(3):                                                       # coins roll off the other way
            d = ease(min(1, max(0, k - 0.3 - i * 0.08) * 1.8))
            items.append(Draw(P["coin"], T(540 + 700 * d + i * 70, 1280 + 40 * math.sin(d * 3)) @ Rot(360 * d) @ S(0.9), depth=1.02))
        return items

    def s_petition(t, k):
        return court_set(P, t, blurred=True) + figure(P, "s", t, "talk" if talking(t, 6) else "smug", at=(480, 880), arm_rot=-60,
                                                      hold=("petition", 420, -250, 4, 0.55), tilt=1 - 2 * k)

    def s_judge_read(t, k):
        return court_set(P, t, blurred=True) + figure(P, "m", t, "shock" if k < 0.5 else "smug", at=(540, 860), tilt=-3 + 5 * k,
                                                       pop=pulse(max(0, k - 0.1) * 2.2, 0.06), blinkable=False)

    def s_appoint(t, k):
        d = spring(k * 2.4)
        return court_set(P, t, blurred=True) + [Draw(P["appoint"], T(540, 1250 - 270 * d) @ Rot(-3 + 3 * math.sin(t * 2)) @ S(1.3 + 0.1 * k), depth=1.0)]

    def s_sora_joy(t, k):
        return court_set(P, t, blurred=True) + figure(P, "s", t, "joy", at=(540, 840), blinkable=False, pop=pulse(k * 2.2, 0.06), tilt=-3 + 6 * k)

    def s_crowd(t, k):
        items = stage_set(P, t)
        n = 0
        for row in range(5):
            for col in range(7):
                i = row * 7 + col
                d = spring(max(0, k * 2.6 - i * 0.045))
                if d <= 0:
                    continue
                x = 150 + col * 130 + (65 if row % 2 else 0)
                y = 760 + row * 150
                items.append(Draw(P["crowd"][(row + col) % 4], T(x, y + (1 - min(1, d)) * 120) @ S(0.7 + 0.05 * row), depth=1.0, alpha=min(1.0, d * 1.5)))
                n += 1
        items += figure(P, "s", t, "smug", at=(540, 1260), sc=0.55, tilt=2)
        return items

    def s_woman_joy(t, k):
        return zen_set(P, t, blurred=True) + figure(P, "w", t, "joy", at=(540, 860), blinkable=False, pop=pulse(k * 2, 0.06), tilt=-3 + 6 * k) + [
            Draw(P["jali"], T(1050 + 300 * ease(min(1, k * 2)), 720) @ S(1.5), depth=1.0, alpha=0.55)]

    def s_statute(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t, "pool_glow") + [Draw(P["statute"], T(540, 1250 - 290 * d) @ Rot(-3 + 3 * math.sin(t * 1.9)) @ S(1.25 + 0.1 * k), depth=1.0)]

    def s_chain(t, k):
        snap = k > 0.45
        drop = max(0.0, (k - 0.45) * 2.2)
        return court_set(P, t) + [Draw(P["chain_b"] if snap else P["chain"], T(540, 760 + 220 * drop * drop) @ S(0.95) @ Rot(8 * drop * (1 if snap else 0)),
                                       depth=1.0, alpha=max(0.0, 1 - max(0, drop - 0.8) * 5))] + figure(
            P, "m", t, "shock" if snap else "neutral", at=(930, 1360), sc=0.46, flip=True, blinkable=False, pop=pulse(max(0, k - 0.45) * 2, 0.05))

    def s_door_open(t, k):
        o = spring(k * 2.0)
        return court_set(P, t, open_=min(1.0, o)) + figure(P, "s", t, "smug" if k > 0.4 else "neutral", at=(540, 1270), sc=0.55, tilt=2) + figure(
            P, "l", t, "neutral", at=(150, 1310), sc=0.5, blinkable=False, tilt=-3) + figure(
            P, "l", t, "neutral", at=(940, 1320), sc=0.5, flip=True, blinkable=False, tilt=3)

    def s_files(t, k):
        d = spring(k * 2.2)
        return stage_set(P, t) + [Draw(P["files"], T(540, 1280 + 400 * (1 - d)) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(1.1 + 0.1 * k), depth=1.0)]

    def s_sora_proud(t, k):
        return stage_set(P, t) + figure(P, "s", t, "smug", at=(540, 840), tilt=2 - 3 * k, pop=pulse(k * 2.5, 0.04)) + [Draw(P["plinth"], T(540, 1270))]

    def s_sora_stage(t, k):
        return stage_set(P, t) + figure(P, "s", t, "talk" if talking(t, 11) and k < 0.95 else "smug", at=(540, 840), tilt=2) + [Draw(P["plinth"], T(540, 1270))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    close = (540, 500, 1.6, -1.0)
    wide = (540, 1000, 1.0, 0)
    return [
        (0.0, 2.0, s_hook, (540, 1000, 0.95, 0), (540, 980, 1.04, 0), "zen"),
        (2.0, L[1][0], s_deed, (540, 960, 1.0, -1), (540, 950, 1.1, 1), "zen"),
        (L[1][0], 6.5, s_woman_close, (540, 560, 1.3, 1), (540, 540, 1.55, -1), "zen"),
        (6.5, L[2][0], s_men, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "zen"),
        (L[2][0], L[3][0], s_court_row, (540, 1060, 0.98, 0), (540, 1040, 1.1, 0), "court"),
        (L[3][0], 15.42, s_sora_close, close, (540, 500, 1.8, 1), "court"),
        (15.42, 17.0, s_book, (540, 960, 1.0, 0), (540, 940, 1.14, 0), "court"),
        (17.0, L[4][0], s_judge_no, (540, 540, 1.4, -1), (540, 520, 1.65, 1), "court"),
        (L[4][0], L[5][0], s_train, (540, 800, 1.1, 0), (540, 790, 1.3, 0.8), "rail"),
        (L[5][0], L[6][0], s_purse, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "zen"),
        (L[6][0], 26.4, s_petition, (540, 640, 1.3, -1), (540, 620, 1.5, 1), "court"),
        (26.4, L[7][0], s_judge_read, (540, 540, 1.4, 1), (540, 520, 1.7, -1), "court"),
        (L[7][0], 30.2, s_appoint, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "court"),
        (30.2, L[8][0], s_sora_joy, close, (540, 500, 1.85, -1), "court"),
        (L[8][0], 34.0, s_crowd, (540, 1000, 0.98, 0), (540, 960, 1.1, 0), "stage"),
        (34.0, L[9][0], s_woman_joy, (540, 520, 1.3, 1), (540, 500, 1.55, -1), "zen"),
        (L[9][0], 38.0, s_statute, (540, 960, 1.0, 0), (540, 940, 1.12, 0), "stage"),
        (38.0, 40.18, s_chain, (540, 900, 1.0, 0), (540, 920, 1.12, 0), "court"),
        (40.18, L[10][0], s_door_open, (540, 1020, 1.0, 0), (540, 960, 1.15, 0), "court"),
        (L[10][0], 44.2, s_files, (540, 1000, 1.0, 0), (540, 980, 1.14, 0), "stage"),
        (44.2, L[11][0], s_sora_proud, close, (540, 500, 1.8, 1), "stage"),
        (L[11][0], 49.2, s_sora_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (49.2, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


# ══ captions from the voice: 1-3 word chunks, key words light up ═══════════════════════════════

KEY = {"estate", "purdahnashin", "lawyer", "man", "oxford", "plead", "advice", "nothing", "post", "1904", "adviser", "six", "hundred",
       "1923", "bar", "title", "first", "free"}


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
