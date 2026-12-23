"""Square, fast version for social media (1080 x 1080, 25 s): big words, one color per scene, music, no voice.

catchy.py still <seconds ...>  -> out/stills/catchy_<seconds>.png
catchy.py video <file.mp4>

Everything is on the beat grid of music/catchy.py: 128 beats per minute, one bar = 1.875 s. T() turns bars into
seconds. If a scene in SC moves, change the same bar in the music."""

import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scenes as C
from render import write_video

N = 1080
FPS = 30
TOTAL = 760
Q = 60 / 128
T = lambda bar: bar * 4 * Q
ez = C.ez
font = C.font
WHITE = (255, 255, 255)
YEL = (255, 214, 74)
NAVY = C.NAVY
X10 = "10x Genomics, CC BY 4.0"
# start in bars, color of the ground
SC = [
    ("got0", 0, (16, 108, 160)),
    ("got1", 0.5, (196, 104, 12)),
    ("got2", 1, (184, 12, 74)),
    ("logo", 1.5, NAVY),
    ("cells", 3, (108, 58, 190)),
    ("tcells", 5, (190, 18, 82)),
    ("sections", 7, (28, 98, 206)),
    ("speed", 8.5, (204, 84, 8)),
    ("code", 10, (0, 122, 118)),
    ("end", 12, NAVY),
]


def pop(t, k=9.0, w=13.0):
    return 0 if t < 0 else 1 - math.exp(-k * t) * math.cos(w * t)  # quick, with a small overshoot


_w = {}


def word(txt, size, col):
    k = (txt, size, col)
    if k not in _w:
        f = font(size, "Black")
        im = Image.new("RGBA", (int(f.getlength(txt)) + 40, int(size * 1.5)), col + (0,))
        ImageDraw.Draw(im).text((20, int(size * 1.08)), txt, font=f, fill=col + (255,), anchor="ls")
        _w[k] = im
    return _w[k]


def scaled(im, z):
    return (
        im
        if abs(z - 1) < 0.004
        else im.resize(
            (max(1, int(im.width * z)), max(1, int(im.height * z))), Image.LANCZOS if z < 1 else Image.BICUBIC
        )
    )


def line(im, y, ws, size, t):
    """one centered line; ws: (word, color, time when it pops up). y: baseline"""
    f = lambda s: sum(font(s, "Black").getlength(w) for w, _, _ in ws) + (len(ws) - 1) * s * 0.25
    while f(size) > N - 72:
        size -= 2
    x = (N - f(size)) / 2
    for w, c, t0 in ws:
        l = font(size, "Black").getlength(w)
        p = pop(t - t0)
        if p > 0:
            q = scaled(word(w, size, c), 0.55 + 0.45 * p)
            cy = y - size * 0.36
            im.paste(
                q,
                (
                    int(x + l / 2 - q.width / 2),
                    int(cy - (size * 1.08 - size * 0.36) * (q.height / (size * 1.5))),
                ),
                q,
            )
        x += l + size * 0.25


def pill(im, y, txt, t, fg=YEL, bg=NAVY, size=32):
    p = pop(t)
    if p <= 0:
        return
    f = font(size, "Bold")
    w = int(f.getlength(txt)) + 56
    k = 2
    o = Image.new("RGBA", (w * k, 56 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    d.rounded_rectangle([0, 0, w * k - 1, 56 * k - 1], 28 * k, fill=bg + (255,))
    d.text((w * k / 2, 28 * k), txt, font=font(size * k, "Bold"), fill=fg, anchor="mm")
    o = o.resize((int(w * (0.6 + 0.4 * p)), int(56 * (0.6 + 0.4 * p))), Image.LANCZOS)
    im.paste(o, (int(N / 2 - o.width / 2), int(y - o.height / 2)), o)


def hexagon(cx, cy, r):
    return [(cx + r * math.sin(math.pi / 3 * k), cy - r * math.cos(math.pi / 3 * k)) for k in range(6)]


def ground(col, t, seed):
    """plain color with large pale hexagons, the shape of the logo"""
    im = Image.new("RGB", (N, N), col)
    o = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(o)
    a = 26 if col != NAVY else 15
    for k, (x, y, r) in enumerate(((930, 150, 330), (90, 930, 300), (80, 140, 120), (1010, 900, 170))):
        d.polygon(
            hexagon(x + 14 * math.sin(t * 0.9 + k + seed), y - 22 * t * (1 if k % 2 else -1), r), fill=a
        )
    im.paste(Image.new("RGB", (N, N), WHITE), (0, 0), o)
    return im


def credit(im, txt):
    ImageDraw.Draw(im).text(
        (N / 2, 1052),
        txt,
        font=font(21, "Medium"),
        fill=tuple(int(c + (255 - c) * 0.72) for c in im.getpixel((4, 1052))),
        anchor="ms",
    )


_m = {}


def rmask(w, h, r):
    if (w, h, r) not in _m:
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
        _m[w, h, r] = m.resize((w, h), Image.LANCZOS)
    return _m[w, h, r]


WX, WY, WW, WH = 30, 372, 1020, 640


def window(im, v, t, beat=0.0, x=WX, y=WY, r=26):
    """picture v in a rounded window that slides in from below and moves a little with the beat"""
    z = 1 + 0.016 * beat
    w, h = int(v.width * z), int(v.height * z)
    v = scaled(v, z).resize((w, h)) if z != 1 else v
    Y = int(y - (h - v.height) / 2 + (1 - min(1.0, pop(t, 8, 7))) * 420)
    X = int(x - (w - WW) / 2) if v.width >= WW else int(x)
    s = Image.new("L", (N, N), 0)
    s.paste(rmask(w, h, r).point(lambda q: int(q * 0.38)), (X, Y + 14))
    im.paste((10, 12, 24), (0, 0), s.filter(ImageFilter.GaussianBlur(16)))
    im.paste(v, (X, Y), rmask(w, h, r))


CURS = C.cursor_img(72)


def shot(name, row, cam, vh=810, cur=True, W_=WW, H_=WH):
    """crop of a recorded picture; cam=(center x, center y, width) on the 1440 px wide page"""
    src = Image.open(f"{C.FOOT}/{name}/{int(row[0]):05d}.jpg")
    K = src.width / 1440
    cx, cy, w = cam
    h = w * H_ / W_
    x0 = min(max(cx - w / 2, 0), 1440 - w)
    y0 = min(max(cy - h / 2, 0), vh - h)
    v = src.resize((W_, H_), Image.LANCZOS, box=(x0 * K, y0 * K, (x0 + w) * K, (y0 + h) * K)).convert("RGB")
    if cur:
        z = W_ / w
        px, py = (row[1] - x0) * z, (row[2] - y0) * z
        if row[3]:
            o = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
            ImageDraw.Draw(o).ellipse(
                [25, 25, 125, 125], fill=(240, 122, 30, 80), outline=(240, 122, 30, 240), width=7
            )
            v.paste(o, (int(px) - 75, int(py) - 75), o)
        v.paste(CURS, (int(px) - 4, int(py) - 4), CURS)
    return v


def rows(name, a, b, u):
    L = C.load(name)[0]
    return L[int(min(len(L) - 1, max(0, a + (b - a) * min(1, max(0, u)))))]
