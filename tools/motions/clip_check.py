"""No bone passes through another bone while a muscle's Play runs (2026-12-19, the person: "some animations like
the fingers are clipping with each other").

For every muscle in every content/<layer>/motions.json, the bones are turned the way js/muscle_motion.js turns them
(its motions in joint order, furthest out first; angle = (from + (to - from) * t) * scale) at t = 0, 0.1 .. 1. At each
step, for each moved bone and each other bone whose boxes meet, the moved bone's surface points that lie inside the
other bone are found and their depth measured. Bones already touching at rest (joint surfaces) may keep that overlap;
a pair fails when its depth grows more than TOL past its depth at rest.

usage: python3 tools/motions/clip_check.py [layer ...] [--muscle ID,ID]    last line: "CLIP CHECK: PASS|FAIL"
"""
import json, sys, os, logging, re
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


def plan(data, mid, t, scale):
    """bone id -> 4x4 at t, the engine's way"""
    ms = [dict(id=x, **data['motions'][x]) for x in data['muscles'].get(mid, []) if x in data['motions']]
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
        for b in m.get('moving') or j.get('moving') or []:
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


def main():
    args = sys.argv[1:]
    only = None
    if '--muscle' in args:
        i = args.index('--muscle'); only = set(args[i + 1].split(',')); args = args[:i] + args[i + 2:]
    layers = args or ['lower_limb_muscles', 'upper_limb_muscles', 'neck_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles']
    bones = load_bones(twins=True)
    twins = {b for b, m in bones.items() if m.metadata.get('twin')}
    probe = Probe(bones)
    cart = Cartilages(bones)
    rest_box = boxes(bones, {})
    rest = {}
    I = np.eye(4)

    def rest_depth(a, b):
        k = (a, b)
        if k not in rest: rest[k] = (probe.depth(a, I, b, I), probe.near(a, b))
        return rest[k]

    bad = 0; seen = {}
    for layer in layers:
        data = json.load(open(os.path.join(ROOT, 'content', layer, 'motions.json')))
        shard = os.environ.get('SHARD')  # i/n: every n-th muscle from the i-th (to run in parallel)
        for x, mid in enumerate(sorted(data.get('muscles', {}))):
            if only and mid not in only: continue
            if shard and x % int(shard.split('/')[1]) != int(shard.split('/')[0]): continue
            sc = (data.get('scale') or {}).get(mid, 1)
            key = (json.dumps(sorted(data['muscles'][mid])), sc)
            if key in seen:  # same motions, same result (the two sides share none; muscles with one action share it)
                if seen[key]: bad += 1; print('FAIL', layer, mid, seen[key])
                continue
            worst = None
            for k in range(STEPS + 1):
                T = plan(data, mid, k / STEPS, sc)
                if not T: break
                near = [b for b in bones if b not in twins] if twins.isdisjoint(T) else list(bones)   # (the left arm is there only for the Plays that move it)
                bent = {c: cart.mesh(c, T) for c in cart.active(T)}
                world = lambda x: bent[x] if x in bent else None
                bx = boxes({b: bones[b] for b in T if b in bones and b not in bent}, T)
                for c, m in bent.items(): bx[c] = (m.bounds[0], m.bounds[1])
                for a in list(T) + [c for c in bent if c not in T]:
                    if a not in bones: continue
                    for b in near:
                        if b == a: continue
                        Tb = T.get(b, I)
                        if a not in bent and b not in bent and b in T and np.allclose(T[b], T[a], atol=1e-9): continue
                        lo1, hi1 = bx[a]; lo2, hi2 = bx[b] if b in bx else rest_box[b]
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
            msg = None
            if worst: msg = '%s goes %.1f mm into %s at t=%.1f' % (worst[1], worst[0] * 1000, worst[2], worst[3])
            seen[key] = msg
            if msg: bad += 1; print('FAIL', layer, mid, msg)
            else: print('ok  ', layer, mid)
    print('%d failing' % bad)
    print('CLIP CHECK: ' + ('FAIL' if bad else 'PASS'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
