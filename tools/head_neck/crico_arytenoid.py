"""The posterior and the lateral cricoarytenoid on their cartilages.
The Z-Anatomy source draws both small muscles away from the larynx it draws beside them: the posterior one floats 5.6 mm behind
the cricoid and 4.3 mm off the arytenoid, the lateral one ends 1.7 mm behind the arytenoid, and the two meet at a point above and
behind the muscular process. VTT p. 193 (and the cards) have the posterior one run from the back of the cricoid's plate to the
muscular process of the arytenoid, and the lateral one from the upper border of the cricoid's arch to the front of that process.

Here both muscles keep their mesh and are carried to that place as a whole (PLACE: found once by a search over shift, turn and
size for the place where each touches both its cartilages and runs into nothing). Then they give way, smoothly (SOFT), where they
would still stand inside a cartilage or a neighbour; the deep face of the posterior one comes to lie on the plate, and the ends come
to lie on their cartilages (CLEAR).

The lower end of the palatopharyngeus filled the whole room between the plate and the wall of the throat, and ran 1.8 mm into the
cricoid. It belongs to that wall (the pharynx' inner, lengthwise layer, VTT p. 188): there it now lies on the inferior constrictor,
over the posterior cricoarytenoid (SHARE, CORNER, REACH). Higher up it is as the atlas has it.

The cartilages of the two sides mirror each other (to 0.04 mm): the fit is made on the right side, the left one is its mirror image.
The shape is read from git (SOURCE), so the tool can run again at any time; the cartilages and the muscles beside are read from the
models as they are.

    /tmp/v/bin/python tools/head_neck/crico_arytenoid.py [--check]      (numpy, scipy, trimesh, embreex)
then  WORK=<any folder> python tools/soft_landmarks/build.py neck_muscles --only <the two muscles' four ids>,muscle.palatopharyngeus_r:insertion,muscle.palatopharyngeus_l:insertion
and   python tools/motions/carry.py      (the lateral one's Play knows the places where it touches)
--check writes nothing and exits 1 when the stored models are not what the tool makes."""
import json, os, subprocess, sys, tempfile
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'trunk_muscles'))
import intersections as IX  # noqa: E402
from sps_ribs import shade, spots  # noqa: E402

SOURCE = 'f31aa85'
DIR = 'models/neck_muscles'; LEVELS = ('full', 'medium', 'low'); LONG = 'palatopharyngeus'
PART = {'posterior': 'muscle.posterior_crico_arytenoid_', 'lateral': 'muscle.lateral_crico_arytenoid_', LONG: 'muscle.palatopharyngeus_'}; NAMES = tuple(PART)
BEHIND = ('models/skull_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb', 'models/thorax/thorax_{level}.glb', 'models/upper_limb/upper_limb_{level}.glb')      # they shade the neck muscles (tools/muscles/regions/neck_muscle.py)
CARTILAGES = 'models/larynx_cartilages/cartilages_full.glb'; MUSCLES = DIR + '/muscles_full.glb'
CRICOID, ARYTENOID, THYROID = 'larynx.cricoid_cartilage', 'larynx.arytenoid_cartilage_r', 'larynx.thyroid_cartilage'
# mm, right side: shift, turn (radians about x, y, z through the muscle's middle), size
PLACE = {'posterior': ((0.36, -4.83, 6.07), (0, 0, 0), 1.0),
         'lateral': ((0.32, -3.35, 5.83), (-0.058, 0.010, -0.102), 0.92)}
THROAT = 'muscle.inferior_pharyngeal_constrictor_r'
BESIDE = ('muscle.thyro_arytenoid_r', 'muscle.cricothyroid_r', 'muscle.transverse_arytenoid')      # what else the two lie against
CLEAR = 0.12                             # mm a muscle keeps from a cartilage or a neighbour
SHARE = 0.6                              # of the room between the plate and the wall of the throat for the posterior one, the rest for the palatopharyngeus
CORNER = (1465.0, 1471.0, 0.14)          # mm, mm, share of the angle: its outer corner is drawn in below the first height, not at all above the second
REACH = (1474.0, 1492.0)                 # mm: the palatopharyngeus gives way below the first height, not at all above the second
SOFT, WIDE = 1.6, 2.6                    # mm: how far a push at one point carries its surroundings along (the small muscles; the two sheets round the ring)
PLATE = 1473.2                           # mm: up to this height the deep face of the posterior one lies on the plate, above it runs free to the process
AXIS = np.array([0, 0, 10.5])            # the upright axis of the ring (x, z; mm)


def points(d):
    return np.asarray(d['POSITION'], float) * 1000


def faces(d):
    return np.asarray(d['indices']).reshape(-1, 3)


def model(path):
    return IX.parts_of(*IX.read_glb(os.path.join(ROOT, path)))


def solid(d):
    """a part as one closed surface (mm)"""
    return trimesh.Trimesh(points(d), faces(d), process=True)


def source(level):
    """both sides of the three muscles as the atlas build left them"""
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(raw); f.flush(); P = IX.parts_of(*IX.read_glb(f.name))
    return {(n, s): P[PART[n] + s] for n in NAMES for s in 'rl'}


class Wall:
    """a part as one closed surface (mm): how far points stand outside it (inside: less than 0), and the way out of it"""
    def __init__(self, v, f):
        self.mesh = trimesh.Trimesh(v, f, process=True); self.lo, self.hi = self.mesh.bounds

    def __call__(self, p, reach=2.0):
        """for the points within `reach` of its box; the others count as far away"""
        far = np.full(len(p), 99.0); way = np.zeros((len(p), 3)); k = np.where(((p > self.lo - reach) & (p < self.hi + reach)).all(1))[0]
        if len(k):
            q, d, i = trimesh.proximity.closest_point(self.mesh, p[k]); n = self.mesh.face_normals[i]; s = np.where(((p[k] - q) * n).sum(1) >= 0, 1.0, -1.0)
            far[k] = s * d; way[k] = np.where((d > 1e-6)[:, None], (p[k] - q) * s[:, None] / np.maximum(d, 1e-9)[:, None], n)
        return far, way


def carried(name, p, middle):
    if name not in PLACE:
        return p
    shift, turn, size = PLACE[name]; return Rotation.from_rotvec(turn).apply(p - middle) * size + middle + shift


def blurred(p, reach):
    """a function that smooths values given at the points p over their surroundings"""
    near = cKDTree(p).query_ball_point(p, 2.5 * reach); W = []
    for i, j in enumerate(near):
        w = np.exp(-((p[j] - p[i]) ** 2).sum(1) / (2 * reach ** 2)); W.append((np.asarray(j), w / w.sum()))
    return lambda x: np.array([w @ x[j] for j, w in W])


def settled(p, walls, ends, lies=None, rounds=40):
    """the points p give way smoothly until they stand CLEAR of the walls, first in wide moves, then in narrower ones; ends: (wall,
    points) whose nearest point comes to CLEAR of that wall; lies: (wall, points) that all come down to CLEAR of it"""
    p = p.copy(); wide, narrow = blurred(p, SOFT), blurred(p, SOFT / 2)
    for i in range(rounds):
        move = np.zeros_like(p)
        for w in walls:
            d, way = w(p); k = d < CLEAR; move[k] += (CLEAR - d[k])[:, None] * way[k]
        if lies and i < rounds / 2:
            w, k = lies; d, way = w(p[k]); up = np.clip(d - CLEAR, 0, 0.6); up[up < 0.05] = 0; move[k] -= 0.6 * up[:, None] * way
        for w, k in ends:
            d, way = w(p[k], 9.0); gap = d.min() - CLEAR
            if gap > 0.03:
                move[k] -= gap * way
        p += 1.3 * (wide if i < rounds / 2 else narrow)(move)
    return p


def eased(y, whole, none):
    """1 up to the first height, 0 from the second on, softly in between"""
    x = np.clip((none - y) / (none - whole), 0, 1); return x * x * (3 - 2 * x)


def turned(p):
    """angle round the ring's upright axis (0 straight behind, towards the right side), height, radius"""
    x, z = -p[:, 0], AXIS[2] - p[:, 2]; return np.arctan2(x, z), p[:, 1], np.hypot(x, z)


def back(a, y, r):
    return np.stack([-r * np.sin(a), y, AXIS[2] - r * np.cos(a)], 1)


def met(mesh, a, y, last=False):
    """the radius at which a line straight out from the axis first (last) meets a surface; not a number where it does not"""
    o = np.stack([0 * a, y, 0 * a + AXIS[2]], 1); loc, i, _ = mesh.ray.intersects_location(o, np.stack([-np.sin(a), 0 * a, -np.cos(a)], 1), multiple_hits=True)
    out = np.full(len(a), -np.inf if last else np.inf); (np.maximum if last else np.minimum).at(out, i, np.linalg.norm(loc - o[i], axis=1)); out[~np.isfinite(out)] = np.nan; return out


def enough(p, lack, rounds=12):
    """a smooth push that makes up for what lacks at each point"""
    soft = blurred(p, WIDE); lack = np.nan_to_num(lack); push = np.zeros(len(p))
    for _ in range(rounds):
        push += 1.5 * soft(np.clip(lack - push, 0, None))
    return push


def between(p, f, floor, roof, least=0.0):
    """a sheet round the axis is laid between a floor and a roof (radius at each point; not a number: none there): its inner face
    moves out to the floor, its outer face in to the roof, softly, and it is as thin as the room, but never under `least`"""
    a, y, r = turned(p); m = trimesh.Trimesh(p, f, process=True); lo, hi = met(m, a, y), met(m, a, y, True); lo = np.fmin(np.nan_to_num(lo, nan=1e9), r); hi = np.fmax(np.nan_to_num(hi, nan=-1e9), r)
    lift = enough(p, floor - lo); press = enough(p, hi + lift - roof); thick = hi - lo; share = np.where(thick > 1e-6, (r - lo) / np.maximum(thick, 1e-6), 0)
    return back(a, y, r + lift - share * np.minimum(press, np.maximum(thick - least, 0)))


def lifted(p, f, under, below, rounds=6):
    """a light model has few points and long flat faces: the sheet p (faces f) moves away from the axis until no part of its faces below
    the height `below` stands in what lies under it (closed surfaces)"""
    p = p.copy()
    for _ in range(rounds):
        x, _ = spots(p, f, 0.4); x = x[x[:, 1] < below]; d = np.min([Wall(m.vertices, m.faces)(x, 0.5)[0] for m in under], axis=0); k = d < CLEAR / 2
        if not k.any() or d.min() > 0:
            break
        a, y, r = turned(p); near = cKDTree(x[k]).query_ball_point(p, 2.0); need = CLEAR / 2 - d[k]; p = back(a, y, r + np.array([need[j].max() if j else 0.0 for j in near]))
    return p


def moved():
    """the new points of all six at every level (m), and what was measured on the way"""
    C, M = model(CARTILAGES), model(MUSCLES); wall = {k: Wall(points(d), faces(d)) for k, d in [*((k, C[k]) for k in (CRICOID, ARYTENOID, THYROID)), *((k, M[k]) for k in (*BESIDE, THROAT))]}
    S = {level: source(level) for level in LEVELS}; field, seen = {}, {}; ring, tube = wall[CRICOID].mesh, wall[THROAT].mesh

    def kept(name, was, now, middle):
        field[name] = (cKDTree(was), now - carried(name, was, middle), middle); return Wall(now, faces(S['full'][name, 'r']))
    # the posterior one: onto the plate, with its share of the room between the plate and the wall of the throat
    d = S['full']['posterior', 'r']; f = faces(d); v = points(d); middle = v.mean(0); p = carried('posterior', v, middle); walls = [wall[k] for k in (CRICOID, ARYTENOID, THYROID, *BESIDE)]
    to = AXIS - p; to[:, 1] = 0; deep = (np.asarray(d['NORMAL'], float) * to).sum(1) / np.linalg.norm(to, axis=1) > 0.35; low = p[:, 1] < PLATE
    q = settled(p, walls, [(wall[ARYTENOID], np.where(p[:, 1] > 1473.9)[0])], (wall[CRICOID], np.where(deep & low)[0]))
    a, y, r = turned(q); plate = met(ring, a, y, True); q = between(q, f, np.full(len(q), np.nan), plate + CLEAR + SHARE * (met(tube, a, y) - plate - 3 * CLEAR), 0.5)
    seen['deep face over the plate, mm (least, half, 90 %, most)'] = np.percentile(wall[CRICOID](q[deep & (q[:, 1] < PLATE)])[0], [0, 50, 90, 100]).round(2).tolist()
    behind = kept('posterior', v, q, middle); seen['posterior'] = (p, q)
    # the lateral one
    v = points(S['full']['lateral', 'r']); middle = v.mean(0); p = carried('lateral', v, middle)
    q = settled(p, [*walls, behind], [(wall[ARYTENOID], np.where((p[:, 2] < 7.0) & (p[:, 1] > 1474.0))[0]), (wall[CRICOID], np.where(p[:, 2] > 13.4)[0])])
    kept('lateral', v, q, middle); seen['lateral'] = (p, q)
    # the lower end of the palatopharyngeus: from the plate onto the wall of the throat, over the posterior one. Its outer corner lies
    # where that wall comes down to the ring and no room is left: it is drawn in round the ring
    v = points(S['full'][LONG, 'r']); f = faces(S['full'][LONG, 'r']); a, y, r = turned(v); p = back(a * (1 - CORNER[2] * eased(y, *CORNER[:2])), y, r)
    a, y, r = turned(p); g = eased(y, *REACH); floor = np.fmax(met(ring, a, y, True), met(behind.mesh, a, y, True)) + CLEAR; roof = met(tube, a, y) - CLEAR; floor[g == 0] = roof[g == 0] = np.nan
    q = p + g[:, None] * (between(p, f, floor, roof, 0.5) - p); kept(LONG, v, q, v.mean(0)); seen[LONG] = (v, q)
    out = {}
    for level in LEVELS:
        for (name, side), d in S[level].items():
            flip = np.array([1, 1, 1] if side == 'r' else [-1, 1, 1]); v = points(d) * flip; tree, by, middle = field[name]
            r, i = tree.query(v, k=6); w = 1 / np.maximum(r, 1e-4) ** 2; give = (by[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
            out[level, name, side] = (carried(name, v, middle) + give) * flip / 1000
        if level != 'full':
            ring = solid(model(CARTILAGES.replace('full', level))[CRICOID])
            for side in 'rl':
                flip = np.array([1, 1, 1] if side == 'r' else [-1, 1, 1]); one, sheet = S[level]['posterior', side], S[level][LONG, side]; turn = (lambda f: f) if side == 'r' else (lambda f: f[:, ::-1])
                under = [ring, trimesh.Trimesh(out[level, 'posterior', side] * 1000 * flip, turn(faces(one)), process=True)]
                out[level, LONG, side] = lifted(out[level, LONG, side] * 1000 * flip, turn(faces(sheet)), under, REACH[0]) * flip / 1000
    return S, out, seen


def main():
    S, out, seen = moved()
    for k, x in seen.items():
        print(k + ':', x if isinstance(x, list) else 'gives way by %.1f mm (half of its points), %.1f (90 %%), %.1f (most)' % tuple(np.percentile(np.linalg.norm(x[1] - x[0], axis=1), [50, 90, 100])))
    if '--check' in sys.argv:
        bad = []
        for level in LEVELS:
            P = model(f'{DIR}/muscles_{level}.glb')
            bad += [f'{level} {n} {s}' for n in NAMES for s in 'rl' if np.abs(np.asarray(P[PART[n] + s]['POSITION'], float) - out[level, n, s]).max() > 2e-6]
        print('CRICOARYTENOID MUSCLES ON THEIR CARTILAGES:', 'PASS' if not bad else 'FAIL (' + ', '.join(bad) + ': run the tool)'); sys.exit(1 if bad else 0)
    B = IX.bake_module(); box = {}
    for level in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); put = {}
        for n in NAMES:
            for s in 'rl':
                pid = PART[n] + s; P[pid] = put[pid] = {**P[pid], 'POSITION': out[level, n, s]}      # (its tendon mark stays as it is now)
                if level == 'full':
                    box[pid] = out[level, n, s].min(0), out[level, n, s].max(0)
        shade(B, P, put, level, BEHIND); IX.write_glb(path, j, b, put); print(level, 'written')
    mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda x: [round(float(y), 6) for y in x]   # noqa: E731
    for p in man['parts']:
        if p['id'] in box:
            lo, hi = box[p['id']]; p['bbox'] = {'min': r6(lo), 'max': r6(hi)}; p['center'] = r6((lo + hi) / 2)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


if __name__ == '__main__':
    main()
