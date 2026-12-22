"""tuck_apply.py REGION : puts the points moved by tuck.py and specks.py (all their joints) into shapes/REGION.npz. Once, straight after collect.py: the moves count from its points.
Where two joints moved the same part, each point takes the longer way."""

import sys, os, glob, pickle, numpy as np
from paths import WORK, REPO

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
S["mark/tucked"] = np.array([1], np.uint8)
np.savez_compressed(P, **{k: S[k] for k in sorted(S)})
