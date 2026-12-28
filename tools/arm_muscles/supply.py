"""Arm muscles: nerve and blood supply, and memory tips (2026-12-18).

Every row has two independent sources that agree (key -> source id in SRC2 / data.SRC). Where one source names two
arteries and another names one of them, the row lists every source and each artery is named by two of them.
Nerves: Wikipedia "List of skeletal muscles" + the UAMS upper-limb muscle tables. Arteries: the same two, with
Kenhub's muscle pages where one of them names none or a different branch.

Vietnamese nerve and artery names: the usual course forms (thần kinh cơ bì, động mạch cùng vai ngực,
động mạch quặt ngược quay, cung động mạch gan tay nông ...).

Tips: real mnemonics only, each found on two sources: SITS (rotator cuff), PAD-DAB (interossei), LOAF (median
nerve in the hand). The other muscles list the sources searched under "checked" (no real tip exists there).
"""

SRC2 = {
    'uams': 'uams-upper-limb-muscles',
    'khfcr': 'kh-flexor-carpi-radialis-muscle',
    'khsup': 'kh-supinator-muscle',
    'khedm': 'kh-extensor-digiti-minimi-muscle',
    'khei': 'kh-extensor-indicis-muscle',
    'khapb': 'kh-abductor-pollicis-brevis-muscle',
    'khfpb': 'kh-flexor-pollicis-brevis-muscle',
    'khop': 'kh-opponens-pollicis-muscle',
    'rpsits': 'radiopaedia-rotator-cuff-mnemonic',
    'khrc': 'kh-rotator-cuff',
    'rphand': 'radiopaedia-hand-intrinsic-mnemonic',
    'wpio': 'wp-interosseous-muscles-hand',
    'gploaf': 'gpnotebook-loaf-muscles',
}
_kh = lambda slug, title: {'id': 'kh-' + slug, 'title': title + ' (Kenhub)', 'publisher': 'kenhub',
                           'url': 'https://www.kenhub.com/en/library/anatomy/' + slug, 'licence': 'all rights reserved; read and cite only',
                           'use': 'cite', 'lang': 'en'}
SOURCES2 = [
    {'id': 'uams-upper-limb-muscles', 'title': 'Muscles of the upper limb (UAMS anatomy tables)', 'publisher': 'uams',
     'url': 'https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-upper-limb/',
     'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'},
    _kh('flexor-carpi-radialis-muscle', 'Flexor carpi radialis muscle'),
    _kh('supinator-muscle', 'Supinator muscle'),
    _kh('extensor-digiti-minimi-muscle', 'Extensor digiti minimi muscle'),
    _kh('extensor-indicis-muscle', 'Extensor indicis muscle'),
    _kh('abductor-pollicis-brevis-muscle', 'Abductor pollicis brevis muscle'),
    _kh('flexor-pollicis-brevis-muscle', 'Flexor pollicis brevis muscle'),
    _kh('opponens-pollicis-muscle', 'Opponens pollicis muscle'),
    {'id': 'kh-rotator-cuff', 'title': 'Rotator cuff (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/the-rotator-cuff',
     'licence': 'all rights reserved; read and cite only', 'use': 'cite', 'lang': 'en'},
    {'id': 'radiopaedia-rotator-cuff-mnemonic', 'title': 'Rotator cuff (mnemonic) (Radiopaedia)', 'publisher': 'radiopaedia',
     'url': 'https://radiopaedia.org/articles/rotator-cuff-mnemonic', 'licence': 'CC BY-NC-SA 3.0', 'use': 'cite', 'lang': 'en'},
    {'id': 'radiopaedia-hand-intrinsic-mnemonic', 'title': 'Intrinsic muscles of the hand (mnemonic) (Radiopaedia)', 'publisher': 'radiopaedia',
     'url': 'https://radiopaedia.org/articles/intrinsic-muscles-of-the-hand-mnemonic', 'licence': 'CC BY-NC-SA 3.0', 'use': 'cite', 'lang': 'en'},
    {'id': 'wp-interosseous-muscles-hand', 'title': 'Interosseous muscles of the hand (Wikipedia)', 'publisher': 'wikipedia',
     'url': 'https://en.wikipedia.org/wiki/Interosseous_muscles_of_the_hand', 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'},
    {'id': 'gpnotebook-loaf-muscles', 'title': 'LOAF muscles (GPnotebook)', 'publisher': 'gpnotebook',
     'url': 'https://gpnotebook.com/pages/musculoskeletal-medicine/loaf-muscles', 'licence': 'all rights reserved; read and cite only', 'use': 'cite', 'lang': 'en'},
]

# nerve phrases (en with article, vi)
_N = {
    'pect': ('the lateral and medial pectoral nerves', 'thần kinh ngực ngoài và thần kinh ngực trong'),
    'medpect': ('the medial pectoral nerve', 'thần kinh ngực trong'),
    'subcl': ('the nerve to subclavius', 'thần kinh cơ dưới đòn'),
    'ltn': ('the long thoracic nerve', 'thần kinh ngực dài'),
    'ax': ('the axillary nerve', 'thần kinh nách'),
    'ssc': ('the suprascapular nerve', 'thần kinh trên vai'),
    'lss': ('the lower subscapular nerve', 'thần kinh dưới vai dưới'),
    'uls': ('the upper and lower subscapular nerves', 'thần kinh dưới vai trên và thần kinh dưới vai dưới'),
    'mc': ('the musculocutaneous nerve', 'thần kinh cơ bì'),
    'rad': ('the radial nerve', 'thần kinh quay'),
    'pin': ('the deep branch of the radial nerve (posterior interosseous nerve)', 'nhánh sâu thần kinh quay (thần kinh gian cốt sau)'),
    'med': ('the median nerve', 'thần kinh giữa'),
    'ain': ('the anterior interosseous branch of the median nerve', 'nhánh gian cốt trước của thần kinh giữa'),
    'fdp': ('the median nerve (anterior interosseous branch, lateral half) and the ulnar nerve (medial half)',
            'thần kinh giữa (nhánh gian cốt trước, nửa ngoài) và thần kinh trụ (nửa trong)'),
    'rec': ('the recurrent branch of the median nerve', 'nhánh quặt ngược (nhánh mô cái) của thần kinh giữa'),
    'uln': ('the ulnar nerve', 'thần kinh trụ'),
    'dun': ('the deep branch of the ulnar nerve', 'nhánh sâu thần kinh trụ'),
    'lumb': ('the median nerve (lateral two) and the deep branch of the ulnar nerve (medial two)',
             'thần kinh giữa (hai cơ ngoài) và nhánh sâu thần kinh trụ (hai cơ trong)'),
}
NERVE = {
    'pectoralis_major': 'pect', 'pectoralis_minor': 'medpect', 'subclavius': 'subcl', 'serratus_anterior': 'ltn',
    'deltoid': 'ax', 'supraspinatus': 'ssc', 'infraspinatus': 'ssc', 'teres_minor': 'ax', 'teres_major': 'lss',
    'subscapularis': 'uls', 'biceps_brachii': 'mc', 'coracobrachialis': 'mc', 'brachialis': 'mc', 'triceps_brachii': 'rad',
    'anconeus': 'rad', 'pronator_teres': 'med', 'flexor_carpi_radialis': 'med', 'palmaris_longus': 'med',
    'flexor_carpi_ulnaris': 'uln', 'flexor_digitorum_superficialis': 'med', 'flexor_digitorum_profundus': 'fdp',
    'flexor_pollicis_longus': 'ain', 'pronator_quadratus': 'ain', 'brachioradialis': 'rad',
    'extensor_carpi_radialis_longus': 'rad', 'extensor_carpi_radialis_brevis': 'rad', 'supinator': 'pin',
    'extensor_digitorum': 'pin', 'extensor_digiti_minimi': 'pin', 'extensor_carpi_ulnaris': 'pin',
    'abductor_pollicis_longus': 'pin', 'extensor_pollicis_brevis': 'pin', 'extensor_pollicis_longus': 'pin',
    'extensor_indicis': 'pin', 'abductor_pollicis_brevis': 'rec', 'flexor_pollicis_brevis': 'rec', 'opponens_pollicis': 'rec',
    'adductor_pollicis': 'dun', 'abductor_digiti_minimi_hand': 'dun', 'flexor_digiti_minimi_brevis_hand': 'dun',
    'opponens_digiti_minimi': 'dun', 'lumbricals_hand': 'lumb', 'palmar_interossei': 'dun', 'dorsal_interossei_hand': 'dun',
}
NERVE_SRC = ['wp', 'uams']

# artery phrases (en with article, vi) and the sources per muscle
_A = {
    'pecbr': ('the pectoral branch of the thoracoacromial artery', 'nhánh ngực của động mạch cùng vai ngực'),
    'clavbr': ('the clavicular branch of the thoracoacromial artery', 'nhánh đòn của động mạch cùng vai ngực'),
    'latth': ('the lateral thoracic artery', 'động mạch ngực ngoài'),
    'pch': ('the posterior circumflex humeral artery', 'động mạch mũ cánh tay sau'),
    'ssa': ('the suprascapular artery', 'động mạch trên vai'),
    'csa': ('the circumflex scapular artery', 'động mạch mũ vai'),
    'sub': ('the subscapular artery', 'động mạch dưới vai'),
    'brach': ('the brachial artery', 'động mạch cánh tay'),
    'radrec': ('the radial recurrent artery', 'động mạch quặt ngược quay'),
    'deep': ('the deep artery of the arm', 'động mạch cánh tay sâu'),
    'iorec': ('the recurrent interosseous artery', 'động mạch quặt ngược gian cốt'),
    'uln': ('the ulnar artery', 'động mạch trụ'),
    'rad': ('the radial artery', 'động mạch quay'),
    'aia': ('the anterior interosseous artery', 'động mạch gian cốt trước'),
    'pia': ('the posterior interosseous artery', 'động mạch gian cốt sau'),
    'sup': ('the radial recurrent and recurrent interosseous arteries', 'động mạch quặt ngược quay và động mạch quặt ngược gian cốt'),
    'fcr': ('branches of the ulnar and radial arteries', 'các nhánh của động mạch trụ và động mạch quay'),
    'spb': ('the superficial palmar branch of the radial artery', 'nhánh gan tay nông của động mạch quay'),
    'dpa': ('the deep palmar arch', 'cung động mạch gan tay sâu'),
    'spa': ('the superficial palmar arch', 'cung động mạch gan tay nông'),
    'pma': ('the palmar metacarpal arteries', 'các động mạch gan đốt bàn tay'),
    'dma': ('the dorsal and palmar metacarpal arteries', 'các động mạch mu đốt bàn tay và gan đốt bàn tay'),
}
BLOOD = {
    'pectoralis_major': ('pecbr', ['wp', 'uams']), 'pectoralis_minor': ('pecbr', ['wp', 'uams']),
    'subclavius': ('clavbr', ['wp', 'uams']), 'serratus_anterior': ('latth', ['wp', 'uams']),
    'deltoid': ('pch', ['wp', 'uams']), 'supraspinatus': ('ssa', ['wp', 'uams']), 'infraspinatus': ('ssa', ['wp', 'uams']),
    'teres_minor': ('csa', ['wp', 'uams']), 'teres_major': ('csa', ['wp', 'uams']), 'subscapularis': ('sub', ['wp', 'uams']),
    'biceps_brachii': ('brach', ['wp', 'uams']), 'coracobrachialis': ('brach', ['wp', 'uams']),
    'brachialis': ('radrec', ['wp', 'uams']), 'triceps_brachii': ('deep', ['wp', 'uams']), 'anconeus': ('iorec', ['wp', 'uams']),
    'pronator_teres': ('uln', ['wp', 'uams']), 'flexor_carpi_radialis': ('fcr', ['wp', 'uams', 'khfcr']),
    'palmaris_longus': ('uln', ['wp', 'uams']), 'flexor_carpi_ulnaris': ('uln', ['wp', 'uams']),
    'flexor_digitorum_superficialis': ('uln', ['wp', 'uams']), 'flexor_digitorum_profundus': ('aia', ['wp', 'uams']),
    'flexor_pollicis_longus': ('aia', ['wp', 'uams']), 'pronator_quadratus': ('aia', ['wp', 'uams']),
    'brachioradialis': ('radrec', ['wp', 'uams']), 'extensor_carpi_radialis_longus': ('rad', ['wp', 'uams']),
    'extensor_carpi_radialis_brevis': ('rad', ['wp', 'uams']), 'supinator': ('sup', ['wp', 'uams', 'khsup']),
    'extensor_digitorum': ('pia', ['wp', 'uams']), 'extensor_digiti_minimi': ('pia', ['wp', 'khedm']),
    'extensor_carpi_ulnaris': ('uln', ['wp', 'uams']), 'abductor_pollicis_longus': ('pia', ['wp', 'uams']),
    'extensor_pollicis_brevis': ('pia', ['wp', 'uams']), 'extensor_pollicis_longus': ('pia', ['wp', 'uams']),
    'extensor_indicis': ('pia', ['uams', 'khei']), 'abductor_pollicis_brevis': ('spb', ['uams', 'khapb']),
    'flexor_pollicis_brevis': ('spb', ['uams', 'khfpb']), 'opponens_pollicis': ('spb', ['uams', 'khop']),
    'adductor_pollicis': ('dpa', ['wp', 'uams']), 'abductor_digiti_minimi_hand': ('uln', ['wp', 'uams']),
    'flexor_digiti_minimi_brevis_hand': ('uln', ['wp', 'uams']), 'opponens_digiti_minimi': ('uln', ['wp', 'uams']),
    'lumbricals_hand': ('spa', ['wp', 'uams']), 'palmar_interossei': ('pma', ['wp', 'uams']),
    'dorsal_interossei_hand': ('dma', ['wp', 'uams']),
}

# real mnemonics: (id, [muscles], en text, vi text, en why, vi why, [source keys])
TIPS = [
    ('sits', ['supraspinatus', 'infraspinatus', 'teres_minor', 'subscapularis'],
     'SITS: the four rotator cuff muscles. Supraspinatus, Infraspinatus, Teres minor, Subscapularis.',
     '“SITS” (giữ nguyên tiếng Anh): bốn cơ chóp xoay. Supraspinatus (cơ trên gai), Infraspinatus (cơ dưới gai), Teres minor (cơ tròn bé), Subscapularis (cơ dưới vai).',
     'The first three insert on the greater tubercle of the humerus in that order from top to bottom; subscapularis inserts alone on the lesser tubercle.',
     'Ba cơ đầu bám tận vào củ lớn xương cánh tay theo thứ tự từ trên xuống; cơ dưới vai bám tận riêng vào củ bé.',
     ['rpsits', 'khrc']),
    ('padab', ['palmar_interossei', 'dorsal_interossei_hand'],
     'PAD-DAB: Palmar interossei ADduct, Dorsal interossei ABduct the fingers.',
     '“PAD-DAB” (giữ nguyên tiếng Anh): Palmar ADduct, Dorsal ABduct. Các cơ gian cốt gan tay khép, các cơ gian cốt mu tay dạng các ngón tay.',
     'Adduction and abduction are measured from the line through the middle finger.',
     'Khép và dạng các ngón tay được tính theo đường trục đi qua ngón giữa.',
     ['wpio', 'rphand']),
    ('loaf', ['lumbricals_hand', 'opponens_pollicis', 'abductor_pollicis_brevis', 'flexor_pollicis_brevis'],
     'LOAF: the hand muscles the median nerve supplies. Lateral two Lumbricals, Opponens pollicis, Abductor pollicis brevis, Flexor pollicis brevis.',
     '“LOAF” (giữ nguyên tiếng Anh): các cơ bàn tay do thần kinh giữa chi phối. Lumbricals (hai cơ giun ngoài), Opponens pollicis (cơ đối ngón cái), Abductor pollicis brevis (cơ dạng ngón cái ngắn), Flexor pollicis brevis (cơ gấp ngón cái ngắn).',
     'Every other muscle of the hand is supplied by the ulnar nerve.',
     'Các cơ còn lại của bàn tay do thần kinh trụ chi phối.',
     ['rphand', 'gploaf']),
]
# sources searched for the muscles with no real tip
SEARCHED = ['wp-list-skeletal-muscles', 'tma-pectoral-muscles', 'tma-shoulder-intrinsic', 'tma-anterior-forearm',
            'tma-posterior-forearm', 'tma-hand-muscles', 'radiopaedia-hand-intrinsic-mnemonic', 'wp-anatomy-mnemonics']

# Muscles that tools/muscles/own_pieces.py adds, because no free model has them; tools/muscles/own_pieces_content.py writes their
# cards (build_content.py builds the whole layer from the source model's parts and does not know them).
# fact id, kind, its end, core or extra, vi, en, sources: two or more that agree (the VTT book, p. 94, says the first three)
OWN = {'palmaris_brevis': [
    ('origin.1', 'attachment', 'origin', 'core', 'Cơ gan tay ngắn có nguyên ủy ở bờ trong cân gan tay và mạc giữ gân gấp.',
     'Palmaris brevis arises from the medial margin of the palmar aponeurosis and the flexor retinaculum.',
     ['elsevier-palmaris-brevis', 'kh-palmaris-brevis-muscle', 'wp-palmaris-brevis', 'tma-hand-muscles']),
    ('insertion.2', 'attachment', 'insertion', 'core', 'Cơ gan tay ngắn bám tận vào da bờ trong bàn tay.', 'Palmaris brevis inserts into the skin of the medial border of the hand.',
     ['elsevier-palmaris-brevis', 'wp-palmaris-brevis', 'tma-hand-muscles', 'uams-upper-limb-muscles']),
    ('action', 'function', None, 'core', 'Cơ gan tay ngắn kéo da bờ trong bàn tay về phía giữa gan tay, làm căng da gan bàn tay và làm lòng bàn tay lõm sâu thêm khi nắm.',
     'Palmaris brevis draws the skin of the medial border of the hand towards the middle of the palm; it tenses the skin and deepens the hollow of the palm in a grip.',
     ['uams-upper-limb-muscles', 'pmc-5696130', 'tma-hand-muscles', 'wp-palmaris-brevis']),
    ('nerve', 'innervation', None, 'core', 'Cơ gan tay ngắn do nhánh nông thần kinh trụ chi phối.', 'Palmaris brevis is supplied by the superficial branch of the ulnar nerve.',
     ['uams-upper-limb-muscles', 'kh-palmaris-brevis-muscle', 'elsevier-palmaris-brevis', 'wp-palmaris-brevis']),
    ('blood', 'blood_supply', None, 'extra', 'Cơ gan tay ngắn do cung động mạch gan tay nông cấp máu.', 'Palmaris brevis receives its blood supply from the superficial palmar arch.',
     ['kh-palmaris-brevis-muscle', 'elsevier-palmaris-brevis', 'tma-palmaris-brevis']),
    ('structure', 'structure', None, 'extra', 'Cơ nằm ngay dưới da, trước động mạch trụ và thần kinh trụ ở gan tay.', 'It lies immediately beneath the skin, in front of the ulnar artery and the ulnar nerve in the palm.',
     ['kh-palmaris-brevis-muscle', 'pmc-5696130']),
    ('variant', 'variant', None, 'extra', 'Cơ này hiếm khi vắng mặt: chỉ khoảng 2–3% số người không có cơ này.', 'It is rarely absent: only about 2 to 3% of people lack it.',
     ['anatomyatlases-palmaris-brevis', 'pmc-5696130'])]}
OWN_NAMES = {'palmaris_brevis': ('cơ gan tay ngắn', ['cơ gan tay bì'], 'palmaris brevis')}   # (its other name: YHN, "Giải phẫu chức năng hệ vận động", p. 95; the plates of the arm's muscles)
# a tip: the meaning of the name; why it fits
OWN_TIPS = {'palmaris_brevis': [
    ('name', 'Tên “palmaris brevis” trong tiếng Latin có nghĩa là “cơ ngắn của gan tay” (palma: gan tay, brevis: ngắn); tên tiếng Việt “cơ gan tay ngắn” dịch đúng nghĩa đó.',
     'Palmaris brevis is Latin for “the short one of the palm”: palma, the palm; brevis, short.',
     'Cơ này chỉ nằm gọn trong gan tay, còn cơ gan tay dài đi từ khuỷu tay xuống cân gan tay.', 'It lies within the palm; its long namesake, palmaris longus, runs down to the palm from the elbow.',
     ['anatomyatlases-muscle-terminology', 'etymonline-palmar', 'wp-brevis-muscle'])]}
_read = lambda i, title, publisher, url, licence='not stated; read and cite only': {'id': i, 'title': title, 'publisher': publisher, 'url': url, 'licence': licence, 'use': 'cite', 'lang': 'en'}
OWN_SOURCES = [
    _read('elsevier-palmaris-brevis', 'Palmaris brevis muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-upper-limb/palmaris-brevis-muscle/18491'),
    _kh('palmaris-brevis-muscle', 'Palmaris brevis muscle'),
    _read('wp-palmaris-brevis', 'Palmaris brevis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Palmaris_brevis_muscle', 'CC BY-SA 4.0'),
    _read('tma-palmaris-brevis', 'Palmaris brevis (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/encyclopaedia/p/palmaris-brevis/'),
    _read('pmc-5696130', 'Structural and functional anatomy of the palmaris brevis (Moore and Rice 2017, PMC5696130)', 'pmc', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC5696130/'),
    _read('anatomyatlases-palmaris-brevis', 'Palmaris brevis: variations (Anatomy Atlases)', 'anatomyatlases', 'https://www.anatomyatlases.org/AnatomicVariants/MuscularSystem/Text/P/02Palmaris.shtml'),
    _read('etymonline-palmar', 'palmar (Online Etymology Dictionary)', 'etymonline', 'https://www.etymonline.com/fr/word/palmar'),
    _read('wp-brevis-muscle', 'Brevis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Brevis_muscle', 'CC BY-SA 4.0'),
]
