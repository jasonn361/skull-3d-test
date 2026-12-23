"""Two muscles of the neck that the atlas draws twice.

  spinalis capitis   the atlas' body is semispinalis capitis over again (98 % of it within 0.6 mm), so the two showed through
                     each other in patches. Here it is the narrow strip the books describe: from the spinous processes of T1
                     and C7, where it is one with spinalis cervicis, up along the inner border of semispinalis capitis, which
                     it blends with, to the occipital bone between the nuchal lines, beside the nuchal ligament (Gray; Kenhub;
                     TA98 names it apart from semispinalis capitis). No book gives its size: it is about as thick as spinalis
                     cervicis beside it, 5 mm by 2.5 mm, and thinner where its neighbours leave less room.
  longus colli       2,278 triangles of the close-up model (and their like on the light ones) lie twice in the same place: one
                     of the two goes.

Semispinalis capitis itself is put right in three places: the atlas frays the upper border of the right one into slivers, so the right
one is the left one mirrored (the two lay half a millimetre apart); its back goes out by up to 0.9 mm where rectus capitis posterior
major came through it (BUMP); and its five lower slips, which ran through longissimus, are made anew (capitis_slips.py). Under them the
neck part gives way by a millimetre at the one height where it came through (PRESS).

The strip: WAY is its middle line on the right side, found once as the widest way between its neighbours; from there it is moved
into the middle of the room there is (centred) and every point of its skin stops CLEAR mm short of the nearest neighbour
(room). Two things are not neighbours: spinalis cervicis up to y FREE, because the two arise together, and the flange of the
trapezius along the nuchal ligament, which the atlas lays through semispinalis capitis (above y OVER only the back of the
trapezius counts, SKIN mm of it). The left side is the right one mirrored.

    /tmp/v/bin/python tools/trunk_muscles/doubled.py [--check]      (numpy, scipy, trimesh, embreex, fast_simplification, scikit-image)
then  python -I tools/tendons/apply.py back_muscles --only semispinalis
      WORK=<any folder> python tools/soft_landmarks/build.py back_muscles --only muscle.spinalis_r,muscle.spinalis_l,muscle.semispinalis_r,muscle.semispinalis_l
      WORK=<any folder> python tools/soft_landmarks/build.py neck_muscles --only muscle.longus_colli_r,muscle.longus_colli_l
      python -I tools/outward/turn.py back_muscles      (a few triangles of the light semispinalis face inwards after the cut)
It can run again at any time: the body of spinalis that reaches the occiput is taken out, whichever it is, and longus colli has
nothing left to take out. --check writes nothing and exits 1 when the stored models are not what the tool makes."""
import importlib.util, json, os, subprocess, sys, tempfile
import fast_simplification
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tendons'))
import capitis_slips as slips  # noqa: E402
import intersections as IX  # noqa: E402
import manual               # noqa: E402  (tools/tendons: the border of the short tendon on the occipital bone)
from mesh_cuts import split  # noqa: E402
from sps_ribs import shade  # noqa: E402

SOURCE = 'c40207c'; LEVELS = ('full', 'medium', 'low'); BACK, NECK = 'back_muscles', 'neck_muscles'
CLEAR, FREE, OVER, SKIN = 0.15, 1453.0, 1505.0, 1.0
# the middle line (mm, x outwards), the way the strip's broad side runs seen from above (degrees: 0 = to the side, 90 = to the
# front), half its breadth, half its thickness
WAY = np.array([
    (2.9, 1430.0, -79.2, 65, 1.7, 0.9), (5.4, 1436.0, -75.2, 65, 2.1, 1.1), (6.6, 1443.0, -70.6, 60, 2.4, 1.25), (7.9, 1449.5, -65.9, 50, 2.5, 1.3),
    (9.4, 1455.5, -61.6, 40, 2.5, 1.3), (9.9, 1461.5, -58.4, 35, 2.5, 1.3), (10.0, 1467.5, -55.6, 32, 2.5, 1.3), (10.1, 1473.5, -53.1, 30, 2.5, 1.3),
    (10.2, 1479.5, -51.0, 30, 2.5, 1.3), (10.3, 1485.5, -49.0, 30, 2.5, 1.3), (10.4, 1491.5, -47.4, 35, 2.5, 1.3), (9.8, 1497.5, -46.9, 45, 2.5, 1.3),
    (8.8, 1503.5, -48.1, 60, 2.5, 1.3), (7.4, 1509.5, -50.4, 72, 2.5, 1.3), (5.8, 1515.5, -52.4, 80, 2.4, 1.25), (4.2, 1521.5, -54.2, 86, 2.3, 1.2),
    (3.1, 1527.5, -55.4, 90, 2.3, 1.2), (2.4, 1534.0, -56.4, 90, 2.4, 1.2), (2.25, 1541.0, -57.6, 90, 2.4, 1.2), (2.3, 1549.0, -61.0, 90, 2.4, 1.2),
    (2.4, 1557.0, -65.4, 90, 2.4, 1.2), (2.4, 1564.5, -70.3, 90, 2.4, 1.2), (2.4, 1570.5, -74.4, 90, 2.4, 1.1)], float)
RINGS, ROUND = 72, 16
FAR = 300                # triangles of semispinalis capitis on the light model
KEEP = {'full': (1, 1), 'medium': (3, 2), 'low': (6, 2)}    # the lines each level keeps: along, round
TENDON = 1563.5          # mm: above this height both heads are tendon, on the occipital bone: the border of the tendon faces on the
                         # atlas' doubled body (the shape of semispinalis capitis it came from has no such faces: tools/tendons/manual.py)
RAMP = 20.0              # mm each side of the border (tools/tendons/apply.py SOFT)
SHADE = {'spinalis': 1425.0, 'semispinalis': 1325.0}      # mm: above it the shadow between the two, and round the new slips, is worked out again
PRESS, ROOM = (1388.0, 1422.0), 1.2        # mm: the heights where the neck part gives way under the new slips, and how far it may stand over them
ROUND_ABOUT, REACH = ('longissimus', 'splenius_cervicis', 'splenius_capitis', 'iliocostalis'), 9.0     # whose shadow is new near the slips, and how near (mm)
BUMP = 8.4, 1526.4, 10.0, 0.9              # mm: how far from the midline, height, reach, how far out


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def pack(name, level='full'):
    file = {'vertebral_column_ligaments': 'ligaments'}.get(name, 'muscles' if name.endswith('_muscles') else name)
    return IX.parts_of(*IX.read_glb(os.path.join(ROOT, 'models', name, f'{file}_{level}.glb')))


def atlas(level):
    """the back muscles as the atlas gave them, from git"""
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(subprocess.run(['git', 'show', f'{SOURCE}:models/{BACK}/muscles_{level}.glb'], cwd=ROOT, check=True, capture_output=True).stdout); f.flush(); return IX.parts_of(*IX.read_glb(f.name))


def solid(d, keep=None):
    """a part as one mesh, in mm, x outwards on the right side"""
    f = np.asarray(d['indices']).reshape(-1, 3); m = trimesh.Trimesh(np.asarray(d['POSITION'], float) * (-1000, 1000, 1000), (f if keep is None else f[keep])[:, ::-1], process=False)
    m.merge_vertices(merge_tex=True, merge_norm=True); return m


def bodies(d):
    """the body each triangle belongs to, and how high it reaches (mm)"""
    f = np.asarray(d['indices']).reshape(-1, 3); m = trimesh.Trimesh(np.asarray(d['POSITION'], float), f, process=False); m.merge_vertices(merge_tex=True, merge_norm=True)
    return trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(f)), m.triangles[:, :, 1].max(1) * 1000


def runs(d, low=1564, high=1600):
    """the triangles of each body whose top lies between these heights (mm)"""
    lab, y = bodies(d); own = [np.flatnonzero(lab == k) for k in np.unique(lab)]; return [i for i in own if len(i) > 25 and low < y[i].max() < high]


def first_of(d, low, high):
    """the first triangle of such a body: the triangles of spinalis and semispinalis stand body after body, the part of the chest, that
    of the neck and that of the head, which reaches the occiput"""
    return min(int(i[0]) for i in runs(d, low, high))


def first_of_head(d):
    return first_of(d, 1564, 1600)


def run_of_head(d):
    """the first triangle of the part's body on the occiput, and the one after its last"""
    a = first_of_head(d); return next((int(i[0]), int(i[-1]) + 1) for i in runs(d) if i[0] == a)


def capitis(P, s):
    """semispinalis of one side with its head part put right, and which of its points moved (BUMP)"""
    d = P[f'muscle.semispinalis_{s}']; f = np.asarray(d['indices']).reshape(-1, 3); a, b = run_of_head(d)
    if s == 'r':       # its own parts of the chest and of the neck, the left one's part of the head
        o = P['muscle.semispinalis_l']; g = np.asarray(o['indices']).reshape(-1, 3); g = g[slice(*run_of_head(o))][:, ::-1]; mine, i = np.unique(np.vstack([f[:a], f[b:]]), return_inverse=True); its, k = np.unique(g, return_inverse=True); i = i.reshape(-1, 3)
        flip = {'POSITION': (-1, 1, 1), 'NORMAL': (-1, 1, 1), '_SNORMAL': (-1, 1, 1)}; d = {c: np.vstack([np.asarray(d[c], float)[mine], np.asarray(o[c], float)[its] * flip.get(c, 1)]) for c in d if c != 'indices'}
        f = np.vstack([i[:a], k.reshape(-1, 3) + len(mine), i[a:]]); b = a + len(g)
    x = np.asarray(d['POSITION'], float) * 1000; own = np.zeros(len(x), bool); own[f[a:b]] = True; r = np.hypot(np.abs(x[:, 0]) - BUMP[0], x[:, 1] - BUMP[1]) / BUMP[2]
    out = own & (np.asarray(d['NORMAL'], float)[:, 2] < -0.3 * np.abs(np.asarray(d['NORMAL'], float)).max()) & (r < 1); x[out, 2] -= BUMP[3] * (1 - r[out] ** 2) ** 2
    return {**d, 'POSITION': x / 1000, 'indices': f}, out


def neighbours():
    B, N, L = {**pack(BACK), 'muscle.semispinalis_r': capitis(atlas('full'), 'r')[0]}, pack(NECK), pack('vertebral_column_ligaments'); V = pack('vertebral_column'); out = []
    for n in ('semispinalis', 'multifidus', 'rotatores', 'splenius_capitis', 'splenius_cervicis', 'interspinales', 'longissimus'):
        out.append(solid(B[f'muscle.{n}_r']))
    d = B['muscle.spinalis_r']; own = solid(d, np.arange(first_of_head(d))); out.append(own.submesh([np.flatnonzero(own.triangles_center[:, 1] > FREE)], append=True))
    for n in ('rectus_capitis_posterior_minor', 'rectus_capitis_posterior_major', 'obliquus_capitis_inferior', 'obliquus_capitis_superior'):
        out.append(solid(N[f'muscle.{n}_r']))
    out += [solid(V[n]) for n in V if n in ('atlas', 'axis') or n.startswith('vertebra_c')] + [solid(L['lig.nuchal'])]
    t = solid(B['muscle.trapezius_r']); c, n = t.triangles_center, t.face_normals; low = t.submesh([np.flatnonzero((c[:, 1] < OVER) & (c[:, 0] > 3))], append=True)
    skin = t.submesh([np.flatnonzero((c[:, 1] > OVER - 8) & (n[:, 2] < -0.35))], append=True); skin.apply_translation((0, 0, SKIN))
    bone = solid(IX.parts_of(*IX.read_glb(os.path.join(ROOT, 'models', 'skull_full.glb')))['occipital_bone'])
    return trimesh.util.concatenate([*out, low, skin]), bone


def strip():
    """the right strip: its rings (RINGS, ROUND, 3) in mm, x outwards, and the room it found"""
    near, bone = neighbours(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(WAY[:, :3], axis=0), axis=1))]; f = np.linspace(0, s[-1], RINGS)
    way = CubicSpline(s, WAY[:, :3]); c = gaussian_filter1d(way(f), 1.5, axis=0, mode='nearest'); deg, a, b = (np.interp(f, s, WAY[:, k]) for k in (3, 4, 5)); deg = np.radians(gaussian_filter1d(deg, 3, mode='nearest'))
    turn = np.linspace(0, 2 * np.pi, ROUND, endpoint=False); own = np.arange(RINGS)

    def frame(c):
        t = unit(np.gradient(c, axis=0)); e = np.stack([np.cos(deg), np.zeros(RINGS), np.sin(deg)], 1); e = unit(e - t * (e * t).sum(1)[:, None]); return e, np.cross(t, e)

    def room(c, e, g):
        d = e[:, None] * np.cos(turn)[None, :, None] + g[:, None] * np.sin(turn)[None, :, None]; at = np.repeat(c, ROUND, 0); reach = np.full(RINGS * ROUND, 9.0)
        hit, ray, _ = near.ray.intersects_location(at, d.reshape(-1, 3), multiple_hits=False); reach[ray] = np.linalg.norm(hit - at[ray], axis=1); return d, reach.reshape(RINGS, ROUND)

    want = lambda: 1 / np.sqrt((np.cos(turn)[None] / a[:, None]) ** 2 + (np.sin(turn)[None] / b[:, None]) ** 2)   # noqa: E731
    for k in range(60):        # into the middle of the room, never far from the way that was found
        e, g = frame(c); d, r = room(c, e, g); push = (d * np.clip(want() + CLEAR + 0.25 - r, 0, 1.5)[..., None]).mean(1) * -1.6
        c = c + gaussian_filter1d(push * np.clip(own / 3, 0, 1)[:, None] * np.clip((RINGS - 1 - own) / 3, 0, 1)[:, None], 1.2, axis=0, mode='nearest')
        c[1:-1] += 0.08 * (0.5 * (c[:-2] + c[2:]) - c[1:-1])
    e, g = frame(c); d, r = room(c, e, g); most = np.clip((r - CLEAR) / want(), 0.2, 1); q = most      # the share of its size there is room for
    for _ in range(12):
        q = np.minimum(gaussian_filter(q, (1.2, 0.8), mode=('nearest', 'wrap')), most)
    q = q * want()
    ring = c[:, None] + d * q[..., None]
    up, ray, _ = bone.ray.intersects_location(ring[-1] - (0, 12, 0), np.tile([0, 1.0, 0], (ROUND, 1)), multiple_hits=False); top = ring[-1].copy(); top[ray, 1] = up[:, 1] + 0.1       # it ends on the bone, all round
    w = np.clip((own - (RINGS - 7)) / 6, 0, 1)[:, None]; ring[..., 1] += (top[:, 1] - ring[-1, :, 1])[None] * (w * w * (3 - 2 * w))
    return ring, r, q


def closed(ring):
    """the strip's mesh: its skin, and a middle point that closes each end"""
    n, k = ring.shape[:2]; v = np.vstack([ring.reshape(-1, 3), ring[0].mean(0), ring[-1].mean(0)]); i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1)
    f = [np.stack([i[:-1], j[:-1], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], i[1:]], -1).reshape(-1, 3), np.stack([np.full(k, n * k), j[0], i[0]], 1), np.stack([np.full(k, n * k + 1), i[-1], j[-1]], 1)]
    m = trimesh.Trimesh(v, np.vstack(f), process=False); return m if m.volume > 0 else trimesh.Trimesh(v, np.vstack(f)[:, ::-1], process=False)


def light(ring, level):
    along, round_ = KEEP[level]; rows = sorted(set(range(0, RINGS, along)) | {RINGS - 1}); return ring[rows][:, ::round_]


def joined(d, m, left):
    """spinalis with the strip m (mm, x outwards on its own side) in the place of the atlas' third body"""
    n = first_of_head(d); f = np.asarray(d['indices']).reshape(-1, 3)[:n]; used, back = np.unique(f, return_inverse=True); v = m.vertices / 1000 * ((1, 1, 1) if left else (-1, 1, 1))
    f = np.vstack([back.reshape(-1, 3), (m.faces if left else m.faces[:, ::-1]) + len(used)]); out = {k: np.vstack([np.asarray(d[k], float)[used], np.zeros((len(v), np.asarray(d[k]).shape[1]))]) for k in d if k != 'indices'}
    out['POSITION'][len(used):] = v; out['COLOR_0'][len(used):, 3] = np.round(np.clip(0.5 - (v[:, 1] * 1000 - TENDON) / 0.83 / (2 * RAMP), 0, 1) * 65535)      # (it rises by 0.83 of its way there)
    return {**out, 'indices': f}, len(used)


def far(full, low):
    """semispinalis with a light head part made from the close-up one (FAR triangles, cut along the border of its tendon): in the atlas'
    light shape the points of that part lie at its two ends only, so no border can be drawn on it"""
    a, b = run_of_head(full); m = trimesh.Trimesh(np.asarray(full['POSITION'], float), np.asarray(full['indices'])[a:b], process=False); m.merge_vertices(merge_tex=True, merge_norm=True); m.remove_unreferenced_vertices()
    x, f = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_count=FAR, agg=7); lab = trimesh.graph.connected_component_labels(trimesh.Trimesh(x, f, process=False).face_adjacency, node_count=len(f))
    d = {'POSITION': x.astype(float) * 1000, 'indices': f[lab == np.bincount(lab).argmax()]}
    for more in (0, RAMP):
        d, _ = split(d, manual.on_the_occiput(d['POSITION'] / 1000) * 1000 + more, 1.0)
    a, b = run_of_head(low); f = np.asarray(low['indices']); old = np.vstack([f[:a], f[b:]]); used, back = np.unique(old, return_inverse=True); back = back.reshape(-1, 3); x = d['POSITION'] / 1000
    out = {k: np.vstack([np.asarray(low[k], float)[used], np.zeros((len(x), np.asarray(low[k]).shape[1]))]) for k in low if k != 'indices'}; out['POSITION'][len(used):] = x; out['COLOR_0'][len(used):, 3] = np.round((1 - manual._mark(manual.on_the_occiput(x))) * 65535)
    return {**out, 'indices': np.vstack([back[:a], d['indices'] + len(used), back[a:]])}, len(used)


def lower_slips(strip_, belly):
    """the new slips of semispinalis capitis at each level (mm, x outwards), and the ribbons they replace: spinalis with its new strip and
    the belly as they stand now, the rest as it is stored"""
    B, V = pack(BACK), {k: solid(d) for k, d in {**pack('vertebral_column'), **pack('thorax')}.items() if k in ('atlas', 'axis') or k.startswith('vertebra_') or (k.startswith('rib_') and not k.endswith('_l'))}
    cover = [solid(strip_) if n == 'spinalis' else solid(B[f'muscle.{n}_r']) for n in slips.COVER]; others = [solid(B[f'muscle.{n}_r']) for n in ('multifidus', 'rotatores', 'intertransversarii', 'interspinales')]
    a, b = run_of_head(belly); return slips.made(cover, [*others, solid(pack('thorax_muscles')['muscle.levatores_costarum_r'])], V, solid(belly, np.arange(a, b)))[0], solid(belly, np.arange(b, len(belly['indices'])))


def with_slips(d, new, m, left):
    """semispinalis with the slips m (mm, x outwards on its own side) in the place of the ribbons that stand behind its head part, and which
    of its points are new or have moved (new: those that were already)"""
    a, b = run_of_head(d); used, f = np.unique(np.asarray(d['indices']).reshape(-1, 3)[:b], return_inverse=True); f = f.reshape(-1, 3); n = len(used); side = np.array((1000, 1000, 1000) if left else (-1000, 1000, 1000), float)
    x = np.asarray(d['POSITION'], float)[used] * side; neck = np.zeros(n, bool); neck[f[:a]] = True; i = np.flatnonzero(neck & (x[:, 1] > PRESS[0]) & (x[:, 1] < PRESS[1]))
    q, _, k = trimesh.proximity.closest_point(m, x[i]); look = m.face_normals[k]; over = ((x[i] - q) * look).sum(1); at = (over > -0.3) & (over < ROOM) & (look[:, 2] < -0.3); x[i[at]] -= look[at] * (over[at] + 0.3)[:, None]
    out = {c: np.vstack([np.asarray(d[c], float)[used], np.zeros((len(m.vertices), np.asarray(d[c]).shape[1]))]) for c in d if c != 'indices'}; out['POSITION'] = np.vstack([x, m.vertices]) / side; out['COLOR_0'][n:, 3] = 65535
    moved = np.r_[np.asarray(new)[used], np.ones(len(m.vertices), bool)]; moved[i[at]] = True; return {**out, 'indices': np.vstack([f, (m.faces if left else m.faces[:, ::-1]) + n])}, moved


def once(d):
    """a part without the block of triangles at its end that is the block before it over again; None when there is none"""
    f = np.asarray(d['indices']).reshape(-1, 3); t = np.sort(np.round(np.asarray(d['POSITION'], float)[f] * 1e5).astype(np.int64) @ np.array([1, 1 << 21, 1 << 42]), axis=1)
    for m in range(len(f) // 2, 40, -1):
        a, b = t[-2 * m:-m], t[-m:]
        if (a[:20] == b[:20]).all(1).mean() > 0.8 and (a == b).all(1).mean() > 0.95:
            f = f[:-m]; used, back = np.unique(f, return_inverse=True); return {**{k: np.asarray(d[k])[used] for k in d if k != 'indices'}, 'indices': back.reshape(-1, 3)}
    return None


def made():
    ring, r, q = strip(); out, plain = {}, {}
    for level in LEVELS:
        P = pack(BACK, level); A = atlas(level); m = closed(light(ring, level))
        for s in 'rl':
            out[level, f'muscle.spinalis_{s}'] = joined(P[f'muscle.spinalis_{s}'], m, s == 'l'); by = f'muscle.semispinalis_{s}'
            d, new = far(plain['full', by][0], A[by]) if level == 'low' else capitis(A, s); plain[level, by] = d, np.arange(len(d['POSITION'])) >= new if np.ndim(new) == 0 else new
        if level == 'full':
            body, was = lower_slips(out['full', 'muscle.spinalis_r'][0], plain['full', 'muscle.semispinalis_r'][0])
        for s in 'rl':
            by = f'muscle.semispinalis_{s}'; out[level, by] = with_slips(*plain[level, by], body[level], s == 'l')
    return ring, r, q, out, (was, body['full'])


def areas():
    """the painted areas of the three parts of spinalis and of semispinalis: each is the run of triangles of its own body or bodies; its
    name stands in the middle of its back"""
    spec = importlib.util.spec_from_file_location('soft_build', os.path.join(HERE, '..', 'soft_landmarks', 'build.py')); SL = importlib.util.module_from_spec(spec); spec.loader.exec_module(SL)
    folder = f'models/{BACK}'; R = SL.read(f'{folder}/landmark_regions.json'); L = SL.read(f'{folder}/landmarks.json'); by = {l['id']: l for l in L['landmarks']}
    for part in [f'muscle.{n}_{s}' for n in ('spinalis', 'semispinalis') for s in 'rl']:
        cut, mesh, whole = {}, {level: SL.meshes(BACK, level)[part] for level in LEVELS}, part[:-2]
        for level in LEVELS:
            d = pack(BACK, level)[part]; cut[level] = [0, first_of(d, 1465, 1530), first_of_head(d), len(d['indices'])]
        for k, name in enumerate(('thoracis', 'cervicis', 'capitis')):
            card = f'{whole}.{whole}.{name}'; lid = card if part.endswith('_r') else f'{card}@{part}'; f = {}
            for level, m in mesh.items():
                f[level] = np.full(len(m['v']), 0.001); f[level][np.unique(m['f'][cut[level][k]:cut[level][k + 1]])] = -0.001
            mark, _ = SL.store(BACK, part, f, 0, SL.Z - 0.1); mark['c'] = R['marks'][lid]['c']
            v, n = mesh['full']['v'], mesh['full']['n'] / (np.linalg.norm(mesh['full']['n'], axis=1, keepdims=True) + 1e-12); own = f['full'] < 0; back = np.flatnonzero(own & (n[:, 2] < -0.9))
            t = mesh['full']['f'][cut['full'][k]:cut['full'][k + 1]]; c = v[t].mean(1); w = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); size = np.linalg.norm(w, axis=1); at = np.flatnonzero(w[:, 2] < -0.7 * size)
            at = at[np.argsort(c[at, 1])]; y = c[at, 1][np.searchsorted(np.cumsum(size[at]), size[at].sum() / 2)]; near = at[np.abs(c[at, 1] - y) < 0.008]; x = np.average(c[near, 0], weights=size[near])      # the middle of what is seen of it from behind
            i = back[np.hypot(v[back, 0] - x, v[back, 1] - y).argmin()]; mark['a'] = [[*SL.r5(v[i]), *[round(float(x), 3) for x in n[i]]]]; by[lid].update(p=SL.r5(v[i]), n=mark['a'][0][3:]); R['marks'][lid] = mark
    SL.write_landmarks(L, f'{folder}/landmarks.json'); SL.write(R, f'{folder}/landmark_regions.json')


def alike(a, b):
    """the same points; or, for the slips, whose skin another version of a library may cut into other triangles, the same surface (mm)"""
    if a['POSITION'].shape == b['POSITION'].shape and np.abs(a['POSITION'] - b['POSITION']).max() < 3e-6:
        return True
    a, b = solid(a), solid(b); return max(trimesh.proximity.closest_point(b, a.vertices)[1].max(), trimesh.proximity.closest_point(a, b.vertices)[1].max()) < 0.15


def check(out):
    bad = [f'{level} {pid}' for (level, pid), (d, _) in out.items() if not (alike if 'semispinalis' in pid else lambda a, b: a['POSITION'].shape == b['POSITION'].shape and np.abs(a['POSITION'] - b['POSITION']).max() < 3e-6)(pack(BACK, level)[pid], d)]
    bad += [f'{level} longus colli {s}' for level in LEVELS for s in 'rl' if once(pack(NECK, level)[f'muscle.longus_colli_{s}']) is not None]
    print('NO MUSCLE OF THE NECK DRAWN TWICE:', 'PASS' if not bad else 'FAIL (' + ', '.join(bad) + ': run the tool)'); sys.exit(1 if bad else 0)


def noted(folder, put, sizes):
    mp = os.path.join(ROOT, 'models', folder, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda x: [round(float(y), 6) for y in x]   # noqa: E731
    for p in man['parts']:
        for level in LEVELS:
            if (level, p['id']) in put:
                d = put[level, p['id']]; p['triangles'][level] = len(d['indices'])
                if level == 'full':
                    lo, hi = d['POSITION'].min(0), d['POSITION'].max(0); p['bbox'] = {'min': r6(lo), 'max': r6(hi)}; p['center'] = r6((lo + hi) / 2)
    for level, x in sizes.items():
        man['levels'][level].update(x)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


def main():
    ring, r, q, out, slip = made(); wide = np.linalg.norm(ring[:, 0] - ring[:, ROUND // 2], axis=1); thin = np.linalg.norm(ring[:, ROUND // 4] - ring[:, 3 * ROUND // 4], axis=1)
    print(f'spinalis capitis: {np.linalg.norm(np.diff(ring.mean(1), axis=0), axis=1).sum():.0f} mm long, {np.median(wide):.1f} mm broad ({wide[3:-3].min():.1f} to {wide.max():.1f}), {np.median(thin):.1f} mm thick ({thin[3:-3].min():.1f} to {thin.max():.1f})')
    print(f'semispinalis capitis: {len(slip[1].faces)} triangles of new slips for {len(slip[0].faces)} of the ribbons')
    if '--check' in sys.argv:
        check(out)
    B = IX.bake_module(); round_about = cKDTree(np.vstack([m.sample(6000, seed=1) for m in slip]))
    for folder in (BACK, NECK):
        put, sizes = {}, {}
        for level in LEVELS:
            path = os.path.join(ROOT, 'models', folder, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); new = {}
            if folder == BACK:
                for s in 'rl':
                    pid, by = f'muscle.spinalis_{s}', f'muscle.semispinalis_{s}'; P[pid] = new[pid] = out[level, pid][0]; P[by] = new[by] = out[level, by][0]
                new.update({f'muscle.{n}_{s}': P[f'muscle.{n}_{s}'] for n in ROUND_ABOUT for s in 'rl'})
                was = {pid: {k: np.array(d[k]) for k in ('NORMAL', '_SNORMAL', '_AUX', 'COLOR_0')} for pid, d in new.items()}; shade(B, P, new, level)
                for pid, d in new.items():      # what did not change keeps its looks; near the strip and the slips the shadow is new
                    x = d['POSITION'] * 1000
                    if (level, pid) in out:
                        n = out[level, pid][1]; same = np.arange(n) if np.ndim(n) == 0 else np.flatnonzero(~n); far = same[x[same, 1] < SHADE[pid.split('.')[1][:-2]]]
                    else:
                        same = np.arange(len(x)); far = np.flatnonzero(round_about.query(x * ((-1, 1, 1) if pid.endswith('_r') else (1, 1, 1)))[0] > REACH)
                    for k, old in was[pid].items():
                        i = far if k == '_AUX' else same; d[k] = np.array(d[k], float); d[k][i] = old[i]
            else:
                for s in 'rl':
                    pid = f'muscle.longus_colli_{s}'; d = once(P[pid])
                    if d is not None:
                        P[pid] = new[pid] = d
            if new:
                IX.write_glb(path, j, b, new); P = IX.parts_of(*IX.read_glb(path)); put.update({(level, pid): P[pid] for pid in new})
                sizes[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())), 'bytes': os.path.getsize(path)}
                print(folder, level, {pid: len(d['indices']) for pid, d in new.items()})
        if put:
            noted(folder, put, sizes)
    areas()


if __name__ == '__main__':
    main()
