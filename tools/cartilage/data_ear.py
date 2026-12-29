"""The cartilage of the auricle: member region ear_cartilages (thread "Add the missing cartilage", 2026-12-22).

Where it shows (the person's choice, decision card of 2026-12-21: "No button, nothing moves"): with the skull's bones,
like the nose's and the larynx's cartilages (registry layer "cartilage": js/mix.js HARD). No switch of its own.

Grouping, as the textbook teaches it: VTT chapter 6 (the sense organs), 6.2.2 "Cơ quan tiền đình ốc tai" > 6.2.2.1
"Tai ngoài" > 6.2.2.1.1 "Loa tai" (book page 143); Y Hà Nội lesson 15, 1 "Tai ngoài" > 1.1 "Loa tai"; TA98 A15.3.01.001
auris externa > A15.3.01.002 auricula > A15.3.01.004 cartilago auriculae. So: heading "Tai", group "Tai ngoài".

Names: VTT's own where it has one. Page 143 lists "gờ nhĩ luân, gờ đối nhĩ luân, trụ nhĩ luân, trụ đối nhĩ luân, gờ đối
bình" and "hố tam giác, hố thuyền, hố ghe", says that the auricle is made of "da, sụn, dây chằng và cơ", and calls the
concha "xoắn tai" ("Ống tai ngoài: đi từ xoắn tai đến màng nhĩ"). "Hố ghe" stands there without a word on where it is, so
it is not used. What VTT does not name (the tragus, the notch below it, the two parts of the concha) has Y Hà Nội's name;
its other names are "also called" ones (gờ luân, gờ đối luân, đối bình tai). "Sụn loa tai" is Y Hà Nội's ("sụn của loa
tai"); "sụn vành tai" is the everyday name (Long Châu: vành tai = loa tai).
English and Latin: Terminologia Anatomica (TA98) names.

Model: no free model has this cartilage; it is built from the shape of the model's own ear (tools/cartilage/ear.py says
how, from which measurements). Not drawn, because no source shows them: the spine and the tail of the helix with the
fissure beside it, and the cartilage of the ear canal. TA98 also names the bulges of the back (eminentia conchae, scaphae,
fossae triangularis) and the auricular tubercle; no Vietnamese book read so far does, so they are no landmarks yet.

Every fact below is in two sources that do not copy each other: Y Hà Nội, Gray's Anatomy (1918), Elsevier's Complete
Anatomy, DocCheck Flexikon, TeachMeAnatomy and Kenhub, with VTT for what it says itself."""

MEMBER = 'ear_cartilages'
MODEL_STEM = 'cartilages'                 # models/ear_cartilages/cartilages_{level}.glb (tools/muscles REGION=ear LAYER=cartilage)
BASE = 'skull'                            # the region the ear is seen on
LAYER_OF = ['skull']
WITH_BASE = True                          # the plain skull page shows it with the skull's bones, as every view made in the picker does
REG_LAYER = 'cartilage'                   # registry "layers": comes with the bones, no switch (js/mix.js HARD)
TREE_LAYER = 'bone'                       # the Parts panel layer it is listed under (as the larynx cartilages)
PART = {'class': 'cartilage', 'layer': 'cartilage', 'material': 'bone', 'color': '#E4B383'}   # as the larynx and costal cartilages
CLASSES = {'cartilage': {'en': 'Cartilages', 'vi': 'Sụn'}}
CARD_TYPE = 'bone'
ENTITY_LAYER = 'bone'
LABEL = {'vi': 'Sụn loa tai', 'en': 'Auricular cartilage'}
TEXTBOOK = ('VTT chương 6, 6.2.2.1 Tai ngoài > 6.2.2.1.1 Loa tai (trang 143); Y Hà Nội bài 15 Tai, 1.1 Loa tai; '
            'TA98 A15.3.01.004 cartilago auriculae')
BEFORE = 'nose_cartilages'                # registry place: head to toe, the ear before the nose

# (id, title, publisher, url, lang, licence); ids already in content/sources.json are left as they are
SOURCES = [
    ('gray1918-external-ear', "The External Ear (Gray's Anatomy, 1918; theodora.com)", 'theodora', 'https://www.theodora.com/anatomy/the_external_ear.html', 'en', 'public domain text; read and cite'),
    ('els-auricular-cartilage', 'Auricular cartilage - Complete Anatomy (Elsevier)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/auricular-cartilage/17936', 'en', 'all rights reserved; read and cite only'),
    ('tma-external-ear', 'The External Ear (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/organs/ear/external-ear/', 'en', 'all rights reserved; read and cite only'),
    ('kenhub-outer-ear', 'Outer ear (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/outer-ear', 'en', 'all rights reserved; read and cite only'),
    ('doccheck-pinna', 'Auricle (DocCheck Flexikon)', 'doccheck', 'https://flexikon.doccheck.com/de/Corpus:Pinna', 'en', 'not stated; read and cite only'),
    ('longchau-cau-truc-tai', 'Cấu trúc giải phẫu tai người, chức năng và các vấn đề thường gặp (Long Châu)', 'longchau', 'https://nhathuoclongchau.com.vn/bai-viet/cau-truc-giai-phau-tai-nguoi-chuc-nang-va-cac-van-de-thuong-gap.html', 'vi', 'not stated; read and cite only'),
    ('longchau-viem-sun-vanh-tai', 'Viêm sụn vành tai là gì? (Long Châu)', 'longchau', 'https://nhathuoclongchau.com.vn/bai-viet/viem-sun-vanh-tai-la-gi-can-can-than-voi-cac-trieu-chung-gay-viem-57116.html', 'vi', 'not stated; read and cite only'),
    ('ta98-ear', 'Terminologia Anatomica (1998): external ear, auricle (A15.3.01)', 'fipat', 'https://github.com/mhalle/ta98-sqlite', 'la', 'terms only'),
]
VTT, YHN = 'vtt-bai-giang-giai-phau-2026', 'tyh-tai'      # already in content/sources.json
GRAY, ELS, TMA, KEN, DOC = 'gray1918-external-ear', 'els-auricular-cartilage', 'tma-external-ear', 'kenhub-outer-ear', 'doccheck-pinna'
NAME_SOURCES = [YHN, VTT, 'longchau-viem-sun-vanh-tai']   # the Vietnamese names

# card id -> names, facts (key, kind, depth, vi, en, [sources]) and "attaches_to" rows (target card or landmark, fact key)
PARTS = {
    'ear.auricular_cartilage': {
        'vi': 'sụn loa tai', 'en': 'auricular cartilage', 'la': 'cartilago auriculae',
        'alt_vi': ['sụn vành tai'], 'alt_en': ['cartilage of the auricle', 'cartilage of the pinna'],
        'facts': [
            ('identity', 'identity', 'core',
             'Sụn loa tai là một mảnh sụn chun mỏng nằm dưới da; sụn này tạo nên khung và hình dạng của loa tai.',
             'The auricular cartilage is a single thin plate of elastic cartilage beneath the skin; it forms the framework of the auricle and gives it its shape.',
             [YHN, GRAY, ELS, DOC]),
            ('lobule', 'identity', 'core',
             'Dái tai không có sụn, chỉ có mô xơ và mô mỡ, nên mềm.',
             'The lobule contains no cartilage, only fibrous tissue and fat, and is therefore soft.',
             [YHN, GRAY, TMA, KEN, DOC, 'longchau-cau-truc-tai']),
            ('ridges', 'parts', 'core',
             'Sụn có các gờ: gờ nhĩ luân ở vành ngoài, gờ đối nhĩ luân chạy song song ở phía trước gờ này, bình tai ở trước lỗ ống tai ngoài và gờ đối bình ở phía đối diện.',
             'Its ridges are the helix, which forms the outer rim; the antihelix, which runs parallel to the helix and in front of it; the tragus, in front of the opening of the external acoustic meatus; and the antitragus, opposite the tragus.',
             [VTT, YHN, GRAY, ELS, TMA, KEN]),
            ('hollows', 'parts', 'core',
             'Các chỗ lõm gồm hố thuyền giữa gờ nhĩ luân và gờ đối nhĩ luân, hố tam giác giữa hai trụ đối nhĩ luân, và xoắn tai, chỗ lõm sâu dẫn vào ống tai ngoài.',
             'Its depressions are the scapha, between the helix and the antihelix; the triangular fossa, between the two crura of the antihelix; and the concha, the deep depression that leads into the external acoustic meatus.',
             [VTT, YHN, GRAY, KEN, DOC]),
            ('canal', 'attachment', 'core',
             'Sụn loa tai liên tiếp với sụn của ống tai ngoài; phần sụn này chiếm một phần ba ngoài của ống.',
             'It is continuous with the cartilage of the external acoustic meatus, which forms the lateral third of the meatus.',
             [YHN, ELS, GRAY]),
            ('gap', 'identity', 'extra',
             'Giữa bình tai và gờ nhĩ luân, sụn có một chỗ hở, được lấp bằng mô xơ.',
             'Between the tragus and the helix the cartilage has a gap, which is closed by fibrous tissue.',
             [GRAY, ELS]),
            ('back', 'identity', 'extra',
             'Mặt trong của loa tai nhô lên ở những chỗ mặt ngoài lõm xuống.',
             'The medial surface of the auricle is elevated where its lateral surface is depressed.',
             [YHN, GRAY]),
            ('ligaments', 'attachment', 'extra',
             'Dây chằng trước nối sụn, ở chỗ bắt đầu của gờ nhĩ luân, với rễ mỏm gò má của xương thái dương; dây chằng sau nối mặt sau xoắn tai với mỏm chũm.',
             'The anterior ligament connects the cartilage, at the beginning of the helix, to the root of the zygomatic process of the temporal bone; the posterior ligament connects the posterior surface of the concha to the mastoid process.',
             [GRAY, DOC]),
            ('sound', 'function', 'core',
             'Loa tai hứng sóng âm và dẫn vào ống tai ngoài.',
             'The auricle collects sound waves and directs them into the external acoustic meatus.',
             [VTT, YHN, ELS, KEN]),
        ],
        'rel': [('temporal_bone.zygomatic_process', 'ligaments'), ('temporal_bone.mastoid_process', 'ligaments')],
    },
}

# the group's card: the external ear, and what the model leaves out
GROUP = {
    'id': 'external_ear', 'vi': 'Tai ngoài', 'en': 'External ear', 'la': 'auris externa',
    'facts': [
        ('list', 'parts', 'core',
         'Tai ngoài gồm loa tai và ống tai ngoài. Mô hình này chỉ có sụn của loa tai, dựng theo hình dạng của chính loa tai.',
         'The external ear consists of the auricle and the external acoustic meatus. This model shows only the cartilage of the auricle, built from the shape of the auricle itself.',
         [VTT, YHN, GRAY, DOC]),
        ('made', 'parts', 'core',
         'Loa tai gồm da, sụn, dây chằng và cơ.',
         'The auricle is a plate of elastic cartilage covered with skin; ligaments and small muscles attach it to the head.',
         [VTT, YHN, 'longchau-cau-truc-tai', ELS]),
        ('meatus', 'parts', 'core',
         'Một phần ba ngoài của ống tai ngoài là phần sụn, hai phần ba trong là phần xương thuộc xương thái dương.',
         'The lateral third of the external acoustic meatus is cartilaginous; the medial two thirds are formed by the temporal bone.',
         [VTT, YHN, TMA]),
    ],
}

# the Parts panel: the ear's own heading, one group (ids: ^[\w-]+$, unique in every joined view)
TREE = [{'id': 'ear', 'label': {'vi': 'Tai', 'en': 'Ear'},
         'groups': [{'id': 'external_ear', 'card': 'external_ear', 'label': {'vi': 'Tai ngoài', 'en': 'External ear'},
                     'children': ['ear.auricular_cartilage']}]}]
HOME = {'ear.auricular_cartilage': 'ear', 'external_ear': 'ear'}

# landmarks (tools/cartilage/landmarks.py: the named pieces of the source's skin, carried down to the cartilage)
_C = 'ear.auricular_cartilage.'
LANDMARKS = {
    _C + 'helix': {'vi': 'gờ nhĩ luân', 'alt_vi': ['gờ luân'], 'en': 'helix', 'la': 'helix', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'crus_of_helix': {'vi': 'trụ nhĩ luân', 'alt_vi': ['trụ gờ luân'], 'en': 'crus of helix', 'la': 'crus helicis', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'antihelix': {'vi': 'gờ đối nhĩ luân', 'alt_vi': ['gờ đối luân'], 'en': 'antihelix', 'la': 'antihelix', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'crura_of_antihelix': {'vi': 'trụ đối nhĩ luân', 'alt_vi': ['trụ gờ đối luân'], 'en': 'crura of antihelix', 'la': 'crura antihelicis', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'triangular_fossa': {'vi': 'hố tam giác', 'alt_vi': [], 'en': 'triangular fossa', 'la': 'fossa triangularis', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'scapha': {'vi': 'hố thuyền', 'alt_vi': [], 'en': 'scapha', 'la': 'scapha', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'concha': {'vi': 'xoắn tai', 'alt_vi': ['xoăn loa tai'], 'en': 'concha of auricle', 'la': 'concha auriculae', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'cymba_conchae': {'vi': 'hõm xoăn', 'alt_vi': [], 'en': 'cymba conchae', 'la': 'cymba conchae', 'depth': 'all', 'draft': False, 'sources': [YHN, 'ta98-ear']},
    _C + 'cavity_of_concha': {'vi': 'ổ xoăn', 'alt_vi': [], 'en': 'cavity of concha', 'la': 'cavitas conchae', 'depth': 'all', 'draft': False, 'sources': [YHN, 'ta98-ear']},
    _C + 'tragus': {'vi': 'bình tai', 'alt_vi': [], 'en': 'tragus', 'la': 'tragus', 'depth': 'core', 'draft': False, 'sources': [YHN, 'ta98-ear']},
    _C + 'antitragus': {'vi': 'gờ đối bình', 'alt_vi': ['đối bình tai'], 'en': 'antitragus', 'la': 'antitragus', 'depth': 'core', 'draft': False, 'sources': [VTT, YHN, 'ta98-ear']},
    _C + 'intertragic_incisure': {'vi': 'khuyết gian bình tai', 'alt_vi': [], 'en': 'intertragic incisure', 'la': 'incisura intertragica', 'depth': 'all', 'draft': False, 'sources': [YHN, 'ta98-ear']},
}

# memory tip: from the names themselves
TIPS = {
    'ear.auricular_cartilage': {
        'vi': 'Bóp thử tai mình: chỗ nào cứng và bật lại là có sụn chun, chỗ mềm là dái tai, không có sụn. “Đối” nghĩa là đối diện: gờ đối nhĩ luân đối diện gờ nhĩ luân, gờ đối bình đối diện bình tai.',
        'en': 'Bend your own ear: what is firm and springs back has elastic cartilage; the soft lobule has none. “Anti-” means opposite: the antihelix lies opposite the helix, the antitragus opposite the tragus.',
        'why_vi': 'Sụn chun uốn cong được rồi trở về hình cũ; hai cặp tên đối nhau chỉ hai cặp gờ đối nhau.',
        'why_en': 'Elastic cartilage bends and returns to its shape; the two pairs of names are the two pairs of facing ridges.',
        'facts': ['identity', 'lobule', 'ridges'], 'sources': [YHN, GRAY, KEN], 'origin': 'name-meaning'},
}
TIPS_SEARCHED = [YHN, GRAY, ELS, TMA, KEN, DOC]

# "name it": one part only, so the other choices are the nose's cartilages (always loaded with it) and the bone behind it
NAME_IT_WITH = ['nose.lateral_cartilage', 'nose.major_alar_cartilage', 'nose.septal_cartilage']
