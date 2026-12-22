"""Facts on which the sources differ: hidden everywhere (the person's rule, 2026-12-16: a fact is shown only when two
independent sources agree).

DIFFER gives each fact its new wording, what every source says, and the sources the app does not have yet. In every pack that
holds the fact, the fact and its line on the card get that wording and the status "disputed", which no page shows; questions
that use the fact go. A memory tip that rests on it has to be reworded by hand first (the tool stops). Idempotent.

    python3 tools/audit_gaps/disputes.py
"""
import glob
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CITE = {'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'}
SOURCES = [
    {'id': 'dartmouth-bha-ch39', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 39: The vertebral column", 'publisher': 'dartmouth',
     'url': 'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_7/chapter_39.html', **CITE},
    {'id': 'david-1998-craniovertebral', 'title': 'David et al. 1998: Cartilaginous development of the human craniovertebral junction (Journal of Anatomy 192:269-277)',
     'publisher': 'journal of anatomy', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC1467760', **CITE},
]
DIFFER = {
    'f.axis.dens.origin': {
        'text': {'vi': 'Sách khác nhau về nguồn gốc của răng đốt trục: là thân của đốt đội dính vào đốt trục, hay không phải như vậy.',
                 'en': 'Books differ on where the dens comes from: the body of the atlas fused onto the axis, or not.'},
        'says': {'kh-axis': 'the dens is the body of the atlas, which separated and fused onto the axis',
                 'wp-atlas': 'the atlas has no body, because it has fused with the axis',
                 'wp-axis': 'the centre at the tip of the dens is the upper epiphyseal plate of the atlas (so the dens counts as its body)',
                 'dartmouth-bha-ch39': 'that the dens represents the body of the atlas is often claimed, but doubtful (after Jenkins, Anat. Rec. 164, 1969)',
                 'david-1998-craniovertebral': 'the dens does not come from the body of the atlas alone; it seems to grow from a short projection of the axis'},
    },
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
    return new != text


def uses(o, fact):
    return fact in json.dumps(o)


def main():
    path = os.path.join(ROOT, 'content', 'sources.json')
    listed, text = load(path)
    have = {s['id'] for s in listed['sources']}
    listed['sources'] += [s for s in SOURCES if s['id'] not in have]
    save(path, listed, text)
    have |= {s['id'] for s in SOURCES}
    for fact, new in DIFFER.items():
        assert set(new['says']) <= have, set(new['says']) - have
        for path in sorted(glob.glob(os.path.join(ROOT, 'content', '*', 'facts.json'))):
            facts, text = load(path)
            row = next((f for f in facts['facts'] if f['id'] == fact), None)
            if row is None:
                continue
            pack = os.path.dirname(path)
            tips = os.path.join(pack, 'tips.json')
            assert not (os.path.exists(tips) and uses(load(tips)[0], fact)), f'a tip of {pack} rests on {fact}: reword it first'
            row.update(text=dict(new['text']), status='disputed', sources=[{'ref': r} for r in new['says']],
                       checked={'anatomy': [{'ref': r, 'value': v} for r, v in new['says'].items()]})
            save(path, facts, text)
            cards, text = load(os.path.join(pack, 'cards.json'))
            lines = [line for c in cards['cards'] for part in c['text'].values() for line in part if line.get('facts_in_text') == [fact]]
            assert lines, f'no line of its own for {fact} on a card of {pack}'
            for line in lines:
                line.update(new['text'])
            save(os.path.join(pack, 'cards.json'), cards, text)
            asked, text = load(os.path.join(pack, 'questions.json'))
            left = [q for q in asked['questions'] if not uses(q, fact)]
            gone = len(asked['questions']) - len(left)
            asked['questions'] = left
            save(os.path.join(pack, 'questions.json'), asked, text)
            print(fact, 'in', os.path.basename(pack) + ':', len(lines), 'line on a card,', gone, 'questions taken out')


if __name__ == '__main__':
    main()
