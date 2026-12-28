# Cut views of the spine: two neighbouring vertebrae with the disc between them, from the app's own models
# (models/vertebral_column, models/vertebral_column_ligaments). Two textbook cuts in one view:
#   lengthwise in the median plane (x = 0 in the app's body, where the spine is its own mirror image): both halves side by
#   side like an opened book, as Gray's figure 301 ("median sagittal section of two lumbar vertebrae and their ligaments");
#   across, through the middle of the disc: the lower vertebra with the lower half of the disc, seen from above.
# The bones, the outlines of the discs and the lines of the ligaments are the models'; what the models do not hold (the
# layers inside) is drawn from published measurements: facts_research_5.json, block "measures".
#
# The frame of the lengthwise cut: u to the back (the front of the body lies at the left), v up, w toward the viewer; the
# half with w <= 0 is kept (the body's right half). Everything in metres.
import math
import os

import numpy as np
import shapely
from shapely import make_valid
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import split, unary_union

from cut_face import _area, _filled, fitted, marrow, under
from femur_cut import _spline, clip_back, read_part, section, skin, smooth_outline, trabecular_holes, vertex_normals
from geom import Mesh, merge, polys_of, prism, rot_x, translate, triangulate, tube
from joint_marks import marks
from joint_surface import JointSurface, along_cut, cut_ring, cut_sides, dots, nearest, normals, sheet, sides
from strut_groups import joined, lines_through, rungs

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BONES = os.path.join(ROOT, 'models', 'vertebral_column', 'vertebral_column_full.glb')
LIGS = os.path.join(ROOT, 'models', 'vertebral_column_ligaments', 'ligaments_full.glb')
SKULL = os.path.join(ROOT, 'models', 'skull_full.glb')
COLUMN = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7'] + ['t%d' % i for i in range(1, 13)] + ['l%d' % i for i in range(1, 6)] + ['s1']
BONE = {'c0': 'occipital_bone', 'c1': 'atlas', 'c2': 'axis', 's1': 'sacrum'}       # (c0: the skull's rim round the foramen magnum, over the atlas: atlas_cut.py)
MEDIAN = np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]])         # the body's (x, y, z) to (u, v, w)

# Measured thicknesses (m) and shares, by level: facts_research_5.json. Between the levels given, straight in between.
FLAVUM = {'c3': 0.0024, 'c7': 0.0027, 't1': 0.0026, 't10': 0.0033, 't12': 0.0029, 'l1': 0.0028, 'l2': 0.0031, 'l3': 0.0034, 'l4': 0.0038, 'l5': 0.0037}
RING = {'c2': (0.32, 0.29), 'c3': (0.36, 0.27), 'c5': (0.35, 0.31), 'c6': (0.35, 0.31), 'c7': (0.36, 0.22),              # the anulus' share of the disc
        'l1': (0.175, 0.09), 'l2': (0.175, 0.10), 'l3': (0.19, 0.125), 'l4': (0.205, 0.156), 'l5': (0.141, 0.136)}       # in front of and behind the nucleus, in the median plane
END_PLATE = 0.0007                                                    # cartilage end plate
FLAVUM_BESIDE = 0.0015                                                # the two yellow ligaments of a level begin a little beside the midline: there both are whole


def bone_id(k):
    return BONE.get(k, 'vertebra_' + k)


def bone_file(k):
    return SKULL if k == 'c0' else BONES


def welded(P, I):
    """A surface whose corners at one place are one corner."""
    _, one, w = np.unique(np.round(P * 1e7).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = w.ravel()[I]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    used, F = np.unique(F, return_inverse=True)
    return P[one][used], F.reshape(-1, 3)


def welded_faces(m):
    """A mesh's triangles with one number for all corners that lie at one place."""
    return np.unique(np.round(m.pos * 1e7).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[m.tri]


def used(P, I):
    """Only those of the points that the triangles use."""
    at, I = np.unique(I, return_inverse=True)
    return P[at], I.reshape(-1, 3)


def pieces(I, n):
    """The separate pieces of a surface with n points: for every triangle a number that all triangles of its piece share."""
    own = np.arange(n)
    while True:
        new = own.copy()
        for a, b in ((0, 1), (1, 2), (2, 0)):
            low = np.minimum(new[I[:, a]], new[I[:, b]])
            np.minimum.at(new, I[:, a], low)
            np.minimum.at(new, I[:, b], low)
        new = new[new]
        if (new == own).all():
            return own[I[:, 0]]
        own = new


def by_level(table, k):
    """A measured value at the level k; between two levels that were measured, straight in between."""
    at = [COLUMN.index(q) for q in table]
    v, k = np.array(list(table.values()), float), COLUMN.index('c1' if k == 'c0' else k)
    return np.array([np.interp(k, at, c) for c in v.reshape(len(at), -1).T]) if v.ndim > 1 else float(np.interp(k, at, v))


def largest(g):
    return max(getattr(g, 'geoms', [g]), key=lambda q: q.area)


_READ = {}


def rounded(P, I, h, alpha=0.75, rounds=4, value=None):
    """A surface whose sides longer than h (m) are split, each new point moved onto the curved surface that its two ends'
    normals describe; across a sharp edge it stays in the middle (the rule of the skull vault's cut: parietal_cut.refine).
    value: values at its points, which the new ones get too (returned as well)."""
    for _ in range(rounds):
        e, s = sides(I)
        a, b = e.T
        cut = np.linalg.norm(P[a] - P[b], axis=1) > h
        if not cut.any():
            break
        a, b = a[cut], b[cut]
        N = vertex_normals(P, I)
        q = (P[a] + P[b]) / 2
        on = lambda k: q - ((q - P[k]) * N[k]).sum(1, keepdims=True) * N[k]
        soft = (N[a] * N[b]).sum(1, keepdims=True) > 0.7
        q = np.where(soft, (1 - alpha) * q + alpha * (on(a) + on(b)) / 2, q)
        I = cut_sides(I, s, cut, len(P))[0]
        P = np.vstack([P, q])
        if value is not None:
            value = np.concatenate([value, (value[a] + value[b]) / 2])
    return (P, I) if value is None else (P, I, value)


def surface(path, name, h=0.0):
    """A part's surface, points and triangles; h: its facets longer than this (m) split and rounded."""
    if (name, h) not in _READ:
        P, I = read_part(path, name)
        P, I = welded(P, I)
        _READ[name, h] = rounded(P, I, h) if h else (P, I)
    return _READ[name, h]


RIM = 1.5735, -0.066                                                  # of the skull only the rim of the foramen magnum is drawn: the occipital bone below this height and in front of this depth


def bone(k, h=0.0):
    """The surface of a vertebra, as surface() gives it; or that of the skull's part over them, a little more than is drawn."""
    if k != 'c0':
        return surface(BONES, bone_id(k), h)
    if (k, h) not in _READ:
        P, I = between(*welded(*read_part(SKULL, bone_id(k))), ([0, RIM[0] + 0.01, 0], [0, 1, 0]), ([0, 0, RIM[1] - 0.01], [0, 0, -1]))
        _READ[k, h] = rounded(P, I, h) if h else (P, I)
    return _READ[k, h]


def median(path, name, h=0.0):
    """The median section of a part in the frame of the cut."""
    P, I = surface(path, name, h)
    g = section(P @ MEDIAN.T, I, 2, 0.0)
    return Polygon() if g is None else g


def flava(y, h=0.0):
    """The two yellow ligaments of one level: the model's pieces that reach over the height y."""
    P, I = surface(LIGS, 'lig.ligamenta_flava', h)
    own = pieces(I, len(P))
    v = P[I][:, :, 1]
    return used(P, I[np.isin(own, [k for k in np.unique(own) if v[own == k].min() - 0.003 < y < v[own == k].max()])])


def reach(g, v, side):
    """How far a shape reaches at the levels v: its first (side -1) or last (1) place; nan where it does not."""
    x0, _, x1, _ = g.bounds
    b = shapely.bounds(shapely.intersection(g, shapely.linestrings([[(x0 - 1, q), (x1 + 1, q)] for q in v])))
    return b[:, 0] if side < 0 else b[:, 2]


def corners(body):
    """The four rims of a vertebral body in the median plane: upper front, upper back, lower front, lower back; and the
    directions along the body from front to back (e) and up (n). The axis has no upper rims: its dens rises from the body,
    here from half its whole height on, and its lower end alone gives the directions."""
    p = shapely.get_coordinates(body.exterior)[:-1]
    dens = np.ptp(p[:, 1]) > 1.6 * np.ptp(p[:, 0])
    e = np.array([1.0, 0.0])
    for _ in range(4):
        n = np.array([-e[1], e[0]])
        c = [p[np.argmax(p @ (a * e + b * n))] for a, b in ((-1.8, 1), (1.8, 1), (-1.8, -1), (1.8, -1))]
        if dens:
            h = p @ n
            line = np.outer([-1.0, 1.0], e) + n * (h.min() + 0.5 * np.ptp(h))
            b = shapely.get_coordinates(LineString(line).intersection(largest(body)))
            c[:2] = b[np.argsort(b @ e)[[0, -1]]]
        e = (c[1] - c[0]) * (not dens) + (c[3] - c[2])
        e /= np.linalg.norm(e)
    return c, e, np.array([-e[1], e[0]])


def edge(body, a, b, others):
    """The stretch of a body's outline from the rim a to the rim b that does not pass the other rims."""
    p = shapely.get_coordinates(body.exterior)[:-1]
    i, j = (int(np.argmin(np.linalg.norm(p - q, axis=1))) for q in (a, b))
    way = np.arange(i, i + (j - i) % len(p) + 1) % len(p)
    back = np.arange(i, i - (i - j) % len(p) - 1, -1) % len(p)
    o = [int(np.argmin(np.linalg.norm(p - q, axis=1))) for q in others]
    return p[way] if not set(o) & set(way.tolist()) else p[back]


class Disc:
    """The disc in the median plane, with places in it given as (x, t): x from 0 at its front rim to 1 at its back rim,
    t from 0 at the end plate of the vertebra above to 1 at that of the vertebra below."""

    def __init__(self, upper, lower, rims, model, ring):
        (*a, af, ab), e, _ = rims[0]
        (bf, bb, *b), e2, _ = rims[1]
        self.e = (e + e2) / np.linalg.norm(e + e2)
        self.n = np.array([-self.e[1], self.e[0]])
        self.top = LineString(edge(upper, af, ab, a))
        self.low = LineString(edge(lower, bf, bb, b))
        self.length = (self.top.length + self.low.length) / 2
        self.rims = (af, ab, bf, bb)
        # how far the model's disc bulges beyond the line between the rims, in front and behind
        self.bulge = []
        for p, q, s in ((af, bf, -1), (ab, bb, 1)):
            d = LineString([p, q]).buffer(0.004 if s else 0)
            m = shapely.get_coordinates(largest(model).exterior)
            m = m[shapely.contains_xy(d, m)] if len(m) else m
            out = (m - p) @ self.e - (m - p) @ self.n / ((q - p) @ self.n) * ((q - p) @ self.e) if len(m) else np.zeros(1)
            self.bulge.append(float(np.clip((out * s).max(), 0.0003, 0.0008)))
        self.front, self.back = ring
        x = np.linspace(0, 1, 60)
        self.height = float(np.median(np.linalg.norm(self._at(self.top, x) - self._at(self.low, x), axis=1)[20:40]))

    @staticmethod
    def _at(line, x):
        return shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(x, 0, 1), normalized=True))

    def plate(self, x):
        """How thick the cartilage end plate is at x: it leaves the bony rims free."""
        s = np.minimum(x, 1 - x) * self.length
        rim = 0.09 * self.length
        k = np.clip((s - rim) / 0.0012, 0, 1)
        return END_PLATE * k * k * (3 - 2 * k)

    def place(self, x, t, inside=True):
        """Points at (x, t): between the two cartilage end plates (inside), or between the bones."""
        x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float))
        a, b = self._at(self.top, x), self._at(self.low, x)
        if inside:
            h = self.plate(np.clip(x, 0, 1))[..., None]
            a, b = a - h * self.n, b + h * self.n
        beyond = np.where(x < 0, x, np.where(x > 1, x - 1, 0.0)) * self.length
        return a + (b - a) * t[..., None] + beyond[..., None] * self.e

    def lamella(self, k, side, n=25):
        """The curve of the anulus at k: 0 the border of the nucleus, 1 the disc's surface; side: 0 in front, 1 behind."""
        t = np.linspace(0, 1, n)
        bow = 4 * t * (1 - t)
        out = -self.bulge[side] / self.length * bow
        r = 0.42 * self.height / self.length                     # the nucleus is lens-shaped: its ends are round
        inn = (self.front, self.back)[side] + r - r * np.sqrt(np.maximum(0, 1 - (2 * t - 1) ** 2))
        x = inn * (1 - k) + out * k
        return self.place(x if side == 0 else 1 - x, t)

    def nucleus(self):
        f, b = self.lamella(0, 0), self.lamella(0, 1)
        x0, x1 = self.front + 0.42 * self.height / self.length, 1 - self.back - 0.42 * self.height / self.length
        x = np.linspace(x0, x1, 30)
        return Polygon(np.vstack([f, self.place(x, 1.0)[1:-1], b[::-1], self.place(x[::-1], 0.0)[1:-1]]))

    def plates(self):
        x = np.linspace(0, 1, 120)
        on = self.plate(x) > 1e-9
        x = x[max(0, np.flatnonzero(on)[0] - 1):np.flatnonzero(on)[-1] + 2]
        return [Polygon(np.vstack([self.place(x, t, False), self.place(x, t)[::-1]])) for t in (0.0, 1.0)]

    def rings(self, side, n):
        """The anulus' layers in front (side 0) or behind (1), from the nucleus outward."""
        c = [self.lamella(k, side) for k in np.linspace(0, 1, n + 1)]
        return [Polygon(np.vstack([a, b[::-1]])).buffer(0) for a, b in zip(c, c[1:])]

    def area(self):
        x = np.linspace(0, 1, 100)
        t = np.linspace(0, 1, 25)
        return Polygon(np.vstack([self.lamella(1, 0), self.place(x, 1.0, False)[1:-1], self.lamella(1, 1)[::-1], self.place(x[::-1], 0.0, False)[1:-1]])).buffer(0)


# ------------------------------------------------------------------ the layers of the median cut
WALLS = {'c3': (0.00038, 0.0003, 0.0004), 't6': (0.0004, 0.0003, 0.0004), 'l1': (0.0005, 0.00035, 0.0005), 'l5': (0.0006, 0.0004, 0.0006)}   # compact bone of the body: in front, behind, above and below
DENS_WALL = (0.20, 0.42, 0.50, 0.79), (0.0008, 0.0011, 0.0018, 0.0026) # the axis: its body, the base and the tip of the dens (height as a share of the whole)
ARCH_WALL = 0.0010                                                    # compact bone of the arch and the spinous process


def lined_in(g, thick):
    """The room inside a bone's wall: thick(normals, points) gives the wall's thickness for the outward directions at its
    outline (and at the outlines of the holes in it)."""
    wall = []
    for ring, hole in ((g.exterior, False), *((r, True) for r in g.interiors)):
        line = LineString(shapely.get_coordinates(ring)).segmentize(0.0003)
        q = shapely.get_coordinates(line)[:-1]
        d = np.roll(q, -2, axis=0) - np.roll(q, 2, axis=0)
        out = np.column_stack([d[:, 1], -d[:, 0]]) / (np.linalg.norm(d, axis=1)[:, None] + 1e-15)
        if shapely.is_ccw(ring) == hole:
            out = -out
        t = thick(out, q)
        for _ in range(6):                                            # (no steps in the wall)
            t = (np.roll(t, 1) + 2 * t + np.roll(t, -1)) / 4
        spots = shapely.buffer(shapely.points(q), t, quad_segs=6)
        wall.append(shapely.union_all(shapely.convex_hull(shapely.union(spots, np.roll(spots, -1)))))
    return unary_union([smooth_outline(q, 0.0003) for q in polys_of(g.difference(unary_union(wall)))])


def body_room(g, k):
    front, back, ends = by_level(WALLS, k)
    _, e, n = corners(g)

    def thick(o, q):
        side = np.maximum(0, -(o @ e)) ** 2 * front + np.maximum(0, o @ e) ** 2 * back
        end = np.full(len(q), ends)
        if k == 'c2':
            h = (q @ n - (q @ n).min()) / np.ptp(q @ n)
            side = np.interp(h, *DENS_WALL) * (o @ e) ** 2
            end = np.where(o @ n > 0, np.interp(h, *DENS_WALL), 0.0006)
        return side + end * (o @ n) ** 2
    return lined_in(g, thick)


VEIN = {'c3': 0.16, 't6': 0.18, 't10': 0.22, 'l1': 0.30, 'l5': 0.34}  # height of the vein's opening in the back wall, as a share of the body's


def vein(g, k, rng):
    """The basivertebral vein in the median plane: its opening in the middle of the back wall, a little nearer to the upper
    end plate, from which it runs forward and takes up branches from all sides. Returns the ways of the vein, thickest first,
    each with its half width along it, and the canal they lie in."""
    c, e, n = corners(g)
    deep = (np.linalg.norm(c[1] - c[0]) + np.linalg.norm(c[3] - c[2])) / 2
    tall = (np.linalg.norm(c[1] - c[3]) + np.linalg.norm(c[0] - c[2])) / 2
    h = by_level(VEIN, k) * tall
    mid = (c[1] + c[3]) / 2 + n * (0.07 if k != 'c2' else 0.24) * tall  # in the back wall (of the axis: at 0.37 of its whole height)
    wall = largest(g).boundary
    mid = shapely.get_coordinates(wall.intersection(LineString([mid - e * deep * 0.3, mid + e * deep * 0.2])))
    mid = mid[np.argmax(mid @ e)]
    at = lambda a, b: mid - e * a * deep + n * b * tall
    trunk = _spline(np.array([np.append(q, 0) for q in (at(-0.01, 0), at(0.12, 0.005), at(0.26, 0.0), at(0.42, 0.02), at(0.58, 0.015))]), 40)[:, :2]
    s = np.linspace(0, 1, 40)
    r0 = 0.055 * h + 0.00035
    ways = [(trunk, np.interp(s, [0, 0.03, 0.1, 0.2, 0.32, 1], [0.40 * h, 0.38 * h, 0.27 * h, 0.15 * h, r0, 0.45 * r0]))]          # (wide where it leaves the bone)
    # its roots: two that come down and up into the opening, and those that join farther in front
    for a0, a1, b1, w in ((0.10, 0.19, 0.26, 0.75), (0.17, 0.24, -0.27, 0.72), (0.27, 0.37, 0.19, 0.55), (0.36, 0.41, -0.21, 0.62),
                          (0.44, 0.55, 0.27, 0.6), (0.58, 0.66, -0.17, 0.45), (0.58, 0.76, 0.10, 0.45)):
        k0 = int(np.argmin(np.linalg.norm(trunk - at(a0, 0), axis=1)))
        p0, p3 = trunk[k0], at(a1, b1 + rng.uniform(-0.03, 0.03))
        p1 = at(a0 * 0.55 + a1 * 0.45 + rng.uniform(-0.01, 0.01), b1 * 0.36)
        p2 = at(a0 * 0.2 + a1 * 0.8 + rng.uniform(0.005, 0.03), b1 * 0.70)
        ways.append((_spline(np.array([np.append(q, 0) for q in (p0, p1, p2, p3)]), 30)[:, :2], np.linspace(w, 0.28, 30) * r0))
    canal = unary_union([shapely.union_all([Point(p).buffer(r + 0.00016, quad_segs=3) for p, r in zip(_dense(q, 0.0002), np.interp(np.linspace(0, 1, len(_dense(q, 0.0002))), np.linspace(0, 1, len(w)), w))]) for q, w in ways])
    return ways, canal.intersection(g.buffer(1e-5))


def _dense(p, step):
    line = LineString(p)
    return shapely.get_coordinates(shapely.line_interpolate_point(line, np.linspace(0, 1, max(2, int(line.length / step))), normalized=True))


# ------------------------------------------------------------------ the sacrum: five vertebrae grown together
MEET = 0.310, 0.529, 0.706, 0.862                                     # where its bodies meet, as shares of the length of the front of the model's sacrum in the midline: at the four low ridges that stand out there (the transverse ridges)
REMAINS = (0.60, 0.0030), (0.55, 0.0017), (0.50, 0.0013), (0.45, 0.0010)           # what is left of the discs between them (approximate): its share of the depth, its height
SACRUM_FRONT = (0, 0.15, 0.4, 1), (0.0018, 0.0020, 0.0015, 0.0010)    # compact bone in front, from the base to the apex (measured in the first vertebra),
SACRUM_BACK = (0, 1), (0.0010, 0.0007)                                # behind (the same),
SACRUM_ENDS = 0.0006                                                  # and at the two ends


def square_to(front, back, t, w=0.008):
    """The line across a curved column through the place t (a share) of its front that stands at the same angle to its front
    and to its back: its two ends."""
    at = lambda line, s: shapely.get_coordinates(line.interpolate(float(np.clip(s, 0, line.length))))[0]

    def run(line, s):
        d = at(line, s + w) - at(line, s - w)
        return d / np.linalg.norm(d)
    f, r = at(front, t * front.length), run(front, t * front.length)
    s = np.linspace(max(0, t - 0.3), min(1, t + 0.2), 400) * back.length
    b = np.array([at(back, q) for q in s])
    way = (b - f) / np.linalg.norm(b - f, axis=1, keepdims=True)
    return f, b[np.argmin(np.abs((way * (r + np.array([run(back, q) for q in s]))).sum(1)))]


class Sacrum:
    """The bodies of the five vertebrae of the model's sacrum in the median plane: one curved column, its base at the upper end.
    Where they meet, bone joins them all round and something is left of the discs in the middle (Gray's figure 99)."""

    def __init__(self, g):
        p = shapely.get_coordinates(g.exterior)[:-1]
        rim = lambda a, b: p[np.argmax(p @ np.array([a, b]))]
        bf, bb, af, ab = rim(-1.2, 0.55), rim(0.5, 1.6), rim(-0.5, -1.0), rim(0.5, -1.0)              # of the base and of the apex
        self.outline = g
        self.edges = [LineString(edge(g, *q)) for q in ((bf, af, (bb, ab)), (bb, ab, (bf, af)), (bf, bb, (af, ab)), (af, ab, (bf, bb)))]    # front, back, base, apex
        self.lines = [square_to(*self.edges[:2], t) for t in MEET]
        c = [bf, bb, *self.lines[0]]
        e = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]) + (c[3] - c[2]) / np.linalg.norm(c[3] - c[2])
        e /= np.linalg.norm(e)
        self.rims = c, e, np.array([-e[1], e[0]])                     # (of the first body: as corners() gives them)
        # the five bodies, and how far each is tilted
        self.bodies, rest, ends = [], g, [(bf, bb), *self.lines, (af, ab)]
        for (f, b), (f1, b1) in zip(ends, ends[1:]):
            d = (b1 - f1) / np.linalg.norm(b1 - f1) * 0.003
            both = sorted(split(rest, LineString([f1 - d, b1 + d])).geoms, key=lambda q: -q.area)[:2]
            body = min(both, key=lambda q: q.distance(Point((f + b) / 2)))
            self.bodies.append((body, math.degrees(math.atan2(*((b - f) / np.linalg.norm(b - f) + d / 0.003)[::-1]))))
            rest = max(both, key=lambda q: q.distance(Point((f + b) / 2)))
        # what is left of the discs: lenses in the middle of the lines, a little uneven
        self.remains = []
        for i, ((f, b), (share, high)) in enumerate(zip(self.lines, REMAINS)):
            a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
            x, y = (np.sign(q) * np.abs(q) ** 0.8 for q in (np.cos(a), np.sin(a)))
            y = y * (1 + 0.14 * np.sin(3 * a + i) + 0.10 * np.cos(5 * a + 2 * i))
            d = (b - f) / 2 * share
            self.remains.append(Polygon((f + b) / 2 + x[:, None] * d + y[:, None] * high / 2 * np.array([-d[1], d[0]]) / np.linalg.norm(d)))

    def canal(self, wall):
        """The sacral canal behind the second body: from there to its back wall, a little short of both."""
        p = shapely.get_coordinates(self.edges[1].interpolate(self.edges[1].project(Point((self.lines[0][1] + self.lines[1][1]) / 2))))[0]
        q = shapely.get_coordinates(shapely.shortest_line(Point(p), wall))[1]
        d = (q - p) / np.linalg.norm(q - p) * 0.0008
        return p + d, q - d

    def wall(self, o, q):
        """How thick the compact bone is at the points q of the outline."""
        at = shapely.points(q)
        side = np.argmin([shapely.distance(at, k) for k in self.edges], axis=0)
        front, back = (np.interp(shapely.line_locate_point(k, at, normalized=True), *v) for k, v in zip(self.edges, (SACRUM_FRONT, SACRUM_BACK)))
        return np.choose(side, [front, back, np.full(len(q), SACRUM_ENDS), np.full(len(q), SACRUM_ENDS)])

    def inside(self, deep, rng, sp, st):
        """The room inside the wall and the struts in it (deep: what is still bone below the cut face): in each body from end to
        end, as in every vertebra; a thin plate of bone lies round what is left of a disc and marks where two bodies grew together."""
        room = unary_union(lined_in(self.outline, self.wall)).intersection(deep).difference(unary_union([q.buffer(0.00045) for q in self.remains]))
        out = []
        for (f, b), q in zip(self.lines, self.remains):
            out.append(LineString([f, b]).difference(q).buffer(0.45 * st, cap_style=2))
        for body, tilt in self.bodies:
            for g in polys_of(room.intersection(body)):
                if g.area > 4 * sp * sp:
                    c = g.centroid
                    s = body_struts(rotate(g, -tilt, c), 's1', rng, sp, st, least=3)
                    out.append(rotate(s, tilt, c))
        return room, unary_union(out).intersection(room)


def median_shapes(k):
    """A vertebra in the median plane: its body, and its arch with the spinous process (the two largest pieces of the section)."""
    g = sorted(sorted(polys_of(median(BONES, bone_id(k), 0.002)), key=lambda q: -q.area)[:2], key=lambda q: q.bounds[0])
    return smooth_outline(g[0], 0.0005), smooth_outline(g[1], 0.0005 if k != 's1' else 0.0002)         # (the sacrum's back wall is thin)


class MedianCut:
    """The layers of two neighbouring vertebrae a (above) and b (below) in the median plane, as shapes of the cut face."""

    def __init__(self, a, b):
        self.a, self.b = a, b
        self.body, self.arch = ({k: median_shapes(k)[i] for k in (a, b)} for i in (0, 1))
        self.sacrum = Sacrum(self.body[b]) if b == 's1' else None
        self.rims = {k: self.sacrum.rims if k == 's1' else corners(self.body[k]) for k in (a, b)}
        self.disc = Disc(self.body[a], self.body[b], (self.rims[a], self.rims[b]), median(LIGS, 'lig.intervertebral_disc_%s_%s' % (a, b)), by_level(RING, a))
        self.disc_area = self.disc.area()
        self.bones = unary_union(list(self.body.values()) + list(self.arch.values()))
        self.column = unary_union(list(self.body.values()) + [self.disc_area])
        self.lig = self.ligaments()

    def canal(self, k):
        """The vertebral canal at the middle of the arch of k: from the ligament behind the bodies to the arch."""
        g = self.arch[k]
        p = shapely.get_coordinates(g.exterior)
        p = p[p[:, 0] < g.bounds[0] + 0.0025]
        v = (p[:, 1].min() + p[:, 1].max()) / 2
        back = float(np.interp(v, *self.canal_front))
        front = float(reach(g, np.array([v]), -1)[0])
        return np.array([[back + 0.0008, v], [front - 0.0008, v]])

    def between(self, top, low, e_top, e_low):
        """The strip of the plane between two lines across the spine: through top along e_top, and through low along e_low."""
        far = 0.05
        return Polygon([top - far * e_top, top + far * e_top, low + far * e_low, low - far * e_low])

    def ligaments(self):
        a, b = self.a, self.b
        out = {}
        (af, ab, *_), ea, _ = self.rims[a]
        (_, _, bf, bb), eb, _ = self.rims[b]
        up_ = lambda e: np.array([-e[1], e[0]])
        self.ends = {'lig.anterior_longitudinal': ((af, up_(ea)), (bf, -up_(eb))), 'lig.posterior_longitudinal': ((ab, up_(ea)), (bb, -up_(eb)))}
        v = np.arange(min(bf[1], bb[1]) - 0.004, max(af[1], ab[1]) + 0.004, 0.0004)
        soft = lambda q: np.convolve(np.pad(q, 6, mode='edge'), np.ones(13) / 13, 'valid')
        # along the front of the bodies and discs: from there to the model's outer line (at least 0.8 mm)
        m = median(LIGS, 'lig.anterior_longitudinal')
        line, wall = reach(m, v, -1), reach(self.column, v, -1)
        wall = np.where(np.isnan(wall), np.interp(v, v[~np.isnan(wall)], wall[~np.isnan(wall)]), wall)
        lean = np.minimum(np.hypot(1, np.gradient(soft(wall), v)), 3)   # (its thickness is measured square to the bone, which leans far over on the sacrum)
        line = soft(np.minimum(np.where(np.isnan(line), 9, line), soft(wall) - 0.0008 * lean))
        strip = Polygon(np.vstack([np.column_stack([line, v]), np.column_stack([line + 0.006, v])[::-1]]))
        strip = make_valid(strip).intersection(self.between(af, bf, ea, eb)).difference(self.column)
        out['lig.anterior_longitudinal'] = largest(strip)
        # along their back: a band 1 mm thick at the model's line, on the discs and the rims (where the model's stands off the
        # disc it is brought to it: there it is fastened), bridging the hollow of the bodies
        m = median(LIGS, 'lig.posterior_longitudinal')
        line, wall = reach(m, v, 1), reach(self.column, v, 1)
        wall = np.where(np.isnan(wall), np.interp(v, v[~np.isnan(wall)], wall[~np.isnan(wall)]), wall)
        own = line
        y0, y1 = sorted(r[1] for r in self.disc.rims[1::2])
        on = (v > y0 - 0.002) & (v < y1 + 0.002)
        line = np.where(on, np.minimum(line, soft(wall) + 0.0012), line)
        line = soft(np.maximum(np.where(np.isnan(line), -9, line), soft(wall) + 0.0009))
        self.moved = v[~np.isnan(own)], (line - own)[~np.isnan(own)]  # (how far to the back of the model's: ligament_solids)
        inn = np.where(line - 0.0010 - wall < 0.0006, wall - 0.001, line - 0.0010)
        inn = np.minimum(soft(inn), line - 0.0009)
        strip = Polygon(np.vstack([np.column_stack([line, v]), np.column_stack([inn, v])[::-1]]))
        strip = make_valid(strip).intersection(self.between(ab, bb, ea, eb)).intersection(box(-9, m.bounds[1], 9, m.bounds[3]))        # (it ends on the axis and on the sacrum)
        out['lig.posterior_longitudinal'] = largest(strip.difference(self.column))
        self.canal_front = (v, line)
        # between the arches: the yellow ligament from the lower part of the front of the lamina above to the upper margin of the
        # lamina below, as thick as measured; behind it the interspinous ligament, and the supraspinous over the tips
        up, low = self.arch[a], self.arch[b]
        if b == 's1':                                                 # (of the sacrum's crest as much as the model's supraspinous ligament reaches)
            low = largest(low.intersection(box(-9, median(LIGS, 'lig.supraspinous').bounds[1], 9, 9)))
        thick = by_level(FLAVUM, a)
        fu, fl = (g.bounds for g in (up, low))
        lf = shapely.get_coordinates(low.exterior)
        lf = lf[np.argmax(lf @ np.array([-1.0, 1.0]))]                # the front of the upper margin of the lamina below
        self.level = lf[1]
        P, I = flava(lf[1])
        m = section(P @ MEDIAN.T, I, 2, -FLAVUM_BESIDE)
        top_v = m.bounds[3] + 0.0015
        w = np.arange(lf[1] - 0.003, top_v + 0.0002, 0.0003)
        line = reach(m, w, -1)
        bone = reach(self.bones.intersection(box(fu[0] - 0.001, -9, 9, 9)), w, -1)
        bone = np.where(w > m.bounds[1], bone, np.nan) - 0.0009 * np.clip((w[-1] - w) / 0.003, 0, 1)
        line = np.fmin(line, bone)                                    # (above the model's it thins out on the lamina)
        line = soft(np.where(np.isnan(line), np.interp(w, w[~np.isnan(line)], line[~np.isnan(line)]), line))
        q = np.clip((lf[1] + 0.005 - w) / 0.005, 0, 1) ** 2           # (at its lower end it comes in to the bone and sits on it)
        line = line * (1 - q) + np.maximum(line, lf[0] + np.maximum(0, lf[1] - w)) * q
        front = LineString(np.column_stack([line, w]))
        band = smooth_outline(front.buffer(-thick, single_sided=True, join_style='round'), 0.0003)
        band = largest(band.buffer(0.001).buffer(-0.001).difference(self.bones).intersection(box(-9, w[0], 9, top_v)))
        out['lig.ligamenta_flava'] = band
        hull = shapely.convex_hull(shapely.union_all([up, low]))
        behind = Polygon(np.vstack([np.column_stack([line + 0.5 * thick, w]), [[9, w[-1]], [9, w[0] - 9], [line[0] + 0.5 * thick, w[0] - 9]]]))
        gap = hull.difference(self.bones).difference(band).intersection(behind)
        solid = unary_union([self.bones, band, gap])                  # (no crumbs of nothing between the two ligaments and the bone)
        crumbs = solid.buffer(0.001).buffer(-0.001).difference(solid).intersection(behind.buffer(0.5 * thick))
        gap = unary_union([gap] + [g.buffer(0.00001) for g in polys_of(crumbs) if g.distance(gap) < 1e-6 and g.distance(band) < 1e-6]).difference(self.bones).difference(band)
        tips = []
        for n in ('lig.supraspinous', 'lig.nuchal'):
            m = median(LIGS, n)
            if m.is_empty or m.intersection(box(-9, fl[1], 9, fu[3])).is_empty:
                continue
            tips.append(n)
            q = np.arange(fl[1], fu[3], 0.0004)
            at = reach(m, q, 1)
            if n == 'lig.supraspinous':
                ok = ~np.isnan(at)
                if ok.sum() < 4:
                    tips.pop()
                    continue
                q, at = q[ok], soft(np.maximum(at[ok], np.nan_to_num(soft(np.nan_to_num(reach(self.bones, q[ok], 1), nan=-9)), nan=-9) + 0.0008))
                back = make_valid(Polygon(np.vstack([np.column_stack([at, q]), np.column_stack([at - 0.0030, q])[::-1]])))
                back = back.difference(self.bones)
                on = shapely.distance(shapely.points(np.column_stack([at - 0.0030, q])), self.bones) < 0.0004      # (from the one tip to the other)
                back = back.intersection(box(-9, q[on].min() if on.any() else -9, 9, q[on].max() if on.any() else 9))
                out[n] = largest(back)
                gap = gap.difference(back)
            else:
                out[n] = largest(m.intersection(box(-9, fl[1], 9, fu[3])).difference(self.bones).difference(gap))
        if not gap.is_empty:
            out['lig.interspinous'] = largest(gap.buffer(-0.0002).buffer(0.0002).intersection(gap))
        return out


# ------------------------------------------------------------------ solids
class Frame:
    """The frame of a cut: rows R are its axes in the body's (x to the left, y up, z forward), o its origin. The part with
    w <= 0 is kept, the viewer looks at it from w > 0."""

    def __init__(self, R, o=(0, 0, 0)):
        self.R, self.o = np.asarray(R, float), np.asarray(o, float)

    def __call__(self, P):
        return (np.asarray(P, float) - self.o) @ self.R.T

    def back(self, Q):
        return np.asarray(Q, float) @ self.R + self.o

    def to(self, other):
        """The matrix (4 x 4) that takes what is given in this frame to another one."""
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = other.R @ self.R.T, other.R @ (self.o - other.o)
        return m


def cut_solid(P, I, frame, below=0.0):
    """A closed surface cut by a frame's plane. Returns its part behind the plane (below: and at least this far behind it), in
    the frame, and the shape of the cut."""
    Q = frame(P)
    Q[np.abs(Q[:, 2]) < 1e-7, 2] = 0.0
    N = vertex_normals(Q, I)
    g = section(Q, I, 2, 0.0) if Q[:, 2].max() > 0 > Q[:, 2].min() else None
    pos, nrm, tri, _ = clip_back(Q + [0, 0, below], N, I)
    return Mesh(pos - [0, 0, below], nrm, tri), Polygon() if g is None else g


def plane(o, d):
    """The frame of a plane that is given by a point and the direction that points out of what is kept."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    x = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.8 else [1.0, 0, 0])
    x /= np.linalg.norm(x)
    return Frame([x, np.cross(d, x), d], o)


def within(g, frame, ends):
    """A shape in a frame's plane, as far as other planes (ends) let it go; they are square to it (or level with it: then
    they have no say)."""
    for p in ends:
        d, q = (frame.R @ p.R[2])[:2], frame(p.o)[:2]
        if np.linalg.norm(d) > 0.5:
            d = 3 * d                                                 # (3 m: more than the body reaches)
            e = np.array([-d[1], d[0]])
            g = g.intersection(Polygon([q + e, q - e, q - e - d, q + e - d]))
    return g


def ended(m, frame, ends):
    """A mesh in a frame, as far as other planes (ends) let it go: it is open there (see faces_at)."""
    for p in ends:
        if len(m.tri):
            q = m.transformed(frame.to(p))
            pos, nrm, tri, _ = clip_back(q.pos, q.nrm, q.tri)
            m = Mesh(pos, nrm, tri.reshape(-1, 3)).transformed(p.to(frame))
    return m


def faces_at(P, I, frame, ends):
    """Where a closed surface, cut by a frame's plane, ends at other planes: [(plane, its section there)]."""
    out = []
    for p in ends:
        g = section(p(P), I, 2, 0.0)
        if g is not None:
            out.append((p, within(g, p, [frame] + [q for q in ends if q is not p])))
    return out


def between(P, I, *planes):
    """A closed surface between planes, each given by a point and the direction that points out of what is kept."""
    for o, d in planes:
        f = plane(o, d)
        m, g = cut_solid(P, I, f)
        cap = prism(g, 0.0, 0.0, bottom=False, walls=False)
        P, I = welded(f.back(np.vstack([m.pos, cap.pos])), np.vstack([m.tri, cap.tri + len(m.pos)]))
    return P, I


def pillow(shape, z0, z1, r, steps=3, frame=None, bottom=True):
    """A flat shape with a rounded rim: its walls rise from z0 to z1 - r and bend over into the top along a quarter circle."""
    out = Mesh()
    for poly in polys_of(shape):
        rings, z = [poly], [z1 - r]
        for a in np.linspace(0, math.pi / 2, steps + 1)[1:]:
            g = poly.buffer(-r * (1 - math.cos(a)), quad_segs=3)
            if g.is_empty:
                break
            rings.append(g)
            z.append(z1 - r + r * math.sin(a))
        out.add(prism(poly, z0, z1 - r, top=False, bottom=bottom))
        lean = [math.sin(a) for a in np.linspace(0, math.pi / 2, steps + 1)]
        for i in range(len(rings)):
            if i + 1 == len(rings):
                out.add(prism(rings[i], z[i], z[i], bottom=False, walls=False))
                break
            for q in polys_of(rings[i].difference(rings[i + 1])):
                v, t = triangulate(q)
                inner = shapely.distance(shapely.points(v), rings[i].boundary) > shapely.distance(shapely.points(v), rings[i + 1].boundary)
                _, d = shapely.shortest_line(shapely.points(v), rings[0].boundary), None
                far = shapely.get_coordinates(shapely.line_interpolate_point(rings[0].boundary, shapely.line_locate_point(rings[0].boundary, shapely.points(v)))) - v
                far /= np.linalg.norm(far, axis=1, keepdims=True) + 1e-12
                k = np.where(inner, lean[i + 1], lean[i])
                n = np.column_stack([far * np.sqrt(1 - k ** 2)[:, None], np.maximum(k, 1e-3)])
                out.add(Mesh(np.column_stack([v, np.where(inner, z[i + 1], z[i])]), n / np.linalg.norm(n, axis=1, keepdims=True), t))
    if frame is not None:
        out = out.transformed(frame)
    return out.oriented()


CART = {'c2': 0.0005, 'c7': 0.0005, 't1': 0.0006, 't11': 0.0006, 't12': 0.0008, 'l1': 0.0008, 'l2': 0.00085, 'l3': 0.00093, 'l4': 0.00096, 'l5': 0.0009, 's1': 0.0008}       # joint cartilage of the facets, the mean of a vertebra's upper and lower ones
SACROILIAC = 0.0018                                                   # that of the sacrum's ear-shaped surfaces
ATLAS = 0.0009                                                        # and of the joints above and below the atlas (measured between atlas and axis)
_FACETS = {}


def cartilage(k, P):
    """How thick the joint cartilage of a vertebra is at its points P."""
    t = np.full(len(P), by_level(CART, k))
    if k == 's1':                                                     # (its ear-shaped surfaces, for the hip bones, are its outermost ones)
        t[np.abs(P[:, 0]) > 0.036] = SACROILIAC
    if k in ('c0', 'c1', 'c2'):                                       # (of the axis: not its joints with C3)
        t[P[:, 1] > 1.526] = ATLAS
    return t


# The joint of the dens. The source marks a band all round the dens and nothing on the atlas; joint surface is only what lies
# against the front arch of the atlas in front, and against the transverse ligament behind: three ovals, each given by its
# middle, half its width and half its height, as large as measured (atlas 47 mm2, front of the dens 49 mm2)
DENS = {('c1', -1): (1.5424, 0.0037, 0.0041), ('c2', 1): (1.5424, 0.0034, 0.0039), ('c2', -1): (1.5430, 0.0038, 0.0030)}


def facets(k):
    """The joint surfaces of a vertebra."""
    if k not in _FACETS:
        P, I = read_part(bone_file(k), bone_id(k))
        on = marks(bone_id(k), len(I))
        if k in ('c1', 'c2'):
            P, I, on = dens_joint(k, P, I, on)
        _FACETS[k] = JointSurface(P, I, on)
    return _FACETS[k]


def dens_joint(k, P, I, on):
    """The surface of the atlas or the axis with the joint of the dens marked, its triangles there small enough for the ovals."""
    n = len(I)
    P, I = welded(P, I)
    assert len(I) == n
    near = lambda: (np.abs(P[I].mean(1) - [0, 1.5430, -0.0085]) < [0.0065, 0.0065, 0.0095]).all(1)
    for _ in range(5):
        e, s = sides(I)
        cut = np.zeros(len(e), bool)
        cut[s[near()]] = True
        cut &= np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1) > 0.0009
        if not cut.any():
            break
        P, (I, src) = np.vstack([P, P[e[cut]].mean(1)]), cut_sides(I, s, cut, len(P))
        on = on[src]
    c, n, here = P[I].mean(1), normals(P, I), near()
    on = on & ~here & ((k == 'c1') | (c[:, 1] < 1.5365) | (np.abs(c[:, 0]) > 0.0085))       # (without the source's band)
    for (b, way), (y, wide, high) in DENS.items():
        if b == k:
            on |= here & (n[:, 2] * way > 0.3) & ((c[:, 2] > -0.0085) == ((k, way) != ('c2', -1))) & ((c[:, 0] / wide) ** 2 + ((c[:, 1] - y) / high) ** 2 < 1)
    return P, I, on

SLIT = 0.0002                                                         # the space between the two sheets of cartilage of a joint
_ROOM = {}


def eased(P, S, U, near, far, r=0.002):
    """The ways U of the points S carried over to the points P: evened out over r, whole up to `near` from the nearest of S and
    nothing from `far` on."""
    out, go = np.zeros_like(P), np.abs(U).max(1, initial=0) > 1e-7
    if not go.any():
        return out
    lo, hi = S[go].min(0) - 0.010, S[go].max(0) + 0.010               # (farther from every point that moves, nothing moves)
    on, near_ = (np.flatnonzero(((q > lo - m) & (q < hi + m)).all(1)) for q, m in ((P, 0), (S, far)))
    S, U = S[near_], U[near_]
    s2 = (S ** 2).sum(1)
    for i in range(0, len(on), 500):
        p = P[on[i:i + 500]]
        d = np.maximum(0, (p ** 2).sum(1)[:, None] + s2 - 2 * (p @ S.T))
        low = d.min(1, keepdims=True)
        w = np.exp((low - d) / (2 * r * r))
        k = np.clip((far - np.sqrt(low)) / (far - near), 0, 1)
        out[on[i:i + 500]] = (w @ U) / w.sum(1, keepdims=True) * k * k * (3 - 2 * k)
    return out


def joint_room(a, b):
    """The models' joint processes of two neighbours mostly stand so close that their cartilage has no room, in places they even
    run into each other (most between C6 and C7: 1 mm); at C2 and C3, C5 and C6, T4 and T5 they stand 1 to 2 mm too far apart. So
    both give way or come closer, half each, until two sheets of cartilage and a thin slit just fit between their joint faces.
    (The same between the skull and the atlas, and between the atlas and the axis: there the front arch runs into the dens,
    and as this joint lies in the midline, the bones give way there, too.)
    Returns for a and for b points of the bone and their ways."""
    if (a, b) not in _ROOM:
        P, I, on, beside, face = {}, {}, {}, {}, {k: facets(k).v[facets(k).phi > 0] for k in (a, b)}
        mid = a in ('c0', 'c1')
        for k, o in ((a, b), (b, a)):
            P[k], I[k] = bone(k, 0.002)
            on[k] = nearest(P[k], face[k])[1] < 0.0015
            beside[k] = (nearest(P[k], face[o][::4])[1] < 0.006) & ((np.abs(P[k][:, 0]) > 0.004) | mid)
        X, need = dict(P), (2 * ATLAS if mid else by_level(CART, a) + by_level(CART, b)) + SLIT
        for _ in range(10):
            new, most = {}, 0.0
            for k, o in ((a, b), (b, a)):
                T = I[o][(beside[o] | on[o])[I[o]].any(1)]
                S, t = dots(X[o], T, 0.0008)
                n = normals(X[o], T)[t]
                w = np.flatnonzero(beside[k])
                x, N = X[k][w], vertex_normals(X[k], I[k])[w]
                j = nearest(x, S)[0]
                v, n = x - S[j], n[j]
                gap = (v * n).sum(1)
                f = ((N * n).sum(1) < -0.3) & (np.linalg.norm(v - gap[:, None] * n, axis=1) < 0.0015) & (np.abs(gap) < 0.004)
                push = np.where(on[k][w], need, 2 * SLIT) - gap
                push = np.maximum(push, np.where(on[k][w] & on[o][T].all(1)[t][j], -0.0024, 0))[f] / 2       # (only joint face to joint face)
                side = 1.0 if mid else np.clip((np.abs(P[k][:, :1]) - 0.002) / 0.004, 0, 1)              # (nothing moves in the midline)
                way = X[k] + eased(P[k], P[k][w][f], push[:, None] * n[f], 0.004, 0.010) * side - P[k]
                new[k] = P[k] + way * np.minimum(1, 0.0015 / (np.linalg.norm(way, axis=1, keepdims=True) + 1e-12))
                most = max(most, np.abs(push).max(initial=0))
            X = new
            if most < 0.00005:
                break
        _ROOM[a, b] = {k: (P[k], X[k] - P[k]) for k in (a, b)}
    return _ROOM[a, b]


class Bone:
    """One vertebra cut by a frame's plane: its surface behind it with the joint cartilage on it, and the shape of the cut.
    pairs: the pairs of neighbours, itself one of them, whose joints get their room (none: it stands alone); ends: other
    planes that end it (faces: its sections there)."""

    def __init__(self, k, pairs, frame, lv, ends=()):
        X, I = bone(k, lv['h'])
        P, N, I, inside, on = facets(k).cut(X, vertex_normals(X, I), X, I, lv['seam'])
        P = P + sum(eased(P, *joint_room(*both)[k], 0.002, 0.004, 0.001) for both in pairs)
        t = sheet(inside, cartilage(k, P), 0.00003)
        Q, N = frame(P), N @ frame.R.T
        g = section(Q, I, 2, 0.0) if Q[:, 2].max() > 0 else None
        self.cut = Polygon() if g is None else within(g, frame, ends)
        self.faces = faces_at(P, I, frame, ends)
        pos, nrm, tri, src, t = clip_back(Q, N, I, t)
        on = on[src]
        self.solid = ended(Mesh(pos, nrm, tri), frame, ends)
        deep = 0.0009 * by_size(k)
        g = section(Q, I, 2, -deep)                                   # what still is bone as deep as the layers of the cut face reach
        self.deep = Polygon() if g is None else within(g.buffer(-0.00015), frame, ends)
        self.cartilage = ended(skin(pos, nrm, tri[on], t), frame, ends)
        self.on = (pos, tri, on, t)


def body_struts(g, k, rng, sp, st, least=5):
    """The struts of a vertebral body: columns from end plate to end plate (at least so many), side by side along the walls, and
    shorter, thinner ones across that tie them together."""
    n = max(least, int(round((g.bounds[2] - g.bounds[0]) / sp)))
    levels = np.sort(np.clip((np.arange(n) + 0.5 + rng.uniform(-0.24, 0.24, n)) / n, 0.01, 0.99))
    curves = lines_through(g, levels, h=3e-4, step=4e-4, near=0.003, above=0.5 if k != 'c2' else 0.9)    # (in the axis up into the tip of the dens)
    return struts_along(curves, g, rng, sp, st)


def struts_along(curves, g, rng, sp, st, across=()):
    """The struts of a room g along curves that lie side by side in it, and shorter, thinner ones that tie them together.
    across: curves of a second group, which cross the others."""
    sway = []
    for c in curves:                                                  # (uneven, as in the bone, not ruled)
        s = np.linspace(0, 1, len(c))
        w = np.interp(s, np.linspace(0, 1, 9), rng.uniform(-0.22, 0.22, 9) * sp)
        w = np.convolve(np.pad(w, 5, mode='edge'), np.ones(11) / 11, 'valid')
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
        sway.append(c + np.column_stack([-d[:, 1], d[:, 0]]) * w[:, None])
    sway = joined(sway, sp * 0.55, past=0.0, join=3.0, inside=g, walls=[g.exterior.coords])
    ties = rungs(sway, across, g, sp * 1.25, sp * 3, rng)
    out = unary_union([LineString(c).buffer(st / 2, quad_segs=1) for c in [*sway, *across] if len(c) >= 2] + [LineString(c).buffer(st * 0.36, cap_style=2) for c in ties])
    # where the columns spread, some more between them
    way = lambda p: min(sway, key=lambda c: ((c - p) ** 2).sum(1).min())
    for _ in range(6):
        wide = [c for c in polys_of(g.difference(out)) if c.area > 2.6 * sp * sp]
        if not wide:
            break
        new = []
        for c in wide:
            x0, y0, x1, y1 = c.bounds
            p = np.array(c.representative_point().coords[0]) + rng.uniform(-0.15, 0.15, 2) * sp
            near = way(p)
            i = int(np.clip(((near - p) ** 2).sum(1).argmin(), 1, len(near) - 2))
            d = near[i + 1] - near[i - 1]
            d /= np.linalg.norm(d) + 1e-12
            wide_ = c.intersection(LineString([p - np.array([-d[1], d[0]]) * 0.02, p + np.array([-d[1], d[0]]) * 0.02])).length
            tall = c.intersection(LineString([p - d * 0.02, p + d * 0.02])).length
            if wide_ < tall * 0.8:                                    # (a long mesh is closed off across, a wide one gets a column)
                d = np.array([-d[1], d[0]])
            new.append(LineString([p - d * 0.02, p + d * 0.02]).buffer(st * 0.42, cap_style=2).intersection(c.buffer(st * 0.3)))
        out = unary_union([out] + new)
    return out


# ------------------------------------------------------------------ the ligaments and the disc as solids, in the body's coordinates
TO_BODY = Frame(MEDIAN).back                                          # (u, v, w) of the median cut to the body's x, y, z
PLL = 0.0010                                                          # thickness of the posterior longitudinal ligament (approximate)


def at_body(p, w=0.0):
    p = np.atleast_2d(p)
    return TO_BODY(np.column_stack([p, np.full(len(p), w)]))


SHEET = 0.00053                                                       # how thick the model's own sheets are
CAPSULES = 'lig.zygapophysial_capsules'                               # of the joints between the arches
CAPSULE_SHEET = 0.0003                                                # as thick as the model has them,
CAPSULE = {'c2': 0.00042, 'c7': 0.00042, 'l1': 0.00265, 'l5': 0.00265}      # and as measured in the neck and in the lumbar spine (between them: approximate)


def thicker(P, I, to):
    """One of the model's thin sheets, grown on both sides to this thickness."""
    return P + vertex_normals(P, I) * (to - SHEET) / 2, I


def until(P, D, T, far):
    """How far it is from the points P in the directions D to the triangles T; at most far."""
    a, e, f = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    out = np.full(len(P), float(far))
    for i in range(0, len(P), 400):
        q, d = P[i:i + 400, None], D[i:i + 400, None]
        h = np.cross(d, f)
        with np.errstate(divide='ignore', invalid='ignore'):
            det = 1 / (h * e).sum(2)
            u = ((q - a) * h).sum(2) * det
            c = np.cross(q - a, e)
            v = (d * c).sum(2) * det
            t = (f * c).sum(2) * det
        t = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0), t, far)
        out[i:i + 400] = np.minimum(out[i:i + 400], t.min(1))
    return out


def ligament_solids(M, lv):
    """The model's ligament sheets between the two vertebrae of a median cut M, as thick as they are drawn on its face: the
    anterior longitudinal ligament lies on the bodies and the disc, the two yellow ligaments reach back to the laminae."""
    out = {}
    for name, more in (('lig.anterior_longitudinal', 0.0), ('lig.posterior_longitudinal', PLL - SHEET), ('lig.ligamenta_flava', by_level(FLAVUM, M.a) - SHEET)):
        if name == 'lig.ligamenta_flava':                             # (the one on the body's right, and the other as its mirror image)
            P, I = flava(M.level, 2 * lv['h'])
            P, I = used(P, I[P[I][:, :, 0].mean(1) < 0])
        else:
            P, I = surface(LIGS, name, 2 * lv['h'])
            (top, up), (low, down) = M.ends[name]
            y0, y1 = sorted((top[1], low[1]))
            near = ((P[I][:, :, 1] > y0 - 0.02) & (P[I][:, :, 1] < y1 + 0.02)).any(1)   # only that stretch of the long sheet
            P, I = between(P, I[near], (at_body(top)[0], TO_BODY([*up, 0])), (at_body(low)[0], TO_BODY([*down, 0])))
        N = vertex_normals(P, I)
        if name == 'lig.anterior_longitudinal':
            P = on_the_column(P, N, M)
        else:
            side = N[:, 2] * (1 if name == 'lig.posterior_longitudinal' else -1)          # the one grows forward, the other back,
            grow = more * np.clip(side / 0.5, 0, 1)
            if name == 'lig.ligamenta_flava':                         # but not into the lamina on whose front it lies, and thin at its lower end
                foot = np.array([P[np.abs(P[:, 0] - x) < 0.0015][:, 1].min() for x in P[:, 0]])
                grow = grow * np.clip((P[:, 1] - foot) / 0.004, 0, 1)
                T = np.vstack([X[J] for X, J in (surface(BONES, bone_id(k), lv['h']) for k in (M.a, M.b))])
                T = T[((T.max(1) > P.min(0) - more) & (T.min(1) < P.max(0) + more)).all(1)]
                for D in (N, np.tile([0, 0, -1.0], (len(N), 1))):
                    grow = np.minimum(grow, np.maximum(until(P - 0.0008 * D, D, T, 0.0008 + more) - 0.0006, 0))
            P = P + N * grow[:, None]
        if name == 'lig.posterior_longitudinal':
            P = P - np.outer(np.interp(P[:, 1], *M.moved), [0, 0, 1.0])
        if name == 'lig.ligamenta_flava':
            P, I = np.vstack([P, P * [-1.0, 1, 1]]), np.vstack([I, I[:, ::-1] + len(P)])
        out[name] = P, I
    return out


def capsules(M, lv):
    """The capsules of the two joints between the arches of the pair: the model's thin sheets round them, grown inward to their
    thickness."""
    out = []
    for side in 'rl':
        P, I = surface(LIGS, 'lig.zygapophysial_capsules_' + side, 2 * lv['h'])
        own = pieces(I, len(P))
        rows = sorted((I[own == k] for k in np.unique(own)), key=lambda J: -P[np.unique(J)][:, 1].mean())     # (from the axis down)
        P, I = used(P, rows[COLUMN.index(M.a) - 1])
        N = vertex_normals(P, I)
        inner = (N * (P.mean(0) - P)).sum(1) > 0
        out.append((P + N * inner[:, None] * (by_level(CAPSULE, M.a) - CAPSULE_SHEET), I))
    (P, I), (Q, J) = out
    return np.vstack([P, Q]), np.vstack([I, J + len(P)])


def on_the_column(P, N, M):
    """The anterior longitudinal ligament laid on the bodies and the disc: as thick as in the median plane in its middle,
    thin at its two sides (the model's flat strap stands off there)."""
    S, D = [], []
    for path, name in ((BONES, bone_id(M.a)), (BONES, bone_id(M.b)), (LIGS, 'lig.intervertebral_disc_%s_%s' % (M.a, M.b))):
        X, I = surface(path, name, 0.002)
        near = (X[I][:, :, 2].max(1) > P[:, 2].min() - 0.004) & (X[I][:, :, 1].max(1) > P[:, 1].min() - 0.004) & (X[I][:, :, 1].min(1) < P[:, 1].max() + 0.004)
        q, k = dots(X, I[near], 0.0012)
        k = np.flatnonzero(near)[k]
        n = vertex_normals(X, I)[I].mean(1)[k]
        S.append(q)
        D.append(n)
    S, D = np.concatenate(S), np.concatenate(D)
    i, d = nearest(P, S, 500)
    way = np.where((d > 0.0004)[:, None], P - S[i], D[i])
    way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-15
    way = np.where(((way * D[i]).sum(1) < 0)[:, None], -way, way)
    half = np.array([np.abs(P[np.abs(P[:, 1] - y) < 0.004][:, 0]).max() for y in P[:, 1]])
    side = np.abs(P[:, 0]) / half
    thick = np.clip(d, 0.0008, 0.0024) * (1 - side ** 2) + 0.0003 * side ** 2
    outer = (N * way).sum(1) > 0
    return S[i] + way * np.where(outer, thick, 0.0)[:, None]


def shell(P, I):
    """The outer one of a surface's separate pieces (the model's discs hold a small ball inside)."""
    P, F = welded(P, I)
    own = pieces(F, len(P))
    best = max(np.unique(own), key=lambda k: np.ptp(P[F[own == k]].reshape(-1, 3), axis=0).prod())
    return used(P, F[own == best])


def disc_skin(plan, frame, ends=0.0):
    """The surface of the model's disc behind a cut frame's plane: its wall and its two ends, with an edge between them. The
    ends may begin a little (ends) behind the plane: they reach into the bone in places and would show through its marrow."""
    P, I = plan.disc
    n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    flat = np.abs(n @ plan.frame.R[2]) > 0.72 * np.linalg.norm(n, axis=1)
    Q, out = frame(P), Mesh()
    for T, z in ((I[~flat], 0.0), (I[flat], -ends)):
        pos, nrm, tri = clip_back(Q, vertex_normals(Q, T), T)[:3]
        pos[:, 2] = np.minimum(pos[:, 2], z)
        out.add(Mesh(pos, nrm, tri))
    return out


def swept(ring, W, steps, centre=None):
    """A lens: a closed outline (points in the plane w = 0) carried back to w = -W and drawn in to its middle along an ellipse."""
    c = ring.mean(0) if centre is None else centre
    n = len(ring)
    pos = [np.column_stack([c + (ring - c) * math.cos(a), np.full(n, -W * math.sin(a))]) for a in np.linspace(0, math.pi / 2, steps + 1)[:-1]]
    pos = np.vstack(pos + [np.array([[c[0], c[1], -W]])])
    tri = []
    j, k = np.arange(n), (np.arange(n) + 1) % n
    for i in range(steps - 1):
        a, b = i * n, (i + 1) * n
        tri += [np.column_stack([a + j, a + k, b + k]), np.column_stack([a + j, b + k, b + j])]
    tri.append(np.column_stack([(steps - 1) * n + j, (steps - 1) * n + k, np.full(n, steps * n)]))
    tri = np.vstack(tri)
    nrm = vertex_normals(pos, tri)
    if ((pos[:n, :2] - c) * nrm[:n, :2]).sum() < 0:
        nrm = -nrm
    return Mesh(pos, nrm, tri).oriented()


AREA = {'c2': 0.25, 'c7': 0.27, 't6': 0.36, 'l1': 0.42, 'l5': 0.42}     # the nucleus' share of the disc's area seen from above (lumbar: measured)


class Plan:
    """The disc seen from above, cut through its middle: its outline (the model's), the border of the nucleus and the rings of
    the anulus between them. In the frame of the cut across: X to the body's right, Y forward, Z up; o in the disc's middle."""

    def __init__(self, M):
        d = M.disc
        o = at_body(d.place(0.5, 0.5))[0]
        e, n = TO_BODY([*d.e, 0]), TO_BODY([*d.n, 0])
        self.frame = Frame([[-1.0, 0, 0], -e, n], o)
        self.disc = shell(*surface(LIGS, 'lig.intervertebral_disc_%s_%s' % (M.a, M.b)))
        g = largest(section(self.frame(self.disc[0]), self.disc[1], 2, 0.0))
        self.outline = smooth_outline(Polygon(g.exterior), 0.0008)
        x0, _, x1, _ = self.outline.bounds
        mid = self.outline.intersection(box(-0.0003, -1, 0.0003, 1)).bounds
        self.y0, self.y1, self.wide = mid[1], mid[3], x1 - x0
        f, b = d.front, d.back
        self.side = (1 - by_level(AREA, M.a) / (1 - f - b)) / 2       # how wide the anulus is at the sides, as a share of the disc's width
        L = self.y1 - self.y0
        q = shapely.get_coordinates(self.outline.exterior)
        q = np.column_stack([q[:, 0] * (1 - 2 * self.side), self.y0 + b * L + (q[:, 1] - self.y0) * (1 - f - b)])
        # (the nucleus: the outline drawn in, the same on both sides and without its small bumps)
        g = Polygon(q).buffer(0)
        c, m = np.array([0.0, g.centroid.y]), 144
        t = 2 * math.pi * np.arange(m) / m
        x0, y0, x1, y1 = g.bounds
        way = np.column_stack([np.sin(t) * (x1 - x0) / (y1 - y0), np.cos(t)])
        r = shapely.length(shapely.intersection(shapely.linestrings(np.stack([np.tile(c, (m, 1)), c + way * 0.1], 1)), g))
        r = np.fft.rfft((r + r[-np.arange(m)]) / 2 / np.linalg.norm(way, axis=1))
        r[5:] = 0
        self.core = Polygon(c + way * np.fft.irfft(r, m)[:, None])
        self.half = self.core.bounds[2]                               # half the nucleus' width
        self.n = int(np.clip(round(f * d.length / 0.00095), 5, 8))    # the number of rings drawn

    def curve(self, k, m=160):
        """The curve at k between the nucleus' border (0) and the disc's outline (1)."""
        c = np.array(self.core.centroid.coords[0])
        a = np.linspace(0, 2 * math.pi, m, endpoint=False)
        way = np.column_stack([np.cos(a), np.sin(a)])
        r = []
        for g in (self.core, self.outline):
            hit = shapely.intersection(shapely.linestrings(np.stack([np.tile(c, (m, 1)), c + way * 0.1], 1)), g)
            r.append(shapely.length(hit))
        return c + way * (r[0] * (1 - k) + r[1] * k)[:, None]

    def rings(self):
        """The anulus' layers, from the nucleus outward."""
        c = [Polygon(self.curve(k)) for k in np.linspace(0, 1, self.n + 1)]
        return [b.difference(a) for a, b in zip(c, c[1:])]


# ------------------------------------------------------------------ the pieces of a view
def by_size(k):
    """The struts of the spongy bone are drawn finer in the small vertebrae of the neck: a factor for their distance and width."""
    return by_level({'c1': 0.72, 'c7': 0.76, 't1': 0.80, 't8': 0.90, 'l1': 1.0, 's1': 1.0}, k)


def arch_wall(k, g):
    """Compact bone of the arch and its processes: about 1 mm in the lumbar spine, less where the bone is slender."""
    return min(by_level({'c1': 0.0007, 'c7': 0.0007, 't1': 0.0008, 't12': 0.0010, 's1': 0.0010}, k), 0.55 * g.area / g.length)


def small_face(g, k, lv, rng, deep, wall=None):
    """The cut face of an arch or a process: the room inside its wall and the marrow between the struts there (deep: what is
    still bone below the cut face; wall: how thick the compact bone is, if not as in an arch: see lined_in)."""
    q = by_size(k)
    sp, st = lv['sp'] * q, lv['st'] * q
    thick = arch_wall(k, g)
    rooms = [q for q in polys_of(lined_in(g, wall or (lambda o, _: np.full(len(o), thick))).intersection(deep)) if q.area > 4 * sp * sp]
    if not rooms:                                                     # (too slender for spongy bone)
        return Polygon(), Polygon()
    return unary_union(rooms), unary_union([_area(trabecular_holes(q, sp * 1.15, st, 1.0, rng)) for q in rooms])


def end_plates(M, plan, lv, frame):
    """The two cartilage end plates of the disc as thin plates on the ends of the bodies, behind a cut frame's plane."""
    L = M.disc.length
    margin = 0.09 * L
    c = np.array(plan.core.centroid.coords[0])
    inner = plan.outline.buffer(-margin)
    m, nr = 48, 9
    a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    way = np.column_stack([np.cos(a), np.sin(a)])
    R = shapely.length(shapely.intersection(shapely.linestrings(np.stack([np.tile(c, (m, 1)), c + way * 0.1], 1)), inner))
    r = np.sin(np.linspace(0, math.pi / 2, nr + 1))                   # (closer together toward the rim)
    at = np.vstack([c[None]] + [c + way * (R * q)[:, None] for q in r[1:]])
    d = np.concatenate([[R.min()]] + [R * (1 - q) for q in r[1:]])
    s = np.clip(d / 0.0012, 0, 1)
    thick = END_PLATE * s * s * (3 - 2 * s)
    j, k = np.arange(m), (np.arange(m) + 1) % m
    tri = [np.column_stack([np.zeros(m, int), 1 + j, 1 + k])]
    for i in range(nr - 1):
        p, q = 1 + i * m, 1 + (i + 1) * m
        tri += [np.column_stack([p + j, q + j, q + k]), np.column_stack([p + j, q + k, p + k])]
    tri = np.vstack(tri)
    out = Mesh()
    for v, side in ((M.a, 1), (M.b, -1)):                             # the plate under the upper body, and that on the lower one
        P, I = surface(BONES, bone_id(v), 0.002)
        z = heights(plan.frame(P), I, at, side, flat=0.45)            # (not the sides of the body, where its end is smaller than the disc)
        for i in range(1, nr):                                        # (no steps at the rim: a slope of 50 degrees at most)
            p, q = slice(1 + (i - 1) * m, 1 + i * m), slice(1 + i * m, 1 + (i + 1) * m)
            most = 1.2 * np.linalg.norm(at[q] - at[p], axis=1)
            z[q] = np.clip(z[q], z[p] - most, z[p] + most)
        z = z - side * 0.00002
        X = np.vstack([np.column_stack([at, z]), np.column_stack([at, z - side * thick])])
        T = np.vstack([tri, tri[:, [0, 2, 1]] + len(at)])
        if side < 0:
            T = T[:, [0, 2, 1]]
        X = plan.frame.back(X)
        Q = frame(X)
        if Q[:, 2].min() < 0:
            out.add(Mesh(*clip_back(Q, vertex_normals(X, T) @ frame.R.T, T)[:3]))
    return out


def heights(Q, I, at, side, flat=0.0):
    """How high (z) a bone's end surface lies over the points at (x, y): side 1: the lower face of the bone above, -1: the upper
    face of the bone below; the face nearest to z = 0. Where there is none, as high as at the nearest point that has one.
    flat: only faces whose normals have at least this share along z."""
    T = Q[I]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    lo, hi = at.min(0), at.max(0)
    keep = (n[:, 2] * side < -flat * np.linalg.norm(n, axis=1)) & (T[:, :, :2].max(1) > lo).all(1) & (T[:, :, :2].min(1) < hi).all(1) & (np.abs(T[:, :, 2]).min(1) < 0.012)
    T = T[keep]
    a, e, f = T[:, 0, :2], T[:, 1, :2] - T[:, 0, :2], T[:, 2, :2] - T[:, 0, :2]
    det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    d = at[:, None] - a[None]
    u = (d[..., 0] * f[:, 1] - d[..., 1] * f[:, 0]) / det
    v = (e[:, 0] * d[..., 1] - e[:, 1] * d[..., 0]) / det
    z = T[:, 0, 2] + u * (T[:, 1, 2] - T[:, 0, 2]) + v * (T[:, 2, 2] - T[:, 0, 2])
    z = np.where((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6), z * side, 9.0)
    z = z.min(1)
    ok = z < 0.012
    if not ok.all():
        z[~ok] = z[ok][nearest(at[~ok], at[ok])[0]]
    return z * side


class Parts(dict):
    """The parts of one piece of a view: what is put under one name becomes one mesh."""

    def put(self, k, *meshes):
        for m in meshes:
            self[k] = self[k].add(m) if k in self else merge([m])

    def bone(self, drawn, rooms, cut, deep, tol, inside=(), marrow='bc_red_marrow'):
        """The cut faces of the bones as they are drawn: the wall, the struts, and behind these the marrow. What the true
        section (cut) has more than the drawn layers is closed a hair behind them. inside: the other layers inside the bone."""
        own = 'wall', 'struts', 'spaces', *inside
        skirt = unary_union(cut).difference(_filled(unary_union([drawn[k] for k in own])))
        skirt = _area(skirt.difference(unary_union([g for k, g in drawn.items() if k not in own])))
        self.put('bc_compact_bone', prism(drawn['wall'], -deep, 0.0, bottom=False, outer=False), prism(skirt, 0.0, -0.00005, bottom=False, walls=False))
        self.put('bc_spongy_bone', prism(drawn['struts'], -deep, 0.0))
        self.put(marrow, prism(under(drawn['spaces'], rooms, Polygon(), tol), -deep, -0.75 * deep, bottom=False, walls=False))


SIDE = {'lig.interspinous': 0.0008, 'lig.supraspinous': 0.00275, 'lig.nuchal': 0.0007}       # half the breadth of the ligaments that lie in the median plane


def median_half(lv, rng, a, b):
    """The right half of two neighbouring vertebrae with their disc and ligaments, cut in the median plane."""
    M, plan = pair(a, b)
    frame = Frame(MEDIAN)
    out = Parts()
    add = out.put
    # the bones with their joint cartilage, and what their cut faces show
    layers, st = {}, lv['st'] * by_size(a)
    rooms, spaces = [], []
    cut = []
    for k in (a, b):
        B = Bone(k, [(a, b)], frame, lv)
        add('bc_compact_bone', B.solid)
        if len(B.cartilage.tri):
            add('bc_articular_cartilage', B.cartilage)
        cut.append(B.cut)
        g = M.body[k]
        if k == 's1':                                                 # (no source describes the veins inside the sacrum)
            (room, s), canal = M.sacrum.inside(B.deep, rng, lv['sp'], st), Polygon()
        else:
            room = largest(body_room(g, k).intersection(B.deep))
            canal = vein(g, k, rng)[1]
            s = body_struts(room, k, rng, lv['sp'] * by_size(k), st)
        rest = room.difference(canal)
        cells = marrow(rest, unary_union([s, canal.buffer(0.5 * st)]).difference(canal), Polygon(), st)[1]
        layers['vein_' + k] = canal.intersection(g)
        rooms.append(room)
        spaces.append(cells)
        g = M.arch[k]
        room, cells = small_face(g, k, lv, rng, B.deep)
        rooms.append(room)
        spaces.append(cells)
    veins = unary_union([layers['vein_' + k] for k in (a, b)])
    rooms = unary_union(rooms).difference(veins)
    spaces = unary_union(spaces)
    D = M.disc
    left = unary_union(M.sacrum.remains) if M.sacrum else Polygon()
    faces = {'vein': veins, 'left': left, 'wall': M.bones.difference(unary_union([rooms, veins, left])), 'spaces': spaces, 'struts': rooms.difference(spaces),
             'plates': unary_union(D.plates()), 'nucleus': D.nucleus()}
    rings = [unary_union([p, q]) for p, q in zip(D.rings(0, plan.n), D.rings(1, plan.n))]
    faces.update({'ring%d' % i: g for i, g in enumerate(rings)})
    faces['rest'] = M.disc_area.difference(M.bones)                   # (crumbs of the disc beside its layers)
    faces.update(M.lig)
    drawn = fitted(faces, min(lv['tol'], 0.3 * st))
    deep = 0.0008 * by_size(a)
    out.bone(drawn, rooms, cut, deep, lv['tol'] * 1.2, ('vein', 'left'))
    add('bc_basivertebral_vein', pillow(drawn['vein'], -deep, 0.0001, 0.00035 * by_size(a)))
    if M.sacrum:
        add('bc_sacral_disc_remains', pillow(drawn['left'], -deep, 0.0001, 0.0003))
    add('bc_cartilage_end_plate', prism(drawn['plates'], -deep, 0.0), end_plates(M, plan, lv, frame))
    add('bc_nucleus_pulposus', pillow(drawn['nucleus'], -deep, 0.0004, 0.0005))
    ring = shapely.get_coordinates(shapely.line_interpolate_point(D.nucleus().exterior, np.linspace(0, 1, 49)[:-1], normalized=True))
    lens = swept(ring, plan.half, 8)
    add('bc_nucleus_pulposus', lens)
    add('bc_anulus_fibrosus', Mesh(lens.pos, -lens.nrm, lens.tri[:, [0, 2, 1]]))          # the hollow of the anulus in which it lies
    add('bc_anulus_fibrosus', disc_skin(plan, frame, 1.2 * deep))
    for i in range(plan.n):
        m = prism(drawn['ring%d' % i], -deep, 0.0)
        m.pale[:] = (plan.n - i) % 2 == 0                             # (the outermost ring is not pale)
        add('bc_anulus_fibrosus', m)
    if not drawn['rest'].is_empty:
        add('bc_anulus_fibrosus', prism(drawn['rest'], -deep, 0.0))
    # the ligaments
    for k, (P, I) in ligament_solids(M, lv).items():
        far = (0.8 * deep, deep) if k != 'lig.ligamenta_flava' else (FLAVUM_BESIDE, FLAVUM_BESIDE + 0.0003)
        add(k, cut_solid(P, I, frame, far[0])[0], prism(drawn[k], -far[1], 0.0))
    for k, w in SIDE.items():
        if k in drawn and not drawn[k].is_empty:
            w = max(w, deep)
            r = min(0.45 * w, 0.0012)
            add(k, prism(drawn[k], -w + r, 0.0, bottom=False), pillow(drawn[k], w - r, w, r, frame=np.diag([1, 1, -1.0, 1]), bottom=False))
    r = 0.00042 * by_size(a)
    p = M.canal(a)
    add('bc_vertebral_canal', span([*p[0], 0], [*p[1], 0], r, [0, 1, 0], lv['tsides']))
    if M.sacrum:
        p, q = M.sacrum.canal(M.arch[b])
        d = (q - p) / np.linalg.norm(q - p)
        add('bc_sacral_canal', span([*p, 0], [*q, 0], r, [-d[1], d[0], 0], lv['tsides']))
    return out


def across(lv, rng, a, b):
    """The same two vertebrae cut across through the middle of the disc, seen from above: what lies below the cut."""
    M, plan = pair(a, b)
    frame = plan.frame
    out = Parts()
    add = out.put
    q = by_size(a)
    st, deep = lv['st'] * q, 0.0008 * q
    bones, cut, rooms, spaces, cart = [], [], [], [], []
    for k in (a, b):
        B = Bone(k, [(a, b)], frame, lv)
        if k == a:                                                    # (where the lip of the body above hangs down before the disc, the disc is shown)
            lip = plan.outline.buffer(0.001)
            B.cut = unary_union([g for g in polys_of(B.cut) if not lip.contains(g.centroid)])
            F = welded_faces(B.solid)
            own = pieces(F, F.max() + 1)
            for one in np.unique(own):
                if lip.contains(Point(B.solid.pos[B.solid.tri[own == one]].reshape(-1, 3).mean(0)[:2])):
                    B.solid.tri = B.solid.tri[own != one]
                    own = own[own != one]
        add('bc_compact_bone', B.solid)
        if len(B.cartilage.tri):
            add('bc_articular_cartilage', B.cartilage)
        cut.append(B.cut)
        xy, on, t = along_cut(*B.on)
        for g in polys_of(B.cut):
            if g.area < 1.5e-6:
                continue
            g = smooth_outline(g, 0.0003)
            if g.is_empty:
                continue
            g = largest(g)
            bones.append(g)
            room, cells = small_face(g, k, lv, rng, B.deep)
            rooms.append(room)
            spaces.append(cells)
            if on.any():
                cart.append(cut_ring(g, xy, on, t, 0.00003)[0])
    bones, rooms, spaces = unary_union(bones), unary_union(rooms), unary_union(spaces)
    faces = {'wall': bones.difference(rooms), 'spaces': spaces, 'struts': rooms.difference(spaces), 'cartilage': unary_union(cart),
             'nucleus': plan.core}
    faces.update({'ring%d' % i: g for i, g in enumerate(plan.rings())})
    solids = {**ligament_solids(M, lv), CAPSULES: capsules(M, lv)}
    for k, w in SIDE.items():
        if k in M.lig and not M.lig[k].is_empty:                      # those in the median plane: as broad as they are drawn
            m = pillow(M.lig[k].simplify(0.0002), 0.0, w, min(0.45 * w, 0.0012), steps=2, bottom=False)
            m = merge([m, m.transformed(np.diag([1, 1, -1.0, 1]))])
            solids[k] = welded(TO_BODY(m.pos), m.tri)
    hard = unary_union([bones, faces['cartilage'], plan.outline])
    parts = {}
    for k, (P, I) in solids.items():
        m, g = cut_solid(P, I, frame, 0.8 * deep)
        parts[k] = m
        if not g.is_empty:                                            # (it lies on what it is fastened to)
            g = _area(unary_union([g, unary_union([g, hard]).buffer(0.0003).buffer(-0.0003).difference(hard).intersection(g.buffer(0.0009))]))
        faces[k] = g
    drawn = fitted(faces, min(lv['tol'], 0.3 * st))
    out.bone(drawn, rooms, cut, deep, lv['tol'] * 1.2)
    if not drawn['cartilage'].is_empty:
        add('bc_articular_cartilage', prism(drawn['cartilage'], -deep, 0.0))
    add('bc_nucleus_pulposus', pillow(drawn['nucleus'], -deep, 0.0004, 0.0005))
    ring = shapely.get_coordinates(shapely.line_interpolate_point(plan.core.exterior, np.linspace(0, 1, 49)[:-1], normalized=True))
    lens = swept(ring, 0.42 * M.disc.height, 6)
    add('bc_nucleus_pulposus', lens)
    add('bc_anulus_fibrosus', Mesh(lens.pos, -lens.nrm, lens.tri[:, [0, 2, 1]]), disc_skin(plan, frame))
    for i in range(plan.n):
        m = prism(drawn['ring%d' % i], -deep, 0.0)
        m.pale[:] = (plan.n - i) % 2 == 0
        add('bc_anulus_fibrosus', m)
    add('bc_cartilage_end_plate', end_plates(M, plan, lv, frame))
    for k, m in parts.items():
        if len(m.tri):
            add(k, m)
        if not drawn[k].is_empty:
            add(k, prism(drawn[k], -deep, 0.0))
    # the vertebral canal in the midline: from the ligament behind the disc to what closes it behind
    line = LineString([(0, plan.y0 + 0.001), (0, plan.y0 - 0.06)])
    solid = unary_union([g for k, g in drawn.items() if not k.startswith(('ring', 'nucleus'))] + [plan.outline])
    y = sorted([g.bounds[1::2] for g in getattr(line.difference(solid), 'geoms', [line.difference(solid)]) if g.length > 0.003], key=lambda q: -q[1])[0]
    r = 0.00042 * q
    add('bc_vertebral_canal', span([0, y[1] - 0.0008, 0], [0, y[0] + 0.0008, 0], r, [1, 0, 0], lv['tsides']))
    return out


_PAIRS = {}


def pair(a, b):
    """The layers of the lengthwise cut of two neighbours and their disc seen from above (worked out once)."""
    if (a, b) not in _PAIRS:
        M = MedianCut(a, b)
        _PAIRS[a, b] = M, Plan(M)
    return _PAIRS[a, b]


def span(p, q, r, up, nsides):
    """A line with a short bar at both its ends, from p to q: how wide a space is."""
    p, q, up = (np.asarray(v, float) for v in (p, q, up))
    return merge([tube(np.linspace(p, q, 6), r, nsides)] + [tube(np.linspace(e - up * 5 * r, e + up * 5 * r, 4), r, nsides) for e in (p, q)])


LEAN = math.radians(30)                                               # how far the fibres of the anulus lean from the plane of the disc


def slanted(wide, lean, pitch, steps):
    """A strip (0 to wide, 0 to 1) under lines side by side, each running over by `lean` from the lower edge to the upper one, so
    many steps high. Returns the corners' place along the strip and up it, 1 where a corner lies on a line down to 0 in the
    middle between two, and the triangles."""
    P, T = [], []
    t = np.linspace(0, 1, steps)
    first = math.floor((min(0, -lean)) / pitch) - 1
    for j in range(first, math.ceil((wide + max(0, -lean)) / pitch) + 1):
        for half in (0, 1):
            for k in range(steps - 1):
                q = [(pitch * (j + (half + e) / 2) + lean * t[k + f], t[k + f], float(half == e)) for f, e in ((0, 0), (0, 1), (1, 1), (1, 0))]
                for edge, sign in ((0.0, 1), (wide, -1)):              # cut off at the strip's two ends
                    kept = []
                    for a, b in zip(q, q[1:] + q[:1]):
                        da, db = sign * (a[0] - edge), sign * (b[0] - edge)
                        if da >= 0:
                            kept.append(a)
                        if (da > 0 > db) or (da < 0 < db):
                            kept.append(tuple(np.asarray(a) + (np.asarray(b) - a) * da / (da - db)))
                    q = kept
                if len(q) > 2:
                    T += [(len(P), len(P) + m, len(P) + m + 1) for m in range(1, len(q) - 1)]
                    P += q
    P = np.array(P)
    return P[:, 0], P[:, 1], P[:, 2], np.array(T)


def peeled(lv, rng, a, b, times):
    """The front of the same disc, drawn so many times larger: the rings of the anulus cut away one after the other from the
    body's right to its left, so that each shows its fibres, which run slantwise, in every ring against those of the next. In
    a frame with x to the viewer's right, y up and the front of the disc toward the viewer."""
    M, plan = pair(a, b)
    n, m = plan.n, 97
    ang = np.radians(np.linspace(180, 0, m))                          # from the one side over the front to the other
    c = np.array(plan.core.centroid.coords[0])
    way = np.column_stack([np.cos(ang), np.sin(ang)])
    far = [shapely.length(shapely.intersection(shapely.linestrings(np.stack([np.tile(c, (m, 1)), c + way * 0.1], 1)), g)) for g in (plan.core, plan.outline)]
    # (the outline without the corners of its polygon)
    far = [np.convolve(np.pad(q, 6, mode='reflect', reflect_type='odd'), np.hanning(15)[1:-1] / 7, 'valid') for q in far]
    curve = lambda k: c + way * (far[0] * (1 - k) + far[1] * k)[:, None]
    # as high as the disc is at each place: between the bones, and no higher than the model's disc
    bones = [(plan.frame(P), I) for P, I in (surface(BONES, bone_id(k), 0.002) for k in (a, b))]
    disc = plan.frame(plan.disc[0]), plan.disc[1]
    soft = lambda q: np.convolve(np.pad(q, 6, mode='edge'), np.ones(13) / 13, 'valid')
    rim = curve(0.75)
    top = soft(np.minimum(heights(*bones[0], rim, 1), heights(*disc, rim, -1)))
    low = soft(np.maximum(heights(*bones[1], rim, -1), heights(*disc, rim, 1)))
    ends = np.radians(np.interp(np.arange(n), [0, n - 1], [0, 156]))    # where each ring ends: the inner ones reach farther

    def spot(k, q, t):
        """The place at the angle q, the share t of the disc's height, on the curve k; the rings bow outward a little."""
        x, y = (np.interp(-q, -ang, v) for v in curve(k).T)
        z0, z1 = np.interp(-q, -ang, low), np.interp(-q, -ang, top)
        bow = 4 * t * (1 - t) * 0.0006 * k
        return np.column_stack([x + np.cos(q) * bow, y + np.sin(q) * bow, z0 + t * (z1 - z0)])

    def grid(P, ny, nx, flip=False):
        j, i = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing='ij')
        p = (j * nx + i).ravel()
        T = np.vstack([np.column_stack([p, p + 1, p + nx + 1]), np.column_stack([p, p + nx + 1, p + nx])])
        return P, T[:, ::-1] if flip else T
    out = Mesh()

    def put(P, T, toward, pale):
        T = T[np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-13]
        N = vertex_normals(P, T)
        flip = (N * toward).sum(1).mean() < 0
        out.add(Mesh(P, -N if flip else N, T[:, ::-1] if flip else T, pale))
    step = {True: 7, False: 5}[lv['h'] < 0.003]
    for i in range(n):
        pale = (n - i) % 2 == 0
        k0, k1 = i / n, (i + 1) / n
        q = ang[ang >= ends[i] - 1e-9]
        q = np.append(q, ends[i]) if q[-1] > ends[i] + 1e-6 else q
        # above and below: the ring's own breadth
        for t, up in ((1.0, 1.0), (0.0, -1.0)):
            put(*grid(np.vstack([spot(k0, q, np.full(len(q), t)), spot(k1, q, np.full(len(q), t))]), 2, len(q)), np.array([0, 0, up]), pale)
        # where it was cut off, and on the side where all are whole
        h = np.linspace(0, 1, 7)
        for e in (q[0], q[-1]):
            put(*grid(np.vstack([spot(k0, np.full(7, e), h), spot(k1, np.full(7, e), h)]), 2, 7), np.array([math.sin(e), -math.cos(e), 0]) * (1 if e == q[-1] else -1), pale)
        if i == 0:                                                    # toward the nucleus
            P = np.vstack([spot(k0, q, np.full(len(q), t)) for t in h])
            put(*grid(P, 7, len(q)), np.tile(-np.column_stack([np.cos(q), np.sin(q), 0 * q]), (7, 1)), pale)
        # its outer side, where the next ring is gone: its fibres as lines side by side, leaning to the one side and in the next
        # ring to the other
        q0, q1 = (ends[i + 1] if i + 1 < n else ang[0]), ends[i]
        fine = np.linspace(q0, q1, 60)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(spot(k1, fine, np.zeros(60))[:, :2], axis=0), axis=1))])
        tall = float(np.interp(-(q0 + q1) / 2, -ang, top - low))
        w, t, line, T = slanted(s[-1], (1 if i % 2 else -1) * tall / math.tan(LEAN), 0.0005 / math.sin(LEAN), step)
        w = np.interp(w, s, fine)
        out.add(Mesh(spot(k1, w, t), np.column_stack([np.cos(w), np.sin(w), 0 * w]), T, pale, line).oriented())
    # the nucleus in the middle: its front half, up against the innermost ring and a hair higher than that
    g = Polygon(curve(0.0)).buffer(0.00015).intersection(box(-1, c[1], 1, 1))
    nuc = merge([pillow(g, 0.0, 0.5, 0.0002, bottom=False), pillow(g, 0.0, 0.5, 0.0002, frame=np.diag([1, 1, -1.0, 1]), bottom=False)])
    x, y, z = nuc.pos.T
    q = np.arctan2(np.maximum(y - c[1], 0), x - c[0])
    z0, z1 = np.interp(-q, -ang, low) - 0.0002, np.interp(-q, -ang, top) + 0.0002
    nuc.pos[:, 2] = np.where(z > 0.4, z1 - (0.5 - z), np.where(z < -0.4, z0 + (0.5 + z), (z0 + z1) / 2))
    place = np.diag([times] * 3 + [1.0]) @ np.array([[1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, -1.0, 0, 0], [0, 0, 0, 1.0]]) @ translate(0, -c[1], 0)
    turn = np.diag([-1.0, 1, -1.0, 1])                                # (the front of the disc toward the viewer)
    return {'bc_anulus_fibrosus': out.transformed(turn @ place), 'bc_nucleus_pulposus': nuc.transformed(turn @ place)}


GAP = 0.007                                                           # room between the pieces of a view
TIP = math.radians(38)                                                # how far the enlarged rings are tipped toward the viewer
_LAYOUTS = {}


def layout(a, b):
    """Where the pieces of a view stand: the lengthwise cut at the upper left, the cut across at the right of it, and under
    the two (beside the long sacrum: under the cut across) the disc's rings enlarged, tipped so that they show from above and
    in front. The view's middle is the origin.
    The same at every level of detail. Returns the placements (4 x 4) of the pieces 'half', 'across' and 'rings', and how
    many times larger than real the rings are."""
    if (a, b) in _LAYOUTS:
        return _LAYOUTS[a, b]
    M, plan = pair(a, b)
    P = [surface(BONES, bone_id(k), 0.002)[0] for k in (a, b)] + [q for q, _ in ligament_solids(M, dict(h=0.004)).values()]
    P = np.vstack(P + [at_body(shapely.get_coordinates(shapely.segmentize(M.lig[k], 0.001))) for k in SIDE if k in M.lig])
    boxes = []
    for f in (Frame(MEDIAN), plan.frame):
        q = f(P)
        q = q[q[:, 2] <= 0][:, :2]
        boxes.append((q.min(0), q.max(0)))
    (l0, l1), (r0, r1) = boxes
    wide = (l1 - l0)[0] + GAP + (r1 - r0)[0]
    times = max(1.5, round(2 * 0.62 * wide / plan.wide) / 2) if b != 's1' else 2.0
    rings = merge(list(peeled(dict(h=0.004), None, a, b, times).values())).transformed(rot_x(TIP))
    d0, d1 = rings.pos.min(0), rings.pos.max(0)
    row = max((l1 - l0)[1], (r1 - r0)[1])
    tall = row + GAP + (d1 - d0)[1]
    y, x = tall / 2 - row / 2, 0.0                                    # the middle of the upper row, and that of the rings
    y0 = y1 = y
    if b == 's1':                                                     # (beside the long sacrum the two others stand one above the other)
        tall = max((l1 - l0)[1], (r1 - r0)[1] + GAP + (d1 - d0)[1])
        y0, y1, x = 0.0, tall / 2 - (r1 - r0)[1] / 2, wide / 2 - (r1 - r0)[0] / 2
    _LAYOUTS[a, b] = {'half': translate(-wide / 2 - l0[0], y0 - (l0 + l1)[1] / 2, 0.0),
                      'across': translate(wide / 2 - r1[0], y1 - (r0 + r1)[1] / 2, 0.0),
                      'rings': translate(x - (d0 + d1)[0] / 2, -tall / 2 - d0[1], -d1[2]) @ rot_x(TIP)}, times
    return _LAYOUTS[a, b]


def spine_view(lv, rng, a, b, piece):
    """One piece of the view of two neighbouring vertebrae, where it stands."""
    place, times = layout(a, b)
    parts = {'half': median_half, 'across': across, 'rings': peeled}[piece](lv, rng, a, b, *([times] if piece == 'rings' else []))
    return {k: m.transformed(place[piece]) for k, m in parts.items()}


def disc_box(a, b):
    """Where the cut disc stands on the lengthwise cut of the view: its thin layers are framed on it."""
    x0, y0, x1, y1 = pair(a, b)[0].disc_area.bounds
    dx, dy, _ = layout(a, b)[0]['half'][:3, 3]
    return [round(float(v), 4) for v in (x0 + dx - 0.002, y0 + dy - 0.002, -0.002, x1 + dx + 0.002, y1 + dy + 0.002, 0.001)]
