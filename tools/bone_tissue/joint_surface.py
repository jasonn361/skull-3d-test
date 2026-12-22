# Where the joint cartilage of a cut view lies: on the joint surfaces that the model's own source marks on each bone
# (joint_marks.json), ending along a smooth line.
#
# The source marks whole triangles, so the border it gives is the zigzag of their sides (up to 5 mm a step on the femur).
# Living cartilage ends along a smooth line. So every piece of joint surface gets a measure on the bone, 1 well inside
# and 0 well outside, evened out over about half a source triangle (heat flow on the bone's surface), and the piece ends
# where its measure passes the level at which the area inside is exactly the area the source marks: the line runs
# through the middle of the zigzag and no piece gains or loses area. (The same rule as the app's own sheets of joint
# cartilage, tools/cartilage/articular.py; this one needs only numpy.)
#
# Two rows of small joints the source leaves out on one side or on both: the facets by which the bases of the
# metacarpals 2-5 and of the metatarsals 2-5 meet each other. Where the source marks one bone's facet, the neighbour's
# lies opposite it; where it marks neither, the facets are the parts of the two bases that lie against each other (of the
# third and fourth metatarsals' bases only the upper part: "at the dorsal angle of the base", Gray's Anatomy). Two of
# these joints are made by two small facets with rough bone between them: third with fourth metacarpal, second with third
# metatarsal (Gray's Anatomy; Kenhub).
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from joint_marks import marks

EVEN = 0.45                       # how far the border is evened out, as a part of the source triangles' side there
GRID = (0.0005, 0.0016)           # side (m) of the grid the border is worked out on: a third of a source triangle's, within these
ROUND = 0.007                     # the grid covers the joint surfaces and this much (m) round them
TOUCH = 0.0014                    # two bases lie against each other where they are nearer than this (m)
FACE = 0.0030                     # a facet opposite a marked one: at most this far from it
DEEP = 0.0085                     # and the facets reach at most this far down from the base's own joint surface
ROUGH = 0.0027                    # the rough strip between two facets of one joint (m)


def sides(F):
    """The triangles' sides: each once (a < b), and for every triangle the numbers of its sides ab, bc, ca."""
    s = np.sort(F[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    e, inv = np.unique(s, axis=0, return_inverse=True)
    return e, inv.reshape(-1, 3)


def cut_sides(F, side, cut, first):
    """The triangles after every side flagged in `cut` got a new point (numbered from `first`), and which triangle each
    came from. Neighbours stay joined: a side has the same new point on both sides of it."""
    num = np.full(len(cut), -1)
    num[cut] = first + np.arange(int(cut.sum()))
    ab, bc, ca = num[side].T
    a, b, c = F.T
    code = (ab >= 0) * 1 + (bc >= 0) * 2 + (ca >= 0) * 4
    out, par = [], []
    for k, tris in ((0, [(a, b, c)]), (7, [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]),
                    (1, [(a, ab, c), (ab, b, c)]), (2, [(a, b, bc), (a, bc, c)]), (4, [(a, b, ca), (ca, b, c)]),
                    (6, [(a, b, bc), (a, bc, ca), (ca, bc, c)]), (5, [(a, ab, ca), (ab, b, c), (ab, c, ca)]),
                    (3, [(a, ab, c), (ab, bc, c), (ab, b, bc)])):
        w = np.where(code == k)[0]
        for t in tris if len(w) else ():
            out.append(np.stack(t, 1)[w])
            par.append(w)
    return np.concatenate(out), np.concatenate(par)


def areas(V, F):
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-20)


def nearest(q, S, chunk=2000):
    """For each point of q the number of the nearest point of S and its distance."""
    i, d = np.zeros(len(q), np.int64), np.zeros(len(q))
    s2 = (S ** 2).sum(1)
    for k in range(0, len(q), chunk):
        p = q[k:k + chunk]
        D = s2 - 2 * (p @ S.T)
        j = D.argmin(1)
        i[k:k + chunk] = j
        d[k:k + chunk] = np.linalg.norm(p - S[j], axis=1)
    return i, d


class Near:
    """Finds the nearest of many points S to a point, when it lies within r."""

    def __init__(self, S, r):
        self.S, self.r = S, r
        self.lo = S.min(0) - r
        self.dim = np.floor((S.max(0) - self.lo) / r).astype(np.int64) + 3
        k = self.key(np.floor((S - self.lo) / r).astype(np.int64))
        self.order = np.argsort(k, kind='stable')
        self.cells, self.start, self.count = np.unique(k[self.order], return_index=True, return_counts=True)

    def key(self, c):
        return c[:, 0] + self.dim[0] * (c[:, 1] + self.dim[1] * c[:, 2])

    def __call__(self, q):
        """The number of the nearest point (-1: none within r) and its distance."""
        best, d = np.full(len(q), -1), np.full(len(q), self.r)
        c = np.floor((q - self.lo) / self.r).astype(np.int64)
        for o in np.ndindex(3, 3, 3):
            cc = c + np.array(o) - 1
            w = np.where(((cc >= 0) & (cc < self.dim)).all(1))[0]
            k = self.key(cc[w])
            at = np.minimum(np.searchsorted(self.cells, k), len(self.cells) - 1)
            m = self.cells[at] == k
            w, at = w[m], at[m]
            for j in range(self.count[at].max() if len(at) else 0):
                g = self.count[at] > j
                w, at = w[g], at[g]
                i = self.order[self.start[at] + j]
                dd = np.linalg.norm(q[w] - self.S[i], axis=1)
                n = dd < d[w]
                d[w[n]], best[w[n]] = dd[n], i[n]
        return best, d


def pieces(F, on):
    """The connected pieces of the flagged triangles: a number for each (-1: not flagged)."""
    w = np.where(on)[0]
    lab = np.full(len(F), -1)
    if not len(w):
        return lab
    _, side = sides(F[w])
    own = np.arange(len(w))
    for _ in range(4 * len(w)):                       # the lowest number spreads over shared sides
        low = np.full(side.max() + 1, len(w))
        for k in range(3):
            np.minimum.at(low, side[:, k], own)
        new = np.minimum(own, low[side].min(1))
        new = np.minimum(new, own[new])
        if (new == own).all():
            break
        own = new
    lab[w] = np.unique(own, return_inverse=True)[1]
    return lab


def heat(V, F, mass, t, U, steps=4):
    """U (one column per piece) after flowing over the surface for the time t (one per triangle), by implicit steps."""
    a, b, w = [], [], []
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):                 # the angle at i, the side jk facing it
        u, v = V[F[:, j]] - V[F[:, i]], V[F[:, k]] - V[F[:, i]]
        cot = (u * v).sum(1) / (np.linalg.norm(np.cross(u, v), axis=1) + 1e-20)
        a.append(F[:, j]), b.append(F[:, k]), w.append(np.clip(cot, 0.02, 20) / 2 * t / steps)
    a, b, w = (np.concatenate(x) for x in (a, b, w))
    n = len(V)
    dia = mass + np.bincount(a, w, n) + np.bincount(b, w, n)

    def A(x):
        d = w * (x[a] - x[b])
        return mass * x + np.bincount(a, d, n) - np.bincount(b, d, n)
    out = U.copy()
    for c in range(U.shape[1]):
        x = U[:, c].copy()
        for _ in range(steps):
            rhs = mass * x
            r = rhs - A(x)
            z = r / dia
            p, rz = z.copy(), r @ z
            stop = 1e-10 * (rhs @ (rhs / dia) + 1e-30)
            for _ in range(500):
                if rz <= stop:
                    break
                Ap = A(p)
                al = rz / (p @ Ap)
                x += al * p
                r -= al * Ap
                z = r / dia
                rz, old = r @ z, rz
                p = z + (rz / old) * p
        out[:, c] = x
    return out


def area_above(vals, area, c):
    """The area on which a measure given at the triangles' corners (straight in between) is above c."""
    x = np.sort(vals - c, axis=1)
    x0, x1, x2 = x.T
    fr = np.where(x0 >= 0, 1.0, 0.0)
    m = (x0 < 0) & (x1 >= 0)
    fr[m] = 1.0 - x0[m] ** 2 / np.maximum((x0[m] - x1[m]) * (x0[m] - x2[m]), 1e-30)
    m = (x1 < 0) & (x2 > 0)
    fr[m] = x2[m] ** 2 / np.maximum((x2[m] - x0[m]) * (x2[m] - x1[m]), 1e-30)
    return float((fr * area).sum())


def dots(V, F, step):
    """Points spread over triangles, at most `step` apart, and the triangle each lies on."""
    P, T = [], []
    n = np.clip(np.ceil(np.sqrt(areas(V, F) * 4 / math.sqrt(3)) * 1.4 / step).astype(int), 1, 40)
    for k in np.unique(n):
        w = np.where(n == k)[0]
        ij = np.array([(i + 1 / 3, j + 1 / 3) for i in range(k) for j in range(k - i)] + [(i + 2 / 3, j + 2 / 3) for i in range(k - 1) for j in range(k - 1 - i)]) / k
        b = np.column_stack([1 - ij.sum(1), ij])
        P.append(np.einsum('bk,tkx->tbx', b, V[F[w]]).reshape(-1, 3))
        T.append(np.repeat(w, len(b)))
    return np.concatenate(P), np.concatenate(T)


class JointSurface:
    """The joint surfaces of one bone. P, I: the app's bone; on: its marked triangles; neighbours: other bones it meets by
    side facets, as (their points, triangles, marked triangles, whether by two facets); end: the direction of the bases'
    joint end; back: where given, two bases that lie against each other have their facet only on the side of them that
    faces this way."""

    def __init__(self, P, I, on, neighbours=(), end=None, back=None):
        _, one, w = np.unique(np.round(P * 1e6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        V, F = P[one], w.ravel()[I]
        src = np.sqrt(areas(V, F) * 4 / math.sqrt(3))                       # each source triangle's side
        near = on.copy()
        spots = []
        if neighbours:
            reach = lambda X, T, m: (X[T[m]].mean(1) @ end).max()            # how far up the bone's marked base goes
            for Q, K, m, two in neighbours:
                top = min(reach(V, F, on), reach(Q, K, m)) - DEEP            # the facets lie beside the shorter base's end
                S2, t2 = dots(V, F, 0.0012)
                k = S2 @ end > top
                S2, t2 = S2[k], t2[k]
                S, t = dots(Q, K, 0.0006)
                k = S @ end > top
                S, t = S[k], t[k]
                find = Near(S, FACE)
                w = find(S2)[0] >= 0
                near[np.unique(t2[w])] = True
                Sn = normals(Q, K)[t]
                j = Near(S2, FACE)(S)[0]                   # does the source mark the neighbour's facet for this bone?
                opp = m[t] & (j >= 0) & ((Sn * normals(V, F)[t2][j]).sum(1) < -0.5)
                spots.append((S2[w], find, Sn, opp, opp.sum() * areas(Q, K).sum() / len(k) > 10e-6, top, S[opp] if two else None))
        for _ in range(3):                                                  # and what lies round them
            v = np.zeros(len(V), bool)
            v[F[near]] = True
            near = v[F].any(1)
        par = np.where(near)[0]
        used, f = np.unique(F[near], return_inverse=True)
        f = f.reshape(-1, 3)
        v = V[used]
        h = min(GRID[1], max(GRID[0], float(np.median(src[on])) / 3))
        core = np.concatenate([dots(V, F[on], 0.004)[0]] + [x[0][::4] for x in spots])
        for _ in range(12):
            keep = on[par]
            r = np.linalg.norm(v[f] - v[f].mean(1)[:, None], axis=2).max(1)
            keep[~keep] = nearest(v[f[~keep]].mean(1), core)[1] < ROUND + r[~keep]
            f, par = f[keep], par[keep]
            e, s = sides(f)
            cut = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > h
            if not cut.any():
                break
            f, p = cut_sides(f, s, cut, len(v))
            v = np.vstack([v, v[e[cut]].mean(1)])
            par = par[p]
        used, f = np.unique(f, return_inverse=True)
        v, f = v[used], f.reshape(-1, 3)
        ta = areas(v, f)
        on_f, side = on[par].copy(), src[par]
        c, n = v[f].mean(1), normals(v, f)
        for S, find, Sn, Sm, marked, top, two in spots:
            i, d = find(c)
            facing = (i >= 0) & ((n * Sn[i]).sum(1) < -0.5)
            if marked:
                add = facing & Sm[i]                       # the other half of a facet that the source marks
            else:
                add = facing & (d < TOUCH) & (c @ end > top)
                if back is not None and len(S):
                    add &= c @ back > np.median(S @ back)
            add &= ~on_f
            # (a facet is one small oval: of the parts that fit, only those worth the name, and never a thread)
            lab = pieces(f, add)
            for k in range(lab.max() + 1):
                if ta[lab == k].sum() < 8e-6:
                    add[lab == k] = False
            on_f |= add
            side = np.where(add, 0.0022, side)
            if two is not None:                            # two facets: rough bone across the middle of the contact
                spot = on_f & facing & (c @ end > top)
                x = c[spot] - c[spot].mean(0)
                x -= np.outer(x @ end, end)
                axis = np.linalg.svd(x, full_matrices=False)[2][0]                      # along the contact, from the back of the bone to its sole or palm
                t = np.sort(c[spot] @ axis)
                mid = (t[int(0.02 * len(t))] + t[int(0.98 * len(t))]) / 2
                if marked:                                 # where the neighbour's two marked facets part
                    q = np.sort(two @ axis)
                    j = int(np.argmax(np.diff(q)))
                    mid = (q[j] + q[j + 1]) / 2 if q[j + 1] - q[j] > ROUGH / 2 else mid
                rough = spot & (np.abs(c @ axis - mid) < ROUGH / 2)
                on_f &= ~rough
        lab = pieces(f, on_f)
        for k in range(lab.max() + 1):                                      # specks
            if ta[lab == k].sum() < 4e-6:
                lab[lab == k] = -1
        lab = np.unique(lab, return_inverse=True)[1] - (1 if (lab < 0).any() else 0)
        K, nv = lab.max() + 1, len(v)
        tot = np.bincount(f.ravel(), np.repeat(ta, 3), nv)
        U = np.zeros((nv, K))
        for k in range(K):
            U[:, k] = np.bincount(f[lab == k].ravel(), np.repeat(ta[lab == k], 3), nv) / tot
        mass = np.maximum(tot / 3, 1e-14)
        size = np.bincount(f.ravel(), np.repeat(side * ta, 3), nv) / tot
        size = heat(v, f, mass, np.full(len(f), 2 * float((side * ta).sum() / ta.sum()) ** 2), size[:, None], 1)[:, 0]
        U = heat(v, f, mass, (EVEN * size[f].mean(1)) ** 2 / 2, U)
        self.area, level = [], []
        for k in range(K):
            want, lo, hi = float(ta[lab == k].sum()), 0.02, 0.98
            for _ in range(40):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if area_above(U[:, k][f], ta, m) > want else (lo, m)
            level.append((lo + hi) / 2)
            self.area.append(want)
        self.phi = (U - np.array(level)).max(1)
        self.v, self.f = v, f
        # the line itself
        ph = self.phi[f]
        sg = ph > 0
        mix = sg.any(1) & ~sg.all(1)
        fm, pm, sm = f[mix], ph[mix], sg[mix]
        x, d = [], []
        with np.errstate(divide='ignore', invalid='ignore'):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                x.append(v[fm[:, a]] + (pm[:, a] / (pm[:, a] - pm[:, b]))[:, None] * (v[fm[:, b]] - v[fm[:, a]]))
                d.append(sm[:, a] != sm[:, b])
        A, B = np.where(d[0][:, None], x[0], x[1]), np.where(d[2][:, None], x[2], x[1])
        m = np.linspace(0, 1, max(2, int(h / 0.0004) + 1))
        self.line = (A[:, None] + m[None, :, None] * (B - A)[:, None]).reshape(-1, 3)
        # the triangles round each grid point, for reading the measure between them
        o = np.argsort(f.ravel(), kind='stable')
        cnt = np.bincount(f.ravel(), minlength=nv)
        pos = np.arange(len(o)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        self.round = np.full((nv, cnt.max()), -1)
        self.round[f.ravel()[o], pos] = np.repeat(np.arange(len(f)), 3)[o]
        self.near = Near(v, 2 * h)

    def at(self, q):
        """The measure at points on the bone (above 0: on a joint surface) and how far each lies from the border (m)."""
        phi, far = np.full(len(q), -1.0), np.full(len(q), 1.0)
        lo, hi = self.v.min(0) - 0.002, self.v.max(0) + 0.002
        w = np.where(((q > lo) & (q < hi)).all(1))[0]
        if not len(w):
            return phi, far
        i, _ = self.near(q[w])
        w, i = w[i >= 0], i[i >= 0]
        if not len(w):
            return phi, far
        p, best = q[w], np.full(len(w), np.inf)
        for k in range(self.round.shape[1]):
            t = self.round[i, k]
            g = np.where(t >= 0)[0]
            if not len(g):
                continue
            tri = self.f[t[g]]
            a, e1, e2 = self.v[tri[:, 0]], self.v[tri[:, 1]] - self.v[tri[:, 0]], self.v[tri[:, 2]] - self.v[tri[:, 0]]
            r = p[g] - a
            d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
            r1, r2 = (r * e1).sum(1), (r * e2).sum(1)
            det = d11 * d22 - d12 ** 2 + 1e-30
            y, z = (d22 * r1 - d12 * r2) / det, (d11 * r2 - d12 * r1) / det
            b = np.clip(np.column_stack([1 - y - z, y, z]), 0, None)
            b /= b.sum(1, keepdims=True)
            dd = np.linalg.norm(p[g] - np.einsum('nk,nkx->nx', b, self.v[tri]), axis=1)
            m = dd < best[g]
            best[g[m]] = dd[m]
            phi[w[g[m]]] = (b * self.phi[tri]).sum(1)[m]
        far[w] = nearest(p, self.line)[1]
        return phi, far

    def cut(self, P, N, X, I, seg):
        """A bone's surface (points P with normals N; X: the same points in this bone's own coordinates; triangles I) cut
        along the border, sides across it no longer than seg (m, real) so that the line is round. Returns the points,
        normals, triangles, each point's distance inside the border (0 on it and outside), and which triangles are joint
        surface. New points lie on the bone's own sides and faces, and take the normals between their neighbours'."""
        phi, far = self.at(X)

        def add(e, t):
            nonlocal P, N, X
            mixed = [q[e[:, 0]] * (1 - t)[:, None] + q[e[:, 1]] * t[:, None] for q in (P, N, X)]
            mixed[1] /= np.linalg.norm(mixed[1], axis=1, keepdims=True) + 1e-15
            P, N, X = (np.vstack([q, m]) for q, m in zip((P, N, X), mixed))
            return self.at(mixed[2])
        for _ in range(10):
            e, s = sides(I)
            a, b = e.T
            L = np.linalg.norm(X[a] - X[b], axis=1)
            cut = (L > seg) & ((phi[a] > 0) != (phi[b] > 0))
            w = np.where(~cut & (L > 0.0016) & (np.minimum(far[a], far[b]) < L))[0]       # a side that leaves the surface and comes back
            if len(w):
                ph = self.at((X[a[w]] + X[b[w]]) / 2)[0]
                cut[w[(ph > 0) != (phi[a[w]] > 0)]] = True
            if not cut.any():
                break
            I = cut_sides(I, s, cut, len(P))[0]
            ph, fr = add(e[cut], np.full(int(cut.sum()), 0.5))
            phi, far = np.concatenate([phi, ph]), np.concatenate([far, fr])
        e, s = sides(I)
        cut = (phi[e[:, 0]] > 0) != (phi[e[:, 1]] > 0)
        if cut.any():
            a, b = e[cut].T
            lo, hi, fl, fh = np.zeros(len(a)), np.ones(len(a)), phi[a], phi[b]
            for _ in range(4):
                t = np.clip(lo + (hi - lo) * fl / (fl - fh), lo + 0.02 * (hi - lo), hi - 0.02 * (hi - lo))
                v = self.at(X[a] + (X[b] - X[a]) * t[:, None])[0]
                same = (v > 0) == (fl > 0)
                lo, fl = np.where(same, t, lo), np.where(same, v, fl)
                hi, fh = np.where(same, hi, t), np.where(same, fh, v)
            t = np.clip(lo + (hi - lo) * fl / (fl - fh), 0.0, 1.0)
            I = cut_sides(I, s, cut, len(P))[0]
            add(e[cut], t)
            phi, far = np.concatenate([phi, np.zeros(len(a))]), np.concatenate([far, np.zeros(len(a))])
        on = (np.maximum(phi[I], 0) > 0).any(1) & (phi[I] >= 0).all(1)
        return P, N, I, np.where(phi > 0, far, 0.0), on


def sheet(d, thick, edge):
    """How thick the cartilage is drawn d metres inside its border: the joint's own thickness (m), rounded off toward the
    border, where it is as thin as the periosteum that goes on from there (edge)."""
    k = np.clip(np.asarray(d) / (2.5 * thick), 0.0, 1.0)
    return np.maximum(edge, thick * (1 - (1 - k) ** 2))


def along_cut(pos, tri, on, t):
    """Points close together along the cut edge of a surface that was cut at z = 0: where (x, y), whether they lie on a
    joint surface, and the cartilage's thickness there."""
    flat = np.isclose(pos[:, 2], 0.0)
    xy, o, th = [], [], []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        k = flat[tri[:, i]] & flat[tri[:, j]]
        for a, b, f in zip(tri[k][:, i], tri[k][:, j], on[k]):
            m = np.linspace(0, 1, max(2, int(np.linalg.norm(pos[a] - pos[b]) / 0.0002) + 1))
            xy.append(pos[a, :2] + m[:, None] * (pos[b, :2] - pos[a, :2]))
            o.append(np.full(len(m), f))
            th.append(t[a] + m * (t[b] - t[a]))
    return np.concatenate(xy), np.concatenate(o), np.concatenate(th)


def cut_ring(outline, xy, on, t, edge):
    """The cartilage round the outline of the cut bone (with the bone's own edge under it), and where the periosteum gives
    way to it."""
    q = np.array(LineString(np.array(outline.exterior.coords)).segmentize(0.0005).coords)
    i, d = nearest(q, xy)
    g = on[i] & (d < 0.004)
    w = np.where(g[:-1] & g[1:])[0]
    if not len(w):
        return Polygon(), Polygon()
    c = shapely.buffer(shapely.points(q), t[i], quad_segs=4)
    lens = shapely.convex_hull(shapely.union(c[w], c[w + 1]))
    ring = unary_union(lens)
    # the stretches it covers, each as one line, whole round its corners (square at its ends)
    n = len(q) - 1                                        # (the outline closes: its last point is its first)
    k = 0 if g.all() else int(np.argmin(g[:n]))
    q, g = np.roll(q[:n], -k, axis=0), np.roll(g[:n], -k)
    q, g = np.vstack([q, q[:1]]), np.append(g, g[0])
    edges = np.flatnonzero(np.diff(np.concatenate([[False], g, [False]]).astype(int)))
    runs = [LineString(q[a:b]) for a, b in edges.reshape(-1, 2) if b - a > 1]
    return ring, unary_union([ring] + [r.buffer(edge * 1.6, cap_style='flat', join_style='round') for r in runs])


# the bases that meet side by side: metacarpals 2-5, metatarsals 2-5
_ROW = {'%s_%d_r' % (k, i): ['%s_%d_r' % (k, j) for j in (i - 1, i + 1) if 2 <= j <= 5] for k in ('metacarpal', 'metatarsal') for i in range(2, 6)}
_TWO = [{'metacarpal_3_r', 'metacarpal_4_r'}, {'metatarsal_2_r', 'metatarsal_3_r'}]             # by two facets each
_DONE = {}


def joint_surface(path, part):
    """The joint surfaces of one of the app's bones (worked out once)."""
    from femur_cut import read_part
    if part not in _DONE:
        P, I = read_part(path, part)
        near, end, back = [], None, None
        for other in _ROW.get(part, ()):
            Q, K = read_part(path, other)
            near.append((Q, K, marks(other, len(K)), {part, other} in _TWO))
        if near:
            hand = part.startswith('metacarpal')
            end = np.array([0.0, 1.0, 0.0]) if hand else np.array([0.0, 0.0, -1.0])            # the bases: up in the hand, back in the foot
            back = None if hand else np.array([0.0, 1.0, 0.0])
        _DONE[part] = JointSurface(P, I, marks(part, len(I)), near, end, back)
    return _DONE[part]
