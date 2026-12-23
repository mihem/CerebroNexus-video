"""Renders the long or the short version (VERSION=long|short), without sound.

render.py still <seconds ...>  -> out/stills/<version>_<seconds>.png
render.py video <file.mp4>
render.py cues <file.json>     -> start of every spoken phrase, for sound.py"""

import json, os, subprocess, sys
from multiprocessing import Pool
from PIL import Image
from base import FPS, H, OUT, W
from scenes import CUES, DRAW
from timeline import TOTAL, VERSION, XF, scenes


def draw(k, f):
    """scene k at picture f of the video"""
    s = scenes[k]
    return DRAW[s["kind"]](s, f - s["start"])


def render(f):
    act = [k for k, s in enumerate(scenes) if s["start"] <= f < s["start"] + s["n"]]
    im = draw(act[0], f)
    if len(act) > 1:
        im = Image.blend(im, draw(act[1], f), (f - scenes[act[1]]["start"] + 1) / (XF + 1))
    return im


def raw(f):
    return render(f).tobytes()


def write_video(path, size, total, raw):
    """draws all pictures with six processes and sends them to ffmpeg"""
    cmd = "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {0}x{1} -r {2} -i - -c:v libx264 -preset slow -crf {3}"
    cmd += " -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709"
    cmd += " -vf scale=out_color_matrix=bt709 -movflags +faststart"
    ff = subprocess.Popen(
        cmd.format(*size, FPS, 17 if size[0] > 1080 else 16).split() + [path], stdin=subprocess.PIPE
    )
    with Pool(6) as p:
        for b in p.imap(raw, range(total), chunksize=6):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")


if __name__ == "__main__":
    start = [(s.get("name", s["kind"]), round(s["start"] / FPS, 1)) for s in scenes]
    print(f"{VERSION}: {TOTAL / FPS:.1f} s", start, flush=True)
    if sys.argv[1] == "cues":
        json.dump(dict(total=TOTAL / FPS, cues=CUES), open(sys.argv[2], "w"), indent=1)
    elif sys.argv[1] == "still":
        os.makedirs(OUT + "/stills", exist_ok=True)
        for t in sys.argv[2:]:
            render(int(float(t) * FPS)).save(f"{OUT}/stills/{VERSION}_{t}.png")
    else:
        write_video(sys.argv[2], (W, H), TOTAL, raw)
