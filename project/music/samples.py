"""samples.py <empty folder> : downloads the recorded instruments and prepares them -> samples/<instrument>/*.flac, samples/index.json

The recordings come from two libraries of Versilian Studios, both CC0 1.0, at fixed versions. They are trimmed,
brought to 48 kHz, and their real pitch is measured, so that all instruments are in tune with each other."""

import glob, json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
from scipy.signal import resample_poly

H = os.path.dirname(os.path.abspath(__file__))
SR = 48000
REPO = dict(
    VCSL="sgossner/VCSL/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e",
    VSCO="sgossner/VSCO-2-CE/440300901dfe9275fd84e0b7763af1f8443ae62e",
)
WANT = [
    ("vibes", "VCSL", r"Vibraphone/Soft Mallets/.*wav$"),
    ("marimba", "VCSL", r"Struck Idiophones/Marimba/.*wav$"),
    ("basspizz", "VSCO", r"Strings/Solo Contrabass/Pizz/.*wav$"),
    (
        "perc",
        "VCSL",
        r"/(Mid_ShakerHighFaster|Clap_rr|Cajon_hit[13]_mp|wood_click_[mp]p|triangle1_hit_mp_muted).*wav$",
    ),
]
PERC = dict(
    shk_d="Mid_ShakerHighFaster_Down*",
    shk_u="Mid_ShakerHighFaster_Up*",
    clap="Clap_rr*",
    caj1="Cajon_hit1_mp*",
    caj3="Cajon_hit3_mp*",
    wood="wood_click_[mp]p*",
    tri="triangle1_hit_mp_muted*",
)
# pitch cannot be measured reliably
SKIP = ("BKCtbss_Pizz_E1_v1_rr1", "Marimba_hit_Outrigger_F5_soft_01")
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def download(raw):
    jobs = []
    for ins, lib, rx in WANT:
        owner, name, sha = REPO[lib].split("/")
        url = f"https://api.github.com/repos/{owner}/{name}/git/trees/{sha}?recursive=1"
        for f in json.load(urllib.request.urlopen(url))["tree"]:
            if f["type"] == "blob" and re.search(rx, f["path"]):
                jobs.append((ins, lib, f["path"], f["size"]))
    print(len(jobs), "files,", sum(j[3] for j in jobs) // 10**6, "MB", flush=True)

    def get(j):
        ins, lib, path, size = j
        os.makedirs(f"{raw}/{ins}", exist_ok=True)
        out = f"{raw}/{ins}/{os.path.basename(path)}"
        if os.path.exists(out) and os.path.getsize(out) == size:
            return
        url = f"https://raw.githubusercontent.com/{REPO[lib]}/{urllib.parse.quote(path)}"
        b = urllib.request.urlopen(url, timeout=120).read()
        assert len(b) == size, path
        open(out, "wb").write(b)

    with ThreadPoolExecutor(12) as ex:
        list(ex.map(get, jobs))


def trim(path, sec, thr=0.02, pre=48, out=(3, 4)):
    """from just before the attack, at most sec seconds, with short fades; out: fade at most 1/a of the length and 1/b second"""
    x, sr = sf.read(path, always_2d=True)
    if sr != SR:
        g = np.gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g, axis=0)
    e = np.abs(x).max(1)
    x = x[max(0, int(np.argmax(e > e.max() * thr)) - pre) :][: int(sec * SR)]
    k = min(pre, len(x))
    x[:k] *= np.linspace(0, 1, k)[:, None]
    t = min(len(x) // out[0], SR // out[1])
    x[-t:] *= np.linspace(1, 0, t)[:, None] ** 2
    return x


def f0(x, guess):
    """fundamental near one of the octaves of the note name: autocorrelation peak, refined"""
    x = x - x.mean()
    n = len(x)
    a = np.fft.irfft(np.abs(np.fft.rfft(x * np.hanning(n), 2 * n)) ** 2)[:n]
    a /= a[0]
    best = None
    for o in (-1, 0, 1, 2):
        f = 440 * 2 ** ((guess + 12 * o - 69) / 12)
        L = SR / f
        lo, hi = int(L * 2 ** (-0.7 / 12)), int(L * 2 ** (0.7 / 12)) + 2
        if hi >= n or lo < 8:
            continue
        k = lo + int(np.argmax(a[lo:hi]))
        p = a[k]
        if 0 < k < n - 1:
            d = a[k - 1] - 2 * a[k] + a[k + 1]
            k = k + (0.5 * (a[k - 1] - a[k + 1]) / d if d else 0)
        best = (best or []) + [(p, o, SR / k)]
    top = max(b[0] for b in best)
    return [b for b in best if b[0] > top - 0.06][-1]  # shortest period that is nearly as good


def tuned(raw, ins, sec, at, **kw):
    """all notes of one instrument, with their real pitch"""
    rows = []
    for p in sorted(glob.glob(f"{raw}/{ins}/*.wav")):
        x = trim(p, sec, **kw)
        b = os.path.basename(p)[:-4]
        m = re.search(r"_([A-G]#?)(\d)_", b)
        v = re.search(r"_vl?(\d)", b)
        touch = int(v[1]) if v else {"soft": 1, "med": 2, "loud": 3}[re.search("soft|med|loud", b)[0]]
        rr = re.search(r"rr(\d)", b)
        g = NOTE[m[1][0]] + ("#" in m[1]) + 12 * (int(m[2]) + 1)
        q, o, f = f0(x[int(at[0] * SR) : int(at[0] * SR) + int(at[1] * SR)].mean(1), g)
        rows.append(
            (
                dict(file=b.replace("#", "s") + ".flac", layer=touch, rr=int(rr[1]) if rr else 1, midi=g),
                x,
                q,
                o,
                f,
            )
        )
    octs = [r[3] for r in rows]
    oc = max(set(octs), key=octs.count)  # some libraries count octaves differently
    peak = max(np.abs(r[1]).max() for r in rows)
    os.makedirs(f"{H}/samples/{ins}", exist_ok=True)
    out = []
    for r, x, q, _, f in rows:
        if r["file"][:-5] in SKIP:
            continue
        r["midi"] += 12 * oc
        c = (1200 * np.log2(f / (440 * 2 ** ((r["midi"] - 69) / 12))) + 600) % 1200 - 600
        r["cents"] = round(float(c), 1) if abs(c) <= 45 and q >= 0.5 else 0.0
        r["rms"] = round(float(20 * np.log10(np.sqrt((x[:SR] ** 2).mean()) / peak + 1e-9)), 1)
        r["sec"] = round(len(x) / SR, 2)
        sf.write(f"{H}/samples/{ins}/{r['file']}", x / peak * 0.89, SR, subtype="PCM_16")
        out.append(r)
    print(ins, len(out), "recordings")
    return out


def percussion(raw):
    os.makedirs(H + "/samples/perc", exist_ok=True)
    out = {}
    for n, g in PERC.items():
        out[n] = []
        for k, p in enumerate(sorted(glob.glob(f"{raw}/perc/{g}"))):
            x = trim(p, 1.2)
            sf.write(f"{H}/samples/perc/{n}_{k}.flac", x / np.abs(x).max() * 0.89, SR, subtype="PCM_16")
            out[n].append(f"{n}_{k}.flac")
    print("percussion", sum(map(len, out.values())), "recordings")
    return out


if __name__ == "__main__":
    raw = sys.argv[1]
    download(raw)
    idx = dict(
        vibes=tuned(raw, "vibes", 6, (0.12, 0.6), thr=0.01, pre=120, out=(4, 2)),
        marimba=tuned(raw, "marimba", 2.5, (0.06, 0.45)),
        basspizz=tuned(raw, "basspizz", 2.2, (0.06, 0.45)),
        perc=percussion(raw),
    )
    json.dump(idx, open(H + "/samples/index.json", "w"), indent=0)
