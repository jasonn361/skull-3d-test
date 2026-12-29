"""The throat's and the voice box's Plays (person, 2026-12-22: a Play must visibly move what the muscle acts on, not only
tighten in place; "If muscles pull other muscles then show it").

Pharynx: the three constrictors are one tube, three fans one inside the other, each joined to its fellow of the other side
along the raphe at the back (VTT p. 187, 188; second: Wikipedia "Pharyngeal raphe", "Superior/Middle/Inferior pharyngeal
constrictor muscle"). Each narrows the tube at its own height, both sides together, and the neighbours that lie on it go
along. How far: the back wall comes 5.2 mm forward in a swallow (healthy adults, 320-row CT: from 2.9 to 8.1 mm off the
spine, PMC9291453), and the tube closes fully there (the same study: volume 0 in all but one). The side walls' own way
is not given in it: here each comes in by 9 to 10 mm, about half of the way to the middle.

Voice box: the arytenoid cartilages turn on the cricoid (VTT p. 190; second: Wikipedia "Posterior/Lateral cricoarytenoid
muscle"). How far: living people, dynamic CT (Ma et al., Laryngoscope 2019, core.ac.uk/download/343511315.pdf): 20 to 40
degrees inwards for speech from quiet breathing, 5 to 10 degrees outwards when breathing in.

usage: python3 tools/motions/throat.py [--out trial.json]
"""
import json, os, sys
import numpy as np
from put import put

MM = 0.001
R5 = lambda v: [round(float(x), 5) for x in v]

# heights (mm), from the skull base down; the raphe, and the middle of the right side wall (read off the meshes)
BACK = [[0, 1572, 7], [0, 1559, 8], [0, 1545, 8.5], [0, 1531, 7.5], [0, 1517, 5], [0, 1503, 2.5], [0, 1489, 1.5], [0, 1475, -0.5], [0, 1463, -2.5]]
SIDE = [[-17, 1566, 15], [-20, 1559, 17], [-21, 1552, 18], [-22, 1545, 19], [-22, 1538, 18], [-18, 1531, 14], [-17, 1524, 11], [-17, 1517, 11], [-17, 1510, 12], [-15, 1503, 20]]
FORWARD = {'superior': [2, 4.5, 5.2, 4.8, 2.5, 0.5, 0, 0, 0], 'middle': [0, 0.5, 2.5, 4.8, 5.2, 4, 1.5, 0, 0], 'inferior': [0, 0, 0, 0.5, 2.5, 4, 3.6, 0.6, 0]}
INWARD = {'superior': [4, 7, 8.5, 9, 9, 7, 4, 1.5, 0, 0], 'middle': [0, 0, 0, 1.5, 4, 7, 9, 10, 9, 3]}
# towards the inside of the tube, square to the line from the raphe to the front end: a fan that shortens goes straight
IN = {'superior': (0.62, 0.78), 'middle': (0.85, 0.53)}
FANS = ('superior', 'middle', 'inferior')
# the bones and cartilages each one arises from (VTT p. 187, 188): there it stays
ON = {'superior': ['sphenoid_bone', 'mandible', 'occipital_bone'], 'middle': ['hyoid_bone'], 'inferior': ['larynx.thyroid_cartilage', 'larynx.cricoid_cartilage']}
# the two that run down inside the tube's wall (VTT p. 188: the inner, lengthwise layer; the palatopharyngeus: TeachMeAnatomy "The
# Pharynx", testyhoc.vn "Hầu"): the closing wall takes them along, or they come out through it
INSIDE = {'stylopharyngeus': ['temporal_bone_{s}', 'larynx.thyroid_cartilage'], 'palatopharyngeus': ['palatine_bone_{s}', 'maxilla_{s}', 'larynx.thyroid_cartilage']}


def pharynx():
    J, M, P = {}, {}, {}
    ids = [f'muscle.{k}_pharyngeal_constrictor_{s}' for k in FANS for s in 'rl']
    both = lambda k, v: {f'muscle.{k}_pharyngeal_constrictor_{s}': v for s in 'rl'}
    on = lambda i: {'glide': False, 'on': ON[i.split('.')[1].split('_')[0]]}
    mv = {}
    for k in FANS: mv |= both(k, [R5([0, 0, d * MM]) for d in FORWARD[k]])
    inside = lambda s, reach: {f'muscle.{k}_{s}': {'core': 0.002, 'reach': reach, 'glide': False, 'leads': False, 'on': [b.format(s=s) for b in v]} for k, v in INSIDE.items()}
    J['pharynx_back'] = {'at': [R5(np.array(p) * MM) for p in BACK], 'parts': {i: {'core': 0.002, 'reach': 0.02, **on(i)} for i in ids} | inside('r', 0.02) | inside('l', 0.02), 'move': mv}
    for s in 'rl':
        x = -1 if s == 'l' else 1   # (the lines are the right side's)
        f = lambda v: R5([v[0] * x * MM, v[1] * MM, v[2] * MM])
        mv = {}
        for k in FANS[:2]: mv |= both(k, [f([d * IN[k][0], 0, d * IN[k][1]]) for d in INWARD[k]])
        # (the inferior one's sides stand on the larynx: only its back comes forward)
        J[f'pharynx_side_{s}'] = {'at': [f(p) for p in SIDE], 'parts': {i: {'core': 0.002, 'reach': 0.016, **on(i), **({'leads': False} if 'inferior' in i else {})} for i in ids if i.endswith('_' + s)} | inside(s, 0.016), 'move': mv}
    for k in FANS:
        for s in 'rl':
            M[f'contract.{k}_pharyngeal_constrictor_{s}'] = {'amount': 0}
            P[f'muscle.{k}_pharyngeal_constrictor_{s}'] = [f'contract.{k}_pharyngeal_constrictor_r', f'contract.{k}_pharyngeal_constrictor_l']
    return J, M, P


# The cricoarytenoid joints: the base of the arytenoid on the upper edge of the cricoid's plate. The turn: nearly upright, tipped a
# little outwards, so the vocal process swings outwards and up when the glottis opens (VTT p. 190: turns and tips outwards)
PIVOT = [-5.1, 1474.0, 5.8]
OPENS = [-0.35, -0.94, 0]          # turning this way opens (right side)
OPEN, SHUT = 18, -30               # from the model's half-open rest (5.1 mm between the vocal processes): 9 mm open, or closed
LID = [0, 1481, 27.5]              # the foot of the epiglottis, where the thyroepiglottic ligament holds it
LOWERS = 24                        # degrees the epiglottis tips back over the inlet (a swallow takes it much further, with the tongue and the rising larynx)


def larynx():
    joints, M, P = {}, {}, {}
    u = np.array(OPENS) / np.linalg.norm(OPENS)
    for s in 'rl':
        x = 1 if s == 'r' else -1
        side = {'r': ('phải', 'right'), 'l': ('trái', 'left')}[s]
        a = [u[0], u[1] * x, u[2] * x]      # (mirrored: a turn's axis keeps its x, the others change sign)
        joints[f'cricoarytenoid_{s}'] = {'card': None, 'kind': 'bicondylar', 'mobility': 'free', 'bones': ['larynx.cricoid_cartilage', f'larynx.arytenoid_cartilage_{s}'],
            'pivot': R5(np.array([PIVOT[0] * x, PIVOT[1], PIVOT[2]]) * MM), 'axis': R5(a), 'along': [0.0, 1.0, 0.0], 'band': 0.002, 'order': 71, 'moving': [f'larynx.arytenoid_cartilage_{s}'],
            'name': {'vi': f'khớp nhẫn – phễu {side[0]}', 'en': f'{side[1]} crico-arytenoid joint'}}
        t = lambda **k: {'joint': f'cricoarytenoid_{s}', 'axis': R5(a), 'frame': {'target': [0.0, 1.476, 0.012], 'radius': 0.055, 'view': 'back', 'from': [0.0, 0.8, -0.6]}, **k}
        M[f'cricoarytenoid_opening_{s}'] = t(**{'from': SHUT, 'to': OPEN, 'kind': 'abduction', 'name': {'vi': 'mở thanh môn', 'en': 'opening of the glottis'}, 'opposite': f'cricoarytenoid_closing_{s}'})
        M[f'cricoarytenoid_closing_{s}'] = t(**{'from': OPEN, 'to': SHUT, 'kind': 'adduction', 'name': {'vi': 'khép thanh môn', 'en': 'closing of the glottis'}, 'opposite': f'cricoarytenoid_opening_{s}'})
        M[f'cricoarytenoid_forward_{s}'] = t(**{'from': 0, 'to': 1, 'kind': 'adduction', 'slide': R5([0, 0, 2.2 * MM]), 'name': {'vi': 'kéo sụn phễu ra trước, làm chùng dây thanh', 'en': 'the arytenoid drawn forwards, slackening the vocal fold'}})
        M[f'cricoarytenoid_together_{s}'] = t(**{'from': 0, 'to': 1, 'kind': 'adduction', 'slide': R5([1.9 * x * MM, 0, 0]), 'name': {'vi': 'kéo hai sụn phễu lại gần nhau, khép thanh môn', 'en': 'the arytenoids drawn together, closing the glottis'}})
    # the epiglottis tips back over the inlet, about its foot
    joints['epiglottis'] = {'card': None, 'kind': 'syndesmosis', 'mobility': 'free', 'bones': ['larynx.thyroid_cartilage', 'larynx.epiglottis'], 'pivot': R5(np.array(LID) * MM), 'axis': [1.0, 0.0, 0.0],
        'along': [0.0, 1.0, 0.0], 'band': 0.002, 'order': 72, 'moving': ['larynx.epiglottis'], 'name': {'vi': 'chỗ bám của sụn nắp vào sụn giáp', 'en': 'attachment of the epiglottis to the thyroid cartilage'}}
    M['epiglottis_lowering'] = {'joint': 'epiglottis', 'axis': [1.0, 0.0, 0.0], 'from': 0, 'to': - LOWERS, 'kind': 'flexion', 'name': {'vi': 'hạ sụn nắp, khép lỗ vào thanh quản', 'en': 'lowering of the epiglottis, closing the laryngeal inlet'},
        'frame': {'target': [0.0, 1.488, 0.018], 'radius': 0.06, 'view': 'back', 'from': [0.0, 0.8, -0.6]}}
    both = lambda k: [f'cricoarytenoid_{k}_r', f'cricoarytenoid_{k}_l']
    for s in 'rl':
        P[f'muscle.posterior_crico_arytenoid_{s}'] = both('opening')
        P[f'muscle.lateral_crico_arytenoid_{s}'] = both('closing')
        P[f'muscle.thyro_arytenoid_{s}'] = both('closing') + both('forward')
        # (the model's oblique arytenoid runs on to the epiglottis: its upper part is the aryepiglottic muscle, VTT p. 192)
        P[f'muscle.oblique_arytenoid_{s}'] = both('together') + ['epiglottis_lowering']
    P['muscle.transverse_arytenoid'] = both('together')
    return joints, M, P


# the Play row's words, from the cards' own checked lines (content/neck_muscles/facts.json, "function")
WORDS = {
    'posterior_crico_arytenoid': ('mở thanh môn', 'opens the glottis'), 'lateral_crico_arytenoid': ('khép thanh môn', 'closes the glottis'),
    'thyro_arytenoid': ('khép thanh môn, làm chùng dây thanh', 'closes the glottis and slackens the vocal folds'),
    'oblique_arytenoid': ('khép thanh môn và lỗ vào thanh quản', 'closes the glottis and the laryngeal inlet'),
    'transverse_arytenoid': ('kéo hai sụn phễu lại gần nhau, khép thanh môn', 'draws the arytenoids together, closing the glottis'),
}


if __name__ == '__main__':
    J, M, P = pharynx()
    joints, M2, P2 = larynx(); M |= M2; P |= P2
    if '--out' in sys.argv:
        json.dump({'joins': J, 'joints': joints, 'motions': M, 'helps': {}, 'muscles': P}, open(sys.argv[sys.argv.index('--out') + 1], 'w'), indent=1)
        print('trial written')
        sys.exit()
    put(J, M, P, joints, labels={f'muscle.{m}{s}': w for m, w in WORDS.items() for s in ('_r', '_l', '')})
