"""Release check for soft-tissue layers (person, 2026-12-18: every new part ships with the bones' full
feature set at once). For every registry member region that holds a soft layer (muscle, ligament, nerve,
vessel, organ: registry status "member" with "layer_of"), each of its parts must have:
- a card with a Vietnamese and an English name;
- a Latin name (content/latin_names.json), unless listed with null there on purpose (no TA98 term);
- at least one landmark of its own (an id "<entity>.<...>" in some models/*/landmarks.json);
- practice questions (an item of the region's questions.json): "name it" and "tap it" at least;
- muscles: an action to play (the region's motions file, js/muscle_motion.js), a tendon by its muscle's.
Exit 1 and a list when anything is missing.   python3 tools/layer_check.py [--quiet]
"""
import json, os, re, sys, glob
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SOFT = {'muscle', 'ligament', 'nerve', 'vessel', 'organ'}


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def registry():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))


def main():
    reg = registry()
    latin = read('content/latin_names.json')['names']
    landmark_ids = set()
    for f in glob.glob(os.path.join(ROOT, 'models', '*', 'landmarks.json')):
        for l in json.load(open(f, encoding='utf-8')).get('landmarks', []):
            landmark_ids.add(l['id'])
    owners = {}
    for lid in landmark_ids:
        parts = lid.split('.')
        for k in range(2, len(parts)):
            owners['.'.join(parts[:k])] = True
    extra = json.load(open(os.path.join(ROOT, 'tools', 'soft_landmarks', 'attach_extra.json'), encoding='utf-8'))
    # (parts with no bony attachment of their own, listed with "attachments": []; parts with no action of their own,
    # listed in the motions file's "static": tendons, aponeuroses)
    no_marks = {k for k, v in extra.items() if isinstance(v, dict) and v.get('attachments') == []}
    problems, total = [], 0
    for r in reg['regions']:
        if r.get('status') != 'member' or not r.get('layer_of') or not SOFT & set(r.get('layers', [])):
            continue
        rid = r['id']
        man = read(r['manifest'])
        cards = {c['id']: c for c in read(f'content/{rid}/cards.json')['cards']}
        qs = read(f'content/{rid}/questions.json')['questions']
        kinds = {}
        for q in qs:
            kinds.setdefault(q['item'], set()).add(q['kind'])
        mot = read(r['motions']) if r.get('motions') else {}
        motions, static = mot.get('muscles', {}), set(mot.get('static', []))
        for p in man['parts']:
            total += 1
            pid = p['id']
            eid = re.sub(r'_[rl]$', '', pid)
            miss = []
            c = cards.get(eid)
            if not c or not c['names'].get('vi') or not c['names'].get('en'):
                miss.append('names')
            if eid not in latin:
                miss.append('Latin')
            if eid not in owners and eid not in no_marks:
                miss.append('landmarks')
            if not {'name_it', 'point_it'} <= kinds.get(eid, set()):
                miss.append('questions')
            if p.get('layer') == 'muscle' and pid not in motions and pid not in static and eid not in static:
                miss.append('animation')
            if miss:
                problems.append((rid, eid, miss))
    if problems:
        by = {}
        for rid, eid, miss in problems:
            for m in miss:
                by.setdefault((rid, m), []).append(eid)
        for (rid, m), ids in sorted(by.items()):
            print(f'{rid}: {len(ids)} without {m}' + ('' if '--quiet' in sys.argv else ': ' + ', '.join(ids)))
        print(f'LAYER CHECK: FAIL ({len(problems)} of {total} parts incomplete)')
        sys.exit(1)
    print(f'LAYER CHECK: PASS ({total} parts complete)')


main()
