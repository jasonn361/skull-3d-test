"""under.py : the underside of a ligament that lies on a capsule (or on another sheet) ends inside that sheet, never beyond its inner face. With the bones hidden it came through there.
lift(P) moves the points of the undersides outwards, along the ligament's own thickness; the outer faces, which are what one sees from outside, stay as they are.
"""

import sys
from paths import WORK
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree
from eng import fnormals, edges

BARY = np.array(
    [
        (1, 0, 0),
        (0, 1, 0),
        (0, 0, 1),
        (0.5, 0.5, 0),
        (0, 0.5, 0.5),
        (0.5, 0, 0.5),
        (1 / 3, 1 / 3, 1 / 3),
        (0.7, 0.15, 0.15),
        (0.15, 0.7, 0.15),
        (0.15, 0.15, 0.7),
    ]
)


def lift(P, least=0.12, into=0.15, rounds=8):
    """P: id > (points in mm, triangles, which points belong to the outer face). Returns id > points for the parts that changed"""
    out = {}
    S = {}
    for k, (v, f, o) in P.items():
        if o.all():
            continue
        t = o[f]
        S[k] = []
        for part in (~t.any(1), t.all(1)):
            sc = None if not part.any() else rtcs.EmbreeScene()
            part.any() and TriangleMesh(sc, v[f[part]].astype(np.float32))
            S[k].append(sc)
    ray = lambda sc, p, d: (lambda q: np.where(q["primID"] >= 0, q["tfar"], np.inf))(
        sc.run(p.astype(np.float32), d.astype(np.float32), output=1)
    )
    for k, (v, f, o) in P.items():
        if k not in S:
            continue
        lo, hi = v.min(0) - 1, v.max(0) + 1
        Y = [y for y in S if y != k and None not in S[y] and (P[y][0].max(0) > lo).all() and (P[y][0].min(0) < hi).all()]
        low = f[~o[f].any(1)]
        if not Y or not len(low):
            continue
        e, _, _ = edges(f)
        e = e[o[e[:, 0]] != o[e[:, 1]]]
        up = np.where(o[e[:, 0]], e[:, 0], e[:, 1])
        dn = np.where(o[e[:, 0]], e[:, 1], e[:, 0])
        v = v.copy()
        n0, a = fnormals(v, low)
        N = np.zeros_like(v)
        [np.add.at(N, low[:, i], -n0 * a[:, None]) for i in range(3)]
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        # room up to its own outer face: at the border along the rim's edges, elsewhere along the ray
        used = np.unique(low)
        own = np.full(len(v), np.inf)
        own[used] = ray(S[k][1], v[used] + 1e-3 * N[used], N[used])
        h = ((v[up] - v[dn]) * N[dn]).sum(1)
        w = np.argsort(-np.linalg.norm(v[up] - v[dn], axis=1), kind="stable")
        rim = np.full(len(v), np.inf)
        rim[dn[w]] = h[w]
        q = np.isfinite(rim)
        # (the shortest edge of the rim counts: the others run askew to the next point)
        own[q] = np.minimum(own[q], rim[q])
        own = np.minimum(own, 1.05 * cKDTree(v[o]).query(v)[0])
        own[~np.isfinite(own)] = 0
        done = np.zeros(len(v))
        v0 = v.copy()
        for it in range(rounds):
            p = np.einsum("qk,tkd->tqd", BARY, v[low]).reshape(-1, 3)
            d = np.einsum("qk,tkd->tqd", BARY, N[low]).reshape(-1, 3)
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
            room = np.einsum("qk,tk->tq", BARY, own[low] - done[low]).ravel()
            need = np.zeros(len(p))
            for y in Y:
                a_ = ray(S[y][0], p, d)
                b_ = ray(S[y][1], p, d)
                z = (a_ < room) & (b_ < room + 0.02) & (b_ > a_)
                need[z] = np.maximum(need[z], a_[z] + np.minimum(into, 0.5 * (b_[z] - a_[z])))
            if not (need > 1e-3).any():
                break
            T = need.reshape(-1, len(BARY))
            m = np.zeros(len(v))
            for i in range(3):
                np.maximum.at(m, low[:, i], np.where(BARY[:, i] > 0.1, T, 0).max(1))
            m = np.minimum(m, np.maximum(own - least - done, 0))
            if m.max() < 1e-3:
                break
            done += m
            v = v0 + N * done[:, None]
        if done.max() > 0:
            out[k] = v
            print("  underside lifted", k, "points", int((done > 0).sum()), "most %.2f mm" % done.max())
    return out


if __name__ == "__main__":
    from check_inside import shapes, measure

    r, lv = sys.argv[1:3]
    P = shapes(r, lv)
    a = measure(P)
    Q = lift(P)
    for k, v in Q.items():
        P[k] = (v,) + P[k][1:]
    b = measure(P)
    print(
        r,
        lv,
        "mm2 a side %.1f > %.1f" % (sum(a.values()), sum(b.values())),
        [(x[4:], y[4:], round(z, 1)) for (x, y), z in sorted(b.items(), key=lambda q: -q[1])[:6]],
    )
