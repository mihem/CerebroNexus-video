"""catchy.py <out.wav> : music of the square version (own composition, same instruments as marimba.py), 128 beats per minute, D major.

Bars as in compose/catchy.py: 0, .5, 1 three questions; 1.5 "Link"; 2 brain lights up (drop); 3 cells; 5 T cells;
7 brain sections; 8.5 speed; 10 code; 12 end card with one chord per word."""

import sys
import sampler

sampler.LEN = 25.34
from sampler import *

B = Beat(128, 51)
r = B.r
Q_ = B.q
C = dict(
    D=(38, [50, 57, 62, 66, 69]),
    AC=(37, [52, 57, 61, 64, 69]),
    Bm=(35, [47, 54, 62, 66, 69]),
    G=(43, [50, 55, 62, 66, 71]),
    A=(33, [52, 57, 61, 64, 69]),
    Em=(40, [52, 55, 59, 66, 71]),
    Fm=(42, [49, 54, 57, 64, 69]),
)
seq = "D D D Bm G D Bm G Em A Bm G".split()  # bars 0 to 11
m1, m2, m3, vb, bz = (
    Bus("marimba", 3),
    Bus("marimba", 8),
    Bus("marimba", 12),
    Bus("vibes", 6),
    Bus("basspizz", 4),
)
pd, pc, kk, no, sb = Bus(), Bus(), Bus(), Bus(), Bus()
at = lambda b, q=0.0: max(0.012, B.t(b, q))


def stab(b, q, ch, x=0.9, l=0.5):
    """all together: a chord like an exclamation mark"""
    root, v = C[ch]
    t = at(b, q)
    for i, n in enumerate([v[1], v[2], v[3], v[4], v[2] + 12]):
        m1.note(t + 0.004 * i, n, l, x * 0.8, pan=-0.35 + 0.1 * i, rel=0.3, even=0.4)
    for i, n in enumerate((v[3] + 12, v[4] + 12)):
        vb.note(t, n, l * 1.4, x * 0.65, pan=0.1 + 0.2 * i, rel=0.4, even=0.5)
    bz.note(t, root, l, x * 0.9, rel=0.2, even=0.5)
    sb.add(t, bass(root + (12 if root < 36 else 0), min(l, 0.4), 0.8 * x))
    B.kick(kk, t, x, 100, 48, 0.14, 0.35)
    B.hit(pc, "clap", t, 0.4 * x, 0.0, 0.2)
    B.hit(pc, "caj1", t, 0.4 * x, 0.1, 0.2)


# three questions: hit, then a small answer of the marimba that climbs from question to question
for k, (b, q, ch) in enumerate(((0, 0, "D"), (0, 2, "Bm"), (1, 0, "G"))):
    stab(b, q, ch, 0.8 + 0.06 * k)
    v = C[ch][1]
    for j, (qq, n) in enumerate(((0.5, v[2]), (0.75, v[3]), (1.0, v[4]), (1.5, v[3] + 12 * (k > 0)))):
        m2.note(at(b, q + qq), n + 12, 0.14, 0.5 + 0.05 * k, pan=0.35, rel=0.16, even=0.4)
    for i in range(1, 8):
        B.hit(pc, "shk_d" if i % 2 == 0 else "shk_u", at(b, q + i / 4), 0.16 + 0.03 * k, 0.3)
    B.hit(pc, "wood", at(b, q + 1), 0.34, -0.2)
# "Link" "it" "all.": climbing run into the drop
for i in range(8):
    n = [57, 61, 64, 69, 73, 76, 81, 85][i]
    m1.note(at(1, 2 + i / 4), n, 0.13, 0.5 + 0.045 * i, pan=-0.4 + 0.1 * i, rel=0.15, even=0.4)
    B.hit(pc, "caj1" if i % 2 else "shk_d", at(1, 2 + i / 4), 0.2 + 0.05 * i, 0.1, 0.12)
for q in (2, 3):
    bz.note(at(1, q), 45, 0.3, 0.85, rel=0.15, even=0.5)
    B.hit(pc, "clap", at(1, q), 0.3, 0, 0.15)
# groove. Every scene has its own pattern, so that nothing is just a loop
P1 = {
    0: [(0, 1), (0.75, 3), (1.5, 4), (2, 2), (2.75, 3), (3.5, 4)],
    1: [(0, 1), (0.75, 2), (1.5, 4), (2.25, 3), (3, 2), (3.5, 3)],
}
LEAD = {
    2: [(0, 86, 1), (1.5, 81, 0.5), (2, 83, 0.5), (2.5, 86, 1.2)],
    3: [(0.5, 78, 0.5), (1, 81, 0.5), (1.5, 78, 0.5), (2.5, 74, 1)],
    4: [(0, 74, 0.5), (0.5, 79, 0.5), (1, 83, 0.5), (1.5, 86, 0.5), (2, 88, 0.5), (2.5, 86, 1.2)],
    5: [(0.5, 78, 0.5), (1, 81, 0.5), (1.5, 86, 1), (3, 81, 0.8)],
    6: [(0, 83, 0.5), (0.75, 81, 0.5), (1.5, 78, 0.8), (2.5, 81, 0.5), (3, 83, 0.8)],
    7: [(0, 79, 0.4), (0.75, 83, 0.4), (1.5, 86, 0.8), (2.75, 83, 0.4), (3.25, 86, 0.6)],
    8: [(0, 83, 0.5), (1, 79, 0.5), (2, 88, 0.4), (2.75, 86, 0.4), (3.5, 83, 0.4)],
    9: [(0, 85, 0.4), (0.75, 81, 0.4), (1.5, 85, 0.4), (2.25, 88, 0.8), (3.5, 85, 0.4)],
    10: [(0, 86, 1), (1.5, 83, 0.5), (2.5, 81, 0.5), (3, 78, 0.8)],
    11: [(0, 79, 0.5), (0.5, 83, 0.5), (1, 86, 1), (2, 85, 0.5), (2.5, 83, 0.5), (3, 81, 0.8)],
}
for b in range(2, 12):
    root, v = C[seq[b]]
    root2, v2 = C["A"] if b == 11 else (root, v)
    fly = b == 4
    run = b in (7, 8, 9)
    calm = b == 10
    for m in v[1:]:
        pd.add(at(b) - 0.02, pad(m, 4 * Q_ + 0.05, r, 2200 if fly else 1500, att=0.12, rel=0.35))
    for q, k in P1[b % 2]:
        vv = v2 if q >= 2 else v
        m1.note(
            at(b, q) + r.normal(0, 0.003),
            vv[k],
            0.25,
            0.72 if q in (0, 1.5) else 0.58,
            pan=-0.38,
            rel=0.22,
            even=0.4,
        )
    st = 16 if run or fly else 8
    for i in range(st):
        q = i * 4 / st
        vv = v2 if q >= 2 else v
        k = ([1, 2, 3, 4, 2, 3, 4, 3] if not fly else [0, 1, 2, 3, 1, 2, 3, 4])[i % 8]
        up = 12 + (12 if fly and i >= 8 else 0)
        if st == 8 and i in (0, 4):
            continue
        m2.note(
            at(b, q) + r.normal(0, 0.003),
            vv[k] + up,
            0.12,
            (0.62 if i % 4 == 0 else 0.42) + (0.02 * i if fly else 0),
            pan=0.42 if not fly else -0.6 + 1.2 * i / 15,
            rel=0.14,
            even=0.4,
        )
    for q, n, l in LEAD[b]:
        vb.note(at(b, q), n, l * Q_, 0.72, pan=0.08, rel=0.3, even=0.5)
        m3.note(at(b, q), n - 12, l * Q_, 0.6, pan=-0.05, rel=0.2, even=0.4)
    if fly:  # the cells are in the air: no drums, then a short build-up
        bz.note(at(b), root, 3.4 * Q_, 0.8, rel=0.4, even=0.5)
        for q, x in ((2, 0.25), (2.5, 0.32), (3, 0.4), (3.25, 0.4), (3.5, 0.5), (3.75, 0.55)):
            B.hit(pc, "caj1", at(b, q), x, 0.1, 0.14)
        for i in range(16):
            B.hit(pc, "shk_d" if i % 2 == 0 else "shk_u", at(b, i / 4), 0.1 + 0.014 * i, 0.3)
        continue
    rr = lambda q: root2 if q >= 2 else root
    for q, l, x in (
        ((0, 0.6, 1), (0.75, 0.4, 0.75), (1.5, 0.6, 0.9), (2.5, 0.4, 0.85), (3, 0.35, 0.75), (3.5, 0.35, 0.8))
        if not calm
        else ((0, 1.2, 1), (2, 1.2, 0.9))
    ):
        bz.note(
            at(b, q), rr(q) + (12 if q == 3.5 and rr(q) < 40 else 0), l * Q_, 0.85 * x, rel=0.12, even=0.5
        )
        sb.add(at(b, q), bass(rr(q) + (12 if rr(q) < 36 else 0), l * Q_ * 0.8, 0.6 * x))
    for q, x in ((0, 1), (1.5, 0.7), (2.5, 0.85)) if not calm else ((0, 0.9), (2.5, 0.6)):
        B.kick(kk, at(b, q), x, 104, 48, 0.13, 0.4)
    if run:
        B.kick(kk, at(b, 3.25), 0.5, 104, 48, 0.11, 0.4)
    for q in (1, 3):
        B.hit(pc, "clap", at(b, q), 0.5 if not calm else 0.3, 0.04, 0.18)
        B.hit(pc, "caj1", at(b, q), 0.34, 0.1, 0.16)
    for i in range(16):
        B.hit(
            pc,
            "shk_d" if i % 2 == 0 else "shk_u",
            at(b, i / 4),
            (0.34 if i % 4 == 2 else 0.2 if i % 2 == 0 else 0.12),
            0.32,
        )
    for q in (0.75, 2.25):
        B.hit(pc, "wood", at(b, q), 0.26, -0.3)
    if b in (2, 6, 9, 11):
        for q, x in ((3.25, 0.28), (3.5, 0.36), (3.75, 0.44)):
            B.hit(pc, "caj1", at(b, q), x, 0.15, 0.14)
for b, q in ((2, 0), (5, 0), (7, 0), (8, 2), (10, 0)):
    B.hit(pc, "tri", at(b, q), 0.2, 0.5)
# end card: Build. Explore. Publish.
stab(12, 0, "G", 0.85, 0.3)
stab(12, 1, "A", 0.92, 0.3)
stab(12, 2, "D", 1.0, 1.6)
for i in range(4):
    m2.note(at(12, 1.5 + i * 0.125), [69, 73, 76, 81][i], 0.1, 0.5, pan=0.3, rel=0.12, even=0.4)
e = at(12, 2)
for i, n in enumerate((74, 78, 81, 86, 90)):
    m3.note(e + 0.055 * i, n, 1.2, 0.6, pan=-0.4 + 0.2 * i, rel=0.6, even=0.4)
vb.note(e, 86, 1.6, 0.7, rel=0.8, even=0.5)
B.hit(pc, "tri", e, 0.24, 0.5)
for m in C["D"][1][1:]:
    pd.add(e - 0.03, pad(m, 1.2, r, 1500, att=0.1, rel=1.0))
for b, l in ((2, 0.9), (3, 0.5), (5, 1.0), (7, 0.5), (8.5, 0.35), (10, 0.5), (12, 0.6)):
    riser(no, r, B.t(int(b), (b % 1) * 4), l)
master(
    mix(
        [
            ("marimba 1", m1.b, -21.5, 0.12),
            ("marimba 2", m2.b, -25, 0.16),
            ("lead vibes", vb.b, -25, 0.22),
            ("lead marimba", m3.b, -25.5, 0.14),
            ("double bass", bz.b, -23.5, 0.04),
            ("bass", B.duck(sb.b, 0.4, 0.1), -26, 0),
            ("pad", B.duck(filt(pd.b, "highpass", 180), 0.45), -31, 0.15),
            ("kick", kk.b, -22.5, 0.0),
            ("percussion", filt(pc.b, "highpass", 220), -26.5, 0.1),
            ("air", no.b, -40, 0.2),
        ],
        room(11, 0.9, 0.01, 0.55),
    ),
    sys.argv[1],
    fade=0.9,
)
