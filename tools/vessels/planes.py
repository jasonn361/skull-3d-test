"""Every vessel and every nerve runs in the layer the textbook gives it.

Z-Anatomy's vessel lines and this model's muscles do not fit everywhere. In places a line runs a centimetre and more
beside its textbook course: the anterior tibial artery through the middle of tibialis anterior instead of on the
interosseous membrane, the deep femoral vein inside vastus medialis instead of beside its artery. In many more places it
runs a few millimetres inside a muscle it only passes, or two vessels lie in one another. Three steps put that right,
before anything is built from the lines:

1. Routes (routes_<region>.py ROUTES). Where the books give a vessel another layer than the source has it in, the wrong
   stretch gets points of its own, read off cross sections of this model at the heights given, each with the relation it
   follows. The rest of the line stays as Z-Anatomy drew it. Where only the order of the layers is wrong (a vein under
   the skin that runs beneath a tendon), a rule says what it runs over and under (ORDER), and the line is brought there.
   What the source lacks can be drawn there too (DRAWN: way points of whole lines, of an object of its own or as further
   lines of one the source has); its ends join what they touch.
   A deep vein runs beside its artery: a way may say so instead of giving points for that stretch (beside()), and the vein
   is laid along the finished artery, wall to wall with it, on the side with the most room.
2. Settling. Every line is then moved, no further than needed, until its tube lies outside every bone, nerve and other
   vessel and its centre line outside every muscle and joint capsule that the books do not have it enter
   (routes_<region>.py THROUGH: a muscle for the whole line, between two heights, or round a place).
   Between two muscles that touch, it comes to lie in the cleft between them. A branch follows the vessel it leaves, and
   a vein the vein it drains into, so every junction stays a junction. Thick vessels are settled first, arteries before
   veins; a later one gives way to those already in place.
3. Smoothing. Pushed out of one thing after the other, a line gets bends no vessel has. Where it turns more than BEND
   degrees within a centimetre, it is smoothed and settled again in turns until it runs gently. Bends Z-Anatomy's own
   line has stay, and so do those that routes_<region>.py BENDS names (round the edge of a bone).
   A region's file may ask for more: BEND, its own number of degrees, and STIFF, for courses read off sections point by
   point: small waves, as an error of a millimetre or two in the reading leaves them, are drawn out of the line (smooth()).

The nerves (LAYER=nerve, tools/nerves) go the same way, with a routes_<region>.py of their own. They are built first and
keep out of bones, muscles and one another; the vessels, built after them, give way to them.

Used by build_paths.py:  za, report = planes.settled(za, objects, REGION, WORK)      (objects: clear.objects_of(PARTS))
The check, on the lines that were built (WORK/lines.json), the ones drawn by built.py included:
    LAYER=vessel|nerve REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/planes.py [WORK]
It fails when a vessel or nerve runs inside a muscle or joint it only passes, inside a bone or in another vessel or
nerve, when it has a sharp bend, when a vein that runs beside its artery strays from it, or when one of the textbook
relations in routes_<region>.py does not hold (BESIDE: runs with, ROWS: the order in which the structures of a place lie).
EXCEPT there names what is accepted, with the reason."""
import copy, hashlib, importlib.util, json, os, sys
import numpy as np
from scipy.linalg import solveh_banded
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from surf import FILES, ROOT, Model, arc, even, step01, closest_on_triangles  # noqa: E402
import clear  # noqa: E402
from clear import Bones, lift, STEP  # noqa: E402

LAYER = os.environ.get('LAYER', 'vessel')
HOME = {'vessel': HERE, 'nerve': os.path.join(HERE, '..', 'nerves')}[LAYER]      # (where the layer's routes_<key>.py lie)
KEY = {'lower_limb': 'leg', 'upper_limb': 'arm', 'thorax': 'trunk'}       # region -> routes_<key>.py
MEASURED = {'thorax': ['wall.py', '../trunk_muscles/chest_wall.py'], 'upper_limb': ['fingers.py']}        # (what a routes file measures its lines with)
GAP = 0.0002          # tubes end up 0.2 mm apart
SOFT = 0.0010         # a centre line comes to lie this far outside a muscle, where there is room
STEP_MAX = 0.0008     # no point moves further than this in one round
BEND = 35.0           # degrees a line may turn from the 6 mm before a point to the 6 mm after it (a bend of about 1 cm radius)
STRAPS = ('retinaculum', 'aponeurosis')      # the thin sheets of tendon among the muscles: a tube lies on one, not in its surface
SHARP = 15.0          # the check fails where it turns that much more than it may


def routes_path(region):
    return os.path.join(HOME, f'routes_{KEY.get(region)}.py')


def routes_of(region):
    spec = importlib.util.spec_from_file_location(f'{LAYER}_routes_{region}', routes_path(region))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def kind(obj):
    return 'nerve' if LAYER == 'nerve' else clear.kind(obj)


def short(name):
    """'muscle.soleus_r' -> 'soleus'"""
    name = name.partition('.')[2] or name
    return name[:-2] if name.endswith(('_r', '_l')) else name


class Side:
    """A closed surface that answers fast, for the many rounds of settling: signed distance (negative inside) and the
    direction out, from the nearest triangle's own direction. (Surf.inside, by the winding number, is exact and slow;
    the check at the end uses that one.)"""

    def __init__(self, surf):
        self.s = surf
        n = np.cross(surf.tri[:, 1] - surf.tri[:, 0], surf.tri[:, 2] - surf.tri[:, 0])
        self.n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
        v = np.asarray(surf.mesh.vertices)
        self.lo, self.hi = v.min(0), v.max(0)

    def out(self, P, k=20):
        """(signed distance, unit direction out of the surface) at every point."""
        _, idx = self.s.tree.query(P, k=min(k, len(self.s.tri)))
        n, k = idx.shape
        Q = closest_on_triangles(np.repeat(P, k, axis=0), self.s.tri[idx.ravel()]).reshape(n, k, 3)
        v = P[:, None] - Q
        D = np.linalg.norm(v, axis=2)
        C = np.einsum('ijk,ijk->ij', v, self.n[idx])
        dm = D.min(axis=1)
        C[D > dm[:, None] + 1e-7] = 0                      # (of the triangles that share the nearest point, the one that faces it most)
        r, j = np.arange(n), np.abs(C).argmax(axis=1)
        sign = np.where(C[r, j] < 0, -1.0, 1.0)
        v = v[r, D.argmin(axis=1)] * sign[:, None]
        out = np.where(dm[:, None] > 1e-6, v / np.maximum(dm, 1e-12)[:, None], self.n[idx[r, j]])
        return sign * dm, out


def signed(surf, P):
    """Signed distance (negative inside) for the points of a line, exact: by the winding number, asked once for every
    stretch that stays further from the surface than its points lie apart, since such a stretch cannot change sides."""
    _, d = surf.closest(P)
    gap = np.linalg.norm(np.diff(P, axis=0), axis=1) if len(P) > 1 else np.zeros(0)
    run = np.zeros(len(P), int)
    for i in range(1, len(P)):
        run[i] = run[i - 1] + (not (d[i - 1] + d[i] > gap[i - 1] + 1e-6))
    first = np.unique(run, return_index=True)[1]
    ins = surf.inside(P[first])[run]
    return np.where(ins, -d, d)


strap = lambda name: any(s in name for s in STRAPS)


class World:
    """What the lines of a region have to keep out of."""

    def __init__(self, region):
        f = FILES[region]
        self.bones = Bones(region)
        self.m = Model(f['soft'] + f.get('near_ligaments', []) + f.get('near_muscles', []) + (f.get('nerves', []) if LAYER != 'nerve' else []))
        own = lambda k: not k.endswith('_l')                       # (the region's own side; the left is its mirror image)
        self.muscles = {k: None for k in self.m.g if k.startswith('muscle.') and own(k)}
        self.nerves = {k: None for k in self.m.g if k.startswith('nerve.') and own(k)}
        self.sheets = {k: None for k in self.m.g if k.startswith('lig.interosseous_membrane') and own(k)}
        self.joints = {k: None for k in self.m.g if k.startswith('lig.') and own(k) and any(n in k for n in ('capsule', 'meniscus', 'labrum'))}
        self.passed = getattr(routes_of(region), 'BANDS', None)    # (a region's file may ask for all its ligaments: BANDS)
        self.line = ()                                             # (the line in hand, its names in the source: see way_past)
        own_lig = lambda k: self.passed is not None and k.startswith('lig.') and own(k) and k not in self.sheets
        self.bands = {k: None for k in self.m.g if own_lig(k) and k not in self.joints}
        self.around = {**self.muscles, **self.joints, **self.bands}        # (what a line passes on the outside of, unless THROUGH names it)
        self.ligaments = {k for k in self.around if own_lig(k)}
        self.edges = {k for k in self.ligaments if self.passed.get(short(k), 0) is None}       # (BANDS: ligament -> None: lines pass round its edge)
        self.firm = {k for k in self.around if strap(k)} | self.ligaments  # (a tube lies on one, not in its surface)
        self.bone = {k: None for k in self.bones.m.g if own(k)}
        self.box = {k: (np.asarray(g.vertices).min(0), np.asarray(g.vertices).max(0)) for g_ in (self.m.g, self.bones.m.g) for k, g in g_.items()}

    def side(self, name):
        for d in (self.muscles, self.nerves, self.sheets, self.joints, self.bands, self.bone):
            if name in d:
                if d[name] is None:
                    d[name] = Side((self.bones.m if d is self.bone else self.m)(name))
                return d[name]
        raise KeyError(name)

    def way_past(self, name):
        """The side on which the routes file wants this ligament passed, by the line in hand or by all lines; None: it names none."""
        for k in [(line, short(name)) for line in self.line] + [short(name)]:
            if self.passed.get(k) is not None:
                return np.array(self.passed[k], float) / np.linalg.norm(self.passed[k])
        return None

    def near(self, names, P, pad):
        """The names whose box the line comes into, with the points that do."""
        out = []
        for k in names:
            lo, hi = self.box[k]
            sel = np.where(np.all((P >= lo - pad) & (P <= hi + pad), axis=1))[0]
            if len(sel):
                out.append((k, sel))
        return out


def spline(ctrl, step=STEP):
    """Catmull-Rom (centripetal, so unevenly spaced points make no loops) through the control points."""
    P = np.asarray(ctrl, float)
    if len(P) == 2:
        return even(P, step)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p = P[i - 1:i + 3]
        t = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-6) ** 0.5)])
        u = np.linspace(t[1], t[2], max(2, int(np.linalg.norm(p[2] - p[1]) / step * 2)), endpoint=False)[:, None]
        a = [((t[j + 1] - u) * p[j] + (u - t[j]) * p[j + 1]) / (t[j + 1] - t[j]) for j in range(3)]
        b = [((t[j + 2] - u) * a[j] + (u - t[j]) * a[j + 1]) / (t[j + 2] - t[j]) for j in range(2)]
        out.append(((t[2] - u) * b[0] + (u - t[1]) * b[1]) / (t[2] - t[1]))
    return even(np.vstack(out + [P[-2][None]]), step)


def smooth(P, stiff):
    """The gentlest line near P (points 1 mm apart), its ends where they were: waves of less than about 2 cm go, longer
    ones stay. stiff: how strongly (routes file STIFF; 200 halves a wave of 25 mm, one of 40 mm keeps nine tenths)."""
    n = len(P)
    if not stiff or n < 12:
        return P
    band = np.zeros((3, n))                                # (I + stiff * D'D, D: second differences; symmetric, upper bands)
    for i in range(n - 2):
        for a, x in enumerate((1.0, -2.0, 1.0)):
            for b, y in enumerate((1.0, -2.0, 1.0)):
                if b >= a:
                    band[2 - (b - a), i + b] += stiff * x * y
    held = np.ones(n)
    held[[0, -1]] = 1e6
    band[2] += held
    return solveh_banded(band, P * held[:, None])


def routed(P0, way, stiff=0):
    """The line P0 with its wrong stretch led through the points of `way`; returns the new line and, for every point of
    P0, its place on it (a fraction index), so that branches and thickness go along.
    The stretch runs from the point of P0 nearest the way's first point to the one nearest its last; `way` may start with
    'start' or end with 'end' where it goes right to the line's end. The line keeps 12 mm free on either side to swing
    over."""
    way = list(way)
    head, tail = way[0] == 'start', way[-1] == 'end'
    W = np.array([w for w in way if not isinstance(w, str)], float)
    d0, d1 = (np.linalg.norm(P0 - p, axis=1) for p in (W[0], W[-1]))
    if head or tail:                                       # (the way is written in the direction the line is drawn in)
        i0, i1 = (0 if head else int(d0.argmin())), (len(P0) - 1 if tail else int(d1.argmin()))
    else:
        i0, i1 = int(d0.argmin()), int(d1.argmin())
    if i0 > i1:
        W, i0, i1 = W[::-1], i1, i0
    lead = 12
    a, b = max(0, i0 - lead), min(len(P0) - 1, i1 + lead)
    ctrl, at = [], []                                      # (control points; the index on P0 each stands for, or None)
    if not head:
        for i in list(range(0, a, 8)) + ([a] if i0 > 0 else []):
            ctrl.append(P0[i]); at.append(i)
    n0 = len(ctrl)
    ctrl += list(W); at += [None] * len(W)
    n1 = len(ctrl)
    if not tail:
        for i in ([b] if i1 < len(P0) - 1 else []) + list(range(b + 8, len(P0) - 1, 8)) + ([len(P0) - 1] if b < len(P0) - 1 else []):
            ctrl.append(P0[i]); at.append(i)
    at[n0], at[n1 - 1] = i0, i1
    Q = even(smooth(spline(ctrl), stiff), STEP)
    j, jj = 0, []                                          # (where each control point lies on the new line, in order)
    for c in ctrl:
        j += int(np.linalg.norm(Q[j:] - c, axis=1)[:max(20, int(3e3 * np.linalg.norm(np.asarray(c) - Q[j])) + 5)].argmin())
        jj.append(j)
    known = [(o, k) for o, k in zip(at, jj) if o is not None]
    xs, ys = zip(*known)
    return Q, np.interp(np.arange(len(P0)), xs, ys)


def through(routes, names, muscle, P):
    """At which of the points P a vessel (its lines and objects: names) may run inside a muscle (routes THROUGH: the muscle, or
    (muscle, height, height), or (muscle, place, mm around it))."""
    out = np.zeros(len(P), bool)
    for n in names:
        for m in routes.THROUGH.get(n, routes.THROUGH.get(n.partition('#')[0], ())):
            m, a, b = (m, np.inf, -np.inf) if isinstance(m, str) else m
            if m not in ('*', muscle):
                continue
            if isinstance(a, tuple):
                out |= np.linalg.norm(P - np.array(a), axis=1) < b / 1000
            else:
                out |= (P[:, 1] <= max(a, b)) & (P[:, 1] >= min(a, b))
    return out


def eased(E, n, w=None):
    """Values along a line, spread over their neighbours. The ends keep theirs; an end that joins nothing (w = 1 there)
    goes along with the point next to it."""
    E = E.copy()
    for _ in range(n):
        E[1:-1] = 0.25 * E[:-2] + 0.5 * E[1:-1] + 0.25 * E[2:]
        if w is not None and w[0] == 1:
            E[0] = E[1]
        if w is not None and w[-1] == 1:
            E[-1] = E[-2]
    return E


def off_bones(world, P):
    """For every point, the direction away from the bone nearest to it."""
    U, best = np.zeros_like(P), np.full(len(P), np.inf)
    for b, at in world.near(world.bone, P, 0.03):
        q, d = world.bones.m(b).closest(P[at])
        m = d < best[at]
        v = (P[at] - q) * np.sign(signed(world.bones.m(b), P[at]))[:, None]
        U[at[m]], best[at[m]] = v[m], d[m]
    return U / np.maximum(np.linalg.norm(U, axis=1), 1e-9)[:, None]


class Keep:
    """One structure a line keeps out of. It is asked only about the points that can have come near it since the last
    time (a point that lay 9 mm away and has moved 2 mm since need not be asked). A point that has moved 2 mm is also no
    more than 2 mm nearer or deeper than it was: that finds the few answers of Side.out with the wrong sign."""

    def __init__(self, world, name, sel, clearance, weight):
        self.side, self.sel, self.c, self.w = world.side(name), sel, clearance[sel], weight
        self.sd, self.at = np.zeros(len(sel)), None

    def need(self, P):
        p = P[self.sel]
        first = self.at is None
        moved = None if first else np.linalg.norm(p - self.at, axis=1)
        ask = np.arange(len(p)) if first else np.where(self.sd - moved < self.c)[0]
        if not len(ask):
            return None
        d, n = self.side.out(p[ask])
        if first:                                         # (the first answer is the exact one)
            wrong = np.where(signed(self.side.s, p) * d < 0)[0]
        else:
            was, m = self.sd[ask], moved[ask] + 3e-4
            wrong = np.where((np.abs(d - was) > m) & (np.abs(-d - was) <= m))[0]
        d[wrong] *= -1
        n[wrong] *= -1
        if first:
            self.at = p.copy()
        self.sd[ask], self.at[ask] = d, p[ask]
        return self.sel[ask], self.w * self.way_out(ask, d, n) * np.clip(self.c[ask] - d, 0, None)[:, None]

    def way_out(self, ask, d, n):
        return n


class Band(Keep):
    """A ligament or a joint capsule: thin, so the nearest way out of it may lead to its wrong side, onto the bone. A line
    passes it on the side away from the bones, or on the one that the routes file names (BANDS: ligament -> direction, or
    (line, ligament) -> direction). BANDS: ligament -> None: lines go round its edge, from the one side to the other (the nerves
    and vessels of the buttock over the sacrospinous ligament); there the nearest way out is the right one."""

    def __init__(self, world, name, sel, clearance, weight, S):
        super().__init__(world, name, sel, clearance, weight)
        side = world.way_past(name)
        self.named, self.edge = side is not None, name in world.edges and side is None
        self.way = None if self.edge else np.repeat(side[None], len(sel), axis=0) if self.named else off_bones(world, S[sel])

    def way_out(self, ask, d, n):
        if self.edge:
            return n
        way = self.way[ask]
        along = np.einsum('ij,ij->i', n, way)
        return np.where(((along < 0) & (d < 0) | self.named & (along < -0.3))[:, None], way, n)


def cross(a, b):
    return np.stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2], a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], axis=1)


def hits(surf, Q, U, far):
    """For every ray from Q along U, no longer than `far`: where it meets the surface, in order."""
    out = [np.zeros(0)] * len(Q)
    ends = np.vstack([Q, Q + far * U])
    tri = surf.tri                                                         # (none longer than 4 mm)
    tri = tri[np.all(tri.max(axis=1) > ends.min(0), axis=1) & np.all(tri.min(axis=1) < ends.max(0), axis=1)]
    if not len(tri):
        return out
    mid = tri.mean(axis=1)
    for i, (q, u) in enumerate(zip(Q, U)):
        v = mid - q
        along = v @ u
        t3 = tri[np.einsum('ij,ij->i', v, v) - along * along < 0.0041 ** 2]
        if not len(t3):
            continue
        a, e1, e2 = t3[:, 0], t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]     # (Moeller and Trumbore)
        h = cross(np.broadcast_to(u, e2.shape), e2)
        det = np.einsum('ij,ij->i', e1, h)
        f = 1 / np.where(np.abs(det) > 1e-16, det, np.inf)
        s = q - a
        x = f * np.einsum('ij,ij->i', s, h)
        g = cross(s, e1)
        y, t = f * (g @ u), f * np.einsum('ij,ij->i', e2, g)
        out[i] = np.sort(t[(x >= -1e-9) & (y >= -1e-9) & (x + y <= 1 + 1e-9) & (t > 0) & (t < far)])
    return out


def crossings(surf, Q, U, far):
    """For every ray from Q along U: where it first and last meets the surface (inf, -inf: never)."""
    T = hits(surf, Q, U, far)
    return np.array([t[0] if len(t) else np.inf for t in T]), np.array([t[-1] if len(t) else -np.inf for t in T])


COVER = 0.008         # so far above a line a ligament is looked for that lies over it


def beneath(world, name, P):
    """For the points P that lie in a ligament or a joint capsule, or between it and the bones: the way out, and how far out
    its outer face is (-inf: it does not lie over this point)."""
    side, surf = world.way_past(name), world.m(name)
    if side is None and name in world.edges:               # (it has no outer side: they go round its edge)
        return np.zeros_like(P), np.full(len(P), -np.inf)
    U = off_bones(world, P) if side is None else np.repeat(side[None], len(P), axis=0)
    T, inside = hits(surf, P, U, COVER), signed(surf, P) < 0
    out = np.array([-np.inf if not len(t) else t[0] if i or len(t) == 1 else t[1] for t, i in zip(T, inside)])
    met = np.where(np.isfinite(out) & ~inside)[0]
    if side is None and len(met):                          # (not one of the next bone, which the ray meets from its outer face)
        V = off_bones(world, P[met] + np.array([T[i][0] for i in met])[:, None] * U[met])
        out[met[np.einsum('ij,ij->i', V, U[met]) < 0.2]] = -np.inf
    return U, out


def pierced(surf, P, sel):
    """Where the middle line P goes straight through a surface, from one of the points `sel` to the next."""
    i = sel[sel < len(P) - 1]
    v = P[i + 1] - P[i]
    far = np.maximum(np.linalg.norm(v, axis=1), 1e-9)
    return P[[j for j, t, l in zip(i, hits(surf, P[i], v / far[:, None], 2 * STEP), far) if len(t) and t[0] <= l]] if len(i) else P[:0]


def over(world, S, R, w, soft):
    """The line brought out from beneath the ligaments and joint capsules, onto their outer face; the move runs out along it."""
    S = S.copy()
    for _ in range(8):
        lo, W = np.zeros(len(S)), np.zeros_like(S)
        for k, sel in soft(world.near(world.ligaments, S, COVER), S):
            U, out = beneath(world, k, S[sel])
            need = out + R[sel] + GAP
            m = np.isfinite(need) & (need > lo[sel])
            lo[sel[m]], W[sel[m]] = need[m], U[m]
        lo *= w
        if lo.max() < 2e-4:
            break
        W = eased(W, 30)
        W /= np.maximum(np.linalg.norm(W, axis=1), 1e-9)[:, None]
        E = lo
        for _ in range(10):
            E = np.maximum(eased(E, 12), lo)
        S += (eased(E, 2) * w)[:, None] * W
    return S


REACH = 0.030         # how far from a vessel, to either side, the muscles it runs over or under are looked for


def order_of(world, S, rule):
    """For the points of a line that a rule of routes_<region>.py ORDER speaks of: their numbers, the direction to the
    skin, and for every structure the rule names, met along that direction: (name, 'over' | 'under' | 'bone', where it
    begins, where it ends), 0 = where the point is now."""
    y0, y1 = rule.get('y', (-np.inf, np.inf))
    sel = np.where((S[:, 1] >= y0) & (S[:, 1] <= y1))[0]
    P = S[sel]
    if not len(P):
        return sel, P, []
    if rule['skin'] == 'bone':                             # (away from the nearest bone)
        U, best = np.zeros_like(P), np.full(len(P), np.inf)
        for b, at in world.near(world.bone, P, 0.06):
            q, d = world.bones.m(b).closest(P[at])
            m = d < best[at]
            v = (P[at] - q) * np.sign(signed(world.bones.m(b), P[at]))[:, None]
            U[at[m]], best[at[m]] = v[m], d[m]
        U /= np.maximum(np.linalg.norm(U, axis=1), 1e-9)[:, None]
        U = eased(U, 40)
    else:
        U = np.repeat(np.array([rule['skin']], float), len(P), axis=0)
    U /= np.linalg.norm(U, axis=1)[:, None]
    Q = P - REACH * U
    ends = np.vstack([Q, Q + 2 * REACH * U])
    out = []
    for how, group in (('over', world.muscles), ('under', world.muscles), ('bone', world.bone)):
        for k in group:
            if how != 'bone' and (short(k) in rule.get('but', ()) or rule.get(how) != '*' and short(k) not in (rule.get(how) or ())):
                continue
            if np.any(world.box[k][0] > ends.max(0)) or np.any(world.box[k][1] < ends.min(0)):
                continue
            first, last = crossings((world.bones.m if how == 'bone' else world.m)(k), Q, U, 2 * REACH)
            if np.isfinite(first).any():
                out.append((k, how, first - REACH, last - REACH))
    return sel, U, out


def laid(world, S, R, w, rule):
    """The line brought to the skin side of the bones and of the muscles it runs over, and to the bone side of those it
    runs under. Where there is no room between the two it stays off the bone."""
    sel, U, met = order_of(world, S, rule)
    if not met:
        return S
    none = np.full(len(sel), -np.inf)
    top = lambda kind: np.max([last for _, how, _, last in met if how == kind] + [none], axis=0) + R[sel] + GAP
    bone, lo = top('bone'), top('over')
    hi = np.min([first for _, how, first, _ in met if how == 'under'] + [-none], axis=0) - R[sel] - GAP
    tight = lo > hi                                                                              # (no room: in the middle)
    lo[tight] = hi[tight] = 0.5 * (lo[tight] + hi[tight])
    lo = np.maximum(lo, bone)
    hi = np.maximum(lo, hi)
    fit = lambda e: np.clip(e, lo, hi)
    E = fit(np.zeros(len(sel)))
    ends = np.zeros(len(sel))                              # (only where the rule reaches a free end of the line)
    ends[0], ends[-1] = w[0] * (sel[0] == 0), w[-1] * (sel[-1] == len(S) - 1)
    for _ in range(10):
        E = fit(eased(E, 12, ends))
    out = S.copy()
    out[sel] += (eased(E, 2, ends) * w[sel])[:, None] * U
    return out


def turns(P, reach=6):
    """For every point, the angle in degrees between the `reach` mm of the line before it and the `reach` mm after it."""
    i = np.arange(len(P))
    a, b = P - P[np.maximum(i - reach, 0)], P[np.minimum(i + reach, len(P) - 1)] - P
    c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
    out = np.degrees(np.arccos(np.clip(c, -1, 1)))
    out[:3] = out[-3:] = 0
    return out


def around(v, n):
    """The largest value within n points to either side."""
    return np.array([v[max(0, i - n):i + n + 1].max() for i in range(len(v))])


def fair(world, P, R, w, limit, soft, tubes, slack=0.0, tries=25):
    """The line without kinks. Where it turns more sharply than `limit` allows (degrees, per point), the stretch around is
    smoothed a little and what holds the line pushes it out again, until it turns gently enough or nothing changes.
    slack: how far (metres) its centre line may then dip into a muscle it passes."""
    P, i = P.copy(), 0
    hot = turns(P) > limit
    while i < len(P):
        if not hot[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(P) and hot[j + 1:j + 26].any():
            j += 1
        a, b = max(0, i - 25), min(len(P), j + 26)                         # (a window of 25 mm to either side)
        i = b
        sel = slice(a, b)
        n = np.arange(a, b)
        free = w[sel] * (step01((n - a) / 8) if a else 1) * (step01((b - 1 - n) / 8) if b < len(P) else 1)
        Q, best = P[sel].copy(), None
        near = [(T, Rt, own[sel]) for T, Rt, own in tubes
                if not (np.any(T.mins - 0.02 > Q.max(0)) or np.any(T.maxes + 0.02 < Q.min(0)))]
        push = pusher(world, Q, R[sel], free, soft, near, slack)
        for _ in range(tries):
            over = np.clip(turns(Q) - limit[sel], 0, None)
            if best is None or over.sum() < 0.98 * best[0]:
                best = (over.sum(), Q.copy(), 0)
            else:
                best = (best[0], best[1], best[2] + 1)
            if not over.any() or best[2] > 6:
                break
            k = eased(around(np.where(over > 0, np.clip(over / 15, 0.3, 1), 0), 9), 6) * free
            Q = push(Q + k[:, None] * (eased(Q, 10) - Q), 8)
        P[sel] = best[1]
    return P


def taut(world, P, R, w, soft, tubes, stiff):
    """The line P without its small waves (smooth()), laid over or under what it then runs into. Smoothed and pushed in turns,
    the move spreads along the line: it passes a nerve or another vessel in one wide bend, not with a hump. Between two things
    that hold it, a muscle gives way first."""
    A = smooth(P, stiff)
    push = pusher(world, A, R, w, soft, tubes, slack=0.002, muscle=0.15)
    Q = A
    for _ in range(12):
        Q = push(A + smooth(Q - A, stiff), 6)
    return lift(world.bones, Q, R, w)


def relax(world, S, R, w, soft, tubes, limit):
    """The line S moved until nothing it may not lie in holds it, and until it runs without kinks."""
    P = pusher(world, S, R, w, soft, tubes)(S, 30)
    P = fair(world, P, R, w, limit, soft, tubes)
    P = fair(world, P, R, w, limit, soft, tubes, slack=0.002)              # (a muscle's surface is not known to the millimetre)
    return lift(world.bones, P, R, w)


def across(P, at, D):
    """The moves D of the points P[at] out of something thin, turned sideways where the line crosses it. The shortest way out
    of a nerve or a vessel that crosses the line points along the line itself for most of the points: that would only shift
    them on it. They all go the way the line passes it, over it or under it."""
    t = np.gradient(P, axis=0)[at]
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    U, size, out = D - (D * t).sum(1)[:, None] * t, np.linalg.norm(D, axis=1), D.copy()
    for r in np.split(np.arange(len(at)), np.where(np.diff(at) > 1)[0] + 1):
        way = U[r].sum(axis=0)
        if np.linalg.norm(way) < 1e-9:                     # (it only ends against it)
            continue
        way = way - (t[r] @ way)[:, None] * t[r]
        u = np.where((np.linalg.norm(U[r], axis=1) > 0.5 * size[r])[:, None], U[r], way)
        out[r] = u / np.maximum(np.linalg.norm(u, axis=1), 1e-12)[:, None] * size[r][:, None]
    return out


def pusher(world, S, R, w, soft, tubes, slack=0.0, muscle=0.5):
    """push(S, rounds): the line S moved until nothing it may not lie in holds it; the move is spread along the line.
    slack: how far its centre line may lie in a muscle, muscle: how strongly the muscles hold it."""
    pad = 0.012                                           # (nothing further away than this is met)
    near = list(soft(world.near(world.around, S, pad), S))
    keep = [Band(world, k, sel, R + GAP, 0.7, S) for k, sel in near if k in world.ligaments]
    keep += [Keep(world, k, sel, *((R + GAP, 0.7) if k in world.firm else (np.minimum(R, SOFT) - slack, muscle))) for k, sel in near if k not in world.ligaments]
    thin = [Keep(world, k, sel, R + GAP, 0.7) for k, sel in world.near(world.nerves, S, pad)]
    keep += [Keep(world, k, sel, R, 0.5) for k, sel in world.near(world.sheets, S, pad)]
    bones = [Keep(world, k, sel, R + GAP, 1.0) for k, sel in world.near(world.bone, S, pad)]
    return lambda P, rounds: _push(P, R, w, keep, thin, bones, tubes, rounds)


def _push(S, R, w, keep, thin, bones, tubes, rounds):
    E = np.zeros_like(S)
    for _ in range(rounds):
        P, D = S + E, np.zeros_like(S)
        for k in keep:
            r = k.need(P)
            if r is not None:
                D[r[0]] += r[1]
        for k in thin:
            r = k.need(P)
            if r is not None:
                hit = np.where(np.any(r[1] != 0, axis=1))[0]
                if len(hit):
                    D[r[0][hit]] += across(P, r[0][hit], r[1][hit])
        for T, Rt, own in tubes:                          # (vessels already in place; `own`: near a shared junction)
            d, i = T.query(P, distance_upper_bound=R.max() + Rt.max() + GAP)
            hit = np.where(np.isfinite(d) & ~own)[0]
            if len(hit):
                need = R[hit] + Rt[i[hit]] + GAP - d[hit]
                v = P[hit] - T.data[i[hit]]
                far = np.linalg.norm(v, axis=1)
                v = np.where(far[:, None] > 1e-6, v / np.maximum(far, 1e-9)[:, None], [0.0, 0.0, -1.0])
                met = need > 0
                if met.any():
                    D[hit[met]] += across(P, hit[met], 0.7 * v[met] * need[met][:, None])
        D *= w[:, None]
        n = np.linalg.norm(D, axis=1)
        D *= np.minimum(1, STEP_MAX / np.maximum(n, 1e-12))[:, None]
        new = eased(E + D, 1, w)
        for k in bones:
            r = k.need(S + new)
            if r is not None:
                new[r[0]] += r[1] * w[r[0]][:, None]
        still = np.abs(new - E).max() < 4e-5
        E = new
        if still:
            break
    return S + eased(E, 2, w)


def stretch(P, a, b):
    """The indices of the line P from its point nearest a to the one nearest b, in that order."""
    i, j = (int(np.linalg.norm(P - np.array(p, float), axis=1).argmin()) for p in (a, b))
    return np.arange(i, j + 1) if i <= j else np.arange(i, j - 1, -1)


STATION, SIDES, TURN = 5, 24, 0.6       # beside(): mm between two places it looks at, sides tried at each, price of a change of side


def beside(world, A, RA, r, soft, tubes, sides=()):
    """Way points for a vein along the artery A (points about 1 mm apart, in the direction of the vein; RA, r: their radii
    there): wall to wall with the artery, on the side with the most room.
    At every place the vein is tried on all sides of the artery; what it would have to be pushed out of, squared, is the
    price of that side, and changing sides costs something too. The cheapest way through all places is taken.
    sides: [((y, y), direction), ...] the side the books name, for the places between these heights."""
    at = np.unique(np.round(np.linspace(0, len(A) - 1, max(2, int(np.ceil((len(A) - 1) / STATION)) + 1))).astype(int))
    T = A[np.minimum(at + 4, len(A) - 1)] - A[np.maximum(at - 4, 0)]
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = [np.cross(T[0], [0, 0, 1.0] if abs(T[0, 2]) < 0.9 else [1.0, 0, 0])]
    for t in T[1:]:
        N.append(N[-1] - (N[-1] @ t) * t)                                  # (carried along without twisting)
    N = np.array(N) / np.linalg.norm(N, axis=1)[:, None]
    B = np.cross(T, N)
    off = RA[at] + r[at] + 2 * GAP
    turn = lambda a: np.cos(a)[..., None] * N[:, None] + np.sin(a)[..., None] * B[:, None]
    ang = np.arange(SIDES) * 2 * np.pi / SIDES
    U = turn(np.repeat(ang[None], len(at), axis=0))                        # (place, side, xyz)
    P = (A[at][:, None] + off[:, None, None] * U).reshape(-1, 3)
    R, price = np.repeat(r[at], SIDES), np.zeros(len(P))

    def held(name, sel, need):
        price[sel] += np.clip(1000 * (need - signed(world.side(name).s, P[sel])), 0, None) ** 2
    pad = float(R.max()) + 0.001
    for k, sel in soft(world.near(world.around, P, pad), P):
        held(k, sel, R[sel] + GAP if k in world.firm else np.minimum(R[sel], SOFT))
    for group, gap in ((world.nerves, GAP), (world.sheets, 0.0), (world.bone, GAP)):
        for k, sel in world.near(group, P, pad):
            held(k, sel, R[sel] + gap)
    for tree, Rt in tubes:
        d, i = tree.query(P, distance_upper_bound=float(R.max() + Rt.max()) + GAP)
        hit = np.where(np.isfinite(d))[0]
        price[hit] += np.clip(1000 * (R[hit] + Rt[i[hit]] + GAP - d[hit]), 0, None) ** 2
    price = price.reshape(len(at), SIDES)
    for (y0, y1), towards in sides:
        there = (A[at, 1] <= max(y0, y1)) & (A[at, 1] >= min(y0, y1))
        u = np.asarray(towards, float) / np.linalg.norm(towards)
        price[there] += 6.0 * (1 - U[there] @ u)
    step = np.abs(np.arange(SIDES)[:, None] - np.arange(SIDES)[None])
    change = TURN * np.minimum(step, SIDES - step) ** 2
    best, back = price[0], []
    for c in price[1:]:
        way = best[:, None] + change
        back.append(way.argmin(axis=0))
        best = way.min(axis=0) + c
    side = [int(best.argmin())]
    for b in back[::-1]:
        side.append(int(b[side[-1]]))
    a = eased(np.unwrap(ang[side[::-1]]), 2)
    return A[at] + off[:, None] * turn(a[:, None])[:, 0]


def bends(routes, l, S):
    """How sharply each point of the line S may turn: BEND, more where Z-Anatomy's own line turns more and was kept, and
    where the routes file says that the structure bends (BENDS: line, height or place, degrees, reason)."""
    gentle = getattr(routes, 'GENTLE', {}).get(f"{l['obj']}#{l['k']}")
    limit = np.full(len(S), gentle or getattr(routes, 'BEND', BEND))      # (a region's file may ask for gentler lines)
    if not l.get('drawn'):
        own = around(turns(l['P0']), 6) * l['kept']
        limit = np.maximum(limit, np.interp(np.arange(len(S)), l['map'], own) + 5)
    for name, at, reach, most, _ in getattr(routes, 'BENDS', []):
        if name in (l['obj'], f"{l['obj']}#{l['k']}"):
            limit[np.linalg.norm(S - np.array(at), axis=1) < reach / 1000] = most
    return limit


def junctions(L):
    """Which end of a line sits on which other line, found on Z-Anatomy's own lines:
    l['ends'][0 or the last index] = (number of the other line, the point of it).
    An end on another line's length follows that line; of two ends that meet, the thinner line's follows the thicker's."""
    owner = np.concatenate([np.column_stack([np.full(len(l['P0']), i), np.arange(len(l['P0']))]) for i, l in enumerate(L)])
    tree = cKDTree(np.concatenate([l['P0'] for l in L]))
    for i, l in enumerate(L):
        for e in (0, len(l['P0']) - 1):
            p, near = l['P0'][e], {}
            for c in tree.query_ball_point(p, 0.008):                    # (the nearest point of every other line)
                m, j = int(owner[c][0]), int(owner[c][1])
                d = float(np.linalg.norm(L[m]['P0'][j] - p))
                if m != i and L[m]['kind'] == l['kind'] and (m not in near or d < near[m][0]):
                    near[m] = (d, j)
            best = None
            for m, (d, j) in near.items():
                o = L[m]
                if d > max(0.001, o['R0'][j] + min(l['R0'][e], 0.001) + 0.0003):
                    continue
                inner = min(j, len(o['P0']) - 1 - j) * STEP > 0.0025
                if not inner and o['rank'] < l['rank']:
                    continue
                if best is None or (inner, -d) > best[0]:
                    best = ((inner, -d), m, j)
            if best:
                l['ends'][e] = (best[1], best[2])


def settle(za, objects, region, log=None):
    routes, world = routes_of(region), World(region)
    stiff = getattr(routes, 'STIFF', 0)
    L = []
    for obj in objects:
        for k, line in enumerate(za[obj]['lines']):
            a = np.asarray(line, float)
            if len(a) < 2:
                continue
            P0 = even(a[:, :3], STEP)
            L.append({'obj': obj, 'k': k, 'kind': kind(obj), 'P0': P0, 'R0': np.interp(arc(P0), arc(a), a[:, 3]),
                      'len': float(arc(a)[-1]), 'ends': {}})
    for l in L:
        l['rank'] = (l['kind'] == 'artery', float(l['R0'].max()), l['len'], l['obj'], l['k'])
    if L:
        junctions(L)
    for n, (name, d) in enumerate(getattr(routes, 'DRAWN', {}).items()):  # (lines the source lacks: they come last, in this order)
        for k, way in enumerate(d['lines'], len(za[name]['lines']) if name in za else 0):
            Q = spline([q for p in way for q in ([q for _, a, b in p['beside'] for q in (a, b)] if isinstance(p, dict) else [p])])
            r = np.atleast_1d(d.get('r', 0.0005))                         # (one radius, or those of its start and its end)
            L.append({'obj': name, 'k': k, 'kind': kind(name), 'P0': Q, 'R0': np.linspace(r[0], r[-1], len(Q)), 'len': float(arc(Q)[-1]),
                      'ends': {}, 'rank': (False, -1.0, float(-n), name, -k), 'drawn': True})
            if any(isinstance(p, dict) for p in way):
                L[-1]['waits'] = way
    number = {f"{l['obj']}#{l['k']}": i for i, l in enumerate(L)}
    used = set()

    def loose_ends(l, way):
        """Where a way says that the line ends, it joins its parent there, or not at all."""
        led = [p for p in way if not isinstance(p, str)]
        for e, p in (('start', led[0]), ('end', led[-1])):
            if e in way and e not in l['on']:
                l['on'][e] = np.array(p, float)
                l['loose'].add(e)
    for l in L:
        name = f"{l['obj']}#{l['k']}"
        l['on'], l['loose'], l['Q'], l['map'], widest = {}, set(), l['P0'].copy(), np.arange(len(l['P0']), dtype=float), np.inf
        for key in (name, name + '+'):                                   # ("<line>+": a second stretch of the same line)
            way = routes.ROUTES.get(key)
            if way:
                used.add(key)
                for e, p in way.get('on', {}).items():                   # (an end that joins its parent elsewhere, or another one)
                    if isinstance(p[0], str):
                        l['ends'][0 if e == 'start' else len(l['P0']) - 1] = (number[p[0]], 0)
                        p = p[1]
                    l['on'][e] = np.array(p, float)
                widest = min(widest, way.get('r', np.inf))
                if any(isinstance(p, dict) for p in way['way']):         # (along an artery that is not in its place yet)
                    l['waits'] = way['way']
                    continue
                loose_ends(l, way['way'])
                l['Q'], step = routed(l['Q'], way['way'], stiff)
                l['map'] = np.interp(l['map'], np.arange(len(step)), step)
        l['routed'], l['widest'] = name in used, widest
        i = np.round(np.clip(l['map'], 0, len(l['Q']) - 1)).astype(int)
        l['kept'] = np.linalg.norm(l['Q'][i] - l['P0'], axis=1) < 5e-4      # (where the route left Z-Anatomy's line as it was)
        l['R'] = np.minimum(np.interp(np.arange(len(l['Q'])), l['map'], l['R0']), widest)
    missing = [n for n in routes.ROUTES if n not in used]
    if missing:
        raise SystemExit(f'{routes_path(region)} names lines that no part uses: {missing}')
    # hosts first, then by rank
    order, seen = [], set()

    def visit(i, stack=()):
        if i in seen or i in stack:
            return
        for m, _ in L[i]['ends'].values():
            visit(m, stack + (i,))
        seen.add(i)
        order.append(i)
    for i in sorted(range(len(L)), key=lambda i: L[i]['rank'], reverse=True):
        visit(i)

    def along(l, way):
        """The way with every {'beside': [(artery line, from, to), ...], 'side': [...]} in it turned into points."""
        out, name = [], f"{l['obj']}#{l['k']}"
        for p in way:
            if not isinstance(p, dict):
                out.append(p)
                continue
            A, RA, arteries = [], [], []
            for art, a, b in p['beside']:
                o = L[number[art]]
                if 'P' not in o:
                    raise SystemExit(f'{name} runs beside {art}, which is not in its place yet')
                j = stretch(o['P'], a, b)
                A.append(o['P'][j]); RA.append(o['R'][j]); arteries.append(number[art])
            A, RA = np.vstack(A), np.concatenate(RA)
            r = np.interp(np.linspace(0, 1, len(A)), np.linspace(0, 1, len(l['R0'])), np.minimum(l['R0'], l['widest']))
            world.line = (name,)
            soft = lambda near, S: ((k, s) for k, sel in near for s in [sel[~through(routes, [name], short(k), S[sel])]] if len(s))
            pad = 0.012
            tubes = [(cKDTree(o['P']), o['R']) for m, o in enumerate(L) if 'P' in o and m not in arteries
                     and not (np.any(o['P'].min(0) - pad > A.max(0)) or np.any(o['P'].max(0) + pad < A.min(0)))]
            out += [tuple(q) for q in beside(world, A, RA, r, soft, tubes, p.get('side', ()))]
        return out

    def led_along(l):
        """The course of a line that waited for its artery."""
        way = along(l, l['waits'])
        if l.get('drawn'):
            l['Q'] = even(smooth(spline(way), stiff), STEP)
            l['P0'], l['R0'] = l['Q'].copy(), np.linspace(l['R0'][0], l['R0'][-1], len(l['Q']))
            l['len'], l['map'], l['R'] = float(arc(l['Q'])[-1]), np.arange(len(l['Q']), dtype=float), l['R0']
            return
        loose_ends(l, way)
        l['Q'], l['map'] = routed(l['P0'], way, stiff)
        l['kept'] = np.zeros(len(l['P0']), bool)
        l['R'] = np.minimum(np.interp(np.arange(len(l['Q'])), l['map'], l['R0']), l['widest'])

    place, report = {}, {}
    for i in order:
        l = L[i]
        if 'waits' in l:
            led_along(l)
        if l.get('drawn'):                                               # (what its ends touch, of all that is in place)
            for e in (0, len(l['Q']) - 1):
                near = [(float(d.min()), m, int(d.argmin())) for m, o in enumerate(L) if 'P' in o and o['kind'] == l['kind']
                        for d in [np.linalg.norm(o['P'] - l['Q'][e], axis=1)]]
                near = [(d, m, j) for d, m, j in near if d < 0.002 + L[m]['R'][min(j, len(L[m]['R']) - 1)]]
                if near:
                    l['ends'][e] = min(near)[1:]
        S, R, n = l['Q'].copy(), l['R'], len(l['Q'])
        w = np.ones(n)
        joints = {}
        for e, (m, j) in l['ends'].items():
            o, last = L[m], e != 0
            if 'waits' in o and 'P' not in o:                            # (that one will join this line, not the other way round)
                continue
            E = -1 if last else 0
            host = o['P'] if 'P' in o else o['Q']
            hj = j if l.get('drawn') else float(o['map'][j])
            key = 'end' if last else 'start'
            if key in l['on']:
                d = np.linalg.norm(host - l['on'][key], axis=1)
                h = int(d.argmin())
                if key in l['loose'] and d[h] > float(o['R'][min(h, len(o['R']) - 1)]) + 0.005:
                    continue
                target = host[h]
            else:
                h = int(round(hj))
                off = l['Q'][e] - host[h] if l.get('drawn') else l['P0'][e] - o['P0'][j]      # (where on the host it sat, no further out than its wall)
                target = host[h] + off * min(1.0, 0.6 * o['R'][h] / max(float(np.linalg.norm(off)), 1e-9))
            joints[m] = h
            s = arc(S)
            s = s if not last else s[-1] - s
            J = target - S[E]
            shift = float(np.linalg.norm(J))
            S = S + J[None] * step01(1 - s / float(np.clip(6 * shift, 0.006, 0.6 * max(s.max(), 0.01))))[:, None]
            w *= step01(s / max(0.002, float(o['R'][h]) + 0.001))
        S = even(S, STEP) if len(l['ends']) else S
        if len(S) != n:                                                  # (the shift changed its length)
            x = np.linspace(0, 1, len(S)); x0 = np.linspace(0, 1, n)
            R, w = np.interp(x, x0, R), np.interp(x, x0, w)
            l['map'] = l['map'] * (len(S) - 1) / max(n - 1, 1)
            l['R'] = R
        name = f"{l['obj']}#{l['k']}"
        world.line = (name,)

        def soft(near, S, name=name):                                    # (the muscles it keeps out of, and where)
            for k, sel in near:
                sel = sel[~through(routes, [name], short(k), S[sel])]
                if len(sel):
                    yield k, sel
        tubes = []
        for m, o in enumerate(L):
            if 'P' not in o or m == i:
                continue
            if np.any(o['P'].min(0) - 0.012 > S.max(0)) or np.any(o['P'].max(0) + 0.012 < S.min(0)):
                continue
            own = np.zeros(len(S), bool)
            if m in joints:                                              # (it leaves this one: free over the first stretch)
                d = np.linalg.norm(S - o['P'][joints[m]], axis=1)
                own |= d < o['R'][joints[m]] + R.max() + 0.003
            for e, (mm, j) in o['ends'].items():                         # (the other one ends on it)
                if mm == i:
                    own |= np.linalg.norm(S - o['P'][0 if e == 0 else -1], axis=1) < 0.010
            shared = set(joints) & {mm for mm, _ in o['ends'].values()}  # (two branches of one vessel, side by side at the start)
            if shared and o['kind'] == l['kind']:
                for e, (mm, j) in o['ends'].items():
                    if mm in shared:
                        own |= np.linalg.norm(S - o['P'][0 if e == 0 else -1], axis=1) < 0.008
            tubes.append((cKDTree(o['P']), o['R'], own))
        rule = routes.ORDER.get(f"{l['obj']}#{l['k']}", routes.ORDER.get(l['obj']))
        if rule:
            S = laid(world, S, R, w, rule)
        if world.ligaments:
            S = over(world, S, R, w, soft)
        limit = bends(routes, l, S)
        l['P'] = relax(world, S, R, w, soft, tubes, limit)
        if stiff:                                                        # (what the pushing left of small waves)
            l['P'] = taut(world, l['P'], R, w, soft, tubes, stiff)
        moved = np.linalg.norm(l['P'][np.round(np.clip(l['map'], 0, len(l['P']) - 1)).astype(int)] - l['P0'], axis=1)
        if moved.max() > 1e-4:
            report.setdefault(l['obj'], {})[str(l['k'])] = {
                'moved_mm': round(float(moved.max()) * 1000, 1), 'over_mm': int((moved > 5e-4).sum()), 'of_mm': int(round(l['len'] * 1000)),
                'routed': l['routed']}
        sharp = turns(l['P']) - limit                                    # (what is left; not where it turns into the vessel it joins)
        for e in l['ends']:
            sharp[np.linalg.norm(l['P'] - l['P'][0 if e == 0 else -1], axis=1) < 0.008] = 0
        if sharp.max() > SHARP:
            at = int(sharp.argmax())
            report.setdefault(l['obj'], {}).setdefault(str(l['k']), {'moved_mm': 0.0, 'over_mm': 0, 'of_mm': int(round(l['len'] * 1000)), 'routed': l['routed']})['bend'] = {
                'degrees': int(round(sharp[at] + limit[at])), 'allowed': int(round(limit[at])), 'at': np.round(l['P'][at], 4).tolist()}
        if log:
            log(f"{l['obj']}#{l['k']}: moved up to {moved.max() * 1000:.1f} mm")
    out = copy.deepcopy(za)
    for l in L:
        line = np.round(np.column_stack([l['P'], l['R']]), 6).tolist()
        if l.get('drawn'):
            out.setdefault(l['obj'], {'lines': []})['lines'].append(line)
        else:
            out[l['obj']]['lines'][l['k']] = line
    return out, report


def settled(za, objects, region, work):
    """settle(), kept in WORK/settled.json until anything it reads has changed (it takes about a minute)."""
    f = FILES[region]
    files = [os.path.join(HERE, n) for n in ['planes.py', 'clear.py', 'surf.py'] + MEASURED.get(region, [])] + [routes_path(region)]
    models = f['bones'] + f.get('near_bones', []) + f['soft'] + f.get('near_ligaments', []) + f.get('near_muscles', []) + (f.get('nerves', []) if LAYER != 'nerve' else [])
    files += [os.path.join(ROOT, n if isinstance(n, str) else n[0]) for n in models]
    h = hashlib.sha1(json.dumps([[o, za[o]['lines']] for o in objects]).encode())
    for n in files:
        h.update(open(n, 'rb').read())
    path = os.path.join(work, 'settled.json')
    if os.path.exists(path):
        kept = json.load(open(path))
        if kept['key'] == h.hexdigest():
            return {**za, **{o: {**za.get(o, {}), 'lines': l} for o, l in kept['lines'].items()}}, kept['report']
    out, report = settle(za, objects, region)
    json.dump({'key': h.hexdigest(), 'report': report, 'lines': {o: out[o]['lines'] for o in out if o in objects or o not in za}}, open(path, 'w'))
    return out, report


# ------------------------------------------------------------------ the check
def _lines(work):
    """part -> its centre lines, 1 mm apart: (name, points, radius, the source lines it is made of)"""
    out, rep = {}, json.load(open(os.path.join(work, 'raw_report.json')))
    for pid, pieces in json.load(open(os.path.join(work, 'lines.json'))).items():
        out[pid] = []
        for info in rep[pid]:
            for source, l in zip(info['from'], pieces[info['object']]):
                a = np.asarray(l, float)
                P = even(a[:, :3], STEP)
                out[pid].append(('+'.join(source), P, np.interp(arc(P), arc(a), a[:, 3]), source))
    return out


def _of(lines, name):
    """The lines a name stands for: a part ("nerve.tibial"), or one source line of it ("Tibial nerve.r#0")."""
    return lines.get(name + '_r') or [l for ls in lines.values() for l in ls if name in l[3]]


def _at(world, lines, name, axis, at):
    """Where the thing `name` (a vessel or nerve of the layer, or a model) crosses the plane axis = at: its middle there."""
    if _of(lines, name):                                                   # (the thickest line of the part that does)
        best = None
        for _, P, R, _ in _of(lines, name):
            near = np.where(np.abs(P[:, axis] - at) < 0.0015)[0]
            if len(near) and (best is None or R[near].max() > best[0]):
                best = (R[near].max(), P[near[np.abs(P[near, axis] - at).argmin()]])
        return None if best is None else best[1]
    m = world.bones.m if name + '_r' in world.bones.m.g else world.m
    n = np.zeros(3); n[axis] = 1
    cut = m.mesh(name + '_r').section(plane_origin=n * at, plane_normal=n)
    if cut is None:
        return None
    loops = max(cut.discrete, key=lambda l: float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum()))
    return np.asarray(loops)[:-1].mean(axis=0)


def check(region, work, log=print):
    routes = routes_of(region)
    world, lines, bad = World(region), _lines(work), []
    ok = lambda *k: any(all(a == b or a == '*' for a, b in zip(e[:len(k)], k)) for e in routes.EXCEPT)

    kept = json.load(open(os.path.join(work, 'settled.json')))['report']
    for obj, ks in kept.items():
        for k, rec in ks.items():
            b = rec.get('bend')
            if b:
                bad.append(f"{obj}#{k} turns {b['degrees']} degrees within a centimetre at {b['at']} ({b['allowed']} allowed)")
    for pid, ls in lines.items():
        for piece, P, R, source in ls:
            world.line = source
            on_bone = np.zeros(len(P), bool)                               # (it rests on a bone: a muscle that reaches into that bone)
            for b, sel in world.near(world.bone, P, 0.006):
                on_bone[sel] |= world.bones.m(b).closest(P[sel])[1] < R[sel] + 0.0010
            for k, sel in world.near(world.ligaments, P, 0.006):           # (or on a ligament that the muscle lies right on)
                on_bone[sel] |= signed(world.m(k), P[sel]) < R[sel] + 0.0010
            for k, sel in world.near(world.around, P, 0.0):
                sel = sel[~on_bone[sel] & ~through(routes, source, short(k), P[sel])]
                if not len(sel):
                    continue
                d = -signed(world.m(k), P[sel])
                deep = d > 0.0020
                if deep.sum() >= 6 and not ok(pid[:-2], short(k)):
                    ys = P[sel][deep][:, 1]
                    bad.append(f'{pid} ({piece}) runs {d.max() * 1000:.1f} mm deep in {short(k)} over {int(deep.sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
            for k, sel in world.near(world.firm, P, R.max()):
                sel = sel[~through(routes, source, short(k), P[sel])]
                deep = R[sel] - signed(world.m(k), P[sel]) if len(sel) else np.zeros(0)
                if (deep > 0.0004).sum() >= 4 and not ok(pid[:-2], short(k)):
                    ys = P[sel][deep > 0.0004][:, 1]
                    bad.append(f'{pid} ({piece}) lies {deep.max() * 1000:.1f} mm in {short(k)} over {int((deep > 0.0004).sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
            for k, sel in world.near(world.ligaments, P, COVER):
                sel = sel[~through(routes, source, short(k), P[sel])]
                under = np.isfinite(beneath(world, k, P[sel])[1]) if len(sel) else np.zeros(0, bool)
                if under.sum() >= 4 and not ok(pid[:-2], short(k)):
                    ys = P[sel][under][:, 1]
                    bad.append(f'{pid} ({piece}) runs beneath {short(k)} over {int(under.sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
            for k, sel in world.near(world.ligaments, P, 0.0):             # (a thin one that it goes straight through has it inside for a millimetre)
                at = pierced(world.m(k), P, sel[~through(routes, source, short(k), P[sel])])
                if len(at) and not ok(pid[:-2], short(k)):
                    bad.append(f'{pid} ({piece}) runs through {short(k)} at {np.round(at[len(at) // 2], 4).tolist()}')
            left = np.linalg.norm(world.bones.need(P, R * 0.8), axis=1)
            if (left > 0.0005).sum() >= 3:
                ys = P[left > 0.0005][:, 1]
                bad.append(f'{pid} ({piece}) lies {left.max() * 1000:.1f} mm in a bone, y {ys.max():.3f} to {ys.min():.3f}')
            for k, sel in world.near(world.nerves, P, R.max()):
                sd, _ = world.side(k).out(P[sel])
                deep = R[sel] - sd > 0.0012
                if deep.sum() >= 8 and not ok(pid[:-2], k[:-2]):
                    ys = P[sel][deep][:, 1]
                    bad.append(f'{pid} ({piece}) lies {(R[sel] - sd).max() * 1000:.1f} mm in {k[:-2]} over {int(deep.sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
    flat = [(pid, piece, P, R) for pid, ls in lines.items() for piece, P, R, _ in ls]
    trees = [cKDTree(P) for _, _, P, _ in flat]
    for i, (a, pa, P, R) in enumerate(flat):
        for j in range(i + 1, len(flat)):
            b, pb, Q, S = flat[j]
            if a == b or np.any(P.min(0) - 0.01 > Q.max(0)) or np.any(P.max(0) + 0.01 < Q.min(0)):
                continue
            d, q = trees[j].query(P)
            deep = R + S[q] - d > 0.0012
            if deep.sum() < 8:
                continue
            ends = [np.linalg.norm(P[e] - Q, axis=1).min() for e in (0, -1)] + [np.linalg.norm(Q[e] - P, axis=1).min() for e in (0, -1)]
            if a.split('.')[0] == b.split('.')[0] and min(ends) < 0.004 and deep.sum() < 26:     # (a branch at its junction)
                continue
            if not (ok(a[:-2], b[:-2]) or ok(b[:-2], a[:-2])):
                ys = P[deep][:, 1]
                bad.append(f'{a} ({pa}) and {b} ({pb}) lie {(R + S[q] - d).max() * 1000:.1f} mm in one another over {int(deep.sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
    for pid, ls in lines.items():
        for piece, P, R, source in ls:
            for name in source:
                rule = routes.ORDER.get(name, routes.ORDER.get(name.partition('#')[0]))
                if not rule or len(P) < 12:
                    continue
                sel, _, met = order_of(world, P, rule)
                free = (sel > 4) & (sel < len(P) - 5)                      # (at its ends it joins another vessel)
                for k, how, first, last in met:                            # (the whole muscle on the wrong side of it)
                    wrong = free & (np.isfinite(first) & (first > 0.0005) if how == 'over' else np.isfinite(last) & (last < -0.0005) if how == 'under' else False)
                    if wrong.sum() >= 10:                                  # (in the skin of a muscle thicker than REACH: its other side is not seen)
                        wrong[wrong] = signed(world.m(k), P[sel[wrong]]) > 0
                    if wrong.sum() >= 10 and not ok(pid[:-2], short(k)):   # (less: it touches the muscle's edge)
                        ys = P[sel[wrong]][:, 1]
                        bad.append(f'{pid} ({name}) runs {"beneath" if how == "over" else "on top of"} {short(k)} over {int(wrong.sum())} mm, y {ys.max():.3f} to {ys.min():.3f}')
    ways = [(name, w['way']) for name, w in routes.ROUTES.items()]
    ways += [(f'{name}#{k}', w) for name, d in getattr(routes, 'DRAWN', {}).items() for k, w in enumerate(d['lines'])]
    veins = 0
    for name, way in ways:
        for p in (p for p in way if isinstance(p, dict)):
            V = [l for l in _of(lines, name)]
            if not V:
                bad.append(f'{name} runs beside an artery, but no part draws it')
                continue
            A = [(art, l[1][stretch(l[1], a, b)]) for art, a, b in p['beside'] for l in _of(lines, art)[:1]]
            A = np.vstack([P for _, P in A])[12:-12]                       # (at its ends it goes over into other veins)
            d = cKDTree(np.vstack([l[1] for l in V])).query(A)[0]
            veins, most = veins + 1, p.get('most', 9.0) / 1000
            if len(d) and d.max() > most:
                q = A[int(d.argmax())]
                bad.append(f"{name} is {d.max() * 1000:.1f} mm away from {p['beside'][0][0]} at {np.round(q, 4).tolist()} (at most {most * 1000:.0f}): a deep vein runs with its artery")
    for row in routes.BESIDE:
        what, (y0, y1), other, most, why = row
        P = np.vstack([l[1] for l in _of(lines, what)])
        P = P[(P[:, 1] <= max(y0, y1)) & (P[:, 1] >= min(y0, y1))]
        if _of(lines, other):
            d = cKDTree(np.vstack([l[1] for l in _of(lines, other)])).query(P)[0]
        else:
            m = world.bones.m if other + '_r' in world.bones.m.g else world.m
            d = m(other + '_r').closest(P)[1]
        if not len(P) or d.max() > most / 1000:
            bad.append(f'{what} is {d.max() * 1000 if len(P) else float("nan"):.1f} mm away from {other} between y {y0} and {y1} (at most {most}): {why}')
    for (axis, at), towards, names, why in routes.ROWS:
        found = [(n, _at(world, lines, n, 'xyz'.index(axis), at)) for n in names]
        lost = [n for n, p in found if p is None]
        if lost:
            bad.append(f'{", ".join(lost)} not found at {axis} {at}: {why}')
            continue
        for (a, p), (b, q) in zip(found, found[1:]):
            step = float((q - p) @ np.asarray(towards, float)) / np.linalg.norm(towards)
            if step < 0.0005:
                bad.append(f'{b} lies {-step * 1000:.1f} mm on the wrong side of {a} at {axis} {at}: {why}')
    if hasattr(routes, 'check'):                                           # (what a region has to see to besides)
        bad += routes.check(world, lines)
    for b in bad:
        log(b)
    log(f'{LAYER.upper()} LAYERS: {"PASS" if not bad else "FAIL"} ({len(lines)} parts, {veins + len(routes.BESIDE) + len(routes.ROWS)} relations, {len(bad)} faults)')
    return not bad


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
    from config import REGION, WORK  # noqa: E402
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    sys.exit(0 if check(REGION, args[0] if args else WORK) else 1)
