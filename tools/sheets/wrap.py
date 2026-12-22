"""Straps and sheets (retinacula, aponeuroses) laid over the app's own bones, tendons and nerves.

A strap is a set of rows. Every row is a string pulled tight between two points on bone, in the plane that holds both
points and the outward direction: it follows the convex hull of whatever lies under it (bones, tendons, ligaments),
as a retinaculum does. The rows are smoothed into one surface, the surface is pushed out until it clears everything
under it by a set gap, and it gets a thickness that thins out at the free edges. Fibres run along the rows.

Coordinates of the app: metres, y up, z forward, right side of the body = -x."""
import numpy as np, trimesh
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter
from scipy.spatial import ConvexHull, cKDTree

MM = 1e-3


def unit(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)


def mesh(vf):
    return trimesh.Trimesh(vf[0], vf[1], process=False)


_RAYS = unit(np.array([[.36, .48, .8], [-.8, .6, .02], [.1, -.9, .42], [.55, .2, -.81], [-.3, -.5, -.81]]))


def inside(m, p):
    """does a closed mesh hold the point: most of five rays say so"""
    s = np.zeros(len(p))
    for r in _RAYS:
        _, i, _ = m.ray.intersects_location(p, np.tile(r, (len(p), 1)), multiple_hits=True); s += np.bincount(i, minlength=len(p)) % 2
    return s > 2.5


class Under:
    """what a strap lies on: sections by planes, and the signed distance to the nearest surface (positive outside)"""

    def __init__(self, parts, names, lo, hi, step=.3 * MM, pad=4 * MM):
        miss = [n for n in names if n not in parts]
        if miss:
            raise SystemExit('no such part: ' + ', '.join(miss))
        self.names, self.meshes, P, N, W = [], [], [], [], []
        lo, hi = np.asarray(lo, float) - pad, np.asarray(hi, float) + pad; rng = np.random.default_rng(7)
        for n in names:
            v, f = parts[n][0], parts[n][1]; t = v[f]; k = ((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)
            if not k.any():
                continue
            c = np.cross(t[k, 1] - t[k, 0], t[k, 2] - t[k, 0]); a = np.linalg.norm(c, axis=1) / 2; ok = a > 1e-14; T, c, a = t[k][ok], c[ok], a[ok]
            m = np.maximum(1, np.ceil(a / step ** 2).astype(int)); i = np.repeat(np.arange(len(T)), m); r = rng.random((len(i), 2)); s = np.sqrt(r[:, :1])
            p = T[i, 0] * (1 - s) + T[i, 1] * s * (1 - r[:, 1:]) + T[i, 2] * s * r[:, 1:]
            P.append(p); N.append(unit(c)[i]); W.append(np.full(len(p), len(self.names))); self.names.append(n); self.meshes.append(mesh((v, f)))
        self.p, self.n, self.w = np.concatenate(P), np.concatenate(N), np.concatenate(W); self.trees = {k: cKDTree(self.p[self.w == k]) for k in range(len(self.names))}

    def section(self, O, n):
        s = [trimesh.intersections.mesh_plane(m, n, O).reshape(-1, 3) for m in self.meshes]; s = [x for x in s if len(x)]
        return np.concatenate(s) if s else np.zeros((0, 3))

    def distance(self, q, reach=6 * MM):
        """signed distance and outward normal of the nearest surface per part, the least of them; part number"""
        q = np.asarray(q, float).reshape(-1, 3); D = np.full(len(q), reach); G = np.zeros((len(q), 3)); K = np.full(len(q), -1)
        for k, t in self.trees.items():
            i0 = np.where(self.w == k)[0]; d, i = t.query(q, k=4, distance_upper_bound=reach); ok = np.isfinite(d[:, 0])
            if not ok.any():
                continue
            j = i0[np.minimum(i, len(i0) - 1)]; w = np.where(np.isfinite(d), 1, 0); n = unit((self.n[j] * w[..., None]).sum(1)); u = q - self.p[j[:, 0]]; s = np.where((u * n).sum(1) < 0, -1, 1) * d[:, 0]
            far = np.where(ok & (s < -.4 * MM))[0]
            if len(far):
                s[far[~inside(self.meshes[k], q[far])]] *= -1
            b = ok & (s < D); D[b] = s[b]; G[b] = n[b]; K[b] = k
        return D, G, K

    def normal(self, q, names):
        """outward normal of the nearest surface among the named parts"""
        q = np.asarray(q, float).reshape(-1, 3); w = np.isin(self.w, [self.names.index(n) for n in names if n in self.names]); d, i = cKDTree(self.p[w]).query(q, k=12); return unit(self.n[w][i].mean(1)), d[:, 0]


def spaced(length, n, end=None, zone=6 * MM):
    """n places from 0 to `length`: even, or closer together (step `end`) within `zone` of both ends"""
    if not end:
        return np.linspace(0, length, n)
    x = np.linspace(0, 1, 2001); w = np.minimum(x, 1 - x) * length; k = max(int(round(zone / end)), 1); inner = (length - 2 * zone) / (n - 1 - 2 * k)
    s = 1 / np.interp(w, [0, zone * .8, zone * 1.4], [end, end, inner]); c = np.r_[0, np.cumsum((s[1:] + s[:-1]) / 2)]; return np.interp(np.linspace(0, c[-1], n), c, x * length)


def resample(p, n, end=None, zone=6 * MM):
    """n points along a polyline, evenly by length or closer together at both ends"""
    p = np.asarray(p, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = spaced(d[-1], n, end, zone)
    return np.stack([np.interp(t, d, p[:, k]) for k in range(p.shape[1])], 1)


def section(P, names, y, k=24):
    """points of the horizontal cut of some parts at height y, spread along the cut"""
    g = [trimesh.intersections.mesh_plane(mesh(P[n]), [0, 1, 0], [0, y, 0]) for n in names]; g = np.concatenate([x for x in g if len(x)]); t = np.linspace(0, 1, k)[None, :, None]
    return (g[:, :1] * (1 - t) + g[:, 1:] * t).reshape(-1, 3)


def cast(P, names, o, d):
    """the first point that a ray from o along d meets on any of the parts (o, d: arrays); distance (inf: none)"""
    o = np.asarray(o, float); d = np.broadcast_to(np.asarray(d, float), o.shape); b = np.full(len(o), np.inf)
    for n in names:
        l, r, _ = mesh(P[n]).ray.intersects_location(o, d, multiple_hits=False); b[r] = np.minimum(b[r], np.linalg.norm(l - o[r], axis=1))
    return b


def onto(P, names, o, d):
    b = cast(P, names, o, d)
    if not np.isfinite(b).all():
        raise SystemExit('no bone there: %s' % np.asarray(o)[~np.isfinite(b)].round(4).tolist())
    return np.asarray(o, float) + np.broadcast_to(np.asarray(d, float), np.shape(o)) * b[:, None]


def line(p, n, smooth):
    return smooth_rows(resample(np.asarray(p, float), n)[:, None], smooth, 0)[:, 0]


def above(under, p, n, r=4 * MM):
    """points p moved along n until they lie level with the highest surface within r of them (seen along n)"""
    p, n = np.asarray(p, float), unit(n); q = under.p - np.outer(under.p @ n, n); t = cKDTree(q); h = under.p @ n; out = []
    for x in p:
        k = t.query_ball_point(x - (x @ n) * n, r)
        if not k:
            raise SystemExit('nothing under %s' % x.round(4).tolist())
        out.append(x + (h[k].max() - x @ n) * n)
    return np.array(out)


def laid(under, S, n, gap, r, smooth=(1, 1)):
    """a grid laid on what is under it: every point (r: one radius or one per point) moves along n to the highest surface
    within r of it and `gap` further, then the heights are smoothed"""
    n = unit(n); q = under.p - np.outer(under.p @ n, n); t = cKDTree(q); h = under.p @ n; p = S.reshape(-1, 3); f = p - np.outer(p @ n, n); H = np.full(len(p), np.nan)
    for i, k in enumerate(t.query_ball_point(f, np.broadcast_to(r, S.shape[:2]).reshape(-1))):
        if k:
            H[i] = h[k].max() + gap
    H = H.reshape(S.shape[:2]); bad = np.isnan(H)
    if bad.any():                                           # nothing under it there: as high as the places around
        w = gaussian_filter((~bad).astype(float), 3, mode='nearest'); H[bad] = (gaussian_filter(np.where(bad, 0, H), 3, mode='nearest') / np.maximum(w, 1e-9))[bad]
    return f.reshape(S.shape) + gaussian_filter(H, smooth, mode='nearest')[..., None] * n


def tight(under, A, B, out, gap, reach=30 * MM, floor=(-3 * MM, -3 * MM)):
    """the string from A to B pulled tight over the outward side of `under`, `gap` above it; (k, 3) points and how far
    A and B lie inside the hull of what it passes over (0 = the string leaves the bone freely). floor: what lies lower than
    this against the line A-B, on A's and on B's half, is beyond the end of the string and does not count"""
    A, B = np.asarray(A, float), np.asarray(B, float); L = np.linalg.norm(B - A); e1 = (B - A) / L; e2 = np.asarray(out, float); e2 = unit(e2 - (e2 @ e1) * e1); n = np.cross(e1, e2)
    s = under.section(A, n) - A; q = np.stack([s @ e1, s @ e2], 1); q = q[(q[:, 0] > -reach) & (q[:, 0] < L + reach) & (q[:, 1] > np.where(q[:, 0] < L / 2, *floor))]
    P = np.concatenate([[[0, 0], [L, 0]], q]); H = P[ConvexHull(P).vertices]                       # counter-clockwise
    da, db = np.linalg.norm(H - P[0], axis=1), np.linalg.norm(H - P[1], axis=1); ia, ib = int(da.argmin()), int(db.argmin())
    chain = lambda i, j: np.array([H[k % len(H)] for k in range(i, (j if j >= i else j + len(H)) + 1)])   # noqa: E731
    c = chain(ib, ia)[::-1]                                                                        # from A over the top (e2 side) to B
    d = np.diff(c, axis=0); nn = np.stack([-d[:, 1], d[:, 0]], 1); nn = unit(nn)                    # outward: left of the way A -> B seen with e2 up
    if (nn.mean(0) @ [0, 1]) < 0:
        nn = -nn
    pts = [c[0] + nn[0] * gap]
    for k in range(1, len(c) - 1):
        a0, a1 = np.arctan2(*nn[k - 1][::-1]), np.arctan2(*nn[k][::-1]); da_ = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi; m = max(1, int(np.ceil(abs(da_) / .15)))
        for t in np.linspace(0, 1, m + 1):
            pts.append(c[k] + gap * np.array([np.cos(a0 + t * da_), np.sin(a0 + t * da_)]))
    pts.append(c[-1] + nn[-1] * gap); pts = np.array(pts)
    return A + pts[:, :1] * e1 + pts[:, 1:] * e2, da[ia], db[ib]


def strap(under, A, B, out, gap, cols, bones, sink=.5 * MM, across=3, along=1.2, end=.5 * MM, via=(), **kw):
    """grid of rows pulled tight from A[i] to B[i], both ends going a little (sink, one value or one for A and one for B)
    into what they are fastened to (bones: the names of the parts at A and at B, or their normals there). via: rows of points that the strings pass on the way; `out` is then one direction for
    each stretch between them"""
    sA, sB = np.broadcast_to(sink, 2); nA, nB = (n if isinstance(n, np.ndarray) else under.normal(p, n)[0] for p, n in zip((A, B), bones)); G, info = [], []; stops = [A, *via, B]
    for i in range(len(A)):
        t = [tight(under, p[i], q[i], o[i] if np.ndim(o) == 2 else o, gap, **kw) for p, q, o in zip(stops, stops[1:], out if len(via) else [out])]; info.append((t[0][1], t[-1][2])); p = np.concatenate([x[0] for x in t])
        p = np.concatenate([[A[i] - nA[i] * sA, A[i] + nA[i] * .1 * MM], p, [B[i] + nB[i] * .1 * MM, B[i] - nB[i] * sB]]); G.append(resample(p, cols, end))
    S = np.stack(G); E = S[:, [0, -1]].copy(); S = smooth_rows(S, across, along); S[:, [0, -1]] = smooth_rows(E, across, 0); return S, np.array(info)


def grid_normals(S, centre, smooth=1.0):
    """normals of a grid (rows, points along a row), all on the side away from `centre`"""
    n = np.cross(np.gradient(S, axis=1), np.gradient(S, axis=0)); n = unit(n)
    if (n * (S - np.asarray(centre))).sum(-1).mean() < 0:
        n = -n
    return unit(np.stack([gaussian_filter(n[..., k], smooth, mode='nearest') for k in range(3)], -1)) if smooth else n


def smooth_rows(S, across, along):
    S = np.stack([gaussian_filter1d(S[..., k], across, axis=0, mode='nearest') for k in range(3)], -1) if across else S
    return np.stack([gaussian_filter1d(S[..., k], along, axis=1, mode='nearest') for k in range(3)], -1) if along else S


def lift(S, centre, under, gap, soft=(1.2, 1.2), rounds=8, limit=1.2 * MM, free=None, fine=1):
    """push the grid out along its normals until it clears what lies under it by `gap`.
    free: 0..1 per point, 0 where the strap is fastened to bone and stays as it is
    fine: look at this many places from one point of a row to the next, so that no edge cuts into what lies under it"""
    total = np.zeros(S.shape[:2]); r, c = S.shape[:2]
    for _ in range(rounds):
        F = regrid(S, (r - 1) * fine + 1, (c - 1) * fine + 1) if fine > 1 else S; N = grid_normals(S, centre); D, G, _ = under.distance(F); n = unit(regrid(N, *F.shape[:2])) if fine > 1 else N
        need = np.maximum(gap - D, 0); cos = np.clip((n.reshape(-1, 3) * G).sum(1), .5, 1); need = np.minimum(need / cos, limit).reshape(F.shape[:2])
        if fine > 1 and free is not None:                   # what lies next to a fastened end cannot be cleared by pushing its neighbour
            need = need * np.clip(2 * regrid(free, *F.shape[:2]) - 1, 0, 1)
        need = (maximum_filter(need, size=2 * fine - 1, mode='nearest')[::fine, ::fine] if fine > 1 else need) * (1 if free is None else free)
        if need.max() < .01 * MM:
            break
        d = maximum_filter(need, size=tuple(int(2 * np.ceil(s) + 1) for s in soft), mode='nearest'); d = np.maximum(gaussian_filter(d, [s * .7 for s in soft], mode='nearest'), need) * (1 if free is None else free)
        S = S + N * d[..., None]; total += d
    return S, total


def ends(S, hold=1.2 * MM, over=3 * MM):
    """0 at both ends of every row, 1 from `over` on (one length, or one for each end); and how far each point is from
    the nearer end of its row"""
    a = np.concatenate([np.zeros((len(S), 1)), np.cumsum(np.linalg.norm(np.diff(S, axis=1), axis=2), axis=1)], 1); w = np.ones(S.shape[:2])
    for d, o in zip((a, a[:, -1:] - a), np.broadcast_to(over, 2)):
        t = np.clip((d - hold) / (o - hold), 0, 1); w = np.minimum(w, t * t * (3 - 2 * t))
    return w, np.minimum(a, a[:, -1:] - a)


def ribbon(way, width, thick, front, rows=12, cols=90, ends=(10, 10)):
    """a narrow band along a way of points, its face towards `front`, tapering at both ends: S, T, free, relief and pitch
    of a sheet. ends: so many columns at each end come out from where they are, the rest is pushed clear"""
    way = np.asarray(way, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; way = np.stack([np.interp(np.linspace(0, d[-1], cols), d, way[:, k]) for k in range(3)], 1); way = gaussian_filter(way, (2.5, 0), mode='nearest')
    side = unit(np.cross(front, unit(np.gradient(way, axis=0)))); side *= np.sign(side[:, np.abs(side).mean(0).argmax()])[:, None]; at = np.arange(cols); taper = np.interp(at, [0, 14, cols - 15, cols - 1], [.55, 1, 1, .55])
    free = np.interp(at, [0, ends[0], cols - 1 - ends[1], cols - 1], [0, 1, 1, 0])[None] * np.ones((rows, 1))
    return dict(S=way[None] + np.linspace(.5, -.5, rows)[:, None, None] * width * taper[None, :, None] * side[None], T=thick * ramp(rows, .3, .4)[:, None] * np.interp(at, [0, 8, cols - 9, cols - 1], [.4, 1, 1, .4])[None], free=free, relief=.18, pitch=2.0 * MM)


def round_end(S, cut):
    """shorten the rows near both long edges at their far end, by up to the share `cut` of their length: rounded corners"""
    n, c = S.shape[:2]; x = np.abs(np.linspace(-1, 1, n)); t = 1 - cut * (1 - np.sqrt(np.clip(1 - x ** 3.2, 0, 1)))
    return np.stack([np.stack([np.interp(np.linspace(0, t[i], c), np.linspace(0, 1, c), S[i, :, k]) for k in range(3)], 1) for i in range(n)])


def branch(S, points, N, back=9 * MM, sunk=.2 * MM, narrow=.55):
    """a sheet that leaves another one: S from `back` before the place where its rows pass `points` on, the first part a
    little under the face of the other sheet and narrower, so that it comes out of it without a seam. Also returns 0..1
    along the rows: 0 at the start, 1 from the points on"""
    r, c = S.shape[:2]; a = np.concatenate([np.zeros((r, 1)), np.cumsum(np.linalg.norm(np.diff(S, axis=1), axis=2), axis=1)], 1); at = np.array([a[i, np.linalg.norm(S[i] - points[i], axis=1).argmin()] for i in range(r)]); G = np.zeros_like(S); M = np.zeros_like(S)
    for i in range(r):
        x = np.linspace(max(at[i] - back, 0), a[i, -1], c)
        for k in range(3):
            G[i, :, k] = np.interp(x, a[i], S[i, :, k]); M[i, :, k] = np.interp(x, a[i], N[i, :, k])
    t = np.clip(np.linspace(0, 1, c) * (a[:, -1].mean() - at.mean() + back) / back, 0, 1); t = t * t * (3 - 2 * t); mid = G[r // 2][None]; w = narrow + (1 - narrow) * t
    return mid + (G - mid) * w[None, :, None] + M * (sunk * (1 - t))[None, :, None], t


def ramp(n, w, lo):
    """n weights: `lo` at both ends rising to 1 over the share w of the way"""
    x = np.linspace(0, 1, n); a = np.clip(np.minimum(x, 1 - x) / max(w, 1e-9), 0, 1); return lo + (1 - lo) * np.sin(a * np.pi / 2)


def fibres(nv, nu, width, length, seed=1, pitch=2.3 * MM):
    """bundles that run along the rows, about -1..1: the same along a fibre but for slow drifts"""
    rng = np.random.default_rng(seed); y = np.linspace(0, width, nv)[:, None]; x = np.linspace(0, length, nu)[None, :]; r = np.zeros((nv, nu))
    for k in range(5):
        p = pitch * (0.75 + 0.22 * k); drift = 0.35 * p * np.sin(2 * np.pi * x / (0.055 + 0.012 * k) + rng.uniform(0, 6.3))
        r += np.sin(2 * np.pi * (y + drift) / p + rng.uniform(0, 6.3)) / (1 + .35 * k)
    return r / 1.9


def regrid(G, rows, cols):
    """a grid at another density (its first two axes)"""
    from scipy.ndimage import map_coordinates
    a, b = np.meshgrid(np.linspace(0, G.shape[0] - 1, rows), np.linspace(0, G.shape[1] - 1, cols), indexing='ij')
    f = lambda x: map_coordinates(x, [a, b], order=1, mode='nearest')      # noqa: E731
    return f(G) if G.ndim == 2 else np.stack([f(G[..., k]) for k in range(G.shape[2])], -1)


def _faces(I, V, keep=None):
    """triangles of a grid of point numbers, every cell cut along its shorter diagonal"""
    a, b, c, d = (x.ravel() if keep is None else x[keep] for x in (I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1])); s = np.linalg.norm(V[a] - V[c], axis=1) <= np.linalg.norm(V[b] - V[d], axis=1)
    return np.concatenate([np.where(s[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1)), np.where(s[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))])


def _stitch(p, q, V):
    """triangles between two closed rows of points that start together and run the same way"""
    way = lambda r: (lambda d: d / d[-1])(np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[np.r_[r, r[0]]], axis=0), axis=1))])   # noqa: E731
    a, b, i, j, T = way(p), way(q), 0, 0, []; n, m = len(p), len(q)
    while i < n or j < m:
        if j >= m or (i < n and a[i + 1] <= b[j + 1]):
            T.append((p[i % n], p[(i + 1) % n], q[j % m])); i += 1
        else:
            T.append((p[i % n], q[(j + 1) % m], q[j % m])); j += 1
    return np.array(T)


def shell(inner, outer, keep=None):
    """closed mesh between two grids. The inner one may be coarser; with `keep` (cells of the outer grid that exist, slits
    and gaps False) both have the same size. Returns points and triangles, facing outwards"""
    n = inner.shape[0] * inner.shape[1]; V = np.concatenate([inner.reshape(-1, 3), outer.reshape(-1, 3)]); I = np.arange(n).reshape(inner.shape[:2]); O = n + np.arange(outer.shape[0] * outer.shape[1]).reshape(outer.shape[:2])
    if keep is None:
        rim = lambda J: np.concatenate([J[0, :-1], J[:-1, -1], J[-1, :0:-1], J[:0:-1, 0]])   # noqa: E731
        F = np.concatenate([_faces(I, V), _faces(O, V)[:, ::-1], _stitch(rim(O), rim(I), V)])
    else:
        R, C = O.shape; k = np.pad(keep, 1); W = []
        for r in range(R - 1):                      # walls along every border of what is kept
            for s in range(C):
                if k[r + 1, s] != k[r + 1, s + 1]:
                    p, u = I[r, s], I[r + 1, s]; w = [(p, u, u + n), (p, u + n, p + n)]; W += w if k[r + 1, s + 1] else [x[::-1] for x in w]
        for r in range(R):
            for s in range(C - 1):
                if k[r, s + 1] != k[r + 1, s + 1]:
                    p, u = I[r, s], I[r, s + 1]; w = [(p, u + n, u), (p, p + n, u + n)]; W += w if k[r + 1, s + 1] else [x[::-1] for x in w]
        F = np.concatenate([_faces(I, V, keep), _faces(O, V, keep)[:, ::-1], np.array(W, dtype=np.int64).reshape(-1, 3)])
    used = np.unique(F); m = np.full(len(V), -1); m[used] = np.arange(len(used)); V, F = V[used], m[F]
    return V, (F if mesh((V, F)).volume > 0 else F[:, ::-1])


def union(*parts, tolerance=0):
    """one closed mesh of several closed ones that run into each other; tolerance: flat corners up to this are left out"""
    import manifold3d as M
    out = None
    for v, f in parts:
        x = M.Manifold(M.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
        if x.status() != M.Error.NoError:
            raise SystemExit('a piece is not closed: %s' % x.status())
        out = x if out is None else out + x
    u = (out.simplify(tolerance) if tolerance else out).to_mesh(); m = trimesh.Trimesh(u.vert_properties[:, :3].astype(float), u.tri_verts.astype(np.int64), process=False)
    m = trimesh.util.concatenate([p for p in m.split(only_watertight=False) if p.volume > 1e-9])      # without the closed gaps between the pieces and crumbs under 1 cubic mm
    return np.asarray(m.vertices, float), np.asarray(m.faces, np.int64)


def room(v, S, N, T, gap, tube=1.5 * MM, below=2.5 * MM, fade=4 * MM, rounds=6):
    """how far each point of a part that lies ON a strap has to move so that it is `gap` clear of the strap's outer face
    (S + N*T): what lies in one ring of a nerve or tendon (within `tube`) moves together. Returns the moved points"""
    v = v.copy(); O = S + N * T[..., None]; edge = np.zeros(S.shape[:2], bool); edge[[0, -1]] = True; edge[:, [0, -1]] = True
    t = cKDTree(O.reshape(-1, 3)); lo, hi = O.reshape(-1, 3).min(0) - 12 * MM, O.reshape(-1, 3).max(0) + 12 * MM; k = np.where(((v > lo) & (v < hi)).all(1))[0]
    if not len(k):
        return v, 0.
    w = v[k]; tw = cKDTree(w); nb = tw.query_ball_point(w, tube); far = tw.query_ball_point(w, fade); total = 0.
    for _ in range(rounds):
        d, i = t.query(w); h = ((w - O.reshape(-1, 3)[i]) * N.reshape(-1, 3)[i]).sum(1); over = (d < 3 * MM + np.abs(h)) & (np.linalg.norm(w - O.reshape(-1, 3)[i] - h[:, None] * N.reshape(-1, 3)[i], axis=1) < 1.2 * MM) & ~edge.ravel()[i]
        need = np.where(over & (h > -(T.ravel()[i] + below)) & (h < gap), gap - h, 0)
        if need.max() < .03 * MM:
            break
        ring = np.array([need[x].max() for x in nb]); m = np.array([ring[x].mean() for x in far]); m = np.maximum(m, ring); w = w + N.reshape(-1, 3)[i] * m[:, None]; total = max(total, m.max())
    v[k] = w; return v, total


def settle(V, F, under, gap, front, free=None, rounds=25, radius=1.8 * MM, limit=.4 * MM):
    """move the points of a finished thin part along its own thickness until it is `gap` clear of everything in `under`,
    both faces together: every push is shared with the points around it and fades out over `radius`. front: the
    direction its outer face looks to. free: 0..1 per point (0 = stays, on bone). Pushes sideways are left out"""
    from scipy.sparse import csr_matrix
    V = V.copy(); n = mesh((V, F)).vertex_normals; s = np.sign(n @ unit(front)); t = cKDTree(V); k = t.query(V, k=40)[1]; ns = unit((n[k] * s[k][..., None]).sum(1))
    m = t.sparse_distance_matrix(t, 2.5 * radius, output_type='coo_matrix'); W = csr_matrix((np.exp(-(m.data / radius) ** 2 * 1.5), (m.row, m.col)), shape=m.shape); W.setdiag(1)
    free = np.ones(len(V)) if free is None else free; worst = []
    for _ in range(rounds):
        D, G, _ = under.distance(V); c = (G * ns).sum(1); need = np.where(np.abs(c) > .45, np.maximum(gap - D, 0) / np.maximum(np.abs(c), .45) * np.sign(c), 0) * free; need = np.clip(need, -limit, limit); worst.append(np.abs(need).max())
        if worst[-1] < .02 * MM:
            break
        up, dn = np.maximum(need, 0), np.maximum(-need, 0); d = np.zeros(len(V))
        for x, sg in ((up, 1), (dn, -1)):
            h = (x > .005 * MM).astype(float)
            if h.any():
                d += sg * np.maximum((W @ (x * h)) / np.maximum(W @ h, 1e-9) * W[:, h > 0].max(axis=1).toarray().ravel(), x)
        V += ns * (d * free)[:, None]
    return V, worst
