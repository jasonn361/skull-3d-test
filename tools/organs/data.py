"""The chest organs' systems, names, groups, facts and relations (tools/organs/build_content.py writes the content
from this; tools/organs/landmarks.py holds the landmarks).

Names and groups follow the VTT lecture (Bài giảng Giải phẫu, ĐH Võ Trường Toản, 2026): chapter VII (tim, p.151-167),
chapter VIII (khí quản p.195, phổi p.197, màng phổi p.205) and chapter IX (thực quản p.218). VTT has no section on the
thymus; its name and place follow the Y Hà Nội lessons. A group carries VTT's section title as it stands; a section
that holds one part alone is that part's own row (coordinator, 2026-12-22). The trachea and the oesophagus are split
at the neck border (person, 2026-12-22): the neck parts are layers of the head and neck region.

Every fact names two sources or more that say it (content/sources.json ids). Nothing here is copied text."""
from pieces import PIECES

# ---------------------------------------------------------------- body systems
# Each body system is a layer with a switch of its own (person, 2026-12-23: "Split them into different systems please"),
# named after the textbook's chapter (the names: content/layers.json): VTT VII "Hệ tim mạch" (the heart, its sac and the
# vessels), VIII "Hệ hô hấp" (trachea, bronchi, lungs, pleura), IX "Hệ tiêu hóa" (oesophagus). The thymus, which VTT has
# no section for, stands in the lymphatic system: so Y Hà Nội ("Tim và hệ bạch huyết", 1.3) and TA98 (A13) have it.
# A member region holds one system of one region (pieces.py says which piece goes where); a later organ of the belly, the
# pelvis or the head joins its system the same way: a member of its region with that system's layer.
MEMBERS = {
    'thorax_heart': {'layer': 'vessel', 'label': {'vi': 'Tim', 'en': 'Heart'}, 'textbook': 'VTT 7.2.1 (tim)'},
    'thorax_lymphatic': {'layer': 'lymphatic', 'label': {'vi': 'Hệ bạch huyết ở lồng ngực', 'en': 'Lymphatic system of the thorax'},
                         'textbook': 'Y Hà Nội, Tim và hệ bạch huyết (tuyến ức); TA98 A13'},
    'thorax_respiratory': {'layer': 'respiratory', 'label': {'vi': 'Hệ hô hấp ở lồng ngực', 'en': 'Respiratory system of the thorax'},
                           'textbook': 'VTT 8.2.4 (khí quản), 8.2.5 (phổi) and 8.2.6 (màng phổi)'},
    'thorax_digestive': {'layer': 'digestive', 'label': {'vi': 'Hệ tiêu hóa ở lồng ngực', 'en': 'Digestive system of the thorax'},
                         'textbook': 'VTT 9.2.5 (thực quản)'},
    'neck_respiratory': {'layer': 'respiratory', 'label': {'vi': 'Hệ hô hấp ở cổ', 'en': 'Respiratory system of the neck'},
                         'textbook': 'VTT 8.2.4 (khí quản: phần cổ); the split at the neck border after Y Hà Nội'},
    'neck_digestive': {'layer': 'digestive', 'label': {'vi': 'Hệ tiêu hóa ở cổ', 'en': 'Digestive system of the neck'},
                       'textbook': 'VTT 9.2.5 (thực quản); the split at the neck border after Y Hà Nội'},
}
# the place a member's pieces are built at (pieces.py PLACE): its region, and where the members go in the registry
PLACES = {
    'thorax': {'bone_region': 'thorax', 'group': 'trunk', 'region_node': ('o_thorax', {'vi': 'Ngực', 'en': 'Thorax'}),
               'after': ('thorax_muscles', 'thorax_ligaments', 'thorax_nerves', 'thorax')},
    'neck': {'bone_region': 'skull', 'group': 'head', 'region_node': ('o_neck', {'vi': 'Cổ', 'en': 'Neck'}),
             'after': ('larynx_ligaments', 'larynx_cartilages', 'neck_muscles')},
}
# the member an entity belongs to (a pair's two pieces are one entity: organ.pleura)
MEMBER = {}
for _pid, _m, *_ in PIECES:
    MEMBER[_pid[:-2] if _pid[-2:] in ('_r', '_l') else _pid] = _m

# ---------------------------------------------------------------- sources
T = 'teachmeanatomy'
W = 'wikipedia'
Y = 'testyhoc.vn'
SOURCES = [
    {'id': 'tma-heart-chambers', 'title': 'The Chambers of the Heart (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/heart/atria-ventricles/'},
    {'id': 'tma-heart-valves', 'title': 'The Valves of the Heart (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/heart/heart-valves/'},
    {'id': 'tma-heart-surfaces', 'title': 'The Surfaces and Borders of the Heart (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/heart/borders-sinuses-sulci/'},
    {'id': 'tma-heart-conducting-system', 'title': 'The Conducting System of the Heart (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/heart/conducting-system/'},
    {'id': 'tma-pericardium', 'title': 'The Pericardium (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/heart/pericardium/'},
    {'id': 'tma-tracheobronchial-tree', 'title': 'The Tracheobronchial Tree (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/tracheobronchial-tree/'},
    {'id': 'tma-lungs', 'title': 'The Lungs (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/lungs/'},
    {'id': 'tma-pleurae', 'title': 'The Pleurae (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/pleurae/'},
    {'id': 'tma-thymus', 'title': 'The Thymus Gland (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/thorax/organs/thymus/'},
    {'id': 'tma-oesophagus', 'title': 'The Oesophagus (TeachMeAnatomy)', 'publisher': T, 'url': 'https://teachmeanatomy.info/abdomen/gi-tract/oesophagus/'},
    {'id': 'wp-atrium-heart', 'title': 'Atrium (heart) (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Atrium_(heart)'},
    {'id': 'wp-ventricle-heart', 'title': 'Ventricle (heart) (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Ventricle_(heart)'},
    {'id': 'wp-heart-valve', 'title': 'Heart valve (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Heart_valve'},
    {'id': 'wp-tricuspid-valve', 'title': 'Tricuspid valve (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Tricuspid_valve'},
    {'id': 'wp-mitral-valve', 'title': 'Mitral valve (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Mitral_valve'},
    {'id': 'wp-pulmonary-valve', 'title': 'Pulmonary valve (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Pulmonary_valve'},
    {'id': 'wp-aortic-valve', 'title': 'Aortic valve (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Aortic_valve'},
    {'id': 'wp-pericardium', 'title': 'Pericardium (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Pericardium'},
    {'id': 'wp-trachea', 'title': 'Trachea (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Trachea'},
    {'id': 'wp-bronchus', 'title': 'Bronchus (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Bronchus'},
    {'id': 'wp-lung', 'title': 'Lung (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Lung'},
    {'id': 'wp-pleura', 'title': 'Pleura (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Pleura'},
    {'id': 'wp-esophagus', 'title': 'Esophagus (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Esophagus'},
    {'id': 'wp-thymus', 'title': 'Thymus (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Thymus'},
    {'id': 'yhn-tim-he-bach-huyet', 'title': 'Tim và hệ bạch huyết (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/tim-va-he-bach-huyet-giai-phau-y-ha-noi', 'lang': 'vi'},
    {'id': 'yhn-phe-quan-phoi', 'title': 'Phế quản chính, cuống phổi và phổi (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/phe-quan-chinh-cuong-phoi-va-phoi-giai-phau-y-ha-noi', 'lang': 'vi'},
    {'id': 'yhn-thanh-quan-khi-quan', 'title': 'Thanh quản, khí quản, tuyến giáp và tuyến cận giáp (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/thanh-quan-khi-quan-tuyen-giap-va-tuyen-can-giap', 'lang': 'vi'},
    {'id': 'yhn-mieng-thuc-quan', 'title': 'Miệng và thực quản (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/mieng-va-thuc-quan-giai-phau-y-ha-noi', 'lang': 'vi'},
    {'id': 'yhn-trung-that', 'title': 'Trung thất (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/trung-that-giai-phau-y-ha-noi', 'lang': 'vi'},
    {'id': 'yhn-he-noi-tiet', 'title': 'Hệ nội tiết (Giải phẫu Y Hà Nội)', 'publisher': Y, 'url': 'https://testyhoc.vn/he-noi-tiet-giai-phau-y-ha-noi', 'lang': 'vi'},
]
VTT = 'vtt-bai-giang-giai-phau-2026'
CH, VA, SU, CO, PE = 'tma-heart-chambers', 'tma-heart-valves', 'tma-heart-surfaces', 'tma-heart-conducting-system', 'tma-pericardium'
TB, LU, PL, TH, OE = 'tma-tracheobronchial-tree', 'tma-lungs', 'tma-pleurae', 'tma-thymus', 'tma-oesophagus'
YT, YP, YK, YO, YM, YN = ('yhn-tim-he-bach-huyet', 'yhn-phe-quan-phoi', 'yhn-thanh-quan-khi-quan', 'yhn-mieng-thuc-quan',
                          'yhn-trung-that', 'yhn-he-noi-tiet')

# ---------------------------------------------------------------- names
# entity: (vi, [còn gọi], en, [English alternates], Latin)
NAMES = {
    'organ.right_ventricle': ('tâm thất phải', [], 'right ventricle', [], 'ventriculus dexter'),
    'organ.left_ventricle': ('tâm thất trái', [], 'left ventricle', [], 'ventriculus sinister'),
    'organ.right_atrium': ('tâm nhĩ phải', [], 'right atrium', [], 'atrium dextrum'),
    'organ.left_atrium': ('tâm nhĩ trái', [], 'left atrium', [], 'atrium sinistrum'),
    'organ.tricuspid_valve': ('van ba lá', ['van nhĩ thất phải'], 'tricuspid valve', ['right atrioventricular valve'], 'valva atrioventricularis dextra'),
    'organ.pulmonary_valve': ('van thân động mạch phổi', ['van động mạch phổi'], 'pulmonary valve', [], 'valva trunci pulmonalis'),
    'organ.mitral_valve': ('van hai lá', ['van nhĩ thất trái'], 'mitral valve', ['left atrioventricular valve', 'bicuspid valve'], 'valva atrioventricularis sinistra'),
    'organ.aortic_valve': ('van động mạch chủ', [], 'aortic valve', [], 'valva aortae'),
    'organ.pericardium': ('ngoại tâm mạc', ['màng ngoài tim'], 'pericardium', [], 'pericardium'),
    'organ.trachea_thoracic': ('phần ngực của khí quản', [], 'thoracic part of the trachea', [], 'pars thoracica'),
    'organ.right_lung_superior_lobe': ('thùy trên phổi phải', [], 'superior lobe of the right lung', ['upper lobe of the right lung'], 'lobus superior pulmonis dextri'),
    'organ.right_lung_middle_lobe': ('thùy giữa phổi phải', [], 'middle lobe of the right lung', [], 'lobus medius pulmonis dextri'),
    'organ.right_lung_inferior_lobe': ('thùy dưới phổi phải', [], 'inferior lobe of the right lung', ['lower lobe of the right lung'], 'lobus inferior pulmonis dextri'),
    'organ.left_lung_superior_lobe': ('thùy trên phổi trái', [], 'superior lobe of the left lung', ['upper lobe of the left lung'], 'lobus superior pulmonis sinistri'),
    'organ.left_lung_inferior_lobe': ('thùy dưới phổi trái', [], 'inferior lobe of the left lung', ['lower lobe of the left lung'], 'lobus inferior pulmonis sinistri'),
    'organ.right_main_bronchus': ('phế quản chính phải', [], 'right main bronchus', ['right primary bronchus'], 'bronchus principalis dexter'),
    'organ.right_superior_lobar_bronchus': ('phế quản thùy trên phải', [], 'right superior lobar bronchus', [], 'bronchus lobaris superior dexter'),
    'organ.right_middle_lobar_bronchus': ('phế quản thùy giữa phải', [], 'right middle lobar bronchus', [], 'bronchus lobaris medius'),
    'organ.right_inferior_lobar_bronchus': ('phế quản thùy dưới phải', [], 'right inferior lobar bronchus', [], 'bronchus lobaris inferior dexter'),
    'organ.left_main_bronchus': ('phế quản chính trái', [], 'left main bronchus', ['left primary bronchus'], 'bronchus principalis sinister'),
    'organ.left_superior_lobar_bronchus': ('phế quản thùy trên trái', [], 'left superior lobar bronchus', [], 'bronchus lobaris superior sinister'),
    'organ.left_inferior_lobar_bronchus': ('phế quản thùy dưới trái', [], 'left inferior lobar bronchus', [], 'bronchus lobaris inferior sinister'),
    'organ.pleura': ('màng phổi', [], 'pleura', [], 'pleura'),
    'organ.oesophagus_thoracic': ('phần ngực của thực quản', [], 'thoracic part of the oesophagus', [], 'pars thoracica'),
    'organ.thymus': ('tuyến ức', [], 'thymus', [], 'thymus'),
    'organ.trachea_cervical': ('phần cổ của khí quản', [], 'cervical part of the trachea', [], 'pars cervicalis'),
    'organ.oesophagus_cervical': ('phần cổ của thực quản', [], 'cervical part of the oesophagus', [], 'pars cervicalis'),
}

# ---------------------------------------------------------------- sides
# the "Side" row of a card: a lung's lobes and the bronchi lie on one side of the body; the trachea, the oesophagus and the
# thymus on the midline (no entry). The heart and its sac lie across the midline, more of it on the left, whatever the
# "right" and "left" in the names of its chambers say: no side is given for them
NO_SIDE = ['organ.right_ventricle', 'organ.left_ventricle', 'organ.right_atrium', 'organ.left_atrium', 'organ.tricuspid_valve',
           'organ.pulmonary_valve', 'organ.mitral_valve', 'organ.aortic_valve', 'organ.pericardium']


# the sacs over the lungs and the heart: the page opens without them, one switch in the layer row puts them on (manifest "sac")
SACS = ['organ.pleura', 'organ.pericardium']


def side_of(entity):
    """'R' or 'L' for an organ of one side, 'none' for one without a side, None for one on the midline"""
    if entity in NO_SIDE:
        return 'none'
    word = entity.split('.')[1].split('_')[0]
    return {'right': 'R', 'left': 'L'}.get(word)


# ---------------------------------------------------------------- groups (VTT's section titles)
# (group id, vi, en, Latin or None, children: group ids or entities). The group "tim" holds the heart's own vessels too: they
# are the member heart_vessels (tools/vessels/data_heart.py), whose tree has a group of the same id (js/joined.js)
GROUPS = [
    ('o_heart', 'tim', 'heart', 'cor', ['o_ventricles', 'o_atria', 'o_valve_orifices', 'organ.pericardium']),
    ('o_ventricles', 'các tâm thất', 'ventricles', 'ventriculi cordis', ['organ.right_ventricle', 'organ.left_ventricle']),
    ('o_atria', 'các tâm nhĩ', 'atria', 'atria cordis', ['organ.right_atrium', 'organ.left_atrium']),
    ('o_valve_orifices', 'các lỗ van tim', 'valve orifices of the heart', None,
     ['organ.tricuspid_valve', 'organ.pulmonary_valve', 'organ.mitral_valve', 'organ.aortic_valve']),
    ('o_lungs', 'phổi', 'lungs', 'pulmones', ['o_right_lung', 'o_left_lung', 'o_bronchial_tree']),
    ('o_right_lung', 'phổi phải', 'right lung', 'pulmo dexter',
     ['organ.right_lung_superior_lobe', 'organ.right_lung_middle_lobe', 'organ.right_lung_inferior_lobe']),
    ('o_left_lung', 'phổi trái', 'left lung', 'pulmo sinister', ['organ.left_lung_superior_lobe', 'organ.left_lung_inferior_lobe']),
    ('o_bronchial_tree', 'cây phế quản', 'bronchial tree', 'arbor bronchialis', ['o_right_bronchi', 'o_left_bronchi']),
    ('o_right_bronchi', 'phế quản chính phải', 'right main bronchus', None,
     ['organ.right_main_bronchus', 'organ.right_superior_lobar_bronchus', 'organ.right_middle_lobar_bronchus', 'organ.right_inferior_lobar_bronchus']),
    ('o_left_bronchi', 'phế quản chính trái', 'left main bronchus', None,
     ['organ.left_main_bronchus', 'organ.left_superior_lobar_bronchus', 'organ.left_inferior_lobar_bronchus']),
]
# the rows of each member's layer, in the textbook's order (a group id or an entity)
TOP = {
    'thorax_heart': ['o_heart'],
    'thorax_lymphatic': ['organ.thymus'],
    'thorax_respiratory': ['organ.trachea_thoracic', 'o_lungs', 'organ.pleura'],
    'thorax_digestive': ['organ.oesophagus_thoracic'],
    'neck_respiratory': ['organ.trachea_cervical'],
    'neck_digestive': ['organ.oesophagus_cervical'],
}


def F(vi, en, *sources, depth='core'):
    return (vi, en, list(sources), depth)


# ---------------------------------------------------------------- what each organ does (the info block; kind "function")
FUNCTION = {
    'organ.right_atrium': F(
        'Tâm nhĩ phải nhận máu ít oxy từ tĩnh mạch chủ trên, tĩnh mạch chủ dưới và xoang tĩnh mạch vành, rồi đẩy máu qua lỗ nhĩ thất phải (có van ba lá) xuống tâm thất phải.',
        'The right atrium receives oxygen-poor blood from the superior vena cava, the inferior vena cava and the coronary sinus, and passes it through the right atrioventricular orifice (guarded by the tricuspid valve) into the right ventricle.',
        CH, 'wp-atrium-heart'),
    'organ.left_atrium': F(
        'Tâm nhĩ trái nhận máu giàu oxy từ bốn tĩnh mạch phổi, rồi đẩy máu qua lỗ nhĩ thất trái (có van hai lá) xuống tâm thất trái.',
        'The left atrium receives oxygen-rich blood from the four pulmonary veins and passes it through the left atrioventricular orifice (guarded by the mitral valve) into the left ventricle.',
        CH, 'wp-atrium-heart', VTT),
    'organ.right_ventricle': F(
        'Tâm thất phải nhận máu từ tâm nhĩ phải rồi bơm máu qua lỗ thân động mạch phổi (có van thân động mạch phổi) vào thân động mạch phổi để đưa máu lên phổi.',
        'The right ventricle receives blood from the right atrium and pumps it through the opening of the pulmonary trunk (guarded by the pulmonary valve) into the pulmonary trunk, which carries it to the lungs.',
        CH, 'wp-ventricle-heart'),
    'organ.left_ventricle': F(
        'Tâm thất trái nhận máu giàu oxy từ tâm nhĩ trái rồi bơm máu qua lỗ động mạch chủ (có van động mạch chủ) vào động mạch chủ để đưa máu đi nuôi cơ thể.',
        'The left ventricle receives oxygen-rich blood from the left atrium and pumps it through the aortic orifice (guarded by the aortic valve) into the aorta, which distributes it to the body.',
        CH, 'wp-ventricle-heart'),
    'organ.tricuspid_valve': F(
        'Van ba lá đậy lỗ nhĩ thất phải: van mở cho máu từ tâm nhĩ phải xuống tâm thất phải và đóng lại khi tâm thất co, ngăn máu trào ngược lên tâm nhĩ phải.',
        'The tricuspid valve guards the right atrioventricular orifice: it opens to allow blood to pass from the right atrium into the right ventricle and closes when the ventricle contracts, preventing blood from flowing back into the right atrium.',
        'wp-tricuspid-valve', VA, 'wp-heart-valve'),
    'organ.mitral_valve': F(
        'Van hai lá đậy lỗ nhĩ thất trái: van mở cho máu từ tâm nhĩ trái xuống tâm thất trái và đóng lại khi tâm thất co, ngăn máu trào ngược lên tâm nhĩ trái.',
        'The mitral valve guards the left atrioventricular orifice: it opens to allow blood to pass from the left atrium into the left ventricle and closes when the ventricle contracts, preventing blood from flowing back into the left atrium.',
        'wp-mitral-valve', VA, 'wp-heart-valve'),
    'organ.pulmonary_valve': F(
        'Van thân động mạch phổi nằm ở lỗ thân động mạch phổi, giữa tâm thất phải và thân động mạch phổi: van mở khi tâm thất phải co và đóng lại khi tâm thất giãn, ngăn máu chảy ngược về tâm thất.',
        'The pulmonary valve lies at the opening of the pulmonary trunk, between the right ventricle and the pulmonary trunk: it opens when the right ventricle contracts and closes when the ventricle relaxes, preventing blood from flowing back into the ventricle.',
        'wp-pulmonary-valve', VA, 'wp-heart-valve'),
    'organ.aortic_valve': F(
        'Van động mạch chủ nằm ở lỗ động mạch chủ, giữa tâm thất trái và động mạch chủ lên: van mở khi tâm thất trái co và đóng lại khi tâm thất giãn, ngăn máu chảy ngược về tâm thất.',
        'The aortic valve lies at the aortic orifice, between the left ventricle and the ascending aorta: it opens when the left ventricle contracts and closes when the ventricle relaxes, preventing blood from flowing back into the ventricle.',
        'wp-aortic-valve', VA, 'wp-heart-valve'),
    'organ.pericardium': F(
        'Ngoại tâm mạc là túi sợi và thanh mạc bao quanh tim và gốc các mạch máu lớn; túi này giữ tim tại chỗ trong trung thất và ngăn tim giãn quá mức, còn lớp dịch mỏng bên trong làm giảm ma sát khi tim co bóp.',
        'The pericardium is a fibroserous sac that encloses the heart and the roots of the great vessels; it holds the heart in place in the mediastinum and prevents its overdistension, and the thin film of fluid inside it reduces friction as the heart beats.',
        PE, 'wp-pericardium'),
    'organ.trachea_thoracic': F(
        'Khí quản là ống dẫn khí nối thanh quản với hai phế quản chính; phần ngực của khí quản đi trong trung thất trên và tận cùng bằng cách chia đôi thành phế quản chính phải và phế quản chính trái.',
        'The trachea is the airway that connects the larynx with the two main bronchi; its thoracic part runs through the superior mediastinum and ends by dividing into the right and left main bronchi.',
        TB, 'wp-trachea'),
    'organ.trachea_cervical': F(
        'Khí quản là ống dẫn khí nối thanh quản với hai phế quản chính; phần cổ của khí quản bắt đầu ở bờ dưới sụn nhẫn, ngang mức đốt sống cổ VI.',
        'The trachea is the airway that connects the larynx with the two main bronchi; its cervical part begins at the inferior border of the cricoid cartilage, at the level of the sixth cervical vertebra.',
        'wp-trachea', TB, VTT),
    'organ.right_main_bronchus': F(
        'Phế quản chính phải dẫn khí từ khí quản vào phổi phải; phế quản này ngắn hơn, rộng hơn và dốc hơn phế quản chính trái.',
        'The right main bronchus carries air from the trachea to the right lung; it is shorter, wider and more vertical than the left main bronchus.',
        TB, 'wp-bronchus'),
    'organ.left_main_bronchus': F(
        'Phế quản chính trái dẫn khí từ khí quản vào phổi trái; phế quản này dài hơn, hẹp hơn và nằm ngang hơn phế quản chính phải.',
        'The left main bronchus carries air from the trachea to the left lung; it is longer, narrower and less vertical than the right main bronchus.',
        TB, 'wp-bronchus'),
    'organ.pleura': F(
        'Màng phổi là thanh mạc gồm hai lá: màng phổi tạng phủ sát mặt ngoài của phổi và lách vào các khe gian thùy, màng phổi thành lót mặt trong thành ngực, phủ cơ hoành và trung thất. Giữa hai lá là ổ màng phổi, chứa một lớp dịch mỏng giúp hai lá trượt lên nhau khi thở.',
        'The pleura is a serous membrane with two layers: the visceral pleura covers the lung and extends into its fissures, and the parietal pleura lines the internal surface of the thoracic wall and covers the diaphragm and the mediastinum. Between them is the pleural cavity, whose thin film of fluid allows the two layers to glide over each other during breathing.',
        PL, 'wp-pleura'),
    'organ.oesophagus_thoracic': F(
        'Thực quản là ống cơ đưa thức ăn từ hầu xuống dạ dày nhờ các sóng nhu động; phần ngực của thực quản đi xuống trong trung thất, sau khí quản và tim, rồi chui qua cơ hoành ngang mức đốt sống ngực X.',
        'The oesophagus is a muscular tube that carries food from the pharynx to the stomach by waves of peristalsis; its thoracic part descends through the mediastinum behind the trachea and the heart and passes through the diaphragm at the level of the tenth thoracic vertebra.',
        OE, 'wp-esophagus'),
    'organ.oesophagus_cervical': F(
        'Thực quản là ống cơ đưa thức ăn từ hầu xuống dạ dày nhờ các sóng nhu động; phần cổ của thực quản tiếp theo hầu ở ngang mức sụn nhẫn (đốt sống cổ VI) và nằm sau khí quản.',
        'The oesophagus is a muscular tube that carries food from the pharynx to the stomach by waves of peristalsis; its cervical part is continuous with the pharynx at the level of the cricoid cartilage (sixth cervical vertebra) and lies behind the trachea.',
        OE, 'wp-esophagus', VTT),
    'organ.thymus': F(
        'Tuyến ức là cơ quan bạch huyết, nơi các tế bào lympho T trưởng thành; tuyến lớn dần cho đến tuổi dậy thì, sau đó teo dần và được thay bằng mô mỡ.',
        'The thymus is a lymphoid organ in which T lymphocytes mature; it grows until puberty, then gradually involutes and is replaced by adipose tissue.',
        'wp-thymus', TH, YN, YM),
}
# a lobar bronchus and a lobe say the same thing of each lobe: (bronchus, lobe, its main bronchus, side, lobes on that side)
LOBES = [
    ('organ.right_superior_lobar_bronchus', 'organ.right_lung_superior_lobe', 'organ.right_main_bronchus', 'phải', 'right', ('ba', 'three')),
    ('organ.right_middle_lobar_bronchus', 'organ.right_lung_middle_lobe', 'organ.right_main_bronchus', 'phải', 'right', ('ba', 'three')),
    ('organ.right_inferior_lobar_bronchus', 'organ.right_lung_inferior_lobe', 'organ.right_main_bronchus', 'phải', 'right', ('ba', 'three')),
    ('organ.left_superior_lobar_bronchus', 'organ.left_lung_superior_lobe', 'organ.left_main_bronchus', 'trái', 'left', ('hai', 'two')),
    ('organ.left_inferior_lobar_bronchus', 'organ.left_lung_inferior_lobe', 'organ.left_main_bronchus', 'trái', 'left', ('hai', 'two')),
]


def cap(s):
    return s[0].upper() + s[1:]


for _b, _l, _m, _svi, _sen, (_nvi, _nen) in LOBES:
    _bvi, _ben = NAMES[_b][0], NAMES[_b][2]
    _lvi, _len = NAMES[_l][0], NAMES[_l][2]
    _mvi, _men = NAMES[_m][0], NAMES[_m][2]
    FUNCTION[_b] = F(f'{cap(_bvi)} là nhánh của {_mvi}, dẫn khí cho {_lvi}.',
                     f'The {_ben} is a branch of the {_men} and carries air to the {_len}.', 'wp-bronchus', TB)
    FUNCTION[_l] = F(f'{cap(_lvi)} là một trong {_nvi} thùy của phổi {_svi}; sự trao đổi khí diễn ra trong các phế nang của thùy này: oxy đi vào máu, carbon dioxide đi ra khỏi máu.',
                     f'The {_len} is one of the {_nen} lobes of the {_sen} lung; gas exchange takes place in its alveoli: oxygen passes into the blood and carbon dioxide out of it.',
                     'wp-lung', LU)

# ---------------------------------------------------------------- more lines on the cards (kind "identity")
# entity: [(key, vi, en, sources, depth)]
MORE = {
    'organ.left_ventricle': [('wall', *F(
        'Thành tâm thất trái dày hơn thành tâm thất phải.',
        'The wall of the left ventricle is thicker than that of the right ventricle.', VTT, YT, CH, 'wp-ventricle-heart'))],
    'organ.tricuspid_valve': [('cusps', *F(
        'Van ba lá có ba lá van: lá trước, lá sau và lá vách.',
        'The tricuspid valve has three leaflets: anterior, posterior and septal.', VTT, VA))],
    'organ.mitral_valve': [('cusps', *F(
        'Van hai lá có hai lá van: lá trước và lá sau.',
        'The mitral valve has two leaflets: anterior and posterior.', VTT, VA))],
    'organ.pulmonary_valve': [('cusps', *F(
        'Van thân động mạch phổi gồm ba van bán nguyệt: trước, phải và trái.',
        'The pulmonary valve consists of three semilunar cusps: anterior, right and left.', VTT, VA))],
    'organ.aortic_valve': [('cusps', *F(
        'Van động mạch chủ gồm ba van bán nguyệt: sau, phải và trái.',
        'The aortic valve consists of three semilunar cusps: posterior, right and left.', VTT, VA))],
    'organ.right_lung_superior_lobe': [('fissures', *F(
        'Khe ngang ngăn cách thùy trên với thùy giữa; khe chếch ngăn cách thùy trên với thùy dưới.',
        'The horizontal fissure separates the superior lobe from the middle lobe; the oblique fissure separates the superior lobe from the inferior lobe.', 'wp-lung', LU))],
    'organ.right_lung_middle_lobe': [('fissures', *F(
        'Khe ngang ngăn cách thùy giữa với thùy trên; khe chếch ngăn cách thùy giữa với thùy dưới.',
        'The horizontal fissure separates the middle lobe from the superior lobe; the oblique fissure separates the middle lobe from the inferior lobe.', 'wp-lung', LU))],
    'organ.right_lung_inferior_lobe': [('fissures', *F(
        'Khe chếch ngăn cách thùy dưới với thùy giữa và thùy trên.',
        'The oblique fissure separates the inferior lobe from the middle and superior lobes.', 'wp-lung', LU))],
    'organ.left_lung_superior_lobe': [('fissures', *F(
        'Khe chếch ngăn cách thùy trên với thùy dưới của phổi trái.',
        'The oblique fissure separates the superior lobe of the left lung from the inferior lobe.', 'wp-lung', LU))],
    'organ.left_lung_inferior_lobe': [('fissures', *F(
        'Khe chếch ngăn cách thùy dưới với thùy trên của phổi trái.',
        'The oblique fissure separates the inferior lobe of the left lung from the superior lobe.', 'wp-lung', LU))],
}

# ---------------------------------------------------------------- the textbook headings' cards (kind "identity")
GROUP_FACTS = {
    'o_heart': F('Tim có bốn buồng: hai tâm nhĩ nhận máu về tim và hai tâm thất bơm máu vào động mạch chủ và thân động mạch phổi.',
                 'The heart has four chambers: two atria that receive the blood returning to the heart and two ventricles that pump it into the aorta and the pulmonary trunk.',
                 CH, 'wp-atrium-heart', 'wp-ventricle-heart'),
    'o_ventricles': F('Các tâm thất nhận máu từ các tâm nhĩ và bơm máu vào các động mạch lớn: tâm thất trái vào động mạch chủ, tâm thất phải vào thân động mạch phổi.',
                      'The ventricles receive blood from the atria and pump it into the great arteries: the left ventricle into the aorta, the right ventricle into the pulmonary trunk.',
                      CH, 'wp-ventricle-heart'),
    'o_atria': F('Các tâm nhĩ nhận máu trở về tim rồi đẩy máu xuống các tâm thất.',
                 'The atria receive the blood returning to the heart and pass it on to the ventricles.', CH, 'wp-atrium-heart'),
    'o_valve_orifices': F('Tim có bốn van bảo đảm cho máu chỉ chảy theo một chiều: hai van nhĩ thất (van ba lá, van hai lá) và hai van ở gốc động mạch (van thân động mạch phổi, van động mạch chủ).',
                          'The heart has four valves that keep blood flowing in one direction only: two atrioventricular valves (tricuspid and mitral) and two valves at the roots of the arteries (pulmonary and aortic).',
                          VA, 'wp-heart-valve'),
    'o_lungs': F('Phổi phải có ba thùy và phổi trái có hai thùy.', 'The right lung has three lobes and the left lung has two.', LU, 'wp-lung', VTT),
    'o_right_lung': F('Phổi phải có ba thùy: thùy trên, thùy giữa và thùy dưới, ngăn cách nhau bởi khe ngang và khe chếch.',
                      'The right lung has three lobes, superior, middle and inferior, separated by the horizontal and oblique fissures.', LU, 'wp-lung'),
    'o_left_lung': F('Phổi trái có hai thùy: thùy trên và thùy dưới, ngăn cách nhau bởi khe chếch.',
                     'The left lung has two lobes, superior and inferior, separated by the oblique fissure.', LU, 'wp-lung'),
    'o_bronchial_tree': F('Mỗi phế quản chính chia thành các phế quản thùy, mỗi phế quản thùy lại chia thành các phế quản phân thùy.',
                          'Each main bronchus divides into lobar bronchi, and each lobar bronchus divides into segmental bronchi.', 'wp-bronchus', TB),
    'o_right_bronchi': F('Phế quản chính phải chia thành ba phế quản thùy: trên, giữa và dưới.',
                         'The right main bronchus divides into three lobar bronchi: superior, middle and inferior.', 'wp-bronchus', TB, VTT),
    'o_left_bronchi': F('Phế quản chính trái chia thành hai phế quản thùy: trên và dưới.',
                        'The left main bronchus divides into two lobar bronchi: superior and inferior.', 'wp-bronchus', TB, VTT),
}

# ---------------------------------------------------------------- relations between the organs
# organ -> organ (a, type, b): the fact is a's function fact, which says it
LINKS = [(b, 'branch_of', m) for b, _, m, *_ in LOBES] + [
    ('organ.right_main_bronchus', 'branch_of', 'organ.trachea_thoracic'),
    ('organ.left_main_bronchus', 'branch_of', 'organ.trachea_thoracic'),
]
# what lies next to what (type "borders"): (a, b, key, vi, en, sources); b may be a part of another layer
BORDERS = [
    ('organ.left_atrium', 'organ.oesophagus_thoracic', 'oesophagus',
     'Thực quản nằm ngay sau tâm nhĩ trái.', 'The oesophagus lies directly behind the left atrium.', (VTT, 'wp-esophagus')),
    ('organ.trachea_thoracic', 'organ.oesophagus_thoracic', 'oesophagus',
     'Thực quản nằm sau khí quản.', 'The oesophagus lies behind the trachea.', (VTT, OE, 'wp-esophagus')),
    ('organ.trachea_cervical', 'organ.oesophagus_cervical', 'oesophagus',
     'Thực quản nằm sau khí quản.', 'The oesophagus lies behind the trachea.', (VTT, OE, 'wp-esophagus')),
    ('organ.right_atrium', 'organ.right_lung_middle_lobe', 'right_lung',
     'Tâm nhĩ phải áp vào mặt trung thất của phổi phải.', 'The right atrium lies against the mediastinal surface of the right lung.', ('yhn-tim-he-bach-huyet', 'tma-heart-surfaces')),
    ('organ.thymus', 'manubrium', 'sternum',
     'Tuyến ức nằm sau xương ức.', 'The thymus lies behind the sternum.', ('tma-thymus', 'wp-thymus')),
    ('organ.thymus', 'organ.pericardium', 'pericardium',
     'Phần dưới của tuyến ức nằm trước ngoại tâm mạc.', 'The lower part of the thymus lies in front of the pericardium.', ('tma-thymus', 'wp-thymus')),
]


def _of(entity, what='function'):
    """the id of a part's own fact, for RELATED"""
    return f'f.{MEMBER[entity]}.{entity.replace(".", "_")}.{what}'


def _on(landmark, what='identity'):
    """the id of a landmark's fact (tools/organs/landmark_facts.py), for RELATED"""
    return f'f.organ.{landmark}.{what}'


_CHAMBERS = ['organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle']
# what a card's own facts already say about another part: (a, type, b, the fact that says it)
RELATED = [
    ('organ.right_atrium', 'opens_into', 'organ.right_ventricle', _of('organ.right_atrium')),
    ('organ.left_atrium', 'opens_into', 'organ.left_ventricle', _of('organ.left_atrium')),
    ('organ.tricuspid_valve', 'borders', 'organ.right_atrium', _of('organ.tricuspid_valve')),
    ('organ.tricuspid_valve', 'borders', 'organ.right_ventricle', _of('organ.tricuspid_valve')),
    ('organ.mitral_valve', 'borders', 'organ.left_atrium', _of('organ.mitral_valve')),
    ('organ.mitral_valve', 'borders', 'organ.left_ventricle', _of('organ.mitral_valve')),
    ('organ.pulmonary_valve', 'borders', 'organ.right_ventricle', _of('organ.pulmonary_valve')),
    ('organ.aortic_valve', 'borders', 'organ.left_ventricle', _of('organ.aortic_valve')),
    ('organ.right_atrium', 'borders', 'organ.left_atrium', _on('heart.interatrial_sulcus')),
    ('organ.right_ventricle', 'borders', 'organ.left_ventricle', _on('heart.anterior_interventricular_sulcus')),
    ('organ.right_ventricle', 'borders', 'sternum_body', _on('heart.sternocostal_surface')),
    ('organ.right_ventricle', 'borders', 'muscle.diaphragm', _on('heart.diaphragmatic_surface')),
    ('organ.left_ventricle', 'borders', 'muscle.diaphragm', _on('heart.diaphragmatic_surface')),
    ('organ.left_ventricle', 'borders', 'organ.left_lung_superior_lobe', _on('heart.left_pulmonary_surface')),
    *[('organ.pericardium', 'wraps', c, _of('organ.pericardium')) for c in _CHAMBERS],
    ('organ.pericardium', 'borders', 'muscle.diaphragm', _on('pericardium.fibrous_pericardium')),
    *[('organ.pleura', 'wraps', lobe, _of('organ.pleura')) for _, lobe, *_ in LOBES],
    ('organ.pleura', 'borders', 'muscle.diaphragm', _on('pleura.diaphragmatic')),
    *[(b, 'ventilates', lobe, _of(b)) for b, lobe, *_ in LOBES],
    ('organ.right_lung_superior_lobe', 'borders', 'organ.right_lung_middle_lobe', _of('organ.right_lung_superior_lobe', 'fissures')),
    ('organ.right_lung_superior_lobe', 'borders', 'organ.right_lung_inferior_lobe', _of('organ.right_lung_superior_lobe', 'fissures')),
    ('organ.right_lung_middle_lobe', 'borders', 'organ.right_lung_inferior_lobe', _of('organ.right_lung_middle_lobe', 'fissures')),
    ('organ.left_lung_superior_lobe', 'borders', 'organ.left_lung_inferior_lobe', _of('organ.left_lung_superior_lobe', 'fissures')),
    ('organ.right_lung_inferior_lobe', 'borders', 'muscle.diaphragm', _on('lung.diaphragmatic_surface')),
    ('organ.left_lung_inferior_lobe', 'borders', 'muscle.diaphragm', _on('lung.diaphragmatic_surface')),
    ('organ.right_lung_inferior_lobe', 'borders', 'organ.oesophagus_thoracic', _on('right_lung.groove_oesophagus')),
    ('organ.oesophagus_thoracic', 'passes_through', 'muscle.diaphragm.oesophageal_hiatus', _on('oesophagus_thoracic.diaphragmatic_constriction')),
    ('organ.oesophagus_thoracic', 'borders', 'organ.left_main_bronchus', _on('oesophagus_thoracic.aortic_constriction')),
]
# the two pieces of a tube split at the neck border: (lower piece, upper piece)
CONTINUES = [('organ.trachea_thoracic', 'organ.trachea_cervical'), ('organ.oesophagus_thoracic', 'organ.oesophagus_cervical')]

# ---------------------------------------------------------------- memory tips
# A tip rests on a real source: a mnemonic the books and study sites pass on (for the page in its own language only: no English
# mnemonic in Vietnamese, neither quoted nor explained, the person's rule of 2026-12-28), or a rule that is only the card's own facts said in a way that sticks. A part with
# neither lists the sources that were searched (build_content.py: the sources of its own facts and TIPS_CHECKED).
SOURCES += [
    {'id': 'kh-heart-valves', 'title': 'Heart valves (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/heart-valves'},
    {'id': 'epomedicine-bronchopulmonary-segments', 'title': 'Bronchopulmonary segments mnemonic (Epomedicine)', 'publisher': 'epomedicine',
     'url': 'https://epomedicine.com/medical-students/bronchopulmonary-segments-mnemonic'},
    {'id': 'wp-t-cell', 'title': 'T cell (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/T_cell'},
]
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'kh-mnemonics']
READER = 'Reader of all Vietnamese tips, 2026-12-29'      # (the sheet and the answers: tools/wording, pass "tips-vi")


def _english(tid, subject, srcs, en, why_en, refers):
    return [{'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
             'origin': {'type': 'circulating-en', 'label': 'International mnemonic', 'sources': [{'ref': s} for s in srcs], 'wording_copied': True},
             'text': {'en': en}, 'why': {'en': why_en}, 'refers_to': refers, 'checked': {'vi_reader': None, 'status': 'checked'}}]


def _from_facts(tid, subject, facts, srcs, vi, en, why_vi, why_en, refers):
    return [{'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi', 'en'],
             'origin': {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': facts, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
             'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
             'checked': {'vi_reader': None, 'status': 'checked'}}]


def _own_vi(tid, subject, srcs, vi, why_vi, refers):
    """a tip made in Vietnamese for the Vietnamese page alone; read and judged by a fresh reader (READER)"""
    return [{'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
             'origin': {'type': 'adapted-vi', 'label': 'Mẹo của ứng dụng', 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
             'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': refers, 'checked': {'vi_reader': READER, 'status': 'checked'}}]


_LAB_RAT = (['kh-heart-valves'],
            'LAB RAT: Left Atrium, Bicuspid (mitral) valve; Right Atrium, Tricuspid valve.',
            'The initials tell which valve lies below which atrium.')
_TRY_PULLING = (['kh-heart-valves'],
                'Try Pulling My Aorta: the order in which blood passes through the valves. Tricuspid, Pulmonary, Mitral, Aortic.',
                'Blood first passes through the right side of the heart (tricuspid and pulmonary valves), goes to the lungs and then passes through the left side (mitral and aortic valves).')
_PALM = (['epomedicine-bronchopulmonary-segments'],
         'A PALM Seed Makes Another Little Palm: the ten segments of the right lung from top to bottom, in the order of their numbers 1 to 10. Superior lobe: Apical, Posterior, Anterior. Middle lobe: Lateral, Medial. Inferior lobe: Superior, Medial basal, Anterior basal, Lateral basal, Posterior basal.',
         'The first A, the four letters of PALM and the initials of the other words are the initials of the segments; the segmental bronchi B1 to B10 follow the same order.')
_ABCD = (['tma-oesophagus'],
         'ABCD: where the oesophagus is narrowed. Arch of the aorta, Bronchus (left main), Cricoid cartilage, Diaphragmatic hiatus.',
         'Foreign bodies and food tend to lodge at these places.')
_LETTERS = (['wp-anatomy-mnemonics'],
            'The word “oesophagus” has 10 letters: the oesophagus passes through the diaphragm at T10.',
            'The number of letters equals the number of the vertebra.')

# the Vietnamese page's own ones
_BA_PHAI = ([VTT, 'tma-heart-valves'], 'Nhớ chữ “ba phải”: van ba lá ở bên phải, vậy van hai lá ở bên trái.',
            'Van ba lá nằm giữa tâm nhĩ phải và tâm thất phải, van hai lá nằm giữa tâm nhĩ trái và tâm thất trái.')
_HOI_CHU = ([VTT, 'tma-heart-valves'], '“Ba Phải Hỏi Chủ”: bốn van tim theo đường đi của máu. Van ba lá, van thân động mạch phổi, van hai lá, van động mạch chủ.',
            'B – Ba: van ba lá\nPh – Phải: van thân động mạch phổi\nH – Hỏi: van hai lá\nCh – Chủ: van động mạch chủ\nNgười “ba phải” không tự quyết được việc gì, nên cứ phải hỏi chủ.')
_NUOT_COM = ([VTT, YO], '“Nuốt Cơm Phải Từ từ”: ba chỗ hẹp của thực quản, từ trên xuống. Ngang sụn nhẫn; ngang cung động mạch chủ và phế quản chính trái; chỗ nối với tâm vị.',
             'N – Nuốt: sụn nhẫn\nC – Cơm: cung động mạch chủ\nPh – Phải: phế quản chính trái, cùng một chỗ hẹp với cung động mạch chủ\nT – Từ từ: tâm vị\nThức ăn và dị vật hay mắc lại ở những chỗ này, nên nuốt phải từ từ.')
_DI_SOM = ([VTT, YP], '“Đi Sớm Trời Buốt Giá, Đợi Ghe Trên Bến Sông”: mười phân thùy của phổi phải, từ số 1 đến số 10.',
           'Đ – Đi: 1 đỉnh\nS – Sớm: 2 sau\nTr – Trời: 3 trước\nB – Buốt: 4 bên\nG – Giá: 5 giữa\nĐ – Đợi: 6 đỉnh của thùy dưới\nG – Ghe: 7 đáy giữa\nTr – Trên: 8 đáy trước\nB – Bến: 9 đáy bên\nS – Sông: 10 đáy sau\n'
           'Vế đầu là thùy trên (1 đến 3) và thùy giữa (4, 5), vế sau là thùy dưới (6 đến 10).')
_NARROW = ['organ.oesophagus_cervical.cricoid_constriction', 'organ.oesophagus_thoracic.aortic_constriction', 'organ.oesophagus_thoracic.diaphragmatic_constriction']


def tips(member, have):
    """entity: its tips; `have` holds the ids of the member's facts (a rule from facts names them)"""
    f = lambda e, k='function': f'f.{member}.{e.replace(".", "_")}.{k}'      # noqa: E731
    order = lambda e: _own_vi(e + ('.vi2' if e in ('organ.tricuspid_valve', 'organ.mitral_valve') else '.vi1'), e, *_HOI_CHU,      # noqa: E731
                              [e] + [x for x in ('organ.tricuspid_valve', 'organ.pulmonary_valve', 'organ.mitral_valve', 'organ.aortic_valve') if x != e])
    lung = {'organ.right_lung_superior_lobe': 'organ.right_superior_lobar_bronchus', 'organ.right_lung_middle_lobe': 'organ.right_middle_lobar_bronchus',
            'organ.right_lung_inferior_lobe': 'organ.right_inferior_lobar_bronchus'}
    out = {
        'organ.tricuspid_valve': _english('organ.tricuspid_valve.r1', 'organ.tricuspid_valve', *_LAB_RAT, ['organ.right_atrium', 'organ.tricuspid_valve'])
        + _own_vi('organ.tricuspid_valve.vi1', 'organ.tricuspid_valve', *_BA_PHAI, ['organ.tricuspid_valve', 'organ.mitral_valve']) + order('organ.tricuspid_valve'),
        'organ.mitral_valve': _english('organ.mitral_valve.r1', 'organ.mitral_valve', *_LAB_RAT, ['organ.left_atrium', 'organ.mitral_valve'])
        + _own_vi('organ.mitral_valve.vi1', 'organ.mitral_valve', *_BA_PHAI, ['organ.mitral_valve', 'organ.tricuspid_valve']) + order('organ.mitral_valve'),
        'organ.pulmonary_valve': _english('organ.pulmonary_valve.r1', 'organ.pulmonary_valve', *_TRY_PULLING, ['organ.pulmonary_valve']) + order('organ.pulmonary_valve'),
        'organ.aortic_valve': _english('organ.aortic_valve.r1', 'organ.aortic_valve', *_TRY_PULLING, ['organ.aortic_valve']) + order('organ.aortic_valve'),
        'organ.oesophagus_thoracic': _english('organ.oesophagus_thoracic.r1', 'organ.oesophagus_thoracic', *_ABCD, ['organ.oesophagus_thoracic'])
        + _english('organ.oesophagus_thoracic.r2', 'organ.oesophagus_thoracic', *_LETTERS, ['organ.oesophagus_thoracic', 'muscle.diaphragm'])
        + _own_vi('organ.oesophagus_thoracic.vi1', 'organ.oesophagus_thoracic', *_NUOT_COM, ['organ.oesophagus_thoracic', *_NARROW]),
        'organ.oesophagus_cervical': _english('organ.oesophagus_cervical.r1', 'organ.oesophagus_cervical', *_ABCD, ['organ.oesophagus_cervical'])
        + _own_vi('organ.oesophagus_cervical.vi1', 'organ.oesophagus_cervical', *_NUOT_COM, ['organ.oesophagus_cervical', *_NARROW]),
        'organ.thymus': _from_facts(
            'organ.thymus.r1', 'organ.thymus', [f('organ.thymus')], ['wp-thymus', 'wp-t-cell'],
            'Chữ T trong “lympho T” là chữ đầu của thymus, tên Latin của tuyến ức: tế bào T trưởng thành ở tuyến ức.',
            'The T in “T cell” is the first letter of thymus: T cells mature in the thymus.',
            'Các tế bào này được đặt tên theo cơ quan nơi chúng trưởng thành.', 'These cells are named after the organ in which they mature.', ['organ.thymus']),
        'organ.left_ventricle': _from_facts(
            'organ.left_ventricle.r1', 'organ.left_ventricle', [f('organ.left_ventricle'), f('organ.left_ventricle', 'wall')], [CH, 'wp-ventricle-heart'],
            'Đường càng dài, thành càng dày: tâm thất trái bơm máu đi khắp cơ thể nên thành dày, tâm thất phải chỉ bơm máu lên phổi nên thành mỏng hơn.',
            'The longer the route, the thicker the wall: the left ventricle pumps blood to the whole body, the right ventricle only to the lungs.',
            'Bơm máu đi khắp cơ thể cần áp lực cao hơn nhiều so với bơm lên phổi.', 'Pumping blood to the whole body requires a much higher pressure than pumping it to the lungs.',
            ['organ.left_ventricle', 'organ.right_ventricle']),
        'organ.right_main_bronchus': _from_facts(
            'organ.right_main_bronchus.r1', 'organ.right_main_bronchus', [f('organ.right_main_bronchus')], [TB, 'wp-bronchus', VTT],
            'Bên phải: ngắn, rộng, dốc. Dị vật lọt vào đường thở thường rơi vào phế quản chính phải.',
            'Right side: short, wide and steep. An inhaled foreign body usually enters the right main bronchus.',
            'Phế quản chính phải rộng hơn và gần như thẳng hàng với khí quản nên dị vật rơi thẳng xuống đó.', 'The right main bronchus is wider and nearly in line with the trachea, so a foreign body falls straight into it.',
            ['organ.right_main_bronchus', 'organ.left_main_bronchus']),
        'organ.left_lung_superior_lobe': _from_facts(
            'organ.left_lung_superior_lobe.r1', 'organ.left_lung_superior_lobe', [f('organ.left_lung_superior_lobe', 'fissures')], [VTT, 'wp-lung'],
            'Phổi trái không có thùy giữa: phần tương ứng là lưỡi của phổi trái, với hai phân thùy lưỡi mang cùng số 4 và 5 như hai phân thùy của thùy giữa phổi phải.',
            'The left lung has no middle lobe: the lingula takes its place, and its two segments carry the same numbers, 4 and 5, as the two segments of the right middle lobe.',
            'Hai phổi được đánh số giống nhau, nên số 4 và 5 luôn chỉ vùng phía trước, sát tim.', 'The two lungs are numbered in the same way, so 4 and 5 always denote the anterior part beside the heart.',
            ['organ.left_lung_superior_lobe', 'organ.right_lung_middle_lobe']),
    }
    for lobe, bronchus in lung.items():
        out[lobe] = _english(lobe + '.r1', lobe, *_PALM, [lobe]) + _own_vi(lobe + '.vi1', lobe, *_DI_SOM, [lobe])
        out[bronchus] = _english(bronchus + '.r1', bronchus, *_PALM, [bronchus])
    return out
