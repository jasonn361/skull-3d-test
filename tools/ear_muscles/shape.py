"""The muscles of the ear, worked out on the app's own bones, muscles and ear cartilage, both sides:

  superior, anterior, posterior auricular muscle     from the side of the head to the auricle (VTT p. 30, "Các cơ tai")
  tensor tympani, stapedius                          to the malleus and the stapes, inside the temporal bone (VTT p. 147)

No free model has them. Nothing is drawn by eye: both ends of a muscle are lines on the app's own surfaces, every fibre is a thread
pulled tight between them over whatever lies under it, and the width, the length and the slips come from dissections:

  superior    a fan 47 mm high in its middle and 50 mm wide, from the epicranial aponeurosis and the temporal fascia to the upper part of
              the auricle's cranial surface (Aesthetic Plast Surg 2021;45:309, 12 sides); the largest of the three, ending in a thin
              flat tendon (Gray's Anatomy)
  posterior   a flat muscle of two bellies, 28 mm long, 6 to 9 mm wide, its first 20 mm on the mastoid process, to the eminence of the
              concha; three quarters end in one tendon (World Neurosurg 2024, 18 sides; Int J Anat Var 2022, 99 sides)
  anterior    the smallest: a thin fan from the temporal fascia at the lateral edge of the epicranial aponeurosis to the front of the
              helix (Gray's; Elsevier, Complete Anatomy). No study gives its size: 24 mm long, 19 mm wide where it starts, as Gray's draws it

The three lie in one layer with temporoparietalis, which blends with them on the side of the head (VTT p. 29).

  tensor tympani, stapedius    as they stand in the colour slices of a real ear, the one the app's ear bones come from (OpenEar, specimen
              ZETA, Sieber et al. 2019, CC BY 4.0): the middle and the two widths of belly and tendon, read off slice by slice (TT_, ST_)

    /tmp/v/bin/python -I tools/ear_muscles/shape.py [muscle ...]      writes models/head_muscles on every level
Needs numpy, scipy, trimesh, embreex. Run again it writes the same muscles again. README.md: what has to run after it."""
import json, os, sys
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline, PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'trunk_muscles'), os.path.join(ROOT, 'tools', 'muscles')]
from intersections import read_glb, parts_of  # noqa: E402

MM = 0.001
FILES = {'skull': 'models/skull_full.glb', 'head': 'models/head_muscles/muscles_full.glb', 'neck': 'models/neck_muscles/muscles_full.glb', 'auricle': 'models/ear_cartilages/cartilages_full.glb', 'ossicles': os.environ.get('OSSICLES', 'models/ear_bones/ossicles_full.glb')}


class Body:
    """the app's own parts by name, detailed level, in millimetres. Everything here is worked out for a right ear: with side 'l' the
    left half of the head is given as its mirror image, under the right side's names, and what comes out is mirrored back"""
    def __init__(self, side='r'):
        self.side, self.d, self.m = side, {}, {}
        for f in FILES.values():
            self.d.update(parts_of(*read_glb(os.path.join(ROOT, f))))

    def __call__(self, pid):
        if pid not in self.m:
            left = self.side == 'l'; d = self.d[pid[:-2] + '_l' if left and pid.endswith('_r') else pid]; v = d['POSITION'].astype(np.float64) / MM; f = np.asarray(d['indices']).reshape(-1, 3)
            self.m[pid] = trimesh.Trimesh(v * [-1, 1, 1], f[:, ::-1], process=True) if left else trimesh.Trimesh(v, f, process=True)
        return self.m[pid]

    def all(self, *pids):
        return trimesh.util.concatenate([self(p) for p in pids])


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def curve(pairs, f):
    """a smooth run through (place, value) pairs"""
    return PchipInterpolator(*np.array(pairs, float).T)(f)


class Side:
    """the side of the head as a relief: how far out (x, mm, right side) it reaches at every height y and depth z"""
    def __init__(self, mesh, y=(1555, 1665), z=(-60, 45), step=0.3):
        self.y, self.z = np.arange(*y, step), np.arange(*z, step); Y, Z = np.meshgrid(self.y, self.z, indexing='ij')
        o = np.stack([np.full(Y.size, -130.0), Y.ravel(), Z.ravel()], 1); at, ray, _ = mesh.ray.intersects_location(o, np.tile([1.0, 0, 0], (len(o), 1)), multiple_hits=False)
        x = np.full(Y.size, np.nan); x[ray] = at[:, 0]; x = x.reshape(Y.shape); x[x > -40] = np.nan      # (the ear canal and the space below the skull: no bed)
        hole = np.isnan(x); w = gaussian_filter((~hole).astype(float), 6); filled = np.where(hole, gaussian_filter(np.where(hole, 0, x), 6) / np.maximum(w, 1e-6), x)
        even = gaussian_filter(filled, 0.9 / step); self.x = np.minimum(filled, even)       # (the source's small pits are bridged, its bumps stay under the muscle)
        self.f = RegularGridInterpolator((self.y, self.z), self.x, bounds_error=False, fill_value=None)

    def __call__(self, y, z):
        return self.f(np.stack([y, z], -1))


def taut(s, x):
    """x along s pulled tight outwards (towards smaller x): the hull of the bed, its ends kept"""
    hull = []
    for i in range(len(s)):
        while len(hull) > 1:
            a, b = hull[-2:]
            if (x[b] - x[a]) * (s[i] - s[a]) >= (x[i] - x[a]) * (s[b] - s[a]):
                hull.pop()
            else:
                break
        hull.append(i)
    return np.interp(s, s[hull], x[hull])


def lies_on(mesh, p, d, back=6.0, reach=14.0):
    """where the rays from p - back * d along d meet the mesh (the points themselves where they miss it)"""
    o = p - unit(d) * back; at, ray, _ = mesh.ray.intersects_location(o, unit(d), multiple_hits=False); out, ok = p.copy(), np.zeros(len(p), bool)
    ok[ray] = np.linalg.norm(at - o[ray], axis=1) < back + reach; out[ray[ok[ray]]] = at[ok[ray]]; return out, ok


def bundles(k, count, seed, sharp=0.75):
    """k + 1 places across a muscle of `count` fibre bundles: 0 in the furrow between two, 1 on the back of a bundle; and the bundle each is in"""
    rng = np.random.default_rng(seed); w = 1 + 0.35 * rng.uniform(-1, 1, count); e = np.r_[0, np.cumsum(w)] / w.sum(); v = np.linspace(0, 1, k + 1)
    i = np.clip(np.searchsorted(e, v, 'right') - 1, 0, count - 1); u = (v - e[i]) / (e[i + 1] - e[i]); return np.sin(np.pi * np.clip(u, 0, 1)) ** sharp, i


def sheet(side, start, end, target, thick, n, k, furrows=(8, 1), depth=0.14, lift=0.15, ragged=0.0, last=0.5, flat=3.0, bend=None):
    """a flat muscle: k + 1 fibres, each a thread pulled tight over the side of the head from the line `start` to the line `end` (both
    lists of (y, z) mm; x comes from the bed), and from there on straight to where it meets the mesh `target`.
      thick     (share of the way, mm) pairs          furrows   (bundles, seed), depth: how deep the furrows between them are (share)
      ragged    mm by which the bundles start higher or lower than one another, each with a round tip of its own
      last      thickness (mm) where it ends on the target
      end       (y, z, x): the place on the target every fibre runs to
    Returns its under side and its upper side, (n + 1) x (k + 1) points each (mm)."""
    f, v = np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1); start, end = np.array(start, float), np.array(end, float)
    along = lambda P: np.stack([curve(np.c_[np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))] / np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1).sum(), P[:, c]], v) for c in range(P.shape[1])], 1)  # noqa: E731
    S, E = along(start), along(end); back, which = bundles(k, *furrows); rng = np.random.default_rng(furrows[1] + 100)
    tips = gaussian_filter1d((ragged * rng.uniform(-1, 1, furrows[0]))[which], k / furrows[0] / 3.2, mode='nearest') + 0.45 * ragged * back - 1.3 * ragged * np.abs(2 * v - 1) ** 9   # (round tips, round corners)
    S = S - unit(E[:, :2] - S[:, :2]) * tips[:, None]
    X, YZ = np.zeros((n + 1, k + 1)), np.zeros((n + 1, k + 1, 2)); fine = np.linspace(0, 1, 6 * n + 1)
    for j in range(k + 1):
        q = S[j] + (E[j, :2] - S[j]) * fine[:, None]
        if bend is not None:
            q = q + bend * np.sin(np.pi * fine)[:, None] * (2 * v[j] - 1) * np.array([-(E[j, 1] - S[j, 1]), E[j, 0] - S[j, 0]]) / np.linalg.norm(E[j, :2] - S[j])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; x = side(q[:, 0], q[:, 1]) - lift; x[-1] = E[j, 2]
        near = s > s[-1] - 1.0; x[near & (x < E[j, 2])] = E[j, 2]          # (the bed does not count where the fibre has reached its end)
        x = gaussian_filter1d(taut(s, x), n / 14, mode='nearest'); X[:, j] = np.interp(f, fine, x); YZ[:, j] = np.stack([np.interp(f, fine, q[:, c]) for c in range(2)], 1)
    X = gaussian_filter(X, (0, k / 22), mode='nearest'); low = np.concatenate([X[..., None], YZ], -1)
    along_, across = np.gradient(low, axis=0), np.gradient(low, axis=1); N = unit(np.cross(along_, across)); N = N * np.sign(-N[..., :1].mean()); N = unit(gaussian_filter(N, (1.5, 1.5, 0), mode='nearest'))
    round_ = np.clip(1 - np.abs(2 * v - 1) ** (2 * flat), 0, 1) ** 0.5; belly = np.clip(f / 0.12, 0, 1) * np.clip((1 - f) / 0.3, 0, 1)
    t = curve(thick, f)[:, None] * (0.18 + 0.82 * round_[None]) * (1 - depth * belly[:, None] * (1 - back[None])); top = low + N * np.maximum(t, 0.12)[..., None]
    way = unit(low[-1] - low[-4]); mid = (low[-1] + top[-1]) / 2; hit, ok = lies_on(target, mid, way)
    if not ok.all():
        raise SystemExit(f'{(~ok).sum()} fibres miss their end')
    up = unit(N[-1] - way * (N[-1] * way).sum(1)[:, None]); half = 0.5 * last * (0.35 + 0.65 * round_)
    ends = [lies_on(target, hit + up * (z * half)[:, None], way, back=1.5, reach=3.0)[0] + way * 0.12 for z in (-1, 1)]     # (a hair into the cartilage: no gap shows)
    m = max(3, int(0.18 * n)); w = np.clip((np.arange(n + 1) - (n - m)) / m, 0, 1); w = (w * w * (3 - 2 * w))[:, None, None]
    return [A + (e - A[-1])[None] * w for A, e in zip((low, top), ends)]


def superior(B):
    """the fan above the ear"""
    side = Side(B.all('temporal_bone_r', 'parietal_bone_r', 'muscle.temporalis_r', 'muscle.temporoparietalis_r'))
    a = np.radians(np.linspace(-33, 32, 11)); r = 47.5 - 5.5 * (np.degrees(a) / 33) ** 2
    start = [(1597.0 + q * np.cos(t), -3.4 + q * np.sin(t)) for t, q in zip(a, r)]
    end = [(1597.6, -7.6, -75.6), (1598.2, -5.6, -74.6), (1598.4, -3.4, -74.2), (1598.2, -1.4, -74.4), (1597.6, 0.6, -75.2)]
    return [sheet(side, start, end, B('ear.auricular_cartilage_r'), [[0, 0.25], [0.06, 0.8], [0.3, 1.15], [0.75, 1.3], [0.9, 0.9], [1, 0.6]], 36, 44, furrows=(13, 4), ragged=2.2, bend=-1.8)]


def posterior(B):
    """two flat bellies behind the ear, one above the other, on the mastoid process; they end side by side on the back of the concha"""
    side = Side(B.all('temporal_bone_r', 'parietal_bone_r', 'occipital_bone', 'muscle.temporoparietalis_r', 'muscle.sternocleidomastoid_r', 'muscle.occipitalis_r')); ear = B('ear.auricular_cartilage_r')
    thick = [[0, 0.25], [0.08, 0.9], [0.3, 1.45], [0.65, 1.5], [0.85, 1.0], [1, 0.7]]; out = []
    for start, end, seed in (([(1583.0, -39.6), (1581.0, -41.2), (1578.6, -41.4)], [(1580.6, -14.6, -69.4), (1579.0, -14.6, -68.9), (1577.6, -14.4, -68.4)], 7),
                             ([(1576.8, -40.6), (1574.8, -39.6), (1573.0, -37.4)], [(1577.4, -14.4, -68.3), (1576.0, -14.2, -67.6), (1574.6, -13.9, -66.9)], 8)):
        out.append(sheet(side, start, end, ear, thick, 24, 18, furrows=(5, seed), ragged=1.5, depth=0.13, flat=2.2, last=0.7))
    return out


def anterior(B):
    """the small thin fan in front of the ear"""
    side = Side(B.all('temporal_bone_r', 'parietal_bone_r', 'sphenoid_bone', 'zygomatic_bone_r', 'muscle.temporalis_r', 'muscle.temporoparietalis_r'))
    a = np.radians(np.linspace(14, 58, 9)); r = 24.0 - 2.5 * ((np.degrees(a) - 36) / 22) ** 2
    start = [(1592.6 + q * np.sin(t), 1.6 + q * np.cos(t)) for t, q in zip(a, r)]
    end = [(1590.6, 1.4, -73.0), (1592.0, 1.6, -73.4), (1593.6, 1.7, -73.8), (1595.0, 1.8, -74.4)]
    return [sheet(side, start, end, B('ear.auricular_cartilage_r'), [[0, 0.2], [0.08, 0.6], [0.35, 0.95], [0.7, 1.0], [0.9, 0.8], [1, 0.6]], 22, 32, furrows=(9, 11), ragged=1.3, depth=0.11, bend=-0.8)]


def strand(points, sections, up, target, n, k, furrows, depth=0.08):
    """a round or oval muscle or tendon along a smooth line through `points` (mm), the last of them on the bone `target`:
      sections  (mm along the line, half its width across `up`, half its height along `up`)
      up        the way that is up in every cross-section
    Returns its rings, (n + 1) x k points (mm), from a round end to the bone."""
    P = np.array(points, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; line = CubicSpline(s, P); tip = sections[0][1]; m = max(4, n // 10)
    x = np.r_[tip * (1 - np.cos(np.linspace(0, np.pi / 2, m + 1)))[:-1], np.linspace(tip, s[-1], n + 1 - m)]; C, T = line(x), unit(line(x, 1)); U = np.array(up, float); U = unit(U - T * (T @ U)[:, None]); R = np.cross(U, T)
    round_ = np.sqrt(np.clip(1 - np.clip(1 - x / tip, 0, 1) ** 2, 0.02, 1)); w, h = (curve([(q[0], q[i]) for q in sections], x) * round_ for i in (1, 2)); a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    belly = np.clip((np.minimum(w, h) / np.minimum(w, h).max() - 0.45) / 0.3, 0, 1); furrow = 1 - depth * belly[:, None] * (1 - bundles(k, *furrows)[0][:-1][None])     # (none on the tendon)
    V = C[:, None] + furrow[..., None] * (R[:, None] * (w[:, None] * np.cos(a))[..., None] + U[:, None] * (h[:, None] * np.sin(a))[..., None])
    way = np.repeat(T[-1:], k, 0); hit, ok = lies_on(target, V[-1], way, back=1.6, reach=2.0)
    if ok.mean() < 0.7:
        raise SystemExit(f'only {ok.sum()} of {k} places of the end meet the bone')
    mean = ((hit - V[-1])[ok] @ T[-1]).mean(); hit[~ok] = V[-1][~ok] + T[-1] * mean; to = hit + way * 0.06 - V[-1]
    g = np.clip((np.arange(n + 1) - (n - m)) / m, 0, 1); return V + to[None] * (g * g * (3 - 2 * g))[:, None, None]


# the tensor tympani in the slices: a straight frame along its belly (mm along it from the bend at the cochleariform process, how far
# inwards and how far up its middle lies, half its width, half its height), read from cross-sections 0.6 mm apart; the slices end 10 mm in
# front of the bend, from there it runs on straight and then down into the groove of the auditory tube between the petrous part and the greater wing
TT_AT, TT_WAY = np.array([-40.0, 1582.7, -5.0]), unit(np.array([0.795, -0.217, 0.566]))
TT_UP = unit(np.array([0, 1.0, 0]) - TT_WAY * TT_WAY[1]); TT_IN = np.cross(TT_UP, TT_WAY)
TT_BELLY = [(17.4, -0.7, -2.3, 0.55, 0.18), (16.6, -0.75, -1.75, 0.95, 0.42), (15.4, -0.72, -1.25, 1.0, 0.62), (13.8, -0.62, -0.75, 1.0, 0.78), (12.0, -0.52, -0.42, 1.0, 0.9), (10.0, -0.46, -0.3, 0.98, 0.95),
            (8.4, -0.4, -0.32, 0.95, 0.96), (7.2, -0.32, -0.4, 0.9, 0.94), (6.0, -0.21, -0.43, 0.82, 0.9), (4.8, -0.08, -0.31, 0.74, 0.87), (3.6, 0.06, -0.23, 0.62, 0.78), (2.4, 0.3, -0.15, 0.44, 0.58), (1.2, 0.4, -0.04, 0.32, 0.42)]
TT_TENDON = [(-39.95, 1582.74, -5.12, 0.34, 0.36), (-40.38, 1582.7, -5.4, 0.34, 0.34), (-40.8, 1582.52, -5.3, 0.33, 0.32), (-41.25, 1582.2, -5.06, 0.33, 0.3), (-41.8, 1581.96, -4.94, 0.33, 0.29), (-42.4, 1581.74, -4.93, 0.35, 0.29), (-43.0, 1581.6, -4.97, 0.42, 0.32)]


def tensor_tympani(B):
    """from the groove of the auditory tube through its bony canal, round the cochleariform process, to the top of the malleus' handle"""
    P = [TT_AT + TT_WAY * t + TT_IN * i + TT_UP * u for t, i, u, _, _ in TT_BELLY] + [np.array(q[:3]) for q in TT_TENDON]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; half = [q[3:] for q in TT_BELLY + TT_TENDON]
    return [strand(P, [(x, *h) for x, h in zip(s, half)], TT_UP, B('malleus_r'), 54, 22, furrows=(8, 3))]


# the stapedius in the slices: a line along it from below (mm), and there its middle (mm to the back-upper side of that line, mm outwards), half its width and height
ST_LINE = [(-42.2, 1572.8, -16.9), (-42.3, 1574.0, -16.6), (-42.45, 1575.2, -16.2), (-42.6, 1576.5, -15.8), (-42.8, 1577.8, -15.2), (-42.9, 1579.0, -14.6), (-42.9, 1580.2, -13.8), (-42.8, 1581.2, -12.8), (-42.55, 1581.75, -11.6), (-42.1, 1581.8, -10.5), (-41.75, 1581.6, -9.3)]
ST_CUTS = [(11.9, -0.08, 0.0, 0.2, 0.22), (11.3, -0.08, 0.0, 0.45, 0.5), (10.3, -0.14, 0.0, 0.62, 0.6), (9.4, -0.02, 0.0, 0.82, 0.66), (8.5, 0.06, -0.05, 0.87, 0.78), (7.5, 0.12, 0.0, 0.84, 0.84), (6.6, 0.18, 0.06, 0.76, 0.86), (5.7, 0.12, -0.03, 0.6, 0.8),
           (4.7, 0.12, -0.1, 0.54, 0.7), (3.8, 0.05, -0.14, 0.42, 0.58), (3.0, 0.06, -0.05, 0.32, 0.48), (2.3, 0.04, -0.02, 0.26, 0.34), (1.6, -0.12, 0.05, 0.2, 0.22), (1.0, -0.12, 0.06, 0.18, 0.19), (0.5, -0.06, 0.0, 0.2, 0.19), (0.12, 0.0, 0.0, 0.24, 0.2)]


def stapedius(B):
    """from its canal beside the facial nerve through the tip of the pyramidal eminence to the neck of the stapes"""
    Q = np.array(ST_LINE[::-1], float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; C = CubicSpline(s, Q); out = np.array([-1.0, 0, 0]); P = []
    for t, r, u, _, _ in ST_CUTS:
        d = unit(C(t, 1)); U = unit(out - d * (out @ d)); P.append(C(t) + np.cross(U, -d) * r + U * u)
    P = np.array(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return [strand(P, [(x, *q[3:]) for x, q in zip(s, ST_CUTS)], out, B('stapes_r'), 44, 20, furrows=(7, 5))]


# the muscle, the lines each level keeps of it (every n-th along it, every n-th across it), its names in the manifest, what it is made from
HEAD = 'worked out on the app\'s skull, scalp muscles and ear cartilage (tools/ear_muscles/shape.py)'
SLICES = 'drawn after the colour slices of the OpenEar library, specimen ZETA (tools/ear_muscles/shape.py)'
OWN = {
    'auricularis_anterior': (anterior, {'full': (1, 1), 'medium': (3, 3), 'low': (8, 8)}, ('Auricularis anterior', 'Cơ tai trước'), HEAD),
    'auricularis_superior': (superior, {'full': (1, 1), 'medium': (3, 3), 'low': (7, 8)}, ('Auricularis superior', 'Cơ tai trên'), HEAD),
    'auricularis_posterior': (posterior, {'full': (1, 1), 'medium': (3, 3), 'low': (8, 6)}, ('Auricularis posterior', 'Cơ tai sau'), HEAD),
    'tensor_tympani': (tensor_tympani, {'full': (1, 1), 'medium': (4, 2), 'low': (9, 4)}, ('Tensor tympani', 'Cơ căng màng nhĩ'), SLICES),
    'stapedius': (stapedius, {'full': (1, 1), 'medium': (4, 2), 'low': (9, 4)}, ('Stapedius', 'Cơ bàn đạp'), SLICES),
}
# the two muscles of the ear bones: a few millimetres long, inside the solid temporal bone. `close`: the share of the free area each takes
# when it is picked (js/viewer.js poseOf, as the ear bones have it); FINE: their shading is worked out at this many times their size, since its
# steps (10 mm and 40 mm) are made for muscles of the limbs; only the ear bones and they themselves cast a shade
CLOSE, FINE = {'tensor_tympani': 0.12, 'stapedius': 0.09}, 8.0
CREDIT = ' Tensor tympani and stapedius drawn after the OpenEar library, specimen ZETA (Sieber D. et al. 2019, doi:10.5281/zenodo.1473724), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).'


def closed(V, rows=None, cols=None):
    """the mesh of a sheet: under side, upper side, both edges and both ends; rows, cols: which of its lines to keep"""
    lo, hi = (x[np.ix_(range(len(x)) if rows is None else rows, range(x.shape[1]) if cols is None else cols)] for x in V)
    n, k = lo.shape[:2]; v = np.vstack([lo.reshape(-1, 3), hi.reshape(-1, 3)]); i = np.arange(n * k).reshape(n, k); j = i + n * k; F = []
    quad = lambda a, b, c, d: F.extend([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])   # noqa: E731
    quad(j[:-1, :-1], j[:-1, 1:], j[1:, 1:], j[1:, :-1]); quad(i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:])
    for a, b in ((i[:, 0], j[:, 0]), (j[:, -1], i[:, -1])):
        quad(a[:-1], b[:-1], b[1:], a[1:])
    quad(i[0, :-1], i[0, 1:], j[0, 1:], j[0, :-1]); quad(j[-1, :-1], j[-1, 1:], i[-1, 1:], i[-1, :-1])
    m = trimesh.Trimesh(v, np.vstack(F), process=True); m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m


def tube(V, rows=None, around=None):
    """the mesh of a strand: its rings joined, both ends closed"""
    V = V[np.ix_(range(len(V)) if rows is None else rows, range(V.shape[1]) if around is None else around)]; n, k = V.shape[:2]; i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1)
    F = [np.stack([i[:-1], j[:-1], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], i[1:]], -1).reshape(-1, 3)]; v = np.vstack([V.reshape(-1, 3), V[0].mean(0), V[-1].mean(0)])
    F += [np.stack([np.full(k, n * k), j[0], i[0]], -1), np.stack([np.full(k, n * k + 1), i[-1], j[-1]], -1)]; m = trimesh.Trimesh(v, np.vstack(F), process=True)
    if m.volume < 0:
        m.invert()
    return m


def rows_kept(V, along, across):
    """the mesh of one body with every `along`-th line along it and every `across`-th across it (the first and the last always)"""
    flat = isinstance(V, list); n, k = (V[0] if flat else V).shape[:2]; rows = sorted(set(range(0, n, along)) | {n - 1})
    return closed(V, rows, sorted(set(range(0, k, across)) | {k - 1})) if flat else tube(V, rows, list(range(0, k, across)))


def ends_of(V):
    """the line along which a body starts and the line along which it ends (one point each for a strand), metres"""
    return [[[round(float(c) * MM, 6) for c in p] for p in q] for q in (((V[0][0] + V[1][0]) / 2, (V[0][-1] + V[1][-1]) / 2) if isinstance(V, list) else (V[:1].mean(1), V[-1:].mean(1)))]


def keep_ends(new):
    """ends.json: both ends of every body as the shape was given them. Read by tools/soft_landmarks/build.py (origin and insertion) and by
    tools/tendons/manual.py (the pale tendons), so that all three speak of the same place"""
    path = os.path.join(HERE, 'ends.json'); was = json.load(open(path)) if os.path.exists(path) else {}
    for (n, side), bodies in new.items():
        both = [ends_of(V) for V in bodies]; was.setdefault('muscle.' + n, {})[side] = {k: [[[-x if side == 'l' else x, y, z] for x, y, z in b[i]] for b in both] for i, k in enumerate(('origin', 'insertion'))}
    with open(path, 'w') as f:
        json.dump(was, f, indent=None, separators=(',', ':'), sort_keys=True); f.write('\n')


def add(want):
    """writes the muscles named in `want` into models/head_muscles: both sides, three levels, their shading, their rows in the manifest"""
    from intersections import bake_module, write_glb
    from own_pieces import add_part
    import missing_pieces as MP
    BK, new, pid = bake_module(), {}, lambda n, side: f'muscle.{n}_{side}'      # noqa: E731
    for side in 'rl':
        B = Body(side)
        for n in want:
            new[n, side] = OWN[n][0](B); m = [rows_kept(V, 1, 1) for V in new[n, side]]
            if not all(x.is_watertight for x in m):
                raise SystemExit(f'{n}: a body is not closed')
            print(f'{pid(n, side)}: {len(m)} bodies, {sum(x.volume for x in m):.0f} mm3')
    keep_ends(new)
    folder = os.path.join(ROOT, 'models', 'head_muscles'); levels, count, box = {}, {}, {}
    MP.OCCLUDERS['head_muscles'] = ['models/skull_{level}.glb', 'models/ear_cartilages/cartilages_{level}.glb']; MP.OCCLUDERS['nothing else'] = []
    for level in ('full', 'medium', 'low'):
        path = os.path.join(folder, f'muscles_{level}.glb'); j, b = read_glb(path)
        for n, side in new:
            add_part(j, 'muscle.temporoparietalis_r', pid(n, side))
        P, put = parts_of(j, b), {}
        for (n, side), bodies in new.items():
            ms = [rows_kept(V, *OWN[n][1][level]) for V in bodies]; m = trimesh.util.concatenate(ms) if len(ms) > 1 else ms[0]; v, f = np.asarray(m.vertices) * MM, np.asarray(m.faces, np.int64)
            if side == 'l':
                v, f = v * [-1, 1, 1], f[:, ::-1]
            P[pid(n, side)] = put[pid(n, side)] = {**P[pid(n, side)], 'POSITION': v, 'indices': f}; count.setdefault(pid(n, side), {})[level] = len(f)
        small = {k: d for k, d in put.items() if k[7:-2] in CLOSE}; large = {k: d for k, d in put.items() if k not in small}
        if large:
            MP.bake(BK, {k: d for k, d in P.items() if k[7:-2] not in CLOSE}, large, 'head_muscles', level)
        if small:
            bones = parts_of(*read_glb(os.path.join(ROOT, FILES['ossicles'].replace('_full', '_' + level)))); at = {s: np.array([(-1 if s == 'r' else 1) * 0.038, 1.580, -0.005]) for s in 'rl'}
            for s in 'rl':      # (about the middle of the ear: far from the origin the ray tracer's steps would show)
                near = {k: {'POSITION': (d['POSITION'].astype(np.float64) - at[s]) * FINE, 'indices': d['indices']} for k, d in {**bones, **small}.items() if k.endswith('_' + s)}
                MP.bake(BK, near, {k: d for k, d in near.items() if k in small}, 'nothing else', level)
                for k in small:
                    if k in near:
                        small[k].update({x: near[k][x] for x in ('NORMAL', '_SNORMAL', '_AUX', 'COLOR_0')})
        write_glb(path, j, b, put); P = parts_of(*read_glb(path)); every = np.concatenate([d['POSITION'] for d in P.values()])
        levels[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())), 'bytes': os.path.getsize(path),
                         'bbox': {'min': [round(float(x), 6) for x in every.min(0)], 'max': [round(float(x), 6) for x in every.max(0)]}}
        if level == 'full':
            box = {k: (P[k]['POSITION'].min(0), P[k]['POSITION'].max(0)) for k in put}
        print(' ', level, {k[7:]: len(d['indices']) for k, d in put.items()}, 'whole file', levels[level]['triangles'], 'triangles')
    mp = os.path.join(folder, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); by = {p['id']: p for p in man['parts']}
    for n, side in new:
        k = pid(n, side); _, _, (en, vi), source = OWN[n]
        if k not in by:
            by[k] = {'id': k, 'class': 'muscle', 'layer': 'muscle', 'side': side.upper(), 'en': en, 'vi': vi, 'color': '#C95C55', 'material': 'muscle'}; man['parts'].append(by[k])
        lo, hi = box[k]; by[k].update({**({'close': CLOSE[n]} if n in CLOSE else {}), 'source_object': source, 'triangles': {x: count[k][x] for x in ('low', 'medium', 'full')},
                                       'bbox': {'min': [round(float(x), 6) for x in lo], 'max': [round(float(x), 6) for x in hi]}, 'center': [round(float(x), 6) for x in (lo + hi) / 2]})
    for level, x in levels.items():
        man['levels'][level].update(x)
    if CREDIT not in man['licence'] and any(k[7:-2] in CLOSE for k in by):
        man['licence'] += CREDIT
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':')); f.write('\n' if raw.endswith('\n') else '')


if __name__ == '__main__':
    add(sys.argv[1:] or list(OWN))
