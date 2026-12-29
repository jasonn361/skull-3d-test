"""Two ends that were torn deep are laid anew (2026-12-28).

In the source the lower end of extensor carpi radialis longus was a row of thin tongues with gaps up to 4 mm deep, and so was the end of
the superior gemellus at the ischial spine. Such an end can not be evened as tools/muscles/ends.py does it: the film over the cut hung
in a spike beside the bone. In the body the one ends as a flat band on the back of the base of the second metacarpal bone, the other
begins in one piece from the outer face of the ischial spine (Gray; Moore).

    python tools/muscles/torn.py             lays the ends of TORN anew on all three levels
    python tools/muscles/torn.py --check     -> TORN ENDS: PASS|FAIL

How: the surface beyond a cut goes. The edge of the new end is a band stretched over the tips of the old tongues, so it lies where the
old end lay on its bone; from the cut to there the muscle runs in even rows of its own triangles and gets as thin as THICK. What was
painted on the old end, its colours and its landmark pins go to the nearest place of the new one. An end that is whole stays as it is, so
the tool may run at any time; run it before tools/tendons/even.py (needs numpy, scipy, trimesh, embreex)."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apart as AP  # noqa: E402
import beside as BS  # noqa: E402

MM = 0.001
TORN = {    # region -> part: the outermost point of its end (metres), where the cut goes: so far from it, how much of the longest tongue goes
    'upper_limb_muscles': {'muscle.extensor_carpi_radialis_longus_r': ((-.2891, .8272, .0204), 6 * MM, .6 * MM)},
    'lower_limb_muscles': {'muscle.superior_gemellus_r': ((-.0429, .8674, -.0524), 6 * MM, .4 * MM)},
}
WIDE = {'full': 1.1 * MM, 'medium': 2.2 * MM, 'low': 4 * MM}        # so far apart are the points round the new end
LONG = {'full': 1.3 * MM, 'medium': 2.6 * MM, 'low': 4 * MM}        # and along it
THICK = .5 * MM                                                     # its edge
STEP = .2 * MM                                                      # the edge is worked out at places so far apart
RAGGED = 1 * MM                                                     # an end is torn when its edge goes so much further in and out than the band over it


class End:
    """the new end, worked out from the full model: along the muscle (a), across it (e1), through it (e2) and its edge: how far out (s) and
    how high (v) at each place across (g)"""
    def __init__(self, d, tip, cut, less):
        self.tip, self.cut = np.array(tip), cut
        b = AP.body_of(d)
        far = np.linalg.norm(b.q - self.tip, axis=1)
        self.a = AP.unit((self.tip - b.q[(far > cut + 3 * MM) & (far < cut + 12 * MM)].mean(0))[None])[0]
        t = b.q[b.f] - self.tip
        x = b.spots(np.nonzero((t @ self.a > -cut).any(1) & (np.linalg.norm(t, axis=2).min(1) < 20 * MM))[0], .15 * MM)[1]
        x = x[(x - self.tip) @ self.a > -cut]
        y = x - x.mean(0)
        self.e1, self.e2 = np.linalg.svd(y - np.outer(y @ self.a, self.a), full_matrices=False)[2][:2]
        s, u, v = self.axes(x)
        g = np.linspace(u.min(), u.max(), int(np.ceil(np.ptp(u) / STEP)) + 1)
        top = np.full(len(g), -np.inf)
        np.maximum.at(top, np.rint((u - g[0]) / (g[1] - g[0])).astype(int), s)
        ok = np.isfinite(top)
        top = np.interp(g, g[ok], top[ok])
        over = [0]                                                  # (the band over the tips of the tongues)
        for i in range(1, len(g)):
            while len(over) > 1 and (top[over[-1]] - top[over[-2]]) * (g[i] - g[over[-2]]) <= (top[i] - top[over[-2]]) * (g[over[-1]] - g[over[-2]]):
                over.pop()
            over.append(i)
        band = np.interp(g, g[over], top[over])
        self.ragged = np.abs(np.diff(top)).sum() - np.abs(np.diff(band)).sum()
        self.g, self.s = g, gaussian_filter1d(band, 1.2 * MM / STEP, mode='nearest') - less
        near = s > np.interp(u, g, self.s) - 1.5 * MM
        self.v = np.polynomial.Polynomial.fit(u[near], v[near], 2)(g)

    def axes(self, x):
        return (x - self.tip) @ self.a, (x - self.tip) @ self.e1, (x - self.tip) @ self.e2

    def edge(self, share, side):
        """places of the edge: how far across (0 to 1), on which face (-1, 1; 0: at its sides). Its corners are round"""
        c = np.abs(2 * share - 1)
        u = self.g[0] + share * (self.g[-1] - self.g[0])
        s = np.interp(u, self.g, self.s) - .9 * MM * np.maximum(0, (c - .75) / .25) ** 2.5
        return self.tip + np.outer(s, self.a) + np.outer(u, self.e1) + np.outer(np.interp(u, self.g, self.v) + side * THICK / 2 * np.sqrt(1 - c ** 4), self.e2)

    def beyond(self, b):
        """which points of a body lie beyond the cut: those of the muscle, those of loose crumbs"""
        out = (self.axes(b.q)[0] > -self.cut) & (np.linalg.norm(b.q - self.tip, axis=1) < 25 * MM)
        e = AP.edges(b.f)[0]
        whole = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(b.q),) * 2), directed=False)[1]
        most = np.bincount(whole[b.f.ravel()]).argmax()
        return out & (whole == most), out & (whole != most)


def ring_of(f, out):
    """the points round the cut, in order, as the triangles that go run along them"""
    t = f[out[f].any(1)]
    e = {tuple(x) for x in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).tolist()}
    then = {a: b for a, b in e if (b, a) not in e}
    ring = [min(then)]
    while then[ring[-1]] != ring[0]:
        ring.append(then[ring[-1]])
    if len(ring) != len(then):
        raise SystemExit('the cut has more than one edge')
    return np.array(ring)


def across(x, left, right):
    """how far from the left to the right side of the band each point of the ring stands, on both faces"""
    n, out = len(x), np.zeros(len(x))
    for step in (1, -1):
        way = [(left + step * k) % n for k in range((step * (right - left)) % n + 1)]
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x[way], axis=0), axis=1))]
        out[way] = far / far[-1]
    return out


def at_places(x, tri):
    """the nearest places of triangles to points: which triangle, where, its corners' shares"""
    far, at = AP.to_triangles(x, np.repeat(tri[None], len(x), 0), True)
    j, w = far.argmin(1), []
    for (p, q, r), y in zip(tri[j], at):
        s = np.linalg.lstsq(np.stack([q - p, r - p], 1), y - p, rcond=None)[0].clip(0, 1)
        w.append([max(1 - s.sum(), 0), *s])
    return j, at, np.array(w)


def laid_anew(d, end, level):
    """a part with its new end; which points are new"""
    for _ in range(4):                                              # (the cut gets points enough for the new rows)
        b = AP.body_of(d)
        ring = ring_of(b.f, end.beyond(b)[0])
        e = np.sort(np.stack([ring, np.roll(ring, -1)], 1), 1)
        wide = np.linalg.norm(b.q[e[:, 0]] - b.q[e[:, 1]], axis=1) > 1.5 * WIDE[level]
        if not wide.any():
            break
        d = AP.cut(d, b, {tuple(x): .5 for x in e[wide].tolist()})
    b = AP.body_of(d)
    out, crumbs = end.beyond(b)
    ring = ring_of(b.f, out)
    x, n = b.q[ring], len(ring)
    _, u, v = end.axes(x)
    left, right = u.argmin(), u.argmax()
    place = (np.arange(n) - left) % n
    one = (place > 0) & (place < (right - left) % n)                # the points on the one face
    other = place > (right - left) % n
    side = (one * 1. - other) * np.sign(v[one].mean() - v[other].mean())
    share = across(x, left, right)
    edge = end.edge(share, side)
    way = edge - x
    long = np.linalg.norm(way, axis=1)
    rows = max(2, int(np.ceil(np.median(long) / LONG[level])))
    new = []
    for k in range(1, rows + 1):                                    # from the cut on in the muscle's direction, then to the edge
        t = k / rows
        y = x + (3 * t ** 2 - 2 * t ** 3) * way + (t ** 3 - 2 * t ** 2 + t) * long[:, None] * end.a + (t ** 3 - t ** 2) * way
        for _ in range(k):                                          # (the further from the cut, the less of its folds)
            y = y + .25 * (WIDE['full'] / WIDE[level]) ** 2 * (np.roll(y, 1, 0) + np.roll(y, -1, 0) - 2 * y)
        new.append(y)
    new = np.concatenate(new)
    gone = np.nonzero(out[b.f].any(1))[0]
    j, at, w = at_places(new, b.q[b.f[gone]])
    first, r = len(d['POSITION']), {}
    for key, y in d.items():
        if key not in ('indices', 'parent'):
            z = np.einsum('ij,ij...->i...', w, y[d['indices'][gone[j]]].astype(float))
            r[key] = np.concatenate([y, (np.rint(z) if y.dtype.kind == 'u' else z).astype(y.dtype)])
    r['POSITION'][first:], r['_was'][first:] = new, at
    row = np.vstack([b.first[ring], first + np.arange(rows * n).reshape(rows, n)])
    q, f = r['POSITION'].astype(float), []
    for k in range(rows):
        for i in range(n):
            p0, p1, p2, p3 = row[k, i], row[k, (i + 1) % n], row[k + 1, i], row[k + 1, (i + 1) % n]
            f += [(p0, p1, p2), (p1, p3, p2)] if np.linalg.norm(q[p1] - q[p2]) <= np.linalg.norm(q[p0] - q[p3]) else [(p0, p1, p3), (p0, p3, p2)]
    A = [(left + k) % n for k in range((right - left) % n + 1)]     # the edge is closed between the two faces
    B = [(left - k) % n for k in range((left - right) % n + 1)]
    i = k = 0
    while i < len(A) - 1 or k < len(B) - 1:
        if k == len(B) - 1 or (i < len(A) - 1 and share[A[i + 1]] <= share[B[k + 1]]):
            t = A[i], A[i + 1], B[k]
            i += 1
        else:
            t = A[i], B[k + 1], B[k]
            k += 1
        if len({*t}) == 3:
            f.append(tuple(row[-1, list(t)]))
    f, stay = np.array(f), ~(out | crumbs)[b.f].any(1)              # (they face as the triangles did that ran along the ring)
    near = gone[cKDTree(b.q[b.f[gone]].mean(1)).query(q[f].mean(1))[1]]
    r['indices'] = np.concatenate([d['indices'][stay], f])
    r['parent'] = np.concatenate([d['parent'][stay], d['parent'][near]])
    used, i = np.unique(r['indices'], return_inverse=True)          # (points that no triangle needs any more go)
    r['indices'] = i.reshape(-1, 3).astype(d['indices'].dtype)
    fresh = used >= first
    for key in r:
        if key not in ('indices', 'parent'):
            r[key] = r[key][used]
    return r, fresh


def main():
    check, bad = '--check' in sys.argv, 0
    for region, parts in TORN.items():
        folder, files, first, ends = os.path.join(BS.ROOT, 'models', region), {}, {}, {}
        marks = BS.S.Marks(folder)
        for level in BS.turn.LEVELS:
            path = os.path.join(folder, f'muscles_{level}.glb')
            j, b = BS.turn.read_glb(path)
            P = BS.turn.parts_of(j, b)
            files[level] = dict(parts=P, new=set(), path=path)
            for part, x in parts.items():
                if level == 'full':
                    ends[part] = End(P[part], *x)
                far = End(P[part], *x).ragged
                torn = level == 'full' and far > RAGGED
                bad += torn
                print(f'{level:6s} {part[7:-2]}: the edge of its end goes {far / MM:.1f} mm in and out')
                if check or not (torn or part in first.get('full', {})):
                    continue
                d = P[part]
                d = dict(d, _was=d['POSITION'].astype(float), parent=np.arange(len(d['indices'])))
                painted = AP.carried(marks, part, level, d)
                first.setdefault(level, {})[part] = dict(d)
                d, fresh = laid_anew(d, ends[part], level)
                AP.looks(d, level)
                d['_SNORMAL'][fresh] = BS.turn.B['shape_normals'](d['POSITION'].astype(float), *BS.turn.B['vertex_normals'](d['POSITION'].astype(float), d['indices']))[fresh]
                AP.painted(marks, level, d, painted)
                P[part] = d
                files[level]['new'].add(part)
                print(f"       -> {End(d, *x).ragged / MM:.1f} mm, triangles {len(first[level][part]['indices'])} -> {len(d['indices'])}")
            if files[level]['new']:
                AP.shaded(P, sorted(files[level]['new']), region, level)
                BS.turn.write_glb(path, j, b, {x: P[x] for x in files[level]['new']})
        if first:
            AP.pins(marks, {x: files['full']['parts'][x] for x in files['full']['new']}, first['full'])
            marks.write()
            BS.S.enter(folder, files, {})
            for part in files['full']['new']:
                AP.noted(files, region, part)
    if check:
        print('TORN ENDS:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
