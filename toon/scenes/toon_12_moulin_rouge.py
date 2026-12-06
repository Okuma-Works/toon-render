"""toon-12-moulin-rouge: "The windmill that sold a dance hall" (~54 s, Okuma brand, voiced).

Story, titles, caption: reels/toon-12-moulin-rouge/story.md. Sources: sources/toon-12-moulin-rouge.md.
Voice: reels/toon-12-moulin-rouge/vo.mp3 + vo.words.json (tools/vo_lines.py). Every shot and caption hangs on word times.
New cast (Oller, Zidler, a Montmartre passer-by), new sets (the lit dance hall with its windmill, a street of dark halls,
the ballroom, the stage). Light colour of this story: coral (the windmill).

Usage (from toon-render/toon):  python -P scenes/toon_12_moulin_rouge.py [stills|video]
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

REEL = Path(__file__).resolve().parents[2] / "reels" / "toon-12-moulin-rouge"
VO = json.loads((REEL / "vo.words.json").read_text(encoding="utf-8"))
INK, FINE = brand.INK, brand.FINE
kit.set_ink(INK, FINE)

# ── locked palette: Okuma core + ONE light colour (coral) + one warm skin ──
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#e6a186"), hexrgb("#94607c"), hexrgb("#f1b89f")
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["coral"]
LIGHT_D = hexrgb("#a83a56")
GLOW = hexrgb("#ffd27a")
SKY = hexrgb("#0e1226")
LILAC = hexrgb("#dcd8ee")
WALL, WALL_D = hexrgb("#1a1e30"), hexrgb("#10131f")
COAT, COAT_D = hexrgb("#1c2352"), hexrgb("#121738")
WOOD, WOOD_D = hexrgb("#2a2433"), hexrgb("#1a1622")
HAIR = hexrgb("#b9bcc7")
BEARD = hexrgb("#d9dbe6")
BROWN = hexrgb("#4a3a52")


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






# ══ CAST ═════════════════════════════════════════════════════════════════════════════════════

def _face(w, top=-660, chin=4):
    """Head outline scaled sideways by w (1 = narrow bony, 1.3 = round and heavy)."""
    base = [(-98, -660), (-135, -570), (-142, -440), (-136, -320), (-126, -200), (-104, -100), (-62, -34), (0, chin),
            (62, -34), (104, -100), (126, -200), (140, -320), (146, -440), (136, -570), (98, -660), (0, -700)]
    return [(x * w, y if y > -700 else top - 40) for x, y in base]


def oller_head(expr, seed=611):
    """Joseph Oller, caricature (historical, d. 1922): round heavy face, enormous mutton-chop whiskers, tall top hat."""
    p = Part(700, 1100, 350, 980, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.7, "shock": 1.1}.get(expr, 0.0)
    face = _face(1.22, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 176, -400, 26, 52, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(60, -720), (300, -720), (300, 80), (-20, 80), (50, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-140, -560), (-80, -600), (-66, -520), (-120, -470)], SKIN_L, clip="face", jitter=0.8)
    p.ink([(-120, -120), (-86, -50)], w=3, color=FINE, alpha=190)
    p.ink([(120, -120), (86, -50)], w=3, color=FINE, alpha=190)
    features(p, seed, expr, eye=(66, -430), nose="short", mouth_y=-150, mw=46, jaw=jaw)
    # mutton chops: big grey whiskers from the ears down both cheeks, dash rows for fur
    p.reseed(seed + 40)
    for sx in (-1, 1):
        chop = [(sx * 150, -470), (sx * 190, -400), (sx * 196, -230), (sx * 150, -120), (sx * 110, -150), (sx * 130, -260), (sx * 124, -420)]
        p.shape(chop, BEARD if sx < 0 else HAIR, w=4)
        p.dash_row([(sx * 170, -420), (sx * 176, -220), (sx * 140, -140)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.fill([(-80, -200), (0, -214), (80, -200), (96, -176), (0, -186), (-96, -176)], BEARD, jitter=1.0)      # moustache
    p.ink([(-80, -198), (0, -212), (80, -198)], w=3.2, color=INK)
    p.outline(face, w=5, gaps=3)
    # tall top hat in the light colour band
    p.reseed(seed + 50)
    p.shape(ellipse(0, -640, 230, 40, 24), COAT_D, w=5)
    p.shape([(-130, -650), (-120, -900), (120, -900), (130, -650)], COAT, w=5)
    p.fill([(40, -910), (140, -910), (136, -650), (30, -660)], COAT_D, jitter=0.7, alpha=200)
    p.shape([(-132, -690), (132, -690), (128, -740), (-124, -740)], LIGHT, w=4)
    p.sparkle(-70, -716, 14)
    return p.done()


def oller_body(seed=631):
    """Wide frock coat, brocade waistcoat with a gold watch chain, floppy cravat. Pivot = chin."""
    p = Part(860, 940, 430, 90, seed=seed, pivot=(0, 0))
    p.shape([(-52, -30), (52, -30), (60, 50), (-60, 50)], SKIN_D, w=4)
    coat = [(-50, 20), (-210, 70), (-300, 170), (-330, 840), (330, 840), (300, 170), (210, 70), (50, 20)]
    p.mask("coat", coat)
    p.fill(coat, COAT, jitter=0)
    p.fill([(70, 0), (370, 0), (370, 860), (20, 860), (110, 300)], COAT_D, clip="coat", jitter=1.0)
    p.dots([(-290, 120), (290, 120), (290, 800), (-290, 800)], n=34, r=(1.5, 3), color=BLUE, alpha=150)
    p.outline(coat, w=5.5, gaps=3)
    vest = [(-90, 50), (90, 50), (136, 820), (-136, 820)]
    p.mask("vest", vest)
    p.fill(vest, PALE, jitter=0)
    p.fill([(20, 40), (150, 40), (150, 830), (10, 830)], PALE_D, clip="vest", jitter=0.8)
    for k in range(18):                                                      # brocade: little diamonds
        x, y = -100 + (k % 3) * 66, 120 + (k // 3) * 110
        p.shape([(x, y - 18), (x + 14, y), (x, y + 18), (x - 14, y)], LIGHT if k % 2 else BLUE, w=2.4)
    p.outline(vest, w=4, gaps=2)
    for sx in (-1, 1):
        p.shape([(sx * 46, 30), (sx * 170, 60), (sx * 130, 340), (sx * 44, 190)], COAT if sx < 0 else COAT_D, w=4.5)
    p.shape([(-60, 16), (60, 16), (80, 90), (0, 120), (-80, 90)], LIGHT, w=3.8)                   # cravat
    p.ink([(-60, 380), (0, 450), (60, 380)], w=3.4, color=GLOW, alpha=240)                         # watch chain
    p.shape(ellipse(60, 382, 14, 14, 10), GLOW, w=3)
    p.sparkle(56, 376, 10)
    return p.done()


def zidler_head(expr, seed=711):
    """Charles Zidler, caricature (historical, d. 1897): very long narrow face, long pointed beard, pince-nez, bowler."""
    p = Part(620, 1000, 310, 880, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.8, "shock": 1.0}.get(expr, 0.0)
    face = [(x * 0.84, y * 1.04 if y < 0 else y) for x, y in _face(1.0, chin=4 + jaw * 30)]
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 122, -420, 22, 48, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(40, -720), (260, -720), (260, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-110, -560), (-60, -600), (-48, -520), (-92, -470)], SKIN_L, clip="face", jitter=0.8)
    p.ink([(-86, -140), (-60, -70)], w=3, color=FINE, alpha=190)
    features(p, seed, expr, eye=(50, -440), nose="long", mouth_y=-160, mw=34, jaw=jaw, brow_w=8)
    # pince-nez: two rings and a bridge
    p.reseed(seed + 35)
    for sx in (-1, 1):
        p.ink(ellipse(sx * 50, -440, 38, 30, 18) + [ellipse(sx * 50, -440, 38, 30, 18)[0]], w=3.2, color=INK)
    p.ink([(-14, -446), (14, -446)], w=3.2, color=INK)
    p.sparkle(-70, -456, 12)
    # waxed moustache and a long pointed beard
    p.reseed(seed + 40)
    for sx in (-1, 1):
        p.fill([(0, -204), (sx * 40, -212), (sx * 80, -196), (sx * 98, -222), (sx * 90, -184), (sx * 54, -176), (0, -184)], INK, jitter=1.0)
    beard = [(-70, -90), (0, -60), (70, -90), (60, 40 + jaw * 30), (0, 190 + jaw * 30), (-60, 40 + jaw * 30)]
    p.shape(beard, hexrgb("#6a6f86"), w=4.5)
    p.dash_row([(-40, -70), (-30, 60), (0, 170)], spacing=10, length=10, w=2, color=INK, angle=1.5)
    p.dash_row([(40, -70), (30, 60), (0, 170)], spacing=10, length=10, w=2, color=INK, angle=1.5)
    p.outline(face, w=5, gaps=3)
    # bowler hat
    p.reseed(seed + 50)
    p.shape([(-132, -600), (-120, -740), (-60, -810), (0, -826), (60, -810), (120, -740), (132, -600)], COAT_D, w=5)
    p.fill([(40, -830), (140, -830), (136, -600), (30, -620)], BLUE_D, jitter=0.7, alpha=180)
    p.shape(ellipse(0, -604, 186, 28, 22), COAT, w=5)
    p.shape([(-130, -640), (130, -640), (128, -686), (-126, -686)], LIGHT, w=4)
    p.sparkle(-70, -664, 12)
    return p.done()


def zidler_body(seed=731):
    """Slim black dress coat, high white collar, a pinstripe waistcoat and a light-colour bow tie. Pivot = chin."""
    p = Part(700, 900, 350, 80, seed=seed, pivot=(0, 0))
    p.shape([(-40, -30), (40, -30), (46, 40), (-46, 40)], SKIN_D, w=4)
    top = [(-42, 14), (-170, 70), (-240, 190), (-250, 820), (250, 820), (240, 190), (170, 70), (42, 14)]
    p.mask("top", top)
    p.fill(top, BROWN, jitter=0)
    p.fill([(50, -10), (300, -10), (300, 840), (20, 840), (90, 300)], hexrgb("#2d2438"), clip="top", jitter=1.0)
    for x in range(-220, 240, 30):                                          # pinstripes
        p.ink([(x, 130), (x + 4, 800)], w=1.8, color=BLUE_L, alpha=170, taper=(0.05, 0.05))
    p.outline(top, w=5.2, gaps=3)
    p.shape([(-60, 10), (60, 10), (70, 60), (-70, 60)], PALE, w=3.5)                                   # high collar
    p.shape([(-12, 40), (-70, 10), (-70, 80)], LIGHT, w=3.5)                                            # bow tie
    p.shape([(12, 40), (70, 10), (70, 80)], LIGHT, w=3.5)
    p.shape(ellipse(0, 42, 12, 12, 8), LIGHT_D, w=3)
    p.ink([(0, 70), (0, 800)], w=4)
    for y in (200, 300, 400):
        p.shape(ellipse(0, y, 9, 9, 8), GLOW, w=2.6)
    p.sparkle(-4, 196, 9)
    return p.done()


def passer_head(expr, seed=811):
    """A Montmartre night-walker: bulbous nose, big white beard, flat cap, wool scarf. Pivot = chin."""
    p = Part(640, 880, 320, 760, seed=seed, pivot=(0, -30))
    jaw = {"talk": 0.6, "joy": 0.5, "shock": 1.0}.get(expr, 0.0)
    face = _face(1.1, chin=4 + jaw * 30)
    for sx in (-1, 1):
        p.reseed(seed + sx)
        p.shape(ellipse(sx * 158, -380, 24, 44, 14), SKIN if sx < 0 else SKIN_D, w=4)
    p.reseed(seed + 3)
    p.mask("face", face)
    p.fill(face, SKIN, jitter=0)
    p.fill([(50, -720), (280, -720), (280, 80), (-20, 80), (40, -300)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-130, -520), (-70, -560), (-56, -480), (-110, -430)], SKIN_L, clip="face", jitter=0.8)
    features(p, seed, expr, eye=(60, -420), nose="short", mouth_y=-132, mw=38, jaw=jaw)
    p.fill(ellipse(8, -238, 34, 30, 14), hexrgb("#e08a8a"), jitter=0.4, alpha=210)                   # bulbous nose tip, drawn over
    p.ink(ellipse(8, -238, 34, 30, 14)[2:12], w=3, color=FINE, alpha=190)
    p.ticks(ellipse(110, -250, 40, 36, 12), n=8, length=(3, 6), w=1.6, color=FINE, alpha=140)
    # big white beard around the mouth
    p.reseed(seed + 40)
    beard = [(-150, -250), (-120, -120), (-70, 10 + jaw * 30), (0, 80 + jaw * 40), (70, 10 + jaw * 30), (120, -120), (150, -250),
             (90, -200), (0, -180), (-90, -200)]
    if expr in ("talk", "shock", "joy"):
        p.shape(beard, BEARD, w=4.5)
        p.shape([(-60, -170), (0, -186), (60, -170), (0, -150)], BEARD, w=3.5)
    else:
        p.shape(beard + [(-120, -190)], BEARD, w=4.5)
        p.ink([(-40, -140), (0, -134), (40, -142)], w=4.5)
    p.dash_row([(-100, -200), (-60, -60), (0, 40)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.dash_row([(100, -200), (60, -60), (0, 40)], spacing=9, length=10, w=2, color=INK, angle=1.5)
    p.outline(face, w=5, gaps=3)
    # flat cap
    p.reseed(seed + 50)
    cap = [(-176, -520), (-150, -640), (-60, -700), (60, -700), (150, -640), (196, -560), (176, -500), (-120, -510)]
    p.shape(cap, WOOD, w=5)
    p.fill([(50, -720), (210, -720), (200, -500), (30, -520)], WOOD_D, jitter=0.7, alpha=200)
    p.shape([(-130, -520), (130, -520), (210, -490), (150, -470), (-110, -490)], WOOD_D, w=4.5)       # peak
    p.dash_row([(-130, -600), (0, -660), (130, -610)], spacing=12, length=9, w=2, color=BLUE_L, angle=1.2)
    return p.done()


def passer_body(seed=831):
    p = Part(780, 900, 390, 80, seed=seed, pivot=(0, 0))
    p.shape([(-46, -30), (46, -30), (54, 40), (-54, 40)], SKIN_D, w=4)
    jacket = [(-50, 20), (-200, 74), (-300, 190), (-312, 820), (312, 820), (300, 190), (200, 74), (50, 20)]
    p.mask("j", jacket)
    p.fill(jacket, hexrgb("#3b3f5c"), jitter=0)
    p.fill([(60, 0), (350, 0), (350, 840), (20, 840), (90, 300)], hexrgb("#262a42"), clip="j", jitter=1.0)
    for gx in range(-280, 300, 56):                                          # tweed check
        p.ink([(gx, 140), (gx + 6, 800)], w=2, color=BLUE_L, alpha=140, taper=(0.05, 0.05))
    for gy in range(180, 800, 64):
        p.ink([(-290, gy), (290, gy + 2)], w=2, color=BLUE_L, alpha=140, taper=(0.05, 0.05))
    p.outline(jacket, w=5.4, gaps=3)
    p.shape(tube([(-150, 60), (0, 120), (150, 60)], [64, 78, 64]), LIGHT, w=4)                       # scarf in the light colour
    p.shape(tube([(-60, 100), (-50, 240), (-70, 360)], [50, 46, 34]), LIGHT, w=4)
    p.dash_row([(-150, 70), (0, 130), (150, 70)], spacing=12, length=8, w=2, color=INK, angle=1.5)
    for y in (420, 540, 660):
        p.shape(ellipse(0, y, 14, 14, 8), WOOD_D, w=3)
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

def R(pts, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def sky_layer(seed=901):
    p = Part(1500, 1500, 200, 100, seed=seed)
    p.fill([(-200, -100), (1300, -100), (1300, 1400), (-200, 1400)], SKY, jitter=0, smooth=False)
    for i in range(70):
        x, y = -190 + p.rng.random() * 1480, -90 + p.rng.random() * 900
        p.fill(ellipse(x, y, 2.2, 2.2, 6), PALE, jitter=0, alpha=170)
    p.shape(ellipse(180, 330, 64, 64, 26), PALE, w=3)                                                # moon
    p.fill(ellipse(204, 318, 56, 56, 26), SKY, jitter=0, alpha=120)
    return p.done()


def hill_back(seed=911):
    """Montmartre rooftops: stepped, dark, a few lit windows, chimney pots."""
    p = Part(2100, 900, 500, 500, seed=seed)
    x = -500
    while x < 1600:
        w = 150 + p.rng.random() * 150
        h = 200 + p.rng.random() * 240
        top = 400 - h
        b = [(x, 400), (x, top + 40), (x + w / 2, top), (x + w, top + 40), (x + w, 400)]                 # mansard-style roofs
        p.shape(b, WALL if int(x) % 2 else WALL_D, w=4)
        for wx in range(int(x + 24), int(x + w - 40), 52):
            for wy in range(int(top + 70), 360, 68):
                lit = p.rng.random() < 0.22
                p.fill([(wx, wy), (wx + 26, wy), (wx + 26, wy + 38), (wx, wy + 38)], GLOW if lit else BLUE_D, jitter=0.3,
                       alpha=220 if lit else 150)
        p.shape([(x + w * 0.25, top + 20), (x + w * 0.25, top - 30), (x + w * 0.25 + 22, top - 30), (x + w * 0.25 + 22, top + 20)], WALL_D, w=3)
        x += w + 8
    return p.done()


def bulb_row(p, x0, x1, y, n, sag=0.0, r=12):
    """A string of electric bulbs, glowing warm."""
    pts = []
    for i in range(n):
        u = i / max(n - 1, 1)
        x, yy = x0 + (x1 - x0) * u, y + sag * math.sin(u * math.pi)
        pts.append((x, yy))
    p.ink([(a, b - r) for a, b in pts], w=2.6, color=FINE, alpha=200)
    for x, yy in pts:
        p.fill(ellipse(x, yy, r * 2.4, r * 2.4, 12), GLOW, jitter=0, alpha=60)
        p.shape(ellipse(x, yy, r, r, 10), GLOW, w=2.2)
        p.sparkle(x - r * 0.3, yy - r * 0.3, 6)


def hall_front(seed=921):
    """The Moulin Rouge: low wide hall, arched doorway glowing, sign band, strings of electric bulbs on every edge."""
    p = Part(2100, 1500, 500, 300, seed=seed)
    wall = [(-300, 100), (1380, 100), (1380, 1180), (-300, 1180)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(700, 80), (1400, 80), (1400, 1200), (400, 1200)], WALL_D, clip="wall", jitter=1.0)
    p.shape([(-340, 20), (1420, 20), (1420, 130), (-340, 130)], COAT, w=5)                            # roof band
    p.fill([(-300, 70), (1380, 70), (1380, 110), (-300, 110)], LIGHT, jitter=0.3, alpha=230)           # sign band in the light colour
    p.dash_row([(-300, 90), (1380, 90)], spacing=26, length=14, w=3, color=PALE, angle=1.5)
    bulb_row(p, -300, 1380, 150, 22, r=11)
    for k, cx in enumerate((-60, 1140)):                                                              # side windows, warm and tall
        p.reseed(seed + k)
        p.shape([(cx - 120, 300), (cx + 120, 300), (cx + 120, 980), (cx - 120, 980)], BLUE_D, w=5)
        p.fill([(cx - 106, 314), (cx + 106, 314), (cx + 106, 966), (cx - 106, 966)], GLOW, jitter=0.3, alpha=150)
        p.fill([(cx - 106, 314), (cx - 20, 314), (cx + 70, 966), (cx - 106, 966)], PALE, jitter=0.3, alpha=70)
        p.ink([(cx, 306), (cx, 974)], w=6)
        p.ink([(cx - 112, 640), (cx + 112, 640)], w=6)
        for dx in (-70, 0, 70):                                                                        # dancing silhouettes
            p.fill(ellipse(cx + dx, 760, 22, 56, 12), COAT_D, jitter=0.3, alpha=230)
            p.fill(ellipse(cx + dx, 690, 17, 17, 10), COAT_D, jitter=0.2, alpha=230)
        p.sparkle(cx - 70, 360, 18)
    arch = [(280, 1050), (280, 460), (330, 340), (540, 290), (750, 340), (800, 460), (800, 1050)]       # the doorway arch
    p.shape(arch, COAT_D, w=6)
    p.fill([(310, 1050), (310, 470), (540, 330), (770, 470), (770, 1050)], GLOW, jitter=0.4, alpha=210)
    p.fill([(310, 1050), (310, 470), (420, 400), (470, 1050)], PALE, jitter=0.4, alpha=90)
    for dx in (360, 540, 720):
        p.ink([(dx, 360 + abs(dx - 540) * 0.3), (dx, 1050)], w=4, color=COAT_D, alpha=210)
    bulb_row(p, 280, 800, 330, 9, sag=-60, r=11)
    p.ink([(-290, 1150), (1370, 1150)], w=5)
    p.sparkle(540, 400, 26)
    for cx in (200, 880):                                                                              # pilasters
        p.shape([(cx - 30, 150), (cx + 30, 150), (cx + 26, 1100), (cx - 26, 1100)], PALE_D, w=4.5)
        p.fill([(cx + 4, 150), (cx + 32, 150), (cx + 28, 1100), (cx + 2, 1100)], WALL, jitter=0.4, alpha=170)
    return p.done()


def dark_halls(seed=931):
    """Other dance halls: plain flat fronts, dim windows, shut doors, one bare lamp. Nothing to look at."""
    p = Part(2100, 1500, 500, 300, seed=seed)
    x = -300
    for k in range(3):
        w = 560
        col = (WALL, WALL_D, WALL)[k]
        p.reseed(seed + k)
        p.shape([(x, 160), (x + w, 160), (x + w, 1180), (x, 1180)], col, w=5)
        p.shape([(x - 14, 140), (x + w + 14, 140), (x + w + 14, 180), (x - 14, 180)], BLUE_D, w=4)
        for wx in (x + 70, x + w - 190):
            p.shape([(wx, 300), (wx + 120, 300), (wx + 120, 560), (wx, 560)], BLUE_D, w=4)
            p.fill([(wx + 10, 310), (wx + 110, 310), (wx + 110, 550), (wx + 10, 550)], BLUE, jitter=0.3, alpha=60)
            p.ink([(wx + 60, 300), (wx + 60, 560)], w=4)
        p.shape([(x + w / 2 - 70, 640), (x + w / 2 + 70, 640), (x + w / 2 + 70, 1180), (x + w / 2 - 70, 1180)], COAT_D, w=5)
        p.shape(ellipse(x + w / 2 + 44, 920, 8, 8, 8), PALE_D, w=2.6)
        p.ticks([(x + 20, 640), (x + w - 20, 640), (x + w - 20, 1150), (x + 20, 1150)], n=26, length=(8, 16), w=1.8, color=FINE, alpha=140)
        p.shape([(x + w / 2 - 12, 580), (x + w / 2 + 12, 580), (x + w / 2 + 12, 606), (x + w / 2 - 12, 606)], PALE_D, w=2.6)   # bare lamp
        x += w + 40
    p.ink([(-290, 1180), (1800, 1180)], w=5)
    return p.done()


def pavement(seed=941):
    p = Part(2100, 600, 500, 40, seed=seed)
    p.fill([(-500, -40), (1600, -40), (1600, 560), (-500, 560)], hexrgb("#12152a"), jitter=0, smooth=False)
    p.fill([(-500, -40), (1600, -40), (1600, 20), (-500, 20)], hexrgb("#2b3350"), jitter=0, smooth=False)
    p.ink([(-500, 20), (1600, 22)], w=5)
    for k in range(10):
        p.reseed(seed + k)
        y = 80 + k * 46
        for x in range(-480, 1560, 130):                                                                # cobbles
            p.shape(ellipse(x + (k % 2) * 60, y + 10, 52, 17, 12), hexrgb("#1a1f3a"), w=2.2, jitter=0.5)
    for x in (-250, 1050):                                                                               # gas lamps
        p.ink([(x, 20), (x, -480)], w=9)
        p.shape([(x - 30, -540), (x + 30, -540), (x + 24, -470), (x - 24, -470)], GLOW, w=4)
        p.sparkle(x - 8, -520, 14)
    return p.done()


def ball_back(seed=951):
    """Ballroom: pleated curtains, tall mirrors, round paper lanterns in the light colour."""
    p = Part(2100, 1700, 500, 120, seed=seed)
    wall = [(-500, -120), (1600, -120), (1600, 1580), (-500, 1580)]
    p.mask("wall", wall, jitter=0.3)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(760, -140), (1620, -140), (1620, 1600), (420, 1600)], WALL_D, clip="wall", jitter=1.0)
    for k, cx in enumerate((-80, 330, 750, 1160)):                                                     # tall mirrors, framed
        p.reseed(seed + k)
        p.shape([(cx - 130, 1000), (cx - 130, 420), (cx, 340), (cx + 130, 420), (cx + 130, 1000)], PALE_D, w=5)
        p.fill([(cx - 108, 1000), (cx - 108, 430), (cx, 366), (cx + 108, 430), (cx + 108, 1000)], BLUE_D, jitter=0.3)
        p.fill([(cx - 108, 1000), (cx - 108, 430), (cx - 30, 390), (cx + 40, 1000)], PALE, jitter=0.3, alpha=70)
        p.ink([(cx - 80, 520), (cx - 20, 900)], w=3, color=PALE, alpha=190)
        p.sparkle(cx - 60, 480, 16)
    for cx in (130, 540, 950):                                                                         # velvet curtains between
        for sx in (-1, 1):
            c = [(cx + sx * 12, -120), (cx + sx * 60, 400), (cx + sx * 36, 1040), (cx + sx * 66, 1060)]
            p.shape(tube(c, [60, 70, 80]), LIGHT_D if sx < 0 else LIGHT, w=4)
        for fx in (-30, 0, 30):
            p.ink([(cx + fx, -100), (cx + fx * 2, 1020)], w=2.2, color=FINE, alpha=180)
    p.ink([(-500, 1050), (1600, 1050)], w=5)
    for k, x in enumerate((-60, 240, 540, 840, 1140)):                                                  # paper lanterns on a string
        y = 120 + 40 * math.sin(k * 1.9)
        p.ink([(x, -120), (x, y - 50)], w=3)
        p.shape(ellipse(x, y, 50, 62, 16), LIGHT, w=4)
        p.fill(ellipse(x, y, 90, 100, 16), LIGHT, jitter=0, alpha=40)
        p.ink([(x - 40, y - 10), (x + 40, y - 10)], w=2.2, color=FINE, alpha=200)
        p.sparkle(x - 16, y - 24, 12)
    return p.done()


def ball_floor(seed=961):
    p = Part(2100, 800, 500, 20, seed=seed)
    p.fill([(-500, 0), (1600, 0), (1600, 760), (-500, 760)], hexrgb("#14172b"), jitter=0, smooth=False)
    p.ink([(-500, 4), (1600, 4)], w=5)
    for r in range(6):                                                                                  # herringbone parquet strips
        y0 = 20 + r * 62
        for c in range(-6, 14):
            x0 = c * 110 + (55 if r % 2 else 0)
            strip = [(x0, y0), (x0 + 100, y0 + 18), (x0 + 100, y0 + 60), (x0, y0 + 42)]
            if (c + r) % 2 == 0:
                p.fill(strip, hexrgb("#222849"), jitter=0.3, smooth=False)
            p.ink(strip + [strip[0]], w=2.0, color=FINE, alpha=130, taper=(0.1, 0.1))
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


# ══ PROPS ════════════════════════════════════════════════════════════════════════════════════

def lerp(a, b, t):
    return a + (b - a) * t


def mill_body(seed=1101):
    """The windmill's tower and cap in the light colour, with a little door and window. Hub at (0,0)."""
    p = Part(700, 900, 350, 200, seed=seed)
    tower = [(-120, 60), (120, 60), (190, 640), (-190, 640)]
    p.mask("t", tower, jitter=0.3)
    p.fill(tower, LIGHT, jitter=0, smooth=False)
    p.fill([(30, 40), (260, 40), (260, 660), (60, 660)], LIGHT_D, clip="t", jitter=0.8)
    p.ticks([(-170, 80), (170, 80), (180, 620), (-180, 620)], n=30, length=(8, 16), w=1.8, color=FINE, alpha=150)
    p.outline(tower, w=5.5, gaps=3)
    p.shape([(-130, 60), (0, -90), (130, 60)], LIGHT_D, w=5)                                           # conical cap
    p.shape([(-40, 460), (40, 460), (40, 640), (-40, 640)], COAT_D, w=4.5)                             # door
    p.shape([(-30, 220), (30, 220), (30, 300), (-30, 300)], GLOW, w=4)                                 # lit window
    p.sparkle(-12, 232, 14)
    p.shape(ellipse(0, 0, 34, 34, 14), PALE_D, w=5)                                                    # hub
    return p.done()


def mill_sails(seed=1111):
    """Four lattice sails; rotate the whole part about the hub (0,0)."""
    p = Part(1000, 1000, 500, 500, seed=seed, pivot=(0, 0))
    for a in range(4):
        ang = a * math.pi / 2 + 0.3
        frame = R([(30, -34), (400, -34), (400, 34), (30, 34)], ang)
        p.shape(frame, LIGHT, w=5)
        p.fill(R([(36, -26), (394, -26), (394, 26), (36, 26)], ang), LIGHT_D if a % 2 else LIGHT, jitter=0.3, alpha=210)
        for x in range(70, 400, 52):                                                                   # lattice cross-bars
            p.ink(R([(x, -34), (x, 34)], ang), w=3, color=FINE, alpha=230)
        p.ink(R([(30, 0), (400, 0)], ang), w=3, color=FINE, alpha=230)
        p.ticks(R([(60, -30), (390, -30), (390, 30), (60, 30)], ang), n=16, length=(6, 12), w=1.6, color=PALE, alpha=170)
        p.sparkle(*R([(330, -12)], ang)[0], 10)
    p.shape(ellipse(0, 0, 40, 40, 14), PALE_D, w=5)
    return p.done()


def bulb_prop(n_lit, seed=1121):
    """Prop insert: a row of big electric bulbs on a wire; the first n_lit are on."""
    p = Part(1100, 500, 550, 250, seed=seed)
    p.ink([(-500, -140), (-250, -100), (0, -90), (250, -100), (500, -140)], w=5)
    for k in range(7):
        x = -450 + k * 150
        y = -100 + 36 * math.sin(k / 6 * math.pi) * 1.0 + (-30 if k in (0, 6) else 0)
        on = k < n_lit
        p.shape([(x - 18, y), (x + 18, y), (x + 20, y + 50), (x - 20, y + 50)], PALE_D, w=4)
        if on:
            p.fill(ellipse(x, y + 120, 180, 180, 20), GLOW, jitter=0, alpha=50)
        p.shape(ellipse(x, y + 120, 54, 70, 16), GLOW if on else hexrgb("#2b3350"), w=4.5)
        if on:
            p.ink([(x - 18, y + 140), (x - 6, y + 100), (x + 6, y + 140), (x + 18, y + 100)], w=2.4, color=FINE, alpha=220)
            p.sparkle(x - 18, y + 100, 14)
    return p.done()


def paint_prop(seed=1131):
    """Prop insert: a bucket of paint in the light colour and a fat brush with a drip."""
    p = Part(900, 900, 450, 450, seed=seed)
    p.shape([(-200, 60), (200, 60), (170, 380), (-170, 380)], PALE_D, w=6)
    p.fill([(60, 50), (210, 50), (180, 390), (40, 390)], hexrgb("#6a7096"), jitter=0.6, alpha=200)
    p.shape(ellipse(0, 60, 200, 46, 24), LIGHT, w=6)                                                   # paint surface
    p.sparkle(-70, 52, 16)
    p.ink([(-200, 60), (-180, -110), (0, -170), (180, -110), (200, 60)], w=5)                           # handle
    p.shape(tube([(120, -40), (260, -250), (360, -420)], [40, 36, 26]), WOOD, w=5)                     # brush handle
    p.shape([(310, -430), (410, -420), (390, -330), (300, -340)], PALE_D, w=4)                         # ferrule
    p.shape([(300, -340), (390, -330), (370, -250), (320, -260)], LIGHT, w=4.5)                         # bristles with paint
    p.dash_row([(310, -330), (340, -258)], spacing=8, length=9, w=2, color=FINE, angle=1.5)
    p.shape(ellipse(334, -200, 12, 28, 10), LIGHT, w=3)                                                 # drip
    return p.done()


def door_close(seed=1401):
    """Prop insert: the big arched doors swinging open, warm light spilling out."""
    p = Part(1100, 1300, 550, 100, seed=seed)
    p.shape([(-480, 1180), (-480, 300), (-300, 60), (0, -40), (300, 60), (480, 300), (480, 1180)], COAT_D, w=7)
    p.fill([(-420, 1180), (-420, 320), (0, 40), (420, 320), (420, 1180)], GLOW, jitter=0.3, alpha=220)
    p.fill([(-420, 320), (-100, 100), (-150, 1180), (-420, 1180)], PALE, jitter=0.3, alpha=90)
    for sgn in (-1, 1):
        d = [(sgn * 420, 320), (sgn * 140, 200), (sgn * 140, 1100), (sgn * 420, 1180)]
        p.shape(d, hexrgb("#2b3350"), w=6)
        p.fill([(sgn * 380, 360), (sgn * 180, 270), (sgn * 180, 720), (sgn * 380, 760)], LIGHT, jitter=0.3, alpha=150)
        p.shape(ellipse(sgn * 170, 760, 14, 40, 10), GLOW, w=3.5)
    bulb_row(p, -440, 440, 300, 9, sag=-90, r=14)
    p.sparkle(-300, 520, 26)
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


def crowd(seed, n, scale=1.0):
    """Backs of heads and shoulders packed together: top hats, bowlers, flat caps, bonnets with ribbons."""
    p = Part(2300, 720, 100, 640, seed=seed)
    order = list(range(n))
    p.rng.shuffle(order)
    for idx in order:
        x = -20 + idx * (2160 / max(n - 1, 1)) + (p.rng.random() - 0.5) * 50
        yj = (p.rng.random() - 0.5) * 60
        s = scale * (0.9 + 0.2 * p.rng.random())
        p.reseed(seed * 7 + idx)
        coat = (COAT, COAT_D, WOOD, hexrgb("#2b3350"), BROWN, hexrgb("#3a3f55"))[idx % 6]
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
        kind = idx % 4
        if kind == 0:                                                         # top hat
            p.shape([(x - 44 * s, hy - 10 * s), (x + 44 * s, hy - 10 * s), (x + 40 * s, hy - 130 * s), (x - 40 * s, hy - 130 * s)], COAT_D, w=4.5)
            p.shape(ellipse(x, hy - 8 * s, 78 * s, 14 * s, 14), COAT, w=4)
            p.fill([(x - 42 * s, hy - 30 * s), (x + 42 * s, hy - 30 * s), (x + 42 * s, hy - 48 * s), (x - 42 * s, hy - 48 * s)], LIGHT, jitter=0.3)
        elif kind == 1:                                                       # bowler
            p.shape([(x - 56 * s, hy - 6 * s), (x - 50 * s, hy - 64 * s), (x, hy - 88 * s), (x + 50 * s, hy - 64 * s), (x + 56 * s, hy - 6 * s)], COAT, w=4.5)
            p.shape(ellipse(x, hy - 4 * s, 76 * s, 12 * s, 14), COAT_D, w=4)
        elif kind == 2:                                                       # flat cap
            p.shape([(x - 60 * s, hy - 10 * s), (x - 50 * s, hy - 56 * s), (x + 30 * s, hy - 62 * s), (x + 70 * s, hy - 10 * s)], WOOD, w=4.5)
            p.shape(ellipse(x + 20 * s, hy - 8 * s, 66 * s, 10 * s, 12), WOOD_D, w=3.5)
        else:                                                                 # bonnet with a ribbon and a feather
            p.shape(ellipse(x, hy - 22 * s, 110 * s, 28 * s, 18), BROWN, w=4.5)
            p.shape([(x - 54 * s, hy - 26 * s), (x - 40 * s, hy - 84 * s), (x + 40 * s, hy - 84 * s), (x + 54 * s, hy - 26 * s)], COAT_D, w=4.5)
            p.shape([(x - 54 * s, hy - 30 * s), (x + 54 * s, hy - 30 * s), (x + 52 * s, hy - 48 * s), (x - 52 * s, hy - 48 * s)], LIGHT, w=3)
            p.shape(tube([(x + 20 * s, hy - 80 * s), (x + 64 * s, hy - 140 * s), (x + 90 * s, hy - 176 * s)], [18, 30, 8]), PALE, w=3)
    return p.done()


def pool(light, r=(430, 520)):
    p = Part(1300, 1400, 650, 700, seed=7)
    p.fill(ellipse(0, 0, r[0], r[1], 40), light, jitter=0)
    return p.done().blurred(120)





# ══ BUILD ════════════════════════════════════════════════════════════════════════════════════

def build():
    print("drawing cast, sets and props ...")
    P = {
        "o_heads": {e: oller_head(e) for e in ("neutral", "blink", "talk", "smug", "shock")},
        "o_body": oller_body(),
        "z_heads": {e: zidler_head(e) for e in ("neutral", "blink", "talk", "smug", "shock")},
        "z_body": zidler_body(),
        "m_heads": {e: passer_head(e) for e in ("neutral", "blink", "talk", "shock", "joy")},
        "m_body": passer_body(),
        "sky": sky_layer(), "hill": hill_back(), "hall": hall_front(), "dark": dark_halls(), "pave": pavement(),
        "ball": ball_back(), "floor": ball_floor(), "stage": stage(), "plinth": plinth(),
        "pool_light": pool(LIGHT), "pool_glow": pool(GLOW), "pool_ultra": pool(BLUE),
        "mill": mill_body(), "sails": mill_sails(), "paint": paint_prop(), "door": door_close(),
        "bulbs": [bulb_prop(n) for n in range(8)],
        "crowd_f": crowd(21, 12, 1.15), "crowd_m": crowd(22, 16, 0.85), "crowd_b": crowd(23, 20, 0.62),
        "home": [homepage(n) for n in range(-1, 6)],
    }
    P["hall_b"], P["hill_b"] = P["hall"].blurred(6), P["hill"].blurred(5)
    P["dark_b"], P["ball_b"], P["floor_b"] = P["dark"].blurred(6), P["ball"].blurred(7), P["floor"].blurred(5)
    P["mill_b"], P["sails_b"] = P["mill"].blurred(6), P["sails"].blurred(6)
    return P


# ══ the cast in their places ═════════════════════════════════════════════════════════════════

def figure(P, who, t, expr="neutral", at=(540, 800), flip=False, pop=0.0, tilt=0.0, chin=0.0, lean=0.0, blinkable=True, sc=1.0):
    breathe = math.sin(t * 2 * math.pi / 3.2 + {"o": 1, "z": 2, "m": 3}[who])
    bm = T(*at) @ (S(-1, 1) if flip else S(1, 1)) @ S(sc, sc) @ Rot(lean) @ S(1, 1 + 0.008 * breathe)
    if blinkable and expr in ("neutral", "smug") and ((t + {"o": 0, "z": 0.7, "m": 1.3}[who]) % 3.6) < 0.11:
        expr = "blink"
    hm = bm @ T(0, -4 + 2 * breathe) @ Rot(tilt - 1.4 * math.sin(t * 1.2) + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    return [Draw(P[f"{who}_body"], bm), Draw(P[f"{who}_heads"][expr], hm)]


def sails_at(P, t, x, y, scale, blur=False):
    spin = t * 38
    return [Draw(P["mill_b"] if blur else P["mill"], T(x, y) @ S(scale), depth=0.75),
            Draw(P["sails_b"] if blur else P["sails"], T(x, y) @ Rot(spin) @ S(scale), depth=0.75)]


def hall_set(P, t, blurred=False):
    return [Draw(P["sky"], T(0, 0), depth=0.3),
            Draw(P["hill_b"] if blurred else P["hill"], T(0, 520), depth=0.5)] + sails_at(P, t, 540, 225, 0.55, blurred) + [
        Draw(P["hall_b"] if blurred else P["hall"], T(0, 520), depth=0.75),
        Draw(P["pool_light"], T(540, 560), depth=0.7, alpha=0.30 + 0.05 * math.sin(t * 5.1)),
        Draw(P["pool_glow"], T(540, 1250), depth=0.8, alpha=0.20 + 0.03 * math.sin(t * 3.3)),
        Draw(P["pave"], T(0, 1380), depth=0.9)]


def dark_set(P, t, blurred=False):
    return [Draw(P["sky"], T(0, 0), depth=0.3),
            Draw(P["hill_b"] if blurred else P["hill"], T(0, 520), depth=0.5),
            Draw(P["dark_b"] if blurred else P["dark"], T(0, 520), depth=0.75),
            Draw(P["pool_ultra"], T(540, 1250), depth=0.7, alpha=0.20),
            Draw(P["pave"], T(0, 1380), depth=0.9)]


def ball_set(P, t, blurred=False):
    return [Draw(P["ball_b"] if blurred else P["ball"], T(0, 0), depth=0.6),
            Draw(P["pool_light"], T(540, 300), depth=0.62, alpha=0.22 + 0.03 * math.sin(t * 2.2)),
            Draw(P["floor_b"] if blurred else P["floor"], T(0, 1100), depth=0.8)]


def stage_set(P, t, light="pool_light"):
    return [Draw(P["stage"], T(0, 0), depth=0.5),
            Draw(P[light], T(540, 900), depth=0.55, alpha=0.5 + 0.06 * math.sin(t * 1.6))]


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

    def s_hook(t, k):                                   # frame 0: the lit windmill over the hall, small hats turned up toward it
        return hall_set(P, t) + figure(P, "m", t, "neutral", at=(250, 1330), sc=0.42, blinkable=False, tilt=-5) + crowd_layers(t, k, base=1700, front=False)

    def s_mill(t, k):
        return [Draw(P["sky"], T(0, 0), depth=0.3), Draw(P["pool_light"], T(540, 560), depth=0.5, alpha=0.5 + 0.08 * math.sin(t * 5))] + sails_at(
            P, t, 540, 620 - 40 * k, 1.1 + 0.15 * k)

    def s_passer_shock(t, k):
        return hall_set(P, t, blurred=True) + figure(P, "m", t, "shock" if k > 0.2 else "neutral", at=(540, 840), blinkable=False,
                                                    pop=pulse(max(0, k - 0.2) * 2.5, 0.07), chin=5 if k > 0.2 else 0, tilt=-4)

    def s_oller(t, k):
        expr = "talk" if talking(t, 1) and k > 0.25 else "smug"
        return hall_set(P, t, blurred=True) + figure(P, "o", t, expr, at=(540, 840), tilt=2 * math.sin(k * 3), pop=pulse(k * 2, 0.04))

    def s_zidler(t, k):
        expr = "talk" if talking(t, 1) and k > 0.1 else "neutral"
        return hall_set(P, t, blurred=True) + figure(P, "z", t, expr, at=(540, 840), tilt=-2 + 3 * k, pop=pulse(k * 2, 0.03))

    def s_two_wide(t, k):
        return hall_set(P, t) + figure(P, "o", t, "smug", at=(330, 1350), sc=0.5, blinkable=True) + figure(
            P, "z", t, "neutral", at=(740, 1350), sc=0.5, flip=True, blinkable=True)

    def s_dark_wide(t, k):
        return dark_set(P, t)

    def s_passer_walk(t, k):
        return dark_set(P, t, blurred=True) + figure(P, "m", t, "neutral", at=(540 + 40 * (k - 0.5), 830), tilt=-3 * math.sin(k * 5),
                                                    lean=1.5 * math.sin(t * 6))

    def s_oller_dark(t, k):
        expr = "talk" if talking(t, 2) and k > 0.2 else "smug"
        return dark_set(P, t, blurred=True) + figure(P, "o", t, expr, at=(540, 840), tilt=3 * k, pop=pulse(k * 2.2, 0.05))

    def s_paint(t, k):
        return [Draw(P["sky"], T(0, 0), depth=0.3), Draw(P["pool_light"], T(540, 1000), depth=0.5, alpha=0.4)] + [
            Draw(P["paint"], T(520, 1060) @ Rot(-3 + 4 * math.sin(t * 3)) @ S(1.1 + 0.1 * k), depth=1.0)]

    def s_bulbs(t, k):
        n = min(7, int(k * 8))
        return [Draw(P["sky"], T(0, 0), depth=0.3), Draw(P["pool_glow"], T(540, 1000), depth=0.5, alpha=0.2 + 0.04 * n),
                Draw(P["bulbs"][n], T(540, 1000) @ S(1.35 + 0.1 * k), depth=1.0)]

    def s_hall_arrive(t, k):
        return hall_set(P, t) + crowd_layers(t, k, base=1650, press=k, front=False)

    def s_zidler2(t, k):
        expr = "talk" if talking(t, 4) and k < 0.8 else "smug"
        return hall_set(P, t, blurred=True) + figure(P, "z", t, expr, at=(540, 840), tilt=2 - 3 * k, pop=pulse(k * 2, 0.04))

    def s_passer_turn(t, k):
        return hall_set(P, t, blurred=True) + figure(P, "m", t, "shock" if k > 0.35 else "neutral", at=(540, 840), blinkable=False,
                                                    pop=pulse(max(0, k - 0.35) * 2.6, 0.08), tilt=-6 + 8 * k, chin=4 if k > 0.35 else 0)

    def s_hall_crowd(t, k):
        return hall_set(P, t) + crowd_layers(t, k, base=1540, press=k)

    def s_mill2(t, k):
        return [Draw(P["sky"], T(0, 0), depth=0.3), Draw(P["pool_light"], T(540, 760), depth=0.5, alpha=0.4)] + sails_at(
            P, t, 540 - 80 * k, 720, 1.0 - 0.1 * k)

    def s_passer_joy(t, k):
        return hall_set(P, t, blurred=True) + figure(P, "m", t, "joy", at=(540, 840), blinkable=False, pop=pulse(k * 2.2, 0.06), tilt=-3 + 6 * k)

    def s_two_proud(t, k):
        return hall_set(P, t) + figure(P, "o", t, "smug", at=(300, 1360), sc=0.52, tilt=2) + figure(
            P, "z", t, "smug", at=(780, 1360), sc=0.52, flip=True) + crowd_layers(t, k, base=1780, front=False)

    def s_door(t, k):
        sw = ease(min(1, k * 1.6))
        return [Draw(P["sky"], T(0, 0), depth=0.3), Draw(P["door"], T(540, 740) @ S(1.0 + 0.1 * k) @ Rot(-1 + 2 * sw))]

    def s_ball(t, k):
        return ball_set(P, t) + [Draw(P["crowd_m"], T(-100, 1560 + 8 * math.sin(t * 5)), depth=1.0),
                                 Draw(P["crowd_f"], T(-100 + 12 * math.sin(t * 3), 1730), depth=1.1)]

    def s_hall_flow(t, k):
        items = hall_set(P, t)
        return items + crowd_layers(t, k, base=1700, press=k, front=False)

    def s_oller_stage(t, k):
        expr = "talk" if talking(t, 7) and k < 0.8 else "smug"
        return stage_set(P, t) + figure(P, "o", t, expr, at=(540, 840), tilt=2) + [Draw(P["plinth"], T(540, 1260))]

    def s_homepage(t, k):
        n = min(5, int(k * 9) - 1)
        lift = spring(k * 3)
        return stage_set(P, t, "pool_ultra") + [Draw(P["home"][n + 1], T(540, 960 + (1 - lift) * 700) @ Rot(-2 + 2 * math.sin(t * 1.5)) @ S(0.72))]

    close = (540, 500, 1.55, -1.0)
    return [
        (0.0, 2.3, s_hook, (540, 1000, 0.92, 0), (540, 960, 1.04, 0), "hall"),
        (2.3, 4.4, s_mill, (540, 700, 1.0, -1), (540, 680, 1.1, 1), "hall"),
        (4.4, L[1][0], s_passer_shock, (540, 500, 1.3, -1), (540, 500, 1.4, 1), "hall"),
        (L[1][0], 9.0, s_oller, close, (540, 500, 1.7, 1), "hall"),
        (9.0, 11.2, s_zidler, close, (540, 500, 1.7, -1), "hall"),
        (11.2, L[2][0], s_two_wide, (540, 1100, 1.0, 0), (540, 1080, 1.2, 0), "hall"),
        (L[2][0], 15.8, s_dark_wide, (540, 1000, 0.92, 0), (540, 960, 1.0, 0), "dark"),
        (15.8, 17.6, s_passer_walk, (540, 500, 1.3, -1), (540, 500, 1.45, 1), "dark"),
        (17.6, L[3][0], s_oller_dark, close, (540, 500, 1.7, 1), "dark"),
        (L[3][0], 21.4, s_paint, (540, 1000, 1.0, 0), (540, 960, 1.15, 0), "hall"),
        (21.4, 23.4, s_bulbs, (540, 1000, 1.0, 0), (540, 980, 1.15, 0), "hall"),
        (23.4, L[4][0], s_hall_arrive, (540, 1000, 0.95, 0), (540, 960, 1.1, 0), "hall"),
        (L[4][0], 27.8, s_zidler2, (540, 500, 1.45, -1), (540, 500, 1.6, 1), "hall"),
        (27.8, 29.5, s_passer_turn, (540, 500, 1.3, 1), (540, 500, 1.45, -1), "hall"),
        (29.5, L[5][0], s_hall_crowd, (540, 1100, 1.0, 0), (540, 1060, 1.15, 0), "hall"),
        (L[5][0], 34.0, s_mill2, (540, 700, 1.0, 1), (540, 680, 1.15, -1), "hall"),
        (34.0, 36.2, s_passer_joy, (540, 500, 1.3, 1), (540, 500, 1.4, -1), "hall"),
        (36.2, L[6][0], s_two_proud, (540, 1100, 1.0, 0), (540, 1060, 1.2, 0), "hall"),
        (L[6][0], 40.6, s_door, (540, 880, 1.15, 0), (540, 880, 1.3, 1), "hall"),
        (40.6, 42.8, s_ball, (540, 1000, 1.0, 0), (540, 980, 1.12, 0), "ball"),
        (42.8, L[7][0], s_hall_flow, (540, 1180, 1.05, 0), (540, 1120, 1.2, -1), "hall"),
        (L[7][0], 46.9, s_oller_stage, (540, 1000, 1.0, 0), (540, 980, 1.1, 0), "stage"),
        (46.9, CTA_START, s_homepage, (540, 960, 1.0, 0), (540, 940, 1.1, 0), "stage"),
    ]


def talking(t, line):
    for w in VO["words"]:
        if w["line"] == line and w["s"] <= t <= w["e"]:
            u = (t - w["s"]) / max(0.05, w["e"] - w["s"])
            return 0.12 < u < 0.82 and int(u * 6) % 2 == 0
    return False





# ══ captions from the voice ═══════════════════════════════════════════════════════════════════

KEY = {"windmill", "1889.", "red", "lights", "Oller", "Zidler,", "outside", "trademark", "look.", "first"}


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
