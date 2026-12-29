"""The belly's organs: their systems, names, headings, relations, memory tips and colours, for tools/organs/build_content.py
(ORGANS=belly python3 tools/organs/build_content.py [member ...]). What the cards say: texts.py; the landmarks:
landmark_data.py; the sources: refs.py.

Names and headings follow the VTT lecture (Bài giảng Giải phẫu, ĐH Võ Trường Toản, 2026), chapter IX: phúc mạc (p. 222),
dạ dày (p. 230), ruột non (p. 235), ruột già (p. 239), khối tá tụy (p. 251), lách (p. 257), gan và đường mật (p. 262). A
heading that would hold one part alone is that part's own row (coordinator, 2026-12-22). The spleen stands with the digestive
organs, as in that chapter, in both languages; its English card says that it is a lymphoid organ (coordinator, 2026-12-28).

One language alone (person and coordinator, 2026-12-28): the English books teach the duodenum as the first part of the small
intestine, the VTT lecture together with the pancreas (LISTED). A fact, a tip or a row that only one language's books have
stands in that language alone."""
from pieces import PIECES
from refs import SOURCES, ids                                                    # noqa: F401  (SOURCES: read by build_content.py)
import texts

LOCALIZED = True          # each language has its own sentences and needs two sources of its own for each (build_content.py)
# ---------------------------------------------------------------- body systems and places
MEMBERS = {
    'abdomen_digestive': {'layer': 'digestive', 'label': {'vi': 'Hệ tiêu hóa ở bụng', 'en': 'Digestive system of the abdomen'},
                          'textbook': 'VTT chương IX: 9.2.5 (phần bụng của thực quản), phúc mạc, dạ dày, ruột non, ruột già, khối tá tụy, lách, gan và đường mật (p. 218-280)'},
    'pelvis_digestive': {'layer': 'digestive', 'label': {'vi': 'Hệ tiêu hóa ở chậu hông', 'en': 'Digestive system of the pelvis'},
                         'textbook': 'VTT chương IX, ruột già: kết tràng xích ma, trực tràng, ống hậu môn (p. 243-250)'},
}
PLACES = {
    'abdomen': {'bone_region': 'thorax', 'group': 'trunk', 'region_node': ('o_abdomen', {'vi': 'Bụng', 'en': 'Abdomen'}),
                'after': ('thorax_digestive', 'thorax_respiratory', 'thorax_lymphatic', 'heart_vessels', 'thorax_heart', 'thorax_muscles')},
    'pelvis': {'bone_region': 'pelvis', 'group': 'trunk', 'region_node': ('o_pelvis', {'vi': 'Khung chậu', 'en': 'Pelvis'}),
               'after': ('pelvic_muscles', 'pelvis_joint_cartilages', 'pelvis_ligaments', 'pelvis')},
}
BEFORE = []               # (members that stand before these in the registry whatever their place: the chest has the heart's vessels)
MEMBER = {p[0]: p[1] for p in PIECES}
MEMBER['organ.oesophagus_thoracic'] = 'thorax_digestive'                         # (named here: the abdominal part goes on from it)
LICENCE = ('Models derived from BodyParts3D, (c) The Database Center for Life Science (CC BY-SA 2.1 Japan). Modified; the jejunum, the '
           'ileum, the peritoneum and the bile ducts are built to fit. Shared under CC BY-SA 4.0 '
           '(https://creativecommons.org/licenses/by-sa/4.0/). Full credits: credits.html')

# ---------------------------------------------------------------- names
# entity: (vi, [còn gọi], en, [English alternates], Latin)
NAMES = {
    'organ.oesophagus_thoracic': ('phần ngực của thực quản', [], 'thoracic part of the oesophagus', [], 'pars thoracica'),
    'organ.oesophagus_abdominal': ('phần bụng của thực quản', [], 'abdominal part of the oesophagus', [], 'pars abdominalis'),
    'organ.lesser_omentum': ('mạc nối nhỏ', [], 'lesser omentum', ['gastrohepatic omentum'], 'omentum minus'),
    'organ.greater_omentum': ('mạc nối lớn', [], 'greater omentum', ['great omentum'], 'omentum majus'),
    'organ.transverse_mesocolon': ('mạc treo kết tràng ngang', ['mạc treo đại tràng ngang'], 'transverse mesocolon', [], 'mesocolon transversum'),
    'organ.parietal_peritoneum': ('phúc mạc thành', [], 'parietal peritoneum', [], 'peritoneum parietale'),
    'organ.stomach': ('dạ dày', ['vị'], 'stomach', [], 'gaster'),
    'organ.duodenum': ('tá tràng', ['ruột tá'], 'duodenum', [], 'duodenum'),
    'organ.jejunum': ('hỗng tràng', [], 'jejunum', [], 'jejunum'),
    'organ.ileum': ('hồi tràng', [], 'ileum', [], 'ileum'),
    'organ.mesentery': ('mạc treo ruột non', ['mạc treo tiểu tràng'], 'mesentery', ['mesentery proper'], 'mesenterium'),
    'organ.caecum': ('manh tràng', ['ruột tịt'], 'caecum', ['cecum'], 'caecum'),
    'organ.appendix': ('ruột thừa', ['trùng tràng'], 'appendix', ['vermiform appendix'], 'appendix vermiformis'),
    'organ.ascending_colon': ('kết tràng lên', ['đại tràng lên'], 'ascending colon', [], 'colon ascendens'),
    'organ.transverse_colon': ('kết tràng ngang', ['đại tràng ngang'], 'transverse colon', [], 'colon transversum'),
    'organ.descending_colon': ('kết tràng xuống', ['đại tràng xuống'], 'descending colon', [], 'colon descendens'),
    'organ.sigmoid_colon': ('kết tràng xích ma', ['kết tràng chậu hông', 'kết tràng sigma', 'đại tràng xích ma', 'đại tràng sigma'], 'sigmoid colon', ['pelvic colon'], 'colon sigmoideum'),
    'organ.rectum': ('trực tràng', [], 'rectum', [], 'rectum'),
    'organ.anal_canal': ('ống hậu môn', [], 'anal canal', [], 'canalis analis'),
    'organ.pancreas': ('tụy', [], 'pancreas', [], 'pancreas'),
    'organ.spleen': ('lách', ['tỳ'], 'spleen', [], 'splen'),
    'organ.liver': ('gan', [], 'liver', [], 'hepar'),
    'organ.falciform_ligament': ('dây chằng liềm', ['mạc chằng liềm'], 'falciform ligament', [], 'ligamentum falciforme'),
    'organ.coronary_ligament': ('dây chằng vành', [], 'coronary ligament', [], 'ligamentum coronarium'),
    'organ.right_hepatic_duct': ('ống gan phải', [], 'right hepatic duct', [], 'ductus hepaticus dexter'),
    'organ.left_hepatic_duct': ('ống gan trái', [], 'left hepatic duct', [], 'ductus hepaticus sinister'),
    'organ.common_hepatic_duct': ('ống gan chung', [], 'common hepatic duct', [], 'ductus hepaticus communis'),
    'organ.gallbladder': ('túi mật', [], 'gallbladder', [], 'vesica biliaris'),
    'organ.cystic_duct': ('ống túi mật', [], 'cystic duct', [], 'ductus cysticus'),
    'organ.bile_duct': ('ống mật chủ', [], 'bile duct', ['common bile duct'], 'ductus choledochus'),
}
# the sheets of peritoneum over and between the organs: the page opens without them, one switch puts them on (manifest "sac")
SACS = ['organ.lesser_omentum', 'organ.greater_omentum', 'organ.transverse_mesocolon', 'organ.parietal_peritoneum', 'organ.mesentery']
# the "Side" row of a card: what lies wholly on one side of the body; the rectum and the anal canal lie on the midline; the
# others cross it or change sides, and no side is given for them, whatever the "right" and "left" in a duct's name
SIDES = {'organ.caecum': 'R', 'organ.appendix': 'R', 'organ.ascending_colon': 'R', 'organ.gallbladder': 'R', 'organ.descending_colon': 'L', 'organ.spleen': 'L',
         'organ.rectum': None, 'organ.anal_canal': None}


def side_of(entity):
    return SIDES.get(entity, 'none')


# ---------------------------------------------------------------- headings (VTT's section titles)
# (id, vi, en, Latin or None, children)
GROUPS = [
    ('o_peritoneum', 'phúc mạc', 'peritoneum', 'peritoneum', ['organ.lesser_omentum', 'organ.greater_omentum', 'organ.transverse_mesocolon', 'organ.parietal_peritoneum']),
    ('o_small_intestine', 'ruột non', 'small intestine', 'intestinum tenue', ['organ.duodenum', 'organ.jejunum', 'organ.ileum', 'organ.mesentery']),
    ('o_large_intestine', 'ruột già', 'large intestine', 'intestinum crassum',
     ['organ.caecum', 'organ.appendix', 'organ.ascending_colon', 'organ.transverse_colon', 'organ.descending_colon']),
    ('o_large_intestine_pelvis', 'ruột già', 'large intestine', 'intestinum crassum', ['organ.sigmoid_colon', 'organ.rectum', 'organ.anal_canal']),
    ('o_duodenum_pancreas', 'khối tá tụy', 'duodenum and pancreas', None, ['organ.duodenum', 'organ.pancreas']),
    ('o_liver_biliary', 'gan và đường mật', 'liver and biliary tract', None,
     ['organ.liver', 'organ.falciform_ligament', 'organ.coronary_ligament', 'organ.right_hepatic_duct', 'organ.left_hepatic_duct', 'organ.common_hepatic_duct',
      'organ.gallbladder', 'organ.cystic_duct', 'organ.bile_duct']),
]
TOP = {
    'abdomen_digestive': ['organ.oesophagus_abdominal', 'o_peritoneum', 'organ.stomach', 'o_small_intestine', 'o_large_intestine', 'o_duodenum_pancreas', 'organ.pancreas',
                          'organ.spleen', 'o_liver_biliary'],
    'pelvis_digestive': ['o_large_intestine_pelvis'],
}
# rows of the parts list that stand in one language's list alone: (heading or member, row): the languages
LISTED = {('o_small_intestine', 'organ.duodenum'): ['en'], ('abdomen_digestive', 'organ.pancreas'): ['en'], ('abdomen_digestive', 'o_duodenum_pancreas'): ['vi']}

# ---------------------------------------------------------------- what the cards say
FUNCTION = texts.FUNCTION
MORE = {e: [(key, *f) for key, f in rows] for e, rows in texts.MORE.items()}
GROUP_FACTS = {**texts.GROUP_FACTS, 'o_large_intestine_pelvis': texts.GROUP_FACTS['o_large_intestine']}
BORDERS = [(a, b, key, *f[:3]) for a, b, key, f in texts.BORDERS]

# ---------------------------------------------------------------- relations
# the ends this layer adds to the shared types, and the type its mesenteries need
TYPES = {
    'attaches_to': {'a': ['organ'], 'b': ['organ', 'muscle'], 'phrase_a': {'vi': 'bám vào {b}', 'en': 'attaches to {b}'}, 'phrase_b': {'vi': 'bám vào đây', 'en': 'attaches here'}},
    'forms': {'a': ['organ'], 'b': ['organ'], 'phrase_a': {'vi': 'góp phần tạo nên {b}', 'en': 'helps form {b}'}, 'phrase_b': {'vi': 'tạo nên bởi', 'en': 'formed by'}},
    'suspends': {'a': ['organ'], 'b': ['organ'], 'phrase_a': {'vi': 'treo {b}', 'en': 'suspends {b}'}, 'phrase_b': {'vi': 'được treo bởi {a}', 'en': 'suspended by {a}'}},
}
LINKS = []


def _of(entity, what='function'):
    """the id of a part's own fact"""
    return f'f.{MEMBER[entity]}.{entity.replace(".", "_")}.{what}'


def _on(landmark, what='identity'):
    """the id of a landmark's fact"""
    return f'f.organ.{landmark}.{what}'


def _rows(a, typ, *ends):
    return [('organ.' + a, typ, b if '.' in b or b in ('sacrum', 'coccyx') else 'organ.' + b, fact) for b, fact in ends]


# what a card's own facts already say about another part: (a, type, b, the fact that says it)
RELATED = [
    *_rows('oesophagus_abdominal', 'opens_into', ('stomach', _on('stomach.cardiac_orifice'))),
    *_rows('lesser_omentum', 'attaches_to', ('liver', _of('organ.lesser_omentum')), ('stomach', _of('organ.lesser_omentum')), ('duodenum', _of('organ.lesser_omentum'))),
    *_rows('greater_omentum', 'attaches_to', ('stomach', _of('organ.greater_omentum')), ('transverse_colon', _on('greater_omentum.gastrocolic_ligament')),
           ('spleen', _on('greater_omentum.gastrosplenic_ligament')), ('muscle.diaphragm', _on('greater_omentum.gastrophrenic_ligament'))),
    *_rows('greater_omentum', 'borders', ('jejunum', _of('organ.greater_omentum')), ('ileum', _of('organ.greater_omentum'))),
    *_rows('transverse_mesocolon', 'suspends', ('transverse_colon', _of('organ.transverse_mesocolon'))),
    *_rows('transverse_mesocolon', 'attaches_to', ('pancreas', _on('transverse_mesocolon.root'))),
    *_rows('parietal_peritoneum', 'borders', ('ascending_colon', _on('parietal_peritoneum.right_paracolic_gutter')), ('descending_colon', _on('parietal_peritoneum.left_paracolic_gutter'))),
    *_rows('mesentery', 'suspends', ('jejunum', _of('organ.mesentery')), ('ileum', _of('organ.mesentery'))),
    *_rows('mesentery', 'borders', ('duodenum', _on('mesentery.root', 'more')), ('muscle.psoas_major', _on('mesentery.root', 'more'))),
    *_rows('stomach', 'opens_into', ('duodenum', _on('stomach.pylorus'))),
    *_rows('jejunum', 'continuation_of', ('duodenum', _on('duodenum.duodenojejunal_flexure'))),
    *_rows('ileum', 'continuation_of', ('jejunum', _of('organ.jejunum', 'compare'))),
    *_rows('ileum', 'opens_into', ('caecum', _of('organ.caecum'))),
    *_rows('duodenum', 'borders', ('pancreas', _of('organ.duodenum', 'shape'))),
    *_rows('caecum', 'borders', ('muscle.iliacus', _of('organ.caecum', 'position')), ('muscle.psoas_major', _of('organ.caecum', 'position'))),
    *_rows('appendix', 'attaches_to', ('caecum', _on('appendix.base'))),
    *_rows('ascending_colon', 'continuation_of', ('caecum', _of('organ.ascending_colon'))),
    *_rows('ascending_colon', 'borders', ('liver', _of('organ.ascending_colon'))),
    *_rows('transverse_colon', 'continuation_of', ('ascending_colon', _on('colon.right_flexure'))),
    *_rows('descending_colon', 'continuation_of', ('transverse_colon', _on('colon.left_flexure'))),
    *_rows('spleen', 'borders', ('transverse_colon', _on('spleen.colic_surface')), ('descending_colon', _on('spleen.colic_surface'))),
    *_rows('pancreas', 'opens_into', ('duodenum', _of('organ.pancreas'))),
    *_rows('liver', 'borders', ('muscle.diaphragm', _of('organ.liver', 'bare')), ('duodenum', _on('liver.duodenal_impression')), ('gallbladder', _of('organ.gallbladder', 'shape'))),
    *_rows('falciform_ligament', 'attaches_to', ('liver', _of('organ.falciform_ligament')), ('muscle.diaphragm', _of('organ.falciform_ligament'))),
    *_rows('coronary_ligament', 'attaches_to', ('liver', _of('organ.coronary_ligament')), ('muscle.diaphragm', _of('organ.coronary_ligament'))),
    *_rows('falciform_ligament', 'borders', ('coronary_ligament', _on('coronary_ligament.anterior_layer'))),
    *_rows('right_hepatic_duct', 'forms', ('common_hepatic_duct', _of('organ.right_hepatic_duct'))),
    *_rows('left_hepatic_duct', 'forms', ('common_hepatic_duct', _of('organ.left_hepatic_duct'))),
    *_rows('gallbladder', 'opens_into', ('cystic_duct', _on('gallbladder.neck'))),
    *_rows('common_hepatic_duct', 'forms', ('bile_duct', _on('bile_ducts.cystic_union'))),
    *_rows('cystic_duct', 'forms', ('bile_duct', _on('bile_ducts.cystic_union'))),
    *_rows('bile_duct', 'opens_into', ('duodenum', _of('organ.bile_duct', 'ampulla'))),
    *_rows('rectum', 'continuation_of', ('sigmoid_colon', _of('organ.rectum'))),
    *_rows('rectum', 'borders', ('coccyx', _of('organ.rectum', 'next_to_sacrum'))),
    *_rows('anal_canal', 'continuation_of', ('rectum', _on('anal_canal.anorectal_junction'))),
]
# a tube that goes on in another member: (lower piece, upper piece); the lower piece's function fact says it
CONTINUES = [('organ.oesophagus_abdominal', 'organ.oesophagus_thoracic'), ('organ.sigmoid_colon', 'organ.descending_colon')]

# ---------------------------------------------------------------- memory tips
# Each language has its own (person, 2026-12-28): the Vietnamese ones explain Vietnamese words, the English ones the Latin and
# Greek behind the English names, or are rules that English-speaking students pass on. None is a translation of the other. A part
# without one lists the sources that were searched (TIPS_CHECKED and its own facts').
TIPS_CHECKED = ids('Wm Km')


def _tip(n, subject, lang, kind, src, text, why, *refers):
    """one tip of one language; kind: 'name' (where the name comes from), 'rule' (one that students pass on), 'facts' (the card's own facts)"""
    what = {'name': ('name', 'name-meaning', 'Nghĩa của tên'), 'rule': ('rule', 'circulating-en', 'International mnemonic'), 'facts': ('rule', 'from-facts', 'Mẹo nhớ')}[kind]
    refs = ids(src)
    return {'id': f'organ.{subject}.{lang}{n}', 'subject': 'organ.' + subject, 'kind': what[0], 'rating': 'clean', 'langs': [lang],
            'origin': {'type': what[1], 'label': what[2], 'sources': [{'ref': s} for s in refs], 'wording_copied': False},
            'text': {lang: text}, 'why': {lang: why}, 'refers_to': ['organ.' + r for r in (refers or (subject,))], 'checked': {'vi_reader': None, 'status': 'checked'}}


_PUCKER = ('en', 'rule', 'T:peritoneum Wm',
           'SAD PUCKER: the retroperitoneal organs. Suprarenal glands, Aorta (with the inferior vena cava), Duodenum (except its first part), Pancreas (except its tail), Ureters, '
           'Colon (ascending and descending), Kidneys, (O)Esophagus, Rectum.',
           'These organs lie behind the peritoneum, which covers only their front.')
_TIPS = [
    _tip(1, 'stomach', 'vi', 'name', 'Hv Ht Ho', '“Vị” là dạ dày, “tâm” là tim, “môn” là cửa: tâm vị là phần dạ dày ở gần tim, môn vị là cửa từ dạ dày sang tá tràng.',
         'Tâm vị nằm ngay dưới cơ hoành, gần tim; môn vị có cơ thắt đóng mở như một cánh cửa.'),
    _tip(1, 'stomach', 'en', 'name', 'Mc Dn', 'Cardia comes from the Greek kardia, heart; pylorus is the Greek word for gatekeeper.',
         'The cardia is the part of the stomach nearest to the heart; the pylorus controls what passes into the duodenum.'),
    _tip(1, 'duodenum', 'vi', 'name', 'Ha Lt', 'Một tá là mười hai: tá tràng dài bằng khoảng mười hai ngón tay xếp cạnh nhau.',
         'Mười hai ngón tay xếp cạnh nhau rộng khoảng 25 cm, bằng chiều dài của tá tràng.'),
    _tip(1, 'duodenum', 'en', 'name', 'Dn T:small', 'Duodenum comes from the Latin for twelve: it is about as long as twelve fingers are broad.',
         'Twelve fingers side by side measure about 25 cm.'),
    _tip(1, 'jejunum', 'en', 'name', 'Dn O:bowel', 'Jejunum comes from the Latin jejunus, empty or fasting.', 'It was usually found empty after death.'),
    _tip(1, 'ileum', 'vi', 'name', 'Hh V', '“Hồi” là quanh co: hồi tràng uốn lượn thành nhiều quai.', 'Mỗi quai ruột có hình chữ U.'),
    _tip(1, 'ileum', 'en', 'name', 'Dn G:small', 'Ileum comes from the Greek eilos, twisted.', 'The ileum lies in many twisted coils.'),
    _tip(1, 'caecum', 'vi', 'name', 'Hm Tm', '“Manh” là mù: manh tràng là đoạn ruột có một đầu bịt kín, nên còn gọi là ruột tịt.', 'Đầu dưới của manh tràng bịt kín, đầu trên liên tiếp với kết tràng lên.'),
    _tip(1, 'caecum', 'en', 'name', 'Dn T:caecum', 'Caecum comes from the Latin caecus, blind.', 'Its lower end is closed, like a blind alley.'),
    _tip(1, 'appendix', 'vi', 'name', 'Hu V', '“Trùng” là loài sâu bọ: ruột thừa còn gọi là trùng tràng vì hẹp và dài như con giun.', 'Hình con giun giúp phân biệt ruột thừa với manh tràng có hình túi.', 'appendix', 'caecum'),
    _tip(1, 'appendix', 'en', 'name', 'Dn', 'Vermiform means worm-shaped, from the Latin vermis, worm.', 'The appendix is a narrow tube that hangs from the caecum.'),
    _tip(1, 'sigmoid_colon', 'vi', 'name', 'Tx V', 'Xích ma là tên một chữ cái Hy Lạp, tương ứng với chữ S: kết tràng xích ma uốn cong như chữ S.', 'Đoạn ruột này uốn cong trong chậu hông trước khi tiếp nối với trực tràng.'),
    _tip(1, 'sigmoid_colon', 'en', 'name', 'Ws', 'Sigmoid means shaped like sigma, the Greek letter S.', 'This part of the colon bends in an S before it becomes the rectum.'),
    _tip(1, 'rectum', 'vi', 'name', 'Hr V', '“Trực” là thẳng, nhưng trực tràng lại cong theo xương cùng và xương cụt.', 'Trực tràng nằm sát mặt trước của hai xương này nên có góc cùng.'),
    _tip(1, 'rectum', 'en', 'name', 'Eg T:rectum', 'Rectum comes from the Latin for straight, but the human rectum follows the curve of the sacrum.',
         'The rectum lies directly in front of the sacrum and the coccyx.'),
    _tip(1, 'pancreas', 'en', 'name', 'Dn Eg', 'Pancreas comes from the Greek pan, all, and kreas, flesh.', 'The gland is soft throughout.'),
    _tip(1, 'spleen', 'en', 'rule', 'Aq', '1, 3, 5, 7, 9, 11: the spleen is about 1 inch thick, 3 inches wide and 5 inches long, weighs about 7 ounces and lies between the 9th and 11th ribs.',
         'The odd numbers give its size, its weight and its position in order.'),
    _tip(1, 'lesser_omentum', 'en', 'rule', 'Pd', 'DAVE: what lies at the porta hepatis from front to back. Ducts, Arteries, Vein, Epiploic (omental) foramen.',
         'These structures reach the liver in the free border of the lesser omentum, and the foramen lies behind that border.', 'lesser_omentum', 'liver'),
    _tip(1, 'greater_omentum', 'en', 'rule', 'T:peritoneum D', 'The greater omentum is called the policeman of the abdomen.', 'It moves to an inflamed organ and wraps around it, which limits the spread of infection.'),
    *(_tip(n, s, *_PUCKER, s) for s, n in (('duodenum', 2), ('pancreas', 2), ('ascending_colon', 1), ('descending_colon', 1), ('rectum', 2))),
]


def tips(member, have):
    out = {}
    for t in _TIPS:
        if MEMBER[t['subject']] == member:
            out.setdefault(t['subject'], []).append(t)
    return out


# ---------------------------------------------------------------- colours: (natural, "Colour by bone")
_GUT = '#CB9B88'
LOOK = {
    'organ.oesophagus_abdominal': ('#C98B79', '#B08968'), 'organ.stomach': ('#D8A093', '#E07A5F'),
    'organ.duodenum': ('#D2937F', '#F2A65A'), 'organ.jejunum': ('#DB9C8B', '#E9B872'), 'organ.ileum': ('#E2AE9C', '#F4D58D'),
    'organ.caecum': ('#CFA08C', '#A98467'), 'organ.appendix': ('#D9A795', '#7F5539'), 'organ.ascending_colon': ('#CFA08C', '#B5838D'),
    'organ.transverse_colon': ('#D3A592', '#D4A5A5'), 'organ.descending_colon': (_GUT, '#9D6B73'), 'organ.sigmoid_colon': ('#CFA08C', '#C08081'),
    'organ.rectum': ('#C99583', '#8C5E58'), 'organ.anal_canal': ('#C48C7C', '#6D4C41'),
    'organ.pancreas': ('#E0C08E', '#F6BD60'), 'organ.spleen': ('#7B3F4F', '#84446B'), 'organ.liver': ('#8F4236', '#9E2A2B'),
    'organ.gallbladder': ('#71864A', '#606C38'), 'organ.right_hepatic_duct': ('#8FA05C', '#A7B356'), 'organ.left_hepatic_duct': ('#8FA05C', '#A7B356'),
    'organ.common_hepatic_duct': ('#87985A', '#8A9A3B'), 'organ.cystic_duct': ('#9CAB66', '#BCC26A'), 'organ.bile_duct': ('#7F9250', '#6F7D2C'),
    'organ.lesser_omentum': ('#E6DABB', '#DAD7CD'), 'organ.greater_omentum': ('#E8D29A', '#E9D8A6'), 'organ.transverse_mesocolon': ('#E4D2A6', '#D6CCC2'),
    'organ.mesentery': ('#E7D3A2', '#EDE0A8'), 'organ.parietal_peritoneum': ('#D5D3CB', '#CED4DA'),
    'organ.falciform_ligament': ('#E3DACA', '#E3D5CA'), 'organ.coronary_ligament': ('#DCD2C0', '#D5BDAF'),
}
