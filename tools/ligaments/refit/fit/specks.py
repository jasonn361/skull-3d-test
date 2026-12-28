"""specks.py REGION LEVEL joint,joint [--dry] : the last tiny spots (after tuck.py).
Seen from 26 sides, a spot of less than 1.5 mm2 of a bone or of a deeper ligament inside the surface of another ligament, without a step between them, means that the upper face cuts a hair too deep there. The points of the upper face round the spot are raised until it is covered (at most .5 mm). A spot of the upper of the two is left: it belongs to its visible face.
"""

import sys, os, glob, pickle, collections
from paths import WORK
import numpy as np, scipy.ndimage as nd, igl
import tuck as tk
from eng import fnormals, vnormals
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

W_, SPOT, OVER, MOST = 600, 1.5, 0.08, 0.5  # pixels a side; mm2; mm
COVER = {f"lig.external_intercostal_membrane_{s}": [f"muscle.{m}_intercostals_{s}" for m in ("internal", "innermost")] for s in "rl"}
COVERS = (12.0, 0.3, 1.6)  # these lie in front of a muscle: a spot of it up to 12 mm2 is covered again, .3 mm over it


def moved(region, lv):
    """the region's shapes with the tendon step in them: {part: points}"""
    S = tk.shapes(region, lv)
    T = {k: x[0].copy() for k, x in S.items()}
    for p in sorted(glob.glob(f"{WORK}/tuck_{region}_{lv}_*.pkl")):
        for k, v in pickle.load(open(p, "rb")).items():
            q = np.linalg.norm(v - S[k][0], axis=1) > np.linalg.norm(T[k] - S[k][0], axis=1)
            T[k][q] = v[q]
    return S, T


def look(P, lig, B, behind=()):
    """behind: muscles that lie behind some of the ligaments (COVER)"""
    ks = list(P)
    T = np.vstack([P[k][0][P[k][1]] for k in ks])
    own = np.concatenate([np.full(len(P[k][1]), i) for i, k in enumerate(ks)])
    L = np.array([k in lig for k in ks] + [False])
    out = []
    for c, r in B:
        q = (np.abs(T.mean(1) - c) < r * 2.4).all(1)
        t_, o_ = T[q].astype(np.float32), own[q]
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, t_)
        s = 2 * r / W_
        for d in tk.DIR:
            d = d / np.linalg.norm(d)
            up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
            x = np.cross(up, d)
            x /= np.linalg.norm(x)
            y = np.cross(d, x)
            D = r / np.tan(np.radians(15))
            e = c + d * D
            u, w = np.meshgrid((np.arange(W_) - W_ / 2 + 0.5) * s, (W_ / 2 - np.arange(W_) - 0.5) * s)
            dr = (c + u[..., None] * x + w[..., None] * y - e).reshape(-1, 3)
            dr /= np.linalg.norm(dr, axis=1)[:, None]
            h = sc.run(np.tile(e, (W_ * W_, 1)).astype(np.float32), dr.astype(np.float32), output=1)
            p = h["primID"]
            I = np.where(p >= 0, o_[p], -1).reshape(W_, W_)
            X = (e + dr * h["tfar"][:, None]).reshape(W_, W_, 3)
            for i in np.unique(I[I >= 0]):
                lb, n = nd.label(I == i)
                a = np.bincount(lb.ravel(), minlength=n + 1)[1:] * s * s
                z_ = np.nonzero(a < (COVERS[0] if ks[i] in behind else SPOT))[0]
                if not len(z_):
                    continue
                ob = nd.find_objects(lb)
                for z in z_:
                    sl = tuple(slice(max(g.start - 3, 0), g.stop + 3) for g in ob[z])
                    g = lb[sl] == z + 1
                    ring = nd.binary_dilation(g, iterations=2) & ~g
                    J = I[sl][ring]
                    j = np.bincount(J + 1).argmax() - 1
                    if j < 0 or j == i or not L[j] or (J == j).mean() < 0.9:
                        continue
                    if ks[i] in behind and ks[i] not in COVER.get(ks[j], ()):
                        continue
                    A, R = X[sl][g], X[sl][ring & (I[sl] == j)]
                    if np.median(cKDTree(A).query(R)[0]) > max(0.35, 3 * s):
                        continue
                    out.append((a[z], ks[i], ks[j], A[np.linspace(0, len(A) - 1, min(len(A), 40)).astype(int)]))
    return out


def tell(o):
    c = collections.Counter()
    [c.update({(x[1].replace("lig.", ""), x[2][4:]): x[0]}) for x in o]
    return f"{len(o)} spots {sum(c.values()):.1f} mm2", [(a, b, round(float(x), 1)) for (a, b), x in c.most_common(5)]


def clean(region, lv, joints, rounds=4, only=None):
    """only: the parts whose points may move (all, if not given)"""
    br, mr, lr = tk.REG[region]
    Bn = tk.load(br, lv, tk.LIVE)
    S, V = moved(region, lv)
    own = set(S) if only is None else set(only)
    T0 = {k: v.copy() for k, v in V.items()}
    OL = {k: x for k, x in tk.load([region + "_ligaments"] + lr, lv, tk.NEW).items() if k not in S}
    Bl = tk.balls(joints, lv)
    lig = {*S, *OL}
    bone = tk.Solid(list(Bn.values()))
    M = {k: x for k, x in (tk.load(mr, lv, tk.MUSC) if set(S) & set(COVER) else {}).items() if any(k in c for c in COVER.values())}
    mid = {
        **{k: -1.0 for k in [*Bn, *M]},
        **{k: float(np.median(bone.sd(x[0])[0])) for k, x in OL.items()},
        **{k: float(np.median(bone.sd(V[k][S[k][2]])[0])) for k in S},
    }
    best = None
    for it in range(rounds + 1):
        o = [x for x in look({**Bn, **OL, **M, **{k: (V[k], S[k][1]) for k in S}}, lig, Bl, M) if mid[x[1]] < mid[x[2]]]
        print(region, lv, joints, f"round {it}:", *tell(o), flush=True)
        z = sum(x[0] for x in o if x[2] in own)
        if best is None or z < best[0] - 0.05:
            best = (z, {k: v.copy() for k, v in V.items()})
        elif it > 1:
            break  # (no better any more)
        by = collections.defaultdict(list)
        [by[x[2]].append((x[3], COVERS[1:] if x[1] in M else (OVER, MOST))) for x in o if x[2] in own]
        if it == rounds or not by:
            break
        for k, A in by.items():
            f = S[k][1]
            top = S[k][2]
            fo = f[top[f].all(1)]
            v = V[k]
            over = np.concatenate([np.full(len(x), o[0]) for x, o in A])
            most = max(o[1] for _, o in A)
            A = np.vstack([x for x, _ in A])
            if not len(fo):
                continue
            n = vnormals(v, fo)
            t = igl.AABB()
            t.init(v, fo)
            d2, I, C = t.squared_distance(v, fo, np.ascontiguousarray(A))
            I = np.asarray(I).ravel()
            fn = fnormals(v, fo)[0]
            h = ((A - C) * fn[I]).sum(1)
            q = (np.sqrt(d2) < np.where(over > OVER, 2.0, 1.0)) & (h > -0.05)
            up = np.zeros(len(v))
            for c in range(3):
                np.maximum.at(up, fo[I[q]][:, c], np.maximum(h[q], 0) + over[q])
            x = v + n * up[:, None]
            mv = x - T0[k]
            l = np.linalg.norm(mv, axis=1)
            V[k] = T0[k] + mv * np.minimum(1.0, most / np.maximum(l, 1e-9))[:, None]
    V = best[1]
    return {k: V[k] - T0[k] for k in V if np.abs(V[k] - T0[k]).max() > 1e-4}


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    D = clean(a[0], a[1], a[2].split(","))
    print(
        "   raised (mm, points):",
        [(k[4:], round(float(np.linalg.norm(d, axis=1).max()), 2), int((np.linalg.norm(d, axis=1) > 0.01).sum())) for k, d in D.items()][
            :12
        ],
    )
    if "--dry" not in sys.argv:
        pickle.dump(D, open(f'{WORK}/speck_{a[0]}_{a[1]}_{a[2].replace(",","_")}.pkl', "wb"))
