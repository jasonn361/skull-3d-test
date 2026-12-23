"""The inner side of the right thigh: the vastus medialis back to the linea aspera, the adductors behind it (build.py leg
does this first, landmarks.py paints their ends at the femur anew).

In the source model the vastus medialis stops half way round the inner side of the femur, and pectineus and the three
adductors end on the bare inner side in front of the linea aspera, 60 to 80 degrees too far forward: at mid-shaft the
vastus medialis covers 25 to 95 degrees, counted from the front over the inner side, adductor longus 59 to 97, adductor
magnus 97 to 162, and the linea aspera is at 178.
What the books say:
    vastus medialis     from the medial lip of the linea aspera, whose fibres "then wind round the femur" (VTT p. 116); the spiral
                        line above it, the medial supracondylar line below it; the inner surface of the shaft "is covered by the
                        vastus medialis" (Gray, Body of femur)
    behind it           between the vastus medialis and the adductor magnus the pectineus above, adductor brevis and longus below;
                        adductor magnus on the linea aspera (Gray); all three adductors on the linea aspera (VTT p. 118, 119)
    medial septum       behind the vastus medialis (VTT p. 114)

The correction turns what lies near the bone round the shaft, every height for itself, and leaves the distance from the bone
as it is. It fades out 3 cm from the bone, so the outer faces, those one sees, stay. A place is told by its height y, its
angle round the axis of the shaft (0 = front, 90 = inner side, 180 = back) and its distance s from the bone."""
import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import reshape
from wrap import MM, inside, mesh

m = lambda *names: tuple('muscle.%s_r' % n for n in names)   # noqa: E731
VASTUS, BEHIND = m('vastus_medialis')[0], m('pectineus', 'adductor_brevis', 'adductor_longus', 'adductor_magnus')
# the axis of the shaft: height, x, z (mm)
AXIS = np.array([[480, -80.6, -15.3], [500, -82.4, -13.2], [520, -84.8, -10.4], [540, -87.1, -8.1], [560, -89.3, -6.2], [580, -91.3, -4.7], [600, -93.4, -3.6], [620, -95.4, -2.9], [640, -97.3, -2.3], [660, -99.3, -2.0], [680, -101.6, -2.1], [700, -104.0, -2.6], [720, -106.4, -3.9], [740, -108.7, -6.0], [760, -110.6, -8.9], [780, -111.7, -12.6], [800, -112.2, -16.5]])
# where the vastus medialis ends on the bone (height mm, angle), read off this femur: the medial supracondylar line, the medial lip of the linea aspera, the spiral line
LIP = np.array([[500, 107], [510, 111], [520, 116], [530, 121], [540, 127], [550, 134], [560, 142], [570, 150], [580, 156], [590, 160], [600, 163], [620, 168], [640, 170], [700, 170], [710, 168], [720, 164], [730, 158], [740, 151], [750, 141], [755, 131], [760, 114], [765, 97], [770, 82], [775, 69], [780, 57], [785, 46]])
REACH = np.array([[500, 18], [520, 24], [540, 30], [560, 35], [580, 38], [680, 38], [700, 36], [730, 30], [745, 26], [755, 22], [765, 16], [775, 10], [785, 6]])      # so far from the bone (mm) the correction reaches
EDGE = 2.5 * MM, 25, .8 * MM  # the vastus medialis thins out to its edge: so thick so many degrees in front of it, and so thick there
WHITE = np.array([[490, 12.5, 12.5], [540, 12, 12.5], [570, 8.5, 12.5], [600, 7, 11], [640, 4.5, 10.5], [680, 5, 10], [720, 8.5, 11], [760, 6, 8], [786, 4, 6]])      # its tendinous edge in the source model: height, so wide on the outside, so wide on the bone (mm)
STRIP, BACK = 8, 10           # the adductors end within so many degrees behind the vastus medialis; their back faces follow up to so many mm from the bone
SUNK = .3 * MM                # what the source has deeper in the bone comes up to about here
YS, SS, TH = np.arange(498, 788, 1.5) * MM, np.r_[0, .75, np.arange(1.5, 47, 1.5)] * MM, np.arange(-30, 201, 1.5)
FINE = {'full': (.25 * MM, .15 * MM, 7 * MM, .5 * MM), 'medium': (.5 * MM, .3 * MM, 12 * MM, .8 * MM), 'low': (1.2 * MM, .8 * MM, 22 * MM, 1 * MM)}      # how far an edge may leave the bent face, how far a left out point may, the longest edge, how much a wrinkle may be flattened
AT_FEMUR = {VASTUS: 'origin', **dict.fromkeys(BEHIND, 'insertion')}      # the ends of these muscles at the femur: landmarks.py paints them anew
by = lambda table, y: PchipInterpolator(table[:, 0] * MM, table[:, 1])(np.clip(y, table[0, 0] * MM, table[-1, 0] * MM))   # noqa: E731
smooth = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1))   # noqa: E731


class Shaft:
    """a long bone of one level: angle and distance from the bone for a point, and back (line: its axis; height, x, z in mm)"""

    def __init__(self, bone, line=AXIS):
        self.line, self.ends = PchipInterpolator(line[:, 0] * MM, line[:, 1:] * MM), line[[0, -1], 0] * MM; y, a = np.meshgrid(np.arange(self.ends[0], self.ends[1] + 1e-4, .004), np.arange(-180, 181, 3.), indexing='ij'); t = np.radians(a.ravel()); o = self.axis(y.ravel()); o = np.stack([o[:, 0], y.ravel(), o[:, 1]], 1)
        x, ray, _ = mesh(bone).ray.intersects_location(o, np.stack([np.sin(t), 0 * t, np.cos(t)], 1), multiple_hits=True); R = np.zeros(len(o)); np.maximum.at(R, ray, np.linalg.norm(x - o[ray], axis=1)); self.r = RegularGridInterpolator((y[:, 0], a[0]), R.reshape(a.shape), bounds_error=False, fill_value=None)

    def axis(self, y):
        return self.line(np.clip(y, *self.ends))

    def radius(self, a, y):
        return self.r(np.stack(np.broadcast_arrays(np.clip(y, *self.ends), (np.asarray(a, float) + 180) % 360 - 180), -1))

    def to(self, p):
        """angle (-90 to 270) and distance from the bone"""
        d = p[:, [0, 2]] - self.axis(p[:, 1]); a = np.degrees(np.arctan2(d[:, 0], d[:, 1])); a = np.where(a < -90, a + 360, a); return a, np.hypot(*d.T) - self.radius(a, p[:, 1])

    def at(self, a, s, y):
        r = self.radius(a, y) + s; c = self.axis(y); t = np.radians(a); return np.stack([c[:, 0] + r * np.sin(t), y, c[:, 1] + r * np.cos(t)], 1)


def borders(P, shaft):
    """where the vastus medialis (v) and what lies behind it (b) begin and end at every height and distance from the bone in
    the source model: four tables of angles (nan: not there). Right on the bone a muscle's face runs in and out of it: 1.5 mm off counts"""
    y, s, a = np.meshgrid(YS, SS, TH, indexing='ij'); q = shaft.at(a.ravel(), np.maximum(s.ravel(), 1.5 * MM), y.ravel()); out = []
    for names in ([VASTUS], BEHIND):
        g = np.any([inside(mesh(P[n]), q) for n in names], 0).reshape(a.shape); there = g.any(-1); out += [np.where(there, TH[g.argmax(-1)], np.nan), np.where(there, TH[len(TH) - 1 - g[..., ::-1].argmax(-1)], np.nan)]
    return out


def whole(T, near=(1, .6), far=(5, 2)):
    """a table made even, the places where there was nothing filled in from beside them: only a little next to the bone,
    where the edges have to come out straight, more farther out, where a muscle keeps the shape it has"""
    i = distance_transform_edt(np.isnan(T), return_distances=False, return_indices=True); T = T[tuple(i)]; y, s = np.meshgrid(YS, SS, indexing='ij'); w = smooth((s - 3 * MM) / (6 * MM)) + smooth((y - .762) / .010); w = np.minimum(w, 1)
    return gaussian_filter(T, near, mode='nearest') * (1 - w) + gaussian_filter(T, far, mode='nearest') * w


def hull(p):
    """a string pulled tight from the first of some points to the last, round the others, on the side away from the axis"""
    c = lambda a, b, d: (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]); way = np.sign(c(np.zeros(2), p[0], p[-1])) or 1; out = [p[0]]   # noqa: E731
    for q in p[1:]:
        while len(out) > 1 and way * c(out[-2], out[-1], q) <= 0:
            out.pop()
        out.append(q)
    return np.array(out)


class Goal:
    """where the two sides are to meet, laid out over height and distance from the bone (from the detailed model): at every
    height a string pulled tight from the line on the bone, close round it, to where the two meet farther out"""

    def __init__(self, P, shaft):
        _v0, v1, b0, _b1 = (whole(x, (4, 1.5)) for x in borders(P, shaft)); b0 = np.minimum(b0, v1); y, s = np.meshgrid(YS, SS, indexing='ij'); lip, far = by(LIP, YS), by(REACH, YS) * MM
        mid = b0 + (v1 - b0) / 2 * smooth((y - .530) / .030)      # the middle of where they run into each other (beside the tendon to the adductor tubercle the vastus medialis alone gives way)
        to = np.stack([self.string(shaft, h, l, r, np.interp(r, SS, m), m) for h, l, r, m in zip(YS, lip, far, mid)]); to = np.maximum(gaussian_filter(to, (3, .7), mode='nearest'), mid); to[:, :2] = np.maximum(lip[:, None], mid[:, :2]); gap = np.degrees(.1 * MM / (15 * MM + s))
        self.v, self.b, self.end, self.out = to - gap, to + gap, np.minimum(lip + STRIP, 177)[:, None], 1 - smooth((s - far[:, None] - 2 * MM) / (8 * MM)); self.back = np.clip(1 - s / (BACK * MM), 0, 1) ** 1.5

    @staticmethod
    def string(shaft, y, lip, far, start, mid):
        """the angle of the string at each distance from the bone"""
        a = np.r_[start, np.arange(start, lip, .5), lip]; r = shaft.radius(a, y) + np.maximum(EDGE[0] * smooth((lip - a) / EDGE[1]), EDGE[2]); r[0] = shaft.radius(start, y).item() + far; t = np.radians(a); h = hull(np.stack([r * np.sin(t), r * np.cos(t)], 1))
        q = np.concatenate([u + (w - u) * np.linspace(0, 1, 40)[:, None] for u, w in zip(h, h[1:])]); t = np.degrees(np.arctan2(*q.T)); d = np.hypot(*q.T) - shaft.radius(t, y); i = np.argsort(d); return np.where(SS < far, np.interp(SS, d[i], t[i]), mid)


class Turn:
    """the turning of one level's muscles, as they are, to that goal"""

    def __init__(self, P, shaft, goal):
        v0, v1, b0, b1 = map(whole, borders(P, shaft)); b0 = np.minimum(b0, v1); T = dict(v0=v0, v1=v1, b0=b0, b1=b1, V=goal.v, B=goal.b, v=(goal.v - v1) * goal.out, b=np.maximum(goal.b - b0, 0) * goal.out, e=np.maximum(goal.end - b1[:, :1], 0) * goal.back)
        self.shaft, self.f = shaft, {k: RegularGridInterpolator((YS, SS), x, bounds_error=False, fill_value=None) for k, x in T.items()}

    def angle(self, a, s, y, vastus):
        """how far places in the vastus medialis turn, or behind it: in what lies there and in the room between"""
        q = np.stack([np.clip(y, YS[0], YS[-1]), np.clip(s, SS[0], SS[-1])], -1); f = lambda *k: (self.f[x](q) for x in k); near = 1 - smooth((s - 6 * MM) / (8 * MM))   # noqa: E731
        if vastus:                                          # nothing goes past the other side
            v0, v1, v, to = f('v0', 'v1', 'v', 'V'); d = v * np.clip((a - v0) / np.maximum(v1 - v0, 3), 0, 1); return d + np.minimum(to - a - d, 0) * near * smooth(v / 4 - .5)
        b0, b1, b, e, to = f('b0', 'b1', 'b', 'e', 'B'); u = np.clip((a - b0) / np.maximum(b1 - b0, 3), 0, 1); d = b * (1 - u) + e * u * np.clip((235 - a) / 40, 0, 1); return d + np.maximum(to - a - d, 0) * near * smooth(b / 4 - .5)

    def beside(self, a, s, y):
        """the same for what runs between the muscles, or in them: in front of where the two sides met it goes with the vastus
        medialis, behind it with what lies there"""
        q = np.stack([np.clip(y, YS[0], YS[-1]), np.clip(s, SS[0], SS[-1])], -1); v0, v1, b0, b1, v, b, e = (self.f[x](q) for x in ('v0', 'v1', 'b0', 'b1', 'v', 'b', 'e')); mid = (v1 + b0) / 2; d = (v1 + v + b0 + b) / 2 - mid; u = np.clip((a - mid) / np.maximum(b1 - mid, 3), 0, 1)
        return np.where(a < mid, d * np.clip((a - v0) / np.maximum(mid - v0, 3), 0, 1), d * (1 - u) + e * u * np.clip((235 - a) / 40, 0, 1))

    def __call__(self, p, vastus):
        """the map: points -> points (vastus None: of a nerve or a vessel)"""
        p = np.asarray(p, float); out = p.copy(); k = np.nonzero((p[:, 1] > .470) & (p[:, 1] < .800))[0]; a, s = self.shaft.to(p[k]); near = s < 46 * MM; k, a, s = k[near], a[near], s[near]; y = p[k, 1]
        w = smooth((y - .486) / .014) * smooth((.797 - y) / .012); turned = self.beside(a, s, y) * smooth((y - .530) / .020) if vastus is None else self.angle(a, s, y, vastus)      # (the vessels round the knee stay)
        out[k] = self.shaft.at(a + w * turned, np.where(s < -SUNK, s + (-SUNK - s) * .85 * smooth((y - .470) / .010) * smooth((.800 - y) / .006), s), y); return out


class Flap:
    """what is left to do on the vastus medialis (d) after that turning, in its thin part that is wound round the bone. The tables
    are too coarse for the notches and slips that its edge has in the source model: they would be drawn out into long folds. So
    the flesh in front of the edge is drawn out until the edge is on its line at every height, and the thin part gets the even
    face of the string"""
    OFF = np.r_[0, np.arange(1.5, 100, 1.5)]                # degrees in front of the line

    def __init__(self, d, shaft, goal, tol):
        self.shaft, self.y, at = shaft, np.arange(YS[0], YS[-1], .5 * MM), []; m = mesh((d['POSITION'].astype(float), d['indices']))
        for h in self.y:
            a, s = shaft.to(trimesh.intersections.mesh_plane(m, [0, 1, 0], [0, h, 0]).reshape(-1, 3)); at.append(a[s < 4 * MM].max(initial=-np.inf))
        k = np.isfinite(at); self.y, self.at = self.y[k], np.array(at)[k]; self.gap = by(LIP, self.y) - self.at
        q, _ = reshape.bent(d, lambda p: shaft.at(*self.drawn(*shaft.to(p), p[:, 1]), p[:, 1]), tol); y, off = np.meshgrid(np.arange(YS[0], YS[-1], MM), self.OFF, indexing='ij'); a = by(LIP, y) - np.maximum(off, .75); n = a.size
        o = shaft.at(a.ravel(), np.full(n, -5 * MM), y.ravel()); t = np.radians(a.ravel()); x, ray, _ = mesh((q['POSITION'], q['indices'])).ray.intersects_location(o, np.stack([np.sin(t), 0 * t, np.cos(t)], 1), multiple_hits=True)
        s = np.linalg.norm(x - o[ray], axis=1) - 5 * MM; k = s < 14 * MM; H = np.zeros(n); np.maximum.at(H, ray[k], s[k]); H = H.reshape(a.shape)
        V = np.minimum.accumulate(PchipInterpolator(YS, goal.v)(y[:, 0]), 1); S = np.maximum([np.interp(b, w[::-1], SS[::-1]) for b, w in zip(a, V)], max(EDGE[2], 1.6 * tol))      # the string's distance from the bone (in a light model the thin part has to clear the bone's flat faces)
        self.face, self.goal = (RegularGridInterpolator((y[:, 0], off[0]), x, bounds_error=False, fill_value=None) for x in (H, S))

    def drawn(self, a, s, y):
        g = np.interp(y, self.y, self.gap); return a + g * smooth((a - np.interp(y, self.y, self.at)) / 30 + 1) * (1 - smooth((s - 3 * MM) / (4 * MM))) * self.here(y), s

    @staticmethod
    def here(y):
        return smooth((y - .498) / .010) * smooth((.788 - y) / .008)

    def __call__(self, p):
        a, s = self.shaft.to(p); y = p[:, 1]; k = np.nonzero((s < 14 * MM) & (y > YS[0]) & (y < YS[-1]))[0]; a, s, y = a[k], s[k], y[k]; a, s = self.drawn(a, s, y); off = by(LIP, y) - a
        q = np.stack([y, np.clip(off, 0, self.OFF[-1])], -1); H, S = self.face(q), self.goal(q); f = (off < self.OFF[-1]) * (H > .2 * MM) * (s > 0) * (1 - smooth((S - 5 * MM) / (5 * MM))) * self.here(y)
        out = p.copy(); out[k] = self.shaft.at(a, s + (S * smooth((s / np.maximum(H, .2 * MM) - .05) / .25) - s) * f, y); return out

    def laid(self, p):
        """the points that are on the even face now, and those of the edge"""
        a, s = self.shaft.to(p); y = p[:, 1]; off = by(LIP, y) - a; q = np.stack([y, np.clip(off, 0, self.OFF[-1])], -1); return (off > -8) & (off < self.OFF[-1]) & (s < 5 * MM) & (self.goal(q) < 5 * MM) & (self.here(y) > .99)


def carried(v, f, to):
    """how far each point of a nerve or a vessel goes with the muscles it runs between: every cross-section as a whole, as its
    middle goes"""
    u, back = np.unique(np.round(v, 6), axis=0, return_inverse=True); back = back.ravel(); g = back[f]; k = np.nonzero((u[:, 1] > .525) & (u[:, 1] < .800))[0]; d = np.zeros_like(u)
    if len(k):
        nb, lab = connected_components(coo_matrix((np.ones(3 * len(g)), (g.ravel(), np.roll(g, 1, axis=1).ravel())), shape=(len(u), len(u))), directed=False); a, b, c = (u[g[:, i]] for i in range(3)); x = np.cross(b - a, c - a); of = lab[g[:, 0]]
        wide = np.clip(4 * np.abs(np.bincount(of, (a * x).sum(1) / 6, nb)) / np.maximum(np.bincount(of, np.linalg.norm(x, axis=1) / 2, nb), 1e-12), .8 * MM, 9 * MM)[lab]; middle = u.copy(); ring = {}
        for i, q in zip(k, cKDTree(u).query_ball_point(u[k], 1.7 * wide[k])):
            q = np.array(q); q = q[lab[q] == lab[i]]; r = u[q] - u[i]; way = np.linalg.svd(r - r.mean(0), full_matrices=False)[2][0]; ring[i] = q[(np.abs(r @ way) < .3 * wide[i]) & ((r * r).sum(1) < (1.3 * wide[i]) ** 2)]; middle[i] = u[ring[i]].mean(0)
        d = to(middle, None) - middle; d[np.linalg.norm(d, axis=1) < .02 * MM] = 0; d[k] = np.array([d[ring[i]].mean(0) for i in k])
    return d[back]


def edge_mark(d, shaft):
    """the vastus medialis keeps the narrow tendinous edge it has in the source model: so far from the line on the bone, and not
    drawn out over the bone with the flesh. Its border runs in low waves, slanting as the fibres do"""
    v = d['POSITION']; k = np.nonzero((v[:, 1] > .49) & (v[:, 1] < .80))[0]; y = v[k, 1]; a, s = shaft.to(v[k]); s = np.maximum(s, 0)
    arc = np.radians(by(LIP, y) - a) * (shaft.radius(a, y) + s); out, on = (by(WHITE[:, [0, i]], y) * MM for i in (1, 2)); c = 2 * np.pi * (.8 * y + .6 * arc); wave = MM * (np.sin(c / .023) + np.sin(c / .014 + .7))
    x = np.clip(.5 - (out + (on - out) * (1 - smooth(s / MM)) + wave - np.hypot(arc, s)) / (40 * MM), 0, 1) * 65535; g = smooth((y - .49) / .03); c = d['COLOR_0'].copy(); c[k, 3] = np.rint(c[k, 3] * (1 - g) + x * g).astype(c.dtype); return c


def done(P):
    """the correction was made before: at mid-shaft the vastus medialis lies against the back of the inner side"""
    s = Shaft(P['femur_r']); return bool(inside(mesh(P[VASTUS]), s.at(np.array([140.]), np.array([2 * MM]), np.array([.657])))[0])


def correct(L, marks, shift):
    """the five muscles of every level (build.Level) to their new shape, and the nerves and vessels between them. The goal is the
    detailed model's for all three; what is painted on the muscles goes along, and the pins (`was`: where each point came from)"""
    P = L['full'].shapes()
    if done(P):
        return
    goal = Goal(P, Shaft(P['femur_r'])); went = {}
    for lv, X in L.items():
        P = X.shapes(); shaft = Shaft(P['femur_r']); to = Turn(P, shaft, goal); F = X.files['muscles']

        def hold(p, was, far):
            """what was moved stays no deeper in the bone than the source's own faces do"""
            i = (far > 1e-6) & (was[:, 1] > .48) & (was[:, 1] < .80); q = p.copy(); y = p[i, 1]; a, s = shaft.to(p[i]); q[i] = np.where((s < -1.3 * SUNK)[:, None], shaft.at(a, np.full(len(a), -1.3 * SUNK), y), p[i]); return q
        for pid in (VASTUS, *BEHIND):
            def rim(p):
                a, s = shaft.to(p); return (np.abs(a - by(LIP, p[:, 1]) - 4 * (pid != VASTUS)) < 6) & (s < 4 * MM)
            turned = way = lambda p: to(p, pid == VASTUS); more = {}   # noqa: E731
            if pid == VASTUS:
                flap = Flap(reshape.bent(F['parts'][pid], turned, FINE[lv][0])[0], shaft, goal, FINE[lv][0]); way, more = lambda p: flap(turned(p)), dict(mark=lambda d: edge_mark(d, shaft), laid=flap.laid)   # noqa: E731
            reshape.change(F, marks, pid, lv, lambda d: reshape.reshaped(d, way, FINE[lv], hold, rim, **more))
        for k in ('nerves', 'vessels'):                     # (the light models as the detailed one)
            for pid, d in X.files[k]['parts'].items():
                v = d['POSITION'].astype(float)
                if lv == 'full':
                    went[pid] = cKDTree(v), carried(v, d['indices'], to)
                near, way = went[pid]; way = way[near.query(v)[1]]
                if (most := np.linalg.norm(way, axis=1).max()) > .3 * MM:
                    shift(d, v + way); X.files[k]['new'].add(pid); print(f'{lv:6} {pid[:-2]:34} moved by up to {most * 1e3:.1f} mm')
