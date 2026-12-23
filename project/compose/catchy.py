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


_cd = None


def cards():
    """three large cards: UMAP, tissue (Xenium section), clonal expansion (COVID-19 atlas)"""
    global _cd
    if _cd is None:
        k = 2
        w, h = 760, 600
        c, col, _ = C.cells()
        o = np.random.default_rng(1).permutation(len(c))
        r = []
        for j, f in (
            (0, lambda: C.fit2(c[o, :2], (36 * k, 36 * k, (w - 36) * k, (h - 36) * k))),
            (1, lambda: C.fit(c[o, 2:], (20 * k, 20 * k, (w - 20) * k, (h - 20) * k))),
        ):
            a = np.full((h * k, w * k, 3), 255.0)
            C.splat(a, f(), col[o] * (0.97, 0.9)[j], (1.5, 2.1)[j])
            r.append(Image.fromarray(a.clip(0, 255).astype("uint8")).resize((w, h), Image.LANCZOS))
        L = C.load("ren")[0]
        s = Image.open(f"{C.FOOT}/ren/{L[14][0]:05d}.jpg").convert("RGB")
        K = s.width / 1440
        e = Image.new("RGB", (w, h), WHITE)
        e.paste(
            s.crop((int(738 * K), int(262 * K), int(1346 * K), int(735 * K))).resize(
                (w - 40, h - 30), Image.LANCZOS
            ),
            (22, 15),
        )
        r.append(e)
        _cd = []
        for q in r:
            b = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            b.paste(q, (0, 0), rmask(w, h, 34))
            _cd.append(b)
    return _cd


ROT = (-3, 2.5, -1.5)


def got(j, t, im, tg):
    names = ("single-cell data?", "spatial?", "TCR?")
    line(im, 142, [("Got", WHITE, -0.3 if j == 0 else 0)], 120, t)
    line(im, (290, 296, 300)[j], [(names[j], YEL, -0.3 if j == 0 else 0.04)], 156 if j else 124, t)
    for q in range(j + 1):  # the cards pile up, the new one lands on top
        p = pop(tg - T(0.5 * q) + (0.12 if q == 0 else 0), 9, 11)
        z = 0.86 * (1.5 - 0.5 * p)
        c = cards()[q].rotate(ROT[q], Image.BICUBIC, expand=True)
        c = scaled(c, z)
        if p < 0.6:
            c.putalpha(c.getchannel("A").point(lambda v: int(v * min(1, max(0, p / 0.6)))))
        im.paste(c, (int(540 - c.width / 2 + (-26, 24, 0)[q]), int(672 - c.height / 2 + (-8, 8, 0)[q])), c)
    if j != 1:
        pill(im, 994, ("Gene expression", "", "or BCR")[j], t + 0.3 if j == 0 else t - 0.25)
    credit(im, "Xenium Prime 5K mouse brain, " + X10 if j < 2 else "COVID-19 atlas, Ren et al. 2021")
    return im


HX, HY, HH = 540, 655, 740


def logo(t, im, tg):
    B0 = T(2) - T(1.5)
    K = HH / C.LGH
    L = [B0 - 0.42, B0 - 0.24, B0 - 0.06]
    hump = lambda x: max(0, math.sin(math.pi * min(1, max(0, x))))
    pu = hump((t - B0) / 0.75)
    w = [ez((t - x + 0.02) / 0.3) for x in L] + [ez((t - B0 + 0.05) / 0.3)]
    gl = [max(0.9 * hump((t - x + 0.05) / 0.6), 0.8 * pu) for x in L] + [0.7 * pu]
    z = (0.8 + 0.2 * min(1.1, pop(t + 0.05))) * (1 + 0.05 * pu)
    if t >= B0:  # rays when the brain lights up
        v = min(1, (t - B0) / 0.7)
        for k in range(3):
            R = int(330 + (260 + 90 * k) * (1 - (1 - v) ** 2))
            a = int(200 * (1 - v))
            o = Image.new("RGBA", (N, N), (0, 0, 0, 0))
            ImageDraw.Draw(o).line(
                hexagon(HX, HY, R) + hexagon(HX, HY, R)[:2], fill=C.KTXT[k] + (a,), width=8, joint="curve"
            )
            im.paste(o, (0, 0), o)
    l = C.logo_lit(w, gl).resize((int(C.LGW * K * z), int(HH * z)), Image.LANCZOS)
    im.paste(l, (int(HX - l.width / 2), int(HY - l.height / 2)), l)
    for q in range(3):
        v = ez((t - L[q] + 0.42) / 0.42)
        if v < 1:
            b = C.LG_SYM[q]
            tx, ty = HX + ((b[0] + b[2]) / 2 - C.LGW / 2) * K, HY + ((b[1] + b[3]) / 2 - C.LGH / 2) * K
            s = (-300, 300, 0)[q] * ez(t / 0.2)
            x0, y0 = 540 + (-26, 24, 0)[q] + s, 672 + (0, 0, 60)[q] * ez(t / 0.2)
            z_ = (0.86 - 0.3 * ez(t / 0.2)) * (1 - 0.72 * v)
            c = scaled(cards()[q].rotate(ROT[q] * (1 - v), Image.BICUBIC, expand=True), z_)
            if v > 0.75:
                c.putalpha(c.getchannel("A").point(lambda a: int(a * (1 - v) / 0.25)))
            im.paste(
                c,
                (
                    int(x0 + (tx - x0) * v - c.width / 2),
                    int(y0 + (ty - y0) * v - 90 * math.sin(math.pi * v) - c.height / 2),
                ),
                c,
            )
    line(im, 190, [("Link", WHITE, 0), ("it", WHITE, Q), ("all.", YEL, 2 * Q)], 168, t)
    return im


_fl = None


def flight(t):
    """the 2,888 selected cells fly from the UMAP to their real place in the tissue"""
    global _fl
    if _fl is None:
        c, col, sel = C.cells()
        U = C.fit2(c[:, :2], (24, 120, 470, 560))
        S_ = C.fit(c[:, 2:], (500, 90, 1000, 600))
        g = np.zeros((WH, WW, 3)) + np.array([14, 22, 33])
        C.splat(g, U[~sel], (84, 106, 134), 0.8, 0.8)
        C.splat(g, S_[~sel], (84, 106, 134), 0.8, 0.8)
        k = np.flatnonzero(sel)
        r = np.random.default_rng(2)
        o = np.argsort(U[k, 0])
        d = np.empty(len(k))
        d[o] = np.linspace(0, 0.42, len(k))
        _fl = g, U[k], S_[k], d + r.uniform(0, 0.12, len(k)), r.normal(0, 1, (len(k), 2))
    g, U, S_, d, j = _fl
    f = g.copy()
    P = np.array((226, 140, 255))
    C.splat(f, U, P * 0.75, 1.6)
    v = np.clip((t - 0.02 - d) / 0.72, 0, 1)
    e = v * v * (3 - 2 * v)
    m = v > 0
    M = (U + S_) / 2 + np.c_[j[:, 0] * 34, -250 + j[:, 1] * 44]
    X = (1 - e)[:, None] ** 2 * U + 2 * ((1 - e) * e)[:, None] * M + (e**2)[:, None] * S_
    if m.any():
        w = np.zeros((WH // 4, WW // 4, 3))
        C.splat(w, X[m] / 4, P, 1.2, 0.5)
        w = np.asarray(
            Image.fromarray(w.clip(0, 255).astype("uint8"))
            .filter(ImageFilter.GaussianBlur(4))
            .resize((WW, WH), Image.BILINEAR),
            float,
        )
        f = f + w * (0.55 + 0.6 * max(0, math.sin(math.pi * min(1, max(0, (t - 1.2) / 0.45)))))
        C.splat(f, X[m], P, 2.1)
    im = Image.fromarray(f.clip(0, 255).astype("uint8"))
    dr = ImageDraw.Draw(im)
    dr.text((40, 62), "UMAP", font=font(38, "Bold"), fill=WHITE, anchor="ls")
    dr.text((560, 62), "Tissue", font=font(38, "Bold"), fill=WHITE, anchor="ls")
    return im


def lerp(a, b, u):
    u = ez(u)
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def cells(t, im, tg, b):
    m = C.load("linked")[1]
    h = T(1)
    line(im, 132, [("Select", WHITE, 0), ("cells.", YEL, 0.08)], 118, t)
    line(im, 258, [("See", WHITE, h), ("the", WHITE, h + 0.06), ("tissue.", YEL, h + 0.12)], 118, t)
    if t < h:
        v = shot(
            "linked",
            rows("linked", m["lasso"] - 6, m["selected"] + 5, t / (h - 0.12)),
            lerp((372, 540, 720), (410, 550, 650), t / h),
        )
        window(im, v, t + 0.1, b)
    else:
        window(im, flight(t - h), 9, b)
    pill(im, 322, "2,888 cells, linked", t - h - 0.45)
    credit(im, "Xenium Prime 5K mouse brain, " + X10)
    return im


def tcells(t, im, tg, b):
    m = C.load("ren")[1]
    n = len(C.load("ren")[0])
    h = T(1)
    line(im, 132, [("Select", WHITE, 0), ("T", YEL, 0.08), ("cells.", YEL, 0.08)], 118, t)
    line(im, 258, [("See", WHITE, h), ("their", WHITE, h + 0.06), ("clones.", YEL, h + 0.12)], 118, t)
    v = shot(
        "ren",
        (
            rows("ren", m["lasso"] - 8, m["selected"] - 1, t / (h - 0.06))
            if t < h
            else rows("ren", m["selected"], n - 32, (t - h) / 0.9)
        ),
        (
            lerp((420, 500, 800), (470, 500, 700), t / h)
            if t < h
            else (
                lerp((470, 500, 700), (780, 620, 1080), (t - h) / 0.35)
                if t < h + 0.75
                else lerp((780, 620, 1080), (850, 590, 980), (t - h - 0.75) / 1.1)
            )
        ),
        cur=t < h + 0.1,
    )
    window(im, v, t + 0.1, b)
    pill(im, 322, "Clonal expansion, linked", t - h - 0.45)
    credit(im, "1.46 million cells, COVID-19 atlas, Ren et al. 2021")
    return im


def sections(t, im, tg, b):
    n = len(C.load("allen")[0])
    m = C.load("allenz")[1]
    h = T(0.75)
    line(im, 132, [("59", YEL, 0), ("brain", WHITE, 0.06), ("sections.", WHITE, 0.12)], 118, t)
    line(im, 258, [("1", YEL, 2 * Q), ("view.", WHITE, 2 * Q + 0.06)], 118, t)
    if t < h:
        v = shot("allen", rows("allen", 36, n - 26, t / h), (720, 430, 1230), cur=False)
    else:
        u = (t - h) / (T(1.5) - h)
        v = shot(
            "allenz",
            rows("allenz", m["zoom"] - 2, m["pan"] + 34, u * 1.05),
            lerp((840, 560, 1120), (840, 560, 980), u),
            vh=960,
        )
    window(im, v, t + 0.1, b)
    pill(im, 322, "3.9 million cells", t - 2 * Q - 0.3)
    credit(im, "MERFISH, Allen Brain Cell Atlas, Yao et al. 2023, CC BY-NC 4.0")
    return im


def speed(t, im, tg, b):
    log = C.speed_log()
    line(im, 132, [("1.46", YEL, 0), ("million", WHITE, 0.06), ("cells.", WHITE, 0.12)], 118, t)
    line(
        im, 258, [("About", WHITE, 2 * Q), ("1", YEL, 2 * Q + 0.06), ("second.", WHITE, 2 * Q + 0.12)], 118, t
    )
    ms = t * 1000 + 600
    F = log["frames"]
    f = ([r for r in F if r[3] <= ms] or F[:1])[-1]
    v = shot("speed", (f[0], 0, 0, 0), (700, 560, 1090), cur=False)
    d = ImageDraw.Draw(v)
    ev = [e for e in log["events"] if e["t"] <= ms]
    X, Y = WW - 524, WH - 172
    d.rounded_rectangle([X, Y, X + 500, Y + 148], 30, fill=NAVY)
    if ev:
        e = ev[-1]
        L = e["ch"][-1]
        done = ms - e["t"] >= L
        d.text((X + 34, Y + 76), e["g"], font=font(48, "Bold"), fill=WHITE, anchor="lm")
        d.text(
            (X + 470, Y + 76),
            f"{math.ceil(L/100)/10:.1f} s" if done else f"{(ms-e['t'])/1000:.1f} s",
            font=font(88, "Black"),
            fill=YEL if done else WHITE,
            anchor="rm",
        )
    window(im, v, t + 0.1, b)
    pill(im, 322, "Recorded in real time", t - 2 * Q - 0.3)
    credit(im, "COVID-19 atlas, Ren et al. 2021. Desktop PC, Intel Core i7-7700")
    return im


_sh = None


def code(t, im, tg, b):
    global _sh
    m = C.load("builder2")[1]
    h = T(1)
    line(im, 132, [("0", YEL, 0), ("lines", WHITE, 0.06), ("of", WHITE, 0.1), ("code.", WHITE, 0.14)], 118, t)
    line(im, 258, [("1", YEL, h), ("link.", WHITE, h + 0.06)], 118, t)
    pill(im, 322, "Seurat, SingleCellExperiment, AnnData, MuData, SpatialData", t - 0.35, size=29)
    if t < h:
        window(
            im,
            shot(
                "builder2",
                rows("builder2", m["image"] + 4, m["aligned"] + 4, t / (h - 0.1)),
                lerp((830, 520, 1130), (800, 560, 1040), t / h),
                vh=1000,
            ),
            t + 0.1,
            b,
        )
        credit(im, "Visium mouse brain, " + X10)
    else:
        if _sh is None:
            L, Bs, P = C.share_assets()
            z = 0.78
            f = lambda q, z: q.resize((int(q.width * z), int(q.height * z)), Image.LANCZOS)
            _sh = f(L, z), f(Bs, z), f(P, z * 1.12)
        L, Bs, P = _sh
        u = t - h
        p = pop(u, 8, 8)
        lx = 60
        ly = int(1000 - L.height + (1 - min(p, 1.05)) * 500)
        o = im.copy()
        o.paste(L, (lx, ly), L)
        o.paste(Bs, (lx - 78, ly + L.height - 4), Bs)
        p2 = pop(u - 2 * Q + 0.1, 8, 8)
        px = N - P.width - 36
        py = int(1022 - P.height + (1 - min(p2, 1.05)) * 700)
        if p2 > 0:
            o.paste(P, (px, py), P)
        im = o
        credit(im, "Xenium Prime 5K mouse brain, " + X10)
    return im


def end(t, im, tg, b):
    h = 520 * (0.7 + 0.3 * min(1.06, pop(t + 0.08))) * (1 + 0.012 * b)
    l = C.LOGO.resize((int(h * C.LOGO.width / C.LOGO.height), int(h)), Image.LANCZOS)
    im.paste(l, (int(540 - l.width / 2), int(318 - l.height / 2)), l)
    line(im, 715, [("Build.", WHITE, 0), ("Explore.", WHITE, Q), ("Publish.", YEL, 2 * Q)], 112, t)
    pill(im, 800, "Free and open source", t - 2 * Q - 0.25, fg=NAVY, bg=YEL, size=36)
    a = ez((t - 2 * Q - 0.4) / 0.3)
    if a > 0:
        C.blend_text(im, (540, 920), "mheming.com/CerebroNexus", font(56, "Bold"), WHITE, a, "ms")
        C.blend_text(im, (540, 985), "github.com/mihem/CerebroNexus", font(34, "Medium"), C.SOFT, a, "ms")
    return im


def scene(k, tg):
    n, b0, col = SC[k]
    t = tg - T(b0)
    im = ground(col, max(0, t), k)
    ph = (tg / Q) % 2
    b = math.exp(-4.5 * ph * Q) if tg > T(3) else 0
    if n[:3] == "got":
        return got(int(n[3]), t, im, tg)
    if n == "logo":
        return logo(t, im, tg)
    return dict(cells=cells, tcells=tcells, sections=sections, speed=speed, code=code, end=end)[n](
        t, im, tg, b
    )


WIPE = 0.17


def render(f):
    tg = f / FPS
    k = max(j for j, s in enumerate(SC) if T(s[1]) <= tg + 1e-6)
    im = scene(k, tg)
    v = (tg - T(SC[k][1]) + 1 / FPS) / WIPE
    if k >= 3 and v < 1:  # the new scene opens in a growing hexagon
        old = scene_hold(k - 1, T(SC[k][1]) - 1 / FPS)
        r = int(80 + (1 - (1 - v) ** 2) * 900)
        m = Image.new("L", (N, N), 0)
        ImageDraw.Draw(m).polygon(hexagon(540, 540, r), fill=255)
        e = Image.new("L", (N, N), 0)
        ImageDraw.Draw(e).polygon(hexagon(540, 540, r + 34), fill=255)
        old.paste(YEL, (0, 0), e)
        old.paste(im, (0, 0), m)
        im = old
    return im


_ho = {}


def scene_hold(k, tg):
    if k not in _ho:
        _ho.clear()
        _ho[k] = scene(k, tg)
    return _ho[k].copy()


def raw(f):
    return render(f).tobytes()


if __name__ == "__main__":
    if sys.argv[1] == "still":
        os.makedirs(C.OUT + "/stills", exist_ok=True)
        for t in sys.argv[2:]:
            render(int(round(float(t) * FPS))).save(f"{C.OUT}/stills/catchy_{t}.png")
    else:
        write_video(sys.argv[2], (N, N), TOTAL, raw)
