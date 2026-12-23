"""Where nerves and vessels run in the wall of the chest and of the belly, measured on this model's own ribs and muscles
(the routes files of the thorax draw their lines with it). Right side; the left one is its mirror image, as the ribs are.

  chest   In the groove on the inside of each rib's lower border lie the vein, the artery and the nerve, from above down
          (Y Hà Nội, "Thành ngực, bụng và ống bẹn"), between the internal and the innermost intercostals (VTT p. 58). Where
          there is no innermost one, behind and in front, they lie on the inner face of the internal ones. The spaces between
          the ribs are those tools/trunk_muscles/chest_wall.py lays the muscles out in.
  belly   The lower ones go on between internal oblique and transversus abdominis (the same chapter), on the way there
          behind the costal cartilages, in front behind the rectus.
  end     Beside the breastbone, and in the belly behind the rectus, a nerve turns forward and comes out through the muscles
          in front of it, where its last branch to the skin begins (the anterior cutaneous branch).

The belly is unrolled round the body's axis: u is the way round from the front, y the height, and at every such place the
radius of the faces of what lies there is measured. All lengths in mm, but for what goes out to the lines (`metres`)."""
import os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles'))
import chest_wall as CW  # noqa: E402

RADIUS = {'vein': 0.9, 'artery': 0.7, 'nerve': 0.5}      # the three in a groove, from above down
GAP = 0.2                                                # between two of them, and to a bone
UNDER = 1.0                                              # the nerve's middle lies at least this far below the rib's lower border
R0, ZC = 115.0, -5.0                                     # unrolled round x = 0, z = ZC; u = the angle from the front x R0 (as belly_wall.py)
EASE = 20                                                # mm past the last cartilage in which it eases out to the rectus
SOFT = 8                                                 # mm over which the corners of the ribs' borders are rounded in a line


def metres(P):
    return [tuple(np.round(p / 1000, 5).tolist()) for p in np.asarray(P, float)]


def unroll(p):
    """(u, y) and the radius of points"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2] - ZC
    return np.stack([np.arctan2(-x, z) * R0, y], -1), np.hypot(x, z)


def roll(q, r):
    a = q[..., 0] / R0
    return np.stack([-r * np.sin(a), q[..., 1], ZC + r * np.cos(a)], -1)


def dense(P, step=1.0):
    """a way through the points, one every `step` mm"""
    P = np.asarray(P, float)
    s = CW.way_along(P)
    return CW.at(P, s, np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1)))


def rounded(P):
    """the way through the points, one every mm, with its corners rounded"""
    return CW.soft(dense(P), SOFT)


def widest(x, mm):
    """the largest value within mm to both sides (one value per mm)"""
    k = int(round(mm))
    p = np.pad(x, k, mode='edge')
    return np.max([p[i:len(p) - 2 * k + i] for i in range(2 * k + 1)], axis=0)


class Chest:
    """The grooves under the ribs."""

    def __init__(self):
        self.wall = CW.Wall()
        g = self.wall.bones
        self.sternum = cKDTree(np.vstack([g.mesh(b).vertices for b in ('manubrium', 'sternum_body', 'xiphoid_process')]))

    def from_sternum(self, P):
        return self.sternum.query(P)[0]

    def width(self, n):
        """how far the two ribs, or their cartilages, are apart at every station of space n"""
        S = self.wall.space(n)
        return np.nanmin(S.low, 1) - np.nanmax(S.up, 1)

    def joined(self, n, start, line, first):
        """The points `start`, led on into the line of space n from its station `first` on, one point per mm, with the
        corners rounded. In the wall it keeps the line's own depth, so that it stays between the same muscles."""
        P = rounded(np.vstack([start, line[first:]]))
        i = cKDTree(line).query(P)[1]
        o = self.wall.space(n).o[i]
        w = np.clip((i - first - 4) / 10, 0, 1)
        return P + (w * np.einsum('ij,ij->i', line[i] - P, o))[:, None] * o

    def _free(self, S, which, depth, r):
        """how far across the middle of a tube has to lie to be clear of that rib, at `depth` under its outer lip"""
        E, side = (S.up, 1) if which == 'up' else (S.low, -1)
        out = np.full(len(S.s), -np.inf)
        for d in np.linspace(-r, r, 7):
            for i, e in enumerate(E):
                k, x = ~np.isnan(e), S.lip[which][i] - depth[i] - d
                if S.DEPTHS[k][0] - 0.25 <= x <= S.DEPTHS[k][-1] + 0.25:
                    out[i] = max(out[i], side * np.interp(x, S.DEPTHS[k], e[k]) + np.sqrt(r * r - d * d) + GAP)
        return side * out

    def line(self, n, kind='nerve'):
        """The way of the vein, the artery or the nerve along space n: (mm along the space, points)."""
        S, r = self.wall.space(n), RADIUS[kind]
        face, mid = CW.DEPTH['internal'][1], (CW.DEPTH['internal'][1] + CW.DEPTH['innermost'][0]) / 2
        between = np.zeros(len(S.s))                                    # (1 where the innermost muscle covers it)
        if n in CW.SPACES['innermost']:
            a, b = CW.ends_of(S, 'innermost')[0]
            between = np.clip(np.minimum(S.s - a, b - S.s) / 10 + 1, 0, 1)
            between = between * between * (3 - 2 * between)
        depth = lambda q: mid * between + (face + RADIUS[q] + 0.1) * (1 - between)     # noqa: E731
        # the stack from above down: the vein as high as the bone lets it, the artery and the nerve under it; the nerve at
        # the rib's lower border at the highest
        low = CW.soft(np.nanmax(S.up, 1), 5)
        step = {'vein': RADIUS['vein'] + 2 * GAP + 2 * RADIUS['artery'] + RADIUS['nerve'], 'artery': RADIUS['artery'] + GAP + RADIUS['nerve'], 'nerve': 0.0}
        nerve = np.max([low + UNDER] + [self._free(S, 'up', depth(q), RADIUS[q]) + step[q] for q in RADIUS], axis=0)
        nerve = CW.soft(widest(nerve, 4), 6)
        other = self._free(S, 'low', depth('nerve'), RADIUS['nerve'])   # (where the ribs come close: half way between them)
        other = np.where(np.isfinite(other), other, np.nanmin(S.low, 1))
        nerve = np.minimum(nerve, CW.soft(np.maximum(other, (np.nanmax(S.up, 1) + np.nanmin(S.low, 1)) / 2), 4))
        c = nerve - step[kind]
        ea, eb = (S.edge(w, mid, 1.0) for w in ('up', 'low'))
        w = np.clip((c - ea) / np.maximum(eb - ea, 1), 0, 1)
        out = S.lip['up'] * (1 - w) + S.lip['low'] * w - depth(kind)
        return S.s, S.m + S.d * c[:, None] + S.o * out[:, None]


class Faces:
    """The faces of parts, asked for by unrolled place."""

    def __init__(self, path, *names):
        g = trimesh.load(os.path.join(ROOT, path), process=False).geometry
        T = np.concatenate([np.asarray(g[n].vertices)[g[n].faces] for n in names]) * 1000
        self.A, self.e1, self.e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        self.lo, self.hi = T[:, :, 1].min(1), T[:, :, 1].max(1)

    def at(self, q):
        """the radius of the outermost and of the innermost face at every (u, y); nan where the part is not"""
        out = np.full((2, len(q)), np.nan)
        for i, (u, y) in enumerate(q):
            k = (self.lo <= y) & (self.hi >= y)
            A, e1, e2 = self.A[k] - [0, y, ZC], self.e1[k], self.e2[k]
            d = np.array([-np.sin(u / R0), 0, np.cos(u / R0)])
            h = np.cross(d, e2)                                         # (Moeller and Trumbore: one ray against all of them)
            D = np.einsum('ij,ij->i', e1, h)
            ok = np.abs(D) > 1e-9
            f = np.where(ok, 1 / np.where(ok, D, 1), 0)
            a = -f * np.einsum('ij,ij->i', A, h)
            c = np.cross(-A, e1)
            b, t = f * (c @ d), f * np.einsum('ij,ij->i', e2, c)
            hit = ok & (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6) & (t > 0)
            if hit.any():
                out[:, i] = t[hit].max(), t[hit].min()
        return out


class Layers:
    """The muscles of the wall, by the side of the nerves and vessels they lie on."""
    OUTSIDE = ('external_intercostals', 'internal_intercostals', 'external_oblique', 'internal_oblique', 'rectus_abdominis')
    INSIDE = ('innermost_intercostals', 'subcostales', 'transversus_thoracis', 'transversus_abdominis', 'diaphragm')
    DEEP = 1.0           # mm: a line lies on the wrong side of a sheet when its middle is that far behind the near face

    def __init__(self):
        self._f = {}

    def __call__(self, name):
        if name not in self._f:
            whole = name if name == 'diaphragm' else name + '_r'
            self._f[name] = Faces('models/thorax_muscles/muscles_full.glb', f'muscle.{whole}')
        return self._f[name]

    def wrong(self, P):
        """[(muscle, how many points of the line P, one per mm, lie on the wrong side of it, the height of the first)]"""
        q, r = unroll(np.asarray(P, float))
        out = []
        for name in self.OUTSIDE + self.INSIDE:
            outer, inner = self(name).at(q)
            with np.errstate(invalid='ignore'):
                bad = r > inner + self.DEEP if name in self.OUTSIDE else r < outer - self.DEEP
            if bad.any():
                out.append((name, int(bad.sum()), float(P[np.flatnonzero(bad)[0]][1])))
        return out


class Belly:
    """The way of the lower ones out of the chest into the belly's wall and on to the rectus."""

    def __init__(self, layers):
        chest = 'models/thorax/thorax_full.glb'
        g = trimesh.load(os.path.join(ROOT, chest), process=False).geometry
        self.bones = Faces(chest, *[k for k in g if k.endswith('_r') and k.startswith(('rib_', 'cartilage.'))], 'xiphoid_process')
        self.over = [(layers('internal_intercostals'), 0.1), (layers('internal_oblique'), 0.1)]
        self.rectus, self.under = layers('rectus_abdominis'), layers('transversus_abdominis')

    def band(self, q, r):
        """How far out (hi) and how far in (lo) a tube of radius r may lie at every (u, y): nan where nothing holds it"""
        bone = self.bones.at(q)[1] - r - GAP
        rectus = self.rectus.at(q)[1] - r - GAP
        last = np.flatnonzero(np.isfinite(bone))                        # (just past the last cartilage the rectus lies far in
        if len(last):                                                   #  front of it: the way out to it is a gentle one)
            rectus[:last[-1] + EASE] = np.nan
        hi = np.fmin(bone, rectus)
        for f, gap in self.over:
            hi = np.fmin(hi, f.at(q)[1] - r - gap)
        return hi, self.under.at(q)[0] + r + 0.1

    def led(self, q, r, start):
        """The radius of a tube of radius r led along the places q, one per mm. Its first places have the radii `start`
        already; after them it lies half way between the muscles, or on the inner face of what is in front of it."""
        hi, lo = self.band(q, r)
        tight = lo > hi                                                 # (no room between them: in the middle)
        hi[tight] = lo[tight] = (lo[tight] + hi[tight]) / 2
        aim = np.where(np.isfinite(lo) & np.isfinite(hi), (lo + hi) / 2, np.where(np.isfinite(hi), hi, lo))
        n, i = len(start), np.arange(len(q))
        aim[:n], known = start, np.isfinite(aim) | (i < n)
        R = np.interp(i, i[known], aim[known])
        hi, lo = np.where(np.isfinite(hi), hi, np.inf), np.where(np.isfinite(lo), lo, -np.inf)
        hold = np.clip((n - i) / 20, 0, 1)                              # (1: as it came, 0: free)
        for _ in range(60):
            R = np.clip(CW.soft(R, 5), lo, hi)
            R[:n] = R[:n] * (1 - hold[:n]) + start * hold[:n]
        return CW.soft(R, 2)


def led_on(belly, P, way, r):
    """The line P (one point per mm), left where the places `way` (u, y) begin and led on along them through the belly's
    wall, as a tube of radius r."""
    q, R = unroll(P)
    way = np.asarray(way, float)
    k = int(np.flatnonzero(q[:, 0] > way[0, 0] + 8).max()) + 1          # (the last 8 mm before them are its way over)
    b = max(0, k - 60)
    Q = CW.soft(dense(np.vstack([q[b:k], way])), SOFT)
    n = int(np.flatnonzero(Q[:, 0] > q[k - 1, 0]).max()) + 1            # (as many of them as came with P)
    start = np.interp(np.arange(n), np.linspace(0, n - 1, k - b), R[b:k])
    return np.vstack([P[:b], roll(Q, belly.led(Q, r, start))])


def turned_out(P, front, past=1.0, bend=8.0):
    """The line P with its end turned forward, round a bend of `bend` mm, and straight on until it lies `past` mm in front
    of the muscles `front` (Faces)."""
    t, f = P[-1] - P[-7], np.array([0, 0, 1.0])
    t /= np.linalg.norm(t)
    o = f - (f @ t) * t                                                 # (the side it turns to)
    o /= np.linalg.norm(o)
    a = np.linspace(0, np.arccos(f @ t), 13)[1:, None]
    out = P[-1] + bend * (np.sin(a) * t + (1 - np.cos(a)) * o)
    far = np.arange(1.0, 60.0)[:, None]
    on = out[-1] + far * f                                              # (straight on, as far as the muscles reach)
    q, r = unroll(on)
    face = np.nanmax(np.vstack([m.at(q)[0] for m in front] + [np.full(len(on), -np.inf)]), axis=0)
    inside = np.flatnonzero(r < face + past)
    return np.vstack([P, out, on[:inside.max() + 1 if len(inside) else 0]])
