"""The face muscles' Plays (person, 2026-12-22: "nothing moves it doesnt move anything" on the platysma, "same for the
nasalis", "If muscles pull other muscles then show it", "Like the zygomaticus major"): each one moves what it is
inserted on (the corner of the mouth, a lip, the eyelid, the eyebrow), and whatever else is fastened there goes along.

Writes into content/head_muscles/motions.json and content/neck_muscles/motions.json:
  motions  contract.<muscle>: its fixed end, its line of pull
  joins    the places where muscles hold on to one another, with who meets there and how far each one moves it
  helps    who works with it

Who meets where: only what the VTT book and a second source both say (the attachment facts in content/head_muscles/
facts.json, all cross-checked; VTT = Bai giang giai phau, Dai hoc Vo Truong Toan, 2026):
  corner of the mouth  zygomaticus major, levator anguli oris, risorius (VTT p. 32), depressor anguli oris, buccinator,
                       orbicularis oris (VTT p. 33), platysma (p. 37: it draws the lower lip down with the depressors);
                       second: StatPearls "Anatomy, Head and Neck, Lips" (NBK507900) and Radiopaedia "Modiolus (mouth)"
  upper lip            levator labii superioris alaeque nasi, levator labii superioris, zygomaticus minor (VTT p. 32),
                       orbicularis oris; second: StatPearls (the lip elevators insert into the orbicularis oris)
  lower lip            depressor labii inferioris (VTT p. 32), mentalis (p. 33: raises the lower lip), platysma (p. 37),
                       orbicularis oris; second: Wikipedia "Depressor labii inferioris muscle", "Mentalis", "Platysma muscle"

Which way: along the muscle's own line, from the place it moves to its origin. How far: measured in healthy adults at the
strongest contraction (S1 = PMC9911205, the corner of the mouth in a smile, 168 adults and children; S2 = PMC4486482,
table 1; S3 = PMC8890869, 53 adults):
  smile 9.4 mm (S1, men), 7.3 to 8.8 mm (S2)            lowering the corners 5.9 low cheek, 6.4 chin (S3)
  corner raised (canine) 7.0 mm (S3)                      lower lip pushed up 5.4 mm at the corners (S3)
usage: python3 tools/motions/face.py [--out trial.json]   (trial: for JOINS=trial.json node tests/motion_pull.mjs)
"""
import json, os, sys
import numpy as np
from put import put

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
u = lambda v: np.asarray(v, float) / np.linalg.norm(v)
R5 = lambda v: [round(float(x), 5) for x in v]
MM = 0.001

# places, right side, in metres (read off the meshes: tools note in each line)
CORNER = np.array([-0.0303, 1.5335, 0.0693])   # middle of the four patches where zygomaticus major, risorius, depressor anguli oris and buccinator touch the lips
CORNER_LINE = [[-0.0272, 1.5440, 0.0728], CORNER, [-0.0296, 1.5252, 0.0690]]   # those patches' upper and lower ends
UPPER = [[-0.0240, 1.5382, 0.0787], [-0.0170, 1.5419, 0.0862], [-0.0070, 1.5444, 0.0888]]   # along the middle of the upper lip
LOWER = [[-0.0240, 1.5241, 0.0755], [-0.0170, 1.5200, 0.0814], [-0.0070, 1.5181, 0.0865]]   # along the middle of the lower lip
LIP = {'core': 0.0105, 'reach': 0.021}         # a lip goes whole (it is 19 mm high), the other lip stays
# where the lips meet, and the eyelids (a little above the lower lid's edge: the upper lid does most of the way, 11.5 mm in
# the model's eye, 11.5 mm measured in S3), read off the edges of the two openings
LIPS_MEET = [[-0.0236, 1.5291, 0.0775], [-0.0180, 1.5299, 0.0855], [-0.0100, 1.5300, 0.0902], [0, 1.5300, 0.0917], [0.0100, 1.5300, 0.0902], [0.0180, 1.5299, 0.0855], [0.0236, 1.5291, 0.0775]]
LIDS_MEET = [[-0.0435, 1.5892, 0.0690], [-0.0390, 1.5880, 0.0748], [-0.0350, 1.5871, 0.0768], [-0.0310, 1.5866, 0.0781], [-0.0270, 1.5867, 0.0783], [-0.0230, 1.5878, 0.0776], [-0.0190, 1.5888, 0.0763], [-0.0155, 1.5889, 0.0752]]

# the edge of the upper eyelid, and how far below it the lower lid's edge lies
LID = [[-0.0440, 1.5897, 0.0673], [-0.0393, 1.5950, 0.0753], [-0.0351, 1.5963, 0.0782], [-0.0310, 1.5966, 0.0796], [-0.0269, 1.5961, 0.0792], [-0.0229, 1.5946, 0.0781], [-0.0186, 1.5919, 0.0760], [-0.0154, 1.5893, 0.0742]]
LID_LOW = [[-0.0438, 1.5887, 0.0677], [-0.0391, 1.5861, 0.0738], [-0.0351, 1.5850, 0.0759], [-0.0310, 1.5846, 0.0771], [-0.0270, 1.5847, 0.0774], [-0.0229, 1.5859, 0.0768], [-0.0189, 1.5874, 0.0760], [-0.0153, 1.5884, 0.0737]]
# the upper lid half way up (5 mm over its edge): it comes down round the eye, not straight through where the eyeball lies
LID_FRONT = [[-0.0420, 1.5945, 0.0705], [-0.0392, 1.5988, 0.0735], [-0.0351, 1.6005, 0.0760], [-0.0310, 1.6010, 0.0772], [-0.0269, 1.6005, 0.0770], [-0.0229, 1.5990, 0.0758], [-0.0190, 1.5965, 0.0745]]
# the levator palpebrae from its origin to its front edge, along its middle, and on behind the closed lid: it runs along this
# line, over the superior rectus under it
LIFTER = [[-0.0155, 1.6037, 0.0320], [-0.0195, 1.6032, 0.0380], [-0.0220, 1.6036, 0.0430], [-0.0245, 1.6049, 0.0480], [-0.0265, 1.6062, 0.0530], [-0.0285, 1.6073, 0.0580], [-0.0300, 1.6078, 0.0625], [-0.0308, 1.6076, 0.0665], [-0.0310, 1.6065, 0.0700], [-0.0310, 1.6046, 0.0730], [-0.0310, 1.6026, 0.0752], [-0.0310, 1.6006, 0.0764]]
LIFTER_ON = [[-0.0310, 1.5980, 0.0751], [-0.0310, 1.5940, 0.0749], [-0.0310, 1.5900, 0.0749], [-0.0310, 1.5865, 0.0746]]
# the eyebrow: between the two brows, its inner end, then outwards along the upper edge of the orbicularis oculi
BROW = [[-0.0040, 1.6190, 0.0868], [-0.0105, 1.6080, 0.0822], [-0.0190, 1.6130, 0.0850], [-0.0300, 1.6162, 0.0832], [-0.0410, 1.6148, 0.0766], [-0.0495, 1.6110, 0.0668]]
# edges that are held: the frontalis in the galea, the occipitalis on the upper nuchal line, the temporoparietalis above the ear
FRONTALIS_TOP = [[-0.0048, 1.6626, 0.0784], [-0.0125, 1.6689, 0.0734], [-0.0201, 1.6723, 0.0683], [-0.0299, 1.6736, 0.0619], [-0.0399, 1.6724, 0.0538], [-0.0493, 1.6669, 0.0476], [-0.0560, 1.6570, 0.0451]]
OCCIPITALIS_LOW = [[-0.0172, 1.5861, -0.0941], [-0.0272, 1.5876, -0.0903], [-0.0376, 1.5873, -0.0810], [-0.0476, 1.5874, -0.0706], [-0.0569, 1.5903, -0.0595]]
TEMPOROPARIETALIS_LOW = [[-0.0585, 1.5930, -0.0587], [-0.0627, 1.5853, -0.0449], [-0.0649, 1.5814, -0.0299], [-0.0619, 1.5774, -0.0150], [-0.0667, 1.6027, 0.0139], [-0.0680, 1.6274, 0.0289], [-0.0621, 1.6466, 0.0388]]
# ... and the edge of the temporoparietalis in the galea, from the front over the top to the back, and the ear it runs down to
TEMPOROPARIETALIS_TOP = [[-0.0550, 1.6577, 0.0449], [-0.0549, 1.6651, 0.0358], [-0.0553, 1.6729, 0.0211], [-0.0568, 1.6765, 0.0069], [-0.0587, 1.6775, -0.0060], [-0.0621, 1.6771, -0.0182], [-0.0664, 1.6718, -0.0381], [-0.0648, 1.6660, -0.0486], [-0.0622, 1.6587, -0.0583], [-0.0603, 1.6483, -0.0656]]
EAR, HEAD = [-0.0649, 1.5814, -0.0299], [0, 1.62, -0.02]   # (HEAD: the middle of the skull's round)
# the galea from its front edge over the top to the back, in the middle of its right half
GALEA = [[-0.0278, 1.6742, 0.0617], [-0.0280, 1.6898, 0.0365], [-0.0279, 1.6983, 0.0089], [-0.0280, 1.7010, -0.0186], [-0.0280, 1.6980, -0.0463], [-0.0279, 1.6851, -0.0702], [-0.0282, 1.6647, -0.0879], [-0.0281, 1.6414, -0.0985], [-0.0278, 1.6181, -0.1029]]
# where the buccinator is fastened (f.muscle.buccinator.origin: beside the molars of both jaws, and to the raphe behind them): from the upper jaw's
# molars back to the raphe and forwards along the lower jaw's. From the raphe alone its end on the lower jaw came 7 mm off as the mouth opened
BUCCINATOR_BACK = [[-0.0315, 1.5445, 0.0580], [-0.0320, 1.5465, 0.0520], [-0.0307, 1.5485, 0.0440], [-0.0280, 1.5400, 0.0430], [-0.0328, 1.5315, 0.0470], [-0.0318, 1.5275, 0.0530], [-0.0298, 1.5225, 0.0580]]
# the cheek at half its height, from the back to the front, and how far it comes in (mm: the room between it and the teeth, less
# a hair), on top of going back with the corner of the mouth
CHEEK = [[-0.0341, 1.5410, 0.0500], [-0.0338, 1.5380, 0.0560], [-0.0326, 1.5370, 0.0620], [-0.0310, 1.5360, 0.0670]]
CHEEK_IN = [3.2, 3.2, 2.2, 0.5]

# the nose (right half): the wing = the outer limb of the major alar cartilage, from the tip back to its free end; the
# side wall = the lateral cartilage under the nasalis; the foot of the septum = the inner limb of the alar cartilage
WING = [[-0.0033, 1.5545, 0.1130], [-0.0065, 1.5560, 0.1080], [-0.0090, 1.5565, 0.1030], [-0.0114, 1.5560, 0.0980], [-0.0129, 1.5554, 0.0930], [-0.0134, 1.5546, 0.0880]]
WALL = [[-0.0058, 1.5675, 0.1040], [-0.0083, 1.5670, 0.0980], [-0.0103, 1.5670, 0.0920], [-0.0123, 1.5655, 0.0860]]
FOOT = [[-0.0010, 1.5500, 0.1060], [-0.0010, 1.5495, 0.1010]]

# origins (the middle of the patch on the bone)
ORIGIN = {
    'zygomaticus_major': [-0.0537, 1.5742, 0.0537],
    'zygomaticus_minor': [-0.0489, 1.5740, 0.0631],
    'levator_labii_superioris': [-0.0265, 1.5735, 0.0730],
    'levator_labii_superioris_alaeque_nasi': [-0.0113, 1.5851, 0.0788],
    'levator_anguli_oris': [-0.0169, 1.5605, 0.0787],
    'risorius': [-0.0442, 1.5250, 0.0444],
    'depressor_anguli_oris': [-0.0250, 1.5040, 0.0640],
    'depressor_labii_inferioris': [-0.0220, 1.5030, 0.0690],
    'mentalis': [-0.0134, 1.5102, 0.0763],
    'buccinator': [-0.0280, 1.5400, 0.0430],
    'corrugator_supercilii': [-0.0096, 1.6031, 0.0804],
    'procerus': [-0.0023, 1.5957, 0.0886],
    'levator_palpebrae_superioris': [-0.0155, 1.6037, 0.0334],
    'nasalis': [-0.0137, 1.5650, 0.0833],
    'depressor_septi_nasi': [-0.0150, 1.5440, 0.0840],
}


def line(name, at):
    return u(np.array(ORIGIN[name]) - np.asarray(at))


def build():
    mid = lambda L: np.asarray(L[1], float)
    # muscle: (place, how far in mm, which way)
    out = line('risorius', CORNER); out[1] = 0.15       # VTT p. 32: outwards and a little up; the model's muscle slopes down
    plat = u(u(line('depressor_anguli_oris', CORNER)) + u([-0.28, -0.63, -0.73]))   # its fibres pass back over the angle of the jaw; with the depressor of the corner: an oblique line (Aesthet Surg J 2023;43:202)
    corner = {
        'zygomaticus_major': 9 * line('zygomaticus_major', CORNER),
        'levator_anguli_oris': 7 * line('levator_anguli_oris', CORNER),
        'risorius': 5 * u(out),                          # the sideways share of a smile (S1: 4.9 mm)
        'depressor_anguli_oris': 6 * line('depressor_anguli_oris', CORNER),
        'platysma': 6.5 * plat,
        'buccinator': 5 * u([-0.3, 0.1, -0.95]),         # back along the row of teeth; S2: 7.0 to 8.7 mm, together with the cheek
    }
    upper = {k: 6 * line(k, mid(UPPER)) for k in ('levator_labii_superioris', 'zygomaticus_minor', 'levator_labii_superioris_alaeque_nasi')}
    lower = {
        'depressor_labii_inferioris': 5 * line('depressor_labii_inferioris', mid(LOWER)),
        'platysma': 5 * u(line('depressor_labii_inferioris', mid(LOWER)) + plat),
        'mentalis': np.array([0, 4.8, 1.6]),             # VTT p. 33: up and forwards; S3: chin 10.8 mm, corners 5.4 mm
    }
    # each point of the eyebrow, from between the brows outwards
    brow = {
        'frontalis': [[0, 6, 0], [0, 8, -0.4], [0, 10, -0.6], [0, 10, -1.2], [0, 10, -1.6], [0, 9, -1.8]],                    # S3: 10.3 mm
        'corrugator_supercilii': [[0, -1, 0], [2, -1.5, 0], [5.5, -3.5, 0.2], [8, -5, 0.4], [5.5, -3, 2], [3, -1, 1.8]],       # VTT p. 30, 31: the middle of the brow, down (and inwards); S2: 10.7 mm
        'procerus': [[0, -7.5, 0.6], [0.4, -6.5, -0.6], [0, -3, 0], [0, -1, 0], [0, 0, 0], [0, 0, 0]],                         # VTT p. 31: the inner end down; S3: 8.5 mm
    }
    # the nose: VTT p. 31, the nasalis' transverse part (the model's) narrows the nostril, Wikipedia "Nasalis muscle": it can
    # close it; no measured way found: the opening, 9 mm wide, narrows to about half. The depressor of the septum draws the
    # septum down (VTT p. 31), the levator of the lip and the nose wing lifts the wing and widens the nose (VTT p. 32;
    # S3: wing 9 to 10 mm when the nose is crinkled with the lifters of the lip; its own share here)
    wing = {
        'nasalis': [[0, 0, 0], [0.4, 0, 0], [1.8, 0, 0], [3.4, 0, 0], [4.4, 0, 0], [4.8, 0, 0]],
        'levator_labii_superioris_alaeque_nasi': [[0, 0, 0], [-0.2, 0.3, 0], [-0.6, 1.0, -0.2], [-1.2, 2.0, -0.4], [-1.8, 3.0, -0.6], [-2.2, 3.8, -0.8]],
    }
    wall = {'nasalis': [[0.5, -0.1, -0.1], [1.5, -0.2, -0.5], [2.0, -0.2, -0.6], [1.2, -0.2, -0.3]]}
    # the galea slides back along the skull; no measured way found: a quarter of the occipitalis' 29 mm of fibres, as any muscle shortens
    back = [7 * u(np.subtract(GALEA[min(i + 1, len(GALEA) - 1)], GALEA[max(i - 1, 0)])) for i in range(len(GALEA))]
    # the temporoparietalis tightens the scalp (a poorly developed muscle; no measured way found): the galea's side is drawn
    # down along the skull towards the ear, 5 mm where the fibres are longest
    side = []
    for q in np.array(TEMPOROPARIETALIS_TOP):
        n, d = u(q - HEAD), np.subtract(EAR, q)
        side.append(5 * np.linalg.norm(d) / 0.098 * u(d - n * (d @ n)))
    # the eye shut (the start of the lifter's Play): the edge of the lid down by 1.2 of the opening, the lid's middle round the
    # eye with it, the lifter longer by 12 mm along its own line (each point by its share of the length)
    shut = 1.2 * (np.array(LID_LOW) - np.array(LID)) / MM
    front = [[0, 0.7 * np.interp(-q[0], [-x[0] for x in LID[::-1]], [d[1] for d in shut[::-1]]), 2.8] for q in LID_FRONT]
    run = np.array(LIFTER + LIFTER_ON); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))]
    at_ = lambda x: np.array([np.interp(x, far, run[:, k]) for k in range(3)])
    full = far[len(LIFTER) - 1]
    longer = [(at_(x + 12 * MM * x / full) - at_(x)) / MM for x in far[:len(LIFTER)]]
    way = CORNER - ORIGIN['buccinator']
    cheek = [corner['buccinator'] * np.clip((np.array(q) - ORIGIN['buccinator']) @ way / (way @ way), 0, 1) + [d, 0, 0] for q, d in zip(CHEEK, CHEEK_IN)]
    J, M, H = {}, {}, {}
    for s in 'rl':
        f = (lambda v: R5(v)) if s == 'r' else (lambda v: R5([-v[0], v[1], v[2]]))
        p = lambda k: f'muscle.{k}_{s}'
        fx = lambda k: {'fixed': f(ORIGIN[k])}
        lips = lambda o: {'muscle.orbicularis_oris_r': dict(o), 'muscle.orbicularis_oris_l': dict(o)}
        mv = lambda d: {p(k): [f(np.asarray(x) * MM) for x in v] if np.ndim(v) == 2 else f(np.asarray(v) * MM) for k, v in d.items()}
        J[f'mouth_corner_{s}'] = {'at': [f(x) for x in CORNER_LINE],
            'parts': {**{p(k): fx(k) for k in ('zygomaticus_major', 'levator_anguli_oris', 'risorius', 'depressor_anguli_oris')}, p('buccinator'): {'fixed': [f(x) for x in BUCCINATOR_BACK]}, **lips({'reach': 0.045}), p('platysma'): {'reach': 0}},
            'move': mv(corner)}
        # (2026-12-23) the nose's septal cartilage is named here so that it is no obstacle to the lip: a thin upright plate right above
        # its middle, it pushed the one half to the right and the other to the left as they rose, up to 5.7 mm apart (from 11.3.0,
        # when the cartilage came, to 11.4.1). In life the foot of the nose goes up with the lip
        J[f'upper_lip_{s}'] = {'at': [f(x) for x in UPPER],
            'parts': {**{p(k): {**fx(k), 'core': LIP['core']} for k in upper}, **lips(LIP), 'nose.septal_cartilage': {'reach': 0}}, 'move': mv(upper)}
        J[f'lower_lip_{s}'] = {'at': [f(x) for x in LOWER],
            'parts': {p('depressor_labii_inferioris'): {**fx('depressor_labii_inferioris'), 'core': LIP['core']}, **lips(LIP), p('platysma'): {'reach': 0}, p('mentalis'): {'reach': 0}}, 'move': mv(lower)}
        J[f'cheek_{s}'] = {'at': [f(x) for x in CHEEK], 'parts': {p('buccinator'): {'core': 0.004, 'reach': 0.014, 'glide': False}}, 'move': mv({'buccinator': cheek})}
        lid = lambda at, parts, d: {'at': [f(x) for x in at], 'parts': parts, 'move': mv({'levator_palpebrae_superioris': -np.array(d)})}
        J[f'eyelid_{s}'] = lid(LID, {p('orbicularis_oculi'): {'core': 0.0015, 'reach': 0.013}, p('levator_palpebrae_superioris'): {'reach': 0}}, shut)
        J[f'eyelid_front_{s}'] = lid(LID_FRONT, {p('orbicularis_oculi'): {'core': 0.001, 'reach': 0.007}, p('levator_palpebrae_superioris'): {'reach': 0}}, front)
        J[f'lifter_{s}'] = lid(LIFTER, {p('levator_palpebrae_superioris'): {'core': 0.005, 'reach': 0.0145, 'glide': False}}, longer)
        J[f'eyebrow_{s}'] = {'at': [f(x) for x in BROW],
            'parts': {p('frontalis'): {'fixed': [f(x) for x in FRONTALIS_TOP]}, **{p(k): fx(k) for k in ('corrugator_supercilii', 'procerus')}, p('orbicularis_oculi'): {'core': 0.004, 'reach': 0.0125, 'leads': False}}, 'move': mv(brow)}
        J[f'scalp_{s}'] = {'at': [f(x) for x in GALEA],
            'parts': {p('occipitalis'): {'fixed': [f(x) for x in OCCIPITALIS_LOW]}, p('epicranial_aponeurosis'): {'core': 0.09, 'reach': 0.1},
                      p('frontalis'): {'fixed': [f(x) for x in BROW], 'leads': False}, p('temporoparietalis'): {'fixed': [f(x) for x in TEMPOROPARIETALIS_LOW]}}, 'move': mv({'occipitalis': back})}
        J[f'scalp_side_{s}'] = {'at': [f(x) for x in TEMPOROPARIETALIS_TOP],
            'parts': {p('temporoparietalis'): {'fixed': [f(x) for x in TEMPOROPARIETALIS_LOW]}, p('epicranial_aponeurosis'): {'core': 0.01, 'reach': 0.045}}, 'move': mv({'temporoparietalis': side})}
        nose = lambda k: f'nose.{k}_{s}'
        J[f'nose_wall_{s}'] = {'at': [f(x) for x in WALL], 'parts': {p('nasalis'): {'reach': 0}, nose('lateral_cartilage'): {'core': 0.004, 'reach': 0.018, 'glide': False}}, 'move': mv(wall)}
        J[f'nose_wing_{s}'] = {'at': [f(x) for x in WING],
            'parts': {nose('major_alar_cartilage'): {'core': 0.005, 'reach': 0.0088, 'glide': False}, nose('lateral_cartilage'): {'core': 0.003, 'reach': 0.014, 'glide': False}, p('nasalis'): {'reach': 0}, p('levator_labii_superioris_alaeque_nasi'): {'reach': 0}}, 'move': mv(wing)}
        J[f'nose_foot_{s}'] = {'at': [f(x) for x in FOOT], 'parts': {nose('major_alar_cartilage'): {'core': 0.004, 'reach': 0.011, 'glide': False}, p('depressor_septi_nasi'): {'reach': 0}}, 'move': mv({'depressor_septi_nasi': [0, -2.5, -0.3]})}
        # VTT p. 37: the platysma works with the depressors of the lower lip and of the corner of the mouth
        for k in ('depressor_anguli_oris', 'depressor_labii_inferioris'): H.setdefault(p(k), []).append(f'contract.platysma_{s}')
        for k in ORIGIN:
            at = CORNER if k in corner else mid(UPPER) if k in upper else mid(LOWER) if k in lower else {'corrugator_supercilii': BROW[3], 'procerus': BROW[0], 'levator_palpebrae_superioris': LID[3], 'nasalis': WALL[1], 'depressor_septi_nasi': FOOT[1]}[k]
            M[f'contract.{k}_{s}'] = {'fixed': f(ORIGIN[k]), 'axis': f(-line(k, at))}
        M[f'contract.platysma_{s}'] = {'amount': 0.12, 'over': True}
        M[f'contract.orbicularis_oris_{s}'] = {'slit': [f(x) for x in LIPS_MEET][:: 1 if s == 'r' else -1], 'reach': 0.021, 'fixed': [0, 1.53, 0.0917]}
        M[f'contract.buccinator_{s}'] |= {'amount': 0}
        M[f'contract.nasalis_{s}'] |= {'amount': 0.03}   # (its flat tendon joins the other side's over the bridge: it presses the side wall in)
        M[f'contract.levator_palpebrae_superioris_{s}'] |= {'from': -1, 'to': 0, 'amount': 0}   # opens the eye: it starts closed
        for k, l in (('frontalis', FRONTALIS_TOP), ('occipitalis', OCCIPITALIS_LOW), ('temporoparietalis', TEMPOROPARIETALIS_LOW)): M[f'contract.{k}_{s}'] = {'fixed': f(l[len(l) // 2]), 'amount': 0}
        M[f'contract.orbicularis_oculi_{s}'] = {'slit': [f(x) for x in LIDS_MEET], 'reach': 0.021, 'fixed': f(LIDS_MEET[3])}
    # one muscle in two halves of the model, or two that only work together: both act
    P = {f'muscle.{k}_{s}': [f'contract.{k}_r', f'contract.{k}_l'] for k in ('orbicularis_oris', 'mentalis', 'procerus', 'occipitalis', 'nasalis', 'depressor_septi_nasi') for s in 'rl'}
    return J, M, H, P


if __name__ == '__main__':
    J, M, H, P = build()
    if '--out' in sys.argv:
        json.dump({'joins': J, 'motions': M, 'helps': H, 'muscles': P}, open(sys.argv[sys.argv.index('--out') + 1], 'w'), indent=1)
        print('trial written')
        sys.exit()
    put(J, M, P, helps=H)
