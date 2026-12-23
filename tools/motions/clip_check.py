"""No bone passes through another bone while a muscle's Play runs (2026-12-19, the person: "some animations like
the fingers are clipping with each other").

For every muscle in every content/<layer>/motions.json, and every group of muscles that has a Play of its own there
("plays", tools/motions/groups.py), the bones are turned the way js/muscle_motion.js turns them
(its motions in joint order, furthest out first; angle = (from + (to - from) * t) * scale) at t = 0, 0.1 .. 1. At each
step, for each moved bone and each other bone whose boxes meet, the moved bone's surface points that lie inside the
other bone are found and their depth measured. Bones already touching at rest (joint surfaces) may keep that overlap;
a pair fails when its depth grows more than TOL past its depth at rest.

usage: python3 tools/motions/clip_check.py [layer ...] [--muscle ID,ID]    last line: "CLIP CHECK: PASS|FAIL"
       python3 tools/motions/clip_check.py --joints [ID ...]    (2026-12-23) the joints' own movements, the buttons on the
           joints' cards (content/joints.json), each with what goes along with it; all 333 take about a quarter of an hour
"""
import json, sys, os, logging, multiprocessing, re
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')   # (small matrices: more threads only wait for one another)
logging.getLogger("trimesh").setLevel(logging.ERROR)
import numpy as np, trimesh
from scipy.spatial import cKDTree

ROOT = os.environ.get('SITE') or os.path.join(os.path.dirname(__file__), '..', '..')
# bones that meet at a joint: the models have no joint cartilage, and a rigid turn slides the surfaces a little past
# each other where the living joint glides; up to 1.5 mm, inside the joint, is not seen
TOL = float(os.environ.get("TOL", "0.0015"))
GAP = 0.0003  # bones apart at rest
STEPS = 10
GLBS = ['models/upper_limb/upper_limb_full.glb', 'models/lower_limb/lower_limb_full.glb',
        'models/vertebral_column/vertebral_column_full.glb', 'models/thorax/thorax_full.glb',
        'models/pelvis/pelvis_full.glb', 'models/skull_full.glb']


def load_bones(twins=False):
    """every bone where it lies at rest. twins: with the left arm's, the right one's mirror images (js/joined.js makes them
    for the back's left muscles; registry "bones_mirror")"""
    out, right = {}, []
    for f in GLBS:
        s = trimesh.load(os.path.join(ROOT, f))
        for n in s.graph.nodes_geometry:
            T, g = s.graph[n]
            m = s.geometry[g].copy(); m.apply_transform(T)
            out[n] = m
            if f == GLBS[0] and n.endswith('_r'): right.append(n)
    for n in right if twins else []:
        k = n[:-2] + '_l'
        if k in out: continue
        out[k] = out[n].copy(); out[k].apply_transform(np.diag([-1.0, 1, 1, 1])); out[k].metadata['twin'] = True
    return out


def rot(p, axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    R = trimesh.transformations.rotation_matrix(np.radians(deg), a, p)
    return R


def plan(data, motions, t, scale):
    """bone id -> 4x4 at t, the engine's way"""
    ms = [dict(id=x, **data['motions'][x]) for x in motions if x in data['motions']]
    ms = [m for m in ms if m.get('joint') in data.get('joints', {}) and m.get('kind') != 'contract']
    ms.sort(key=lambda m: m.get('order', data['joints'][m['joint']].get('order', 0)))
    out = {}
    for m in ms:
        j = data['joints'][m['joint']]
        at = (m.get('from', 0) + (m.get('to', 0) - m.get('from', 0)) * t) * scale
        if m.get('slide'):
            M = trimesh.transformations.translation_matrix(np.asarray(m['slide']) * at)
        else:
            M = rot(np.asarray(m.get('pivot') or j['pivot']), m.get('axis') or j['axis'], at)
        for b in carried(m, j):
            out[b] = M @ out[b] if b in out else M
    return out


class Probe:
    def __init__(self, bones):
        self.bones = bones
        self.pts = {}
        rng = np.random.default_rng(1)
        for k, m in bones.items():
            s, _ = trimesh.sample.sample_surface_even(m, 400, seed=1) if len(m.faces) else (np.zeros((0, 3)), None)
            self.pts[k] = np.vstack([m.vertices, s])

    def near(self, a, b, within=0.002):
        """do a and b meet at rest (a joint: closer than `within`)?"""
        B = self.bones[b]; lo, hi = B.bounds
        P = self.pts[a]; P = P[np.all((P >= lo - within) & (P <= hi + within), axis=1)]
        if not len(P): return False
        _, d, _ = trimesh.proximity.closest_point(B, P)
        return bool(d.min() < within)

    def depth(self, a, Ta, b, Tb):
        """deepest point of bone a (moved by Ta) inside bone b (moved by Tb)"""
        P = trimesh.transform_points(self.pts[a], np.linalg.inv(Tb) @ Ta)
        B = self.bones[b]
        lo, hi = B.bounds
        P = P[np.all((P >= lo) & (P <= hi), axis=1)]
        if not len(P): return 0.0
        ins = B.contains(P)
        if not ins.any(): return 0.0
        _, d, _ = trimesh.proximity.closest_point(B, P[ins])
        return float(d.max())


STERNUM = ['manubrium', 'sternum_body', 'xiphoid_process']


class Cartilages:
    """the costal cartilages bend between their rib, the sternum (ribs 1-7) and from the 6th the cartilage above the way
    js/muscle_motion.js bends them: each point follows its three nearest of those bones, weighted by 1/d^4 (on a
    bone, within 2.5 mm: that bone alone); the cartilage above's share is passed on by that one's own weights at the
    same point, so every point comes down to ribs and sternum"""
    def __init__(self, bones):
        self.bones, self.w, self._t = bones, {}, {}
        for k in bones:
            if re.match(r'cartilage\.costal_(\d+)_([rl])$', k):
                W = self.weights(k, bones[k].vertices)
                ids = sorted(W)
                self.w[k] = (ids, np.array([W[b] for b in ids]).T)

    def ids(self, k):
        r = re.match(r'cartilage\.costal_(\d+)_([rl])$', k); n = int(r.group(1))
        return [b for b in [f'rib_{n}_{r.group(2)}'] + (STERNUM if n <= 7 else []) + ([f'cartilage.costal_{n - 1}_{r.group(2)}'] if n >= 6 else [])
                if b in self.bones]

    def tree(self, b, k):
        """bone b's points near cartilage k (the engine's 3 cm box)"""
        if (b, k) not in self._t:
            lo, hi = self.bones[k].bounds - 0.03, self.bones[k].bounds + 0.03
            V = self.bones[b].vertices; V = V[np.all((V >= lo[0]) & (V <= hi[1]), axis=1)]
            self._t[(b, k)] = cKDTree(V) if len(V) else None
        return self._t[(b, k)]

    def weights(self, k, P, depth=0):
        """rigid bone -> weight of each point of P"""
        ids = self.ids(k)
        D = np.array([self.tree(b, k).query(P)[0] if self.tree(b, k) else np.full(len(P), np.inf) for b in ids]).T
        W = np.zeros_like(D)
        for i, row in enumerate(D):
            o = np.argsort(row)[:3]
            if row[o[0]] < 0.0025: W[i, o[0]] = 1; continue
            x = 1 / np.maximum(row[o], 0.002) ** 4; W[i, o] = x / x.sum()
        out = {}
        for j, b in enumerate(ids):
            if not W[:, j].any(): continue
            if b.startswith('cartilage.') and depth < 10:
                for c, u in self.weights(b, P, depth + 1).items(): out[c] = out.get(c, 0) + u * W[:, j]
            else: out[b] = out.get(b, 0) + W[:, j]
        return out

    def active(self, T):
        """the cartilages a plan bends"""
        return [k for k, (ids, W) in self.w.items() if k in T or any(b in T for b in ids)]

    def mesh(self, k, T):
        ids, W = self.w[k]
        m = self.bones[k]; I = np.eye(4)
        V = sum(W[:, [j]] * trimesh.transform_points(m.vertices, T.get(b, I)) for j, b in enumerate(ids))
        return trimesh.Trimesh(V, m.faces, process=False)


def depth_world(P, B):
    """deepest of the points P inside mesh B (both where they are drawn)"""
    lo, hi = B.bounds
    P = P[np.all((P >= lo) & (P <= hi), axis=1)]
    if not len(P): return 0.0
    ins = B.contains(P)
    if not ins.any(): return 0.0
    _, d, _ = trimesh.proximity.closest_point(B, P[ins])
    return float(d.max())


def boxes(bones, T):
    out = {}
    for k, m in bones.items():
        M = T.get(k)
        c = m.bounds if M is None else trimesh.transform_points(trimesh.bounds.corners(m.bounds), M)
        out[k] = (c.min(0), c.max(0))
    return out


def carried(m, j):
    """the bones a motion moves (js/muscle_motion.js moving(): the left arm goes with the trunk as the right one does)"""
    l = m.get('moving') or j.get('moving') or []
    return l + [t for t in (re.sub(r'_r$', '_l', b) for b in l) if t in TWINS and t not in l] if 'manubrium' in l else l


def worst_of(job):
    """what runs into what, and how far, while these motions of a layer play; None: nothing does"""
    layer, motions, sc = job
    data, bones, probe, cart, I = DATA[layer], BONES, PROBE, CART, np.eye(4)

    def rest_depth(a, b):
        k = (a, b)
        if k not in REST: REST[k] = (probe.depth(a, I, b, I), probe.near(a, b))
        return REST[k]

    worst = None
    for k in range(STEPS + 1):
        T = plan(data, motions, k / STEPS, sc)
        if not T: break
        near = [b for b in bones if b not in TWINS] if TWINS.isdisjoint(T) else list(bones)   # (the left arm is there only for the Plays that move it)
        bent = {c: cart.mesh(c, T) for c in cart.active(T)}
        bx = boxes({b: bones[b] for b in T if b in bones and b not in bent}, T)
        for c, m in bent.items(): bx[c] = (m.bounds[0], m.bounds[1])
        for a in list(T) + [c for c in bent if c not in T]:
            if a not in bones: continue
            for b in near:
                if b == a: continue
                Tb = T.get(b, I)
                if a not in bent and b not in bent and b in T and np.allclose(T[b], T[a], atol=1e-9): continue
                lo1, hi1 = bx[a]; lo2, hi2 = bx[b] if b in bx else REST_BOX[b]
                if np.any(lo1 > hi2) or np.any(lo2 > hi1): continue
                r0, joint = rest_depth(a, b)
                # bones that meet at rest (a joint's surfaces) may slide up to TOL deeper; bones apart at rest
                # (two fingers, a bone and the ribs) must not meet by more than GAP
                if a in bent or b in bent:
                    Pa = bent[a].vertices if a in bent else trimesh.transform_points(probe.pts[a], T.get(a, I))
                    if b in bent: d = depth_world(Pa, bent[b]) - r0
                    else: d = depth_world(trimesh.transform_points(Pa, np.linalg.inv(Tb)), bones[b]) - r0  # (b's own mesh: its ray cache kept)
                else:
                    d = probe.depth(a, T[a], b, Tb) - r0
                if d > (TOL if joint else GAP) and (worst is None or d > worst[0]): worst = (d, a, b, k / STEPS)
    return worst and '%s goes %.1f mm into %s at t=%.1f' % (worst[1], worst[0] * 1000, worst[2], worst[3])


BONES, TWINS, PROBE, CART, REST_BOX, DATA, REST = {}, set(), None, None, {}, {}, {}


def main():
    global PROBE, CART
    args, only = sys.argv[1:], None
    if '--muscle' in args:
        i = args.index('--muscle'); only = set(args[i + 1].split(',')); args = args[:i] + args[i + 2:]
    joints = '--joints' in args
    layers = [] if joints else args or ['lower_limb_muscles', 'upper_limb_muscles', 'neck_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles']
    BONES.update(load_bones(twins=True))
    TWINS.update(b for b, m in BONES.items() if m.metadata.get('twin'))
    PROBE, CART = Probe(BONES), Cartilages(BONES)
    REST_BOX.update(boxes(BONES, {}))
    todo = []
    for layer in layers:
        DATA[layer] = data = json.load(open(os.path.join(ROOT, 'content', layer, 'motions.json')))
        plays = {mid: (l, [mid]) for mid, l in data.get('muscles', {}).items()}
        plays |= {g: (p['motions'], p['acting']) for g, p in (data.get('plays') or {}).items()}
        for mid in sorted(plays):
            if only and mid not in only: continue
            motions, acting = plays[mid]
            sc = [data['scale'][m] for m in acting if (data.get('scale') or {}).get(m)]
            todo.append((layer, mid, (layer, tuple(motions), min(sc or [1]))))
    if joints:
        DATA['joints'] = data = json.load(open(os.path.join(ROOT, 'content/joints.json')))
        names, ms = [a for a in args if a != '--joints'], data['motions']
        for k in names or [k for k, m in ms.items() if m['kind'] not in ('follow', 'posture')]:
            todo.append(('joints', k, ('joints', (*ms[k].get('with', []), k), 1)))   # (js/joint_motion.js: what goes along first)
    # a muscle of the trunk takes a minute or more: as many side by side as there are cores (JOBS=n: n of them)
    # (the same motions, the same result: worked out once)
    jobs = list(dict.fromkeys(job for *_, job in todo))
    n = min(int(os.environ.get('JOBS') or os.cpu_count() or 1), len(jobs)) or 1
    out, bad = {}, 0
    with multiprocessing.get_context('fork').Pool(n) as pool:
        got = zip(jobs, pool.imap(worst_of, jobs))
        for layer, mid, job in todo:
            while job not in out: done, msg = next(got); out[done] = msg
            if out[job]: bad += 1
            print('FAIL' if out[job] else 'ok  ', layer, mid, *([out[job]] if out[job] else []), flush=True)
    print('%d failing' % bad)
    print('CLIP CHECK: ' + ('FAIL' if bad else 'PASS'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
