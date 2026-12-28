"""The bones each muscle ends on, for "Which bone does this muscle arise from / insert on?" (build.py).

Read by hand on 2026-12-22, every muscle card against its own checked line ("Origin: ...", "Insertion: ...") and the
muscle pages of the VTT book (28-40, 57-69, 83-95, 111-133, 141, 334-338). The relation rows alone cannot say it: a row
names one bone for "the third to fifth ribs" or "the spinous processes of T2 to T5" (the one its landmarks are on).

  ENDS          muscle: 'bones of the origin | bones of the insertion', every bone the card's line names; nothing where
                it names none (skin, a fascia, another muscle's tendon). An end with ONE bone is asked. An end with
                several is not, but its bones serve as wrong answers for the muscle's other end.
  NOT_ASKED     ends with one bone on the card that are still not asked, with the reason.
  ALSO_NAMED    bones that the VTT book or another textbook names for an end besides the card's one: such a bone is
                never offered as a wrong answer there.
  WITHOUT       muscles with no end to ask, by reason. A muscle that stands in none of these lists is reported by
                build.py: read its card, then put it here.
  ENDS_EN, ALSO_NAMED_EN
                the English page follows the English books, the Vietnamese page the VTT book (person, 2026-12-28). A muscle
                whose English card names other bones has its whole line here again, and what an English book names besides.
                Where the two answers differ, build.py makes a question for each language (the English one's id ends in ".en");
                an end with several bones in one language is asked in the other alone.

C1-C7, T1-T12, L1-L5 are vertebrae, R1-R12 ribs; "R5-R12" is a range, also for numbered ids (metatarsal_2-4)."""

ENDS = {
    # back
    'latissimus_dorsi': 'hip_bone R10-R12 T10-T12 | humerus',
    'rhomboid_major': 'T2-T5 | scapula',
    'rhomboid_minor': 'C7 T1 | scapula',
    'levator_scapulae': 'C1-C4 | scapula',
    # abdominal wall
    'pyramidalis': 'hip_bone |',
    'rectus_abdominis': 'xiphoid_process | hip_bone',                                        # (and the costal cartilages 5 to 7)
    'external_oblique': 'R5-R12 | hip_bone',
    'internal_oblique': 'hip_bone | R10-R12 hip_bone',
    'transversus_abdominis': 'R7-R12 hip_bone | hip_bone',
    'quadratus_lumborum': 'hip_bone | R12 L1-L4',
    # pelvic floor and perineum
    'levator_ani': 'hip_bone | coccyx',
    'coccygeus': 'hip_bone | sacrum coccyx',
    'external_anal_sphincter': 'coccyx |',
    'ischiocavernosus': 'hip_bone |',
    'superficial_transverse_perineal': 'hip_bone |',
    'deep_transverse_perineal': 'hip_bone |',
    'external_urethral_sphincter': 'hip_bone |',
    # neck
    'sternohyoid': 'manubrium clavicle | hyoid_bone',
    'omohyoid': 'scapula | hyoid_bone',
    'thyrohyoid': '| hyoid_bone',
    'longus_capitis': 'C3-C6 | occipital_bone',
    'rectus_capitis_anterior': 'C1 | occipital_bone',
    'rectus_capitis_lateralis': 'C1 | occipital_bone',
    'scalenus_anterior': 'C3-C6 | rib_1',
    'scalenus_medius': 'C2-C7 | rib_1',
    'scalenus_posterior': 'C4-C6 | rib_2',
    'rectus_capitis_posterior_major': 'C2 | occipital_bone',
    'rectus_capitis_posterior_minor': 'C1 | occipital_bone',
    'obliquus_capitis_superior': 'C1 | occipital_bone',
    'obliquus_capitis_inferior': 'C2 | C1',
    'superior_pharyngeal_constrictor': 'sphenoid_bone mandible | occipital_bone',
    'middle_pharyngeal_constrictor': 'hyoid_bone |',
    'stylopharyngeus': 'temporal_bone |',
    # eye and face
    'levator_palpebrae_superioris': 'sphenoid_bone |',
    'superior_oblique': 'sphenoid_bone |',
    'inferior_oblique': 'maxilla |',
    'corrugator_supercilii': 'frontal_bone |',
    'procerus': 'nasal_bone |',
    'nasalis': 'maxilla |',
    'depressor_septi_nasi': 'maxilla |',
    'levator_labii_superioris_alaeque_nasi': 'maxilla |',
    'levator_labii_superioris': 'zygomatic_bone |',
    'zygomaticus_minor': 'zygomatic_bone |',
    'zygomaticus_major': 'zygomatic_bone |',
    'levator_anguli_oris': 'maxilla |',
    'depressor_anguli_oris': 'mandible |',
    'depressor_labii_inferioris': 'mandible |',
    'mentalis': 'mandible |',
    # chewing, floor of the mouth, tongue
    'temporalis': 'temporal_bone parietal_bone frontal_bone sphenoid_bone | mandible',      # the bones of the temporal fossa
    'masseter': 'zygomatic_bone maxilla temporal_bone | mandible',                          # the zygomatic arch, the maxilla
    'lateral_pterygoid': 'sphenoid_bone | mandible',
    'medial_pterygoid': 'sphenoid_bone maxilla palatine_bone | mandible',
    'genioglossus': 'mandible | hyoid_bone',
    'hyoglossus': 'hyoid_bone |',
    'stylohyoid': 'temporal_bone | hyoid_bone',
    'mylohyoid': 'mandible | hyoid_bone',
    'geniohyoid': 'mandible | hyoid_bone',
    # shoulder and arm
    'pectoralis_major': 'clavicle sternum_body R5-R6 | humerus',
    'pectoralis_minor': 'R3-R5 | scapula',
    'subclavius': 'rib_1 | clavicle',
    'serratus_anterior': 'R1-R8 | scapula',
    'deltoid': 'clavicle scapula | humerus',
    'supraspinatus': 'scapula | humerus',
    'infraspinatus': 'scapula | humerus',
    'teres_minor': 'scapula | humerus',
    'teres_major': 'scapula | humerus',
    'subscapularis': 'scapula | humerus',
    'biceps_brachii': 'scapula | radius',
    'coracobrachialis': 'scapula | humerus',
    'brachialis': 'humerus | ulna',
    'triceps_brachii': 'scapula humerus | ulna',
    'anconeus': 'humerus | ulna',
    # forearm
    'pronator_teres': 'humerus ulna | radius',
    'flexor_carpi_radialis': 'humerus | metacarpal_2',
    'palmaris_longus': 'humerus |',
    'flexor_digitorum_profundus': 'ulna | distal_phalanx_hand_2-5',
    'flexor_pollicis_longus': 'radius | distal_phalanx_hand_1',
    'pronator_quadratus': 'ulna | radius',
    'brachioradialis': 'humerus | radius',
    'extensor_carpi_radialis_longus': 'humerus | metacarpal_2',
    'extensor_carpi_radialis_brevis': 'humerus | metacarpal_3',
    'supinator': 'humerus ulna | radius',
    'extensor_digitorum': 'humerus |',
    'extensor_digiti_minimi': 'humerus | proximal_phalanx_hand_5',
    'extensor_carpi_ulnaris': 'humerus ulna | metacarpal_5',
    'abductor_pollicis_longus': 'radius ulna | metacarpal_1',
    'extensor_pollicis_brevis': 'radius | proximal_phalanx_hand_1',
    'extensor_pollicis_longus': 'ulna | distal_phalanx_hand_1',
    'extensor_indicis': 'ulna |',
    # hand
    'abductor_pollicis_brevis': 'scaphoid trapezium | proximal_phalanx_hand_1',
    'flexor_pollicis_brevis': 'trapezium trapezoid capitate | proximal_phalanx_hand_1',
    'opponens_pollicis': 'trapezium | metacarpal_1',
    'adductor_pollicis': 'capitate metacarpal_2-3 | proximal_phalanx_hand_1',
    'abductor_digiti_minimi_hand': 'pisiform | proximal_phalanx_hand_5',
    'flexor_digiti_minimi_brevis_hand': 'hamate | proximal_phalanx_hand_5',
    'opponens_digiti_minimi': 'hamate | metacarpal_5',
    # hip and thigh
    'gluteus_maximus': 'hip_bone sacrum coccyx | femur',
    'gluteus_medius': 'hip_bone | femur',
    'gluteus_minimus': 'hip_bone | femur',
    'tensor_fasciae_latae': 'hip_bone |',
    'piriformis': 'sacrum | femur',
    'superior_gemellus': 'hip_bone | femur',
    'inferior_gemellus': 'hip_bone | femur',
    'obturator_internus': 'hip_bone | femur',
    'obturator_externus': 'hip_bone | femur',
    'quadratus_femoris': 'hip_bone | femur',
    'iliacus': 'hip_bone sacrum | femur',                                                    # (the sacrum: a relation row)
    'psoas_major': 'T12 L1-L5 | femur',
    'psoas_minor': 'T12 L1 | hip_bone',
    'sartorius': 'hip_bone | tibia',
    'rectus_femoris': 'hip_bone | patella',
    'vastus_lateralis': 'femur | patella',
    'vastus_medialis': 'femur | patella',
    'vastus_intermedius': 'femur | patella',
    'articularis_genus': 'femur |',                                                           # (its other end: the capsule of the knee joint)
    'pectineus': 'hip_bone | femur',
    'adductor_longus': 'hip_bone | femur',
    'adductor_brevis': 'hip_bone | femur',
    'adductor_magnus': 'hip_bone | femur',
    'gracilis': 'hip_bone | tibia',
    'biceps_femoris': 'hip_bone | fibula',                                                   # (the card is its long head)
    'short_head_of_biceps_femoris': 'femur | fibula',
    'semitendinosus': 'hip_bone | tibia',
    'semimembranosus': 'hip_bone | tibia',
    # leg
    'tibialis_anterior': 'tibia | medial_cuneiform metatarsal_1',
    'extensor_hallucis_longus': 'fibula | distal_phalanx_1',
    'fibularis_tertius': 'fibula | metatarsal_5',
    'fibularis_longus': 'fibula | medial_cuneiform metatarsal_1',
    'fibularis_brevis': 'fibula | metatarsal_5',
    'gastrocnemius': 'femur | calcaneus',
    'soleus': 'tibia fibula | calcaneus',
    'plantaris': 'femur | calcaneus',
    'popliteus': 'femur | tibia',
    'flexor_digitorum_longus': 'tibia | distal_phalanx_2-5',
    'flexor_hallucis_longus': 'fibula | distal_phalanx_1',
    # foot
    'extensor_digitorum_brevis': 'calcaneus |',
    'extensor_hallucis_brevis': 'calcaneus | proximal_phalanx_1',
    'abductor_hallucis': 'calcaneus | proximal_phalanx_1',
    'flexor_digitorum_brevis': 'calcaneus | middle_phalanx_2-5',
    'abductor_digiti_minimi': 'calcaneus | proximal_phalanx_5',
    'quadratus_plantae': 'calcaneus |',
    'flexor_hallucis_brevis': 'medial_cuneiform intermediate_cuneiform lateral_cuneiform | proximal_phalanx_1',
    'adductor_hallucis': 'cuboid lateral_cuneiform metatarsal_2-3 | proximal_phalanx_1',
    'flexor_digiti_minimi_brevis': 'cuboid metatarsal_5 | proximal_phalanx_5',
}

NOT_ASKED = {
    ('obliquus_capitis_inferior', 'origin'): 'the VTT book prints the atlas for it (p. 36), every other source the axis',
}

ALSO_NAMED = {
    ('rectus_abdominis', 'origin'): 'R5-R7 sternum_body manubrium',  # by the costal cartilages 5 to 7 (VTT p. 63)
    ('internal_oblique', 'origin'): 'L1-L5 sacrum',                  # by the thoracolumbar fascia
    ('external_oblique', 'insertion'): 'xiphoid_process sternum_body manubrium',             # by the linea alba (VTT p. 61)
    ('transversus_abdominis', 'insertion'): 'xiphoid_process sternum_body manubrium',
    ('quadratus_lumborum', 'origin'): 'L1-L5',                       # the lower transverse processes
    ('levator_ani', 'insertion'): 'sacrum',
    ('omohyoid', 'origin'): 'clavicle rib_1',                        # by the sling of the intermediate tendon
    ('omohyoid', 'insertion'): 'clavicle rib_1',
    ('scalenus_medius', 'insertion'): 'rib_2',
    ('scalenus_posterior', 'insertion'): 'rib_3',
    ('middle_pharyngeal_constrictor', 'origin'): 'temporal_bone',    # by the stylohyoid ligament
    ('levator_palpebrae_superioris', 'origin'): 'frontal_bone',      # "the roof of the orbit"
    ('superior_oblique', 'origin'): 'frontal_bone',                  # the trochlea
    ('inferior_oblique', 'origin'): 'lacrimal_bone',
    ('levator_labii_superioris', 'origin'): 'maxilla frontal_bone',  # the rim of the orbit; the other textbooks name the maxilla too
    ('zygomaticus_major', 'origin'): 'temporal_bone',                # "the zygomatic arch" (VTT p. 32)
    ('pectoralis_major', 'origin'): 'manubrium',                     # "the front of the sternum": the manubrium as well as the body
    ('biceps_brachii', 'origin'): 'humerus',                         # a third head, now and then
    ('flexor_pollicis_longus', 'origin'): 'ulna humerus',            # a slip from the coronoid process or the epicondyle
    ('flexor_carpi_radialis', 'insertion'): 'metacarpal_3',          # a slip (Gray); the VTT book names metacarpal 2 alone (p. 88)
    ('extensor_carpi_radialis_longus', 'insertion'): 'metacarpal_3',
    ('extensor_digitorum', 'insertion'): 'middle_phalanx_hand_2-5',  # through the extensor expansion
    ('extensor_digiti_minimi', 'insertion'): 'middle_phalanx_hand_5 distal_phalanx_hand_5',  # by the extensor expansion
    ('extensor_indicis', 'insertion'): 'middle_phalanx_hand_2',
    ('extensor_carpi_radialis_brevis', 'insertion'): 'metacarpal_2',
    ('abductor_pollicis_longus', 'insertion'): 'trapezium',
    ('opponens_pollicis', 'origin'): 'scaphoid',
    ('abductor_digiti_minimi_hand', 'origin'): 'hamate',
    ('gluteus_maximus', 'insertion'): 'tibia',                       # by the iliotibial tract
    ('piriformis', 'origin'): 'hip_bone',                            # the greater sciatic notch (VTT p. 113)
    ('rectus_femoris', 'insertion'): 'tibia',                        # by the patellar ligament (VTT p. 116)
    ('vastus_lateralis', 'insertion'): 'tibia',
    ('vastus_medialis', 'insertion'): 'tibia',
    ('vastus_intermedius', 'insertion'): 'tibia',
    ('biceps_femoris', 'origin'): 'sacrum',                          # by the sacrotuberous ligament
    ('biceps_femoris', 'insertion'): 'tibia',                        # its lateral condyle (VTT p. 121)
    ('short_head_of_biceps_femoris', 'insertion'): 'tibia',
    ('semimembranosus', 'insertion'): 'femur',                       # by the oblique popliteal ligament
    ('fibularis_tertius', 'insertion'): 'metatarsal_4',
    ('fibularis_longus', 'origin'): 'tibia',
    ('popliteus', 'origin'): 'fibula',
    ('flexor_digitorum_longus', 'origin'): 'fibula',
    ('abductor_hallucis', 'origin'): 'navicular',
    ('abductor_digiti_minimi', 'origin'): 'metatarsal_5',
    ('abductor_digiti_minimi', 'insertion'): 'metatarsal_5',
    ('flexor_hallucis_brevis', 'origin'): 'cuboid calcaneus',        # Gray; the plantar calcaneocuboid ligament (VTT p. 131)
    ('flexor_hallucis_brevis', 'insertion'): 'sesamoids_foot',
    ('adductor_hallucis', 'origin'): 'metatarsal_4-5 proximal_phalanx_3-5',   # Gray; the joints of toes 3 to 5 (its transverse head)
    ('adductor_hallucis', 'insertion'): 'sesamoids_foot',
}

WITHOUT = {
    'each end on several bones, or on "a vertebra", "a rib"': (
        'trapezius serratus_posterior_superior serratus_posterior_inferior splenius_capitis splenius_cervicis iliocostalis longissimus spinalis '
        'semispinalis multifidus rotatores interspinales intertransversarii levatores_costarum external_intercostals internal_intercostals '
        'innermost_intercostals subcostales transversus_thoracis diaphragm sternocleidomastoid longus_colli digastric occipitalis orbicularis_oculi '
        'orbicularis_oris buccinator flexor_carpi_ulnaris flexor_digitorum_superficialis palmar_interossei dorsal_interossei_hand '
        'extensor_digitorum_longus tibialis_posterior dorsal_interossei plantar_interossei'),
    'an end on a cartilage of the larynx, the eyeball, skin, a fascia or another tendon': (
        'cremaster bulbospongiosus sternothyroid inferior_pharyngeal_constrictor palatopharyngeus cricothyroid posterior_crico_arytenoid '
        'lateral_crico_arytenoid thyro_arytenoid oblique_arytenoid transverse_arytenoid superior_rectus inferior_rectus medial_rectus lateral_rectus '
        'frontalis temporoparietalis risorius platysma palmaris_brevis lumbricals_hand lumbricals'),
    'not a muscle': (
        'inguinal_ligament linea_alba rectus_sheath common_tendinous_ring epicranial_aponeurosis iliotibial_tract calcaneal_tendon '
        'bicipital_aponeurosis palmar_aponeurosis flexor_retinaculum_hand extensor_retinaculum_hand superior_extensor_retinaculum '
        'inferior_extensor_retinaculum superior_fibular_retinaculum inferior_fibular_retinaculum flexor_retinaculum_foot plantar_aponeurosis '
        'quadriceps_tendon'),
}

ENDS_EN = {
    'rectus_abdominis': 'hip_bone | xiphoid_process',                                         # (and the costal cartilages 5 to 7)
    'flexor_carpi_radialis': 'humerus | metacarpal_2-3',
    'flexor_digiti_minimi_brevis': 'metatarsal_5 | proximal_phalanx_5',
}

ALSO_NAMED_EN = {
    ('rectus_abdominis', 'origin'): '',
    ('rectus_abdominis', 'insertion'): 'R5-R7 sternum_body manubrium',   # by the costal cartilages 5 to 7
    ('flexor_carpi_radialis', 'insertion'): '',
    ('flexor_digiti_minimi_brevis', 'origin'): 'cuboid',                 # the sheath of fibularis longus on it (Gray)
}
