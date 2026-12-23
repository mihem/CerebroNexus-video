"""contact_sheet.py <scene> [n] : overview picture of a recording, with cursor and frame numbers -> footage_new/shots/sheet_<scene>.png"""

import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.environ.get("FOOTAGE", ROOT + "/footage_new")
n = sys.argv[1]
k = int(sys.argv[2]) if len(sys.argv) > 2 else 12
L = json.load(open(f"{F}/{n}/log.json"))["log"]
ims = []
for i in range(k):
    q = int((i + 0.5) / k * len(L))
    r = L[q]
    im = Image.open(f"{F}/{n}/{r[0]:05d}.jpg")
    K = im.width / 1440
    h = round(im.height / K)
    im = im.resize((960, round(960 * h / 1440)))
    z = 960 / 1440
    d = ImageDraw.Draw(im)
    x, y = r[1] * z, r[2] * z
    d.ellipse(
        [x - 6, y - 6, x + 6, y + 6], outline=(255, 0, 0), width=3, fill=(255, 120, 0) if r[3] else None
    )
    d.text((4, 4), str(q), fill=(255, 0, 0))
    ims.append(im)
c = 3
w, h = ims[0].size
R = -(-k // c)
o = Image.new("RGB", (w * c, h * R))
for i, m in enumerate(ims):
    o.paste(m, ((i % c) * w, (i // c) * h))
os.makedirs(ROOT + "/footage_new/shots", exist_ok=True)
o.save(ROOT + "/footage_new/shots/sheet_" + n + ".png")
