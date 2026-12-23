"""speak.py <voice> [speed] [key ...] : speaks script.json with the open model Kokoro (runs on this computer) -> clips/<voice>/
Every line is spoken as a whole, so that the melody of the sentence is right, and then cut at the pauses after , . : ? into phrases
(<key>_<n>.wav, 24 kHz). phrases.json holds their length, natural pause and the start of every word; the timeline decides when each phrase starts.
"text" is the caption; "say" (optional) is what is spoken, e.g. with numbers written out. Both need the same punctuation.
With keys (e.g. hook) only these lines are spoken again; the others stay exactly as they are, because every run sounds minimally different.
"""

import sys, json, os, re, warnings

warnings.filterwarnings("ignore")
import numpy as np, soundfile as sf, torch
from kokoro import KModel, KPipeline

SR = 24000
H = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[1]
sp = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
torch.manual_seed(1)
m = KModel(
    repo_id="hexgrad/Kokoro-82M", config=H + "/model/config.json", model=H + "/model/kokoro-v1_0.pth"
).eval()
p = KPipeline(lang_code=v[0], repo_id="hexgrad/Kokoro-82M", model=m)
o = f"{H}/clips/{v}"
os.makedirs(o, exist_ok=True)
K = sys.argv[3:]
R = json.load(open(o + "/phrases.json")) if K else {}
[os.remove(o + "/" + f) for f in os.listdir(o) if not K or f.rsplit("_", 1)[0] in K]


def split(s):
    return [x.strip() for x in re.split(r"(?<=[,.:?!]) ", s) if x.strip()]


for l in json.load(open(H + "/script.json")):
    if K and l["key"] not in K:
        continue
    say = l.get("say", l["text"])
    T, S = split(l["text"]), split(say)
    assert len(T) == len(S), l["key"]
    A = []
    W = []
    off = 0
    for r in p(
        say.replace("CerebroNexus", "[Cerebro](/səɹˈibɹO/) Nexus")
        .replace("NexusBuilder", "Nexus Builder")
        .replace("UMAP", "[UMAP](/jˈumˌæp/)"),
        voice=f"{H}/model/voices/{v}.pt",
        speed=sp,
    ):
        a = r.audio.numpy()
        A.append(a)
        for t in r.tokens:
            if t.start_ts is not None:
                W.append((t.text, t.start_ts + off, t.end_ts + off))
        off += len(a) / SR
    a = np.concatenate(A)
    e = np.convolve(np.abs(a), np.ones(480) / 480, "same")
    cut = [0]
    at = [0]
    for i, w in enumerate(
        W[:-1]
    ):  # punctuation marks are words of their own: cut at the quietest point around them
        if w[0] in ",.:?!" and len(cut) < len(S):
            lo, hi = int((W[i - 1][2] - 0.12) * SR), int((W[i + 1][1] + 0.10) * SR)
            cut.append(lo + int(np.argmin(e[lo:hi])))
            at.append(i + 1)
    assert len(cut) == len(S), (l["key"], len(cut), len(S), [w[0] for w in W])
    cut.append(len(a))
    at.append(len(W))
    out = []
    prev = None
    for n in range(len(S)):
        x = a[cut[n] : cut[n + 1]]
        q = np.flatnonzero(np.abs(x) > 0.012)
        s0, s1 = max(0, q[0] - 360), min(len(x), q[-1] + 1400)
        y = x[s0:s1].copy()
        y[:120] *= np.linspace(0, 1, 120)
        k = min(900, len(y) // 4)
        y[-k:] *= np.linspace(1, 0, k)
        if prev is not None:
            out[-1]["pause"] = round((cut[n] + s0 - prev) / SR, 3)
        prev = cut[n] + s1
        sf.write(f"{o}/{l['key']}_{n}.wav", y, SR)
        out.append(
            dict(
                text=T[n],
                dur=round(len(y) / SR, 3),
                pause=0,
                words=[
                    [w[0], max(0, round(w[1] - (cut[n] + s0) / SR, 2))]
                    for w in W[at[n] : at[n + 1]]
                    if w[0] not in ",.:?!"
                ],
            )
        )
    R[l["key"]] = out
json.dump(R, open(o + "/phrases.json", "w"), indent=1)
print(v, sp, "speech", round(sum(x["dur"] for l in R.values() for x in l), 1), "s")
[print("  ", k, [(x["text"], x["dur"], x["pause"]) for x in l]) for k, l in R.items()]
