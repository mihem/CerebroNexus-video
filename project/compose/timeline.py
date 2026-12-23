"""Order, length, camera, and data credits of the scenes of the long and the short version.

voice: (line in voice/script.json, start of each phrase in seconds after the scene start; None = natural pause)
part:  which word of the progress bar is lit (0 Build, 1 Explore, 2 Publish, None = no bar)
VERSION=long (98 s) or VERSION=short (30 s, only lines of the long one)"""

import os
from base import FPS, marks, seq

VERSION = os.environ.get("VERSION", "long")
X10 = "10x Genomics, CC BY 4.0"
mb, nb = marks("builder2")
ml, nl = marks("linked")
mg, ng = marks("genes")
ma, na = marks("allen")
mz, nz = marks("allenz")
mr, nr = marks("ren")
_, nu = marks("built")
mt, nt = marks("tour")


def parts(P):
    """start of every part in seconds"""
    c = [0]
    for p in P:
        c.append(c[-1] + p[2])
    return [x / FPS for x in c]


def fl(cy):
    """camera on the full width of the page"""
    return (720, cy, 1440)


# which part of a recording is shown in how many pictures: (from, to, number of pictures)
B = [
    (4, mb["drop"], 36),
    (mb["load"], mb["conf"], 16),
    (mb["conf"], mb["points"], 34),
    (mb["points"], mb["image"], 18),
    (mb["image"], mb["flipped"], 22),
    (mb["flipped"], mb["scaled"], 38),
    (mb["scaled"], mb["aligned"], 38),
    (mb["aligned"], mb["finish"] - 22, 14),
    (mb["build"] - 4, mb["building"], 20),
    (mb["building"], mb["done"] + 8, 26),
]
b = parts(B)
e = 0.001  # just before
G = [
    (4, mg["Rgs9"], 26),
    (mg["Rgs9"], mg["Kcng2"], 28),
    (mg["Kcng2"], mg["Nell1"], 28),
    (mg["Nell1"], mg["composite"], 42),
    (mg["composite"], ng, 86),
]
g = parts(G)
Z = [
    (12, mz["zoom"], 32),
    (mz["zoom"], mz["pan"], 40),
    (mz["pan"], mz["reset"], 52),
    (mz["reset"] + 8, mz["enlarge"] - 4, 34),
    (mz["enlarge"] - 4, mz["enlarge"], 14),
    (mz["enlarge"], mz["large"], 26),
    (mz["large"], nz, 74),
]
z = parts(Z)
T = [
    (6, mt["overview"], 96),
    (mt["overview"], mt["geneExpression"], 46),
    (mt["geneExpression"], mt["immune_repertoire"], 42),
    (mt["immune_repertoire"] + 3, mt["data"], 40),
    (mt["data"], mt["loaded"], 19),
    (mt["loaded"] + 3, mt["spatial"], 11),
    (mt["spatial"], nt, 62),
]
tt = parts(T)
LS = ml["lasso"]
SE = ml["selected"]


scenes = [
    dict(kind="title", n=96, part=None),
    dict(
        kind="paper",
        n=400,
        voice=("hook", [0.35]),
        part=None,
        credit="Data: Xenium Prime 5K mouse brain, " + X10 + "; COVID-19 atlas, Ren et al. 2021",
    ),
    dict(kind="flow", n=344, voice=("name", [1.9, 5.25]), part=None, credit=""),
    dict(
        kind="app",
        name="builder2",
        vh=1000,
        rows=seq("builder2", B),
        part=0,
        voice=("build", [0.3, b[4] + 0.1, b[8] - 0.35, None]),
        cam=[
            (0,) + fl(349),
            (b[1] - e,) + fl(349),
            (b[1], 400, 200, 800),
            (b[2] - e, 400, 200, 800),
            (b[2], 850, 255, 1080),
            (b[3] - e, 850, 250, 1060),
            (b[3], 880, 370, 1120),
            (b[4] - e, 880, 370, 1120),
            (b[4], 875, 480, 1130),
            (b[7] + 0.15, 875, 480, 1130),
            (b[8] - e, 850, 470, 1060),
            (b[8], 800, 560, 1160),
            (b[10], 800, 560, 1160),
        ],
        credit="Visium mouse brain, " + X10,
        fast=[(b[1], b[2]), (b[9], b[10])],
        file=(0, B[0][2] / FPS),
    ),
    dict(
        kind="app",
        name="built",
        rows=seq("built", [(8, nu, 58)]),
        part=0,
        cam=[(0,) + fl(440), (0.4,) + fl(440), (1.9, 800, 470, 1280)],
        credit="Visium mouse brain, " + X10,
    ),
    dict(
        kind="site",
        name="tour",
        rows=seq("tour", T),
        part=1,
        voice=("tour", [0.45, tt[1] - 0.05, tt[2] - 0.05, tt[3] - 0.1, tt[6] - 0.1]),
        credit=[
            (0, tt[5], "COVID-19 atlas, Ren et al. 2021"),
            (tt[5], 99, "Xenium Prime 5K mouse brain, " + X10),
        ],
    ),
    dict(
        kind="app",
        name="linked",
        rows=seq("linked", [(LS - 24, LS, 40), (LS, SE, 52), (SE, SE + 6, 16)]),
        part=1,
        voice=("linked", [0.05, None, 3.4]),
        cam=[
            (0,) + fl(500),
            (0.25,) + fl(500),
            (1.2, 420, 560, 840),
            (2.2, 420, 560, 840),
            (3.6, 380, 545, 760),
        ],
        credit="Xenium Prime 5K mouse brain, " + X10,
    ),
    dict(kind="fly", n=116, part=1, credit="Xenium Prime 5K mouse brain, " + X10),
    dict(
        kind="app",
        name="linked",
        rows=seq("linked", [(SE + 16, SE + 90, 50)]),
        part=1,
        cam=[(0,) + fl(500), (0.3,) + fl(500), (1.7, 1060, 550, 760)],
        credit="Xenium Prime 5K mouse brain, " + X10,
    ),
    dict(
        kind="app",
        name="genes",
        rows=seq("genes", G),
        part=1,
        voice=("genes", [0.9, g[4] - 0.15]),
        cam=[(0,) + fl(349), (g[4],) + fl(349), (g[4] + 0.9,) + fl(461), (g[5], 700, 470, 1290)],
        credit="Xenium Prime 5K mouse brain, " + X10,
    ),
    dict(
        kind="app",
        name="ren",
        rows=seq("ren", [(14, nr - 32, 196)]),
        part=1,
        voice=("tcr", [0.1, None, None, None]),
        cam=[
            (0,) + fl(461),
            (0.2,) + fl(461),
            (1.4, 440, 480, 880),
            (3.3, 440, 480, 880),
            (4.4,) + fl(461),
            (4.8,) + fl(461),
            (6.4, 960, 500, 960),
        ],
        credit="1.46 million cells, COVID-19 atlas, Ren et al. 2021",
    ),
    dict(
        kind="app",
        name="allen",
        rows=seq("allen", [(36, na - 26, 104)]),
        part=1,
        voice=("allen", [0.45, 3.75, 3.13 + z[3] + 0.3]),
        cam=[(0,) + fl(405), (3.1, 720, 430, 1360)],
        credit="MERFISH, Allen Brain Cell Atlas, Yao et al. 2023, CC BY-NC 4.0",
    ),
    dict(
        kind="app",
        name="allenz",
        vh=960,
        rows=seq("allenz", Z),
        part=1,
        cam=[
            (0, 840, 293, 1200),
            (0.6, 840, 293, 1200),
            (z[1] + 0.05, 840, 582, 1200),
            (z[3], 840, 582, 1200),
            (z[3] + 1.05, 610, 444, 780),
            (z[5] + 0.1, 610, 444, 780),
            (z[6] + 0.4, 860, 640, 1200),
        ],
        credit="MERFISH, Allen Brain Cell Atlas, Yao et al. 2023, CC BY-NC 4.0",
    ),
    dict(
        kind="speed",
        n=198,
        t0=250,
        part=1,
        voice=("speed", [0.1, None, None]),
        cam=[(0,) + fl(461), (5.3,) + fl(461)],
        credit="COVID-19 atlas, Ren et al. 2021",
        note="Recorded in real time on a desktop PC (Intel Core i7-7700)",
    ),
    dict(
        kind="share",
        n=140,
        part=2,
        voice=("share", [0.35, None]),
        credit="",
        note="On your own server, with optional login for unpublished data",
    ),
    dict(kind="end", n=216, voice=("end", [0.35, 1.95, None, None]), part=None),
]


if VERSION == "short":
    # starts when the logo is already there; "skip" starts a scene later, "take" uses only some phrases of a line
    by = {(q["kind"], q.get("name")): q for q in reversed(scenes)}
    S_ = lambda k, nme=None, **w: dict(by[k, nme], part=None, **w)
    scenes = [
        S_("flow", n=294, skip=1.15, voice=("name", [1.75, 4.95])),
        S_("app", "linked"),
        S_("fly", n=108),
        S_("speed", n=204),
        S_("share", n=84, voice=("share", [0.35]), take=(0, 1)),
        S_("end", n=152, voice=("end", [0.3, None, None]), take=(1, 4)),
    ]


XF = 10  # pictures of overlap between two scenes
pos = 0
for s in scenes:
    s["n"] = s.get("n") or len(s["rows"])
    s["start"] = pos
    pos += s["n"] - XF
TOTAL = pos + XF
