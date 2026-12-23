"""check_closed.py [checkout] : parts of the written ligament models that are not closed (open edges, edges with more than two faces) or face inwards"""

import sys
from paths import WORK, REPO
import numpy as np, geo, eng

root = sys.argv[1] if len(sys.argv) > 1 else REPO
for r in ("lower_limb", "upper_limb", "thorax", "larynx", "skull", "vertebral_column", "pelvis"):
    for l in ("full", "medium", "low"):
        G = geo.region(r + "_ligaments", l, root)
        bad = []
        for k, (v, f) in G.items():
            v, f = geo.weld(v, f)
            e, _, c = eng.edges(f)
            lb = eng.bodies(len(v), f)[f[:, 0]]
            vol = np.bincount(lb, np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))) / 6
            op = int((c == 1).sum())
            nm = int((c > 2).sum())
            neg = int((vol < 0).sum())
            if op or nm or neg:
                bad.append((k[4:], f"open {op}", f"nm {nm}", f"inside out {neg}", round(float(vol.min()), 1)))
        print(r, l, len(G), "parts", bad[:14], len(bad))
