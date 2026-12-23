"""The sternum goes with the ribs (2026-12-19; 2026-12-21 the costal cartilages bend).

The ribs turn at their joints with the spine (content/joints.json costovertebral_*) and ride on their vertebrae when
the spine bends. Their cartilages reach the sternum, and in life it is the cartilages that bend and give: their
elasticity is what lets the chest move (Wikipedia "Costal cartilage"; Gray's Anatomy 1918, "the elasticity of the
costal cartilages"). So the Play bends each costal cartilage between its rib and the sternum (ribs 8-10: the
cartilage above), js/muscle_motion.js, and the sternum is carried to where the ribs take their cartilages' sternal
ends: forwards and upwards as the upper ribs rise ("pump handle": TeachMeAnatomy "Mechanics of breathing";
Wikipedia "Thoracic cavity"), and with the ribs as the upper back bends. The clavicle, which sits on the manubrium,
rides with it.

For every muscle whose Play moves the ribs (their own turns, or the vertebrae they hang on): the sternum's place is
the rigid move that best carries the cartilages' sternal ends (their points within 3 mm of the sternum at rest) to
where their ribs take them (least squares, Kabsch). What the Play already does to the sternum (it hangs on T3) is put
right by one turn and one slide after everything else (joint "sternum", order 99 / 99.5), written into the layer's
motions.json (sternum_follow__*). A rib muscle of one side plays the ribs of both sides (they meet at the sternum).
The shoulder blade goes along with the end of the collarbone and glides clear of the ribs and (2026-12-23) of the back's
muscles that lie on them: the iliocostalis had come out through the blade.
Idempotent; run after the layer builders and tools/motions/primary.py, shoulder.py, known.py:
    python3 tools/motions/sternum.py [layer ...] [--muscle ID,ID]     (minutes for each; --muscle: only theirs anew)
"""
import json, os, re, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, os.path.dirname(__file__))
import clip_check as C

ROOT = C.ROOT
STERNUM = ['manubrium', 'sternum_body', 'xiphoid_process']
LAYERS = ['thorax_muscles', 'back_muscles', 'neck_muscles', 'upper_limb_muscles', 'pelvic_muscles']
RIB = r'costovertebral_\d+_(elevation|depression)(_l)?$'
FOLLOW = ('sternum_follow__', 'cartilage_follow__', 'rib_follow__', 'rib_turn__')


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
    """the rigid move x -> R x + t taking P nearest to Q"""
    cp, cq = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - cp).T @ (Q - cq))
    dd = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, dd]) @ U.T
    return R, cq - R @ cp


def clean(d, only=None):
    """earlier runs' moves out (idempotent)"""
    if only:
        for mid in only & set(d.get('muscles', {})): d['muscles'][mid] = [x for x in d['muscles'][mid] if not x.startswith(FOLLOW[0])]
        used = {x for l in d['muscles'].values() for x in l}
        for k in [k for k in d['motions'] if k.startswith(FOLLOW[0]) and k not in used]: del d['motions'][k]
        return
    for mid in d.get('muscles', {}):
        d['muscles'][mid] = [d['motions'][x].get('base_motion', x) if x.startswith('rib_turn__') and x in d['motions'] else x
                             for x in d['muscles'][mid] if not x.startswith(FOLLOW[:3])]
    for k in [k for k in d['motions'] if k.startswith(FOLLOW)]: del d['motions'][k]
    d.get('joints', {}).pop('rib_follow', None); d.get('joints', {}).pop('costochondral', None)


RIBS_R = [f'rib_{i}_r' for i in range(1, 13)]


LIMIT = 0.0002
hot = list(RIBS_R)   # (the rib that was in the way last is asked first: most tries fail at once)
REST = {}


def deeper(probe, T, a, b):
    """how much deeper a goes into b, or b into a, than at rest"""
    I, out = np.eye(4), -1.0
    for x, y in ((a, b), (b, a)):
        if (x, y) not in REST: REST[x, y] = probe.depth(x, I, y, I)
        out = max(out, probe.depth(x, T.get(x, I), y, T.get(y, I)) - REST[x, y])
    return out


def under(probe, T, bone='scapula_r'):
    """does the shoulder blade (or the clavicle) go deeper into a rib, or a rib into it, than at rest?"""
    for r in list(hot):
        if r in probe.pts and deeper(probe, T, bone, r) >= LIMIT:
            hot.remove(r); hot.insert(0, r)
            return True
    return False


# the muscles of the back that lie on the ribs under the shoulder blade
FLESH = ['muscle.iliocostalis_r', 'muscle.serratus_posterior_superior_r']


def flesh(bones):
    """their points near the blade, each with the rib that carries it (the nearest one)"""
    if 'points' not in REST:
        s = trimesh.load(os.path.join(ROOT, 'models/back_muscles/muscles_full.glb')); P = []
        for n in s.graph.nodes_geometry:
            if n in FLESH: T, g = s.graph[n]; P.append(trimesh.transform_points(s.geometry[g].vertices, T))
        P = np.vstack(P); lo, hi = bones['scapula_r'].bounds; P = P[np.all((P > lo - 0.03) & (P < hi + 0.03), axis=1)]
        ribs = [r for r in RIBS_R if r in bones]; near = np.stack([cKDTree(bones[r].vertices).query(P)[0] for r in ribs])
        REST['points'] = [(r, P[near.argmin(0) == i]) for i, r in enumerate(ribs)]
        REST['in blade'] = pressed(bones, {})
    return REST['points']


def pressed(bones, T):
    """how deep the deepest of these points lies in the blade, when the bones stand as T has them"""
    I = np.eye(4); B = bones['scapula_r']; inv = np.linalg.inv(T.get('scapula_r', I)); lo, hi = B.bounds
    Q = np.vstack([trimesh.transform_points(p, inv @ T.get(r, I)) for r, p in REST['points'] if len(p)]); Q = Q[np.all((Q > lo) & (Q < hi), axis=1)]
    Q = Q[B.contains(Q)] if len(Q) else Q
    return float(trimesh.proximity.closest_point(B, Q)[1].max()) if len(Q) else 0.0


def lift(probe, d, mid, sc, moving, sc_pivot, key):
    """the least turn of the clavicle (and all on it) at the sternoclavicular joint that keeps it off the first ribs:
    the costoclavicular ligament ties it to the first rib, which carries it up (Wikipedia "Costoclavicular
    ligament"); None when it needs none"""
    I = np.eye(4)
    def clear(): return not any(under(probe, C.plan(d, d['muscles'][mid], t, sc), 'clavicle_r') for t in (1, 0.5))
    if clear(): return None
    T1 = C.plan(d, d['muscles'][mid], 1, sc)
    pivot = [round(float(x), 6) for x in trimesh.transform_points([sc_pivot], T1.get('clavicle_r', I))[0]]
    lst = d['muscles'][mid]
    for deg in (0.5, 1, 1.5, 2, 3, 4, 6):
        for ax in ([0, 0, 1.0], [0, 1.0, 0]):
            for sg in (1, -1):
                g = {'joint': 'sternum', 'pivot': pivot, 'axis': ax, 'from': 0, 'to': round(sg * deg / sc, 4), 'kind': 'follow',
                     'name': {'vi': 'xương đòn đi theo xương sườn I', 'en': 'the clavicle carried by the first rib'},
                     'moving': moving, 'order': 99.65}
                d['motions'][key] = g; d['muscles'][mid] = lst + [key]
                ok = clear()
                d['muscles'][mid] = lst; del d['motions'][key]
                if ok: return g
    print('  no lift clears', mid)
    return None


def glide(probe, d, mid, sc, girdle, ac, key):
    """the least turn of the shoulder blade (and the arm on it) at the acromioclavicular joint, as the Play has
    taken that joint at its end, that keeps it off the ribs all the way, and off the back's muscles that lie on them; None
    when it needs none"""
    I = np.eye(4); flesh(probe.bones)
    def clear():
        # off the ribs, and the acromioclavicular joint's surfaces within the clip check's joint margin (1.5 mm); the muscles on
        # the ribs within half a millimetre of where they lie at rest
        for t in (1, 0.5):
            T = C.plan(d, d['muscles'][mid], t, sc)
            if deeper(probe, T, 'scapula_r', 'clavicle_r') - 0.0012 >= LIMIT or under(probe, T) or pressed(probe.bones, T) > REST['in blade'] + 0.0005: return False
        return True
    if clear(): return None
    T1 = C.plan(d, d['muscles'][mid], 1, sc)
    pivot = [round(float(x), 6) for x in trimesh.transform_points([ac], T1.get('clavicle_r', I))[0]]
    JJ = json.load(open(os.path.join(ROOT, 'content', 'joints.json')))['joints']['acromioclavicular_r']
    JA, JL = JJ['axis'], JJ['along']
    lst = d['muscles'][mid]
    for deg in (1, 2, 3, 4, 6, 8):
        for ax in (JA, JL, [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]):
            for sg in (1, -1):
                g = {'joint': 'sternum', 'pivot': pivot, 'axis': [round(float(x), 6) for x in ax], 'from': 0, 'to': round(sg * deg / sc, 4),
                     'kind': 'follow', 'name': {'vi': 'xương vai trượt trên thành ngực', 'en': 'the shoulder blade gliding on the chest wall'},
                     'moving': girdle, 'order': 99.7}
                d['motions'][key] = g; d['muscles'][mid] = lst + [key]
                ok = clear()
                d['muscles'][mid] = lst; del d['motions'][key]
                if ok: return g
    print('  no glide clears', mid)
    return None


def main():
    bones = C.load_bones()
    probe = C.Probe({k: bones[k] for k in RIBS_R + ['scapula_r', 'clavicle_r'] if k in bones})
    E = ends(bones)
    moving = STERNUM + ['clavicle_r']  # (the collarbone rides on the manubrium)
    # the shoulder blade stays on the chest wall: it keeps its tilt and only goes along with the collarbone's end at the
    # acromioclavicular joint (carried with the collarbone's turn it ran into rib 6; left still, the collarbone's end
    # ran 2.3 mm into the acromion)
    JJ = json.load(open(os.path.join(ROOT, 'content', 'joints.json')))['joints']
    girdle, ac = JJ['acromioclavicular_r']['moving'], np.array(JJ['acromioclavicular_r']['pivot'])
    scp = np.array(json.load(open(os.path.join(ROOT, 'content', 'joints.json')))['motions']['sternoclavicular_elevation']['pivot'])
    args, only, seen = sys.argv[1:], None, {}
    if '--muscle' in args: i = args.index('--muscle'); only = set(args[i + 1].split(',')); args = args[:i] + args[i + 2:]
    for L in (args or LAYERS):
        p = os.path.join(ROOT, 'content', L, 'motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p))
        clean(d, only)
        # the ribs of both sides meet at the sternum: a rib muscle of one side plays the ribs of both sides, and its
        # fellow of the other side, sharing the movement, squeezes with it
        for mid in list(d.get('muscles', {})):
            mate = re.sub(r'_r$', '_l', mid) if mid.endswith('_r') else re.sub(r'_l$', '_r', mid) if mid.endswith('_l') else None
            if not mate or mate not in d['muscles']: continue
            mine = [x for x in d['muscles'][mid] if re.match(RIB, x)]
            theirs = [x for x in d['muscles'][mate] if re.match(RIB, x)]
            if mine and theirs: d['muscles'][mid] += [x for x in theirs if x not in d['muscles'][mid]]
        n = 0
        for mid, lst in d.get('muscles', {}).items():
            if only and mid not in only: continue
            sc = (d.get('scale') or {}).get(mid, 1)
            # (the same movement as an earlier muscle's: the same moves)
            key, base = (json.dumps(sorted(lst)), sc), mid.replace('muscle.', '')
            if key in seen:
                d.setdefault('joints', {})['sternum'] = seen[key][1]
                for k, m in seen[key][0].items(): d['motions'][f'sternum_follow__{base}_{k}'] = m; d['muscles'][mid] = d['muscles'][mid] + [f'sternum_follow__{base}_{k}']
                n += 1
                continue
            T = C.plan(d, d['muscles'][mid], 1, sc)
            if not any(k in T for k in E): continue
            I = np.eye(4)
            P = np.vstack([E[k] for k in E])
            Q = np.vstack([trimesh.transform_points(E[k], T.get(k, I)) for k in E])
            R, t = kabsch(P, Q)
            S = np.eye(4); S[:3, :3] = R; S[:3, 3] = t
            Ts = T.get('sternum_body', I)
            Cm = S @ np.linalg.inv(Ts)  # what is left to do, after all the Play's own moves
            c = P.mean(0)
            pc = trimesh.transform_points([c], Ts)[0]
            dv = trimesh.transform_points([c], S)[0] - pc
            rv = Rot.from_matrix(Cm[:3, :3]).as_rotvec()
            ang = float(np.degrees(np.linalg.norm(rv)))
            if ang < 0.02 and np.linalg.norm(dv) < 0.0002: continue
            ax = rv / np.linalg.norm(rv) if np.linalg.norm(rv) > 1e-12 else np.array([1.0, 0, 0])
            d.setdefault('joints', {})['sternum'] = {'pivot': [round(float(x), 5) for x in c], 'axis': [1.0, 0.0, 0.0], 'along': [0.0, -1.0, 0.0],
                                                     'band': 0.02, 'order': 99}
            name = {'vi': 'xương ức đi theo các xương sườn', 'en': 'the sternum carried by the ribs'}
            tid, sid = f'sternum_follow__{base}_turn', f'sternum_follow__{base}_slide'
            # (the Play multiplies by the muscle's scale: the fit was made at it)
            d['motions'][tid] = {'joint': 'sternum', 'pivot': [round(float(x), 6) for x in pc], 'axis': [round(float(x), 6) for x in ax],
                                 'from': 0, 'to': round(ang / sc, 4), 'kind': 'follow', 'name': name, 'moving': moving, 'order': 99}
            d['motions'][sid] = {'joint': 'sternum', 'slide': [round(float(x), 7) for x in dv / sc], 'from': 0, 'to': 1, 'kind': 'follow',
                                 'name': name, 'moving': moving, 'order': 99.5}
            ac_now = trimesh.transform_points([ac], T.get('clavicle_r', I))[0]
            gv = trimesh.transform_points([ac_now], Cm)[0] - ac_now
            gid = f'sternum_follow__{base}_girdle'
            d['motions'][gid] = {'joint': 'sternum', 'slide': [round(float(x), 7) for x in gv / sc], 'from': 0, 'to': 1, 'kind': 'follow',
                                 'name': {'vi': 'xương vai đi theo xương đòn', 'en': 'the shoulder blade carried by the clavicle'},
                                 'moving': girdle, 'order': 99.6}
            add = [tid, sid, gid]
            # and it glides on the ribs: where the ribs come up under it (a side bend), it turns at the
            # acromioclavicular joint by the least angle that keeps it on them (the scapulothoracic "joint":
            # TeachMeAnatomy "The Scapula"; Wikipedia "Scapulothoracic joint")
            d['muscles'][mid] = lst + add
            g = lift(probe, d, mid, sc, ['clavicle_r'] + girdle, scp, f'sternum_follow__{base}_lift')
            if g:
                d['motions'][f'sternum_follow__{base}_lift'] = g
                d['muscles'][mid].append(f'sternum_follow__{base}_lift')
                print('  lifts', mid, g['axis'], g['to'])
            g = glide(probe, d, mid, sc, girdle, ac, f'sternum_follow__{base}_glide')
            if g:
                d['motions'][f'sternum_follow__{base}_glide'] = g
                d['muscles'][mid].append(f'sternum_follow__{base}_glide')
                print('  glides', mid, g['axis'], g['to'])
            seen[key] = ({k.rsplit('_', 1)[1]: d['motions'][k] for k in d['muscles'][mid] if k.startswith(FOLLOW[0])}, d['joints']['sternum'])
            n += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'sternum follows in', n)


if __name__ == '__main__':
    main()
