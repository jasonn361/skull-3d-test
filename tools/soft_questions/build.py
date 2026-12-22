"""Practice questions for the soft-tissue layers (person, 2026-12-18: a new layer ships with the bones' full set,
practice questions included). One general rule for every region and layer:

  every part (muscle, tendon, ligament, ...):  "name it" (4 choices: the nearest other parts of its own layer and
                                                region) and "tap it"
  every landmark of a part (tools/soft_landmarks: origin, insertion, heads, attachments):
                                               "tap it", and "which one is highlighted" (mcq, 4 choices: the
                                               part's other landmarks first, then the same kind on the nearest parts)
  every muscle that arises from (inserts on)   "which bone does <muscle> arise from / insert on" (mcq: the bone and
  ONE bone, by its checked relation rows:      the three nearest other bones of the bone's own region, the muscle's
                                               own checked fact that names the bone as its "why"; only facts with status
                                               cross_checked, two sources). The rows are complete (tools/relations/
                                               muscles.py --check): no wrong choice is a bone it is attached to too

Only names, places and checked facts; no new text claims. Idempotent: questions it made carry "by": TAG and are
replaced on every run; others are left alone.
    python3 tools/soft_questions/build.py <registry region id> [...]      e.g. lower_limb_muscles
"""
import json, os, re, sys, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
import attach_names  # noqa: E402  (which regions have the bones: no inside view)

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
    """The bones a question can name: where each stands, and the regions that have it. A tooth and a cartilage are no
    bones; a sesamoid lies in a tendon, so it is never a clearly wrong answer."""
    out = {}
    for rid in attach_names.bone_regions():
        if 'bone' not in REG[rid]['layers']:
            continue
        at = {content_id(p['id']): np.array(p['center']) for p in reversed(read(REG[rid].get('manifest') or f'models/{rid}/manifest.json')['parts'])}
        for c in read(f'content/{rid}/cards.json')['cards']:
            if c.get('type') == 'bone' and c['id'] in at and not c['id'].startswith(('tooth_', 'sesamoid')):
                out.setdefault(c['id'], (at[c['id']], set()))[1].add(rid)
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
    # which bone: from the checked relation rows (any region's relations.json naming the muscle). A row can lead to a
    # set of places, the spinous processes of T2 to T5: each of their bones is right. A muscle that ends on a costal
    # cartilage is not asked about the rib. The "why" is a fact that names the bone, the muscle's own first; without
    # one (extensor digiti minimi "ends in the extensor expansion") there is no question.
    bones, rows, own = bone_cards(), {}, {}
    for f in facts_of(rid).values():
        if f.get('kind') == 'attachment' and f.get('status') == 'cross_checked':
            own.setdefault((f['about'], f.get('relation')), []).append(f)

    def why(e, kind, bone, fid):
        for f in own.get((e, kind), []):   # ("bones": the places it names; the leg's muscles have one fact for all of them)
            if 'bones' not in f or any(re.sub(r'_[rl]$', '', b.split('.', 1)[0]) == bone for b in f['bones']):
                return f['id']
        return fid
    for name in sorted(os.listdir(os.path.join(ROOT, 'content'))):
        if not os.path.isfile(os.path.join(ROOT, 'content', name, 'relations.json')):
            continue
        F, sets = facts_of(name), {}
        if os.path.isfile(os.path.join(ROOT, 'content', name, 'entities.json')):
            sets = {x['id']: x['members'] for x in read(f'content/{name}/entities.json')['entities'] if x.get('members')}
        for r in read(f'content/{name}/relations.json').get('relations', []):
            if r.get('type') not in ('origin', 'insertion') or r['a'] not in centre:
                continue
            if (F.get(r['fact']) or {} if r.get('fact') else r).get('status') != 'cross_checked':
                continue
            for end in sets.get(r['b'], [r['b']]):
                bone = 'rib_' + end[len('cartilage.costal_'):] if end.startswith('cartilage.costal_') else end.split('.', 1)[0]
                if bone in bones:
                    right = rows.setdefault((r['a'], r['type']), {})
                    right[bone] = right.get(bone) or why(r['a'], r['type'], bone, r.get('fact') if name != rid else None)
    for (e, kind), right in sorted(rows.items()):
        if len(right) != 1 or C[e].get('subtype') == 'ring':   # (one right answer per question; a ring arises from no bone)
            continue
        (b, fid), = right.items()
        # (its own region first: the hand hangs beside the thigh)
        others = sorted([x for x in bones if x != b], key=lambda x: (not bones[x][1] & bones[b][1], float(np.linalg.norm(bones[x][0] - bones[b][0]))))[:3]
        if not fid or len(others) < 3:
            continue
        mvi, men = C[e]['names']['vi'], C[e]['names']['en']
        if C[e].get('type') != 'muscle' or C[e].get('subtype'):   # ("the iliotibial tract", but "biceps brachii")
            men = 'the ' + men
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
