"""After tools/soft_landmarks/build.py: an origin/insertion landmark card it made from attach_extra.json (no relation
row: the end lies on a tendon or fascia, e.g. palmaris longus -> palmar aponeurosis, the lumbricals) has no text;
give it the muscle's own checked sentence for that end from content/upper_limb_muscles/facts.json. Idempotent.
    python3 tools/arm_muscles/fill_cards.py"""
import json, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
C = os.path.join(ROOT, 'content/upper_limb_muscles/')
facts = json.load(open(C + 'facts.json', encoding='utf-8'))['facts']
doc = json.load(open(C + 'cards.json', encoding='utf-8'))
n = 0
for c in doc['cards']:
    if c.get('type') != 'landmark' or c['text']['core'] or c['text']['extra']:
        continue
    ent, _, end = c['id'].rpartition('.')
    if end not in ('origin', 'insertion'):
        continue
    rows = [f for f in facts if f['about'] == ent and f.get('relation') == end and f['kind'] == 'attachment'][:3]
    if rows:
        c['text']['core'] = [{'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]} for f in rows]
        c['facts'] = [f['id'] for f in rows]
        n += 1
with open(C + 'cards.json', 'w', encoding='utf-8') as f:
    json.dump(doc, f, ensure_ascii=False, indent=1); f.write('\n')
print('filled', n)
