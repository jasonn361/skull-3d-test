"""tuck_apply.py REGION : puts the points moved by tuck.py and specks.py (all their joints) into shapes/REGION.npz. Once, straight after collect.py: the moves count from its points.
At the end a few long bands get more points.
Where two joints moved the same part, each point takes the longer way."""

from paths import WORK
import sys, os, glob, pickle, numpy as np
from paths import REPO
import geo
from eng import refine, Solid
from under import lift

r = sys.argv[1]
P = os.path.join(REPO, "tools", "ligaments", "refit", "shapes", r + ".npz")
S = dict(np.load(P))
assert "mark/tucked" not in S, "these shapes hold the moves already: run collect.py first"
size = lambda d: np.linalg.norm(d, axis=1)


def longer(D, k, d):
    if k in D:
        q = size(d) > size(D[k])
        D[k][q] = d[q]
    else:
        D[k] = d


for lv in ("full", "medium", "low"):
    v0 = {k[len(lv) + 1 : -3]: S[k].astype(float) * 1000 for k in S if k.startswith(lv + "/") and k.endswith("__v")}
    D, U = {}, {}
    for p in sorted(glob.glob(f"{WORK}/tuck_{r}_{lv}_*.pkl")):
        for k, v in pickle.load(open(p, "rb")).items():
            assert len(v) == len(v0[k]), (p, k)
            longer(D, k, v - v0[k])
    for p in sorted(glob.glob(f"{WORK}/speck_{r}_{lv}_*.pkl")):
        for k, d in pickle.load(open(p, "rb")).items():
            assert len(d) == len(v0[k]), (p, k)
            longer(U, k, d.copy())
    for k in {*D, *U}:
        S[f"{lv}/{k}__v"] = ((v0[k] + D.get(k, 0) + U.get(k, 0)) / 1000).astype(np.float32)
    print(r, lv, len(D), "parts give way under muscles,", len(U), "parts raised over tiny spots")
# undersides end inside the sheet they lie on
for lv in ("full", "medium", "low"):
    Q = {
        k[len(lv) + 1 : -3]: (S[k].astype(float) * 1000, S[k[:-3] + "__f"].astype(np.int64), S[k[:-3] + "__o"] > 0)
        for k in S
        if k.startswith(lv + "/") and k.endswith("__v")
    }
    for k, v in lift(Q).items():
        S[f"{lv}/{k}__v"] = (v / 1000).astype(np.float32)
# long, coarse bands get more points where they pass the bones they hold, the shape stays: an attachment area is painted point by point (tools/soft_landmarks)
SPINE = [f"vertebra_{x}" for x in ["c7"] + [f"t{i}" for i in range(1, 13)] + [f"l{i}" for i in range(1, 6)]] + ["sacrum"]
SPLIT = {
    "lig.supraspinous": (["vertebral_column", "pelvis"], SPINE, 3.0, (5.0, 8.0, 13.0)),
    "lig.deep_transverse_metatarsal_r": (["lower_limb"], [f"metatarsal_{i}_r" for i in range(1, 6)], 4.5, (3.0, 4.0, 6.0)),
}
for k, (where, bones, reach, L) in SPLIT.items():
    for lv, l in zip(("full", "medium", "low"), L):
        q = f"{lv}/{k}__"
        if q + "v" not in S:
            continue
        B = {}
        [B.update(geo.region(x, lv)) for x in where]
        B = Solid([geo.weld(*B[b]) for b in bones])
        o = S[q + "o"] > 0
        f = S[q + "f"].astype(np.int64)
        v, g, lab = refine(S[q + "v"].astype(float) * 1000, f, l, o[f].all(1).astype(int), lambda p: B.sd(p)[0] < reach)
        n = len(o)
        top = np.zeros(len(v), bool)
        top[g[lab > 0]] = True
        top[:n] = o
        S[q + "v"], S[q + "f"], S[q + "o"] = (v / 1000).astype(np.float32), g.astype(np.uint16), top.astype(np.uint8)
        print(r, lv, k, "triangles", len(f), ">", len(g))
S["mark/tucked"] = np.array([1], np.uint8)
np.savez_compressed(P, **{k: S[k] for k in sorted(S)})
