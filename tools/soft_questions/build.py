"""Practice questions for the soft-tissue layers (person, 2026-12-18: a new layer ships with the bones' full set,
practice questions included). One general rule for every region and layer:

  every part (muscle, tendon, ligament, ...):  "name it" (4 choices: the nearest other parts of its own layer and
                                                region) and "tap it"
  every landmark of a part (tools/soft_landmarks: origin, insertion, heads, attachments):
                                               "tap it", and "which one is highlighted" (mcq, 4 choices: the
                                               part's other landmarks first, then the same kind on the nearest parts)
  every muscle with checked attachment rows:   "which bone does <muscle> arise from / insert on" (mcq: the right
                                               bones and the nearest other bones of the region, the checked fact as
                                               its "why"; only facts with status cross_checked, two sources)

Only names, places and checked facts; no new text claims. Idempotent: questions it made carry "by": TAG and are
replaced on every run; others are left alone.
    python3 tools/soft_questions/build.py <registry region id> [...]      e.g. lower_limb_muscles
"""
import json, os, re, sys, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TAG = 'tools/soft_questions'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def registry():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return {r['id']: r for r in json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))['regions']}


REG = registry()


def content_id(part):
    return part[:-2] if part.endswith(('_r', '_l')) else part


def seeded(key, seq):
    """A fixed order for a question's choices (the same on every run)."""
    return sorted(seq, key=lambda x: hashlib.md5((key + '|' + x).encode()).hexdigest())


def bone_cards():
    out = {}
    for rid, r in REG.items():
        if r.get('status') == 'ready' and 'bone' in r.get('layers', []):
            p = os.path.join(ROOT, 'content', rid, 'cards.json')
            if os.path.exists(p):
                for c in read(f'content/{rid}/cards.json')['cards']:
                    if c.get('type') == 'bone':
                        out.setdefault(c['id'], (rid, c))
    return out


def facts_of(region):
    p = os.path.join(ROOT, 'content', region, 'facts.json')
    return {f['id']: f for f in read(f'content/{region}/facts.json').get('facts', [])} if os.path.exists(p) else {}


def build(rid):
    reg = REG[rid]
    man = read(reg['manifest'])
    cards = read(f'content/{rid}/cards.json')['cards']
    C = {c['id']: c for c in cards}
    Q = read(f'content/{rid}/questions.json')
    Q['questions'] = [q for q in Q['questions'] if q.get('by') != TAG]
    have = {q['id'] for q in Q['questions']}
    centre = {}
    for p in man['parts']:
        centre.setdefault(content_id(p['id']), np.array(p['center']))
    ents = [e for e in centre if e in C]
    lm = {}
    for c in cards:
        if c.get('type') == 'landmark' and c.get('part') in centre:
            lm.setdefault(c['part'], []).append(c['id'])
    L = read(os.path.join(os.path.dirname(reg['manifest']), 'landmarks.json'))['landmarks']
    lpos = {}
    for l in L:
        lpos.setdefault(l['card'], np.array(l['p']))
    out = []

    def add(q):
        if q['id'] not in have:
            q['by'] = TAG
            out.append(q)
            have.add(q['id'])

    def nearest(e, pool, k):
        return sorted([x for x in pool if x != e], key=lambda x: (float(np.linalg.norm(centre[x] - centre[e])), x))[:k]

    for e in ents:
        layer = C[e].get('type')
        kin = {'muscle', 'aponeurosis'} if layer in ('muscle', 'aponeurosis') else {layer}   # an aponeurosis is asked among the muscles it sits with
        pool = [x for x in ents if C[x].get('type') in kin and C[x]['names']['vi'] != C[e]['names']['vi']]
        opts = nearest(e, pool, 3)
        if len(opts) == 3:
            add({'item': e, 'depth': 'core', 'id': 'name_it.identity:' + e, 'kind': 'name_it', 'template': 'identity', 'facts': [],
                 'options': [e] + seeded(e, opts)})
        add({'item': e, 'depth': 'core', 'id': 'point_it.identity:' + e, 'kind': 'point_it', 'template': 'identity', 'facts': []})
        for l in lm.get(e, []):
            add({'item': l, 'depth': C[l].get('depth', 'core'), 'id': 'point_it.identity:' + l, 'kind': 'point_it', 'template': 'identity', 'facts': []})
            own = [x for x in lm[e] if x != l and C[x]['names']['vi'] != C[l]['names']['vi']]
            kind = l.rsplit('.', 1)[1]
            near = [f'{x}.{kind}' for x in nearest(e, [x for x in ents if f'{x}.{kind}' in C], 6)]
            if l in lpos:
                near = sorted(near, key=lambda x: float(np.linalg.norm(lpos.get(x, centre[C[x]['part']]) - lpos[l])))
            choices = (own + [x for x in near if x not in own])[:3]
            if len(choices) == 3:
                add({'item': l, 'depth': C[l].get('depth', 'core'), 'id': 'mcq.identity:' + l, 'kind': 'mcq', 'template': 'identity',
                     'facts': [], 'prompt': {'vi': 'Vùng được tô sáng là mốc nào?', 'en': 'Which landmark is in the highlighted area?'},
                     'options': [l] + seeded(l, choices)})
    # which bone: from the checked relation rows (any region's relations.json naming the muscle)
    bones = bone_cards()
    rows = {}
    for name in sorted(os.listdir(os.path.join(ROOT, 'content'))):
        p = os.path.join(ROOT, 'content', name, 'relations.json')
        if os.path.isfile(p):
            F = None
            for r in read(f'content/{name}/relations.json').get('relations', []):
                if r.get('type') in ('origin', 'insertion') and r.get('a') in centre and r.get('fact'):
                    F = F if F is not None else facts_of(name)
                    f = F.get(r['fact'])
                    bone = r['b'].split('.', 1)[0]
                    if f and f.get('status') == 'cross_checked' and bone in bones:
                        rows.setdefault((r['a'], r['type']), []).append((bone, f['id']))
    bone_centre = {}
    for b, (brid, _) in bones.items():
        mp = os.path.join(ROOT, 'models', brid, 'manifest.json')
        if os.path.exists(mp) and brid not in bone_centre:
            for p in read(f'models/{brid}/manifest.json').get('parts', []):
                bone_centre.setdefault(content_id(p['id']), np.array(p['center']))
    for (e, kind), got in sorted(rows.items()):
        right = []
        for b, fid in got:
            if b not in [x for x, _ in right]:
                right.append((b, fid))
        if len(right) != 1:   # (one right answer per question: a muscle from several bones is asked about each fact elsewhere)
            continue
        b, fid = right[0]
        if b not in bone_centre:
            continue
        others = sorted([x for x in bone_centre if x != b and x in bones and x not in [y for y, _ in got]],
                        key=lambda x: float(np.linalg.norm(bone_centre[x] - bone_centre[b])))[:3]
        if len(others) < 3:
            continue
        mvi, men = C[e]['names']['vi'], C[e]['names']['en']
        prompt = {'origin': {'vi': f'{mvi[0].upper() + mvi[1:]} có nguyên ủy ở xương nào?', 'en': f'Which bone does {men} arise from?'},
                  'insertion': {'vi': f'{mvi[0].upper() + mvi[1:]} bám tận vào xương nào?', 'en': f'Which bone does {men} insert on?'}}[kind]
        add({'item': e, 'depth': 'core', 'id': f'mcq.{kind}:{e}', 'kind': 'mcq', 'template': kind, 'facts': [fid], 'prompt': prompt,
             'options': [b] + seeded(e + kind, others), 'why': {b: fid}})
    Q['questions'] += out
    with open(os.path.join(ROOT, 'content', rid, 'questions.json'), 'w', encoding='utf-8') as f:
        json.dump(Q, f, ensure_ascii=False, separators=(',', ':'))
    kinds = {}
    for q in out:
        kinds[q['kind']] = kinds.get(q['kind'], 0) + 1
    return len(out), kinds


def main():
    for rid in [a for a in sys.argv[1:] if not a.startswith('-')]:
        n, kinds = build(rid)
        print(rid, n, 'questions', kinds)


if __name__ == '__main__':
    main()
