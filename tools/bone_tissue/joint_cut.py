# Cuts through a place where several bones meet, from the app's own models of the right side: the wrist (wrist_cut.py), the ankle and
# the middle of the foot (foot_cut.py).
#   Site: the bones there with their joint cartilage, made ready: how the app's bones stand, how far their joint faces give way so
#   that the cartilage fits between them, how thick cartilage and compact bone are. A place gives its own answers in a class of its own.
#   Cut: a flat or a bent cut through a site: its joints with their cavities, ligaments and capsules, and the layers of its bones.
# In a cut every bone is a part of its own, under its own name in the app (without the side). Everything in metres.
import copy
import functools

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.affinity import translate as s_translate
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from bone_cut import Sheet, graded_holes, model
from cut_face import DEEP, _area, fitted
from femur_cut import section, smooth_outline, trabecular_holes
from geom import Mesh, merge, polys_of, prism
from joint_surface import dots
from spine_cut import Frame, Parts, between, ended, largest, lined_in, pieces, plane
from strut_field import grained_holes
from thorax_cut import FINE, HAIR, MM, Saw, cut, faced, ramp, slab, thin, unit

CAPSULES, LINING = 'bc_joint_capsules', 'bc_articular_cartilage'
RIM = 1.4 * MM                                                         # over so much of which joint cartilage runs out at its border (approximate)
SLIT, LINE = 0.3 * MM, 0.3 * MM                                        # at least so much of a joint stays open between two sheets of it, and is seen on the cut
ROUND = 0.02 * MM                                                      # so far the drawn edges of ligaments, capsules and cavities may run beside their round ones
GAPES, MOST = (1.2 * MM, 6 * MM), 1.4 * MM                              # a joint that gapes more than this and less than that is drawn closer; no face moves farther than this
FINER = 0.72                                                           # the struts of the spongy bone, against those in the bigger bones of the chest
LONG = 1.45                                                            # and so much longer than wide are its meshes in the long bones


class Site:
    """Bones that meet, as the app's models have them. layer: of the bones (their ligaments and joint cartilages have layers of their
    own); bones: their names; sheets: the names of the app's joint cartilages here; shaft: the wall of the long bones among them at two
    heights in the frame, all in mm, {bone: (thin, thick, low, high)}: it grows toward the shaft; ends: the bones that the view cuts
    off, {bone: (1 above or -1 below, at what height in the frame)}; lined: how thick their joint cartilage is at most."""

    def __init__(self, layer, bones, sheets, shaft, ends, lined):
        self.layer, self.bones, self.sheets, self.shaft, self.ends, self.lined = layer, bones, sheets, shaft, ends, lined

    # -------- what a site has to know, and what it may know better
    def frame(self):
        """In which the heights of shaft and ends are meant."""
        raise NotImplementedError

    def stood(self, P, k):
        """Points on a bone of the app, where it belongs,"""
        return P

    def turned(self, N, k):
        """and directions out of it."""
        return N

    def lining(self, k, X):
        """How thick the joint cartilage of a bone is at points of it (where the app has it)."""
        return np.full(len(X), self.lined)

    def apart(self, k, o):
        """How far two bones stay from each other where they have no cartilage."""
        return 2 * SLIT

    def far(self, k, far):
        """How far inside the border of its cartilage points of a bone lie; far: the same by the app's own border."""
        return far

    def wall(self, k, out, q, cut):
        """How thick the compact bone is at points q of a bone's outline on a cut (out: the directions out of it there),"""
        thin_, thick, low, high = self.shaft[k]
        return (thin_ + (thick - thin_) * ramp(q[:, 1] / MM, low, high)) * MM

    def seat(self, k, q, cut):
        """under its joint cartilage,"""
        raise NotImplementedError

    def stump(self, k):
        """and where the view cuts it off."""
        return self.shaft[k][1] * MM

    def loose(self, k, q, cut):
        """How much farther apart the struts of the spongy bone stand at points q of a cut than elsewhere,"""
        return np.ones(len(q))

    def grain(self, k):
        """and how they run (a strut_field.Grain), if in groups."""

    # -------- the bones where they belong
    def placed(self, P, k):
        """Points on a bone of the app, where it belongs, and its joint faces as far from the neighbours' as the cartilage between them needs."""
        P = self.stood(P, k)
        S, U = self.room_made()[k]
        d, j = S.query(P, 8)
        w = np.exp((d[:, :1] ** 2 - d ** 2) / (0.8 * MM) ** 2)[:, :, None]
        return P + (w * U[j]).sum(1) / w.sum(1) * (1 - ramp(d[:, :1], 1 * MM, 3 * MM))

    @functools.lru_cache(None)
    def room_made(self):
        """In the app's models many of the small bones nearly touch, and there is no room for the cartilage between them. So their joint
        faces give way, half each, until two sheets of it and a thin slit fit in; where a joint gapes, they come a little closer.
        Returns for every bone points of it and their ways."""
        S, N, on, T = {}, {}, {}, {}
        for k in self.bones:
            P, I = model(self.layer, k + '_r', FINE)
            q, t = dots(P, I, 1.1 * MM)
            n = unit(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]))[t]
            S[k], N[k], on[k] = self.stood(q, k), self.turned(n, k), q
        trees, beside = {k: cKDTree(q) for k, q in S.items()}, {}
        for k in self.bones:                                          # (only what lies near another bone can have to move)
            d = {o: trees[o].query(S[k], distance_upper_bound=8 * MM)[0] for o in self.bones if o != k}
            beside[k] = [o for o, v in d.items() if v.min() < GAPES[1]]
            near = np.min(list(d.values()), 0) < 8 * MM
            S[k], N[k], T[k], on[k] = S[k][near], N[k][near], self.lining(k, on[k][near]), self.border(k).far(on[k][near]) > -1.5 * MM
        X = {k: q.copy() for k, q in S.items()}
        for _ in range(10):
            most, new, trees = 0.0, {}, {k: cKDTree(q) for k, q in X.items()}
            for k in self.bones:
                d, j = (np.array(v) for v in zip(*(trees[o].query(X[k], distance_upper_bound=1.2 * GAPES[1]) for o in beside[k])))
                who, low = d.argmin(0), d.min(0)
                f, push, n = np.zeros(len(low), bool), np.zeros(len(low)), np.zeros((len(low), 3))
                for i, o in enumerate(beside[k]):
                    w = np.flatnonzero((who == i) & np.isfinite(low))
                    v, n[w] = X[k][w] - X[o][j[i, w]], N[o][j[i, w]]
                    gap, both = (v * n[w]).sum(1), on[k][w] & on[o][j[i, w]]
                    f[w] = ((N[k][w] * n[w]).sum(1) < -0.4) & (np.linalg.norm(v - gap[:, None] * n[w], axis=1) < 1 * MM) & (np.abs(gap) < GAPES[1])
                    need = np.where(both, T[k][w] + T[o][j[i, w]] + SLIT, self.apart(k, o)) - gap
                    push[w] = np.maximum(need, np.where(both, np.minimum(0, need + GAPES[0]), 0)) / 2
                u = X[k] + carried(S[k], S[k][f], (push[:, None] * n)[f]) - S[k]
                new[k] = S[k] + u * np.minimum(1, MOST / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-12))
                most = max(most, np.abs(new[k] - X[k]).max())
            X = new
            if most < 0.04 * MM:
                break
        return {k: (cKDTree(S[k]), X[k] - S[k]) for k in self.bones}

    @functools.lru_cache(None)
    def whole(self, k, h=0.0, astray=0.0):
        """A bone where it belongs."""
        P, I = model(self.layer, k + '_r', h)
        P, I = thin(P, I, astray) if astray else (P, I)
        return self.placed(P, k), I

    @functools.lru_cache(None)
    def points(self, k):
        """The same as points close to each other, ready to be asked how far other points are from it."""
        return cKDTree(dots(*self.whole(k, FINE), 0.3 * MM)[0])

    @functools.lru_cache(None)
    def bone(self, k, h=FINE, astray=0.0):
        """And cut off where the view ends."""
        P, I = self.whole(k, h, astray)
        if k not in self.ends:
            return P, I
        f, (on, y) = self.frame(), self.ends[k]
        return between(P, I, (f.back([0, y, 0]), f.R[1] if on > 0 else -f.R[1]))

    # -------- joint cartilage
    @functools.lru_cache(None)
    def app_sheets(self):
        """The app's joint cartilages here, every sheet with the bone on which it lies: {bone: (points, triangles, whose name they have)}."""
        near, out = {k: cKDTree(dots(*model(self.layer, k + '_r'), 0.6 * MM)[0]) for k in self.bones}, {}
        for i, name in enumerate(self.sheets):
            P, I = model(self.layer + '_joint_cartilages', 'cart.%s_r' % name)
            own = pieces(I, len(P))
            for q in np.unique(own):
                T = I[own == q]
                far = {k: np.median(near[k].query(P[np.unique(T)])[0]) for k in self.bones}
                on = min(far, key=far.get)
                if far[on] > 0.6 * MM:                                # (it belongs to a bone that is not shown here)
                    continue
                Q, J, who = out.get(on, (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int)))
                out[on] = np.vstack([Q, P]), np.vstack([J, T + len(Q)]), np.concatenate([who, np.full(len(T), i)])
        return out

    @functools.lru_cache(None)
    def sheet_at(self, k):
        """Points of a bone's cartilage in the app, ready to be asked for the nearest one, and by which name each of them goes there."""
        P, I, who = self.app_sheets()[k]
        q, t = dots(P, I, 0.5 * MM)
        return cKDTree(q), who[t]

    @functools.lru_cache(None)
    def border(self, k):
        """The cartilage of a bone: as wide as the app's own, as thick as it was measured, where the joint leaves room for it."""
        def thick(d, X):
            t, X = self.lining(k, X), self.placed(X, k)
            room = np.full(len(X), 1.0)
            for q in (self.points(q) for q in self.bones if q != k):
                room = np.minimum(room, q.query(X, distance_upper_bound=2 * self.lined + SLIT)[0])
            return np.minimum(t * np.sqrt(1 - (1 - np.clip(d / RIM, 0, 1)) ** 2), (room - SLIT) / 2)
        q = Sheet((self.layer, k + '_r'), self.app_sheets()[k][:2], thick)
        q.far = self.far(k, q.far)
        return q

    def cartilage(self, k, *how):
        """The same where the bone belongs."""
        q = copy.copy(self.border(k).laid(*how))
        q.P, q.N = self.placed(q.P, k), self.turned(q.N, k)
        return q


def carried(P, S, U, r=1.2 * MM):
    """The ways U of the points S carried over to the points P: evened out, whole up to 1 mm beside them, nothing from 4 mm on."""
    d, j = cKDTree(S).query(P, min(40, len(S)))
    w = np.exp((d[:, :1] ** 2 - d ** 2) / (2 * r * r))[:, :, None]
    return (w * U[j]).sum(1) / w.sum(1) * (1 - ramp(d[:, :1], 1 * MM, 4 * MM))


# ------------------------------------------------------------------ what runs through the middle of the bones, and what ties them
def middles(P, I, step=3 * MM):
    """The middles of a bone's thickness, front to back, on a grid."""
    T, out = P[I], []
    (a, b, c), lo, hi = (T[:, k, :2] for k in range(3)), P.min(0) + 2 * MM, P.max(0) - 1 * MM
    area = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    T, a, b, c, area = (v[np.abs(area) > 1e-14] for v in (T, a, b, c, area))
    for x in np.arange(lo[0], hi[0], step):
        for y in np.arange(lo[1], hi[1], step):
            u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / area
            v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / area
            on = (u >= 0) & (v >= 0) & (u + v <= 1)
            z = u[on] * T[on, 0, 2] + v[on] * T[on, 1, 2] + (1 - u[on] - v[on]) * T[on, 2, 2]
            if len(z) and np.ptp(z) > 4 * MM:
                out.append((x, y, (z.min() + z.max()) / 2))
    return np.array(out)


def saw_through(f, bones, meet):
    """A cut that runs along the middle of the bones' thickness (seen along the third axis of the frame f) and meets certain places
    (meet: points in the frame) on its way."""
    at = np.vstack([middles(f(P), I) for P, I in bones])
    at = at[cKDTree(meet[:, :2]).query(at[:, :2])[0] > 2.5 * MM]
    return Saw(f, np.vstack([at, meet]), np.concatenate([np.full(len(at), 6.0), np.full(len(meet), 0.1)]), lit=0.0)


def tie(a, b, at, high, flare=0.5 * MM):
    """A short ligament between two bones on a cut, at the place at; high: how broad it is; it widens toward the bones."""
    G = shapely.union(a, b)
    p, q = (np.array(shapely.shortest_line(shapely.Point(at), g).coords[1]) for g in (a, b))
    along = unit((q - p)[None])[0]
    across = np.array([-along[1], along[0]]) * high / 2
    strip = Polygon([p - along * MM - across, q + along * MM - across, q + along * MM + across, p - along * MM + across])
    full = shapely.union(strip, G).buffer(flare).buffer(-flare)
    return largest(_area(full.difference(G).intersection(strip.buffer(1.5 * flare)))).simplify(ROUND)


def closed(g, r):
    """A shape with every gap in it that is narrower than 2 r."""
    return g.buffer(r, quad_segs=32).buffer(-r, quad_segs=32)


def fastened(g, solid, r=1 * MM):
    """The cut through a ligament of the app, grown onto the bones that it ends at: the models leave a thin gap there."""
    return _area(unary_union([largest(_area(closed(shapely.union(q, solid), r).difference(solid).intersection(q.buffer(1.5 * r)))) for q in polys_of(g.difference(solid)) if q.area > 0.3 * MM * MM]))


def rims(g, solid, least):
    """The free edges of a gap between solid things: lines, none shorter than least."""
    e = shapely.line_merge(g.boundary.difference(solid.buffer(0.1 * MM)))
    return [q for q in getattr(e, 'geoms', [e]) if q.length > least]


def edge_tie(a, b, up, high):
    """A ligament between two bones on a cut that closes their joint at its upper end (up: the direction to it), flush with them."""
    G = shapely.union(a, b)
    gap = _area(G.buffer(6 * MM, quad_segs=32).buffer(-6 * MM, quad_segs=32).difference(G))
    rim = max(rims(gap, G, 0.8 * MM), key=lambda e: np.array(e.centroid.coords[0]) @ up)
    return largest(_area(gap.intersection(rim.buffer(high)))).simplify(ROUND)


# ------------------------------------------------------------------ the cuts
class Cut:
    """A cut through a site, with what bone_cut.View asks of it. frame: of the cut, or the saw (its second axis is that of the site's own
    frame where a bone is cut off); bones: those that are shown; cavities: {the part here: (the bones and ligaments that have it
    between them, how wide a gap still belongs to it, the bones of which it touches one of the first and one of the second, how thick
    the capsule is that closes it, a place that it reaches, if the same bones meet twice, two bones between which there is none of it)}; solids: {the part here: makes the closed
    surface of something else that the cut meets}; grown: those of them that are fastened to the bones (or to which bones: {part: bones}); ties(cut, outlines of the bones): gives the ligaments that are drawn on the cut only,
    (part, shape); closes(cavity, shape): the part that closes a cavity there; fills: [(ligament, the bones and ligaments between which
    it takes what the joints leave, how wide a gap, where)]; seen: bones that lie behind the cut; bare: a place of the cut without cartilage
    behind it (the models have some beyond a ligament); capped: whether a capsule also lies over the end of a joint whose bones end
    flush there."""

    def __init__(self, site, name, frame, bones, cavities, solids=None, ties=None, closes=lambda k, q: CAPSULES, grown=(), fills=(), seen=(), bare=Polygon(), capped=False):
        self.site, self.name, self.frame, self.bones, self.cavities = site, name, frame, bones, cavities
        self.grown, self.fills, self.seen, self.bare, self.capped = grown if isinstance(grown, dict) else dict.fromkeys(grown), fills, seen, bare, capped
        self.axes = (frame.frame if isinstance(frame, Saw) else frame).R[:2]
        self.solids, self.ties, self.closes = solids or {}, ties or (lambda cut, B: ()), closes

    def back(self, q):
        """Points of the cut face on the body."""
        q, f = np.asarray(q), self.frame
        return f.frame.back(np.column_stack([q, f.run.ev(q[:, 0], q[:, 1])])) if isinstance(f, Saw) else f.back(np.column_stack([q, 0 * q[:, 0]]))

    def way(self, k, q):
        """How the struts of a bone run at points of the cut face: directions on it, and how much longer than wide their meshes are there."""
        d, long_ = self.site.grain(k).way(self.back(q))
        d = d @ self.axes.T
        n = np.linalg.norm(d, axis=1)
        return d / (n[:, None] + 1e-12), 1 + (long_ - 1) * n

    def met(self):
        """What the models give for the cut face: the outlines of the bones, the cartilage of each and the other solid things."""
        if not hasattr(self, '_met'):
            f, B = self.frame, {}
            for k in self.bones:
                g = [smooth_outline(q, 0.4 * MM) for q in polys_of(_area(cut(*self.site.bone(k), f)[1])) if q.area > 4 * MM * MM]
                if g:
                    B[k] = _area(unary_union(g))
            near = lambda k: (self.name, lambda P: np.abs(f(self.site.placed(P, k))[:, 2]) < 2.5 * MM)
            own = {k: _area(self.site.cartilage(k, FINE, 0.0, 0.5 * MM, near(k)).behind(f)[1].buffer(0.05 * MM)) for k in B}
            self._met = B, own, {k: _area(cut(*made(), f)[1]) for k, made in self.solids.items()}
        return self._met

    def shapes(self):
        """All that lies on the cut face: the bones; and by the parts here the other solid things, the small ligaments, the cartilage, the
        cavities of the joints (each is lined with cartilage somewhere) and the capsules that close them. And the cartilage of each bone by itself."""
        if not hasattr(self, '_shapes'):
            B, own, solids = self.met()
            bones, G = unary_union(list(B.values())), {}

            def put(k, g):
                G[k] = _area(unary_union([G.get(k, Polygon()), _area(g.difference(unary_union([bones, *(q for n, q in G.items() if n != k)])))]))
            for k, g in (*solids.items(), *self.ties(self, B)):
                put(k, fastened(g, unary_union([B[n] for n in self.grown[k] or B])) if k in self.grown else g)
            self.tied = [k for k in G if not G[k].is_empty]
            own = {k: _area(g.difference(unary_union([*(q.buffer(LINE) for q in solids.values()), *(q.buffer(LINE / 2) for n, q in own.items() if n != k)]))) for k, g in own.items()}
            put(LINING, unary_union(list(own.values())))
            lined = {**{k: g.union(own[k]) for k, g in B.items()}, **{k: G[k] for k in self.tied}}
            beside = lambda g, k: any(g.distance(B[n]) < self.site.lined + 0.2 * MM for n in ((k,) if isinstance(k, str) else k) if n in B)
            for k, (names, r, (a, b), wide, *more) in self.cavities.items():
                where, but = (*more, None, None)[:2]
                g = unary_union([lined[n] for n in names if n in lined])
                solid = unary_union([bones, *G.values()])
                g = g.buffer(r, quad_segs=32).buffer(-r, quad_segs=32).difference(solid).buffer(-0.02 * MM).buffer(0.02 * MM)
                if but:
                    g = g.difference(closed(unary_union([lined[n] for n in but]), r).difference(unary_union([q for n, q in lined.items() if n not in but]).buffer(1 * MM)))
                g = unary_union([q.simplify(ROUND) for q in polys_of(g) if q.area > 0.3 * MM * MM and beside(q, a) and beside(q, b) and q.distance(G[LINING]) < 0.1 * MM and (where is None or q.intersects(where))])
                for e in rims(g, solid, 0.5 * MM):
                    put(self.closes(k, e), e.buffer(wide).intersection(g))
                for q in polys_of(_area(g.difference(unary_union(list(G.values()))))):      # (a crumb of it goes to what closes it)
                    put(k if q.area > 0.3 * MM * MM else self.closes(k, q), q)
                if self.capped:
                    for e in rims(g, solid, 0.05 * MM):
                        if e.length <= 0.5 * MM:
                            put(self.closes(k, e), e.buffer(wide).difference(g))
            for k, names, r, where in self.fills:
                g = unary_union([lined[n] for n in names if n in lined]).union(unary_union([G[n] for n in (CAPSULES, *self.cavities) if n in G]))
                g = _area(closed(g, r).intersection(where).difference(unary_union([bones, *G.values()])))
                put(k, unary_union([q.simplify(ROUND) for q in polys_of(g.buffer(-0.02 * MM).buffer(0.02 * MM)) if q.area > 0.1 * MM * MM]))
                whole = _area(closed(G[k], 0.3 * MM).difference(unary_union([bones, *(q for n, q in G.items() if n not in (k, CAPSULES))])))
                G[k], G[CAPSULES] = whole, _area(G.get(CAPSULES, Polygon()).difference(whole))      # (no crumbs of a capsule in it)
            if self.fills:                                            # (a slit goes to what borders most on it)
                whole = unary_union([bones, *G.values()])
                for q in polys_of(_area(closed(whole, 0.15 * MM).difference(whole))):
                    if q.area > 0.005 * MM * MM:
                        k = max(G, key=lambda n: q.buffer(LINE).intersection(G[n]).area)
                        G[k] = _area(unary_union([G[k], q.buffer(LINE).difference(unary_union([bones, *(g for n, g in G.items() if n != k)]))]))
            room = unary_union([G[k] for k in self.cavities if k in G]).buffer(0.1 * MM)
            alone = lambda q: sum(q.intersection(g.buffer(3 * MM)).area > 0.5 * q.area for g in B.values()) < 2
            G[LINING] = _area(unary_union([q for q in polys_of(G[LINING]) if q.intersects(room) or alone(q)]))      # (none beyond the ligaments between two bones)
            self._shapes = B, {k: g for k, g in G.items() if not g.is_empty}, own
        return self._shapes

    def inside(self, k):
        """What the wall of a bone leaves free."""
        if not hasattr(self, '_inside'):
            self._inside = {}
        if k not in self._inside:
            B, _, own = self.shapes()

            def thick(o, q):
                t = self.site.wall(k, o, q, self)
                return np.where(shapely.distance(shapely.points(q), own[k]) < 0.15 * MM, np.maximum(t, self.site.seat(k, q, self)), t)
            g = B[k]
            if k in self.site.ends:                                   # (it goes on there: no wall along the line where it is cut off)
                on, y = self.site.ends[k]
                end = g.intersection(box(-1, y - 0.6 * MM, 1, y + 0.6 * MM))
                g = unary_union([g, *(s_translate(end, 0, on * 0.5 * MM * i) for i in range(1, 9))])
                self._inside[k] = _area(unary_union([lined_in(q, thick) for q in polys_of(g)]).intersection(box(-1, -1, 1, y) if on > 0 else box(-1, y, 1, 1)))
            else:
                self._inside[k] = _area(unary_union([lined_in(q, thick) for q in polys_of(g)]))
        return self._inside[k]

    def spongy(self, k, room, sp, st, rng):
        """The rooms in a bone that are wide enough for spongy bone, and the marrow's spaces between its struts."""
        rooms = [q for q in polys_of(room) if q.area > 4 * sp * sp]
        if k in self.site.shaft:
            holes = [trabecular_holes(q, sp, st, LONG, rng) for q in rooms]
        elif self.site.grain(k):
            holes = [grained_holes(q, lambda p: sp * self.site.loose(k, p, self), lambda p: self.way(k, p), st, rng) for q in rooms]
        else:
            holes = [graded_holes(q, lambda p: sp * self.site.loose(k, p, self), st, rng) for q in rooms]
        return unary_union(rooms), unary_union([_area(q) for q in holes])

    def layers(self, sp, st, rng, within=None):
        """The layers of the cut face, and what the walls of the bones leave free; within: tells for a bone where it lies."""
        B, G, _ = self.shapes()
        rooms, spaces = zip(*(self.spongy(k, self.inside(k) if within is None else self.inside(k).intersection(within(k)), sp, st, rng) for k in B))
        rooms, spaces = unary_union(rooms), unary_union(spaces)
        return {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': unary_union(list(B.values())).difference(rooms), **G}, rooms

    def end(self, k, lv, rng):
        """A bone where the view cuts it off, laid flat like the rest: a cut face there too, with its wall and its spongy bone."""
        on, y = self.site.ends[k]
        P, I = self.site.whole(k, lv['h'], lv['astray'])
        true, sp, st = section(self.frame(P), I, 1, y), FINER * lv['sp'], FINER * lv['st']
        far, near = box(-1, -1, 1, -DEEP), box(-1, -DEEP, 1, 0)       # (the layers of the cut face reach so far behind it, and a strut runs along its edge)
        rooms = unary_union([lined_in(smooth_outline(q, 0.3 * MM), lambda o, _: np.full(len(o), self.site.stump(k))) for q in polys_of(true)])
        rooms = [q for q in polys_of(rooms.intersection(far)) if q.area > 1.5 * sp * sp]
        holes = unary_union([_area(graded_holes(q, lambda p: np.full(len(p), sp), st, rng)) for q in rooms])
        rooms, behind = unary_union(rooms), _area(true.intersection(far))
        drawn = fitted({'wall': behind.difference(rooms), 'struts': rooms.difference(holes), 'spaces': holes}, min(lv['tol'], 0.3 * st), 0.4 * MM)
        out = Parts()
        out.bone(drawn, rooms, [behind], DEEP, 1.2 * lv['tol'])
        out.put('bc_compact_bone', prism(_area(true.intersection(near)), 0.0, 0.0, bottom=False, walls=False))
        out['bc_red_marrow'].line[:] = 1.0
        return merge(list(out.values())).transformed([[1, 0, 0, 0], [0, 0, on, y], [0, 1, 0, 0], [0, 0, 0, 1]])

    def half(self, lv, rng):
        """The side of the cut that is shown, with the layers of the cut face."""
        f, (B, G, _) = self.frame, self.shapes()
        behind, true, deep, soft = [], {}, {}, []
        for k in self.bones:
            P, I = self.site.bone(k, lv['h'], lv['astray'])
            m, g = cut(P, I, f)
            if len(m.tri) and k in B:
                if k in self.site.ends:                               # (open where it is cut off: see end)
                    on, y = self.site.ends[k]
                    m = ended(cut(*self.site.whole(k, lv['h'], lv['astray']), f)[0], Frame(np.eye(3), np.zeros(3)), [plane([0, y, 0], [0, on, 0])])
                behind.append((k, m))
                true[k], deep[k] = g, section(f(P), I, 2, -DEEP).buffer(-0.15 * MM)
                m, g = self.site.cartilage(k, lv['h'], lv['astray'], lv['seam']).behind(f)
                on = ~shapely.contains(self.bare, shapely.points(m.pos[m.tri].mean(1)[:, :2]))
                behind.append((LINING, Mesh(m.pos, m.nrm, m.tri[on], m.pale, m.line)))
                soft.append((LINING, g if self.bare.is_empty else _area(g.difference(self.bare))))
        behind += [(k, cut(*self.site.bone(k, lv['h'], lv['astray']), f)[0]) for k in self.seen]
        layers, rooms = self.layers(FINER * lv['sp'], FINER * lv['st'], rng, deep.get)
        behind += [(k, self.end(k, lv, rng)) for k in B if k in self.site.ends]
        for k, made in self.solids.items():
            P, I = made()
            m, g = cut(P, I, f, HAIR)
            if not isinstance(f, Saw) and section(f(P), I, 2, -DEEP / 2).intersection(rooms).area > 0.05 * MM * MM:
                m = cut(P, I, f, DEEP)[0]                             # (it begins inside a bone: there it would show in the spaces of the cut face)
            behind.append((k, m))
            soft.append((k, g))
        flat = {k for k in G if k not in (LINING, CAPSULES, *self.cavities, *self.solids)}       # (what is drawn on the cut only)
        behind += [(k, prism(G[k], -3 * MM, -0.5 * DEEP, top=False)) for k in (*(k for k in self.tied if k in flat), *sorted(flat - set(self.tied)))]
        drawn = unary_union(list(layers.values())).buffer(0.2 * MM)
        return faced(f, lv, layers, {}, rooms, behind, true, [(k, _area(g.intersection(drawn))) for k, g in soft], tuple(self.cavities), tuple(self.cavities), apart=B)

    def slice(self, lv, rng, window, times):
        """What a window (a rectangle on the cut) holds of it, enlarged."""
        layers, rooms = self.layers(0.31 * lv['sp'], 0.42 * lv['st'], rng, lambda k: window)
        return slab({k: _area(g.intersection(window)) for k, g in layers.items()}, {}, rooms, window, lv, rng, tuple(self.cavities), times, 'bc_yellow_marrow')

    def bounds(self):
        """How far what is shown reaches on the picture."""
        q = np.vstack([m.pos[np.unique(m.tri), :2] for m, _ in (cut(*self.site.bone(k), self.frame) for k in self.bones) if len(m.tri)])
        return np.array([q.min(0), q.max(0)])
