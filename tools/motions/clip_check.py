"""No bone passes through another bone while a muscle's Play runs (2026-12-19, the person: "some animations like
the fingers are clipping with each other").

For every muscle in every content/<layer>/motions.json, the bones are turned the way js/muscle_motion.js turns them
(its motions in joint order, furthest out first; angle = (from + (to - from) * t) * scale) at t = 0, 0.1 .. 1. At each
step, for each moved bone and each other bone whose boxes meet, the moved bone's surface points that lie inside the
other bone are found and their depth measured. Bones already touching at rest (joint surfaces) may keep that overlap;
a pair fails when its depth grows more than TOL past its depth at rest.

usage: python3 tools/motions/clip_check.py [layer ...] [--muscle ID]    last line: "CLIP CHECK: PASS|FAIL"
"""
import json, sys, os, logging
logging.getLogger("trimesh").setLevel(logging.ERROR)
import numpy as np, trimesh

ROOT = os.environ.get('SITE') or os.path.join(os.path.dirname(__file__), '..', '..')
# bones that meet at a joint: the models have no joint cartilage, and a rigid turn slides the surfaces a little past
# each other where the living joint glides; up to 1.5 mm, inside the joint, is not seen
TOL = float(os.environ.get("TOL", "0.0015"))
GAP = 0.0003  # bones apart at rest
STEPS = 10
GLBS = ['models/upper_limb/upper_limb_full.glb', 'models/lower_limb/lower_limb_full.glb',
        'models/vertebral_column/vertebral_column_full.glb', 'models/thorax/thorax_full.glb',
        'models/pelvis/pelvis_full.glb', 'models/skull_full.glb']


def load_bones():
    out = {}
    for f in GLBS:
        s = trimesh.load(os.path.join(ROOT, f))
        for n in s.graph.nodes_geometry:
            T, g = s.graph[n]
            m = s.geometry[g].copy(); m.apply_transform(T)
            out[n] = m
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
        i = args.index('--muscle'); only = args[i + 1]; args = args[:i] + args[i + 2:]
    layers = args or ['lower_limb_muscles', 'upper_limb_muscles', 'neck_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles']
    bones = load_bones()
    probe = Probe(bones)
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
        for mid in sorted(data.get('muscles', {})):
            if only and mid != only: continue
            sc = (data.get('scale') or {}).get(mid, 1)
            key = (json.dumps(sorted(data['muscles'][mid])), sc)
            if key in seen:  # same motions, same result (the two sides share none; muscles with one action share it)
                if seen[key]: bad += 1; print('FAIL', layer, mid, seen[key])
                continue
            worst = None
            for k in range(STEPS + 1):
                T = plan(data, mid, k / STEPS, sc)
                if not T: break
                bx = boxes({b: bones[b] for b in T if b in bones}, T)
                for a in T:
                    if a not in bones: continue
                    for b in bones:
                        if b == a: continue
                        Tb = T.get(b, I)
                        if b in T and np.allclose(T[b], T[a], atol=1e-9): continue
                        lo1, hi1 = bx[a]; lo2, hi2 = bx[b] if b in bx else rest_box[b]
                        if np.any(lo1 > hi2) or np.any(lo2 > hi1): continue
                        r0, joint = rest_depth(a, b)
                        # bones that meet at rest (a joint's surfaces) may slide up to TOL deeper; bones apart at rest
                        # (two fingers, a bone and the ribs) must not meet by more than GAP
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
