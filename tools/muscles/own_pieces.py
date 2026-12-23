"""Muscles the textbook teaches and no free model has, worked out on the app's own bones and muscles.

  psoas minor         the sides of T12 and L1 > the brim of the pelvis (pecten pubis, iliopubic eminence)
  articularis genus   the front of the lower third of the femur > the capsule of the knee joint, above the patella
  palmaris brevis     the inner margin of the palmar aponeurosis, the flexor retinaculum > the skin of the inner border of the hand

Nothing here is drawn by eye. Where an end lies stands in the app's own landmarks and bones; what lies between is found:
the middle of a muscle is a thread pulled tight between its ends over whatever lies in the way (way()), its under side
lies on what is under it, and only its width, its thickness and how much of it is tendon are given, from dissections:

  psoas minor         belly 45 to 71 mm long and 17 mm wide, tendon 130 to 170 mm long and 4.7 mm wide, on psoas major,
                      ending on the pecten pubis and the iliopubic eminence (Folia Morphologica 2024, 30 cadavers;
                      Farias et al. 2012; Elsevier, Complete Anatomy)
  articularis genus   seven bundles (four to ten) in layers, 59 mm long, 0.2 cm2 each, from the front and both sides of
                      the front of the lower third of the femur to the top and the sides of the capsule (Woodley et al.
                      2012, 18 thighs; Grob et al. 2018)
  palmaris brevis     seven or eight flat bundles side by side, parallel or a little spread towards the inner border of the
                      hand; 34 mm wide (29 to 40), fibres 24 mm long (20 to 28), below the line from the pisiform to the
                      scaphoid (Bramke and May 2020, 19 cadavers); at rest 20 mm long and 1.6 to 1.9 mm thick (Moore and Rice
                      2017, ultrasound, 24 hands). Its inner end lies on the fascia of the muscles of the little finger
                      (Bramke): the skin it is tied to is not in the app

What an added muscle lies against gives way to it, never the other way round for a bone: the back of vastus intermedius is
lifted by the thickness of articularis genus, whose bundles are its own deepest ones in life. Palmaris brevis bridges the
hollow beside the palmar aponeurosis, where the ulnar artery and nerve run under it.

Every level gets them; NORMAL, _SNORMAL, _AUX and COLOR_0 are baked as tools/muscles/bake.py does. Then, in this order:
  tools/soft_landmarks/build.py REGION --only PART[,PART]     the origin and insertion areas
  tools/tendons/apply.py REGION                               the pale tendons
A muscle that goes round a corner of the body when it contracts (`play` in OWN) also gets the shapes of its Play worked out here:
content/drape/NAME.json, which js/muscle_drape.js plays; tools/motions/known.py (SHAPES) tells the page about the file.

    /tmp/v/bin/python -I tools/muscles/own_pieces.py [muscle ...]
Needs numpy, scipy, trimesh, embreex. Idempotent: run again it writes the same muscles again."""
import json, os, sys
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles')); sys.path.insert(0, HERE)
from intersections import read_glb, parts_of, write_glb  # noqa: E402

MM = 0.001


class Body:
    """the app's own parts by name: 'psoas_major', 'vertebra_t12', 'hip_bone_r', 'lig.knee_capsule_r' ... (the detailed level)"""
    FILES = {'lower_limb_muscles': {'lower_limb': 'lower_limb_full.glb', 'vertebral_column': 'vertebral_column_full.glb', 'lower_limb_muscles': 'muscles_full.glb',
                                    'lower_limb_ligaments': 'ligaments_full.glb', 'vertebral_column_ligaments': 'ligaments_full.glb'},
             'upper_limb_muscles': {'upper_limb': 'upper_limb_full.glb', 'upper_limb_muscles': 'muscles_full.glb', 'upper_limb_nerves': 'nerves_full.glb'}}

    def __init__(self, region):
        self.d, self.m = {}, {}
        for r, f in self.FILES[region].items():
            self.d.update(parts_of(*read_glb(os.path.join(ROOT, 'models', r, f))))

    def __call__(self, name):
        pid = name if name in self.d else f'muscle.{name}_r'
        if pid not in self.m:
            self.m[pid] = trimesh.Trimesh(self.d[pid]['POSITION'].astype(np.float64), np.asarray(self.d[pid]['indices']).reshape(-1, 3), process=True)
        return self.m[pid]

    def all(self, names):
        return trimesh.util.concatenate([self(n) for n in names])


class Near:
    """how far a point is from a surface, below zero inside it, and the way out (from points strewn evenly on the surface)"""
    def __init__(self, mesh, n=90000):
        p, f = trimesh.sample.sample_surface(mesh, n, seed=3); self.p, self.n, self.kd = p, mesh.face_normals[f], cKDTree(p)

    def __call__(self, c):
        _, i = self.kd.query(c, k=8); q, m = self.p[i].mean(1), self.n[i].mean(1); m = m / np.linalg.norm(m, axis=1)[:, None]
        return ((c - q) * m).sum(1), m


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def curve(pairs, f):
    """a smooth run through (share of the length, value) pairs"""
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(*np.array(pairs, float).T)(f)


def way(points, over, clear, on=None, held=((0, 0), (1, 0)), n=90, rounds=2500):
    """a thread pulled tight from the first point to the last, over the surface `over`, `clear` mm above it; where `held` is
    1 it is also drawn down onto `on` (a fascia holds the tendon on the muscle under it)"""
    w = np.array(points, float) * MM; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]; f = np.linspace(0, 1, n)
    c = np.stack([np.interp(f * s[-1], s, w[:, k]) for k in range(3)], 1); up, h = curve(clear, f) * MM, curve(held, f)
    for _ in range(rounds):
        c[1:-1] += 0.45 * (0.5 * (c[:-2] + c[2:]) - c[1:-1])
        if on:
            d, m = on(c); c[1:-1] += (m * ((up - d) * (d > up) * h * 0.5)[:, None])[1:-1]
        d, m = over(c); c[1:-1] += (m * np.clip(up - d, 0, None)[:, None])[1:-1]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return CubicSpline(s / s[-1], c), s[-1]


def taut(mesh, a, b, up, clear, n=90):
    """the shortest way from a to b (mm) over the mesh, in the plane that holds both and looks along `up`: the outer hull of
    the mesh's cut, `clear` mm above it (for a short way across a hollow, where way() would be drawn into the clefts)"""
    a, b = np.array(a, float) * MM, np.array(b, float) * MM; L = np.linalg.norm(b - a); t = (b - a) / L; side = unit(np.cross(t, up)); v = np.cross(side, t)
    g = trimesh.intersections.mesh_plane(mesh, side, a).reshape(-1, 3) - a; q = np.stack([g @ t, g @ v], 1); q = q[(q[:, 0] > 0) & (q[:, 0] < L) & (q[:, 1] > 0)]
    hull, turns_up = [], lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) >= (q[1] - p[1]) * (r[0] - p[0])  # noqa: E731
    for x in [np.zeros(2), *q[np.argsort(q[:, 0])], np.array([L, 0.0])]:
        while len(hull) > 1 and turns_up(*hull[-2:], x):
            hull.pop()
        hull.append(x)
    h = np.array(hull); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; f = np.linspace(0, 1, n)
    c = np.stack([np.interp(f * s[-1], s, h[:, k]) for k in range(2)], 1); d = np.gradient(gaussian_filter1d(c, 3, axis=0, mode='nearest'), axis=0); d = unit(np.stack([-d[:, 1], d[:, 0]], 1))
    c = gaussian_filter1d(c + d * (curve(clear, f) * MM)[:, None], n / 30, axis=0, mode='nearest'); w = a + c[:, :1] * t + c[:, 1:] * v; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]
    return CubicSpline(s / s[-1], w), s[-1]


def strap(line, facing, under, left, right, thick, end=None, grooves=0, lift=0.15, n=72, k=12, reach=14, flat=2.4):
    """a flat muscle along `line` (a curve over 0..1): its under side lies on the mesh `under`, `lift` mm above it, or runs
    straight where there is a hollow; `facing`: points -> the way its upper side looks. left, right, thick: (share, mm).
    end: (share it is shaped over, the way it looks there, two or more points mm of the line on the bone it ends on);
    flat: how flat its upper side is across (2.4: a round belly; 5: a ribbon with round edges)."""
    f = np.linspace(0, 1, n); C, T = line(f), unit(line(f, 1)); N = facing(C)
    if end:
        w = np.clip((f - (1 - end[0])) / (0.6 * end[0]), 0, 1)[:, None]; N = N * (1 - w) + unit(np.array(end[1], float)) * w
    N = unit(gaussian_filter1d(N, 3, axis=0, mode='nearest')); N = unit(N - T * (N * T).sum(1)[:, None]); B = np.cross(T, N)
    u = -np.cos(np.linspace(0, np.pi, k + 1)); L, R, H = (curve(x, f) * MM for x in (left, right, thick))
    o = np.where(u[None] < 0, u[None] * L[:, None], u[None] * R[:, None]); Q = C[:, None] + B[:, None] * o[..., None]
    at, ray, _ = under.ray.intersects_location((Q + N[:, None] * reach * MM).reshape(-1, 3), np.repeat(-N, k + 1, 0), multiple_hits=False)
    h = np.full(n * (k + 1), -1.0); h[ray] = ((at - Q.reshape(-1, 3)[ray]) * np.repeat(N, k + 1, 0)[ray]).sum(1); h = h.reshape(n, k + 1) + lift * MM
    base = np.where(h > -0.02, h, -0.02); low = np.maximum(base, -0.5 * H[:, None])      # (the middle of the muscle is the thread)
    for _ in range(600):       # pulled tight along its fibres, never through what lies under it
        low[1:-1] = np.maximum(base[1:-1], 0.5 * (low[:-2] + low[2:]))
        low[:, 1:-1] = np.maximum(base[:, 1:-1], 0.8 * low[:, 1:-1] + 0.1 * (low[:, :-2] + low[:, 2:]))
    low = np.maximum(gaussian_filter(low, (1.2, 0.8), mode='nearest'), base)
    full = np.clip(1 - np.abs(u) ** flat, 0, 1) ** 0.55
    if grooves:
        belly = np.clip((H / H.max() - 0.45) / 0.35, 0, 1)[:, None]; full = full[None] * (1 - 0.13 * belly * (0.5 - 0.5 * np.cos(np.pi * grooves * (u[None] + 1))))
    top = low + np.maximum(H[:, None] * full, 0.22 * MM)
    V = [Q + N[:, None] * x[..., None] for x in (low, top)]
    if end:        # its last stretch runs out onto that line, every fibre to its own place on it
        e = np.array(end[2], float) * MM; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; at = (u + 1) / 2 * s[-1]
        D = min((np.stack([np.interp(x, s, e[:, a]) for a in range(3)], 1) - V[0][-1] for x in (at, s[-1] - at)), key=lambda d: np.linalg.norm(d, axis=1).sum())
        w = np.clip((f - (1 - end[0])) / end[0], 0, 1); w = (w * w * (3 - 2 * w))[:, None, None]
        V = [x + D[None] * w for x in V]
        near = Near(under)
        for _ in range(12):      # (where that bends it into what lies beside it, it is moved out again; the end itself stays)
            d, m = near(V[0].reshape(-1, 3)); out = (m * np.clip(lift * MM - d, 0, None)[:, None]).reshape(V[0].shape)
            out = gaussian_filter(out, (1.5, 1.0, 0), mode='nearest') * np.clip((1 - f) / 0.02, 0, 1)[:, None, None]; V = [x + out for x in V]
    return V


def closed(V, rows=None, cols=None):
    """the mesh of a strap: under side, upper side, both edges and both ends; rows, cols: which of its lines to keep"""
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


def psoas_minor(B):
    """from the sides of T12, L1 and the disc between them, down on the front and then the inner side of psoas major, to the
    brim of the pelvis"""
    spine = ['vertebra_t12', 'vertebra_l1', 'vertebra_l2', 'vertebra_l3', 'lig.intervertebral_disc_t12_l1', 'lig.intervertebral_disc_l1_l2', 'lig.intervertebral_disc_l2_l3']
    under = B.all(['psoas_major', 'hip_bone_r'] + spine); near, psoas = Near(under), Near(B('psoas_major'), 60000)
    line, length = way([[-14.5, 1144, 0.5], [-24, 1105, 4], [-33, 1030, 16], [-45, 950, 20], [-52, 900, 20], [-52.6, 879.4, 18.2]], near,
                       [[0, 1.0], [0.12, 2.4], [0.24, 2.2], [0.33, 0.9], [1, 0.7]], on=psoas, held=[[0, 0], [0.2, 0], [0.36, 1], [0.92, 1], [1, 0]])
    half = [[0, 1.5], [0.05, 4.0], [0.12, 8.0], [0.18, 7.4], [0.24, 4.2], [0.285, 2.5], [0.88, 2.3], [0.94, 3.6], [1, 6.0]]
    V = strap(line, lambda c: near(c)[1], under, half, half, [[0, 0.9], [0.05, 2.6], [0.12, 4.6], [0.18, 4.2], [0.25, 2.3], [0.31, 1.3], [0.92, 1.2], [1, 0.7]],
              end=(0.12, (0.9, 0.35, 0.25), ((-55.4, 884.1, 13.7), (-53.5, 880.1, 17.6), (-49.0, 874.2, 22.6))), grooves=3)
    return [V], length


# the bundles of articularis genus, deepest first: where each arises on the front of the femur (x, y mm), where it ends on the
# capsule (x, and how far below the capsule's upper border there, mm), half its width there and there (mm), its thickness
# (mm), the bundles it lies on (their thickness, mm)
BUNDLES = [((-97.0, 552), (-88.6, 2.3), 3.7, 2.7, 2.0, 0), ((-89.8, 554), (-83.3, 1.6), 3.7, 2.6, 2.0, 0), ((-82.6, 552), (-78.0, 2.4), 3.6, 2.7, 2.0, 0),
           ((-101.6, 541), (-93.0, 4.1), 3.0, 2.4, 1.9, 0), ((-76.2, 542), (-73.4, 4.7), 3.2, 2.4, 1.9, 0),
           ((-93.6, 566), (-86.6, 4.6), 4.1, 3.0, 2.2, 2.3), ((-85.6, 566), (-80.4, 5.1), 4.1, 3.0, 2.2, 2.3)]


def articularis_genus(B):
    """seven flat bundles in two layers from the front of the lower third of the femur to the top of the knee joint's capsule"""
    femur, capsule, out, longest = B('femur_r'), B('lig.knee_capsule_r'), [], 0

    def looked(mesh, x, y):     # the points of the mesh one meets looking at it from the front (mm; none: no height)
        o = np.stack([np.asarray(x, float) * MM, np.asarray(y, float) * MM, np.full(len(y), 0.2)], 1); z = np.full(len(y), np.nan)
        at, ray, _ = mesh.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False); z[ray] = at[:, 2]
        return np.stack([o[:, 0], o[:, 1], z], 1) / MM

    def front(mesh, x, y):
        return looked(mesh, [x], [y])[0]

    def border(x):              # the capsule's upper border in front of the femur
        y = np.arange(510, 470, -0.1); return y[np.argmax(looked(capsule, np.full(len(y), x), y)[:, 2] > -40)]

    def filled():               # the capsule is a thin sheet: its front with 4 mm behind it, so that it has one outer face
        x, y = np.meshgrid(np.arange(-114, -52, 0.5), np.arange(440, 500, 0.5)); q = looked(capsule, x.ravel(), y.ravel()); i = np.arange(len(q)).reshape(x.shape)
        c = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); c = c[(q[c][..., 2] > -40).all(1)]; F = np.vstack([c[:, [0, 1, 2]], c[:, [0, 2, 3]]])
        E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); k = np.sort(E, 1); k = k[:, 0] * len(q) + k[:, 1]; u, at, count = np.unique(k, return_index=True, return_counts=True); a, b = E[at[count == 1]].T; n = len(q)
        F = np.vstack([F, F[:, ::-1] + n, np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)]); return trimesh.Trimesh(np.nan_to_num(np.vstack([q, q - [0, 0, 4]])) * MM, F, process=True)

    under = trimesh.util.concatenate([femur, filled()]); near = Near(under, 60000)
    for (x0, y0), (x1, below), w0, w1, t, over in BUNDLES:
        y1 = border(x1) - below; a, b = front(femur, x0, y0), front(capsule, x1, y1); a[2] += 0.1
        line, length = way([a, a * 0.5 + b * 0.5 + [0, 0, 1.0 + over], b + [0, 0, 0.5]], near,
                           [[0, 0.4], [0.12, 1.1], [0.26, 1.1 + over], [0.86, 1.1 + over], [1, 0.5]], n=60, rounds=1500)
        end = [front(capsule, x, min(y1 - 0.6 * abs(o) * (1 if abs(x1 + 82) < 6 else 2), border(x) - 0.6)) + [0, 0, 0.05] for o in (-1, -0.5, 0, 0.5, 1) for x in [x1 + o * w1]]
        half = [[0, w0 * 0.55], [0.08, w0 * 0.9], [0.3, w0], [0.7, (w0 + w1) / 2], [1, w1]]
        V = strap(line, lambda c: near(c)[1], under, half, half, [[0, 0.5], [0.08, 1.5], [0.25, t], [0.75, t * 0.95], [0.93, 1.3], [1, 0.5]],
                  end=(0.18, (0, 0.2, 1), end), n=30, k=8, reach=10)
        out.append(V); longest = max(longest, length); under = trimesh.util.concatenate([under, closed(V)])
    return out, longest


# the bundles of palmaris brevis from above down: where each starts on the front of the sheet (height, how far inside the
# margin, mm) and where it ends on the border of the hand (height, how far round it, degrees)
FIBRES = [((842.0, 1.4), (843.4, 60)), ((837.8, 2.2), (838.1, 66)), ((833.5, 1.4), (832.6, 63)), ((829.3, 2.4), (827.0, 67)), ((825.0, 1.6), (821.4, 63)), ((820.8, 2.3), (815.7, 66)), ((816.6, 1.4), (810.2, 62))]


def palmaris_brevis(B):
    """seven flat bundles side by side, from the inner margin of the palmar aponeurosis (the uppermost from the flexor
    retinaculum) over the muscles of the little finger to the inner border of the hand"""
    sheet, little = B.all(['palmar_aponeurosis', 'flexor_retinaculum_hand']), B.all(['abductor_digiti_minimi_hand', 'flexor_digiti_minimi_brevis_hand', 'opponens_digiti_minimi', 'pisiform_r', 'flexor_carpi_ulnaris'])
    rests = trimesh.util.concatenate([sheet, little]); under, out, longest = trimesh.util.concatenate([rests, B('nerve.ulnar_r')]), [], 0; x = np.arange(-267.2, -241.2, 0.2)
    outward = lambda deg: unit(np.array([np.sin(np.radians(deg)), 0.22 * np.cos(np.radians(deg)), np.cos(np.radians(deg))]))   # noqa: E731

    def margin(y, inside):      # a point on the front of the sheet, `inside` mm from its inner margin (mm)
        o = np.stack([x * MM, np.full(len(x), y * MM), np.full(len(x), 0.2)], 1); at, _, _ = sheet.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False)
        at = at[at[:, 2] > 34 * MM]; return at[np.argmin(np.abs(at[:, 0] - at[:, 0].max() + inside * MM))] / MM

    def border(ys, deg):        # points on the inner border of the hand, where it looks `deg` degrees inwards (mm); an even line
        d = outward(deg); g = np.arange(798.5, 854.5, 0.5); far = [q[np.argmax(q @ (d * [1, 0, 1]))] for y in g for q in [trimesh.intersections.mesh_plane(little, [0, 1, 0], [0, y * MM, 0]).reshape(-1, 3)]]
        far = gaussian_filter1d(np.array(far), 5, axis=0, mode='nearest'); o = np.stack([np.interp(ys, g, far[:, k]) for k in range(3)], 1) + d * 8 * MM
        at, ray, _ = little.ray.intersects_location(o, np.tile(-d, (len(o), 1)), multiple_hits=False); return at[np.argsort(ray)] / MM

    for (y0, inside), (y1, deg) in FIBRES:
        w0, w1 = 2.0, 2.6; a, b = margin(y0, inside) + [0, 0, 0.2], border([y1], deg)[0] + outward(deg) * 0.2
        line, length = taut(rests, a, b, outward(30), [[0, 0.05], [0.14, 0.75], [0.25, 0.95], [0.75, 0.95], [0.92, 0.5], [1, 0.05]])
        half = [[0, w0 * 0.45], [0.08, w0 * 0.85], [0.2, w0 * 1.02], [0.5, (w0 + w1) / 2], [0.85, w1], [0.94, w1 * 0.85], [1, w1 * 0.55]]
        end = border(y1 + np.array([-1, -0.5, 0, 0.5, 1]) * w1 * 0.55, deg) + outward(deg) * 0.08
        V = strap(line, lambda c: np.tile(outward(35), (len(c), 1)), under, half, half, [[0, 0.35], [0.1, 1.0], [0.28, 1.7], [0.7, 1.7], [0.9, 0.9], [1, 0.35]], end=(0.12, outward(deg), end), grooves=2, n=44, k=12, reach=10, flat=5)
        out.append(V); longest = max(longest, length)
    return out, longest


def drawn(V, share, thicker, still, w0=2.0, w1=2.6):
    """a bundle of palmaris brevis contracted: `share` shorter and its belly `thicker` times as thick. Its under side is drawn along
    its own bed towards where it starts, so it goes round the hand's border as it lies; the first `still` mm, its tendon, stay"""
    lo, hi = V; n, mid = len(lo), lo.shape[1] // 2; size = lambda x: np.linalg.norm(x, axis=-1)
    s = np.r_[0, np.cumsum(size(np.diff(lo[:, mid], axis=0)))]; L, a = s[-1], still * MM; wide = lambda x: w0 + (w1 - w0) * x / L
    y = np.c_[np.zeros(n), np.cumsum(size(np.diff(lo, axis=1)), axis=1)]; y = y - y[:, mid:mid + 1]      # (how far to the side of its middle)
    to = np.where(s < a, s, a + (s - a) * (1 - share * L / (L - a))); i = np.clip(np.searchsorted(s, to, 'right') - 1, 0, n - 2); w = ((to - s[i]) / (s[i + 1] - s[i]))[:, None]

    def bed(q, t):      # the under side `q` lines from the start, t to the side of the middle; past its edge straight on
        p = np.stack([np.interp(t, y[q], lo[q, :, c]) for c in range(3)], 1)
        for e, f in ((0, 1), (-1, -2)):
            p = p + np.clip((t - y[q, e]) * np.sign(y[q, e]), 0, None)[:, None] * unit(lo[q, e] - lo[q, f])
        return p

    side = [y[r] * wide(to[r]) / wide(s[r]) for r in range(n)]; under = np.stack([bed(i[r], side[r]) * (1 - w[r]) + bed(i[r] + 1, side[r]) * w[r] for r in range(n)])
    up = unit(hi[:, mid] - lo[:, mid]); up = unit(up[i] * (1 - w) + up[i + 1] * w); step = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    more = 1 + (thicker - 1) * step((s - a) / (5 * MM)) * step((L - s) / (4 * MM))
    return [under, under + up[:, None] * (size(hi - lo) * more[:, None])[..., None]]


def play_file(name, bodies, how, steps=4, frames=8):
    """the muscle's own shapes while it contracts, in the file js/muscle_drape.js reads (tools/motions/drape.py says how): `frames` small
    frames along each body, whose blend gives the shapes that drawn() works out"""
    sys.path.insert(0, os.path.join(HERE, '..', 'motions'))
    import drape as D
    flat = lambda B: np.concatenate([x.reshape(-1, 3) for V in B for x in V])   # noqa: E731
    rest = flat(bodies); shapes = [flat([drawn(V, how['share'] * t, 1 + (how['thicker'] - 1) * t, how['still']) for V in bodies]) for t in np.arange(1, steps + 1) / steps]
    at = [(lo[r, lo.shape[1] // 2] + hi[r, lo.shape[1] // 2]) / 2 for lo, hi in bodies for r in np.round(np.linspace(0, len(lo) - 1, frames)).astype(int)]
    P = np.round(np.array(at) * D.Q_POS) / D.Q_POS; k = len(P); I, W = D.blend(rest, P); r = np.repeat(np.arange(len(rest)), D.NEAR); c = I.ravel(); w = W.ravel()
    M = np.zeros((len(rest), 4 * k)); np.add.at(M, (r, 4 * c + 3), w)
    for a in range(3):
        np.add.at(M, (r, 4 * c + a), w * (rest[r] - P[c])[:, a])
    near = cKDTree(P).query(P, k=5)[1]; even = np.zeros((12 * k, 4 * k)); j = np.arange(12 * k); one = np.repeat(np.arange(k), 12); x = np.tile(np.arange(3), 4 * k)
    even[j, 4 * one + x] = 2e-4; even[j, 4 * np.repeat(near[:, 1:].ravel(), 3) + x] = -2e-4     # (neighbouring frames agree where nothing tells them apart)
    out = [np.c_[np.tile(np.eye(3).ravel(), (k, 1)), P]]      # (the Play starts at rest)
    for X in shapes:
        z = np.linalg.lstsq(np.vstack([M, even]), np.vstack([X, np.zeros((len(even), 3))]), rcond=None)[0].reshape(k, 4, 3); out.append(np.c_[z[:, :3].transpose(0, 2, 1).reshape(k, 9), z[:, 3]])
    f = np.stack([np.c_[np.round(o[:, :9] * D.Q_MAT), np.round(o[:, 9:] * D.Q_POS)] for o in out]).astype(np.int16); p = np.round(P * D.Q_POS).astype(np.int16)
    off = np.linalg.norm(D.played(rest, p.astype(float), f)[-1] - shapes[-1], axis=1) / MM; pid = f'muscle.{name}_r'; path = os.path.join(ROOT, 'content', 'drape', name + '.json')
    with open(path, 'w') as h:
        json.dump({'play': pid, 'steps': [1, steps], 'back': False, 'parts': {pid: {'n': k, 'p': D.b64(p), 'f': D.b64(f)}}}, h, separators=(',', ':'))
    size = lambda B: sum(closed(V).volume for V in B) * 1e9   # noqa: E731
    print(f'  its Play: {k} frames, {os.path.getsize(path) / 1024:.0f} KB, off by {off.mean():.2f} mm on average, at most {off.max():.1f}; from {size(bodies):.0f} to {size([drawn(V, how["share"], how["thicker"], how["still"]) for V in bodies]):.0f} mm3')


def inside(mesh, q):
    """which of the points lie in the mesh: by the solid angle it fills around them, so open edges and loose pieces do no harm"""
    T = mesh.triangles; out = np.zeros(len(q), bool)
    for i in range(0, len(q), 256):
        a, b, c = (T[None, :, k] - q[i:i + 256, None] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        up = (a * np.cross(b, c)).sum(2); down = la * lb * lc + (a * b).sum(2) * lc + (b * c).sum(2) * la + (c * a).sum(2) * lb
        out[i:i + 256] = np.arctan2(up, down).sum(1) > np.pi      # (half of the full 4 pi, each triangle counted at half its angle)
    return out


class Lift:
    """how the muscle in front (mesh `old`) gives way to the new one (mesh `new`): its back goes forward until it lies `gap`
    mm off, and runs out softly around that place. Found on the detailed level; every other level and line goes with it."""
    def __init__(self, new, old, gap=0.2, step=0.5, soft=5.0, rounds=14):
        lo, hi = new.bounds / MM; xs, ys = np.arange(lo[0] - 14, hi[0] + 14, step), np.arange(lo[1] - 14, hi[1] + 14, step); X, Y = np.meshgrid(xs, ys)
        o = np.stack([X.ravel() * MM, Y.ravel() * MM, np.full(X.size, 0.2)], 1); d = np.tile([0, 0, -1.0], (len(o), 1)); need = np.zeros(X.size)
        at, ray, _ = new.ray.intersects_location(o, d, multiple_hits=False); top = np.full(X.size, np.nan); top[ray] = at[:, 2] / MM
        at, ray, _ = old.ray.intersects_location(o, d, multiple_hits=True); back = np.full(X.size, np.inf); np.minimum.at(back, ray, at[:, 2] / MM)
        ok = np.isfinite(top) & np.isfinite(back); need[ok] = (top + gap - back)[ok].clip(0); need = need.reshape(X.shape)
        need = gaussian_filter(np.maximum(maximum_filter(need, int(soft / step)), need), soft / 2.5 / step)
        v, n = np.asarray(old.vertices), old.vertex_normals; c = [(v[:, 1] / MM - ys[0]) / step, (v[:, 0] / MM - xs[0]) / step]
        go = np.zeros_like(v); go[:, 2] = map_coordinates(need, c, order=1, mode='constant') * MM * np.clip(0.55 - 0.9 * n[:, 2], 0, 1)
        pts, _ = trimesh.sample.sample_surface(new, 30000, seed=5); kd = cKDTree(v)
        out = np.zeros_like(v)
        for i, j in enumerate(kd.query_ball_point(v, 5 * MM)):       # which way is out, evened over 5 mm (a loose corner has no normal of its own: it stays)
            c = (n[j] * (np.exp(-((v[j] - v[i]) ** 2).sum(1) / (2 * (2 * MM) ** 2)) * (n[j] @ n[i] > 0.2))[:, None]).sum(0); out[i] = c / max(np.linalg.norm(c), 1e-9)
        for _ in range(rounds):       # whatever still reaches into it is given its room: a soft dent each time, as wide as it is deep, however fine the mesh is
            m = trimesh.Trimesh(v + go, old.faces, process=False); q, dist, tri = trimesh.proximity.closest_point(m, pts); fn = m.face_normals[tri]
            deep = gap * MM - ((pts - q) * fn).sum(1); hit = (deep > 0.02 * MM) & (dist < 0.012)
            far = np.where(hit & (dist > gap * MM))[0]; hit[far] = inside(m, pts[far])     # (beside a sharp edge the nearest triangle alone tells nothing)
            if not hit.any():
                break
            push = np.zeros(len(v)); np.maximum.at(push, m.faces[tri[hit]].ravel(), np.repeat(deep[hit], 3)); wide = np.zeros(len(v))
            for i in np.where(push > 0)[0]:
                r = 4 * MM + 1.5 * push[i]; j = np.array(kd.query_ball_point(v[i], r)); j = j[out[j] @ out[i] > 0]
                wide[j] = np.maximum(wide[j], push[i] * np.cos(np.pi / 2 * np.linalg.norm(v[j] - v[i], axis=1) / r) ** 2)
            go -= out * wide[:, None] * 0.8
        self.kd, self.go, self.moved = cKDTree(v), go, trimesh.Trimesh(v + go, old.faces, process=False)

    def __call__(self, v):
        """v (metres), points on that muscle, where they lie now"""
        d, i = self.kd.query(v, k=4); w = 1 / np.maximum(d, 1e-6) ** 2; return v + (self.go[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)


def add_part(j, like, pid):
    """a new part in the file's structure, with accessors of its own (tools/trunk_muscles/intersections.py write_glb fills them)"""
    if any((n.get('extras') or {}).get('part_id') == pid for n in j['nodes']):
        return
    node = next(n for n in j['nodes'] if (n.get('extras') or {}).get('part_id') == like); pr = json.loads(json.dumps(j['meshes'][node['mesh']]['primitives'][0]))
    for holder, k in [(pr['attributes'], k) for k in pr['attributes']] + [(pr, 'indices')]:
        j['accessors'].append(json.loads(json.dumps(j['accessors'][holder[k]]))); holder[k] = len(j['accessors']) - 1
    j['meshes'].append({'name': pid, 'primitives': [pr]}); j['nodes'].append({'name': pid, 'extras': {'part_id': pid}, 'mesh': len(j['meshes']) - 1})
    j['scenes'][0]['nodes'].append(len(j['nodes']) - 1)


# the layer a muscle is in, the part whose place in the file it copies, the muscles that give way to it, the lines of its
# straps each level keeps (along them, across them), its entry in the manifest; `play`: how it contracts, when its Play needs a shape
# of its own (drawn): by ultrasound palmaris brevis goes from 20 to 13 or 14 mm (28 and 32 % less in two postures) and from 1.6 to 1.9
# up to 3.0 to 3.1 mm of thickness (Moore and Rice 2017); that keeps its volume, as a muscle does
LEG, ARM = 'lower_limb_muscles', 'upper_limb_muscles'
OWN = {
    'psoas_minor': dict(region=LEG, shape=psoas_minor, like='psoas_major', way=(), keep={'full': (1, 1), 'medium': (2, 2), 'low': (5, 4)}, color='#C95C55',
                        names=('Psoas minor', 'Cơ thắt lưng bé'), source='worked out on the app\'s bones and psoas major (tools/muscles/own_pieces.py)'),
    'articularis_genus': dict(region=LEG, shape=articularis_genus, like='psoas_major', way=('vastus_intermedius', 'vastus_medialis'), keep={'full': (1, 1), 'medium': (3, 2), 'low': (6, 4)},
                              color='#D0644E', names=('Articularis genus', 'Cơ khớp gối'), source='worked out on the app\'s femur and knee capsule (tools/muscles/own_pieces.py)'),
    'palmaris_brevis': dict(region=ARM, shape=palmaris_brevis, like='abductor_digiti_minimi_hand', way=(), keep={'full': (1, 1), 'medium': (3, 2), 'low': (6, 4)}, color='#C95C55',
                            names=('Palmaris brevis', 'Cơ gan tay ngắn'), play=dict(share=0.30, thicker=1.75, still=3.5), source='worked out on the app\'s palmar aponeurosis and hypothenar muscles (tools/muscles/own_pieces.py)'),
}


def thinned(V, along, across):
    rows, cols = (sorted(set(range(0, m, s)) | {m - 1}) for m, s in ((V[0].shape[0], along), (V[0].shape[1], across)))
    return closed(V, rows, cols)


def add(region, want):
    from missing_pieces import bake
    from intersections import bake_module, crease_lib
    B, BK = Body(region), bake_module(); new, lifts = {}, {}
    for n in want:
        new[n], length = OWN[n]['shape'](B); m = [closed(V) for V in new[n]]
        print(f'{n}: {len(m)} bodies, {length * 1000:.0f} mm long, {sum(x.volume for x in m) * 1e9:.0f} mm3')
        for k in OWN[n]['way']:
            lifts[k] = Lift(trimesh.util.concatenate(m), B(k)); print(f'  the back of {k} goes forward by up to {np.linalg.norm(lifts[k].go, axis=1).max() * 1000:.1f} mm')
        if 'play' in OWN[n]:
            play_file(n, new[n], OWN[n]['play'])
    folder = os.path.join(ROOT, 'models', region); levels, count, box = {}, {f'muscle.{n}_r': {} for n in new}, {}
    for level in ('full', 'medium', 'low'):
        path = os.path.join(folder, f'muscles_{level}.glb'); j, b = read_glb(path)
        for n in new:
            add_part(j, f'muscle.{OWN[n]["like"]}_r', f'muscle.{n}_r')
        P, put = parts_of(j, b), {}
        for n in new:
            ms = [thinned(V, *OWN[n]['keep'][level]) for V in new[n]]; vs, fs, k = [], [], 0
            for m in ms:
                vs.append(np.asarray(m.vertices, np.float64)); fs.append(np.asarray(m.faces, np.int64) + k); k += len(m.vertices)
            pid = f'muscle.{n}_r'; P[pid] = put[pid] = {**P[pid], 'POSITION': np.concatenate(vs), 'indices': np.concatenate(fs)}; count[pid][level] = len(put[pid]['indices'])
        was = {n: {k: P[f'muscle.{n}_r'][k].copy() for k in ('POSITION', 'NORMAL', '_SNORMAL', 'COLOR_0')} for n in lifts}
        for n, lift in lifts.items():
            pid = f'muscle.{n}_r'; P[pid] = put[pid] = {**P[pid], 'POSITION': lift(P[pid]['POSITION'].astype(np.float64))}
        bake(BK, P, put, region, level)
        for n, old in was.items():      # its points only moved: each keeps its tendon mark (tools/sheets sets that of the cut heads of the
            d = put[f'muscle.{n}_r']; v0, v = (x['POSITION'].astype(np.float64) for x in (old, d)); d['COLOR_0'][:, 3] = old['COLOR_0'][:, 3]     # quadriceps),
            n0, n1 = (BK['vertex_normals'](x, d['indices']) for x in (v0, v))   # and its normals, turned as its surface turned
            for k, x, y in (('NORMAL', n0[0], n1[0]), ('_SNORMAL', BK['shape_normals'](v0, *n0), BK['shape_normals'](v, *n1))):
                d[k] = np.where((np.linalg.norm(y - x, axis=1) > 1e-6)[:, None], unit(old[k] + y - x), old[k])
        write_glb(path, j, b, put); P = parts_of(*read_glb(path))
        levels[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())), 'bytes': os.path.getsize(path)}
        if level == 'full':
            box = {pid: (P[pid]['POSITION'].min(0), P[pid]['POSITION'].max(0)) for pid in put}
        print(' ', level, {pid: len(put[pid]['indices']) for pid in put}, 'whole file', levels[level]['triangles'], 'triangles')
    mp = os.path.join(folder, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); by = {p['id']: p for p in man['parts']}
    for n in new:
        pid = f'muscle.{n}_r'
        if pid not in by:
            by[pid] = {'id': pid, 'class': 'muscle', 'layer': 'muscle', 'side': 'R', 'en': OWN[n]['names'][0], 'vi': OWN[n]['names'][1], 'color': OWN[n]['color'], 'material': 'muscle'}; man['parts'].append(by[pid])
        by[pid].update({'source_object': OWN[n]['source'], 'triangles': {k: count[pid][k] for k in ('low', 'medium', 'full')}})
    for pid, (lo, hi) in box.items():
        by[pid]['bbox'] = {'min': [round(float(x), 6) for x in lo], 'max': [round(float(x), 6) for x in hi]}; by[pid]['center'] = [round(float(x), 6) for x in (lo + hi) / 2]
    for level, x in levels.items():
        man['levels'][level].update(x)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))
    # the drawn lines: the new muscles' own creases; on a muscle whose back moved, its lines go with it
    lp = os.path.join(folder, 'baked_lines.json'); D = json.load(open(lp, encoding='utf-8')); lib = crease_lib(); lines = {p['id']: p for p in D['parts']}
    for n in new:
        pid = f'muscle.{n}_r'
        if pid not in lines:
            lines[pid] = {'id': pid, 'edges': []}; D['parts'].append(lines[pid])
        lines[pid]['edges'] = [e for V in new[n] for m in [thinned(V, *OWN[n]['keep']['medium'])] for e in lib['creases'](np.asarray(m.vertices), np.asarray(m.faces), *lib['DEG']['bone'], lib['MIN_RUN'])]
    for n, lift in lifts.items():
        E = np.array(lines[f'muscle.{n}_r']['edges'])
        if len(E):
            E[:, 0:3], E[:, 3:6] = lift(E[:, 0:3]), lift(E[:, 3:6]); lines[f'muscle.{n}_r']['edges'] = [[round(float(x), 5) for x in e] for e in E]
    with open(lp, 'w') as f:
        json.dump(D, f, separators=(',', ':'))


def main():
    want = sys.argv[1:] or list(OWN)
    for region in (LEG, ARM):
        if any(OWN[n]['region'] == region for n in want):
            add(region, [n for n in want if OWN[n]['region'] == region])


if __name__ == '__main__':
    main()
