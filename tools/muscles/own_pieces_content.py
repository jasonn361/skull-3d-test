"""The cards, facts, tips, names and places in the Parts tree of the muscles that tools/muscles/own_pieces.py adds.

tools/muscles/build_content.py and tools/arm_muscles/build_content.py write a whole layer anew and do not know them, so this
runs after those, and after own_pieces.py. It only adds or replaces what belongs to these muscles; every other card, fact and
tip stays as it is, to the byte. What the cards say stands in tools/muscles/leg_info.py (INFO, TIPS, SOURCES) and
tools/arm_muscles/supply.py (OWN ...), in the words of each layer; each line from two sources or more.

  python3 tools/muscles/own_pieces_content.py      then tools/soft_landmarks/build.py REGION --only ...,
  tools/latin_names (match.py, build.py), tools/soft_questions/build.py REGION,
  tools/motions/known.py, arm_hang.py, groups.py (their Plays)

Two things a reader has to know stand on the card itself: that the model is drawn from measurements and not from a scan or
a dissection of this body (the card's note), and that many people have no psoas minor (a fact with its sources)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'arm_muscles')]
import supply  # noqa: E402
from leg_info import INFO, SOURCES, TIPS  # noqa: E402

LEG, ARM = 'lower_limb_muscles', 'upper_limb_muscles'
VIEW = {LEG: 'leg_muscles_view', ARM: 'arm_muscles_view'}
FIELDS = [('o', 'attachment', 'origin', 'Nguyên ủy', 'Origin'), ('i', 'attachment', 'insertion', 'Bám tận', 'Insertion'), ('a', 'function', None, 'Động tác', 'Action'),
          ('n', 'innervation', None, 'Thần kinh', 'Nerve'), ('b', 'blood_supply', None, 'Mạch máu', 'Blood supply')]
NOTE = ('Mô hình của cơ này được dựng trên chính bộ xương của ứng dụng theo các số đo đã công bố, vì chưa có mô hình miễn phí nào dùng được.',
        'The model of this muscle is drawn on this site\'s own bones from published measurements, because no freely usable model of it exists yet.')
# vi and en name (the VTT book's: p. 66, p. 116, p. 94; Terminologia Anatomica), region and group of the tree, the muscle it
# stands next to, after or before it (the book's order), a line more, why it matters (sources read for it)
OWN = {
    'psoas_minor': {'layer': LEG, 'vi': 'cơ thắt lưng bé', 'en': 'psoas minor', 'home': 'hip', 'group': 'm_iliopsoas', 'after': 'psoas_major',
                    'more': [('v', 'variant', 'Cơ này nhiều khi không có: các nghiên cứu chỉ gặp cơ ở khoảng 40–60% số người.',
                              'It is often absent: studies found it in only about 40 to 60% of people.',
                              ['folia-2024-psoas-minor', 'pmc-5991928', 'tma-posterior-abdominal-wall', 'wp-psoas-minor'])],
                    'role': ('Helps bend the trunk forwards; many people do not have this muscle at all.', 'Góp phần gấp thân ra trước; nhiều người hoàn toàn không có cơ này.',
                             ['tma-posterior-abdominal-wall', 'wp-psoas-minor'], [['flexi', 'flexor'], ['present']])},
    'articularis_genus': {'layer': LEG, 'vi': 'cơ khớp gối', 'en': 'articularis genus', 'home': 'thigh', 'group': 'm_thigh_ant', 'after': 'vastus_medialis',
                          'more': [('s', 'structure', 'Cơ gồm vài bó nhỏ, dẹt; đôi khi các bó này dính liền với cơ rộng giữa.',
                                    'It consists of several small, flat bundles, sometimes blended with vastus intermedius.',
                                    ['wp-articularis-genus', 'pmc-6133144', 'rp-articularis-genu'])],
                          'role': ('Pulls the synovial lining of the knee joint upwards when the knee straightens, so that it is not pinched under the patella.',
                                   'Kéo lớp hoạt dịch của khớp gối lên khi duỗi gối, để lớp này không bị kẹt dưới xương bánh chè.',
                                   ['wp-articularis-genus', 'rp-articularis-genu'], [['pinch'], ['synovial']])},
    'palmaris_brevis': {'layer': ARM, 'vi': supply.OWN_NAMES['palmaris_brevis'][0], 'vi_alt': supply.OWN_NAMES['palmaris_brevis'][1], 'en': supply.OWN_NAMES['palmaris_brevis'][2],
                        'home': 'hand', 'group': 'm_hypothenar', 'before': 'abductor_digiti_minimi_hand', 'motions': ['draw_palm_skin'],
                        'role': ('Deepens the hollow of the palm and tightens the skin over it, so that the hand grips more firmly.',
                                 'Làm lòng bàn tay lõm sâu thêm và làm căng da vùng này, để bàn tay nắm chắc hơn.', ['wp-palmaris-brevis', 'tma-hand-muscles'], [['grip'], ['deepen']])},
}


def load(p):
    s = open(os.path.join(ROOT, p), encoding='utf-8').read(); d = json.loads(s)
    for k in ({'indent': 1}, {'separators': (',', ':')}, {}, {'indent': 2}):       # (the file's own way of writing, kept)
        for end in ('\n', ''):
            if json.dumps(d, ensure_ascii=False, **k) + end == s:
                return d, lambda x: open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(json.dumps(x, ensure_ascii=False, **k) + end)
    raise SystemExit(f'{p}: written in a way this tool does not know')


def put(rows, new, after, key='id'):
    """rows with `new` in the place of its older self, else after the last row that `after` accepts"""
    ids = {x[key] for x in new}; at = next((i for i, x in enumerate(rows) if x[key] in ids), None); rows[:] = [x for x in rows if x[key] not in ids]
    if at is None:
        at = max((i for i, x in enumerate(rows) if after(x)), default=len(rows) - 1) + 1
    rows[at:at] = new


def borrow(layer, bones):
    """the bones of another region that this layer's Plays move, in the page's list of regions ("bones_with", js/sections.js)"""
    p = os.path.join(ROOT, 'index.html'); page = open(p, encoding='utf-8').read(); m = re.search(r'(var REG = )(\{.*?\})(; // registry)', page)
    reg = json.loads(m.group(2)); assert json.dumps(reg, ensure_ascii=False, separators=(',', ':')) == m.group(2)
    r = next(x for x in reg['regions'] if x['id'] == layer)
    if bones not in r.get('bones_with', []):
        r['bones_with'] = r.get('bones_with', []) + [bones]
        open(p, 'w', encoding='utf-8').write(page[:m.start(2)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + page[m.end(2):])


def leg_card(name, o):
    """its facts, the lines of its card (core, extra) and its tips, as the leg's cards say them: "Origin: ..." """
    rows = [(key, kind, rel, {'vi': f'{vi}: {INFO[name][key][1]}.', 'en': f'{en}: {INFO[name][key][0]}.'}, INFO[name][key][2]) for key, kind, rel, vi, en in FIELDS]
    rows += [(key, kind, None, {'vi': vi, 'en': en}, refs) for key, kind, vi, en, refs in o['more']]
    facts = [{'id': f'f.m.{name}.{key}', 'about': 'muscle.' + name, 'kind': kind, 'relation': rel, 'object': {'vi': o['vi'], 'en': o['en']}, 'text': text, 'depth': 'core',
              'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []} for key, kind, rel, text, refs in rows]
    return facts, facts[:5], facts[5:], TIPS[name], f'f.m.{name}.a'


def arm_card(name, o):
    """the same in the arm's words: whole sentences, what it does first"""
    facts = []
    for key, kind, rel, depth, vi, en, refs in supply.OWN[name]:
        facts.append({'id': f'f.{ARM}.{name}.{key}', 'about': 'muscle.' + name, 'kind': kind, **({'relation': rel} if rel else {}), 'object': {'vi': o['vi'], 'en': o['en']}, 'text': {'vi': vi, 'en': en},
                      'depth': depth, 'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], **({'motions': o['motions']} if kind == 'function' else {}), 'neighbours': [], **({'bones': []} if rel else {})})
    core = sorted((f for f in facts if f['depth'] == 'core'), key=lambda f: f['kind'] != 'function')
    tips = [(kind, 'name-meaning', {'vi': vi, 'en': en}, {'vi': why_vi, 'en': why_en}, refs, ['vi', 'en']) for kind, vi, en, why_vi, why_en, refs in supply.OWN_TIPS[name]]
    return facts, core, [f for f in facts if f['depth'] == 'extra'], tips, f'f.{ARM}.{name}.action'


def source_row(sid):
    if sid in SOURCES:
        t, pub, link, lic = SOURCES[sid]
        return {'id': sid, 'title': t, 'publisher': pub, 'url': link, 'licence': lic or 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'}
    return next(x for x in supply.OWN_SOURCES if x['id'] == sid)


def beside(ids, new, o, part=lambda n: 'muscle.' + n):
    """new put into a list of ids next to the muscle it belongs with, if it is not there"""
    if new not in ids:
        ids.insert(ids.index(part(o['after'])) + 1 if 'after' in o else ids.index(part(o['before'])), new)


def main():
    src, save_src = load('content/sources.json'); have = {x['id'] for x in src['sources']}; used = set()
    book, save_book = load('content/textbook_regions.json'); index, save_index = load('content/index.json'); roles, save_roles = load('content/muscle_roles.json')
    for layer in (LEG, ARM):
        own = {name: o for name, o in OWN.items() if o['layer'] == layer}
        cards, save_cards = load(f'content/{layer}/cards.json'); facts, save_facts = load(f'content/{layer}/facts.json'); tips, save_tips = load(f'content/{layer}/tips.json')
        ents, save_ents = load(f'content/{layer}/entities.json')
        for name, o in own.items():
            eid, old = 'muscle.' + name, 'muscle.' + (o.get('after') or o['before']); rows, core, extra, said, does = (leg_card if layer == LEG else arm_card)(name, o)
            assert all(len(set(x['ref'] for x in r['sources'])) >= 2 for r in rows), name
            used |= {x['ref'] for r in rows for x in r['sources']} | {r for t in said for r in t[4]} | set(o['role'][2]); put(facts['facts'], rows, lambda x: x['about'] == old)
            line = lambda r: {'vi': r['text']['vi'], 'en': r['text']['en'], 'facts_in_text': [r['id']]}  # noqa: E731
            names = {'vi': o['vi'], 'vi_alt': o.get('vi_alt', []), 'en': o['en']}
            put(cards['cards'], [{'id': eid, 'type': 'muscle', 'names': {**names, 'vi_draft': False}, 'home': o['home'], 'also': [],
                                  'text': {'core': [line(r) for r in core], 'extra': [line(r) for r in extra]}, 'scale_note': {'vi': NOTE[0], 'en': NOTE[1]}}], lambda x: x['id'] == old)
            tips['checked'].pop(eid, None)
            tips['parts'][eid] = {'names': names, 'no_rule_line': False, 'tips': [
                {'id': f'{eid}.t{n}', 'subject': eid, 'kind': kind, 'rating': 'clean', 'langs': langs, 'text': text, 'refers_to': [does], 'why': why,
                 'origin': {'type': 'name-meaning', 'label': 'Nghĩa của tên', 'sources': [{'ref': r} for r in refs], 'wording_copied': False}, 'checked': {'vi_reader': None, 'status': 'checked'}}
                for n, (kind, _, text, why, refs, langs) in enumerate(said, 1)]}
            put(ents['entities'], [{'id': eid, 'layer': 'muscle', 'names': {'vi': o['vi'], 'en': o['en']}, 'vi_status': 'checked'}], lambda x: x['id'] == old)
            parts = book['members'][layer]['parts']; parts[:] = sorted(set(parts) | {eid})
            index['entities'][eid] = {'pack': layer, 'layer': 'muscle', 'vi': o['vi'], 'en': o['en'], 'in3d': True}
            for p in (f'content/{layer}/tree.json', f'content/{VIEW[layer]}/tree.json'):
                tree, save = load(p)

                def walk(n):
                    for c in n if isinstance(n, list) else n.get('children', []) + n.get('nodes', []):
                        if isinstance(c, dict):
                            if c.get('id') == o['group']:
                                beside(c['children'], eid, o)
                            walk(c)
                walk(tree); assert eid in json.dumps(tree), p; save(tree)
        for save, d in ((save_cards, cards), (save_facts, facts), (save_tips, tips), (save_ents, ents)):
            save(d)
        # the Plays (tools/motions/known.py writes them): the group cards' muscles as in the tree
        mot, save = load(f'content/{layer}/motions.json')
        for name, o in own.items():
            beside(mot['groups'][o['group']], f'muscle.{name}_r', o, lambda n: f'muscle.{n}_r')
        save(mot)
    spread, save = load(f'content/{LEG}_spread.json')       # "Spread apart": articularis genus goes along with the muscle it lies under
    for unit in spread['units']:
        if 'muscle.vastus_intermedius_r' in unit and 'muscle.articularis_genus_r' not in unit:
            unit.append('muscle.articularis_genus_r')
    save(spread)
    borrow(LEG, 'vertebral_column')     # (the bones psoas minor bends)
    src['sources'] += [source_row(sid) for sid in sorted(used - have)]
    url = {x['id']: x['url'] for x in src['sources']}
    for name, o in OWN.items():
        en, vi, refs, words = o['role']; roles['roles'][name] = {'en': en, 'vi': vi, 'sources': [url[r] for r in refs], 'keywords': words}
    other, save_other = load('content/alt_names.json')      # ("còn gọi: ..." under the name)
    other['names'].update({'muscle.' + name: {'vi': o['vi_alt']} for name, o in OWN.items() if o.get('vi_alt')})
    for save, d in ((save_src, src), (save_book, book), (save_index, index), (save_roles, roles), (save_other, other)):
        save(d)
    print('added or refreshed:', ', '.join(OWN), '| new sources', len(used - have))


if __name__ == '__main__':
    main()
