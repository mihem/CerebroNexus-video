"""Finds the cells that were circled in the recording footage/linked -> assets/xenium_selected.json (used by the flying-cells scene).
Fits the exported UMAP to the picture, then applies the circle from linked() in record/scenes.py. Must give the number that the app shows as
"selected" (2,888). Takes about 6 minutes. In project/: nix-shell env.nix --run "python -I inputs/find_selected.py"
assets/xenium_colors.json holds the cluster colors, read from the legend in the same recording."""

import os
import gzip, csv, json, numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter
from matplotlib.path import Path

P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
r = list(csv.DictReader(gzip.open(P + "assets/xenium_cells.csv.gz", "rt")))
g = lambda k: np.array([float(x[k]) if x[k] not in ("NA", "") else np.nan for x in r])
ux, uy = map(g, ("ux", "uy"))
cl = np.array([x["cluster"] for x in r])
ok = ~np.isnan(ux)
L = json.load(open(P + "footage/linked/log.json"))
a = np.asarray(
    Image.open(P + f"footage/linked/{L['log'][5][0]:05d}.jpg").convert("RGB").resize((1440, 810), Image.BOX)
).astype(int)
m = ((a.max(2) - a.min(2)) > 45).astype(float)
m[:306] = 0
m[772:] = 0
m[:, :34] = 0
m[:, 700:] = 0
tool = np.zeros_like(m)
tool[305:665, 658:700] = 1
m[tool > 0] = 0
m = (gaussian_filter(m, 1.2) > 0.3).astype(float)


def cost(p, s=1.5):
    x = p[0] + ux[ok] * p[1]
    y = p[2] - uy[ok] * p[3]
    h, _, _ = np.histogram2d(y, x, bins=(810, 1440), range=((0, 810), (0, 1440)))
    h = (h > 0).astype(float)
    h[tool > 0] = 0
    A = gaussian_filter(h, s)
    B = gaussian_filter(m, s)
    return -(A * B).sum() / np.sqrt((A * A).sum() * (B * B).sum())


best = None
for kx in np.linspace(22.4, 24.4, 5):
    for ky in np.linspace(16.2, 18, 5):
        q = minimize(
            cost,
            [48 + 13.33 * kx, kx, 763 - 11.52 * ky, ky],
            args=(4,),
            method="Nelder-Mead",
            options=dict(
                initial_simplex=np.array([[48 + 13.33 * kx, kx, 763 - 11.52 * ky, ky]] * 5)
                + np.vstack([np.zeros(4), np.diag([8, 0.6, 8, 0.6])]),
                maxiter=250,
            ),
        )
        if best is None or q.fun < best.fun:
            best = q
q = minimize(cost, best.x, args=(1.2,), method="Nelder-Mead", options=dict(maxiter=600))
p = q.x
print("fit", p.round(3), "match", round(-q.fun, 3))
Pg = [
    (566, 574),
    (600, 572),
    (640, 566),
    (690, 560),
    (700, 580),
    (694, 612),
    (655, 630),
    (614, 642),
    (604, 626),
    (590, 606),
    (566, 592),
    (566, 574),
]
s = np.zeros(len(ux), bool)
s[ok] = Path(Pg).contains_points(np.c_[p[0] + ux[ok] * p[1], p[2] - uy[ok] * p[3]])
u, c = np.unique(cl[s], return_counts=True)
print("in lasso", s.sum(), [(int(n), k, f"{n/s.sum():.0%}") for n, k in sorted(zip(c, u), reverse=True)[:5]])
json.dump(np.flatnonzero(s).tolist(), open(P + "assets/xenium_selected.json", "w"))
