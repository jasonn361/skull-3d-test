"""Spaces between the ribs: both intercostal membranes, laid against the intercostal muscles.
In front, between the bony ribs and the breastbone, the external intercostal muscle is replaced by the external membrane; behind, from the angles of the ribs to the spine, the internal muscle by the
internal one (Dartmouth Basic Human Anatomy ch. 20; kenhub, Intercostal spaces; both for every space).

first space  The source atlas has the external membrane in spaces 2 to 9 only, the internal one in 2 to 11: front() and back() make both pieces of the first.
others       The atlas' own muscles were drawn again in 11.0.0. The pieces that no longer reach them (all internal ones, the external one of space 3) are laid again (again()): where the atlas has
             them they stay on their surface, from there they go on to the edge of the muscle, close under the external one. Towards the spine the atlas' internal ones crossed the superior costotransverse
             ligament and lay in front of the intercostal nerve; the membrane goes on from the outer border of that ligament, and nerve and vessels cross both in front (Gray's Anatomy, joints of the ribs).

A space is measured in upright sections that turn round the middle of the arch of its ribs (AXIS, AXES): 0 degrees at the back, 90 at the side, 180 in front, about 190 at the manubrium. In a section
the muscles between the ribs are straight, and so is a membrane.
front  it lies at an even distance (BEFORE) in front of the internal intercostals, where the edges of both ribs are, and ends in the ribs, their cartilages and the side of the manubrium.
back   from the under side of the first rib (UNDER, between the external intercostals and the first intercostal nerve) the shortest way to the second rib that keeps off the external intercostals.
Towards the muscle that takes over from it, the edge follows that muscle's edge and stands a little inside it (OVER).

Run after lv.py of sternum and ribs: python fit_rib_spaces.py [full medium low]   (it writes its levels itself: WORK/rib_spaces_<level>.pkl and _top.pkl, both membranes whole)"""

import pickle
import sys
from copy import copy
import numpy as np
import geo
from eng import Solid, bodies
from skin import compact
from world import thicken
from paths import REPO, WORK
from scipy import ndimage
from scipy.interpolate import RBFInterpolator, UnivariateSpline
from scipy.spatial import Delaunay, cKDTree
from skimage import measure

AXIS = 30.0, 5.0  # mm from the midline, z
AXES = {2: (58.7, -15.6), 3: (64.5, -24.4), 4: (68.4, -31.0), 5: (69.7, -35.6), 6: (70.9, -34.7), 7: (67.7, -39.5), 8: (69.6, -36.7), 9: (68.4, -31.1), 10: (62.1, -33.7), 11: (55.3, -37.3)}  # the back wall
AXES_FRONT = {3: (52.0, 20.0)}
DOWN, OUT = np.array([0.62, -0.785]), np.array([0.785, 0.62])  # (distance from the axis, height): along the front wall, and out of it
BEFORE = 1.7, 0.6  # mm in front of the internal intercostals; so much more where it laps over the edge of the external ones
# back: degrees, where on the under side of rib 1 (share of its width, from its outer edge), slope down to rib 2 (degrees)
UNDER = np.array([(8, 0.27, 12), (12, 0.26, 16), (24, 0.235, 30), (33, 0.215, 38.5), (41, 0.18, 41), (49, 0.13, 42.4), (57, 0.14, 43.6), (66, 0.15, 45.5), (78, 0.155, 47), (84, 0.155, 47.5)])
OVER = dict(front=1.6, back=2.0)  # mm: how far a piece goes on past the edge of the muscle that takes over
INTO = dict(full=0.5, medium=0.6, low=0.8)  # mm: how deep the edges stand in the bones
DEEPER = dict(full=0.0, medium=0.15, low=0.9)  # mm: the back piece bows in so far, because the external intercostals stand further in on the light levels
THICK = 0.3  # mm, like the other pieces
SIZE = {"full": (3.6, 3.3), "medium": (4.6, 4.2), "low": (6.6, 5.8)}  # mm between the points of the first space's pieces: front, back
WIDER = {"full": 3.9, "medium": 5.0, "low": 7.0}  # of the ones that are laid again
CLEAR = dict(full=0.2, medium=0.25, low=0.4)  # mm between a piece laid again and the muscle or nerve beside it


class Side:
    """the bones and muscles of one side, and their sections as (distance from the axis, height)"""

    def __init__(s, side, level="full"):
        s.s, s.sg, s.axis = side, (1 if side == "l" else -1), AXIS
        s.mesh = {k: x for r in ("thorax", "vertebral_column", "thorax_muscles", "back_muscles", "thorax_nerves") for k, x in geo.region(r, level, REPO).items()}

    def about(s, axis):
        """the same side, its sections round another axis"""
        o = copy(s)
        o.axis = axis
        return o

    def turn(s, v, a):
        t = np.radians(a)
        q = v - np.array([s.sg * s.axis[0], 0, s.axis[1]])
        return q @ np.array([s.sg * np.sin(t), 0, -np.cos(t)]), v[:, 1], q @ np.array([s.sg * np.cos(t), 0, np.sin(t)])

    def place(s, r, y, a):
        t = np.radians(a)
        return np.stack([s.sg * (s.axis[0] + r * np.sin(t)), y, s.axis[1] - r * np.cos(t)], -1)

    def polar(s, v):
        """points as (angle, distance from the axis, height); angles from -120 to 240"""
        x, z = s.sg * v[:, 0] - s.axis[0], s.axis[1] - v[:, 2]
        return (np.degrees(np.arctan2(x, z)) + 120) % 360 - 120, np.hypot(x, z), v[:, 1]

    def name(s, k):
        return k + "_" + s.s if k + "_" + s.s in s.mesh else k

    def cut(s, a, *ids):
        """the lines in which the section at this angle meets these parts (ids or meshes): (n, 2 ends, distance and height)"""
        out = []
        for k in ids:
            v, f = s.mesh[s.name(k)] if isinstance(k, str) else k
            v, f = np.asarray(v, float), np.asarray(f, int)
            r, y, d = s.turn(v, a)
            d = d + 1e-7
            f = f[(r[f] > 0).all(1)]
            for i, j, k_ in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):  # the corner i alone on its side
                e = f[((d[f[:, i]] > 0) != (d[f[:, j]] > 0)) & ((d[f[:, i]] > 0) != (d[f[:, k_]] > 0))]
                p = []
                for o in (j, k_):
                    t = d[e[:, i]] / (d[e[:, i]] - d[e[:, o]])
                    p.append(np.stack([r[e[:, i]] + (r[e[:, o]] - r[e[:, i]]) * t, y[e[:, i]] + (y[e[:, o]] - y[e[:, i]]) * t], 1))
                out.append(np.stack(p, 1))
        return np.vstack(out)


def rim(seg, x, sign):
    """a section in any two coordinates (n, 2, 2): the outermost line at the first coordinate x (sign 1: greatest second coordinate, -1: least)"""
    a, b = seg[:, 0], seg[:, 1]
    q = (np.minimum(a[:, 0], b[:, 0]) <= x) & (np.maximum(a[:, 0], b[:, 0]) >= x) & (np.abs(a[:, 0] - b[:, 0]) > 1e-9)
    if not q.any():
        return np.nan
    t = (x - a[q, 0]) / (b[q, 0] - a[q, 0])
    return sign * (sign * (a[q, 1] + (b[q, 1] - a[q, 1]) * t)).max()


def spans(seg, Y):
    """a section: at each height the least and the greatest distance from the axis at which it has something"""
    a, b = seg[:, 0], seg[:, 1]
    up = b[:, 1] - a[:, 1]
    k = np.abs(up) > 1e-9
    a, b, up = a[k], b[k], up[k]
    t = (np.asarray(Y)[None] - a[:, 1:2]) / up[:, None]
    r = np.where((t >= 0) & (t <= 1), a[:, :1] + (b[:, :1] - a[:, :1]) * t, np.nan)
    if not len(r):
        return np.full((2, len(Y)), np.nan)
    return np.where(np.isnan(r), np.inf, r).min(0), np.where(np.isnan(r), -np.inf, r).max(0)


def dots(seg, step=0.1):
    """points along the lines of a section"""
    n = np.maximum(np.ceil(np.linalg.norm(seg[:, 1] - seg[:, 0], axis=1) / step).astype(int), 1)
    i = np.repeat(np.arange(len(seg)), n)
    t = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)
    return seg[i, 0] + (seg[i, 1] - seg[i, 0]) * t[:, None]


def space(mesh, n, most=1e9):
    """the piece of an intercostal muscle or membrane that fills the n-th space (0: its topmost); most: pieces higher than that (mm) do not count (the long ones of the levatores costarum)"""
    v, f = geo.weld(np.asarray(mesh[0], float), np.asarray(mesh[1], int))[:2]
    l = bodies(len(v), f)
    i = sorted((k for k in range(l.max() + 1) if np.ptp(v[l == k][:, 1]) < most), key=lambda k: -v[l == k][:, 1].mean())[n]
    return compact(v, f[l[f[:, 0]] == i])


def even(a, y, n):
    """readings y at the angles a as an even line: a polynomial of degree n"""
    a, y = np.asarray(a, float), np.asarray(y, float)
    q = np.isfinite(y)
    m = a[q].mean()
    k = np.polyfit((a[q] - m) / 30, y[q], n)
    return lambda x: np.polyval(k, (np.asarray(x, float) - m) / 30)


class Net:
    """a piece drawn on a flat sheet of angles and places along the wall: where in space a point of it lies, and how far (mm) it is from the edges that no bone gives"""

    def __init__(s, A, X, place, side, wide, line=np.zeros((0, 2))):
        s.A, s.X, s.place, s.side, s.wide = A, X, place, side, wide  # wide: mm a degree
        s.line = line  # points along which the piece bends: the net gets corners there

    def cut(s, bones, deep, h):
        """cut off where it stands `deep` mm in the bones: points h mm apart, first those of its edge, and triangles. bones: the distance to them at points in space"""
        a, x = np.meshgrid(s.A, s.X, indexing="ij")
        a, x = a.ravel(), x.ravel()
        g = np.minimum(bones(s.place(a, x)) + deep, s.side(a, x)).reshape(len(s.A), len(s.X))
        far = lambda q: ndimage.distance_transform_edt(q, sampling=((s.A[1] - s.A[0]) * s.wide, s.X[1] - s.X[0]))
        g = np.minimum(g, 2.3 - far(~(far(g > 0) > 1.5)))  # (no tongues narrower than 3 mm)
        C = measure.find_contours(np.pad(g, 1, constant_values=-1), 0)
        area = lambda c: np.einsum("i,i->", c[:-1, 0], c[1:, 1]) - np.einsum("i,i->", c[1:, 0], c[:-1, 1])
        c = max(C, key=lambda c: abs(area(c))) - 1
        c = np.stack([np.interp(c[:, 0], np.arange(len(s.A)), s.A) * s.wide, np.interp(c[:, 1], np.arange(len(s.X)), s.X)], 1)
        # its corners stay, between them the points stand evenly
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        at = lambda q: np.stack([np.interp(q % way[-1], way, c[:, i]) for i in (0, 1)], 1)
        u = np.arange(0, way[-1], 0.25)
        p, q = at(u) - at(u - 1.8), at(u + 1.8) - at(u)
        bend = np.degrees(np.arccos(np.clip((p * q).sum(1) / np.linalg.norm(p, axis=1) / np.linalg.norm(q, axis=1), -1, 1)))
        corner = []
        for i in np.argsort(-bend):
            if bend[i] > 32 and all(min(abs(u[i] - z), way[-1] - abs(u[i] - z)) > 1.9 for z in corner):
                corner.append(u[i])
        corner = sorted(corner) or [0.0]
        E = []
        for i, j in zip(corner, corner[1:] + [corner[0] + way[-1]]):
            n = max(1, round((j - i) / h))
            E.append(at(i + (j - i) * np.arange(n) / n))
        E = np.vstack(E)
        # inside, a net of even triangles; a long line of the edge that they would cut across is halved
        lo, hi = E.min(0), E.max(0)
        Y = np.arange(lo[1], hi[1] + h, h * 0.866)
        P = np.vstack([np.c_[np.arange(lo[0] + (i % 2) * h / 2, hi[0] + h, h), np.full(len(np.arange(lo[0] + (i % 2) * h / 2, hi[0] + h, h)), y)] for i, y in enumerate(Y)])
        P = P[measure.points_in_poly(P, E) & (cKDTree(at(u)).query(P)[0] > 0.6 * h)]
        L = s.line * (s.wide, 1)
        L = L[measure.points_in_poly(L, E) & (cKDTree(at(u)).query(L)[0] > 0.8)] if len(L) else L
        L = np.array([q for i, q in enumerate(L) if i % max(1, round(0.8 * h / np.linalg.norm(np.diff(L, axis=0), axis=1).mean() if len(L) > 1 else 1)) == 0]).reshape(-1, 2)
        if len(L):
            P = np.vstack([L, P[cKDTree(L).query(P)[0] > 0.7 * h]])
        for _ in range(9):
            Q, k = np.vstack([E, P]), len(E)
            for _ in range(30):  # evened out
                f = Delaunay(Q).simplices
                t = Q[f]
                size = np.abs(np.linalg.det(t[:, 1:] - t[:, :1]))
                flat = (f < k).all(1) & (size < 0.15 * np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1))  # (three points of a straight edge)
                f = f[measure.points_in_poly(t.mean(1), E) & ~flat]
                N, W = np.zeros_like(Q), np.zeros(len(Q))
                for i, j in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
                    np.add.at(N, f[:, i], Q[f[:, j]])
                    np.add.at(W, f[:, i], 1)
                Q[k + len(L):] = (0.5 * Q + 0.5 * N / np.maximum(W, 1)[:, None])[k + len(L):]
            e = {tuple(sorted(x)) for q in f for x in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0]))}
            gone = [i for i in range(k) if tuple(sorted((i, (i + 1) % k))) not in e]
            if not gone:
                break
            E = np.insert(E, [i + 1 for i in gone], [(E[i] + E[(i + 1) % k]) / 2 for i in gone], axis=0)
        assert not gone and len(f) == 2 * (len(Q) - 1) - k, "the net does not keep its edge"
        return s.place(Q[:, 0] / s.wide, Q[:, 1]), f.astype(np.int64)


def front(S):
    In, Ex = (space(S.mesh[f"muscle.{k}_intercostals_{S.s}"], 0) for k in ("internal", "external"))
    wall = np.stack([DOWN, OUT], 1)
    A = np.arange(136.0, 191.0)
    lo, hi, face, edge = [], [], [], []
    for a in A:
        up, low, m, ex = (S.cut(a, *k) @ wall for k in (("rib_1", "cartilage.costal_1"), ("rib_2", "cartilage.costal_2"), (In,), (Ex,)))
        lo.append(low[..., 0].min())  # (the upper edge of the second rib)
        hi.append(up[..., 0].max() if a < 183 else np.nan)  # (the lower edge of the first)
        x = np.linspace(lo[-1] - 18, lo[-1] - 3, 6)
        y = np.array([rim(m, t, 1) for t in x])
        k = np.isfinite(y)
        face.append(np.polyval(np.polyfit(x[k], y[k], 1), (lo[-1] - 20, lo[-1])))
        if len(ex) and ex[..., 0].min() > lo[-1] - 22:
            edge.append((ex[..., 0].min() - lo[-1], a))
    face, e = np.array(face), np.array(sorted(edge))
    top, lo, up, down = even(A, np.array(hi) - lo, 3), even(A, lo, 4), even(A, face[:, 0], 5), even(A, face[:, 1], 5)

    def place(a, x):
        far = (a - np.interp(x, *e.T)) * 0.85  # (mm from the edge of the external muscle)
        o = down(a) + (up(a) - down(a)) * x / -20 + BEFORE[0] + BEFORE[1] * np.clip(1 - far / 7, 0, 1) ** 2 * (3 - 2 * np.clip(1 - far / 7, 0, 1))
        p = (lo(a) + x)[:, None] * DOWN + o[:, None] * OUT
        return S.place(p[:, 0], p[:, 1], a)

    side = lambda a, x: np.minimum.reduce([(a - np.interp(x, *e.T)) * 0.85 + OVER["front"], (191 - a) * 1.1, x - top(np.minimum(a, 183)) + 3])
    return Net(np.arange(134.0, 194.0, 0.5), np.arange(-32.0, 4.0, 0.5), place, side, 0.9)


def back(S, bow):
    In = space(S.mesh["muscle.internal_intercostals_" + S.s], 0)
    A = np.arange(8.0, 82.0)
    T, edge, lip, end = [], [], [], []
    for a in A:
        r1, r2, m = S.cut(a, "rib_1"), S.cut(a, "rib_2"), S.cut(a, In)
        share, slope = (np.interp(a, UNDER[:, 0], UNDER[:, i]) for i in (1, 2))
        r = r1[..., 0].max() - share * np.ptp(r1[..., 0])
        T.append((r, rim(r1, r, -1)))
        d = np.array([np.cos(np.radians(slope)), -np.sin(np.radians(slope))])
        x, o = ((dots(r2) - T[-1]) @ q for q in (d, (d[1], -d[0])))
        lip.append((x[o.argmax()], o.max()))  # the innermost point of the second rib: where along the line, how far inside it
        end.append(x[np.abs(o) < 0.12].min() if a < 54 else np.nan)
        edge.append(((m - T[-1]) @ d).min() if len(m) else np.nan)
    T, lip, edge = np.array(T), np.array(lip), np.array(edge)
    k = np.isfinite(edge)
    r, y, last, end = even(A, T[:, 0], 6), even(A, T[:, 1], 6), np.poly1d(np.polyfit(A[k], edge[k], 1)), even(A, end, 3)

    def place(a, x):
        length = np.where(a < 54, end(np.minimum(a, 54)), np.interp(a, A, lip[:, 0]))
        s = np.radians(np.interp(a, UNDER[:, 0], UNDER[:, 2]))
        at, deep = np.interp(a, A, lip[:, 0]), np.interp(a, A, lip[:, 1])
        turn = -bow * np.sin(np.pi * np.clip(x / length, 0, 1)) + np.where(a > 50, np.maximum(0.45 - deep, 0) * np.clip((x - at + 4) / 4, 0, 1), 0)  # (where the straight line would pass under the second rib it turns up to its lip)
        return S.place(r(a) + x * np.cos(s) + turn * np.sin(s), y(a) - x * np.sin(s) + turn * np.cos(s), a)

    def side(a, x):
        stop = np.where(a < 52, end(a) + 3, np.interp(a, A, lip[:, 0]) + 0.6)
        return np.minimum.reduce([last(a) + OVER["back"] - x, (a - 9.5 + x / 8) * 0.7, stop - x, x + 2.5])

    return Net(np.arange(6.0, 84.0, 0.7), np.arange(-3.0, 21.0, 0.5), place, side, 0.7)


def brink(S, mesh, Y, turn):
    """at each height the point of a mesh that lies furthest to one side: angle, distance, height"""
    v, f = np.asarray(mesh[0], float), np.asarray(mesh[1], int)
    e = np.unique(np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    a, b = v[e[:, 0]], v[e[:, 1]]
    out = []
    for y in Y:
        k = ((a[:, 1] < y) != (b[:, 1] < y))
        if k.any():
            t = (y - a[k, 1]) / (b[k, 1] - a[k, 1])
            q = S.polar(a[k] + (b[k] - a[k]) * t[:, None])
            i = (q[0] * turn).argmax()
            out.append((q[0][i], q[1][i], y))
    return np.array(out)


def again(S, B, n, old, muscle, bones, into, clear, cover=(), under=None, join=None):
    """the piece of the n-th space laid again up to the edge of the muscle that takes over from it.
    S, B: the side in full and in the level that is made. old: the atlas' piece; muscle: that muscle; cover: what lies outside of the piece; under: what lies inside; join: the superior costotransverse
    ligament, whose outer border is the edge towards the spine (meshes of B); bones: distance to them; into: how deep the edges stand in them; clear: mm between it and the muscle or nerve beside it. Without join it is a piece of the front."""
    A, turn = (np.arange(-118.0, 110.0, 0.5), 1) if join else (np.arange(110.0, 225.0, 0.5), -1)
    a0, r0, y0 = S.polar(old[0])
    Y = np.arange(y0.min() - 30, y0.max() + 8, 0.5)
    wide = np.radians(1) * np.median(r0)
    read = lambda T, k: np.stack([np.stack(spans(T.cut(a, k), Y)) for a in A])
    was, mus, inn = read(S, old), read(B, muscle), read(B, under)
    out = np.fmin.reduce([read(B, k)[:, 0] for k in cover]) if cover else np.full((len(A), len(Y)), np.nan)
    up, low = (np.array([np.r_[q.min(), q.max()] if len(q := B.cut(a, *(k for k in ("rib_%d" % i, "cartilage.costal_%d" % i)[: 1 if join else 2] if B.name(k) in B.mesh))[..., 1]) else (np.nan, np.nan) for a in A]) for i in (n, n + 1))  # the least and greatest height of both ribs in every section
    mid = (up[:, 0] + low[:, 1]) / 2
    at = lambda T, a, y: ndimage.map_coordinates(T, [(a - A[0]) / 0.5, (y - Y[0]) / 0.5], order=1, mode="nearest")
    near = lambda T, a, y: T[np.clip(np.round((a - A[0]) / 0.5).astype(int), 0, len(A) - 1), np.clip(np.round((y - Y[0]) / 0.5).astype(int), 0, len(Y) - 1)]
    ceiling = lambda a, y: near(out, a, y) - THICK / 2 - clear
    # how deep in the muscle's sheet (mm, minus: outside it)
    here = np.isfinite(mus[:, 0])
    for h, r in zip(here, up[:, 0]):  # (it goes from the lower rib up to its edge, and where it reaches the upper rib the piece ends)
        if h.any():
            i = np.flatnonzero(h)[-1]
            h[: i if Y[i] < r - 0.7 else None] = True
    far = lambda q: ndimage.distance_transform_edt(q, sampling=(0.5 * wide, 0.5))
    deep = ndimage.gaussian_filter(far(here) - far(~here), 1.5)
    # the edge towards the spine (the border of the costotransverse ligament) or the breastbone (where the atlas has it)
    if join:
        rim_ = brink(S, join, Y, turn)
        for q in rim_:  # (where that ligament goes to the back of the transverse process, the piece ends at the front of the process)
            t = B.cut(q[0], f"vertebra_t{n}").reshape(-1, 2)
            t = t[(t[:, 0] > q[1] - 15) & (t[:, 1] > q[2] - 3)]
            if len(t):
                q[1] = min(q[1], t[t[:, 1] < t[:, 1].min() + 6, 0].min() + 2)
        line = UnivariateSpline(rim_[:, 2], rim_[:, 0], k=min(3, len(rim_) - 1), s=0.2 * len(rim_))
        half = rim_[rim_[:, 2] > (rim_[0, 2] + rim_[-1, 2]) / 2]
        corner = half[(line(half[:, 2]) * turn).argmax(), 2]  # (the height of its upper outer corner; it is rounded off above it)
        edge = lambda q: line(np.clip(q, rim_[0, 2], corner))  # (from that corner the piece goes straight up: round the corner it stood over the ligament's top as a tongue)
    else:
        edge = lambda q: np.full(np.shape(q), a0.max() + 1)
    # the wall laid flat: mm along it at half height
    nerve = np.stack([np.nanmax(inn[i, 1]) if np.isfinite(inn[i, 1]).any() else np.nan for i in range(len(A))])
    h = np.nanmean(near(was.mean(1), A, mid)[None], 0)
    lost = -np.inf  # (to here the atlas' piece lies on the wrong side of the nerve)
    if join:
        high = Y[[np.nanargmax(q) if np.isfinite(q).any() else 0 for q in inn[:, 1]]]  # (how high the nerve lies)
        bad = (near(was.mean(1), A, high) < near(inn.mean(1), A, high) - 0.2) & (A < -12) & ~(nerve + THICK / 2 + clear > ceiling(A, high))
        lost = A[bad].max() if bad.any() else lost
        h[A < max(lost, rim_[:, 0].max())] = np.nan
        i = np.abs(A - np.median(rim_[:, 0])).argmin()
        h[i] = np.median(rim_[:, 1])
    k = np.isfinite(h)
    h = ndimage.gaussian_filter1d(np.interp(A, A[k], h[k]), 3)
    q = np.c_[h * np.sin(np.radians(A)), h * np.cos(np.radians(A))]
    flat = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    w = lambda a: np.interp(a, A, flat)
    # its distance from the axis over (place along the wall, height): the old surface, the middle of the muscle behind its edge, between them close under the muscle outside
    P, D, W = [], [], []

    def add(a, y, r, weight):
        P.append(np.c_[w(a), y]), D.append(r), W.append(np.full(len(r), weight))

    gap = bones(old[0])
    end = R = np.isfinite(was[:, 0])
    end = np.array([A[q][-1 if join else 0] if q.any() else np.nan for q in R.T])  # (the atlas' edge towards the muscle: near it the old surface may give way)
    keep = (w(a0) - w(np.maximum(edge(y0) + 0 * a0, lost))) * turn > (5 if join else -5)
    soft = np.clip(1 - np.abs(w(a0) - w(np.interp(y0, Y[np.isfinite(end)], end[np.isfinite(end)]))) / 9, 0, 1)
    k = (gap > 2) & keep
    add(a0[k], y0[k], r0[k], 3.0)
    W[-1] = 3.0 + 60 * soft[k]
    k = (gap < -0.2) & (keep | (y0 < np.interp(a0, A, mid)) & (w(a0) > w(edge(y0)) + 1))
    add(a0[k], y0[k], r0[k], 1.0)  # (its ends in the bones: it goes there straight, without the hook the atlas' piece has)
    a, y = (q.ravel() for q in np.meshgrid(A[::3], Y[::3], indexing="ij"))
    k = (near(deep, a, y) > 0.6) & (near(deep, a, y) < 9) & (near(mus[:, 1] - mus[:, 0], a, y) > 0.4)
    add(a[k], y[k], near(mus.mean(1), a[k], y[k]), 3.0)
    if join:
        if bad.any():  # (behind the nerve: straight from its end on the lower rib)
            foot = (gap < -0.2) & (y0 < np.interp(a0, A, mid))
            for q in np.arange(rim_[:, 0].max() + 1, lost + 2, 1.5):
                f = foot & (np.abs(a0 - q) < 4)
                if f.any() and np.isfinite(b := np.interp(q, A, nerve)):
                    y1, r1, y2, r2 = y0[f].mean(), r0[f].mean(), np.interp(q, A, high), b + THICK / 2 + clear + 0.1
                    t = np.linspace(0.25, 1.1, 8)
                    add(np.full(8, q), y1 + (y2 - y1) * t, r1 + (r2 - r1) * t, 3.0)
        q = rim_[::2]
        add(q[:, 0], q[:, 2], np.fmin(q[:, 1], ceiling(q[:, 0], q[:, 2])), 0.5)
    way = (w(A)[:, None] - w(np.maximum(edge(Y)[None] + 0 * A[:, None], lost))) * turn  # (mm from the edge towards the spine or the breastbone)
    bare = ~ndimage.binary_dilation(R, iterations=4) | (far(~(R & (way > (5 if join else -5)))) > 6) & (far((w(A)[:, None] - w(edge(Y)[None] + 0 * A[:, None])) * turn > 0) > 6)  # (nothing of the atlas' piece there, or it was left out and all else is far)
    between = (y > np.interp(a, A, low[:, 1]) + 1) & (y < np.interp(a, A, up[:, 0]) - 1) & (near(deep, a, y) < -1) & ((a - edge(y)) * turn > 0) & near(bare, a, y)
    k = between & np.isfinite(near(out, a, y))
    add(a[k], y[k], near(out, a[k], y[k]) - THICK / 2 - 0.45, 30.0)
    if join:  # (the nerve is thinner than the rows of these places)
        a, y = np.r_[a, A[::2]], np.r_[y, high[::2]]
    between_ = (Y > low[:, 1:] + 1) & (Y < up[:, :1] - 1)
    whole = np.array([b.any() and (q[b] > OVER["back" if join else "front"] + 1).all() for b, q in zip(between_, deep)])
    upto = np.nanmin(np.where(whole & (A > np.median(rim_[:, 0])), A, 999)) if join else np.nanmax(np.where(whole, A, -999))  # (the first section that the muscle fills: there the piece has ended)
    inside = ((a - upto) * turn < 0) & (y > np.interp(a, A, low.mean(1))) & (y < np.interp(a, A, up.mean(1))) & (near(deep, a, y) < OVER["back" if join else "front"] + 1) & ((w(a) - w(edge(y))) * turn > -1)
    a, y = a[inside], y[inside]
    # both ends of every section, from the middle of the space to the middle of the rib
    ends = [np.stack([np.repeat(A[::3], 16), np.linspace(mid[::3], b.mean(1)[::3], 16, axis=1).ravel()]) for b in (up, low)]
    ends = [e[:, np.isfinite(e[1]) & ((e[0] - upto) * turn < 0)] for e in ends]
    for turnus in range(8):
        r = RBFInterpolator(np.vstack(P), np.concatenate(D), smoothing=np.concatenate(W), degree=1)
        g = r(np.c_[w(a), y])
        most, least = ceiling(a, y), near(inn[:, 1], a, y) + THICK / 2 + clear
        if join:
            least = np.where((a < -12) | (near(inn.mean(1), a, y) < g), least, np.nan)
        least = np.where((least - most > THICK + 2 * clear + 1) | (least - g > 5), np.nan, least)  # (a nerve that the atlas has deep in the muscle, or behind the costotransverse ligament, does not count)
        both = least > most  # (little room between the nerve and the muscle: half way; none: against the muscle, so that the nerve still stands out of it)
        half = np.minimum((least + most) / 2, most + clear)
        least, most = np.where(both, half, least), np.where(both, half, most)
        for lim, bad in ((least, g < least - 0.02), (most, g > most + 0.02)):
            add(a[bad], y[bad], lim[bad] + (0.05 if lim is least else -0.05), 0.3)
        miss = 0
        for e in ends:  # (an end that would pass by its bone is drawn to it, the shortest way, but never into a muscle that holds the same edge of the bone)
            h = r(np.c_[w(e[0]), e[1]])
            d = bones(S.place(h, e[1], e[0]))
            free, c = near(deep, *e) < 0, (w(e[0]) - w(edge(e[1]))) * turn > -1
            for q in np.unique(e[0]):
                k = np.flatnonzero((e[0] == q) & c)
                if len(k) > 6 and free[k[0]] and d[k].min() > -0.1 and free[k[d[k].argmin()]]:
                    k = k[free[k] & (d[k] < 2.5)]
                    o = np.r_[np.arange(0.2, 3.1, 0.2), -np.arange(0.2, 3.1, 0.2)]
                    t, y1 = h[k][:, None] + o, np.repeat(e[1, k], len(o))
                    good = (bones(S.place(t.ravel(), y1, q)).reshape(t.shape) < -into) & ~(t > ceiling(e[0, k], e[1, k])[:, None])
                    if not good.any():
                        continue
                    i, j = np.unravel_index(np.where(good, np.abs(o), np.inf).argmin(), t.shape)
                    add(np.array([q]), e[1, k[[i]]], t[i, [j]], 0.3)
                    miss += 1
        if not (g < least - 0.02).any() and not (g > most + 0.02).any() and not miss:
            break
    k = (gap > 2) & keep
    fit = np.abs(r(np.c_[w(a0), y0]) - r0)[k]
    print("space", n, S.s, "rounds", turnus + 1, "off the old surface (mm) median %.2f 95%% %.2f most %.2f" % tuple(np.percentile(fit, (50, 95, 100))), "too near", int((g < least - 0.02).sum()), int((g > most + 0.02).sum()), "past a bone", miss, "wrong side of the nerve to", lost)
    place = lambda x, y: S.place(r(np.c_[x, y]), y, np.interp(x, flat, A))
    use = np.isfinite(up[:, 0] + low[:, 0]) & (A > a0.min() - 20) & (A < a0.max() + 60)
    x = np.arange(flat[use][0], flat[use][-1], 0.5)
    a = np.interp(x, flat, A)
    stop = []
    for b, o in ((up, 1), (low, -1)):  # (a section ends where it first stands in its bone; where it only comes near it, at the nearest place, at most 2 mm past the bone's edge)
        y = np.linspace(np.interp(a, A[use], mid[use]), np.interp(a, A[use], b.mean(1)[use]), 48)
        d = bones(place(np.tile(x, 48), y.ravel())).reshape(y.shape)
        past = np.where(x < w(rim_[:, 0]).max() + 3, 0.2, 2) if join and o < 0 else 2  # (beside the costotransverse ligament not past it: a tip of the sheet stood out below the ligament)
        i, lip = np.arange(len(x)), np.interp(a, A[use], (up[:, 0] if o > 0 else low[:, 1])[use]) + past * o
        q = np.where(d.min(0) > -into, o * np.fmin(o * y[d.argmin(0), i], o * lip), y[(d <= -into).argmax(0), i] + 0.4 * o)
        stop.append(ndimage.median_filter(q, 5))

    tight = np.zeros((0, 2))
    if join:  # (where the nerve lies close to the muscle)
        room = ceiling(A, high) - nerve + THICK / 2 + clear
        tight = np.c_[flat, high][(room < THICK + 2 * clear) & (room > -1) & (near(deep, A, high) < OVER["back"])]

    def side(q, y):
        a = np.interp(q, flat, A)
        return np.minimum.reduce([(q - w(edge(y))) * turn + (0.1 if join else 0), OVER["back" if join else "front"] - at(deep, a, y), y - np.interp(q, x, stop[1]), np.interp(q, x, stop[0]) - y])

    return Net(x, Y, place, side, 1.0, tight)


def distance(S, *groups):
    """to several bones, as if the crease between the bones of one group were filled up"""
    D = [[Solid([geo.weld(*S.mesh[S.name(k)])[:2]]) for k in g] for g in groups]

    def sd(p):
        out = []
        for g in D:
            d = g[0].sd(p)[0]
            for b in g[1:]:
                e = b.sd(p)[0]
                m = np.maximum(3.0 - np.abs(d - e), 0) / 3.0
                d = np.minimum(d, e) - m * m * 3.0 / 4
            out.append(d)
        return np.minimum.reduce(out)

    return sd


def piece(net, bones, deep, h):
    """a piece with its thickness; which points belong to the outer face"""
    v, f = net.cut(bones, deep, h)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).sum(0)
    if n[[0, 2]] @ (v.mean(0)[[0, 2]] - np.array([0, 10.0])) < 0:  # (the outer face looks away from the middle of the chest)
        f = f[:, ::-1]
    k = len(v)
    v, f = thicken(v, f, THICK)
    return v, f, (np.arange(len(v)) < k).astype(np.uint8)


def spare(old, top, gone):
    """a membrane of the atlas without its pieces of these spaces (the first of its pieces is that of space 2)"""
    v, f = np.asarray(old[0], float), np.asarray(old[1], int)
    w, g = geo.weld(v, f)[:2]
    l = bodies(len(w), g)
    order = sorted(range(l.max() + 1), key=lambda k: -w[l == k][:, 1].mean())
    out = {order[n - 2] for n in gone}
    own = l[cKDTree(w).query(v)[1]]
    f = f[~np.isin(own[f[:, 0]], list(out))]
    use, g = np.unique(f, return_inverse=True)
    return v[use], g.reshape(f.shape), np.asarray(top, np.uint8)[use]


if __name__ == "__main__":
    levels, sides = [x for x in sys.argv[1:] if x in SIZE] or list(SIZE), "rl"
    full = {s: Side(s) for s in sides}
    load = lambda joint, level: pickle.load(open(f"{WORK}/{joint}_{level}.pkl", "rb"))
    for level in levels:
        size, out, top = SIZE[level], {}, {}
        for s, S in full.items():
            B = Side(s, level)
            sheet = lambda T, k, n: space(T.mesh[f"muscle.{k}_intercostals_{s}"], n - 1)
            for part, joint, h in zip(("external", "internal"), ("sternum", "ribs"), size):
                k = f"lig.{part}_intercostal_membrane_{s}"
                old = lambda level: load(joint, level).get(k) or load(joint, level)[k[4:]]
                again_ = AXES_FRONT if part == "external" else AXES
                if part == "external":
                    bones = distance(B, ("rib_1", "cartilage.costal_1", "manubrium"), ("rib_2", "cartilage.costal_2"))
                    new = [piece(front(S), bones, INTO[level], h)]
                    for n, axis in again_.items():
                        T, U = S.about(axis), B.about(axis)
                        bones = distance(B, (f"rib_{n}", f"cartilage.costal_{n}"), (f"rib_{n + 1}", f"cartilage.costal_{n + 1}"), ("sternum_body",))
                        new.append(piece(again(T, U, n, space(old("full"), n - 2), sheet(U, "external", n), bones, INTO[level], CLEAR[level], (), sheet(U, "internal", n)), bones, INTO[level], WIDER[level]))
                else:
                    bones = distance(B, ("rib_1",), ("rib_2",))
                    new = [piece(back(S, DEEPER[level]), bones, INTO[level], h)]
                    for n, axis in again_.items():
                        T, U = S.about(axis), B.about(axis)
                        bones = distance(B, (f"rib_{n}",), (f"rib_{n + 1}",), (f"vertebra_t{n}",))
                        outside = sheet(U, "external", n), space(B.mesh[f"muscle.levatores_costarum_{s}"], n, 55)  # (the first of these comes from the seventh cervical vertebra)
                        new.append(piece(again(T, U, n, space(old("full"), n - 2), sheet(U, "internal", n), bones, INTO[level], CLEAR[level], outside, B.mesh[f"nerve.intercostal_{n}_{s}"], space(load(joint, level)[f"lig.superior_costotransverse_{s}"], n - 1)), bones, INTO[level], WIDER[level]))
                all_ = [spare(old(level), load(joint + "_" + level, "top")[k], again_)] + new
                o = np.cumsum([0] + [len(v) for v, _, _ in all_])
                out[k] = np.vstack([v for v, _, _ in all_]), np.vstack([f + i for (_, f, _), i in zip(all_, o)])
                top[k] = np.concatenate([t for _, _, t in all_])
                print("rib spaces", level, k, [len(f) for _, f, _ in all_], "triangles")
        pickle.dump(out, open(f"{WORK}/rib_spaces_{level}.pkl", "wb"))
        pickle.dump(top, open(f"{WORK}/rib_spaces_{level}_top.pkl", "wb"))
