"""bones with a pinched edge or a slit: only the few triangles there are taken out and the small holes closed (for measuring; the app's bones stay as they are)"""

from paths import WORK
import numpy as np, manifold3d as m3, pymeshfix, eng


def ok(v, f):
    try:
        m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
        return True
    except Exception:
        return False


def close(v, f):
    """every hole gets a small fan of triangles from its middle"""
    d = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]
    S = set(map(tuple, d.tolist()))
    nx = {}
    for a, b in d.tolist():
        if (b, a) not in S:
            nx.setdefault(b, []).append(a)  # the way round of the missing faces
    V = list(v)
    F = [f]
    while nx:
        a = next(iter(nx))
        path = [a]
        at = {a: 0}
        while True:
            c = path[-1]
            o = nx[c]
            b = o.pop()
            if not o:
                del nx[c]
            if b in at:  # a loop is closed
                i = at[b]
                L = path[i:]
                n = len(V)
                V.append(np.mean([V[x] for x in L], 0))
                F.append(np.array([[L[j], L[(j + 1) % len(L)], n] for j in range(len(L))]))
                for x in path[i + 1 :]:
                    del at[x]
                path = path[: i + 1]
                if b not in nx:
                    break
                continue
            if b not in nx:
                break
            at[b] = len(path)
            path.append(b)
    return np.array(V), np.vstack(F)


def mend(v, f, rounds=6):
    v = np.asarray(v, float)
    f = np.asarray(f, np.int64)
    if ok(v, f):
        return v, f
    mid = np.abs(v[f][:, :, 0]).max(1) < 0.02
    for take_mid in (True, False):
        g = f[~mid] if take_mid and mid.any() else f.copy()
        for _ in range(rounds):
            e, inv, c = eng.edges(g)
            m = len(g)
            d = np.r_[g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]
            u, i, n = np.unique(d, axis=0, return_inverse=True, return_counts=True)
            i = np.asarray(i).ravel()
            bad = ((c[inv] > 2) | (n[i] > 1)).reshape(3, m).any(0)
            if not bad.any():
                break
            g = g[~bad]
        V, F = close(v, g)
        if ok(V, F):
            return V, F
    return None


if __name__ == "__main__":
    from world import *

    W = World("thorax", members=["thorax", "vertebral_column", "skull"])
    for lv in ("full", "medium", "low"):
        for k in ("vertebra_t8", "occipital_bone", "vertebra_l4", "sacrum"):
            v, f = W.mesh(k, lv)
            q = mend(v, f)
            if q is None:
                print(lv, k, "NOT mended")
                continue
            V, F = q
            a = igl.AABB()
            a.init(v, f.astype(np.int64))
            b = igl.AABB()
            b.init(V, F)
            d1 = np.sqrt(np.asarray(a.squared_distance(v, f.astype(np.int64), np.ascontiguousarray(refine(V, F, 1.0)[0]))[0]).ravel()).max()
            d2 = np.sqrt(np.asarray(b.squared_distance(V, F, np.ascontiguousarray(v[np.unique(f)]))[0]).ravel())
            p = v[np.unique(f)][d2.argmax()]
            print(
                lv,
                k,
                len(f),
                ">",
                len(F),
                "new surface off by",
                round(d1, 2),
                "old points off by",
                round(d2.max(), 2),
                "at",
                p.round(1),
                "more than .3 off:",
                (d2 > 0.3).sum(),
            )
