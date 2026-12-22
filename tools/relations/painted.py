#!/usr/bin/env python3
"""content/index.json says of every thing whether the app shows it in 3D and which region has it. This writes that for
the things that are painted on the bones: every landmark card of a region's own list (models/<region>/landmarks.json),
and with them the joints and the spaces (tools/joint_marks paints them as landmarks).

    python3 tools/relations/painted.py          writes content/index.json
    python3 tools/relations/painted.py --check  changes nothing; exit 1 when the file is not true

Run it after a tool that paints landmarks or writes a pack's names into the index. The part search and the Relations
tab (js/find_index.js) read the file: a painted thing that it calls "not in 3D" is not found from another region, and a
row that names it says "Chưa có 3D". On 2026-12-22 that was so for 45 things of the skull (its sutures, the cranial
fossae, the maxillary sinus, the jugular foramen, the zygomatic arch), the joint between the skull and the atlas was
filed under the skull while it is painted on the atlas, and 26 painted joints had no name in the index. A painted joint
or space has the name of its landmark card there: five joints of the toes were all "khớp đốt bàn chân – đốt ngón chân".
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return json.load(f)


def painted():
    """card id -> { region id: True when it has a painted region (not only a pin) }, for the regions of the picker (the
    layers' own landmarks are found with their layer and are not in the index); and card id -> its card's names"""
    page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    registry = json.loads(re.search(r'var REG = (\{.*?\}); // registry', page).group(1))
    out, names = {}, {}
    for region in registry['regions']:
        if region.get('status') != 'ready' or region.get('members') or region.get('mix') or not region.get('pack'):
            continue
        pack = read(region['pack'])
        models = pack.get('models') or {}
        if not models.get('landmarks') or not os.path.exists(os.path.join(ROOT, models['landmarks'])):
            continue
        parts = {p['id'] for p in read(region.get('manifest') or models['manifest'])['parts'] if not p.get('aux')}
        areas = models['landmarks'].replace('landmarks.json', 'landmark_regions.json')
        marks = read(areas).get('marks', {}) if os.path.exists(os.path.join(ROOT, areas)) else {}
        for row in read(models['landmarks'])['landmarks']:
            if row.get('part') in parts:
                at = out.setdefault(row.get('card') or row['id'], {})
                at[region['id']] = at.get(region['id'], False) or row['id'] in marks
        for card in read(os.path.join(os.path.dirname(region['pack']), pack['files']['cards']))['cards']:
            names.setdefault(card['id'], card.get('names') or {})
    return out, names


def main():
    path = 'content/index.json'
    text = open(os.path.join(ROOT, path), encoding='utf-8').read()
    index = json.loads(text)
    changed = []
    places, names = painted()
    for card, at in places.items():
        row = index['entities'].get(card)
        if row is None:
            continue   # (its pack's own tool names it first; tools/relations/check.mjs reports a row that needs it)
        want = dict(row, in3d=True)
        if row['pack'] not in at:
            want['pack'] = next(iter(at))
        if at[want['pack']]:
            want['region'] = True
        if card.split('.')[0] in ('joint', 'space') or not (row.get('vi') or row.get('en')):
            want.update({k: names[card][k] for k in ('vi', 'en') if names.get(card, {}).get(k)})
        if want != row:
            changed.append((card, row['pack'], want['pack']))
            index['entities'][card] = want
    moved = [c for c in changed if c[1] != c[2]]
    print(f'{len(changed)} painted things that the index did not have as shown in 3D, or not by name' + (': ' + ', '.join(c[0] for c in changed) if changed else ''))
    if moved:
        print('filed under the region that paints them:', ', '.join(f'{c} ({a} -> {b})' for c, a, b in moved))
    if '--check' in sys.argv:
        sys.exit(1 if changed else 0)
    if changed:
        assert json.dumps(json.loads(text), ensure_ascii=False) == text, 'the layout of ' + path + ' is not the one this writes'
        with open(os.path.join(ROOT, path), 'w', encoding='utf-8') as f:
            f.write(json.dumps(index, ensure_ascii=False))


if __name__ == '__main__':
    main()
