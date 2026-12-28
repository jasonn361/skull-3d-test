"""The arm's bones with the wrist set right: models/upper_limb (all levels, the packed twins, the other arm's ghost), with
everything that is written down in places on these bones: landmarks, painted areas, drawn lines, the shapes for the spread.

    python3 tools/wrist/bones.py          (numpy, scipy, trimesh, embreex; node with meshoptimizer for the packed twins)

The moves are in moved.py. A bone moves stiff: its points, normals and triangles stay the same against each other, so the
painted areas (runs of triangles) need no change. What the light makes of a joint does: the baked shadows (_AUX x, y), the
distance to the next bone (_AUX z) and the wide normals (_SNORMAL, averaged over neighbours) are worked out before and after
the move, and the stored value gets the difference. Nothing happens on bones that stand right already.
"""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
import trimesh
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import moved as M  # noqa: E402
from glb_edit import Glb  # noqa: E402

D = os.path.join(ROOT, 'models', 'upper_limb')
VERSION = '2026-12-23.1'                                  # the model's own date: a note page drawn on the old hand keeps its picture
SMALL = {'distal_phalanx_hand_2_r', 'distal_phalanx_hand_3_r', 'distal_phalanx_hand_4_r', 'distal_phalanx_hand_5_r', 'lunate_r',
         'middle_phalanx_hand_5_r', 'pisiform_r', 'trapezoid_r', 'triquetrum_r'}      # (manifest: wide normals of these from the part alone)
RAYS = 512
FRONT = np.array([0.08101, 0.20394, 0.97563])               # out of the palm, square to the radius (real-wrists.npz, app/frame)
TUBERCLE = (-0.27998, 0.85737, 0.03483)                    # where the three real wrists have it, on the bone set right


def turn(P, part):
    return np.asarray(P, float) @ M.matrix(part)[:3, :3].T


# ---- light ---------------------------------------------------------------------------------------------------------------
_k = np.arange(RAYS) + 0.5
_r = np.sqrt(_k / RAYS)
_f = _k * np.pi * (3 - np.sqrt(5))
LOCAL = np.stack([_r * np.cos(_f), _r * np.sin(_f), np.sqrt(1 - _r ** 2)], 1)


class Light:
    """shadows and distances among the bones of one level, as they stand"""

    def __init__(self, parts):
        self.names = list(parts)
        at = np.cumsum([0] + [len(p['P']) for p in parts.values()])
        V = np.concatenate([p['P'] for p in parts.values()]).astype(np.float32)
        T = np.concatenate([p['tri'].astype(int) + o for p, o in zip(parts.values(), at)])
        self.scene = rtcs.EmbreeScene()
        TriangleMesh(self.scene, V[T])
        self.parts = parts

    def open(self, P, N):
        """how much of the half sphere over each point is free within 12 mm, within 200 mm"""
        near, far = np.zeros(len(P)), np.zeros(len(P))
        for s in range(0, len(P), 4000):
            q = slice(s, s + 4000)
            p, n = P[q], N[q]
            t = np.cross(np.where(np.abs(n[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]]), n)
            t /= np.linalg.norm(t, axis=1)[:, None]
            b = np.cross(n, t)
            d = LOCAL[None, :, :1] * t[:, None] + LOCAL[None, :, 1:2] * b[:, None] + LOCAL[None, :, 2:] * n[:, None]
            o = np.repeat((p + n * 2e-5)[:, None], RAYS, 1)
            h = np.asarray(self.scene.run(o.reshape(-1, 3).astype(np.float32), d.reshape(-1, 3).astype(np.float32), query='DISTANCE')).reshape(-1, RAYS)
            near[q], far[q] = (h > 0.012).mean(1), (h > 0.200).mean(1)
        return near, far


def curve(x):
    x = np.clip((x - 0.2) / 0.4, 0, 1)
    return x * x * (3 - 2 * x)


def border(P, name, solid):
    """distance to the nearest other bone (full level), 6 mm and more = 1"""
    out = np.full(len(P), 0.006)
    for k, m in solid.items():
        if k == name:
            continue
        lo, hi = m.bounds
        near = ((P > lo - 0.0061) & (P < hi + 0.0061)).all(1)
        if near.any():
            out[near] = np.minimum(out[near], trimesh.proximity.closest_point(m, P[near])[1])
    return out / 0.006


def wide(P, N, tree, PP, NN, reach):
    out = np.zeros_like(P)
    for i, nb in enumerate(tree.query_ball_point(P, reach)):
        nb = np.asarray(nb, int)
        w = np.exp(-((PP[nb] - P[i]) ** 2).sum(1) / (reach ** 2 / 2)) * ((NN[nb] @ N[i]) > 0)
        out[i] = (NN[nb] * w[:, None]).sum(0)
    n = np.linalg.norm(out, axis=1)
    out[n < 1e-12] = N[n < 1e-12]
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]


def models():
    files = {l: Glb(os.path.join(D, f'upper_limb_{l}.glb')) for l in ('low', 'medium', 'full')}
    old, new = {}, {}
    for l, g in files.items():
        old[l], new[l] = {}, {}
        for k, p in g.parts().items():
            P, N = p['POSITION'].astype(float), p['NORMAL'].astype(float)
            old[l][k] = {'P': P, 'N': N, 'tri': p['tri'].copy()}
            new[l][k] = {'P': M.moved(P, k), 'N': turn(N, k), 'tri': p['tri'].copy()}
    solid = [{k: trimesh.Trimesh(p['P'], p['tri'], process=False) for k, p in s['full'].items()} for s in (old, new)]
    big = [k for k in old['full'] if k not in SMALL]
    crowd = [(np.concatenate([s['full'][k]['P'] for k in big]), np.concatenate([s['full'][k]['N'] for k in big])) for s in (old, new)]
    trees = [cKDTree(c[0]) for c in crowd]
    wrist = np.array(M.MIDDLE)
    for l, g in files.items():
        light = [Light(old[l]), Light(new[l])]
        for k, p in g.parts().items():
            a, b = old[l][k], new[l][k]
            near = np.linalg.norm(a['P'] - wrist, axis=1) < 0.090
            if near.any():
                x0, y0 = light[0].open(a['P'][near], a['N'][near])
                x1, y1 = light[1].open(b['P'][near], b['N'][near])
                A = p['_AUX']
                A[near, 0] = np.clip(A[near, 0] + x1 - x0, 0, 1)
                A[near, 1] = np.clip(A[near, 1] + curve(y1) - curve(y0), 0, 1)
                A[near, 2] = border(b['P'][near], k, solid[1])
                if k in SMALL:
                    p['_SNORMAL'][:] = turn(p['_SNORMAL'], k)
                else:
                    S = wide(b['P'][near], b['N'][near], trees[1], *crowd[1], 0.010)
                    p['_SNORMAL'][near] = S
            elif k not in SMALL:
                p['_SNORMAL'][:] = turn(p['_SNORMAL'], k)
            p['POSITION'][:], p['NORMAL'][:] = b['P'], b['N']
        g.bounds()
        g.save()
    # the other arm: the low level in one mesh (mirrored by the page), with the outline of the trunk. Each of its points is a
    # point of a bone and goes with that bone.
    g = Glb(os.path.join(D, 'upper_limb_ghost.glb'))
    p = next(iter(g.parts().values()))
    names = list(old['low'])
    A = np.concatenate([old['low'][k]['P'] for k in names])
    B = np.concatenate([new['low'][k]['P'] for k in names])
    who = np.concatenate([np.full(len(old['low'][k]['P']), i) for i, k in enumerate(names)])
    P, N = p['POSITION'].astype(float), p['NORMAL'].astype(float)
    d, i = cKDTree(A).query(P)
    on = d < 2e-6
    print(f'ghost: {on.sum()} of {len(P)} points on the arm\'s bones ({len(A)} there), the others are the trunk (nearest {d[~on].min() * 1000:.1f} mm)')
    p['POSITION'][on] = B[i[on]]
    for j, k in enumerate(names):
        q = on & (who[i] == j)
        p['NORMAL'][q] = turn(N[q], k)
    g.bounds()
    g.save()
    pack = os.path.join(ROOT, 'tools', 'ethmoid_model', 'make_mo.mjs')
    subprocess.run(['node', pack, 'models/upper_limb/upper_limb', 'low,medium,full,ghost', 'Separate'], check=True, cwd=ROOT)
    return new


# ---- what is written down in places ------------------------------------------------------------------------------------------
def r(x, n):
    return [round(float(v), n) + 0.0 for v in x]


def dump(obj, path, **kw):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, **kw)


def anchors(rows, part):
    """painted areas: places and directions one after the other (x, y, z, nx, ny, nz)"""
    out = []
    for a in rows:
        q = np.array(a, float).reshape(-1, 6)
        out.append([v for p, n in zip(M.moved(q[:, :3], part), turn(q[:, 3:], part)) for v in (*r(p, 5), *r(n, 3))])
    return out


def write_landmarks(L, p):
    head = {k: v for k, v in L.items() if k != 'landmarks'}
    rows = [json.dumps(l, ensure_ascii=False) for l in L['landmarks']]
    out = ['{'] + [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in head.items()] + ['  "landmarks": ['] \
        + ['    ' + x + (',' if i < len(rows) - 1 else '') for i, x in enumerate(rows)] + ['  ]', '}']
    open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def landmarks():
    p = os.path.join(D, 'landmarks.json')
    L = json.load(open(p, encoding='utf-8'))
    where = {}
    for x in L['landmarks']:
        where[x['id']] = x['part']
        if M._name(x['part']) in M.FOREARM:
            continue
        x['p'], x['n'] = r(M.moved(x['p'], x['part']), 6), r(turn(x['n'], x['part']), 3)
    write_landmarks(L, p)
    p = os.path.join(D, 'landmark_regions.json')
    R = json.load(open(p, encoding='utf-8'))
    for k, m in R['marks'].items():
        part = where[k]
        if M._name(part) in M.FOREARM:
            continue
        if 'a' in m:
            m['a'] = anchors(m['a'], part)
        e = m.get('ellipse')
        if e:
            for q in e:
                if q == 'c':
                    e[q] = r(M.moved(e[q], part), 5)
                elif isinstance(e[q], list) and len(e[q]) == 3 and q in ('n', 'u', 'v', 'along'):
                    e[q] = r(turn(e[q], part), 3)
    dump(R, p, separators=(',', ':'))
    p = os.path.join(D, 'typical_area_patches.json')
    T = json.load(open(p, encoding='utf-8'))
    for m in T['marks'].values():
        if M._name(m['part']) in M.FOREARM:
            continue
        for q in ('n', 'along'):
            m[q] = r(turn(m[q], m['part']), 3)
        for l in ('full', 'medium', 'low'):
            v = np.array(m[l]['v'], float).reshape(-1, 3)
            m[l]['v'] = [x for row in M.moved(v, m['part']) for x in r(row, 6)]
    dump(T, p, separators=(',', ':'))


def lines():
    p = os.path.join(D, 'baked_lines.json')
    B = json.load(open(p, encoding='utf-8'))
    for x in B['parts']:
        if M._name(x['id']) in M.FOREARM:
            continue
        x['edges'] = [[v for q in np.array(e, float).reshape(-1, 3) for v in r(M.moved(q, x['id']), 5)] for e in x['edges']]
    dump(B, p, separators=(',', ':'))


def tool(name, *path):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'tools', *path))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def joints():
    """the pieces of the spaces (carpal tunnel, snuffbox), painted where the bones now face each other (tools/joint_marks/build.py;
    the pieces away from the wrist come out as they are). The joint surfaces go with their bones: they are the ground of their
    cartilage, painted again by tools/cartilage/repaint.py once the sheets are fitted to the bones"""
    J, K = tool('joint_marks', 'joint_marks', 'build.py'), tool('joint_cards', 'joints', 'cards.py')
    rows = [J.build_region('upper_limb', J.ITEMS['upper_limb']),
            K.jm.build_region('upper_limb', {c: v[:3] for c, v in K.ITEMS['upper_limb'].items()})]
    p, q = os.path.join(D, 'landmarks.json'), os.path.join(D, 'landmark_regions.json')
    L, R = json.load(open(p, encoding='utf-8')), json.load(open(q, encoding='utf-8'))
    here = {x['id']: x for x in L['landmarks']}
    sheets = tool('joint_areas', 'cartilage', 'joint_areas.py').CARDS
    for recs, marks, _ in rows:
        for x in recs:
            k = x['id']
            if k.split('@')[0] in sheets:
                continue
            new = {f: v for f, v in marks[k].items() if f != 'c'}              # (its colour stays)
            old = R['marks'][k]
            if any(old[f] != v for f, v in new.items()):
                print(f"  painted again: {k} {old['mm2']} > {new['mm2']} mm2")
                here[k]['p'], here[k]['n'] = x['p'], x['n']
                old.update(new)
    write_landmarks(L, p)
    dump(R, q, separators=(',', ':'))


def tubercle():
    """The scaphoid's tubercle is the front of its lower end. On the bone that lay across it had been painted at the inner side
    of that end, 6.5 mm beside it: in the three real wrists, each scaphoid laid on the app's, the foremost point stands within
    1.5 mm of the app's own foremost point (TUBERCLE)."""
    J = tool('joint_marks_t', 'joint_marks', 'build.py')
    p, q = os.path.join(D, 'landmarks.json'), os.path.join(D, 'landmark_regions.json')
    L, R = json.load(open(p, encoding='utf-8')), json.load(open(q, encoding='utf-8'))
    m = J.part_mesh('scaphoid_r', 'full')
    top = m['v'][np.argmax(m['v'] @ FRONT)]
    c = np.array(TUBERCLE)
    assert np.linalg.norm(top - c) < 0.003, (top, c)
    mark = R['marks']['scaphoid.tubercle']
    for l in ('full', 'medium', 'low'):
        w = J.part_mesh('scaphoid_r', l)
        f = np.linalg.norm(w['v'] - c, axis=1) - 0.0052
        f[w['n'] @ FRONT < 0.1] = J.OUT
        mark[l] = J.region_from_field(w, f, soft_mm=0.5)
        if l == 'full':
            mark['mm2'] = round(J.region_area_mm2(w, f), 1)
            i = int(np.argmin(np.linalg.norm(w['v'] - c, axis=1)))
            at, n = w['v'][i], w['n'][i]
    mark['a'] = [[*r(at, 5), *r(n, 3)]]
    x = next(x for x in L['landmarks'] if x['id'] == 'scaphoid.tubercle')
    print(f"  painted again: scaphoid.tubercle, {np.linalg.norm(at - x['p']) * 1000:.1f} mm beside its old place, {mark['mm2']} mm2")
    x['p'], x['n'] = r(at, 6), r(n, 3)
    write_landmarks(L, p)
    dump(R, q, separators=(',', ':'))


def manifest(new):
    p = os.path.join(D, 'manifest.json')
    text = open(p, encoding='utf-8').read()
    X = json.loads(text)
    box = lambda P: {'min': r(P.min(0), 6), 'max': r(P.max(0), 6)}  # noqa: E731
    for x in X['parts']:
        P = new['full'][x['id']]['P']
        if M._name(x['id']) in M.FOREARM:
            continue
        x['bbox'] = box(P)
        x['center'] = r((P.min(0) + P.max(0)) / 2, 6)
    for l in ('low', 'medium', 'full'):
        X['levels'][l]['bbox'] = box(np.concatenate([q['P'] for q in new[l].values()]))
        X['levels'][l]['bytes'] = os.path.getsize(os.path.join(D, f'upper_limb_{l}.glb'))
    X['bbox'] = X['levels']['full']['bbox']
    X['ghost']['bytes'] = os.path.getsize(os.path.join(D, 'upper_limb_ghost.glb'))
    X['data_version'] = VERSION
    dump(X, p, **({'indent': 1} if text.startswith('{\n "') else {'indent': 2} if text.startswith('{\n  "') else {'separators': (',', ':')} if text.startswith('{"version":2') else {}))


if __name__ == '__main__':
    if M.is_set_right():
        sys.exit('the arm\'s bones stand right already: nothing done')
    new = models()
    landmarks()
    joints()
    tubercle()
    lines()
    manifest(new)
    subprocess.run(['node', os.path.join(HERE, 'solids.mjs')], check=True, cwd=ROOT)
    print('bones moved:', 'yes' if M.is_set_right() else 'NO')
