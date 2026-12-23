# Cut views of single flat and irregular bones, from the app's own models: the shoulder blade (models/upper_limb) and the hip bone
# (models/pelvis), with the labrum of their sockets (models/*_ligaments) and the joint cartilage in them (its border from
# models/*_joint_cartilages). Two cuts through the bone, of each of which one side is shown, and a slice of one of them, enlarged.
# What the models do not hold (the compact and the spongy bone inside, the periosteum) and how thick the cartilage is comes from
# published measurements where there are any: facts_research_15.json and _16.json, block "measures". Everything in metres.
import json
import os

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from cut_face import DEEP, _area
from femur_cut import read_part, section, smooth_outline
from geom import polys_of, translate
from joint_surface import dots
from rib_cut import SKIN, spongy
from spine_cut import GAP, ROOT, Frame, lined_in, surface
from thorax_cut import FINE, HAIR, MM, Laid, cut, faced, ramp, slab, sunk, thin, unit

FINER = 0.78              # the struts of the spongy bone, against those in the bigger bones of the chest: there is little room for them
FILES = {'upper_limb': 'upper_limb_full.glb', 'upper_limb_ligaments': 'ligaments_full.glb', 'upper_limb_joint_cartilages': 'cartilages_full.glb',
         'pelvis': 'pelvis_full.glb', 'lower_limb': 'lower_limb_full.glb', 'lower_limb_ligaments': 'ligaments_full.glb', 'lower_limb_joint_cartilages': 'cartilages_full.glb'}


def model(layer, name, h=0.0):
    """A part of one of the app's layers, a closed surface."""
    return surface(os.path.join(ROOT, 'models', layer, FILES[layer]), name, h)


def solid(part):
    """The surface of a part that is given by its (layer, name), or itself by its (points, triangles)."""
    return model(*part) if isinstance(part[0], str) else part


def marked(layer, mark, every=0.0):
    """The points of a bone that a landmark painted on it covers: the corners of its triangles, or points so far from each other."""
    with open(os.path.join(ROOT, 'models', layer, 'landmark_regions.json'), encoding='utf-8') as f:
        m = json.load(f)['marks'][mark]['full']
    P, I = read_part(os.path.join(ROOT, 'models', layer, FILES[layer]), mark.split('.')[0] + '_r')
    at, tri = -1, []
    for skip, many in zip(m['t'][::2], m['t'][1::2]):                 # (triangles in runs: how many are left out, how many follow the first)
        at += skip + 1
        tri += range(at, at + many + 1)
        at += many
    return dots(P, I[tri], every)[0] if every else P[np.unique(I[tri])]


class Sheet:
    """Joint cartilage on a bone: where it ends, from the app's own cartilage; thick(d, X): how thick it is at points X on the bone,
    so far inside its border; into: a part that it goes over into (a labrum): it reaches into it, so that no gap shows between."""

    def __init__(self, bone, own, thick, into=None):
        self.bone, self.thick, self.done = bone, thick, {}
        self.into = into and cKDTree(dots(*model(*into), 0.3 * MM)[0])
        (P, I), d = model(*bone), cKDTree(dots(*solid(own), 0.2 * MM)[0])
        q = dots(P, I[np.isfinite(d.query(P[I], distance_upper_bound=12 * MM)[0]).any(1)], 0.25 * MM)[0]
        on = d.query(q, distance_upper_bound=0.4 * MM)[0] < 0.3 * MM  # (its underside lies 0.15 mm over the bone)
        self.yes, self.no = cKDTree(q[on]), cKDTree(q[~on])

    def far(self, X):
        """How far inside its border points on the bone lie (below 0: outside of it)."""
        yes, no = (t.query(X)[0] for t in (self.yes, self.no))
        far = np.where(yes < no, no, -yes)
        return far if self.into is None else far + 1.2 * MM * ramp(-self.into.query(X)[0], -2.5 * MM, -1 * MM)

    def laid(self, h=FINE, astray=0.0, seam=0.8 * MM, only=None):
        """The sheet on the bone's surface, as fine as a level of detail draws that; only: (name, test of points): no more of it than
        the triangles that have a corner there."""
        key = h, astray, seam, only and only[0]
        if key not in self.done:
            P, I = model(*self.bone, h)
            P, I = thin(P, I, astray) if astray else (P, I)
            q = self.done[key] = Laid(P, I if only is None else I[only[1](P)[I].any(1)], self.far, lambda d: d, seam)
            on = np.unique(q.I)
            q.t[on] = np.maximum(self.thick(q.t[on], q.P[on]), 0.03 * MM + 0.3 * astray)
        return self.done[key]


class Cut:
    """A plane cut through a bone. frame: of the cut, the side with w <= 0 is shown; bone: (layer, part); soft: what lies on the bone
    there, {the part here: (layer, part)}, and sheets: its joint cartilage, {the part here: Sheet}; wall(breadth, q, G): how thick
    its compact bone is at points q of the outline, where the bone is so broad, G: the shapes on the cut; finer: the struts of its
    spongy bone against those in the chest; dense(X): how much closer they stand at points of the bone; least: no spongy bone
    where there is less room for it; grown: the soft parts that have grown together with the bone and its cartilage: no gap between."""

    def __init__(self, frame, bone, soft, sheets, wall, finer=FINER, dense=None, least=0.0, grown=()):
        self.frame, self.bone, self.soft, self.sheets, self.thick = frame, bone, soft, sheets, wall
        self.finer, self.dense, self.least, self.grown = finer, dense, least, grown

    def shapes(self):
        """The bone and what lies on it, as the cut meets them."""
        if not hasattr(self, '_shapes'):
            g = _area(cut(*model(*self.bone, FINE), self.frame)[1])
            G = {'bone': _area(unary_union([smooth_outline(q, 0.3 * MM) for q in polys_of(g) if q.area > 4 * MM * MM]))}
            on = {**{k: cut(*model(*part), self.frame)[1] for k, part in self.soft.items()}, **{k: q.laid().behind(self.frame)[1] for k, q in self.sheets.items()}}
            for k, g in on.items():
                G[k] = _area(g.buffer(0.05 * MM).difference(unary_union(list(G.values()))))
            for k in self.grown:
                near, rest = G[k].buffer(1.5 * MM), unary_union([g for q, g in G.items() if q != k])
                G[k] = _area(unary_union([G[k], rest]).intersection(near).buffer(0.7 * MM).buffer(-0.7 * MM).difference(rest).intersection(near))
            self._shapes = G
        return self._shapes

    def inside(self):
        """What the wall leaves free."""
        if not hasattr(self, '_inside'):
            G = self.shapes()
            room = _area(unary_union([lined_in(q, lambda o, p, q=q: self.thick(breadth(q, o, p), p, G)) for q in polys_of(G['bone'])]))
            self._inside = _area(room.intersection(room.buffer(-self.least / 2).buffer(1.02 * self.least / 2))) if self.least else room
        return self._inside

    def spongy(self, room, sp, st, rng):
        """The rooms in a part of the bone that are wide enough for spongy bone, and the marrow's spaces between its struts."""
        if self.dense is None:
            return spongy(room, sp, st, rng)
        rooms = [q for q in polys_of(room) if q.area > 4 * sp * sp]
        near = lambda q: sp * self.dense(self.frame.back(np.column_stack([q, 0 * q[:, 0]])))
        return unary_union(rooms), unary_union([_area(graded_holes(q, near, st, rng)) for q in rooms])

    def half(self, lv, rng):
        """The side of the cut that is shown, with the layers of the cut face."""
        P, I = thin(*model(*self.bone, lv['h']), lv['astray'])
        m, g = cut(P, I, self.frame)
        behind, true, soft = [('bc_compact_bone', m)], [g], []
        G = self.shapes()
        rooms, spaces = self.spongy(self.inside().intersection(section(self.frame(P), I, 2, -DEEP).buffer(-0.15 * MM)), self.finer * lv['sp'], self.finer * lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['bone'].difference(rooms)}
        on = {**{k: cut(*model(*part), self.frame, HAIR) for k, part in self.soft.items()}, **{k: q.laid(lv['h'], lv['astray'], lv['seam']).behind(self.frame) for k, q in self.sheets.items()}}
        for k, (m, g) in on.items():
            if k in self.sheets and self.sheets[k].into is not None:                    # (where it runs into another part, nothing of it shows through that one's face)
                m = sunk(m, unary_union([G[q] for q in self.soft]), Polygon(), 1.4 * DEEP)
            behind.append((k, m))
            soft.append((k, g))
            layers[k] = G[k]
        return faced(self.frame, lv, layers, {}, rooms, behind, true, soft)

    def slice(self, lv, rng, window, times):
        """What a window (a rectangle on the cut) holds of it, enlarged, with the membrane on the bone."""
        G = self.shapes()
        rooms, spaces = self.spongy(self.inside().intersection(window), 0.5 * lv['sp'], 0.33 * lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['bone'].difference(rooms), **{k: g for k, g in G.items() if k != 'bone'},
                  'bc_periosteum': _area(G['bone'].buffer(SKIN).difference(unary_union(list(G.values()))))}
        return slab({k: _area(g.intersection(window)) for k, g in layers.items()}, {}, rooms, window, lv, rng, times=times)

    def bounds(self):
        """How far what is shown reaches on the picture."""
        q = [cut(*model(*part), self.frame) for part in (self.bone, *self.soft.values())] + [q.laid().behind(self.frame) for q in self.sheets.values()]
        q = np.vstack([m.pos[:, :2] for m, _ in q if len(m.tri)])
        return np.array([q.min(0), q.max(0)])


def graded_holes(region, near, strut, rng):
    """Spaces of spongy bone that stand closer in some places than in others: near(points) tells how far from each other. As
    trabecular_holes makes them, from points that are strewn at that distance."""
    x0, y0, x1, y1 = region.bounds
    q = np.array([x0, y0]) + rng.uniform(size=(int(14 * (x1 - x0) * (y1 - y0) / near(shapely.get_coordinates(region.exterior)).min() ** 2), 2)) * [x1 - x0, y1 - y0]
    q = q[shapely.contains_xy(region.buffer(near(q).max()), q[:, 0], q[:, 1])]
    r = 0.85 * near(q)
    step, taken, at = r.max(), [], {}
    for k, (x, y) in enumerate(q):
        i, j = int((x - x0) // step), int((y - y0) // step)
        if all((q[m, 0] - x) ** 2 + (q[m, 1] - y) ** 2 > min(r[m], r[k]) ** 2 for a in (-1, 0, 1) for b in (-1, 0, 1) for m in at.get((i + a, j + b), ())):
            taken.append(k)
            at.setdefault((i, j), []).append(k)
    cells = shapely.voronoi_polygons(shapely.multipoints(q[taken]), extend_to=region.buffer(step))
    holes = shapely.buffer(np.array(cells.geoms), -strut / 2, join_style='round', quad_segs=1)
    holes = shapely.get_parts(shapely.intersection(holes, region.buffer(-0.6 * strut)))
    holes = holes[shapely.area(holes) > 0]
    return unary_union(list(holes[shapely.area(holes) > (0.3 * near(shapely.get_coordinates(shapely.point_on_surface(holes)))) ** 2]))


def breadth(g, out, q):
    """How broad a shape is at points of its outline, straight inward from it (out: the outward directions there)."""
    a, b = q - 0.05 * MM * out, q - 60 * MM * out
    rays = shapely.linestrings(np.stack([a, b], 1))
    first = shapely.intersection(rays, g)
    first = np.array([min(getattr(f, 'geoms', [f]), key=lambda s, p=p: np.hypot(*(np.array(s.coords[0]) - p))) if not f.is_empty else LineString([p, p]) for f, p in zip(first, a)], dtype=object)
    return shapely.length(first)


# ------------------------------------------------------------------ the shoulder blade
THIN, THICK = 1.25 * MM, 2.0 * MM        # its compact bone where the bone is thin, and in its thick parts: the spine, the borders, the neck (mean of the whole bone 2.0)
SOCKET = 1.0 * MM                        # and under the cartilage of the glenoid cavity
CARTILAGE = 1.65 * MM, 2.3 * MM          # that cartilage in the middle of the cavity, and toward its border,
EDGE = 3.5 * MM                          # over so much of which it runs out (approximate)
BELOW = 5 * MM                           # it is cut across so far below the middle of the glenoid cavity, just below its spine,
PLACE = 0.5                              # and lengthwise halfway between its inner border and the glenoid cavity
TIMES = 3                                # how many times larger than real the slices are


class View:
    """What a view shows, piece by piece: at the left a cut through the bone ('half'), at its right one across it ('across') and under
    that one a slice ('joint'): what a window on one of the two cuts holds, so many times larger than real."""
    PIECES = 'half', 'across', 'joint'

    def __init__(self, half, across, sliced, window, times):
        self.cuts, self.sliced, self.window, self.times = {'half': half, 'across': across}, sliced, window, times

    def layout(self):
        """Where the pieces stand: the same at every level of detail."""
        if not hasattr(self, '_layout'):
            a, b, w = self.cuts['half'].bounds(), self.cuts['across'].bounds(), np.reshape(self.window.bounds, (2, 2)) * self.times
            gap = 1.4 * GAP
            wide = (a[1] - a[0])[0], max((b[1] - b[0])[0], (w[1] - w[0])[0])
            tall = (b[1] - b[0])[1] + gap + (w[1] - w[0])[1]
            left = -(sum(wide) + gap) / 2
            x = left + wide[0] + gap + wide[1] / 2
            self._layout = dict(half=translate(left - a[0, 0], -a[:, 1].mean(), 0.0), across=translate(x - b[:, 0].mean(), tall / 2 - b[1, 1], 0.0),
                                joint=translate(x - w[:, 0].mean(), -tall / 2 - w[0, 1], 0.0))
        return self._layout

    def piece(self, lv, rng, name):
        """One piece, where it stands."""
        parts = self.cuts[self.sliced].slice(lv, rng, self.window, self.times) if name == 'joint' else self.cuts[name].half(lv, rng)
        return {k: m.transformed(self.layout()[name]) for k, m in parts.items()}


def scapula():
    """Lengthwise, across and the glenoid cavity with its rim and the neck."""
    bone, own, on = ('upper_limb', 'scapula_r'), ('upper_limb_joint_cartilages', 'cart.glenoid_cavity_r'), {'lig.glenoid_labrum': ('upper_limb_ligaments', 'lig.glenoid_labrum_r')}
    P = model(*bone)[0]
    cavity = model(*own)[0].mean(0)
    spine = marked('upper_limb', 'scapula.spine')
    root = spine[spine[:, 0].argmax()]                                # (where the spine begins at the inner border)
    out = unit((cavity - root)[None])[0]                              # along the blade, from the inner border to the glenoid cavity
    front = unit(np.cross(P[P[:, 1].argmin()] - root, out)[None])[0]  # (the blade's plane also runs through the lower angle)
    front *= np.sign(front[2])
    up = np.cross(out, front)

    def wall(broad, q, G):
        t = THIN + (THICK - THIN) * ramp(broad, 4 * MM, 9 * MM)
        return np.where(shapely.distance(shapely.points(q), G['bc_articular_cartilage']) < 0.15 * MM, SOCKET, t)
    a, b = CARTILAGE
    sheet = {'bc_articular_cartilage': Sheet(bone, own, lambda d, X: (b + (a - b) * ramp(d, 4 * MM, 11 * MM)) * np.sqrt(1 - (1 - np.clip(d / EDGE, 0, 1)) ** 2))}
    across = Cut(Frame([out, front, up], cavity - BELOW * up), bone, on, sheet, wall)
    half = Cut(Frame([-front, up, -out], root + PLACE * np.linalg.norm(cavity - root) * out), bone, on, sheet, wall)
    g = across.shapes()
    near = g['bone'].intersection(box(-14 * MM, -1, 1, 1)).bounds
    return View(half, across, 'across', box(-25 * MM, near[1] - 2 * MM, unary_union(list(g.values())).bounds[2] + 1 * MM, near[3] + 2 * MM), TIMES)


# ------------------------------------------------------------------ the hip bone
WALL = 1.4 * MM                          # its compact bone (mean of the whole bone 1.41),
WALLS = {'iliac_fossa': 1.1 * MM, 'ischial_tuberosity': 1.1 * MM, 'auricular_surface': 0.9 * MM, 'acetabular_fossa': 1.0 * MM,      # thin here,
         'iliac_crest': 2.0 * MM, 'greater_sciatic_notch': 2.0 * MM, 'acetabular_margin': 2.0 * MM}    # thick there,
OUTSIDE = 2.0 * MM                       # and on the outer side of its wing, where the gluteal muscles lie
SOCKET_ROOF = 1.0 * MM                   # under the joint cartilage
LUNATE = 1.2 * MM, 2.2 * MM              # the cartilage of its socket at the inner edge and at the outer one
BEHIND = 4 * MM, 10 * MM                 # it is cut upright so far behind the middle of the socket, and so far at the height of its wing's
WING = 108 * MM                          # thinnest place, which lies so far over the socket,
OVER = 6 * MM                            # and across so far over it (where the floor of the socket is thinnest)
ROOM = 1.3 * MM                          # no spongy bone where less room is left for it (approximate)
DENSE = 0.75, 1.1                        # its struts stand closest over the socket (how much closer: approximate)


class Shell:
    """How thick a bone's compact layer is all over it: as its painted places say, blended from one to the next."""

    def __init__(self, layer, bone, plain, places, other=()):
        """places: {landmark: thickness}; other: [(test of a triangle's middle and outward direction, thickness)], asked first."""
        P, I = read_part(os.path.join(ROOT, 'models', layer, FILES[layer]), bone)
        q, own = dots(P, I, 0.8 * MM)
        n = unit(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]))[own]
        t = np.full(len(q), plain)
        for test, thick in other:
            t[test(q, n)] = thick
        for mark, thick in places.items():
            t[cKDTree(marked(layer, f'{bone[:-2]}.{mark}', 0.8 * MM)).query(q, distance_upper_bound=1.2 * MM)[0] < 1.2 * MM] = thick
        self.q, self.n, self.t, self.tree = q, n, t, cKDTree(q)

    def __call__(self, X, normal, blend=5 * MM):
        """The thickness on a cut (normal: across it) at points X of the bone's outline. A wall that is cut aslant looks thicker."""
        out, first = [], self.tree.query(X)[1]
        for x, k, near in zip(X, first, self.tree.query_ball_point(X, blend)):
            near = [m for m in near if self.n[m] @ self.n[k] > 0.4] or [k]            # (not those of the bone's other side)
            w = 1.02 * blend - np.linalg.norm(self.q[near] - x, axis=1)
            n = unit((w @ self.n[near])[None])[0]
            out.append(w @ self.t[near] / w.sum() / max(0.5, np.sqrt(1 - min(1, (n @ normal) ** 2))))
        return np.array(out)


def hip_bone():
    """Upright through the socket, across it, and the outer edge of the socket's roof with the labrum."""
    bone, own = ('pelvis', 'hip_bone_r'), ('lower_limb_joint_cartilages', 'cart.acetabulum_r')
    on = {k: ('lower_limb_ligaments', k + '_r') for k in ('lig.acetabular_labrum', 'lig.transverse_acetabular')}
    q = dots(*model(*own), 0.5 * MM)[0]
    middle = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0][:3]                # (of the sphere that fits the socket best)
    rim = marked('pelvis', 'hip_bone.acetabular_margin', 0.8 * MM)
    axis = np.linalg.svd(rim - rim.mean(0), full_matrices=False)[2][2]
    axis *= np.sign(axis @ (marked('pelvis', 'hip_bone.acetabular_fossa').mean(0) - middle))                      # into the socket
    roof = cKDTree(q[q[:, 1] > middle[1] + 12 * MM])
    shell = Shell('pelvis', 'hip_bone_r', WALL, WALLS, [(lambda X, n: (X[:, 1] > middle[1] + 28 * MM) & (n @ unit(np.array([[-1, 0, -0.3]]))[0] > 0), OUTSIDE)])

    def lunate(d, X):
        turn = np.degrees(np.arccos(np.clip(unit(X - middle) @ axis, -1, 1)))
        return (LUNATE[0] + (LUNATE[1] - LUNATE[0]) * ramp(turn, 40, 82)) * np.sqrt(1 - (1 - np.clip(d / (1.5 * MM), 0, 1)) ** 2)
    sheet = {'bc_articular_cartilage': Sheet(bone, own, lunate, on['lig.acetabular_labrum'])}

    def made(frame):
        def wall(broad, q, G):
            t = shell(frame.back(np.column_stack([q, 0 * q[:, 0]])), frame.R[2])
            return np.where(shapely.distance(shapely.points(q), G['bc_articular_cartilage']) < 0.15 * MM, SOCKET_ROOF, t)
        return Cut(frame, bone, on, sheet, wall, 1.0, lambda X: DENSE[0] + (DENSE[1] - DENSE[0]) * ramp(roof.query(X)[0], 8 * MM, 45 * MM), ROOM, ['lig.acetabular_labrum'])
    up = unit(np.array([[0, WING, BEHIND[0] - BEHIND[1]]]))[0]
    half = made(Frame([[1, 0, 0], up, np.cross([1, 0, 0], up)], middle - [0, 0, BEHIND[0]]))
    edge = half.shapes()['lig.acetabular_labrum'].bounds
    return View(half, made(Frame([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], middle + [0, OVER, 0])), 'half', box(edge[0] - 3 * MM, edge[1] - 1 * MM, edge[0] + 25 * MM, edge[1] + 27 * MM), TIMES)


_VIEWS = {}


def view(name):
    """The view of a region, worked out once."""
    if name not in _VIEWS:
        _VIEWS[name] = MADE[name][0]()
    return _VIEWS[name]


# how the view of each region is made, and how many times larger than real its slice is
MADE = {'cut_scapula': (scapula, TIMES), 'cut_hip_bone': (hip_bone, TIMES)}
