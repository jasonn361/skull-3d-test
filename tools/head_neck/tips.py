"""Memory tips of the head and neck muscles (person 2026-12-18: every muscle card has its tips looked for).
Only real tips: (1) circulating mnemonics with two sources (LR6 SO4 for the eye muscles; the skull's own
suprahyoid and pterygoid tips, copied to the muscles they are about); (2) name tips: where the Vietnamese and
English names spell the muscle's two attachments (cơ ức móng: xương ức -> xương móng), checked against the
muscle's own origin/insertion facts. Every other muscle is listed under "checked" with the sources searched.
Writes content/head_muscles/tips.json and content/neck_muscles/tips.json; adds its sources to content/sources.json.
    python3 tools/head_neck/tips.py   (after build_content.py)"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from data import MUSCLES  # noqa: E402

read = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
SRC_NEW = [
    {'id': 'radiopaedia-eom-mnemonic', 'title': 'Extraocular muscle nerve supply (mnemonic) (Radiopaedia)', 'publisher': 'radiopaedia',
     'url': 'https://radiopaedia.org/articles/extraocular-muscle-nerve-supply-mnemonic', 'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'},
    {'id': 'knowmedge-eom-mnemonic', 'title': 'Extraocular muscles cranial nerve innervation (mnemonic) (Knowmedge)', 'publisher': 'knowmedge',
     'url': 'https://knowmedge.com/medical_mnemonics/Anatomy_mnemonics/Extraocular-Muscles-Cranial-Nerve-Innervation/535', 'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'},
]
EYE = ['levator_palpebrae_superioris', 'superior_rectus', 'inferior_rectus', 'medial_rectus', 'lateral_rectus', 'superior_oblique', 'inferior_oblique']
EOM = [{'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
        'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': 'radiopaedia-eom-mnemonic'}, {'ref': 'knowmedge-eom-mnemonic'}], 'wording_copied': True},
        'text': {'vi': '“LR6 SO4, R3” (giữ nguyên tiếng Anh): thần kinh của các cơ ngoài nhãn cầu. Cơ thẳng ngoài (Lateral Rectus): dây VI; cơ chéo trên (Superior Oblique): dây IV; các cơ còn lại (Rest): dây III.',
                 'en': 'LR6 SO4, R3: the nerves of the extra-ocular muscles. Lateral Rectus: CN VI; Superior Oblique: CN IV; the Rest: CN III.'},
        'why': {'vi': 'Cơ nâng mi trên cũng do dây III chi phối.', 'en': 'Levator palpebrae superioris is also supplied by CN III.'}}]
# a Vietnamese word in a name -> the structure it means, and the English stem that names the same structure
WORD = {'ức': ('xương ức', 'sterno', 'sternum'), 'đòn': ('xương đòn', 'cleido', 'clavicle'), 'chũm': ('mỏm chũm', 'mastoid', 'mastoid process'),
        'móng': ('xương móng', 'hyoid', 'hyoid bone'), 'giáp': ('sụn giáp', 'thyro', 'thyroid cartilage'), 'nhẫn': ('sụn nhẫn', 'crico', 'cricoid cartilage'),
        'phễu': ('sụn phễu', 'arytenoid', 'arytenoid cartilage'), 'trâm': ('mỏm trâm', 'stylo', 'styloid process'), 'cằm': ('gai cằm', 'genio', 'chin'),
        'lưỡi': ('lưỡi', 'glossus', 'tongue'), 'hầu': ('hầu', 'pharyngeus', 'pharynx'), 'vai': ('xương vai', 'omo', 'scapula'),
        'hàm': ('xương hàm dưới', 'mylo', 'mandible'), 'khẩu cái': ('khẩu cái', 'palato', 'palate')}
NAME_TIPS = {  # muscle -> the VI words of its name, in order (checked by hand against the origin/insertion facts)
    'sternocleidomastoid': ['ức', 'đòn', 'chũm'], 'sternohyoid': ['ức', 'móng'], 'sternothyroid': ['ức', 'giáp'], 'thyrohyoid': ['giáp', 'móng'],
    'omohyoid': ['vai', 'móng'], 'stylohyoid': ['trâm', 'móng'], 'geniohyoid': ['cằm', 'móng'], 'mylohyoid': ['hàm', 'móng'],
    'genioglossus': ['cằm', 'lưỡi'], 'hyoglossus': ['móng', 'lưỡi'], 'stylopharyngeus': ['trâm', 'hầu'], 'palatopharyngeus': ['khẩu cái', 'hầu'],
    'cricothyroid': ['nhẫn', 'giáp'], 'posterior_crico_arytenoid': ['nhẫn', 'phễu'], 'lateral_crico_arytenoid': ['nhẫn', 'phễu'], 'thyro_arytenoid': ['giáp', 'phễu'],
}
SEARCHED = [{'ref': 'wp-anatomy-mnemonics'}, {'ref': 'radiopaedia-eom-mnemonic'}, {'ref': 'kh-muscle-articles'}, {'ref': 'tma-facial-expression'}]


def main():
    skull = read('content/skull/tips.json')['parts']
    borrowed = {}
    for t in skull['hyoid_bone']['tips']:
        for m in ('digastric', 'mylohyoid', 'geniohyoid', 'stylohyoid'):
            borrowed.setdefault(m, []).append(t)
    for t in skull['mandible']['tips']:
        for m in ('lateral_pterygoid', 'medial_pterygoid'):
            borrowed.setdefault(m, []).append(t)
    head = {m['name'] for m in MUSCLES if m['group'] in ('hn_extraocular', 'hn_epicranius', 'hn_eyelid', 'hn_nose', 'hn_mouth', 'hn_mastication', 'hn_tongue', 'hn_suprahyoid')}
    out = {r: {'version': 1, 'about': __doc__.split('\n')[0] + ' Built by tools/head_neck/tips.py.', 'parts': {}, 'checked': {}} for r in ('head_muscles', 'neck_muscles')}
    for m in MUSCLES:
        n, eid = m['name'], 'muscle.' + m['name']
        tips = []
        if n in EYE:
            tips += copy.deepcopy(EOM)
        for t in borrowed.get(n, []):
            t = copy.deepcopy(t); t['refers_to'] = sorted(set(t.get('refers_to', [])) | {eid}); tips.append(t)
        if n in NAME_TIPS:
            words = NAME_TIPS[n]
            vi_parts = [WORD[w][0] for w in words]
            stems = [WORD[w][1] for w in words]
            assert all(s.split('o')[0][:4].lower() in m['en'].replace('-', '').lower() or s.lower() in m['en'].replace('-', '').lower() for s in stems), (n, stems)
            fids = [f'f.{eid}.origin', f'f.{eid}.insertion']
            tips.append({'kind': 'rule', 'rating': 'clean', 'langs': ['vi', 'en'],
                         'origin': {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': fids, 'sources': [], 'wording_copied': False},
                         'text': {'vi': f'Tên {m["vi"]} cho biết chỗ bám của cơ này: ' + (' và '.join(v if w == v else f'{v} (“{w}”)' for w, v in zip(words, vi_parts)) if any(w == v for w, v in zip(words, vi_parts))
                                                                                         else ', '.join(f'“{w}” chỉ {v}' for w, v in zip(words, vi_parts))) + '.',
                                  'en': f'The name {m["en"]} spells out its attachments: ' + ', '.join(f'{s}- = {WORD[w][2]}' for s, w in zip(stems, words)) + '.'},
                         'why': {'vi': 'Các cơ vùng cổ và thanh quản thường được đặt tên theo hai chỗ bám.', 'en': 'Neck and larynx muscles are mostly named after their two attachments.'}})
        r = 'head_muscles' if n in head else 'neck_muscles'
        if tips:
            for i, t in enumerate(tips):
                t['id'] = f'{eid}.t{i + 1}'; t['subject'] = eid
                t.setdefault('refers_to', [eid]); t['checked'] = t.get('checked') or {'vi_reader': None, 'status': 'checked'}
            out[r]['parts'][eid] = {'names': {'vi': m['vi'], 'vi_alt': m['alt'], 'en': m['en']}, 'no_rule_line': False, 'tips': tips}
        else:
            out[r]['checked'][eid] = SEARCHED
    for r, d in out.items():
        # the facts' own sources for the name tips
        facts = {f['id']: f for f in read(f'content/{r}/facts.json')['facts']}
        for p in d['parts'].values():
            for t in p['tips']:
                if t['origin']['type'] == 'from-facts':
                    t['origin']['sources'] = list({s['ref']: s for fid in t['origin']['facts'] for s in facts[fid]['sources']}.values())
        with open(os.path.join(ROOT, f'content/{r}/tips.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1); f.write('\n')
        print(r, 'tips for', len(d['parts']), 'muscles; searched, none:', len(d['checked']))
    s = read('content/sources.json'); S = s['sources'] if isinstance(s, dict) else s
    have = {x['id'] for x in S}
    S += [x for x in SRC_NEW if x['id'] not in have]
    raw = open(os.path.join(ROOT, 'content/sources.json'), encoding='utf-8').read()
    with open(os.path.join(ROOT, 'content/sources.json'), 'w', encoding='utf-8') as f:
        if '\n' in raw.strip():
            json.dump(s, f, ensure_ascii=False, indent=1); f.write('\n')
        else:
            json.dump(s, f, ensure_ascii=False)


if __name__ == '__main__':
    main()
