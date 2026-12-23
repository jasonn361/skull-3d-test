"""A flat ligament in the source is a sheet with a constant thickness of about half a millimetre: two faces and a narrow rim. Finds
the two faces, so that the outer one can be laid out on its own and given its thickness back afterwards."""

from fields import *
from scipy.sparse.csgraph import connected_components
import scipy.sparse as sp


def faces_of(v, f, ang=55.0, thick=0.8):
    """list of (faces index array, area) of smooth pieces: rim faces are left out"""
    L = np.stack([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
    rim = (L.min(1) < thick) & (L.max(1) > 1.7 * L.min(1))
    n, a = eng.fnormals(v, f)
    e, inv, c = eng.edges(f)
    m = len(f)
    own = [[] for _ in e]
    for i, k in enumerate(inv):
        own[k].append(i % m)
    P = [
        (o[0], o[1]) for o in own if len(o) == 2 and not rim[o[0]] and not rim[o[1]] and (n[o[0]] * n[o[1]]).sum() > np.cos(np.radians(ang))
    ]
    P = np.array(P).reshape(-1, 2).astype(int)
    l = connected_components(sp.coo_matrix((np.ones(len(P)), (P[:, 0], P[:, 1])), (m, m)), directed=False)[1]
    out = [np.nonzero((l == q) & ~rim)[0] for q in np.unique(l[~rim])]
    out = sorted(out, key=lambda x: -a[x].sum())
    # small triangles at the ends look like rim by their shape: they belong to the face they run on from without a bend
    big = [x for x in out if a[x].sum() > 0.015 * a.sum()]
    lab = np.full(m, -1)
    for i, x in enumerate(big):
        lab[x] = i
    Q = (
        np.array([(o[0], o[1]) for o in own if len(o) == 2 and (n[o[0]] * n[o[1]]).sum() > np.cos(np.radians(40.0))])
        .reshape(-1, 2)
        .astype(int)
    )
    Q = np.vstack([Q, Q[:, ::-1]])
    for _ in range(40):
        k = (lab[Q[:, 0]] < 0) & (lab[Q[:, 1]] >= 0)
        if not k.any():
            break
        lab[Q[k, 0]] = lab[Q[k, 1]]
    out = [np.nonzero(lab == i)[0] for i in range(len(big))]
    out = sorted(out, key=lambda x: -a[x].sum())
    return [(x, a[x].sum()) for x in out], rim & (lab < 0), a


def bodies_of(v, f):
    lb = eng.bodies(len(v), f)
    return [compact(v, f[lb[f[:, 0]] == i]) for i in range(lb.max() + 1)]


if __name__ == "__main__":
    import raws as _raws

    for r in _raws.D:
        R = _raws.raw(r)
        row = []
        for k in R:
            v, f = raw(r)(k[4:])
            for i, (bv, bf) in enumerate(bodies_of(v, f)):
                S, rim, a = faces_of(bv, bf)
                t = a.sum()
                s = [round(x[1] / t, 2) for x in S[:3]]
                vol = abs(np.einsum("ij,ij->i", bv[bf[:, 0]], np.cross(bv[bf[:, 1]], bv[bf[:, 2]])).sum() / 6)
                row.append(f"{k[4:]}#{i} f{len(bf)} rim{a[rim].sum()/t:.2f} {s} th{2*vol/t:.2f}")
        print("==", r)
        print("\n".join(row))
