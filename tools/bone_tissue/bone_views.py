# The cut views of single bones (bone_cut.py): their names, groups and notes. build_content.py makes their cards of them.
#   layers: the app's layers whose cards, facts and colours the parts and groups of the view take over (the bone's own layer first);
#   groups: (card, name or None: that of the layer's card, its parts); own: what the notes of its parts and groups say first;
#   pictures: what every note goes on with; near: the pieces on which a picked part is framed, if not on all of them;
#   without: lines of those layers' cards that are left out here, as the card already says so;
#   said: {a card that only this view has: (a card of those layers, the facts that it takes over from it), or a list of these};
#   pick: where the view opens from several parts, the one that it was opened from is picked in it.
APPROX = {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'}
STRUTS = {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'}
MEMBRANE = {'vi': 'Màng xương chỉ được vẽ ở hình phóng to; độ dày của màng xương chỉ là gần đúng.', 'en': 'The periosteum is drawn only where the view is enlarged; its thickness is approximate.'}
CARTILAGE = {'vi': 'Trong hình, độ dày của sụn chỉ là gần đúng.', 'en': 'In this view, the thickness of the cartilage is approximate.'}
HUMERUS = {'vi': 'Xương cánh tay và bao khớp không có trong hình.', 'en': 'The humerus and the joint capsule are not shown.'}
FEMUR = {'vi': 'Xương đùi, dây chằng chỏm đùi, bao khớp và lớp mỡ ở đáy ổ cối không có trong hình.', 'en': 'The femur, the ligament of the head of the femur, the joint capsule and the fat in the floor of the acetabulum are not shown.'}
SOCKET = {'vi': 'Trong hình chỉ có lớp sụn của ổ cối, độ dày chỉ là gần đúng.', 'en': 'Only the cartilage of the acetabulum is shown; its thickness is approximate.'}


CAVITY = {'vi': 'Trong hình, ổ khớp được vẽ rộng hơn thực tế để dễ nhìn.', 'en': 'In this view the cavity is drawn wider than in life so that it can be seen.'}
CAPSULE = {'vi': 'Trong hình, độ dày và chỗ bám của bao khớp chỉ là gần đúng.', 'en': 'In this view, the thickness of the capsule and its lines of attachment are approximate.'}
LIGAMENT = {'vi': 'Trong hình, độ dày của dây chằng chỉ là gần đúng.', 'en': 'In this view, the thickness of the ligament is approximate.'}


def said(*texts):
    """Several notes as one."""
    return {q: ' '.join(t[q] for t in texts) for q in ('vi', 'en')}


VIEWS = {
    'cut_scapula': {
        'label': {'vi': 'Bên trong xương vai', 'en': 'Inside the scapula'},
        'cut_of': ['scapula_r', 'scapula_l'], 'home': 'upper_limb', 'group': 'limbs',
        'layers': ('upper_limb', 'upper_limb_ligaments', 'upper_limb_joint_cartilages'),
        'groups': [
            ('bc_scapula_model', ('Xương vai', 'Scapula'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum']),
            ('lgg.glenohumeral', None, ['cart.glenoid_cavity', 'lig.glenoid_labrum']),
        ],
        'own': {'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_periosteum': MEMBRANE, 'cart.glenoid_cavity': said(CARTILAGE, HUMERUS), 'lig.glenoid_labrum': HUMERUS, 'lgg.glenohumeral': HUMERUS},
        'pictures': {
            'vi': 'Bên trái: xương vai bên phải được cắt dọc qua gai vai, nửa ngoài nhìn từ phía trong, mặt trước ở bên trái. '
                  'Phía trên bên phải: cắt ngang ngay dưới gai vai, nửa dưới nhìn từ trên xuống, mặt trước ở phía trên. '
                  'Phía dưới bên phải: ổ chảo và cổ xương vai của chính mặt cắt này, được vẽ lớn gấp khoảng {times} lần kích thước thật.',
            'en': 'Left: the right scapula cut longitudinally through its spine, the lateral half seen from the medial side, with its anterior surface on the left. '
                  'Top right: a transverse cut just below the spine of the scapula, the lower half seen from above, with its anterior surface at the top. '
                  'Bottom right: the glenoid cavity and the neck of the scapula in this same cut, drawn at about {times} times life size.'},
        'near': {'bc_periosteum': ['joint'], 'cart.glenoid_cavity': ['joint'], 'lig.glenoid_labrum': ['joint']},
        'about': 'the right shoulder blade, cut lengthwise through its spine and across below it, and from this second cut the glenoid cavity with its cartilage and labrum, drawn {times} times larger than in life.',
    },
    'cut_hip_bone': {
        'label': {'vi': 'Bên trong xương chậu', 'en': 'Inside the hip bone'},
        'cut_of': ['hip_bone_r', 'hip_bone_l'], 'home': 'pelvis', 'group': 'trunk',
        'layers': ('pelvis', 'lower_limb_ligaments', 'lower_limb_joint_cartilages'),
        'groups': [
            ('bc_hip_bone_model', ('Xương chậu', 'Hip bone'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum']),
            ('l_hip_joint', None, ['cart.acetabulum', 'lig.acetabular_labrum', 'lig.transverse_acetabular']),
        ],
        'own': {'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_periosteum': MEMBRANE, 'cart.acetabulum': said(SOCKET, FEMUR), 'lig.acetabular_labrum': FEMUR, 'lig.transverse_acetabular': FEMUR, 'l_hip_joint': FEMUR},
        'pictures': {
            'vi': 'Bên trái: xương chậu bên phải được cắt dọc theo mặt phẳng đứng ngang qua ổ cối, nửa sau nhìn từ phía trước, phía ngoài ở bên trái. '
                  'Phía trên bên phải: cắt ngang qua ổ cối, nửa dưới nhìn từ trên xuống, mặt trước ở phía trên, phía ngoài ở bên phải. '
                  'Phía dưới bên phải: bờ ngoài của trần ổ cối trong mặt cắt thứ nhất, được vẽ lớn gấp khoảng {times} lần kích thước thật.',
            'en': 'Left: the right hip bone cut in the frontal plane through the acetabulum, the posterior half seen from the front, with its lateral side on the left. '
                  'Top right: a transverse cut through the acetabulum, the lower half seen from above, with its anterior side at the top and its lateral side on the right. '
                  'Bottom right: the lateral margin of the roof of the acetabulum in the first cut, drawn at about {times} times life size.'},
        'near': {'bc_periosteum': ['joint'], 'cart.acetabulum': ['joint'], 'lig.acetabular_labrum': ['joint'], 'lig.transverse_acetabular': ['half', 'across']},
        'without': {'lig.acetabular_labrum': 'f.hip_bone.acetabular_margin.labrum', 'lig.transverse_acetabular': 'f.hip_bone.acetabular_notch.transverse'},
        'about': 'the right hip bone, cut in the frontal plane and across, both through the acetabulum, and from the first cut the outer edge of the roof of the acetabulum with its cartilage and labrum, drawn {times} times larger than in life.',
    },
}


# ------------------------------------------------------------------ the wrist
ARM, HAND = ('radius', 'ulna'), tuple('metacarpal_%d' % i for i in range(1, 6))
WRIST = 'scaphoid', 'lunate', 'triquetrum', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate'
TIES = 'lig.distal_radioulnar_disc', 'lig.radial_collateral_wrist', 'lig.ulnar_collateral_wrist', 'lig.interosseous_intercarpal', 'lig.interosseous_metacarpal'
CAVITIES = {            # the joints' cavities: the app's card of that joint, and what it says that belongs here
    'bc_radiocarpal_cavity': ('joint.radiocarpal', ('f.carpals.radiocarpal', 'f.radius.carpal_articular_surface.identity')),
    'bc_distal_radioulnar_cavity': ('radius.ulnar_notch', ('f.radius.ulnar_notch.druj',)),
    'bc_midcarpal_cavity': ('joint.midcarpal', ('f.joint.midcarpal.identity', 'f.joint.midcarpal.pairs')),
    'bc_pisiform_cavity': ('joint.pisiform', ('f.triquetrum.pisiform_facet',)),
    'bc_carpometacarpal_cavity': ('carpals', ('f.carpals.cmc',)),
    'bc_thumb_carpometacarpal_cavity': ('joint.carpometacarpal', ('f.metacarpal_1.base.carpals',))}
VIEWS['cut_wrist'] = {
    'label': {'vi': 'Bên trong cổ tay', 'en': 'Inside the wrist'},
    'cut_of': [f'{k}_{side}' for k in (*WRIST, *TIES) for side in 'rl'], 'pick': True, 'home': 'upper_limb', 'group': 'limbs',
    'layers': ('upper_limb', 'upper_limb_ligaments'),
    'groups': [
        ('carpals', None, [*WRIST, 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow']),
        ('bc_forearm_bones', ('Xương cẳng tay', 'Bones of the forearm'), list(ARM)),
        ('metacarpals', None, list(HAND)),
        ('lgg.radiocarpal', None, ['bc_radiocarpal_cavity', 'lig.radial_collateral_wrist', 'lig.ulnar_collateral_wrist']),
        ('lgg.distal_radioulnar', None, ['bc_distal_radioulnar_cavity', 'lig.distal_radioulnar_disc']),
        ('lg_intercarpal', None, ['bc_midcarpal_cavity', 'bc_pisiform_cavity', 'lig.interosseous_intercarpal']),
        ('lgg.carpometacarpal', None, ['bc_carpometacarpal_cavity', 'bc_thumb_carpometacarpal_cavity']),
        ('lg_intermetacarpal', None, ['lig.interosseous_metacarpal']),
        ('bc_synovial_joints', ('Khớp hoạt dịch', 'Synovial joints'), ['bc_articular_cartilage', 'bc_joint_capsules']),
    ],
    'said': {**CAVITIES, 'bc_forearm_bones': ('region.forearm', ('f.region.forearm.two_bones',))},
    'own': {**{k: said(APPROX, STRUTS) for k in (*WRIST, *ARM, *HAND)}, 'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_articular_cartilage': CARTILAGE,
            **{k: CAVITY for k in CAVITIES}, 'bc_joint_capsules': CAPSULE, **{k: LIGAMENT for k in TIES}},
    'pictures': {
        'vi': 'Bên trái: cổ tay bên phải được cắt dọc theo mặt phẳng đứng ngang, nửa phía mu tay nhìn từ phía gan tay, ngón cái ở bên trái; mặt cắt uốn theo chỗ lõm của cổ tay. '
              'Phía trên bên phải: cắt ngang qua xương đậu, phần phía cẳng tay nhìn từ phía các ngón tay, gan tay ở phía trên, ngón cái ở bên trái. '
              'Phía dưới bên phải: vùng giữa xương quay, xương thuyền, xương nguyệt và xương cả trong mặt cắt thứ nhất, được vẽ lớn gấp khoảng {times} lần kích thước thật.',
        'en': 'Left: the right wrist cut longitudinally in the frontal plane, the dorsal half seen from the palmar side, with the thumb on the left; the cut follows the concavity of the wrist. '
              'Top right: a transverse cut through the pisiform, the proximal part seen from the distal side, with the palm at the top and the thumb on the left. '
              'Bottom right: the region between the radius, the scaphoid, the lunate and the capitate in the first cut, drawn at about {times} times life size.'},
    'near': {**{k: ['half'] for k in (*WRIST, *ARM, *HAND, *TIES, *CAVITIES)}, **{k: ['across'] for k in ('pisiform', 'bc_pisiform_cavity')},
             **{k: ['joint'] for k in ('bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow')}, 'bc_joint_capsules': ['half', 'across']},
    'about': 'the right wrist, cut lengthwise from side to side (the cut bends with its hollow) and across at the height of the pisiform, and from the first cut the place where radius, scaphoid, lunate and '
             'capitate meet, drawn {times} times larger than in life.',
}


# ------------------------------------------------------------------ the ankle
LEG, HINDFOOT = ('tibia', 'fibula'), ('talus', 'calcaneus', 'navicular', 'cuboid')
ANKLE_TIES = tuple('lig.' + k for k in ('posterior_tibiofibular', 'deltoid', 'interosseous_talocalcaneal', 'lateral_talocalcaneal', 'talonavicular', 'plantar_calcaneocuboid', 'long_plantar'))
CLEFTS = {              # as at the wrist
    'bc_talocrural_cavity': ('joint.ankle', ('f.tibia.medial_malleolus.talus', 'f.talus.ankle_fibula')),
    'bc_talocalcaneal_cavity': ('joint.subtalar', ('f.talus.calcaneus',)),
    'bc_talocalcaneonavicular_cavity': ('joint.talonavicular', ('f.talus.navicular',)),
    'bc_calcaneocuboid_cavity': ('joint.calcaneocuboid', ('f.calcaneus.cuboid',))}
SINUS = {'vi': 'Mỡ và mạch máu trong xoang cổ chân không có trong hình.', 'en': 'The fat and the vessels in the tarsal sinus are not shown.'}
SOLE = {'vi': 'Phần trước của dây chằng này không có trong hình.', 'en': 'The anterior part of this ligament is not shown.'}
VIEWS['cut_ankle'] = {
    'label': {'vi': 'Bên trong cổ chân', 'en': 'Inside the ankle'},
    'cut_of': [f'{k}_{side}' for k in ('talus', 'calcaneus', *ANKLE_TIES) for side in 'rl'], 'pick': True, 'home': 'lower_limb', 'group': 'limbs',
    'layers': ('lower_limb', 'lower_limb_ligaments'),
    'groups': [
        ('tarsals', None, [*HINDFOOT, 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow']),
        ('bc_leg_bones', ('Xương cẳng chân', 'Bones of the leg'), list(LEG)),
        ('l_inferior_tibiofibular', None, ['bc_interosseous_tibiofibular_ligament', 'lig.posterior_tibiofibular']),
        ('l_ankle_joint', None, ['bc_talocrural_cavity', 'lig.deltoid']),
        ('l_foot_joints', None, ['bc_talocalcaneal_cavity', 'lig.interosseous_talocalcaneal', 'lig.lateral_talocalcaneal']),
        ('l_talocalcaneonavicular', None, ['bc_talocalcaneonavicular_cavity', 'lig.talonavicular']),
        ('l_calcaneocuboid', None, ['bc_calcaneocuboid_cavity', 'lig.plantar_calcaneocuboid', 'lig.long_plantar']),
        ('bc_synovial_joints', ('Khớp hoạt dịch', 'Synovial joints'), ['bc_articular_cartilage', 'bc_joint_capsules']),
    ],
    'said': {**CLEFTS, 'bc_leg_bones': ('region.leg', ('f.region.leg.identity', 'f.region.leg.two_bones')), 'l_inferior_tibiofibular': ('tibia.fibular_notch', ('f.tibia.fibular_notch.syndesmosis',)),
             'l_ankle_joint': ('region.ankle', ('f.region.ankle.mortise',)), 'l_foot_joints': ('joint.subtalar', ('f.calcaneus.talus',)),
             'l_talocalcaneonavicular': ('joint.talonavicular', ('f.navicular.talus',)), 'l_calcaneocuboid': ('joint.calcaneocuboid', ('f.cuboid.calcaneus',))},
    'own': {**{k: said(APPROX, STRUTS) for k in (*HINDFOOT, *LEG)}, 'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_articular_cartilage': CARTILAGE, **{k: CAVITY for k in CLEFTS}, 'bc_joint_capsules': CAPSULE,
            **{k: LIGAMENT for k in (*ANKLE_TIES, 'bc_interosseous_tibiofibular_ligament')}, 'lig.interosseous_talocalcaneal': said(LIGAMENT, SINUS), 'lig.long_plantar': said(LIGAMENT, SOLE)},
    'pictures': {
        'vi': 'Bên trái: cổ chân bên phải được cắt dọc, nửa ngoài nhìn từ phía trong, các ngón chân ở bên trái, gót chân ở bên phải; mặt cắt uốn theo các xương. '
              'Phía trên bên phải: cắt theo mặt phẳng đứng ngang qua hai mắt cá, phần sau nhìn từ phía trước, mắt cá ngoài ở bên trái. '
              'Phía dưới bên phải: vùng tiếp giáp giữa xương chày, xương mác và xương sên trong mặt cắt thứ hai, được vẽ lớn gấp khoảng {times} lần kích thước thật.',
        'en': 'Left: the right ankle cut longitudinally, the lateral half seen from the medial side, with the toes on the left and the heel on the right; the cut follows the bones. '
              'Top right: a cut in the frontal plane through both malleoli, the posterior part seen from the front, with the lateral malleolus on the left. '
              'Bottom right: the junction of the tibia, the fibula and the talus in the second cut, drawn at about {times} times life size.'},
    'near': {**{k: ['half'] for k in (*HINDFOOT, 'tibia', *ANKLE_TIES, *CLEFTS)}, **{k: ['across'] for k in ('fibula', 'bc_talocrural_cavity', 'bc_interosseous_tibiofibular_ligament', 'lig.deltoid', 'lig.lateral_talocalcaneal')},
             **{k: ['joint'] for k in ('bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow')}, 'bc_joint_capsules': ['half', 'across']},
    'about': 'the right ankle, cut lengthwise through tibia, talus, navicular, calcaneus and cuboid (the cut bends with the bones) and from side to side through both malleoli, and from the second cut the place where '
             'tibia, fibula and talus meet, drawn {times} times larger than in life.',
}


# ------------------------------------------------------------------ the middle of the foot
WEDGES, META = ('medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'), tuple('metatarsal_%d' % i for i in range(1, 6))
WEDGED, CUBED = (tuple('lig.%s_%s' % (side, k) for side in ('dorsal', 'plantar', 'interosseous')) for k in ('intercuneiform', 'cuneocuboid'))
TIED = *WEDGED, *CUBED, 'lig.interosseous_cuneometatarsal', 'lig.interosseous_metatarsal'
ROOMS = 'bc_talocalcaneonavicular_cavity', 'bc_calcaneocuboid_cavity', 'bc_cuneonavicular_cavity', 'bc_first_tarsometatarsal_cavity', 'bc_lateral_tarsometatarsal_cavity'
APART = {'vi': 'Trong hình, các phần của ổ khớp này ở hai bên dây chằng có vẻ tách rời nhau; các phần này thông nhau ở chỗ không có dây chằng.',
         'en': 'In this view its parts on either side of the ligaments appear separate; they communicate where there is no ligament.'}
VIEWS['cut_midfoot'] = {
    'label': {'vi': 'Bên trong phần giữa bàn chân', 'en': 'Inside the midfoot'},
    'cut_of': [f'{k}_{side}' for k in ('navicular', 'cuboid', *WEDGES, *TIED) for side in 'rl'], 'pick': True, 'home': 'lower_limb', 'group': 'limbs',
    'layers': ('lower_limb', 'lower_limb_ligaments'),
    'groups': [
        ('tarsals', None, [*HINDFOOT, *WEDGES, 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow']),
        ('metatarsals', None, list(META)),
        ('l_talocalcaneonavicular', None, [ROOMS[0]]),
        ('l_calcaneocuboid', None, [ROOMS[1]]),
        ('l_cuneonavicular', None, [ROOMS[2]]),
        ('l_intercuneiform', None, list(WEDGED)),
        ('l_cuneocuboid', None, list(CUBED)),
        ('l_tarsometatarsal', None, [*ROOMS[3:], TIED[-2]]),
        ('l_intermetatarsal', None, [TIED[-1]]),
        ('bc_synovial_joints', ('Khớp hoạt dịch', 'Synovial joints'), ['bc_articular_cartilage', 'bc_joint_capsules']),
    ],
    'said': {**{k: CLEFTS[k] for k in ROOMS[:2]}, ROOMS[3]: ('joint.tarsometatarsal_1', ('f.medial_cuneiform.metatarsal_1',)), ROOMS[4]: ('joint.tarsometatarsal_4_5', ('f.cuboid.metatarsals',)),
             **{k: VIEWS['cut_ankle']['said'][k] for k in ('l_talocalcaneonavicular', 'l_calcaneocuboid')}, 'l_cuneonavicular': ('joint.cuneonavicular', ('f.navicular.cuneiforms',)),
             'l_intercuneiform': ('joint.intercuneiform', ('f.joint.intercuneiform.identity',)), 'l_cuneocuboid': ('joint.cuneocuboid', ('f.lateral_cuneiform.cuboid',)),
             'l_tarsometatarsal': ('metatarsals', ('f.metatarsals.bases_tarsals',)),
             'l_intermetatarsal': [('joint.intermetatarsal_2_3', ('f.metatarsal_3.base.sides',)), ('joint.intermetatarsal_4_5', ('f.joint.intermetatarsal_4_5.identity',))]},
    'own': {**{k: said(APPROX, STRUTS) for k in (*HINDFOOT, *WEDGES, *META)}, 'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_articular_cartilage': CARTILAGE, **{k: CAVITY for k in ROOMS},
            ROOMS[2]: said(CAVITY, APART), 'bc_joint_capsules': CAPSULE, **{k: LIGAMENT for k in TIED}},
    'pictures': {
        'vi': 'Bên trái: phần giữa bàn chân bên phải được cắt chếch qua các khớp, phần phía gan chân nhìn từ trên xuống, các ngón chân ở phía trên, ngón cái ở bên trái; mặt cắt uốn theo các khớp. '
              'Phía trên bên phải: cắt ngang qua ba xương chêm và xương hộp, phần sau nhìn từ phía trước, bờ trong bàn chân ở bên phải. '
              'Phía dưới bên phải: chỗ xương chêm trong và xương chêm giữa tiếp khớp với xương đốt bàn chân II trong mặt cắt thứ nhất, được vẽ lớn gấp khoảng {times} lần kích thước thật.',
        'en': 'Left: the middle of the right foot cut obliquely through its joints, the plantar part seen from above, with the toes at the top and the great toe on the left; the cut follows the joints. '
              'Top right: a transverse cut through the three cuneiforms and the cuboid, the posterior part seen from the front, with the medial border of the foot on the right. '
              'Bottom right: the place where the medial and the intermediate cuneiform articulate with the second metatarsal in the first cut, drawn at about {times} times life size.'},
    'near': {**{k: ['half'] for k in (*HINDFOOT, *WEDGES, *META, *ROOMS, *TIED)}, **{k: ['across'] for k in (*WEDGED, *CUBED)}, **{k: ['joint'] for k in ('bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow')}},
    'about': 'the middle of the right foot, cut on a slant through its joints (the cut bends with them) and across through the three cuneiforms and the cuboid, and from the first cut the place where the medial '
             'and the intermediate cuneiform meet metatarsal II, drawn {times} times larger than in life.',
}


# ------------------------------------------------------------------ the skull
SCANNED = {'vi': 'Xương xốp và các xoang được vẽ theo phim chụp cắt lớp vi tính độ phân giải rất cao của một hộp sọ thật; trong hình, hình dạng và kích thước của xương xốp và các xoang chỉ là gần đúng.',
           'en': 'The spongy bone and the sinuses are drawn after a very high-resolution CT scan of a real skull; in this view their shape and size are approximate.'}
LINING = {'vi': 'Lớp niêm mạc lót các xoang cũng được vẽ; độ dày của lớp này chỉ là gần đúng.', 'en': 'The mucous membrane lining the sinuses is also drawn; its thickness is approximate.'}
VAULT = 'frontal_bone', 'parietal_bone', 'occipital_bone', 'temporal_bone', 'sphenoid_bone', 'ethmoid_bone'
FACE = 'nasal_bone', 'maxilla', 'palatine_bone', 'lacrimal_bone', 'inferior_nasal_concha', 'vomer', 'zygomatic_bone'
SINUSES = {'frontal_bone.frontal_sinus': ('#D98F8C', '#C3313E'), 'sphenoid_bone.sphenoidal_sinus': ('#D98F8C', '#3F5E8C'), 'ethmoid_bone.ethmoidal_cells': ('#D98F8C', '#3E9C74')}
TABLES = 'bc_outer_table', 'bc_diploe', 'bc_inner_table'
VIEWS['cut_skull'] = {
    'label': {'vi': 'Bên trong hộp sọ', 'en': 'Inside the skull'},
    'cut_of': ['frontal_bone', 'occipital_bone', 'sphenoid_bone'], 'pick': True, 'home': 'skull', 'group': 'head',
    'layers': ('skull',), 'rooms': {**SINUSES, 'teeth_upper': ('#F6F1E7', '#F6F1E7')},
    'groups': [
        ('cranial', None, [*VAULT, *TABLES, 'bc_compact_bone', 'bc_red_marrow']),
        ('facial', None, list(FACE)),
        ('bc_paranasal_sinuses', ('Các xoang cạnh mũi', 'Paranasal sinuses'), list(SINUSES)),
        ('teeth', None, ['teeth_upper']),
    ],
    'without': {'frontal_bone': 'f.frontal_bone.parts', 'sphenoid_bone': 'f.sphenoid_bone.spheno_occipital', 'temporal_bone': 'f.temporal_bone.parts'},
    'only': {'facial': [], 'teeth': ['f.teeth.parts'], 'teeth_upper': ['f.teeth.arch_count', 'f.maxilla.alveolar_process.teeth']},          # (no lower jaw here, and no milk teeth)
    'own': {**{k: SCANNED for k in ('frontal_bone', 'parietal_bone', 'occipital_bone', 'temporal_bone', 'sphenoid_bone', 'maxilla', 'palatine_bone', *TABLES, 'bc_compact_bone', 'bc_red_marrow')},
            **{k: said(SCANNED, LINING) for k in (*SINUSES, 'bc_paranasal_sinuses')}},
    'pictures': {
        'vi': 'Bên trái: hộp sọ được cắt dọc ngay bên phải đường giữa, nửa phải nhìn từ phía trong, mặt ở bên trái; mặt cắt đi sát vách mũi và răng cửa, qua các lỗ của mảnh sàng và lỗ xoang bướm. '
              'Bên phải: hộp sọ được cắt ngang ngay trên hai ổ mắt, phần dưới nhìn từ trên xuống, mặt ở phía trên. '
              'Phía dưới bên trái: xoang trán của mặt cắt dọc, được vẽ lớn gấp khoảng {times} lần kích thước thật. Xương hàm dưới không có trong hình.',
        'en': 'Left: the skull cut longitudinally just to the right of the midline, the right half seen from the medial side, with the face on the left; the cut passes beside the nasal septum and the incisors and through the foramina of the cribriform plate and the opening of the sphenoidal sinus. '
              'Right: the skull cut transversely just above the orbits, the lower part seen from above, with the face at the top. '
              'Bottom left: the frontal sinus in the longitudinal cut, drawn at about {times} times life size. The mandible is not shown.'},
    'near': {**{k: ['half'] for k in (*VAULT, *FACE, 'sphenoid_bone.sphenoidal_sinus', 'teeth_upper')}, **{k: ['across'] for k in ('temporal_bone', 'zygomatic_bone', 'vomer')}, 'frontal_bone.frontal_sinus': ['joint', 'half'], 'ethmoid_bone.ethmoidal_cells': ['joint'],
             **{k: ['joint'] for k in (*TABLES, 'bc_compact_bone', 'bc_red_marrow')}},
    'about': 'the skull without its lower jaw, cut lengthwise just beside the midline (past the nasal septum and the incisors, through the holes of the cribriform plate and the opening of the sphenoidal sinus) and across just above the orbits, and from the first cut the frontal sinus, '
             'drawn {times} times larger than in life. The spongy bone and the sinuses follow a micro-CT scan: Thomas Kirchner, "A micro-CT of a human skull" (2022), https://doi.org/10.5281/zenodo.6108435, CC BY 4.0.',
}
