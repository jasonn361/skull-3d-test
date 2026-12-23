"""check_levels.py [REGION ..] : the two light versions of every ligament lie where the full one lies: how far their points are from its surface and its points from theirs.
A body of a part that stands somewhere else altogether (a slip in one of the steps that move points) is caught here and by no other check: closed it still is."""

import sys, os, glob
import numpy as np, igl
from paths import REPO

FAR = {"medium": 4.0, "low": 6.0}  # mm
P = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
regions = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(P + "/*.npz") if not os.path.basename(p).startswith("follow_"))
wrong = 0
for r in regions:
    Z = np.load(f"{P}/{r}.npz")
    part = lambda lv, k: (Z[f"{lv}/{k}__v"].astype(float) * 1000, Z[f"{lv}/{k}__f"].astype(np.int64))
    worst = {lv: [] for lv in FAR}
    for k in [q[5:-3] for q in Z.files if q.startswith("full/") and q.endswith("__v")]:
        v, f = part("full", k)
        for lv, far in FAR.items():
            w, g = part(lv, k)
            a, b = (float(np.sqrt(igl.point_mesh_squared_distance(*x)[0].max())) for x in ((w, v, f), (v, w, g)))
            worst[lv].append((max(a, b), k))
            if max(a, b) > far:
                wrong += 1
                print(f"{r} {lv} {k}: its points up to {a:.1f} mm from the full shape, those of the full shape up to {b:.1f} mm from it")
    print(r, {lv: [(k[4:], round(d, 1)) for d, k in sorted(x)[::-1][:3]] for lv, x in worst.items()})
print("LIGAMENT LEVELS:", "PASS" if not wrong else f"FAIL ({wrong})")
sys.exit(bool(wrong))
