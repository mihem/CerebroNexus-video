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


# --- synthesized sounds
def osc(f, n, harm, r, det=0.0):
    """one wave made of the overtones in harm"""
    ph = (r.random() + np.cumsum(np.full(n, f * 2 ** (det / 1200) / SR))) % 1
    T = 2048
    k = np.arange(1, len(harm) + 1)
    tab = (np.sin(2 * np.pi * np.outer(np.arange(T + 1) / T, k)) * harm).sum(1)
    return np.interp(ph * T, np.arange(T + 1), tab)


def pad(midi, dur, r, cut=1400, att=1.2, rel=1.6, move=0.35):
    """soft synthesized chord tone"""
    f = 440 * 2 ** ((midi - 69) / 12)
    n = int((dur + rel) * SR)
    k = np.arange(1, min(60, int(11000 / f)) + 1)
    o = np.zeros((n, 2))
    t = np.arange(n) / SR
    H1 = 1 / k * np.exp(-((k * f / cut) ** 1.3))
    H2 = 1 / k * np.exp(-((k * f / (cut * 2.3)) ** 1.3))
    l = (0.5 + 0.5 * np.sin(2 * np.pi * (t / r.uniform(6, 10) + r.random()))) * move
    for d, p in ((-9, -0.8), (-4, 0.5), (0, 0), (5, -0.4), (10, 0.8)):
        d += r.normal(0, 1)
        s = r.integers(1 << 30)
        a = osc(f, n, H1, np.random.default_rng(s), d)
        b = osc(f, n, H2, np.random.default_rng(s), d)
        y = a * (1 - l) + b * l
        o += y[:, None] * np.array([1 - max(0, p), 1 + min(0, p)])
    e = np.minimum(1, t / att) ** 1.2
    h = int(dur * SR)
    e[h:] *= np.cos(np.linspace(0, np.pi / 2, n - h)) ** 2
    return (o * e[:, None] * 0.12).astype(np.float32)


def bass(midi, dur, vel=1.0):
    """synthesized bass note"""
    f = 440 * 2 ** ((midi - 69) / 12)
    n = int((dur + 0.09) * SR)
    t = np.arange(n) / SR
    y = sum(
        a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (k - 1) * 2.2)
        for k, a in ((1, 1.0), (2, 0.55), (3, 0.32), (4, 0.18), (5, 0.09))
    )
    e = np.minimum(1, t / 0.008) * np.clip((n / SR - t) / 0.09, 0, 1)
    return np.repeat((np.tanh(y * 0.9) * e * vel * 0.4)[:, None], 2, 1).astype(np.float32)


def riser(bus, r, t1, l):
    """swelling noise that ends at t1"""
    n = int((l + 0.5) * SR)
    t = np.arange(n) / SR
    e = np.where(t < l, (t / l) ** 2.5, np.exp(-(t - l) / 0.12))
    bus.add(
        t1 - l,
        (filt(r.normal(size=(n, 2)), "bandpass", [1200, 7000], 1) * e[:, None] * 0.2).astype(np.float32),
    )


# --- tone, reverb, mix
def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def shelf(x, f, db, high=True):
    """gentle tone control: mixes in the part above or below f"""
    return x + (10 ** (db / 20) - 1) * filt(x, "highpass" if high else "lowpass", f, 1)


def kw(x):
    """rough weighting of loudness as the ear hears it"""
    return filt(shelf(x, 1500, 4), "highpass", 60)


def loud(x):
    """typical loudness of the passages where the instrument plays (K-weighted, 400 ms windows)"""
    p = (kw(x) ** 2).sum(1)
    n = int(0.4 * SR)
    m = p[: len(p) // n * n].reshape(-1, n).mean(1)
    m = m[m > m.max() * 1e-3]
    return 10 * np.log10(np.percentile(m, 80) + 1e-12)


def room(seed=7, rt=2.4, pre=0.02, bright=0.5):
    """impulse response of a hall: a few early reflections, then noise that decays faster in the high tones"""
    r = np.random.default_rng(seed)
    n = int(rt * 1.5 * SR)
    t = np.arange(n) / SR
    o = np.zeros((n + int(pre * SR), 2))
    for lo, hi, f, g in (
        (40, 300, 1.1, 0.8),
        (300, 1500, 1.0, 1.0),
        (1500, 5000, 0.7, 0.55 * bright * 2),
        (5000, 12000, 0.4, 0.3 * bright * 2),
    ):
        o[int(pre * SR) :] += (
            g
            * sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), r.normal(size=(n, 2)), axis=0)
            * np.exp(-6.9 * t / (rt * f))[:, None]
        )
    o[int(pre * SR) :] *= np.minimum(1, t / 0.03)[:, None]
    for k in range(9):
        i = int((0.007 + 0.055 * r.random()) * SR)
        o[i, k % 2] += 2.2 * (0.8**k) * (1 if r.random() > 0.5 else -1)
    return o / np.sqrt((o**2).sum(0).mean())


def mix(parts, ir, wet_hp=180):
    """parts: (name, audio, target loudness in dB, reverb share)"""
    dry = 0
    send = 0
    for n, x, db, rv in parts:
        g = 10 ** ((db - loud(x)) / 20)
        print(f"  {n:10s} gain {20*np.log10(g):+6.1f} dB  reverb {rv}")
        x = x * g
        dry = dry + x
        send = send + x * rv
    send = filt(send, "highpass", wet_hp)
    wet = np.stack(
        [fftconvolve(send[:, c] * 0.85 + send[:, 1 - c] * 0.15, ir[:, c])[: len(dry)] for c in (0, 1)], 1
    )
    return dry + wet


def master(x, path, fade=3.2):
    x = filt(x, "highpass", 32)
    mid = x.mean(1, keepdims=True)
    side = (x - x[:, ::-1]) / 2
    x = mid + filt(side, "highpass", 120)  # low tones in the middle
    p = np.sqrt(np.convolve((x**2).mean(1), np.ones(4800) / 4800, "same"))
    ref = np.percentile(p, 85)
    g = np.minimum(1, (p / ref + 1e-6) ** -0.25)
    a = np.exp(-1 / (0.15 * SR))
    g = lfilter([1 - a], [1, -a], g, zi=[a * 1.0])[0]
    x = x * g[:, None]  # slow, light compression
    n = int(LEN * SR)
    x = x[:n]
    k = int(fade * SR)
    x[-k:] *= (np.cos(np.linspace(0, np.pi / 2, k)) ** 1.5)[:, None]
    sf.write(path, x / np.abs(x).max() * 0.8, SR, subtype="FLOAT")
