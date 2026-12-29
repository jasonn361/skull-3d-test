"""The movement each other muscle is best known for (2026-12-22). Run after shoulder.py, before sternum.py and arm_hang.py.

The person, 2026-12-22: "use the correct main action for each muscle", and the rule that came of it: a Play shows the
movement its muscle is best known for, among those the VTT book and a second source name; it starts where the muscle is
long and ends where it is short, so that the movement can be recognised; every turn stays inside its joint's range.
Every muscle of the arm, the back, the trunk and the leg was gone through against the VTT book (the pages below); the
second source is the muscle's own cross-checked fact (content/<layer>/facts.json). What is not listed here already did so.

1. RANGES: a joint's turn that starts away from rest, in every layer that holds it (the elbow straightens from bent, the
   heel is raised from a foot drawn up, the wrist's muscles pull it from the other side).
2. PLAYS: Plays put together from several turns, or from others than before. Their turns are the joints' own
   (content/joints.json: same points, same axes).
3. HELPS: further movements in which a muscle works with others (person, 2026-12-19: "secondary movements will be paired
   with muscles that have primary movements for that movement"): both the VTT book and the muscle's own fact name them.
    python3 tools/motions/known.py [layer ...]      (idempotent; only these layers are written)
"""
import copy, json, os, re, sys
from shoulder import AC, AC_AXIS, GH, J, LIFT, ROOT, SC, TURN, mirrored, part

ARM, BACK, LEG, TRUNK = 'upper_limb_muscles', 'back_muscles', 'lower_limb_muscles', 'thorax_muscles'
PELVIS, NECK, SKULL = 'pelvic_muscles', 'neck_muscles', 'head_muscles'
LAYERS = [ARM, BACK, LEG, TRUNK, PELVIS, NECK, SKULL]
M = J['motions']
FINGERS = (2, 3, 4, 5)
# the joints below the ribcage's ring (ribs 1 to 10 and the sternum): here the trunk bends and straightens as one
LOWER_BACK = ['t10_t11', 't11_t12', 't12_l1', 'l1_l2', 'l2_l3', 'l3_l4', 'l4_l5', 'l5_s1']
SPINE = [f't{i}_t{i + 1}' for i in range(1, 12)] + LOWER_BACK[2:]

RANGES = {
    'mtp_4_abduction': (0, -12),   # (past that the fourth toe runs into the fifth, which has no part in it)
    'mtp_3_adduction': (0, 8),     # (... and the third into the second)
    'elbow_extension': (-110, 0),                 # triceps, anconeus (VTT p. 87): the bent forearm is straightened
    'radiocarpal_flexion': (30, -50),             # the wrist's flexors (p. 88, 89)
    'radiocarpal_extension': (-40, 45),           # the wrist's extensors (p. 90, 91)
    **{f'mcp_{i}_extension': (-45, 20) for i in FINGERS},   # the fingers' extensors (p. 90, 92): from a loose fist
    **{f'pip_hand_{i}_extension': (-50, 0) for i in FINGERS},
    **{f'dip_hand_{i}_extension': (-30, 0) for i in FINGERS},
    # serratus anterior: the shoulder blade drawn forward from behind. Not further back than 7 degrees: there the clavicle's
    # middle met the first two ribs (tools/motions/clip_check.py; in life too that space closes as the shoulders are braced
    # back: the costoclavicular or "military brace" test, Wikipedia "Thoracic outlet syndrome")
    'sternoclavicular_protraction': (-7, 20),
    'sternoclavicular_retraction': (15, -7),      # rhomboids (p. 69): from the shoulder drawn forward, as far back as that
    'hip_flexion': (10, -60),                     # iliacus, psoas major (p. 117)
    'ankle_plantarflexion': (-15, 40),            # gastrocnemius, soleus (p. 127): the heel is raised
    'ankle_dorsiflexion': (25, -20),              # tibialis anterior (p. 123)
    'subtalar_inversion': (-8, 20), 'subtalar_eversion': (15, -10),
    # erector spinae (p. 70): the trunk straightens from bent forward
    **{f'intervertebral_{x}_extension': (round(0.9 * M[f'intervertebral_{x}_flexion']['to'], 2), M[f'intervertebral_{x}_extension']['to']) for x in LOWER_BACK},
}
NO_SCALE = ['rhomboid_major', 'rhomboid_minor']   # (tools/motions/primary.py played a third of their turn: now a range of its own)

ELBOW = M['elbow_flexion']['axis']
GH_TURN = M['glenohumeral_lateral_rotation']['axis']
KNEE, KNEE_TURN = M['knee_flexion']['axis'], M['knee_medial_rotation']['axis']


def bent():
    """the elbow held at a right angle, so that the arm's turn about its own length can be seen"""
    return part('elbow_r', ELBOW, -90, -90, 'posture', 'giữ khuỷu gấp vuông góc', 'the elbow held at a right angle', J['joints']['elbow_r']['order'] - 0.1)


def slid(way, kind, vi, en, base):
    """the hyoid bone drawn this way (metres; tools/motions/range_check.py: held to the way of these movements)"""
    return {**{k: copy.deepcopy(M[base][k]) for k in ('joint', 'axis', 'from', 'to', 'opposite', 'frame')}, 'slide': way, 'kind': kind, 'name': {'vi': vi, 'en': en}, 'base_motion': base}


def hang(a, b, axis=(0.0, 0.0, 1.0)):
    """the arm hangs straight down while the shoulder goes up or down: turned with the shoulder blade it swung out to the side"""
    return part(GH, list(axis), a, b, 'follow', 'cánh tay buông thõng', 'the arm hanging down', 81)


# the arm's turn with the elbow bent, from inwards to outwards: inwards until the forearm lies against the belly (its bones
# 27 mm from the belly's muscles; at 45 degrees the ulna went into the ribs' cartilages)
BELLY = (-30, 60)

# the movements put together anew: id -> motion. Orders: the turn furthest out first (js/muscle_motion.js)
OWN = {
    # deltoid (VTT p. 84): the arm raised to the side up to shoulder height (it hangs 12 degrees out at rest), the shoulder
    # blade turning up with it, about 1 degree for 2 of the arm
    'raise_gh': part(GH, [0.0, 0.0, 1.0], 0, -56, 'abduction', 'dạng cánh tay', 'abduction of the arm', 81, None, 'glenohumeral_adduction', 'glenohumeral_abduction'),
    'raise_ac': part(AC, AC_AXIS, 0, 12, 'upward_rotation', 'xoay xương vai lên trên (góc dưới ra ngoài)', 'upward rotation of the scapula (inferior angle outwards)', 82, None, 'acromioclavicular_downward_rotation', 'acromioclavicular_upward_rotation'),
    'raise_sc': part(SC, [0.0, 0.0, 1.0], 0, -12, 'elevation', 'nâng vai (nâng xương đòn)', 'elevation of the shoulder girdle', 83, LIFT, 'sternoclavicular_depression', 'sternoclavicular_elevation'),
    # teres major (p. 85): the same way back, down to the side
    'lower_gh': part(GH, [0.0, 0.0, 1.0], -56, 0, 'adduction', 'khép cánh tay', 'adduction of the arm', 81, None, 'glenohumeral_abduction', 'glenohumeral_adduction'),
    'lower_ac': part(AC, AC_AXIS, 12, 0, 'downward_rotation', 'xoay xương vai xuống dưới (góc dưới vào trong)', 'downward rotation of the scapula (inferior angle inwards)', 82, None, 'acromioclavicular_upward_rotation', 'acromioclavicular_downward_rotation'),
    'lower_sc': part(SC, [0.0, 0.0, 1.0], -12, 0, 'depression', 'hạ vai (hạ xương đòn)', 'depression of the shoulder girdle', 83, LIFT, 'sternoclavicular_elevation', 'sternoclavicular_depression'),
    # supraspinatus (p. 85): starts that movement
    'start_gh': part(GH, [0.0, 0.0, 1.0], 0, -30, 'abduction', 'dạng cánh tay', 'abduction of the arm', 81, None, 'glenohumeral_adduction', 'glenohumeral_abduction'),
    # infraspinatus, teres minor (p. 85): the arm turned outwards, from inwards; subscapularis (p. 85): the other way
    'turn_out_hold': bent(),
    'turn_out_gh': part(GH, GH_TURN, *BELLY, 'lateral_rotation', 'xoay ngoài cánh tay', 'lateral rotation of the arm', 81, None, 'glenohumeral_medial_rotation', 'glenohumeral_lateral_rotation'),
    'turn_in_hold': bent(),
    'turn_in_gh': part(GH, GH_TURN, *BELLY[::-1], 'medial_rotation', 'xoay trong cánh tay', 'medial rotation of the arm', 81, None, 'glenohumeral_lateral_rotation', 'glenohumeral_medial_rotation'),
    # trapezius (p. 67), levator scapulae (p. 69): the shoulder raised from a little lowered, as in a shrug: the arm hangs at the
    # side (Wikipedia "Shoulder shrug") and the shoulder blade stays nearly upright, turning back a little on the clavicle
    'shrug_hang': hang(-3, 26), 'shrug_hang_ac': hang(0, 10, AC_AXIS),
    'shrug_ac': part(AC, AC_AXIS, 0, -10, 'follow', 'xương vai giữ gần thẳng đứng', 'the scapula kept nearly upright', 82),
    'shrug_sc': part(SC, [0.0, 0.0, 1.0], 3, -26, 'elevation', 'nâng vai (nâng xương đòn)', 'elevation of the shoulder girdle', 83, LIFT, 'sternoclavicular_depression', 'sternoclavicular_elevation'),
    # subclavius (p. 84): the clavicle drawn down from a little raised
    'sink_hang': hang(12, -8),
    'sink_sc': part(SC, [0.0, 0.0, 1.0], -12, 8, 'depression', 'hạ xương đòn', 'depression of the clavicle', 83, LIFT, 'sternoclavicular_elevation', 'sternoclavicular_depression'),
    # pectoralis minor (p. 84: down; its fact: forwards and downwards): from the shoulder a little up and back
    'press_hang': hang(10, -6),
    'press_down_sc': part(SC, [0.0, 0.0, 1.0], -10, 6, 'depression', 'hạ vai (hạ xương đòn)', 'depression of the shoulder girdle', 83, LIFT, 'sternoclavicular_elevation', 'sternoclavicular_depression'),
    'press_forward_sc': part(SC, [0.0, 1.0, 0.0], -5, 15, 'protraction', 'đưa vai ra trước', 'protraction of the shoulder girdle', 83.5, TURN, 'sternoclavicular_retraction', 'sternoclavicular_protraction'),
    # popliteus (p. 128: bends the leg and turns it inwards): the start of the knee's bending, the shin turning in
    'unlock_turn': part('knee_r', KNEE_TURN, 0, -10, 'medial_rotation', 'xoay trong cẳng chân (khi gối gấp)', 'medial rotation of the leg (knee bent)', 1, M['knee_medial_rotation'].get('pivot'), 'knee_lateral_rotation', 'knee_medial_rotation'),
    'unlock_bend': part('knee_r', KNEE, 0, 30, 'flexion', 'gấp cẳng chân', 'knee flexion', 1.1, None, 'knee_extension', 'knee_flexion'),
    # stylohyoid (p. 37): the hyoid bone up and back, along the muscle; geniohyoid (p. 38): forwards and up
    'hyoid_up_back': slid([0.0, 0.0095, -0.006], 'elevation', 'nâng và đưa xương móng ra sau', 'the hyoid bone raised and drawn back', 'hyoid_elevation'),
    'hyoid_up_front': slid([0.0, 0.004, 0.0095], 'protraction', 'đưa xương móng ra trước và lên trên', 'the hyoid bone drawn forwards and up', 'hyoid_protraction'),
    # articularis genus (p. 116): draws the top of the knee joint's capsule up along the front of the femur (JOINS)
    'draw_knee_capsule': {'kind': 'contract', 'muscle': 'muscle.articularis_genus_r', 'fixed': [-0.0898, 0.554, 0.0083], 'amount': 0,
                          'name': {'vi': 'kéo bao khớp gối lên trên', 'en': 'drawing up of the capsule of the knee joint'}},
    # palmaris brevis (p. 94: it tenses the skin of the palm): its ends in the skin are drawn towards the palmar aponeurosis (SHAPES)
    'draw_palm_skin': {'kind': 'contract', 'muscle': 'muscle.palmaris_brevis_r', 'fixed': [-0.2613, 0.8277, 0.0441], 'amount': 0.3,
                       'name': {'vi': 'kéo da bờ trong bàn tay về phía giữa gan tay', 'en': 'drawing of the skin of the medial border of the hand towards the middle of the palm'}},
}
# a muscle whose shapes while it plays are worked out with its model (tools/muscles/own_pieces.py, drawn): palmaris brevis goes round
# the border of the hand, on the muscles of the little finger, 30 % shorter and thicker, as ultrasound measured it
SHAPES = {ARM: {'muscle.palmaris_brevis_r': 'content/drape/palmaris_brevis.json'}}
# where a muscle draws on something no bone holds (js/muscle_motion.js, "joins"): the top of the knee joint's capsule, along the
# ends of the seven bundles of articularis genus (tools/muscles/own_pieces.py), goes 11 mm up the bone, each bundle towards where
# it arises. Measured by ultrasound: from rest to a full contraction the muscle's insertion moves 11.2 +- 2.1 mm in the young, 9.7
# in the old (PMC5259576). How far down the capsule goes along is a choice: it fades out where the patella begins, 30 mm lower
P = lambda *v: [round(x / 1000, 5) for x in v]
JOINS = {LEG: {'knee_capsule_top': {
    'at': [P(-93, 488.6, 7.7), P(-88.6, 494.6, 8.1), P(-83.3, 496.6, 7.6), P(-78, 494.8, 7.2), P(-73.4, 488.8, 5.5)],
    'parts': {'muscle.articularis_genus_r': {'core': 0.003, 'fixed': [P(-101.6, 541, 2.8), P(-97, 552, 6.9), P(-89.8, 554, 8.3), P(-82.6, 552, 7.2), P(-76.2, 542, 4.4)]},
              'lig.knee_capsule_r': {'core': 0.004, 'reach': 0.03}},
    'move': {'muscle.articularis_genus_r': [P(-1.8, 10.8, 0.8), P(-1.6, 10.8, 1.1), P(-1.2, 10.8, 1.5), P(-0.9, 10.9, 1.6), P(-0.6, 10.9, 1.3)]}}}}


# (the back's muscles are there on both sides)
SHRUG = ['shrug_hang', 'shrug_hang_ac', 'shrug_ac', 'shrug_sc']
OWN.update({f'{i}_l': mirrored(OWN[i]) for i in SHRUG})

# (what is only carried along: other muscles turn the shoulder blade while these move the arm)
CARRIED = {'raise_ac', 'raise_sc', 'lower_ac', 'lower_sc'}
NEW_JOINTS = {LEG: ['subtalar_r']}


def to_other(ids, side):
    """the turn of these joints to the side away from the muscle's"""
    return [f'{x}_rotation_{"left" if side == "r" else "right"}' for x in ids]


def to_same(ids, side):
    """the bending of these joints to the muscle's side"""
    return [f'{x}_lateral_flexion_{"right" if side == "r" else "left"}' for x in ids]


def upper_ribs(side, last):
    """ribs 1 to last raised: the muscle's own side first, then the other (tools/motions/sternum.py: they meet at the sternum)"""
    return [f'costovertebral_{n}_elevation{x}' for x in (('', '_l') if side == 'r' else ('_l', '')) for n in range(1, last + 1)]


iv = lambda l: [f'intervertebral_{x}' for x in l]
HEAD = ['atlanto_occipital', 'atlanto_axial'] + iv(['c2_c3', 'c3_c4', 'c4_c5', 'c5_c6', 'c6_c7', 'c7_t1'])
STRAIGHTEN = [f'intervertebral_{x}_extension' for x in LOWER_BACK]
UP = ('duỗi cột sống, từ tư thế cúi ra trước', 'extends the spine, from bending forwards')
AWAY = ('xoay cột sống sang bên đối diện', 'turns the spine to the other side')
# muscle: its layer, its turns (or, by side, a function giving them), the Play row's words
PLAYS = {
    'deltoid': (ARM, ['raise_gh', 'raise_ac', 'raise_sc'], 'dạng cánh tay lên ngang vai', 'raises the arm to the side, up to shoulder height'),
    'teres_major': (ARM, ['lower_gh', 'lower_ac', 'lower_sc'], 'khép cánh tay, từ ngang vai xuống sát thân', 'adducts the arm, from shoulder height down to the side'),
    'supraspinatus': (ARM, ['start_gh'], 'khởi đầu động tác dạng cánh tay', 'starts abduction of the arm'),
    'infraspinatus': (ARM, ['turn_out_hold', 'turn_out_gh'], 'xoay ngoài cánh tay', 'rotates the arm laterally'),
    'teres_minor': (ARM, ['turn_out_hold', 'turn_out_gh'], 'xoay ngoài cánh tay', 'rotates the arm laterally'),
    'subscapularis': (ARM, ['turn_in_hold', 'turn_in_gh'], 'xoay trong cánh tay', 'rotates the arm medially'),
    'pectoralis_minor': (ARM, ['press_hang', 'press_down_sc', 'press_forward_sc'], 'kéo xương vai xuống dưới và ra trước', 'pulls the scapula downwards and forwards'),
    # the hand's lumbricals (p. 95): the knuckles bend while the fingers straighten
    'lumbricals_hand': (ARM, [f'mcp_{i}_flexion' for i in FINGERS] + [f'{k}_hand_{i}_extension' for k in ('pip', 'dip') for i in FINGERS], None, None),
    # the leg
    'sartorius': (LEG, ['knee_flexion', 'hip_lateral_rotation', 'hip_abduction', 'hip_flexion'], 'gấp, dạng và xoay ngoài đùi, gấp cẳng chân (tư thế ngồi của thợ may)', "flexes, abducts and laterally rotates the thigh and flexes the knee (the tailor's sitting position)"),
    'popliteus': (LEG, ['unlock_turn', 'unlock_bend'], 'gấp và xoay trong cẳng chân', 'flexes the leg and rotates it medially'),
    'tibialis_anterior': (LEG, ['ankle_dorsiflexion'], 'gấp mu chân', 'dorsiflexes the foot'),
    # (2026-12-29, the person's rule: one movement, the primary one. These three showed two; the second is a help now, see HELPS.
    # Fibularis tertius: the VTT book, p. 124, names dorsiflexion first, Elsevier's Complete Anatomy says "dorsiflexes foot; assists in eversion".
    # Fibularis brevis: Elsevier "everts foot; assists in plantar flexion", OpenStax, TeachMeAnatomy; VTT, p. 126, names only plantar flexion.
    # Tibialis posterior: the principal invertor (Baxter's The Foot and Ankle in Sport; Elsevier names inversion first); VTT, p. 129, both)
    'fibularis_tertius': (LEG, ['ankle_dorsiflexion'], 'gấp mu chân', 'dorsiflexes the foot'),
    'fibularis_longus': (LEG, ['subtalar_eversion'], 'nghiêng ngoài bàn chân', 'everts the foot'),
    'fibularis_brevis': (LEG, ['subtalar_eversion'], 'nghiêng ngoài bàn chân', 'everts the foot'),
    'tibialis_posterior': (LEG, ['subtalar_inversion'], 'nghiêng trong bàn chân', 'inverts the foot'),
    # the sole's spreaders and closers (p. 130 to 132): the movement they are named for; the bending is their help
    'abductor_hallucis': (LEG, ['mtp_1_abduction'], 'dạng ngón chân cái', 'abducts the great toe'),
    'abductor_digiti_minimi': (LEG, ['mtp_5_abduction'], 'dạng ngón chân út', 'abducts the little toe'),
    'dorsal_interossei': (LEG, ['mtp_2_abduction_medial', 'mtp_2_abduction_lateral', 'mtp_3_abduction', 'mtp_4_abduction'], 'dạng các ngón chân II–IV', 'abduct toes II to IV'),
    'plantar_interossei': (LEG, [f'mtp_{i}_adduction' for i in (3, 4, 5)], 'khép các ngón chân III–V về phía ngón II', 'adduct toes III to V towards toe II'),
    # psoas minor (p. 66; its fact: Kenhub, Wikipedia): the lower back bends forwards, as in the Play of rectus abdominis
    'psoas_minor': (LEG, [f'intervertebral_{x}_flexion' for x in LOWER_BACK[3:]], 'góp phần gấp thân ra trước', 'helps bend the trunk forwards'),
    'articularis_genus': (LEG, ['knee_extension', 'draw_knee_capsule'], 'kéo túi hoạt dịch trên xương bánh chè lên trên khi duỗi gối', 'pulls the suprapatellar bursa upwards as the knee extends'),
    'subclavius': (ARM, ['sink_hang', 'sink_sc'], None, None),
    'palmaris_brevis': (ARM, ['draw_palm_skin'], 'kéo da bờ trong bàn tay về phía giữa gan tay, làm căng da gan bàn tay', 'draws the skin of the medial border of the hand towards the middle of the palm and tenses it'),
    # (four of them: the first draws the thumb to the palm, p. 96; the fingers first, for the hand's group: tools/motions/groups.py)
    'palmar_interossei': (ARM, [f'mcp_{i}_adduction' for i in (2, 4, 5)] + ['cmc_1_adduction'], None, None),
    # the back (p. 70) and the trunk
    **dict.fromkeys(['trapezius', 'levator_scapulae'], (BACK, lambda s: SHRUG if s == 'r' else [f'{i}_l' for i in SHRUG], None, None)),
    'iliocostalis': (BACK, STRAIGHTEN, *UP), 'longissimus': (BACK, STRAIGHTEN, *UP), 'spinalis': (BACK, STRAIGHTEN, *UP),
    'semispinalis': (BACK, lambda s: to_other(HEAD, s), 'xoay đầu và cổ sang bên đối diện', 'turns the head and neck to the other side'),
    'multifidus': (BACK, lambda s: to_other(iv(SPINE), s), *AWAY),
    # (between the neck's vertebrae, C1 to C7, and between the lumbar ones)
    'intertransversarii': (BACK, lambda s: to_same(HEAD[1:] + iv(LOWER_BACK[3:]), s), 'nghiêng cột sống cổ và cột sống thắt lưng sang cùng bên', 'bends the cervical and lumbar spine to the same side'),
    # (p. 69: the first four ribs; the atlas had ribs 2 to 5, tools/trunk_muscles/sps_ribs.py)
    'serratus_posterior_superior': (BACK, lambda s: upper_ribs(s, 4), 'nâng các xương sườn I–IV', 'elevates ribs 1–4'),
    # the lumbar spine alone turns by 4 degrees: the trunk turns in the thoracic spine
    'external_oblique': (TRUNK, lambda s: to_other(iv(SPINE), s), 'xoay thân sang bên đối diện', 'rotates the trunk to the other side'),
    'inguinal_ligament': (TRUNK, lambda s: to_other(iv(SPINE), s), None, None),   # (the lower edge of its tendon: it goes with it)
    # ... and bends to the side in both: the lumbar spine's share alone, 7 of 25 degrees, could hardly be seen
    **dict.fromkeys(['internal_oblique', 'quadratus_lumborum'], (TRUNK, lambda s: to_same(iv(SPINE), s), None, None)),
    # the throat
    'stylohyoid': (SKULL, ['hyoid_up_back'], None, None), 'geniohyoid': (SKULL, ['hyoid_up_front'], None, None),
}
SCALE = {'semispinalis': 0.75,   # (as the splenius, tools/motions/primary.py)
         # the first rib carries the breastbone and with it the collarbone and the shoulder blade: raised as far as the others,
         # by 8 degrees, it drew the blade so far forwards that the iliocostalis came out through it
         'serratus_posterior_superior': 0.7}
# the Play row names the movement that is played. These named the muscle's other actions too; the card's text has them all, and
# the muscle joins in as a helper where one of them is played (HELPS)
WORDS = {LEG: {
    'gluteus_maximus': ('duỗi đùi', 'extends the thigh at the hip'),
    **dict.fromkeys(['gluteus_medius', 'gluteus_minimus'], ('dạng đùi', 'abducts the thigh')),
    'tensor_fasciae_latae': ('góp phần dạng đùi', 'helps abduct the thigh'),
    **dict.fromkeys(['piriformis', 'superior_gemellus', 'inferior_gemellus', 'obturator_internus', 'obturator_externus', 'quadratus_femoris'], ('xoay ngoài đùi', 'rotates the thigh laterally')),
    'rectus_femoris': ('duỗi cẳng chân tại khớp gối', 'extends the knee'),
    **dict.fromkeys(['pectineus', 'adductor_magnus', 'gracilis'], ('khép đùi', 'adducts the thigh')),
    **dict.fromkeys(['biceps_femoris', 'short_head_of_biceps_femoris', 'semitendinosus', 'semimembranosus'], ('gấp cẳng chân tại khớp gối', 'flexes the knee')),
    'gastrocnemius': ('gấp gan chân', 'plantarflexes the foot'), 'plantaris': ('góp phần gấp gan chân', 'helps plantarflex the foot'),
    'adductor_hallucis': ('khép ngón chân cái', 'adducts the great toe'),
}, ARM: {
    'anconeus': ('hỗ trợ duỗi cẳng tay', 'helps extend the elbow'), 'subclavius': ('kéo xương đòn xuống', 'pulls the clavicle down'),
    'flexor_digitorum_profundus': ('gấp các ngón tay II đến V, kể cả ở khớp gian đốt xa', 'flexes fingers II to V, including at the distal interphalangeal joints'),
}, NECK: {
    'sternocleidomastoid': ('nghiêng đầu sang cùng bên và xoay mặt sang bên đối diện', 'tilts the head to the same side and turns the face to the other side'),
    **dict.fromkeys(['scalenus_anterior', 'scalenus_medius', 'scalenus_posterior'], ('nghiêng cổ sang cùng bên', 'tilts the neck to the same side')),
    **dict.fromkeys(['obliquus_capitis_superior', 'rectus_capitis_posterior_major'], ('duỗi đầu', 'extends the head')),
    'omohyoid': ('hạ xương móng', 'lowers the hyoid'), 'thyrohyoid': ('nâng thanh quản khi nuốt', 'raises the larynx in swallowing'),
    'palatopharyngeus': ('nâng hầu và thanh quản khi nuốt', 'raises the pharynx and larynx in swallowing'),
}, SKULL: {
    'digastric': ('hạ hàm dưới (há miệng)', 'lowers the mandible (opens the mouth)'),
    'mylohyoid': ('nâng sàn miệng và xương móng', 'raises the floor of the mouth and the hyoid'),
    'lateral_pterygoid': ('đưa hàm dưới ra trước', 'pushes the mandible forwards'),
    **dict.fromkeys(['medial_pterygoid', 'temporalis'], ('nâng hàm dưới', 'raises the mandible')),
    'nasalis': ('làm hẹp lỗ mũi', 'narrows the nostrils'), 'orbicularis_oculi': ('nhắm mắt', 'closes the eye'),
}, PELVIS: {
    'superficial_transverse_perineal': ('giữ vững trung tâm gân đáy chậu', 'supports the perineal body'),
}}
# where each is seen best from when its muscle is hidden (js/play_view.js): the eye's direction
FROM = {'raise_gh': [-0.6, 0.15, 0.8], 'lower_gh': [-0.4, 0.1, -1], 'start_gh': [-0.35, 0.35, -0.85], 'turn_out_hold': [-0.7, 0.3, -0.65], 'turn_in_hold': [-0.35, 0.3, 0.9],
        'press_down_sc': [-0.3, 0.15, 1]}
# the same for a muscle whose Play others share (else the page takes the side where the least lies in front of it): the back's
# deep muscles and the hip's rotators from behind, as the books show them, the sole's muscles from below, the toes up. A 4th
# number: the view turns there also when the muscle itself can be seen from where one looks, unless one looks from about that
# side already (the least cosine between the two). A muscle that lies under its own helpers, which stay solid, shows from no
# side; without a name the page would take one where a little of it peeps out, the back's muscles through the open ribcage
BEHIND, SOLE, ASIDE = [-0.45, 0.15, -0.88], [0.25, -0.85, 0.46], [-1, 0, 0]
SEEN_FROM = {
    BACK: dict.fromkeys(['splenius_capitis', 'splenius_cervicis', 'iliocostalis', 'longissimus', 'spinalis', 'semispinalis', 'multifidus', 'rotatores', 'interspinales',
                         'rhomboid_major', 'rhomboid_minor', 'serratus_posterior_superior', 'serratus_posterior_inferior'], [*BEHIND, 0.5]),
    LEG: {**dict.fromkeys(['piriformis', 'superior_gemellus', 'inferior_gemellus', 'quadratus_femoris', 'obturator_externus'], BEHIND), 'tibialis_posterior': [0.4, 0.1, -0.91], 'flexor_hallucis_longus': [0.8, 0.05, -0.6],
          'popliteus': [*BEHIND, 0.5],
          'gluteus_maximus': [-0.9, 0.1, -0.45, 0.75],   # (from behind the raised thigh points away: a buttock with a foot under it)
          **dict.fromkeys(['abductor_hallucis', 'flexor_digitorum_brevis', 'abductor_digiti_minimi', 'quadratus_plantae', 'lumbricals', 'flexor_hallucis_brevis',
                           'adductor_hallucis', 'flexor_digiti_minimi_brevis', 'plantar_interossei'], SOLE)},
    # the voice box and the throat: the side where the fewest parts lie before them (from behind, as some atlases draw them,
    # stands the whole nape, whose tendons and bones stay solid); the neck's short muscles from behind, the scalenes and the
    # omohyoid from the side (the page took a look from below, up through the open chest, where no more than they lie)
    NECK: {'cricothyroid': [-0.8, 0.1, 0.6], 'oblique_arytenoid': [-0.8, 0.1, 0.6], 'transverse_arytenoid': [0, 0, 1],
           **dict.fromkeys(['posterior_crico_arytenoid', 'lateral_crico_arytenoid', 'thyro_arytenoid'], ASIDE),
           **dict.fromkeys([f'{x}_pharyngeal_constrictor' for x in ('superior', 'middle', 'inferior')], ASIDE),
           **dict.fromkeys(['rectus_capitis_posterior_major', 'rectus_capitis_posterior_minor', 'obliquus_capitis_superior', 'obliquus_capitis_inferior'], [*BEHIND, 0.5]),
           **dict.fromkeys(['omohyoid', 'scalenus_anterior', 'scalenus_medius', 'scalenus_posterior'], ASIDE), 'longus_colli': [-0.7, -0.45, 0.55],
           'sternothyroid': [-0.4, 0, 0.92]},   # (from the front, through the sternohyoid)
    SKULL: {'geniohyoid': [-0.9, 0, 0.45, 0.5],   # (it draws the hyoid forwards: seen from the side)
            'medial_pterygoid': ASIDE},   # (on the inner side of the jaw's angle)
    TRUNK: {'internal_oblique': [-0.55, 0.05, 0.83],   # (its flank from the front, through the external oblique)
            'innermost_intercostals': ASIDE},
    ARM: {'subclavius': [-0.3, -0.1, 0.95],   # (from the front, through the pectoralis major; without the ribs the least lies behind it)
          'coracobrachialis': [0, 0, 1],   # (from the front, through the biceps)
          'palmar_interossei': [-0.1, 0.2, 0.97, 0.85],   # (the palm: from the hand's edge one finger covers the other as they close)
          'extensor_digiti_minimi': [0.75, 0.05, -0.65]},   # (from the little finger's side; from the back of the hand it straightens towards the eye)
}
# (VTT page; the muscle's own fact in content/lower_limb_muscles/facts.json says the same)
HELPS = {
    'gluteus_maximus': ['hip_lateral_rotation'],                             # p. 112
    'gluteus_medius': ['hip_medial_rotation'], 'gluteus_minimus': ['hip_medial_rotation'], 'tensor_fasciae_latae': ['hip_flexion'],   # p. 113
    'obturator_externus': ['hip_adduction'],                                 # p. 114
    'rectus_femoris': ['hip_flexion'],                                       # p. 116
    'pectineus': ['hip_flexion'], 'gracilis': ['knee_flexion'],              # p. 118
    'biceps_femoris': ['hip_extension', 'knee_lateral_rotation'], 'short_head_of_biceps_femoris': ['knee_lateral_rotation'],   # p. 121
    'semitendinosus': ['hip_extension', 'knee_medial_rotation'], 'semimembranosus': ['hip_extension', 'knee_medial_rotation'],   # p. 122
    'tibialis_anterior': ['subtalar_inversion'],                             # p. 123
    'fibularis_tertius': ['subtalar_eversion'],                              # p. 124
    'fibularis_longus': ['ankle_plantarflexion'], 'fibularis_brevis': ['ankle_plantarflexion'],   # p. 126
    'gastrocnemius': ['knee_flexion'],                                       # p. 127
    'popliteus': ['knee_flexion', 'knee_medial_rotation'],                   # p. 128
    'tibialis_posterior': ['ankle_plantarflexion'],                          # p. 129
}
# the hand. The interossei bend the knuckles and straighten the fingers together with the lumbricals (p. 96; second: Wikipedia
# "Palmar interossei muscles"); the short abductor of the thumb helps to oppose it (p. 93; Wikipedia "Abductor pollicis brevis
# muscle"), the little finger's abductor to bend its first phalanx (p. 94; Kenhub "Abductor digiti minimi muscle of hand")
CURL = lambda fingers: [f'mcp_{i}_flexion' for i in fingers] + [f'{k}_hand_{i}_extension' for k in ('pip', 'dip') for i in fingers]
HELPS_ARM = {'palmar_interossei': CURL((2, 4, 5)), 'dorsal_interossei_hand': CURL((2, 3, 4)),
             'abductor_pollicis_brevis': ['cmc_1_flexion', 'cmc_1_medial_rotation'], 'abductor_digiti_minimi_hand': ['mcp_5_flexion']}
MADE = ('sternum_follow__', 'arm_hang__', 'left_arm__')   # (sternum.py, arm_hang.py: worked out anew for the new Plays)


def path(layer): return os.path.join(ROOT, 'content', layer, 'motions.json')


def bring(D, d, mid):
    """a motion (and its joint) into a layer that does not hold it yet: from another layer, else from content/joints.json"""
    side = re.sub(r'_l$', '', mid)
    if mid not in d['motions']:
        x = next((o['motions'][mid] for o in D.values() if mid in o['motions']), None) or {k: v for k, v in M[side].items() if k != 'range'}
        d['motions'][mid] = copy.deepcopy(x)
        if side in RANGES: d['motions'][mid]['from'], d['motions'][mid]['to'] = RANGES[side]
    j = d['motions'][mid].get('joint')   # (none: a muscle that draws on something no bone holds)
    if j and j not in d['joints']:
        x = next((o['joints'][j] for o in D.values() if o is not d and j in o.get('joints', {}) and o['joints'][j].get('moving')), None) or J['joints'][j]
        d['joints'][j] = copy.deepcopy({k: v for k, v in x.items() if k in ('card', 'pivot', 'axis', 'along', 'band', 'order', 'moving', 'bones')})
        if d is D[LEG] and j in NEW_JOINTS[LEG]: d['joints'][j]['order'] -= 96   # (this layer counts from the ankle: 0, knee 1, hip 2)
    return mid


def main():
    D = {L: json.load(open(path(L), encoding='utf-8')) for L in LAYERS}
    # (a muscle whose model came after the layer's builder has run: tools/muscles/own_pieces.py)
    for L, d in D.items():
        there = {p['id'] for p in json.load(open(os.path.join(ROOT, 'models', L, 'manifest.json'), encoding='utf-8'))['parts']}
        for b in PLAYS:
            for pid in (f'muscle.{b}_r', f'muscle.{b}_l'):
                if PLAYS[b][0] == L and pid in there: d['muscles'].setdefault(pid, [])
    before = copy.deepcopy(D)
    # the lists without what an earlier run put there
    for L, d in D.items():
        for j in NEW_JOINTS.get(L, []): d['joints'].pop(j, None)
        for src in ('muscles', 'helps'):
            for l in d.setdefault(src, {}).values(): l[:] = [m for m in l if m not in OWN]
        for i in OWN: d['motions'].pop(i, None)
    # 1
    for d in D.values():
        for mid, m in d['motions'].items():
            if re.sub(r'_l$', '', mid) in RANGES: m['from'], m['to'] = RANGES[re.sub(r'_l$', '', mid)]
        for pid in list(d.get('scale', {})):
            if pid[7:-2] in NO_SCALE: del d['scale'][pid]
    # 3
    for d, b, ms in [(D[LEG], b, ms) for b, ms in HELPS.items()] + [(D[ARM], b, ms) for b, ms in HELPS_ARM.items()]:
        pid = f'muscle.{b}_r'
        d['helps'][pid] = list(dict.fromkeys(d['helps'].get(pid, []) + ms))
    # 2
    for b, (L, ms, vi, en) in PLAYS.items():
        d = D[L]
        for s in 'rl':
            pid = f'muscle.{b}_{s}'
            if pid not in d['muscles']: continue
            mine = ms(s) if callable(ms) else ms
            for i in mine:
                if i in OWN: d['motions'][i] = {**copy.deepcopy(OWN[i]), **({'frame': {'from': FROM[i]}} if i in FROM else {})}
                bring(D, d, i)
            d['motions'].update({i: d['motions'][i] for i in mine})
            was = [m for m in d['muscles'][pid] + d['helps'].get(pid, []) if not m.startswith(MADE) and not m.endswith('__patella')]   # (the kneecap's: patella.py)
            base = [OWN[i]['base_motion'] for i in mine if OWN.get(i, {}).get('base_motion') and i not in CARRIED]
            # (what sternum.py and arm_hang.py worked out for the very same turns still holds)
            old = before[L]; plain = [m for m in old['muscles'][pid] if not m.startswith(MADE)]
            keep = [m for m in old['muscles'][pid] if m not in plain] if plain == list(mine) and all(old['motions'].get(i) == d['motions'][i] for i in mine) else []
            d['muscles'][pid] = list(mine) + keep
            d['helps'][pid] = [m for m in dict.fromkeys(was + base) if m not in mine]
            if not d['helps'][pid]: del d['helps'][pid]
            if vi: d.setdefault('labels', {})[pid] = {'vi': vi, 'en': en}
            if b in SCALE: d.setdefault('scale', {})[pid] = SCALE[b]
    for L, l in JOINS.items(): D[L].setdefault('joins', {}).update(copy.deepcopy(l))
    for L, l in SHAPES.items(): D[L].setdefault('drape', {}).update({k: v for k, v in l.items() if k in D[L]['muscles']})
    for L, l in WORDS.items():
        for pid in D[L]['muscles']:
            if pid[7:-2] in l: D[L]['labels'][pid] = dict(zip(('vi', 'en'), l[pid[7:-2]]))
    for L, l in SEEN_FROM.items():
        D[L]['seen_from'] = {pid: [-v[0] if pid.endswith('_l') else v[0], *v[1:]] for b, v in l.items() for pid in (f'muscle.{b}_r', f'muscle.{b}_l', f'muscle.{b}') if pid in D[L]['muscles']}
    # every muscle that has one of these movements works with them, as its main action or as a helper
    for d in D.values():
        for pid in d['muscles']:
            mine = d['muscles'][pid] + d['helps'].get(pid, [])
            for i, m in OWN.items():
                if m.get('base_motion') in mine and i not in mine: d['helps'].setdefault(pid, []).append(i)
        # what no muscle of the layer uses goes: a view of several layers merges their files, and an old copy in one of them (the
        # trunk's three all held the belly wall's and the perineum's) stood in the way of the right one
        for src in ('muscles', 'helps'): d[src] = {k: list(dict.fromkeys(l)) for k, l in d[src].items()}
        used = {x for l in d['muscles'].values() for x in l} | {x for l in d['helps'].values() for x in l if d['motions'].get(x, {}).get('joint')}
        for k in [k for k in d['motions'] if k not in used]: del d['motions'][k]
        for j in set(d['joints']) - {m.get('joint') for m in d['motions'].values()}: del d['joints'][j]
    for L, d in D.items():
        if sys.argv[1:] and L not in sys.argv[1:]: continue
        json.dump(d, open(path(L), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, len(d['motions']), 'motions', [b for b, p in PLAYS.items() if p[0] == L])


if __name__ == '__main__': main()
