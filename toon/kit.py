"""Toon kit: hand-inked cartoon cels drawn in code (no image generators, no stock art).

Every line is a filled, variable-width polygon (Catmull-Rom smoothing, pressure swell,
tapered ends, slight wobble). Fills are flat, with jittered "hand-cut" edges. A Part is
one drawing (a head, an arm, a set layer) on its own transparent canvas with a pivot,
rendered once at 2x (supersampled 2x more) and only transformed per frame.

Style rules live in STYLE.md; this file is the mechanics.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = (23, 11, 8)            # warm sepia-black #170b08, never pure black
FINE = (77, 20, 10)          # the finest strokes, dark red #4d140a, slightly see-through
_LINE = {"ink": INK, "fine": FINE}


def set_ink(ink, fine):
    """Switch the line colours for a whole video (the Okuma brand draws in studio black + deep ultramarine).
    Scenes pass kit.ink()/kit.fine() or the constants they set; defaults follow this setting."""
    _LINE["ink"], _LINE["fine"] = tuple(ink), tuple(fine)


def ink():
    return _LINE["ink"]


def fine():
    return _LINE["fine"]
R = 2                        # parts are stored at 2x output size so the camera can push in
SS = 2                       # and drawn at 2x that again, then downsampled (anti-aliasing)


def hexrgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ── geometry ──────────────────────────────────────────────────────────────

def catmull(pts, closed=False, step=2.0) -> np.ndarray:
    """Centripetal-ish Catmull-Rom through pts, sampled about every `step` units."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 2:
        return p
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        t2, t3 = t * t, t * t * t
        seg = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                     + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        out.append(seg)
    out.append(p[-2][None] if not closed else p[1][None])
    return np.vstack(out)


def noise1(rng, n, octaves=((2.0, 1.0), (5.0, 0.45), (11.0, 0.2))) -> np.ndarray:
    """Smooth 1D noise in [-1, 1] along n samples (sum of random-phase sines)."""
    t = np.linspace(0, 1, n)
    v = np.zeros(n)
    tot = 0
    for f, a in octaves:
        v += a * np.sin(2 * math.pi * (f * t + rng.random()))
        tot += a
    return v / tot


def normals(path: np.ndarray) -> np.ndarray:
    d = np.gradient(path, axis=0)
    ln = np.linalg.norm(d, axis=1, keepdims=True)
    ln[ln == 0] = 1
    d /= ln
    return np.stack([-d[:, 1], d[:, 0]], axis=1)


def ellipse(cx, cy, rx, ry, n=24, rot=0.0, lump=0.0, rng=None) -> list:
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + (lump * (rng.random() - 0.5) if rng is not None and lump else 0)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        c, s = math.cos(rot), math.sin(rot)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def lerp(a, b, t):
    return a + (b - a) * t


# ── Part ──────────────────────────────────────────────────────────────────

@dataclass
class Part:
    """One drawing on its own transparent canvas.

    Local units = output pixels at 1080 wide. (ox, oy) is where local (0, 0) sits on the
    canvas, which is also the part's pivot unless `pivot` says otherwise.
    """
    w: float
    h: float
    ox: float
    oy: float
    seed: int = 1
    pivot: tuple | None = None
    k: float = R * SS
    img: Image.Image = field(init=False)
    masks: dict = field(default_factory=dict, init=False)

    def __post_init__(self):
        self.img = Image.new("RGBA", (int(self.w * self.k), int(self.h * self.k)), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.img)
        self.reseed(self.seed)

    # every body part redraws identically: reseed at the start of each one
    def reseed(self, seed: int):
        self.rng = np.random.default_rng(seed)

    def px(self, pts) -> list:
        p = np.asarray(pts, dtype=float)
        return [((x + self.ox) * self.k, (y + self.oy) * self.k) for x, y in p]

    def _jitter(self, pts, amt):
        p = catmull(pts, closed=True, step=3.0)
        if amt:
            nr = normals(p)
            p = p + nr * (noise1(self.rng, len(p), ((9, 1), (23, 0.5))) * amt)[:, None]
        return p

    def _inside(self, region):
        """Pixel coordinates (canvas space) inside a polygon, from its bounding box only."""
        pp = self.px(region)
        x0, y0 = max(int(min(q[0] for q in pp)), 0), max(int(min(q[1] for q in pp)), 0)
        x1, y1 = int(max(q[0] for q in pp)) + 1, int(max(q[1] for q in pp)) + 1
        m = Image.new("L", (max(x1 - x0, 1), max(y1 - y0, 1)), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in pp], fill=255)
        xs, ys = np.nonzero(np.asarray(m).T)
        return xs + x0, ys + y0

    def _mask_of(self, pts) -> Image.Image:
        m = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(m).polygon(self.px(pts), fill=255)
        return m

    def _paint(self, poly, color, alpha=255, clip: str | None = None):
        """Paint a polygon with alpha and/or a clip mask, touching only its bounding box."""
        pp = self.px(poly)
        xs = [q[0] for q in pp]; ys = [q[1] for q in pp]
        x0, y0 = max(int(min(xs)) - 2, 0), max(int(min(ys)) - 2, 0)
        x1, y1 = min(int(max(xs)) + 3, self.img.width), min(int(max(ys)) + 3, self.img.height)
        if x1 <= x0 or y1 <= y0:
            return
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in pp], fill=alpha)
        if clip is not None:
            c = self.masks[clip].crop((x0, y0, x1, y1))
            m = Image.fromarray((np.asarray(m, np.uint16) * np.asarray(c, np.uint16) // 255).astype(np.uint8))
        self.img.paste(Image.new("RGBA", m.size, tuple(color[:3]) + (255,)), (x0, y0), m)

    def mask(self, name: str, pts, jitter=0.8):
        """Remember a shape's outline so later fills can be clipped to it."""
        self.masks[name] = self._mask_of(self._jitter(pts, jitter))
        return self.masks[name]

    def fill(self, pts, color, clip: str | None = None, jitter=0.8, alpha=255, smooth=True):
        p = self._jitter(pts, jitter) if smooth else np.asarray(pts, float)
        col = (*color, alpha) if len(color) == 3 else color
        if clip is None and alpha == 255:
            self.draw.polygon(self.px(p), fill=col)
            return
        self._paint(p, col, alpha=alpha, clip=clip)

    def ink(self, pts, w=4.0, color=None, taper=(0.3, 0.3), wobble=0.7, swell=0.3, alpha=255,
            closed=False, step=1.5, clip: str | None = None):
        """A dip-pen stroke: filled polygon that swells with pressure and ends in points."""
        color = color or _LINE["ink"]
        path = catmull(pts, closed=closed, step=step)
        n = len(path)
        if n < 3:
            return
        t = np.linspace(0, 1, n)
        a, b = taper
        prof = np.ones(n)
        if a > 0:
            prof *= np.clip(t / a, 0, 1) ** 0.65
        if b > 0:
            prof *= np.clip((1 - t) / b, 0, 1) ** 0.65
        prof *= 1 + swell * noise1(self.rng, n)
        half = np.maximum(prof * w / 2, 0.15)
        nr = normals(path)
        path = path + nr * (noise1(self.rng, n, ((3, 1), (8, 0.4))) * wobble)[:, None]
        left = path + nr * half[:, None]
        right = path - nr * half[:, None]
        poly = np.vstack([left, right[::-1]])
        col = (*color, alpha)
        if clip is None and alpha == 255:
            self.draw.polygon(self.px(poly), fill=col)
        else:
            self._paint(poly, color, alpha=alpha, clip=clip)

    def outline(self, pts, w=4.0, color=None, gaps=2):
        """Ink around a closed shape in a few overlapping strokes, like a hand would."""
        color = color or _LINE["ink"]
        loop = catmull(pts, closed=True, step=3.0)
        n = len(loop)
        start = int(self.rng.random() * n)
        seg = int(n / gaps * 1.12)
        for g in range(gaps):
            i0 = (start + g * n // gaps) % n
            idx = [(i0 + j) % n for j in range(seg)]
            self.ink(loop[idx][::3], w=w * (0.9 + 0.25 * self.rng.random()), color=color,
                     taper=(0.12, 0.12), step=1.5)

    def shape(self, pts, color, name=None, w=4.0, line=True, jitter=0.8):
        """Fill + mask + outline in one go. Returns the mask name for clipped shading."""
        name = name or f"m{len(self.masks)}"
        self.mask(name, pts, jitter=jitter)
        self.fill(pts, color, clip=name, jitter=0)
        self.fill(pts, color, jitter=jitter)
        if line:
            self.outline(pts, w=w)
        return name

    def ticks(self, region: list, n=30, length=(4, 9), w=2.0, angle=None, color=None, alpha=255):
        """Short tick marks scattered inside a polygon (pores, stubble, texture). Never long hatching."""
        color = color or _LINE["ink"]
        xs, ys = self._inside(region)
        if len(xs) == 0:
            return
        for _ in range(n):
            i = int(self.rng.random() * len(xs))
            x, y = xs[i] / self.k - self.ox, ys[i] / self.k - self.oy
            ang = angle if angle is not None else self.rng.random() * math.pi
            ang += (self.rng.random() - 0.5) * 0.5
            L = lerp(length[0], length[1], self.rng.random())
            self.ink([(x, y), (x + L * math.cos(ang), y + L * math.sin(ang))], w=w, color=color,
                     taper=(0.4, 0.4), wobble=0.2, swell=0.1, alpha=alpha)

    def dots(self, region: list, n=30, r=(1.0, 2.2), color=None, alpha=255):
        color = color or _LINE["ink"]
        xs, ys = self._inside(region)
        if len(xs) == 0:
            return
        for _ in range(n):
            i = int(self.rng.random() * len(xs))
            x, y = xs[i] / self.k - self.ox, ys[i] / self.k - self.oy
            rr = lerp(r[0], r[1], self.rng.random())
            self.fill(ellipse(x, y, rr, rr * 0.85, 8), color, jitter=0, alpha=alpha, smooth=False)

    def dash_row(self, path, spacing=7, length=6, w=2.0, angle=0.9, color=None, alpha=255):
        """A row of small dashes along a path (fur, wool, knit, stitching)."""
        color = color or _LINE["ink"]
        p = catmull(path, step=1.0)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        nr = normals(p)
        for s in np.arange(spacing / 2, d[-1], spacing):
            i = int(np.searchsorted(d, s))
            i = min(i, len(p) - 1)
            base = math.atan2(nr[i][1], nr[i][0]) + angle + (self.rng.random() - 0.5) * 0.4
            x, y = p[i]
            self.ink([(x, y), (x + length * math.cos(base), y + length * math.sin(base))], w=w,
                     color=color, taper=(0.35, 0.45), wobble=0.15, swell=0.1, alpha=alpha)

    def sparkle(self, x, y, s=14, color=(255, 248, 225)):
        """One glint on a lamp, coin or blade."""
        pts = []
        for i in range(8):
            a = math.pi * i / 4
            r = s if i % 2 == 0 else s * 0.22
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
        self.fill(pts, color, jitter=0, smooth=False)

    def done(self) -> "Baked":
        im = self.img.resize((int(self.w * R), int(self.h * R)), Image.LANCZOS)
        piv = self.pivot if self.pivot is not None else (0.0, 0.0)
        return Baked(im, ((piv[0] + self.ox) * R, (piv[1] + self.oy) * R))


@dataclass
class Baked:
    """A finished part: image at R x output size, plus where its pivot sits in that image."""
    img: Image.Image
    pivot: tuple

    def blurred(self, radius: float) -> "Baked":
        return Baked(self.img.filter(ImageFilter.GaussianBlur(radius)), self.pivot)
