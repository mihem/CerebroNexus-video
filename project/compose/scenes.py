"""One function per kind of scene; every function draws picture i of its scene s."""

import csv, gzip
import numpy as np
from base import *
from timeline import TOTAL, scenes

VOICE = os.environ.get("VOICE", "af_heart")
PH = json.load(open(f"{ROOT}/voice/clips/{VOICE}/phrases.json"))


# --- voice and subtitles
def place(s):
    """start of every spoken phrase of a scene: at the time given in the timeline, but never before the phrase before it has ended"""
    key, at = s["voice"]
    o = []
    free = 0
    k0, k1 = s.get("take", (0, 99))  # "take": only these phrases of the line
    for j, (k, p) in enumerate(list(enumerate(PH[key]))[k0:k1]):
        w = at[j] if j < len(at) else None
        t = free + (PH[key][k - 1]["pause"] if j else 0) if w is None else max(w, free + (0.08 if j else 0))
        o.append(dict(file=f"{key}_{k}.wav", t=t, dur=p["dur"], text=p["text"]))
        free = t + p["dur"]
    return o


CUES = []
SUBS = []
for s in scenes:
    if s.get("voice"):
        c = place(s)
        T0 = s["start"] / FPS - s.get("skip", 0)
        CUES += [dict(x, t=round(x["t"] + T0, 3), scene=s["kind"]) for x in c]
        cur = []
        for k, x in enumerate(c):  # subtitles: whole sentences
            cur.append(x)
            if (
                x["text"][-1] in ".?!"
                or (k + 1 < len(c) and c[k + 1]["text"].startswith("including "))
                or (x["text"][-1] == ":" and sum(len(q["text"]) + 1 for q in c) > 95)
            ):  # long sentences are shown in two parts
                if s["kind"] != "end":
                    SUBS.append(
                        [
                            T0 + cur[0]["t"] - 0.12,
                            T0 + x["t"] + x["dur"] + 0.45,
                            " ".join(q["text"] for q in cur),
                        ]
                    )
                cur = []
for a, b_ in zip(CUES, CUES[1:]):  # two lines must never run into each other
    if a["file"].rsplit("_", 1)[0] != b_["file"].rsplit("_", 1)[0] and b_["t"] - a["t"] - a["dur"] < 0.25:
        raise SystemExit(
            f"{VOICE}: '{a['text']}' ends less than 0.25 s before '{b_['text']}': make the scene longer or speak faster"
        )
assert CUES[-1]["t"] + CUES[-1]["dur"] < TOTAL / FPS - 0.5
for k, a in enumerate(SUBS):
    # stay a little longer than the voice, for people who watch without sound
    a[1] = min(a[1] + 2.2, SUBS[k + 1][0] - 0.02 if k + 1 < len(SUBS) else scenes[-1]["start"] / FPS)


def subtitle(im, T, y, maxw=W - 128, size=44):
    for a, b_, txt in SUBS:
        if a <= T <= b_:
            z = size
            while font(z, "Medium").getlength(txt) > maxw:
                z -= 1
            blend_text(im, (64, y), txt, font(z, "Medium"), INK, min(ez((T - a) / 0.18), ez((b_ - T) / 0.15)))


def band(im, s, t, n):
    """lower part of the picture: progress line, subtitle, note, data credit"""
    d = ImageDraw.Draw(im)
    T = s["start"] / FPS + t
    d.rectangle([0, AH, W, H], fill=NAVY)
    d.rectangle([0, AH, W, AH + 3], fill=LINE)
    d.rectangle([0, AH, int(W * min(1, T * FPS / TOTAL)), AH + 3], fill=ORG)
    subtitle(im, T, AH + 66)
    y = AH + 122
    f = font(23, "SemiBold")
    if s.get("part") is not None:
        x = 64
        for k, w in enumerate(("Build", "Explore", "Publish")):
            on = k == s["part"]
            d.text((x, y), w, font=f, fill=ORG if on else MUTED, anchor="ls")
            x += f.getlength(w) + 16
            if k < 2:
                d.line([x, y - 8, x + 54, y - 8], fill=ORG if k < s["part"] else LINE, width=3)
                x += 70
    if s.get("note"):
        d.text(
            (520 if s.get("part") is not None else 64, y),
            s["note"],
            font=font(23, "Regular"),
            fill=SOFT,
            anchor="ls",
        )
    c = s.get("credit", "")
    c = c if isinstance(c, str) else next((q for a, b_, q in c if a <= t < b_), "")
    d.text((W - 60, y), c, font=font(21, "Regular"), fill=MUTED, anchor="rs")
    return im


# --- recorded app
def file_img():
    """the file that is dragged into NexusBuilder"""
    k = 3
    im = Image.new("RGBA", (330 * k, 120 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(
        [4 * k, 4 * k, 324 * k, 82 * k], 14 * k, fill=(255, 255, 255, 245), outline=ORG, width=3 * k
    )
    d.polygon(
        [(22 * k, 20 * k), (44 * k, 20 * k), (56 * k, 32 * k), (56 * k, 66 * k), (22 * k, 66 * k)], fill=ORG
    )
    d.polygon([(44 * k, 20 * k), (56 * k, 32 * k), (44 * k, 32 * k)], fill=(255, 205, 160))
    d.text(
        (68 * k, 43 * k),
        "mouse_brain_visium.rds",
        font=font(20 * k, "SemiBold"),
        fill=(30, 30, 30),
        anchor="lm",
    )
    return im.resize((330, 120), Image.LANCZOS)


FILE = None


def app(s, i):
    """recorded app page with camera, mouse pointer, and click ring"""
    global FILE
    t = i / FPS
    VH = s.get("vh", 810)
    row = s["rows"][min(i, len(s["rows"]) - 1)]
    src = Image.open(f"{FOOT}/{s['name']}/{int(row[0]):05d}.jpg")
    K = src.width / 1440
    cx, cy, w = cam(s["cam"], t)
    h = w / ASP
    x0 = min(max(cx - w / 2, 0), 1440 - w)
    y0 = min(max(cy - h / 2, 0), VH - h)
    view = src.resize((W, AH), Image.LANCZOS, box=(x0 * K, y0 * K, (x0 + w) * K, (y0 + h) * K)).convert("RGB")
    im = Image.new("RGB", (W, H), NAVY)
    im.paste(view, (0, 0))
    z = W / w
    px, py = (row[1] - x0) * z, (row[2] - y0) * z
    if s.get("file") and s["file"][0] <= t < s["file"][1]:
        FILE = FILE or file_img()
        im.paste(FILE, (int(px) + 18, int(py) + 22), FILE)
    # click / drag ring
    if row[3]:
        o = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        ImageDraw.Draw(o).ellipse(
            [24, 24, 96, 96], fill=(240, 122, 30, 70), outline=(240, 122, 30, 230), width=5
        )
        im.paste(o, (int(px) - 60, int(py) - 60), o)
    if py < AH - 4:
        im.paste(CUR, (int(px) - 3, int(py) - 3), CUR)
    d = ImageDraw.Draw(im)
    for a, b in s.get("fast", []):
        if a <= t < b:
            d.rounded_rectangle([W - 210, 26, W - 30, 74], 24, fill=NAVY)
            d.polygon([(W - 188, 39), (W - 172, 50), (W - 188, 61)], fill=ORG)
            d.polygon([(W - 172, 39), (W - 156, 50), (W - 172, 61)], fill=ORG)
            d.text((W - 146, 50), "sped up", font=font(24, "Medium"), fill=INK, anchor="lm")
    return band(im, s, t, s["n"])


_speed = None


def speed_log():
    """pictures and events of the real-time recording; a new plot counts from the moment the page itself reported it"""
    global _speed
    if _speed is None:
        _speed = json.load(open(f"{FOOT}/speed/log.json"))
        F = _speed["frames"]
        im0 = lambda n: np.asarray(
            Image.open(f"{FOOT}/speed/{n:05d}.jpg").convert("RGB").resize((360, 202)).crop((0, 60, 330, 202)),
            float,
        )
        IM = [im0(r[0]) for r in F]
        for r in F:
            r.append(r[2])
        for e in _speed["events"]:  # show the recolored plot at the moment the page itself reported it
            tt = e["t"] + e["ch"][-1]
            b0 = max(k for k, r in enumerate(F) if r[2] <= e["t"] + 60)
            k = next(k for k in range(b0 + 1, len(F)) if np.abs(IM[k] - IM[b0]).mean() > 1.5)
            F[k][3] = tt
            for q in range(b0 + 1, k):
                F[q][3] = min(F[q][3], tt - 1)
    return _speed


def speed(s, i):
    """gene after gene in real time, with a stopwatch"""
    log = speed_log()
    t = i / FPS
    ms = t * 1000 + s["t0"]
    f = [r for r in log["frames"] if r[3] <= ms] or log["frames"][:1]
    src = Image.open(f"{FOOT}/speed/{f[-1][0]:05d}.jpg")
    K = src.width / 1440
    cx, cy, w = cam(s["cam"], t)
    h = w / ASP
    x0 = min(max(cx - w / 2, 0), 1440 - w)
    y0 = min(max(cy - h / 2, 0), 810 - h)
    im = Image.new("RGB", (W, H), NAVY)
    im.paste(
        src.resize((W, AH), Image.LANCZOS, box=(x0 * K, y0 * K, (x0 + w) * K, (y0 + h) * K)).convert("RGB"),
        (0, 0),
    )
    band(im, s, t, s["n"])
    d = ImageDraw.Draw(im)
    ev = [e for e in log["events"] if e["t"] <= ms]
    X, Y = W - 560, AH - 250
    d.rounded_rectangle([X, Y, X + 500, Y + 200], 26, fill=NAVY)
    d.ellipse([X + 34, Y + 30, X + 50, Y + 46], fill=(230, 60, 50))
    d.text((X + 62, Y + 38), "real time", font=font(26, "Medium"), fill=SOFT, anchor="lm")
    if ev:
        e = ev[-1]
        T = e["ch"][-1]
        q = min(ms - e["t"], T)
        done = ms - e["t"] >= T
        d.text((X + 34, Y + 128), e["g"], font=font(54, "SemiBold"), fill=INK, anchor="lm")
        d.text(
            (X + 466, Y + 128),
            f"{q/1000:.1f} s" if not done else f"{math.ceil(T/100)/10:.1f} s",
            font=font(70, "Bold"),
            fill=ORG if done else INK,
            anchor="rm",
        )
    else:
        d.text((X + 34, Y + 128), "Choose a gene", font=font(44, "SemiBold"), fill=INK, anchor="lm")
    return im


_sh = None


def share_assets():
    """laptop, its base, and phone"""
    k = 2
    lap = Image.open(A + "/demo_lap.png").convert("RGB")
    ph = Image.open(A + "/demo_phone.png").convert("RGB")
    LW = 1060
    LH = round(LW * lap.height / lap.width)
    bar = 46
    L = Image.new("RGBA", ((LW + 40) * k, (LH + bar + 40) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle([0, 0, (LW + 40) * k, (LH + bar + 40) * k], 26 * k, fill=(16, 22, 32, 255))
    d.rounded_rectangle(
        [20 * k, 20 * k, (LW + 20) * k, (20 + bar + 20) * k], 10 * k, fill=(233, 236, 241, 255)
    )
    for q, c in enumerate([(237, 106, 94), (245, 191, 79), (98, 197, 84)]):
        d.ellipse([(38 + q * 22) * k, (37) * k, (50 + q * 22) * k, (49) * k], fill=c)
    d.rounded_rectangle([120 * k, 28 * k, (LW - 60) * k, 58 * k], 15 * k, fill=(255, 255, 255, 255))
    d.text(
        (142 * k, 43 * k),
        "osmzhlab.uni-muenster.de/shiny/demo",
        font=font(18 * k, "Medium"),
        fill=(40, 48, 60),
        anchor="lm",
    )
    L.paste(lap.resize((LW * k, LH * k), Image.LANCZOS), (20 * k, (20 + bar) * k))
    L = L.resize((LW + 40, LH + bar + 40), Image.LANCZOS)
    base = Image.new("RGBA", ((LW + 240) * k, 34 * k), (0, 0, 0, 0))
    ImageDraw.Draw(base).rounded_rectangle(
        [0, -20 * k, (LW + 240) * k, 30 * k], 16 * k, fill=(200, 207, 217, 255)
    )
    base = base.resize((LW + 240, 34), Image.LANCZOS)
    PW = 290
    PH = round(PW * ph.height / ph.width)
    P = Image.new("RGBA", ((PW + 24) * k, (PH + 24) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(P)
    d.rounded_rectangle(
        [0, 0, (PW + 24) * k - 1, (PH + 24) * k - 1],
        44 * k,
        fill=(16, 22, 32, 255),
        outline=(200, 207, 217, 255),
        width=3 * k,
    )
    mk = Image.new("L", (PW * k, PH * k), 0)
    ImageDraw.Draw(mk).rounded_rectangle([0, 0, PW * k - 1, PH * k - 1], 33 * k, fill=255)
    P.paste(ph.resize((PW * k, PH * k), Image.LANCZOS), (12 * k, 12 * k), mk)
    P = P.resize((PW + 24, PH + 24), Image.LANCZOS)
    return L, base, P


def share(s, i):
    """public demo on laptop and phone"""
    global _sh
    if _sh is None:
        _sh = share_assets()
    L, B, P = _sh
    t = i / FPS
    im = Image.new("RGB", (W, H), (236, 239, 244))
    e = ez(t / 0.7)
    lx = (W - L.width) // 2 - 150
    ly = int(AH - L.height - 52 + (1 - e) * 60)
    im.paste(L, (lx, ly), L)
    im.paste(B, (lx - 100, ly + L.height - 4), B)
    e2 = ez((t - 0.8) / 0.8)
    px = lx + L.width - 60
    py = int(AH - P.height - 36 + (1 - e2) * (P.height + 80))
    im.paste(P, (px, py), P)
    return band(im, s, t, s["n"])


# --- cells of the Xenium section, colors as in the app
_c = None


def cells():
    global _c
    if _c is None:
        r = list(csv.DictReader(gzip.open(A + "/xenium_cells.csv.gz", "rt")))
        v = lambda k: np.array([float(q[k]) if q[k] not in ("NA", "") else np.nan for q in r])
        u = np.c_[v("ux"), v("uy"), v("sx"), v("sy")]
        ok = ~np.isnan(u).any(1)
        pal = json.load(open(A + "/xenium_colors.json"))
        col = np.array([pal.get(q["cluster"], (120, 120, 140)) for q in r], float)
        sel = np.zeros(len(r), bool)
        sel[json.load(open(A + "/xenium_selected.json"))] = True
        _c = u[ok], col[ok], sel[ok]
    return _c


def fit(xy, box):
    """scale points into box (x0,y0,x1,y1), y upwards, same scale in x and y"""
    lo, hi = xy.min(0), xy.max(0)
    k = min((box[2] - box[0]) / (hi[0] - lo[0]), (box[3] - box[1]) / (hi[1] - lo[1]))
    w = (hi - lo) * k
    x = box[0] + ((box[2] - box[0]) - w[0]) / 2 + (xy[:, 0] - lo[0]) * k
    y = box[3] - ((box[3] - box[1]) - w[1]) / 2 - (xy[:, 1] - lo[1]) * k
    return np.c_[x, y]


def fit2(xy, box):
    lo, hi = xy.min(0), xy.max(0)
    return np.c_[
        box[0] + (xy[:, 0] - lo[0]) / (hi[0] - lo[0]) * (box[2] - box[0]),
        box[3] - (xy[:, 1] - lo[1]) / (hi[1] - lo[1]) * (box[3] - box[1]),
    ]


def splat(img, xy, col, r=1.4, a=1.0):
    """soft round dots, drawn into a float picture (h,w,3) in the given order"""
    R = int(math.ceil(r + 0.5))
    ix = np.floor(xy).astype(int)
    fr = xy - ix
    col = np.broadcast_to(np.asarray(col, float), (len(xy), 3))
    h, w = img.shape[:2]
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            m = np.clip(r + 0.5 - np.hypot(dx + 0.5 - fr[:, 0], dy + 0.5 - fr[:, 1]), 0, 1) * a
            k = m > 0
            X, Y = ix[k, 0] + dx, ix[k, 1] + dy
            q = (X >= 0) & (Y >= 0) & (X < w) & (Y < h)
            X, Y, mm, cc = X[q], Y[q], m[k][q][:, None], col[k][q]
            img[Y, X] = img[Y, X] * (1 - mm) + cc * mm


# --- opening: a printed figure with three kinds of data that cannot be explored
def wt(key, k, word):
    """seconds from the start of phrase k until this word is spoken"""
    W_ = PH[key][k]["words"]
    return next((w[1] for w in W_ if w[0].lower() == word), None) or next(
        w[1] for w in W_ if w[0].lower().startswith(word)
    )  # the exact word first: "gene" is not "generate"


_pn = None


def panels():
    """the three panels of the printed figure, from real data: UMAP and tissue of the Xenium section, clonal expansion of the COVID-19 atlas"""
    global _pn
    if _pn is None:
        c, col, _ = cells()
        o = np.random.default_rng(1).permutation(len(c))
        a = np.full((330, 342, 3), 255.0)
        splat(a, fit2(c[o, :2], (8, 8, 334, 322)), col[o] * 0.95, 0.62)
        b = np.full((330, 342, 3), 255.0)
        splat(b, fit(c[o, 2:], (4, 30, 338, 300)), col[o] * 0.95, 0.62)
        L, m = load("ren")
        im = Image.open(f"{FOOT}/ren/{L[14][0]:05d}.jpg").convert("RGB")
        K = im.width / 1440
        e = Image.new("RGB", (342, 330), (255, 255, 255))
        e.paste(
            im.crop((int(738 * K), int(262 * K), int(1346 * K), int(756 * K))).resize(
                (334, 272), Image.LANCZOS
            ),
            (4, 28),
        )
        _pn = [
            Image.fromarray(q.clip(0, 255).astype("uint8")).resize((456, 440), Image.BICUBIC) for q in (a, b)
        ] + [
            e.resize((456, 440), Image.BICUBIC)
        ]  # small pictures, as in print
    return _pn


PX = (62, 552, 1042)
PY = 238
NAMES = ("Gene expression", "Spatial", "Immune receptors")
_pp = _pg = None


def paper_page():
    PW, PHH = 1560, 1300
    p = Image.new("RGB", (PW, PHH), (253, 253, 251))
    d = ImageDraw.Draw(p)
    bar = lambda x, y, w, h, g: d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=(g, g, g + 2))
    r = np.random.default_rng(4)
    bar(62, 62, 980, 30, 62)
    bar(62, 110, 640, 30, 62)
    d.rectangle([40, 168, 1520, 712], fill=(255, 255, 255), outline=(208, 211, 216), width=2)
    for k, (x, q, nme) in enumerate(zip(PX, panels(), NAMES)):
        p.paste(q, (x, PY))
        d.text((x + 4, 214), "abc"[k], font=font(34, "Bold"), fill=(40, 42, 48), anchor="ls")
        d.text((x + 36, 214), nme, font=font(28, "SemiBold"), fill=(60, 62, 68), anchor="ls")
    d.text((44, 752), "Figure 1", font=font(26, "Bold"), fill=(60, 62, 68), anchor="ls")
    bar(160, 736, 1300, 13, 170)
    bar(44, 772, 900, 13, 190)
    for x in (44, 798):
        for k in range(14):
            bar(x, 826 + k * 33, int(716 if (k + 1) % 6 else 716 * r.uniform(0.35, 0.75)), 13, 196)
    return p


KCOL = ((101, 198, 236), (246, 177, 87), (213, 11, 82))
KTXT = (
    (101, 198, 236),
    (246, 177, 87),
    (245, 92, 140),
)  # colors of the three lines in the logo: gene expression, tissue, immune receptors; lighter red for text on dark ground


def but():
    return next(k for k, p in enumerate(PH["hook"]) if p["text"].startswith("But"))


PAGE = next((s for s in scenes if s["kind"] == "paper"), dict(kind="paper", n=400, voice=("hook", [0.35])))


def paper_view(s, t):
    """left edge, top edge and zoom of the camera over the page"""
    T2 = place(s)[but()]["t"]
    q = ez((t - T2 + 0.5) / 1.6)
    zf = 1 + 0.12 * ez(t / 0.7) * ez(t / 4) + 0.13 * q
    w = W / zf
    h = AH / zf
    return min(max(960 - w / 2, 0), W - w), min(max(470 + q * 10 - h / 2, 0), 1500 - h), zf


def paper(s, i):
    global _pp, _pg
    if _pp is None:
        _pp = paper_page()
        _pg = Image.blend(_pp.convert("L").convert("RGB"), Image.new("RGB", _pp.size, (214, 217, 222)), 0.22)
    t = i / FPS
    im = Image.new("RGB", (W, H), (222, 227, 234))
    c = place(s)
    at = lambda w: next(
        c[k]["t"] + wt("hook", k, w)
        for k, p in enumerate(PH["hook"])
        if any(x[0].lower() == w for x in p["words"])
    )
    g = [at("gene"), at("spatial"), at("immune")]
    T2 = c[but()]["t"]
    TS = at("static")
    k = ez(t / 0.7)
    x0, y0, zf = paper_view(s, t)
    w = W / zf
    h = AH / zf
    bg = Image.new("RGB", (W, 1500), (222, 227, 234))
    sh = Image.new("L", (W, 1500), 0)
    ImageDraw.Draw(sh).rectangle([186, int(66 + (1 - k) * 60), 1746, 1500], fill=70)
    bg.paste((120, 130, 145), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    Y0 = int(54 + (1 - k) * 60)
    pg = _pp
    lit = min(1, max(0, (t - g[0] + 0.1) / 0.25)) * (
        1 - ez((t - T2 + 0.15) / 0.4)
    )  # the spoken panel is lit in its color of the logo, the others step back
    if lit > 0:
        on = [ez((t - x + 0.1) / 0.25) for x in g] + [0]
        cur = [on[j] * (1 - 0.72 * on[j + 1]) for j in range(3)]
        pg = _pp.copy()
        wh = Image.new("RGB", (484, 528), (255, 255, 255))
        for j, x in enumerate(PX):
            bx = (x - 14, 176)
            pt = pg.crop((bx[0], bx[1], bx[0] + 484, bx[1] + 528))
            pg.paste(Image.blend(pt, wh, 0.62 * lit * (1 - max(cur[j], 0.0 if not on[j] else 0.45))), bx)
            if cur[j] * lit > 0.03:
                ov = Image.new("RGBA", (484, 528), (0, 0, 0, 0))
                ImageDraw.Draw(ov).rounded_rectangle(
                    [3, 3, 480, 524],
                    16,
                    outline=KCOL[j] + (int(255 * max(0, (cur[j] - 0.28) / 0.72) * lit),),
                    width=8,
                )
                pg.paste(ov, bx, ov)
    al3 = ez((t - at("multimodal") + 0.1) / 0.35) * (
        1 - ez((t - g[0] + 0.3) / 0.35)
    )  # "multimodal": all three frames at once
    if al3 > 0.02:
        pg = pg.copy()
        for j, x in enumerate(PX):
            ov = Image.new("RGBA", (484, 528), (0, 0, 0, 0))
            ImageDraw.Draw(ov).rounded_rectangle(
                [3, 3, 480, 524], 16, outline=KCOL[j] + (int(255 * al3),), width=8
            )
            pg.paste(ov, (x - 14, 176), ov)
    gr = ez((t - TS + 0.05) / 0.6)  # "static": the figure loses its color
    if gr > 0:
        pg = Image.blend(pg, _pg, gr)
    bg.paste(pg, (180, Y0))
    im.paste(bg.resize((W, AH), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), (0, 0))
    K = [
        (0, 1000, 985),
        (T2 - 0.7, 1000, 985),
        (T2 + 0.1, 520, 560),
        (T2 + 0.5, 520, 560),
        (T2 + 0.95, 1010, 520),
        (T2 + 1.1, 1010, 520),
    ]
    mx, my = K[-1][1:]  # the pointer clicks and tries to select cells, nothing happens
    for a, b_ in zip(K, K[1:]):
        if a[0] <= t <= b_[0]:
            v = ez((t - a[0]) / (b_[0] - a[0]))
            mx, my = a[1] + (b_[1] - a[1]) * v, a[2] + (b_[2] - a[2]) * v
            break
    if t > T2 + 1.1:
        v = min(1, (t - T2 - 1.1) / 1.2)
        th = 2 * math.pi * v
        mx, my = 1010 + 74 * (1 - math.cos(th)), 520 + 62 * math.sin(th)
    px, py = (mx - x0) * zf, (my - y0) * zf
    for c0 in (T2 + 0.12, T2 + 0.4, T2 + 1.05, T2 + 2.35):
        v = (t - c0) / 0.32
        if 0 <= v < 1:
            R = int(16 + 34 * v)
            o = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
            ImageDraw.Draw(o).ellipse(
                [60 - R, 60 - R, 60 + R, 60 + R], outline=(70, 80, 95, int(210 * (1 - v))), width=5
            )
            im.paste(o, (int(px) - 60, int(py) - 60), o)
    if py < AH - 4:
        im.paste(CUR, (int(px) - 3, int(py) - 3), CUR)
    return band(im, s, t, s["n"])


# --- the logo in gray, whose parts get their color one after another
# Places in the logo in units of a 480 x 552 picture, whatever the real size of assets/logo.png: x0, y0, x1, y1.
# Adapt them here if the logo changes and check with ./make.sh still long 17.9 18.6 19.2 19.8
LG_SYM = ((36, 240, 204, 314), (308, 239, 454, 311), (174, 398, 304, 482))
LG_LINE = (
    ((60, 143, 151, 240),),
    ((325, 143, 415, 239),),
    ((222, 240, 254, 262), (204, 262, 262, 424), (196, 320, 262, 400)),
)  # symbols and their lines: gene expression, tissue, immune receptors
LG_NODE = ((138, 156), (337, 156), (238, 254))
LG_BRAIN = (238, 158, 100, 106)  # where the lines reach the brain; center and radii of the brain
_lg = None
LGW, LGH = 480, 552


def logo_parts():
    global _lg
    if _lg is None:
        z = 2
        l = LOGO.resize((LGW * z, LGH * z), Image.LANCZOS)
        a = np.asarray(l, dtype=np.float32)
        c = a[..., :3]
        mx, mn = c.max(2), c.min(2)
        sat = (mx - mn) / np.maximum(mx, 1)
        hh, ww = mx.shape
        Y, X = np.mgrid[0:hh, 0:ww] / z
        lum = 0.55 * (c @ np.array([0.30, 0.59, 0.11], np.float32)) + 0.45 * mx
        g = (lum * (1 - 0.25 * np.clip(sat * 1.6 - 0.5, 0, 1)))[..., None] * np.array(
            [0.93, 1.0, 1.08], np.float32
        )
        bgm = np.clip((60 - np.abs(c - np.array(NAVY)).sum(2)) / 30, 0, 1)[..., None]
        wh = np.clip((sat - 0.05) / 0.12, 0, 1)[..., None]
        g = g * wh + c * (1 - wh)
        g = g * (1 - bgm) + c * bgm  # the dark ground stays as it is
        who = np.zeros((hh, ww), int)
        pr = np.zeros((hh, ww), np.float32)
        box = lambda b: (X >= b[0]) & (X < b[2]) & (Y >= b[1]) & (Y < b[3])
        m = ((X - LG_BRAIN[0]) / LG_BRAIN[2]) ** 2 + ((Y - LG_BRAIN[1]) / LG_BRAIN[3]) ** 2 < 1
        who[m] = 4
        dd = np.min([np.hypot(X - x, Y - y) for x, y in LG_NODE], 0)
        pr[m] = dd[m] / dd[m].max()
        for k in range(3):
            m = box(LG_SYM[k])
            who[m] = k + 1
            pr[m] = 0
            y0 = min(b[1] for b in LG_LINE[k])
            y1 = max(b[3] for b in LG_LINE[k])
            for b in LG_LINE[k]:
                m = box(b) & (
                    (who == 0) | (who == 4) | ((who == 3) & (np.hypot(X - 235, Y - 407) < 16))
                    if k == 2
                    else (who == 0) | (who == 4)
                )
                who[m] = k + 1
                pr[m] = 0.2 + 0.8 * (y1 - Y[m]) / (y1 - y0)  # the color runs along the line up to the brain
        gl = []
        for k in range(1, 5):
            v = (
                (c * (who == k)[..., None] * np.clip(sat * 2 - 0.3, 0, 1)[..., None] * (1 - bgm))
                .clip(0, 255)
                .astype("uint8")
            )
            gl.append(np.asarray(Image.fromarray(v).filter(ImageFilter.GaussianBlur(17)), dtype=np.float32))
        _lg = c, g, a[..., 3], who, pr, gl
    return _lg


def logo_lit(w, glow):
    """w, glow: four numbers 0 to 1 for gene expression, tissue, immune receptors, brain"""
    c, g, al, who, pr, gl = logo_parts()
    q = np.array([0.0, *w])[who]
    k = np.where(who == 0, 1, np.clip((q * 1.25 - pr) / 0.25, 0, 1))[..., None].astype(np.float32)
    o = g + (c - g) * k
    for v, l in zip(glow, gl):
        if v > 0.01:
            o = o + l * float(v)
    return Image.fromarray(np.dstack([o.clip(0, 255), al]).astype("uint8"), "RGBA")
