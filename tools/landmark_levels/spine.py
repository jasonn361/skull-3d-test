"""The spine's landmarks that were painted as boxes or as whatever lies near a point: the faces of the bodies that carry the
discs, the wall of the canal, the pedicles, the arches, the dens and the body of the axis. Everything is measured in the
vertebra's own frame: x to the left, "up" along the spine there, "front" at right angles to both.

Where they are (each said by Gray's Anatomy, 1918, "The Vertebral Column", and by OpenStax, Anatomy and Physiology 2e, 7.3):
  faces     the upper and lower surface of a body, flattened, with the disc between two of them;
  canal     the vertebral foramen is the opening between the body in front and the arch behind; those of all vertebrae
            together make the vertebral canal; the joint surfaces beside it are no part of its wall;
  pedicle   short and thick, one on either side, from the back of the body (its upper part) to the lamina; each makes a side
            of the arch. The axis has its own under the upper joint surfaces, which cover them, and close behind them;
  arch      the pedicles and the laminae together;
  dens      the tooth that stands on the body of the axis: what rises above the two upper joint surfaces."""
import os, re, sys
from functools import cached_property
import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, Solid, cKDTree, polygon_near, unit  # noqa: E402

PAGE = 'vertebral_column'
ORDER = ['atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + [f'vertebra_t{i}' for i in range(1, 13)] + [f'vertebra_l{i}' for i in range(1, 6)] + ['sacrum']
SHORT = {'atlas': 'c1', 'axis': 'c2', 'sacrum': 's1'}
# how far a pedicle turns outward from straight back (degrees, seen from above): only the slant of the cuts that find it
OUTWARD = dict(c2=35, c3=45, c4=45, c5=45, c6=43, c7=38, t1=30, t2=20, t3=14, t4=12, t5=10, t6=9, t7=8, t8=8, t9=8, t10=7, t11=4, t12=2, l1=8, l2=11, l3=14, l4=18, l5=28)

DISC = 0.0015       # m: the face of a body that lies this near its disc carries it
WIDEST = 0.022      # m: no canal is wider than this to either side
FACING = 0.3        # the canal's wall turns to its middle at least this much (the cosine)
THICKER = 1.6       # a pedicle ends where it is this much thicker than at its thinnest
LEAST = 2.5e-5      # m2: no pedicle is thinner than this
CUT = 0.0005        # m: from one cut to the next
TOOTH = 0.012       # m: the dens is narrower than this
THICK = 0.013       # m: a joint process is no thicker than this
RIM = 0.002         # m: and has a rim about so wide round its joint surface
GAP = 0.0025        # m: a strip left bare between lamina and spinous process is no wider than this
CURVE = 0.7         # the curves of the column are drawn on the front of the bodies, so much of their half width to either side
HALF_BODY = 0.0095  # m: the body of the axis reaches so far to either side, to the inner ends of the upper joint surfaces


def short(name):
    return SHORT.get(name) or name.split('_')[1]


class Vertebra(Solid):
    def __init__(self, name):
        super().__init__(B.meshes(PAGE, 'full')[name]); self.name, self._wall, self._neck = name, None, {}; i = ORDER.index(name); discs = B.meshes(PAGE + '_ligaments', 'full')
        self.discs = {}
        for side, (a, b) in (('above', (i - 1, i)), ('below', (i, i + 1))):
            d = discs.get(f'lig.intervertebral_disc_{short(ORDER[a])}_{short(ORDER[b])}') if a >= 0 and b < len(ORDER) else None
            if d is not None:
                self.discs[side] = Solid(d)
        c = {k: d.v.mean(0) * [0, 1, 1] for k, d in self.discs.items()}
        if len(c) == 2:
            up, self.o = unit(c['above'] - c['below']), (c['above'] + c['below']) / 2
        else:                                           # (the first two and the sacrum have a disc on one side at most)
            up, self.o = np.array([0, 1.0, 0]), next(iter(c.values()), np.array([0, self.v[:, 1].mean(), 0]))
        self.up, self.front = up, unit(np.array([0, 0, 1.0]) - up[2] * up)
        self.turn = np.array([[1.0, 0, 0], self.up, self.front])
        self.q, self.m = (self.p - self.o) @ self.turn.T, self.n @ self.turn.T        # places and ways in the vertebra's own frame

    def world(self, q):
        return np.asarray(q) @ self.turn + self.o

    def send(self, q, d):
        """Rays in the vertebra's own frame: how far, and the way the bone faces where they land."""
        t, k = self.cast(self.world(q), np.asarray(d, dtype=float) @ self.turn); T = self.v[self.f[np.maximum(k, 0)]]
        return t, np.where((k >= 0)[:, None], unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])) @ self.turn.T, 0)

    # ------------------------------------------------------------ the faces of the body
    def face(self, side):
        """Which points lie on the face of the body that carries the disc above or below it."""
        way = 1 if side == 'above' else -1
        return self.tidy(self.near(self.discs[side].p, DISC) & (self.m[:, 1] * way > 0.35), piece=2e-5, hole=1e-4, largest=True)

    def faces(self):
        return np.any([self.face(side) for side in self.discs], axis=0)

    # ------------------------------------------------------------ the canal
    def back_wall(self):
        """The back of the body (of the first vertebra: of its front arch) on the middle plane: heights, and how far back it
        lies there (nan where there is no body)."""
        if self._wall is None:
            h = np.arange(self.q[:, 1].min(), self.q[:, 1].max(), CUT); far = self.q[:, 2].max() + 0.01
            o = np.column_stack([np.zeros(len(h)), h, np.full(len(h), far)]); back = np.array([0, 0, -1.0]); t = self.send(o, back)[0]
            ok = np.isfinite(t); u = np.full(len(h), np.inf); u[ok] = t[ok] + self.send(o[ok] + back * (t[ok, None] + 1e-5), back)[0]; w = np.where(np.isfinite(u), far - u, np.nan)
            body = ok & (far - t > (0 if self.discs else self.q[:, 2].max() - 0.01))          # (the first way in and out again)
            self._wall = h, np.where(np.abs(w - np.nanmedian(w[body])) < 0.003, w, np.nan)
        return self._wall

    def opening(self):
        """The canal's middle (how far front it lies), half its width between the pedicles, half its depth."""
        h, wall = self.back_wall(); front = np.nanmedian(wall); o = np.column_stack([np.zeros(len(h)), h, np.full(len(h), front - 0.003)])
        deep = (0.003 + self.send(o, [0, 0, -1.0])[0].min()) / 2; mid = o[:, 2] = front - deep; side = self.send(o, [1.0, 0, 0])[0]
        return mid, np.median(side[side < WIDEST]), deep

    def canal(self):
        """Which points make the wall of the canal: those met by rays from its middle line all round, at the heights where the
        body closes it in front or the arch behind."""
        h, wall = self.back_wall(); mid, half, deep = self.opening(); turn = np.radians(np.arange(0, 360, 2.0)); hits = []
        d = np.column_stack([np.sin(turn), np.zeros(len(turn)), np.cos(turn)]); top = h[~np.isnan(wall)].max() + 0.001
        for y, w in zip(h, wall):
            o = np.array([0, y, mid]); t, m = self.send(o, d); t = np.where(np.isfinite(t), t, 1.0); x = d * t[:, None]
            closed = not np.isnan(w) or t[len(t) // 2] < deep + 0.004               # (by the body in front or the arch behind)
            if closed and y < top or not self.discs:
                ok = (np.abs(x[:, 0]) < half + (0.0015 if self.discs else 0.004)) & (np.abs(x[:, 2]) < deep + 0.004) & ((m * d).sum(1) < -FACING); hits.append((o + x)[ok])
        o = np.column_stack([np.zeros(len(self.q)), self.q[:, 1], np.full(len(self.q), mid)]) - self.q
        return self.tidy(self.near(self.world(np.concatenate(hits)), 0.0009) & ((o * self.m).sum(1) > FACING * np.linalg.norm(o, axis=1)), piece=1e-5, hole=3e-5)

    # ------------------------------------------------------------ the pedicles
    def neck(self, sign):
        """One pedicle: the cuts across it from the back of the body to where the arch widens, [(place along it, size, middle,
        outline, into its plane)]."""
        if sign in self._neck:
            return self._neck[sign]
        a = np.radians(OUTWARD[short(self.name)]); way = np.array([np.sin(a) * sign, 0, -np.cos(a)]); h, wall = self.back_wall(); best = None
        low = self.q[self.face('below'), 1].min(); top = self.q[self.face('above'), 1].max() if 'above' in self.discs else self.neck_of_dens()
        for y, w in zip(h[::3], wall[::3]):
            if np.isnan(w) or y < (top + low) / 2 - 0.002:                              # (it springs from the upper half)
                continue
            for back in (0.0025, 0.004, 0.0055, 0.007):
                t = self.send([[0, y, w - back]], [[sign, 0, 0.0]])[0][0]
                if not 0.004 < t < 0.018:
                    continue
                for deep in (0.002, 0.0035):
                    o = np.array([(t + deep) * sign, y, w - back])
                    for size, c, g, T in self.cuts(self.world(o), way @ self.turn):
                        x = T @ np.append(self.world(o), 1)
                        if size > LEAST and g.contains(shapely.Point(x[0], x[1])) and (best is None or size < best[0]):
                            best = (size, o, c)
        size, o, c = best; run = []
        for s0, step in ((0.0, CUT), (-CUT, -CUT)):
            last = c
            for s in np.arange(s0, 0.02 * np.sign(step), step):
                at = self.world(o + way * s); C = self.cuts(at, way @ self.turn)
                if not C:
                    break
                on = last + (way @ self.turn) * ((at - last) @ (way @ self.turn)); d = [g.distance(shapely.Point(*(T @ np.append(on, 1))[:2])) for *_, g, T in C]; k = int(np.argmin(d))
                if d[k] > 0.001 or C[k][0] > THICKER * size:
                    break
                run.append((s, *C[k])); last = C[k][1]
        self._neck[sign] = way, o, sorted(run, key=lambda r: r[0])
        return self._neck[sign]

    def pedicles(self):
        """Which points lie on the two pedicles."""
        out = np.zeros(len(self.p), bool)
        for sign in (1, -1):
            way, o, run = self.neck(sign); s = (self.q - o) @ way; at = np.round((s - run[0][0]) / CUT).astype(int)
            for k, (_, _, _, g, T) in enumerate(run):
                i = np.where((at == k) & (self.q[:, 0] * sign > 0))[0]
                out[i[polygon_near(g, T, self.p[i], 0.0007)]] = True
        return self.tidy(out, piece=1e-5, hole=1e-5)

    def behind_body(self):
        """Which points lie behind the front ends of the pedicles: the arch and all its processes."""
        out = np.zeros(len(self.p), bool)
        for sign in (1, -1):
            way, o, run = self.neck(sign); out |= ((self.q - o) @ way > run[0][0]) & (self.q[:, 0] * sign > 0)
        return out

    def carries(self, facet):
        """Which points lie on the processes that carry these joint surfaces: the surfaces, the rim round them, and what lies
        opposite through the bone."""
        return self.tidy(self.near(self.p[facet], RIM) | self.even(facet | self.opposite(facet, THICK), 0.002), piece=2e-5, hole=3e-5)

    # ------------------------------------------------------------ the axis
    def neck_of_dens(self):
        """How high the dens begins: above here a cut through it is no wider than the tooth itself."""
        for y in np.arange(self.q[:, 1].max() - 0.004, 0, -CUT):
            for *_, g, T in self.cuts(self.world([0, y, 0]), self.up):
                x = np.array(g.exterior.coords); q = ((np.column_stack([x, np.zeros(len(x)), np.ones(len(x))]) @ np.linalg.inv(T).T)[:, :3] - self.o) @ self.turn.T
                if q[:, 0].min() < 0 < q[:, 0].max() and np.ptp(q[:, 0]) > TOOTH:
                    return y

    def dens(self):
        return (self.q[:, 1] > self.neck_of_dens()) & (np.abs(self.q[:, 0]) < TOOTH / 2 + 0.001)

    def body_of_axis(self):
        """What carries the dens, from side to side between the two upper joint surfaces: in front, at the sides and below."""
        h, wall = self.back_wall(); q = self.q; back = (q[:, 2] < np.nanmedian(wall) + 0.002) & (self.m[:, 2] < -0.3)
        return self.tidy((q[:, 1] < self.neck_of_dens()) & (np.abs(q[:, 0]) < HALF_BODY) & (q[:, 2] > np.nanmedian(wall) - 0.003) & ~back, piece=1e-5, hole=3e-5, largest=True)


ASKED = re.compile(r'joint\.intervertebral@(?!sacrum).*|vertebra_l\d\.intervertebral_surface|.*\.vertebral_foramen|column\.vertebral_canal@(?!sacrum).*|axis\.dens|vertebra_l\d\.vertebral_arch'
                   r'|(axis|vertebra_\w+)\.(pedicle|body|lamina|(superior|inferior)_articular_process)|(axis|vertebra_\w+)\.transverse_process|column\.(cervical|thoracic|lumbar|sacral)_curvature@.*')


# Those that take what was painted before for their middle: the processes and the plates between them, and what is cut out by them.
FROM_OWN = re.compile(r'.*\.(lamina|vertebral_arch|body|transverse_process|(superior|inferior)_articular_process|pedicle)|column\..*_curvature@.*')


def asked(rid, at):
    return rid == PAGE and bool(ASKED.fullmatch(at))


class Shapes:
    """The points that make each of these landmarks of one bone (marks: the areas as they are, for the bounds of the parts
    that are let be)."""

    def __init__(self, part, marks):
        self.part, self.marks, self.V = part, marks, Vertebra(part)

    def have(self, *names):
        at = [n if '@' in n else f'{self.part}.{n}' for n in names]
        return np.any([self.V.painted(self.marks[k]['full']) for k in at if k in self.marks], axis=0)

    def ground_of(self, *names):
        """The ground of these joints on this bone."""
        return self.have(*(f'joint.{n}@{self.part}' for n in names))

    @cached_property
    def canal(self):
        """The wall of the canal: the joint surfaces that it looks at, of the arch and of the first vertebra's side parts, are no part of it."""
        return self.V.tidy(self.V.canal() & ~self.ground_of('facet', 'atlanto_occipital', 'atlanto_axial_lateral'), piece=1e-5)

    @cached_property
    def pedicle(self):
        if self.part != 'axis':
            return self.V.pedicles() & ~self.ground_of('uncovertebral')
        return self.V.tidy(self.V.pedicles() & ~self.have('superior_articular_facet', 'transverse_process', 'transverse_foramen') & ~self.ground_of('facet'), piece=1e-5)

    def surfaces(self):
        """The joint surfaces of the arch, the upper two and the lower two: on either side the higher and the lower of the two
        large pieces, a scrap goes to the one it is nearer to. (The axis has only the lower ones here.)"""
        V, all_of = self.V, self.have(f'joint.facet@{self.part}'); out = [np.zeros(len(V.p), bool), all_of.copy()]
        for sign in (1, -1) if self.part != 'axis' else ():
            mine = all_of & (V.q[:, 0] * sign > 0); at = V.pieces(mine); two = np.argsort(-np.bincount(at[mine], V.a[mine]))[:2]
            high, low = sorted(two, key=lambda k: -V.q[at == k, 1].mean()); i = np.where(mine)[0]
            up = i[cKDTree(V.p[at == high]).query(V.p[i])[0] < cKDTree(V.p[at == low]).query(V.p[i])[0]]; out[0][up], out[1][up] = True, False
        return out

    @cached_property
    def joints(self):
        """The upper and the lower joint processes: each with all of its joint surfaces."""
        V, faces = self.V, self.surfaces(); core = [V.carries(f) if f.any() else f for f in faces]; both = core[0] & core[1]
        if both.any():                                  # (a point on both belongs to the one that is nearer)
            near = np.argmin([cKDTree(V.p[f]).query(V.p[both])[0] for f in faces], axis=0)
            for i in (0, 1):
                core[i][np.where(both)[0][near != i]] = False
        old = [self.have('superior_articular_process'), self.have('inferior_articular_process')]
        return [V.tidy((old[i] | core[i]) & ~core[1 - i] & ~self.pedicle, piece=2e-5, hole=2e-5) for i in (0, 1)]

    @cached_property
    def across(self):
        """The transverse processes: without the pedicles, the joint processes and the edges of the body they were laid over."""
        return self.V.tidy(self.have('transverse_process') & ~self.pedicle & ~self.joints[0] & ~self.joints[1] & ~self.have('uncinate_process') & ~self.ground_of('uncovertebral', 'atlanto_axial_lateral'), piece=1e-5)

    @cached_property
    def plate(self):
        """The laminae, in the same way, and up to the spinous process."""
        V, spine = self.V, self.have('spinous_process'); taken = self.pedicle | self.joints[0] | self.joints[1] | self.across; own = V.tidy(self.have('lamina') & ~taken, piece=1e-5)
        rest = ~taken & ~spine & self.behind
        if self.part == 'axis':                         # (it had only the upper edge: here the arch has no other parts)
            return V.tidy(rest & ~self.have('superior_articular_facet', 'transverse_foramen'), piece=2e-5, hole=2e-5)
        return V.tidy(own | rest & (V.near(V.p[own], GAP) & V.near(V.p[spine], GAP) | V.opposite(own, THICK)), hole=2e-5)

    @cached_property
    def behind(self):
        return self.V.tidy(self.V.behind_body(), largest=True)

    @cached_property
    def arch(self):
        """What lies behind the body and is no process: the pedicles, the laminae and the corners between them."""
        return self.V.tidy(self.behind & ~self.joints[0] & ~self.joints[1] & ~self.across & ~self.have('spinous_process') | self.pedicle | self.plate, hole=2e-5, largest=True)

    @cached_property
    def body(self):
        if self.part == 'axis':
            return self.V.body_of_axis()
        return self.V.tidy(~(self.behind | self.across) if '_c' in self.part else ~self.behind, largest=True)


def curve(part, S=None):
    """A strip down the front of a body (of the sacrum and the coccyx: down the middle of the side to the pelvis), for the
    curve of the column that it is part of: beside it the body itself shows."""
    if S is None:
        V = Solid.of(PAGE, part); to_pelvis = unit(np.array([0, -0.45, 0.9]))
        return V.tidy((np.abs(V.p[:, 0]) < {'sacrum': 0.011, 'coccyx': 0.005}[part]) & (V.n @ to_pelvis > 0.25) & V.seen(V.p.mean(0) + 0.5 * to_pelvis), piece=1e-5, hole=1e-5, largest=True)
    V = S.V; q = V.q; body = S.body & ~V.faces(); half = np.percentile(np.abs(q[body, 0]), 90)
    return V.tidy(body & (np.abs(q[:, 0]) < CURVE * half) & (q[:, 2] > np.median(q[body, 2])) & (V.m[:, 2] > 0.2), piece=1e-5, hole=1e-5, largest=True)


def shapes(part, ids, marks, rid):
    """(The bone, {id: (the points that make the landmark, how far its border is evened out)})."""
    if part in ('sacrum', 'coccyx'):                    # (their other landmarks: trunk.py)
        return Solid.of(PAGE, part), {at: (curve(part), 0.001) for at in ids}
    S = Shapes(part, marks); V = S.V
    rule = dict(intervertebral=lambda: (V.faces(), 0.0015), intervertebral_surface=lambda: (V.faces(), 0.0015), vertebral_foramen=lambda: (S.canal, 0.0012),
                vertebral_canal=lambda: (S.canal, 0.0012), pedicle=lambda: (S.pedicle, 0.0008), vertebral_arch=lambda: (S.arch, 0.0008), lamina=lambda: (S.plate, 0.0008),
                superior_articular_process=lambda: (S.joints[0], 0.0008), inferior_articular_process=lambda: (S.joints[1], 0.0008), transverse_process=lambda: (S.across, 0.0006),
                dens=lambda: (V.dens(), 0.0008), body=lambda: (S.body, 0.0012), **{f'{k}_curvature': lambda: (curve(part, S), 0.001) for k in ('cervical', 'thoracic', 'lumbar')})
    return V, {at: rule[at.split('@')[0].split('.')[1]]() for at in ids}
