"""The movements a muscle's own card names, but its lists lacked (2026-12-23).

A muscle's Play shows one movement; the others it has stand in motions.json "helps": there it turns red as a helper, in the
Play of the muscle whose main movement that is and with the joint's own button (js/joint_motion.js). Every muscle's lists were
read against the action on its card (facts.json, two sources each). These lacked one: the lats stayed pale when the arm was
brought down to the side, the muscles of chewing when the jaw went forward, back or sideways, and so on. Left out: a muscle
drawn as one part whose fibres do opposite things (the trapezius lifts and lowers the shoulder blade).

{s} is the muscle's own side, {o} the other one ("right", "left"); {_s} the ending of the ribs' movements ('' or '_l').
A Play made of turns of its own (motions.json "base_motion": the shoulder's, the hyoid's) gets the helper too.

    python3 tools/motions/also.py      (idempotent; after known.py, shoulder.py, face.py and throat.py, before groups.py and carry.py)
"""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
LAYERS = ['lower_limb_muscles', 'upper_limb_muscles', 'head_muscles', 'neck_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles']
NECK = ['intervertebral_c2_c3', 'intervertebral_c3_c4', 'intervertebral_c4_c5', 'intervertebral_c5_c6', 'intervertebral_c6_c7', 'intervertebral_c7_t1']
HEAD = ['atlanto_occipital', 'atlanto_axial']

# muscle: (the fact that says so, the movements of content/joints.json; or a function of the ones it has, for the spine's segments)
ALSO = {
    'latissimus_dorsi': ('f.latissimus_dorsi.action', ['glenohumeral_adduction{_s}']),
    'plantaris': ('f.m.plantaris.a', ['knee_flexion']),
    'dorsal_interossei_hand': ('f.upper_limb_muscles.dorsal_interossei_hand.action', ['mcp_3_abduction_ulnar']),   # (the middle finger goes to either side)
    # chewing. One side alone draws the jaw to the other side: Wikipedia "Lateral pterygoid muscle" ("contralateral excursion"),
    # Elsevier Complete Anatomy "Medial pterygoid muscle" ("to the opposite side")
    'temporalis': ('f.muscle.temporalis.action', ['temporomandibular_retrusion']),
    'lateral_pterygoid': ('f.muscle.lateral_pterygoid.action', ['temporomandibular_depression', 'temporomandibular_lateral_{o}']),
    'medial_pterygoid': ('f.muscle.medial_pterygoid.action', ['temporomandibular_protrusion', 'temporomandibular_lateral_{o}']),
    'mylohyoid': ('f.muscle.mylohyoid.action', ['temporomandibular_depression']),
    'digastric': ('f.muscle.digastric.action', ['hyoid_elevation']),
    'geniohyoid': ('f.muscle.geniohyoid.action', ['hyoid_elevation']),
    'thyrohyoid': ('f.muscle.thyrohyoid.action', ['hyoid_depression']),
    # the neck
    'sternocleidomastoid': ('f.muscle.sternocleidomastoid.action', [f'{j}_flexion' for j in NECK]),
    'scalenus_anterior': ('f.muscle.scalenus_anterior.action', [f'{j}_flexion' for j in NECK] + ['costovertebral_1_elevation{_s}']),
    'scalenus_medius': ('f.muscle.scalenus_medius.action', ['costovertebral_1_elevation{_s}']),
    'scalenus_posterior': ('f.muscle.scalenus_posterior.action', ['costovertebral_2_elevation{_s}']),
    'obliquus_capitis_superior': ('f.muscle.obliquus_capitis_superior.action', ['atlanto_occipital_lateral_flexion_{s}']),
    'splenius_capitis': ('f.splenius_capitis.action', [f'{j}_extension' for j in HEAD + NECK]),
    'splenius_cervicis': ('f.splenius_cervicis.action', [f'{j}_extension' for j in NECK]),
    # the back: to the side at the segments where it bends the spine back
    'multifidus': ('f.multifidus.action', lambda has: [m.replace('_extension', '_lateral_flexion_{s}') for m in has if m.endswith('_extension')]),
    'spinalis': ('f.spinalis.action', lambda has: [m.replace('_extension', '_lateral_flexion_{s}') for m in has if m.endswith('_extension')]),
    # the arm drawn across the chest is the pectoralis major's own Play, and the coracobrachialis helps there (shoulder.py)
    'pectoralis_major': ('f.upper_limb_muscles.pectoralis_major.action', ['glenohumeral_horizontal_adduction']),
    'coracobrachialis': ('f.upper_limb_muscles.coracobrachialis.action', ['glenohumeral_horizontal_adduction']),
}
# a Play of its own turns that the muscle does not help with, though it has the movement: the stylohyoid draws the hyoid up and
# back, the geniohyoid up and forward
NOT = {'geniohyoid': ['hyoid_up_back']}


def main():
    J = json.load(open(os.path.join(ROOT, 'content/joints.json'), encoding='utf-8'))['motions']
    path = lambda L, f: os.path.join(ROOT, 'content', L, f)
    D = {L: json.load(open(path(L, 'motions.json'), encoding='utf-8')) for L in LAYERS}
    facts = {f['id'] for L in LAYERS for f in json.load(open(path(L, 'facts.json'), encoding='utf-8'))['facts']}
    base = {k: m['base_motion'] for d in D.values() for k, m in d['motions'].items() if m.get('base_motion')}
    done = set()
    for L, d in D.items():
        new = {}
        for pid in d['muscles']:
            b, side = re.sub(r'_[rl]$', '', pid[7:]), pid[-1] if pid[-2:] in ('_r', '_l') else 'r'
            if b not in ALSO: continue
            fact, ms = ALSO[b]; assert fact in facts, f'{b}: no fact {fact}'
            mine = d['muscles'][pid] + d.get('helps', {}).get(pid, [])
            ms = [m.format(s={'r': 'right', 'l': 'left'}[side], o={'r': 'left', 'l': 'right'}[side], _s={'r': '', 'l': '_l'}[side]) for m in (ms(mine) if callable(ms) else ms)]
            # (the left arm's movements are the right one's mirrored, shoulder.py: it has no joints of its own in joints.json)
            for m in ms: assert m in J or re.sub(r'_l$', '', m) in J, f'{b}: no movement {m}'
            ms += [k for k, x in base.items() if x in ms and k not in NOT.get(b, [])]
            add = [m for m in ms if m not in mine]
            if add: d.setdefault('helps', {}).setdefault(pid, []).extend(add); new[pid[7:]] = add
            done.add(b)
        if new: json.dump(d, open(path(L, 'motions.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        for k, l in new.items(): print(f'{L}: {k} also', ', '.join(l))
    if set(ALSO) - done: sys.exit(f'no such muscle: {sorted(set(ALSO) - done)}')
    print('ALSO: every movement of the list is there')


if __name__ == '__main__': main()
