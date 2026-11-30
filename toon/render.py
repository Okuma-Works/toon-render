"""Camera, compositing, the old-cartoon finish pass, captions and encoding.

A shot is a function f(t) -> list of Draw items (a baked part plus its world transform and
depth). The camera multiplies every item by its own matrix (with parallax by depth), each
item is drawn straight to 1080x1920 with one affine transform, then the whole frame gets
the finish pass, then the caption is burned on top so the text stays crisp.
"""
from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from kit import R, Baked

W, H, FPS = 1080, 1920, 30
YELLOW = (255, 226, 26)          # caption yellow #ffe21a
CAPTION_INK = (23, 11, 8)


# ── 2D affine helpers (3x3) ───────────────────────────────────────────────

def T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def S(sx, sy=None):
    sy = sx if sy is None else sy
    return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], float)


def Rot(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


@dataclass
class Draw:
    part: Baked
    m: np.ndarray            # local (output-pixel units, pivot at 0,0) -> world
    depth: float = 1.0       # 1 = the action plane; <1 further back (moves less); >1 foreground
    alpha: float = 1.0


@dataclass
class Cam:
    x: float = 540.0         # world point at the centre of the frame
    y: float = 960.0
    zoom: float = 1.0
    rot: float = 0.0

    def matrix(self, depth: float) -> np.ndarray:
        z = 1 + (self.zoom - 1) * depth
        return T(W / 2, H / 2) @ Rot(self.rot * depth) @ S(z) @ T(-(self.x - 540) * depth - 540,
                                                                    -(self.y - 960) * depth - 960)


def compose(items: list[Draw], cam: Cam, bg=(243, 230, 200)) -> Image.Image:
    frame = Image.new("RGBA", (W, H), bg + (255,))
    for it in items:
        # part image pixels -> local units: subtract pivot, divide by R
        m = cam.matrix(it.depth) @ it.m @ S(1 / R) @ T(-it.part.pivot[0], -it.part.pivot[1])
        inv = np.linalg.inv(m)
        layer = it.part.img.transform((W, H), Image.AFFINE, tuple(inv[:2].ravel()), resample=Image.BICUBIC)
        if it.alpha < 1:
            a = layer.getchannel("A").point(lambda v: int(v * it.alpha))
            layer.putalpha(a)
        frame.alpha_composite(layer)
    return frame.convert("RGB")


# ── finish: the old-cartoon pass ──────────────────────────────────────────

class Finish:
    def __init__(self, seed=7, lift=(30, 16, 10), tint=(1.02, 0.995, 0.955)):
        """lift: what black becomes (warm brown for the classic look; studio black for Okuma).
        tint: per-channel colour balance (warm for classic; neutral for Okuma)."""
        self.lift, self.tint = np.array(lift, np.float32), np.array(tint, np.float32)
        rng = np.random.default_rng(seed)
        # slow mottling for flat fills: a low-res noise field, upscaled, drifting over time
        self.mottle = [np.asarray(Image.fromarray((rng.random((24, 14)) * 255).astype(np.uint8))
                                  .resize((W, H), Image.BICUBIC), np.float32) / 255 - 0.5 for _ in range(2)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
        self.vignette = np.clip(1 - 0.32 * d ** 2.2, 0.55, 1)[..., None]
        self.rng = np.random.default_rng(seed + 1)

    def __call__(self, img: Image.Image, t: float) -> Image.Image:
        # soften the ink about 1 px, then unsharp (radius 5, 60%) so each stroke gets a faint pale rim
        img = img.filter(ImageFilter.GaussianBlur(0.7)).filter(ImageFilter.UnsharpMask(5, 60, 0))
        # colour bleeds more than brightness, 2 px off-register
        ycc = img.convert("YCbCr")
        y, cb, cr = ycc.split()
        cb = cb.filter(ImageFilter.GaussianBlur(2.2)).transform(img.size, Image.AFFINE, (1, 0, -2, 0, 1, 0))
        cr = cr.filter(ImageFilter.GaussianBlur(2.2)).transform(img.size, Image.AFFINE, (1, 0, 2, 0, 1, 1))
        img = Image.merge("YCbCr", (y, cb, cr)).convert("RGB")
        a = np.asarray(img, np.float32)
        # slow, slight mottling on flat fills
        k = 0.5 + 0.5 * math.sin(t * 0.6)
        m = self.mottle[0] * (1 - k) + self.mottle[1] * k
        a *= (1 + 0.035 * m)[..., None]
        # gentle bloom
        bright = np.clip(a - 200, 0, 255)
        bloom = np.asarray(Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)), np.float32)
        a += bloom * 0.35
        # warm tone, blacks lifted to deep brown
        a = a * self.tint
        a = self.lift + a * (1 - self.lift / 255)
        a *= self.vignette
        # fine grain in brightness only
        g = self.rng.normal(0, 3.2, (H, W)).astype(np.float32)
        a += g[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ── captions ──────────────────────────────────────────────────────────────

def _font(size):
    for f in ("fonts/Nunito-Black.ttf", "C:/Windows/Fonts/ARLRDBD.TTF"):
        p = Path(__file__).parent / f if not f.startswith("C:") else Path(f)
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


FONT = None


def caption(img: Image.Image, text: str, age_frames: int, y=1430):
    """Bold rounded yellow with a dark outline, lower middle. Arrives dim for 3 frames, then full."""
    global FONT
    if not text:
        return img
    FONT = FONT or _font(92)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lines = text.split("\n")
    yy = y
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=FONT, stroke_width=10)
        x = (W - (bb[2] - bb[0])) / 2
        d.text((x + 4, yy + 7), ln, font=FONT, fill=CAPTION_INK + (150,), stroke_width=10, stroke_fill=CAPTION_INK + (150,))
        d.text((x, yy), ln, font=FONT, fill=YELLOW + (255,), stroke_width=10, stroke_fill=CAPTION_INK + (255,))
        yy += (bb[3] - bb[1]) + 6
    if age_frames < 3:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * 0.45)))
    out = img.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


# ── encode ────────────────────────────────────────────────────────────────

class Encoder:
    """Pipes raw frames into ffmpeg: libx264, CRF 17, 1080x1920, 30 fps."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)],
            stdin=subprocess.PIPE)

    def write(self, img: Image.Image):
        self.p.stdin.write(img.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg failed")


# ── motion helpers ────────────────────────────────────────────────────────

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def spring(t, freq=2.6, decay=6.5):
    """0 -> 1 in a snap that overshoots and settles (pose changes)."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-decay * t) * math.cos(2 * math.pi * freq * t)


def pulse(t, amp=0.05, decay=9.0, freq=4.0):
    """A one-off bump that rings out (head pops on an expression change)."""
    if t < 0:
        return 0.0
    return amp * math.exp(-decay * t) * math.cos(2 * math.pi * freq * t)
