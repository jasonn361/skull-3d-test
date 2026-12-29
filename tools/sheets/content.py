"""The retinacula and aponeuroses of the arm and the leg: what the page needs besides the models.
    python3 tools/sheets/content.py             (--held: only where each sheet is held in the Plays, after build.py has laid one of them anew)

Writes sheet_parts.py into the two packs of the limbs' muscles (cards, facts, entities, rows, memory tips, place in the
parts tree, "static", "sheets", "onto" and the groups of the Plays, what goes along in "Spread apart") and into the files that every pack shares (index.json,
textbook_regions.json, sources.json, alt_names.json, relation_types.json, the Latin in tools/latin_names/manual.json).
Idempotent, and each file keeps its layout, so that a rerun changes only our rows.

Run it again after tools/muscles/build_content.py, build_motions.py or tools/arm_muscles/build_content.py: they write the
packs from their own tables and drop these parts. What comes after it: README.md.
"""
import json
import os
import sys

from sheet_parts import CLEAR, ENDS_ON, GOES_WITH, HELD, PACK, PARTS, SOURCES, compartment

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FORMS = [(kw, tail) for kw in ({}, {'indent': 1}, {'indent': 2}, {'separators': (',', ':')}) for tail in ('', '\n')]
LIMBS = {'upper_limb_muscles': 'arm_muscles_view', 'lower_limb_muscles': 'leg_muscles_view'}
CHECKED = {'vi_reader': None, 'status': 'checked'}
# what runs beneath a strap: the book's own words, "đi dưới mạc giữ gân duỗi"
NEW_TYPES = {
    'passes_under': {'a': ['muscle', 'nerve', 'vessel'], 'b': ['muscle'], 'phrase_a': {'vi': 'đi dưới {b}', 'en': 'passes beneath {b}'},
                     'phrase_b': {'vi': 'đi bên dưới', 'en': 'passes beneath it'}},
}
# the palmar aponeurosis joins the flexor retinaculum; that one helps form the carpal tunnel; the patellar ligament goes on from the quadriceps tendon
FAR_ENDS = [('attaches_to', 'b', 'muscle'), ('forms', 'a', 'muscle'), ('continuation_of', 'a', 'ligament'), ('continuation_of', 'b', 'muscle')]
ENDS = {'o': 'origin', 'i': 'insertion'}
# the bones' pack knew the flexor retinaculum of the hand as a ligament without a model: it is this part
ONE_THING = {'lig.flexor_retinaculum_hand': 'muscle.flexor_retinaculum_hand'}


def shared(path):
    """A file's data, and a function that writes it in the layout it has now."""
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        text = f.read()
    data = json.loads(text)
    form = next(((kw, tail) for kw, tail in FORMS if json.dumps(data, ensure_ascii=False, **kw) + tail == text), None)
    if form is None:
        raise SystemExit(f'{path}: layout not recognised; not written')

    def put():
        out = json.dumps(data, ensure_ascii=False, **form[0]) + form[1]
        if out != text:
            with open(os.path.join(ROOT, path), 'w', encoding='utf-8') as f:
                f.write(out)
            print('wrote', path)
    return data, put


def merge(rows, new, before=None):
    """Our rows in their old places; those that are new at the end, or before the first row that `before` picks."""
    fresh = {r['id']: r for r in new}
    for i, r in enumerate(rows):
        if r['id'] in fresh:
            rows[i] = fresh.pop(r['id'])
    at = next((i for i, r in enumerate(rows) if before and before(r)), len(rows))
    rows[at:at] = fresh.values()


def name_of(pid):
    q = PARTS[pid]
    return {'vi': q['vi'], 'en': q['en']}


def fact_id(pid, key):
    return ('f.m.%s.%s' if PACK[pid] == 'lower_limb_muscles' else 'f.upper_limb_muscles.%s.%s') % (pid, key)


def facts_of(pid):
    q = PARTS[pid]
    for lines, depth in ((q['lines'], 'core'), (q['more'], 'extra')):
        for key, kind, vi, en, sources in lines:
            assert len(set(sources)) > 1, (pid, key, 'one source')
            ends = [j[1] for j in q['joins'] if j[2] == key and j[0] != 'forms' and not j[1].startswith('muscle.')]
            yield {'id': fact_id(pid, key), 'about': 'muscle.' + pid, 'kind': kind, 'relation': ENDS.get(key, 'attachment') if kind == 'attachment' else None, 'object': name_of(pid),
                   'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked', 'sources': [{'ref': s} for s in sources],
                   'neighbours': [], **({'bones': ends} if kind == 'attachment' else {})}


def card_of(pid, facts):
    q = PARTS[pid]
    text = {'core': [], 'extra': []}
    for f in facts:
        text[f['depth']].append({**f['text'], 'facts_in_text': [f['id']]})
    tendon = q.get('kind') == 'tendon'
    return {'id': 'muscle.' + pid, 'type': 'muscle' if tendon else 'aponeurosis', 'names': {'vi': q['vi'], 'vi_alt': q['alt'], 'en': q['en'], 'vi_draft': False},
            'home': q['home'], 'also': [], 'text': text, 'subtype': 'tendon' if tendon else 'fascia'}


def rows_of(pid, said):
    """The rows of the Relations tab that no other pack has yet (`said`). What runs beneath a strap has its place in
    the textbook's order (`order`), which the strap's card keeps (js/content.js relationsFor)."""
    q, me = PARTS[pid], 'muscle.' + pid
    rows = [(j[0], me, j[1], j[2], j[3] if len(j) > 3 else 'core', {}) for j in q['joins']]
    if 'onward' in q:
        rows.append((q['onward'][0], q['onward'][1], me, q['onward'][2], 'core', {}))
    line = q.get('under_line', 'beneath')
    for n, what in enumerate(q['under'], 1):
        what, room = what if isinstance(what, tuple) else (what, None)
        rows.append(('passes_under', what, me, line, 'core', {'order': n, **({'detail': dict(zip(('vi', 'en'), compartment(room)))} if room else {})}))
        if q.get('through'):
            rows.append(('passes_through', what, q['through'], line, 'core', {}))
    for kind, a, b, key, depth, more in rows:
        if (kind, a, b) not in said:
            yield {'id': f'r.{a}.{kind}.{b}', 'type': kind, 'a': a, 'b': b, **more, 'depth': depth, 'fact': fact_id(pid, key)}


def tips_of(pid):
    q, me = PARTS[pid], 'muscle.' + pid
    says = fact_id(pid, q.get('tip_on') or ('beneath' if any(x[0] == 'beneath' for x in q['lines']) else 'function'))
    out = []
    for n, (kind, vi, en, why_vi, why_en, sources) in enumerate(q['tips'], 1):
        assert len(set(sources)) > 1, (pid, 'tip with one source')
        tip = {'id': f'{me}.t{n}', 'subject': me, 'kind': kind, 'rating': 'clean'}
        refs = {'sources': [{'ref': s} for s in sources]}
        if kind == 'name':
            out.append({**tip, 'langs': ['vi', 'en'], 'text': {'vi': vi, 'en': en}, 'refers_to': [says], 'why': {'vi': why_vi, 'en': why_en},
                        'origin': {'type': 'name-meaning', 'label': 'Nghĩa của tên', **refs, 'wording_copied': False}, 'checked': CHECKED})
            continue
        # a mnemonic that goes round in English, and the same one explained in Vietnamese (js/content.js worksIn)
        out.append({**tip, 'langs': ['en'], 'text': {'vi': vi, 'en': en}, 'refers_to': [says], 'why': {'vi': why_vi, 'en': why_en},
                    'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', **refs, 'wording_copied': True}, 'checked': CHECKED})
        out.append({**tip, 'id': tip['id'] + '.vi', 'langs': ['vi'], 'text': {'vi': vi}, 'refers_to': [says], 'why': {'vi': why_vi},
                    'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tip['id'], **refs, 'wording_copied': False}, 'checked': CHECKED})
    return {'names': {'vi': q['vi'], 'vi_alt': [], 'en': q['en']}, 'no_rule_line': False, 'tips': out}


def place(tree, pid):
    """Our part in its group (m_leg_ant) or in the muscles of its region (hand; m_hand in the pack's own tree)."""
    node, after = PARTS[pid]['place']
    me = 'muscle.' + pid

    def label(child):
        return child if isinstance(child, str) else child.get('id')

    def lists(nodes, inside=False):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            here = n.get('id') in (node, 'm_' + node)
            if n.get('kind') == 'group' and n.get('id') == node or inside and n.get('kind') == 'layer' and n.get('layer') == 'muscle':
                yield n['children']
            yield from lists(n.get('children', []), here and n.get('kind') == 'region')
    found = list(lists(tree['nodes']))
    assert len(found) == 1, (pid, node, len(found))
    children = found[0]
    if me in children:
        children.remove(me)
    children.insert([label(c) for c in children].index(after) + 1 if after else 0, me)


def held(name):
    """What the Plays need of the sheets: none has one of its own (like the calcaneal tendon); in the others' their ends go with what they are fixed to"""
    mine = [pid for pid in PARTS if PACK[pid] == name]
    data, put = shared(f'content/{name}/motions.json')
    data['static'] = list(dict.fromkeys(data.get('static', []) + [f'muscle.{pid}_r' for pid in mine]))
    laid = json.load(open(os.path.join(ROOT, 'tools/sheets/laid.json')))
    end = lambda pid, sheet, side, bone, over, reach: {'at': laid[pid][sheet][side], **({'on': bone + '_r'} if bone else {}), **({'over': [f'muscle.{m}_r' for m in over]} if over else {}), **({'reach': reach} if reach != 1 else {})}      # noqa: E731
    data['sheets'] = {f'muscle.{pid}_r': {'ends': [end(pid, *x) for x in HELD[pid]]} for pid in mine if pid in HELD}
    data['sheets'].update({f'muscle.{pid}_r': {'clear': bone + '_r'} for pid, bone in CLEAR.items() if pid in mine})
    if onto := {f'muscle.{m}_r': [f'muscle.{pid}_r' for pid in on] for m, on in ENDS_ON.items() if set(on) <= set(mine)}:
        data.setdefault('onto', {}).update(onto)   # (tools/motions/attached.py adds to it)
    for pid in mine:
        node, after = PARTS[pid]['place']
        if node in data['groups']:
            members, me = data['groups'][node], f'muscle.{pid}_r'
            if me not in members:
                members.insert(members.index(after + '_r') + 1, me)
    put()


def pack(name):
    mine = [pid for pid in PARTS if PACK[pid] == name]
    folder = f'content/{name}/'
    facts = {pid: list(facts_of(pid)) for pid in mine}
    said = set()
    for other in sorted(os.listdir(os.path.join(ROOT, 'content'))):
        path = f'content/{other}/relations.json'
        if other != name and os.path.exists(os.path.join(ROOT, path)):
            said |= {(r['type'], ONE_THING.get(r['a'], r['a']), ONE_THING.get(r['b'], r['b'])) for r in shared(path)[0]['relations']}

    data, put = shared(folder + 'facts.json')
    merge(data['facts'], [f for pid in mine for f in facts[pid]])
    put()
    data, put = shared(folder + 'cards.json')
    merge(data['cards'], [card_of(pid, facts[pid]) for pid in mine], before=lambda c: c['type'] in ('group', 'landmark'))
    put()
    data, put = shared(folder + 'entities.json')
    merge(data['entities'], [{'id': 'muscle.' + pid, 'layer': 'muscle', 'names': name_of(pid), 'vi_status': 'checked', **({} if PARTS[pid].get('kind') == 'tendon' else {'kind': 'aponeurosis'})} for pid in mine])
    put()
    data, put = shared(folder + 'relations.json')
    merge(data['relations'], [r for pid in mine for r in rows_of(pid, said)])
    put()
    data, put = shared(folder + 'tips.json')
    for pid in mine:
        data['parts']['muscle.' + pid] = tips_of(pid)
    put()

    for path in (folder + 'tree.json', f'content/{LIMBS[name]}/tree.json'):
        data, put = shared(path)
        for pid in mine:
            place(data, pid)
        put()
    held(name)
    # tendon all over (tools/tendons/manual.py WHOLE): tools/motions/attached.py reads it here; build.py marks the models itself
    data, put = shared('tools/tendons/REPORT.json')
    data[name] = dict(sorted({**data[name], **{f'muscle.{pid}_r': {'from': 'whole', 'tendon_share': 1.0} for pid in mine}}.items()))
    put()
    data, put = shared('content/textbook_regions.json')
    data['members'][name]['parts'] = sorted({*data['members'][name]['parts'], *('muscle.' + pid for pid in mine)})
    put()


def one_thing():
    data, put = shared('content/upper_limb/entities.json')
    data['entities'] = [e for e in data['entities'] if e['id'] not in ONE_THING]      # names.py names it as another pack's
    put()
    data, put = shared('content/upper_limb/relations.json')
    for r in data['relations']:
        for old, new in ONE_THING.items():
            if old in (r['a'], r['b']):
                r.update(id=r['id'].replace(old, new), a=new if r['a'] == old else r['a'], b=new if r['b'] == old else r['b'])
    put()


def spread():
    """What goes as one piece in "Spread apart" (sheet_parts.py GOES_WITH)."""
    for pid, muscle in GOES_WITH.items():
        data, put = shared(f'content/{PACK[pid]}_spread.json')
        new, its = f'muscle.{pid}_r', f'muscle.{muscle}_r'
        unit = next((u for u in data['units'] if its in u), None)
        if unit is None:
            data['units'].append(unit := [its])
        if new not in unit:
            unit.append(new)
        put()


def everywhere():
    data, put = shared('content/index.json')
    for old in ONE_THING:
        data['entities'].pop(old, None)
    for pid, q in PARTS.items():
        data['entities']['muscle.' + pid] = {'pack': PACK[pid], 'layer': 'muscle', **name_of(pid), 'in3d': True}
    put()
    data, put = shared('content/sources.json')
    have = {s['id'] for s in data['sources']}
    for sid, (title, publisher, url, *lang) in SOURCES.items():
        if sid not in have:
            data['sources'].append({'id': sid, 'title': title, 'publisher': publisher, 'url': url,
                                    'licence': 'CC BY-SA 4.0' if publisher == 'wikipedia' else 'not stated; read and cite only', 'use': 'cite', 'lang': (lang or ['en'])[0]})
    cited = {s for q in PARTS.values() for row in q['lines'] + q['more'] + q['tips'] for s in row[-1]}
    lost = cited - {s['id'] for s in data['sources']}
    assert not lost, ('no such source', lost)
    put()
    data, put = shared('content/alt_names.json')
    for pid, q in PARTS.items():
        row = {**({'vi': q['alt']} if q['alt'] else {}), **({'en': q['alt_en']} if q['alt_en'] else {})}
        if row:
            data['names']['muscle.' + pid] = row
    put()
    data, put = shared('content/relation_types.json')
    data['types'].update(NEW_TYPES)
    for kind, end, layer in FAR_ENDS:
        if layer not in data['types'][kind][end]:
            data['types'][kind][end].append(layer)
    put()
    # tools/latin_names/manual.json: one key a line, in order; match.py and build.py take it from there
    path = os.path.join(ROOT, 'tools/latin_names/manual.json')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    names = {k: v for k, v in json.loads(text).items() if k not in ONE_THING}
    names.update({'muscle.' + pid: q['la'] for pid, q in PARTS.items()})
    out = '{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in sorted(names.items())) + '\n}\n'
    if out != text:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('wrote tools/latin_names/manual.json')


if __name__ == '__main__':
    if '--held' in sys.argv:
        for limb in LIMBS:
            held(limb)
        sys.exit()
    one_thing()
    for limb in LIMBS:
        pack(limb)
    spread()
    everywhere()
