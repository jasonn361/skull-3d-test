"""Lines on cards that told that books or sources differ (the person's rule, 2026-12-16: a fact is shown only when two independent
sources agree; what they differ on is hidden, and the card does not speak of it).

AGREED: the fact keeps what its sources agree on, on every card that has it. DIFFER: nothing of it is left to say that the card does
not say already; it gets the status "disputed", which no page shows, and the questions that use it go. Idempotent.

    python3 tools/audit_gaps/agreed.py
"""
import glob
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
AGREED = {
    # midway between the two, or the foremost and lowest point of the chin: between them either way
    'f.point.gnathion.identity': {'vi': 'Gnathion là điểm ở cằm nằm giữa pogonion và menton.',
                                  'en': 'Gnathion is the point on the chin between pogonion and menton.'},
    # (whether there is always a joint facet)
    'f.navicular.cuboid': {'vi': 'Phía ngoài, xương ghe tiếp giáp với xương hộp.', 'en': 'Laterally, the navicular is in contact with the cuboid.'},
    # (how often: from 2 to 14 %)
    'f.navicular.accessory': {'vi': 'Một số người có thêm xương ghe phụ.', 'en': 'Some people have an accessory navicular.'},
}
DIFFER = {
    'f.tarsals.rows': 'two rows (the navicular in front) in Vietnamese books, three rows (the navicular alone in the middle) in some English ones',
    'f.ribs_false.naming': 'false ribs: pairs 8 to 10, or 8 to 12 with the floating ribs among them',
}


def load(path):
    text = open(path, encoding='utf-8').read()
    return json.loads(text), text


def save(path, data, text):
    """Write the file in the form it had: one line or indented, with or without spaces after the marks."""
    if text.startswith('{\n') or text.startswith('[\n'):
        new = json.dumps(data, ensure_ascii=False, indent=len(text[2:]) - len(text[2:].lstrip(' ')))
    else:
        new = json.dumps(data, ensure_ascii=False, separators=(', ', ': ') if '": ' in text[:200] else (',', ':'))
    new += text[len(text.rstrip('\n')):]
    if new != text:
        open(path, 'w', encoding='utf-8').write(new)


def main():
    for path in sorted(glob.glob(os.path.join(ROOT, 'content', '*', 'facts.json'))):
        pack = os.path.dirname(path)
        facts, text = load(path)
        mine = [f for f in facts['facts'] if f['id'] in AGREED or f['id'] in DIFFER]
        if not mine:
            continue
        for f in mine:
            if f['id'] in AGREED:
                f['text'] = dict(AGREED[f['id']])
            else:
                f['status'], f['note'] = 'disputed', 'sources differ: ' + DIFFER[f['id']]
        save(path, facts, text)
        cards, text = load(os.path.join(pack, 'cards.json'))
        for c in cards['cards']:
            for lines in c['text'].values():
                for line in lines:
                    f = line.get('facts_in_text')
                    if f and len(f) == 1 and f[0] in AGREED:
                        line.update(AGREED[f[0]])
        save(os.path.join(pack, 'cards.json'), cards, text)
        asked, text = load(os.path.join(pack, 'questions.json'))
        asked['questions'] = [q for q in asked['questions'] if not any(f'"{f}"' in json.dumps(q) for f in DIFFER)]
        save(os.path.join(pack, 'questions.json'), asked, text)
        tips = os.path.join(pack, 'tips.json')
        assert not (os.path.exists(tips) and any(f'"{f}"' in open(tips, encoding='utf-8').read() for f in DIFFER)), pack + ': a tip rests on a fact that is hidden now'
        print(os.path.basename(pack) + ':', ', '.join(f['id'] for f in mine))


if __name__ == '__main__':
    main()
