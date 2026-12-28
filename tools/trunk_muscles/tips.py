"""Memory tips for the trunk muscles (person 2026-12-18: memory tips on every muscle card, real sourced mnemonics
only, where real ones exist). Same schema as content/skull/tips.json. A circulating English mnemonic is quoted
as is in both views (the person's exception, 2026-12-16), with its meaning spelled out in Vietnamese.

CHECKED: for every muscle with no real tip, the sources searched (layer_check "memory tips looked for").
"""
SOURCES = {
    'kh-erector-spinae': ('Erector spinae muscles (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/erector-spinae-muscles'),
    'radiopaedia-erector-spinae-mnemonic': ('Erector spinae muscles (mnemonic) (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/erector-spinae-muscles-mnemonic-1'),
    'wp-erector-spinae': ('Erector spinae muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Erector_spinae_muscles'),
    'kh-phrenic-nerve': ('Phrenic nerve (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/phrenic-nerve'),
    'tma-phrenic-nerve': ('The phrenic nerve (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/nerves/phrenic/'),
    'kh-latissimus-dorsi': ('Latissimus dorsi muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/latissimus-dorsi-muscle'),
}
_ILS = ['muscle.iliocostalis', 'muscle.longissimus', 'muscle.spinalis']


def _tip(tid, subject, srcs, vi, en, why_vi, why_en, refers):
    return {'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
            'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': s} for s in srcs], 'wording_copied': True},
            'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
            'checked': {'vi_reader': None, 'status': 'checked'}}


def _pair(tid, subject, srcs, vi, en, why_vi, why_en, refers):
    """the English mnemonic (EN view) and its Vietnamese twin (VI view: the app shows no circulating-en tip there),
    which quotes the English words and spells out their meaning (person's exception, 2026-12-16)"""
    en_tip = _tip(tid, subject, srcs, vi, en, why_vi, why_en, refers)
    vi_tip = {'id': tid + '.vi', 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
              'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tid, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
              'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': refers, 'checked': {'vi_reader': None, 'status': 'checked'}}
    return [en_tip, vi_tip]


_ils = ('“I Like Standing” (giữ nguyên tiếng Anh): ba cột của cơ dựng sống, từ ngoài vào trong. Iliocostalis (cơ chậu sườn), Longissimus (cơ dài), Spinalis (cơ gai).',
        'I Like Standing: the three columns of erector spinae, from lateral to medial. Iliocostalis, Longissimus, Spinalis.',
        'Cơ chậu sườn nằm ngoài cùng, bám vào các góc sườn; cơ gai nằm sát các mỏm gai. Cơ dựng sống giữ cho ta đứng thẳng.',
        'Iliocostalis is the most lateral, on the rib angles; spinalis lies next to the spinous processes. Erector spinae keeps us standing upright.')
TIPS = {
    m: _pair(m.split('.')[1] + '.r1', m, ['kh-erector-spinae', 'radiopaedia-erector-spinae-mnemonic', 'wp-erector-spinae'], *_ils, _ILS) for m in _ILS
}
TIPS['muscle.diaphragm'] = _pair('diaphragm.r1', 'muscle.diaphragm', ['kh-phrenic-nerve', 'tma-phrenic-nerve'],
    '“C3, 4, 5 keep the diaphragm alive” (giữ nguyên tiếng Anh): thần kinh hoành xuất phát từ các rễ thần kinh cổ C3, C4 và C5.',
    'C3, 4, 5 keep the diaphragm alive: the phrenic nerve arises from the C3, C4 and C5 roots.',
    'Thần kinh hoành là thần kinh vận động duy nhất của cơ hoành; tổn thương tủy cổ trên C3 làm ngừng thở.',
    'The phrenic nerve is the only motor nerve of the diaphragm; a spinal cord injury above C3 stops breathing.',
    ['muscle.diaphragm'])
TIPS['muscle.latissimus_dorsi'] = _pair('latissimus_dorsi.r1', 'muscle.latissimus_dorsi', ['kh-latissimus-dorsi', 'anatomyzone-p-5163'],
    '“The lady between two majors” (giữ nguyên tiếng Anh): cơ lưng rộng (Lady, latissimus) bám vào đáy rãnh gian củ, giữa cơ ngực lớn (pectoralis major) và cơ tròn lớn (teres major).',
    'The lady between two majors: latissimus dorsi (the lady) inserts on the floor of the intertubercular sulcus, between pectoralis major and teres major.',
    'Cơ ngực lớn bám vào mép ngoài của rãnh, cơ tròn lớn bám vào mép trong, còn cơ lưng rộng bám vào đáy rãnh ở giữa.',
    'Pectoralis major attaches to the lateral lip, teres major to the medial lip, and latissimus dorsi to the floor between them.',
    ['muscle.latissimus_dorsi', 'humerus.intertubercular_sulcus'])
# searched, no real mnemonic found for the muscle itself (2026-12-18)
_BACK = ['tma-back-superficial', 'tma-back-intermediate', 'tma-back-intrinsic', 'wp-anatomy-mnemonics', 'kh-mnemonics']
_THX = ['tma-thoracic-cage-muscles', 'kh-intercostal-muscles', 'wp-anatomy-mnemonics', 'kh-mnemonics']
_ABD = ['sp-abdominal-wall', 'uams-abdomen-muscles', 'wp-anatomy-mnemonics', 'kh-mnemonics']
_PEL = ['tma-pelvic-floor', 'sp-pelvic-floor', 'luc-pelvis-muscles', 'wp-anatomy-mnemonics', 'kh-mnemonics']
GROUP_SEARCHED = {
    'back': (_BACK, ['trapezius', 'rhomboid_major', 'rhomboid_minor', 'levator_scapulae', 'serratus_posterior_superior', 'serratus_posterior_inferior',
                     'splenius_capitis', 'splenius_cervicis', 'semispinalis', 'multifidus', 'rotatores', 'interspinales', 'intertransversarii']),
    'thorax': (_THX, ['levatores_costarum', 'external_intercostals', 'internal_intercostals', 'innermost_intercostals', 'subcostales', 'transversus_thoracis']),
    'abdomen': (_ABD, ['rectus_abdominis', 'pyramidalis', 'external_oblique', 'internal_oblique', 'cremaster', 'transversus_abdominis', 'quadratus_lumborum']),
    'pelvis': (_PEL, ['levator_ani', 'coccygeus', 'superficial_transverse_perineal', 'bulbospongiosus', 'ischiocavernosus', 'deep_transverse_perineal',
                      'external_urethral_sphincter', 'external_anal_sphincter']),
}
CHECKED = {'muscle.' + m: srcs for srcs, ms in GROUP_SEARCHED.values() for m in ms}
