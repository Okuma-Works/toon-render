"""Okuma Works brand layer for toon videos.

Brand book: OkumaWorks/brand/okuma-works/index.html. Studio black is the ground almost everywhere; ultramarine
is the signature (shapes and light, never text); off-white text; steel; ONE service light colour per piece;
Host Grotesk only (display weight 500, tracking -4%, no bold, no italics).

Toons keep the hand-inked cel look and move onto the Okuma "stage": night-lit sets on studio black, the story's
light colour pooling behind the character, ultramarine shadows. Captions, logo bug and end card are brand.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[3]            # OkumaWorks/
BRAND = ROOT / "brand" / "okuma-works"
ASSETS = Path(__file__).resolve().parent / "assets"     # copies of the brand files, so the cloud runner has them
FONT_FILE = ASSETS / "HostGrotesk.ttf"
LOGO_SVG = ASSETS / "logo-on-dark.svg"
ENDCARD_SRC = Path(__file__).resolve().parents[1] / "reels" / "r1-first-version" / "out.mp4"
ENDCARD = Path(__file__).resolve().parents[1] / "reels" / "_brand" / "endcard.mp4"
ENDCARD_FROM = 24.077                                 # r1's end scene: "First version in 48 hours. Before you pay."

# ── core (never changes) ──
BLACK = (11, 12, 15)            # studio black #0B0C0F
OFFWHITE = (241, 239, 234)      # #F1EFEA
STEEL = (167, 171, 179)         # #A7ABB3
STEEL_L = (201, 205, 211)       # #C9CDD3 (mark plate top)
STEEL_D = (142, 147, 155)       # #8E939B (mark plate side)
ULTRA = (59, 91, 255)           # #3B5BFF signature: logo, light, shapes. Not for text.
ULTRA_D = (34, 54, 184)         # #2236B8
ULTRA_M = (46, 75, 224)         # #2E4BE0
ULTRA_TEXT = (124, 144, 255)    # #7C90FF links and highlights (the only ultramarine for text)
WARM_WHITE = (217, 210, 195)    # #D9D2C3

# ── light colours: one per piece (service colours mark that service; free ones are open) ──
LIGHTS = {
    "sky": (79, 195, 255),        # Websites
    "tungsten": (255, 138, 61),   # Films
    "teal": (31, 199, 182),       # 3D
    "lime": (198, 242, 78),       # AI systems
    "coral": (255, 92, 122),      # free
    "saffron": (255, 194, 61),    # free
    "jade": (47, 191, 113),       # free
}

# toon ink on brand: studio black lines, finest strokes in deep ultramarine
INK = BLACK
FINE = ULTRA_D


def font(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_FILE), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def tracked_text(d: ImageDraw.ImageDraw, xy, text, f, fill, tracking=-0.04, shadow=None):
    """Host Grotesk with the brand's -4% tracking (PIL has none, so set glyph by glyph)."""
    x, y = xy
    size = f.size
    for ch in text:
        if shadow:
            d.text((x + shadow[0], y + shadow[1]), ch, font=f, fill=shadow[2])
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + tracking * size


def tracked_width(text, f, tracking=-0.04) -> float:
    return sum(f.getlength(c) for c in text) + tracking * f.size * max(len(text) - 1, 0)


def caption(img: Image.Image, text: str, age_frames: int, y: int = 1470, size: int = 84) -> Image.Image:
    """Brand captions: Host Grotesk 500, -4%, off-white, centred, lower middle. Words wrapped in *stars* light up
    in ultramarine text. A soft studio-black shadow keeps them readable on any frame. 1-3 words per chunk;
    each chunk arrives dim for 3 frames, then goes full."""
    if not text:
        return img
    f = font(size)
    W = img.width
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shade = Image.new("L", img.size, 0)
    d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shade)
    yy = y
    for line in text.split("\n"):
        parts = re.split(r"(\*[^*]+\*)", line)
        plain = "".join(p.strip("*") for p in parts)
        x = (W - tracked_width(plain, f)) / 2
        for p in parts:
            if not p:
                continue
            hi = p.startswith("*")
            seg = p.strip("*")
            tracked_text(ds, (x, yy + 6), seg, f, 255)
            tracked_text(d, (x, yy), seg, f, (ULTRA_TEXT if hi else OFFWHITE) + (255,))
            x += tracked_width(seg, f) + (-0.04 * size if seg else 0) + f.getlength(" ") * 0
        yy += int(size * 1.02)
    shade = shade.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14))
    out = img.convert("RGBA")
    dark = Image.new("RGBA", img.size, BLACK + (255,))
    out.paste(dark, (0, 0), shade.point(lambda v: int(v * 0.78)))
    if age_frames < 3:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * 0.45)))
    out.alpha_composite(layer)
    return out.convert("RGB")


# ── logo: a tiny renderer for the brand SVG (M L H V Q Z, absolute; even-odd holes) ──

def _subpaths(d: str, tf=(0.0, 0.0, 1.0)):
    tx, ty, sc = tf
    toks = re.findall(r"[MLHVQZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i, cmd = 0, None
    cur, start, out, pts = (0.0, 0.0), (0.0, 0.0), [], []

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v

    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"[MLHVQZ]", t):
            cmd = t; i += 1
            if cmd == "Z":
                if pts:
                    out.append(pts)
                pts, cur = [], start
                continue
        if cmd == "M":
            if pts:
                out.append(pts)
            cur = (num(), num()); start = cur; pts = [cur]; cmd = "L"
        elif cmd == "L":
            cur = (num(), num()); pts.append(cur)
        elif cmd == "H":
            cur = (num(), cur[1]); pts.append(cur)
        elif cmd == "V":
            cur = (cur[0], num()); pts.append(cur)
        elif cmd == "Q":
            c, e = (num(), num()), (num(), num())
            for s in np.linspace(0, 1, 9)[1:]:
                pts.append(((1 - s) ** 2 * cur[0] + 2 * (1 - s) * s * c[0] + s * s * e[0],
                            (1 - s) ** 2 * cur[1] + 2 * (1 - s) * s * c[1] + s * s * e[1]))
            cur = e
        else:
            i += 1
    if pts:
        out.append(pts)
    return [[(tx + x * sc, ty + y * sc) for x, y in sp] for sp in out]


def logo(width: int, svg: Path = LOGO_SVG) -> Image.Image:
    """The Okuma Works logo (mark + wordmark) as RGBA at `width` px, drawn from the brand SVG."""
    src = svg.read_text(encoding="utf-8")
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', src).group(1).split()]
    ss = 4
    k = width * ss / vb[2]
    W, H = int(vb[2] * k), int(vb[3] * k)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = re.search(r'<g transform="translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+)\)">(.*?)</g>', src, re.S)
    items = [(m.group(1), m.group(2), (0.0, 0.0, 1.0)) for m in re.finditer(r'<path d="([^"]+)" fill="([^"]+)"', src[:g.start()] if g else src)]
    if g:
        tf = (float(g.group(1)), float(g.group(2)), float(g.group(3)))
        items += [(m.group(1), m.group(2), tf) for m in re.finditer(r'<path d="([^"]+)" fill="([^"]+)"', g.group(4))]
    for d, fill, tf in items:
        m = np.zeros((H, W), bool)
        for sp in _subpaths(d, tf):
            sm = Image.new("1", (W, H), 0)
            ImageDraw.Draw(sm).polygon([(x * k, y * k) for x, y in sp], fill=1)
            m ^= np.asarray(sm, bool)                      # even-odd: counters cut holes
        col = tuple(int(fill.lstrip("#")[j:j + 2], 16) for j in (0, 2, 4))
        out.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
    return out.resize((width, int(H / ss)), Image.LANCZOS)


_BUG = None


def logo_bug(img: Image.Image, x=64, y=72, width=270) -> Image.Image:
    """Small logo top-left on every frame, as on the other Okuma reels."""
    global _BUG
    _BUG = _BUG or logo(width)
    out = img.convert("RGBA")
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = _BUG.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6))
    sh.paste(Image.new("RGBA", _BUG.size, BLACK + (255,)), (x, y + 4), a)
    out.alpha_composite(sh)
    out.alpha_composite(_BUG, (x, y))
    return out.convert("RGB")


def endcard() -> Path:
    """The shared end card (r1's last scene: mark, "First version in 48 hours. Before you pay.",
    okumaworks.com), cut once to reels/_brand/endcard.mp4, silent, 1080x1920, 30 fps."""
    if not ENDCARD.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ENDCARD_FROM), "-i", str(ENDCARD_SRC), "-an",
                        "-vf", "fps=30,scale=1080:1920", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                        str(ENDCARD)], check=True)
    return ENDCARD
