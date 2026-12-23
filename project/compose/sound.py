"""sound.py <cues.json> <voice folder> <music.wav> <out folder> : puts the spoken phrases at their place and mixes them with the music
-> voice.wav (voice alone) and voice_music.wav (the music goes down softly under every phrase). Both -16 LUFS, peaks below -1.5 dB.
"""

import os, sys, json, subprocess, re, numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt, lfilter

SR = 48000
C = json.load(open(sys.argv[1]))
V, M, O = sys.argv[2:5]
N = int(round(C["total"] * SR))


def lufs(x):
    sf.write(O + "/_t.wav", x, SR, subtype="FLOAT")
    e = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", O + "/_t.wav", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr.split("Summary:")[1]
    return float(re.search(r"I:\s+(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])


db = lambda v: 10 ** (v / 20)
v = np.zeros(N + SR)
for q in C["cues"]:
    x, sr = sf.read(f"{V}/{q['file']}")
    x = resample_poly(x, SR // sr, 1)
    i = int(q["t"] * SR)
    assert i + len(x) <= N + SR
    v[i : i + len(x)] += x
v = v[:N]
v = sosfilt(butter(2, 75, "highpass", fs=SR, output="sos"), v)
r = np.abs(v)
a1, a2 = np.exp(-1 / (0.004 * SR)), np.exp(-1 / (0.14 * SR))
e = lfilter([1 - a2], [1, -a2], np.maximum(r, lfilter([1 - a1], [1, -a1], r)))
on = e > np.percentile(e[e > 1e-3], 20)
ref = np.percentile(e[on], 60)
g = np.minimum(1, (np.maximum(e, 1e-6) / ref) ** -0.33)
v = v * g  # gentle compression 1.5:1, evens out loud words
v = np.repeat(v[:, None], 2, 1)
v *= db(-16 - lufs(v)[0])


def finish(x, path):
    for _ in range(2):
        sf.write(O + "/_m.wav", x * db(-16 - lufs(x)[0]), SR, subtype="FLOAT")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                O + "/_m.wav",
                "-af",
                "aresample=192000,alimiter=limit=0.80:attack=3:release=90:level=false,aresample=48000",
                "-c:a",
                "pcm_f32le",
                O + "/_n.wav",
            ],
            check=True,
        )
        x = sf.read(O + "/_n.wav")[0]
    sf.write(path, x, SR, subtype="PCM_16")
    print(path, "LUFS/peak", lufs(x), "length", round(len(x) / SR, 2))


m, sr = sf.read(M, always_2d=True)
assert sr == SR
m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
m *= db(-16 - lufs(m)[0])
# music level against the voice in dB: under speech, in pauses longer than about a second
lo, hi = map(float, os.environ.get("DUCK", "-16,-6.5").split(","))
t = np.arange(N) / SR
d = np.zeros(N)
seg = []
for q in C["cues"]:
    a, b = q["t"] - 0.05, q["t"] + q["dur"]
    if seg and a - seg[-1][1] < 1.1:
        seg[-1][1] = b
    else:
        seg.append([a, b])
for a, b in seg:
    u = np.clip(np.minimum((t - a + 0.45) / 0.45, (b + 0.9 - t) / 0.9), 0, 1)
    d = np.maximum(d, u * u * (3 - 2 * u))
fade = np.clip((N / SR - t) / 2.2, 0, 1)
m = m * (fade * fade * (3 - 2 * fade))[:, None]  # the music always ends with the picture
mu = m * db(hi + (lo - hi) * d)[:, None]
finish(v, O + "/voice.wav")
finish(v + mu, O + "/voice_music.wav")
sp = np.zeros(N, bool)
for a, b in seg:
    sp[int(max(0, a) * SR) : int(b * SR)] = True
rms = lambda x: 10 * np.log10((x**2).mean() + 1e-12)
print(
    "voice over music while speaking: %.1f dB; music in pauses against speech: %.1f dB"
    % (rms(v[sp]) - rms(mu[sp]), rms(mu[~sp]) - rms(v[sp]))
)
for f in ("_t.wav", "_m.wav", "_n.wav"):
    os.remove(O + "/" + f)
