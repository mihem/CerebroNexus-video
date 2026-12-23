"""Small sampler and mixer: recorded instruments (samples/), a few synthesized sounds, reverb, mixing by measured loudness."""

import json, os
import numpy as np, soundfile as sf
from scipy.ndimage import map_coordinates
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

H = os.path.dirname(os.path.abspath(__file__))
SR = 48000
LEN = 98.0  # length of the piece in seconds, set by marimba.py and catchy.py
IDX = json.load(open(H + "/samples/index.json"))
_c = {}


def load(ins, f):
    if (ins, f) not in _c:
        _c[ins, f] = sf.read(f"{H}/samples/{ins}/{f}", always_2d=True, dtype="float32")[0]
    return _c[ins, f]


def onset(ins, f):
    """seconds from the start of a recording to its real attack, so that notes fall on the beat"""
    if (ins, f, 0) not in _c:
        a = np.abs(load(ins, f)[: int(0.15 * SR)]).max(1)
        _c[ins, f, 0] = float(np.argmax(a > 0.5 * a.max())) / SR
    return _c[ins, f, 0]


def smp(n, k):
    """k-th recording of percussion instrument n"""
    f = IDX["perc"][n][k % len(IDX["perc"][n])]
    return load("perc", f)


# --- tracks and beat
class Bus:
    """one track: recorded notes of an instrument, or any other sounds"""

    def __init__(s, ins=None, seed=1):
        s.ins = ins
        s.b = np.zeros((int((LEN + 8) * SR), 2), np.float32)
        s.r = np.random.default_rng(seed)
        s.last = {}
        s.lay = sorted({q["layer"] for q in IDX[ins]}) if ins else []

    def add(s, t, x):
        i = max(0, int(t * SR))
        n = min(len(x), len(s.b) - i)
        if n > 0:
            s.b[i : i + n] += x[:n]

    def note(s, t, midi, dur, vel=0.6, pan=0.0, rel=0.3, even=0.0):
        """vel 0..1 sets loudness and which recorded touch is used; even: how far differences between the recordings are leveled"""
        q = IDX[s.ins]
        layer = s.lay[min(len(s.lay) - 1, int(np.clip(vel + s.r.normal(0, 0.025), 0, 0.999) * len(s.lay)))]
        c = [r for r in q if r["layer"] == layer] or q
        d = min(abs(r["midi"] - midi) for r in c)
        c = [r for r in c if abs(r["midi"] - midi) == d]
        if d > 4:
            c = q
            d = min(abs(r["midi"] - midi) for r in c)
            c = [r for r in c if abs(r["midi"] - midi) == d]
        k = (s.last.get(midi, -1) + 1) % len(c)
        s.last[midi] = k
        r = c[k]
        x = load(s.ins, r["file"])
        cents = r.get("cents", 0)
        ratio = 2 ** (((midi - r["midi"]) * 100 - cents + s.r.normal(0, 1)) / 1200)
        n = min(int((dur + rel * 4) * SR), int((len(x) - 4) / ratio))
        p = np.arange(n) * ratio
        xs = x[: int(n * ratio) + 8]
        y = (
            np.stack(
                [
                    map_coordinates(xs[:, min(ch, x.shape[1] - 1)], [p], order=3, mode="nearest")
                    for ch in (0, 1)
                ],
                1,
            )
            if abs(ratio - 1) > 1e-5
            else np.repeat(x[:n], 2, 1)[:, :2] if x.shape[1] == 1 else x[:n].copy()
        )
        t -= min(0.06, onset(s.ins, r["file"]) / ratio)
        e = np.ones(n)
        h = int(dur * SR)
        if h < n:
            e[h:] *= np.exp(-np.arange(n - h) / (rel * SR))
        k = min(int(0.02 * SR), n)
        e[n - k :] *= np.linspace(1, 0, k)
        med = np.median([w["rms"] for w in q if w["layer"] == r["layer"]])
        g = vel**1.5 * 10 ** (even * (med - r["rms"]) / 20)
        th = (pan + 1) * np.pi / 4
        s.add(t, (y * (e * g)[:, None] * np.array([np.cos(th), np.sin(th)]) * 2**0.5).astype(np.float32))


class Beat:
    """beats and bars, percussion; bar 0 starts at "hit" seconds"""

    def __init__(s, bpm, seed, hit=0.0):
        s.hit0 = hit
        s.q = 60 / bpm
        s.r = np.random.default_rng(seed)
        s.n = 0
        s.kicks = []

    def t(s, b, q=0.0):
        """time of beat q (0..4) in bar b"""
        return s.hit0 + (b * 4 + q) * s.q

    def hit(s, bus, n, t, v, pan=0.0, cut=None, tune=1.0):
        x = smp(n, s.n)
        s.n += 1
        m = int(len(x) / tune)
        y = np.stack(
            [np.interp(np.arange(m) * tune, np.arange(len(x)), x[:, min(c, x.shape[1] - 1)]) for c in (0, 1)],
            1,
        )
        if cut:
            k = min(len(y), int(cut * SR))
            y = (
                y[:k]
                * np.exp(-np.arange(k) / (cut * 0.45 * SR))[:, None]
                * np.minimum(1, (k - np.arange(k)) / 200)[:, None]
            )
        th = (pan + 1) * np.pi / 4
        bus.add(
            t + s.r.normal(0, 0.003),
            (y * v * (1 + s.r.normal(0, 0.06)) * np.array([np.cos(th), np.sin(th)]) * 2**0.5).astype(
                np.float32
            ),
        )

    def kick(s, bus, t, v, f0=112, f1=47, dec=0.17, click=0.25):
        n = int(0.45 * SR)
        x = np.arange(n) / SR
        ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x / 0.028)) / SR
        y = np.sin(ph) * np.exp(-x / dec) * np.minimum(1, x / 0.002)
        c = smp("caj3", s.n)[:n].mean(1)
        y[: len(c)] += c * click
        s.kicks.append((t, v))
        bus.add(t, np.repeat((np.tanh(y * 1.2) * v)[:, None], 2, 1).astype(np.float32))

    def duck(s, x, depth, rel=0.22):
        """everything breathes with the kick"""
        g = np.ones(len(x))
        for t, v in s.kicks:
            i = int(t * SR)
            m = min(int(1.2 * SR), len(x) - i)
            if m > 0:
                u = np.arange(m) / SR
                g[i : i + m] = np.minimum(
                    g[i : i + m], 1 - depth * v * np.minimum(1, u / 0.006) * np.exp(-((u / rel) ** 1.6))
                )
        return x * g[:, None]
