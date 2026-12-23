# The cut views of single bones (bone_cut.py): their names, groups and notes. build_content.py makes their cards of them.
#   layers: the app's layers whose cards, facts and colours the parts and groups of the view take over (the bone's own layer first);
#   groups: (card, name or None: that of the layer's card, its parts); own: what the notes of its parts and groups say first;
#   pictures: what every note goes on with; near: the pieces on which a picked part is framed, if not on all of them;
#   without: lines of those layers' cards that are left out here, as the card already says so;
#   said: {a card that only this view has: (a card of those layers, the facts that it takes over from it)};
#   pick: where the view opens from several parts, the one that it was opened from is picked in it.
APPROX = {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'}
STRUTS = {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and further apart than real so that they can be seen.'}
MEMBRANE = {'vi': 'Màng xương chỉ được vẽ ở hình phóng to; độ dày của nó chỉ là gần đúng.', 'en': 'The periosteum is drawn only where the view is enlarged; its thickness is approximate.'}
CARTILAGE = {'vi': 'Trong hình, độ dày của sụn chỉ là gần đúng.', 'en': 'In this view, the thickness of the cartilage is approximate.'}
HUMERUS = {'vi': 'Xương cánh tay và bao khớp không có trong hình.', 'en': 'The humerus and the joint capsule are not shown.'}
FEMUR = {'vi': 'Xương đùi, dây chằng chỏm đùi, bao khớp và lớp mỡ ở đáy ổ cối không có trong hình.', 'en': 'The femur, the ligament of its head, the joint capsule and the fat at the floor of the acetabulum are not shown.'}
SOCKET = {'vi': 'Trong hình chỉ có lớp sụn của ổ cối, độ dày chỉ là gần đúng.', 'en': 'Only the cartilage of the acetabulum is shown; its thickness is approximate.'}


CAVITY = {'vi': 'Trong hình, ổ khớp được vẽ rộng hơn thực tế để dễ nhìn.', 'en': 'In this view the cavity is drawn wider than real so that it can be seen.'}
CAPSULE = {'vi': 'Trong hình, độ dày và chỗ bám của bao khớp chỉ là gần đúng.', 'en': 'In this view, the thickness of the capsule and the lines where it is attached are approximate.'}
LIGAMENT = {'vi': 'Trong hình, độ dày của dây chằng chỉ là gần đúng.', 'en': 'In this view, the thickness of the ligament is approximate.'}


def said(*texts):
    """Several notes as one."""
    return {q: ' '.join(t[q] for t in texts) for q in ('vi', 'en')}


VIEWS = {
    'cut_scapula': {
        'label': {'vi': 'Bên trong xương vai', 'en': 'Inside the scapula'},
        'cut_of': ['scapula_r', 'scapula_l'], 'home': 'upper_limb', 'group': 'limbs',
        'layers': ('upper_limb', 'upper_limb_ligaments'),
        'groups': [
            ('bc_scapula_model', ('Xương vai', 'Scapula'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum']),
            ('lgg.glenohumeral', None, ['bc_articular_cartilage', 'lig.glenoid_labrum']),
        ],
        'own': {'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_periosteum': MEMBRANE, 'bc_articular_cartilage': said(CARTILAGE, HUMERUS), 'lig.glenoid_labrum': HUMERUS, 'lgg.glenohumeral': HUMERUS},
        'pictures': {
            'vi': 'Bên trái: xương vai bên phải được cắt dọc qua gai vai, nửa ngoài nhìn từ phía cột sống, mặt trước ở bên trái. '
                  'Phía trên bên phải: cắt ngang ngay dưới gai vai, nửa dưới nhìn từ trên xuống, mặt trước ở phía trên. '
                  'Phía dưới bên phải: ổ chảo và cổ xương vai của chính mặt cắt này, được vẽ lớn hơn thực tế khoảng {times} lần.',
            'en': 'Left: the right scapula cut lengthwise through its spine, the outer half seen from the side of the vertebral column, its front on the left. '
                  'Top right: cut across just below the spine of the scapula, the lower half seen from above, its front at the top. '
                  'Bottom right: the glenoid cavity and the neck from this same cut, drawn about {times} times larger than real.'},
        'near': {'bc_periosteum': ['joint'], 'bc_articular_cartilage': ['joint'], 'lig.glenoid_labrum': ['joint']},
        'about': 'the right shoulder blade, cut lengthwise through its spine and across below it, and from this second cut the glenoid cavity with its cartilage and labrum, drawn {times} times larger than real.',
    },
    'cut_hip_bone': {
        'label': {'vi': 'Bên trong xương chậu', 'en': 'Inside the hip bone'},
        'cut_of': ['hip_bone_r', 'hip_bone_l'], 'home': 'pelvis', 'group': 'trunk',
        'layers': ('pelvis', 'lower_limb_ligaments'),
        'groups': [
            ('bc_hip_bone_model', ('Xương chậu', 'Hip bone'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum']),
            ('l_hip_joint', None, ['bc_articular_cartilage', 'lig.acetabular_labrum', 'lig.transverse_acetabular']),
        ],
        'own': {'bc_compact_bone': APPROX, 'bc_spongy_bone': STRUTS, 'bc_periosteum': MEMBRANE, 'bc_articular_cartilage': said(SOCKET, FEMUR), 'lig.acetabular_labrum': FEMUR, 'lig.transverse_acetabular': FEMUR, 'l_hip_joint': FEMUR},
        'pictures': {
            'vi': 'Bên trái: xương chậu bên phải được cắt dọc theo mặt phẳng đứng ngang qua ổ cối, nửa sau nhìn từ phía trước, phía ngoài ở bên trái. '
                  'Phía trên bên phải: cắt ngang qua ổ cối, nửa dưới nhìn từ trên xuống, mặt trước ở phía trên, phía ngoài ở bên phải. '
                  'Phía dưới bên phải: bờ ngoài của trần ổ cối trong mặt cắt thứ nhất, được vẽ lớn hơn thực tế khoảng {times} lần.',
            'en': 'Left: the right hip bone cut in the frontal plane through the acetabulum, the back half seen from the front, its outer side on the left. '
                  'Top right: cut across through the acetabulum, the lower half seen from above, its front at the top and its outer side on the right. '
                  'Bottom right: the outer edge of the roof of the acetabulum from the first cut, drawn about {times} times larger than real.'},
        'near': {'bc_periosteum': ['joint'], 'bc_articular_cartilage': ['joint'], 'lig.acetabular_labrum': ['joint'], 'lig.transverse_acetabular': ['half', 'across']},
        'without': {'lig.acetabular_labrum': 'f.hip_bone.acetabular_margin.labrum', 'lig.transverse_acetabular': 'f.hip_bone.acetabular_notch.transverse'},
        'about': 'the right hip bone, cut in the frontal plane and across, both through the acetabulum, and from the first cut the outer edge of the roof of the acetabulum with its cartilage and labrum, drawn {times} times larger than real.',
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
        'vi': 'Bên trái: cổ tay phải được cắt dọc từ bên này sang bên kia, nửa sau nhìn từ phía gan tay, ngón cái ở bên trái; mặt cắt uốn theo chỗ lõm của cổ tay. '
              'Phía trên bên phải: cắt ngang qua xương đậu, phần phía cẳng tay nhìn từ phía các ngón tay, gan tay ở phía trên, ngón cái ở bên trái. '
              'Phía dưới bên phải: chỗ xương quay, xương thuyền, xương nguyệt và xương cả gặp nhau trong mặt cắt thứ nhất, được vẽ lớn hơn thực tế khoảng {times} lần.',
        'en': 'Left: the right wrist cut lengthwise from side to side, the back half seen from the palm, the thumb on the left; the cut bends with the hollow of the wrist. '
              'Top right: cut across through the pisiform, the part toward the forearm seen from the fingers, the palm at the top and the thumb on the left. '
              'Bottom right: where the radius, the scaphoid, the lunate and the capitate meet in the first cut, drawn about {times} times larger than real.'},
    'near': {**{k: ['half'] for k in (*WRIST, *ARM, *HAND, *TIES, *CAVITIES)}, **{k: ['across'] for k in ('pisiform', 'bc_pisiform_cavity')},
             **{k: ['joint'] for k in ('bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow')}, 'bc_joint_capsules': ['half', 'across']},
    'about': 'the right wrist, cut lengthwise from side to side (the cut bends with its hollow) and across at the height of the pisiform, and from the first cut the place where radius, scaphoid, lunate and '
             'capitate meet, drawn {times} times larger than real.',
}
