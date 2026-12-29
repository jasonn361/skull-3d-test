#!/usr/bin/env python3
"""The muscles' origins, insertions and nerves on the Relations tab, from the table muscle_ends.py.

A muscle's checked facts name every place it arises from and ends on, and its nerve; its rows did not (2026-12-22): of
205 muscles 63 had no insertion there, 20 no origin and 97 no nerve, and the trunk's muscles stood on one stand-in
vertebra (T8, L3 or C4, the vertebra whose card speaks for the others) in place of their own. The table gives the
complete list of ends for such a muscle, and this tool writes the rows into the pack that has the muscle:

  - the rows of the kinds the table lists are replaced, all others stay as they are. An end that another pack says
    already (the bone's or the nerve's pack) gets no second row, unless this pack had one before
  - three or more neighbours are ONE row, to a set of the pack's entities.json: "spinous processes of T2 to T5". The
    row stands on the card of each member (js/content.js RelationIndex.sets)
  - a level that the muscle's own fact does not give has a sentence and sources of its own in the row
  - an end that only one language's books teach carries "langs" and is on that language's page alone (js/content.js
    langOk); its sentence is in that language
  - the nerves that no pack names yet (NAMES), and "each" on the rows said of a whole (OF_THE_WHOLE)

    python3 tools/relations/muscles.py            writes what differs from the table, says what it wrote
    python3 tools/relations/muscles.py --check    changes nothing; exit 1 when something would be written, or when
      a muscle has a checked origin, insertion or nerve and neither a row nor a reason (NO_ROW), another pack's row
      says what the table does not, or an end is nothing the app or the table knows

Run it after a tool that writes a muscle pack's relations.json, facts.json or entities.json, then names.py and
across.mjs. The layout of each file is kept.
"""
import glob
import json
import re
import sys

import muscle_ends as table
from names import ROOT, load, names_of, read, vertebra_place, written

# How a sentence of the row's own begins (the checked facts say a nerve without a word before it: "Thoracodorsal nerve.")
KINDS = {'origin': ('Nguyên ủy: ', 'Origin: '), 'insertion': ('Bám tận: ', 'Insertion: '), 'innervated_by': ('', '')}
ROMAN = dict(enumerate('I II III IV V VI VII VIII IX X XI XII'.split(), 1))
SPINE = [(region, n) for region, last in (('C', 7), ('T', 12), ('L', 5)) for n in range(1, last + 1)]
REGION = {'C': 'cổ', 'T': 'ngực', 'L': 'thắt lưng'}

# What a run is of. On the spine: Vietnamese, English
SPINAL = {
    'spinous_process': ('mỏm gai', 'spinous processes'),
    'transverse_process': ('mỏm ngang', 'transverse processes'),
    'articular_process': ('mỏm khớp', 'articular processes'),
    'mammillary_process': ('mỏm núm vú', 'mammillary processes'),
    'anterior_tubercle': ('củ trước mỏm ngang', 'anterior tubercles of the transverse processes'),
    'posterior_tubercle': ('củ sau mỏm ngang', 'posterior tubercles of the transverse processes'),
    'lamina': ('mảnh cung', 'laminae'),
    'body': ('thân', 'bodies'),
}
# (the loins' transverse processes are "mỏm sườn" in the app, as in the textbook)
LUMBAR = {'transverse_process': 'mỏm sườn'}
# a place that has another name on one vertebra, or is not told from the process there
CALLED = {('anterior_tubercle', 'C', 6): 'vertebra_c6.carotid_tubercle', ('posterior_tubercle', 'C', 2): 'axis.transverse_process',
          ('posterior_tubercle', 'C', 7): 'vertebra_c7.transverse_process'}
# On the ribs: Vietnamese, English, "the" in a sentence, the part, the place on it
COSTAL = {
    'rib': ('các xương sườn', 'ribs', '', 'rib_%d', None),
    'rib_angle': ('góc các xương sườn', 'angles of ribs', 'the ', 'rib_%d', 'angle'),
    'costal_groove': ('rãnh sườn của các xương sườn', 'costal grooves of ribs', 'the ', 'rib_%d', 'costal_groove'),
    'costal_cartilage': ('các sụn sườn', 'costal cartilages', '', 'cartilage.costal_%d', None),
    'intercostal_nerve': ('các thần kinh gian sườn', 'intercostal nerves', '', 'nerve.intercostal_%d', None),
}


def painted():
    """Every place that is painted on a model, by its id."""
    with open(ROOT + 'index.html', encoding='utf-8') as f:
        registry = json.loads(re.search(r'var REG = (\{.*?\}); // registry', f.read()).group(1))
    packs = [read(r['pack']) for r in registry['regions'] if r.get('pack') and not r.get('members')]
    marks = [mark for pack in packs if pack.get('models', {}).get('landmarks') for mark in read(pack['models']['landmarks'])['landmarks'] if mark.get('id')]
    # (on a bone of each side: "maxilla.frontal_process@maxilla_l", "rib_6_l.angle")
    return {re.sub(r'_[rl](?=\.|$)', '', mark['id'].split('@')[0]) for mark in marks}


def set_of(place, first, last, places, but):
    """A run as a row of entities.json, and the "the" it takes in an English sentence. A member is the place where it
    is painted, else its bone."""
    if place in COSTAL:
        vi, en, the, part, on = COSTAL[place]
        members = [(part % n, on) for n in range(first, last + 1)]
        members = ['%s.%s' % m if '%s.%s' % m in places else m[0] for m in members]
        names = {'vi': '%s %s đến %s' % (vi, ROMAN[first], ROMAN[last]), 'en': '%s %d to %d' % (en, first, last)}
    else:
        vi, en = SPINAL[place]
        ends = [(level[0], int(level[1:])) for level in (first, last)]
        members = []
        for region, n in SPINE[SPINE.index(ends[0]):SPINE.index(ends[1]) + 1]:
            bone = {('C', 1): 'atlas', ('C', 2): 'axis'}.get((region, n), 'vertebra_%s%d' % (region.lower(), n))
            spot = CALLED.get((place, region, n), '%s.%s' % (bone, place))
            members.append(spot if spot in places else bone)
        said = [LUMBAR.get(place, vi) if region == 'L' else vi for region, _ in ends]
        # "mỏm gai các đốt sống ngực II đến V", over two regions "mỏm gai các đốt sống từ cổ VII đến ngực XII" (as VTT p. 39 and 58)
        of = ['%s %s' % (REGION[region], ROMAN[n]) for region, n in ends]
        if ends[0][0] == ends[1][0]:
            vi = '%s các đốt sống %s đến %s' % (said[0], of[0], ROMAN[ends[1][1]])
        else:
            vi = '%s các đốt sống từ %s đến %s' % (said[0], of[0], of[1] if said[0] == said[1] else said[1] + ' đốt sống ' + of[1])
        names, the = {'vi': vi, 'en': '%s of %s to %s' % (en, first, last)}, 'the '
        first, last = first.lower(), last.lower()
    members = [(but or {}).get(m, m) for m in members]
    assert len(members) > 2, 'a run of %d: name them one by one' % len(members)
    return {'id': 'set.%s.%s_%s' % (place, first, last), 'layer': 'nerve' if place == 'intercostal_nerve' else 'bone', 'names': names, 'members': members, 'vi_status': 'checked'}, the


def wanted():
    """What the table asks for: (muscle, kind) -> [ end, ... ] in its order."""
    out = {}
    for name, kinds in table.ENDS.items():
        for kind, ends in kinds.items():
            out[('muscle.' + name, kind)] = [end if isinstance(end, dict) else {'end': end} for end in ends]
    for end, names in table.NERVES:
        for name in names.split():
            out.setdefault(('muscle.' + name, 'innervated_by'), []).append(end if isinstance(end, dict) else {'end': end})
    return out


BOTH = ('vi', 'en')


def is_fact_of(kind, fact):
    relation = (fact.get('kind'), fact.get('relation'))
    return relation in ((('innervation', 'nerve'), ('innervation', None)) if kind == 'innervated_by' else (('attachment', kind),))


class Muscles:
    def __init__(self):
        self.packs, self.places, self.want, self.problems = load(), painted(), wanted(), []
        self.sources = {s['id'] for s in read('content/sources.json')['sources']}
        self.wholes = read('content/relation_types.json').get('wholes', {})
        self.home = {part: key for key, pack in self.packs.items() for part in pack['parts'] if part.startswith('muscle.')}
        self.facts = {}   # (muscle, kind) -> the checked facts of its own pack, the bone packs' copies last
        self.langs = {}   # fact -> the languages that show it
        for key in dict.fromkeys(self.home.values()):
            for fact in read(self.packs[key]['folder'] + 'facts.json')['facts']:
                for kind in KINDS:
                    if fact['status'] == 'cross_checked' and is_fact_of(kind, fact) and self.home.get(fact['about']) == key:
                        self.facts.setdefault((fact['about'], kind), []).append(fact['id'])
                        self.langs[fact['id']] = fact.get('langs', BOTH)
        for ids in self.facts.values():
            ids.sort(key=lambda i: '.from.' in i)
        self.second = {}  # row -> one more source that was read for it (tools/sources/second.py writes the same)
        for path in sorted(glob.glob(ROOT + 'tools/sources/second/*.json')):
            with open(path, encoding='utf-8') as f:
                for one, refs in (json.load(f).get('rows') or {}).items():
                    self.second.setdefault(one, []).extend(r['ref'] for r in refs)
        self.said = {}    # (muscle, kind) -> the ends that other packs give it: { end: (pack, its languages) }
        for key, pack in self.packs.items():
            for rel in pack['rows']:
                if rel['type'] in KINDS and rel['a'] in self.home and self.home[rel['a']] != key:
                    self.said.setdefault((rel['a'], rel['type']), {})[rel['b']] = (key, tuple(rel.get('langs', BOTH)))

    def named(self, end):
        names = {**{k: {'vi': v[1], 'en': v[2]} for k, v in table.NAMES.items()}}.get(end)
        found = names and (names, None) or names_of(end, self.packs) or vertebra_place(end, self.packs)
        return found and found[0]

    def row(self, muscle, kind, spec):
        """One row of the table: the row, and the set it leads to, if it does."""
        at, by, detail, langs = '%s, %s: ' % (muscle, kind), spec.get('by'), spec.get('detail'), spec.get('langs', BOTH)
        if spec.get('run'):
            group, the = set_of(*spec['run'], self.places, spec.get('but'))
            end, names, members = group['id'], group['names'], group['members']
        else:
            group, the, end = None, '' if spec['end'].startswith('muscle.') else 'the ', spec['end']
            names, members = self.named(end), [end]
        for one in members:
            here = one in self.places or any(one in pack['parts'] for pack in self.packs.values()) or one.startswith('nerve.')
            if not here or not self.named(one):
                self.problems.append(at + one + (' has no name in any pack' if here else ' is no part of the app and no place painted on one'))
        facts = [fact for fact in self.facts.get((muscle, kind), []) if set(langs) <= set(self.langs[fact])]
        if not facts:
            self.problems.append(at + 'its pack has no checked fact that says it')
            return None, None
        rel = {'id': 'r.%s.%s.%s' % (muscle, kind, end), 'type': kind, 'a': muscle, 'b': end}
        if len(langs) == 1:
            rel['langs'] = list(langs)
        if spec.get('each'):
            rel['each'] = True
        if detail:
            rel['detail'] = {lang: detail[BOTH.index(lang)] for lang in langs}
        if by:
            said = [KINDS[kind][0] + names['vi'], KINDS[kind][1] + (the if KINDS[kind][1] else '') + names['en']]
            said = [one[0].upper() + one[1:] + (' (%s).' % detail[i] if detail else '.') for i, one in enumerate(said)]
            rel['text'] = {lang: said[BOTH.index(lang)] for lang in langs}
            unknown = [ref for ref in by if ref not in self.sources]
            if unknown or len(set(by)) < 2:
                self.problems.append(at + end + (' has a source that content/sources.json lacks: ' + ', '.join(unknown) if unknown else ' stands on one source'))
        rel['depth'] = spec.get('depth', 'core')
        if by:
            by = list(dict.fromkeys([*by, *self.second.get(rel['id'], [])]))
            rel.update(status='cross_checked', sources=[{'ref': ref} for ref in by], more_facts=[facts[0]])
        else:
            rel['fact'] = spec.get('fact', facts[0])
        return rel, group

    def pack(self, key):
        """The rows and the entity rows of one pack as they should be."""
        pack, sets = self.packs[key], {}
        rows = [dict(rel) for rel in pack['rows']]
        blocks = {}       # the rows of one muscle stand together
        for rel in rows:
            blocks.setdefault(rel['a'], []).append(rel)
        own = [part for part in pack['parts'] if part.startswith('muscle.')]
        for i, muscle in enumerate(own):
            had, out = blocks.get(muscle, []), []
            for kind in KINDS:
                was = [rel for rel in had if rel['type'] == kind]
                if (muscle, kind) not in self.want:
                    out += was
                    continue
                said, all_ends = self.said.get((muscle, kind), {}), {}
                for spec in self.want[(muscle, kind)]:
                    rel, group = self.row(muscle, kind, spec)
                    if not rel:
                        continue
                    langs = tuple(rel.get('langs', BOTH))
                    all_ends.update(dict.fromkeys([rel['b'], *(group or {}).get('members', [])], langs))
                    if rel['b'] in said and not any(old['b'] == rel['b'] for old in was):
                        continue
                    out.append(rel)
                    if group and sets.setdefault(group['id'], group) != group:
                        self.problems.append('%s: %s is two different runs' % (key, group['id']))
                for end, (where, langs) in said.items():
                    if end not in all_ends:
                        self.problems.append('%s, %s: %s says it of %s, the table does not' % (muscle, kind, where, end))
                    elif all_ends[end] != langs:
                        self.problems.append('%s, %s: %s says it of %s in %s, the table in %s' % (muscle, kind, where, end, '+'.join(langs), '+'.join(all_ends[end])))
            out += [rel for rel in had if rel['type'] not in KINDS]
            if sorted(map(json.dumps, out)) == sorted(map(json.dumps, had)):
                continue
            if muscle in blocks:
                blocks[muscle] = out
                continue
            before = next((m for m in reversed(own[:i]) if m in blocks), None)
            order = list(blocks)
            order.insert(order.index(before) + 1 if before else 0, muscle)
            blocks = {m: blocks.get(m, out) for m in order}
        rows = [rel for block in blocks.values() for rel in block]
        for whole, kind, end in table.OF_THE_WHOLE:
            for rel in rows:
                if (rel['a'], rel['type'], rel['b']) == (whole, kind, end) and not rel.get('each'):
                    rel['each'] = True
        for name, (home, vi, en) in table.NAMES.items():
            if home == key:
                sets[name] = {'id': name, 'layer': 'nerve', 'names': {'vi': vi, 'en': en}, 'vi_status': 'checked'}
        return rows, sets

    def check(self, after):
        """What the table and the packs do not agree on. after: pack -> its rows as they should be."""
        all_rows = [rel for rows in after.values() for rel in rows]
        for name, (home, *_) in table.NAMES.items():
            has = [key for key, pack in self.packs.items() if name in pack['parts']]
            if has or not any(rel['b'] == name for rel in all_rows):
                self.problems.append('NAMES: %s %s; take it out' % (name, 'is a part of ' + has[0] + ' now' if has else 'is on no row'))
        for of in table.OF_THE_WHOLE:
            if not any((rel['a'], rel['type'], rel['b']) == of for rel in all_rows):
                self.problems.append('OF_THE_WHOLE: no pack says %s, %s: %s' % of)
        for muscle, kind in self.want:
            if muscle not in self.home:
                self.problems.append('the table has %s, the app does not' % muscle)
        reason = {('muscle.' + name, kind): why for kind, table_ in table.NO_ROW.items() for why, names in table_.items() for name in names.split()}
        has = {(muscle, rel['type'], lang) for rel in all_rows for lang in rel.get('langs', BOTH)
               for muscle in [rel['a'], *(self.wholes.get(rel['a'], {}).get('parts', []) if rel.get('each') else [])]}
        for muscle in self.home:
            for kind in KINDS:
                why, facts = reason.pop((muscle, kind), None), self.facts.get((muscle, kind), [])
                fact = {lang: next((fact for fact in facts if lang in self.langs[fact]), None) for lang in BOTH}
                row = {lang: (muscle, kind, lang) in has for lang in BOTH}
                # (a reason may hold for one language alone: the Vietnamese book ends the platysma in the skin, the English ones on the mandible)
                missing = [lang for lang in BOTH if fact[lang] and not row[lang]]
                if missing and not why:
                    self.problems.append('%s has a checked %s (%s) and no row on the %s page: give its ends in the table, or the reason in NO_ROW' % (muscle, kind, fact[missing[0]], '/'.join(missing)))
                elif why and not missing:
                    self.problems.append('NO_ROW: %s, %s %s; take it out' % (muscle, kind, 'has a row now' if any(row.values()) else 'has no checked fact'))
        self.problems += ['NO_ROW: the app has no %s' % muscle for muscle, _ in reason]


def main():
    check, tool, changed, after = '--check' in sys.argv, Muscles(), 0, {}
    for key, pack in tool.packs.items():
        if not pack['path']:
            continue
        rows, sets = tool.pack(key)
        after[key] = rows
        old = {rel['id']: rel for rel in pack['rows']}
        new = {rel['id']: rel for rel in rows}
        assert len(new) == len(rows), key + ': a row twice'
        wrote = ['- ' + i for i in old if i not in new] + ['+ ' + i for i in new if i not in old] + ['~ ' + i for i in new if i in old and old[i] != new[i]]
        with open(ROOT + pack['path'], encoding='utf-8') as f:
            text = f.read()
        doc = json.loads(text)
        entities = []
        for row in doc['entities']:
            if row['id'].startswith('set.') and row['id'] not in sets:
                wrote.append('- ' + row['id'])
                continue
            want = sets.pop(row['id'], None)
            if want and want != row:
                wrote.append('~ ' + row['id'])
            entities.append(want or row)
        entities += sets.values()
        wrote += ['+ ' + i for i in sets]
        if not wrote:
            continue
        changed += len(wrote)
        print('%s: %d' % (key, len(wrote)) + ''.join('\n  ' + line for line in wrote))
        if check:
            continue
        with open(ROOT + pack['path'], 'w', encoding='utf-8') as f:
            f.write(written(text, {**doc, 'entities': entities}))
        path = ROOT + pack['folder'] + 'relations.json'
        with open(path, encoding='utf-8') as f:
            text = f.read()
        with open(path, 'w', encoding='utf-8') as f:
            f.write(written(text, {**json.loads(text), 'relations': rows}))
    tool.check(after)
    for line in dict.fromkeys(tool.problems):
        print('x ' + line)
    print('%d rows %s' % (changed, 'to write' if check else 'written'))
    sys.exit(1 if tool.problems or (check and changed) else 0)


if __name__ == '__main__':
    main()
