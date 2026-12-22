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
}


def line(name, at):
    return u(np.array(ORIGIN[name]) - np.asarray(at))


def build():
    mid = lambda L: np.asarray(L[1], float)
    # muscle: (place, how far in mm, which way)
    out = line('risorius', CORNER); out[1] = 0          # VTT p. 32: outwards; the model's muscle slopes down a little
    plat = u(u(line('depressor_anguli_oris', CORNER)) + u([-0.28, -0.63, -0.73]))   # its fibres pass back over the angle of the jaw; with the depressor of the corner: an oblique line (Aesthet Surg J 2023;43:202)
    corner = {
        'zygomaticus_major': 9 * line('zygomaticus_major', CORNER),
        'levator_anguli_oris': 7 * line('levator_anguli_oris', CORNER),
        'risorius': 5 * u(out),                          # the sideways share of a smile (S1: 4.9 mm)
        'depressor_anguli_oris': 6 * line('depressor_anguli_oris', CORNER),
        'platysma': 6.5 * plat,
    }
    upper = {k: 6 * line(k, mid(UPPER)) for k in ('levator_labii_superioris', 'zygomaticus_minor', 'levator_labii_superioris_alaeque_nasi')}
    lower = {
        'depressor_labii_inferioris': 5 * line('depressor_labii_inferioris', mid(LOWER)),
        'platysma': 5 * u(line('depressor_labii_inferioris', mid(LOWER)) + plat),
    }
    J, M, H = {}, {}, {}
    for s in 'rl':
        f = (lambda v: R5(v)) if s == 'r' else (lambda v: R5([-v[0], v[1], v[2]]))
        p = lambda k: f'muscle.{k}_{s}'
        fx = lambda k: {'fixed': f(ORIGIN[k])}
        lips = lambda o: {'muscle.orbicularis_oris_r': dict(o), 'muscle.orbicularis_oris_l': dict(o)}
        mv = lambda d: {p(k): f(np.asarray(v) * MM) for k, v in d.items()}
        J[f'mouth_corner_{s}'] = {'at': [f(x) for x in CORNER_LINE],
            'parts': {**{p(k): fx(k) for k in ('zygomaticus_major', 'levator_anguli_oris', 'risorius', 'depressor_anguli_oris')}, p('buccinator'): {}, **lips({'reach': 0.045}), p('platysma'): {'reach': 0}},
            'move': mv(corner)}
        J[f'upper_lip_{s}'] = {'at': [f(x) for x in UPPER],
            'parts': {**{p(k): {**fx(k), 'core': LIP['core']} for k in upper}, **lips(LIP)}, 'move': mv(upper)}
        J[f'lower_lip_{s}'] = {'at': [f(x) for x in LOWER],
            'parts': {p('depressor_labii_inferioris'): {**fx('depressor_labii_inferioris'), 'core': LIP['core']}, **lips(LIP), p('platysma'): {'reach': 0}}, 'move': mv(lower)}
        # VTT p. 37: the platysma works with the depressors of the lower lip and of the corner of the mouth
        for k in ('depressor_anguli_oris', 'depressor_labii_inferioris'): H.setdefault(p(k), []).append(f'contract.platysma_{s}')
        for k in ORIGIN:
            at = CORNER if k in corner else mid(UPPER) if k in upper else mid(LOWER)
            M[f'contract.{k}_{s}'] = {'fixed': f(ORIGIN[k]), 'axis': f(-line(k, at))}
        M[f'contract.platysma_{s}'] = {'amount': 0.12, 'over': True}
        M[f'contract.orbicularis_oris_{s}'] = {'slit': [f(x) for x in LIPS_MEET][:: 1 if s == 'r' else -1], 'reach': 0.021, 'fixed': [0, 1.53, 0.0917]}
        M[f'contract.orbicularis_oculi_{s}'] = {'slit': [f(x) for x in LIDS_MEET], 'reach': 0.021, 'fixed': f(LIDS_MEET[3])}
    return J, M, H


if __name__ == '__main__':
    J, M, H = build()
    if '--out' in sys.argv:
        json.dump({'joins': J, 'motions': M, 'helps': H}, open(sys.argv[sys.argv.index('--out') + 1], 'w'), indent=1)
        print('trial written')
        sys.exit()
