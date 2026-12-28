# Cut views of the skull, from the app's own bones (models/skull_full.glb): every bone a part of its own, under its name in the app
# (without the side). The app's bones are solid bodies: the spaces of their spongy bone and the sinuses come from the micro-CT scan of
# a real skull (Thomas Kirchner 2022, doi 10.5281/zenodo.6108435, CC BY 4.0), which skull_scan.py lays on them and reads once
# (skull_scan.npz). The outlines on a cut and all that lies behind it are the app's; the room of a sinus stays so far inside of its bone
# that a thin wall is left, and opens where the app's bone or, if that has no opening there, the scan has it. Everything in metres where
# nothing else is said.
import functools
import json
import os

import numpy as np
import shapely
import shapely.ops
from scipy import ndimage as ni
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon, box
from shapely.ops import polygonize, unary_union

from bone_cut import MADE, View
from cut_face import _area
from femur_cut import clip_back, vertex_normals
from geom import Mesh, merge, polys_of, prism, scale, translate
from spine_cut import GAP, ROOT, Frame, surface, welded
from thorax_cut import FINE, HAIR, MM, SLICE, Saw, faced, halved, slab, thin, unit
from tooth_cut import iso

SKULL = os.path.join(ROOT, 'models', 'skull_full.glb')
SCAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skull_scan.npz')
LEAST = 0.4                                       # mm: so thick is the wall between a room and the outside of its bone at least,
MOUTH = 1.2                                       # mm: and so far it reaches out of the bone where it opens,
LINING = 0.35 * MM                                # the mucous membrane that lines a sinus (approximate),
WALL = 0.45 * MM                                  # and the bone between the spaces of the spongy bone and the outside
SUTURE = 0.12 * MM                                # so far two bones stay apart on a cut face
TIMES = 3


def bone_ids(starts):
    """The names of the app's skull bones that begin so."""
    with open(os.path.join(ROOT, 'models', 'manifest.json'), encoding='utf-8') as f:
        return [p['id'] for p in json.load(f)['parts'] if p['id'].startswith(tuple(starts))]


# ------------------------------------------------------------------ rooms
class Room:
    """A hollow room in a bone. part: what its wall is here; bone: the app's bone that it lies in; seeds: places in it; opens: the boxes
    (two corners) in which it opens to the outside, through the app's own opening if there is one; shut: those that it does not reach
    into, though it does in the scanned skull, whose bone has another shape there; all in mm of the body; lining: how thick the layer
    is that lines it."""

    def __init__(self, part, bone, seeds, opens=(), shut=(), lining=LINING):
        self.part, self.bone, self.lining, self.seeds, self.opens, self.shut = part, bone, lining, np.array(seeds, float), [np.array(b, float) for b in opens], [np.array(b, float) for b in shut]

    @functools.lru_cache(None)
    def field(self, what=''):
        """How far inside of it (or, what: '_bone', of its bone) the points of a grid lie, the grid's corner and its step."""
        name = next(k for k, r in ROOMS.items() if r is self)
        return scan()[name + what] / 50 * MM, scan()[name + '_corner'] * MM, 0.3 * MM

    def at(self, X, what=''):
        """How far inside of the room (or of its bone) points of the body lie (below 0: outside of it)."""
        F, lo, step = self.field(what)
        return ni.map_coordinates(F, ((X - lo) / step).T, order=1, cval=F.min())

    @functools.lru_cache(None)
    def wall(self, inset, astray=0.0):
        """Its wall, or the side of its lining that is so far inside: a surface that faces into the room, open where the room opens."""
        F, lo, step = self.field()
        P, I = welded(*iso(inset - F, lo, np.full(3, step)))
        if self.opens:
            P, I = kept(P, I, self.at(P, '_bone') + 0.1 * MM)
        P, I = thin(P, I, astray) if astray else (P, I)
        return P, I[:, ::-1]

    def section(self, frame, inset=0.0):
        """The room, or what its lining leaves of it, on a cut."""
        F, lo, step = self.field()
        P, I = welded(*iso(inset - F, lo, np.full(3, step)))
        g = outline(frame(P), I).buffer(-0.12 * MM, quad_segs=2).buffer(0.12 * MM, quad_segs=2).simplify(0.05 * MM)
        return _area(unary_union([q for q in polys_of(g) if q.area > 0.5 * MM * MM]))      # (no crumbs)


def closed(P, I):
    """A surface with a lid on each of its openings (the app's frontal and sphenoid bones are open where the sinuses open): its points,
    its triangles, and those of the lids alone."""
    e = np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])
    e = e[~np.isin(e @ [len(P), 1], e @ [1, len(P)])]                 # (the sides that no neighbour has the other way round)
    own = np.unique(connected_components(coo_matrix((np.ones(len(e)), e.T), [len(P)] * 2), False)[1][e[:, 0]], return_inverse=True)[1]
    hub = np.array([P[e[own == k]].mean((0, 1)) for k in range(own.max(initial=-1) + 1)]).reshape(-1, 3)
    lids = np.column_stack([e[:, 1], e[:, 0], len(P) + own])
    return np.vstack([P, hub]), np.vstack([I, lids]), lids


def kept(P, I, s):
    """The part of a surface where a value given at its points is over 0, cut along the line where it is 0."""
    _, _, tri, _, at = clip_back(np.column_stack([P[:, :2], -s]), np.ones((len(P), 3)), I, P)
    return welded(at, tri.reshape(-1, 3))


@functools.lru_cache(None)
def scan():
    with np.load(SCAN) as f:
        return {k: f[k] for k in f}


# ------------------------------------------------------------------ shapes on a cut
def outline(Q, I):
    """A surface's section at the height 0 of its points Q, laid flat: what its sides there run round. Also of a surface that runs
    through itself or has a gap somewhere else."""
    s = Q[:, 2] + 1e-9
    I = I[(s[I] > 0).any(1) & ~(s[I] > 0).all(1)]
    if not len(I):
        return Polygon()
    up = s[I] > 0
    lone = np.where(up.sum(1) == 1, up.argmax(1), (~up).argmax(1))
    a, b, c = I[np.arange(len(I))[:, None], (lone[:, None] + [0, 1, 2]) % 3].T
    p, q = (np.round((Q[a] + (Q[o] - Q[a]) * (s[a] / (s[a] - s[o]))[:, None])[:, :2], 8) for o in (b, c))
    p, q = np.where((s[a] > 0)[:, None], q, p), np.where((s[a] > 0)[:, None], p, q)
    faces = np.array(list(polygonize(unary_union(shapely.linestrings(np.stack([p, q], 1))))), dtype=object)
    faces = faces[shapely.area(faces) > (0.03 * MM) ** 2]
    if not len(faces):
        return Polygon()
    x = shapely.get_coordinates(shapely.point_on_surface(faces))[:, None]
    A, B = p - x, q - x
    round_ = np.arctan2(A[..., 0] * B[..., 1] - A[..., 1] * B[..., 0], (A * B).sum(2)).sum(1) / (2 * np.pi)
    return unary_union(faces[np.abs(round_) > 0.5])


def regions(F, corner, step):
    """Where a field at the points of a flat grid is over 0: polygons (marching squares)."""
    F = np.pad(F, 1, constant_values=-1.0).astype(float) + 1e-9
    on, n = F > 0, F.shape[1]
    i, j = np.nonzero(on[:-1] != on[1:])                              # the grid's sides on which it is 0: each has a number
    first, along = 2 * (i * n + j), np.column_stack([i + F[i, j] / (F[i, j] - F[i + 1, j]), j])
    i, j = np.nonzero(on[:, :-1] != on[:, 1:])
    number, point = np.concatenate([first, 2 * (i * n + j) + 1]), np.vstack([along, np.column_stack([i, j + F[i, j] / (F[i, j] - F[i, j + 1])])])
    order = np.argsort(number)
    number, point = number[order], point[order]
    kind = on[:-1, :-1] + 2 * on[1:, :-1] + 4 * on[1:, 1:] + 8 * on[:-1, 1:]
    i, j = np.nonzero((kind > 0) & (kind < 15))
    kind, at, full = kind[i, j], i * n + j, F[i, j] + F[i + 1, j] + F[i, j + 1] + F[i + 1, j + 1] > 0
    side = np.stack([2 * at, 2 * (at + n) + 1, 2 * (at + 1), 2 * at + 1], 1)
    ways = {1: ((3, 0),), 2: ((0, 1),), 3: ((3, 1),), 4: ((1, 2),), 6: ((0, 2),), 7: ((3, 2),), 8: ((2, 3),), 9: ((2, 0),), 11: ((2, 1),), 12: ((1, 3),), 13: ((1, 0),), 14: ((0, 3),)}
    ends = [side[kind == k][:, list(w)] for k, ws in ways.items() for w in ws]
    for k, joined, apart in ((5, ((3, 2), (1, 0)), ((3, 0), (1, 2))), (10, ((0, 3), (2, 1)), ((0, 1), (2, 3)))):
        ends += [side[(kind == k) & (full == (ws is joined))][:, list(w)] for ws in (joined, apart) for w in ws]
    lines = (point[np.searchsorted(number, np.vstack(ends))] - 1) * step + corner
    faces = np.array(list(polygonize(shapely.linestrings(lines))), dtype=object)
    x = (shapely.get_coordinates(shapely.point_on_surface(faces)) - corner) / step + 1
    return faces[ni.map_coordinates(F, x.T, order=1) > 0]


# ------------------------------------------------------------------ a cut
class Cut:
    """A cut through the skull, with what bone_cut.View asks of it. name: under which the scan's file holds its face; frame: of the cut,
    or the saw; window: what of it the scan is read for (mm in the frame); bones: {the part here: the app's bones}, the first wins where
    two of them overlap; rooms: the names of those that it meets or shows; slit: whether it crosses the slit in the vault of the scanned
    skull; flat: the bone whose layers the slice shows, and three places on its outline (mm in the frame): where its outer and its inner
    side meet above, where the outer one ends below and where the inner one does; far: the bones that lie far behind it, drawn with less
    detail."""

    def __init__(self, name, frame, window, bones, rooms=(), slit=False, flat=None, far=()):
        self.name, self.frame, self.window, self.bones, self.rooms, self.slit, self.flat, self.far = name, frame, window, bones, rooms, slit, flat, far

    def back(self, q, deep=0.0):
        """Points of the cut face, or so far behind it, on the body."""
        f, q = self.frame, np.asarray(q, float)
        high = f.run.ev(q[..., 0], q[..., 1]) if isinstance(f, Saw) else np.zeros(q.shape[:-1])
        return (f.frame if isinstance(f, Saw) else f).back(np.concatenate([q, (high - deep)[..., None]], -1))

    def surface(self, k, h=FINE, astray=0.0):
        """One of the app's bones; open where a room in it opens."""
        key = k, h, astray, self.rooms
        if key not in _OPENED:
            P, I = surface(SKULL, k, h)
            P, I = thin(P, I, astray) if astray else (P, I)
            for r in (ROOMS[n] for n in self.rooms):
                if r.bone == k and r.opens:
                    P, I = without(P, I, r)
            _OPENED[key] = P, I
        return _OPENED[key]

    @functools.lru_cache(None)
    def met(self, h=FINE, astray=0.0):
        """The outlines of the bones on the cut, as the app has them, less the rooms in them; and the rooms on it, whole and within their
        lining."""
        rooms = {n: (ROOMS[n].section(self.frame), ROOMS[n].section(self.frame, ROOMS[n].lining)) for n in self.rooms}
        whole, bones = {}, {}
        for k, ids in self.bones.items():
            g = [outline(self.frame(P), I) for P, I, _ in (closed(*(thin(*surface(SKULL, i, h), astray) if astray else surface(SKULL, i, h))) for i in ids)]
            whole[k] = _area(unary_union([Polygon(q.exterior, [r for r in q.interiors if Polygon(r).area > 3 * MM * MM]) for q in polys_of(unary_union(g)) if q.area > 0.3 * MM * MM]))
            own = unary_union([g for n, (g, _) in rooms.items() if ROOMS[n].bone in ids])
            bones[k] = _area(whole[k].difference(own))
        for n, (g, core) in rooms.items():
            rooms[n] = g, core, next((whole[k] for k, ids in self.bones.items() if ROOMS[n].bone in ids), Polygon())
        return {k: g for k, g in bones.items() if not g.is_empty}, rooms

    @functools.lru_cache(None)
    def shapes(self):
        """The bones on the cut, a hair apart from each other, and the lining of the rooms."""
        bones, rooms = self.met()
        out, taken = {}, Polygon()
        for k, g in bones.items():
            out[k] = _area(g.difference(taken.buffer(SUTURE)))
            taken = taken.union(g)
        lining = {}
        for n, (g, core, bone) in rooms.items():
            if ROOMS[n].lining:
                ring = g.difference(core).intersection(bone).intersection(taken.buffer(ROOMS[n].lining + 0.05 * MM)).difference(taken)      # (none where the room opens)
                lining[ROOMS[n].part] = _area(unary_union([lining.get(ROOMS[n].part, Polygon()), ring]))
        lining = {k: _area(unary_union([q for q in polys_of(g.buffer(-0.1 * MM).buffer(0.1 * MM)) if q.area > 0.5 * MM * MM])) for k, g in lining.items()}     # (no crumbs)
        return out, {k: g for k, g in lining.items() if not g.is_empty}

    def spaces(self, blur, least):
        """The spaces in the spongy bone on the cut face, as fine as a level of detail draws them: how far they are blurred (in steps of
        the scan's picture) and how large the smallest is (mm2)."""
        shape = tuple(scan()[self.name + '_size'])
        m = np.unpackbits(scan()[self.name], count=shape[0] * shape[1]).reshape(shape)
        g = regions(ni.gaussian_filter(m.astype(np.float32), blur) - 0.46, np.array(self.window[:2]) + 0.5 * 0.12, 0.12)
        area, rim = shapely.area(g), shapely.length(g)
        x0, y0, x1, y1 = shapely.bounds(g).T
        line = ((rim > 7 * np.sqrt(area)) & (area < 0.19 * rim)) | ((x1 - x0) ** 2 + (y1 - y0) ** 2 > 12 * area)      # (long and thin: a suture of the scanned skull, which are not the app's)
        return shapely.transform(g[(area > least) & ~line], lambda q: q * MM)

    def layers(self, lv, blur, least, window=None):
        """The layers of the cut face: {'wall', 'struts', 'spaces', the linings}, and what the walls of the bones leave free."""
        bones, lining = self.shapes()
        rooms = unary_union([g for g, *_ in self.met()[1].values()]).buffer(WALL)
        air, inner = self.spaces(blur, least), []
        for k, g in bones.items():
            if k not in THIN:
                inner.append(_area(g.buffer(-WALL).difference(rooms)))
        inner = _area(unary_union(inner) if window is None else unary_union(inner).intersection(window))
        air = air[shapely.area(shapely.intersection(air, rooms)) < 0.2 * shapely.area(air)]     # (else: the room itself, as it is in the scanned skull)
        tree = shapely.STRtree(air)
        air = [q for g in polys_of(inner) for q in polys_of(unary_union(shapely.intersection(air[tree.query(g, 'intersects')], g)))]
        air = unary_union([q for q in air if q.area > least * MM * MM and not q.buffer(-0.07 * MM).is_empty])
        zone = _area(air.buffer(0.9 * MM, quad_segs=3).buffer(-0.9 * MM, quad_segs=3).intersection(inner))
        whole = unary_union(list(bones.values()))
        return {'spaces': _area(air), 'struts': _area(zone.difference(air)), 'wall': _area(whole.difference(zone)), **lining}, zone

    def half(self, lv, rng):
        """The side of the cut that is shown, with the layers of the cut face."""
        layers, rooms = self.layers(lv, lv['blur'], lv['least'])
        behind = []
        for k, ids in self.bones.items():
            for i in ids:
                P, I = self.surface(i, *((0.0, 3 * lv['astray']) if k in self.far else (lv['h'], lv['astray'])))
                behind.append((k, behind_(P, I, self.frame)))
        for r in (ROOMS[n] for n in self.rooms):
            behind.append((r.part, behind_(*r.wall(r.lining, lv['astray']), self.frame)))
        true = self.met(lv['h'], lv['astray'])[0]
        bones, lining = self.shapes()
        return faced(self.frame, lv, layers, {}, rooms, [(k, m) for k, m in behind if len(m.tri)], {k: true.get(k, Polygon()) for k in bones}, (), apart=bones)

    def slice(self, lv, rng, window, times):
        """What a window (a rectangle on the cut) holds of it, enlarged. One bone shows its layers there (self.flat), a flat one: the outer
        table, the diploe and the inner table; the others are whole."""
        layers, zone = self.layers(lv, 0.5, 0.3 * lv['least'], window)
        bones, _ = self.shapes()
        name, (outer, inner, low) = self.flat[0], self.tables()
        own, corner, step = bones[name], np.array(window.bounds[:2]) - MM, 0.1 * MM
        X = np.stack(np.meshgrid(*(np.arange(c, e + MM, step) for c, e in zip(corner, window.bounds[2:])), indexing='ij'), -1)
        far = [shapely.distance(shapely.points(X), g) for g in (outer, inner, low)]
        side = lambda i: unary_union(regions(np.minimum(far[i - 1], far[i - 2]) - far[i], corner, step))
        zone = zone.intersection(own)
        wall = own.difference(zone)
        out = {'spaces': layers['spaces'].intersection(own), 'struts': layers['struts'].intersection(own), 'bc_outer_table': wall.intersection(side(0)), 'bc_inner_table': wall.intersection(side(1)), 'wall': wall,
               **{k: g for k, g in layers.items() if k not in ('wall', 'struts', 'spaces')}, **{k: g for k, g in bones.items() if k != name}}
        out = {k: _area(g.intersection(window)) for k, g in out.items()}
        parts = {{'bc_spongy_bone': 'bc_diploe'}.get(k, k): m for k, m in slab({k: g for k, g in out.items() if not g.is_empty}, {}, zone, window, lv, rng, (), times).items()}
        for n in self.rooms:
            if ROOMS[n].part in parts:
                parts[ROOMS[n].part] = merge([parts[ROOMS[n].part], self.far_wall(n, window, lv).transformed(scale(times))])
        return parts

    def far_wall(self, n, window, lv):
        """What is seen of a room through the slice: its wall behind the cut, as it is but nearly flat, in a shallow tray on the back of the
        slice."""
        m = behind_(*ROOMS[n].wall(ROOMS[n].lining, lv['astray']), self.frame)
        g = _area(self.met()[1][n][0].buffer(-0.3 * ROOMS[n].lining).intersection(window))
        T, N = m.pos[m.tri], m.nrm[m.tri]
        on = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] > 0) & shapely.intersects(shapely.polygons(T[:, :, :2]), g)
        out = [prism(g, 0.045 * T[on][:, :, 2].min() - SLICE, -SLICE, top=False)]
        for t, nrm, q in zip(T[on], N[on], shapely.intersection(shapely.polygons(T[on][:, :, :2]), g)):
            for p in polys_of(q):
                f = prism(p, 0.0, 0.0, bottom=False, walls=False)
                w = np.linalg.solve(np.column_stack([t[:, :2] / MM, np.ones(3)]).T, np.column_stack([f.pos[:, :2] / MM, np.ones(len(f.pos))]).T).T
                out.append(Mesh(w @ t * [1, 1, 0.04] - [0, 0, SLICE + HAIR], unit(w @ nrm), f.tri))
        return merge(out)

    def tables(self):
        """The outline of the bone whose layers the slice shows, in three lines: its outer side, its inner side, and what lies between them
        below (with the walls of the cells there)."""
        name, first, *ends = self.flat
        ring = max(polys_of(unary_union([outline(self.frame(P), I) for P, I, _ in (closed(*surface(SKULL, i, FINE)) for i in self.bones[name])])), key=lambda g: g.area).exterior
        a, b, c = (ring.project(shapely.Point(np.array(q) * MM)) for q in (first, *ends))
        if (b - a) % ring.length > (c - a) % ring.length:
            ring = ring.reverse()
            a, b, c = (ring.length - q for q in (a, b, c))
        part = lambda p, q: shapely.ops.substring(ring, p, q) if p < q else unary_union([shapely.ops.substring(ring, p, ring.length), shapely.ops.substring(ring, 0, q)])
        cells = [g.boundary for n, (g, *_) in self.met()[1].items() if ROOMS[n].part == 'ethmoid_bone.ethmoidal_cells']
        return part(a, b), part(c, a), unary_union([part(b, c), *cells])

    def bounds(self):
        """How far what is shown reaches on the picture."""
        q = np.vstack([m.pos[np.unique(m.tri), :2] for m in (behind_(*surface(SKULL, i), self.frame) for ids in self.bones.values() for i in ids) if len(m.tri)])
        return np.array([q.min(0), q.max(0)])


_OPENED = {}


def behind_(P, I, frame):
    """What of a surface lies behind a cut (a hair behind it, so that none of its edges shows on the face), laid flat."""
    Q = frame(P)
    if not len(I) or Q[:, 2].min() >= -HAIR:
        return Mesh()
    pos, nrm, tri, _ = clip_back(Q + [0, 0, HAIR], vertex_normals(Q, I), I)
    return Mesh(pos - [0, 0, HAIR], nrm, tri.reshape(-1, 3))


def without(P, I, room):
    """A bone's surface without what of it lies within the lining of a room, at the places where that opens."""
    here = lambda X: np.any([((X / MM > a - 1) & (X / MM < b + 1)).all(1) for a, b in room.opens], 0)
    m = halved(Mesh(P, vertex_normals(P, I), I), lambda a, b: (np.linalg.norm(a - b, axis=1) > 0.5 * MM) & here((a + b) / 2) & (room.at((a + b) / 2) > -0.8 * MM))
    return kept(m.pos, m.tri, np.where(here(m.pos), room.lining + HAIR - room.at(m.pos), MM))


# ------------------------------------------------------------------ where the skull is cut
# lengthwise, beside the midline, right half: the saw leaves the sagittal suture, the septum of the nose and the upper teeth whole and goes
# through the frontal and the sphenoidal sinus: (forward, up, to the left), mm of the body
BESIDE = [(60, 1700, -5.5), (20, 1706, -5.5), (-20, 1705, -5.5), (-55, 1695, -7), (-74, 1680, -8.2), (-86, 1668, -7.4), (-60, 1672, -7.5), (-103, 1640, -5.5), (-95, 1600, -5.5), (-60, 1570, -5.5),
          (-35, 1555, -5.5), (88, 1660, -5.5), (90, 1640, -5.5), (88, 1625, -5.5), (84, 1615, -5.5), (80, 1622, -5.5), (82, 1608, -5.4), (60, 1650, -5.5), (0, 1650, -5.5), (-50, 1640, -5.8), (30, 1625, -5.5),
          # the opening of the front cell and the root of the nose
          (76, 1602, -5.4), (72, 1604, -5.0), (79, 1598, -4.2), (90, 1592, -2.6), (96, 1580, -2.2), (86, 1590, -2.4),
          # the holes of the cribriform plate, and under it between the septum and the conchae
          (68, 1596, -3.1), (62, 1596, -3.1), (56, 1595.5, -3.1), (50, 1595, -3.1), (45, 1596, -3.1), (40, 1596.5, -3.1), (60, 1604, -3.0), (48, 1606, -3.0), (70, 1590, -1.8), (66, 1587, -1.65),
          (61, 1584.5, -1.45), (60, 1588, -1.65), (56, 1590, -1.75), (48, 1589.5, -1.8), (42, 1589.5, -2.1), (54, 1582, -1.8), (44, 1586, -1.9), (45, 1570, -2.6), (52, 1569, -2.8), (75, 1570, -2.3), (78, 1563, -2.9), (30, 1560, -2.3), (60, 1562, -2.2),
          # the opening of the sphenoidal sinus, and under it beside the wing of the vomer
          (33, 1600, -3.0), (27, 1598, -4.4), (32, 1588, -5.0), (20, 1600, -4.8), (12, 1598, -4.5), (28, 1573, -5.8), (22, 1570, -5.2), (34, 1577, -4.8), (38, 1578, -3.9), (8, 1580, -4.2), (-5, 1562, -4.2), (15, 1575, -4.6), (15, 1550, -3.5),
          # the palate and between the first incisors
          (50, 1548, -2.3), (62, 1549, -2.3), (70, 1549, -1.9), (76, 1549, -1.0), (80, 1551, -0.1), (80, 1540, -0.1), (86, 1547, -0.1), (86, 1535, 0), (88, 1526, 0), (91, 1531, 0.05), (94, 1540, 0),
          (94, 1553, -0.3), (94, 1526, 0), (80, 1530, 0), (92, 1562, -1.2)]
OVER_THE_EYES = 1618                              # across, through both frontal sinuses, at this height

ROOMS = {
    'frontal_r': Room('frontal_bone.frontal_sinus', 'frontal_bone', [(-9, 1617, 80), (-5.5, 1618, 80), (-9, 1610, 73), (-13, 1618, 80)], [((-12, 1596, 64), (-8.6, 1604, 69.5))]),
    'frontal_l': Room('frontal_bone.frontal_sinus', 'frontal_bone', [(8, 1617, 81), (5, 1616, 81), (12, 1614, 77)], [((6, 1596, 66.5), (10.5, 1604.5, 72))]),
    'cell_front_r': Room('ethmoid_bone.ethmoidal_cells', 'frontal_bone', [(-5.5, 1603, 73.5), (-3.5, 1605, 74), (-9, 1600, 72)], [((-9, 1600.4, 73.8), (-3.2, 1604.1, 78.1))], [((-14, 1590, 60), (0, 1601, 74.4))]),
    'sphenoidal_r': Room('sphenoid_bone.sphenoidal_sinus', 'sphenoid_bone', [(-7, 1592, 30), (-6, 1590, 33), (-10, 1590, 28)], [((-5.4, 1595.8, 30.5), (-0.2, 1603.5, 34))], [((-5.8, 1594, 33.6), (1, 1608, 45))]),
}
# places outside of them: in the braincase, the orbits, the nose, the throat, and in the rooms that no view names
OUTSIDE = [(0, 1640, 50), (0, 1625, 60), (-9, 1604, 62), (-9, 1597, 63), (-30, 1598, 65), (30, 1598, 65), (-39, 1600, 92), (39, 1600, 92), (-2, 1594, 71), (3, 1594, 71), (-10, 1592, 62), (10, 1592, 62), (-4, 1575, 40), (4, 1575, 40), (-3, 1585, 45), (3, 1585, 45),
           (0, 1600, 12), (-20, 1596, 20), (20, 1596, 20), (-24, 1590, 44), (24, 1590, 44), (0, 1610, 25), (-10, 1590, 46), (10, 1590, 46), (6, 1592, 33), (5, 1590, 36), (-4, 1603.5, 42)]

PAIRED = 'parietal_bone', 'temporal_bone', 'nasal_bone', 'maxilla', 'palatine_bone', 'lacrimal_bone', 'inferior_nasal_concha', 'zygomatic_bone'
SINGLE = 'frontal_bone', 'occipital_bone', 'sphenoid_bone', 'ethmoid_bone', 'vomer'
THIN = 'ethmoid_bone', 'vomer', 'lacrimal_bone', 'inferior_nasal_concha', 'nasal_bone', 'teeth_upper'     # (no spongy bone in them)
ORDER = 'nasal_bone', 'frontal_bone', 'temporal_bone', 'parietal_bone', 'occipital_bone', 'sphenoid_bone', 'palatine_bone', 'ethmoid_bone', 'maxilla', 'vomer', 'lacrimal_bone', 'inferior_nasal_concha', 'zygomatic_bone'


def bones(sides):
    """The skull's bones without the lower jaw, and its teeth: {the part here: the app's bones}."""
    out = {k: [k] if k in SINGLE else [f'{k}_{s}' for s in sides] for k in ORDER}
    return {**out, 'teeth_upper': [i for i in bone_ids(['tooth_1', 'tooth_2']) if i[6] in {'r': '1', 'l': '2'}[sides[0]] or len(sides) > 1]}


@functools.lru_cache(None)
def beside():
    at = np.array(BESIDE, float) * MM
    return Saw(Frame([[0, 0, -1], [0, 1, 0], [1, 0, 0]]), np.column_stack([-at[:, 0], at[:, 1], at[:, 2]]), 1e-3, lit=0.0)


class SkullView(View):
    """Lengthwise at the left, under it the enlarged slice, across at the right."""

    def layout(self):
        if not hasattr(self, '_layout'):
            a, b, w = self.cuts['half'].bounds(), self.cuts['across'].bounds(), np.reshape(self.window.bounds, (2, 2)) * self.times
            gap = 1.4 * GAP
            left, right = max((a[1] - a[0])[0], (w[1] - w[0])[0]), (b[1] - b[0])[0]
            tall = (a[1] - a[0])[1] + gap + (w[1] - w[0])[1]
            x = -(left + gap + right) / 2
            self._layout = dict(half=translate(x + left / 2 - a[:, 0].mean(), tall / 2 - a[1, 1], 0.0), across=translate(x + left + gap - b[0, 0], -b[:, 1].mean(), 0.0),
                                joint=translate(x + left / 2 - w[:, 0].mean(), -tall / 2 - w[0, 1], 0.0))
        return self._layout


@functools.lru_cache(None)
def skull_cuts():
    return {'skull_half': Cut('skull_half', beside(), (-106, 1534, 106, 1708), bones('r'), ('frontal_r', 'cell_front_r', 'sphenoidal_r'), slit=True, flat=('frontal_bone', (-20, 1697), (-81.2, 1604.2), (-69.3, 1602.8))),
            'skull_across': Cut('skull_across', Frame([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], [0, OVER_THE_EYES * MM, 0]), (-76, -106, 76, 92), bones('rl'), ('frontal_r', 'frontal_l'),
                                far=('nasal_bone', 'maxilla', 'palatine_bone', 'lacrimal_bone', 'vomer', 'inferior_nasal_concha', 'zygomatic_bone', 'teeth_upper'))}


def skull():
    """Lengthwise beside the midline, across over the eyes, and the frontal sinus in the first cut."""
    cuts = skull_cuts()
    return SkullView(cuts['skull_half'], cuts['skull_across'], 'half', box(-93 * MM, 1604 * MM, -65 * MM, 1634 * MM), TIMES)


class Scanned:
    """What skull_scan.py reads for a view: near: how far points of the body (mm) are from its cuts; cuts; boxes: [(two corners, the rooms in it)]."""

    def __init__(self, near, cuts, boxes):
        self.near, self.cuts, self.boxes = near, cuts, boxes


def near_skull(X):
    f = beside()
    return np.minimum(np.abs(f(X * MM)[:, 2]) / MM, np.abs(X[:, 1] - OVER_THE_EYES))


SCANNED = {'skull': Scanned(near_skull, skull_cuts, [(((-42, 1594, 52), (42, 1640, 92)), ('frontal_r', 'frontal_l', 'cell_front_r')), (((-27, 1573, 6), (6, 1610, 46)), ('sphenoidal_r',))])}
VIEWS = {'cut_skull': (skull, TIMES)}
MADE.update(VIEWS)
