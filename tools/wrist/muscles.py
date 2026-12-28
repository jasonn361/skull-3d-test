"""The arm's muscles and tendons with the wrist set right: models/upper_limb_muscles at every level, with the places that are
written down on them (landmarks, painted areas, crease lines, the lower piece of the palmaris longus, the Play shapes of the
palmaris brevis). After bones.py, before tools/sheets/build.py arm, which lays the straps and the sheet of the palm anew.

    python3 -I tools/wrist/muscles.py          (numpy, scipy, trimesh, embreex, shapely, manifold3d, mapbox_earcut)

How a tendon leaves the forearm (heights in mm along the radius above the old middle of the capitate, as in moved.py):

* What lies in the hand goes with the hand. So do the muscles of the thumb and of the little finger, but for what is fixed to the
  pisiform: abductor digiti minimi and flexor carpi ulnaris follow that bone at their end there.
* The flexor tendons cross the pronator quadratus freely and are held only by the tunnel. They go over by degrees from 50 above
  to 5 below: of all ways tried this one bends the five muscles least, no more than they were bent before.
* The extensor tendons lie in the grooves of the radius to its very end: 17 above to 10 below; the two of the first compartment
  17 above to 6 below, where the thumb begins.
* The long flexor of the thumb would run into the tubercle of the scaphoid, which now stands where it belongs. The tendon
  passes it on the side of the little finger: a step of 3.5 mm there (STEP).
* The short abductor of the thumb arises from that tubercle. Its upper end hung down behind the trapezium to the bone that lay
  there; it is brought up to the front of the tubercle (ORIGIN) and laid on it (`cleared`).

An edge that would cut the bend is split (BEND). Normals turn as far as the surface under them turned; what moved bodily keeps its
shading, the others get their shadows again with the bones where they are now (tools/outward/turn.py bake).
"""
import base64
import importlib.util
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'sheets')]
import trimesh  # noqa: E402
import moved as M  # noqa: E402

_s = importlib.util.spec_from_file_location('sheets_build', os.path.join(ROOT, 'tools', 'sheets', 'build.py'))
S = importlib.util.module_from_spec(_s)
_s.loader.exec_module(S)

VERSION = '2026-12-23.1'                                  # (also how this file knows that the muscles were moved)
MM = 0.001
FOLDER = os.path.join(ROOT, 'models', 'upper_limb_muscles')
DRAPE = os.path.join(ROOT, 'content', 'drape', 'palmaris_brevis.json')
UP = np.array(M.ALONG) / np.linalg.norm(M.ALONG)
HAND = np.array(M.HAND) * MM
PISI = np.array(M.NEAR['pisiform'][2]) * MM
AXES = np.array([[0.98592, -0.16006, -0.0484], [0.14629, 0.96581, -0.21404], [0.08101, 0.20394, 0.97563]])      # toward the little finger, up the radius, out of the palm
m = lambda *names: [f'muscle.{n}_r' for n in names]       # noqa: E731
FLEXORS = m('flexor_carpi_radialis', 'palmaris_longus', 'flexor_digitorum_superficialis', 'flexor_digitorum_profundus', 'flexor_pollicis_longus')
EXTENSORS = m('extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_digitorum', 'extensor_digiti_minimi', 'extensor_carpi_ulnaris', 'extensor_indicis', 'extensor_pollicis_longus')
FIRST = m('extensor_pollicis_brevis', 'abductor_pollicis_longus')
IN_HAND = m('abductor_pollicis_brevis', 'opponens_pollicis', 'flexor_pollicis_brevis', 'adductor_pollicis', 'flexor_digiti_minimi_brevis_hand', 'opponens_digiti_minimi', 'lumbricals_hand', 'palmar_interossei', 'dorsal_interossei_hand', 'palmaris_brevis', 'palmar_aponeurosis')
STRAPS = m('flexor_retinaculum_hand', 'extensor_retinaculum_hand')            # (laid anew by tools/sheets/build.py)
FCU, ADM, FPL, APB = m('flexor_carpi_ulnaris', 'abductor_digiti_minimi_hand', 'flexor_pollicis_longus', 'abductor_pollicis_brevis')
STAYS = m('brachioradialis', 'pronator_quadratus')
OVER = {**dict.fromkeys(FLEXORS, (50, -5)), **dict.fromkeys(EXTENSORS, (17, -10)), **dict.fromkeys(FIRST, (17, -6)), **dict.fromkeys(STRAPS, (17, -10)), FCU: (42, 6)}
STEP = dict(at=6, above=20, below=8, far=3.5 * MM, toward=25)                 # degrees from the little finger toward the palm
ORIGIN = dict(at=(-18.6, 7.2, 17.2), size=0.75, reach=11 * MM, touch=0.5 * MM)      # the middle of the abductor's end there, mm in AXES from moved.MIDDLE; the end's own size
BEND = {'full': 0.3 * MM, 'medium': 0.5 * MM, 'low': 1.0 * MM}                # how far an edge may stand off the bend


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def height(P):
    return (np.asarray(P, float) - M.MIDDLE) @ UP / MM


def closest(mesh, P):
    return trimesh.proximity.closest_point(mesh, P)


class Way:
    """how far each place of a part moves"""

    def __init__(self, was):
        self.was = was                                    # the bones where they stood: trimesh by name (full level)

    def beside_pisiform(self, P):
        """0 on the pisiform, 1 on the hamate and the fifth metacarpal"""
        a, b = closest(self.was['pisiform_r'], P)[1], np.minimum(closest(self.was['hamate_r'], P)[1], closest(self.was['metacarpal_5_r'], P)[1])
        return ease(a / np.maximum(a + b, 1e-9))[:, None]

    def __call__(self, pid, P):
        P = np.asarray(P, float)
        y = height(P)
        out = np.zeros_like(P)
        if pid in IN_HAND:
            return out + HAND
        if pid == ADM:
            near = closest(self.was['pisiform_r'], P)[1]
            return HAND + (1 - ease(near / (20 * MM)))[:, None] * (PISI - HAND)
        if pid not in OVER:
            return out
        a, b = OVER[pid]
        w = ease((a - y) / (a - b))[:, None]
        if pid == FCU:
            k = w[:, 0] > 0
            s = self.beside_pisiform(P[k])
            out[k] = w[k] * ((1 - s) * PISI + s * HAND)
            return out
        out = w * HAND
        if pid == FPL:
            t = np.radians(STEP['toward'])
            z = height(P + out) - STEP['at']
            out += (STEP['far'] * np.exp(-(z / np.where(z > 0, STEP['above'], STEP['below'])) ** 2))[:, None] * (np.cos(t) * AXES[0] + np.sin(t) * AXES[2])
        return out


def cleared(P, F, solid, gap, reach, rounds=60):
    """pushes the points of a soft part out of a bone, the neighbours within `reach` along by degrees"""
    P = P.copy()
    lo, hi = solid.bounds
    for _ in range(rounds):
        k = np.nonzero(((P > lo - gap) & (P < hi + gap)).all(1))[0]
        if not len(k):
            return P
        q, d, tri = closest(solid, P[k])
        inside = solid.contains(P[k])
        need = np.where(inside, d + gap, gap - d)
        way = np.where(inside[:, None], q - P[k], P[k] - q) / np.maximum(d, 1e-9)[:, None]
        way = np.where((d < 1e-6)[:, None], solid.face_normals[tri], way)
        bad = need > 0.02 * MM
        if not bad.any():
            return P
        c, v = P[k[bad]], way[bad] * need[bad][:, None]
        near = cKDTree(c).query_ball_point(P, reach)
        for i, nb in enumerate(near):
            if nb:
                g = np.exp(-((c[nb] - P[i]) ** 2).sum(1) / (reach / 2.2) ** 2)
                w = g * np.linalg.norm(v[nb], axis=1)
                j = int(np.argmax(w))
                P[i] = P[i] + 0.6 * g[j] * v[nb[j]]
    return P


def turned(d, new):
    """the part's points at their new places; both kinds of normals turn as the surface under them turned"""
    B, f = S.turn.B, d['indices']
    old = d['POSITION'].astype(float)
    a, b = (B['vertex_normals'](v, f) for v in (old, new))
    for key, x, y in (('NORMAL', a[0], b[0]), ('_SNORMAL', B['shape_normals'](old, *a), B['shape_normals'](new, *b))):
        k = np.linalg.norm(y - x, axis=1) > 1e-6
        n = d[key].astype(float)
        n[k] = S.unit(n[k] + y[k] - x[k])
        d[key] = n.astype(np.float32)
    d['POSITION'] = new.astype(np.float32)


def main():
    p = os.path.join(FOLDER, 'manifest.json')
    if json.load(open(p, encoding='utf-8'))['data_version'] >= VERSION:   # (a later release may have raised it)
        sys.exit('the arm\'s muscles were moved before: nothing done')
    if not M.is_set_right():
        sys.exit('bones.py first')
    marks = {k: S.Marks(os.path.join(ROOT, 'models', f'upper_limb_{k}')) for k in S.LAYERS}
    L = {lv: S.Level('upper_limb', lv, marks) for lv in S.LEVELS}
    solid = {lv: {k: trimesh.Trimesh(v, f, process=True) for k, (v, f) in L[lv].bones.items()} for lv in S.LEVELS}
    was = {}
    for k, s in solid['full'].items():
        back = np.linalg.inv(M.matrix(k))
        was[k] = trimesh.Trimesh(s.vertices @ back[:3, :3].T + back[:3, 3], s.faces, process=False)
    way = Way(was)
    ids = [x for x in (*FLEXORS, *EXTENSORS, *FIRST, *IN_HAND, *STRAPS, FCU, ADM) if L['full'].home(x)]
    left = [x for x, d in L['full'].files['muscles']['parts'].items() if x not in ids and x not in STAYS and height(d['POSITION']).min() < 17]
    assert not left, left
    for lv in S.LEVELS:
        X = L[lv].files['muscles']
        for pid in ids:
            if pid in OVER:                               # an edge that would cut the bend is split first
                off = lambda v, e, pid=pid: np.linalg.norm(way(pid, (v[e[:, 0]] + v[e[:, 1]]) / 2) - (way(pid, v[e[:, 0]]) + way(pid, v[e[:, 1]])) / 2, axis=1) > BEND[lv]       # noqa: E731
                L[lv].finer(pid, np.ones(len(X['parts'][pid]['POSITION']), bool), off)
            d = X['parts'][pid]
            v = d['POSITION'].astype(float)
            new = v + way(pid, v)
            if pid == APB:
                end = v[closest(was['scaphoid_r'], v)[1] < ORIGIN['touch']]
                mid, to = end.mean(0), M.MIDDLE + np.array(ORIGIN['at']) * MM @ AXES
                u = (1 - ease(cKDTree(end).query(v)[0] / ORIGIN['reach']))[:, None]
                new += u * (to + ORIGIN['size'] * (v - mid) - v - HAND)
                for _ in range(3):
                    for k in ('scaphoid_r', 'trapezium_r'):
                        new = cleared(new, d['indices'], solid[lv][k], 0.05 * MM, 5 * MM)
            X['was'][pid] = v
            turned(d, new)
            X['new'].add(pid)
    # what bent, and what lies on a bone that turned, gets its shadows again
    for lv in S.LEVELS:
        X = L[lv].files['muscles']
        some = sorted(x for x in ids if x in OVER and x not in STRAPS or x in (APB, ADM))
        keep = {x: {k: X['parts'][x][k].copy() for k in ('NORMAL', '_SNORMAL', 'COLOR_0')} for x in some}
        S.turn.bake(X['parts'], some, 'upper_limb_muscles', lv)
        for x in some:
            a = keep[x]['COLOR_0']
            X['parts'][x]['NORMAL'], X['parts'][x]['_SNORMAL'] = keep[x]['NORMAL'], keep[x]['_SNORMAL']
            X['parts'][x]['COLOR_0'][:, 3] = a[:, 3]      # (the tendon mark)
    X = L['full'].files['muscles']
    move = {}
    for pid in ids:
        a, b = X['was'][pid], X['parts'][pid]['POSITION'].astype(float)
        move[pid] = (cKDTree(a), b - a, X['parts'][pid]['NORMAL'].astype(float))
    spot = lambda pid, q: np.asarray(q, float) + move[pid][1][move[pid][0].query(q)[1]]       # noqa: E731
    mk = marks['muscles']
    for x in mk.pins:
        if x['part'] in move:
            i = move[x['part']][0].query(x['p'])[1]
            if np.linalg.norm(move[x['part']][1][i]) > 1e-6:
                x['n'] = [round(float(c), 3) + 0.0 for c in S.unit(move[x['part']][2][i])] if np.linalg.norm(move[x['part']][1][i] - HAND) > 1e-6 else x['n']
                x['p'] = [round(float(c), 5) for c in spot(x['part'], x['p'])]
    for pid in ids:
        for k in mk.of(pid):
            mk.areas[k]['a'] = [[*[round(float(c), 5) for c in spot(pid, a[:3])], *a[3:]] for a in mk.areas[k].get('a') or []]
    mk.write()
    for lv in S.LEVELS:
        F = L[lv].files['muscles']
        S.write_glb(F['path'], F['j'], F['b'], {x: F['parts'][x] for x in sorted(F['new'])})
    S.enter(FOLDER, {lv: L[lv].files['muscles'] for lv in S.LEVELS}, {})
    p2 = os.path.join(FOLDER, 'baked_lines.json')
    B = json.load(open(p2, encoding='utf-8'))
    for x in B['parts']:
        if x['id'] in move and x['edges']:
            e = np.array(x['edges'], float).reshape(-1, 3)
            x['edges'] = np.round(spot(x['id'], e), 5).reshape(-1, 6).tolist()
    json.dump(B, open(p2, 'w'), separators=(',', ':'))
    text = open(p, encoding='utf-8').read()
    old = json.loads(text)['data_version']
    open(p, 'w', encoding='utf-8').write(text.replace(f'"data_version": "{old}"', f'"data_version": "{VERSION}"'))
    # the lower piece of the palmaris longus (the middle of the palm's sheet), and the palmaris brevis as it plays
    z = dict(np.load(S.PIECE))
    np.savez_compressed(S.PIECE, **{k: (v.astype(float) + HAND).astype(v.dtype) if k.endswith('_v') else v for k, v in z.items()})
    D = json.load(open(DRAPE, encoding='utf-8'))          # (tools/motions/drape.py: whole numbers of 0.1 mm)
    by = np.round(HAND * 1e4).astype(np.int16)
    ints, text = lambda s: np.frombuffer(base64.b64decode(s), np.int16), lambda a: base64.b64encode(a.astype(np.int16).tobytes()).decode()      # noqa: E731
    for q in D['parts'].values():
        q['p'] = text(ints(q['p']).reshape(-1, 3) + by)
        f = ints(q['f']).reshape(-1, 12).copy()
        f[:, 9:] += by
        q['f'] = text(f)
    raw = open(DRAPE, encoding='utf-8').read()
    json.dump(D, open(DRAPE, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':') if '": ' not in raw[:200] else None)
    for lv in S.LEVELS:
        for x in ids:
            F = L[lv].files['muscles']
            print(f"{lv:6} {x[7:-2]:34} {len(F['parts'][x]['indices']):6} triangles, moved by up to {np.linalg.norm(F['parts'][x]['POSITION'] - F['was'][x], axis=1).max() / MM:.1f} mm")


if __name__ == '__main__':
    main()
