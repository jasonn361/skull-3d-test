"""A smooth sheet spanned in a closed line of points: for a piece that a source sheet lacks (fit_pelvis.py: the two ligaments to the ischium go on to the coccyx)."""

import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl, shapely
from scipy.spatial import Delaunay
from shapely.geometry import Polygon


def _area(P, t):
    a, b = P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]
    return 0.5 * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])


def plane_of(X):
    """the mean plane of the points X: (a point of it, two directions in it, its normal)"""
    c = X.mean(0)
    e1, e2, n = np.linalg.svd(X - c)[2]
    return c, e1, e2, n


def flat(X, pl):
    """the points X in the plane pl: their two coordinates in it and their heights over it"""
    c, e1, e2, n = pl
    return np.c_[(X - c) @ e1, (X - c) @ e2], (X - c) @ n


def mean_value(P, T):
    """every flat point P as the weighted mean of its neighbours in the flat triangles T (Floater's mean value weights: exact for every plane,
    and never negative, however thin a triangle is). Gives the matrix I - W: a row times the heights is how far that point lies off its neighbours' mean
    """
    I, J, V = [], [], []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        i, j, k = T[:, a], T[:, b], T[:, c]
        u, v = P[j] - P[i], P[k] - P[i]
        lu, lv = np.maximum(np.linalg.norm(u, axis=1), 1e-9), np.maximum(np.linalg.norm(v, axis=1), 1e-9)
        cs = np.clip((u * v).sum(1) / (lu * lv), -1, 1)
        t = np.minimum(np.sqrt((1 - cs) / (1 + cs + 1e-12)), 50.0)  # (the tangent of half the angle at i)
        I += [i, i]
        J += [j, k]
        V += [t / lu, t / lv]
    m = len(P)
    W = sp.coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (m, m)).tocsr()
    return sp.identity(m, format="csr") - sp.diags(1 / np.maximum(np.asarray(W.sum(1)).ravel(), 1e-12)) @ W


def spanned(B, step=1.2, plane=None, free=(), sheet=None, stiff=0.1):
    """B: the points of a closed line in order (it must not cross itself seen along the plane's normal; plane: plane_of(...), None: the line's own mean plane).
    Gives (points, triangles): the first len(B) points are B, the others lie about `step` apart inside; every piece of the line is the side of exactly one triangle.
    The heights over the plane are those of a thin plate held along the line: each point inside lies as near as can be to the mean of its neighbours' heights.
    free: numbers of the line's points whose height is not held (an edge that finds its own height; their heights in B do not count).
    sheet: (points, triangles, numbers): a sheet that the line's first points belong to (their numbers in it), on the other side of them: the new part then
    leaves it without a crease, because those points too lie at the mean of their neighbours on both sides"""
    B = np.asarray(B, float)
    k = len(B)
    pl = plane_of(B) if plane is None else plane
    c, e1, e2, n = pl
    X, hB = flat(B, pl)
    poly = Polygon(X)
    if not poly.is_valid:
        raise ValueError("the line crosses itself")
    lo, hi = X.min(0), X.max(0)
    G = np.array(
        [
            (x + (0.5 * step if j % 2 else 0.0), y)
            for j, y in enumerate(np.arange(lo[1], hi[1], 0.866 * step))
            for x in np.arange(lo[0], hi[0], step)
        ]
    ).reshape(-1, 2)
    if len(G):
        G = G[shapely.contains_xy(poly.buffer(-0.6 * step), G[:, 0], G[:, 1])]
    # (a point inside the circle over a piece of the line would take that piece out of the triangles)
    a, b = X, np.roll(X, -1, 0)
    for i in range(k):
        if len(G):
            G = G[np.linalg.norm(G - (a[i] + b[i]) / 2, axis=1) > 0.55 * np.linalg.norm(b[i] - a[i])]
    P = np.vstack([X, G])
    t = Delaunay(P).simplices
    cen = P[t].mean(1)
    t = t[shapely.contains_xy(poly, cen[:, 0], cen[:, 1]) & (np.abs(_area(P, t)) > 1e-9)]
    t = np.where((_area(P, t) < 0)[:, None], t[:, ::-1], t)
    e = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    u, cnt = np.unique(e, axis=0, return_counts=True)
    have = {(int(p), int(q)): int(c_) for (p, q), c_ in zip(u, cnt)}
    miss = [i for i in range(k) if have.get((min(i, (i + 1) % k), max(i, (i + 1) % k)), 0) != 1]
    if miss:
        raise ValueError(f"{len(miss)} pieces of the line are not sides of the triangles, the first at point {miss[0]}")
    m = len(P)
    h = np.zeros(m)
    h[:k] = hB
    rows = np.arange(k, m)  # (the points inside)
    Pa, Ta, ha = P, t, h
    if sheet is not None:
        sv, sf, num = sheet
        num = np.asarray(num)
        near = sf[
            np.isin(sf, num[1:-1]).any(1)
        ]  # (the sheet's triangles round the line's points, but for the first and the last: those stand at its edge)
        at = {int(x): i for i, x in enumerate(num)}
        ids = [int(x) for x in np.unique(near) if int(x) not in at]
        new = {x: m + i for i, x in enumerate(ids)}
        Pn, hn = flat(sv[ids], pl)
        Pa, ha = np.vstack([P, Pn.reshape(-1, 2)]), np.r_[h, hn]
        Ta = np.vstack([t, np.array([[at[int(x)] if int(x) in at else new[int(x)] for x in tri] for tri in near], np.int64).reshape(-1, 3)])
        rows = np.r_[np.arange(1, len(num) - 1), rows]
    ma = len(Pa)
    free = np.asarray(sorted(free), np.int64)
    un = np.zeros(ma, bool)
    un[k:m] = True
    un[free] = True
    A = [mean_value(Pa, Ta)[rows]]
    if len(free):
        # a free edge keeps a little stiffness of its own, so that it is held even where nothing else holds it: each of its points lies near the line
        # between its two neighbours on the edge (not at a corner of the line, where there is no such line)
        pa, pb, pc = X[(free - 1) % k], X[free], X[(free + 1) % k]
        ch = pc - pa
        tau = ((pb - pa) * ch).sum(1) / np.maximum((ch * ch).sum(1), 1e-12)
        ok = ((pb - pa) * (pc - pb)).sum(1) > 0.866 * np.linalg.norm(pb - pa, axis=1) * np.linalg.norm(pc - pb, axis=1)
        w = np.sqrt(stiff) * ok
        D = sp.coo_matrix(
            (
                np.c_[-(1 - tau) * w, w, -tau * w].ravel(),
                (np.repeat(np.arange(len(free)), 3), np.c_[(free - 1) % k, free, (free + 1) % k].ravel()),
            ),
            (len(free), ma),
        ).tocsr()
        A.append(D)
    A = sp.vstack(A).tocsr()
    if un.any():
        Au, Ak = A[:, un], A[:, ~un]
        ha[un] = spl.spsolve((Au.T @ Au).tocsc(), -Au.T @ (Ak @ ha[~un]))
    h = ha[:m]
    return c + np.outer(P[:, 0], e1) + np.outer(P[:, 1], e2) + np.outer(h, n), t.astype(np.int64)


def along(P, step):
    """the line through the points P at even steps of about `step`, both ends kept"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    m = max(2, int(round(s[-1] / step)) + 1)
    return np.stack([np.interp(np.linspace(0, s[-1], m), s, P[:, i]) for i in range(P.shape[1])], -1)


if __name__ == "__main__":  # small trials
    turned = lambda V, F: np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    # 1. an L-shaped line with two lifted corners
    B = along(np.array([(0, 0, 0), (10, 0, 0), (10, 4, 1.5), (4, 4, 0), (4, 10, 0), (0, 10, 2), (0, 0, 0.0)]), 1.0)[:-1]
    V, F = spanned(B, 1.0)
    N = turned(V, F)
    print("1. points", len(V), "of them on the line", len(B), "triangles", len(F), "all turned one way:", bool((N @ N[0] > 0).all()))
    print(
        "   the line's points kept:",
        bool(np.allclose(V[: len(B)], B)),
        "| smallest triangle (mm2) %.3f" % (np.linalg.norm(N, axis=1).min() / 2),
    )
    # 2. a line that lies in a tilted plane gives that plane, also with a free edge
    q = lambda p: np.c_[p, 0.3 * p[:, 0] - 0.2 * p[:, 1] + 1.0]
    sq = along(np.array([(0, 0), (8, 0), (8, 6), (0, 6), (0, 0.0)]), 1.0)[:-1]
    B = q(sq)
    fr = [i for i in range(len(sq)) if sq[i, 1] == 6 and 0 < sq[i, 0] < 8]
    B2 = B.copy()
    B2[fr] += 5.0 * plane_of(B)[3]  # (heights of free points do not count)
    for name, kw in (("held all round", {}), ("upper edge free", {"free": fr})):
        V, F = spanned(B2 if kw else B, 1.0, plane=plane_of(B), **kw)
        print("2. %s: farthest from the plane %.2e mm" % (name, np.abs(V[:, 2] - q(V[:, :2])[:, 2]).max()))
    # 3. beside a sheet: the new part goes on in the sheet's own slope where nothing else holds it (the far edges free)
    gx, gy = np.meshgrid(np.arange(0, 9.0), np.arange(0, 5.0))
    sv = np.c_[gx.ravel(), gy.ravel(), 0.5 * gy.ravel()]  # a sheet that rises 0.5 per mm towards y, its lower edge at y = 0
    sf = np.array(
        [
            t
            for j in range(4)
            for i in range(8)
            for t in ((j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i), (j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i))
        ]
    )
    num = np.arange(9)  # (its lower edge, x 0..8)
    low = along(np.array([(8, 0, 0), (8, -5, 0), (0, -5, 0), (0, 0, 0.0)]), 1.0)[1:-1]
    B = np.vstack([sv[num], low])
    fr = [i for i in range(len(B)) if i >= 9]  # all the new edges free
    V, F = spanned(B, 1.0, plane=plane_of(np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0.0)])), free=fr, sheet=(sv, sf, num))
    print(
        "3. new part beside a sloping sheet, its other edges free: farthest from the sheet's plane %.2e mm"
        % np.abs(V[:, 2] - 0.5 * V[:, 1]).max()
    )
