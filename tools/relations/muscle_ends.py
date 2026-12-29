"""Where the muscles arise and end, and their nerves: the table that muscles.py writes as rows of the Relations tab.

An entry is the COMPLETE list of the ends of one kind (origin, insertion) of a muscle, whichever pack says them. A
muscle or a kind that is not here has all its rows in the packs already (the bone's pack: "biceps brachii inserts on
the radial tuberosity"; the nerves' pack: "supplied by the musculocutaneous nerve").

An end is the id of a part or of a place on it, a run() of neighbours, or an at() with more to say:
  by       the sources that give the levels, where the muscle's own checked fact gives none ("the lower ribs"): the row
           then has a sentence of its own ("Origin: ribs 9 to 12.") and the muscle's fact after it. Two or more, all read
  detail   (Vietnamese, English): the head, the belly or the branch of the nerve that the row is about
  each     said of a whole that the app shows as several parts (the intercostal nerves), and true of each of them: the
           row stands on their cards too
  depth    "extra": only under "Đầy đủ" on the card of the bone
  but      { a member of the run: the place on it that is made for this muscle }
  langs    VI or EN: an end that only that language's books teach. The row stands on that language's page alone

Every level was read in the sources named here and held against our own 3D muscle (2026-12-22). Each language follows
its own books (person, 2026-12-28): the Vietnamese page the VTT book, the English page the English ones (Terminologia
Anatomica, Gray's, Moore, OpenStax). Where they name the same end, one row serves both; where they do not, the end stands
here once for each, with langs. The facts under these rows are in vtt_ends.py. Change an end there and here together.
"""

VI, EN = {'langs': ['vi']}, {'langs': ['en']}


def run(place, first, last, by=None, **more):
    """Neighbours along the spine or the ribs, as one end: run('spinous_process', 'T2', 'T5'), run('rib', 5, 12)."""
    return {'run': (place, first, last), 'by': by, **more}


def at(end, by=None, **more):
    return {'end': end, 'by': by, **more}


VTT = 'vtt-bai-giang-giai-phau-2026'
ERECTOR = ['kh-erector-spinae', 'wp-erector-spinae']
DEEP_BACK = ['kh-intrinsic-back-muscles', 'tma-back-intrinsic']
COLLI = ['tma-prevertebral', 'wp-longus-colli']
PSOAS = ['wp-psoas-major-muscle', 'kh-psoas-major']
NECK_PAIRS = ['wp-intertransversarii', 'kh-posterior-intertransversarii-colli', 'els-anterior-intertransversarii-colli']
SPACES = ['kh-intercostal-muscles', 'tma-thoracic-cage-muscles']   # eleven intercostal spaces
MEDIAL, LATERAL = ('đầu trong', 'medial head'), ('đầu ngoài', 'lateral head')
OBLIQUE, TRANSVERSE = ('đầu chéo', 'oblique head'), ('đầu ngang', 'transverse head')
SUPERFICIAL, DEEP = ('đầu nông', 'superficial head'), ('đầu sâu', 'deep head')
RIBS_PART = ('phần ức sườn', 'sternocostal head')
BETWEEN = 'lig.interosseous_membrane_forearm'   # the membrane between the radius and the ulna
HINDARM = [VTT, 'tma-posterior-forearm']
RING, GALEA = 'muscle.common_tendinous_ring', 'muscle.epicranial_aponeurosis'

ENDS = {
    # ---- the back, superficial and intermediate
    'trapezius': {
        'origin': ['occipital_bone.external_occipital_protuberance', 'occipital_bone.superior_nuchal_line', 'lig.nuchal', run('spinous_process', 'C7', 'T12')],
    },
    'latissimus_dorsi': {
        'origin': [run('spinous_process', 'T6', 'T12', by=[VTT, 'tma-back-superficial'], **VI),
                   run('spinous_process', 'T7', 'T12', by=['kh-latissimus-dorsi', 'radiopaedia-latissimus-dorsi'], **EN), 'hip_bone.iliac_crest', run('rib', 9, 12, by=[VTT, 'wp-latissimus-dorsi'])],
    },
    'rhomboid_major': {'origin': [run('spinous_process', 'T2', 'T5')]},
    'rhomboid_minor': {'origin': ['vertebra_c7.spinous_process', 'vertebra_t1.spinous_process']},
    'levator_scapulae': {'origin': [run('transverse_process', 'C1', 'C4')]},
    'serratus_posterior_superior': {   # (VTT p. 69 and Y Hà Nội: C6 to T2, the first four ribs)
        'origin': ['lig.nuchal', run('spinous_process', 'C6', 'T2')],
        'insertion': [run('rib', 1, 4)],
    },
    'serratus_posterior_inferior': {
        'origin': [run('spinous_process', 'T11', 'L2', by=['wp-serratus-posterior-inferior', 'kh-serratus-posterior'])],
        'insertion': [run('rib', 9, 12)],
    },
    # ---- the back, deep
    'splenius_capitis': {'origin': ['lig.nuchal', run('spinous_process', 'C7', 'T3')]},
    'splenius_cervicis': {
        'origin': [run('spinous_process', 'T3', 'T6')],
        'insertion': [run('transverse_process', 'C1', 'C3')],
    },
    'iliocostalis': {
        'origin': [at('hip_bone.iliac_crest', by=['kh-erector-spinae', 'wp-iliocostalis']), at('sacrum', by=['kh-erector-spinae', 'wp-iliocostalis'])],
        'insertion': [run('rib_angle', 1, 12, by=['kh-erector-spinae', 'wp-iliocostalis']), run('transverse_process', 'C4', 'C7', by=['kh-erector-spinae', 'wp-iliocostalis'])],
    },
    'longissimus': {
        'origin': [at('hip_bone.iliac_crest', by=ERECTOR), at('sacrum', by=ERECTOR), run('transverse_process', 'T1', 'T5', by=['kh-erector-spinae', 'wp-longissimus'])],
        'insertion': [run('transverse_process', 'T1', 'T12', by=['tma-back-intrinsic', 'wp-longissimus']), run('transverse_process', 'C2', 'C6', by=['kh-erector-spinae', 'wp-longissimus']),
                      run('rib', 7, 12, by=['kh-erector-spinae', 'wp-longissimus']), 'temporal_bone.mastoid_process'],
    },
    'spinalis': {
        'origin': [run('spinous_process', 'T11', 'L2', by=['kh-erector-spinae', 'wp-spinalis']), at('vertebra_c7.spinous_process', by=['kh-erector-spinae', 'wp-spinalis'])],
        'insertion': [run('spinous_process', 'C2', 'C4', by=['kh-erector-spinae', 'wp-spinalis']), run('spinous_process', 'T2', 'T8', by=['kh-erector-spinae', 'tma-back-intrinsic'])],
    },
    'semispinalis': {
        'origin': [run('transverse_process', 'C4', 'T10')],
        'insertion': [run('spinous_process', 'C2', 'T4', by=[*DEEP_BACK, 'wp-semispinalis']), 'occipital_bone'],
    },
    'multifidus': {
        'origin': ['sacrum.dorsal_surface', 'hip_bone.posterior_superior_iliac_spine', run('mammillary_process', 'L1', 'L5', by=DEEP_BACK),
                   run('transverse_process', 'T1', 'T12', by=DEEP_BACK), run('articular_process', 'C4', 'C7', by=DEEP_BACK)],
        'insertion': [run('spinous_process', 'C2', 'L5', by=['els-multifidus', 'anatomyzone-multifidus'])],
    },
    'rotatores': {
        'origin': [run('transverse_process', 'T2', 'T12', by=['kh-intrinsic-back-muscles', 'wp-rotatores'])],
        'insertion': [run('lamina', 'T1', 'T11', by=['kh-intrinsic-back-muscles', 'wp-rotatores']), run('spinous_process', 'T1', 'T11', by=['kh-intrinsic-back-muscles', 'wp-rotatores'])],
    },
    'interspinales': {
        'origin': [run('spinous_process', 'C3', 'T2', by=['kh-intrinsic-back-muscles', 'rp-interspinales']), at('vertebra_t11.spinous_process', by=['kh-intrinsic-back-muscles', 'rp-interspinales']),
                   at('vertebra_t12.spinous_process', by=['kh-intrinsic-back-muscles', 'rp-interspinales']), run('spinous_process', 'L2', 'L5', by=['kh-intrinsic-back-muscles', 'rp-interspinales'])],
        'insertion': [run('spinous_process', 'C2', 'T1', by=['kh-intrinsic-back-muscles', 'rp-interspinales']), at('vertebra_t10.spinous_process', by=['kh-intrinsic-back-muscles', 'rp-interspinales']),
                      at('vertebra_t11.spinous_process', by=['kh-intrinsic-back-muscles', 'rp-interspinales']), run('spinous_process', 'L1', 'L4', by=['kh-intrinsic-back-muscles', 'rp-interspinales'])],
    },
    # (seven pairs in the neck, the last between C7 and T1, and those of the loins)
    'intertransversarii': {
        'origin': [run('transverse_process', 'C2', 'T1', by=NECK_PAIRS), run('transverse_process', 'L2', 'L5', by=['kh-intrinsic-back-muscles', 'wp-intertransversarii'])],
        'insertion': [run('transverse_process', 'C1', 'C7', by=NECK_PAIRS), run('transverse_process', 'L1', 'L4', by=['kh-intrinsic-back-muscles', 'wp-intertransversarii'])],
    },
    # ---- the chest wall
    'levatores_costarum': {
        'origin': [run('transverse_process', 'C7', 'T11')],
        'insertion': [run('rib', 1, 12, by=['kh-levatores-costarum', 'wp-levatores-costarum'])],
    },
    'external_intercostals': {'origin': [run('rib', 1, 11, by=SPACES)], 'insertion': [run('rib', 2, 12, by=SPACES)]},
    'internal_intercostals': {'origin': [run('costal_groove', 1, 11, by=[*SPACES, 'wp-internal-intercostal'])], 'insertion': [run('rib', 2, 12, by=[*SPACES, 'wp-internal-intercostal'])]},
    'innermost_intercostals': {'origin': [run('costal_groove', 1, 11, by=SPACES)], 'insertion': [run('rib', 2, 12, by=SPACES)]},
    'subcostales': {'origin': [run('rib', 6, 9)], 'insertion': [run('rib', 8, 11)]},   # (the four slips of our model; the fact: "a lower rib")
    'transversus_thoracis': {'insertion': [run('costal_cartilage', 2, 6)]},
    'diaphragm': {'origin': ['xiphoid_process', run('rib', 7, 12), run('costal_cartilage', 7, 10), run('body', 'L1', 'L3')]},
    # ---- the abdominal wall (the eleventh and twelfth cartilages are no parts of their own in the app)
    # (VTT p. 63: it arises above and ends on the pubis; every English book has it the other way round. The bones' packs say
    # the xiphoid process and the pubic crest)
    'rectus_abdominis': {
        'origin': [at('xiphoid_process', **VI), run('costal_cartilage', 5, 7, **VI), at('hip_bone.pubic_crest', **EN), at('joint.pubic_symphysis', **EN)],
        'insertion': [at('hip_bone.pubic_crest', **VI), at('joint.pubic_symphysis', **VI), at('xiphoid_process', **EN), run('costal_cartilage', 5, 7, **EN)],
    },
    'pyramidalis': {'insertion': ['muscle.linea_alba']},
    'external_oblique': {
        'origin': [run('rib', 5, 12)],
        'insertion': ['hip_bone.iliac_crest', 'hip_bone.anterior_superior_iliac_spine', 'hip_bone.pubic_tubercle', 'hip_bone.pubic_crest', 'muscle.linea_alba'],
    },
    'internal_oblique': {
        'origin': ['hip_bone.iliac_crest', 'muscle.inguinal_ligament'],
        'insertion': [run('rib', 10, 12, by=[VTT, 'tma-abdominal-wall', 'wp-internal-oblique']), 'hip_bone.pubic_crest', 'hip_bone.pecten_pubis', 'muscle.linea_alba'],
    },
    'cremaster': {'origin': ['muscle.internal_oblique']},
    'transversus_abdominis': {
        'origin': ['hip_bone.iliac_crest', 'muscle.inguinal_ligament', run('costal_cartilage', 7, 10), 'rib_11', 'rib_12'],
        'insertion': ['hip_bone.pubic_crest', 'hip_bone.pecten_pubis', 'muscle.linea_alba'],
    },
    'quadratus_lumborum': {'insertion': ['rib_12', run('transverse_process', 'L1', 'L4', by=['kh-quadratus-lumborum', 'wp-quadratus-lumborum'])]},
    # ---- the pelvic floor
    'ischiocavernosus': {'origin': ['hip_bone.ischial_tuberosity', 'hip_bone.ischiopubic_ramus']},   # (VTT p. 337: its own fact names both since 2026-12-28)
    # ---- the neck
    'platysma': {'insertion': []},   # (VTT p. 36: the skin below the chin, no bone: see NO_ROW)
    # (VTT p. 36, TeachMeAnatomy and Gray's: on the occipital bone between the two nuchal lines)
    'obliquus_capitis_superior': {'insertion': ['occipital_bone.superior_nuchal_line', 'occipital_bone.inferior_nuchal_line']},
    'sternocleidomastoid': {'origin': ['manubrium', 'clavicle']},
    'longus_colli': {
        'origin': [run('anterior_tubercle', 'C3', 'C5', by=COLLI), run('body', 'T1', 'T3', by=COLLI)],
        'insertion': ['atlas.anterior_tubercle', run('body', 'C2', 'C4', by=COLLI), at('vertebra_c5.anterior_tubercle', by=COLLI), at('vertebra_c6.carotid_tubercle', by=COLLI, detail=('đốt sống cổ VI', 'C6'))],
    },
    'longus_capitis': {'origin': [run('anterior_tubercle', 'C3', 'C6')]},
    'rectus_capitis_lateralis': {'insertion': ['occipital_bone']},   # (its jugular process is no place of its own in the app)
    'scalenus_anterior': {'origin': [run('anterior_tubercle', 'C3', 'C6')]},
    'scalenus_medius': {'origin': [run('posterior_tubercle', 'C2', 'C7')]},
    'scalenus_posterior': {'origin': [run('posterior_tubercle', 'C4', 'C6')]},
    'middle_pharyngeal_constrictor': {'origin': ['hyoid_bone.greater_horn', 'hyoid_bone.lesser_horn', 'lig.stylohyoid']},
    # ---- the head
    'levator_labii_superioris': {'origin': ['zygomatic_bone']},   # (VTT p. 32: the outer rim of the orbit and the outer surface of that bone)
    'superior_rectus': {'origin': [RING]},
    'inferior_rectus': {'origin': [RING]},
    'medial_rectus': {'origin': [RING]},
    'lateral_rectus': {'origin': [RING]},
    'frontalis': {'origin': [GALEA]},
    'occipitalis': {'insertion': [GALEA]},
    'temporoparietalis': {'insertion': [GALEA]},
    'orbicularis_oculi': {'origin': ['frontal_bone', 'maxilla.frontal_process', 'lacrimal_bone.lacrimal_sac_fossa']},
    'mentalis': {'origin': ['mandible.body']},   # (the incisive fossa is no place of its own in the app)
    'buccinator': {'insertion': ['muscle.orbicularis_oris']},
    'lateral_pterygoid': {'insertion': ['mandible.pterygoid_fovea', 'mandible.neck', 'lig.tmj_capsule', 'lig.tmj_disc']},
    'digastric': {
        'origin': [at('mandible.digastric_fossa', detail=('bụng trước', 'anterior belly')), at('temporal_bone.mastoid_notch', detail=('bụng sau', 'posterior belly'))],
        'insertion': [at('hyoid_bone.body', detail=('gân trung gian', 'intermediate tendon')), at('hyoid_bone.greater_horn', detail=('gân trung gian', 'intermediate tendon'))],
    },
    # ---- the arm
    'pectoralis_major': {   # (VTT p. 83: three parts; the sheath of rectus abdominis, not drawn, is the oblique's aponeurosis in front of the ribs)
        'origin': ['clavicle', *(at(end, detail=RIBS_PART) for end in ('manubrium', 'sternum_body')), run('costal_cartilage', 1, 6, detail=RIBS_PART),
                   *(at(end, detail=RIBS_PART) for end in ('rib_5', 'rib_6')),
                   at('muscle.external_oblique', detail=('phần bụng', 'abdominal part'), fact='f.upper_limb_muscles.pectoralis_major.origin.2')],
    },
    'pectoralis_minor': {'origin': [run('rib', 3, 5)]},
    'serratus_anterior': {'origin': [run('rib', 1, 8, but={'rib_2': 'rib_2.serratus_anterior_tuberosity'})]},
    'brachialis': {'insertion': ['ulna.tuberosity', at('ulna.coronoid_process', by=[VTT, 'wp-brachialis-muscle'])]},
    'flexor_carpi_radialis': {'insertion': ['metacarpal_2.base', at('metacarpal_3.base', **EN)]},   # (VTT p. 88: the second metacarpal alone)
    'flexor_carpi_ulnaris': {
        'origin': [at('humerus.medial_epicondyle', detail=('đầu cánh tay', 'humeral head')), at('ulna.olecranon', detail=('đầu trụ', 'ulnar head')),
                   at('ulna.posterior_border', by=[VTT, 'kh-flexor-carpi-ulnaris'], detail=('đầu trụ', 'ulnar head'))],
    },
    'flexor_digitorum_superficialis': {
        'origin': [at('humerus.medial_epicondyle', detail=('đầu cánh tay – trụ', 'humero-ulnar head')),
                   at('ulna.coronoid_process', by=[VTT, 'kh-flexor-digitorum-superficialis'], detail=('đầu cánh tay – trụ', 'humero-ulnar head')),
                   at('radius.anterior_border', by=[VTT, 'kh-flexor-digitorum-superficialis'], detail=('đầu quay', 'radial head'))],
    },
    'flexor_digitorum_profundus': {'origin': ['ulna.medial_surface', 'ulna.anterior_surface', at(BETWEEN, by=[VTT, 'wp-flexor-digitorum-profundus'])]},
    'flexor_pollicis_longus': {'origin': ['radius.anterior_surface', at(BETWEEN, by=['tma-anterior-forearm', 'wp-list-skeletal-muscles'])]},
    'extensor_digiti_minimi': {'insertion': [at('proximal_phalanx_hand_5', by=[VTT, 'wp-list-skeletal-muscles'])]},
    'supinator': {
        'origin': [at('humerus.lateral_epicondyle', by=[VTT, 'wp-supinator-muscle']), at('lig.radial_collateral_elbow', by=[VTT, 'wp-supinator-muscle']),
                   at('lig.annular_radius', by=[VTT, 'wp-supinator-muscle']), 'ulna.supinator_crest'],
    },
    'abductor_pollicis_longus': {'origin': ['radius.posterior_surface', 'ulna.posterior_surface', at(BETWEEN, by=HINDARM)]},
    'extensor_pollicis_brevis': {'origin': ['radius.posterior_surface', at(BETWEEN, by=HINDARM)]},
    'extensor_pollicis_longus': {'origin': ['ulna.posterior_surface', at(BETWEEN, by=HINDARM)]},
    'extensor_indicis': {
        'origin': ['ulna.posterior_surface', at(BETWEEN, by=HINDARM)],
        'insertion': [at('muscle.extensor_digitorum', by=[VTT, 'wp-extensor-indicis'], detail=('gân ngón trỏ', 'tendon of the index finger'))],
    },
    'palmaris_longus': {'insertion': ['muscle.palmar_aponeurosis', at('muscle.flexor_retinaculum_hand', by=[VTT, 'tma-anterior-forearm'])]},
    'palmaris_brevis': {'origin': ['muscle.palmar_aponeurosis', 'muscle.flexor_retinaculum_hand']},
    'abductor_pollicis_brevis': {'origin': ['muscle.flexor_retinaculum_hand', 'scaphoid.tubercle', 'trapezium.tubercle']},
    'opponens_pollicis': {'origin': ['trapezium.tubercle', 'muscle.flexor_retinaculum_hand']},
    'flexor_digiti_minimi_brevis_hand': {'origin': ['hamate.hook', 'muscle.flexor_retinaculum_hand']},
    'opponens_digiti_minimi': {'origin': ['hamate.hook', 'muscle.flexor_retinaculum_hand']},
    'flexor_pollicis_brevis': {
        'origin': [at('muscle.flexor_retinaculum_hand', detail=SUPERFICIAL), at('trapezium.tubercle', detail=SUPERFICIAL), at('trapezoid', by=[VTT, 'wp-flexor-pollicis-brevis'], detail=DEEP), at('capitate', by=[VTT, 'wp-flexor-pollicis-brevis'], detail=DEEP)],
    },
    'adductor_pollicis': {'origin': [at('capitate', detail=OBLIQUE), at('metacarpal_2.base', detail=OBLIQUE), at('metacarpal_3.base', detail=OBLIQUE), at('metacarpal_3.body', detail=TRANSVERSE)]},
    'lumbricals_hand': {
        'origin': ['muscle.flexor_digitorum_profundus'],
        'insertion': [at('muscle.extensor_digitorum', by=[VTT, 'wp-lumbricals-hand'], detail=('phần ngoài của các gân ngón tay', 'lateral part of the finger tendons'))],
    },
    'palmar_interossei': {   # (four: the first is the thumb's, VTT p. 96)
        'origin': ['metacarpal_1.base', 'metacarpal_2.body', 'metacarpal_4.body', 'metacarpal_5.body'],
        'insertion': [f'proximal_phalanx_hand_{n}.base' for n in (1, 2, 4, 5)],
    },
    'dorsal_interossei_hand': {
        'origin': ['metacarpal_1.body', 'metacarpal_2.body', 'metacarpal_3.body', 'metacarpal_4.body', 'metacarpal_5.body'],
        'insertion': ['proximal_phalanx_hand_2.base', 'proximal_phalanx_hand_3.base', 'proximal_phalanx_hand_4.base'],
    },
    # ---- the hip and the thigh
    'gluteus_maximus': {
        'origin': ['hip_bone.iliac_crest', 'hip_bone.posterior_gluteal_line', 'sacrum', 'coccyx', at('lig.sacrotuberous', by=[VTT, 'wp-gluteus-maximus'])],
        'insertion': ['femur.gluteal_tuberosity', 'muscle.iliotibial_tract'],
    },
    'piriformis': {'origin': ['sacrum.pelvic_surface', at('hip_bone.greater_sciatic_notch', by=[VTT, 'wp-piriformis'])]},
    'tensor_fasciae_latae': {'insertion': ['muscle.iliotibial_tract']},
    'iliotibial_tract': {'origin': ['hip_bone.iliac_crest'], 'insertion': ['tibia.iliotibial_tubercle']},
    'quadriceps_tendon': {
        'origin': ['muscle.rectus_femoris', 'muscle.vastus_lateralis', 'muscle.vastus_medialis', 'muscle.vastus_intermedius'],
        'insertion': ['patella.base'],
    },
    'obturator_internus': {'origin': ['hip_bone.obturator_foramen', 'hip_bone.quadrilateral_surface', 'lig.obturator_membrane']},
    'obturator_externus': {'origin': ['hip_bone.obturator_foramen', 'lig.obturator_membrane']},
    'psoas_major': {'origin': [run('body', 'T12', 'L4', by=PSOAS), run('transverse_process', 'L1', 'L5', by=PSOAS)]},
    'psoas_minor': {'origin': ['vertebra_t12.body', 'vertebra_l1.body', 'lig.intervertebral_disc_t12_l1'], 'insertion': ['hip_bone.pecten_pubis', 'hip_bone.iliopubic_eminence']},
    'articularis_genus': {'origin': ['femur.body'], 'insertion': ['lig.knee_capsule']},
    'biceps_femoris': {'insertion': ['fibula.head', at('tibia.lateral_condyle', by=[VTT, 'wp-biceps-femoris'])]},
    'short_head_of_biceps_femoris': {'insertion': [at('fibula.head', depth='extra'), at('tibia.lateral_condyle', by=[VTT, 'wp-biceps-femoris'], depth='extra')]},
    # ---- the leg
    'tibialis_anterior': {'origin': ['tibia.lateral_surface', at('tibia.lateral_condyle', by=[VTT, 'openstax-ap2e-lower-limb-muscles']), 'lig.interosseous_membrane_leg']},
    'extensor_digitorum_longus': {'origin': ['tibia.lateral_condyle', 'fibula.medial_surface', at('lig.interosseous_membrane_leg', by=[VTT, 'openstax-ap2e-lower-limb-muscles', 'wp-extensor-digitorum-longus'])]},
    'fibularis_tertius': {'origin': ['fibula.medial_surface', at('lig.interosseous_membrane_leg', by=[VTT, 'wp-fibularis-tertius'])]},
    'extensor_hallucis_longus': {'origin': ['fibula.medial_surface', 'lig.interosseous_membrane_leg']},
    'tibialis_posterior': {
        'origin': ['tibia.posterior_surface', 'fibula.posterior_surface', 'lig.interosseous_membrane_leg'],
        'insertion': ['calcaneus.sustentaculum_tali', 'navicular.tuberosity', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform',
                      *[at(f'metatarsal_{n}.base', by=[VTT, 'wp-tibialis-posterior']) for n in (2, 3, 4)]],
    },
    'flexor_digitorum_longus': {'origin': ['tibia.posterior_surface']},
    'flexor_hallucis_longus': {'origin': ['fibula.posterior_surface', 'lig.interosseous_membrane_leg']},
    'gastrocnemius': {'origin': [at('femur.medial_condyle', detail=MEDIAL), at('femur.lateral_condyle', detail=LATERAL)]},
    'calcaneal_tendon': {'origin': ['muscle.gastrocnemius', 'muscle.soleus'], 'insertion': ['calcaneus.tuberosity']},
    'plantaris': {'origin': ['femur.lateral_supracondylar_line']},
    'popliteus': {'origin': ['femur.lateral_condyle', 'lig.lateral_meniscus'], 'insertion': ['tibia.posterior_surface']},
    # ---- the foot
    'extensor_digitorum_brevis': {'origin': ['calcaneus', 'muscle.inferior_extensor_retinaculum'], 'insertion': ['muscle.extensor_digitorum_longus']},
    'extensor_hallucis_brevis': {'insertion': ['proximal_phalanx_1.base']},
    'abductor_hallucis': {
        'origin': ['calcaneus.medial_process', 'muscle.flexor_retinaculum_foot', 'muscle.plantar_aponeurosis'],
        'insertion': ['proximal_phalanx_1.base'],
    },
    'flexor_digitorum_brevis': {
        'origin': ['calcaneus.medial_process', 'muscle.plantar_aponeurosis'],
        'insertion': ['middle_phalanx_2', 'middle_phalanx_3', 'middle_phalanx_4', 'middle_phalanx_5'],
    },
    'abductor_digiti_minimi': {
        'origin': ['calcaneus.medial_process', 'calcaneus.lateral_process', 'muscle.plantar_aponeurosis'],
        'insertion': ['proximal_phalanx_5.base'],
    },
    'quadratus_plantae': {'insertion': ['muscle.flexor_digitorum_longus']},
    'lumbricals': {
        'origin': ['muscle.flexor_digitorum_longus'],
        'insertion': [*[at(f'proximal_phalanx_{n}', by=[VTT, 'wp-lumbricals-foot']) for n in (2, 3, 4, 5)],
                      at('muscle.extensor_digitorum_longus', by=[VTT, 'wp-lumbricals-foot'], detail=('các gân ngón chân', 'tendons of the toes'))],
    },
    'flexor_hallucis_brevis': {   # (VTT p. 131: the three cuneiforms and the ligament, no cuboid)
        'origin': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform', 'lig.plantar_calcaneocuboid'],
        'insertion': ['proximal_phalanx_1', at('sesamoids_foot', by=[VTT, 'wp-flexor-hallucis-brevis'])],
    },
    'adductor_hallucis': {
        # (VTT p. 131 and Y Hà Nội: the oblique head from the cuboid, the lateral cuneiform and metatarsals 2 and 3)
        'origin': [*[at(end, detail=OBLIQUE) for end in ('cuboid', 'lateral_cuneiform', 'metatarsal_2.base', 'metatarsal_3.base')], at('lig.mtp_plantar', detail=TRANSVERSE)],
        'insertion': ['proximal_phalanx_1.base'],
    },
    'flexor_digiti_minimi_brevis': {   # (VTT p. 132 names the cuboid too, the English books the metatarsal alone)
        'origin': [at('cuboid.tuberosity', **VI), 'metatarsal_5.base'], 'insertion': ['proximal_phalanx_5.base'],
    },
    'dorsal_interossei': {
        'origin': ['metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
        'insertion': ['proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4'],
    },
    'plantar_interossei': {
        'origin': ['metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
        'insertion': ['proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5'],
    },
}

# ---- the nerves: [ (the nerve, or a run() / at() of it, the muscles) ]. The leg's and the arm's are in their nerves'
# packs, but for the one muscle there whose nerve is no part of them.
POSTERIOR, ANTERIOR = 'nerve.posterior_rami', 'nerve.anterior_rami'
CHEST = run('intercostal_nerve', 7, 11)
C1 = ('sợi C1', 'C1 fibres')


def rami(vi, en=None, **more):
    return at(ANTERIOR, detail=(vi, en or vi), **more)


NERVES = [
    ('nerve.accessory', 'trapezius sternocleidomastoid'),
    ('nerve.thoracodorsal', 'latissimus_dorsi'),
    ('nerve.dorsal_scapular', 'rhomboid_major rhomboid_minor levator_scapulae'),
    ('nerve.intercostal', 'serratus_posterior_superior subcostales transversus_thoracis'),   # (not each of them: the levels differ by source)
    (at('nerve.intercostal', each=True), 'external_intercostals internal_intercostals innermost_intercostals'),
    (run('intercostal_nerve', 9, 11, by=['kh-serratus-posterior', 'wp-serratus-posterior-inferior']), 'serratus_posterior_inferior'),
    (at('nerve.subcostal', by=['kh-serratus-posterior', 'wp-serratus-posterior-inferior']), 'serratus_posterior_inferior'),
    (at(POSTERIOR, detail=('C3, C4', 'C3, C4')), 'splenius_capitis'),
    (at(POSTERIOR, detail=('các thần kinh gai sống cổ dưới', 'lower cervical nerves')), 'splenius_cervicis'),
    (POSTERIOR, 'iliocostalis longissimus spinalis semispinalis multifidus rotatores interspinales intertransversarii levatores_costarum'),
    (ANTERIOR, 'intertransversarii'),
    (CHEST, 'rectus_abdominis external_oblique'),
    (run('intercostal_nerve', 7, 11, by=['duke-abdominal-wall', 'tma-abdominal-wall', 'wp-internal-oblique']), 'internal_oblique'),
    (run('intercostal_nerve', 7, 11, by=['duke-abdominal-wall', 'tma-abdominal-wall']), 'transversus_abdominis'),
    ('nerve.subcostal', 'rectus_abdominis pyramidalis external_oblique internal_oblique transversus_abdominis quadratus_lumborum'),
    ('nerve.iliohypogastric', 'internal_oblique transversus_abdominis'),
    ('nerve.ilioinguinal', 'internal_oblique transversus_abdominis'),
    (at('nerve.genitofemoral', detail=('nhánh sinh dục', 'genital branch')), 'cremaster'),
    (rami('L1–L4', by=['kh-quadratus-lumborum', 'wp-quadratus-lumborum']), 'quadratus_lumborum'),
    (rami('L1–L3'), 'psoas_major'),
    (rami('L1'), 'psoas_minor'),
    ('nerve.femoral', 'articularis_genus'),   # (the leg's nerve pack was made before the muscle, and so was the arm's)
    (at('nerve.ulnar', detail=('nhánh nông', 'superficial branch')), 'palmaris_brevis'),
    ('nerve.phrenic', 'diaphragm'),
    ('nerve.to_levator_ani', 'levator_ani'),
    ('nerve.pudendal', 'levator_ani superficial_transverse_perineal bulbospongiosus ischiocavernosus deep_transverse_perineal external_urethral_sphincter'),
    (at('nerve.pudendal', detail=('các thần kinh hậu môn dưới', 'inferior anal nerves')), 'external_anal_sphincter'),
    (rami('S4, S5'), 'coccygeus'),
    # the neck
    ('nerve.ansa_cervicalis', 'sternohyoid omohyoid sternothyroid'),
    (rami('C2–C6'), 'longus_colli'),
    (rami('C1–C3'), 'longus_capitis'),
    (rami('C1, C2'), 'rectus_capitis_anterior rectus_capitis_lateralis'),
    (rami('C5, C6'), 'scalenus_anterior'),
    (rami('C3–C8'), 'scalenus_medius'),
    (rami('C6–C8'), 'scalenus_posterior'),
    ('nerve.suboccipital', 'rectus_capitis_posterior_major rectus_capitis_posterior_minor obliquus_capitis_superior obliquus_capitis_inferior'),
    (at('nerve.vagus', detail=('đám rối hầu', 'pharyngeal plexus')), 'superior_pharyngeal_constrictor middle_pharyngeal_constrictor inferior_pharyngeal_constrictor palatopharyngeus'),
    ('nerve.glossopharyngeal', 'stylopharyngeus'),
    (at('nerve.vagus', detail=('nhánh ngoài thần kinh thanh quản trên', 'external branch of the superior laryngeal nerve')), 'cricothyroid'),
    (at('nerve.vagus', detail=('thần kinh thanh quản quặt ngược', 'recurrent laryngeal nerve')),
     'posterior_crico_arytenoid lateral_crico_arytenoid thyro_arytenoid oblique_arytenoid transverse_arytenoid'),
    # the head
    ('nerve.oculomotor', 'levator_palpebrae_superioris superior_rectus inferior_rectus medial_rectus inferior_oblique'),
    ('nerve.trochlear', 'superior_oblique'),
    ('nerve.abducens', 'lateral_rectus'),
    ('nerve.facial', 'frontalis occipitalis temporoparietalis procerus nasalis depressor_septi_nasi levator_labii_superioris_alaeque_nasi levator_labii_superioris '
                     'zygomaticus_minor zygomaticus_major levator_anguli_oris risorius depressor_anguli_oris depressor_labii_inferioris mentalis orbicularis_oris stylohyoid'),
    (at('nerve.facial', detail=('nhánh thái dương và gò má', 'temporal and zygomatic branches')), 'orbicularis_oculi'),
    (at('nerve.facial', detail=('nhánh thái dương', 'temporal branch')), 'corrugator_supercilii'),
    (at('nerve.facial', detail=('nhánh má', 'buccal branch')), 'buccinator'),
    (at('nerve.facial', detail=('nhánh cổ', 'cervical branch')), 'platysma'),
    (at('nerve.facial', detail=('bụng sau', 'posterior belly')), 'digastric'),
    # (their own branches are in the skull's pack; the mandibular nerve is the one the app has in 3D)
    (at('nerve.mandibular', detail=('các nhánh thái dương sâu', 'deep temporal branches')), 'temporalis'),
    (at('nerve.mandibular', detail=('thần kinh cơ cắn', 'masseteric nerve')), 'masseter'),
    ('nerve.mandibular', 'lateral_pterygoid medial_pterygoid'),
    (at('nerve.mandibular', detail=('thần kinh cơ hàm móng', 'nerve to mylohyoid')), 'mylohyoid'),
    (at('nerve.mandibular', detail=('bụng trước: thần kinh cơ hàm móng', 'anterior belly: nerve to mylohyoid')), 'digastric'),
    ('nerve.deep_temporal', 'temporalis'),
    ('nerve.masseteric', 'masseter'),
    ('nerve.to_lateral_pterygoid', 'lateral_pterygoid'),
    ('nerve.to_medial_pterygoid', 'medial_pterygoid'),
    ('nerve.to_mylohyoid', 'mylohyoid digastric'),
    ('nerve.hypoglossal', 'genioglossus hyoglossus'),
    (at('nerve.hypoglossal', detail=C1), 'geniohyoid thyrohyoid'),
]

# Nerves that the app has nowhere yet: the pack that names them (names.py copies the name into the others), VI, EN
NAMES = {
    'nerve.phrenic': ('thorax_muscles', 'thần kinh hoành', 'phrenic nerve'),
    'nerve.to_levator_ani': ('pelvic_muscles', 'thần kinh cơ nâng hậu môn', 'nerve to levator ani'),
    'nerve.ansa_cervicalis': ('neck_muscles', 'quai cổ', 'ansa cervicalis'),
    'nerve.posterior_rami': ('back_muscles', 'nhánh sau các thần kinh gai sống', 'posterior rami of the spinal nerves'),
    'nerve.anterior_rami': ('neck_muscles', 'nhánh trước các thần kinh gai sống', 'anterior rami of the spinal nerves'),
}

# What a bone's pack says of a whole that the app shows as several muscles, and is true of each of them: its row says so
# ("each"), and stands on the cards of the heads
OF_THE_WHOLE = [
    ('muscle.quadriceps_femoris', 'insertion', 'patella.base'),
    ('muscle.iliopsoas', 'insertion', 'femur.lesser_trochanter'),
]

# A checked fact whose place is nothing the app has: no row, and why
NO_ROW = {
    'origin': {
        'the perineal body and the raphe of the bulb of the penis': 'bulbospongiosus',
        'a fascia': 'platysma risorius temporoparietalis',
    },
    'insertion': {
        'the skin or the lips': 'platysma frontalis procerus depressor_septi_nasi orbicularis_oculi corrugator_supercilii levator_labii_superioris_alaeque_nasi levator_labii_superioris '
                                'zygomaticus_minor zygomaticus_major levator_anguli_oris risorius depressor_anguli_oris depressor_labii_inferioris mentalis orbicularis_oris palmaris_brevis',
        'the cartilage of the nose': 'nasalis',
        'the upper eyelid': 'levator_palpebrae_superioris',
        'the eyeball': 'superior_rectus inferior_rectus medial_rectus lateral_rectus superior_oblique inferior_oblique',
        'the tongue': 'hyoglossus',
        'the raphe of the pharynx': 'middle_pharyngeal_constrictor inferior_pharyngeal_constrictor',
        'the cartilage of the same name on the other side': 'oblique_arytenoid transverse_arytenoid',
        'its own central tendon': 'diaphragm',
        'the spermatic cord': 'cremaster',
        'the perineal body': 'superficial_transverse_perineal deep_transverse_perineal external_anal_sphincter',
        'the penis': 'bulbospongiosus ischiocavernosus',
        'it goes round the urethra': 'external_urethral_sphincter',
    },
}
