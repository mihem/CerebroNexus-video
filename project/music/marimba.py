"""marimba.py <out.wav> : music of the long and the short version (own composition), D major. VERSION=long or short.

Long: 120 beats per minute, one bar = 2 s. Bar 0 is the moment when the brain in the logo lights up (19.31 s).
Scenes in bars: figure -8, "static" -2.5, logo -1.7, NexusBuilder 4, built app 8, tour 9, linked views 14,
flying cells 15.6, genes 18, T cells 21, brain sections 24.5, speed 30.4, sharing 33.5, end card 35.7.
Short: 123 beats per minute; brain 2.14 s, linked views bar 4, flying cells 5, speed 7, sharing 10, last chord 13.
If scenes move, adapt HIT, LEN, and the bars."""

import os, sys
import sampler

SHORT = os.environ.get("VERSION") == "short"
HIT = 2.14 if SHORT else 19.31
sampler.LEN = 30.0 if SHORT else 98.0
from sampler import *

B = Beat(123 if SHORT else 120, 41, HIT)
r = B.r
last = 13 if SHORT else 38
C = dict(
    D=(38, [50, 57, 62, 66, 69]),
    AC=(37, [52, 57, 61, 64, 69]),
    Bm=(35, [47, 54, 62, 66, 69]),
    G=(43, [50, 55, 62, 66, 71]),
    A=(33, [52, 57, 61, 64, 69]),
    Em=(40, [52, 55, 59, 66, 71]),
    Fm=(42, [49, 54, 57, 64, 69]),
)
seq = {-9: "D", -8: "D", -7: "Bm", -6: "Bm", -5: "G", -4: "Em", -3: "A", -2: "D", -1: "A"}
seq.update(
    enumerate(
        "D D Bm Bm G G A A D D Bm Bm Em G Bm G Em A D D Bm Bm G A G A Fm Bm G A D AC Bm G D Bm G A D".split()
    )
)
m1, m2, m3 = Bus("marimba", 3), Bus("marimba", 8), Bus("marimba", 12)
bz = Bus("basspizz", 4)
vb = Bus("vibes", 6)
pd, pc, kk, no = Bus(), Bus(), Bus(), Bus()
if SHORT:
    seq = {-1: "A"}
    seq.update(enumerate("D D Bm G D G A D AC Bm G Em A".split()))
q0, q1, f0, f1, b2, b16, bcl = (
    (5, 7, 7, 10, 1, 2, 7) if SHORT else (14, 18, 30, 34, 2, 4, 24)
)  # first bar and end of the quiet and the fast part; start of marimba 2, fast shaker, claps
UP = (
    ([0, 4, 5, 7, 9, 12], [0.06, 0.1, 0.0, 0.18, 0.18, 0.1])
    if SHORT
    else ([0, 8, 14, 18, 30, 33, 36], [0.02, 0.08, 0.0, 0.1, 0.18, 0.18, 0.05])
)
quiet = lambda b: q0 <= b < q1  # linked views and flying cells: no drums
fast = lambda b: f0 <= b < f1
for b in range(min(seq), last):
    root, v = C[seq[b]]
    up = float(np.interp(b, *UP))
    if b == -3:
        pat = [(0, 1), (0.5, 2), (1, 3), (1.5, 4)]  # stops at "static"
    elif b == -2:
        pat = [
            (1, 1),
            (1.5, 2),
            (2, 3),
            (2.5, 1),
            (3, 2),
            (3.5, 3),
        ]  # comes back when the panels start to move
    else:
        pat = [
            (i / 2, k)
            for i, k in enumerate([1, 2, 3, 1, 2, 4, 3, 2] if b % 2 == 0 else [1, 2, 3, 1, 2, 3, 4, 3])
        ]
    for q, k in pat:
        x = 0.66 if q in (0, 1.5, 3) else 0.44
        x += up if b >= 0 else (0.16 if b >= -2 else 0.1)
        m1.note(B.t(b, q) + r.normal(0, 0.004), v[k], 0.3, x, pan=-0.35, rel=0.25, even=0.4)
    if b < 0:  # opening: plucked bass and a soft tick, no drums
        if -8 <= b <= -3:
            for q, d, n in ((0, 1.2, root), (1.5, 0.8, root)):
                bz.note(B.t(b, q), n, d * B.q, 0.6, rel=0.15, even=0.5)
            for q in ((1, 3) if b > -3 else (1,)):
                B.hit(pc, "wood", B.t(b, q), 0.3, -0.2)
            for q in ((0.5, 1.5, 2.5, 3.5) if b > -3 else (0.5,)):
                B.hit(pc, "shk_u", B.t(b, q), 0.16, 0.3)
        if b >= -8 and b != -3 and b < -2:
            for m in v[1:]:
                pd.add(B.t(b) - 0.1, pad(m, 4 * B.q + 0.1, r, 1100, att=0.3, rel=0.5))
        if b == -1:
            for i in range(8):
                B.hit(pc, "shk_d" if i % 2 == 0 else "shk_u", B.t(b, i / 2), 0.1 + 0.03 * i, 0.3)
        continue
    if b >= b2 and not fast(b):
        for q, k in (
            ((0.75, 3), (1.25, 4), (2.25, 2), (2.75, 4), (3.25, 3))
            if b % 2 == 0
            else ((0.25, 4), (0.75, 3), (1.75, 4), (2.75, 2), (3.75, 3))
        ):
            m2.note(B.t(b, q) + r.normal(0, 0.004), v[k] + 12, 0.2, 0.42 + up, pan=0.4, rel=0.2, even=0.4)
    if fast(b):  # running sixteenths while the genes appear
        for i in range(16):
            m2.note(
                B.t(b, i / 4) + r.normal(0, 0.003),
                v[[1, 3, 2, 4, 3, 2, 4, 3][i % 8]] + 12,
                0.12,
                0.58 if i % 4 == 0 else 0.4 if i % 2 == 0 else 0.33,
                pan=0.4,
                rel=0.14,
                even=0.4,
            )
    for m in v[1:]:
        pd.add(B.t(b) - 0.1, pad(m, 4 * B.q + 0.1, r, 1700 if quiet(b) else 1300, att=0.3, rel=0.6))
    fifth = root + (7 if root < 40 else -5)
    bn = ((0, 0.9, root), (1.5, 0.6, root), (3, 0.5, fifth))
    if quiet(b):
        bn = ((0, 2.5, root),)
    elif fast(b):
        bn = (
            (0, 0.5, root),
            (0.5, 0.4, root),
            (1.5, 0.5, root),
            (2, 0.4, root),
            (3, 0.4, fifth),
            (3.5, 0.4, root),
        )
    elif b % 4 == 3:
        bn += ((3.5, 0.4, root + (12 if root < 40 else 0)),)
    for q, d, n in bn:
        bz.note(B.t(b, q), n, d * B.q, 0.75, rel=0.12 if not quiet(b) else 0.3, even=0.5)
    if quiet(b):
        for i in range(8):
            B.hit(pc, "shk_d" if i % 2 == 0 else "shk_u", B.t(b, i / 2), 0.1 + 0.02 * (b - q0), 0.3)
        if b == q1 - 1:
            for q, x in ((2, 0.3), (2.5, 0.36), (3, 0.42), (3.25, 0.36), (3.5, 0.5), (3.75, 0.55)):
                B.hit(pc, "caj1", B.t(b, q), x * 0.7, 0.1, 0.15)
        continue
    for q, x in ((0, 0.85), (2.5, 0.6)) if not fast(b) else ((0, 0.9), (1.5, 0.55), (2.5, 0.7)):
        B.kick(kk, B.t(b, q), x, 95, 50, 0.12, 0.35)
    for q in (1, 3):
        B.hit(pc, "wood", B.t(b, q), 0.4, -0.2)
        B.hit(pc, "caj1", B.t(b, q), 0.22 if b < q1 else 0.3 if not fast(b) else 0.36, 0.1, 0.15)
    if b >= bcl:
        for q in (1, 3):
            B.hit(pc, "clap", B.t(b, q), 0.16 if not fast(b) else 0.22, 0.05, 0.12)
    n = 16 if b >= b16 else 8
    s_ = n // 4
    for i in range(n):
        B.hit(
            pc,
            "shk_d" if i % 2 == 0 else "shk_u",
            B.t(b, i / s_),
            (0.3 if i % s_ == s_ // 2 else 0.2) if i % 2 == 0 or s_ == 2 else 0.11,
            0.3,
        )
    if b in ((3, 9) if SHORT else (3, 8, 13, 23, 29, 33)):  # small pick-up into the next part
        for q, x in ((3.25, 0.2), (3.5, 0.26), (3.75, 0.32)):
            B.hit(pc, "caj1", B.t(b, q), x, 0.15, 0.15)
for b in ((4, 7, 10) if SHORT else (4, 9, 14, 18, 24, 30, 34)):
    B.hit(pc, "tri", B.t(b), 0.17, 0.5)
# first sound with the logo card
for i, n in enumerate(() if SHORT else (62, 69, 74, 78)):
    vb.note(0.10 + 0.07 * i, n, 1.6, 0.6, pan=0.05, rel=0.7, even=0.5)
for q, k in (() if SHORT else ((2, 1), (2.5, 2), (3, 3), (3.5, 2))):
    m1.note(B.t(-10, q), C["D"][1][k], 0.3, 0.62, pan=-0.35, rel=0.25, even=0.4)
M = {
    -1: [(1, 74, 1), (2.5, 78, 0.8), (3.5, 81, 0.5)],  # one note for every panel that reaches the logo
    -8: [(2, 81, 1.5)],
    -6: [(0, 78, 1), (1, 76, 1), (2, 74, 2)],
    -4: [(2, 79, 1.5)],
    0: [(0, 86, 2)],
    1: [(2, 81, 1.5)],
    3: [(0, 78, 1), (1, 76, 1), (2, 74, 2)],
    5: [(2, 83, 1.5)],
    7: [(0, 81, 1), (1, 76, 1), (2, 73, 2)],
    9: [(0, 81, 1), (1.5, 78, 2)],
    11: [(0, 78, 1), (1, 76, 1), (2, 74, 2)],
    13: [(0, 74, 1), (1, 78, 1), (2, 83, 2)],
    14: [(0, 71, 1), (1, 74, 1), (2, 78, 2)],
    15: [(0, 74, 1), (1, 79, 1), (2, 83, 2)],
    16: [(0, 76, 1), (1, 79, 1), (2, 83, 1), (3, 86, 1)],
    17: [(0, 85, 1), (1, 81, 1), (2, 76, 2)],
    18: [(0, 78, 1), (1.5, 81, 1), (2.5, 86, 1.5)],
    19: [(1, 83, 1), (2, 81, 2)],
    21: [(0, 78, 1), (1, 76, 1), (2, 74, 2)],
    22: [(0, 83, 1.5), (1.5, 81, 1), (2.5, 79, 1.5)],
    24: [(0, 74, 1), (1.5, 79, 1), (2.5, 83, 1.5)],
    25: [(0, 81, 2)],
    26: [(0, 78, 1), (1.5, 81, 1), (2.5, 85, 1.5)],
    28: [(0, 83, 1), (1, 81, 1), (2, 79, 2)],
    29: [(0, 81, 1), (1, 83, 1), (2, 85, 2)],
    30: [(0, 86, 1), (1.5, 81, 1), (2.5, 78, 1.5)],
    31: [(0, 85, 1), (1.5, 81, 1), (2.5, 76, 1.5)],
    32: [(0, 83, 1), (1.5, 78, 1), (2.5, 74, 1.5)],
    33: [(0, 79, 1), (1, 81, 1), (2, 83, 2)],
    35: [(0, 78, 1), (1, 76, 1), (2, 74, 2)],
    36: [(1, 79, 1), (2, 83, 2)],
    37: [(0, 81, 1), (1, 76, 1), (2, 73, 2)],
}
if SHORT:
    M = {
        -1: M[-1],
        0: M[0],
        1: M[1],
        2: M[3],
        3: M[5],
        4: M[9],
        5: M[15],
        6: M[17],
        7: M[30],
        8: M[31],
        9: M[32],
        10: M[33],
        11: [(0, 83, 1), (1, 79, 1), (2, 76, 2)],
        12: M[37],
    }
for b, ns in M.items():
    for q, n, l in ns:
        vb.note(B.t(b, q), n, l * B.q, 0.6 if b != -1 else 0.7, pan=0.05, rel=0.4, even=0.5)
# last chord with the end card
e = B.t(last)
bz.note(e, 38, 2.2, 0.85, rel=0.5, even=0.5)
B.kick(kk, e, 0.8, 95, 50, 0.14, 0.35)
B.hit(pc, "tri", e, 0.2, 0.5)
for i, n in enumerate((50, 57, 62, 66, 69, 74)):
    m1.note(e + 0.035 * i, n, 1.6, 0.7, pan=-0.35 + 0.1 * i, rel=0.6, even=0.4)
for i, n in enumerate((74, 78, 81, 86)):
    vb.note(e + 0.05 + 0.05 * i, n, 2.0, 0.6, pan=0.05, rel=0.8, even=0.5)
for m in C["D"][1][1:]:
    pd.add(e - 0.05, pad(m, 1.6, r, 1200, att=0.2, rel=1.2))
for b, l in (((0, 1.9), (7, 1.6)) if SHORT else ((0, 2.8), (18, 2.0), (30, 1.6))):
    riser(no, r, B.t(b), l)
master(
    mix(
        [
            ("marimba 1", m1.b, -22.5, 0.16),
            ("marimba 2", m2.b, -25.5, 0.2),
            ("bass", bz.b, -23.5, 0.06),
            ("pad", B.duck(filt(pd.b, "highpass", 160), 0.3), -31, 0.2),
            ("vibes", vb.b, -26.5, 0.28),
            ("kick", kk.b, -26, 0.02),
            ("percussion", filt(pc.b, "highpass", 250), -31, 0.12),
            ("air", no.b, -44, 0.2),
        ],
        room(11, 1.1, 0.012, 0.6),
    ),
    sys.argv[1],
    fade=1.2,
)
