"""The torn ends of some tendons and muscles at the wrist are whole (2026-12-23).

In the source the end of a tendon is sometimes frayed: thin tongues of 1 to 4 mm stand out of it. That is how the surface was modelled,
not anatomy: the brachioradialis ends in one flat band on the outer side of the radius just above the styloid process, the others in
one band each on the base of their metacarpal bone (Gray; Moore). And two of the short muscles of the thumb began on the flexor
retinaculum with a rim that went up and down in steps.

    python tools/muscles/ends.py             evens the ends of BANDS and RIMS on all three levels
    python tools/muscles/ends.py --check     -> ENDS: PASS|FAIL

How: a band ends in an arch: what lies beyond it closes over the cut like a soap film, then the edge is rounded. A fleshy rim is faired:
its points give way until bumps shorter than WIDE are gone, the less the further they lie from the strap. The other two levels go with
the surface of the full one. Points and triangles keep their numbers, so what is painted on them stays; landmark pins and spots go
along. What is even stays: it can run at any time. Before tools/tendons/even.py (needs numpy, scipy, trimesh, embreex)."""
import os
import sys

import numpy as np
import scipy.sparse as sp
import trimesh
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import beside as B  # noqa: E402

turn, S, ROOT = B.turn, B.S, B.ROOT
MM = 0.001
WIDE = 9 * MM
BANDS = {   # region -> part: the outermost point of its end (metres), how much of the end is tongues, how round the new end is (its radius)
    'upper_limb_muscles': {
        'muscle.brachioradialis_r': ((-.2858, .8604, .0204), 5 * MM, 11 * MM),
        'muscle.abductor_pollicis_longus_r': ((-.3028, .8373, .0306), 2.5 * MM, 7 * MM),
        'muscle.extensor_carpi_ulnaris_r': ((-.2463, .8279, .0264), 2.5 * MM, 7 * MM),
    },
}
RIMS = {    # region -> parts, the strap they begin on
    'upper_limb_muscles': (('muscle.abductor_pollicis_brevis_r', 'muscle.opponens_pollicis_r'), 'muscle.flexor_retinaculum_hand_r'),
}
EVEN = {'band': 1 * MM, 'rim': .75 * MM}     # an end is even when it stands out of its arch by no more than this; a rim, when fairing it would move nine points of ten less


class Net:
    """a part's surface with its double points as one"""
    def __init__(self, p, f):
        u, at = np.unique(np.round(p / 1e-6).astype(np.int64), axis=0, return_inverse=True)
        self.at, self.n = at.ravel(), len(u)
        self.x = np.zeros((self.n, 3))
        self.x[self.at] = p
        t = self.at[f]
        e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0)
        self.e = e = e[e[:, 0] != e[:, 1]]
        self.link = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (self.n, self.n)).tocsr()
        self.many = np.maximum(np.asarray(self.link.sum(1)).ravel(), 1)
        self.whole = connected_components(self.link, directed=False)[1]     # which piece of the surface a point is of

    def close(self, free):
        """the free points lie on the film that spans the others (a crumb that hangs on none of them shrinks into the nearest)"""
        crumb = free & ~np.isin(self.whole, self.whole[~free])
        for k in np.unique(self.whole[crumb]):
            i, mid = self.whole == k, self.x[self.whole == k].mean(0)
            self.x[i] = self.x[~free][cKDTree(self.x[~free]).query(mid)[1]] + .02 * (self.x[i] - mid)
        free = free & ~crumb
        a, b = np.where(free)[0], np.where(~free)[0]
        lap = (sp.diags(self.many) - self.link).tocsr()[a]
        self.x[a] = splu(lap[:, a].tocsc()).solve(-(lap[:, b] @ self.x[b]))

    def fair(self, far, reach, wide):
        """the surface that bends least and stays near the points; from `reach` on (far: how far off each point is) they hold"""
        long = np.median(np.linalg.norm(self.x[self.e[:, 0]] - self.x[self.e[:, 1]], axis=1)[far[self.e].max(1) < 1.3 * reach])
        lap = sp.diags(1 / self.many) @ self.link - sp.eye(self.n)
        w = 1 + 30 * (far / reach) ** 6
        self.x = splu((sp.diags(w) + (4 / (long * 2 * np.pi / wide) ** 2) ** 2 * lap.T @ lap).tocsc()).solve(w[:, None] * self.x)


def band(p, f, tip, cut, round_):
    """one end without its tongues; how far they stood out"""
    net, tip = Net(p, f), np.array(tip)
    d = np.linalg.norm(net.x - tip, axis=1)
    along = tip - net.x[(d > 9 * MM) & (d < 18 * MM)].mean(0)
    along /= np.linalg.norm(along)
    c = tip - along * (cut + round_)
    out = lambda: np.where((net.x - c) @ along > 0, np.linalg.norm(net.x - c, axis=1) - round_, 0) * (d < 15 * MM)      # noqa: E731
    was = out().max()
    for _ in range(3):
        if (out() > .05 * MM).any():
            net.close(out() > .05 * MM)
        net.fair(np.linalg.norm(net.x - (tip - along * cut), axis=1), 4 * MM, 6 * MM)
    return net.x[net.at], was


def rim(p, f, strap):
    net, tree = Net(p, f), cKDTree(strap)
    net.fair(tree.query(net.x)[0], 3 * MM, WIDE)
    d = np.linalg.norm(net.x[net.at] - p, axis=1)
    return net.x[net.at], np.quantile(d[tree.query(p)[0] < 3 * MM], .9)


def carried(p, was, f, now):
    """the points of another level go with the surface of the full one"""
    c, d, t = trimesh.proximity.closest_point(trimesh.Trimesh(was, f, process=False), p)
    w = np.nan_to_num(trimesh.triangles.points_to_barycentric(was[f][t], c))
    return p + np.einsum('ij,ijk->ik', w, (now - was)[f][t])


def main():
    check, bad = '--check' in sys.argv, 0
    for region in sorted({*BANDS, *RIMS}):
        folder, moved, files, how = os.path.join(ROOT, 'models', region), {}, {}, {}
        for level in turn.LEVELS:
            path = os.path.join(folder, f'muscles_{level}.glb')
            j, b = turn.read_glb(path)
            P, new = turn.parts_of(j, b), {}
            if level == 'full':
                (rims, strap), at = RIMS.get(region, ((), None)), lambda i: (P[i]['POSITION'].astype(float), P[i]['indices'])
                ends = [('band', i, band(*at(i), *x)) for i, x in BANDS.get(region, {}).items()] + [('rim', i, rim(*at(i), at(strap)[0])) for i in rims]
                for kind, i, (q, much) in ends:
                    bad += much > EVEN[kind]
                    p, f = at(i)
                    print(f'{i[7:]}: {much / MM:.2f} mm {"beyond its arch" if kind == "band" else "uneven"}' + (f', moves by up to {np.linalg.norm(q - p, axis=1).max() / MM:.1f}' if much > EVEN[kind] and not check else ''))
                    if much > EVEN[kind]:
                        how[i] = p, f, q
                if check or not how:
                    break
            for i, (was, f, now) in how.items():
                p = P[i]['POSITION'].astype(float)
                q = now if level == 'full' else carried(p, was, f, now)
                if level == 'full':
                    moved[i] = p, q
                B.turned(P[i], q)
                new[i] = P[i]
            B.shaded(P, sorted(new), region, level)
            turn.write_glb(path, j, b, new)
            files[level] = dict(parts=P, new=set(new), path=path)
        if moved:
            B.pins(folder, moved)
            S.enter(folder, files, {})
    if check:
        print('ENDS:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
