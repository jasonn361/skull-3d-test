"""The cards, facts, tips, names and places in the Parts tree of the five muscles of the ear that shape.py adds to the head's muscles.

tools/head_neck/build_content.py writes the whole layer anew and does not know them, so this runs after it and after
tools/head_neck/tips.py (tools/head_neck/rebuild.sh does). It only adds or replaces what belongs to these muscles; every other
card, fact and tip stays as it is, to the byte. What the cards say stands in words.py, each line with two sources or more.

    python3 tools/ear_muscles/content.py        README.md: what has to run after it"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'muscles')]
from own_pieces_content import load, put  # noqa: E402
import words as W  # noqa: E402

HEAD = 'head_muscles'
LINES = [('origin', 'attachment', 'origin', 'Nguyên ủy', 'Origin'), ('insertion', 'attachment', 'insertion', 'Bám tận', 'Insertion'), ('action', 'function', 'action', 'Động tác', 'Action'),
         ('nerve', 'innervation', 'nerve', 'Thần kinh', 'Nerve supply'), ('blood', 'blood_supply', 'blood_supply', 'Mạch máu', 'Blood supply')]
MIDDLE_EAR = {'vi': 'Tai giữa', 'en': 'Middle ear'}       # the heading the ear bones stand under too (VTT 6.2.2.2)


def refs(ids):
    return [{'ref': i} for i in ids]


def facts_of(name, m):
    """its facts: the info block, then the further lines"""
    eid = 'muscle.' + name; vi, en = m['names']; out = []
    for key, kind, rel, head_vi, head_en in LINES:
        a, b, sources = m[key][:3]
        out.append({'id': f'f.{eid}.{key}', 'about': eid, 'kind': kind, 'relation': rel, 'object': {'vi': vi, 'en': en}, 'text': {'vi': f'{head_vi}: {a}.', 'en': f'{head_en}: {b}.'},
                    'depth': 'core', 'status': 'cross_checked', 'sources': refs(sources), **({'bones': m[key][3]} if kind == 'attachment' else {})})
    for n, (kind, a, b, sources) in enumerate(m['more'], 1):
        out.append({'id': f'f.{eid}.{kind}' + (f'{n}' if sum(x[0] == kind for x in m['more']) > 1 else ''), 'about': eid, 'kind': kind, 'text': {'vi': a, 'en': b}, 'depth': 'extra',
                    'status': 'cross_checked', 'sources': refs(sources)})
    if any(len({s['ref'] for s in f['sources']}) < 2 for f in out):
        raise SystemExit(f'{name}: a line with fewer than two sources')
    return out


def card_of(name, m, facts):
    line = lambda f: {**f['text'], 'facts_in_text': [f['id']]}  # noqa: E731
    core = [line(f) for f in facts if f['depth'] == 'core']
    if not m.get('play'):
        core.insert(3, {'vi': W.NO_PLAY[0], 'en': W.NO_PLAY[1], 'facts_in_text': [f'f.muscle.{name}.action']})
    return {'id': 'muscle.' + name, 'type': 'muscle', 'names': {'vi': m['names'][0], 'vi_alt': [], 'en': m['names'][1], 'vi_draft': False}, 'home': m['home'], 'also': [], 'group': m['group'],
            'text': {'core': core, 'extra': [line(f) for f in facts if f['depth'] == 'extra']}, 'facts': [f['id'] for f in facts], 'scale_note': {'vi': W.NOTE[m['group']][0], 'en': W.NOTE[m['group']][1]}}


def tips_of(name, m, facts):
    eid = 'muscle.' + name; does = f'f.{eid}.action'; out = []
    row = lambda kind, langs, vi, en, why, told, origin: {  # noqa: E731
        'kind': kind, 'rating': 'clean', 'langs': langs, 'origin': origin, 'text': {'vi': vi, 'en': en}, 'why': {'vi': why[0], 'en': why[1]}, 'id': f'{eid}.t{len(out) + 1}', 'subject': eid,
        'refers_to': told, 'checked': {'vi_reader': None, 'status': 'checked'}}
    if m['tip']:
        told = [f for f in facts if f['id'] in ((does,) if m['group'] == 'hn_auricular' else (f'f.{eid}.identity', f'f.{eid}.insertion'))]
        why = (('Ba cơ tai đều được đặt tên như vậy: trước, sau và trên.', 'All three auricular muscles are named this way: anterior, posterior and superior.') if m['group'] == 'hn_auricular'
               else ('Xương bàn đạp là xương nhỏ nhất của cơ thể.', 'The stapes is the smallest bone of the body.'))
        out.append(row('rule', ['vi', 'en'], *m['tip'], why, [eid], {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': [f['id'] for f in told],
                       'sources': list({s['ref']: s for f in told for s in f['sources']}.values()), 'wording_copied': False}))
    if m['group'] == 'hn_ossicular':
        vi, en, why_vi, why_en, sources = W.ST
        out.append(row('rule', ['en'], vi, en, (why_vi, why_en), [eid, f'f.{eid}.nerve'], {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': refs(sources), 'wording_copied': False}))
    return {'names': {'vi': m['names'][0], 'vi_alt': [], 'en': m['names'][1]}, 'no_rule_line': False, 'tips': out}


def place(tree):
    """the two groups in the Parts tree: the auricular muscles after the epicranius (the book, p. 29 and 30), those of the ear bones under Ear > Middle ear"""
    group = lambda g: {'kind': 'group', 'id': g, 'label': {'vi': W.GROUPS[g][0][0], 'en': W.GROUPS[g][0][1]}, 'children': ['muscle.' + n for n in W.GROUPS[g][2]]}  # noqa: E731
    head = next(n for n in tree['nodes'] if n['id'] == 'head_face')['children'][0]['children']; head[:] = [g for g in head if g['id'] != 'hn_auricular']
    head.insert(next(i for i, g in enumerate(head) if g['id'] == 'hn_epicranius') + 1, group('hn_auricular'))
    ear = {'kind': 'region', 'id': 'ear', 'label': {'vi': 'Tai', 'en': 'Ear'}, 'children': [{'kind': 'layer', 'layer': 'muscle', 'children': [
        {'kind': 'group', 'id': 'hn_middle_ear', 'label': MIDDLE_EAR, 'children': [group('hn_ossicular')]}]}]}
    tree['nodes'] = [n for n in tree['nodes'] if n['id'] != 'ear'] + [ear]


def main():
    files = {k: load(f'content/{HEAD}/{k}.json') for k in ('cards', 'facts', 'tips', 'entities', 'tree')}
    files.update({k: load(f'content/{k}.json') for k in ('sources', 'textbook_regions', 'index', 'muscle_roles')})
    d = {k: x[0] for k, x in files.items()}; ids = {'muscle.' + n for n in W.MUSCLES}
    cards, facts, entities = [], [], []
    for gid, ((vi, en), region, members, sources) in W.GROUPS.items():
        names = [W.MUSCLES[n]['names'] for n in members]
        f = {'id': f'f.{gid}.members', 'about': gid, 'kind': 'identity', 'text': {'vi': f'{vi} gồm: ' + ', '.join(a for a, _ in names) + '.', 'en': f'{en}: ' + ', '.join(b for _, b in names) + '.'},
             'depth': 'core', 'status': 'cross_checked', 'sources': refs(sources)}
        facts.append(f); d['index']['entities'][gid] = {'pack': HEAD, 'layer': 'muscle', 'vi': vi[0].lower() + vi[1:], 'en': en[0].lower() + en[1:], 'in3d': False, 'group': True}
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': False}, 'home': region, 'also': [], 'text': {'core': [{**f['text'], 'facts_in_text': [f['id']]}], 'extra': []},
                      'facts': [f['id']]})
    for name, m in W.MUSCLES.items():
        eid = 'muscle.' + name; own = facts_of(name, m); facts += own; cards.append(card_of(name, m, own)); d['tips']['checked'].pop(eid, None); d['tips']['parts'][eid] = tips_of(name, m, own)
        entities.append({'id': eid, 'layer': 'muscle', 'group': m['group'], 'names': {'vi': m['names'][0], 'vi_alt': [], 'en': m['names'][1]}, 'vi_status': 'checked'})
        d['index']['entities'][eid] = {**d['index']['entities'].get(eid, {}), 'pack': HEAD, 'layer': 'muscle', 'vi': m['names'][0], 'en': m['names'][1], 'in3d': True}
        if 'role' in m:
            en, vi, sources, keywords = m['role']; url = {**{x['id']: x['url'] for x in d['sources']['sources']}, **{i: u for i, _, _, u in W.NEW_SOURCES}}
            d['muscle_roles']['roles'][name] = {'en': en, 'vi': vi, 'sources': [url[s] for s in sources], 'keywords': keywords}
    d['facts']['facts'][:] = [f for f in d['facts']['facts'] if f['about'] not in ids | set(W.GROUPS)] + facts
    group_cards = [c for c in cards if c['type'] == 'group']; put(d['cards']['cards'], [c for c in cards if c['type'] == 'muscle'], lambda x: x['id'] == 'muscle.temporoparietalis')
    put(d['cards']['cards'], group_cards, lambda x: x['id'] == 'hn_epicranius'); put(d['entities']['entities'], entities, lambda x: x['id'] == 'muscle.temporoparietalis')
    place(d['tree'])
    parts = d['textbook_regions']['members'][HEAD]['parts']; parts[:] = sorted(set(parts) | ids)
    row = lambda i, title, publisher, url: {'id': i, 'title': title, 'publisher': publisher, 'url': url, 'licence': 'CC BY-SA 4.0' if publisher == 'wikipedia' else 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'}  # noqa: E731
    put(d['sources']['sources'], [row(*x) for x in W.NEW_SOURCES], lambda x: False)
    known = {x['id'] for x in d['sources']['sources']}; used = {s['ref'] for f in facts for s in f['sources']} | {s['ref'] for e in ids for t in d['tips']['parts'][e]['tips'] for s in t['origin']['sources']}
    if used - known:
        raise SystemExit(f'sources without an entry: {sorted(used - known)}')
    for k, (x, save) in files.items():
        save(x)
    print(f'{len(ids)} muscles and {len(W.GROUPS)} groups: {len(facts)} facts, {sum(len(d["tips"]["parts"][e]["tips"]) for e in ids)} tips, {len(W.NEW_SOURCES)} new sources')


if __name__ == '__main__':
    main()
