"""The muscle groups of head, neck, trunk and upper limb as the textbooks have them: the table that apply.py writes into the packs.

Each language has its own books (the person's rule of 2026-12-28): the Vietnamese list follows the VTT book (Bài giảng Giải
phẫu học, Trường Đại học Võ Trường Toản, 2026), the English list follows English books (Gray's, Moore, OpenStax, TeachMeAnatomy,
Kenhub). TREES is the Vietnamese list, and the English one too where the books agree on the groups; ENGLISH holds the English
list of a region that they divide in another way. `page` is the printed page of VTT. The reading of every page against the app:
/muscle-models/vtt-survey-head-neck-trunk.md of the project files (2026-12-28).

    G(id, vi, en, kids, ...)
      id        the group's id. An id that the app already has is never given up: a group's notes ("grp:<id>"), its open
                or closed state and its card hang on it. A group that goes to another place or takes another name keeps its id,
                and a group that stands in both lists has one id.
      vi, en    the name in the Parts list: the book's heading at that place. None: the name stays as it stands (a group of a
                release that is not out yet, or one this table has nothing to say about). A group that only one language's books
                have still has its name in both: the other language shows it as the title of a note that was made on the group
      kids      the parts in the book's order (the name without "muscle." and without its side), or groups. A part that is
                not in the pack is passed over. A part that stands in the group now and is not named here stays in it, after the
                named ones.
      card      the name on the group's own card, where the list's name does not stand on its own:
                  'layer'    "<the card name of the group above>: <the list's name>"  ("Các cơ thành ngực: lớp ngoài")
                  (vi, en)   that name; one of the two may be 'layer', or None for the list's name
                  False      no card in this pack: the card stands in the other pack that has the group
      join      True: the node carries "join": true (js/joined.js: two packs under one heading, here the neck's muscles of
                the head pack and of the neck pack)
      find      other names the group is found by in the list's search (a name it had before)
      alt       {'vi': [...], 'en': [...]}: other names shown on its card ("còn gọi: …"), each read in a textbook; they are
                search words too
      sources   what the sentence of its members stands on (head and neck packs): the whole list, two or more for each language
                that has the group. None: the sentence keeps the sources it has
      says      (vi, en): the members that sentence names, where a part of them stands in the other pack
      beside    parts of the group that are not muscles: that sentence names them after the muscles ("…, cùng với vòng gân
                chung", "…, with the common tendinous ring")
      optional  left out as long as none of its parts is in the pack
      needs     parts that must be in the pack for the group to be made; until then its parts stand in the group above
      play      False: the group's card has no Play, though the Plays of its muscles share a movement (trunk), because the
                book gives these muscles no movement in common

    E(id, en, kids, ...)   the same for the English list: the Vietnamese name is the one TREES gives

A region of a pack that is not named here is left as it is (the ear, the upper arm).
"""

VTT = 'vtt-bai-giang-giai-phau-2026'
YHN_HEAD = 'tyh-co-dau'              # Y Hà Nội, "Các cơ của đầu"
YHN_TRUNK = 'tyh-co-mac-co-than'     # Y Hà Nội, "Các cơ và mạc của cổ và thân"
YHN_THROAT = 'tyh-mui-hau'           # Y Hà Nội, "Mũi, thần kinh khứu giác, hầu"
KH_NECK = 'kh-neck-muscles'          # Kenhub, "Muscles of the neck: an overview"
WP_FACE = 'wp-facial-muscles'
WP_LIST = 'wp-list-muscles'

# the sources of this table that content/sources.json does not have from another tool
SOURCES = [
    {'id': KH_NECK, 'title': 'Muscles of the neck: an overview (Kenhub)', 'publisher': 'kenhub',
     'url': 'https://www.kenhub.com/en/library/anatomy/muscles-of-the-neck-an-overview',
     'licence': 'all rights reserved; read and cite only', 'use': 'cite', 'lang': 'en'},
    {'id': WP_FACE, 'title': 'Facial muscles (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Facial_muscles',
     'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'},
]


def G(gid, vi=None, en=None, kids=(), *, card=None, join=None, find=(), alt=None, sources=None, says=None, beside=(),
      optional=False, needs=(), play=True, page=None):
    return dict(id=gid, vi=vi, en=en, kids=list(kids), card=card, join=join, find=list(find), alt=alt or {}, sources=sources,
                says=says, beside=list(beside), optional=optional, needs=list(needs), play=play, page=page)


def E(gid, en, kids=(), **more):
    return G(gid, None, en, kids, **more)


# pack -> region -> (the layer node carries "join": true, [groups and parts])
TREES = {
    'head_muscles': {
        'head_face': (False, [
            # p. 28: "2.2.2.1.1. Các cơ mặt … được chia làm 05 nhóm"; Y Hà Nội: "2.1. Các cơ mặt (facial muscles)"
            G('hn_face', 'Các cơ mặt', 'Facial muscles', page=28, sources=[VTT, YHN_HEAD, 'tma-facial-expression', WP_FACE],
              find=['Muscles of facial expression'], kids=[
                G('hn_epicranius', 'Các cơ trên sọ', 'Epicranius', page=29,
                  kids=['frontalis', 'occipitalis', 'temporoparietalis', 'epicranial_aponeurosis']),
                G('hn_auricular', 'Các cơ tai', 'Auricular muscles', page=30, optional=True,
                  kids=['auricularis_anterior', 'auricularis_posterior', 'auricularis_superior']),
                # p. 30: "Các cơ mắt: gồm cơ vòng mắt, cơ cau mày, cơ hạ mày"; "các cơ quanh ổ mắt" is Y Hà Nội's name
                G('hn_eyelid', 'Các cơ mắt', 'Muscles around the orbit', page=30, alt={'vi': ['các cơ quanh ổ mắt']},
                  kids=['orbicularis_oculi', 'corrugator_supercilii', 'depressor_supercilii']),
                G('hn_nose', 'Các cơ mũi', 'Muscles of the nose', page=31, kids=['procerus', 'nasalis', 'depressor_septi_nasi']),
                # p. 31: "Các cơ miệng: có 12 cơ mỗi bên", a to l; "các cơ quanh miệng" is Y Hà Nội's name
                G('hn_mouth', 'Các cơ miệng', 'Muscles around the mouth', page=31, alt={'vi': ['các cơ quanh miệng']},
                  kids=['levator_labii_superioris_alaeque_nasi', 'levator_labii_superioris', 'levator_anguli_oris', 'zygomaticus_major',
                        'zygomaticus_minor', 'risorius', 'depressor_labii_inferioris', 'depressor_anguli_oris', 'mentalis', 'buccinator',
                        'transversus_menti', 'orbicularis_oris']),
            ]),
            # p. 33: "2.2.2.1.2. Nhóm cơ nhai", a to d; "các cơ nhai" is Y Hà Nội's name
            G('hn_mastication', 'Nhóm cơ nhai', 'Muscles of mastication', page=33, alt={'vi': ['các cơ nhai']},
              kids=['masseter', 'temporalis', 'medial_pterygoid', 'lateral_pterygoid']),
            # p. 141: "Các cơ nhãn cầu: còn gọi là các cơ vận nhãn gồm: 4 cơ thẳng (trên, dưới, trong, ngoài), 2 cơ chéo và cơ
            # nâng mi trên"; "các cơ ngoài nhãn cầu" is Y Hà Nội's name
            G('hn_extraocular', 'Các cơ nhãn cầu', 'Extra-ocular muscles', page=141, sources=[VTT, 'tyh-mat', 'tma-extraocular', WP_LIST],
              alt={'vi': ['các cơ vận nhãn', 'các cơ ngoài nhãn cầu']}, beside=['common_tendinous_ring'],
              kids=['superior_rectus', 'inferior_rectus', 'medial_rectus', 'lateral_rectus', 'superior_oblique', 'inferior_oblique',
                    'levator_palpebrae_superioris', 'common_tendinous_ring']),
            G('hn_palate', optional=True, page=212),      # (the soft palate's muscles of the release that waits: as they stand)
            G('hn_tongue', 'Các cơ lưỡi', 'Muscles of the tongue', page=216, sources=[VTT, 'tyh-mieng-thuc-quan', 'tma-tongue', WP_LIST],
              kids=['genioglossus', 'hyoglossus']),
        ]),
        # p. 37: the suprahyoid muscles are the first half of the middle layer of the front and side of the neck. The two
        # groups above them have their cards in the neck pack, which has the other half. English books have no such layers: a note
        # on one of these groups stands on the English page under a name of the form English books use for the first layer
        # ("Superficial muscles of the neck")
        'neck': (False, [
            G('hn_neck_anterolateral', 'Các cơ cổ trước bên', 'Anterolateral muscles of the neck', card=False, page=36,
              find=['Các cơ vùng cổ trước bên'], kids=[
                G('hn_neck_middle', 'Lớp giữa', 'Middle muscles of the neck', card=False, page=37, kids=[
                    G('hn_suprahyoid', 'Các cơ trên móng', 'Suprahyoid muscles', page=37,
                      kids=['digastric', 'stylohyoid', 'mylohyoid', 'geniohyoid']),
                ]),
            ]),
        ]),
    },
    'neck_muscles': {
        'head_face': (None, [G('hn_palate', optional=True, page=212)]),
        # p. 35: "các cơ vùng cổ trước bên và các cơ vùng cổ sau (cổ gáy)"; the back of the neck comes first in the book
        'neck': (True, [
            # p. 36: "2.2.2.2.1. Các cơ cổ sau: gồm: Cơ dưới chẩm", a to d. One group: a group around a single group is not
            # drawn by the list, and its notes button would go with it
            G('hn_suboccipital', 'Cổ sau: các cơ dưới chẩm', card=('Các cơ dưới chẩm', None), page=35, sources=[VTT, YHN_TRUNK],
              find=['Các cơ cổ sau', 'Các cơ vùng cổ sau'],
              kids=['rectus_capitis_posterior_major', 'rectus_capitis_posterior_minor', 'obliquus_capitis_inferior',
                    'obliquus_capitis_superior']),
            # p. 36: "2.2.2.2.2. Cơ cổ trước bên": lớp nông, lớp giữa, lớp sâu; Y Hà Nội: "chia thành 3 nhóm, từ nông vào sâu"
            G('hn_neck_anterolateral', 'Các cơ cổ trước bên', 'Anterolateral muscles of the neck', join=True, page=36,
              sources=[VTT, YHN_TRUNK], find=['Các cơ vùng cổ trước bên'], kids=[
                G('hn_superficial_neck', 'Lớp nông', card='layer', page=36, sources=[VTT, YHN_TRUNK], find=['Các cơ nông vùng cổ'],
                  kids=['platysma', 'sternocleidomastoid']),
                G('hn_neck_middle', 'Lớp giữa', 'Middle muscles of the neck', card=('layer', None), join=True, page=37, sources=[VTT, YHN_TRUNK],
                  says=(['các cơ trên móng', 'các cơ dưới móng'], ['suprahyoid muscles', 'infrahyoid muscles']), kids=[
                    G('hn_infrahyoid', 'Các cơ dưới móng', join=True, page=38, sources=[VTT, YHN_TRUNK],
                      kids=['sternohyoid', 'sternothyroid', 'thyrohyoid', 'omohyoid']),
                ]),
                G('hn_neck_deep', 'Lớp sâu', 'Deep muscles of the neck', card=('layer', None), join=True, page=39, sources=[VTT, YHN_TRUNK], kids=[
                    # p. 39: "+ Cơ trước cột sống: a. Cơ thẳng đầu trước, b. Cơ thẳng đầu bên, c. Cơ dài đầu, d. Cơ dài cổ"
                    G('hn_prevertebral', 'Các cơ trước cột sống', page=39, sources=[VTT, YHN_TRUNK],
                      kids=['rectus_capitis_anterior', 'rectus_capitis_lateralis', 'longus_capitis', 'longus_colli']),
                    G('hn_lateral_vertebral', 'Các cơ bên cột sống', page=39, sources=[VTT, YHN_TRUNK],
                      kids=['scalenus_anterior', 'scalenus_medius', 'scalenus_posterior']),
                ]),
            ]),
            # p. 187: "3 cặp cơ khít hầu … lớp cơ vòng bên ngoài"; p. 188: "Hai cặp cơ tạo thành lớp cơ dọc bên trong: cơ trâm hầu,
            # cơ vòi hầu"; Y Hà Nội: "lớp ngoài là ba cơ khít hầu dưới, giữa và trên; lớp trong là cơ vòi hầu và cơ trâm hầu".
            # The two layers are made once the salpingopharyngeus is in the pack
            G('hn_pharynx', 'Các cơ hầu', join=True, page=187, kids=[
                G('hn_pharynx_circular', 'Lớp cơ vòng bên ngoài', card='layer', page=187, sources=[VTT, YHN_THROAT], needs=['salpingopharyngeus'],
                  kids=['superior_pharyngeal_constrictor', 'middle_pharyngeal_constrictor', 'inferior_pharyngeal_constrictor']),
                G('hn_pharynx_longitudinal', 'Lớp cơ dọc bên trong', card='layer', page=188, sources=[VTT, YHN_THROAT],
                  needs=['salpingopharyngeus'], kids=['stylopharyngeus', 'salpingopharyngeus']),
            ]),
            G('hn_larynx', 'Các cơ thanh quản', join=True, page=192),
        ]),
    },
    'thorax_muscles': {
        # p. 57: "Các cơ thành ngực được xếp thành 3 lớp: Lớp ngoài: gồm cơ gian sườn ngoài và cơ nâng sườn. Lớp giữa: là cơ
        # gian sườn trong. Lớp trong: gồm cơ gian sườn trong cùng, cơ dưới sườn và cơ ngang ngực"
        't_thorax': (None, [
            # no Play of all three layers: in the book the outer one raises the ribs and the middle one lowers them, but for the
            # upper four or five spaces (p. 58). Each of the two has its own
            G('m_thoracic_wall', 'Các cơ thành ngực', page=57, play=False, kids=[
                G('m_thoracic_wall_outer', 'Lớp ngoài', 'Outer layer', card='layer', page=57,
                  kids=['external_intercostals', 'levatores_costarum']),
                G('m_thoracic_wall_middle', 'Lớp giữa', 'Middle layer', card='layer', page=58, kids=['internal_intercostals']),
                # no Play of the layer as a whole: the book has the subcostal muscles raise the ribs (p. 59), counts the
                # innermost intercostals as a part of the internal ones and says of the transversus thoracis "chưa rõ"
                G('m_thoracic_wall_inner', 'Lớp trong', 'Inner layer', card='layer', page=58, play=False,
                  kids=['innermost_intercostals', 'subcostales', 'transversus_thoracis']),
            ]),
            'diaphragm',
        ]),
    },
    'back_muscles': {
        # p. 66: "Lớp nông: gồm ba lớp, mỗi lớp hai cơ. Lớp thứ nhất: cơ thang và cơ lưng rộng. Lớp thứ hai: cơ nâng vai và cơ
        # trám. Lớp thứ ba: cơ răng sau trên và dưới." p. 69: "Lớp sâu: là các cơ cạnh sống … ba lớp. Lớp thứ nhất: là cơ dựng
        # sống. Lớp thứ hai: là các cơ ngang - gai. Lớp thứ ba: gồm hai loại" (cơ gian gai, cơ gian ngang)
        't_back': (None, [
            G('m_back_superficial', 'Các cơ lưng lớp nông', page=66, kids=[
                G('m_back_superficial_1', 'Lớp thứ nhất', 'First layer', card='layer', page=66, kids=['trapezius', 'latissimus_dorsi']),
                G('m_back_superficial_2', 'Lớp thứ hai', 'Second layer', card='layer', page=67,
                  kids=['levator_scapulae', 'rhomboid_major', 'rhomboid_minor']),
                # (was "Các cơ lưng lớp giữa", a layer the book does not have: the id stays for its notes)
                G('m_back_intermediate', 'Lớp thứ ba', card='layer', page=68, find=['Các cơ lưng lớp giữa'],
                  kids=['serratus_posterior_superior', 'serratus_posterior_inferior']),
            ]),
            G('m_back_deep', 'Các cơ lưng lớp sâu', page=69, alt={'vi': ['các cơ cạnh sống']}, kids=[
                G('m_erector_spinae', 'Lớp thứ nhất: cơ dựng sống', card=('Cơ dựng sống', None), page=69, kids=['iliocostalis', 'longissimus', 'spinalis']),
                G('m_transversospinales', 'Lớp thứ hai: các cơ ngang gai', card=('Các cơ ngang gai', None), page=70,
                  kids=['semispinalis', 'multifidus', 'rotatores']),
                # (was "Các cơ đốt sống", a name of ours; the book gives this layer no name)
                G('m_segmental', 'Lớp thứ ba', card='layer', page=71, find=['Các cơ đốt sống'], kids=['interspinales', 'intertransversarii']),
                # the book's text does not describe the two splenius muscles; its figure 3.22 of the deep layer names them, and
                # Y Hà Nội counts them among the deep muscles of the back ("các cơ gai ngang")
                G('m_splenius', 'Các cơ gối', page='fig. 3.22', kids=['splenius_capitis', 'splenius_cervicis']),
            ]),
        ]),
    },
    'pelvic_muscles': {
        't_pelvic_floor': (None, [
            # p. 334: "12.2.2.2. Vách hoành cơ (hoành chậu hông)"; Y Hà Nội: "Các cơ của hoành chậu hông"
            G('m_pelvic_diaphragm', 'Hoành chậu hông', 'Pelvic diaphragm', page=334, alt={'vi': ['vách hoành cơ']},
              kids=['levator_ani', 'coccygeus']),
            G('m_urogenital_triangle', kids=[G('m_superficial_perineal'), G('m_deep_perineal')]),
            G('m_anal_triangle'),
        ]),
    },
    # the upper limb's Vietnamese groups are the ones it has had since it was built (tools/arm_muscles/data.py, after VTT)
    'upper_limb_muscles': {
        'm_shoulder': (None, [
            G('m_axilla_ant', 'Các cơ thành trước nách', kids=['pectoralis_major', 'pectoralis_minor', 'subclavius']),
            G('m_axilla_med', 'Cơ thành trong nách', 'Muscle of the medial wall of the axilla', kids=['serratus_anterior']),
            G('m_shoulder'),
        ]),
        'm_forearm': (None, [
            G('m_forearm_ant_superficial'),
            G('m_forearm_ant_middle', 'Các cơ vùng cẳng tay trước: lớp giữa'),
            G('m_forearm_ant_deep'),
            G('m_forearm_post_lateral', 'Các cơ vùng cẳng tay sau: nhóm ngoài', 'Posterior forearm: lateral group',
              kids=['brachioradialis', 'extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'supinator']),
            G('m_forearm_post_superficial', 'Các cơ vùng cẳng tay sau: lớp nông',
              kids=['extensor_digitorum', 'extensor_digiti_minimi', 'extensor_carpi_ulnaris', 'anconeus']),
            G('m_forearm_post_deep', 'Các cơ vùng cẳng tay sau: lớp sâu',
              kids=['abductor_pollicis_longus', 'extensor_pollicis_brevis', 'extensor_pollicis_longus', 'extensor_indicis']),
        ]),
        'm_hand': (None, ['palmar_aponeurosis', 'flexor_retinaculum_hand', G('m_thenar'), G('m_hypothenar'), G('m_hand_middle', 'Các cơ mô giữa')]),
    },
}

# The English list of the regions that English books divide in another way: pack -> region -> [groups and parts]. What was read,
# on 2026-12-28, stands beside each
ENGLISH = {
    'head_muscles': {
        'neck': [E('hn_suprahyoid', 'Suprahyoid muscles', kids=['digastric', 'stylohyoid', 'mylohyoid', 'geniohyoid'])],
    },
    'neck_muscles': {
        # Kenhub, "Muscles of the neck: an overview": anterior neck muscles = superficial (platysma, sternocleidomastoid), suprahyoid,
        # infrahyoid, anterior vertebral or prevertebral ("rectus capitis anterior, rectus capitis lateralis, longus capitis and longus
        # colli"); lateral vertebral muscles = the three scalenes; the suboccipital muscles at the back. The same groups in
        # TeachMeAnatomy (its pages on the suprahyoid, infrahyoid, prevertebral, scalene and suboccipital muscles). The superficial group
        # carries no "join", so that it comes before the head pack's suprahyoid muscles
        'neck': [
            E('hn_superficial_neck', 'Superficial muscles of the neck', sources=[KH_NECK, 'tma-posterior-triangle'],
              kids=['platysma', 'sternocleidomastoid']),
            E('hn_infrahyoid', 'Infrahyoid muscles', join=True, sources=[KH_NECK, 'tma-infrahyoid'],
              kids=['sternohyoid', 'sternothyroid', 'thyrohyoid', 'omohyoid']),
            E('hn_prevertebral', 'Prevertebral muscles', join=True, sources=[KH_NECK, 'tma-prevertebral'],
              kids=['rectus_capitis_anterior', 'rectus_capitis_lateralis', 'longus_capitis', 'longus_colli']),
            E('hn_lateral_vertebral', 'Lateral vertebral muscles', join=True, sources=[KH_NECK, 'tma-scalene'],
              kids=['scalenus_anterior', 'scalenus_medius', 'scalenus_posterior']),
            E('hn_suboccipital', 'Suboccipital muscles', join=True, sources=[KH_NECK, 'tma-suboccipital'], find=['Posterior neck muscles'],
              kids=['rectus_capitis_posterior_major', 'rectus_capitis_posterior_minor', 'obliquus_capitis_inferior',
                    'obliquus_capitis_superior']),
            # TeachMeAnatomy, "The pharynx": an outer circular layer (the three constrictors) and an inner longitudinal layer. (Not made yet:
            # its release gives each layer a second English source, and checks where the English books have the palatopharyngeus)
            E('hn_pharynx', 'Muscles of the pharynx', join=True, kids=[
                E('hn_pharynx_circular', 'Outer circular layer', card='layer', sources=['tma-pharynx'], needs=['salpingopharyngeus'],
                  kids=['superior_pharyngeal_constrictor', 'middle_pharyngeal_constrictor', 'inferior_pharyngeal_constrictor']),
                E('hn_pharynx_longitudinal', 'Inner longitudinal layer', card='layer', sources=['tma-pharynx'],
                  needs=['salpingopharyngeus'], kids=['stylopharyngeus', 'salpingopharyngeus']),
            ]),
            E('hn_larynx', 'Muscles of the larynx', join=True),
        ],
    },
    'thorax_muscles': {
        # TeachMeAnatomy ("Muscles of the thoracic cage": intercostals, transversus thoracis, subcostals), Kenhub, Elsevier's Complete
        # Anatomy (Gray 41, Moore): the intercostal muscles lie in three layers, but no book puts the levatores costarum in one of them
        't_thorax': [
            E('m_thoracic_wall', 'Muscles of the thoracic wall',
              kids=['external_intercostals', 'internal_intercostals', 'innermost_intercostals', 'subcostales', 'transversus_thoracis',
                    'levatores_costarum']),
            'diaphragm',
        ],
    },
    'back_muscles': {
        # TeachMeAnatomy: superficial ("trapezius, latissimus dorsi, levator scapulae and the rhomboids"), intermediate ("serratus posterior
        # superior and serratus posterior inferior") and deep or intrinsic back muscles; the same in Wikipedia ("Human back") and
        # StatPearls. The groups of the deep muscles: Kenhub, StatPearls (spinotransverse or splenius, erector spinae, transversospinales,
        # segmental)
        't_back': [
            E('m_back_superficial', 'Superficial back muscles',
              kids=['trapezius', 'latissimus_dorsi', 'levator_scapulae', 'rhomboid_major', 'rhomboid_minor']),
            E('m_back_intermediate', 'Intermediate back muscles', kids=['serratus_posterior_superior', 'serratus_posterior_inferior']),
            E('m_back_deep', 'Deep (intrinsic) back muscles', kids=[
                E('m_splenius', 'Splenius muscles', kids=['splenius_capitis', 'splenius_cervicis']),
                E('m_erector_spinae', 'Erector spinae', kids=['iliocostalis', 'longissimus', 'spinalis']),
                E('m_transversospinales', 'Transversospinales', kids=['semispinalis', 'multifidus', 'rotatores']),
                E('m_segmental', 'Segmental muscles', kids=['interspinales', 'intertransversarii']),
            ]),
        ],
    },
    'upper_limb_muscles': {
        # TeachMeAnatomy, "The muscles of the pectoral region": pectoralis major, pectoralis minor, serratus anterior, subclavius; Gray 1918,
        # "The muscles connecting the upper extremity to the anterior and lateral thoracic walls": the same four
        'm_shoulder': [
            E('m_axilla_ant', 'Muscles of the pectoral region', find=['Muscles of the anterior wall of the axilla'],
              kids=['pectoralis_major', 'pectoralis_minor', 'subclavius', 'serratus_anterior']),
            E('m_shoulder', None),
        ],
        'm_forearm': [
            E('m_forearm_ant_superficial', None),
            # TeachMeAnatomy, "The anterior compartment of the forearm": superficial, intermediate and deep compartments
            E('m_forearm_ant_middle', 'Anterior forearm: intermediate layer', find=['Anterior forearm: middle layer']),
            E('m_forearm_ant_deep', None),
            # TeachMeAnatomy, "The posterior compartment of the forearm": seven superficial muscles (brachioradialis, extensor carpi radialis
            # longus and brevis, extensor digitorum, extensor digiti minimi, extensor carpi ulnaris, anconeus) and five deep ones (supinator,
            # abductor pollicis longus, extensor pollicis brevis, extensor pollicis longus, extensor indicis); the same two groups in Kenhub
            E('m_forearm_post_superficial', 'Posterior forearm: superficial layer',
              kids=['brachioradialis', 'extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_digitorum',
                    'extensor_digiti_minimi', 'extensor_carpi_ulnaris', 'anconeus']),
            E('m_forearm_post_deep', 'Posterior forearm: deep layer',
              kids=['supinator', 'abductor_pollicis_longus', 'extensor_pollicis_brevis', 'extensor_pollicis_longus', 'extensor_indicis']),
        ],
        # Gray 1918, "The muscles of the hand": lateral volar, medial volar and "the intermediate muscles" (lumbricales, interossei);
        # OpenStax 11.5: thenar, hypothenar and "the intermediate muscles"
        'm_hand': [
            'palmar_aponeurosis', 'flexor_retinaculum_hand', E('m_thenar', None), E('m_hypothenar', None),
            E('m_hand_middle', 'Intermediate muscles of the hand', find=['Muscles of the central compartment']),
        ],
    },
}

# A view with a list of its own that shows the groups of one of these packs: view -> (pack, {its region: the pack's region})
VIEWS = {
    'arm_muscles_view': ('upper_limb_muscles', {'shoulder': 'm_shoulder', 'forearm': 'm_forearm', 'hand': 'm_hand'}),
}

# What a pack holds of its groups beside the list. TRUNK (tools/trunk_muscles): a card, an entity with its members, an entry of
# content/index.json and of tools/latin_names/manual.json, and the parts of each group in motions.json for the group's Play
# (tools/motions/groups.py). PLAIN (tools/arm_muscles): this tool writes the names on the group's card alone; its Play is the
# Vietnamese group's. The other two, head and neck: a card with the sentence of its members
TRUNK = ('thorax_muscles', 'back_muscles', 'pelvic_muscles')
PLAIN = ('upper_limb_muscles',)
