# Cut views of the ribs, one for each of the twelve, from the app's own models of the right ones (models/thorax: the rib and, down
# to the tenth, its costal cartilage; models/thorax_joint_cartilages: where the joints with the spine lie). Pieces of a view:
#   lengthwise, along the rib's own curve and through the middle of its height: the lower half with its cartilage, seen from
#   above, its front up;
#   two slices, enlarged: the joint between the rib and its cartilage, from the same cut, and the shaft cut across, seen from the
#   front with the lung's side to the right, and in the costal groove (of the ribs on which the app shows one) the vessels and the
#   nerve that run there.
# What the models do not hold (the layers inside, periosteum and perichondrium, the vessels) is drawn from published measurements
# where there are any: facts_research_14.json, block "measures". Everything in metres.
import json
import os

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree
from shapely.affinity import scale as s_scale, translate as s_translate
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import split, unary_union

from cut_face import DEEP, _area
from femur_cut import read_part, section, smooth_outline, trabecular_holes
from geom import Mesh, polys_of, prism, scale, translate
from joint_surface import dots, sheet, sides
from spine_cut import GAP, ROOT, Frame, Parts, largest, lined_in, surface
from thorax_cut import CARTILAGE, CHEST, FINE, HAIR, MM, SLICE, TIMES, Laid, Saw, cut, faced, painted, ramp, slab, spread, thin, unit

JOINTS = os.path.join(ROOT, 'models', 'thorax_joint_cartilages', 'cartilages_full.glb')
SEATS = {'head': 'cart.heads_of_ribs_r', 'tubercle': 'cart.tubercles_of_ribs_r'}                    # the joint cartilage of a rib's head and tubercle (the last two have none there)
RIBS = range(1, 13)
WITH_CARTILAGE = 10        # the ribs down to this one have a costal cartilage
GROOVED = range(3, 10)     # the ribs with a costal groove as a landmark in the app

WALL_IN, WALL_OUT = 1.4 * MM, 0.9 * MM                # compact bone in the middle of a rib: toward the lung, and on the outside
WALL_END = 0.6 * MM        # toward both ends it gets thinner (how much: approximate)
PLATE = 0.5 * MM           # thin plate under the rib's cartilage and under joint cartilage (approximate)
ACROSS = 1.14 * MM, 1.38 * MM, 0.99 * MM, 1.08 * MM   # compact bone of a shaft cut across: top, toward the lung, bottom, outside
CUP = 0.16                 # the rib's front end is hollowed by this share of its breadth (approximate)
SHEET = 0.7 * MM           # joint cartilage on head and tubercle (approximate)
SKIN = 0.35 * MM           # periosteum and perichondrium, thicker than they are
MARK = 0.15 * MM           # the costal groove is marked by a layer so thick on the bone's membrane
BESIDE = 0.4 * MM          # room between vein, artery and nerve
ARTERY = {3: 1.1, 4: 1.4, 5: 1.5, 6: 1.6, 7: 1.8, 8: 2.2, 9: 2.2}                                  # mm across, in the space under the rib (ninth: as the eighth)
VEIN, NERVE = 1.2, 0.85    # vein and nerve, as shares of the artery's breadth (approximate)
PLACE = 0.40               # where a shaft with a groove is cut across: this share of its length from the head (in front of the angle, where vessels and nerve lie in the groove); the others in the middle
LONG, WIDE = 9 * MM, 4 * MM                           # the enlarged joint: so far along the rib on either side of it, and so far beyond it to the sides
ROOM = 7 * MM              # between the pieces of a view
SHALLOW = {1: 0.25 * MM}   # how deep the marrow's spaces lie under the cut along a rib, if not DEEP: the model of the first one is only 0.9 mm thick at one place


def middle(P, I, step=3 * MM):
    """The middle line of a long bent part from one end to the other: points about a step apart, the centres of its sections."""
    e = np.unique(np.sort(np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), axis=1), axis=0)
    G = coo_matrix((np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1), e.T), shape=(len(P),) * 2).tocsr()
    far = lambda i: dijkstra(G, False, i)
    d = far(int(np.argmax(far(0))))
    n = max(int(d.max() / step), 12)
    ring = np.minimum((d / d.max() * n).astype(int), n - 1)
    c = np.array([P[ring == i].mean(0) for i in range(n) if (ring == i).any()])[4:-4]                     # (the corners' mean; at the ends, which run off at a slant, it lies beside the middle)
    for _ in range(4):
        c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        c = np.array([_centre(P, I, c, i) for i in range(len(c))])
    c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    ends = []
    for i in (0, -1):                                                 # (straight on to where the part ends)
        d = _along(c, i % len(c), 3) * (1 if i else -1)
        near = P[np.linalg.norm(P - c[i], axis=1) < 30 * MM]
        ends.append(c[i] + d * max(((near - c[i]) @ d).max(), 0.5 * MM))
    return np.vstack([ends[0], c, ends[1]])


def _along(c, i, reach=2):
    """The direction of a middle line at its point i."""
    return unit((c[min(i + reach, len(c) - 1)] - c[max(i - reach, 0)])[None])[0]


def _centre(P, I, c, i):
    """The centre of the section across a part at the point i of its middle line."""
    d = _along(c, i)
    x = unit(np.cross(d, [0, 1.0, 0])[None])[0]
    f = Frame([x, np.cross(d, x), d], c[i])
    g = section(f(P), I, 2, 0.0)
    if g is None:
        return c[i]
    g = min(polys_of(g), key=lambda q: q.distance(Point(0, 0)))
    return f.back([[*g.centroid.coords[0], 0.0]])[0]


_RIBS = {}


def rib(n):
    if n not in _RIBS:
        _RIBS[n] = Rib(n)
    return _RIBS[n]


class Rib:
    """A right rib: its frame (x to the body's right, y to the front, z up, square to the plane that its curve lies in best), its
    middle line, and the cut along it."""

    def __init__(self, n):
        self.n, self.bone = n, 'rib_%d_r' % n
        self.soft = CARTILAGE % n if n <= WITH_CARTILAGE else None
        self.names = {'rib': self.bone, **({'cartilage': self.soft + '_r'} if self.soft else {})}
        self.raw = {k: surface(CHEST, name) for k, name in self.names.items()}
        c = middle(*self.raw['rib'])
        c = c if abs(c[0, 0]) < abs(c[-1, 0]) else c[::-1]            # (from the head: it lies nearest to the midline)
        self.mid = {'rib': c}
        if self.soft:
            k = middle(*self.raw['cartilage'])
            self.mid['cartilage'] = k if np.linalg.norm(k[0] - c[-1]) < np.linalg.norm(k[-1] - c[-1]) else k[::-1]
        line = np.vstack(list(self.mid.values()))
        o = line.mean(0)
        up = np.linalg.svd(line - o)[2][2]
        up *= np.sign(up[1])
        y = unit((np.array([0, 0, 1.0]) - up * up[2])[None])[0]
        self.frame = Frame([np.cross(y, up), y, up], o)
        self.saw = Saw(self.frame, self._heights(), 0.1, lit=0.0)     # (it climbs with the cartilage: with less than even light the look's light step would run across it)

    def _heights(self):
        """Points that the cut along the rib passes through: the middle of its height, at places along it and beside them."""
        at = []
        for k, c in self.mid.items():
            (P, I), q = self.raw[k], self.frame(c)
            P = self.frame(P)
            for i in range(1, len(q) - 1):
                d = _along(q * [1, 1, 0], i)
                a = np.array([d[1], -d[0], 0])
                g = section((P - q[i] * [1, 1, 0]) @ np.array([a, [0, 0, 1.0], d]).T, I, 2, 0.0)
                if g is None:
                    continue
                g = min(polys_of(g), key=lambda h: h.distance(Point(0, q[i, 2])))
                lo, _, hi, _ = g.bounds
                mid = lambda x: sum(g.intersection(LineString([(x, -1), (x, 1)])).bounds[1::2]) / 2
                x = np.clip(0, lo + 0.5 * MM, hi - 0.5 * MM)
                at.append((*(q[i] + x * a)[:2], mid(x)))
                lies = ramp((hi - lo) / (g.bounds[3] - g.bounds[1]), 0.9, 1.5)                                      # (the first ribs are broad and lie flat: there it keeps to the middle between the two faces from side to side)
                for u in ((lo + hi) / 2 - 0.4 * (hi - lo), (lo + hi) / 2 + 0.4 * (hi - lo)):
                    at.append((*(q[i] + u * a)[:2], mid(x) + lies * (mid(u) - mid(x))))
        return np.array(at)

    def closed(self, lv):
        """The rib and its cartilage as closed surfaces, as fine as this level of detail draws them."""
        return {k: thin(*surface(CHEST, name, lv['h']), lv['astray']) for k, name in self.names.items()}

    def shapes(self):
        """The rib and its cartilage on the cut along the rib, laid flat. The rib's front end is hollowed like a cup, and the end of
        the cartilage that sits in it is round (the models meet in a plane)."""
        if not hasattr(self, '_shapes'):
            g = {k: largest(cut(*surface(CHEST, name, FINE), self.saw)[1]) for k, name in self.names.items()}
            if self.soft:
                both = largest(smooth_outline(unary_union(list(g.values())).buffer(0.8 * MM).buffer(-0.8 * MM), 0.3 * MM))
                meet = shapely.get_coordinates(g['rib'].buffer(0.5 * MM).intersection(g['cartilage'].buffer(0.5 * MM)))
                x = np.linalg.svd(meet - meet.mean(0), full_matrices=False)[2][0]
                a, b = meet[np.argmin(meet @ x)], meet[np.argmax(meet @ x)]
                n = np.array([-x[1], x[0]])
                n *= np.sign((shapely.get_coordinates(g['rib'].centroid)[0] - a) @ n)
                s, wide = np.linspace(-0.25, 1.25, 61)[:, None], np.linalg.norm(b - a)
                line = a + s * (b - a) + CUP * wide * 4 * np.maximum(s * (1 - s), 0) * n
                halves = split(both, LineString(line)).geoms
                g = {k: largest(unary_union([q for q in halves if q.intersection(g[k]).area > 0.5 * q.area])) for k in g}
                self.joint = Frame([[*x, 0], [*n, 0], np.cross([*x, 0], [*n, 0])], [*((a + b) / 2), 0]), wide                       # (its middle, the direction along it and that into the rib)
            else:
                g = {k: largest(smooth_outline(q, 0.3 * MM)) for k, q in g.items()}
            self._shapes = g
        return self._shapes

    def seats(self):
        """Where the rib meets the spine: for the joint cartilage of its head (and of its tubercle) how far inside its border points
        on the rib lie (below 0: outside of it)."""
        if not hasattr(self, '_seats'):
            P, I = self.raw['rib']
            q = dots(P, I[np.linalg.norm(P[I].mean(1) - self.mid['rib'][0], axis=1) < 70 * MM], 0.25 * MM)[0]
            self._seats = {}
            for k, part in SEATS.items():
                on = spread(*read_part(JOINTS, part)).query(q, distance_upper_bound=0.3 * MM)[0] < 0.25 * MM                       # (that cartilage lies right on the bone)
                if on.any():
                    self._seats[k] = lambda X, yes=cKDTree(q[on]), no=cKDTree(q[~on]): np.where(yes.query(X)[0] < no.query(X)[0], no.query(X)[0], -yes.query(X)[0])
        return self._seats

    def looks(self, most=45):
        """From which side the view shows what is left of those joint cartilages under the lengthwise cut, {part: the direction toward
        the eye}: from straight behind (from below the rib) turned toward where they face, as far as the enlarged pieces do not
        stand in the way."""
        P, I = self.raw['rib']
        out, c, back = {}, P[I].mean(1), np.array([0, 0, -1.0])
        N = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]) @ self.frame.R.T
        at = self.frame(c) + self.layout()['half'][:3, 3]
        under = self.saw(c)[:, 2] < 0
        for k, far in self.seats().items():
            on = under & (far(c) > 0)
            d = unit(N[on].sum(0)[None])[0]
            side = unit((d - (d @ back) * back)[None])[0]
            for turn in np.radians([*np.arange(min(most, np.degrees(np.arccos(d @ back))), 0, -5), 0]):
                eye = np.cos(turn) * back + np.sin(turn) * side
                past = at[on][:, :2] + TIMES * SLICE * np.tan(turn) * side[:2]     # (where the lines to the eye come out behind the enlarged pieces)
                if not MultiPoint(np.vstack([at[on][:, :2], past])).convex_hull.buffer(1 * MM).intersects(self.beside):
                    break
            out[CARTILAGES[k]] = np.round(eye, 3).tolist()
        return out

    def wall(self):
        """How thick the compact bone is along the outline of the lengthwise cut (see lined_in)."""
        p = shapely.get_coordinates(LineString(self.saw(self.mid['rib'])[:, :2]).segmentize(1 * MM))
        d, f = np.gradient(p, axis=0), np.linspace(0, 1, len(p))
        tree, end = cKDTree(p), self.shapes().get('cartilage')

        def thick(o, q):
            i = tree.query(q)[1]
            inner = d[i, 0] * (q - p[i])[:, 1] - d[i, 1] * (q - p[i])[:, 0] > 0                                # (left of the way from the head to the front: toward the lung)
            t = WALL_END + (np.where(inner, WALL_IN, WALL_OUT) - WALL_END) * ramp(f[i], 0.10, 0.35) * ramp(1 - f[i], 0.03, 0.30)
            return t if end is None else np.where(shapely.distance(shapely.points(q), end) < 0.1 * MM, PLATE, t)
        return thick

    def half(self, lv, rng):
        """The rib and its cartilage cut lengthwise: the lower half, with the layers of its cut face."""
        X, G, saw = self.closed(lv), self.shapes(), self.saw
        m, g = cut(*X['rib'], saw)
        behind, true, soft = [('bc_compact_bone', m)], [g], []
        deep = SHALLOW.get(self.n, DEEP)
        bone = section(saw(X['rib'][0]), X['rib'][1], 2, -deep).buffer(-0.15 * MM)
        rooms, spaces = spongy(lined_in(G['rib'], self.wall()).intersection(bone), lv['sp'], lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['rib'].difference(rooms)}
        if self.soft:
            m, g = cut(*X['cartilage'], saw, HAIR)
            behind.append((self.soft, m))
            soft.append((self.soft, g))
            layers[self.soft] = G['cartilage']
        solid = unary_union(list(layers.values()))
        for k, far in self.seats().items():
            m, g = Laid(*X['rib'], far, lambda d: sheet(d, SHEET, 0.03 * MM + 0.3 * lv['astray']), lv['seam']).behind(saw)
            behind.append((CARTILAGES[k], m))
            layers[CARTILAGES[k]] = _area(g.difference(solid))
        return faced(saw, lv, layers, {}, rooms, behind, true, soft, deep=deep)

    def joint_piece(self, lv, rng):
        """The joint between the rib and its cartilage from the lengthwise cut, enlarged, with the membrane that runs from the bone on
        to the cartilage."""
        G = self.shapes()
        window = self.window()
        cart = _area(G['cartilage'].buffer(SKIN).difference(unary_union(list(G.values()))))
        peri = _area(G['rib'].buffer(SKIN).difference(unary_union([*G.values(), cart])))
        sp, st = 0.5 * lv['sp'], 0.33 * lv['st']
        rooms, spaces = spongy(lined_in(G['rib'], self.wall()).intersection(window), sp, st, rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['rib'].difference(rooms), self.soft: G['cartilage'], 'bc_periosteum': peri, 'bc_perichondrium': cart}
        return slab({k: _area(g.intersection(window)) for k, g in layers.items()}, {}, rooms, window, lv, rng)

    def window(self):
        """What of the lengthwise cut the enlarged joint shows: a rectangle that runs with the rib there."""
        self.shapes()
        f, wide = self.joint
        x = wide / 2 + WIDE
        return Polygon(f.back([[-x, -LONG, 0], [x, -LONG, 0], [x, LONG, 0], [-x, LONG, 0]])[:, :2])

    # ---- the shaft cut across
    def across(self):
        """The shaft cut across: its frame (seen from the front: x to the midline, y up), its outline there and, on a rib with one, the
        costal groove as a line on that outline from above down."""
        if not hasattr(self, '_across'):
            c = self.mid['rib']
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
            at = (PLACE if self.n in GROOVED else 0.5) * s[-1]
            i = int(np.argmin(np.abs(s - at)))
            d = _along(c, i, 3)
            x = unit(np.cross([0, 1.0, 0], d)[None])[0]
            f = Frame([x, np.cross(d, x), d], c[i])
            P, I = surface(CHEST, self.bone, FINE)
            g = min(polys_of(cut(P, I, f)[1]), key=lambda q: q.distance(Point(0, 0)))
            g = largest(smooth_outline(g, 0.3 * MM))
            groove = None
            if self.n in GROOVED:
                q = shapely.get_coordinates(LineString(shapely.get_coordinates(g.exterior)).segmentize(0.1 * MM))[:-1]
                on = painted(f'{self.bone}.costal_groove', self.bone)(f.back(np.column_stack([q, 0 * q[:, 0]]))) > 0
                k = int(np.argmin(on))                                # (start outside of it)
                q, on = np.roll(q, -k, axis=0), np.roll(on, -k)
                k = np.flatnonzero(on)
                run = q[k[0]:k[-1] + 1]
                groove = LineString(run if run[0, 1] > run[-1, 1] else run[::-1])
            self._across = f, g, groove
        return self._across

    def supply(self):
        """Vein, artery and nerve in the costal groove of the shaft cut across, from above down: [(part, shape)]. Where the groove is
        too short for all three, the nerve lies below it, as it does in life."""
        f, g, groove = self.across()
        if groove is None:
            return []
        a = ARTERY[self.n] * MM
        rows = (('vein.intercostal', VEIN * a), ('artery.intercostal', a), (f'nerve.intercostal_{self.n}', NERVE * a))
        q = shapely.get_coordinates(groove.simplify(0.1 * MM))
        way = LineString(np.vstack([q, q[-1] + 10 * MM * unit(unit((q[-1] - q[0])[None]) + [0, -1.0])]))         # (down along the groove and on below it)
        s = max(0.0, (groove.length - sum(w for _, w in rows) - 2 * BESIDE) / 2) + rows[0][1] / 2
        out = []
        for k, w in rows:
            while True:
                p, d = (np.array(way.interpolate(s + e).coords[0]) for e in (0, 1 * MM))
                d = unit((d - p)[None])[0]
                n = np.array([-d[1], d[0]])                           # (out of the bone, on the left hand of the way down)
                spot = next(c for c in (Point(p + t * n) for t in np.arange(0, 9, 0.02) * MM) if c.distance(g) >= SKIN + MARK + 0.1 * MM + w / 2)
                if not out or spot.distance(out[-1][1]) >= w / 2 + BESIDE:
                    break
                s += 0.05 * MM
            out.append((k, spot.buffer(w / 2, quad_segs=10)))
            s += w / 2
        return out

    def across_piece(self, lv, rng):
        """The slice of the shaft, enlarged."""
        f, g, groove = self.across()
        out = np.array([[0, 1.0], [1.0, 0], [0, -1.0], [-1.0, 0]])    # (top, toward the lung, bottom, outside)
        wall = lambda o, q: (np.maximum(o @ out.T, 0) ** 2) @ np.array(ACROSS)
        rooms, spaces = spongy(lined_in(g, wall), 0.5 * lv['sp'], 0.33 * lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': g.difference(rooms), 'bc_periosteum': g.buffer(SKIN).difference(g)}
        if groove is not None:
            near = groove.buffer(SKIN + MARK, cap_style='flat')
            layers['bc_costal_groove'] = _area(near.intersection(g.buffer(SKIN + MARK)).difference(g.buffer(SKIN)))
        layers.update(self.supply())
        return slab(layers, {}, rooms, None, lv, rng)

    # ---- where the pieces stand
    def layout(self):
        """Where the pieces of the view stand: the lengthwise cut round the origin, and in the room that its curve leaves, or beside
        it, the two enlarged ones, each as near as it can be to the place that it shows, so that the whole stays small."""
        if not hasattr(self, '_layout'):
            shade = unary_union([Polygon(t).buffer(0) for k, (P, I) in self.raw.items() for t in self.frame(P)[I][:, :, :2]]).simplify(0.2 * MM)
            f, g, groove = self.across()
            todo = {'across': (unary_union([g.buffer(SKIN + MARK), *(q for _, q in self.supply())]), self.saw(f.o[None])[0, :2])}
            if self.soft:
                todo['joint'] = unary_union(list(self.shapes().values())).buffer(SKIN).intersection(self.window()), self.joint[0].o[:2]
            todo = {k: (s_translate(s_scale(q, TIMES, TIMES, origin=(0, 0)), *(-TIMES * np.array(q.envelope.centroid.coords[0]))), np.array(q.envelope.centroid.coords[0]), at) for k, (q, at) in todo.items()}
            best = min((self._place(shade, [(k, *todo[k]) for k in order]) for order in {tuple(todo), tuple(todo)[::-1]}), key=lambda r: r[0])[1]
            whole = unary_union([shade, *(s_translate(todo[k][0], *p) for k, p in best.items())]).bounds
            o = np.array([whole[0] + whole[2], whole[1] + whole[3]]) / 2
            self.beside = unary_union([s_translate(todo[k][0], *(p - o)) for k, p in best.items()])
            self._layout = {'half': translate(*-o, 0.0), **{k: translate(*(p - o - TIMES * todo[k][1]), 0.0) for k, p in best.items()}}
        return self._layout

    @staticmethod
    def _place(shade, todo, step=2 * MM):
        """Places shapes one after the other beside another one: how good it is (less is better) and where the middle of each lies."""
        taken, out = shade, {}
        for k, g, _, at in todo:
            half = np.ceil(np.array(g.bounds[2:]) / step).astype(int) + 1
            lo, hi = np.array(taken.bounds).reshape(2, 2) + [[-1], [1]] * (2 * half * step + 2 * ROOM)
            x, y = (np.arange(a, b, step) for a, b in zip(lo, hi))
            full = shapely.contains_xy(taken.buffer(ROOM), *np.meshgrid(x, y, indexing='ij'))
            own = shapely.contains_xy(g.buffer(0.5 * step), *np.meshgrid(*(np.arange(-n, n + 1) * step for n in half), indexing='ij'))
            free = fftconvolve(full.astype(float), own[::-1, ::-1].astype(float), mode='same') < 0.5
            X, Y = np.meshgrid(x, y, indexing='ij')
            b = taken.bounds
            wide = np.maximum(b[2], X + g.bounds[2]) - np.minimum(b[0], X + g.bounds[0])
            high = np.maximum(b[3], Y + g.bounds[3]) - np.minimum(b[1], Y + g.bounds[1])
            cost = np.where(free, np.hypot(wide, high) + 0.25 * np.hypot(X - at[0], Y - at[1]), np.inf)
            i = np.unravel_index(np.argmin(cost), cost.shape)
            out[k] = np.array([X[i], Y[i]])
            taken = unary_union([taken, s_translate(g, *out[k])])
        return float(cost[i]), out


CARTILAGES = {'head': 'bc_rib_head_cartilage', 'tubercle': 'bc_rib_tubercle_cartilage'}


def spongy(room, sp, st, rng):
    """The rooms inside a bone's wall that are wide enough for spongy bone, and the marrow's spaces between its struts."""
    rooms = [q for q in polys_of(room) if q.area > 4 * sp * sp]
    return unary_union(rooms), unary_union([_area(trabecular_holes(q, sp, st, 1.0, rng)) for q in rooms])


PIECES = 'half', 'joint', 'across'


def pieces(n):
    """The pieces of a rib's view: the last two ribs have no cartilage in the app, so no joint with it."""
    return [k for k in PIECES if k != 'joint' or n <= WITH_CARTILAGE]


def rib_view(lv, rng, n, piece):
    """One piece of the view of the n-th rib, where it stands."""
    r = rib(n)
    parts = {'half': r.half, 'joint': r.joint_piece, 'across': r.across_piece}[piece](lv, rng)
    return {k: m.transformed(r.layout()[piece]) for k, m in parts.items()}
