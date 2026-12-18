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
joints = {
    'ankle_r': {'pivot': ankle, 'ml': unit(sub(ank_m, ank_l)), 'along': unit(sub(ankle, knee)), 'band': 0.03, 'order': 0},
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
    'joints': {k: {'pivot': r(v['pivot']), 'axis': r(v['ml']), 'along': r(v['along']), 'band': v['band'], 'order': v['order']} for k, v in joints.items()},
    'motions': motions,
    'muscles': ACTS,
    'groups': GROUPS,
}
json.dump(out, open('content/lower_limb_muscles/motions.json', 'w'), ensure_ascii=False, indent=1)
print({k: (v['from'], v['to']) for k, v in motions.items()}, len(ACTS), 'muscles')
