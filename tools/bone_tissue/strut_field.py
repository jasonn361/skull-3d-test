# Spongy bone whose meshes follow the lines of load: long where the struts of a group run side by side, round where groups cross,
# wide where hardly any run (the calcaneus, the talus). A group is given by a few curves traced from published sections. Unlike in
# strut_groups.py the network is one piece: its meshes change over from one group into the next.
import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import Polygon
from shapely.ops import unary_union

from strut_groups import _even, _through
from thorax_cut import MM, ramp

CLOSE = 0.85                      # no two meshes lie nearer to each other than this share of their distance
FINE = 12                         # squares per least distance on the grid on which the meshes are worked out


class Grain:
    """How the struts of a bone run, and how close they stand. frame: whose first two axes span the plane in which the curves are
    drawn (that of a cut lengthwise; the struts run in it everywhere in the bone); groups: curves, points in mm; longest: how many
    times longer than wide the meshes are where all struts run one way; spaces: [(outline in mm, from and to so far beside the
    frame's plane in mm, how many times wider the meshes are there)]."""

    def __init__(self, frame, groups, longest=2.2, spaces=()):
        self.frame, self.longest = frame, longest
        curves = [_even(_through(np.array(c) * MM, np.linspace(0, 1, 40)), 0.5 * MM) for c in groups]
        self.tree = cKDTree(np.vstack([(c[1:] + c[:-1]) / 2 for c in curves]))
        d = np.vstack([np.diff(c, axis=0) for c in curves])
        turn = 2 * np.arctan2(d[:, 1], d[:, 0])                       # (a strut has no front and back end)
        self.turn = np.column_stack([np.cos(turn), np.sin(turn)])
        self.spaces = [(Polygon(np.array(c) * MM), a * MM, b * MM, wide) for c, (a, b), wide in spaces]

    def way(self, X):
        """At points of the body: the directions of the struts and how much longer than wide the meshes are."""
        q = self.frame(X)[:, :2]
        d, j = self.tree.query(q, 60)
        w = 1 / (d ** 2 + (1.5 * MM) ** 2) ** 1.5
        t = (w[:, :, None] * self.turn[j]).sum(1) / w.sum(1)[:, None]
        a = np.arctan2(t[:, 1], t[:, 0]) / 2
        return np.outer(np.cos(a), self.frame.R[0]) + np.outer(np.sin(a), self.frame.R[1]), 1 + (self.longest - 1) * np.hypot(*t.T)

    def loose(self, X):
        """And how much farther apart the struts stand there than elsewhere."""
        q, out = self.frame(X), np.ones(len(X))
        for g, a, b, wide in self.spaces:
            at = shapely.points(q[:, :2])
            deep = np.where(shapely.contains(g, at), shapely.distance(at, g.boundary), 0)
            deep = np.minimum(deep, np.minimum(q[:, 2] - a, b - q[:, 2]))
            out = np.maximum(out, 1 + (wide - 1) * ramp(deep, 0, 2.5 * MM))
        return out


def grained_holes(region, near, way, strut, rng):
    """The marrow's spaces in a region of a cut. near(points): how far from each other the meshes lie there; way(points): in which
    direction of the cut they are long, and how much longer than wide. Every mesh is what lies nearest to its seed, measured
    shorter along the struts than across them."""
    edge = shapely.get_coordinates(region.exterior)
    least, most = near(edge).min(), near(shapely.get_coordinates(shapely.segmentize(region, 2 * MM))).max()
    (x0, y0), (x1, y1) = np.reshape(region.bounds, (2, 2)) + [[-1.2 * most], [1.2 * most]]
    q = np.array([x0, y0]) + rng.uniform(size=(int(14 * (x1 - x0) * (y1 - y0) / least ** 2), 2)) * [x1 - x0, y1 - y0]
    q = q[shapely.contains_xy(region.buffer(most), q[:, 0], q[:, 1])]
    s, (d, r) = near(q), way(q)
    along, across = d / (s * np.sqrt(r))[:, None], np.column_stack([-d[:, 1], d[:, 0]]) * (np.sqrt(r) / s)[:, None]
    step, at, taken = (s * np.sqrt(r)).max(), {}, []
    for k, (x, y) in enumerate(q):
        i, j = int((x - x0) // step), int((y - y0) // step)
        others = [m for a in (-1, 0, 1) for b in (-1, 0, 1) for m in at.get((i + a, j + b), ())]
        if others:
            v = q[others] - (x, y)
            if ((v @ along[k]) ** 2 + (v @ across[k]) ** 2).min() < CLOSE ** 2:
                continue
        taken.append(k)
        at.setdefault((i, j), []).append(k)
    seeds, h = q[taken], least / FINE
    x, y = np.arange(x0, x1, h), np.arange(y0, y1, h)
    p = np.stack(np.meshgrid(x, y, indexing='ij'), 2).reshape(-1, 2)
    (d, r), j = way(p), cKDTree(seeds).query(p, min(16, len(seeds)))[1]
    v = seeds[j] - p[:, None]
    far = (v * d[:, None]).sum(2) ** 2 / r[:, None] + (v[:, :, 1] * d[:, None, 0] - v[:, :, 0] * d[:, None, 1]) ** 2 * r[:, None]
    own = j[np.arange(len(p)), far.argmin(1)].reshape(len(x), len(y))
    # the corners of the meshes: where three of them meet
    four = np.stack([own[:-1, :-1], own[1:, :-1], own[:-1, 1:], own[1:, 1:]], 2)
    corner, n = ndimage.label((np.diff(np.sort(four, 2), axis=2) > 0).sum(2) >= 2, np.ones((3, 3)))
    middle = np.array(ndimage.center_of_mass(corner > 0, corner, np.arange(1, n + 1)))
    i, k = np.nonzero(corner)
    pairs = np.unique(np.column_stack([np.repeat(corner[i, k] - 1, 4), four[i, k].ravel()]), axis=0)
    pairs = pairs[np.argsort(pairs[:, 1], kind='stable')]
    cells = []
    for c in np.split(pairs[:, 0], np.flatnonzero(np.diff(pairs[:, 1])) + 1):
        if len(c) > 2:
            m = middle[c] - middle[c].mean(0)
            cells.append(Polygon(np.array([x0, y0]) + (middle[c][np.argsort(np.arctan2(m[:, 1], m[:, 0]))] + 0.5) * h))
    holes = shapely.buffer(np.array(cells), -strut / 2, join_style='round', quad_segs=1)
    holes = shapely.get_parts(shapely.intersection(holes, region.buffer(-0.6 * strut)))
    holes = holes[shapely.area(holes) > 0]
    return unary_union(list(holes[shapely.area(holes) > (0.3 * near(shapely.get_coordinates(shapely.point_on_surface(holes)))) ** 2]))
