"""The sternum goes with the ribs that lift or lower it (2026-12-19, tools/motions/clip_check.py).

The ribs turn at their joints with the spine (content/joints.json costovertebral_*). Their cartilages reach the
sternum, so as the upper ribs rise the sternum is carried forwards and upwards ("pump-handle" movement:
TeachMeAnatomy "Mechanics of breathing"; Wikipedia "Thoracic cavity" / "Pump handle movement"), and the clavicles,
which sit on the manubrium, ride with it. Turned alone, each rib drove its cartilage into the sternum and the first
rib into the clavicle.

For every muscle whose Play turns ribs 1-7 (an elevation or depression), the sternum turns with the first ribs about
the line through their heads, by the angle that best carries the cartilages' sternal ends (their points within 3 mm
of the sternum at rest) to where the ribs' own turns put them; each rib's turn is then replaced, for that muscle, by
one turn about its head that keeps its end on the sternum (ribs 8-10: on the cartilage above). Written into the
layer's motions.json (sternum_follow__*, rib_turn__* with base_motion = the joint's own motion). Idempotent; run after the layer builders
and tools/motions/primary.py:   python3 tools/motions/sternum.py
"""
import json, os, re, sys
import numpy as np, trimesh
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, os.path.dirname(__file__))
import clip_check as C

ROOT = C.ROOT
# how much nearer or farther from its head a rib's sternal end may be put: in the body the costal cartilages bend and
# give (Wikipedia "Costal cartilage": their elasticity lets the chest move); the bones here are rigid, so the sternum
# moves only as far as keeps that within what the clip check allows at a joint (1.5 mm, tools/motions/clip_check.py)
REACH = 0.0012
STERNUM = ['manubrium', 'sternum_body', 'xiphoid_process']
LAYERS = ['thorax_muscles', 'back_muscles', 'neck_muscles', 'upper_limb_muscles']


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


def main():
    bones = C.load_bones()
    E = ends(bones)
    J0 = json.load(open(os.path.join(ROOT, 'content/joints.json')))['joints']
    # each costal cartilage's rib head (the rib's joint with the spine)
    HEAD = {}
    # ribs 8-10: the cartilage's points touching the cartilage above
    TIP = {}
    for k in bones:
        r = re.match(r'cartilage\.costal_(\d+)_([rl])$', k)
        if not r or not 8 <= int(r.group(1)) <= 10: continue
        up = f'cartilage.costal_{int(r.group(1)) - 1}_{r.group(2)}'
        if up not in bones: continue
        _, dd, _ = trimesh.proximity.closest_point(bones[up], bones[k].vertices)
        if (dd < 0.003).sum() >= 3: TIP[k] = bones[k].vertices[dd < 0.003].mean(0)
    for k in [b for b in bones if b.startswith('cartilage.costal_')]:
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
        for mid in d.get('muscles', {}):
            d['muscles'][mid] = [d['motions'][x].get('base_motion', x) if x.startswith('rib_turn__') else x for x in d['muscles'][mid] if not x.startswith(FOLLOW)]
        for k in [k for k in d['motions'] if k.startswith(FOLLOW + ('rib_turn__',))]: del d['motions'][k]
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
            # (2026-12-21) the first rib's cartilage is fused to the manubrium (the first sternocostal joint is a
            # synchondrosis, no movement: TeachMeAnatomy "Sternocostal joints"; Wikipedia "Sternocostal joints"), so
            # the two first ribs and the sternum turn as one piece about the line through the first ribs' heads (the
            # "pump handle": TeachMeAnatomy "Mechanics of breathing"). Its angle is the one nearest the ribs' own turns
            # that keeps the other ribs' sternal ends within REACH of where a rigid rib, its head held in its joint, can reach.
            h1, h1l = HEAD['cartilage.costal_1_r'], HEAD['cartilage.costal_1_l']
            ax = (h1l - h1) / np.linalg.norm(h1l - h1)
            ids = [k for k in E if k in HEAD]
            e0 = np.array([E[k].mean(0) for k in ids]); h = np.array([HEAD[k] for k in ids]); r0 = np.linalg.norm(e0 - h, axis=1)
            q0 = np.array([trimesh.transform_points([E[k].mean(0)], T[k])[0] if k in T else E[k].mean(0) for k in ids])
            one = np.array([k.startswith('cartilage.costal_1_') for k in ids])
            def res(x):
                y = (e0 - h1) @ Rot.from_rotvec(ax * x[0]).as_matrix().T + h1
                return np.concatenate([(np.maximum(np.abs(np.linalg.norm(y - h, axis=1) - r0) - REACH, 0) * 100)[~one], (y - q0).ravel()])
            th = float(least_squares(res, [0.0]).x[0])
            base = mid.replace('muscle.', '')
            d['joints']['sternum'] = {'pivot': [round(float(x), 5) for x in h1], 'axis': [round(float(x), 5) for x in ax], 'along': [0.0, -1.0, 0.0],
                                      'band': 0.02, 'order': 90}
            tid = f'sternum_follow__{base}_turn'
            name = {'vi': 'xương ức đi theo các xương sườn', 'en': 'the sternum carried by the ribs'}
            # (the Play multiplies by the muscle's scale: the fit was made at it)
            d['motions'][tid] = {'joint': 'sternum', 'pivot': [round(float(x), 5) for x in h1], 'axis': [round(float(x), 5) for x in ax],
                                 'from': 0, 'to': round(float(np.degrees(th)) / sc, 3), 'kind': 'follow', 'name': name, 'moving': moving}
            d['muscles'][mid] = lst + [tid]
            S = C.plan(d, mid, 1, sc).get('sternum_body', np.eye(4))
            # A rib turns about its own neck, so its front end also swings sideways, which the sternum cannot follow
            # (the out-breath muscles drove the cartilages 7 mm into it). In the textbook the lower ribs turn about a
            # line from the spine to the sternum ("bucket handle") as the sternum rises and falls (TeachMeAnatomy
            # "Mechanics of breathing"; Wikipedia "Thoracic cavity"): so each rib makes one turn about its head that
            # puts its sternal end (ribs 2-7) where the sternum takes it, or its cartilage's tip (ribs 8-10, joined to
            # the cartilage above: Wikipedia "Costal cartilage", interchondral joints) where that cartilage takes it.
            def follow(k, e, target):
                T = C.plan(d, mid, 1, sc)
                if k not in T: return
                rib = 'rib_' + k.split('_', 1)[1]
                own = [x for x in d['muscles'][mid] if re.match(RIB, x) and d['motions'][x]['joint'] == 'costovertebral_' + rib[4:]]
                if len(own) != 1: return
                o = own[0]
                if k.startswith('cartilage.costal_1_'):
                    rv = ax * th
                else:
                    ax2, a2 = turn_to(HEAD[k], trimesh.transform_points([e], T[k])[0], target(T))
                    Rc = Rot.from_rotvec(np.radians(a2) * ax2).as_matrix() if ax2 is not None else np.eye(3)
                    rv = Rot.from_matrix(Rc @ T[k][:3, :3]).as_rotvec()
                nid = f'rib_turn__{base}__{o}'
                d['motions'][nid] = dict(d['motions'][o], pivot=[round(float(x), 5) for x in HEAD[k]], axis=[round(float(x), 5) for x in rv / max(np.linalg.norm(rv), 1e-12)],
                                         to=round(float(np.degrees(np.linalg.norm(rv))) / sc, 3), base_motion=o)
                d['motions'][nid]['from'] = 0
                d['muscles'][mid] = [nid if x == o else x for x in d['muscles'][mid]]
            for k in ids:
                e = E[k].mean(0)
                follow(k, e, lambda T, e=e: trimesh.transform_points([e], S)[0])
            for i in (8, 9, 10):
                for sd in 'rl':
                    k, up = f'cartilage.costal_{i}_{sd}', f'cartilage.costal_{i - 1}_{sd}'
                    if k not in TIP or k not in HEAD: continue
                    e = TIP[k]
                    follow(k, e, lambda T, e=e, up=up: trimesh.transform_points([e], T.get(up, np.eye(4)))[0])
            n += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'sternum follows in', n)


if __name__ == '__main__':
    main()
