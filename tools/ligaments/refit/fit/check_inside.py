"""check_inside.py REGION LEVEL [shapes.npz] : with the bones hidden, where the underside of a ligament comes through the inner face of the capsule (or of another sheet) it lies on. Seen from 26 sides; mm2, sum of all sides / sides"""

import sys, itertools
from paths import WORK, REPO
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

NEW = REPO
DIR = [np.array(d, float) / np.linalg.norm(d) for d in itertools.product((-1, 0, 1), repeat=3) if any(d)]


def shapes(region, lv, path=None):
    z = np.load(path or f"{NEW}/tools/ligaments/refit/shapes/{region}.npz")
    return {
        k[len(lv) + 1 : -3]: (z[k].astype(float) * 1000, z[k[:-3] + "__f"].astype(np.int64), z[k[:-3] + "__o"] > 0)
        for k in z.files
        if k.startswith(lv + "/") and k.endswith("__v")
    }


def measure(P, px=0.35, near=1.2):
    out = {}
    C = [k for k in P if "capsule" in k]
    for y in C:
        v, f, o = P[y]
        lo, hi = v.min(0) - 2, v.max(0) + 2
        ks = [k for k in P if k != y and (P[k][0].max(0) > lo).all() and (P[k][0].min(0) < hi).all()]
        if not ks:
            continue
        T = []
        O = []
        U = []
        for i, k in enumerate(ks):
            a, b, q = P[k]
            T.append(a[b])
            O.append(np.full(len(b), i))
            U.append(~q[b].any(1))
        T = np.vstack(T).astype(np.float32)
        O = np.concatenate(O)
        U = np.concatenate(U)
        A, B = rtcs.EmbreeScene(), rtcs.EmbreeScene()
        TriangleMesh(A, T)
        TriangleMesh(B, v[f].astype(np.float32))
        inner = ~o[f].any(1)
        c = (lo + hi) / 2
        for d in DIR:
            up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
            x = np.cross(up, d)
            x /= np.linalg.norm(x)
            yy = np.cross(d, x)
            q = (v - c) @ np.c_[x, yy]
            a, b = q.min(0) - 1, q.max(0) + 1
            uu, ww = np.meshgrid(np.arange(a[0], b[0], px), np.arange(a[1], b[1], px))
            D = 150.0
            org = (c + d * D + uu[..., None] * x + ww[..., None] * yy).reshape(-1, 3).astype(np.float32)
            r = np.tile(-d, (len(org), 1)).astype(np.float32)
            h = A.run(org, r, output=1)
            g = B.run(org, r, output=1)
            p, s = h["primID"], g["primID"]
            w = (p >= 0) & (s >= 0)
            w[w] = inner[s[w]] & U[p[w]]
            z = np.zeros(len(p))
            z[w] = g["tfar"][w] - h["tfar"][w]
            w &= (z > 0) & (z < near)
            for i, n in zip(*np.unique(O[p[w]], return_counts=True)):
                out[(y, ks[i])] = out.get((y, ks[i]), 0) + n * px * px / len(DIR)
    return out


if __name__ == "__main__":
    r, lv = sys.argv[1:3]
    R = measure(shapes(r, lv, sys.argv[3] if len(sys.argv) > 3 else None))
    print(
        r,
        lv,
        "mm2 a side %.1f" % sum(R.values()),
        [(a[4:], b[4:], round(x, 1)) for (a, b), x in sorted(R.items(), key=lambda q: -q[1])[:8]],
    )
