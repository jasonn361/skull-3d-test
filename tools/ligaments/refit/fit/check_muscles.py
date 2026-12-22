"""check_muscles.py region level joints : where a ligament still stands inside the surface of a muscle after the tendon step: place, area, direction seen from, height over bone of the ligament and of the muscle round it"""

import sys
from paths import WORK
import tuck as tk, numpy as np, glob, pickle, collections

region, lv, J = sys.argv[1:4]
br, mr, lr = tk.REG[region]
B, M, N = tk.load(br, lv, tk.LIVE), tk.load(mr, lv, tk.MUSC), tk.shapes(region, lv)
OL = tk.load(lr, lv, tk.NEW)
L = {k: (x[0], x[1]) for k, x in N.items()}
for p in sorted(glob.glob(f"{WORK}/tuck_{region}_{lv}_*.pkl")):
    for k, v in pickle.load(open(p, "rb")).items():
        L[k] = (v, N[k][1])
un = {k: x for k, x in tk.load([region + "_ligaments"], lv, tk.NEW).items() if k not in N}
P = {**B, **M, **OL, **un, **L}
kind = {**{k: 3 for k in B}, **{k: 2 for k in M}, **{k: 1 for k in [*OL, *un, *L]}}
Bl = tk.balls(J.split(","), lv)
bone = tk.Solid(list(B.values()))
G = {}
for d in tk.DIR:
    for a, l, m, A, R in tk.look(P, kind, Bl, [d]):
        c = A.mean(0)
        key = next((k for k in G if k[0] == l and k[1] == m and np.linalg.norm(np.array(k[2]) - c) < 6), None) or (l, m, tuple(c.round(1)))
        g = G.setdefault(key, [0, 0, [], [], []])
        g[0] += a
        g[1] = max(g[1], a)
        g[2].append(tuple(d.astype(int).tolist()))
        g[3] += bone.sd(A)[0].tolist()
        g[4] += bone.sd(R)[0].tolist()
for (l, m, c), g in sorted(G.items(), key=lambda z: -z[1][0])[:14]:
    print(
        f"{l[4:]:34s} {m[7:]:30s} at {[round(float(x)) for x in c]} sum {g[0]:.1f} biggest {g[1]:.1f} from {len(g[2])} e.g. {g[2][:3]} height {np.median(g[3]):.2f} muscle {np.median(g[4]):.2f}"
    )
