#!/usr/bin/env python3
"""A name for every end of a pack's Relations rows, in the pack itself.

A row of content/<pack>/relations.json has two ends (and, for a joint, the bones it faces: "with"). The page lists a
row only when it knows both: a part of a loaded model, a bone, group or landmark card, or a row of an entities.json.
Any other row was left out without a word: the sternocleidomastoid had no origin (the breastbone and the collarbone
are of other packs), the disc C5-C6 no vertebra, the radial nerve lacked five of its muscles while the muscles were
off. So a pack names each end that it does not have itself:

  - a thing of another pack: its row here says "external": true, with the names of the pack that has it. When that
    pack is loaded too, its own card or row counts (js/content.js RelationIndex)
  - a place of a vertebra that has no card anywhere (the body of C5): the app's name of the same place on another
    vertebra of that part of the spine, with this vertebra's own name in it ("thân đốt sống cổ V")
  - the members of a set that a row names (muscles.py: "spinous processes of T2 to T5"): the row stands on the card of
    each, so the pack must know each and its bone
  - a muscle, ligament, nerve or vessel of the pack's own model that no row of the pack files: a row with its layer
    (without one the page takes it for a bone, and its rows stand under "Khớp và xương kề bên")
  - a joint or a space that is painted on the bones has the name of its landmark card. 29 joints had none in their rows,
    from the time before the cards ("unnamed": the row was headed by the bone on the other side), and nine had another

    python3 tools/relations/names.py            writes what is missing or no longer true, says what it wrote
    python3 tools/relations/names.py --check    changes nothing; exit 1 when something would be written

Run it after a tool that writes relations.json, entities.json or cards.json. The layout of each file is kept.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')) + '/'
LAYER = {'muscle': 'muscle', 'lig': 'ligament', 'nerve': 'nerve', 'artery': 'vessel', 'vein': 'vessel', 'organ': 'organ', 'joint': 'joint', 'space': 'space'}
PLACED = ('bone', 'group', 'landmark')   # the cards that name an end by themselves (js/content.js RelationIndex)
VERTEBRA = re.compile(r'(vertebra_([ctl])\d+)\.(\w+)$')


def read(path):
    with open(ROOT + path, encoding='utf-8') as f:
        return json.load(f)


def bare(part):
    return re.sub(r'_[rl]$', '', part)


def layer_of(thing):
    return LAYER.get(thing.split('.')[0] if '.' in thing else '', 'bone')


def built(row):
    """A row for a place of a vertebra that has no card: made here (vertebra_place), in each pack that needs it."""
    m = VERTEBRA.match(row['id'])
    return bool(m and not row.get('external') and row.get('part') == m.group(1))


def load():
    """Every pack with its cards, entity rows, relations and parts, in the registry's order."""
    with open(ROOT + 'index.html', encoding='utf-8') as f:
        registry = json.loads(re.search(r'var REG = (\{.*?\}); // registry', f.read()).group(1))
    packs = {}
    for region in registry['regions']:
        if region.get('members') or not region.get('pack'):
            continue
        pack, folder = read(region['pack']), os.path.dirname(region['pack']) + '/'
        files = pack.get('files', {})
        path = lambda name: folder + files[name] if files.get(name) and os.path.exists(ROOT + folder + files[name]) else None
        cards = read(path('cards')).get('cards', []) if path('cards') else []
        manifest = read(region.get('manifest') or pack['models']['manifest'])
        on = pack.get('features', {}).get('relations') is True and path('relations') and path('entities')
        entities = read(path('entities'))['entities'] if path('entities') else []
        packs[region['id']] = {
            'folder': folder,
            'cards': {c['id']: c for c in (cards if isinstance(cards, list) else cards.values())},
            'parts': {bare(p['id']): p for p in manifest['parts'] if not p.get('aux')},
            'path': path('entities') if on else None,
            'named': {row['id']: row for row in entities if not row.get('external') and not row.get('card') and not built(row)},
            'rows': read(path('relations'))['relations'] if on else [],
        }
    return packs


def names_of(thing, packs, but=None):
    """The names of a thing, the bone it is on and its layer, as the pack that has it says them. None: no pack has it.
    First the pack whose model it is part of, then any other; in a pack its entity row, then its card."""
    has = lambda pack: thing in pack['parts'] or bare(str(pack['cards'].get(thing, {}).get('part') or '')) in pack['parts']
    for pack in sorted((p for k, p in packs.items() if k != but), key=lambda p: not has(p)):
        row, card = pack['named'].get(thing), pack['cards'].get(thing) or {}
        bone = bare(card['part']) if card.get('part') else (row or {}).get('part') or (row or {}).get('part_of')
        for names in ((row or {}).get('names') or {}, card.get('names') or {}):
            if names.get('vi') and names.get('en'):
                return {'vi': names['vi'], 'en': names['en']}, bone, (row or {}).get('layer') or layer_of(thing)
    return None


def vertebra_place(thing, packs):
    """The body of C5 by the body of C4: "thân đốt sống cổ" + "đốt sống cổ V". A card that does not say whose place it
    is gets the vertebra after it: "mỏm núm vú" + "đốt sống thắt lưng II"."""
    m = VERTEBRA.match(thing)
    bone = m and names_of(m.group(1), packs)
    if not bone:
        return None
    for pack in packs.values():
        for card in pack['cards'].values():
            said = re.match(r'vertebra_%s\d+\.%s$' % (m.group(2), m.group(3)), card['id'])
            if not said or card.get('type') != 'landmark':
                continue
            region = re.sub(r' [IVX]+$', '', bone[0]['vi'])                  # "đốt sống cổ"
            vi, en = card['names']['vi'], card['names']['en']
            of = re.search(r' of a (cervical|thoracic|lumbar) vertebra$', en)
            if vi.endswith(' ' + region) and of:
                return {'vi': vi[:-len(region)] + bone[0]['vi'], 'en': en[:of.start()] + ' of the ' + bone[0]['en']}, m.group(1), 'bone'
            if 'đốt sống' not in vi and not re.search(r'vertebra|[CTL]\d', en):
                return {'vi': vi + ' ' + bone[0]['vi'], 'en': en + ' of the ' + bone[0]['en']}, m.group(1), 'bone'
    return None


def written(text, doc):
    """The same document in the layout of its file (three are in use)."""
    was = json.loads(text)
    for how in ({'separators': (',', ':')}, {}, {'indent': 1}):
        if json.dumps(was, ensure_ascii=False, **how) == text.rstrip('\n'):
            return json.dumps(doc, ensure_ascii=False, **how) + ('\n' if text.endswith('\n') else '')
    raise SystemExit('a layout this tool does not know: ' + text[:80])


def wanted(key, packs, problems):
    """The entity rows a pack must have besides its own: [ row, ... ] in the order its rows name them."""
    pack = packs[key]
    own = set(pack['named'])
    placed = {i for i, card in pack['cards'].items() if card.get('type') in PLACED}
    out = []
    for part, spec in pack['parts'].items():
        if layer_of(part) != 'bone' and part not in own:
            card = pack['cards'].get(part, {}).get('names') or {}
            out.append({'id': part, 'layer': layer_of(part), 'names': {'vi': card.get('vi') or spec.get('vi'), 'en': card.get('en') or spec.get('en')}, 'vi_status': 'checked'})
    known = own | placed | set(pack['parts'])
    for rel in pack['rows']:
        ends = [rel['a'], rel['b']] + list(rel.get('with') or [])
        for end in ends:
            row = pack['named'].get(end, {})
            ends += [i for i in [row.get('part'), *(row.get('members') or [])] if i and i not in ends]   # its bone needs a name too: "cán ức (khuyết đòn)"
            if end in known:
                continue
            known.add(end)
            found = names_of(end, packs, key)
            made = found or vertebra_place(end, packs)
            if not made:
                problems.append('%s: no pack has a name for %s (%s)' % (key, end, rel['id']))
                continue
            names, part, layer = made
            row = {'id': end, 'layer': layer}
            if found:
                row['external'] = True
            # (a place of a soft part that is not named after it lies on several: the coronary sulcus, js/content.js)
            if part and part != end and (layer_of(end) == 'bone' or end.startswith(part + '.')):
                row['part'] = part
                ends.append(part)
            out.append({**row, 'names': names, 'vi_status': 'checked'})
    return out


def main():
    check = '--check' in sys.argv
    packs, problems, changed = load(), [], 0
    for key, pack in packs.items():
        if not pack['rows']:
            continue
        with open(ROOT + pack['path'], encoding='utf-8') as f:
            text = f.read()
        doc = json.loads(text)
        want = {row['id']: row for row in wanted(key, packs, problems)}
        ids = [row['id'] for row in doc['entities']]
        used = {end for rel in pack['rows'] for end in [rel['a'], rel['b']] + list(rel.get('with') or [])} | set(want)
        rows, wrote = [], []
        for row in doc['entities']:
            new = want.pop(row['id'], None)
            card = pack['cards'].get(row['id'], {})
            if row['id'].split('.')[0] in ('joint', 'space') and card.get('type') == 'landmark' and not row.get('external'):
                said = {k: card['names'][k] for k in ('vi', 'en')}
                if row.get('unnamed') or {k: row['names'].get(k) for k in said} != said:
                    wrote.append('~ ' + row['id'])
                    row = {k: v for k, v in row.items() if k != 'unnamed'}
                    row['names'] = {**row['names'], **said}
            ours = row.get('external') or built(row)
            if ours and row['id'] not in used:
                wrote.append('- ' + row['id'])   # no row names it any more
                continue
            if ours and new:
                keep = {k: v for k, v in row.items() if k not in new and k != 'external'}
                new['names'] = {**(row.get('names') or {}), **new['names']}   # (its other names stay)
                if any(row.get(k) != v for k, v in new.items() if k != 'vi_status'):
                    wrote.append('~ ' + row['id'])
                    row = {**keep, **new}
            rows.append(row)
        for row in want.values():
            rows.append(row)
            wrote.append('+ ' + row['id'])
        assert len(set(ids)) == len(ids), key + ': an id twice in entities.json'
        if not wrote:
            continue
        changed += len(wrote)
        print('%s: %d (%s%s)' % (key, len(wrote), ', '.join(wrote[:4]), ', ...' if len(wrote) > 4 else ''))
        if not check:
            out = written(text, {**doc, 'entities': rows})
            with open(ROOT + pack['path'], 'w', encoding='utf-8') as f:
                f.write(out)
    for line in problems:
        print('x ' + line)
    print('%d name rows %s' % (changed, 'to write' if check else 'written'))
    sys.exit(1 if problems or (check and changed) else 0)


if __name__ == '__main__':
    main()
