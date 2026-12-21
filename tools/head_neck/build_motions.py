"""Head and neck muscle motions (2026-12-18): every muscle's main action, for js/muscle_motion.js.
Writes content/head_muscles/motions.json and content/neck_muscles/motions.json, same shape as the leg's
(joints, motions, muscles). Joint movements are copied from content/joints.json (thread "Set up movable
joints across the skeleton": jaw, atlanto-occipital/-axial, cervical spine, hyoid, larynx); a set
(cervical_spine_flexion) is written out as its member movements, which play together.
Muscles that move skin, the eye or soft parts (face, eye, tongue, pharynx, inner larynx) get a joint-free
"contract" entry: the muscle shortens toward its fixed end ("fixed": the end at its bony origin, else its
bony insertion; "radial": the ring muscles shrink toward their centre).
Main actions: the action fact of each muscle in tools/head_neck/data.py (two agreeing sources).
/tmp/bvenv/bin/python tools/head_neck/build_motions.py [joints.json]"""
import json, os, sys, glob
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
from data import MUSCLES

JOINTS = sys.argv[1] if len(sys.argv) > 1 else 'content/joints.json'
J = json.load(open(JOINTS))

S = lambda base: [f'{base}_right', f'{base}_left']  # (right muscle, left muscle)
CS = 'cervical_spine_'
# muscle -> motion ids (a set name expands to its movements). 'R'/'L' pairs: [right side, left side]
JOINT_ACTIONS = {
    # mastication: TMJ
    'temporalis': ['temporomandibular_elevation'],
    'masseter': ['temporomandibular_elevation'],
    'medial_pterygoid': ['temporomandibular_elevation'],
    'lateral_pterygoid': ['temporomandibular_protrusion'],
    # suprahyoid: open the mouth / raise the hyoid
    'digastric': ['temporomandibular_depression'],
    'mylohyoid': ['hyoid_elevation'],
    'geniohyoid': ['hyoid_protraction'],
    'stylohyoid': ['hyoid_retraction'],
    # infrahyoid: lower the hyoid and larynx
    'sternohyoid': ['hyoid_depression'],
    'omohyoid': ['hyoid_depression'],
    'sternothyroid': ['larynx_depression'],
    'thyrohyoid': ['larynx_elevation'],
    # pharynx muscles that raise the larynx in swallowing
    'stylopharyngeus': ['larynx_elevation'],
    'palatopharyngeus': ['larynx_elevation'],
    # larynx
    'cricothyroid': ['cricothyroid_tilt'],
    # neck
    'sternocleidomastoid': ('side', [CS + 'lateral_flexion_right', CS + 'rotation_left'], [CS + 'lateral_flexion_left', CS + 'rotation_right']),
    'scalenus_anterior': ('side', [CS + 'lateral_flexion_right'], [CS + 'lateral_flexion_left']),
    'scalenus_medius': ('side', [CS + 'lateral_flexion_right'], [CS + 'lateral_flexion_left']),
    'scalenus_posterior': ('side', [CS + 'lateral_flexion_right'], [CS + 'lateral_flexion_left']),
    'longus_colli': [CS + 'flexion'],
    'longus_capitis': ['atlanto_occipital_flexion', CS + 'flexion'],
    'rectus_capitis_anterior': ['atlanto_occipital_flexion'],
    'rectus_capitis_lateralis': ('side', ['atlanto_occipital_lateral_flexion_right'], ['atlanto_occipital_lateral_flexion_left']),
    'rectus_capitis_posterior_major': ('side', ['atlanto_occipital_extension', 'atlanto_axial_rotation_right'], ['atlanto_occipital_extension', 'atlanto_axial_rotation_left']),
    'rectus_capitis_posterior_minor': ['atlanto_occipital_extension'],
    'obliquus_capitis_superior': ['atlanto_occipital_extension'],
    'obliquus_capitis_inferior': ('side', ['atlanto_axial_rotation_right'], ['atlanto_axial_rotation_left']),
}
# (2026-12-18, the person: the head tilt) a muscle whose action plays the neck's whole tilt and turn at once plays a
# share of them (js/muscle_motion.js "scale"), so the head moves the way the muscle pulls it and the muscle is not torn
SCALE = {'sternocleidomastoid': 0.5}
RADIAL = {'orbicularis_oris', 'orbicularis_oculi', 'superior_pharyngeal_constrictor', 'middle_pharyngeal_constrictor',
          'inferior_pharyngeal_constrictor'}
NOT_MUSCLE = {'common_tendinous_ring', 'epicranial_aponeurosis'}  # a tendon ring and a sheet of tendon: move with their muscles

HEAD = 'head_muscles'; NECK = 'neck_muscles'
MAN = {m: {p['id']: p for p in json.load(open(f'models/{m}/manifest.json'))['parts']} for m in (HEAD, NECK)}
GLB = {m: trimesh.load(f'models/{m}/muscles_full.glb') for m in (HEAD, NECK)}
def verts(scene, node):
    T, g = scene.graph.get(node)
    return trimesh.transform_points(scene.geometry[g].vertices, T)

LM = {}
for f in glob.glob('models/*/landmarks.json'):
    d = json.load(open(f))
    for x in (d['landmarks'] if isinstance(d, dict) else d):
        if 'p' in x: LM[x['id']] = np.array(x['p'])
BONE_V = {}
for f in ('models/skull_full.glb', 'models/vertebral_column/vertebral_column_full.glb', 'models/thorax/thorax_full.glb', 'models/upper_limb/upper_limb_full.glb'):
    s = trimesh.load(f)
    for node in s.graph.nodes_geometry:
        BONE_V[node] = verts(s, node)
_lar = trimesh.load('models/larynx_cartilages/cartilages_full.glb')   # the larynx cartilages are bony ends too
for node in _lar.graph.nodes_geometry:
    BONE_V[node] = verts(_lar, node)

def bone_points(ids, side):
    pts = []
    for b in ids or []:
        if not b: continue
        for k in (b, f'{b}_{side}', b.split('.')[0], b.split('.')[0] + f'_{side}'):
            if k in LM and '.' in k: pts.append(LM[k][None]); break
            if k in BONE_V: pts.append(BONE_V[k]); break
    return np.concatenate(pts) if pts else None

def fixed_end(name, side, mid, mus):
    v = np.concatenate([verts(GLB[mid], n) for n in GLB[mid].graph.nodes_geometry if n.startswith(f'muscle.{name}') and (n.endswith('_' + side) or not mus['paired'])])
    c = v.mean(0)
    if name in RADIAL: return c, None
    a = np.linalg.svd(v - c, full_matrices=False)[2][0]
    s = (v - c) @ a
    lo, hi = v[s < np.quantile(s, 0.08)].mean(0), v[s > np.quantile(s, 0.92)].mean(0)
    ring = [verts(GLB[HEAD], f'muscle.common_tendinous_ring_{side}')] if name.endswith('_rectus') else []
    for att in (mus['o'][0], mus['i'][0]):
        P = ring[0] if ring else bone_points(att, side)
        if P is None: continue
        d = lambda e: np.min(np.linalg.norm(P - e, axis=1))
        end = lo if d(lo) <= d(hi) else hi
        return end, (c - end) / np.linalg.norm(c - end)
    return lo, a  # no bony end (never reached: every muscle here has one)

def expand(ids):
    out = []
    for i in ids:
        if i in J['motions']: out.append(i)
        elif i in J['sets']: out += J['sets'][i]['motions']
        else: MISSING.add(i)
    return out
MISSING = set()
R5 = lambda a: [round(float(x), 5) for x in a]

out = {m: {'version': 2, 'about': 'joints and main actions of the head and neck muscles (js/muscle_motion.js); written by tools/head_neck/build_motions.py from content/joints.json and the muscle meshes',
           'joints': {}, 'motions': {}, 'muscles': {}} for m in (HEAD, NECK)}
for mus in MUSCLES:
    name = mus['name']
    mid = HEAD if any(f'muscle.{name}_r' == k or f'muscle.{name}' == k for k in MAN[HEAD]) else NECK
    O = out[mid]
    sides = ['r', 'l'] if mus['paired'] else ['']
    for side in sides:
        pid = f'muscle.{name}_{side}' if side else f'muscle.{name}'
        if name in NOT_MUSCLE: continue
        act = JOINT_ACTIONS.get(name)
        if act:
            ids = (act[1] if side != 'l' else act[2]) if isinstance(act, tuple) else act
            ms = expand(ids)
            if ms:
                for mm in ms:
                    mo = dict(J['motions'][mm]); O['motions'][mm] = mo
                    O['joints'][mo['joint']] = J['joints'][mo['joint']]
                    if mo.get('opposite') in J['motions']:
                        op = J['motions'][mo['opposite']]; O['motions'][mo['opposite']] = dict(op)
                O['muscles'][pid] = ms
                # the muscle's own words for its action on the card's Play row, not every segment's joint
                O.setdefault('labels', {})[pid] = {'vi': mus['action'][0], 'en': mus['action'][1]}
                if name in SCALE: O.setdefault('scale', {})[pid] = SCALE[name]
                continue
        end, ax = fixed_end(name, side or 'r', mid, mus)
        cid = f'contract.{pid[7:]}'
        e = {'kind': 'contract', 'muscle': pid, 'fixed': R5(end), 'name': {'vi': mus['action'][0], 'en': mus['action'][1]}}
        if name in RADIAL: e['radial'] = True
        elif ax is not None: e['axis'] = R5(ax)
        O['motions'][cid] = e
        O['muscles'][pid] = [cid]

for m in (HEAD, NECK):  # parts with no action of their own (a tendon ring, an aponeurosis): layer_check accepts them
    st = sorted(k for k in MAN[m] if any(k.startswith(f'muscle.{n}') for n in NOT_MUSCLE))
    if st: out[m]['static'] = st
    json.dump(out[m], open(f'content/{m}/motions.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(m, 'muscles', len(out[m]['muscles']), 'motions', len(out[m]['motions']), 'joints', len(out[m]['joints']))
if MISSING: print('NOT IN joints.json yet (those muscles fall back to contract):', sorted(MISSING))
