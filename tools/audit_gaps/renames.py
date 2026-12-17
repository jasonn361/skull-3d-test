"""Vietnamese name switches from the textbook audit (2026-12-17). The person's rule: when the Vietnamese books differ,
follow the Võ Trường Toản (VTT) lecture; the app's old name stays as a "còn gọi" name (content/alt_names.json).

  chỏm sườn -> đầu sườn (head of a rib, both books agree), so also mào/mặt khớp chỏm sườn -> mào/mặt khớp đầu sườn
  mỏm ngang đốt sống thắt lưng -> mỏm sườn đốt sống thắt lưng (VTT; TA's processus costiformis)
  hõm sườn (trên, dưới, ngang) -> hố sườn (VTT)
  mặt khớp trên đốt đội -> hố khớp trên đốt đội (VTT)
  mặt khớp trước/sau răng đốt trục -> diện khớp trước/sau răng đốt trục (VTT)

Every Vietnamese string of the content packs (names, alternate names, card text, facts, tips, question prompts, the
search index) is switched; typed-answer lists keep the old forms and gain the new ones. Idempotent.

    python3 tools/audit_gaps/renames.py
"""
import json, os, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PAIRS = [
    ('Chỏm xương sườn', 'Đầu xương sườn'), ('chỏm xương sườn', 'đầu xương sườn'),
    ('Chỏm sườn', 'Đầu sườn'), ('chỏm sườn', 'đầu sườn'),
    ('hai mặt khớp của chỏm.', 'hai mặt khớp của đầu sườn.'),
    ('mỏm ngang đốt sống thắt lưng', 'mỏm sườn đốt sống thắt lưng'),
    ('Hõm sườn', 'Hố sườn'), ('hõm sườn', 'hố sườn'), ('một nửa hõm cho', 'một nửa hố cho'), ('nửa hõm:', 'nửa hố:'),
    ('mặt khớp trên đốt đội', 'hố khớp trên đốt đội'),
    ('mặt khớp trước răng đốt trục', 'diện khớp trước răng đốt trục'),
    ('mặt khớp sau răng đốt trục', 'diện khớp sau răng đốt trục'),
]
# names a book confirms word for word (audit 2026-12-17: H = Huế giáo trình, V = VTT lecture), plus the switched ones:
# their draft mark goes (the person, 2026-12-17: follow the VTT book, nothing waits for anyone to confirm)
CONFIRMED = {'góc ức', 'mỏm mũi kiếm', 'sụn sườn', 'ụ nhô', 'eo chậu trên', 'rãnh gian củ', 'mỏm khuỷu', 'khuyết ròng rọc',
             'khuyết quay', 'cung trước', 'cung sau', 'củ trước', 'củ sau', 'khối bên', 'hố răng', 'rãnh động mạch đốt sống',
             'cuống cung', 'mảnh cung', 'mỏm gai', 'lỗ ngang', 'lỗ đốt sống', 'củ trước mỏm ngang', 'củ sau mỏm ngang',
             'khuyết sống trên', 'khuyết sống dưới', 'mỏm phụ', 'mỏm núm vú', 'cổ sườn', 'củ sườn', 'góc sườn', 'thân sườn',
             'rãnh sườn', 'củ cơ bậc thang trước', 'rãnh tĩnh mạch dưới đòn', 'rãnh động mạch dưới đòn', 'lồi củ cơ răng trước',
             'ụ đỉnh', 'đường thái dương trên', 'đường thái dương dưới', 'lỗ đỉnh', 'góc bướm', 'góc chũm', 'móc chân bướm',
             'đầu sườn', 'mào đầu sườn', 'mỏm sườn', 'hố sườn', 'hố sườn trên', 'hố sườn dưới', 'hố sườn ngang', 'hố khớp trên',
             'diện khớp trước', 'diện khớp sau', 'khớp đầu sườn'}
ROMAN = __import__('re').compile(r'\s+(?:[IVX]+|đốt (?:đội|trục)|răng đốt trục|đốt sống [a-zà-ỹ ]+|xương [a-zà-ỹ ]+)$')
PACKS = ('vertebral_column', 'thorax', 'pelvis', 'lower_limb', 'leg_pelvis_view', 'upper_limb')


UNDRAFTED = []


def sw(s):
    for a, b in PAIRS:
        s = s.replace(a, b)
    return s


def walk(o, changed):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ('vi', 'vi_alt') and isinstance(v, str):
                o[k] = sw(v)
            elif k in ('vi', 'vi_alt') and isinstance(v, list):
                o[k] = [sw(x) if isinstance(x, str) else x for x in v]
            elif k == 'accept_text' and isinstance(v, list):
                for x in list(v):
                    y = sw(x)
                    if y not in v:
                        v.append(y)
            elif k == 'names' and isinstance(v, dict) and isinstance(v.get('vi'), str) and 'id' in o:
                new = sw(v['vi'])
                if new != v['vi']:
                    changed[o['id']] = v['vi']
                walk(v, changed)
                base = v['vi']
                for _ in range(2):
                    base = ROMAN.sub('', base)
                if v.get('vi_draft') and (o['id'] in changed or v['vi'] in CONFIRMED or base in CONFIRMED):
                    v['vi_draft'] = False
                    UNDRAFTED.append(o['id'])
            else:
                walk(v, changed)
    elif isinstance(o, list):
        for x in o:
            walk(x, changed)


def main():
    changed = {}
    files = [f for p in PACKS for f in glob.glob(os.path.join(ROOT, 'content', p, '*.json'))]
    for f in files:
        s = open(f, encoding='utf-8').read()
        if not any(a in s for a, _ in PAIRS) and '"vi_draft":true' not in s.replace(' ', ''):
            continue
        o = json.loads(s)
        walk(o, changed)
        spaced = ', ' in s[:200] and '": ' in s[:200]
        with open(f, 'w', encoding='utf-8') as fh:
            json.dump(o, fh, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':'))
            if s.endswith('\n'):
                fh.write('\n')
    I = json.load(open(os.path.join(ROOT, 'content/index.json'), encoding='utf-8'))
    for k, e in I['entities'].items():
        if isinstance(e.get('vi'), str):
            new = sw(e['vi'])
            if new != e['vi']:
                changed.setdefault(k, e['vi'])
                e['vi'] = new
    with open(os.path.join(ROOT, 'content/index.json'), 'w', encoding='utf-8') as fh:
        json.dump(I, fh, ensure_ascii=False, separators=(', ', ': '))
    # the old name as "còn gọi"
    A = json.load(open(os.path.join(ROOT, 'content/alt_names.json'), encoding='utf-8'))
    for cid, old in changed.items():
        new = sw(old)
        e = A['names'].setdefault(cid, {})
        vi = [x for x in e.get('vi', []) if x != new]
        if old not in vi:
            vi.append(old)
        e['vi'] = vi
    with open(os.path.join(ROOT, 'content/alt_names.json'), 'w', encoding='utf-8') as fh:
        json.dump(A, fh, ensure_ascii=False)
        fh.write('\n')
    print('draft mark removed:', len(set(UNDRAFTED)), sorted(set(UNDRAFTED))[:40])
    print('renamed', len(changed), 'cards:', ', '.join(sorted(changed)[:12]), '...')


def lower_skull_groups():
    """names are lower case like every other card name (the person, 2026-12-17: sentence case; the UI capitalises
    where a heading needs it): the skull's three group cards had capitals"""
    ids = {'cranial', 'facial', 'teeth'}
    for path in ('content/skull/cards.json', 'content/skull/entities.json', 'content/index.json'):
        fp = os.path.join(ROOT, path)
        raw = open(fp, encoding='utf-8').read()
        D = json.loads(raw)
        rows = D['cards'] if 'cards' in D else D['entities']
        items = rows.items() if isinstance(rows, dict) else [(r['id'], r) for r in rows]
        n = 0
        for k, r in items:
            if k not in ids:
                continue
            names = r.get('names', r)
            for lang in ('vi', 'en'):
                if isinstance(names.get(lang), str) and names[lang][:1].isupper():
                    names[lang] = names[lang][0].lower() + names[lang][1:]
                    n += 1
        if n:
            sep = (', ', ': ') if raw.startswith('{"version": ') or ', "' in raw[:200] else (',', ':')
            with open(fp, 'w', encoding='utf-8') as fh:
                json.dump(D, fh, ensure_ascii=False, separators=sep)
                if raw.endswith('\n'):
                    fh.write('\n')
            print('lower case:', path, n)


if __name__ == '__main__':
    main()
    lower_skull_groups()
