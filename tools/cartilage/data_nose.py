"""The cartilages of the external nose: member region nose_cartilages (thread "Add the missing cartilage", 2026-12-21).

Where they show (the person's choice, decision card of 2026-12-21: "No button, nothing moves"): with the skull's bones,
like the larynx cartilages (registry layer "cartilage": js/mix.js HARD). No switch of their own.

Grouping, as the books teach it: the nose's own heading "Mũi" with one group "Các sụn mũi" (VTT Hình 8.3 "Các sụn mũi"
in chapter 8, the respiratory system; Y Hà Nội bài 16, 1.1 Mũi ngoài: "khung sụn"; TA98 A06.1.01.006 cartilagines nasi
under A06.1.01.001 nasus), the same way the larynx has "Thanh quản" > "Các sụn thanh quản".

Names: VTT's own. Its chapter 8 (Hệ hô hấp), 8.2.1.1.1 "Các sụn mũi" under 8.2.1.1 "Mũi ngoài" (book page 182), lists
"sụn mũi bên, sụn cánh mũi lớn, sụn mũi phụ, sụn vách mũi, sụn cánh mũi nhỏ", and Hình 8.3 "Các sụn mũi" (page 183)
labels sụn mũi bên, sụn vách mũi, sụn cánh mũi bé and sụn cánh mũi lớn (read from the page pictures on 2026-12-22).
Y Hà Nội ("các sụn cánh mũi lớn và nhỏ, các sụn mũi phụ, các sụn mũi bên và sụn vách mũi"), Long Châu, Vinmec and
Tâm Anh give the same names. VTT labels no part of a cartilage, so the landmarks (the two crura of the major alar
cartilage and the posterior process of the septal cartilage; TA98 names no part of the lateral cartilage, so it has
none) are "All" landmarks, not Core:
"trụ trong" (crus mediale) is Vinmec's word; "trụ ngoài" (crus laterale) is built on the same pattern (VTT itself
writes "trụ ngoài và trụ trong" for the two crura of the superficial inguinal ring) and is marked draft until a
Vietnamese book names it (the person's rule of 2026-12-21 for pattern names).
English: Terminologia Anatomica (TA98) names, with the usual textbook names as "also called". Latin: TA98 only.

Model: Z-Anatomy has the septal cartilage, its two lateral processes (= the lateral nasal cartilages) and the two major
alar cartilages. The minor alar, accessory and vomeronasal cartilages are in neither Z-Anatomy nor BodyParts3D, so they
are named on the group card and not drawn.

Every fact below is in two sources that do not copy each other: Gray's Anatomy (1918, the text of the Wikipedia pages)
and Elsevier's Complete Anatomy pages, with Y Hà Nội, TeachMeAnatomy, OpenStax and O'Rahilly for the general ones."""

MEMBER = 'nose_cartilages'
MODEL_STEM = 'cartilages'                 # models/nose_cartilages/cartilages_{level}.glb (tools/muscles REGION=nose LAYER=cartilage)
BASE = 'skull'                            # the region the textbooks teach them with
LAYER_OF = ['skull']
WITH_BASE = True                          # the plain skull page shows it with the skull's bones, as every view made in the picker does
REG_LAYER = 'cartilage'                   # registry "layers": comes with the bones, no switch (js/mix.js HARD)
TREE_LAYER = 'bone'                       # the Parts panel layer they are listed under (as the larynx cartilages)
PART = {'class': 'cartilage', 'layer': 'cartilage', 'material': 'bone', 'color': '#E4B383'}   # as the larynx and costal cartilages
CLASSES = {'cartilage': {'en': 'Cartilages', 'vi': 'Sụn'}}
CARD_TYPE = 'bone'
ENTITY_LAYER = 'bone'
LABEL = {'vi': 'Các sụn mũi', 'en': 'Nasal cartilages'}
TEXTBOOK = ('VTT chương 8 Hệ hô hấp, 8.2.1.1.1 Các sụn mũi (trang 182) và Hình 8.3 Các sụn mũi (trang 183); '
            'Y Hà Nội bài 16 Mũi, 1.1 Mũi ngoài (khung sụn); TA98 A06.1.01.006 cartilagines nasi')
BEFORE = 'larynx_cartilages'              # registry place: head to toe, the nose before the larynx

# (id, title, publisher, url, lang, licence); ids already in content/sources.json are left as they are
SOURCES = [
    ('wp-nasal-cartilages', 'Nasal cartilages (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Nasal_cartilages', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-septal-nasal-cartilage', "Septal nasal cartilage (Wikipedia; the text of Gray's Anatomy, 1918)", 'wikipedia', 'https://en.wikipedia.org/wiki/Septal_nasal_cartilage', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-lateral-nasal-cartilage', "Lateral nasal cartilage (Wikipedia; the text of Gray's Anatomy, 1918)", 'wikipedia', 'https://en.wikipedia.org/wiki/Lateral_nasal_cartilage', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-major-alar-cartilage', "Major alar cartilage (Wikipedia; the text of Gray's Anatomy, 1918)", 'wikipedia', 'https://en.wikipedia.org/wiki/Major_alar_cartilage', 'en', 'CC BY-SA 4.0; read and cite'),
    ('els-nasal-septal-cartilage', 'Nasal septal cartilage - Complete Anatomy (Elsevier)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/nasal-septal-cartilage/20887', 'en', 'all rights reserved; read and cite only'),
    ('els-lateral-nasal-cartilage', 'Lateral nasal cartilage - Complete Anatomy (Elsevier)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/lateral-nasal-cartilage/19693', 'en', 'all rights reserved; read and cite only'),
    ('els-major-alar-cartilage', 'Major alar cartilage - Complete Anatomy (Elsevier)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/major-alar-cartilage/17779', 'en', 'all rights reserved; read and cite only'),
    ('tma-nasal-skeleton', 'The Nasal Skeleton (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/osteology/nasal-skeleton/', 'en', 'all rights reserved; read and cite only'),
    ('openstax-ap2e-22-1', 'Anatomy and Physiology 2e, 22.1 Organs and structures of the respiratory system (OpenStax)', 'openstax', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-1-organs-and-structures-of-the-respiratory-system', 'en', 'CC BY 4.0'),
    ('ta98-nose', 'Terminologia Anatomica (1998): nose, nasal cartilages (A06.1.01)', 'fipat', 'https://github.com/mhalle/ta98-sqlite', 'la', 'terms only'),
    ('vinmec-xuong-sun-mui', 'Tìm hiểu về cấu trúc xương sụn của mũi (Vinmec)', 'vinmec', 'https://www.vinmec.com/vie/bai-viet/tim-hieu-ve-cau-truc-xuong-sun-cua-mui-vi', 'vi', 'not stated; read and cite only'),
    ('longchau-cau-tao-mui', 'Giải phẫu cấu tạo mũi và chức năng cơ bản của mũi (Long Châu)', 'longchau', 'https://nhathuoclongchau.com.vn/bai-viet/giai-phau-cau-tao-mui-va-chuc-nang-co-ban-cua-mui.html', 'vi', 'not stated; read and cite only'),
    ('tamanh-mui', 'Mũi (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh', 'https://tamanhhospital.vn/co-the-nguoi/mui/', 'vi', 'not stated; read and cite only'),
    ('imaios-septal-posterior-process', 'Posterior process (sphenoid process) of nasal septal cartilage - e-Anatomy (IMAIOS)', 'imaios', 'https://www.imaios.cn/en/e-anatomy/anatomical-structures/posterior-process-sphenoid-process-130932', 'en', 'all rights reserved; read and cite only'),
    ('radiopaedia-nasal-septal-cartilage', 'Nasal septal cartilage (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/nasal-septal-cartilage', 'en', 'CC BY-NC-SA 3.0; read and cite'),
]
VTT = 'vtt-bai-giang-giai-phau-2026'      # already in content/sources.json
NAME_SOURCES = [VTT, 'tyh-mui-hau', 'longchau-cau-tao-mui', 'vinmec-xuong-sun-mui', 'tamanh-mui']   # the Vietnamese names

GRAY_SEPTAL, GRAY_LATERAL, GRAY_ALAR = 'wp-septal-nasal-cartilage', 'wp-lateral-nasal-cartilage', 'wp-major-alar-cartilage'
ELS_SEPTAL, ELS_LATERAL, ELS_ALAR = 'els-nasal-septal-cartilage', 'els-lateral-nasal-cartilage', 'els-major-alar-cartilage'

# card id -> names, facts (key, kind, depth, vi, en, [sources]) and "attaches_to" rows (target card or landmark, fact key)
PARTS = {
    'nose.septal_cartilage': {
        'vi': 'sụn vách mũi', 'en': 'septal nasal cartilage', 'la': 'cartilago septi nasi',
        'alt_vi': [], 'alt_en': ['septal cartilage', 'cartilage of the septum', 'quadrangular cartilage'],
        'facts': [
            ('identity', 'identity', 'core',
             'Sụn vách mũi là một mảnh sụn trong hình gần tứ giác, nằm trên mặt phẳng giữa; sụn này tạo nên phần trước của vách mũi, ngăn cách hai ổ mũi.',
             'The septal nasal cartilage is a quadrilateral plate of hyaline cartilage in the median plane; it forms the anterior part of the nasal septum, between the two nasal cavities.',
             [GRAY_SEPTAL, ELS_SEPTAL, 'openstax-ap2e-22-1', 'tyh-mui-hau', 'tma-nasal-skeleton']),
            ('bones', 'attachment', 'core',
             'Ở phía sau trên, sụn nối với mảnh thẳng đứng xương sàng; ở phía sau dưới, sụn nối với xương lá mía; bờ dưới tựa lên mỏm khẩu cái của hai xương hàm trên.',
             'Posterosuperiorly it is attached to the perpendicular plate of the ethmoid and posteroinferiorly to the vomer; its inferior border rests on the palatine processes of the maxillae.',
             [GRAY_SEPTAL, ELS_SEPTAL, 'dartmouth-bha-nose']),
            ('dorsum', 'attachment', 'core',
             'Bờ trước trên của sụn nối với hai xương mũi; dưới xương mũi, sụn nâng đỡ sống mũi.',
             'Its anterosuperior border is attached to the nasal bones; below them it supports the dorsum of the nose.',
             [GRAY_SEPTAL, 'openstax-ap2e-22-1', 'tma-external-nose']),
            ('cartilages', 'attachment', 'core',
             'Phía trước trên, sụn liên tiếp với hai sụn mũi bên; phía trước dưới, sụn nối với trụ trong của hai sụn cánh mũi lớn.',
             'Anterosuperiorly it is continuous with the two lateral cartilages; anteroinferiorly it is connected to the medial crura of the two major alar cartilages.',
             [GRAY_SEPTAL, ELS_SEPTAL]),
            # (Radiopaedia lists it under variant anatomy, Gray's 1918 text says "may be prolonged backward": hence "có thể" / "may")
            ('process', 'identity', 'extra',
             'Từ phía sau của sụn, một dải sụn hẹp gọi là mỏm sau có thể kéo dài ra sau, nằm giữa mảnh thẳng đứng xương sàng ở trên và xương lá mía ở dưới.',
             'From the posterior part of the cartilage a narrow strip, the posterior process, may extend backwards between the perpendicular plate of the ethmoid above and the vomer below.',
             ['imaios-septal-posterior-process', 'radiopaedia-nasal-septal-cartilage', 'ta98-nose']),
        ],
        # a tie between two cartilages is stored once (both cards list it): septal > medial crus here, lateral > septal
        # and major alar > lateral on their own cards
        'rel': [('ethmoid_bone.perpendicular_plate', 'bones'), ('vomer', 'bones'), ('maxilla.palatine_process', 'bones'),
                ('nasal_bone', 'dorsum'), ('nose.major_alar_cartilage.medial_crus', 'cartilages')],
    },
    'nose.lateral_cartilage': {
        'vi': 'sụn mũi bên', 'en': 'lateral nasal cartilage', 'la': 'processus lateralis',
        'alt_vi': [], 'alt_en': ['upper lateral cartilage', 'lateral process of the septal nasal cartilage'],
        'facts': [
            ('identity', 'identity', 'core',
             'Sụn mũi bên là mảnh sụn dẹt hình tam giác, nằm ngay dưới xương mũi; sụn này tạo nên phần trên của thành bên mũi ngoài.',
             'The lateral nasal cartilage is a flat, triangular plate just below the nasal bone; it forms the upper part of the lateral wall of the external nose.',
             [GRAY_LATERAL, ELS_LATERAL, 'vinmec-xuong-sun-mui']),
            ('borders', 'attachment', 'core',
             'Bờ trên bám vào xương mũi và mỏm trán xương hàm trên; bờ trước liên tiếp với sụn vách mũi; bờ dưới nối với sụn cánh mũi lớn bằng mô xơ.',
             'Its superior border is attached to the nasal bone and the frontal process of the maxilla; its anterior border is continuous with the septal cartilage; fibrous tissue connects its inferior border to the major alar cartilage.',
             [GRAY_LATERAL, ELS_LATERAL, ELS_ALAR]),
            ('process', 'identity', 'extra',
             'Danh pháp giải phẫu quốc tế xếp sụn này là mỏm bên của sụn vách mũi, vì ở phía trên hai sụn liền nhau.',
             'Terminologia Anatomica lists it as the lateral process of the septal nasal cartilage, because the two are continuous superiorly.',
             ['ta98-nose', GRAY_LATERAL, ELS_LATERAL]),
        ],
        'rel': [('nasal_bone', 'borders'), ('maxilla.frontal_process', 'borders'), ('nose.septal_cartilage', 'borders')],
    },
    'nose.major_alar_cartilage': {
        'vi': 'sụn cánh mũi lớn', 'en': 'major alar cartilage', 'la': 'cartilago alaris major',
        'alt_vi': [], 'alt_en': ['greater alar cartilage', 'lower lateral cartilage'],
        'facts': [
            ('identity', 'identity', 'core',
             'Sụn cánh mũi lớn là mảnh sụn mỏng, mềm dẻo nằm ngay dưới sụn mũi bên; sụn này gập lại thành hai trụ ôm lấy lỗ mũi trước cùng bên.',
             'The major alar cartilage is a thin, flexible plate just below the lateral cartilage, folded on itself to form two crura around the nostril of its own side.',
             [GRAY_ALAR, ELS_ALAR]),
            ('crura', 'identity', 'core',
             'Trụ ngoài nâng đỡ cánh mũi; trụ trong đi vào phần di động của vách mũi, nằm sát trụ trong của sụn bên đối diện.',
             'The lateral crus supports the ala (wing) of the nose; the medial crus extends into the mobile part of the septum, alongside the medial crus of the opposite side.',
             [GRAY_ALAR, ELS_ALAR, 'ta98-nose']),
            ('apex', 'function', 'core',
             'Hai sụn cánh mũi lớn tạo khung cho đỉnh mũi và bao quanh hai lỗ mũi trước.',
             'The two major alar cartilages form the framework of the apex (tip) of the nose and surround the nostrils.',
             ['openstax-ap2e-22-1', GRAY_ALAR, ELS_ALAR]),
            ('ties', 'attachment', 'core',
             'Phía trên, mô xơ nối sụn với sụn mũi bên; phía sau, mô xơ nối trụ ngoài với ba hoặc bốn sụn cánh mũi nhỏ.',
             'Superiorly, fibrous tissue connects it to the lateral cartilage; posteriorly, fibrous tissue connects the lateral crus to three or four minor alar cartilages.',
             [GRAY_ALAR, ELS_ALAR, 'tma-nasal-skeleton']),
        ],
        'rel': [('nose.lateral_cartilage', 'ties')],
    },
}

# the group's card: what the cartilages are together, and what the model leaves out
GROUP = {
    'id': 'nasal_cartilages', 'vi': 'Các sụn mũi', 'en': 'Nasal cartilages', 'la': 'cartilagines nasi',
    'facts': [
        ('frame', 'identity', 'core',
         'Khung sụn nâng đỡ phần dưới của mũi ngoài; phần trên là khung xương, gồm hai xương mũi, phần mũi xương trán và mỏm trán của hai xương hàm trên.',
         'A cartilaginous framework supports the lower part of the external nose; the upper part has a bony framework formed by the nasal bones, the nasal part of the frontal bone and the frontal processes of the maxillae.',
         ['tyh-mui-hau', 'tma-external-nose', 'dartmouth-bha-nose']),
        ('list', 'parts', 'core',
         'Các sụn mũi gồm sụn vách mũi, hai sụn mũi bên, hai sụn cánh mũi lớn, cùng các sụn nhỏ: các sụn cánh mũi nhỏ, các sụn mũi phụ và sụn lá mía mũi. Mô hình này chỉ có năm sụn lớn.',
         'The nasal cartilages comprise the septal cartilage, two lateral cartilages and two major alar cartilages, together with smaller ones: the minor alar, accessory and vomeronasal cartilages. This model shows only the five large cartilages.',
         [VTT, 'tyh-mui-hau', 'ta98-nose', 'longchau-cau-tao-mui', 'tma-external-nose']),
        ('hyaline', 'identity', 'core',
         'Các sụn mũi là sụn trong.',
         'The nasal cartilages consist of hyaline cartilage.',
         ['tma-nasal-skeleton', 'wp-nasal-cartilages', 'openstax-ap2e-22-1']),
    ],
}

# the Parts panel: the nose's own heading, one group (ids: ^[\w-]+$, unique in every joined view)
TREE = [{'id': 'nose', 'label': {'vi': 'Mũi', 'en': 'Nose'},
         'groups': [{'id': 'nasal_cartilages', 'card': 'nasal_cartilages', 'label': {'vi': 'Các sụn mũi', 'en': 'Nasal cartilages'},
                     'children': ['nose.septal_cartilage', 'nose.lateral_cartilage', 'nose.major_alar_cartilage']}]}]
HOME = {'nose.septal_cartilage': 'nose', 'nose.lateral_cartilage': 'nose', 'nose.major_alar_cartilage': 'nose', 'nasal_cartilages': 'nose'}

# landmarks (tools/cartilage/landmarks.py finds them on the cartilage's own shape): card key -> names, Latin, sources
# depth "all": VTT's Hình 8.3 labels the whole cartilages only, so the crura are full-detail landmarks, not Core
# (the person's Core rule of 2026-12-14: Core is what the course's figures and quizzes label)
LANDMARKS = {
    # TA98 A06.1.01.015 processus posterior (official synonym: processus sphenoidalis). No Vietnamese book names it:
    # "mỏm sau" is the pattern name (mỏm = processus, sau = posterior), marked draft.
    'nose.septal_cartilage.posterior_process': {'vi': 'mỏm sau sụn vách mũi', 'en': 'posterior process of septal nasal cartilage', 'la': 'processus posterior',
                                                'depth': 'all', 'draft': True,
                                                'sources': ['ta98-nose', 'imaios-septal-posterior-process', 'radiopaedia-nasal-septal-cartilage']},
    'nose.major_alar_cartilage.medial_crus': {'vi': 'trụ trong sụn cánh mũi lớn', 'en': 'medial crus of major alar cartilage', 'la': 'crus mediale',
                                              'depth': 'all', 'draft': False, 'sources': ['vinmec-xuong-sun-mui', 'ta98-nose']},
    'nose.major_alar_cartilage.lateral_crus': {'vi': 'trụ ngoài sụn cánh mũi lớn', 'en': 'lateral crus of major alar cartilage', 'la': 'crus laterale',
                                               'depth': 'all', 'draft': True, 'sources': ['ta98-nose']},
}

# memory tips: from the checked facts (the names say where each one is); no circulating mnemonic was found in the sources
TIPS = {
    'nose.septal_cartilage': {
        'vi': 'Tên đã cho biết vị trí: “vách” là vách ngăn. Sụn vách mũi là phần sụn ở phía trước của vách ngăn hai ổ mũi; phần xương (mảnh thẳng đứng xương sàng, xương lá mía) ở phía sau.',
        'en': 'The name gives the place: septal means “of the partition”. It is the cartilage in the anterior part of the wall between the two nasal cavities; the bone (perpendicular plate of the ethmoid, vomer) lies behind.',
        'why_vi': 'Từ trước ra sau, vách mũi là sụn rồi mới đến xương.',
        'why_en': 'From front to back the septum is cartilage first, then bone.',
        'facts': ['identity', 'bones'], 'sources': [GRAY_SEPTAL, ELS_SEPTAL, 'tyh-mui-hau']},
    'nose.lateral_cartilage': {
        'vi': 'Sụn mũi “bên” nằm ở thành bên của mũi, ngay dưới xương mũi: sờ hai bên mũi từ trên xuống, hết phần xương cứng là đến sụn này.',
        'en': 'The “lateral” cartilage is in the side wall, just below the nasal bone: feel down the sides of your nose, and where the hard bone ends this cartilage begins.',
        'why_vi': 'Phần trên của mũi ngoài là xương, phần dưới là sụn.',
        'why_en': 'The upper part of the external nose is bone, the lower part cartilage.',
        'facts': ['identity'], 'sources': [GRAY_LATERAL, ELS_LATERAL, 'tyh-mui-hau', 'tma-external-nose']},
    'nose.major_alar_cartilage': {
        'vi': 'Tên Latin cartilago alaris major: ala là “cánh”. Sụn cánh mũi lớn là khung của cánh mũi và đỉnh mũi, gập thành hai trụ quanh lỗ mũi trước.',
        'en': 'In the Latin name cartilago alaris major, ala means “wing”. The major alar cartilage is the frame of the wing and the tip of the nose, folded into two crura around the nostril.',
        'why_vi': 'Biết nghĩa chữ ala là biết sụn này nằm ở cánh mũi.',
        'why_en': 'Know what ala means and you know this cartilage is in the wing of the nose.',
        'facts': ['identity', 'crura'], 'sources': [GRAY_ALAR, ELS_ALAR, 'ta98-nose'], 'origin': 'name-meaning'},
}
TIPS_SEARCHED = ['wp-nasal-cartilages', GRAY_SEPTAL, GRAY_LATERAL, GRAY_ALAR, 'tma-external-nose', 'tma-nasal-skeleton', 'openstax-ap2e-22-1']

# "name it": with three parts only, the fourth choice is the bone of the nose's own frame (tools/cartilage/questions.py)
NAME_IT_WITH = ['nasal_bone']
