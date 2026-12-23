"""check_pairs.py <name>|<pkl> [level] [region other,other] : which finished ligaments run into each other or into a bone (points of one inside the other)"""

import os
import pickle
import sys
from world import *

a = sys.argv
name = a[1]
lv = a[2] if len(a) > 2 else "full"
pk = name if name.endswith(".pkl") else f'{WORK}/{name}_{"fit" if lv=="fit" else lv}.pkl'
P = pickle.load(open(pk, "rb"))
P = {k: (np.asarray(v, float), np.asarray(f, np.int64)) for k, (v, f) in P.items()}
if len(a) > 3:
    for r in a[3].split(","):
        for k, x in geo.region(r, "full" if lv == "fit" else lv).items():
            if k not in P and k.startswith("lig."):
                P[k] = geo.weld(*x)
SK = set(os.environ.get("SKIP", "").split(","))
P = {k: x for k, x in P.items() if not any(w and w in k for w in SK)}
S = {k: Solid([x]) for k, x in P.items()}
R = {k: refine(*x, 0.8)[0] for k, x in P.items()}
out = []
for k, v in R.items():
    for o, s in S.items():
        if o == k or (s.v.min(0) > v.max(0)).any() or (s.v.max(0) < v.min(0)).any():
            continue
        q = ((v > s.v.min(0) - 0.1) & (v < s.v.max(0) + 0.1)).all(1)
        if not q.any():
            continue
        d = s.sd(v[q])[0]
        m = d < -0.05
        if m.any():
            p = v[q][m]
            out.append((int(m.sum()), round(float(-d.min()), 2), k[4:], o[4:], tuple(int(x) for x in v[q][np.argmin(d)].round())))
for o in sorted(out, reverse=True)[: int(os.environ.get("MOST", 40))]:
    print("%5d points of %-30s inside %-30s deepest %.2f at %s" % (o[0], o[2], o[3], o[1], o[4]))
