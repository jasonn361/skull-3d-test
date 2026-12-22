"""Layer engine: keeps soft parts in their real order (bone < deep parts < capsule < ligaments on it) by moving
points of thin sheets a little along the surface normals, smoothly, until nothing that should lie on top dips below."""

import numpy as np, igl, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh


# ------------------------------------------------------------------ mesh helpers
def weld(v, f, tol=1e-4):
    k = np.round(v / tol).astype(np.int64)
    _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    g = inv[f]
    ok = (g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])
    return v[i], g[ok]


def edges(f):
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    u, inv, c = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    return u, inv.ravel(), c


def refine(v, f, L, keep=None, where=None):
    """conforming split of every edge longer than L (mm); keep: per-face labels carried along; where(points): only edges that pass such a place"""
    lab = np.zeros(len(f), int) if keep is None else np.asarray(keep)
    for _ in range(12):
        e, inv, _c = edges(f)
        ln = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
        mark = ln > L
        if where is not None and mark.any():
            i = np.nonzero(mark)[0]
            t = np.linspace(0, 1, 9)[:, None, None]
            mark[i] = where((v[e[i, 0]] * (1 - t) + v[e[i, 1]] * t).reshape(-1, 3)).reshape(9, -1).any(0)
        if not mark.any():
            break
        mid = np.full(len(e), -1)
        mid[mark] = len(v) + np.arange(mark.sum())
        v = np.vstack([v, (v[e[mark, 0]] + v[e[mark, 1]]) / 2])
        n = len(f)
        m = np.stack([mid[inv[:n]], mid[inv[n : 2 * n]], mid[inv[2 * n :]]], 1)  # mid of edges 01, 12, 20
        k = (m >= 0).sum(1)
        out, ol = [f[k == 0]], [lab[k == 0]]

        def add(sel, tris):
            for t in tris:
                out.append(np.stack(t, 1))
                ol.append(lab[sel])

        s = k == 3
        a, b, c = f[s].T
        x, y, z = m[s].T
        add(s, [(a, x, z), (x, b, y), (z, y, c), (x, y, z)])
        for r in range(3):  # one split edge (rotate it to 01)
            s = (k == 1) & (m[:, r] >= 0)
            a, b, c = f[s][:, r], f[s][:, (r + 1) % 3], f[s][:, (r + 2) % 3]
            x = m[s][:, r]
            add(s, [(a, x, c), (x, b, c)])
        for r in range(3):  # two split edges, the whole one is r (01)
            s = (k == 2) & (m[:, r] < 0)
            a, b, c = f[s][:, r], f[s][:, (r + 1) % 3], f[s][:, (r + 2) % 3]
            y = m[s][:, (r + 1) % 3]
            z = m[s][:, (r + 2) % 3]
            d1 = np.linalg.norm(v[a] - v[y], axis=1) < np.linalg.norm(v[b] - v[z], axis=1)
            for q, T in ((d1, [(a, b, y), (a, y, z), (z, y, c)]), (~d1, [(a, b, z), (b, y, z), (z, y, c)])):
                L_ = lab[s][q]
                for t in T:
                    out.append(
                        np.stack(
                            [
                                dict(a=a, b=b, c=c, y=y, z=z)[nm][q]
                                for nm in [
                                    ("a" if t_ is a else "b" if t_ is b else "c" if t_ is c else "y" if t_ is y else "z") for t_ in t
                                ]
                            ],
                            1,
                        )
                    )
                    ol.append(L_)
        f = np.vstack(out).astype(np.int64)
        lab = np.concatenate(ol)
    return (v, f) if keep is None else (v, f, lab)


def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2


def vnormals(v, f):
    n, a = fnormals(v, f)
    N = np.zeros_like(v)
    for k in range(3):
        p, q, r = v[f[:, k]], v[f[:, (k + 1) % 3]], v[f[:, (k + 2) % 3]]
        u, w = q - p, r - p
        c = (u * w).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1), 1e-12)
        np.add.at(N, f[:, k], n * np.arccos(np.clip(c, -1, 1))[:, None])
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def adj(n, f, w=None):
    e, _, _ = edges(f)
    d = np.ones(len(e)) if w is None else w[0](np.linalg.norm(w[1][e[:, 0]] - w[1][e[:, 1]], axis=1))
    return sp.coo_matrix((np.r_[d, d], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()


def bodies(n, f):
    return connected_components(adj(n, f), directed=False)[1]


def heat(v, f, x, length):
    """x smoothed over the surface with about this length (mm)"""
    n = len(v)
    W = adj(n, f)
    D = sp.diags(np.asarray(W.sum(1)).ravel())
    e, _, _ = edges(f)
    h2 = float(np.mean(((v[e[:, 0]] - v[e[:, 1]]) ** 2).sum(1)))
    A = sp.eye(n) + (length**2 / h2 / 1.0) * (D - W) / 6.0
    return spl.spsolve(A.tocsc(), x) if x.ndim == 1 else np.column_stack([spl.spsolve(A.tocsc(), x[:, i]) for i in range(x.shape[1])])


class Solid:
    """closed surface(s): signed distance (negative inside), nearest point"""

    def __init__(s, ms):
        V, F, o = [], [], 0
        s.own = []
        for i, (v, f) in enumerate(ms):
            V.append(v)
            F.append(f + o)
            o += len(v)
            s.own.append(np.full(len(f), i))
        s.v, s.f, s.own = np.vstack(V), np.vstack(F).astype(np.int64), np.concatenate(s.own)
        s.fn, s.fa = fnormals(s.v, s.f)
        s.tree = igl.AABB()
        s.tree.init(s.v, s.f)

    def near(s, p):
        d2, I, C = s.tree.squared_distance(s.v, s.f, np.ascontiguousarray(p))
        return np.sqrt(d2), np.asarray(I).ravel(), C

    def sd(s, p):
        d, I, C = s.near(p)
        w = igl.fast_winding_number(s.v, s.f, np.ascontiguousarray(p))
        return np.where(np.abs(w) > 0.5, -d, d), I, C


class Sheet:
    """open surface with an outer side: height above it, sideways offset past its edge, outward normal there"""

    def __init__(s, v, f, vn=None):
        s.v, s.f = v, f.astype(np.int64)
        s.vn = vnormals(v, s.f) if vn is None else vn
        s.tree = igl.AABB()
        s.tree.init(s.v, s.f)
        e, inv, c = edges(s.f)
        s.bnd = np.zeros(len(v), bool)
        s.bnd[e[c == 1].ravel()] = True

    def at(s, p):
        d2, I, C = s.tree.squared_distance(s.v, s.f, np.ascontiguousarray(p))
        I = np.asarray(I).ravel()
        t = s.f[I]
        B = igl.barycentric_coordinates(np.ascontiguousarray(C), s.v[t[:, 0]], s.v[t[:, 1]], s.v[t[:, 2]])
        B = np.clip(np.nan_to_num(B, nan=1 / 3), 0, 1)
        N = (s.vn[t] * B[:, :, None]).sum(1)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        q = p - C
        h = (q * N).sum(1)
        lat = np.linalg.norm(q - h[:, None] * N, axis=1)
        return h, lat, N, I, B


def pierce(va, fa, vb, fb, cap=None):
    """points where edges of A go through B (each about one mesh edge of crossing)"""
    e, _, _ = edges(fa)
    p, q = va[e[:, 0]], va[e[:, 1]]
    d = q - p
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-9
    p, d, L = p[ok], d[ok] / L[ok][:, None], L[ok]
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, np.ascontiguousarray(vb[fb], np.float32))
    r = sc.run(p.astype(np.float32), d.astype(np.float32), output=1)
    m = (r["primID"] >= 0) & (r["tfar"] <= L)
    return p[m] + d[m] * r["tfar"][m][:, None], r["primID"][m]


def crossing(a, b):
    """mm of line along which two surfaces run through each other (rough)"""
    x, _ = pierce(*a, *b)
    y, _ = pierce(*b, *a)
    P = np.vstack([x, y])
    if not len(P):
        return 0.0, P
    k = np.unique(np.round(P / 0.5).astype(int), axis=0)
    return round(len(k) * 0.5, 1), P


def _pseudo(s):
    """angle-weighted corner and edge normals: the side of a closed, clean surface a point lies on, without a winding number"""
    e, inv, c = edges(s.f)
    n = len(s.f)
    s.closed = bool((c == 2).all())
    if s.closed:
        E = np.zeros((len(e), 3))
        np.add.at(E, inv, np.tile(s.fn, (3, 1)))
        s.en = np.stack([E[inv[:n]], E[inv[n : 2 * n]], E[inv[2 * n :]]], 1)
        s.cn = vnormals(s.v, s.f)[s.f]


def _sd(s, p):
    d, I, C = s.near(p)
    if not hasattr(s, "closed"):
        _pseudo(s)
    if not s.closed or len(s.f) < 3000:
        w = igl.fast_winding_number(s.v, s.f, np.ascontiguousarray(p))
        return np.where(np.abs(w) > 0.5, -d, d), I, C
    t = s.f[I]
    b = np.nan_to_num(igl.barycentric_coordinates(np.ascontiguousarray(C), s.v[t[:, 0]], s.v[t[:, 1]], s.v[t[:, 2]]), nan=1 / 3)
    z = b < 1e-7
    k = z.sum(1)
    N = s.fn[I].copy()
    q = k == 1
    if q.any():
        N[q] = s.en[I[q], [{0: 1, 1: 2, 2: 0}[j] for j in np.argmax(z[q], 1)]]  # opposite corner 0 > edge 12, 1 > 20, 2 > 01
    q = k >= 2
    if q.any():
        N[q] = s.cn[I[q], np.argmax(b[q], 1)]
    return np.where(((p - C) * N).sum(1) < 0, -d, d), I, C


Solid.sd_wind = Solid.sd
Solid.sd = _sd
