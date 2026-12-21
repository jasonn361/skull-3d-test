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
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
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


def turn_to(p, a, b):
    """axis and angle (degrees) turning a onto b's direction about p"""
    u, v = a - p, b - p
    u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
    ax = np.cross(u, v)
    n = np.linalg.norm(ax)
    if n < 1e-9: return None, 0.0
    return ax / n, float(np.degrees(np.arctan2(n, float(u @ v))))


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
    J0 = json.load(open(os.path.join(ROOT, 'content/joints.json')))['joints']
    # each costal cartilage's rib head (the rib's joint with the spine)
    HEAD = {}
    for k in E:
        r = re.match(r'cartilage\.costal_(\d+)_([rl])$', k)
        jj = J0.get(f'costovertebral_{r.group(1)}_{r.group(2)}') if r else None
        if jj: HEAD[k] = np.array(jj['pivot'])
    J = json.load(open(os.path.join(ROOT, 'content/joints.json')))
    carried = [b for b in J['joints']['sternoclavicular_r']['moving']] if 'sternoclavicular_r' in J['joints'] else []
    # the sternum and all that hangs on it: the clavicles (and the arm on them)
    moving = STERNUM + ['clavicle_r']  # (the collarbone rides on the manubrium; the shoulder blade, carried too, ran into rib 6)
    for L in LAYERS:
        p = os.path.join(ROOT, 'content', L, 'motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p))
        # earlier runs' moves out first (idempotent)
        FOLLOW = ('sternum_follow__', 'cartilage_follow__', 'rib_follow__')
        for k in [k for k in d['motions'] if k.startswith(FOLLOW)]: del d['motions'][k]
        for mid in d.get('muscles', {}):
            d['muscles'][mid] = [x for x in d['muscles'][mid] if not x.startswith(FOLLOW)]
        n = 0
        RIB = r'costovertebral_\d+_(elevation|depression)(_l)?$'
        # (2026-12-19) the ribs of both sides meet at the sternum, so it cannot be lifted by one side's ribs alone
        # (turned with only one side, the still side's cartilages and the clavicle ran into it): a rib muscle of one
        # side plays the ribs of both sides, and its fellow of the other side, sharing the movement, squeezes with it
        for mid in list(d.get('muscles', {})):
            mate = re.sub(r'_r$', '_l', mid) if mid.endswith('_r') else re.sub(r'_l$', '_r', mid) if mid.endswith('_l') else None
            if not mate or mate not in d['muscles']: continue
            mine = [x for x in d['muscles'][mid] if re.match(RIB, x)]
            theirs = [x for x in d['muscles'][mate] if re.match(RIB, x)]
            if mine and theirs: d['muscles'][mid] += [x for x in theirs if x not in d['muscles'][mid]]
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
            # (2026-12-21) a rib is rigid and its head stays in its joint with the spine, so its sternal end can only
            # move on a sphere about the head; the sternum's move is the rigid move nearest the ribs' own turns that
            # keeps every end on its sphere (the ribs then follow it: see the rib follow below)
            ids = [k for k in E if k in HEAD]
            e0 = np.array([E[k].mean(0) for k in ids]); h = np.array([HEAD[k] for k in ids]); r0 = np.linalg.norm(e0 - h, axis=1)
            q0 = np.array([trimesh.transform_points([E[k].mean(0)], T[k])[0] if k in T else E[k].mean(0) for k in ids])
            def res(x):
                Rx = Rot.from_rotvec(x[:3]).as_matrix()
                y = (e0 - c) @ Rx.T + c + x[3:]
                return np.concatenate([(np.linalg.norm(y - h, axis=1) - r0) * 10, (y - q0).ravel()])
            x0 = np.concatenate([Rot.from_matrix(R).as_rotvec(), t])
            x = least_squares(res, x0).x
            R, t = Rot.from_rotvec(x[:3]).as_matrix(), x[3:]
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
            # (2026-12-21) a rib turns about its own neck, so its front end also swings sideways, which a rigid sternum
            # cannot follow (the out-breath muscles drove the cartilages 7 mm into it). In the textbook the lower ribs
            # turn about a line from the spine to the sternum ("bucket handle") while the upper ribs and sternum rise and
            # fall ("pump handle") (TeachMeAnatomy "Mechanics of breathing"; Wikipedia "Thoracic cavity"): so after its
            # own turn each rib, with its cartilage, turns about its head until its sternal end is back on the sternum.
            T = C.plan(d, mid, 1, sc)
            S = T.get('sternum_body', np.eye(4))
            d['joints']['rib_follow'] = {'pivot': [0.0, 0.0, 0.0], 'axis': [1.0, 0.0, 0.0], 'along': [0.0, -1.0, 0.0], 'band': 0.01, 'order': 86}
            for k in ids:
                if k not in T: continue
                rib = 'rib_' + k.split('_', 1)[1]
                e = E[k].mean(0)
                ax2, a2 = turn_to(HEAD[k], trimesh.transform_points([e], T[k])[0], trimesh.transform_points([e], S)[0])
                if ax2 is None or a2 < 0.02: continue
                cid = f"rib_follow__{base}__{rib}"
                d['motions'][cid] = {'joint': 'rib_follow', 'pivot': [round(float(x), 5) for x in HEAD[k]], 'axis': [round(float(x), 5) for x in ax2],
                                     'from': 0, 'to': round(a2 / sc, 3), 'kind': 'follow', 'order': 86,
                                     'name': {'vi': 'xương sườn đi theo xương ức', 'en': 'the rib following the sternum'}, 'moving': [rib, k]}
                d['muscles'][mid].append(cid)
            n += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'sternum follows in', n)


if __name__ == '__main__':
    main()
