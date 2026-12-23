"""Shared tools of all videos: colors, fonts, recordings, camera moves, mouse pointer, logo."""

import json, math, os  # also for the scripts that import everything from here
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = ROOT + "/assets"
FOOT = os.environ.get("FOOTAGE", ROOT + "/footage")
OUT = ROOT + "/out"

# picture of 1920 x 1080; the lowest 150 pixels are the band with the subtitles
W, H, BAND, FPS = 1920, 1080, 150, 30
AH = H - BAND
ASP = W / AH

NAVY = (27, 40, 56)
INK = (255, 255, 255)
SOFT = (168, 184, 202)
ORG = (240, 122, 30)
MUTED = (118, 136, 158)
LINE = (58, 76, 98)
PURPLE = (214, 128, 255)

_fonts = {}


def font(sz, wt="SemiBold"):
    k = (sz, wt)
    if k not in _fonts:
        f = ImageFont.truetype(A + "/InterVariable.ttf", sz)
        f.set_variation_by_name(wt)
        _fonts[k] = f
    return _fonts[k]


def ez(t):
    """soft start and end: 0 to 1"""
    t = min(1, max(0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def load(n):
    """recording n: one row per picture (file, mouse x, mouse y, button) and named marks"""
    j = json.load(open(f"{FOOT}/{n}/log.json"))
    return j["log"], j["marks"]


def marks(n):
    """marks and length of recording n"""
    return load(n)[1], len(load(n)[0])


def seq(n, parts):
    """parts: (start,end,outframes). returns list of log rows"""
    L, _ = load(n)
    out = []
    for a, b, k in parts:
        for i in range(k):
            out.append(L[min(len(L) - 1, a + int(i * (b - a) / k))])
    return out


def cam(keys, t):
    """camera (center x, center y, width) at time t; keys: (time, x, y, width)"""
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            e = ez((t - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * e for p, q in zip(a[1:], b[1:]))
    return keys[-1][1:]


def cursor_img(px=46):
    k = 4
    s = px * k
    P = [(0, 0), (0, 0.78), (0.19, 0.61), (0.31, 0.90), (0.43, 0.85), (0.31, 0.565), (0.56, 0.565)]
    im = Image.new("RGBA", (int(s * 0.75), int(s * 1.05)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = s * 0.06
    pts = [(o + x * s, o + y * s) for x, y in P]
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + s * 0.03, y + s * 0.05) for x, y in pts], fill=(0, 0, 0, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(s * 0.03)))
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=(20, 20, 20, 255))
    d.line(pts + [pts[0]], fill=(255, 255, 255, 255), width=int(s * 0.05), joint="curve")
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


CUR = cursor_img()


def blend_text(im, xy, t, f, col, a, anchor="ls"):
    """text that fades in, a = 0 to 1"""
    if a <= 0 or not t:
        return
    bg = im.getpixel((int(min(im.width - 1, max(0, xy[0]))), int(min(im.height - 1, xy[1]))))[:3]
    ImageDraw.Draw(im).text(
        xy, t, font=f, fill=tuple(int(b + (c - b) * a) for b, c in zip(bg, col)), anchor=anchor
    )


LOGO = Image.open(A + "/logo.png").convert("RGBA")


def logo_at(im, cx, cy, h, a=1):
    """logo of height h around the point cx, cy"""
    l = LOGO.resize((int(LOGO.width * h / LOGO.height), int(h)), Image.LANCZOS)
    if a < 1:
        l.putalpha(l.getchannel("A").point(lambda v: int(v * a)))
    im.paste(l, (int(cx - l.width / 2), int(cy - l.height / 2)), l)
