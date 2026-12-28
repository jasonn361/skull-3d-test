"""The words for the places of the diaphragm (their painted areas: diaphragm_places.py): cards, checked facts, other names, Latin, the
rows of the search index, a memory tip and the questions about vertebral levels; and one line on the diaphragm's own card.

Names (VI): VTT "lỗ thực quản của cơ hoành" (p. 218), "lỗ động mạch chủ của cơ hoành" (p. 167), "cột trụ của cơ hoành" (p. 230), "cột trụ
trái của cơ hoành" (p. 253), "phần thắt lưng của cơ hoành" (p. 264), "vòm hoành phải / trái" (pp. 229, 263, 268); the places VTT does
not name after Hà Nội "Các cơ và mạc của cổ và thân" 2.4. Hà Nội's "trụ phải / trái", "gân trung tâm" and Vinmec's "khe thực quản", "khe
động mạch chủ", "lỗ tĩnh mạch chủ dưới" are kept as "còn gọi". Latin: TA98 A04.4.02 (no term for the domes).

Facts: two agreeing sources each. The aortic level is VTT's (p. 167); it gives none for the other two openings: Hà Nội, TeachMeAnatomy
and Radiopaedia do. Not said on the card, because sources differ: how far the oesophageal hiatus lies from the midline, and that Hà
Nội prints the TWELFTH THORACIC transverse process for the inner end of the lateral arcuate ligament (Gray and Radiopaedia: the first
lumbar one, which is also where the ligament ends on the model).

    /tmp/v/bin/python tools/trunk_muscles/diaphragm_content.py          (idempotent: replaces what it made)
then  python3 tools/soft_questions/build.py --keep thorax_muscles;  python3 -I tools/latin_names/build.py TA98_SQLITE;
      node tools/relations/across.mjs"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from intersections_content import rd, wr  # noqa: E402

TAG = 'made by tools/trunk_muscles/diaphragm_content.py'; BY = 'tools/trunk_muscles'
P = 'content/thorax_muscles/'; ENT = 'muscle.diaphragm'
VTT, YHN, TMA, WP, RP = 'vtt-bai-giang-giai-phau-2026', 'tyh-co-mac-co-than', 'tma-diaphragm', 'wp-diaphragm', 'rp-diaphragm'
CRUS, AORTIC, OESOPH, CAVAL, SPLEEN, LCT = 'wp-crus-of-diaphragm', 'wp-aortic-hiatus', 'wp-esophageal-hiatus', 'wp-vena-caval-foramen', 'wp-spleen', 'lecturio-diaphragm'


def source(sid, title, publisher, url, lang='en', licence='read and cite only'):
    return {'id': sid, 'title': title, 'publisher': publisher, 'url': url, 'licence': licence, 'use': 'cite', 'lang': lang}


WIKI = 'https://en.wikipedia.org/wiki/'
SOURCES = [
    source(RP, 'Diaphragm (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/diaphragm?lang=gb', licence='not stated; read and cite only'),
    source(LCT, 'Diaphragm: Anatomy (Lecturio)', 'lecturio', 'https://www.lecturio.com/concepts/diaphragm', licence='all rights reserved; read and cite only'),
    source(CRUS, "Crus of diaphragm (Wikipedia; text of Gray's Anatomy)", 'wikipedia', WIKI + 'Crus_of_diaphragm', licence='CC BY-SA 4.0'),
    source(AORTIC, 'Aortic hiatus (Wikipedia)', 'wikipedia', WIKI + 'Aortic_hiatus', licence='CC BY-SA 4.0'),
    source(OESOPH, 'Esophageal hiatus (Wikipedia)', 'wikipedia', WIKI + 'Esophageal_hiatus', licence='CC BY-SA 4.0'),
    source(CAVAL, 'Vena caval foramen (Wikipedia)', 'wikipedia', WIKI + 'Vena_caval_foramen', licence='CC BY-SA 4.0'),
    source(SPLEEN, 'Spleen (Wikipedia)', 'wikipedia', WIKI + 'Spleen', licence='CC BY-SA 4.0'),
    source('vinmec-co-hoanh', 'Cơ hoành và thoát vị khe hoành - Vinmec', 'vinmec', 'https://www.vinmec.com/vie/bai-viet/co-hoanh-va-thoat-vi-khe-hoanh-vi', 'vi', 'not stated; read and cite only'),
]

# id: names (vi, also vi, en, also en), Latin, lines: (what the fact is about, vi, en, sources)
PLACES = {
    'caval_opening': (('lỗ tĩnh mạch chủ của cơ hoành', ['lỗ tĩnh mạch chủ dưới'], 'caval opening', ['vena caval foramen', 'foramen for the inferior vena cava']), 'foramen venae cavae', [
        ('identity', 'Lỗ tĩnh mạch chủ nằm trong trung tâm gân, giữa lá phải và lá trước, ngang mức đốt sống ngực VIII.',
         'The caval opening lies in the central tendon, between its right and anterior leaves, at the level of the eighth thoracic vertebra.', (TMA, RP, WP)),
        ('passes', 'Đi qua lỗ này có tĩnh mạch chủ dưới và các nhánh của thần kinh hoành phải.',
         'The inferior vena cava and branches of the right phrenic nerve pass through it.', (YHN, TMA, CAVAL))]),
    'oesophageal_hiatus': (('lỗ thực quản của cơ hoành', ['khe thực quản'], 'oesophageal hiatus', ['oesophageal opening']), 'hiatus oesophageus', [
        ('identity', 'Lỗ thực quản nằm trong phần cơ, hơi lệch về bên trái đường giữa, ngang mức đốt sống ngực X; các sợi của cột trụ phải ôm quanh lỗ.',
         'The oesophageal hiatus lies in the muscular part, slightly to the left of the midline, at the level of the tenth thoracic vertebra; fibres of the right crus encircle it.', (YHN, TMA, WP)),
        ('passes', 'Đi qua lỗ này có thực quản, thân trước và thân sau của thần kinh lang thang, và các nhánh thực quản của mạch vị trái.',
         'The oesophagus, the anterior and posterior vagal trunks and the oesophageal branches of the left gastric vessels pass through it.', (YHN, OESOPH, RP))]),
    'aortic_hiatus': (('lỗ động mạch chủ của cơ hoành', ['khe động mạch chủ'], 'aortic hiatus', ['aortic opening']), 'hiatus aorticus', [
        ('identity', 'Lỗ động mạch chủ nằm trước cột sống, giữa hai cột trụ và sau dây chằng cung giữa, ngang mức đốt sống ngực XII.',
         'The aortic hiatus lies in front of the vertebral column, between the two crura and behind the median arcuate ligament, at the level of the twelfth thoracic vertebra.', (VTT, YHN, AORTIC)),
        ('passes', 'Đi qua lỗ này có động mạch chủ và ống ngực.', 'The aorta and the thoracic duct pass through it.', (VTT, YHN, TMA))]),
    'central_tendon': (('trung tâm gân của cơ hoành', ['gân trung tâm của cơ hoành'], 'central tendon of the diaphragm', []), 'centrum tendineum', [
        ('identity', 'Trung tâm gân là tấm gân hình ba lá nằm gần giữa cơ hoành, hơi lệch ra trước; các sợi cơ từ mọi phía bám tận vào đây.',
         'The central tendon is a thin aponeurosis with three leaves, lying near the centre of the diaphragm but slightly nearer the front; the muscle fibres from all sides are inserted into it.', (YHN, WP, RP)),
        ('pericardium', 'Mặt trên của trung tâm gân dính vào ngoại tâm mạc sợi.', 'Its upper surface is fused to the fibrous pericardium.', (TMA, RP, WP))]),
    'right_crus': (('cột trụ phải của cơ hoành', ['trụ phải của cơ hoành'], 'right crus of the diaphragm', []), 'crus dextrum', [
        ('identity', 'Cột trụ phải bám vào mặt trước của thân ba đốt sống thắt lưng trên (I đến III) và các đĩa gian đốt sống ở giữa; cột trụ này to và dài hơn cột trụ trái.',
         'The right crus arises from the anterior surfaces of the bodies of the upper three lumbar vertebrae (L1 to L3) and the intervertebral discs between them; it is larger and longer than the left crus.', (YHN, CRUS, RP)),
        ('fibres', 'Một số sợi của cột trụ phải bắt chéo sang bên trái và ôm quanh lỗ thực quản.', 'Some of its fibres cross to the left and encircle the oesophageal hiatus.', (YHN, TMA, CRUS))]),
    'left_crus': (('cột trụ trái của cơ hoành', ['trụ trái của cơ hoành'], 'left crus of the diaphragm', []), 'crus sinistrum', [
        ('identity', 'Cột trụ trái bám vào mặt trước của thân hai đốt sống thắt lưng trên (I và II) và đĩa gian đốt sống ở giữa; cột trụ này ngắn hơn cột trụ phải.',
         'The left crus arises from the anterior surfaces of the bodies of the upper two lumbar vertebrae (L1 and L2) and the intervertebral disc between them; it is shorter than the right crus.', (YHN, CRUS, TMA))]),
    'median_arcuate_ligament': (('dây chằng cung giữa', [], 'median arcuate ligament', []), 'lig. arcuatum medianum', [
        ('identity', 'Dây chằng cung giữa là cung gân do bờ trong của hai cột trụ hợp lại ở đường giữa tạo nên; cung này bắt ngang qua phía trước động mạch chủ.',
         'The median arcuate ligament is the tendinous arch formed where the medial borders of the two crura unite in the midline; it crosses in front of the aorta.', (YHN, RP, CRUS))]),
    'medial_arcuate_ligament': (('dây chằng cung trong', [], 'medial arcuate ligament', ['medial lumbocostal arch']), 'lig. arcuatum mediale', [
        ('identity', 'Dây chằng cung trong là chỗ dày lên của mạc phủ phần trên cơ thắt lưng lớn, đi từ thân các đốt sống thắt lưng I và II đến mỏm ngang đốt sống thắt lưng I.',
         'The medial arcuate ligament is a thickening of the fascia covering the upper part of psoas major; it extends from the bodies of the first and second lumbar vertebrae to the transverse process of the first.', (YHN, RP)),
        ('behind', 'Thân giao cảm đi sau dây chằng này.', 'The sympathetic trunk passes behind it.', (YHN, RP, WP))]),
    'lateral_arcuate_ligament': (('dây chằng cung ngoài', [], 'lateral arcuate ligament', ['lateral lumbocostal arch']), 'lig. arcuatum laterale', [
        ('identity', 'Dây chằng cung ngoài là chỗ dày lên của mạc phủ phần trên cơ vuông thắt lưng, đi từ mỏm ngang đốt sống thắt lưng I đến xương sườn XII.',
         'The lateral arcuate ligament is a thickening of the fascia covering the upper part of quadratus lumborum; it extends from the transverse process of the first lumbar vertebra to the twelfth rib.', (RP, WP)),
        ('behind', 'Thần kinh dưới sườn đi sau dây chằng này.', 'The subcostal nerve passes behind it.', (RP, WP))]),
    'sternal_part': (('phần ức của cơ hoành', [], 'sternal part of the diaphragm', []), 'pars sternalis diaphragmatis', [
        ('identity', 'Phần ức gồm các sợi ngắn bám vào mặt sau mỏm mũi kiếm.', 'The sternal part consists of short fibres that arise from the posterior surface of the xiphoid process.', (YHN, CRUS, LCT))]),
    'costal_part': (('phần sườn của cơ hoành', [], 'costal part of the diaphragm', []), 'pars costalis diaphragmatis', [
        ('identity', 'Phần sườn bám vào mặt trong của sáu xương sườn dưới và các sụn sườn tương ứng.', 'The costal part arises from the internal surfaces of the lower six ribs and their cartilages.', (YHN, RP, LCT))]),
    'lumbar_part': (('phần thắt lưng của cơ hoành', [], 'lumbar part of the diaphragm', []), 'pars lumbalis diaphragmatis', [
        ('identity', 'Phần thắt lưng bám vào các đốt sống thắt lưng bằng hai cột trụ, và vào dây chằng cung trong và dây chằng cung ngoài ở mỗi bên.',
         'The lumbar part arises from the lumbar vertebrae by the two crura, and from the medial and lateral arcuate ligaments on each side.', (YHN, RP, TMA))]),
    'right_dome': (('vòm hoành phải', [], 'right dome of the diaphragm', []), None, [
        ('identity', 'Vòm hoành phải úp lên gan và cao hơn vòm hoành trái.', 'The right dome of the diaphragm lies over the liver and is higher than the left dome.', (TMA, RP, LCT, VTT))]),
    'left_dome': (('vòm hoành trái', [], 'left dome of the diaphragm', []), None, [
        ('identity', 'Vòm hoành trái úp lên đáy vị của dạ dày và lách.', 'The left dome of the diaphragm lies over the fundus of the stomach and the spleen.', (VTT, LCT, SPLEEN))]),
}
NAME = {'vi': 'cơ hoành', 'en': 'diaphragm'}
cid = lambda k: f'{ENT}.{k}'                      # noqa: E731
fid = lambda k, what='identity': f'f.diaphragm.{k}.{what}'  # noqa: E731
# the line on the diaphragm's own card
OPENINGS = {'vi': 'Ba lỗ lớn: lỗ tĩnh mạch chủ (ngang đốt sống ngực VIII), lỗ thực quản (ngang đốt sống ngực X) và lỗ động mạch chủ (ngang đốt sống ngực XII).',
            'en': 'Three large openings: the caval opening (level with T8), the oesophageal hiatus (T10) and the aortic hiatus (T12).',
            'facts_in_text': [fid(k) for k in ('caval_opening', 'oesophageal_hiatus', 'aortic_hiatus')]}

# the origin on the cards: the crura by the name VTT gives them
CRURA = ('trụ phải tới L3, trụ trái tới L2', 'cột trụ phải tới L3, cột trụ trái tới L2')

LETTERS = {'vi': '“Vena cava” có 8 chữ cái, “oesophagus” có 10, “aortic hiatus” có 12 (giữ nguyên tiếng Anh): lỗ tĩnh mạch chủ ngang T8, lỗ thực quản ngang T10, lỗ động mạch chủ ngang T12.',
           'en': 'Count the letters: vena cava has 8 and passes at T8, oesophagus has 10 and passes at T10, aortic hiatus has 12 and lies at T12.'}
WHY = {'vi': 'Mỗi lỗ thấp hơn lỗ trước hai đốt sống và nằm lùi ra sau hơn.', 'en': 'Each opening lies two vertebrae lower than the one before, and further back.'}

VERTEBRA = {'t8': ('đốt sống ngực VIII', 'eighth thoracic vertebra (T8)'), 't10': ('đốt sống ngực X', 'tenth thoracic vertebra (T10)'), 't12': ('đốt sống ngực XII', 'twelfth thoracic vertebra (T12)'),
            'l1': ('đốt sống thắt lưng I', 'first lumbar vertebra (L1)'), 'l2': ('đốt sống thắt lưng II', 'second lumbar vertebra (L2)'), 'l3': ('đốt sống thắt lưng III', 'third lumbar vertebra (L3)'),
            'l4': ('đốt sống thắt lưng IV', 'fourth lumbar vertebra (L4)')}
LEVEL = {'t8': 'caval_opening', 't10': 'oesophageal_hiatus', 't12': 'aortic_hiatus'}
ASK = [(place, at, ('t12', 't8', 'l2', 't10') if at == 't10' else ('l2', 't10', 't8', 't12') if at == 't8' else ('t10', 't12', 'l2', 't8'),
        {'vi': f'{PLACES[place][0][0][0].upper()}{PLACES[place][0][0][1:]} nằm ngang mức đốt sống nào?', 'en': f'Which vertebra lies level with the {PLACES[place][0][2]}?'}, LEVEL) for at, place in LEVEL.items()]
ASK += [(place, at, order, {'vi': f'{PLACES[place][0][0][0].upper()}{PLACES[place][0][0][1:]} bám xuống thấp nhất tới đốt sống nào?', 'en': f'What is the lowest vertebra the {PLACES[place][0][2]} arises from?'},
         {'l3': 'right_crus', 'l2': 'left_crus'}) for place, at, order in (('right_crus', 'l3', ('l2', 'l4', 'l3', 'l1')), ('left_crus', 'l2', ('l4', 'l2', 'l1', 'l3')))]


def main():
    S = rd('content/sources.json'); new = {x['id'] for x in SOURCES}; have = {x['id'] for x in S['sources']}
    S['sources'] += [x for x in SOURCES if x['id'] not in have]; missing = {s for *_, L in PLACES.values() for *_, src in L for s in src} - have - new
    if missing:
        raise SystemExit(f'no such source: {missing}')
    wr(S, 'content/sources.json')
    # the facts
    F = rd(P + 'facts.json'); mine = {fid(k, what) for k, (_, _, L) in PLACES.items() for what, *_ in L}; F['facts'] = [f for f in F['facts'] if f['id'] not in mine]
    for k, (_, _, L) in PLACES.items():
        for what, vi, en, src in L:
            F['facts'].append({'id': fid(k, what), 'about': cid(k), 'kind': 'identity' if what == 'identity' else 'relation', 'object': NAME, 'text': {'vi': vi, 'en': en}, 'depth': 'core',
                               'status': 'cross_checked', 'sources': [{'ref': s} for s in src], 'neighbours': []})
    # the cards, and a line on the diaphragm's own
    C = rd(P + 'cards.json'); C['cards'] = [c for c in C['cards'] if c['id'] not in {cid(k) for k in PLACES}]
    for k, ((vi, vi2, en, _), _, L) in PLACES.items():
        C['cards'].append({'id': cid(k), 'type': 'landmark', 'part': ENT, 'kind': 'area', 'depth': 'core', 'regions': ['t_thorax'], 'names': {'vi': vi, 'vi_alt': vi2, 'en': en, 'vi_draft': False},
                           'text': {'core': [{'vi': a, 'en': b, 'facts_in_text': [fid(k, what)]} for what, a, b, _ in L], 'extra': []}, 'facts': [fid(k, what) for what, *_ in L],
                           'source': TAG, 'found_by': 'the shape of the part (tools/trunk_muscles/diaphragm_places.py)'})
    own = next(c for c in C['cards'] if c['id'] == ENT); core = [x for x in own['text']['core'] if x.get('facts_in_text') != OPENINGS['facts_in_text']]
    at = next(i for i, x in enumerate(core) if 'f.diaphragm.insertion' in x.get('facts_in_text', [])) + 1; own['text']['core'] = core[:at] + [OPENINGS] + core[at:]
    for line in [f['text'] for f in F['facts'] if f['id'] == 'f.diaphragm.origin'] + [x for c in C['cards'] if c['id'].startswith(ENT) for x in c['text']['core']]:
        if '(' + CRURA[0] in line['vi']:
            line['vi'] = line['vi'].replace('(' + CRURA[0], '(' + CRURA[1])
    wr(F, P + 'facts.json'); wr(C, P + 'cards.json')
    # the memory tip: beside the one on the phrenic nerve
    T = rd(P + 'tips.json'); tips = T['parts'][ENT]['tips'] = [t for t in T['parts'][ENT]['tips'] if not t['id'].startswith('diaphragm.r2')]; refers = [ENT] + [cid(k) for k in LEVEL.values()]
    tip = lambda i, langs, origin, text, why: {'id': i, 'subject': ENT, 'kind': 'rule', 'rating': 'clean', 'langs': langs, 'origin': origin, 'text': text, 'why': why, 'refers_to': refers,      # noqa: E731
                                               'checked': {'vi_reader': None, 'status': 'checked'}}
    tips += [tip('diaphragm.r2', ['en'], {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': TMA}], 'wording_copied': False}, LETTERS, WHY),
             tip('diaphragm.r2.vi', ['vi'], {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': 'diaphragm.r2', 'sources': [{'ref': TMA}], 'wording_copied': False}, {'vi': LETTERS['vi']}, {'vi': WHY['vi']})]
    wr(T, P + 'tips.json')
    # the questions about levels
    Q = rd(P + 'questions.json'); Q['questions'] = [q for q in Q['questions'] if q.get('by') != BY]; ver = lambda x: f'vertebra_{x}'                                  # noqa: E731
    for place, at, order, prompt, told in ASK:
        Q['questions'].append({'item': cid(place), 'depth': 'core', 'id': f'mcq.number:{cid(place)}:level', 'kind': 'mcq', 'template': 'number', 'fact': fid(place), 'facts': [fid(place)], 'prompt': prompt,
                               'options': [ver(x) for x in order], 'option_names': {ver(x): dict(zip(('vi', 'en'), VERTEBRA[x])) for x in order}, 'answer': ver(at),
                               'why': {ver(x): fid(told[x]) for x in order if x in told}, 'by': BY})
    wr(Q, P + 'questions.json')
    # search, other names, Latin
    I = rd('content/index.json'); A = rd('content/alt_names.json'); M = rd('tools/latin_names/manual.json')
    for k, ((vi, vi2, en, en2), la, _) in PLACES.items():
        I['entities'][cid(k)] = {'pack': 'thorax_muscles', 'layer': 'muscle', 'vi': vi, 'en': en, 'in3d': True, 'part': ENT, 'region': True}
        A['names'].pop(cid(k), None); M[cid(k)] = la
        if vi2 or en2:
            A['names'][cid(k)] = {a: b for a, b in (('vi', vi2), ('en', en2)) if b}
    wr(I, 'content/index.json'); wr(A, 'content/alt_names.json'); wr(dict(sorted(M.items())), 'tools/latin_names/manual.json'); print(f'{len(PLACES)} places, {len(mine)} facts, {len(ASK)} questions about levels')


if __name__ == '__main__':
    main()
