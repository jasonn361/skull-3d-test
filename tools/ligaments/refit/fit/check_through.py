"""check_through.py region level joints : small patches of bone (or of a deeper part) seen inside the surface of a ligament, without muscles: live, before and after the tendon step"""

import sys, glob, pickle
from paths import WORK
import tuck as tk, numpy as np, collections

region, lv, J = sys.argv[1:4]
br, mr, lr = tk.REG[region]
B = tk.load(br, lv, tk.LIVE)
S = tk.shapes(region, lv)
A = {k: (x[0], x[1]) for k, x in tk.load([region + "_ligaments"] + lr, lv, tk.NEW).items()}
A.update({k: (x[0], x[1]) for k, x in S.items()})
T = dict(A)
for p in sorted(glob.glob(f"{WORK}/tuck_{region}_{lv}_*.pkl")):
    for k, v in pickle.load(open(p, "rb")).items():
        T[k] = (np.where((np.linalg.norm(v - S[k][0], axis=1) > np.linalg.norm(T[k][0] - S[k][0], axis=1))[:, None], v, T[k][0]), S[k][1])
Bl = tk.balls(J.split(","), lv)
tk.PATCH = 25.0
for name, L in (("live", tk.load([region + "_ligaments"] + lr, lv, tk.LIVE)), ("before", A), ("after", T)):
    o = tk.look({**B, **L}, {**{k: 1 for k in B}, **{k: 2 for k in L}}, Bl)
    print(region, lv, J, name, *tk.tell(o), flush=True)
