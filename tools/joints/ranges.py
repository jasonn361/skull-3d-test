"""Normal ranges of the joints' movements, each value with the source it was read in (2026-12-18).

The app's rule for facts: a number is shown only where two independent sources agree. Here two sources agree when
their values (or ranges) lie within 5 degrees, or a tenth of the larger value, of each other; the agreed range runs
from the lowest to the highest of the agreeing values. A movement whose sources differ, or that has one source only,
keeps its values here but gets no "agreed" range: the app plays it and shows no number.

The turn that is PLAYED (tools/joints/build.py) is a separate, smaller figure: enough to show the movement.
"""

SOURCES = {
    'aaos': 'American Academy of Orthopaedic Surgeons, Joint Motion: Method of Measuring and Recording; values as tabled in Physiopedia, "Range of Motion Normative Values"',
    'aaos_b': 'American Academy of Orthopaedic Surgeons normal values of the hand and the spine, as listed in the Brainscape deck "AAOS & normal values"',
    'luttgens': 'Luttgens K, Hamilton N. Kinesiology: Scientific Basis of Human Motion, 9th ed. 1997; values as tabled in WikEM, "Range of motion by joint"',
    'cdc': 'Soucie JM et al. Range of motion measurements: reference values. Haemophilia 2011; CDC Normal Joint Range of Motion Study public dataset (means, 674 people aged 2 to 69)',
    'dshs': 'Washington State DSHS form 13-585A, Range of Joint Motion Evaluation Chart (rev. 2014)',
    'va': 'United States 38 CFR 4.71a, Plate V (spine); values as tabled in Physiopedia, "Range of Motion Normative Values"',
    'dutton': "Dutton M. Dutton's Orthopaedic Examination, Evaluation and Intervention (McGraw-Hill), goniometry tables of the hand and the foot",
    'physiotutors': 'Physiotutors wiki, "Wrist and hand active range of motion"',
    'qut': 'Queensland University of Technology, podiatry anatomy app, "1st MTP joint ROM"',
    'neumann': 'Neumann DA. Kinesiology of the Musculoskeletal System, 2nd ed. 2010; values as cited in Physiopedia, "Sternoclavicular Joint"',
    'weinberg': 'Physiopedia, "Movements of the TMJ and treatment considerations" (Weinberg)',
    'wp': 'White AA, Panjabi MM. Clinical Biomechanics of the Spine (1978; 2nd ed. 1990), representative values of each segment; C3 to T1 as cited in Musculoskeletal Key, "Mid and lower cervical spine"',
    'inman': 'Inman VT. The Joints of the Ankle. 1976 (subtalar axis: 42 degrees up, 23 degrees medial)',
    'manter': 'Manter JT. Movements of the subtalar and transverse tarsal joints. Anat Rec 1941 (subtalar axis: 42 degrees up, 16 degrees medial)',
}


def V(*pairs, **kw):
    return dict(values=list(pairs), **kw)


RANGES = {
    # ---- hip, knee, ankle, foot
    'hip_flexion': V((120, 'aaos'), (100, 'luttgens'), (132, 'cdc')),
    'hip_extension': V((20, 'aaos'), (30, 'luttgens'), (18.5, 'cdc')),
    'hip_abduction': V((40, 'aaos'), (40, 'luttgens')),
    'hip_adduction': V((20, 'aaos'), (20, 'luttgens')),
    'hip_medial_rotation': V((45, 'aaos'), (40, 'luttgens')),
    'hip_lateral_rotation': V((45, 'aaos'), (50, 'luttgens')),
    'knee_flexion': V((135, 'aaos'), (150, 'luttgens'), (140, 'cdc')),
    'knee_extension': V((0, 'aaos'), (0, 'cdc')),
    'ankle_dorsiflexion': V((20, 'aaos'), (20, 'dshs'), (15, 'cdc')),
    'ankle_plantarflexion': V((50, 'aaos'), (40, 'dshs'), (57, 'cdc')),
    'foot_inversion': V((30, 'dshs')),
    'foot_eversion': V((20, 'dshs')),
    'hallux_mp_flexion': V((45, 'dutton'), (45, 'qut')),
    'hallux_mp_extension': V((70, 'dutton'), ((70, 90), 'qut')),
    'hallux_ip_flexion': V((90, 'dutton')),
    'hallux_ip_extension': V((0, 'dutton')),
    'toe_mp_flexion': V((40, 'dutton')),
    'toe_mp_extension': V((40, 'dutton')),
    'toe_pip_flexion': V((35, 'dutton')),
    'toe_pip_extension': V((0, 'dutton')),
    'toe_dip_flexion': V((60, 'dutton')),
    'toe_dip_extension': V((30, 'dutton')),
    # ---- shoulder, elbow, forearm, wrist, hand
    'shoulder_flexion': V((180, 'aaos'), (180, 'luttgens'), (170, 'cdc')),
    'shoulder_extension': V(((40, 60), 'aaos'), (50, 'luttgens'), (50, 'dshs')),
    'shoulder_abduction': V(((160, 180), 'aaos'), (180, 'luttgens')),
    'shoulder_adduction': V((30, 'aaos'), (30, 'dshs'), (50, 'luttgens')),
    'shoulder_medial_rotation': V((70, 'aaos'), (90, 'luttgens')),
    'shoulder_lateral_rotation': V((90, 'aaos'), (90, 'luttgens')),
    'elbow_flexion': V(((140, 150), 'aaos'), (140, 'luttgens'), (148, 'cdc'), (150, 'dshs')),
    'elbow_extension': V((0, 'aaos'), (0, 'dshs')),
    'forearm_pronation': V(((80, 90), 'aaos'), (80, 'luttgens'), (80, 'cdc'), (80, 'dshs')),
    'forearm_supination': V(((80, 90), 'aaos'), (80, 'luttgens'), (87, 'cdc'), (80, 'dshs')),
    'wrist_flexion': V(((60, 80), 'aaos'), (60, 'luttgens'), (60, 'dshs'), ((80, 90), 'physiotutors')),
    'wrist_extension': V(((60, 70), 'aaos'), (60, 'luttgens'), (60, 'dshs'), ((70, 90), 'physiotutors')),
    'wrist_radial_deviation': V((20, 'aaos'), (20, 'luttgens'), (20, 'dshs'), (15, 'physiotutors')),
    'wrist_ulnar_deviation': V((30, 'aaos'), (30, 'luttgens'), (30, 'dshs'), ((30, 45), 'physiotutors')),
    'sc_elevation': V((45, 'neumann')),
    'sc_depression': V((10, 'neumann')),
    'sc_protraction': V(((15, 30), 'neumann')),
    'sc_retraction': V(((15, 30), 'neumann')),
    'sc_rotation': V(((40, 50), 'neumann')),
    'thumb_cmc_flexion': V(((45, 50), 'dutton'), (15, 'aaos_b')),
    'thumb_cmc_abduction': V(((60, 70), 'dutton'), (70, 'aaos_b')),
    'thumb_mp_flexion': V(((50, 55), 'dutton'), (60, 'dshs'), (50, 'aaos_b')),
    'thumb_mp_extension': V((0, 'dutton'), (0, 'aaos_b')),
    'thumb_ip_flexion': V(((85, 90), 'dutton'), (80, 'dshs'), (80, 'aaos_b')),
    'thumb_ip_extension': V(((0, 5), 'dutton'), (20, 'aaos_b')),
    'finger_mp_flexion': V(((85, 90), 'dutton'), (90, 'aaos_b')),
    'finger_mp_extension': V(((30, 45), 'dutton'), (45, 'aaos_b')),
    'finger_mp_abduction': V(((20, 30), 'dutton'), (25, 'aaos_b')),
    'finger_pip_flexion': V(((100, 115), 'dutton'), (100, 'aaos_b')),
    'finger_pip_extension': V((0, 'dutton'), (0, 'aaos_b')),
    'finger_dip_flexion': V(((80, 90), 'dutton'), (90, 'aaos_b')),
    'finger_dip_extension': V((20, 'dutton'), (0, 'aaos_b')),
    # ---- spine, by part (the whole neck; the thoracic and lumbar spine together)
    'cervical_flexion': V((45, 'va'), (60, 'luttgens'), (45, 'aaos_b')),
    'cervical_extension': V((45, 'va'), (75, 'luttgens'), (45, 'aaos_b')),
    'cervical_lateral_flexion': V((45, 'va'), (45, 'luttgens'), (45, 'aaos_b')),
    'cervical_rotation': V((80, 'va'), (80, 'luttgens'), (60, 'aaos_b')),
    'thoracolumbar_flexion': V((90, 'va'), (90, 'dshs'), ((45, 50), 'luttgens')),
    'thoracolumbar_extension': V((30, 'va'), (25, 'dshs'), (25, 'luttgens'), (25, 'aaos_b')),
    'thoracolumbar_lateral_flexion': V((30, 'va'), (25, 'luttgens'), (35, 'aaos_b')),
    'thoracolumbar_rotation': V((30, 'va'), (30, 'luttgens'), (45, 'aaos_b')),
    # ---- jaw (millimetres between the incisors)
    'jaw_opening': V((50, 'weinberg'), unit='mm', play_mm=35),
    'jaw_protrusion': V(unit='mm'),
    'jaw_lateral': V(unit='mm', play_mm=8),
}

# What is played for a whole part of the column: the range of that part (the agreed one, its lower end; the neck's
# extension has one source). Each segment plays its share of it.
PART_PLAY = {
    'cervical': {'flexion': 45, 'extension': 45, 'lateral': 45, 'rotation': 80},
    'thoracolumbar': {'flexion': 90, 'extension': 25, 'lateral': 25, 'rotation': 30},
}

# Each segment of the column: (flexion + extension, side bending to one side, turning to one side), degrees.
# White and Panjabi's representative values. They set how the spine's movement is shared out between the segments
# when it is played (a segment's turn = the part's range x the segment's share of the part's sum); no segment's own
# number is shown (one source).
SEGMENT = {
    'atlanto_occipital': (25, 5, 5), 'atlanto_axial': (20, 5, 40),
    'intervertebral_c2_c3': (10, 10, 3), 'intervertebral_c3_c4': (13, 11, 11), 'intervertebral_c4_c5': (12, 11, 12),
    'intervertebral_c5_c6': (17, 8, 10), 'intervertebral_c6_c7': (16, 7, 9), 'intervertebral_c7_t1': (9, 4, 8),
    'intervertebral_t1_t2': (4, 5, 9), 'intervertebral_t2_t3': (4, 6, 8), 'intervertebral_t3_t4': (4, 5, 8),
    'intervertebral_t4_t5': (4, 6, 8), 'intervertebral_t5_t6': (4, 6, 8), 'intervertebral_t6_t7': (5, 6, 7),
    'intervertebral_t7_t8': (6, 6, 7), 'intervertebral_t8_t9': (6, 6, 6), 'intervertebral_t9_t10': (6, 6, 4),
    'intervertebral_t10_t11': (9, 7, 2), 'intervertebral_t11_t12': (12, 9, 2), 'intervertebral_t12_l1': (12, 8, 2),
    'intervertebral_l1_l2': (12, 6, 2), 'intervertebral_l2_l3': (14, 6, 2), 'intervertebral_l3_l4': (15, 8, 2),
    'intervertebral_l4_l5': (16, 6, 2), 'intervertebral_l5_s1': (17, 3, 1),
}


def _span(v):
    return (float(v[0]), float(v[1])) if isinstance(v, (tuple, list)) else (float(v), float(v))


def agreed(R):
    """the largest group of sources whose values all lie within the tolerance of one another -> {deg: [lo, hi], sources}"""
    vals = [(_span(v), s) for v, s in R['values']]
    best = None
    for i, (a, _) in enumerate(vals):
        group = [vals[i]]
        for j, (b, _) in enumerate(vals):
            if j == i:
                continue
            ok = all(max(0.0, max(x[0][0], b[0]) - min(x[0][1], b[1])) <= max(5.0, 0.1 * max(x[0][1], b[1])) for x in group)
            if ok:
                group.append(vals[j])
        if len({s for _, s in group}) >= 2 and (best is None or len(group) > len(best)):
            best = group
    if not best:
        return None
    lo, hi = min(g[0][0] for g in best), max(g[0][1] for g in best)
    return {'deg': [round(lo), round(hi)], 'sources': [s for _, s in best]}


def segment_play(jid):
    """(flexion, extension, side bending, turning) played at one segment: its share of its part's range"""
    part = 'cervical' if jid.startswith('atlanto') or jid.startswith('intervertebral_c') else 'thoracolumbar'
    keys = [k for k in SEGMENT if ('cervical' if k.startswith('atlanto') or k.startswith('intervertebral_c') else 'thoracolumbar') == part]
    tot = [sum(SEGMENT[k][i] for k in keys) for i in range(3)]
    fe, lb, ar = SEGMENT[jid]
    P = PART_PLAY[part]
    return (round(fe / tot[0] * P['flexion'], 2), round(fe / tot[0] * P['extension'], 2), round(lb / tot[1] * P['lateral'], 2), round(ar / tot[2] * P['rotation'], 2))
