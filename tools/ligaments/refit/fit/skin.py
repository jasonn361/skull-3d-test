"""Lays soft parts out in their real order. A part is a list of skins: its outer face only (a capsule is one skin; a flat ligament's
outer face is one skin and gets its thickness back at the end). Every skin is moved a little and smoothly until it clears what lies
under it (bone, cartilage, menisci, deeper skins); stretches that end inside a bone stay there and the ligament ends along a clean line."""

from paths import WORK
import numpy as np, time, pickle, scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import dijkstra, connected_components
from eng import *
from fields import *
from bands import faces_of, bodies_of

ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def border(v, f):
    e, inv, c = edges(f)
    d = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    return d[c[inv] == 1]


def skirt(v, f, bones, deep=1.3, reach=2.2, skip=None, side=False):
    """the skin's open rims are carried on into the bone they end on, so no gap opens along them; side: a free edge that runs towards the bone stays as it is (else a flap grows in its corner)"""
    b = border(v, f)
    if not len(b):
        return v, f
    u = np.unique(b)
    s, I, C = bones.sd(v[u])
    N = bones.fn[I]
    m = {x: i for i, x in enumerate(u)}
    nb = [[] for _ in u]
    for a, q in b:
        nb[m[a]].append(m[q])
        nb[m[q]].append(m[a])
    for _ in range(3):
        N = np.array([N[[i] + nb[i]].sum(0) for i in range(len(u))])
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    ok = np.abs(s) < reach
    if skip is not None:
        ok &= ~skip(v[u])
    if side:
        t = np.array([np.subtract(*v[u[nb[i][:2]]]) if len(nb[i]) > 1 else np.zeros(3) for i in range(len(u))])
        t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        ok &= ~((np.abs(s) > 0.5) & (np.abs(((C - v[u]) / np.maximum(np.abs(s), 1e-9)[:, None] * t).sum(1)) > 0.5))
    w = C - N * deep
    new = len(v) + np.cumsum(ok) - 1
    V = np.vstack([v, w[ok]])
    F = []
    for a, q in b:
        i, j = m[a], m[q]
        if ok[i] and ok[j]:
            F += [[q, a, new[i]], [q, new[i], new[j]]]
        elif ok[i]:
            F += [[q, a, new[i]]]
        elif ok[j]:
            F += [[q, a, new[j]]]
    return V, np.vstack([f, np.array(F, np.int64).reshape(-1, 3)])


def outward(v, base, reach=8.0, sig=2.5):
    """direction away from the bone round each point"""
    c = base.v[base.f].mean(1)
    t = cKDTree(c)
    k = min(80, len(c))
    D, I = t.query(v, k=k, distance_upper_bound=reach)
    ok = np.isfinite(D)
    I = np.where(ok, I, 0)
    w = np.where(ok, np.exp(-((D / sig) ** 2) / 2), 0) * base.fa[I]
    R = (base.fn[I] * w[..., None]).sum(1)
    far = w.sum(1) < 1e-9
    if far.any():
        d, I, C = base.near(v[far])
        R[far] = v[far] - C
    return R / np.maximum(np.linalg.norm(R, axis=1), 1e-9)[:, None]


def outer_face(v, f, base, up=None):
    """the face of a flat ligament that looks away from the bone (None when the part is not a flat band)"""
    S, rim, a = faces_of(v, f)
    n, _ = fnormals(v, f)
    c = v[f].mean(1)
    tot = a.sum()
    if len(S) < 2:
        return None

    def score(q):
        R = np.tile(np.asarray(up, float), (len(q), 1)) if up is not None else outward(c[q], base)
        return ((n[q] * R).sum(1) * a[q]).sum() / a[q].sum()

    if S[1][1] >= 0.55 * S[0][1] and S[0][1] + S[1][1] >= 0.55 * tot:
        sc = [score(S[0][0]), score(S[1][0])]
        k = int(np.argmax(sc))
        return compact(v, f[S[k][0]]), round(sc[k], 2)
    # a band with folds: its pieces are sorted by the way they look
    sc = [score(q) for q, _a in S]
    P = [S[i][0] for i in range(len(S)) if sc[i] > 0]
    N = [S[i][0] for i in range(len(S)) if sc[i] <= 0]
    A, B = sum(a[q].sum() for q in P), sum(a[q].sum() for q in N)
    if (
        not P
        or not N
        or min(A, B) < 0.7 * max(A, B)
        or A + B < 0.55 * tot
        or 2 * abs((lambda w: np.einsum("ij,ij->i", w[f[:, 0]], np.cross(w[f[:, 1]], w[f[:, 2]])).sum() / 6)(v - v.mean(0))) / tot > 1.5
    ):
        return None
    return compact(v, f[np.concatenate(P)]), round(float(np.mean([x for x in sc if x > 0])), 2)


def isocut(v, f, x):
    """keeps the side where x > 0; triangles are divided along the line x = 0"""
    x = np.where(np.abs(x) < 1e-3, 1e-3, x)
    s = x > 0
    k = s[f].sum(1)
    out = [f[k == 3]]
    V = [v]
    X = [x]
    E = {}
    n = len(v)
    new = []

    def mid(a, b):
        q = (min(a, b), max(a, b))
        if q not in E:
            t = x[a] / (x[a] - x[b])
            E[q] = n + len(new)
            new.append(v[a] + (v[b] - v[a]) * t)
        return E[q]

    T = []
    for t in f[(k == 1) | (k == 2)]:
        i = [j for j in range(3) if s[t[j]] != (s[t].sum() == 2)][0]
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]  # a: the corner alone on its side
        p, q = mid(a, b), mid(a, c)
        if s[a]:
            T.append((a, p, q))
        else:
            T += [(p, b, c), (p, c, q)]
    if new:
        V.append(np.array(new))
    V = np.vstack(V)
    F = np.vstack([out[0], np.array(T, np.int64).reshape(-1, 3)])
    return compact(*weld(V, F)) if len(F) else (np.zeros((0, 3)), np.zeros((0, 3), np.int64))


def trim(v, f, bones, lay, length=1.6, hold=None, minarea=3.0, deep=99.0):
    """a band's end is cut along a smooth line where it is `lay` mm deep in the bone; a stretch in the middle that the bone swallows is kept (it is laid on top later), unless the bone stands out through it by more than `deep`"""
    d = bones.sd(v)[0]
    x = heat(v, f, np.clip(d, -2.5, 2.5), length) + lay
    if hold is not None:
        x = np.where(hold(v), 1.0, x)
    b = np.zeros(len(v), bool)
    b[border(v, f).ravel()] = True
    e, _, _ = edges(f)

    def spots(r):
        q = r[e[:, 0]] & r[e[:, 1]]
        l = connected_components(sp.coo_matrix((np.ones(q.sum()), (e[q, 0], e[q, 1])), (len(v), len(v))), directed=False)[1]
        return [r & (l == c) for c in np.unique(l[r])]

    for m in spots(d < -0.2):  # a slim bone that stands out through the skin: an opening round it
        if deep < 90 and not (m & b).any() and d[m].min() < -deep:
            k = m.copy()
            [k.__setitem__(e[k[e].any(1)].ravel(), True) for _ in range(3)]
            x = np.where(k, np.minimum(x, heat(v, f, np.clip(d, -2.5, 2.5), 0.7) + 0.15), x)
    r = x <= 0
    if not r.any():
        return v, f
    for m in spots(r):
        if not (m & b).any() and d[m].min() > -deep:
            x[m] = 0.05
    v, f = isocut(v, f, x)
    if not len(f):
        return v, f
    lb = bodies(len(v), f)[f[:, 0]]
    A = np.bincount(lb, fnormals(v, f)[1])
    return compact(v, f[(A[lb] > minarea) | (A[lb] > 0.3 * A.sum())])


class Near:
    """distances to a solid, asked again only for points that are close to it"""

    def __init__(s, S, far=2.5, every=6):
        s.S, s.far, s.every, s.k = S, far, every, 0

    def __call__(s, v):
        if s.k % s.every == 0:
            s.d, s.I, s.C = [x.copy() for x in s.S.sd(v)]
        else:
            q = np.nonzero(s.d < s.far)[0]
            if len(q):
                d, I, C = s.S.sd(v[q])
                s.d[q] = d
                s.I[q] = I
                s.C[q] = C
        s.k += 1
        return s.d, s.I, s.C


class NearSheet:
    def __init__(s, S, every=6):
        s.S, s.every, s.k = S, every, 0

    def __call__(s, v):
        if s.k % s.every == 0:
            s.h, s.l, s.N = [x.copy() for x in s.S.at(v)[:3]]
            s.q = np.nonzero((np.abs(s.h) < 4) & (s.l < 3))[0]
        elif len(s.q):
            h, l, N = s.S.at(v[s.q])[:3]
            s.h[s.q] = h
            s.l[s.q] = l
            s.N[s.q] = N
        s.k += 1
        return s.h, s.l, s.N


def _trimmed(v, f, bones, lay, short, hold):
    """ends that only just dip into the bone stay whole (they are brought out), deeper ones are cut"""
    d = bones.sd(v)[0]
    x = heat(v, f, np.clip(d, -2.5, 2.5), 1.6) + lay
    if hold is not None:
        x = np.where(hold(v), 1.0, x)
    r = x <= 0
    if not r.any():
        return v, f
    e, _, _ = edges(f)
    n = len(v)
    ln = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    G = sp.coo_matrix((np.r_[ln, ln], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    keep = np.zeros(n, bool)
    if (~r).any():
        g = dijkstra(G, indices=np.unique(e[r[e[:, 0]] != r[e[:, 1]]]), min_only=True, limit=30.0)
        g = np.where(np.isfinite(g), g, 30.0)
        q = r[e[:, 0]] & r[e[:, 1]]
        l = connected_components(sp.coo_matrix((np.ones(q.sum()), (e[q, 0], e[q, 1])), (n, n)), directed=False)[1]
        for c in np.unique(l[r]):
            m = r & (l == c)
            if short and g[m].max() < short and d[m].min() > -2.2:
                keep |= m
    h = (lambda p: keep) if hold is None else (lambda p: keep | hold(p))
    return trim(v, f, bones, lay, hold=h)


def soften(v, f, r):
    """rounds the corners and small teeth of an open sheet's outline (about r mm); its middle goes along"""
    b = border(v, f)
    if not len(b) or r <= 0:
        return v
    n = len(v)
    on = np.unique(b)
    W = sp.coo_matrix((np.ones(2 * len(b)), (np.r_[b[:, 0], b[:, 1]], np.r_[b[:, 1], b[:, 0]])), (n, n)).tocsr()
    W = sp.diags(1 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
    l = connected_components(W + W.T, directed=False)[1]
    ln = np.linalg.norm(v[b[:, 0]] - v[b[:, 1]], axis=1)
    per = np.bincount(l[b[:, 0]], ln, minlength=l.max() + 1)
    cnt = np.bincount(l[b[:, 0]], minlength=l.max() + 1)
    step = per / np.maximum(cnt, 1)
    w = v.copy()
    rr = np.minimum(r, 0.045 * per)
    it = np.ceil((rr / np.maximum(step, 1e-6)) ** 2 * 4).astype(int)[l]
    q = np.zeros(n, bool)
    q[on] = True
    for i in range(int(it[on].max())):
        a = q & (i < it)
        w[a] += 0.5 * ((W @ w) - w)[a]
        w[a] -= 0.53 * ((W @ w) - w)[a]
    d = np.zeros_like(v)
    d[on] = (w - v)[on]
    e, _, _ = edges(f)
    A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(40):
        x = A @ d
        d[~q] = x[~q]
    return v + d


class Skin:
    def __init__(s, v, f, bones, L=1.0, rho=2.0, lay=0.9, m=0.5, hold=None, thick=None, short=2.6, cutend=False, soft=0.0, sink=None):
        """lay: a stretch at most this deep (mm) under the bone's surface is brought out onto it, deeper stretches stay inside.
        m: how far the skin stands over the bone. thick: a flat ligament's thickness (None: a capsule, one skin)"""
        v, f = refine(*weld(v, f), L)
        if cutend:
            v, f = _trimmed(v, f, bones, lay, short, hold)
            hold = lambda p: np.ones(len(p), bool)
        if soft and len(f):
            v = soften(v, f, soft)
        s.v0, s.f = v, f
        s.n = len(s.v0)
        s.v = s.v0.copy()
        s.vn = vnormals(s.v, s.f)
        s.m = m
        s.thick = thick
        s.bones = bones
        s.body = bodies(s.n, s.f)
        P = cKDTree(s.v0).query_pairs(rho, output_type="ndarray")
        P = P[s.body[P[:, 0]] == s.body[P[:, 1]]]
        w = np.exp(-((s.v0[P[:, 0]] - s.v0[P[:, 1]]) ** 2).sum(1) / (2 * (rho / 2) ** 2))
        W = sp.coo_matrix((np.r_[w, w], (np.r_[P[:, 0], P[:, 1]], np.r_[P[:, 1], P[:, 0]])), (s.n, s.n)).tocsr()
        r = np.asarray(W.sum(1)).ravel()
        s.W = sp.diags(1 / np.maximum(r, 1e-12)) @ W
        s.has = r > 0
        d = bones.sd(s.v0)[0]
        x = (
            heat(s.v0, s.f, np.clip(d, -2.5, 2.5), 1.2) if thick is not None else np.clip(d, -2.5, 2.5)
        ) + lay  # (a capsule goes straight into the bone at its rims)
        if hold is not None:
            x = np.where(hold(s.v0), 1.0, x)
        if sink is not None:
            x = np.where(sink(s.v0), -1.0, x)
            short = 0  # (an end that is to stay inside the bone)
        e, _, _ = edges(s.f)
        if short and (x <= 0).any() and (x > 0).any():
            ln = np.linalg.norm(s.v0[e[:, 0]] - s.v0[e[:, 1]], axis=1)
            G = sp.coo_matrix((np.r_[ln, ln], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (s.n, s.n)).tocsr()
            src = np.unique(e[(x[e[:, 0]] > 0) != (x[e[:, 1]] > 0)])
            g = dijkstra(G, indices=src, min_only=True, limit=30.0)
            g = np.where(np.isfinite(g), g, 30.0)
            r = x <= 0
            q = r[e[:, 0]] & r[e[:, 1]]
            l = connected_components(sp.coo_matrix((np.ones(q.sum()), (e[q, 0], e[q, 1])), (s.n, s.n)), directed=False)[1]
            for c in np.unique(l[r]):
                m_ = r & (l == c)
                if g[m_].max() < short and d[m_].min() > -2.2:
                    x[m_] = 0.05
        if thick is None and (x <= 0).any():
            r = x <= 0
            b = np.zeros(s.n, bool)
            b[border(s.v0, s.f).ravel()] = True
            q = r[e[:, 0]] & r[e[:, 1]]
            l = connected_components(sp.coo_matrix((np.ones(q.sum()), (e[q, 0], e[q, 1])), (s.n, s.n)), directed=False)[1]
            t = np.isin(l, np.unique(l[r & b]))
            x = np.where(r & ~t & b.any(), 0.05, x)
        s.s = x
        cr = (x[e[:, 0]] > 0) != (x[e[:, 1]] > 0)
        src = np.unique(e[cr])
        s.geo = np.full(s.n, 6.0)
        s.root = x <= 0
        if len(src):
            ln = np.linalg.norm(s.v0[e[:, 0]] - s.v0[e[:, 1]], axis=1)
            G = sp.coo_matrix((np.r_[ln, ln], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (s.n, s.n)).tocsr()
            g = dijkstra(G, indices=src, min_only=True, limit=6.0)
            s.geo = np.where(np.isfinite(g), g, 6.0)

    def lay(s, solids=(), under=(), gap=0.35, n=40, relax=0, rl=0.35, over=(), fill=0, fix=None):
        """solids: [(Solid, lower, upper)] heights to keep over them (mm, or functions of the points; upper None = free); under: deeper skins; over: skins this one stays below"""
        p = s
        val = lambda x: x(p.v0) if callable(x) else np.full(p.n, 1e9 if x is None else float(x))
        ramp = 0.1 + 0.7 * p.geo
        free = ~p.root
        u = np.zeros_like(p.v0)
        lim = [(Near(S), val(lo), val(hi)) for S, lo, hi in [(p.bones, p.m, None)] + [(x + (None,))[:3] for x in solids]]
        box = (p.v0.min(0) - 4, p.v0.max(0) + 4)
        un = [NearSheet(S) for S in under if (S.v.min(0) < box[1]).all() and (S.v.max(0) > box[0]).all()]
        ov = [NearSheet(S) for S in over if (S.v.min(0) < box[1]).all() and (S.v.max(0) > box[0]).all()]
        v = p.v0
        for it in range(n):
            al = 0.12 if it >= n - 10 else 0.5
            u2 = p.W @ u
            u[p.has] = (1 - al) * u[p.has] + al * u2[p.has]
            v = p.v0 + u
            if it < relax:
                w = p.W @ v
                q = p.has & free & (p.geo > 1.0)
                v[q] += rl * min(1.0, 2.0 * (1 - it / relax)) * (w - v)[q]
            for S in ov:
                h, lat, N = S(v)
                g = 1.2 * np.maximum(lat - 0.4, 0) - gap
                a = free & (h > g) & (h < 4.0) & (lat < 1.6)
                v[a] -= (N * np.minimum(h - g, 0.35)[:, None])[a]
            for k, (S, lo, hi) in enumerate(lim):
                d, I, C = S(v)
                q = (v - C) * np.where(d < 0, -1.0, 1.0)[:, None]
                l = np.linalg.norm(q, axis=1)
                dr = np.where((l > 0.05)[:, None], q / np.maximum(l, 1e-9)[:, None], S.S.fn[I])
                g = np.minimum(lo, ramp)
                a = free & (d < g)
                v[a] += (dr * (g - d)[:, None])[a]
                a = free & (d > hi) & (d < hi + 3)
                v[a] -= (dr * (d - hi)[:, None])[a]
                if k == 0:
                    ub = -np.minimum(0.35, ramp)
                    a = p.root & (d > ub) & (d < 2.5)
                    v[a] -= (dr * (d - ub)[:, None])[a]
            for S in un:
                h, lat, N = S(v)
                g = np.minimum(gap, ramp)
                a = free & (h < g) & (h > -2.5) & (lat < 0.2)
                v[a] += (N * (g - h)[:, None])[a]
            if fix is not None:
                v = fix(v)  # (a limit of its own, such as the midline)
            u = v - p.v0
        if fill:  # small hollows between points that a sharp bone edge pushed out are filled: only ever outward
            e, _, _ = edges(p.f)
            A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (p.n, p.n)).tocsr()
            A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
            b = np.zeros(p.n, bool)
            b[border(v, p.f).ravel()] = True
            q = free & ~b
            N = vnormals(v, p.f)
            for _ in range(8):
                N = N + A @ N
                N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
            for _ in range(fill):
                w = A @ v - v
                h = (w * N).sum(1)
                t = w - N * h[:, None]
                v = v + np.where(q[:, None], 0.5 * t + N * (0.6 * np.maximum(h, 0))[:, None], 0)
            u = v - p.v0
        p.v = v
        p.vn = vnormals(v, p.f)
        p.moved = np.linalg.norm(u, axis=1)
        return p

    def top(s):
        """the visible part of the skin, for the parts that lie on it"""
        g = s.f[(~s.root)[s.f].all(1)]
        return Sheet(s.v, g, s.vn) if len(g) else None

    def solid(s):
        """closed shape: the skin, its inner face and the rim between them"""
        if s.thick is None:
            return s.v, s.f
        N = s.vn.copy()
        for _ in range(3):
            q = s.W @ N
            N[s.has] = (N + q)[s.has]
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        b = border(s.v, s.f)
        n = s.n
        F = [s.f, s.f[:, ::-1] + n]
        if len(b):
            F += [np.stack([b[:, 1], b[:, 0], b[:, 0] + n], 1), np.stack([b[:, 1], b[:, 0] + n, b[:, 1] + n], 1)]
        return np.vstack([s.v, s.v - N * s.thick]), np.vstack(F)


class Part:
    def __init__(s, pid, skins):
        s.id = pid
        s.skins = skins

    def tops(s):
        return [t for t in (x.top() for x in s.skins) if t is not None]

    def solid(s):
        V, F, o = [], [], 0
        for x in s.skins:
            v, f = x.solid()
            V.append(v)
            F.append(f + o)
            o += len(v)
        return np.vstack(V), np.vstack(F)


def band(
    pid,
    v,
    f,
    bones,
    solids=(),
    under=(),
    up=None,
    L=1.0,
    m=0.5,
    lay=0.9,
    gap=0.35,
    thick=0.7,
    rho=2.0,
    n=40,
    order=None,
    log=None,
    hold=None,
):
    """a ligament made of flat bodies (order: deep ones first), each laid on what is under it; solid bodies are moved as a whole"""
    B = bodies_of(v, f)
    B = [B[i] for i in order(B)] if order else B
    out = []
    under = list(under)
    for q in B:
        o = outer_face(*q, bones, up)
        if o is None:
            x = Skin(*q, bones, L=L, rho=rho, lay=lay, m=m, hold=hold)
            x.whole = True
        else:
            x = Skin(*o[0], bones, L=L, rho=rho, lay=lay, m=m, thick=thick, hold=hold)
        x.lay(solids, under, gap=gap, n=n)
        t = x.top()
        if t is not None:
            under.append(t)
        out.append(x)
    p = Part(pid, out)
    if log:
        mv = np.concatenate([x.moved[~x.root] for x in out]) if any((~x.root).any() for x in out) else np.zeros(1)
        print(
            f"{pid:32s} bodies {len(out)} flat {sum(x.thick is not None for x in out)} n {sum(x.n for x in out):5d} root {np.mean(np.concatenate([x.root for x in out])):.2f} moved mean {mv.mean():.2f} p95 {np.percentile(mv,95):.2f} max {mv.max():.2f} {time.time()-log:.1f}s",
            flush=True,
        )
    return p


def save(path, parts):
    """id > (closed shape v, f, its skins [(v, f, inside the bone?)])"""
    pickle.dump(
        {("lig." + p.id if not p.id.startswith("lig.") else p.id): p.solid() + ([(x.v, x.f, x.root) for x in p.skins],) for p in parts},
        open(path, "wb"),
    )


def tops(rec):
    """the visible outer faces of a saved part"""
    return [Sheet(v, f[(~r)[f].all(1)], vnormals(v, f)) for v, f, r in rec[2] if (~r)[f].all(1).any()]
