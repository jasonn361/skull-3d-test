"""The bodies three muscles lack in Z-Anatomy, added from BodyParts3D (the body Z-Anatomy itself is built on).

  lumbricals of the foot      Z-Anatomy draws the first of four      added: the 2nd to the 4th
  palmar interossei           only the little finger's               added: the index and the ring finger's, and the thumb's
  intertransversarii          only the lumbar ones                   added: the cervical ones, front and back, C1 to T1

Source: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0 (the database's own page, 27 Feb 2025). The files:
  git clone --filter=blob:none --no-checkout --depth 1 https://github.com/Kevin-Mattheus-Moerman/BodyParts3D.git BP
  cd BP && git checkout HEAD -- $(for f in FMA37717 FMA37719 FMA37485 FMA37483 FMA42402 FMA71442 FMA71443 FMA12519 \\
      FMA12520 FMA12521 FMA12522 FMA12523 FMA12524 FMA12525; do echo assets/BodyParts3D_data/stl/$f.stl; done)

Where a body goes: BodyParts3D millimetres to app metres is one fixed scale and shift (to_app); the last millimetre or two
comes from a body both models have, laid on the app's own by closest points (a turn and a shift, no scaling): the first
lumbrical for the foot, the little finger's interosseous for the hand, and for each neck muscle the vertebrae it joins.
The body both have is taken from BodyParts3D too, so that a muscle has one level of detail (it lies on the old one, the
mean gap stands at FITS). The left neck muscles are the source's own left ones, laid on the same vertebrae.

The thumb's palmar interosseous stands in no free model (the textbook teaches four: metacarpals I, II, IV and V). It is
worked out on the app's own bones (thumb_slip): from the ulnar side of the base of metacarpal I to the ulnar side of the
base of the thumb's proximal phalanx, in the gap between the first dorsal interosseous and adductor pollicis, touching
neither (Kenhub, Radiopaedia; Study of the first palmar interosseous muscle: 37 of 46 hands, from metacarpal I, its end
with the adductor's). Its outline is the index finger's own muscle; it is a little thinner, a slip.

The neck has seven pairs of intertransversarii, the last between C7 and T1 (Gray; Kenhub; Elsevier, Complete Anatomy); the scan
has six. The seventh (seventh_pair) is the pair above it, laid along a way of its own between the app's own C7 and T1: the back
one from the lower border of C7's transverse process to the front of T1's, the front one from C7's anterior tubercle, in front
of the anterior ramus of C8 and above the neck of the first rib, to the root of T1's.

Every level (full, medium, low) gets the new bodies; NORMAL, _SNORMAL, _AUX and COLOR_0 are baked as
tools/muscles/bake.py does, and the drawn lines of these parts are written. Then, in this order:
  tools/soft_landmarks/build.py REGION --only PART[,PART]     the origin and insertion areas on every body
  tools/tendons/apply.py REGION                               the pale tendons

    /tmp/v/bin/python -I tools/muscles/missing_pieces.py BP/assets/BodyParts3D_data/stl [region ...]
Needs numpy, scipy, trimesh, embreex, fast-simplification. Idempotent: run again it writes the same bodies again."""
import json, os, sys
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import ConvexHull, cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles'))
import intersections as IX  # noqa: E402
from intersections import read_glb, parts_of, write_glb  # noqa: E402

LEVELS = ('full', 'medium', 'low')
VERTEBRAE = {'atlas': 'FMA12519', 'axis': 'FMA12520', 'vertebra_c3': 'FMA12521', 'vertebra_c4': 'FMA12522',
             'vertebra_c5': 'FMA12523', 'vertebra_c6': 'FMA12524', 'vertebra_c7': 'FMA12525'}
PLAN = {   # region: {part: (files, how the source is laid on the app's body)}
    'lower_limb_muscles': {'muscle.lumbricals_r': (['FMA37717', 'FMA37719', 'FMA37485', 'FMA37483'], 'own body')},
    'upper_limb_muscles': {'muscle.palmar_interossei_r': (['FMA42402'], 'own body and the thumb')},
    'back_muscles': {'muscle.intertransversarii_r': (['FMA71442', 'FMA71443'], 'vertebrae'),
                     'muscle.intertransversarii_l': (['FMA71442', 'FMA71443'], 'vertebrae')},
}
# 'own body ...': the turn and shift (metres) that lay the source on the body Z-Anatomy draws, measured once by lay() on the
# models as they were before this tool replaced that body (mean gap 0.13 mm and 0.11 mm)
FITS = {
    'muscle.lumbricals_r': ([[0.9999951, -0.0031036, -0.0004848], [0.0031039, 0.9999949, 0.0007277], [0.0004825, -0.0007292, 0.9999996]],
                            [0.0004979, -0.0023863, -0.0003589]),
    'muscle.palmar_interossei_r': ([[0.9999366, 0.0030514, 0.0108362], [-0.0030396, 0.9999948, -0.0011045], [-0.0108395, 0.0010715, 0.9999407]],
                                   [-0.0028069, -0.001201, -0.0041001]),
}
NEW_NAMES = {'muscle.lumbricals_r': 'BodyParts3D FMA37717, FMA37719, FMA37485, FMA37483',
             'muscle.palmar_interossei_r': "BodyParts3D FMA42402, the thumb's own work after it",
             'muscle.intertransversarii_r': 'BodyParts3D FMA71442, FMA71443', 'muscle.intertransversarii_l': 'BodyParts3D FMA71442, FMA71443'}
OCCLUDERS = {'lower_limb_muscles': ['models/lower_limb/lower_limb_{level}.glb'],
             'upper_limb_muscles': ['models/upper_limb/upper_limb_{level}.glb'],
             'back_muscles': ['models/vertebral_column/vertebral_column_{level}.glb', 'models/thorax/thorax_{level}.glb', 'models/pelvis/pelvis_{level}.glb']}
PER_AREA = {'full': 330, 'medium': 66, 'low': 27}     # triangles of a body = this x (its surface in cm2) ^ 0.6 ...
LEAST = {'full': 160, 'medium': 60, 'low': 28}        # ... and never fewer than this
LINE_FACES = 420                                      # triangles of a body when its drawn lines are looked for
CRUMB = 200                                           # loose bits of the scan with fewer triangles than this are left out
# the thumb's slip: the way of its middle (share of the length of metacarpal I from its base; mm from the bone's axis to the
# ulnar side; mm to the palmar side) and its mean radius (share of its own length; mm)
SLIP_WAY = [[0.06, 6.2, 0.2], [0.12, 6.9, -0.5], [0.20, 5.8, -1.0], [0.28, 5.3, -1.6], [0.37, 5.4, -2.2], [0.45, 5.3, -2.6], [0.54, 5.2, -2.7],
            [0.62, 5.3, -2.7], [0.70, 5.7, -2.9], [0.79, 7.3, -3.4], [0.87, 8.7, -3.2], [0.95, 9.4, -1.9], [1.03, 10.0, -0.9]]
SLIP_RADIUS = [[0, 0.75], [0.08, 1.25], [0.25, 1.7], [0.40, 1.7], [0.55, 1.45], [0.70, 1.0], [0.85, 0.8], [0.95, 0.85], [1, 0.7]]
# the seventh pair of the neck: the way of its middle (mm, the right side; the left one is its mirror image; the first point is
# put on C7, the last goes INTO its bone, T1), its thickness and its turn about its own line (degrees) against the body above
# it: the front one lies in the 2 to 3 mm between the nerve and the neck of the rib, and both slope down to the side
SEVENTH = {'front': ([[-20.3, 1447.9, -19.9], [-20.8, 1442.9, -26.4], [-21.6, 1441.5, -32.2]], 0.74, 16),
           'back': ([[-28.4, 1451.6, -26.6], [-29.9, 1447.1, -30.3], [-30.9, 1444.0, -33.7]], 1, 0)}
INTO = 0.3
SLIP_CLEAR = ('adductor_pollicis', 'dorsal_interossei_hand', 'opponens_pollicis', 'flexor_pollicis_longus', 'flexor_pollicis_brevis')


def to_app(v):
    """BodyParts3D (x, y, z in mm) -> app metres"""
    return np.stack([1.03 * v[:, 0], 1.03 * v[:, 2] + 16.3, -1.03 * v[:, 1] - 100.2], 1) / 1000


def source(folder, name):
    m = trimesh.load(os.path.join(folder, name + '.stl')); m.vertices = to_app(np.asarray(m.vertices)); m.merge_vertices()
    m.fix_normals()
    return m


def bodies(m):
    return [c for c in m.split(only_watertight=False) if len(c.faces) >= CRUMB]


def halves(m, bones):
    """a body that runs past three vertebrae is two muscles grown together in the scan (right front, C3 to C5): cut where
    it is thinnest, beside the middle vertebra"""
    if len(bones) < 3:
        return [m]
    lo, hi = m.bounds[0, 1], m.bounds[1, 1]; ys = np.linspace(lo + 0.3 * (hi - lo), hi - 0.3 * (hi - lo), 41); up = np.array([0.0, 1.0, 0.0])
    size = [ConvexHull(trimesh.intersections.mesh_plane(m, up, up * y).reshape(-1, 3)[:, [0, 2]]).volume for y in ys]
    y, out = float(ys[int(np.argmin(size))]), []
    for k in (1.0, -1.0):
        got = trimesh.intersections.slice_faces_plane(np.asarray(m.vertices), np.asarray(m.faces), up * k, up * y); c = trimesh.Trimesh(got[0], got[1], process=True)
        _, at, n = np.unique(c.edges_sorted, axis=0, return_inverse=True, return_counts=True); rim = c.edges[n[at.ravel()] == 1]
        v = np.vstack([c.vertices, c.vertices[np.unique(rim)].mean(0)])     # the cut is closed with a fan that turns with its rim
        c = trimesh.Trimesh(v, np.vstack([c.faces, np.c_[rim[:, 1], rim[:, 0], np.full(len(rim), len(v) - 1)]]), process=True); out.append(c)
    return out


def lay(src, dst, n=8000, rounds=60):
    """the turn and shift that lay mesh src on mesh dst (closest points, the worst tenth left out): R, t, mean gap in m"""
    a, d = src.sample(n, seed=1), dst.sample(4 * n, seed=2)
    kd, R, t = cKDTree(d), np.eye(3), np.zeros(3)
    for _ in range(rounds):
        p = a @ R.T + t; dist, i = kd.query(p); w = dist <= np.quantile(dist, 0.9); q = d[i][w]
        cp, cq = p[w].mean(0), q.mean(0)
        U, _, Vt = np.linalg.svd((p[w] - cp).T @ (q - cq)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); r = Vt.T @ D @ U.T
        R, t = r @ R, r @ (t - cp) + cq
    return R, t, float(kd.query(a @ R.T + t)[0].mean())


def moved(m, R, t):
    c = m.copy(); c.vertices = np.asarray(m.vertices) @ R.T + t
    return c


def app_part(P, pid):
    d = P[pid]
    return trimesh.Trimesh(d['POSITION'].astype(np.float64), np.asarray(d['indices']).reshape(-1, 3), process=True)


def placed(folder, region, pid):
    """the muscle's bodies in the app's coordinates: [(source file, mesh)]"""
    files, how = PLAN[region][pid]; out = []
    if how.startswith('own body'):
        R, t = (np.array(x) for x in FITS[pid])
        out = [(f, moved(b, R, t)) for f in files for b in bodies(source(folder, f))]
        if how.endswith('the thumb'):
            out.append(('thumb', thumb_slip(min((m for _, m in out), key=lambda m: m.vertices[:, 0].mean()))))
    else:
        side = -1 if pid.endswith('_r') else 1
        j, b = read_glb(os.path.join(ROOT, 'models/vertebral_column/vertebral_column_full.glb')); V = parts_of(j, b)
        app = {k: app_part(V, k) for k in (*VERTEBRAE, 'vertebra_t1')}; src = {k: source(folder, f) for k, f in VERTEBRAE.items()}; last = []
        for f in files:
            for m in bodies(source(folder, f)):
                if np.sign(m.vertices[:, 0].mean()) != side:
                    continue
                # the vertebrae it joins: the ones it touches
                touch = lambda c: sorted((k for k in src if cKDTree(src[k].vertices).query(c.vertices)[0].min() < 0.0015), key=list(VERTEBRAE).index)   # noqa: E731
                for one in halves(m, touch(m)):
                    near = touch(one)
                    if len(near) > 2:      # (the end cut beside the middle vertebra: the two it lies between)
                        y = one.vertices[:, 1].mean(); near = sorted(near, key=lambda k: abs(src[k].vertices[:, 1].mean() - y))[:2]
                    R, t, g = lay(trimesh.util.concatenate([src[k] for k in near]), trimesh.util.concatenate([app[k] for k in near]))
                    print(f'  {pid}: {f} between {", ".join(sorted(near, key=list(VERTEBRAE).index))}: vertebrae laid on ours, mean gap {g * 1000:.2f} mm')
                    out.append((f, moved(one, R, t)))
                    if set(near) == {'vertebra_c6', 'vertebra_c7'}:
                        last.append(out[-1])
        out += seventh_pair(last, side, app['vertebra_c7'], app['vertebra_t1'])
        # the bodies the app has (the lumbar ones) stay as they are, on every level
    return out


def seventh_pair(sixth, side, c7, t1):
    """the pair between C7 and T1: each body of the pair above it, its straight middle line bent along its way in SEVENTH"""
    out = []; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)   # noqa: E731
    for name, (f, m) in zip(('back', 'front'), sorted(sixth, key=lambda x: x[1].vertices[:, 2].mean())):
        way, thick, turn = SEVENTH[name]; way = np.array(way, float) * [-side, 1, 1] / 1000; on = [trimesh.proximity.closest_point(b, way[i][None])[0][0] for b, i in ((c7, 0), (t1, -1))]
        way[0], way[-1] = on[0], on[1] + unit(way[-1] - way[-2]) * INTO / 1000
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; line = CubicSpline(s / s[-1], way)
        v = np.asarray(m.vertices); c = v - v.mean(0); ax = np.linalg.svd(c, full_matrices=False)[2]; a = -ax[0] * np.sign(ax[0][1]); q = c @ a      # (down)
        x = (q - q.min()) / np.ptp(q); mid = lambda w: v[w].mean(0)   # noqa: E731
        top, low = mid(x < 0.12), mid(x > 0.88); a = unit(low - top); d = v - top; x = d @ a / np.linalg.norm(low - top); off = d - np.outer(d @ a, a)
        broad = ax[1] - a * (ax[1] @ a); broad = unit(broad); broad *= np.sign(broad[0]); flat = np.cross(a, broad); t = np.radians(turn) * side
        at = np.clip(x, 0, 1); T = unit(line(at, 1)); C = line(at) + T * ((x - at) * s[-1])[:, None]      # (past its ends it runs straight on)
        B = unit(broad - T * (T @ broad)[:, None]); B = B * np.cos(t) + np.cross(T, B) * np.sin(t)
        v = C + B * (off @ broad)[:, None] + np.cross(T, B) * (off @ flat)[:, None] * thick
        out.append((f, trimesh.Trimesh(v, m.faces, process=False)))
        print(f'  the seventh pair, {name}: {s[-1] * 1000:.1f} mm between the bones, {out[-1][1].volume * 1e9:.0f} mm3')
    return out


def thumb_slip(index, n=40, k=28):
    """the thumb's palmar interosseous: n outlines of k points along SLIP_WAY, each the index finger's own outline there"""
    parts = {r: parts_of(*read_glb(os.path.join(ROOT, 'models', r, f))) for r, f in (('upper_limb', 'upper_limb_full.glb'), ('upper_limb_muscles', 'muscles_full.glb'))}
    bone, muscle = (lambda i: app_part(parts['upper_limb'], i)), (lambda i: app_part(parts['upper_limb_muscles'], f'muscle.{i}_r'))
    unit = lambda v: v / np.linalg.norm(v)   # noqa: E731

    def tips(m):       # the middle of its upper and of its lower end (the hand hangs)
        a = np.linalg.eigh(np.cov(m.vertices.T))[1][:, 2]; s = m.vertices @ (a * -np.sign(a[1])); lo, hi = s.min(), s.max()
        return m.vertices[s < lo + 0.12 * (hi - lo)].mean(0), m.vertices[s > hi - 0.12 * (hi - lo)].mean(0)

    def frame(i, flexor, extensor):      # base of metacarpal i, base of the phalanx, the bone's axis, its palmar and its ulnar side
        (b, h), (p, q) = tips(bone(f'metacarpal_{i}_r')), tips(bone(f'proximal_phalanx_hand_{i}_r')); a, mid = unit(h - b), (p + q) / 2
        near = lambda m: m.vertices[np.argsort(np.linalg.norm(m.vertices - mid, axis=1))[:12]].mean(0)   # noqa: E731
        g = near(muscle(flexor)) - near(muscle(extensor)); g = unit(g - a * (g @ a)); u = np.cross(a, g)
        return b, p, a, g, u * np.sign(u[0])

    angle = np.arange(k) * 2 * np.pi / k
    _, _, a, palm, ulna = frame(2, 'flexor_digitorum_profundus', 'extensor_digitorum')
    x = np.linalg.eigh(np.cov(index.vertices.T))[1][:, 2]; x = x * np.sign(x @ a); s = index.vertices @ x; lo, hi = s.min(), s.max()
    e1 = unit(palm - x * (palm @ x)); e2 = np.cross(x, e1); e2 *= np.sign(e2 @ ulna); shape = []
    for f in np.linspace(0.02, 0.98, n):
        seg = trimesh.intersections.mesh_plane(index, x, x * (lo + f * (hi - lo))); seg = seg - seg.mean((0, 1)); r = np.zeros(k)
        A, B = (np.stack([seg[:, i] @ e1, seg[:, i] @ e2], 1) for i in (0, 1))
        for i, t in enumerate(angle):
            d = np.array([np.cos(t), np.sin(t)]); da, db = A @ [-d[1], d[0]], B @ [-d[1], d[0]]; hit = (da * db <= 0) & (np.abs(da - db) > 1e-12)
            r[i] = ((A[hit] + (B[hit] - A[hit]) * (da[hit] / (da[hit] - db[hit]))[:, None]) @ d).max(initial=0)
        shape.append(r / np.sqrt(0.5 * np.sin(2 * np.pi / k) * (r * np.roll(r, -1)).sum() / np.pi))
    shape = gaussian_filter(np.array(shape), (2.0, 1.2), mode=('nearest', 'wrap'))

    base, end, a, palm, ulna = frame(1, 'flexor_pollicis_longus', 'extensor_pollicis_longus'); L = np.linalg.norm(end - base)
    way = np.array([base + a * L * t + ulna * u / 1000 + palm * p / 1000 for t, u, p in SLIP_WAY]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    f = np.linspace(0, 1, n); line = CubicSpline(s, way); C, T = line(f * s[-1]), line(f * s[-1], 1); T /= np.linalg.norm(T, axis=1)[:, None]
    e1 = palm - T * (T @ palm)[:, None]; e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(T, e1); e2 *= np.sign(e2 @ ulna)[:, None]
    D = np.cos(angle)[None, :, None] * e1[:, None] + np.sin(angle)[None, :, None] * e2[:, None]
    mean = PchipInterpolator(*np.array(SLIP_RADIUS).T)(f)[:, None] / 1000

    def reach(m):      # how far it is from the middle to mesh m, every way
        at, ray, _ = m.ray.intersects_location(np.repeat(C, k, 0), D.reshape(-1, 3), multiple_hits=False); q = np.full(n * k, 1.0)
        q[ray] = np.linalg.norm(at - np.repeat(C, k, 0)[ray], axis=1)
        return q.reshape(n, k)

    room = np.min([reach(muscle(m)) for m in SLIP_CLEAR], 0) - 0.00015      # 0.15 mm stay free to every muscle beside it
    wall = reach(trimesh.util.concatenate([bone('metacarpal_1_r'), bone('proximal_phalanx_hand_1_r')])); r = np.minimum(shape * mean, room)
    hold = np.clip((0.30 - f) / 0.10, 0, 1)[:, None]      # where it arises, its side lies on the bone
    r = np.minimum(r * (1 - hold) + np.maximum(r, np.minimum(wall + 0.0001, 1.3 * mean)) * hold, np.maximum(wall, 0.0002) + 0.0001 * hold)
    r = np.minimum(gaussian_filter(r, (1.0, 1.0), mode=('nearest', 'wrap')), room)
    v = np.vstack([(C[:, None] + D * r[..., None]).reshape(-1, 3), C[0] - T[0] * 0.0004, C[-1] + T[-1] * 0.0006]); i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1)
    F = [np.stack(q, -1).reshape(-1, 3) for q in ((i[:-1], j[:-1], i[1:]), (j[:-1], j[1:], i[1:]), (j[0], i[0], np.full(k, n * k)), (i[-1], j[-1], np.full(k, n * k + 1)))]
    m = trimesh.Trimesh(v, np.vstack(F), process=True); m.fix_normals()
    print(f'  thumb: a slip of {s[-1] * 1000:.0f} mm, {m.volume * 1e9:.0f} mm3, {(room - r).min() * 1000 + 0.15:.2f} mm from the nearest muscle')
    return m


def simplified(m, n):
    import fast_simplification
    m = m.copy(); trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=0.53, iterations=8)     # (the scan's steps)
    if len(m.faces) > n:
        v, f = fast_simplification.simplify(np.asarray(m.vertices, np.float32), np.asarray(m.faces), target_count=int(n), agg=4)
        m = trimesh.Trimesh(v.astype(np.float64), f, process=True)
    m.update_faces(m.unique_faces() & m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces)); m.fix_normals()     # (no crumbs the collapse left)
    if m.volume < 0:
        m.invert()
    return np.asarray(m.vertices, np.float64), np.asarray(m.faces, np.int64)


def old_bodies(d, pid, level):
    """vertices and triangles of the app's own bodies that stay (the lumbar intertransversarii: below the neck)"""
    m = trimesh.Trimesh(d['POSITION'].astype(np.float64), np.asarray(d['indices']).reshape(-1, 3), process=False)
    lab = trimesh.graph.connected_component_labels(trimesh.Trimesh(m.vertices, m.faces, process=True).face_adjacency, node_count=len(m.faces))
    keep = np.zeros(len(m.faces), bool)
    for k in np.unique(lab):
        keep[lab == k] = m.triangles_center[lab == k][:, 1].mean() < 1.3
    used = np.unique(m.faces[keep]); at = np.full(len(m.vertices), -1); at[used] = np.arange(len(used))
    return m.vertices[used], at[m.faces[keep]]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]; folder, regions = args[0], args[1:] or list(PLAN)
    B = IX.bake_module()
    for region in regions:
        d0 = os.path.join(ROOT, 'models', region); print(region)
        new = {pid: placed(folder, region, pid) for pid in PLAN[region]}
        count = {pid: {} for pid in new}; levels = {}
        for level in LEVELS:
            path = os.path.join(d0, f'muscles_{level}.glb'); j, b = read_glb(path); P = parts_of(j, b); put = {}
            for pid, got in new.items():
                vs, fs, n0 = [], [], 0
                if PLAN[region][pid][1] == 'vertebrae':
                    v, f = old_bodies(P[pid], pid, level); vs.append(v); fs.append(f); n0 = len(v)
                for _, m in got:
                    v, f = simplified(m, max(LEAST[level], PER_AREA[level] * (m.area * 1e4) ** 0.6))
                    vs.append(v); fs.append(f + n0); n0 += len(v)
                P[pid] = put[pid] = {**P[pid], 'POSITION': np.concatenate(vs), 'indices': np.concatenate(fs)}
                count[pid][level] = len(put[pid]['indices'])
            bake(B, P, put, region, level)
            write_glb(path, j, b, put)
            P = parts_of(*read_glb(path))
            levels[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())),
                             'bytes': os.path.getsize(path)}
            if level == 'full':
                box = {pid: (P[pid]['POSITION'].min(0), P[pid]['POSITION'].max(0)) for pid in put}
            print(' ', level, {pid: len(put[pid]['indices']) for pid in put}, 'whole file', levels[level]['triangles'], 'triangles')
        mp = os.path.join(d0, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw)
        for p in man['parts']:
            if p['id'] in new:
                lo, hi = box[p['id']]
                p['triangles'].update(count[p['id']]); p['bbox'] = {'min': [round(float(x), 6) for x in lo], 'max': [round(float(x), 6) for x in hi]}
                p['center'] = [round(float(x), 6) for x in (lo + hi) / 2]
                base = [s for s in p['source_object'].split(', ') if not s.startswith(('BodyParts3D', 'FMA'))]
                p['source_object'] = ', '.join(base + [NEW_NAMES[p['id']]])
        for level, x in levels.items():
            man['levels'][level].update(x)
        lines(region, new)
        pretty = raw.startswith('{\n')
        with open(mp, 'w', encoding='utf-8') as f:
            json.dump(man, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


def lines(region, new):
    """the drawn lines of these muscles (models/<region>/baked_lines.json, where the region has one): the creases of each
    body at the detail the region's other lines were found at (tools/baked_lines/bake.py)"""
    path = os.path.join(ROOT, 'models', region, 'baked_lines.json')
    if not os.path.exists(path):
        return
    lib = IX.crease_lib(); D = json.load(open(path, encoding='utf-8'))
    for p in D['parts']:
        if p['id'] in new:
            p['edges'] = [e for _, m in new[p['id']] for e in lib['creases'](*simplified(m, LINE_FACES), *lib['DEG']['bone'], lib['MIN_RUN'])]
    with open(path, 'w') as f:
        json.dump(D, f, separators=(',', ':'))


def bake(B, P, put, region, level, seed=11):
    """NORMAL, _SNORMAL, _AUX and COLOR_0 of the parts in put, as tools/muscles/bake.py bakes them"""
    vs, fs, off = [], [], 0
    for d in P.values():
        vs.append(d['POSITION'].astype(np.float64)); fs.append(np.asarray(d['indices']).reshape(-1, 3) + off); off += len(vs[-1])
    for f in OCCLUDERS[region]:
        v, fc = IX.load_scene_parts(os.path.join(ROOT, f.format(level=level))); vs.append(v); fs.append(fc + off); off += len(v)
    whole = B['make_scene'](np.concatenate(vs), np.concatenate(fs)); rng = np.random.default_rng(seed)
    for pid, d in put.items():
        v, f, nv = d['POSITION'], d['indices'], len(d['POSITION']); n, va = B['vertex_normals'](v, f); rot = rng.uniform(0, 2 * np.pi, nv)
        own = B['make_scene'](v, f); fine = lambda sc, reach: B['smooth_on_mesh'](B['ao'](sc, v, n, reach, rot), f, nv)   # noqa: E731
        w = fine(own, B['REACH_FINE']); x = np.minimum(fine(whole, B['REACH_FINE']), w); g = fine(own, B['REACH_COLOR'])
        grey = np.round((0.2 + 0.8 * g.clip(0, 1)) * 65535)
        d.update({'NORMAL': n, '_SNORMAL': B['shape_normals'](v, n, va), '_AUX': np.stack([x, np.ones(nv), np.ones(nv), w], 1).clip(0, 1),
                  'COLOR_0': np.stack([grey, grey, grey, np.full(nv, 65535)], 1)})


if __name__ == '__main__':
    main()
