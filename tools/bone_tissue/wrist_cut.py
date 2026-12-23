# Cut view of the wrist bones, from the app's own models of the right hand (models/upper_limb, _ligaments, _joint_cartilages).
#   lengthwise: from side to side through the ends of radius and ulna, the wrist bones and the bases of the metacarpals, the back
#   half seen from the palm, as the textbooks draw the joints of the wrist. The wrist is hollow toward the palm, so the cut bends
#   with it: a flat one misses the thumb's saddle joint or the disc beside the ulna;
#   across, at the height of the pisiform, seen from the fingers;
#   a slice of the first cut, enlarged, where radius, scaphoid, lunate and capitate meet.
# In the two cuts every bone is a part of its own, under its own name in the app (without the side). What the models do not hold
# (the layers inside, the joints' cavities, how thick the cartilage is) comes from published measurements where there are any:
# facts_research_17.json, block "measures". Everything in metres.
import copy
import functools
import os
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.affinity import translate as s_translate
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from bone_cut import MADE, Sheet, View, graded_holes, model
from cut_face import DEEP, _area, fitted
from femur_cut import section, smooth_outline, trabecular_holes
from geom import merge, polys_of, prism
from joint_surface import dots
from rib_cut import SKIN
from spine_cut import ROOT, Frame, Parts, between, ended, largest, lined_in, pieces, plane, welded
from thorax_cut import FINE, HAIR, MM, Saw, cut, faced, halved, ramp, slab, thin, unit

sys.path.insert(0, os.path.join(ROOT, 'tools', 'wrist'))
from moved import is_set_right, moved, turned

ARM = 'radius', 'ulna'
NEAR = 'scaphoid', 'lunate', 'triquetrum', 'pisiform'                 # the near row and the far row, each from the thumb's side
FAR = 'trapezium', 'trapezoid', 'capitate', 'hamate'
HAND = tuple('metacarpal_%d' % i for i in range(1, 6))
BONES = (*ARM, *NEAR, *FAR, *HAND)
SHEETS = 'carpal_surface_of_radius', 'head_of_ulna', 'ulnar_notch_of_radius', 'proximal_carpal_row', 'intercarpal', 'carpometacarpal', 'intermetacarpal'        # the app's joint cartilages here
DISC, CARPAL, META = 'lig.distal_radioulnar_disc', 'lig.interosseous_intercarpal', 'lig.interosseous_metacarpal'
SIDES = 'lig.radial_collateral_wrist', 'lig.ulnar_collateral_wrist'    # they close the wrist joint at its two sides
CAPSULES, LINING = 'bc_joint_capsules', 'bc_articular_cartilage'
RIGHT = is_set_right()                                                 # (until the app's own hand is corrected its places are put right here: tools/wrist)

UP, PALM = (0.1463, 0.9658, -0.2140), (0.081, 0.2039, 0.9756)          # up along the radius, and out of the palm
TOP, LOW = 42 * MM, -31 * MM                                           # the arm's bones and the metacarpals are cut off so far over and under the middle of the capitate,
OVER = 4.6 * MM                                                        # and the wrist is cut across so far over it
BASES = -14 * MM                                                       # the ligaments between the bases of the metacarpals lie at this height: their joints end there
CARTILAGE = 0.7 * MM                                                   # joint cartilage (measured on the radius 0.64 to 0.89, on the hamate 0.73);
RIM = 1.4 * MM                                                         # over so much of which it runs out at its border (approximate)
SLIT, LINE = 0.3 * MM, 0.3 * MM                                        # at least so much of a joint stays open between two sheets of it, and is seen on the cut
ROUND = 0.02 * MM                                                      # so far the drawn edges of ligaments, capsules and cavities may run beside their round ones
GAPES, MOST = (1.2 * MM, 6 * MM), 1.4 * MM                              # a joint that gapes more than this and less than that is drawn closer; no face moves farther than this
PLATE = 1.0 * MM, 3.6 * MM                                              # the disc between radius and ulna, in its middle and at the ulna's styloid process (1 to 2 and up to 5 were measured)
TIES = 1.6 * MM, 2.0 * MM                                              # how broad the small ligaments between the bones are, in the near row and elsewhere (approximate)
WALL = 0.35 * MM, 0.6 * MM                                             # compact bone of the small bones, and under their cartilage (measured on the trapezium 0.2 to 0.4)
SEAT = {'radius': 1.7 * MM, 'ulna': 0.8 * MM}                           # under the cartilage of the arm's bones (measured on the radius 1.5 to 2.2)
SHAFT = {'radius': (0.7, 1.6, 24, 42), 'ulna': (0.7, 1.4, 27, 42), **{k: (0.4, 1.5, -14, -31) for k in HAND}}       # the long bones' wall at two heights, all in mm: it grows toward the shaft
FINER = 0.72                                                           # the struts of their spongy bone, against those in the bigger bones of the chest
LONG = 1.45                                                            # and so much longer than wide are its meshes in the long bones
TIMES = 4                                                              # how many times larger than real the slice is


# ------------------------------------------------------------------ the bones where they belong
def stood(P, k):
    """Points on a bone, where it stands once the hand is set right."""
    return P if RIGHT else moved(P, k)


def placed(P, k):
    """And with its joint faces as far from the neighbours' as the cartilage between them needs."""
    P = stood(P, k)
    S, U = room_made()[k]
    d, j = S.query(P, 8)
    w = np.exp((d[:, :1] ** 2 - d ** 2) / (0.8 * MM) ** 2)[:, :, None]
    return P + (w * U[j]).sum(1) / w.sum(1) * (1 - ramp(d[:, :1], 1 * MM, 3 * MM))


def carried(P, S, U, r=1.2 * MM):
    """The ways U of the points S carried over to the points P: evened out, whole up to 1 mm beside them, nothing from 4 mm on."""
    d, j = cKDTree(S).query(P, min(40, len(S)))
    w = np.exp((d[:, :1] ** 2 - d ** 2) / (2 * r * r))[:, :, None]
    return (w * U[j]).sum(1) / w.sum(1) * (1 - ramp(d[:, :1], 1 * MM, 4 * MM))


@functools.lru_cache(None)
def room_made():
    """In the app's hand many of the small bones nearly touch, and there is no room for the cartilage between them. So their joint
    faces give way, half each, until two sheets of it and a thin slit fit in; where a joint gapes, they come a little closer.
    Returns for every bone points of it and their ways."""
    S, N, on = {}, {}, {}
    for k in BONES:
        P, I = model('upper_limb', k + '_r', FINE)
        q, t = dots(P, I, 1.1 * MM)
        n = unit(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]))[t]
        S[k], N[k], on[k] = stood(q, k), n if RIGHT else turned(n, k), q
    trees, beside = {k: cKDTree(q) for k, q in S.items()}, {}
    for k in BONES:                                                   # (only what lies near another bone can have to move)
        d = {o: trees[o].query(S[k], distance_upper_bound=8 * MM)[0] for o in BONES if o != k}
        beside[k] = [o for o, v in d.items() if v.min() < GAPES[1]]
        near = np.min(list(d.values()), 0) < 8 * MM
        S[k], N[k], on[k] = S[k][near], N[k][near], border(k).far(on[k][near]) > -1.5 * MM
    X = {k: q.copy() for k, q in S.items()}
    for _ in range(10):
        most, new, trees = 0.0, {}, {k: cKDTree(q) for k, q in X.items()}
        for k in BONES:
            d, j = (np.array(v) for v in zip(*(trees[o].query(X[k], distance_upper_bound=1.2 * GAPES[1]) for o in beside[k])))
            who, low = d.argmin(0), d.min(0)
            f, push, n = np.zeros(len(low), bool), np.zeros(len(low)), np.zeros((len(low), 3))
            for i, o in enumerate(beside[k]):
                w = np.flatnonzero((who == i) & np.isfinite(low))
                v, n[w] = X[k][w] - X[o][j[i, w]], N[o][j[i, w]]
                gap, both = (v * n[w]).sum(1), on[k][w] & on[o][j[i, w]]
                f[w] = ((N[k][w] * n[w]).sum(1) < -0.4) & (np.linalg.norm(v - gap[:, None] * n[w], axis=1) < 1 * MM) & (np.abs(gap) < GAPES[1])
                need = np.where(both, 2 * CARTILAGE + SLIT, 2 * SLIT) - gap
                push[w] = np.maximum(need, np.where(both, np.minimum(0, need + GAPES[0]), 0)) / 2
            u = X[k] + carried(S[k], S[k][f], (push[:, None] * n)[f]) - S[k]
            new[k] = S[k] + u * np.minimum(1, MOST / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-12))
            most = max(most, np.abs(new[k] - X[k]).max())
        X = new
        if most < 0.04 * MM:
            break
    return {k: (cKDTree(S[k]), X[k] - S[k]) for k in BONES}


@functools.lru_cache(None)
def whole(k, h=0.0, astray=0.0):
    """A bone where it belongs."""
    P, I = model('upper_limb', k + '_r', h)
    P, I = thin(P, I, astray) if astray else (P, I)
    return placed(P, k), I


@functools.lru_cache(None)
def points(k):
    """The same as points close to each other, ready to be asked how far other points are from it."""
    return cKDTree(dots(*whole(k, FINE), 0.3 * MM)[0])


@functools.lru_cache(None)
def frame():
    """Of the lengthwise cut: to the right toward the little finger, up along the radius, out of the palm; from the middle of the capitate."""
    P, I = model('upper_limb', 'capitate_r')
    P = stood(P, 'capitate')
    a, b, c = (P[I[:, k]] - P[0] for k in range(3))
    v = (a * np.cross(b, c)).sum(1)
    up = unit(np.array([UP]))[0]
    right = unit(np.cross(up, PALM)[None])[0]
    return Frame([right, up, np.cross(right, up)], P[0] + ((a + b + c) * v[:, None]).sum(0) / (4 * v.sum()))


@functools.lru_cache(None)
def bone(k, h=FINE, astray=0.0):
    """And cut off where the view ends."""
    P, I = whole(k, h, astray)
    f = frame()
    return (P, I) if k in NEAR + FAR else between(P, I, (f.back([0, TOP, 0]), f.R[1]) if k in ARM else (f.back([0, LOW, 0]), -f.R[1]))


# ------------------------------------------------------------------ joint cartilage and the disc
@functools.lru_cache(None)
def app_sheets():
    """The app's joint cartilages here, every sheet with the bone on which it lies: {bone: (points, triangles)}."""
    near, out = {k: cKDTree(dots(*model('upper_limb', k + '_r'), 0.6 * MM)[0]) for k in BONES}, {}
    for name in SHEETS:
        P, I = model('upper_limb_joint_cartilages', 'cart.%s_r' % name)
        own = pieces(I, len(P))
        for q in np.unique(own):
            T = I[own == q]
            on = min(near, key=lambda k: np.median(near[k].query(P[np.unique(T)])[0]))
            Q, J = out.get(on, (np.zeros((0, 3)), np.zeros((0, 3), int)))
            out[on] = np.vstack([Q, P]), np.vstack([J, T + len(Q)])
    return out


@functools.lru_cache(None)
def border(k):
    """The cartilage of a bone: as wide as the app's own, as thick as it was measured, where the joint leaves room for it."""
    def thick(d, X):
        X = placed(X, k)
        room = np.full(len(X), 1.0)
        for q in (points(q) for q in BONES if q != k):
            room = np.minimum(room, q.query(X, distance_upper_bound=2 * CARTILAGE + SLIT)[0])
        return np.minimum(CARTILAGE * np.sqrt(1 - (1 - np.clip(d / RIM, 0, 1)) ** 2), (room - SLIT) / 2)
    q = Sheet(('upper_limb', k + '_r'), app_sheets()[k], thick)
    if k == 'ulna':                                                   # (the app's goes on up the bone, past the notch of the radius)
        up, far = frame().R[1], q.far
        top = (model('upper_limb_joint_cartilages', 'cart.ulnar_notch_of_radius_r')[0] @ up).max() + 0.5 * MM
        q.far = lambda X: np.minimum(far(X), top - X @ up)
    if k in HAND[1:]:                                                 # (and the metacarpals' past the ligaments between their bases)
        f, far = frame(), q.far
        q.far = lambda X: np.minimum(far(X), f(stood(X, k))[:, 1] - BASES)
    return q


def cartilage(k, *how):
    """The same where the bone belongs."""
    q = copy.copy(border(k).laid(*how))
    q.P, q.N = placed(q.P, k), q.N if RIGHT else turned(q.N, k)
    return q


@functools.lru_cache(None)
def disc():
    """The disc between radius and ulna, closed: as wide as the app's own, as thick as it was measured, and led past the head of the
    ulna and its cartilage (the app's is a thin flat plate that touches them)."""
    P = model('upper_limb_ligaments', DISC + '_r')[0]
    o, ulna = P.mean(0), points('ulna')
    up = np.linalg.svd(P - o, full_matrices=False)[2][2]
    up *= np.sign(up @ frame().R[1])
    out = P[ulna.query(P)[0].argmin()] - P[points('radius').query(P)[0].argmin()]       # from the radius to the ulna's styloid process
    out = unit((out - (out @ up) * up)[None])[0]
    f = Frame([out, np.cross(up, out), up], o)
    g = shapely.convex_hull(shapely.multipoints(f(P)[:, :2]))
    m = halved(prism(g, -0.1 * MM, 0.1 * MM), lambda a, b: np.linalg.norm(a - b, axis=1) > 0.9 * MM)
    Q, I = welded(m.pos, m.tri)
    U = f(ulna.data)
    U = U[(U[:, 2] > -4 * MM) & (U[:, 2] < 8 * MM)]
    d, j = cKDTree(U[:, :2]).query(Q[:, :2], 60)
    low = lambda far: np.where(d < far, U[j, 2], 1.0).min(1)
    a, b = g.bounds[0], g.bounds[2]
    end = ramp(Q[:, 0], b - 5 * MM, b - 3 * MM)
    free = low(1.2 * MM) - CARTILAGE - 0.35 * MM + end                 # so high it may reach under the ulna, but for its end,
    grown = np.clip(low(0.7 * MM), -0.5 * MM, 3 * MM) + 0.3 * MM       # which has grown onto it, in the pit beside the styloid process
    thick = PLATE[0] + (PLATE[1] - PLATE[0]) * ramp(Q[:, 0], a + 0.45 * (b - a), b - 1 * MM)
    under = np.minimum(PLATE[0] / 2, free) - thick
    near = cKDTree(Q[:, :2]).query(Q[:, :2], 130)[1]
    for _ in range(3):
        under = np.minimum(under[near].mean(1), free - thick)
    return f.back(np.column_stack([Q[:, :2], under + np.where(Q[:, 2] > 0, thick + end * np.maximum(grown - under - thick, 0), 0)])), I


# ------------------------------------------------------------------ the two cuts
# Places that the lengthwise cut has to meet, in its frame (mm); elsewhere it runs along the middle of the bones' thickness
MEET = np.array([(-19.8, -6.7, 6.8), (-24.2, -9.5, 9.1), (-12.6, -1.8, 4.3),                     # the thumb's saddle joint and its metacarpal's base, the scaphoid's lower end
                 (-5.7, -5.3, -1.5), (6.7, 0.7, -3.6),                                           # the ligaments between trapezoid, capitate and hamate
                 (-5.9, -14.0, -0.8), (5.2, -15.3, -0.8), (15.0, -14.0, 2.2),                    # and between the bases of the metacarpals
                 (9.0, 24.2, -1.8), (15.0, 23.6, -1.8), (22.0, 22.7, -3.3), (23.6, 21.0, -4.2),  # the disc and the ulna's styloid process
                 (-17.9, 13.5, -2.0)]) * MM                                                      # the radius' styloid process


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


def saw():
    """The lengthwise cut, which bends with the hollow of the hand and meets every joint of the wrist but the pisiform's."""
    f = frame()
    at = np.vstack([middles(f(P), I) for P, I in (bone(k, 0.0) for k in BONES if k != 'pisiform')])
    at = at[cKDTree(MEET[:, :2]).query(at[:, :2])[0] > 2.5 * MM]
    return Saw(f, np.vstack([at, MEET]), np.concatenate([np.full(len(at), 6.0), np.full(len(MEET), 0.1)]), lit=0.0)


def tie(a, b, at, high, flare=0.5 * MM):
    """A short ligament between two bones on a cut, at the place at; high: how broad it is; it widens toward the bones."""
    G = shapely.union(a, b)
    p, q = (np.array(shapely.shortest_line(shapely.Point(at), g).coords[1]) for g in (a, b))
    along = unit((q - p)[None])[0]
    across = np.array([-along[1], along[0]]) * high / 2
    strip = Polygon([p - along * MM - across, q + along * MM - across, q + along * MM + across, p - along * MM + across])
    full = shapely.union(strip, G).buffer(flare).buffer(-flare)
    return largest(_area(full.difference(G).intersection(strip.buffer(1.5 * flare)))).simplify(ROUND)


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


class Cut:
    """A cut through the wrist, with what bone_cut.View asks of it. frame: of the cut, or the saw; bones: those that are shown;
    cavities: {the part here: (the bones and ligaments that have it between them, how wide a gap still belongs to it, the bones of
    which it touches one of the first and one of the second, how thick the capsule is that closes it)}; long: whether it is the
    lengthwise one, with the disc and the small ligaments."""

    def __init__(self, name, frame, bones, cavities, long):
        self.name, self.frame, self.bones, self.cavities, self.long = name, frame, bones, cavities, long

    def met(self):
        """What the models give for the cut face: the outlines of the bones, the cartilage of each and the disc."""
        if not hasattr(self, '_met'):
            f, B = self.frame, {}
            for k in self.bones:
                g = [smooth_outline(q, 0.4 * MM) for q in polys_of(_area(cut(*bone(k), f)[1])) if q.area > 4 * MM * MM]
                if g:
                    B[k] = _area(unary_union(g))
            near = lambda k: (self.name, lambda P: np.abs(f(placed(P, k))[:, 2]) < 2.5 * MM)
            own = {k: _area(cartilage(k, FINE, 0.0, 0.5 * MM, near(k)).behind(f)[1].buffer(0.05 * MM)) for k in B}
            self._met = B, own, _area(cut(*disc(), f)[1]) if self.long else Polygon()
        return self._met

    def ties(self, B):
        """The small ligaments between the bones: in the near row they close the joints toward the forearm, elsewhere they lie where the app has them."""
        yield CARPAL, edge_tie(B['scaphoid'], B['lunate'], np.array([0, 1]), TIES[0])
        yield CARPAL, edge_tie(B['lunate'], B['triquetrum'], np.array([0.7, 0.7]), TIES[0])
        for k in (CARPAL, META):
            P, I = model('upper_limb_ligaments', k + '_r')
            own = pieces(I, len(P))
            for q in np.unique(own):
                c = shapely.Point(self.frame(stood(P[np.unique(I[own == q])].mean(0)[None], 'capitate'))[0][:2])
                a, b = sorted(B, key=lambda n: B[n].distance(c))[:2]
                if (a in FAR and b in FAR) or (k == META and 'metacarpal_1' not in (a, b)):
                    yield k, tie(B[a], B[b], c, TIES[1])

    def shapes(self):
        """All that lies on the cut face: the bones; and by the parts here the disc, the small ligaments, the cartilage, the cavities
        of the joints and the capsules that close them. And the cartilage of each bone by itself."""
        if not hasattr(self, '_shapes'):
            B, own, plate = self.met()
            bones, G = unary_union(list(B.values())), {}

            def put(k, g):
                G[k] = _area(unary_union([G.get(k, Polygon()), _area(g.difference(unary_union([bones, *(q for n, q in G.items() if n != k)])))]))
            if self.long:
                put(DISC, plate)
                for k, g in self.ties(B):
                    put(k, g)
            own = {k: _area(g.difference(unary_union([plate.buffer(LINE), *(q.buffer(LINE / 2) for n, q in own.items() if n != k)]))) for k, g in own.items()}
            put(LINING, unary_union(list(own.values())))
            lined = {**{k: g.union(own[k]) for k, g in B.items()}, **{k: G[k] for k in (DISC, CARPAL, META) if k in G}}
            beside = lambda g, k: any(g.distance(B[n]) < CARTILAGE + 0.2 * MM for n in ((k,) if isinstance(k, str) else k) if n in B)
            for k, (names, r, (a, b), wide) in self.cavities.items():
                g = unary_union([lined[n] for n in names if n in lined])
                solid = unary_union([bones, *G.values()])
                g = g.buffer(r, quad_segs=32).buffer(-r, quad_segs=32).difference(solid).buffer(-0.02 * MM).buffer(0.02 * MM)
                g = unary_union([q.simplify(ROUND) for q in polys_of(g) if q.area > 0.3 * MM * MM and beside(q, a) and beside(q, b)])
                closes = lambda q: CAPSULES if k != 'bc_radiocarpal_cavity' else SIDES[int(q.centroid.x > 0)]
                for e in rims(g, solid, 0.5 * MM):
                    put(closes(e), e.buffer(wide).intersection(g))
                for q in polys_of(_area(g.difference(unary_union(list(G.values()))))):      # (a crumb of it goes to what closes it)
                    put(k if q.area > 0.3 * MM * MM else closes(q), q)
            room = unary_union([G[k] for k in self.cavities]).buffer(0.1 * MM)
            G[LINING] = _area(unary_union([q for q in polys_of(G[LINING]) if q.intersects(room)]))      # (none beyond the ligaments between the metacarpals)
            self._shapes = B, {k: g for k, g in G.items() if not g.is_empty}, own
        return self._shapes

    def inside(self, k):
        """What the wall of a bone leaves free."""
        if not hasattr(self, '_inside'):
            self._inside = {}
        if k not in self._inside:
            B, _, own = self.shapes()
            seat = SEAT.get(k, WALL[1])

            def thick(o, q):
                t = np.full(len(q), WALL[0])
                if k in SHAFT:
                    a, b, low, high = SHAFT[k]
                    t = (a + (b - a) * ramp(q[:, 1] / MM, low, high)) * MM
                return np.where(shapely.distance(shapely.points(q), own[k]) < 0.15 * MM, np.maximum(t, seat), t)
            g = B[k]
            if k in SHAFT:                                            # (it goes on there: no wall along the line where it is cut off)
                on, y = (1, TOP) if k in ARM else (-1, LOW)
                end = g.intersection(box(-1, y - 0.6 * MM, 1, y + 0.6 * MM))
                g = unary_union([g, *(s_translate(end, 0, on * 0.5 * MM * i) for i in range(1, 9))])
                self._inside[k] = _area(unary_union([lined_in(q, thick) for q in polys_of(g)]).intersection(box(-1, -1, 1, y) if on > 0 else box(-1, y, 1, 1)))
            else:
                self._inside[k] = _area(unary_union([lined_in(q, thick) for q in polys_of(g)]))
        return self._inside[k]

    def spongy(self, k, room, sp, st, rng):
        """The rooms in a bone that are wide enough for spongy bone, and the marrow's spaces between its struts."""
        rooms = [q for q in polys_of(room) if q.area > 4 * sp * sp]
        if k in SHAFT:
            holes = [trabecular_holes(q, sp, st, LONG, rng) for q in rooms]
        else:
            near = lambda q: np.full(len(q), sp)
            if k == 'scaphoid' and self.long:                         # (closest at its upper end, loosest at its waist)
                near = lambda q: sp * (0.93 + 0.14 * ramp(-q[:, 1], -13 * MM, -7 * MM))
            holes = [graded_holes(q, near, st, rng) for q in rooms]
        return unary_union(rooms), unary_union([_area(q) for q in holes])

    def layers(self, sp, st, rng, within=None):
        """The layers of the cut face, and what the walls of the bones leave free; within: tells for a bone where it lies."""
        B, G, _ = self.shapes()
        rooms, spaces = zip(*(self.spongy(k, self.inside(k) if within is None else self.inside(k).intersection(within(k)), sp, st, rng) for k in B))
        rooms, spaces = unary_union(rooms), unary_union(spaces)
        return {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': unary_union(list(B.values())).difference(rooms), **G}, rooms

    def end(self, k, lv, rng):
        """A long bone where the view cuts it off, laid flat like the rest: a cut face there too, with its wall and its spongy bone."""
        on, y = (1, TOP) if k in ARM else (-1, LOW)
        P, I = whole(k, lv['h'], lv['astray'])
        true, sp, st = section(self.frame(P), I, 1, y), FINER * lv['sp'], FINER * lv['st']
        far, near = box(-1, -1, 1, -DEEP), box(-1, -DEEP, 1, 0)       # (the layers of the lengthwise face reach so far behind it, and a strut runs along its edge)
        rooms = unary_union([lined_in(smooth_outline(q, 0.3 * MM), lambda o, _: np.full(len(o), SHAFT[k][1] * MM)) for q in polys_of(true)])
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
            P, I = bone(k, lv['h'], lv['astray'])
            m, g = cut(P, I, f)
            if len(m.tri) and k in B:
                if k in SHAFT:                                        # (open where it is cut off: see end)
                    on, y = (1, TOP) if k in ARM else (-1, LOW)
                    m = ended(cut(*whole(k, lv['h'], lv['astray']), f)[0], Frame(np.eye(3), np.zeros(3)), [plane([0, y, 0], [0, on, 0])])
                behind.append((k, m))
                true[k], deep[k] = g, section(f(P), I, 2, -DEEP).buffer(-0.15 * MM)
                on = cartilage(k, lv['h'], lv['astray'], lv['seam']).behind(f)
                behind.append((LINING, on[0]))
                soft.append((LINING, on[1]))
        layers, rooms = self.layers(FINER * lv['sp'], FINER * lv['st'], rng, deep.get)
        behind += [(k, self.end(k, lv, rng)) for k in B if k in SHAFT]
        if self.long:
            m, g = cut(*disc(), f, HAIR)
            behind.append((DISC, m))
            soft.append((DISC, g))
        behind += [(k, prism(G[k], -3 * MM, -0.5 * DEEP, top=False)) for k in (CARPAL, META, *SIDES) if k in G]
        drawn = unary_union(list(layers.values())).buffer(0.2 * MM)
        return faced(f, lv, layers, {}, rooms, behind, true, [(k, _area(g.intersection(drawn))) for k, g in soft], tuple(self.cavities), tuple(self.cavities), apart=B)

    def slice(self, lv, rng, window, times):
        """What a window (a rectangle on the cut) holds of it, enlarged."""
        layers, rooms = self.layers(0.31 * lv['sp'], 0.42 * lv['st'], rng, lambda k: window)
        return slab({k: _area(g.intersection(window)) for k, g in layers.items()}, {}, rooms, window, lv, rng, tuple(self.cavities), times, 'bc_yellow_marrow')

    def bounds(self):
        """How far what is shown reaches on the picture."""
        q = np.vstack([m.pos[np.unique(m.tri), :2] for m, _ in (cut(*bone(k), self.frame) for k in self.bones) if len(m.tri)])
        return np.array([q.min(0), q.max(0)])


JOINTS = {
    'bc_distal_radioulnar_cavity': (('radius', 'ulna', DISC), 1.5 * MM, ('radius', 'ulna'), 0.5 * MM),
    'bc_radiocarpal_cavity': (('radius', 'ulna', DISC, 'scaphoid', 'lunate', 'triquetrum', CARPAL), 5 * MM, (ARM, NEAR[:3]), 2.2 * MM),
    'bc_thumb_carpometacarpal_cavity': (('trapezium', 'metacarpal_1'), 2 * MM, ('trapezium', 'metacarpal_1'), 0.6 * MM),
    'bc_carpometacarpal_cavity': ((*FAR, *HAND[1:], CARPAL, META), 1.5 * MM, (FAR, HAND[1:]), 0.6 * MM),
    'bc_midcarpal_cavity': ((*NEAR[:3], *FAR, CARPAL), 2 * MM, (NEAR[:3], FAR), 0.6 * MM)}
ACROSS = {
    'bc_pisiform_cavity': (('triquetrum', 'pisiform'), 2 * MM, ('triquetrum', 'pisiform'), 0.6 * MM),
    'bc_midcarpal_cavity': ((*NEAR[:3], *FAR), 2 * MM, ((*NEAR[:3], *FAR), (*NEAR[:3], *FAR)), 0.6 * MM)}


def wrist():
    """Lengthwise through all its joints, across through the pisiform's, and the corner between radius, scaphoid, lunate and capitate."""
    f = frame()
    half = Cut('half', saw(), [k for k in BONES if k != 'pisiform'], JOINTS, True)
    across = Cut('across', Frame([f.R[0], f.R[2], -f.R[1]], f.back([0, OVER, 0])), [*NEAR, *FAR], ACROSS, False)
    return View(half, across, 'half', box(-9.5 * MM, 7.5 * MM, 4.5 * MM, 21.5 * MM), TIMES)


MADE['cut_wrist'] = wrist, TIMES
