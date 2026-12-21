"""The sternum goes with the ribs that lift or lower it (2026-12-19, tools/motions/clip_check.py).

The ribs turn at their joints with the spine (content/joints.json costovertebral_*). Their cartilages reach the
sternum, so as the upper ribs rise the sternum is carried forwards and upwards ("pump-handle" movement:
TeachMeAnatomy "Mechanics of breathing"; Wikipedia "Thoracic cavity" / "Pump handle movement"), and the clavicles,
which sit on the manubrium, ride with it. Turned alone, each rib drove its cartilage into the sternum and the first
rib into the clavicle.

For every muscle whose Play turns ribs 1-7 (an elevation or depression), the sternum's move is the rigid motion that
best carries the cartilages' sternal ends (their points within 3 mm of the sternum at rest) to where the turned
cartilages put them (least squares, Kabsch). It is written into the layer's motions.json as two motions on a joint
"sternum": a turn (about the fitted axis through the ends' centre) and a slide, both moving the sternum and what
hangs on it (the clavicles and the arm), and added to the muscle's list. Idempotent; run after the layer builders
and tools/motions/primary.py:   python3 tools/motions/sternum.py
"""
import json, os, re, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import clip_check as C

ROOT = C.ROOT
STERNUM = ['manubrium', 'sternum_body', 'xiphoid_process']
LAYERS = ['trunk_muscles', 'neck_muscles', 'upper_limb_muscles']


def ends(bones):
    """each cartilage's points that touch the sternum at rest"""
    S = trimesh.util.concatenate([bones[k] for k in STERNUM if k in bones])
    out = {}
    for k, m in bones.items():
        if not k.startswith('cartilage.costal_'): continue
        _, d, _ = trimesh.proximity.closest_point(S, m.vertices)
        sel = m.vertices[d < 0.003]
        if len(sel) >= 3: out[k] = sel
    return out


def kabsch(P, Q):
    cp, cq = P.mean(0), Q.mean(0)
    H = (P - cp).T @ (Q - cq)
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R, cp, cq - cp


def main():
    bones = C.load_bones()
    E = ends(bones)
    J = json.load(open(os.path.join(ROOT, 'content/joints.json')))
    carried = [b for b in J['joints']['sternoclavicular_r']['moving']] if 'sternoclavicular_r' in J['joints'] else []
    # the sternum and all that hangs on it: the clavicles (and the arm on them)
    moving = STERNUM + [b for b in carried if b not in STERNUM]
    for L in LAYERS:
        p = os.path.join(ROOT, 'content', L, 'motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p))
        # earlier runs' moves out first (idempotent)
        for k in [k for k in d['motions'] if k.startswith('sternum_follow__')]: del d['motions'][k]
        for mid in d.get('muscles', {}):
            d['muscles'][mid] = [x for x in d['muscles'][mid] if not x.startswith('sternum_follow__')]
        n = 0
        for mid, lst in d.get('muscles', {}).items():
            ribs = [x for x in lst if re.match(r'costovertebral_[1-7]_(elevation|depression)(_l)?$', x)]
            if not ribs: continue
            sc = (d.get('scale') or {}).get(mid, 1)
            T = C.plan(d, mid, 1, sc)
            P, Q = [], []
            for k, pts in E.items():
                P.append(pts); Q.append(trimesh.transform_points(pts, T[k]) if k in T else pts)
            P, Q = np.vstack(P), np.vstack(Q)
            R, c, t = kabsch(P, Q)
            ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
            ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
            ax = ax / np.linalg.norm(ax) if np.linalg.norm(ax) > 1e-9 else np.array([1.0, 0, 0])
            base = mid.replace('muscle.', '')
            d['joints']['sternum'] = {'pivot': [round(float(x), 5) for x in c], 'axis': [1.0, 0.0, 0.0], 'along': [0.0, -1.0, 0.0],
                                      'band': 0.02, 'order': 90}
            tid, sid = f'sternum_follow__{base}_turn', f'sternum_follow__{base}_slide'
            name = {'vi': 'xương ức đi theo các xương sườn', 'en': 'the sternum carried by the ribs'}
            d['motions'][tid] = {'joint': 'sternum', 'pivot': [round(float(x), 5) for x in c], 'axis': [round(float(x), 5) for x in ax],
                                 'from': 0, 'to': round(float(ang / sc), 3), 'kind': 'follow', 'name': name, 'moving': moving}
            # (the Play multiplies by the muscle's scale: the fit was made at it)
            d['motions'][sid] = {'joint': 'sternum', 'slide': [round(float(x), 6) for x in t / sc], 'from': 0, 'to': 1, 'kind': 'follow',
                                 'name': name, 'moving': moving, 'order': 90.5}
            d['muscles'][mid] = lst + [tid, sid]
            # (the model's arm is the right one: it rides on the sternum only when right ribs carry it; the left
            # muscles' Play left the right shoulder blade sinking into the still right ribs)
            if not any(not x.endswith('_l') for x in ribs):
                for k in (tid, sid): d['motions'][k]['moving'] = STERNUM
            n += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'sternum follows in', n)


if __name__ == '__main__':
    main()
