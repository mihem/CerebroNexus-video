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
