"""10-second style test (TOON guide step 1): one character, one set, one expression change, captions.

Chicago, 1891: William Wrigley Jr. (historical, d. 1932, drawn as a caricature) at his soap cart.
Captions only, no voice (no ElevenLabs credits until "Matteo v4" exists).

Usage (from repos/content/toon):  python -P scenes/test_wrigley.py [stills|video]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand  # noqa: E402
import kit  # noqa: E402
from kit import Part, catmull, ellipse, hexrgb, normals   # noqa: E402
from render import (FPS, Cam, Draw, Encoder, Finish, Rot, S, T, compose,  # noqa: E402
                    ease, pulse, spring)

INK, FINE = brand.INK, brand.FINE              # studio black lines, finest strokes in deep ultramarine
kit.set_ink(INK, FINE)

OUT = Path(__file__).resolve().parents[2] / "reels" / "toon-test-wrigley"

# ── locked palette: Okuma core + ONE light colour (saffron) + one warm skin ──
# Night on the Okuma stage: lit surfaces warm, shadows ultramarine, large areas studio black.
BLUE, BLUE_D, BLUE_L = brand.ULTRA, brand.ULTRA_D, brand.ULTRA_TEXT
SKIN, SKIN_D, SKIN_L = hexrgb("#ec9479"), hexrgb("#9a5470"), hexrgb("#f4a98c")   # shade leans ultramarine at night
PALE, PALE_D = brand.OFFWHITE, brand.STEEL
LIGHT = brand.LIGHTS["saffron"]                                                  # the story's one light colour
GOLD, GOLD_D = LIGHT, hexrgb("#b8822a")
RED, RED_D = LIGHT, GOLD_D                    # (no red on brand: former red props take the light colour)
SKY = hexrgb("#10142a")                       # night sky, near studio black
VIOLET = hexrgb("#23307e")                    # night shadow: deep ultramarine
LILAC = hexrgb("#dcd8ee")                     # whites of the eyes
WALL, WALL_D = hexrgb("#1a1e2e"), hexrgb("#11141f")
NIGHT_ROOF = hexrgb("#161b33")
HAT, HAT_L = hexrgb("#171a26"), hexrgb("#2b3350")
CART, CART_D = hexrgb("#1b2032"), hexrgb("#11141f")


def tube(center, widths):
    """Polygon around a centreline with a width per point (sleeves, limbs)."""
    c = catmull(center, step=4)
    w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths)
    nr = normals(c)
    left, right = c + nr * (w / 2)[:, None], c - nr * (w / 2)[:, None]
    return [tuple(p) for p in np.vstack([left, right[::-1]])[::3]]


# ══ CAST: William Wrigley Jr. ═════════════════════════════════════════════
# Recognisable from across a room: huge round jowly head, small crowded features, bowler hat,
# red bow tie, plaid vest. Leads get full detail.

def face_outline(jaw=0.0):
    pts = [(-150, -505), (-205, -455), (-230, -372), (-238, -292), (-250, -212), (-262, -140), (-242, -80),
           (-192, -38), (-112, -10), (0, 0), (112, -12), (194, -42), (246, -84), (264, -150), (250, -222),
           (238, -300), (228, -380), (202, -458), (150, -505), (0, -522)]
    out = []
    for x, y in pts:
        k = max(0.0, (y + 190) / 190) if y > -190 else 0.0      # jaw region moves when the mouth opens
        out.append((x * (1 - 0.03 * jaw * k), y + jaw * 34 * k))
    return out


def head(expr: str, seed=11):
    """expr: neutral | blink | smug | shock"""
    p = Part(640, 760, 320, 700, seed=seed, pivot=(0, -30))
    jaw = {"smug": 0.8, "shock": 1.0}.get(expr, 0.0)

    # ears (behind the face)
    for sx in (-1, 1):
        p.reseed(seed + (1 if sx < 0 else 2))
        ear = ellipse(sx * 238, -300, 30, 48, 16)
        p.shape(ear, SKIN if sx < 0 else SKIN_D, w=4)
        p.ink([(sx * 236, -326), (sx * 248, -300), (sx * 236, -276)], w=3, color=FINE)

    # the head mass
    p.reseed(seed + 3)
    fo = face_outline(jaw)
    p.mask("face", fo)
    p.fill(fo, SKIN, jitter=0)
    # light from upper left: one hard diagonal shadow on the right, one light tone where fat/bone catches it
    p.fill([(90, -560), (320, -560), (320, 60), (-60, 60), (30, -120), (70, -330)], SKIN_D, clip="face", jitter=1.2)
    p.fill([(-200, -250), (-130, -262), (-108, -214), (-150, -150), (-206, -168)], SKIN_L, clip="face", jitter=1.0)
    p.fill([(-196, -420), (-120, -436), (-96, -404), (-170, -384)], SKIN_L, clip="face", jitter=1.0)
    p.fill([(-262, -480), (262, -480), (262, -440), (-262, -436)], SKIN_D, clip="face", jitter=1.5)  # hat brim shade

    # age and weight drawn as structure: jowls, double chin, nose-to-jowl folds
    p.reseed(seed + 4)
    p.ink([(-95, -80 + jaw * 30), (-40, -62 + jaw * 34), (40, -62 + jaw * 34), (98, -82 + jaw * 30)], w=4, color=FINE)
    p.ink([(-60, -44 + jaw * 34), (0, -30 + jaw * 34), (62, -46 + jaw * 34)], w=3, color=FINE, alpha=200)
    p.ink([(-58, -250), (-98, -200), (-118, -140)], w=4.5)
    p.ink([(62, -250), (104, -198), (126, -136)], w=4.5)
    p.ink([(-200, -150), (-182, -96)], w=3, color=FINE, alpha=190)
    p.ink([(206, -148), (190, -94)], w=3, color=FINE, alpha=190)

    # skin texture: ticks and pores, stubble on the jaw. Never long hatching.
    p.reseed(seed + 5)
    p.ticks(ellipse(-150, -190, 60, 45, 12), n=14, length=(3, 6), w=1.8, color=FINE, alpha=150)
    p.ticks(ellipse(150, -190, 60, 45, 12), n=14, length=(3, 6), w=1.8, color=FINE, alpha=150)
    p.dots([(-170, -110), (170, -110), (120, -30), (-120, -30)], n=60, r=(0.9, 1.6), color=FINE, alpha=110)

    # eyes: small, hooded lid, lilac whites, thick lash line; stacked bags underneath
    for sx in (-1, 1):
        p.reseed(seed + 10 + (sx > 0))
        cx, cy = sx * 64, -322
        p.ink([(cx - 30, cy + 26), (cx, cy + 34), (cx + 30, cy + 24)], w=3, color=FINE, alpha=210)   # bags
        p.ink([(cx - 24, cy + 40), (cx + 2, cy + 46), (cx + 26, cy + 38)], w=2.5, color=FINE, alpha=170)
        p.ink([(cx + sx * 34, cy - 4), (cx + sx * 48, cy - 10)], w=2.5, color=FINE)                    # crow's feet
        p.ink([(cx + sx * 34, cy + 6), (cx + sx * 48, cy + 8)], w=2.5, color=FINE)
        if expr == "blink":
            p.ink([(cx - 30, cy - 2), (cx, cy + 9), (cx + 30, cy - 2)], w=7)
            p.ink([(cx - 32, cy - 10), (cx, cy - 6), (cx + 32, cy - 12)], w=3, color=FINE)
        else:
            ry = 20 if expr == "shock" else (11 if expr == "smug" else 15)
            rx = 30 if expr == "shock" else 27
            p.shape(ellipse(cx, cy, rx, ry, 18), LILAC, w=3)
            pr = 3.2 if expr == "shock" else 7
            px_off = sx * 5 if expr == "smug" else 0
            p.fill(ellipse(cx + px_off + 4, cy + 2, pr, pr, 10), INK, jitter=0)
            lid_y = cy - ry + (9 if expr == "smug" else 4)
            if expr != "shock":
                p.fill([(cx - rx - 6, cy - ry - 22), (cx + rx + 6, cy - ry - 22), (cx + rx + 6, lid_y),
                        (cx, lid_y + 4), (cx - rx - 6, lid_y)], SKIN_D if sx > 0 else SKIN, jitter=0.5)
            p.ink([(cx - rx - 4, lid_y + 2), (cx, lid_y + (6 if expr != "shock" else -2)), (cx + rx + 4, lid_y)], w=7)
        # brows: thick, barbed; driven down for anger, one cocked up for smug
        lift = {"smug": (-14 if sx < 0 else 4), "shock": -22}.get(expr, 0)
        p.ink([(cx - sx * 38, cy - 50 + lift), (cx, cy - 60 + lift), (cx + sx * 40, cy - 50 + lift * 0.6)], w=10,
              taper=(0.15, 0.5))

    # nose: a bulb with a light top and dark nostrils
    p.reseed(seed + 20)
    nose = ellipse(0, -252, 44, 38, 18, lump=0.08, rng=p.rng)
    p.mask("nose", nose)
    p.fill(nose, SKIN, jitter=0)
    p.fill([(10, -300), (60, -300), (60, -200), (-20, -200)], SKIN_D, clip="nose", jitter=0.6)
    p.fill(ellipse(-14, -268, 14, 10, 10), SKIN_L, clip="nose", jitter=0)
    p.ink([(-40, -246), (-34, -224), (-10, -216), (12, -216), (36, -226), (42, -248)], w=4.5)
    p.ink([(-26, -298), (-36, -270)], w=3, color=FINE)
    for sx in (-1, 1):
        p.fill(ellipse(sx * 15, -224, 6, 4, 8), INK, jitter=0)

    # mouth
    p.reseed(seed + 30)
    if expr in ("smug", "shock"):
        dy = jaw * 34
        top = [(-96, -186), (-50, -184), (0, -182), (50, -184), (96, -190)]
        bot = [(84, -176), (44, -136 + dy * 0.7), (0, -124 + dy), (-44, -134 + dy * 0.7), (-86, -172)]
        if expr == "shock":
            top = [(-60, -190), (0, -196), (60, -190)]
            bot = [(58, -170), (34, -120 + dy), (0, -108 + dy), (-34, -120 + dy), (-58, -170)]
        mouth = top + bot
        p.mask("mouth", mouth, jitter=0.4)
        p.fill(mouth, FINE, jitter=0)
        p.fill(ellipse(0, -126 + dy, 48, 18, 16), hexrgb("#d9576a"), clip="mouth", jitter=0)          # tongue
        p.fill([(-100, -200), (100, -200), (100, -176), (-100, -178)], hexrgb("#e8707a"), clip="mouth")  # gums
        # upper teeth, one by one
        xs = np.linspace(-80, 80, 8)
        for i in range(len(xs) - 1):
            tx0, tx1 = xs[i] + 1.5, xs[i + 1] - 1.5
            th = 24 - abs((tx0 + tx1) / 2) * 0.07
            tooth = [(tx0, -184), (tx1, -184), (tx1 - 1, -184 + th), (tx0 + 1, -184 + th)]
            p.fill(tooth, PALE, clip="mouth", jitter=0.3)
            p.ink([(tx1, -183), (tx1 - 0.5, -183 + th * 0.9)], w=2, color=FINE)
        # a few lower teeth
        for i, x in enumerate(np.linspace(-46, 46, 5)[:-1]):
            tooth = [(x + 2, -140 + dy * 0.8), (x + 21, -140 + dy * 0.8), (x + 20, -156 + dy * 0.8), (x + 3, -156 + dy * 0.8)]
            p.fill(tooth, PALE_D, clip="mouth", jitter=0.3)
        p.ink(top, w=6, taper=(0.2, 0.2))
        p.ink(bot, w=7.5, taper=(0.2, 0.2))
        p.ink([(-104, -194), (-92, -180)], w=4)
        p.ink([(104, -198), (92, -184)], w=4)
        if expr == "smug":   # cheeks pushed up by the grin
            p.ink([(-150, -228), (-118, -196), (-112, -170)], w=4, color=FINE)
            p.ink([(150, -228), (120, -194), (114, -168)], w=4, color=FINE)
    else:
        p.ink([(-78, -176), (-36, -166), (0, -162), (38, -166), (80, -178)], w=6)
        p.ink([(-86, -184), (-74, -170)], w=3.5)
        p.ink([(86, -186), (74, -172)], w=3.5)
        p.ink([(-26, -142), (0, -138), (28, -142)], w=3, color=FINE, alpha=200)

    # temple hair: solid, barbed edges, slicked under the hat
    for sx in (-1, 1):
        p.reseed(seed + 40 + (sx > 0))
        hair = [(sx * 150, -500), (sx * 214, -468), (sx * 236, -400), (sx * 232, -352), (sx * 214, -380),
                (sx * 200, -440)]
        p.fill(hair, INK, jitter=1.6)
        for k in range(5):
            y = -470 + k * 22
            p.ink([(sx * 222, y), (sx * 240, y + 8)], w=3)

    p.reseed(seed + 50)
    p.outline(fo, w=5.2, gaps=3)

    # bowler hat: dome + curled brim + red band
    p.reseed(seed + 60)
    dome = [(-188, -470), (-198, -540), (-170, -620), (-100, -672), (0, -688), (100, -672), (170, -620),
            (198, -540), (188, -470)]
    p.mask("dome", dome)
    p.fill(dome, HAT, jitter=0)
    p.fill([(-170, -640), (-60, -690), (-40, -620), (-150, -560)], HAT_L, clip="dome", jitter=0.8)
    p.ink([(150, -640), (182, -580), (190, -520)], w=5, color=BLUE, wobble=0.3)            # ultramarine rim light
    p.fill([(-200, -510), (200, -510), (200, -470), (-200, -470)], RED, clip="dome", jitter=0.6)
    p.ink([(-194, -508), (0, -514), (194, -508)], w=3, color=FINE)
    p.outline(dome, w=5)
    brim = [(-268, -448), (-240, -482), (-120, -470), (0, -466), (120, -470), (240, -482), (268, -448),
            (240, -446), (120, -440), (0, -436), (-120, -440), (-240, -446)]
    p.shape(brim, HAT, w=5)
    p.ink([(-230, -472), (-120, -462), (0, -458)], w=3, color=BLUE_L, wobble=0.3)
    p.sparkle(-118, -646, 13)
    return p.done()


def body(seed=21):
    """Torso from the neck down to below the cart line. Pivot = neck (where the head sits)."""
    p = Part(860, 860, 430, 110, seed=seed, pivot=(0, 0))
    # neck
    p.shape([(-82, -40), (82, -40), (92, 60), (-92, 60)], SKIN_D, w=4)
    # coat
    coat = [(-70, 18), (-240, 62), (-330, 140), (-362, 320), (-376, 720), (376, 720), (362, 320), (330, 140),
            (240, 62), (70, 18)]
    p.mask("coat", coat)
    p.fill(coat, BLUE, jitter=0)
    p.fill([(120, -20), (420, -20), (420, 760), (40, 760), (160, 300)], BLUE_D, clip="coat", jitter=1.2)
    p.fill([(-330, 150), (-250, 70), (-190, 80), (-280, 230), (-350, 260)], BLUE_L, clip="coat", jitter=1.0)
    # wool texture: rows of small dashes along the shoulders and down the sleeves' seams
    p.dash_row([(-300, 120), (-230, 80), (-150, 60)], spacing=12, length=7, w=2.2, color=BLUE_D)
    p.dash_row([(300, 130), (230, 84)], spacing=12, length=7, w=2.2, color=INK, alpha=150)
    # vest: real plaid (gold with red and ink checks)
    vest = [(-120, 60), (-168, 720), (168, 720), (120, 60), (0, 210)]
    p.mask("vest", vest)
    p.fill(vest, PALE, jitter=0)
    for x in range(-180, 200, 46):
        p.fill([(x, 40), (x + 14, 40), (x + 10, 740), (x - 4, 740)], BLUE, clip="vest", jitter=0.3, alpha=210)
    for y in range(80, 740, 46):
        p.fill([(-200, y), (200, y + 4), (200, y + 16), (-200, y + 12)], LIGHT, clip="vest", jitter=0.3, alpha=200)
    for x in range(-157, 200, 46):
        p.ink([(x, 60), (x - 2, 720)], w=1.6, color=FINE, alpha=170, clip="vest")
    p.fill([(40, 40), (220, 40), (220, 740), (10, 740), (60, 300)], VIOLET, clip="vest", jitter=0.8, alpha=150)
    p.outline(vest, w=4)
    for y in (300, 380, 460, 540, 620):
        p.shape(ellipse(4, y, 11, 10, 12), PALE, w=2.5)
    # watch chain with a glint
    p.ink([(-120, 430), (-60, 462), (0, 470), (60, 456)], w=4, color=GOLD_D, wobble=0.2)
    p.dash_row([(-120, 430), (-60, 462), (0, 470), (60, 456)], spacing=9, length=4, w=2, color=INK, angle=0.0)
    p.sparkle(-62, 458, 10)
    # lapels
    for sx in (-1, 1):
        lap = [(sx * 70, 20), (sx * 130, 60), (sx * 172, 330), (sx * 150, 520), (sx * 120, 300), (sx * 64, 90)]
        p.shape(lap, BLUE_L if sx < 0 else BLUE_D, w=4)
    # wing collar and bow tie
    p.shape([(-92, -6), (-30, 92), (0, 70), (30, 92), (92, -6), (60, -30), (0, 30), (-60, -30)], PALE, w=4)
    p.fill([(10, 0), (92, -6), (30, 92)], PALE_D, jitter=0.4)
    p.shape([(-6, 58), (-98, 22), (-104, 98), (-6, 76)], RED, w=4)
    p.shape([(6, 58), (98, 20), (106, 96), (6, 76)], RED_D, w=4)
    p.shape(ellipse(0, 66, 18, 20, 12), RED, w=4)
    p.ink([(-80, 40), (-56, 58)], w=2.5, color=FINE)
    p.ink([(80, 40), (56, 58)], w=2.5, color=FINE)
    p.outline(coat, w=5.5, gaps=3)
    return p.done()


def hand_fingers(p, x0, y0, n, length, thick, lit=True, ring=None, spread=0.0, angle=0.0):
    """Padded fingers with knuckle creases and a short dark nail that stops at the tip."""
    tone, tone_d = (SKIN, SKIN_D) if lit else (SKIN_D, hexrgb("#a24a3e"))
    for i in range(n):
        a = angle + spread * (i - (n - 1) / 2)
        L = length * (0.86 + 0.14 * math.sin(i * 1.7 + 1))
        y = y0 + i * thick * 0.92
        ca, sa = math.cos(a), math.sin(a)
        c = [(x0, y), (x0 + L * 0.5 * ca, y + L * 0.5 * sa), (x0 + L * ca, y + L * sa)]
        shape = tube(c, [thick, thick * 1.02, thick * 0.86])
        p.reseed(int(1000 + i * 7 + x0))
        p.shape(shape, tone, w=3.2)
        p.fill(tube(c[1:], [thick * 0.4, thick * 0.3]), tone_d, jitter=0.3, alpha=160)
        for kx in (0.38, 0.68):
            cx, cy = x0 + L * kx * ca, y + L * kx * sa
            p.ink([(cx - 3 * sa, cy - 3 + 2 * ca), (cx + 2, cy + 2)], w=2.2, color=FINE)
        nx, ny = x0 + L * 0.9 * ca, y + L * 0.9 * sa
        p.fill(ellipse(nx, ny - thick * 0.12, thick * 0.17, thick * 0.12, 10, rot=a), FINE, jitter=0, alpha=230)
        if ring == i:
            p.shape(tube([(x0 + L * 0.3 * ca, y - thick * 0.55), (x0 + L * 0.32 * ca, y + thick * 0.55)],
                         [7, 7]), GOLD, w=2.2)
            p.sparkle(x0 + L * 0.3 * ca, y - thick * 0.45, 7)


def arm_tin(seed=31):
    """Right arm (lit), crossing in front of the chest, holding a baking-powder tin under his chin.
    Pivot = shoulder. Rotation 0 = raised; the rig rotates it down for the rest pose."""
    p = Part(600, 760, 330, 330, seed=seed, pivot=(0, 0))
    sleeve = tube([(0, 0), (36, 120), (44, 236), (-24, 196), (-96, 104)], [150, 142, 126, 110, 98])
    p.mask("sleeve", sleeve)
    p.fill(sleeve, BLUE, jitter=0)
    p.fill([(10, 60), (200, 60), (200, 320), (-10, 320)], BLUE_D, clip="sleeve", jitter=1.0)
    p.outline(sleeve, w=5)
    p.ink([(10, 210), (30, 176)], w=3, color=FINE)
    p.ink([(-20, 214), (-6, 186)], w=3, color=FINE)
    p.shape(tube([(-90, 110), (-122, 72)], [84, 80]), PALE, w=4)             # shirt cuff
    # the tin: red body, gold label, cream lid, a glint on the rim
    p.reseed(seed + 1)
    tin = [(-250, -200), (-136, -200), (-132, 8), (-254, 8)]
    p.mask("tin", tin)
    p.fill(tin, RED, jitter=0)
    p.fill([(-170, -220), (-110, -220), (-110, 30), (-160, 30)], RED_D, clip="tin", jitter=0.5)
    p.fill([(-262, -140), (-120, -140), (-120, -58), (-262, -58)], BLUE, clip="tin", jitter=0.5)
    p.fill([(-176, -150), (-120, -150), (-120, -50), (-170, -50)], BLUE_D, clip="tin", jitter=0.4)
    p.ink([(-230, -118), (-166, -118)], w=4, color=PALE)
    p.ink([(-234, -94), (-160, -94)], w=3, color=PALE)
    p.ink([(-222, -74), (-176, -74)], w=2.5, color=PALE)
    p.outline(tin, w=4.5)
    p.shape(ellipse(-193, -200, 59, 16, 20), PALE, w=4)
    p.sparkle(-232, -206, 16)
    # palm behind the tin on the right, fingers wrapped round the front, thumb over the top
    p.reseed(seed + 2)
    p.shape([(-150, -40), (-96, -30), (-90, 60), (-140, 70), (-160, 20)], SKIN, w=4)
    hand_fingers(p, -118, -64, 4, 100, 26, lit=True, angle=math.pi)
    p.shape(tube([(-128, -86), (-170, -118), (-204, -112)], [32, 28, 22]), SKIN, w=3.5)
    p.fill(ellipse(-204, -114, 6, 5, 8), FINE, jitter=0)
    return p.done()


def arm_rest(seed=41):
    """Left arm (in shade) resting on the cart, hand flat, a ring. Pivot = shoulder."""
    p = Part(460, 620, 260, 120, seed=seed, pivot=(0, 0))
    sleeve = tube([(0, 0), (-40, 160), (-30, 300), (40, 380)], [150, 136, 120, 104])
    p.mask("sleeve", sleeve)
    p.fill(sleeve, BLUE_D, jitter=0)
    p.fill([(-120, -40), (-30, -40), (-60, 300), (-140, 300)], BLUE, clip="sleeve", jitter=0.8)
    p.outline(sleeve, w=5)
    p.shape(tube([(30, 360), (78, 404)], [76, 70]), PALE_D, w=4)
    p.shape([(70, 360), (150, 372), (168, 420), (90, 436), (62, 410)], SKIN_D, w=4)
    hand_fingers(p, 140, 378, 4, 70, 20, lit=False, ring=2, angle=0.12)
    return p.done()


# ══ SET: Chicago street, 1891, day ════════════════════════════════════════
# Day: pale blue sky, sunlit surfaces warm, shadows blue-violet, hard diagonal light edges.

def sky_layer(seed=51):
    p = Part(2300, 1900, 600, 600, seed=seed)
    p.fill([(-600, -600), (1700, -600), (1700, 1300), (-600, 1300)], SKY, jitter=0, smooth=False)
    p.reseed(seed + 2)
    p.fill(ellipse(980, 120, 150, 150, 40), hexrgb("#2a3266"), jitter=0, alpha=120)      # moon halo
    p.fill(ellipse(980, 120, 100, 100, 36), hexrgb("#3a4380"), jitter=0, alpha=120)
    p.shape(ellipse(980, 120, 58, 58, 30), PALE, w=3)
    p.fill(ellipse(996, 106, 14, 10, 10), brand.STEEL_L, jitter=0)
    for cx, cy, s in ((60, 120, 1.0), (560, 60, 1.3), (1300, 260, 0.8)):
        p.reseed(int(cx))
        blobs = [ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.7 * s, 14) for dx, dy, r in
                 ((0, 0, 70), (70, -20, 60), (130, 10, 55), (-60, 14, 46))]
        for b in blobs:
            p.fill(b, hexrgb("#262c4e"), jitter=1.2)
        p.ink([(cx - 100 * s, cy + 40 * s), (cx + 60 * s, cy + 48 * s), (cx + 180 * s, cy + 36 * s)], w=3,
              color=FINE, alpha=140)
    # distant rooftops and a chimney
    p.reseed(seed + 9)
    roofs = [(-600, 760), (-300, 760), (-120, 760), (-120, 640), (60, 640), (60, 700), (260, 700), (260, 600), (330, 560),
             (400, 600), (400, 690), (620, 690), (620, 620), (860, 620), (860, 720), (1100, 720), (1100, 650),
             (1700, 650), (1700, 1300), (-600, 1300)]
    p.fill(roofs, NIGHT_ROOF, jitter=1.0, smooth=False)
    p.shape([(700, 520), (760, 520), (760, 630), (700, 630)], RED_D, w=3.5)
    return p.done()


def back_layer(seed=61):
    """Shop facade behind the cart: brick with broken courses and cracks, a big window, an awning."""
    p = Part(2100, 1500, 500, 120, seed=seed)
    wall = [(-500, 250), (1580, 250), (1580, 1380), (-500, 1380)]
    p.mask("wall", wall, jitter=0.4)
    p.fill(wall, WALL, jitter=0, smooth=False)
    p.fill([(700, 200), (1600, 200), (1600, 1400), (300, 1400)], WALL_D, clip="wall", jitter=1.0)  # hard diagonal
    # brick courses: broken lines, ticks for joints
    for i, y in enumerate(range(270, 1380, 34)):
        p.reseed(seed + i)
        x = -500
        while x < 1580:
            L = 60 + p.rng.random() * 140
            p.ink([(x, y), (x + L, y + (p.rng.random() - 0.5) * 2)], w=2.2, color=FINE, alpha=230, taper=(0.1, 0.1))
            x += L + 10 + p.rng.random() * 30
        for x in np.arange(-490 + (i % 2) * 36, 1580, 72):
            if p.rng.random() < 0.7:
                p.ink([(x, y + 4), (x + 1, y + 28)], w=2, color=FINE, alpha=210)
    p.ink([(1080, 420), (1110, 500), (1096, 560), (1130, 640)], w=2.5, color=FINE)        # a crack
    p.ink([(1110, 500), (1150, 520)], w=2, color=FINE)
    # shop window: glass in cobalt with reflection diagonals, cream frame
    win = [(80, 420), (1000, 420), (1000, 1260), (80, 1260)]
    p.shape([(50, 390), (1030, 390), (1030, 1290), (50, 1290)], BLUE_D, w=5, jitter=0.5)
    p.fill([(600, 380), (1040, 380), (1040, 1300), (440, 1300)], VIOLET, jitter=0.6)
    p.mask("glass", win, jitter=0.4)
    p.fill(win, GOLD_D, jitter=0, smooth=False)                         # a lit shop at night
    p.fill([(80, 420), (700, 420), (300, 1260), (80, 1260)], LIGHT, clip="glass", jitter=0.6, alpha=230)
    for x0 in (260, 520, 860):
        p.fill([(x0, 420), (x0 + 60, 420), (x0 - 160, 1260), (x0 - 220, 1260)], hexrgb("#ffe3a0"), clip="glass",
               jitter=0.5, alpha=120)
    p.outline(win, w=4.5)
    p.ink([(540, 420), (540, 1260)], w=7)
    p.ink([(80, 840), (1000, 840)], w=6)
    # striped awning with a scalloped edge (moves a little in the wind; drawn as its own part)
    return p.done()


def awning(seed=71):
    p = Part(1500, 300, 210, 40, seed=seed)
    top = [(-160, 0), (1240, 0), (1290, 170), (-210, 170)]
    p.mask("aw", top, jitter=0.4)
    for i, x in enumerate(range(-260, 1320, 90)):
        p.fill([(x, -10), (x + 45, -10), (x + 60, 190), (x + 15, 190)], BLUE if i % 2 else PALE, clip="aw", jitter=0.4)
    p.fill([(600, -20), (1300, -20), (1300, 200), (400, 200)], VIOLET, clip="aw", jitter=0.8, alpha=150)
    p.outline(top, w=5)
    # scallops
    for i, x in enumerate(range(-210, 1290, 75)):
        sc = [(x, 168), (x + 75, 168), (x + 64, 206), (x + 37, 220), (x + 10, 206)]
        p.reseed(seed + i)
        p.shape(sc, BLUE if i % 2 else PALE, w=3.5)
    return p.done()


def cart(seed=81):
    """The soap cart in front of him: planks with grain, a wheel, stacked soap and tins on top."""
    p = Part(1100, 760, 150, 80, seed=seed)
    # big wheel behind the box, left
    p.reseed(seed + 1)
    for r, col in ((168, brand.STEEL_D),):
        p.shape(ellipse(170, 520, r, r, 32), col, w=6)
    p.shape(ellipse(170, 520, 120, 120, 28), VIOLET, w=3)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        p.ink([(170, 520), (170 + 122 * math.cos(rad), 520 + 122 * math.sin(rad))], w=7, taper=(0.05, 0.1))
    p.shape(ellipse(170, 520, 26, 26, 12), brand.STEEL_L, w=4)
    # the box
    p.reseed(seed + 2)
    box = [(30, 120), (920, 120), (900, 600), (60, 600)]
    p.mask("box", box, jitter=0.4)
    p.fill(box, CART, jitter=0, smooth=False)
    p.fill([(80, 100), (520, 100), (360, 620), (40, 620)], LIGHT, clip="box", jitter=0.8, alpha=40)
    p.fill([(560, 100), (940, 100), (940, 620), (380, 620)], CART_D, clip="box", jitter=0.8)
    p.ink([(40, 140), (40, 590)], w=6, color=BLUE)                                        # painted trim
    p.ink([(910, 140), (892, 590)], w=6, color=BLUE)
    for i, y in enumerate(range(170, 600, 72)):
        p.ink([(40, y), (480, y + 2), (910, y - 1)], w=3.5, taper=(0.05, 0.05))
        p.reseed(seed + 10 + i)
        p.ticks([(60, y + 8), (880, y + 8), (880, y + 62), (60, y + 62)], n=26, length=(6, 14), w=1.8, angle=0.02,
                color=FINE, alpha=170)
    p.outline(box, w=6)
    # the counter top board, sunlit, a shadow under its lip
    top = [(-10, 80), (960, 80), (960, 130), (-10, 130)]
    p.shape(top, hexrgb("#ffd27a"), w=5)
    p.fill([(0, 130), (950, 130), (930, 160), (20, 160)], VIOLET, jitter=0.6, alpha=170)
    # a hand-painted sign plate (no words: props are pictures)
    p.shape([(300, 260), (640, 260), (640, 430), (300, 430)], PALE, w=5)
    p.reseed(seed + 3)
    for k, cx in enumerate((380, 470, 560)):
        p.shape([(cx - 36, 320), (cx + 36, 320), (cx + 40, 372), (cx - 40, 372)], PALE_D if k == 1 else PALE, w=4)
        p.dots([(cx - 30, 330), (cx + 30, 330), (cx + 30, 362), (cx - 30, 362)], n=5, r=(2, 3.4), color=BLUE_L)
    # soap bars stacked on the counter, and a row of baking-powder tins
    p.reseed(seed + 4)
    for row in range(3):
        for i in range(4 - row):
            x = 560 + i * 76 + row * 38
            y = 34 - row * 40
            p.shape([(x, y), (x + 70, y), (x + 70, y + 40), (x, y + 40)], PALE, w=3.5)
            p.fill([(x + 46, y), (x + 70, y), (x + 70, y + 40), (x + 40, y + 40)], PALE_D, jitter=0.4)
            p.ink([(x + 12, y + 20), (x + 52, y + 20)], w=2, color=BLUE_L)
    for i in range(3):
        x = 90 + i * 92
        p.shape([(x, -30), (x + 74, -30), (x + 76, 80), (x - 2, 80)], RED, w=4)
        p.fill([(x - 4, 0), (x + 80, 0), (x + 80, 44), (x - 4, 44)], GOLD, jitter=0.4)
        p.fill([(x + 52, -32), (x + 80, -32), (x + 80, 82), (x + 50, 82)], RED_D, jitter=0.4, alpha=160)
        p.shape(ellipse(x + 37, -30, 39, 11, 16), PALE, w=3.5)
    p.sparkle(112, -36, 14)
    return p.done()


def street(seed=101):
    """Cobbles: pale stones in hard day light, blue-violet shade, ink ovals, ticks."""
    p = Part(2300, 1100, 600, 60, seed=seed)
    p.fill([(-600, -40), (1700, -40), (1700, 1040), (-600, 1040)], hexrgb("#151827"), jitter=0, smooth=False)
    p.fill([(-200, -40), (1100, -40), (1500, 1040), (-600, 1040)], hexrgb("#3b3326"), jitter=1.0, alpha=200)
    p.ink([(-600, -36), (550, -30), (1700, -38)], w=6, taper=(0.02, 0.02))
    for row, y in enumerate(range(10, 1040, 46)):
        p.reseed(seed + row)
        x = -600 + (row % 2) * 40
        while x < 1700:
            w = 60 + p.rng.random() * 40
            p.ink(ellipse(x + w / 2, y + 18, w / 2 - 4, 16, 12)[2:11], w=2.6, color=brand.STEEL_D, alpha=150)
            x += w + 6
    return p.done()


def light_pool(seed=111):
    """The story's light colour pooling behind the character (the Okuma stage)."""
    p = Part(1400, 1400, 700, 700, seed=seed)
    p.fill(ellipse(0, 0, 470, 560, 40), LIGHT, jitter=0)
    return p.done().blurred(110)


def smoke_puff(seed):
    p = Part(160, 140, 80, 70, seed=seed)
    for dx, dy, r in ((0, 0, 40), (30, -12, 30), (-28, 8, 28), (10, 22, 26)):
        p.fill(ellipse(dx, dy, r, r * 0.85, 14), hexrgb("#3a4270"), jitter=1.4)
    p.ink([(-50, 18), (-20, 40), (30, 36), (54, 10)], w=2.5, color=FINE, alpha=150)
    return p.done()


# ══ the scene ══════════════════════════════════════════════════════════════

def build():
    print("drawing cast and set ...")
    return {
        "heads": {e: head(e) for e in ("neutral", "blink", "smug")},
        "body": body(), "arm_tin": arm_tin(), "arm_rest": arm_rest(),
        "sky": sky_layer(), "back": back_layer(), "awning": awning(), "cart": cart(),
        "puffs": [smoke_puff(s) for s in (91, 92, 93)], "street": street(), "pool": light_pool(),
    }


CAPTIONS = [  # (start s, text) — 1 to 3 words, ~1.1 s each
    (0.15, "Chicago,"), (0.85, "*1891.*"), (1.75, "William *Wrigley*"), (2.75, "sells soap."),
    (4.05, "To move"), (4.75, "more soap,"), (5.6, "he throws in"),
    (6.95, "*free*"), (7.55, "baking powder."), (8.9, ""),
]

NECK = (560, 770)          # world position of the neck pivot
EXPR_AT = 7.25             # neutral -> smug
RAISE_AT = 4.0             # arm comes up with the tin


def cast_items(P, t, blurred_bg=False):
    breathe = math.sin(t * 2 * math.pi / 3.2)
    items = []
    sky, back = P["sky"], P["back"]
    if blurred_bg:
        sky, back = P["_sky_b"], P["_back_b"]
    items.append(Draw(sky, T(0, 0), depth=0.3))
    # chimney smoke drifting up (life in the background)
    for i, puff in enumerate(P["puffs"]):
        ph = (t * 0.22 + i / 3) % 1
        items.append(Draw(puff, T(1030 + ph * 90 + math.sin(ph * 6) * 12, 300 - ph * 260) @ S(0.6 + ph * 0.8),
                          depth=0.3, alpha=max(0, 1 - ph) * 0.95))
    items.append(Draw(back, T(0, 0), depth=0.65))
    items.append(Draw(P["pool"], T(560, 760), depth=0.7, alpha=0.42 + 0.04 * math.sin(t * 1.3)))
    items.append(Draw(P["street"], T(0, 1380), depth=0.8))
    aw = P["_awning_b"] if blurred_bg else P["awning"]
    items.append(Draw(aw, T(0, 250 + math.sin(t * 3.1) * 2.5) @ S(1, 1 + 0.01 * math.sin(t * 3.1)), depth=0.68))

    # rig: body breathes; head on the neck; expression snaps with a spring pop
    bm = T(*NECK) @ S(1, 1 + 0.008 * breathe)
    raise_k = spring(t - RAISE_AT) if t > RAISE_AT else 0.0
    items.append(Draw(P["arm_rest"], bm @ T(-262, 150) @ Rot(-2 + 0.6 * breathe), depth=1.0))
    items.append(Draw(P["body"], bm, depth=1.0))
    expr = "neutral"
    if 1.25 < t < 1.38 or 3.0 < t < 3.12:
        expr = "blink"
    if t >= EXPR_AT:
        expr = "smug"
        if 9.2 < t < 9.32:
            expr = "blink"
    tilt = -1.5 * math.sin(t * 1.1)
    chin = 0.0
    pop = 0.0
    if t >= EXPR_AT:                                   # smug: chin up, head cocked, silent chuckle
        k = spring(t - EXPR_AT, freq=2.2, decay=5)
        chin = -6 * k
        tilt += 5 * k
        pop = pulse(t - EXPR_AT, amp=0.06)
        if t > EXPR_AT + 0.5:
            chin += 1.5 * abs(math.sin((t - EXPR_AT) * 9)) * math.exp(-(t - EXPR_AT - 0.5) * 1.2)
    if RAISE_AT < t < RAISE_AT + 0.6:
        pop += pulse(t - RAISE_AT, amp=0.025)
    hm = bm @ T(0, -6 + 2 * breathe) @ Rot(tilt + chin * 0.3) @ T(0, chin) @ S(1 + pop)
    items.append(Draw(P["heads"][expr], hm, depth=1.0))
    arm_rot = -50 + 50 * raise_k
    if t >= EXPR_AT:                                   # he lowers the tin a little as he grins
        arm_rot -= 16 * spring(t - EXPR_AT, freq=1.6, decay=5)
    items.append(Draw(P["arm_tin"], bm @ T(262, 160) @ Rot(arm_rot), depth=1.0))
    items.append(Draw(P["cart"], T(160, 1150), depth=1.0))
    return items


def camera(t):
    """Wide push-in -> whip -> medium drift -> punch-in close-up with a slow orbit."""
    if t < 3.4:
        k = ease(t / 3.4)
        return Cam(560, 1080 - 40 * k, 0.86 + 0.08 * k, 0)
    if t < 6.6:
        k = ease((t - 3.4) / 3.2)
        return Cam(600 + 40 * k, 820 - 20 * k, 1.5 + 0.08 * k, -0.6 + 1.2 * k)
    k = ease((t - 6.6) / 3.4)
    return Cam(600 + 30 * math.sin(k * 1.4), 560 - 10 * k, 2.05 + 0.12 * k, -1.5 + 3 * k)


WHIPS = [3.4, 6.6]
WHIP_FRAMES = 5


def frame_at(P, t, fin):
    cut = next((w for w in WHIPS if abs(t - w) <= WHIP_FRAMES / 2 / FPS), None)
    close = t >= 6.6
    if cut is None:
        img = compose(cast_items(P, t, blurred_bg=close), camera(t))
    else:   # zoom/blur whip: average sub-frames across the move
        a, b = camera(cut - 0.001), camera(cut + 0.001)
        subs = []
        u0 = (t - (cut - WHIP_FRAMES / 2 / FPS)) / (WHIP_FRAMES / FPS)
        for j in range(12):
            u = min(1, max(0, u0 + (j - 5.5) * 0.022))
            cam = Cam(a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, a.zoom + (b.zoom - a.zoom) * u, a.rot + (b.rot - a.rot) * u)
            subs.append(np.asarray(compose(cast_items(P, t, blurred_bg=t >= cut and close), cam), np.float32))
        img = Image.fromarray((sum(subs) / len(subs)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))
    img = fin(img, t)
    cur = [c for c in CAPTIONS if c[0] <= t]
    if cur:
        start, text = cur[-1]
        img = brand.caption(img, text, int((t - start) * FPS))
    return brand.logo_bug(img)


def main(mode="stills"):
    P = build()
    P["_sky_b"], P["_back_b"], P["_awning_b"] = P["sky"].blurred(5), P["back"].blurred(5), P["awning"].blurred(5)
    fin = Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "stills":
        shots = [1.0, 5.2, 8.0]
        ims = [frame_at(P, t, fin) for t in shots]
        sheet = Image.new("RGB", (1080 * 3 + 40, 1920), (20, 12, 9))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * 1100, 0))
        sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(OUT / "contact.jpg", quality=88)
        ims[2].save(OUT / "still-close.jpg", quality=92)
        print("wrote", OUT / "contact.jpg")
        return
    enc = Encoder(OUT / "silent.mp4")
    n = int(10 * FPS)
    for f in range(n):
        enc.write(frame_at(P, f / FPS, fin))
        if f % 30 == 0:
            print(f"  frame {f}/{n}")
    enc.close()
    # the shared Okuma end card after the story
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "silent.mp4"), "-i", str(brand.endcard()),
                    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT / "with-end.mp4")],
                   check=True)
    print("wrote", OUT / "silent.mp4", "and with-end.mp4")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stills")
