"""Sets the muscle groups of head, neck, trunk and upper limb as the textbooks have them (the table: groups.py): the Vietnamese
list after the VTT book, the English one after English books.

Run it after a builder of one of these packs (tools/head_neck/build_content.py, tools/trunk_muscles/build_content.py,
tools/arm_muscles/build_content.py) and before tools/motions/groups.py, the tools of tools/relations and tools/wording/fix.py:

    python3 tools/textbook_groups/apply.py            writes
    python3 tools/textbook_groups/apply.py --check    writes nothing; exit 1 when something is left to do

For each pack of the table it writes
  tree.json       the muscle layer of each region the table names: the groups in the book's order and under the book's names,
                  the parts in the book's order. Where the English list differs (ENGLISH in groups.py) the two lists stand in one
                  file: what only one of them has carries "langs": ["vi"] or ["en"] (js/joined.js treeIn), the rest stands once.
                  What a node carries besides (a mark for the join of two packs) stays. `full`: the name of the group's card,
                  where the list's own label does not say it ("Lớp thứ ba"): notes on the group stand under it (js/notes_ui.js)
  cards.json      the card of each group (its name; in the head and neck packs the sentence of its members, in each language
                  that has the group), and on the card of a muscle of the head or the neck the group it stands in
  entities.json   the members of each group (trunk); the group of each muscle (head and neck)
  facts.json      the fact under the sentence of a group's members (head and neck)
  motions.json    the parts of each group, for the group's Play (trunk; tools/motions/groups.py makes the Play from them)
and content/index.json (the trunk's groups), content/alt_names.json ("còn gọi" of a group), content/sources.json (SOURCES),
tools/latin_names/manual.json (a new group of the trunk: no Latin name) and the lists of VIEWS.

It gives up no group id: a group's notes, its open or closed state and its card hang on the id. It stops, and writes
nothing, on a group the table does not know, on a part that would be left without a place, on a group left empty and on a part
that only one of the two lists has.
"""
import copy, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..')) + os.sep
sys.path.insert(0, HERE)
from groups import TREES, ENGLISH, VIEWS, TRUNK, PLAIN, SOURCES  # noqa: E402

LANGS = ('vi', 'en')
LAYOUTS = ({'separators': (',', ':')}, {}, {'indent': 0}, {'indent': 1}, {'indent': 2})


class Files:
    """The files as they are read, changed in memory, and written at the end where they differ."""

    def __init__(self):
        self.docs = {}

    def get(self, path):
        if path not in self.docs:
            with open(ROOT + path, encoding='utf-8', newline='') as f:
                text = f.read()
            doc = json.loads(text)
            for how in LAYOUTS:
                if json.dumps(doc, ensure_ascii=False, **how) == text.rstrip('\n'):
                    self.docs[path] = [doc, how, text]
                    break
            else:
                raise SystemExit(path + ': a layout this tool does not know')
        return self.docs[path][0]

    def has(self, path):
        return os.path.isfile(ROOT + path)

    def changed(self):
        out = []
        for path, (doc, how, text) in sorted(self.docs.items()):
            now = json.dumps(doc, ensure_ascii=False, **how) + ('\n' if text.endswith('\n') else '')
            if now != text:
                out.append((path, now))
        return out


def lower(s):
    return s[:1].lower() + s[1:]


def listed(names, last):
    """a, b and c"""
    return ', '.join(names[:-1]) + ' %s ' % last + names[-1] if len(names) > 1 else ''.join(names)


def entry_id(e):
    return e if isinstance(e, str) else e.get('part')


def is_group(c):
    return isinstance(c, dict) and c.get('kind') == 'group'


def key_of(c):
    return c['id'] if is_group(c) else entry_id(c)


def part_name(pid, ids):
    """a part of the tree as the table names it: without "muscle." and, where the tree has both sides, without its side"""
    m = re.fullmatch(r'(.+)_([rl])', pid)
    if m and m.group(1) + '_' + ('l' if m.group(2) == 'r' else 'r') in ids:
        pid = m.group(1)
    return pid[len('muscle.'):] if pid.startswith('muscle.') else pid


def card_name(k, lang):
    """how the table names a group's card in this language: 'layer', a name, None (the list's name) or False (no card in this pack)"""
    return k['card'][LANGS.index(lang)] if isinstance(k['card'], tuple) else k['card']


def spec_groups(nodes):
    for k in nodes:
        if isinstance(k, dict):
            yield k
            yield from spec_groups(k['kids'])


def spec_parts(nodes):
    for k in nodes:
        if isinstance(k, dict):
            yield from spec_parts(k['kids'])
        else:
            yield k


def rows_in(children, lang):
    """the rows of one language, without their marks (js/joined.js treeIn does the same for the page)"""
    out = []
    for c in children:
        if isinstance(c, dict):
            if lang not in c.get('langs', LANGS):
                continue
            c = {key: value for key, value in c.items() if key != 'langs'}
            if 'children' in c:
                c['children'] = rows_in(c['children'], lang)
                if not c['children']:
                    continue
            elif list(c) == ['part']:
                c = c['part']
        out.append(c)
    return out


def marked(c, lang):
    """a row that only this language's list has"""
    if isinstance(c, str):
        return {'part': c, 'langs': [lang]}
    out = {}
    for key, value in c.items():
        out[key] = value
        if key in ('id', 'part'):
            out['langs'] = [lang]
    return out


def merged(vi, en):
    """one list out of the two languages' lists. A row stands once where both have it at the same place among its neighbours (a group
    also has to carry the same mark for the join of two packs), else once for each language"""
    same = [[key_of(a) == key_of(b) and is_group(a) == is_group(b) and (not is_group(a) or a.get('join') == b.get('join')) for b in en] for a in vi]
    most = [[0] * (len(en) + 1) for _ in range(len(vi) + 1)]
    for i in reversed(range(len(vi))):
        for j in reversed(range(len(en))):
            most[i][j] = most[i + 1][j + 1] + 1 if same[i][j] else max(most[i + 1][j], most[i][j + 1])
    out, i, j = [], 0, 0
    while i < len(vi) or j < len(en):
        if i < len(vi) and j < len(en) and same[i][j]:
            a, b = vi[i], en[j]
            if is_group(a):
                a = dict(a)
                find = list(dict.fromkeys(a.get('find', []) + b.get('find', [])))
                if find:
                    a['find'] = find
                a['children'] = merged(a.pop('children'), b['children'])
            out.append(a)
            i, j = i + 1, j + 1
        elif j == len(en) or (i < len(vi) and most[i + 1][j] >= most[i][j + 1]):
            out.append(marked(vi[i], 'vi'))
            i += 1
        else:
            out.append(marked(en[j], 'en'))
            j += 1
    return out


class Layer:
    """One region's muscle layer of a pack in one language: as it stands, and as the table has it."""

    def __init__(self, where, children, spec, names):
        self.where, self.spec, self.names = where, spec, names
        self.groups, flat = {}, []         # id -> the node as it stands; (entry, the group it stands in or None)

        def walk(rows, gid):
            for c in rows:
                if is_group(c):
                    if c['id'] in self.groups:
                        raise SystemExit('%s: the group %s stands twice' % (where, c['id']))
                    self.groups[c['id']] = c
                    walk(c['children'], c['id'])
                else:
                    flat.append((c, gid))
        walk(children, None)
        self.ids = ids = {entry_id(e) for e, _ in flat}
        self.entries, self.stands = {}, {}  # the table's name of a part -> its entries; -> the group it stands in now
        for e, gid in flat:
            name = part_name(entry_id(e), ids)
            self.entries.setdefault(name, []).append(e)
            self.stands.setdefault(name, gid)
        for gid in self.groups:
            if gid not in names:
                raise SystemExit('%s: the group %s is not in the table (tools/textbook_groups/groups.py)' % (where, gid))
        self.named, self.placed = set(spec_parts(spec)), set()
        self.made = {}                      # id -> (its entry of the table, its node, the entry of the group above or None)
        self.children = self.build(spec, None)
        for name, gid in self.stands.items():
            if name in self.placed:
                continue
            if gid is not None:
                raise SystemExit('%s: %s is left without a place' % (where, name))
            self.children += self.entries[name]      # (stands in the layer itself, and the table does not name it)

    def build(self, spec, above):
        out = []
        for k in spec:
            if not isinstance(k, dict):
                out += self.entries.get(k, [])
                self.placed.add(k)
                continue
            kids = self.build(k['kids'], k)
            rest = [n for n in self.entries if self.stands[n] == k['id'] and n not in self.named]
            if rest and any(is_group(c) for c in kids):
                raise SystemExit('%s: %s stands in %s, which the table divides into groups: say where it goes'
                                 % (self.where, ', '.join(rest), k['id']))
            for n in rest:
                kids += self.entries[n]
                self.placed.add(n)
            if k['needs'] and not all(n in self.entries for n in k['needs']):
                out += kids                          # (not yet: its parts stand in the group above)
                continue
            if not kids:
                if k['optional'] and k['id'] not in self.groups:
                    continue
                raise SystemExit('%s: the group %s is left empty' % (self.where, k['id']))
            old = self.groups.get(k['id'], {})
            node = {'kind': 'group', 'id': k['id']}
            join = True if k['join'] else None if k['id'] in self.groups and self.names[k['id']]['own_join'] else old.get('join')
            if join is not None:
                node['join'] = join
            label = {lang: self.names[k['id']][lang] or (old.get('label') or {}).get(lang) for lang in LANGS}
            if not all(label.values()):
                raise SystemExit('%s: the group %s is new and the table gives it no name' % (self.where, k['id']))
            node['label'] = label
            find = list(dict.fromkeys(k['find'] + k['alt'].get('vi', []) + k['alt'].get('en', []))) or (None if self.names[k['id']]['own_join'] else old.get('find'))
            if find:
                node['find'] = find
            for key, value in old.items():
                if key not in node and key not in ('children', 'full', 'join', 'find'):
                    node[key] = value
            node['children'] = kids
            self.made[k['id']] = (k, node, above)
            out.append(node)
        return out


def parts_in(children):
    out = []
    for c in children:
        out += parts_in(c['children']) if is_group(c) else [entry_id(c)]
    return out


def order_of(children, out=None):
    """the ids of the groups, as they stand in the list, each once"""
    out = [] if out is None else out
    for c in children:
        if is_group(c):
            if c['id'] not in out:
                out.append(c['id'])
            order_of(c['children'], out)
    return out


def lists_of(where, rows, spec, english):
    """the two languages' lists of one region: {'vi': Layer, 'en': Layer} (the same one twice where the table has one list), and
    the rows of the file that hold both"""
    names = {}
    for k in spec_groups(spec):
        names[k['id']] = {'vi': k['vi'], 'en': k['en'], 'own_join': english is not None}
    for k in spec_groups(english or []):
        row = names.setdefault(k['id'], {'vi': k['vi'], 'en': None, 'own_join': True})
        row['en'] = k['en'] or row['en']
    vi = Layer(where, rows_in(rows, 'vi'), spec, names)
    if english is None:
        return {'vi': vi, 'en': vi}, vi.children
    en = Layer(where + ' (English)', rows_in(rows, 'en'), english, names)
    if vi.ids != en.ids:
        raise SystemExit('%s: only one of the two lists has %s' % (where, ', '.join(sorted(vi.ids ^ en.ids))))
    return {'vi': vi, 'en': en}, merged(vi.children, en.children)


def muscle_layer(tree, rid):
    region = next((n for n in tree['nodes'] if n.get('kind') == 'region' and n.get('id') == rid), None)
    return next((c for c in region['children'] if c.get('kind') == 'layer' and c.get('layer') == 'muscle'), None) if region else None


def block(rows, ids, new, home):
    """rows without those of ids, and the new ones where the first of them stood (else at home, else at the end)"""
    at = [i for i, row in enumerate(rows) if row.get('id') in ids]
    start = at[0] if at else home if home is not None else len(rows)
    kept = [row for row in rows if row.get('id') not in ids]
    start -= sum(1 for i in at if i < start)
    return kept[:start] + new + kept[start:]


def main():
    check, files = '--check' in sys.argv, Files()
    index = files.get('content/index.json')['entities']
    alt_names = files.get('content/alt_names.json')['names']
    latin = files.get('tools/latin_names/manual.json')
    known = files.get('content/sources.json')['sources']
    known += [dict(s) for s in SOURCES if s['id'] not in {row['id'] for row in known}]
    speaks = {row['id']: row.get('lang') for row in known}
    sorted_latin = list(latin) == sorted(latin)
    counts, trunk_groups, on_card = {}, {}, {}          # on_card: a group -> the name on its card, in whatever pack that is
    for pack, regions in TREES.items():
        trunk, plain = pack in TRUNK, pack in PLAIN
        tree = files.get('content/%s/tree.json' % pack)
        cards_doc = files.get('content/%s/cards.json' % pack)
        ents_doc = files.get('content/%s/entities.json' % pack)
        facts_doc = None if trunk or plain else files.get('content/%s/facts.json' % pack)
        motions = files.get('content/%s/motions.json' % pack) if trunk and files.has('content/%s/motions.json' % pack) else None
        cards = {c['id']: c for c in cards_doc['cards']}
        ents = {e['id']: e for e in ents_doc['entities']}
        facts = {f['id']: f for f in facts_doc['facts']} if facts_doc else {}
        new_cards, new_ents, new_facts, card_ids = [], [], [], set()
        for rid, (join, spec) in regions.items():
            layer, where = muscle_layer(tree, rid), '%s, %s' % (pack, rid)
            if not layer:
                if all(isinstance(k, dict) and k['optional'] for k in spec):
                    continue
                raise SystemExit('%s: no muscle layer under %s' % (pack, rid))
            L, children = lists_of(where, layer['children'], spec, ENGLISH.get(pack, {}).get(rid))
            if join and layer.get('join') is not True:
                del layer['children']
                layer['join'] = True
            layer['children'] = children
            cards_of = {}                                # (id, language) -> the name on its card, or None (no card in this pack)

            def of(gid, lang):
                """its entry of the table, its node and the entry of the group above, in the list of this language (else the other's)"""
                return L[lang].made.get(gid) or L['vi'].made.get(gid) or L['en'].made[gid]

            def named(gid, lang):
                if (gid, lang) not in cards_of:
                    k, node, above = of(gid, lang)
                    own = node['label'][lang]
                    if k['card'] is False:
                        own = None
                    elif card_name(k, lang) == 'layer':
                        up = named(above['id'], lang)
                        if not up:
                            raise SystemExit('%s: %s is named after %s, which has no card here' % (where, gid, above['id']))
                        own = up + ': ' + lower(own)
                    elif card_name(k, lang):
                        own = card_name(k, lang)
                    elif not k['card'] and not k['vi'] and not k['en']:
                        if gid not in cards:
                            raise SystemExit('%s: %s has no card and the table gives it no name' % (where, gid))
                        own = cards[gid]['names'][lang]
                    cards_of[(gid, lang)] = own
                return cards_of[(gid, lang)]

            def said_as(c, lang):
                """a member inside the sentence of its group"""
                if is_group(c):
                    name = c['label'][lang] if card_name(of(c['id'], lang)[0], lang) == 'layer' else named(c['id'], lang) or c['label'][lang]
                    return lower(name)
                cid = 'muscle.' + part_name(entry_id(c), L[lang].ids)
                if cid not in index:
                    raise SystemExit('%s: %s is not in content/index.json' % (where, cid))
                return index[cid][lang]

            def sentence(gid, lang):
                k, node, above = L[lang].made[gid]
                subject = named(gid, lang)
                if card_name(k, lang) == 'layer':
                    subject = node['label'][lang] + (' của ' if lang == 'vi' else ' of the ') + lower(named(above['id'], lang))
                beside = [c for c in node['children'] if not is_group(c) and part_name(entry_id(c), L[lang].ids) in k['beside']]
                members = k['says'][LANGS.index(lang)] if k['says'] else [said_as(c, lang) for c in node['children'] if c not in beside]
                besides = [said_as(c, lang) for c in beside]
                if lang == 'vi':
                    return '%s gồm %s%s.' % (subject, listed(members, 'và'), ', cùng với ' + listed(besides, 'và') if besides else '')
                # (the muscles stand after a label, as a plain list)
                return '%s: %s%s.' % (subject, ', '.join(members), ', with ' + listed(['the ' + name for name in besides], 'and') if besides else '')

            order = order_of(children)
            if trunk:
                trunk_groups.setdefault(pack, set()).update(order)
            for gid in order:
                k, node, above = of(gid, 'vi')
                langs = [lang for lang in LANGS if gid in L[lang].made]
                counts[pack] = counts.get(pack, 0) + 1
                name_of_part = lambda c: 'muscle.' + part_name(entry_id(c), L['vi'].ids)
                direct = list(dict.fromkeys(name_of_part(c) for c in node['children'] if not is_group(c)))
                # the group of a muscle of the head or the neck, on its card and among the entities
                for cid in direct:
                    for row in (cards.get(cid), ents.get(cid)):
                        if row is not None and 'group' in row:
                            row['group'] = gid
                if motions is not None and 'groups' in motions:
                    if k['play']:
                        motions['groups'][gid] = parts_in(node['children'])
                    else:
                        motions['groups'].pop(gid, None)
                if k['alt']:
                    alt_names[gid] = {lang: list(k['alt'][lang]) for lang in LANGS if k['alt'].get(lang)}
                name = {lang: named(gid, lang) for lang in LANGS}
                if name['vi']:
                    on_card[gid] = name
                touched = k['vi'] or of(gid, 'en')[0]['en']
                if not touched and not trunk:
                    continue                             # (a group the table only places: its card stays as it stands)
                if trunk:
                    new_ents.append({'id': gid, 'layer': 'muscle', 'card': True,
                                     'members': [c['id'] for c in node['children'] if is_group(c)] or direct})
                    if any(is_group(c) for c in node['children']) and direct:
                        raise SystemExit('%s: %s holds groups and parts' % (where, gid))
                if plain:
                    cards[gid]['names'].update(name)     # (its other fields are the builder's)
                    continue
                if not name['vi']:
                    continue
                card = copy.deepcopy(cards.get(gid)) or {'id': gid, 'type': 'group', 'names': {'vi': '', 'vi_alt': [], 'en': '', 'vi_draft': False},
                                                          'home': rid, 'also': [], 'text': {'core': [], 'extra': []}}
                card['names'].update(name)
                if k['vi']:
                    card['names']['vi_draft'] = False
                if trunk:
                    if touched or gid not in index:
                        row = {'pack': pack, 'layer': 'muscle', 'vi': lower(name['vi']), 'en': lower(name['en']), 'in3d': False}
                        index[gid] = {**index.get(gid, row), 'vi': row['vi'], 'en': row['en']}
                    if gid not in latin:
                        latin[gid] = None
                else:
                    fid = 'f.%s.members' % gid
                    text = {lang: sentence(gid, lang) for lang in langs}
                    old = facts.get(fid)
                    told = [ref for lang in langs for ref in L[lang].made[gid][0]['sources'] or []]
                    refs = list(dict.fromkeys(told or [s['ref'] for s in (old or {}).get('sources', [])]))
                    for ref in refs:
                        if ref not in speaks:
                            raise SystemExit('%s: the source %s of %s is not in content/sources.json' % (where, ref, gid))
                    for lang in langs:
                        own = [ref for ref in refs if speaks[ref] == lang]
                        if not own or len(refs if lang == 'vi' else own) < 2:
                            raise SystemExit('%s: the sentence of %s needs two sources (%s)' % (where, gid, lang))
                    fact = {**(old or {'id': fid, 'about': gid, 'kind': 'identity'}), 'text': text, 'depth': 'core', 'status': 'cross_checked',
                            'sources': [{'ref': ref} for ref in refs]}
                    fact.pop('langs', None)
                    line = {**text, 'facts_in_text': [fid]}
                    if len(langs) == 1:
                        fact['langs'] = line['langs'] = langs
                    if old:
                        old.clear()
                        old.update(fact)
                    else:
                        new_facts.append(fact)
                    card['text']['core'] = [line]
                    card['facts'] = [fid]
                new_cards.append(card)
                card_ids.add(gid)
        cards_doc['cards'] = block(cards_doc['cards'], card_ids, new_cards, None)
        if trunk:
            ents_doc['entities'] = block(ents_doc['entities'], {e['id'] for e in new_ents}, new_ents, None)
        if new_facts:
            last = max((i for i, f in enumerate(facts_doc['facts']) if f['id'].endswith('.members')), default=len(facts_doc['facts']) - 1)
            facts_doc['facts'][last + 1:last + 1] = new_facts
    # a view with a list of its own shows the same groups
    for view, (pack, regions) in VIEWS.items():
        tree = files.get('content/%s/tree.json' % view)
        for rid, home in regions.items():
            layer = muscle_layer(tree, rid)
            layer['children'] = lists_of('%s, %s' % (view, rid), layer['children'], TREES[pack][home][1], ENGLISH.get(pack, {}).get(home))[1]
    # the name a group has where it stands alone, in the list of every pack that holds the group or a part of it
    for pack in [*TREES, *VIEWS]:
        def tell(nodes):
            for n in nodes:
                if not isinstance(n, dict) or 'children' not in n:
                    continue
                tell(n['children'])
                name = on_card.get(n.get('id')) if is_group(n) else None
                if name and name != n['label']:
                    keys = [(key, value) for key, value in n.items() if key != 'full']
                    at = [key for key, _ in keys].index('label') + 1
                    keys[at:at] = [('full', dict(name))]
                    n.clear()
                    n.update(keys)
        tell(files.get('content/%s/tree.json' % pack)['nodes'])
    if sorted_latin and list(latin) != sorted(latin):
        ordered = {key: latin[key] for key in sorted(latin)}
        latin.clear()
        latin.update(ordered)
    # a group of the trunk that is new stands in the index after the pack's other groups
    for pack in TRUNK:
        mine = [gid for gid in index if gid in trunk_groups.get(pack, ())]
        if mine and list(index).index(mine[-1]) - list(index).index(mine[0]) + 1 != len(mine):
            keys, first = [key for key in index if key not in mine[1:]], mine[0]
            at = keys.index(first)
            ordered = {key: index[key] for key in keys[:at + 1] + mine[1:] + keys[at + 1:]}
            index.clear()
            index.update(ordered)
    done = files.changed()
    for path, text in done:
        print(('left to do: ' if check else 'done: ') + path)
        if not check:
            with open(ROOT + path, 'w', encoding='utf-8', newline='') as f:
                f.write(text)
    print('TEXTBOOK GROUPS: %s (%s)' % ('FAIL' if done and check else 'PASS', ', '.join('%s %d' % kv for kv in counts.items())))
    sys.exit(1 if done and check else 0)


if __name__ == '__main__':
    main()
