"""Muscle motions (2026-12-17): the joints of the leg and each muscle's main action, for js/muscle_motion.js.
Writes content/lower_limb_muscles/motions.json from the leg's landmarks (the joint axes) and manifests.
Only main actions that the standard texts agree on are listed (sources: OpenStax Anatomy and Physiology 2e,
tables 11.x for the lower limb; Moore, Clinically Oriented Anatomy, lower limb muscle tables).
python3 tools/muscles/build_motions.py"""
import json, math
L = {x['id']: x for x in json.load(open('models/lower_limb/landmarks.json'))['landmarks']}
LEG = {p['id']: p for p in json.load(open('models/lower_limb/manifest.json'))['parts']}

def sub(a, b): return [a[i] - b[i] for i in range(3)]
def add(a, b): return [a[i] + b[i] for i in range(3)]
def mul(a, k): return [x * k for x in a]
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def unit(a): n = math.sqrt(dot(a, a)); return [x / n for x in a]
def r(a): return [round(x, 5) for x in a]
def rot(v, p, axis, deg):  # Rodrigues, about a line through p
    k = unit(axis); x = sub(v, p); t = math.radians(deg)
    return add(add(add(mul(x, math.cos(t)), mul(cross(k, x), math.sin(t))), mul(k, dot(k, x) * (1 - math.cos(t)))), p)
c = lambda k: LEG[k]['center']
ANTERIOR, LATERAL = [0, 0, 1], [-1, 0, 0]  # app frame of the right leg (the patella is in front, the fibula outside)

FOOT = [k for k in LEG if k not in ('hip_bone_r', 'femur_r', 'patella_r', 'tibia_r', 'fibula_r')]
LEGB = ['tibia_r', 'fibula_r', 'patella_r'] + FOOT  # (the kneecap goes with the leg: it rides on its ligament)
THIGH = ['femur_r'] + LEGB

# the joints: pivot, flexion axis (medial-lateral), the long axis of the moving side
ank_m, ank_l = L['tibia.medial_malleolus']['p'], L['fibula.lateral_malleolus']['p']
ankle = mul(add(ank_m, ank_l), 0.5)
kn_m, kn_l = L['femur.medial_epicondyle']['p'], L['femur.lateral_epicondyle']['p']
knee = mul(add(kn_m, kn_l), 0.5)
head = L['femur.head']
hip = sub(head['p'], mul(unit(head['n']), 0.022))  # the femoral head's centre: ~22 mm in from its surface
# (2026-12-19) the ankle's axis by the malleoli's tips, as content/joints.json has it (tools/joints/build.py)
_JA = json.load(open('content/joints.json'))['joints']['ankle_r']
joints = {
    'ankle_r': {'pivot': _JA['pivot'], 'ml': _JA['axis'], 'along': unit(sub(ankle, knee)), 'band': 0.03, 'order': 0},
    'knee_r': {'pivot': knee, 'ml': unit(sub(kn_m, kn_l)), 'along': unit(sub(ankle, knee)), 'band': 0.035, 'order': 1},
    'hip_r': {'pivot': hip, 'ml': unit(sub(kn_m, kn_l)), 'along': unit(sub(knee, hip)), 'band': 0.04, 'order': 2},
}

def axis_for(j, kind):
    J = joints[j]
    if kind == 'ml': return J['ml']
    if kind == 'ap': return unit(cross(J['along'], J['ml']))
    return J['along']  # 'long': turning about the bone's own length

# name, joint, axis kind, test point, the way the test point should go at a positive angle, from, to (degrees)
MOTIONS = {
    'ankle_plantarflexion': ('ankle_r', 'ml', c('distal_phalanx_1_r'), joints['ankle_r']['along'], 0, 40, 'gấp gan chân', 'plantar flexion'),
    'ankle_dorsiflexion': ('ankle_r', 'ml', c('distal_phalanx_1_r'), joints['ankle_r']['along'], 0, -20, 'gấp mu chân', 'dorsiflexion'),
    'knee_flexion': ('knee_r', 'ml', ankle, mul(ANTERIOR, -1), 0, 80, 'gấp cẳng chân', 'knee flexion'),
    'knee_extension': ('knee_r', 'ml', ankle, mul(ANTERIOR, -1), 70, 0, 'duỗi cẳng chân', 'knee extension'),
    'hip_flexion': ('hip_r', 'ml', knee, ANTERIOR, 0, 60, 'gấp đùi', 'hip flexion'),
    'hip_extension': ('hip_r', 'ml', knee, ANTERIOR, 50, -10, 'duỗi đùi', 'hip extension'),
    'hip_abduction': ('hip_r', 'ap', knee, LATERAL, 0, 30, 'dạng đùi', 'hip abduction'),
    'hip_adduction': ('hip_r', 'ap', knee, LATERAL, 25, -5, 'khép đùi', 'hip adduction'),
    'hip_lateral_rotation': ('hip_r', 'long', c('patella_r'), LATERAL, 0, 35, 'xoay ngoài đùi', 'lateral rotation of the hip'),
}
MOVING = {'ankle_r': FOOT, 'knee_r': LEGB, 'hip_r': THIGH}

OPPOSITE = {'ankle_plantarflexion': 'ankle_dorsiflexion', 'knee_flexion': 'knee_extension', 'hip_flexion': 'hip_extension',
            'hip_abduction': 'hip_adduction'}
OPPOSITE.update({v: k for k, v in list(OPPOSITE.items())})
motions = {}
for k, (j, kind, test, way, a0, a1, vi, en) in MOTIONS.items():
    J, ax = joints[j], axis_for(j, kind)
    s = 1 if dot(sub(rot(test, J['pivot'], ax, 10), test), way) > 0 else -1  # a positive angle moves the test point `way`
    motions[k] = {'joint': j, 'axis': r(ax), 'from': a0 * s, 'to': a1 * s, 'moving': MOVING[j], 'name': {'vi': vi, 'en': en}}
    if k in OPPOSITE: motions[k]['opposite'] = OPPOSITE[k]
    # where the camera looks while it plays: the joint and the part that moves, at both ends of the action
    END = {'ankle_r': c('distal_phalanx_2_r'), 'knee_r': ankle, 'hip_r': knee}[j]
    e0, e1 = rot(END, J['pivot'], ax, motions[k]['from']), rot(END, J['pivot'], ax, motions[k]['to'])
    pts = [J['pivot'], e0, e1]
    mid = [sum(q[i] for q in pts) / 3 for i in range(3)]
    span = max(math.dist(a, b) for a in pts for b in pts)
    motions[k]['frame'] = {'target': r(mid), 'radius': round(span * 4.5 + 0.2, 3), 'view': 'right' if kind == 'ml' else 'front'}

# the foot's small joints (2026-12-18): taken from content/joints.json (thread "Set up movable joints across the
# skeleton": pivots, axes and ranges from the bones and sourced ranges), so toe actions use the same joints everywhere
JS = json.load(open('content/joints.json'))
TOE_JOINTS = [k for k in JS['joints'] if k.endswith('_r') and k.split('_')[0] in ('mtp', 'ip', 'pip', 'dip') and '_hand_' not in k]
foot_joints = {}
for k in TOE_JOINTS:
    J = JS['joints'][k]
    # order: further out than the ankle (0 here), keeping joints.json's own order between the toe joints
    foot_joints[k] = {'pivot': J['pivot'], 'axis': J['axis'], 'along': J['along'], 'band': J['band'], 'order': J['order'] - 200, 'moving': J['moving']}
    for mid in J['motions']:
        mo = {x: JS['motions'][mid][x] for x in ('joint', 'axis', 'from', 'to', 'name', 'opposite', 'frame') if x in JS['motions'][mid]}
        motions[mid] = mo
SET = lambda name: JS['sets'][name]['motions']
def toes(kind, *nums): return ['%s_%d_%s' % (j, n, kind) for n in nums for j in (('mtp', 'ip') if n == 1 else ('mtp', 'pip', 'dip'))]

M = lambda *names: ['muscle.%s_r' % n for n in names]
ACTS = {}
def act(motion, *names):
    for m in M(*names): ACTS.setdefault(m, []).append(motion)
act('hip_extension', 'gluteus_maximus')
act('hip_abduction', 'gluteus_medius', 'gluteus_minimus', 'tensor_fasciae_latae')
act('hip_lateral_rotation', 'piriformis', 'superior_gemellus', 'inferior_gemellus', 'obturator_internus', 'obturator_externus', 'quadratus_femoris')
act('hip_flexion', 'iliacus', 'psoas_major', 'sartorius')
act('knee_extension', 'rectus_femoris', 'vastus_lateralis', 'vastus_medialis', 'vastus_intermedius')
act('hip_adduction', 'pectineus', 'adductor_longus', 'adductor_brevis', 'adductor_magnus', 'gracilis')
act('knee_flexion', 'biceps_femoris', 'short_head_of_biceps_femoris', 'semitendinosus', 'semimembranosus', 'popliteus')
act('ankle_dorsiflexion', 'tibialis_anterior', 'extensor_digitorum_longus', 'extensor_hallucis_longus', 'fibularis_tertius')
act('ankle_plantarflexion', 'gastrocnemius', 'soleus', 'plantaris', 'tibialis_posterior', 'flexor_digitorum_longus', 'flexor_hallucis_longus', 'fibularis_longus', 'fibularis_brevis')

# the toes (OpenStax 2e table 11.x, TeachMeAnatomy foot/leg pages, Wikipedia muscle pages: the same main actions)
def acts(motions_, *names):
    for m in M(*names): ACTS.setdefault(m, []).extend(motions_)
acts(SET('toes_extension'), 'extensor_digitorum_longus')
acts(SET('hallux_extension'), 'extensor_hallucis_longus')
acts(SET('toes_flexion'), 'flexor_digitorum_longus', 'quadratus_plantae')  # quadratus plantae: pulls on the long flexor's tendon
acts(SET('hallux_flexion'), 'flexor_hallucis_longus')
acts(toes('extension', 2, 3, 4), 'extensor_digitorum_brevis')  # toes 2-4
acts(['mtp_1_extension'], 'extensor_hallucis_brevis')
acts(['mtp_1_abduction', 'mtp_1_flexion'], 'abductor_hallucis')
acts(['pip_%d_flexion' % n for n in (2, 3, 4, 5)] + ['mtp_%d_flexion' % n for n in (2, 3, 4, 5)], 'flexor_digitorum_brevis')
acts(['mtp_5_abduction', 'mtp_5_flexion'], 'abductor_digiti_minimi')
acts(['mtp_%d_flexion' % n for n in (2, 3, 4, 5)] + ['%s_%d_extension' % (j, n) for n in (2, 3, 4, 5) for j in ('pip', 'dip')], 'lumbricals')
acts(['mtp_1_flexion'], 'flexor_hallucis_brevis')
acts(['mtp_1_adduction'], 'adductor_hallucis')
acts(['mtp_5_flexion'], 'flexor_digiti_minimi_brevis')
acts(['mtp_%d_%s' % (n, k) for n in (3, 4, 5) for k in ('adduction', 'flexion')], 'plantar_interossei')  # toes 3-5 toward toe 2
acts(['mtp_2_abduction_medial', 'mtp_2_abduction_lateral'] + ['mtp_%d_abduction' % n for n in (3, 4)] +
     ['mtp_%d_flexion' % n for n in (2, 3, 4)], 'dorsal_interossei')  # toes 2-4 away from toe 2's line
# a muscle that moves many toe joints shows its action as one phrase (the action fact on its card), not every joint's
import sys; sys.path.insert(0, 'tools/muscles'); import leg_info
LABELS = {}
# (2026-12-18, the person: the card says what the muscle moves) every muscle shows its action fact, not joint names
for mid, lst in ACTS.items():
    a = leg_info.INFO.get(mid[len('muscle.'):-2], {}).get('a')
    if a:
        LABELS[mid] = {'vi': a[1], 'en': a[0]}
STATIC = M('iliotibial_tract', 'calcaneal_tendon')  # band and tendon: they move with their muscles, no action of their own

# the muscle groups of the parts tree (content/leg_muscles_view/tree.json): a group's card plays its members together
GROUPS = {}
def walk(n):
    if isinstance(n, dict):
        if n.get('kind') == 'group' and str(n.get('id', '')).startswith('m_'):
            ids = [c + '_r' for c in n['children'] if isinstance(c, str)]
            if any(i in ACTS for i in ids): GROUPS[n['id']] = ids
        for ch in n.get('children', []): walk(ch)
for n in json.load(open('content/leg_muscles_view/tree.json'))['nodes']: walk(n)

out = {
    'version': 2,
    'about': 'joints and main actions for the muscle motion (js/muscle_motion.js); written by tools/muscles/build_motions.py',
    'joints': {**{k: {'pivot': r(v['pivot']), 'axis': r(v['ml']), 'along': r(v['along']), 'band': v['band'], 'order': v['order']} for k, v in joints.items()}, **foot_joints},
    'motions': motions,
    'muscles': ACTS,
    'groups': GROUPS,
    'static': STATIC,
    'labels': LABELS,
}
missing = [m for k in ACTS for m in ACTS[k] if m not in motions]
assert not missing, missing
json.dump(out, open('content/lower_limb_muscles/motions.json', 'w'), ensure_ascii=False, indent=1)
print({k: (v['from'], v['to']) for k, v in motions.items()}, len(ACTS), 'muscles')
