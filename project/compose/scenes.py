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
