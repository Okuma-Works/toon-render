"""The Okuma CTA card: "Comment FIRST" with energy, synced to the voice.

Brand: studio black ground, the three machined plates (top plate ultramarine, a step out of line), Host Grotesk 500,
off-white text, the keyword on an ultramarine plate (ultramarine as a shape, never as text colour).
Motion: plates drop in with weight and overshoot (damped, "every move has weight"), a small camera kick on each
landing, the headline staggers up, the keyword plate punches in on the spoken word with a light sweep, a comment
bubble bounces, the light pool behind breathes.

Usage: frames = CTACard(keyword="FIRST", sub="...", hit=<keyword time in s from card start>); frames.frame(t)
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import brand  # noqa: E402
from render import ease, spring  # noqa: E402

W, H = 1080, 1920

# the mark, from logo/avatar.svg (mark units 0..100): (polygon, colour) grouped by plate, bottom to top
PLATES = [
    [([(10, 63), (46, 52), (82, 63), (46, 74)], "#C9CDD3"), ([(10, 63), (46, 74), (46, 83), (10, 72)], "#8E939B"),
     ([(46, 74), (82, 63), (82, 72), (46, 83)], "#A7ABB3")],
    [([(10, 49), (46, 38), (82, 49), (46, 60)], "#C9CDD3"), ([(10, 49), (46, 60), (46, 69), (10, 58)], "#8E939B"),
     ([(46, 60), (82, 49), (82, 58), (46, 69)], "#A7ABB3")],
    [([(20, 33), (56, 22), (92, 33), (56, 44)], "#3B5BFF"), ([(20, 33), (56, 44), (56, 53), (20, 42)], "#2236B8"),
     ([(56, 44), (92, 33), (92, 42), (56, 53)], "#2E4BE0")],
]


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=8)
def plate_img(i: int, scale: float) -> Image.Image:
    """One plate as RGBA, supersampled, at `scale` px per mark unit."""
    ss = 4
    im = Image.new("RGBA", (int(100 * scale * ss), int(100 * scale * ss)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for poly, col in PLATES[i]:
        d.polygon([(x * scale * ss, y * scale * ss) for x, y in poly], fill=_hex(col) + (255,))
    return im.resize((int(100 * scale), int(100 * scale)), Image.LANCZOS)


@lru_cache(maxsize=1)
def glow() -> Image.Image:
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((90, 300, 990, 1300), fill=brand.ULTRA + (255,))
    return g.filter(ImageFilter.GaussianBlur(170))


def keyword_plate(word: str, size: int = 190) -> Image.Image:
    """The keyword on a machined ultramarine plate: top face, darker front edge, off-white letters."""
    f = brand.font(size)
    tw = brand.tracked_width(word, f, -0.02)
    pw, ph, edge = int(tw + 120), int(size * 1.18), 26
    im = Image.new("RGBA", (pw, ph + edge), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, edge * 0.4, pw - 1, ph + edge - 1), radius=26, fill=brand.ULTRA_D + (255,))
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=26, fill=brand.ULTRA + (255,))
    d.rounded_rectangle((6, 4, pw - 7, 14), radius=6, fill=(255, 255, 255, 46))          # machined top edge catching light
    brand.tracked_text(d, (60, (ph - size * 1.02) / 2 - size * 0.06), word, f, brand.OFFWHITE + (255,), tracking=-0.02)
    return im


def bubble(size=120) -> Image.Image:
    """A comment bubble, off-white outline, three dots."""
    ss = 4
    s = size * ss
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = int(s * 0.07)
    d.rounded_rectangle((w, w, s - w, s * 0.72), radius=int(s * 0.2), outline=brand.OFFWHITE + (255,), width=w)
    d.polygon([(s * 0.26, s * 0.68), (s * 0.24, s * 0.95), (s * 0.5, s * 0.7)], fill=brand.OFFWHITE + (255,))
    for k in (0.3, 0.5, 0.7):
        r = s * 0.055
        d.ellipse((s * k - r, s * 0.37 - r, s * k + r, s * 0.37 + r), fill=brand.OFFWHITE + (255,))
    return im.resize((size, size), Image.LANCZOS)


class CTACard:
    def __init__(self, keyword="FIRST", head="Comment", sub=("We'll make the first version", "of your homepage. Free, in 48 hours."),
                 hit=1.1, length=4.6, lead=(), lead_size=None, sub_size=None):
        self.lead = tuple(lead)
        self.kw, self.head, self.sub, self.hit, self.len = keyword, head, sub, hit, length
        self.kw_img = keyword_plate(keyword)
        self.bub = bubble()
        self.hfont = brand.font(150)
        self.sfont = brand.font(50)
        self.lfont = brand.font(lead_size) if lead_size else self.sfont       # optional larger lead / sub lines
        self.subfont = brand.font(sub_size) if sub_size else self.sfont
        self.lh = int((lead_size or 50) * 1.2) if lead_size else 60
        self.sh = int((sub_size or 50) * 1.2) if sub_size else 64
        self.ffont = brand.font(40)
        self.logo = brand.logo(300)
        self.rng = np.random.default_rng(3)

    def frame(self, t: float) -> Image.Image:
        img = Image.new("RGBA", (W, H), brand.BLACK + (255,))
        # breathing ultramarine light pool, brighter on the keyword hit
        g = glow()
        a = 0.34 + 0.05 * math.sin(t * 2.4) + 0.25 * math.exp(-max(0, t - self.hit) * 3) * (t >= self.hit)
        img.alpha_composite(Image.fromarray((np.asarray(g) * np.array([1, 1, 1, a])).astype(np.uint8)))
        # camera kick on each landing
        kick = 0.0
        lands = [0.28, 0.5, 0.74, self.hit]
        for L in lands:
            if t >= L:
                kick += 9 * math.exp(-(t - L) * 11) * math.cos((t - L) * 60)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # the plates drop in, bottom to top, each landing with weight and overshoot
        sc = 5.2
        ox, oy = W / 2 - 51 * sc, 300
        for i in range(3):
            t0 = 0.02 + i * 0.23
            k = spring((t - t0) * 1.4, freq=1.6, decay=6.5) if t > t0 else 0
            if k <= 0:
                continue
            y = oy - (1 - k) * 700
            pi = plate_img(i, sc)
            if i == 2:                                     # the top plate settles a step out of line, mid-turn
                y += 0
                pi = pi.rotate(-3 * math.exp(-max(0, t - t0 - 0.3) * 4) * math.sin(t * 9), resample=Image.BICUBIC)
            layer.alpha_composite(pi, (int(ox), int(y)))
        # optional lead lines above the headline (a send-to-a-person ask), fading up under the plates
        tl = t - 0.7
        if self.lead and tl > 0:
            al = int(255 * ease(tl / 0.4))
            y = (765 if self.lfont is self.sfont else 888 - len(self.lead) * self.lh) + (1 - ease(tl / 0.4)) * 24
            for line in self.lead:
                lw = brand.tracked_width(line, self.lfont)
                brand.tracked_text(ImageDraw.Draw(layer), ((W - lw) / 2, y), line, self.lfont, brand.OFFWHITE + (al,))
                y += self.lh
        # headline: "Comment", letters staggered up
        hy = 900
        x = (W - brand.tracked_width(self.head, self.hfont)) / 2
        d = ImageDraw.Draw(layer)
        for j, ch in enumerate(self.head):
            tj = t - 0.55 - j * 0.035
            if tj <= 0:
                x += self.hfont.getlength(ch) - 0.04 * self.hfont.size
                continue
            k = spring(tj * 1.2, freq=1.8, decay=7)
            gl = Image.new("RGBA", (int(self.hfont.size * 1.4), int(self.hfont.size * 1.5)), (0, 0, 0, 0))
            ImageDraw.Draw(gl).text((0, 0), ch, font=self.hfont, fill=brand.OFFWHITE + (int(255 * min(1, tj * 6)),))
            layer.alpha_composite(gl, (int(x), int(hy + (1 - k) * 90)))
            x += self.hfont.getlength(ch) - 0.04 * self.hfont.size
        # keyword plate punches in on the spoken word, with a light sweep
        if t >= self.hit - 0.05:
            tk = t - self.hit + 0.05
            s = max(0.01, spring(tk * 1.3, freq=2.0, decay=6))
            rot = 6 * math.exp(-tk * 6) * math.sin(tk * 30)
            kp = self.kw_img
            if tk < 1.2:                                   # light sweep across the plate
                sweep = Image.new("L", kp.size, 0)
                sx = -200 + tk * (kp.width + 400) / 0.9
                ImageDraw.Draw(sweep).polygon([(sx, 0), (sx + 90, 0), (sx - 60, kp.height), (sx - 150, kp.height)], fill=120)
                sweep = Image.fromarray((np.asarray(sweep, np.uint16) * np.asarray(kp.getchannel("A"), np.uint16) // 255).astype(np.uint8))
                kp = kp.copy()
                kp.paste(Image.new("RGBA", kp.size, (255, 255, 255, 255)), (0, 0), sweep)
            kp = kp.resize((max(1, int(kp.width * s)), max(1, int(kp.height * s))), Image.BICUBIC).rotate(rot, expand=True, resample=Image.BICUBIC)
            layer.alpha_composite(kp, (int(W / 2 - kp.width / 2 + 40), int(1150 + 115 - kp.height / 2)))
            # the comment bubble pops in after the plate and keeps bouncing
            tb = tk - 0.18
            if tb > 0:
                bs = spring(tb * 1.4, freq=2.2, decay=5)
                bob = 10 * math.sin(tb * 7) * math.exp(-tb * 0.5)
                b = self.bub.resize((max(1, int(self.bub.width * bs)), max(1, int(self.bub.height * bs))), Image.BICUBIC)
                b = b.rotate(-12 + 8 * math.sin(tb * 5), expand=True, resample=Image.BICUBIC)
                bx = int(W / 2 - self.kw_img.width / 2 - 70 - b.width / 2 + 40)
                layer.alpha_composite(b, (bx, int(1150 + 40 + bob - b.height / 2)))
        # sub line and footer fade up after the hit
        ts = t - self.hit - 0.35
        if ts > 0:
            al = int(255 * ease(ts / 0.4))
            y = (1420 if self.subfont is self.sfont else 1395) + (1 - ease(ts / 0.4)) * 30
            for line in self.sub:
                lw = brand.tracked_width(line, self.subfont)
                brand.tracked_text(d, ((W - lw) / 2, y), line, self.subfont, (brand.OFFWHITE if self.subfont is not self.sfont else brand.STEEL) + (al,))
                y += self.sh
        tf = t - self.hit - 0.6
        if tf > 0:
            al = ease(tf / 0.4)
            lg = self.logo.copy()
            lg.putalpha(lg.getchannel("A").point(lambda v: int(v * al)))
            layer.alpha_composite(lg, (int(W / 2 - lg.width / 2), 1700))
        out = img.copy()
        out.alpha_composite(layer, (0, int(kick)))
        return out.convert("RGB")


if __name__ == "__main__":
    import sys
    from pathlib import Path
    from render import Encoder, FPS
    card = CTACard(hit=1.2)
    out = Path(__file__).resolve().parents[1] / "reels" / "_brand"
    if len(sys.argv) > 1 and sys.argv[1] == "video":
        enc = Encoder(out / "cta-first.mp4")
        for f in range(int(card.len * FPS)):
            enc.write(card.frame(f / FPS))
        enc.close()
        print("wrote", out / "cta-first.mp4")
    else:
        ims = [card.frame(t) for t in (0.3, 0.6, 1.3, 2.4)]
        sheet = Image.new("RGB", (W * 4 + 60, H), (40, 40, 40))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * (W + 20), 0))
        sheet.resize((sheet.width // 3, sheet.height // 3), Image.LANCZOS).save(out / "cta-contact.jpg", quality=88)
        print("wrote", out / "cta-contact.jpg")
