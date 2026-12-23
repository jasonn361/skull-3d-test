"""The belly wall's, the diaphragm's and the pelvic floor's Plays (person, 2026-12-22: a Play must visibly move what the
muscle acts on; "If muscles pull other muscles then show it").

Belly wall: transversus abdominis draws the wall in, and all that lies on it goes along: the rectus, the two
obliques, the linea alba they all end in (the sheath left the model on 2026-12-22) (VTT p. 62 to 65; second: Wikipedia "Transverse abdominal muscle", TeachMeAnatomy
"Anterolateral abdominal wall"). Both halves work together (MRI of drawing the wall in, Hides 2006, pubmed 16540858: both
halves shorten by 1.5 cm at their front ends and the trunk's girth falls; it gives no way for the navel, so 26 mm is a
choice: the girth falls by about a twelfth). Pyramidalis tenses the linea alba: draws its lower end down (VTT p. 64;
second: Wikipedia "Pyramidalis muscle"). The cremaster lifts the testis; its lower end, spread over the testis, stands
for it here, because the testis has no model yet.

Pelvic floor: levator ani lifts it, by 10.8 mm on average (MRI, Bo 2001), with what hangs on the perineal body and
the anal canal; the coccyx is drawn forwards a little (VTT p. 334, 335; the same MRI). The rings close, the two sleeves of
the penis narrow (VTT p. 337 to 339). The transverse muscles only steady the perineal body between them: nothing moves.

usage: python3 tools/motions/trunk.py [--out trial.json]
"""
import json, os, sys
import numpy as np
from put import put

MM = 0.001
R5 = lambda v: [round(float(x), 5) for x in v]
P = lambda *v: R5(np.array(v) * MM)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SIDES = {'r': 1, 'l': -1}       # (the lines are the right side's: x < 0)

# the linea alba from the xiphoid to the pubis (height, depth), and how far the wall goes back there
MIDLINE = [(1235, 106, 0), (1190, 108, 5), (1145, 107, 13), (1100, 103, 21), (1055, 97, 26), (1010, 90, 26), (965, 83, 20), (920, 70, 10), (880, 59, 3), (850, 50, 0)]
# the soft flank between the last ribs and the iliac crest (right side), and how far it comes in
FLANK = [((-121, 1085, 0), 0), ((-116, 1060, 8), 7), ((-111, 1032, 14), 11), ((-115, 1006, 20), 7), ((-126, 982, 28), 0)]


def belly():
    J, M, L = {}, {}, {}
    both = lambda k: {f'muscle.{k}_{s}': None for s in SIDES}
    flat = {**both('transversus_abdominis'), **both('internal_oblique'), **both('external_oblique')}
    front = {**both('rectus_abdominis'), 'muscle.linea_alba': None, **both('pyramidalis')}
    # (when the trunk bends, the line goes evenly from the sternum's movement to the still pubis; its points lie nearest to the
    # lower ribs, which swing the other way under their vertebrae, and the midline would have an S in it)
    J['belly_front'] = {'at': [P(0, y, z) for y, z, d in MIDLINE], 'between': ['xiphoid_process', 'hip_bone_r'],
        # (the pyramidalis pulls on its lower end alone, below: here it only goes along. The flat muscles end at the edge of the
        # rectus since the sheath left the model: they pull on the line through it all the same)
        'parts': {i: {'core': 0.045, 'reach': 0.125, 'glide': False, 'on': True, **({'leads': False} if 'pyramidalis' in i else {'leads': True} if i in flat else {})} for i in {**flat, **front}},
        'move': {i: [P(0, 0, -d) for y, z, d in MIDLINE] for i in both('transversus_abdominis')}}
    for s, x in SIDES.items():
        J[f'belly_flank_{s}'] = {'at': [P(q[0] * x, q[1], q[2]) for q, d in FLANK], 'parts': {i: {'core': 0.015, 'reach': 0.06, 'glide': False, 'on': True} for i in flat if i.endswith('_' + s)},
            'move': {i: [P(d * x, 0, 0) for q, d in FLANK] for i in both('transversus_abdominis')}}
        M[f'contract_transversus_abdominis_{s}'] = {'amount': 0, 'frame': {'from': [-0.8 * x, 0.1, 1.0]}, 'name': {'vi': 'ép thành bụng vào trong', 'en': 'drawing in of the abdominal wall'}}
        L[f'muscle.transversus_abdominis_{s}'] = [f'contract_transversus_abdominis_{t}' for t in SIDES]
        M[f'contract_pyramidalis_{s}'] = {'amount': 0.05, 'name': {'vi': 'căng đường trắng', 'en': 'tensing of the linea alba'}}
        L[f'muscle.pyramidalis_{s}'] = [f'contract_pyramidalis_{t}' for t in SIDES]
        M[f'contract_cremaster_{s}'] = {'amount': 0, 'name': {'vi': 'kéo tinh hoàn lên', 'en': 'raising of the testis'}}
        J[f'testis_{s}'] = {'at': [P(-20 * x, 742, 55)], 'parts': {f'muscle.cremaster_{s}': {'core': 0.022, 'fixed': P(-50 * x, 889, 41), 'on': True}}, 'move': {f'muscle.cremaster_{s}': P(-2 * x, 24, 0)}}
    # (the tendon's own Play: the wall drawn in, by the muscle whose two halves meet in it)
    L['muscle.linea_alba'] = [f'contract_transversus_abdominis_{t}' for t in SIDES]
    J['linea_alba_low'] = {'at': [P(0, 922, 71), P(0, 900, 65), P(0, 880, 59), P(0, 860, 53)],
        'parts': {'muscle.linea_alba': {'core': 0.01, 'reach': 0.16, 'glide': False, 'on': True}, **{i: {'core': 0.006, 'fixed': P(-17 * (1 if i.endswith('_r') else -1), 851, 60), 'glide': False} for i in both('pyramidalis')}},
        'move': {i: [P(0, -9, -3), P(0, -7, -2), P(0, -4, -1), P(0, -1, 0)] for i in both('pyramidalis')}}
    M['contract_diaphragm'] = {'name': {'vi': 'hạ vòm hoành (hít vào)', 'en': 'lowering of the dome (breathing in)'}}
    return J, M, L


# the floor's middle from the pubis back to the coccyx, and how far it is lifted (and drawn forwards)
FLOOR = [((0, 835, 20), 0), ((0, 822, 0), 5), ((0, 812, -20), 9), ((0, 808, -38), 10.8), ((0, 812, -56), 10.8), ((0, 832, -70), 4)]


def floor():
    J, M, L = {}, {}, {}
    both = lambda k: [f'muscle.{k}_{s}' for s in SIDES]
    side = lambda i: SIDES[i[-1]]
    lift = [P(0, d, d * 0.25) for q, d in FLOOR]
    parts = {i: {'core': 0.012, 'reach': 0.045, 'glide': False, 'on': True} for i in both('levator_ani')}
    parts['muscle.external_anal_sphincter'] = {'core': 0.02, 'reach': 0.05, 'glide': False}
    for k, y, z in (('superficial_transverse_perineal', 801, -34), ('deep_transverse_perineal', 806, -33)):
        parts |= {i: {'core': 0.004, 'fixed': P(-34 * side(i), y, z), 'glide': False, 'leads': False} for i in both(k)}   # (they steady the perineal body)
    parts |= {i: {'core': 0.004, 'fixed': P(-7 * side(i), 800, 20), 'glide': False} for i in both('bulbospongiosus')}
    J['pelvic_floor'] = {'at': [P(*q) for q, d in FLOOR], 'parts': parts, 'move': {i: lift for i in both('levator_ani')}}
    # (some fibres of the levator ani blend into the sphincter: its edge goes in with the closing ring; VTT p. 335, Wikipedia
    # "Levator ani")
    for s, x in SIDES.items():
        J[f'anal_rim_{s}'] = {'at': [P(-10 * x, 812.3, -56.2), P(-8 * x, 815, -60)], 'parts': {'muscle.external_anal_sphincter': {'core': 0.002, 'reach': 0.01, 'glide': False}, f'muscle.levator_ani_{s}': {'core': 0.002, 'reach': 0.014, 'glide': False, 'leads': False}}}
    for s, x in SIDES.items():
        two = lambda k: [f'contract_{k}_{t}' for t in SIDES]
        M[f'contract_levator_ani_{s}'] = {'amount': 0, 'name': {'vi': 'nâng sàn chậu', 'en': 'lifting of the pelvic floor'}}
        L[f'muscle.levator_ani_{s}'] = two('levator_ani')
        for k, y, z in (('superficial_transverse_perineal', 801, -34), ('deep_transverse_perineal', 806, -33)):
            M[f'contract_{k}_{s}'] = {'amount': 0.04, 'fixed': P(-34 * x, y, z), 'axis': [float(x), 0, 0], 'name': {'vi': 'giữ vững trung tâm gân đáy chậu', 'en': 'steadying of the perineal body'}}
            L[f'muscle.{k}_{s}'] = two(k)
        # one sleeve round the bulb of the penis: both halves towards the same middle, where they join the perineal body
        M[f'contract_bulbospongiosus_{s}'] = {'amount': 0.18, 'fixed': P(0, 802, -14), 'radial': True, 'name': {'vi': 'ép hành dương vật', 'en': 'compression of the bulb of the penis'}}
        L[f'muscle.bulbospongiosus_{s}'] = two('bulbospongiosus')
        M[f'contract_ischiocavernosus_{s}'] = {'name': {'vi': 'ép trụ dương vật', 'en': 'compression of the crus of the penis'}}
        L[f'muscle.ischiocavernosus_{s}'] = two('ischiocavernosus')
    # the two sphincters close as the lids do (js/muscle_motion.js, slit): the rim of the opening goes to a line, across the anal
    # canal from front to back, along the urethra's middle. Without the swelling round their middle, which widens a ring
    line = lambda c, d, lo, hi: [R5((np.array(c) + np.array(d) / np.linalg.norm(d) * u) * MM) for u in (lo, hi)]
    M['contract_external_anal_sphincter'] = {'slit': line((0, 810.2, -55.9), (0, -0.69, 0.73), -9, 5), 'across': [1.0, 0.0, 0.0], 'reach': 0.016, 'swell': 0, 'name': {'vi': 'đóng ống hậu môn', 'en': 'closing of the anal canal'}}
    M['contract_external_urethral_sphincter'] = {'slit': line((0, 811.7, -4.4), (0, -0.39, 0.92), -8.6, 8.6), 'reach': 0.0065, 'swell': 0, 'name': {'vi': 'thắt niệu đạo màng', 'en': 'narrowing of the membranous urethra'}}
    return J, M, L


if __name__ == '__main__':
    J, M, L = belly()
    J2, M2, L2 = floor()
    if '--out' in sys.argv:
        json.dump({'joins': J | J2, 'joints': {}, 'motions': M | M2, 'helps': {}, 'muscles': L | L2}, open(sys.argv[sys.argv.index('--out') + 1], 'w'), indent=1, ensure_ascii=False)
        print('trial written')
        sys.exit()
    put(J | J2, M | M2, L | L2)
