"""Every joint of the skeleton as a movable joint (2026-12-18; the person: "Add all joints to everything").

Writes content/joints.json: for each joint of the textbook lists (Terminologia Anatomica A03, the joints the app's
cards already name) its kind, the bones it joins, the parts that move with it, its centre and its axes in the app's
body frame, and its movements, each with the turn that is played and, where two sources agree, the normal range.
The format is the one js/muscle_motion.js plays (content/<pack>/motions.json: joints + motions), so a muscle's
action is one or more motion ids of this file.

The geometry is measured on the bones themselves, by one rule per kind of joint:
  ball and socket      the centre of the sphere fitted to the head (femur, humerus)
  hinge of a digit     on the head of the bone before it: the head's centre, bending about the line across the digits
  hinge / pivot        the line through two measured centres (elbow: capitulum and trochlea; forearm: head of the
                       radius and head of the ulna; ankle: the two malleoli; knee: the two epicondyles)
  spine segment        the middle of the disc between the two bodies; bending axes of the body frame
  rib                  the line through its two joints on the vertebra (head and tubercle)
  plane and fixed      the middle of the gap between the two bones; no movement that is played
A motion's sign is found by trying it: a test point past the joint must go the way the movement's name says.

    python3 tools/joints/build.py            (needs numpy scipy trimesh)

The landmarks a joint is measured from stand in places.json as they were when the movements were made (geom.py): painting a
landmark again does not move a joint. After a bone itself has changed, --places takes them from the landmark files anew; compare
content/joints.json then, joint by joint, before anything is fitted to it.
"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import (ROOT, X, Y, Z, V, parts, landmark, landmarks, mark_points, centre, centroid, unit, pca, long_axis,  # noqa: E402
                  sphere_fit, circle_axis_point, contact, head_of, read, normals_meet, ANEW, PLACES, USED)
import kneecap
import riders
from ranges import RANGES, SOURCES, agreed  # noqa: E402

UP, DOWN, FRONT, BACK = Y, -Y, Z, -Z
MED, LAT = X, -X  # of the right limbs (the right side is at -x)
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
P = parts()

# ---------------------------------------------------------------- the skeleton as a tree (what hangs on what)
CHILD = {}


def hang(parent, *kids):
    for k in kids:
        if k in P:
            CHILD.setdefault(parent, []).append(k)


SPINE = ['atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + [f'vertebra_t{i}' for i in range(1, 13)] + \
        [f'vertebra_l{i}' for i in range(1, 6)] + ['sacrum']
for up, low in zip(SPINE, SPINE[1:]):
    hang(low, up)
hang('sacrum', 'coccyx', 'hip_bone_r', 'hip_bone_l')
LOWER_TEETH = [p for p in P if p.startswith('tooth_3') or p.startswith('tooth_4')]
CRANIUM = [p for p in P if P and __import__('geom').PART_REGION[p] == 'skull' and p != 'mandible' and p not in LOWER_TEETH]
hang('atlas', 'occipital_bone')
# (2026-12-19) the hyoid has no joint with the skull (it hangs by muscles and ligaments) and lies in front of C3
# (Wikipedia "Hyoid bone"; TeachMeAnatomy "The hyoid bone"): it goes with C3, not with the head, which drove it
# into C3 when the head turned (tools/motions/clip_check.py)
hang('occipital_bone', *[p for p in CRANIUM if p not in ('occipital_bone', 'hyoid_bone')], 'mandible')
hang('vertebra_c3', 'hyoid_bone')
hang('mandible', *LOWER_TEETH)
for i in range(1, 13):
    for s in 'rl':
        hang(f'vertebra_t{i}', f'rib_{i}_{s}')
        hang(f'rib_{i}_{s}', f'cartilage.costal_{i}_{s}')
hang('vertebra_t3', 'manubrium'); hang('manubrium', 'sternum_body', 'clavicle_r'); hang('sternum_body', 'xiphoid_process')
hang('clavicle_r', 'scapula_r'); hang('scapula_r', 'humerus_r'); hang('humerus_r', 'ulna_r'); hang('ulna_r', 'radius_r')
hang('radius_r', 'scaphoid_r', 'lunate_r', 'triquetrum_r'); hang('triquetrum_r', 'pisiform_r', 'hamate_r')
hang('scaphoid_r', 'trapezium_r', 'trapezoid_r'); hang('lunate_r', 'capitate_r')
for n, carpal in ((1, 'trapezium'), (2, 'trapezoid'), (3, 'capitate'), (4, 'hamate'), (5, 'hamate')):
    hang(f'{carpal}_r', f'metacarpal_{n}_r')
    hang(f'metacarpal_{n}_r', f'proximal_phalanx_hand_{n}_r')
    if n > 1:
        hang(f'proximal_phalanx_hand_{n}_r', f'middle_phalanx_hand_{n}_r'); hang(f'middle_phalanx_hand_{n}_r', f'distal_phalanx_hand_{n}_r')
    else:
        hang('proximal_phalanx_hand_1_r', 'distal_phalanx_hand_1_r')
hang('hip_bone_r', 'femur_r'); hang('femur_r', 'tibia_r', 'patella_r'); hang('tibia_r', 'fibula_r', 'talus_r')   # (the kneecap glides on the femur: kneecap.py)
hang('talus_r', 'calcaneus_r', 'navicular_r'); hang('calcaneus_r', 'cuboid_r')
hang('navicular_r', 'medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r')
for n, tarsal in ((1, 'medial_cuneiform'), (2, 'intermediate_cuneiform'), (3, 'lateral_cuneiform'), (4, 'cuboid'), (5, 'cuboid')):
    hang(f'{tarsal}_r', f'metatarsal_{n}_r')
    hang(f'metatarsal_{n}_r', f'proximal_phalanx_{n}_r')
    if n > 1:
        hang(f'proximal_phalanx_{n}_r', f'middle_phalanx_{n}_r'); hang(f'middle_phalanx_{n}_r', f'distal_phalanx_{n}_r')
    else:
        hang('proximal_phalanx_1_r', 'distal_phalanx_1_r'); hang('metatarsal_1_r', 'sesamoids_foot_r')
DEPTH = {'sacrum': 0}


def _depth(n, d):
    DEPTH[n] = d
    for k in CHILD.get(n, []):
        _depth(k, d + 1)


_depth('sacrum', 0)
missing = [p for p in P if p not in DEPTH]
assert not missing, missing


def below(*roots):
    """the roots and every part that hangs on them"""
    out, todo = [], list(roots)
    while todo:
        n = todo.pop(0)
        if n in P and n not in out:
            out.append(n)
        todo += CHILD.get(n, [])
    return out


def mid(parts_):
    return np.mean([centroid(p) for p in parts_], axis=0)


# ---------------------------------------------------------------- the joints
JOINTS, MOTIONS, SETS = {}, {}, {}
KINDS = {  # the kinds of joint (Terminologia Anatomica A03.0.00), named as the Vietnamese texts do
    'spheroid': ('khớp chỏm', 'ball-and-socket joint'), 'hinge': ('khớp bản lề', 'hinge joint'),
    'pivot': ('khớp trục', 'pivot joint'), 'ellipsoid': ('khớp elip', 'ellipsoid joint'),
    'bicondylar': ('khớp lưỡng lồi cầu', 'bicondylar joint'), 'saddle': ('khớp yên', 'saddle joint'),
    'plane': ('khớp phẳng', 'plane joint'), 'symphysis': ('khớp bán động sụn sợi', 'symphysis'),
    'synchondrosis': ('khớp sụn trong', 'synchondrosis'), 'syndesmosis': ('khớp sợi', 'syndesmosis'),
    'suture': ('đường khớp', 'suture'), 'gomphosis': ('khớp răng – huyệt răng', 'gomphosis'),
}
MOBILITY = ('free', 'slight', 'fixed')
# (2026-12-23) where a movement ends because two bones of the models would meet there, in degrees: a turn goes as far as they
# stay apart (python3 tools/motions/clip_check.py --joints; the models have no cartilage and no discs, the toes rest a little
# bent). What is played gets smaller by it, not the range on the card.
STOP = {
    'mtp_1_flexion': 22,                                                  # the sesamoid bones under the big toe's joint
    'mtp_1_adduction': 9, 'mtp_2_abduction_lateral': 8.5, 'mtp_2_abduction_medial': 10.5,          # the toe beside it
    'mtp_3_abduction': 11, 'mtp_3_adduction': 8.5, 'mtp_4_abduction': 13.5,
    'radiocarpal_adduction': 18.5,                                        # the lunate bone and the ulna
    'intervertebral_c6_c7_rotation_right': 5.9, 'intervertebral_c6_c7_rotation_left': 5.9,         # their joint surfaces
    'costovertebral_1_elevation': 2.5, 'costovertebral_1_elevation_l': 2.5,                        # the clavicle above
    'costovertebral_2_elevation': 5, 'costovertebral_2_elevation_l': 5,
    'temporomandibular_depression': 26.6,                                 # the hyoid bone (as in the digastric's own Play)
    'temporomandibular_lateral_right': 4, 'temporomandibular_lateral_left': 4,                     # the upper jaw
}


def rot(v, p, axis, deg):
    k = unit(axis); x = np.asarray(v) - p; t = math.radians(deg)
    return x * math.cos(t) + np.cross(k, x) * math.sin(t) + k * (k @ x) * (1 - math.cos(t)) + p


def r5(a):
    return [round(float(x), 5) for x in a]


def joint(jid, card, kind, bones, roots, pivot, ml, along, band=0.02, mobility='free', names=None, note=None):
    """roots: the bones just past the joint (what moves = they and all that hangs on them)"""
    moving = below(*roots) if roots else []
    assert jid not in JOINTS, jid
    assert kind in KINDS and mobility in MOBILITY
    ml = unit(ml)
    along = unit(along) if along is not None else unit(mid(moving) - pivot)
    JOINTS[jid] = {'card': card, 'kind': kind, 'mobility': mobility, 'bones': [b for b in bones if b in P],
                   'pivot': r5(pivot), 'axis': r5(ml), 'along': r5(along), 'band': band,
                   'order': 100 - min([DEPTH[x] for x in roots if x in DEPTH] or [0]), 'moving': moving, 'motions': []}
    if names:
        JOINTS[jid]['name'] = {'vi': names[0], 'en': names[1]}
    if note:
        JOINTS[jid]['note'] = note
    return JOINTS[jid]


def axis_of(j, which):
    J = JOINTS[j]
    ml, along = np.array(J['axis']), np.array(J['along'])
    if isinstance(which, str):
        if which == 'ml': return ml
        if which == 'ap': return unit(np.cross(along, ml))
        if which == 'long': return along
    return unit(which)


def move(j, name, which, way, a0, a1, vi, en, rng=None, opp=None, test=None, pivot=None, view=None, slide=None, group=None, moving=None):
    """a movement of joint j: at a positive share of the turn the test point (the middle of what moves, or `test`)
    goes `way`. a0 -> a1: the turn that is played (degrees; the muscle at rest length -> fully shortened).
    rng: the key of the normal range (tools/joints/ranges.py). group: the kind the cards list it under. moving: what moves,
    where it is not everything past the joint."""
    J = JOINTS[j]
    mid_ = motion_id(j, name)
    assert mid_ not in MOTIONS, mid_
    if mid_ in STOP:
        assert STOP[mid_] < abs(a1), (mid_, 'has a stop past its end')
        a1 = STOP[mid_] if a1 > 0 else -STOP[mid_]
    ax = axis_of(j, which)
    p = np.array(pivot if pivot is not None else J['pivot'], dtype=float)
    tp = np.array(test, dtype=float) if test is not None else mid(J['moving'])
    s = 1
    if slide is None:
        d = rot(tp, p, ax, 8) - tp
        assert abs(unit(d) @ unit(way)) > 0.25, (mid_, 'the test point hardly moves that way', unit(d), way)
        s = 1 if d @ np.asarray(way) > 0 else -1
    if slide is not None:
        assert np.asarray(slide) @ np.asarray(way) * (a1 - a0) > 0, mid_
    m = {'joint': j, 'axis': r5(ax), 'from': a0 * s, 'to': a1 * s, 'kind': group or name, 'name': {'vi': vi, 'en': en}}
    if pivot is not None:
        m['pivot'] = r5(p)
    if slide is not None:
        m['slide'] = r5(slide)
    if moving:
        m['moving'] = moving
    if opp:
        m['opposite'] = motion_id(j, opp)
    if rng and rng in RANGES and RANGES[rng]['values']:
        R = RANGES[rng]
        m['range'] = {'values': [{'deg': v, 'source': s_} for v, s_ in R['values']], 'unit': R.get('unit', 'deg')}
        ok = agreed(R)
        if ok:
            m['range']['agreed'] = ok
    # where the camera looks while it plays: the joint and the far end of what moves, at both ends of the turn
    known = [q for q in moving or J['moving'] if q in P]
    far = max((centroid(q) for q in known), key=lambda q: np.linalg.norm(q - p)) if known else p
    if np.linalg.norm(far - p) > 0.25:
        far = p + unit(far - p) * 0.25
    pts = [p, rot(far, p, ax, m['from']), rot(far, p, ax, m['to'])]
    span = max(np.linalg.norm(a - b) for a in pts for b in pts)
    side = view or ('right' if abs(ax @ X) > 0.7 else 'front' if abs(ax @ Z) > 0.6 else 'front')
    m['frame'] = {'target': r5(np.mean(pts, axis=0)), 'radius': round(float(span) * 4.5 + 0.2, 3), 'view': side}
    MOTIONS[mid_] = m
    J['motions'].append(mid_)
    return mid_


def motion_id(j, name):
    """hip_r + flexion -> hip_flexion (the right side and the midline have no mark, as the first motions had);
    a left joint: hip_flexion_l"""
    if j.endswith('_r'): return f'{j[:-2]}_{name}'
    if j.endswith('_l'): return f'{j[:-2]}_{name}_l'
    return f'{j}_{name}'


def along_with(of, name, j, axis, a0, a1, vi, en, pivot=None, moving=None):
    """what goes along by itself with the movement (or movements) `of`: kind "follow", no button of its own; it is turned
    before the movement it belongs to (js/joint_motion.js). a0 -> a1 with their signs: nothing is tried out here."""
    m = {'joint': j, 'axis': r5(axis)}
    if pivot is not None:
        m['pivot'] = r5(pivot)
    if moving:
        m['moving'] = moving
    MOTIONS[name] = {**m, 'from': a0, 'to': a1, 'kind': 'follow', 'name': {'vi': vi, 'en': en}}
    for k in [of] if isinstance(of, str) else of:
        MOTIONS[k].setdefault('with', []).append(name)


def pair(j, a, b, which, way_a, da, db, vi_a, en_a, vi_b, en_b, rng_a=None, rng_b=None, test=None, rest_a=None, rest_b=None, **kw):
    """two opposite movements about one axis. da, db: how far each is played from the rest position. Where a
    movement has nowhere to go past the rest position (knee or elbow extension: db == 0) it is played back from the
    other one's end (rest_b)."""
    ma = move(j, a, which, way_a, 0 if rest_a is None else -rest_a, da, vi_a, en_a, rng_a, opp=b, test=test, **kw)
    way_b = -np.asarray(way_a)
    mb = move(j, b, which, way_b, 0 if rest_b is None else -rest_b, db, vi_b, en_b, rng_b, opp=a, test=test, **kw)
    return ma, mb


def fixed(jid, card, kind, a, b, mobility='fixed', names=None, note=None, pivot=None):
    c = pivot if pivot is not None else contact(a, b)[0]
    return joint(jid, card, kind, [a, b], [], c, X, Y, mobility=mobility, names=names, note=note)


# ================================================================ lower limb
def lower_limb():
    L = landmark
    ank_m, ank_l = L('tibia.medial_malleolus'), L('fibula.lateral_malleolus')
    ankle = (ank_m + ank_l) / 2
    kn_m, kn_l = L('femur.medial_epicondyle'), L('femur.lateral_epicondyle')
    knee = (kn_m + kn_l) / 2
    hip, _ = sphere_fit(mark_points('femur.head', 'femur_r'))
    toe = centre('distal_phalanx_1_r')

    fixed('sacroiliac_r', 'joint.sacroiliac', 'plane', 'sacrum', 'hip_bone_r', mobility='slight')
    if 'hip_bone_l' in P:
        fixed('sacroiliac_l', 'joint.sacroiliac', 'plane', 'sacrum', 'hip_bone_l', mobility='slight')
        fixed('pubic_symphysis', 'joint.pubic_symphysis', 'symphysis', 'hip_bone_r', 'hip_bone_l', mobility='slight')

    joint('hip_r', 'joint.hip', 'spheroid', ['hip_bone_r', 'femur_r'], ['femur_r'], hip, kn_m - kn_l, knee - hip, band=0.04)
    pair('hip_r', 'flexion', 'extension', 'ml', FRONT, 60, 10, 'gấp đùi', 'hip flexion', 'duỗi đùi', 'hip extension',
         'hip_flexion', 'hip_extension', test=knee, rest_b=50)
    pair('hip_r', 'abduction', 'adduction', 'ap', LAT, 30, 5, 'dạng đùi', 'hip abduction', 'khép đùi', 'hip adduction',
         'hip_abduction', 'hip_adduction', test=knee, rest_b=25)
    pair('hip_r', 'lateral_rotation', 'medial_rotation', 'long', LAT, 35, 30, 'xoay ngoài đùi', 'lateral rotation of the hip',
         'xoay trong đùi', 'medial rotation of the hip', 'hip_lateral_rotation', 'hip_medial_rotation', test=centre('patella_r'))

    joint('knee_r', 'joint.knee', 'bicondylar', ['femur_r', 'tibia_r', 'patella_r'], ['tibia_r'], knee, kn_m - kn_l, ankle - knee, band=0.035)
    pair('knee_r', 'flexion', 'extension', 'ml', BACK, 80, 0, 'gấp cẳng chân', 'knee flexion', 'duỗi cẳng chân', 'knee extension',
         'knee_flexion', 'knee_extension', test=ankle, rest_b=70)
    # the kneecap glides round the end of the femur, held to the shin by its ligament (kneecap.py; as one piece with the shin
    # it hung 14 mm off the femur): it goes along whenever the knee bends or straightens, and has no button of its own
    for way, of, vi in (('down', 'flexion', 'xuống'), ('up', 'extension', 'lên')):
        k = MOTIONS['knee_' + of]
        along_with('knee_' + of, 'knee_patella_' + way, 'knee_r', k['axis'], *(round(k[e] * kneecap.SHARE, 2) for e in ('from', 'to')),
                   'xương bánh chè trượt ' + vi + ' trên xương đùi', 'the patella gliding ' + way + ' on the femur',
                   pivot=kneecap.centre(), moving=['patella_r'])
    # turning of the leg on the bent knee: about the tibia's length, through the intercondylar eminence
    emin = L('tibia.intercondylar_eminence')
    pair('knee_r', 'lateral_rotation', 'medial_rotation', 'long', LAT, 20, 10, 'xoay ngoài cẳng chân (khi gối gấp)',
         'lateral rotation of the leg (knee bent)', 'xoay trong cẳng chân (khi gối gấp)', 'medial rotation of the leg (knee bent)',
         'knee_lateral_rotation', 'knee_medial_rotation', test=toe, pivot=emin)

    fixed('superior_tibiofibular_r', 'joint.superior_tibiofibular', 'plane', 'tibia_r', 'fibula_r', mobility='slight',
          pivot=L('fibula.head_articular_facet'))
    fixed('inferior_tibiofibular_r', 'joint.inferior_tibiofibular', 'syndesmosis', 'tibia_r', 'fibula_r', mobility='slight',
          pivot=L('tibia.fibular_notch'))

    # (2026-12-19) the ankle's axis runs by the tips of the two malleoli (Lundberg et al., JBJS Br 1989: "close to the
    # midpoint of a line between the tips of the malleoli"; Milner, Functional Anatomy for Sport and Exercise 2019), not
    # through their middles: about the middles the talus ran 2.8 mm into the tibia (tools/motions/clip_check.py)
    down = unit(ankle - knee)
    tip = lambda mark, bone: max(mark_points(mark, bone), key=lambda q: float(q @ down))
    tip_m, tip_l = tip('tibia.medial_malleolus', 'tibia_r'), tip('fibula.lateral_malleolus', 'fibula_r')
    joint('ankle_r', 'joint.ankle', 'hinge', ['tibia_r', 'fibula_r', 'talus_r'], ['talus_r'], (tip_m + tip_l) / 2, tip_m - tip_l, ankle - knee, band=0.03)
    pair('ankle_r', 'plantarflexion', 'dorsiflexion', 'ml', DOWN, 40, 20, 'gấp gan chân', 'plantar flexion', 'gấp mu chân', 'dorsiflexion',
         'ankle_plantarflexion', 'ankle_dorsiflexion', test=toe)

    # the foot's own frame: its length from the heel to the head of the second metatarsal, on the ground
    heel = L('calcaneus.tuberosity')
    mt2 = head_of('metatarsal_2_r', centroid('proximal_phalanx_2_r'))[2].mean(0)
    fwd = unit((mt2 - heel) * [1, 0, 1])
    medial = unit(np.cross(Y, fwd)); medial = medial if medial @ X > 0 else -medial
    # the subtalar axis (Inman; Manter): up and forward 42 degrees from the ground, 23 (16) degrees towards the big toe
    # side of the foot's midline, through the tarsal sinus
    a_in, a_dev = math.radians(42), math.radians(23)
    sub_axis = unit(math.cos(a_in) * (math.cos(a_dev) * fwd + math.sin(a_dev) * medial) + math.sin(a_in) * Y)
    sub_p = contact('talus_r', 'calcaneus_r')[0]
    joint('subtalar_r', 'joint.subtalar', 'plane', ['talus_r', 'calcaneus_r'], ['calcaneus_r', 'navicular_r'], sub_p, medial, fwd, band=0.02,
          note='axis: 42 degrees up from the sole, 23 degrees to the medial side of the foot (Inman 1976; Manter 1941: 42 and 16)')
    sole_pt = mid(['metatarsal_1_r', 'metatarsal_5_r']) + DOWN * 0.02
    pair('subtalar_r', 'inversion', 'eversion', sub_axis, MED, 20, 10, 'nghiêng trong bàn chân', 'inversion of the foot',
         'nghiêng ngoài bàn chân', 'eversion of the foot', 'foot_inversion', 'foot_eversion', test=sole_pt, view='front')

    # the other joints of the tarsus and the metatarsus: plane joints that glide a little (nothing is played)
    T = lambda jid, card, a, b, kind='plane': fixed(jid + '_r', card, kind, a + '_r', b + '_r', mobility='slight')
    T('talocalcaneonavicular', 'joint.talonavicular', 'talus', 'navicular', kind='spheroid')
    T('calcaneocuboid', 'joint.calcaneocuboid', 'calcaneus', 'cuboid', kind='saddle')
    for c in ('medial', 'intermediate', 'lateral'):
        T(f'cuneonavicular_{c}', 'joint.cuneonavicular', 'navicular', f'{c}_cuneiform')
    T('intercuneiform_medial', 'joint.intercuneiform', 'medial_cuneiform', 'intermediate_cuneiform')
    T('intercuneiform_lateral', 'joint.intercuneiform', 'intermediate_cuneiform', 'lateral_cuneiform')
    T('cuneocuboid', 'joint.cuneocuboid', 'lateral_cuneiform', 'cuboid')
    for n, tarsal, card in ((1, 'medial_cuneiform', 'joint.tarsometatarsal_1'), (2, 'intermediate_cuneiform', 'joint.tarsometatarsal_2'),
                            (3, 'lateral_cuneiform', 'joint.tarsometatarsal_3'), (4, 'cuboid', 'joint.tarsometatarsal_4_5'),
                            (5, 'cuboid', 'joint.tarsometatarsal_4_5')):
        T(f'tarsometatarsal_{n}', card, tarsal, f'metatarsal_{n}')
    for n in range(1, 5):
        card = f'joint.intermetatarsal_{n}_{n + 1}'
        if n == 1:
            continue  # (the first and second metatarsal bases have no joint between them as a rule)
        T(f'intermetatarsal_{n}_{n + 1}', card, f'metatarsal_{n}', f'metatarsal_{n + 1}')

    digits('foot')


def digit_frame(chain, across, medial):
    """the joints of one digit: chain = its bones from the metatarsal/metacarpal out. Each joint sits on the head of
    the bone before it; the bone's axis runs from joint to joint."""
    gaps = [contact(a, b)[0] for a, b in zip(chain, chain[1:])]
    out = []
    for i, (a, b) in enumerate(zip(chain, chain[1:])):
        start = gaps[i - 1] if i else centroid(a) - (gaps[0] - centroid(a))
        d = unit(gaps[i] - start)
        w = unit(across - d * (across @ d))
        if w @ medial < 0:
            w = -w
        t = np.cross(d, w)
        va = V(a)
        s = (va - gaps[i]) @ d
        hv = va[s >= s.max() - min(0.012, (s.max() - s.min()) * 0.25)]
        th = (hv - gaps[i]) @ t
        r = (th.max() - th.min()) / 2
        end = gaps[i] + d * ((hv - gaps[i]) @ d).max()
        pivot = end - d * r + t * (th.max() + th.min()) / 2 + w * (((hv - gaps[i]) @ w).max() + ((hv - gaps[i]) @ w).min()) / 2
        nxt = gaps[i + 1] if i + 1 < len(gaps) else centroid(b) + (centroid(b) - gaps[i])
        out.append({'pivot': pivot, 'ml': w, 'along': unit(nxt - pivot), 'r': r, 'a': a, 'b': b})
    return out


def digits(which):
    foot = which == 'foot'
    sfx = '' if foot else '_hand'
    meta = 'metatarsal' if foot else 'metacarpal'
    bones = lambda n: [f'{meta}_{n}_r', f'proximal_phalanx{sfx}_{n}_r'] + ([f'middle_phalanx{sfx}_{n}_r'] if n > 1 else []) + [f'distal_phalanx{sfx}_{n}_r']
    heads = [head_of(bones(n)[0], centroid(bones(n)[1]))[2].mean(0) for n in range(1, 6)]
    bases = [contact(bones(n)[0], [k for k, v in CHILD.items() if bones(n)[0] in v][0])[0] for n in range(1, 6)]
    # the palm's (sole's) own plane, from the four bones of the fingers (all five of the foot)
    pts = np.array(heads[0 if foot else 1:] + bases[0 if foot else 1:])
    _, e, _ = pca(pts)
    normal = e[2]
    palmar = DOWN if foot else FRONT
    normal = normal if normal @ palmar > 0 else -normal  # towards the sole / the palm
    for n in range(1, 6):
        i = n - 1
        across = heads[min(i + 1, 4)] - heads[max(i - 1, 0)]
        if not foot:
            # (2026-12-18, the person: the finger animations were wrong) a finger bends about the line across the
            # knuckles of fingers II-V. The line from the neighbours' heads took the thumb's head for the index
            # finger (its axis was 45 degrees off, the finger bent sideways) and differed joint by joint
            across = heads[4] - heads[1]
        thumb = (not foot) and n == 1
        if thumb:
            across = normal  # the thumb bends across the palm, in the palm's plane: its axis is the palm's normal
        fr = digit_frame(bones(n), across, MED if not thumb else normal)
        tip = centroid(bones(n)[-1])
        flex_way = normal if not thumb else unit(mid([bones(5)[0]]) - mid([bones(1)[0]]))  # the thumb: towards the little finger's side
        N = ROMAN[n]
        if foot:
            digit_vi = 'ngón chân cái' if n == 1 else f'ngón chân {N}'
            digit_en = 'the big toe' if n == 1 else f'toe {n}'
        else:
            digit_vi = 'ngón tay cái' if n == 1 else f'ngón tay {N}'
            digit_en = 'the thumb' if n == 1 else f'finger {n}'
        pre = ('mtp' if foot else 'mcp')
        rk = ('toe' if foot else 'finger') if n > 1 else ('hallux' if foot else 'thumb')
        # --- the joint at the knuckle
        f = fr[0]
        jid = f'{pre}_{n}_r'
        card = f'joint.metatarsophalangeal_{n}' if foot else 'joint.metacarpophalangeal'
        hinge_thumb = thumb
        joint(jid, card, 'hinge' if hinge_thumb else 'ellipsoid', [f['a'], f['b']], [f['b']], f['pivot'], f['ml'], f['along'], band=max(0.006, f['r'] * 1.2))
        at_vi = 'khớp bàn – đốt ngón chân' if foot else 'khớp bàn – đốt ngón tay'
        at_en = 'metatarsophalangeal joint' if foot else 'metacarpophalangeal joint'
        # (2026-12-18) the hand's played turns are smaller than the ranges: the model's fingers rest a little bent, and
        # the full ranges played together (MCP + PIP + DIP) pushed the fingertips into the palm
        d_flex, d_ext = (30, 40) if foot else ((45, 0) if thumb else (50, 20))
        pair(jid, 'flexion', 'extension', 'ml', flex_way, d_flex, d_ext, f'gấp {digit_vi} ở {at_vi}', f'flexion of {digit_en} at the {at_en}',
             f'duỗi {digit_vi} ở {at_vi}', f'extension of {digit_en} at the {at_en}', f'{rk}_mp_flexion', f'{rk}_mp_extension', test=tip,
             rest_b=(30 if d_ext == 0 else None))
        if not thumb:
            # spreading: away from the hand's middle finger / the foot's second toe (the axis of the hand, of the foot)
            ref = 2 if foot else 3
            axis_d = unit(np.cross(f['along'], f['ml']))
            if n == ref:
                # the hand's (foot's) own middle line: this digit is spread to either side
                out = unit(heads[4] - heads[0 if foot else 1]); out = out - f['along'] * (out @ f['along'])
                if foot:
                    words = (f'dạng {digit_vi} ra ngoài', f'abduction of {digit_en} to the lateral side', f'dạng {digit_vi} vào trong', f'abduction of {digit_en} to the medial side')
                else:
                    words = (f'dạng {digit_vi} về phía trụ', f'abduction of {digit_en} to the ulnar side', f'dạng {digit_vi} về phía quay', f'abduction of {digit_en} to the radial side')
                pair(jid, 'abduction_lateral' if foot else 'abduction_ulnar', 'abduction_medial' if foot else 'abduction_radial', axis_d, out, 12, 12, *words,
                     None, None, test=tip, view='front', group='abduction')
            else:
                away = unit(heads[i] - heads[ref - 1])
                away = away - f['along'] * (away @ f['along'])
                pair(jid, 'abduction', 'adduction', axis_d, away, 15, 10, f'dạng {digit_vi}', f'abduction of {digit_en}',
                     f'khép {digit_vi}', f'adduction of {digit_en}', f'{rk}_mp_abduction', None, test=tip, view='front')
        # --- the joints between the phalanges
        names = ['ip'] if n == 1 else ['pip', 'dip']
        for k, f in enumerate(fr[1:]):
            jn = names[k]
            jid = f'{jn}_{n}_r' if not foot else f'{jn}_{n}_r'
            jid = jid if foot else f'{jn}_hand_{n}_r'
            if foot:
                card = {'ip': 'joint.interphalangeal_foot_1', 'pip': f'joint.proximal_interphalangeal_{n}', 'dip': f'joint.distal_interphalangeal_{n}'}[jn]
            else:
                card = 'joint.interphalangeal_hand'
            joint(jid, card, 'hinge', [f['a'], f['b']], [f['b']], f['pivot'], f['ml'], f['along'], band=max(0.004, f['r'] * 1.2))
            where = {'ip': ('khớp gian đốt ngón', 'interphalangeal joint'), 'pip': ('khớp gian đốt ngón gần', 'proximal interphalangeal joint'),
                     'dip': ('khớp gian đốt ngón xa', 'distal interphalangeal joint')}[jn]
            if foot:
                d_flex = {'ip': 40, 'pip': 30, 'dip': 30}[jn]
            else:
                d_flex = {'ip': 50, 'pip': 60, 'dip': 40}[jn]
            pair(jid, 'flexion', 'extension', 'ml', flex_way, d_flex, 0, f'gấp {digit_vi} ở {where[0]}', f'flexion of {digit_en} at the {where[1]}',
                 f'duỗi {digit_vi} ở {where[0]}', f'extension of {digit_en} at the {where[1]}', f'{rk}_{jn}_flexion', f'{rk}_{jn}_extension',
                 test=tip if k == len(fr) - 2 else centroid(f['b']) + (centroid(f['b']) - f['pivot']), rest_b=d_flex * 0.6)
    # a muscle of all the toes (fingers) bends them together: the sets
    pre = 'mtp' if foot else 'mcp'
    ipn = (lambda jn, n: f'{jn}_{n}') if foot else (lambda jn, n: f'{jn}_hand_{n}')
    word = ('toes', 'các ngón chân II–V') if foot else ('fingers', 'các ngón tay II–V')
    for act, vi_act in (('flexion', 'gấp'), ('extension', 'duỗi')):
        ids = []
        for n in range(2, 6):
            ids += [f'{pre}_{n}_{act}', f'{ipn("pip", n)}_{act}', f'{ipn("dip", n)}_{act}']
        SETS[f'{word[0]}_{act}'] = {'motions': ids, 'name': {'vi': f'{vi_act} {word[1]}', 'en': f'{act} of {"toes" if foot else "fingers"} 2 to 5'}}
        big = ('hallux', 'ngón chân cái', 'the big toe') if foot else ('thumb', 'ngón tay cái', 'the thumb')
        SETS[f'{big[0]}_{act}'] = {'motions': [f'{pre}_1_{act}', f'{ipn("ip", 1)}_{act}'], 'name': {'vi': f'{vi_act} {big[1]}', 'en': f'{act} of {big[2]}'}}


# ================================================================ upper limb
def upper_limb():
    L = landmark
    # --- the shoulder girdle
    sc = contact('manubrium', 'clavicle_r')[0]
    ac = contact('clavicle_r', 'scapula_r')[0]
    gh, _ = sphere_fit(mark_points('humerus.head', 'humerus_r'))
    joint('sternoclavicular_r', 'joint.sternoclavicular', 'saddle', ['manubrium', 'clavicle_r'], ['clavicle_r'], sc, Z, ac - sc, band=0.02)
    # (2026-12-19) elevation/depression and protraction/retraction turn about the costoclavicular ligament (the
    # clavicle's costal tuberosity), not the joint's surfaces: turned about the joint, the clavicle's sternal end ran
    # into the manubrium (tools/motions/clip_check.py)
    cc = mark_points('clavicle.costal_tuberosity', 'clavicle_r').mean(0)
    # (2026-12-21) raised, the convex sternal end rolls up and glides down on the manubrium's concave facet (Neumann,
    # "Kinesiology of the Musculoskeletal System", sternoclavicular joint: elevation, roll and slide in opposite
    # directions; Wikipedia "Sternoclavicular joint": in elevation the clavicle moves on the articular disc): it turns about the middle of its own sternal end (its last 15 mm). About the costal tuberosity
    # the end ran 2.3 mm into the manubrium at half the turn (tools/motions/clip_check.py); now 0.3 mm
    cv = V('clavicle_r'); se_c = cv[cv[:, 0] > cv[:, 0].max() - 0.015].mean(0)
    # (2026-12-23) each starts a little on the other side, with the turns of its main muscle's own Play (tools/motions/known.py: the
    # trapezius, the serratus anterior, the rhomboids), so one worked-out shape does for both (tools/motions/shoulder.py). Past 4
    # degrees down the shoulder blade meets rib 7, past 7 back the clavicle's middle meets the first two ribs, as in life
    pair('sternoclavicular_r', 'elevation', 'depression', Z, UP, 26, 4, 'nâng vai (nâng xương đòn)', 'elevation of the shoulder girdle',
         'hạ vai (hạ xương đòn)', 'depression of the shoulder girdle', 'sc_elevation', 'sc_depression', test=ac, view='front', pivot=se_c, rest_a=3, rest_b=10)
    pair('sternoclavicular_r', 'protraction', 'retraction', Y, FRONT, 20, 7, 'đưa vai ra trước', 'protraction of the shoulder girdle',
         'đưa vai ra sau', 'retraction of the shoulder girdle', 'sc_protraction', 'sc_retraction', test=ac, view='front', pivot=cc, rest_a=7, rest_b=15)
    # the clavicle turns about its own length as the arm is raised: its front edge goes up. (2026-12-23) It turns against the
    # shoulder blade too: taken along as one piece the blade swung 5 mm deep through the ribs. Past 20 degrees it meets the manubrium
    move('sternoclavicular_r', 'posterior_rotation', 'long', UP, 0, 20, 'xoay xương đòn ra sau quanh trục dọc', 'backward rotation of the clavicle about its length',
         'sc_rotation', test=mid(['clavicle_r']) + FRONT * 0.02, view='front', moving=['clavicle_r'])
    # the scapula on the clavicle: it turns in its own plane (the glenoid cavity tips up as the arm is raised)
    _, se, _ = pca(V('scapula_r'))
    plane_n = se[2]
    inf_angle = landmark('scapula.inferior_angle')
    joint('acromioclavicular_r', 'joint.acromioclavicular', 'plane', ['clavicle_r', 'scapula_r'], ['scapula_r'], ac, plane_n, inf_angle - ac, band=0.02)
    pair('acromioclavicular_r', 'upward_rotation', 'downward_rotation', plane_n, LAT, 30, 10, 'xoay xương vai lên trên (góc dưới ra ngoài)',
         'upward rotation of the scapula (inferior angle outwards)', 'xoay xương vai xuống dưới (góc dưới vào trong)',
         'downward rotation of the scapula (inferior angle inwards)', 'scapula_upward_rotation', None, test=inf_angle, view='back')
    # (2026-12-23) it glides on the chest wall: as the arm is raised it turns up on the clavicle and tips back at once (Ludewig et al.
    # 2009, PMC2657311: 11 and 19 degrees); turned in its own plane alone it ran 4 mm into rib 6
    along_with('acromioclavicular_upward_rotation', 'acromioclavicular_tilt', 'acromioclavicular_r', axis_of('acromioclavicular_r', 'ap'), 0, 4,
               'xương vai trượt trên thành ngực', 'the shoulder blade gliding on the chest wall')

    elbow_guess = (L('humerus.medial_epicondyle') + L('humerus.lateral_epicondyle')) / 2
    joint('glenohumeral_r', 'joint.glenohumeral', 'spheroid', ['scapula_r', 'humerus_r'], ['humerus_r'], gh, X, elbow_guess - gh, band=0.04,
          names=('khớp vai', 'shoulder joint'))
    # (2026-12-23) the shoulder raised or lowered: the arm keeps hanging at the side and the shoulder blade stays nearly upright, as
    # in a shrug (Wikipedia "Shoulder shrug"; the trapezius's own Play, tools/motions/known.py). Taken along with the clavicle as
    # one piece, the arm swung 30 degrees out to the side
    hanging = ('cánh tay buông thõng', 'the arm hanging down')
    along_with('sternoclavicular_elevation', 'glenohumeral_hanging', 'glenohumeral_r', Z, -3, 26, *hanging)
    along_with('sternoclavicular_elevation', 'glenohumeral_hanging_blade', 'glenohumeral_r', plane_n, 0, 10, *hanging)
    along_with('sternoclavicular_elevation', 'acromioclavicular_upright', 'acromioclavicular_r', plane_n, 0, -10,
               'xương vai giữ gần thẳng đứng', 'the scapula kept nearly upright')
    along_with('sternoclavicular_depression', 'glenohumeral_hanging_down', 'glenohumeral_r', Z, 10, -4, *hanging)
    pair('glenohumeral_r', 'flexion', 'extension', X, FRONT, 70, 30, 'gấp cánh tay', 'flexion of the arm', 'duỗi cánh tay', 'extension of the arm',
         'shoulder_flexion', 'shoulder_extension', test=elbow_guess)
    pair('glenohumeral_r', 'abduction', 'adduction', Z, LAT, 70, 10, 'dạng cánh tay', 'abduction of the arm', 'khép cánh tay', 'adduction of the arm',
         'shoulder_abduction', 'shoulder_adduction', test=elbow_guess, rest_b=40, view='front')
    pair('glenohumeral_r', 'lateral_rotation', 'medial_rotation', 'long', LAT, 40, 40, 'xoay ngoài cánh tay', 'lateral rotation of the arm',
         'xoay trong cánh tay', 'medial rotation of the arm', 'shoulder_lateral_rotation', 'shoulder_medial_rotation',
         test=mid(['humerus_r']) + FRONT * 0.03 + (elbow_guess - gh) * 0.4, view='front')

    # with the arm raised to the side: forward and backward in the level plane (the raised position is held by
    # glenohumeral_abducted, a turn that stays the same from start to end; list it before the movement)
    move('glenohumeral_r', 'abducted', Z, LAT, 90, 90, 'cánh tay dạng 90°', 'the arm held out to the side', test=elbow_guess, view='front', group='posture')
    side_pt = gh + LAT * 0.25
    pair('glenohumeral_r', 'horizontal_adduction', 'horizontal_abduction', Y, FRONT, 60, 20, 'khép ngang cánh tay (đưa cánh tay ra trước khi đang dạng)',
         'horizontal adduction of the arm', 'dạng ngang cánh tay (đưa cánh tay ra sau khi đang dạng)', 'horizontal abduction of the arm',
         None, None, test=side_pt, view='top')
    for k in ('glenohumeral_horizontal_adduction', 'glenohumeral_horizontal_abduction'):
        MOTIONS[k]['with'] = ['glenohumeral_abducted']
    # --- the elbow: the line through the centre of the capitulum and the centre of the trochlea's pulley
    cap, _ = sphere_fit(mark_points('humerus.capitulum', 'humerus_r'))
    tro = mark_points('humerus.trochlea', 'humerus_r')
    ax = unit(tro.mean(0) - cap)
    for _ in range(3):
        tc = circle_axis_point(tro, ax, tro.mean(0))
        ax = unit(tc - cap)
    ulna_head = mark_points('ulna.head', 'ulna_r').mean(0)
    wrist = (L('radius.styloid_process') + L('ulna.styloid_process')) / 2
    elbow = (cap + tc) / 2
    joint('elbow_r', 'joint.elbow', 'hinge', ['humerus_r', 'ulna_r', 'radius_r'], ['ulna_r'], elbow, tc - cap, wrist - elbow, band=0.035)
    # (2026-12-22: 120 degrees, the hand up by the shoulder as the biceps is known for; the models' coronoid process and
    # trochlea stay apart up to there, and meet from 125 on: tools/motions/clip_check.py)
    pair('elbow_r', 'flexion', 'extension', 'ml', FRONT, 120, 0, 'gấp cẳng tay', 'flexion of the forearm', 'duỗi cẳng tay', 'extension of the forearm',
         'elbow_flexion', 'elbow_extension', test=wrist, rest_b=80)

    # --- the forearm: the radius turns about the line from the middle of its head to the head of the ulna (PMC4165238: through
    # the centre of the radial head and the fovea of the ulna's head; DOI 10.12968/hmed.2014.75.2.72: "about a line between the
    # radial head and the ulnar head"). The head's middle = that of its round rim (2026-12-22, the ligament thread: the plain mean of
    # the painted points lay 3.9 mm to one side, and the head swung 5 mm out of its ring instead of turning on the spot)
    head = mark_points('radius.head', 'radius_r'); rh = head.mean(0)
    for _ in range(4):
        rh = circle_axis_point(head, ulna_head - rh, rh)
    joint('radioulnar_r', 'joint.proximal_radioulnar', 'pivot', ['radius_r', 'ulna_r'], ['radius_r'], rh, tc - cap, ulna_head - rh, band=0.03,
          names=('khớp quay – trụ gần và xa', 'proximal and distal radio-ulnar joints'),
          note='the proximal and the distal radio-ulnar joint turn together, about one line (cards joint.proximal_radioulnar and joint.distal_radioulnar)')
    JOINTS['radioulnar_r']['cards'] = ['joint.proximal_radioulnar', 'joint.distal_radioulnar']
    styl = L('radius.styloid_process')
    # pronation: the radius's lower end goes forward and then inward, across the ulna
    pair('radioulnar_r', 'pronation', 'supination', 'long', FRONT, 80, 0, 'sấp cẳng tay', 'pronation of the forearm', 'ngửa cẳng tay', 'supination of the forearm',
         'forearm_pronation', 'forearm_supination', test=styl, rest_b=80, view='front')

    # --- the wrist: both rows of carpal bones turn about the head of the capitate
    cap_head = head_of('capitate_r', centroid('lunate_r'), share=0.3)[2].mean(0)
    ru = unit(L('ulna.styloid_process') - L('radius.styloid_process'))
    mc3 = centroid('metacarpal_3_r')
    hand_along = unit(mc3 - cap_head)
    ru = unit(ru - hand_along * (ru @ hand_along))
    joint('radiocarpal_r', 'joint.radiocarpal', 'ellipsoid', ['radius_r', 'scaphoid_r', 'lunate_r', 'triquetrum_r'], ['scaphoid_r', 'lunate_r', 'triquetrum_r'],
          cap_head, ru, hand_along, band=0.02, names=('khớp cổ tay (khớp quay – cổ tay)', 'wrist joint (radiocarpal joint)'),
          note='the played turn is the whole wrist: the radiocarpal and the midcarpal joint together')
    palm = np.cross(hand_along, ru); palm = palm if palm @ FRONT > 0 else -palm
    pair('radiocarpal_r', 'flexion', 'extension', 'ml', palm, 50, 45, 'gấp bàn tay', 'flexion of the hand at the wrist', 'duỗi bàn tay', 'extension of the hand at the wrist',
         'wrist_flexion', 'wrist_extension', test=mc3)
    pair('radiocarpal_r', 'abduction', 'adduction', 'ap', -ru, 15, 25, 'dạng bàn tay (nghiêng quay)', 'abduction of the hand (radial deviation)',
         'khép bàn tay (nghiêng trụ)', 'adduction of the hand (ulnar deviation)', 'wrist_radial_deviation', 'wrist_ulnar_deviation', test=mc3, view='front')
    fixed('midcarpal_r', 'joint.midcarpal', 'plane', 'lunate_r', 'capitate_r', mobility='slight', pivot=cap_head, names=('khớp giữa cổ tay', 'midcarpal joint'),
          note='moves with the radiocarpal joint in every movement of the wrist')
    fixed('pisotriquetral_r', 'joint.pisiform', 'plane', 'pisiform_r', 'triquetrum_r', mobility='slight', names=('khớp xương đậu', 'pisiform joint'))
    for a, b in (('scaphoid', 'lunate'), ('lunate', 'triquetrum'), ('trapezium', 'trapezoid'), ('trapezoid', 'capitate'), ('capitate', 'hamate')):
        fixed(f'intercarpal_{a}_{b}_r', 'joint.intercarpal', 'plane', f'{a}_r', f'{b}_r', mobility='slight')

    # --- the thumb's saddle joint
    digits('hand')
    f = JOINTS['mcp_1_r']
    flex_axis = np.array(f['axis'])
    cmc = contact('trapezium_r', 'metacarpal_1_r')[0]
    mc1 = unit(np.array(f['pivot']) - cmc)
    flex_axis = unit(flex_axis - mc1 * (flex_axis @ mc1))
    joint('cmc_1_r', 'joint.carpometacarpal_thumb', 'saddle', ['trapezium_r', 'metacarpal_1_r'], ['metacarpal_1_r'], cmc, flex_axis, mc1, band=0.012)
    JOINTS['cmc_1_r']['cards'] = ['joint.carpometacarpal_thumb', 'joint.carpometacarpal']
    tip = centroid('distal_phalanx_hand_1_r')
    ulnar = unit(centroid('metacarpal_5_r') - centroid('metacarpal_1_r'))
    palm_n = flex_axis if flex_axis @ FRONT > 0 else -flex_axis
    pair('cmc_1_r', 'flexion', 'extension', 'ml', ulnar, 20, 20, 'gấp ngón tay cái ở khớp cổ tay – đốt bàn tay', 'flexion of the thumb at the carpometacarpal joint',
         'duỗi ngón tay cái ở khớp cổ tay – đốt bàn tay', 'extension of the thumb at the carpometacarpal joint', 'thumb_cmc_flexion', 'thumb_cmc_extension', test=tip, view='front')
    pair('cmc_1_r', 'abduction', 'adduction', 'ap', palm_n, 40, 0, 'dạng ngón tay cái', 'abduction of the thumb', 'khép ngón tay cái', 'adduction of the thumb',
         'thumb_cmc_abduction', 'thumb_cmc_adduction', test=tip, rest_b=30)
    # opposition: the thumb is bent, lifted off the palm and turned so that its pad faces the fingers
    move('cmc_1_r', 'medial_rotation', 'long', ulnar, 0, 30, 'xoay trong ngón tay cái', 'medial rotation of the thumb',
         test=centroid('metacarpal_1_r') + palm_n * 0.01, view='front')
    SETS['thumb_opposition'] = {'motions': ['cmc_1_abduction', 'cmc_1_flexion', 'cmc_1_medial_rotation'],
                                'name': {'vi': 'đối ngón tay cái', 'en': 'opposition of the thumb'}}
    # the little finger's metacarpal bends forward and turns towards the thumb on the hamate (cupping the palm)
    c5 = contact('hamate_r', 'metacarpal_5_r')[0]
    m5 = JOINTS['mcp_5_r']
    mc5 = unit(np.array(m5['pivot']) - c5)
    ax5 = np.array(m5['axis']); ax5 = unit(ax5 - mc5 * (ax5 @ mc5))
    joint('cmc_5_r', 'joint.carpometacarpal', 'saddle', ['hamate_r', 'metacarpal_5_r'], ['metacarpal_5_r'], c5, ax5, mc5, band=0.01, mobility='slight')
    tip5 = centroid('distal_phalanx_hand_5_r')
    pair('cmc_5_r', 'flexion', 'extension', 'ml', palm_n, 15, 0, 'gấp xương bàn tay V ở khớp cổ tay – đốt bàn tay', 'flexion of the fifth metacarpal at the carpometacarpal joint',
         'duỗi xương bàn tay V ở khớp cổ tay – đốt bàn tay', 'extension of the fifth metacarpal at the carpometacarpal joint', None, None, test=tip5, rest_b=10)
    move('cmc_5_r', 'lateral_rotation', 'long', -ulnar, 0, 10, 'xoay xương bàn tay V về phía ngón tay cái', 'rotation of the fifth metacarpal towards the thumb',
         test=centroid('metacarpal_5_r') + palm_n * 0.01, view='front')
    SETS['little_finger_opposition'] = {'motions': ['cmc_5_flexion', 'cmc_5_lateral_rotation'], 'name': {'vi': 'đối ngón tay út', 'en': 'opposition of the little finger'}}
    for n, carpal in ((2, 'trapezoid'), (3, 'capitate'), (4, 'hamate')):
        fixed(f'cmc_{n}_r', 'joint.carpometacarpal', 'plane', f'{carpal}_r', f'metacarpal_{n}_r', mobility='slight')
    for n in range(2, 5):
        fixed(f'intermetacarpal_{n}_{n + 1}_r', 'joint.intermetacarpal', 'plane', f'metacarpal_{n}_r', f'metacarpal_{n + 1}_r', mobility='slight')


# ================================================================ spine, ribs
def body_ends(v, toward):
    """the middle of the end of a vertebral body that faces `toward` (the body: the front mass of the midline cut)"""
    pts = V(v)
    midline = pts[np.abs(pts[:, 0]) < 0.004]
    order = np.argsort(-midline[:, 2])
    zs = midline[order, 2]
    gaps = np.nonzero(np.diff(zs) < -0.006)[0]
    body = midline[order[:gaps[0] + 1]] if len(gaps) else midline
    c = (body.min(0) + body.max(0)) / 2
    d = unit(np.asarray(toward) - c)
    s = (body - c) @ d
    return c, body[s >= s.max() - (s.max() - s.min()) * 0.15].mean(0)


SEGMENTS = []  # (joint id, upper, lower, label)


def spine():
    L = landmark
    # --- the skull on the atlas: the two cup-shaped facets of the atlas lie on one sphere; its centre is the pivot
    ao = normals_meet('atlas.superior_articular_surface', 'atlas')
    ao[0] = 0
    if not (0.005 < ao[1] - centre('atlas')[1] < 0.06):
        raise SystemExit(f'atlanto-occipital centre {ao}, atlas {centre("atlas")}')
    head = np.array([0, centre('frontal_bone')[1], centre('frontal_bone')[2]])
    seg('atlanto_occipital', 'joint.atlanto_occipital', 'ellipsoid', 'occipital_bone', 'atlas', ao, 'c0', ('khớp đội – chẩm', 'atlanto-occipital joint'))
    dens = L('axis.dens')
    apex = L('axis.apex_of_dens')
    body = L('axis.body')
    # (2026-12-19) the atlas turns about the vertical axis (MSU upper cervical biomechanics: "rotates around the
    # vertical (superior/inferior) Y axis") through the dens (WikiMSK "Atlanto-axial joint": the atlas "pivots around
    # the odontoid process"): about the line from the axis's body to the dens's apex, tilted back 21 degrees, and
    # through a point on the dens's surface, the atlas ran 3 mm into the axis (tools/motions/clip_check.py)
    dens_mid = mark_points('axis.dens', 'axis').mean(0)
    seg('atlanto_axial', 'joint.atlanto_axial_median', 'pivot', 'atlas', 'axis', dens, 'c1', ('khớp đội – trục', 'atlanto-axial joints'), rot_axis=Y,
        rot_pivot=dens_mid,
        cards=['joint.atlanto_axial_median', 'joint.atlanto_axial_lateral'])
    for up, low in zip(SPINE[1:], SPINE[2:]):
        cu, _ = body_ends(up, centroid(low))
        if low == 'sacrum':
            top = L('sacrum.base'); cl = top
        else:
            cl, _ = body_ends(low, centroid(up))
            _, top = body_ends(low, cu)
        _, bottom = body_ends(up, cl)
        disc = (top + bottom) / 2
        disc[0] = 0
        key = (up.split('_')[-1] if up != 'axis' else 'c2')
        name = f'{key.upper()}–{(low.split("_")[-1]).upper() if low != "sacrum" else "S1"}'
        jid = f'intervertebral_{key}_{low.split("_")[-1] if low != "sacrum" else "s1"}'
        card = 'joint.lumbosacral' if low == 'sacrum' else 'joint.intervertebral'
        seg(jid, card, 'symphysis', up, low, disc, key, (f'khớp gian đốt sống {name}', f'intervertebral joint {name}'),
            cards=[card, 'joint.facet'] + (['joint.uncovertebral'] if key in ('c2', 'c3', 'c4', 'c5', 'c6') else []), along=unit(cu - cl))
        # (2026-12-19) below the axis, a neck segment bending to one side turns to the same side with it (WikiMSK
        # "Coupled movements of the spine": ipsilateral, about 0.5 degree per degree; MSU lower cervical
        # biomechanics: "rotation is coupled to the same side with sidebending"); per level, degrees of turn per
        # degree of bend, Ishii et al., Spine 2006: C3-4 0.70, C4-5 0.75, C5-6 0.47, C6-7 0.23 (C2-3 not measured
        # there: WikiMSK's 0.5). Bent without it, C6 ran 1.4 mm into C7 (tools/motions/clip_check.py)
        COUPLE = {'c2': 0.5, 'c3': 0.70, 'c4': 0.75, 'c5': 0.47, 'c6': 0.23}
        if key in COUPLE:
            Jx = JOINTS[jid]; zr = np.array(MOTIONS[f'{jid}_lateral_flexion_right']['axis']); al = np.array(Jx['along'])
            rr = np.array(MOTIONS[f'{jid}_rotation_right']['axis']) * np.sign(MOTIONS[f'{jid}_rotation_right']['to'])
            for side, sg in (('right', 1), ('left', -1)):
                m = MOTIONS[f'{jid}_lateral_flexion_{side}']
                # the bend's turn plus the same-side turn about the segment's length: one turn about their sum
                v = zr * m['to'] + rr * abs(m['to']) * sg * COUPLE[key]
                m['axis'] = r5(unit(v)); m['to'] = round(float(np.linalg.norm(v)), 2) * (1 if m['to'] >= 0 else 1)
                m['coupled_rotation'] = COUPLE[key]
    scc = contact('sacrum', 'coccyx')[0]
    joint('sacrococcygeal', 'joint.sacrococcygeal', 'symphysis', ['sacrum', 'coccyx'], ['coccyx'], scc, X, centroid('coccyx') - scc, band=0.008, mobility='slight')
    tipc = L('coccyx.apex')
    pair('sacrococcygeal', 'flexion', 'extension', X, FRONT, 10, 10, 'gấp xương cụt (đỉnh xương cụt ra trước)', 'flexion of the coccyx (its tip forwards)',
         'duỗi xương cụt (đỉnh xương cụt ra sau)', 'extension of the coccyx (its tip backwards)', None, None, test=tipc)
    # the whole column, and each part of it, bends as one: the sets
    region = lambda j: 'cervical' if JOINTS[j]['level'].startswith('c') else 'thoracic' if JOINTS[j]['level'].startswith('t') else 'lumbar'
    VI = {'flexion': 'gấp', 'extension': 'duỗi', 'lateral_flexion_right': 'nghiêng phải', 'lateral_flexion_left': 'nghiêng trái',
          'rotation_right': 'xoay phải', 'rotation_left': 'xoay trái'}
    EN = {'flexion': 'flexion', 'extension': 'extension', 'lateral_flexion_right': 'lateral flexion to the right', 'lateral_flexion_left': 'lateral flexion to the left',
          'rotation_right': 'rotation to the right', 'rotation_left': 'rotation to the left'}
    PART = {'cervical': ('cột sống cổ', 'the cervical spine', 'neck'), 'thoracic': ('cột sống ngực', 'the thoracic spine', None),
            'lumbar': ('cột sống thắt lưng', 'the lumbar spine', None)}
    for act in VI:
        allm = []
        for part in PART:
            ids = [motion_id(j, act) for j, *_ in SEGMENTS if region(j) == part and motion_id(j, act) in MOTIONS]
            allm += ids
            s = {'motions': ids, 'name': {'vi': f'{VI[act]} {PART[part][0]}', 'en': f'{EN[act]} of {PART[part][1]}'}}
            rk = f'{part}_{act.replace("_right", "").replace("_left", "")}'
            if rk in RANGES:
                s['range'] = range_of(rk)
            SETS[f'{part}_spine_{act}'] = s
        SETS[f'spine_{act}'] = {'motions': allm, 'name': {'vi': f'{VI[act]} cột sống', 'en': f'{EN[act]} of the spine'}}
        tl = [m for m in allm if not MOTIONS[m]['joint'].startswith(('atlanto', 'intervertebral_c'))]
        s = {'motions': tl, 'name': {'vi': f'{VI[act]} cột sống ngực – thắt lưng', 'en': f'{EN[act]} of the thoracic and lumbar spine'}}
        rk = f'thoracolumbar_{act.replace("_right", "").replace("_left", "")}'
        if rk in RANGES:
            s['range'] = range_of(rk)
        SETS[f'thoracolumbar_spine_{act}'] = s


def range_of(rk):
    R = RANGES[rk]
    out = {'values': [{'deg': v, 'source': s_} for v, s_ in R['values']], 'unit': R.get('unit', 'deg')}
    ok = agreed(R)
    if ok:
        out['agreed'] = ok
    return out


def seg(jid, card, kind, up, low, pivot, level, names, rot_axis=None, cards=None, along=None, rot_pivot=None):
    """one segment of the column: the part above turns on the part below. The turns played are the segment's share
    of its part's range (ranges.py segment_play)."""
    from ranges import segment_play
    flex, ext, lb, ar = segment_play(jid)
    joint(jid, card, kind, [up, low], [up], pivot, X, along if along is not None else Y, band=0.012, names=names)
    J = JOINTS[jid]
    J['level'] = level
    if cards:
        J['cards'] = cards
    SEGMENTS.append((jid, up, low))
    top = np.array(pivot) + (np.array(J['along'])) * 0.08
    lab = names
    rk = lambda a: f'{jid}_{a}' if f'{jid}_{a}' in RANGES else None
    pair(jid, 'flexion', 'extension', X, FRONT, flex, ext, f'gấp ở {lab[0]}', f'flexion at the {lab[1]}', f'duỗi ở {lab[0]}', f'extension at the {lab[1]}',
         rk('flexion'), rk('extension'), test=top)
    pair(jid, 'lateral_flexion_right', 'lateral_flexion_left', Z, LAT, lb, lb, f'nghiêng phải ở {lab[0]}', f'lateral flexion to the right at the {lab[1]}',
         f'nghiêng trái ở {lab[0]}', f'lateral flexion to the left at the {lab[1]}', rk('lateral_flexion'), rk('lateral_flexion'), test=top, view='front')
    # turning to the right: a point in front of the axis goes to the right
    ra = rot_axis if rot_axis is not None else J['along']
    pair(jid, 'rotation_right', 'rotation_left', ra, LAT, ar, ar, f'xoay phải ở {lab[0]}', f'rotation to the right at the {lab[1]}',
         f'xoay trái ở {lab[0]}', f'rotation to the left at the {lab[1]}', rk('rotation'), rk('rotation'), test=np.array(pivot) + FRONT * 0.08, view='front',
         pivot=rot_pivot)


def ribs():
    at = lambda k: landmark(k, 'thorax') if k in landmarks('thorax') else None
    last = {}
    up_ids, down_ids = [], []
    for i in range(1, 13):
        for s in 'rl':
            rib = f'rib_{i}_{s}'
            vert = f'vertebra_t{i}'
            head = at(f'joint.costovertebral@{rib}')
            if head is None:
                head = contact(rib, vert)[0]
            tub = at(f'joint.costotransverse@{rib}')
            if tub is None:
                # a floating rib has no joint at its tubercle: it turns as the rib above it does, about a line the same way
                ax = last[s]
            else:
                ax = unit(tub - head)
            last[s] = ax
            jid = f'costovertebral_{i}_{s}'
            v = V(rib)
            front = v[np.argmax(np.linalg.norm(v - head, axis=1))]  # the rib's far end
            out_way = unit(UP + (LAT if s == 'r' else MED) * 0.8 + FRONT * 0.3)  # up, out and forward
            joint(jid, 'joint.costovertebral', 'plane', [rib, vert] + ([f'vertebra_t{i - 1}'] if 1 < i < 11 else []), [rib], head, ax, front - head, band=0.01,
                  names=(f'các khớp sườn – đốt sống của xương sườn {ROMAN[i]}', f'costovertebral joints of rib {i}'))
            JOINTS[jid]['cards'] = ['joint.costovertebral'] + (['joint.costotransverse'] if i < 11 else [])
            JOINTS[jid]['name'] = {'vi': f'các khớp sườn – đốt sống của xương sườn {ROMAN[i]}', 'en': f'costovertebral joints of rib {i}'}
            side = ('phải', 'right') if s == 'r' else ('trái', 'left')
            a, b = pair(jid, 'elevation', 'depression', ax, out_way, 8, 4, f'nâng xương sườn {ROMAN[i]} {side[0]} (hít vào)', f'elevation of {side[1]} rib {i} (breathing in)',
                        f'hạ xương sườn {ROMAN[i]} {side[0]} (thở ra)', f'depression of {side[1]} rib {i} (breathing out)', test=front, view='front')
            up_ids.append(a); down_ids.append(b)
    SETS['ribs_elevation'] = {'motions': up_ids, 'name': {'vi': 'nâng các xương sườn (hít vào)', 'en': 'elevation of the ribs (breathing in)'}}
    SETS['ribs_depression'] = {'motions': down_ids, 'name': {'vi': 'hạ các xương sườn (thở ra)', 'en': 'depression of the ribs (breathing out)'}}
    # ready lists for the muscles of the trunk: one side alone, and the runs of ribs single muscles move
    pick = lambda ids, lo, hi, side: [ids[2 * (i - 1) + k] for i in range(lo, hi + 1) for k, sd in enumerate('rl') if side in (None, sd)]
    for lo, hi in ((1, 12), (1, 2), (2, 5), (3, 5), (9, 12)):
        for side, svi, sen in ((None, '', ''), ('r', ' bên phải', ' on the right'), ('l', ' bên trái', ' on the left')):
            if (lo, hi) == (1, 12) and side is None:
                continue
            run = 'ribs' if (lo, hi) == (1, 12) else f'ribs_{lo}_{hi}'
            which = ('các xương sườn', 'the ribs') if (lo, hi) == (1, 12) else (f'các xương sườn {ROMAN[lo]}–{ROMAN[hi]}', f'ribs {lo}–{hi}')
            tail = f'_{side}' if side else ''
            SETS[f'{run}_elevation{tail}'] = {'motions': pick(up_ids, lo, hi, side), 'name': {'vi': f'nâng {which[0]}{svi} (hít vào)', 'en': f'elevation of {which[1]}{sen} (breathing in)'}}
            SETS[f'{run}_depression{tail}'] = {'motions': pick(down_ids, lo, hi, side), 'name': {'vi': f'hạ {which[0]}{svi} (thở ra)', 'en': f'depression of {which[1]}{sen} (breathing out)'}}
    # the joints at the front of the cage: cartilage, nothing that is played
    for i in range(1, 11):
        for s in 'rl':
            c, rib = f'cartilage.costal_{i}_{s}', f'rib_{i}_{s}'
            if c not in P:
                continue
            fixed(f'costochondral_{i}_{s}', 'joint.costochondral', 'synchondrosis', rib, c, names=(f'khớp sườn – sụn sườn {ROMAN[i]}', f'costochondral joint {i}'))
            if i <= 7:
                st = 'manubrium' if i == 1 else 'sternum_body'
                fixed(f'sternocostal_{i}_{s}', 'joint.sternocostal', 'synchondrosis' if i == 1 else 'plane', c, st, mobility='fixed' if i == 1 else 'slight')
            else:
                fixed(f'interchondral_{i - 1}_{i}_{s}', 'joint.interchondral', 'plane', c, f'cartilage.costal_{i - 1}_{s}', mobility='slight')
    fixed('manubriosternal', 'joint.manubriosternal', 'symphysis', 'manubrium', 'sternum_body', mobility='slight')
    fixed('xiphisternal', 'joint.xiphisternal', 'synchondrosis', 'sternum_body', 'xiphoid_process')


# ================================================================ skull
def skull():
    L = landmark
    lm = lambda k: landmark(k, 'skull')
    # the jaw: one bone, two joints that always move together
    mv = V('mandible')
    head_r = mv[(mv[:, 0] < 0)]
    top_r = head_r[np.argsort(-head_r[:, 1])[:40]]
    # the heads (condyles): the highest points far back on each side
    back = mv[mv[:, 2] < np.percentile(mv[:, 2], 25)]
    cr = back[back[:, 0] < 0]; cl = back[back[:, 0] > 0]
    cond_r = cr[np.argsort(-cr[:, 1])[:30]].mean(0); cond_l = cl[np.argsort(-cl[:, 1])[:30]].mean(0)
    cond_l = cond_r * [-1, 1, 1]  # (one line across, level)
    for_p = lm('mandible.mandibular_foramen')
    for_mid = for_p * [0, 1, 1]
    inc = mid([p for p in ('tooth_41', 'tooth_31') if p in P])
    inc_tip = np.array([0, max(V('tooth_41')[:, 1].max(), V('tooth_31')[:, 1].max()), inc[2]])
    cmid = (cond_r + cond_l) / 2
    joint('temporomandibular', 'joint.temporomandibular', 'bicondylar', ['temporal_bone_r', 'temporal_bone_l', 'mandible'], ['mandible'], cmid, X, inc_tip - cmid, band=0.02,
          names=('khớp thái dương – hàm dưới', 'temporomandibular joint'),
          note='the right and the left joint always move together (one jaw)')
    JOINTS['temporomandibular']['cards'] = ['joint.temporomandibular', 'mandible.head', 'mandible.condylar_process', 'temporal_bone.mandibular_fossa', 'temporal_bone.articular_tubercle']
    # opening wide: the heads turn in their sockets and slide forward onto the articular tubercles at the same time;
    # the two together are a turn about a line across the two mandibular foramina (Moore; Gray)
    lever = np.linalg.norm((inc_tip - for_mid) * [0, 1, 1])
    open_deg = math.degrees(RANGES['jaw_opening']['play_mm'] / 1000 / lever)
    fwd = unit(np.array([0, -0.35, 1.0]))  # forward and a little down, along the slope of the articular tubercles
    # (2026-12-21) about the foramina the heads rose into the skull base as the mouth opened (2 mm into the sphenoid,
    # tools/motions/clip_check.py): as the mouth opens wide the heads slide forwards and DOWN the articular eminence,
    # ending at the articular tubercles (Wikipedia "Posselt's envelope of motion"; Physiopedia "TMJ movements"). The
    # turn is about the line across that takes each head from its fossa to its tubercle (the fossa-to-tubercle step
    # on the model, the 6 mm of the protrusion above) by the opening's angle.
    at = lambda k: np.mean([lm(f'{k}@temporal_bone_{sd}') for sd in 'rl'], axis=0)
    glide = (at('temporal_bone.articular_tubercle') - at('temporal_bone.mandibular_fossa')) * [0, 1, 1]
    glide = fwd * max(float(np.linalg.norm(glide)), 0.006)
    t = math.radians(open_deg); Rm = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    c2 = cmid[1:]; jaw_pivot = np.array([0.0, *np.linalg.solve(np.eye(2) - Rm, c2 + glide[1:] - Rm @ c2)])
    assert np.allclose(rot(cmid, jaw_pivot, X, open_deg), cmid + glide, atol=1e-6) and rot(inc_tip, jaw_pivot, X, open_deg)[1] < inc_tip[1]
    pair('temporomandibular', 'depression', 'elevation', X, DOWN, open_deg, 0, 'hạ hàm dưới (há miệng)', 'depression of the mandible (opening the mouth)',
         'nâng hàm dưới (ngậm miệng)', 'elevation of the mandible (closing the mouth)', 'jaw_opening', None, test=inc_tip, pivot=jaw_pivot, rest_b=open_deg * 0.7)
    move('temporomandibular', 'protrusion', X, FRONT, 0, 1, 'đưa hàm dưới ra trước', 'protrusion of the mandible', 'jaw_protrusion', opp='retrusion',
         test=inc_tip, slide=fwd * 0.006)
    move('temporomandibular', 'retrusion', X, BACK, 1, 0, 'đưa hàm dưới ra sau', 'retrusion of the mandible', None, opp='protrusion', test=inc_tip, slide=fwd * 0.006)
    # to one side: the head of that side turns in place, the other head slides forward and (2026-12-23) a little down its slope,
    # so the line it turns about is not quite upright: level, it ran 1.7 mm into the sphenoid bone
    side_axis = unit(Y + 0.15 * Z)
    lat_deg = math.degrees(RANGES['jaw_lateral']['play_mm'] / 1000 / np.linalg.norm((inc_tip - cond_r) * [1, 0, 1]))
    move('temporomandibular', 'lateral_right', side_axis, LAT, 0, lat_deg, 'đưa hàm dưới sang phải', 'lateral movement of the mandible to the right', 'jaw_lateral',
         opp='lateral_left', test=inc_tip, pivot=cond_r, view='front')
    move('temporomandibular', 'lateral_left', side_axis, MED, 0, lat_deg, 'đưa hàm dưới sang trái', 'lateral movement of the mandible to the left', 'jaw_lateral',
         opp='lateral_right', test=inc_tip, pivot=cond_l, view='front')
    # (2026-12-23) all of these with the teeth a little apart: closed, the back teeth ran 1.7 mm through one another on the way to
    # the side, the front ones 0.3 mm on the way forwards
    apart = ('hai hàm răng hơi tách nhau', 'the teeth a little apart')
    along_with(['temporomandibular_lateral_right', 'temporomandibular_lateral_left', 'temporomandibular_protrusion'], 'temporomandibular_apart',
               'temporomandibular', X, 0, 2, *apart, pivot=jaw_pivot)
    along_with('temporomandibular_retrusion', 'temporomandibular_apart_back', 'temporomandibular', X, 2, 0, *apart, pivot=jaw_pivot)
    # the fixed joints of the skull: every suture and cartilage joint the skull's cards name
    cards = read('content/skull/cards.json')
    cards = cards['cards'] if isinstance(cards, dict) and 'cards' in cards else cards
    cards = list(cards.values()) if isinstance(cards, dict) else cards
    for c in cards:
        cid = c.get('id', '')
        if not cid.startswith('joint.') or cid in ('joint.temporomandibular', 'joint.dentoalveolar'):  # (made above and below)
            continue
        pieces = [x for x in landmarks('skull').values() if x.get('card') == cid or x['id'] == cid]
        if not pieces:
            continue
        p = np.mean([lm(x['id']) for x in pieces], axis=0)
        bones = sorted({x['part'] for x in pieces})
        kind = 'synchondrosis' if cid in ('joint.spheno_occipital', 'joint.petro_occipital_fissure') else 'suture'
        joint(cid[6:], cid, kind, bones, [], p, X, Y, mobility='fixed')
    teeth = [p for p in P if p.startswith('tooth_')]
    for t in sorted(teeth):
        jaw = 'mandible' if t in LOWER_TEETH else ('maxilla_r' if t[6] == '1' else 'maxilla_l')
        fixed(f'gomphosis_{t[6:]}', 'joint.dentoalveolar', 'gomphosis', t, jaw, names=(f'khớp răng – huyệt răng của răng {t[6:]}', f'dento-alveolar joint of tooth {t[6:]}'))


def neck():
    """the hyoid bone and the larynx: no joint with the skeleton (they hang by muscles and ligaments); they are lifted,
    lowered and drawn forward or back as one in swallowing and speaking. The larynx's cartilages are parts of the
    neck's soft tissue (ids as "Add head and neck muscles" names them); they move only where a view has them."""
    larynx = ['larynx.thyroid_cartilage', 'larynx.cricoid_cartilage', 'larynx.arytenoid_cartilage_r', 'larynx.arytenoid_cartilage_l']
    c = centroid('hyoid_bone')
    for jid, moving, names in (('hyoid', ['hyoid_bone'] + larynx, ('xương móng', 'hyoid bone')), ('larynx', larynx, ('thanh quản', 'larynx'))):
        JOINTS[jid] = {'card': None, 'kind': 'syndesmosis', 'mobility': 'free', 'bones': ['hyoid_bone'], 'pivot': r5(c), 'axis': r5(X), 'along': r5(DOWN),
                       'band': 0.02, 'order': 100 - DEPTH['mandible'] - 1, 'moving': moving, 'motions': [], 'name': {'vi': names[0], 'en': names[1]},
                       'note': 'not a joint: held by muscles and ligaments; moved as a whole'}
        for name, way, mm, vi, en, opp in (('elevation', UP, 12, 'nâng', 'elevation of the', 'depression'), ('depression', DOWN, 8, 'hạ', 'depression of the', 'elevation'),
                                           ('protraction', FRONT, 10, 'đưa ra trước', 'forward movement of the', 'retraction'),
                                           ('retraction', BACK, 6, 'đưa ra sau', 'backward movement of the', 'protraction')):
            if jid == 'larynx' and name in ('protraction', 'retraction'):
                continue
            verb = vi.split(' ')[0]
            vi_name = f'{vi} {names[0]}' if ' ' not in vi else f'đưa {names[0]} {vi[4:]}'
            move(jid, name, X, way, 0, 1, vi_name, f'{en} {names[1]}', None, opp=opp, test=c, slide=np.asarray(way) * mm / 1000)

    # the cricothyroid joints (the thyroid cartilage's inferior horns on the cricoid's side facets; the centres are
    # read off the larynx model of "Add head and neck muscles"): the thyroid cartilage tips forward and down on the
    # cricoid about the line through the two joints, which stretches the vocal folds
    cr, cl = np.array([-0.0118, 1.4648, 0.0035]), np.array([0.0118, 1.4648, 0.0035])
    cm = (cr + cl) / 2
    JOINTS['cricothyroid'] = {'card': None, 'kind': 'plane', 'mobility': 'free', 'bones': ['larynx.thyroid_cartilage', 'larynx.cricoid_cartilage'],
                              'pivot': r5(cm), 'axis': r5(unit(cl - cr)), 'along': r5(UP), 'band': 0.006, 'order': 100 - DEPTH['mandible'] - 2,
                              'moving': ['larynx.thyroid_cartilage', 'larynx.epiglottis'], 'motions': [],
                              'name': {'vi': 'khớp nhẫn – giáp', 'en': 'cricothyroid joint'}}
    top = cm + np.asarray(UP) * 0.02 + np.asarray(FRONT) * 0.012
    move('cricothyroid', 'tilt', X, unit(np.asarray(FRONT) + np.asarray(DOWN)), 0, 10, 'nghiêng sụn giáp ra trước', 'forward tilt of the thyroid cartilage', None,
         opp='tilt_back', test=top)
    move('cricothyroid', 'tilt_back', X, unit(np.asarray(FRONT) + np.asarray(DOWN)), 10, 0, 'sụn giáp ngả về sau (trở lại)', 'backward tilt of the thyroid cartilage (return)', None,
         opp='tilt', test=top)


# ================================================================ write
def main():
    lower_limb(); upper_limb(); spine(); ribs(); skull(); neck()
    # (2026-12-19) the larynx hangs from the hyoid (the thyrohyoid membrane joins the thyroid cartilage to it:
    # Wikipedia "Thyrohyoid membrane"; "the larynx is suspended from the hyoid bone": UNM "Laryngeal structure and
    # spaces"): wherever the hyoid is carried (it goes with C3), the larynx's cartilages go too; left behind, they
    # floated in front of the bending neck
    LARYNX = ['larynx.thyroid_cartilage', 'larynx.cricoid_cartilage', 'larynx.arytenoid_cartilage_r', 'larynx.arytenoid_cartilage_l', 'larynx.epiglottis']
    for jid, J in JOINTS.items():
        if jid in ('hyoid', 'larynx', 'cricothyroid'): continue
        if 'hyoid_bone' in J.get('moving', []): J['moving'] += [k for k in LARYNX if k not in J['moving']]
    for m in MOTIONS.values():
        if m['joint'] not in ('hyoid', 'larynx', 'cricothyroid') and 'hyoid_bone' in m.get('moving', []): m['moving'] += [k for k in LARYNX if k not in m['moving']]
    riders.add(JOINTS)   # (the nose, the ears and the small bones in the ear go with the skull: riders.py)
    riders.add(MOTIONS)
    for jid, J in JOINTS.items():
        k = KINDS[J['kind']]
        J['kind_name'] = {'vi': k[0], 'en': k[1]}
        J.pop('kind_name') if jid in ('hyoid', 'larynx') else None  # (not joints)
        if jid in ('hyoid', 'larynx'):
            J.pop('kind')
        if not J['motions']:
            for key in ('moving', 'band', 'order', 'along', 'axis'):
                J.pop(key, None)
    out = {
        'version': 1,
        'about': 'every joint of the skeleton as a movable joint: kind, bones, centre, axes, movements, normal ranges where two sources agree. '
                 'Written by tools/joints/build.py; played by js/muscle_motion.js (a motion without "moving" uses its joint\'s).',
        'sources': SOURCES,
        'joints': JOINTS, 'motions': MOTIONS, 'sets': SETS,
    }
    with open(os.path.join(ROOT, 'content/joints.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    if ANEW:
        with open(os.path.join(ROOT, PLACES), 'w', encoding='utf-8') as f:
            json.dump(USED, f, separators=(',', ':'), sort_keys=True)
    played = [j for j, J in JOINTS.items() if J['motions']]
    print(len(JOINTS), 'joints,', len(played), 'with movements,', len(MOTIONS), 'motions,', len(SETS), 'sets,',
          sum(1 for m in MOTIONS.values() if m.get('range', {}).get('agreed')), 'ranges agreed by two sources;',
          os.path.getsize(os.path.join(ROOT, 'content/joints.json')) // 1024, 'KB')


if __name__ == '__main__':
    main()
