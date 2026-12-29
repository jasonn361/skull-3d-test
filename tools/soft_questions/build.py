"""Practice questions for the soft-tissue layers (person, 2026-12-18: a new layer ships with the bones' full set,
practice questions included). One general rule for every region and layer:

  every part (muscle, tendon, ligament, ...):  "name it" (4 choices: the nearest other parts of its own layer and
                                                region) and "tap it"
  every landmark of a part (tools/soft_landmarks: origin, insertion, heads, attachments):
                                               "tap it", and "which one is highlighted" (mcq, 4 choices: the
                                               part's other landmarks first, then the same kind on the nearest parts)
  every end of a muscle that is on one bone:   "which bone does <muscle> arise from / insert on" (mcq, 4 bones). Which
                                               ends those are was read by hand from the cards: ends.py. Wrong answers:
                                               up to two bones of the muscle's other end, with their checked line as the
                                               reason ("Why not"), then the bones of the region nearest to the place
                                               itself, one of a kind (one rib, one vertebra); never a bone that a
                                               textbook also names. Where the books of the two languages name other bones,
                                               each language has its own question ("langs")

Only names, places and checked facts (status cross_checked, two sources); no new text claims. Idempotent: questions it
made carry "by": TAG and are replaced on every run; others are left alone.
    python3 tools/soft_questions/build.py <registry region id> [...]      e.g. lower_limb_muscles
    python3 tools/soft_questions/build.py --ends <region id> [...]        only prints the "which bone" questions, to read
    python3 tools/soft_questions/build.py --keep <region id> [...]        a question that is there already keeps its choices (after new shapes
                                                                          of a layer, when the nearest parts came out in another order)
"""
import json, os, re, struct, sys, hashlib
import numpy as np
from ends import ENDS, ENDS_EN, NOT_ASKED, ALSO_NAMED, ALSO_NAMED_EN, WITHOUT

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


def triangles(runs):
    """the triangles of a painted area (js/regions.js decodeRuns)"""
    out, at = set(), 0
    for gap, more in zip(runs[::2], runs[1::2]):
        out.update(range(at + gap, at + gap + more + 1)); at += gap + more + 1
    return out


def seeded(key, seq):
    """A fixed order for a question's choices (the same on every run)."""
    return sorted(seq, key=lambda x: hashlib.md5((key + '|' + x).encode()).hexdigest())


def facts_of(region):
    p = os.path.join(ROOT, 'content', region, 'facts.json')
    return {f['id']: f for f in read(f'content/{region}/facts.json').get('facts', [])} if os.path.exists(p) else {}


# ---- which bone a muscle arises from or inserts on

BONE_REGIONS = ['skull', 'vertebral_column', 'thorax', 'upper_limb', 'pelvis', 'lower_limb']
VERTEBRAE = ['atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + [f'vertebra_t{i}' for i in range(1, 13)] + [f'vertebra_l{i}' for i in range(1, 6)]
SPINE = {n: v for n, v in zip([f'{k}{i}' for k, m in (('C', 7), ('T', 12), ('L', 5)) for i in range(1, m + 1)], VERTEBRAE)}
FAMILIES = [('rib', r'rib_'), ('vertebra', r'atlas$|axis$|vertebra_'), ('sternum', r'manubrium$|sternum_body$|xiphoid_process$'),
            ('finger', r'(proximal|middle|distal)_phalanx_hand_'), ('toe', r'(proximal|middle|distal)_phalanx_'),
            ('metacarpal', r'metacarpal_'), ('metatarsal', r'metatarsal_')]
INSIDE = {'vomer', 'inferior_nasal_concha', 'palatine_bone', 'ethmoid_bone', 'lacrimal_bone', 'sesamoids_foot'}    # near much in the face and foot, but no answer to weigh
FRONT = {'nasal_bone', 'zygomatic_bone', 'mandible', 'hyoid_bone'}           # beside these the sphenoid is one of them
GROUPS = {'finger': 'phalanges_hand', 'toe': 'phalanges', 'metacarpal': 'metacarpals', 'metatarsal': 'metatarsals'}       # a line about the whole row
BONES = {}         # bone card id: (its card, points of its surface on the light model (the right side's where there are two), the regions it is in)


def surfaces(manifest):
    """{part id without its side: its points}, from the light model (metres, one frame for the whole body)"""
    man = read(manifest)
    b = open(os.path.join(ROOT, man['levels']['low']['file']), 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
    out = {}
    for node in j['nodes']:
        if 'mesh' in node:
            pid = (node.get('extras') or {}).get('part_id', node.get('name'))
            a = j['accessors'][j['meshes'][node['mesh']]['primitives'][0]['attributes']['POSITION']]; v = j['bufferViews'][a['bufferView']]
            if a['componentType'] != 5126 or v.get('byteStride', 12) != 12:
                raise SystemExit(f'{manifest}: points are not plain floats')
            p = np.frombuffer(data, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).astype(float)
            if content_id(pid) not in out or pid.endswith('_r'):
                out[content_id(pid)] = p
    return out


def bones():
    if not BONES:
        for rid in BONE_REGIONS:
            pts = surfaces(REG[rid].get('manifest') or f'models/{rid}/manifest.json')
            for c in read(f'content/{rid}/cards.json')['cards']:
                if c.get('type') == 'bone' and c.get('home') != 'teeth' and c['id'] in pts:
                    BONES.setdefault(c['id'], (c, pts[c['id']], set()))[2].add(rid)
    return BONES


def ids(words):
    """the bone ids of a line in ends.py: 'hip_bone R10-R12 C2 metatarsal_2-4'"""
    out = []
    for w in words.split():
        m = re.fullmatch(r'(R|C|T|L|\w+_)(\d+)(?:-(?:\1)?(\d+))?', w)
        for x in [w] if not m else [m[1] + str(i) for i in range(int(m[2]), int(m[3] or m[2]) + 1)]:
            out.append(SPINE.get(x) or re.sub(r'^R(?=\d)', 'rib_', x))
            if out[-1] not in bones():
                raise SystemExit(f'ends.py: no bone {out[-1]!r}')
    return out


BOTH = ('vi', 'en')


def ends_of(muscle, lang='vi'):
    """the bones of its two ends in the books of a language"""
    o, i = (ENDS_EN if lang == 'en' and muscle in ENDS_EN else ENDS)[muscle].split('|')
    return {'origin': ids(o), 'insertion': ids(i)}


def also_named(muscle, end, lang='vi'):
    return ids((ALSO_NAMED_EN if lang == 'en' and (muscle, end) in ALSO_NAMED_EN else ALSO_NAMED).get((muscle, end), ''))


def family(bone):
    return next((k for k, r in FAMILIES if re.match(r, bone)), bone)


def near(points, others):
    """for every point of the first list, its distance to the second"""
    return np.concatenate([np.sqrt(((q[:, None] - others[None]) ** 2).sum(-1)).min(1) for q in np.array_split(points, len(points) // 400 + 1)])


def which_bone(rid, man_path, cards, F, add, before):
    lines = {}         # (muscle, end): its checked facts
    for f in F.values():
        if f.get('kind') == 'attachment' and f.get('relation') in ('origin', 'insertion') and f.get('status') == 'cross_checked':
            lines.setdefault((f['about'], f['relation']), []).append(f)
    check_rows({c['id'] for c in cards})
    unread = [c['id'] for c in cards if c.get('type') in ('muscle', 'aponeurosis') and c['id'][7:] not in ENDS and c['id'][7:] not in ' '.join(WITHOUT.values()).split()]
    if unread:
        print(f'  {rid}: no word in ends.py about', ', '.join(unread))
    flesh = surfaces(man_path)

    def said(e, end, bone, langs):
        """the checked lines that say this end is on this bone: the card's one line for the end stands for every bone it
        names; where there are several, or the line was taken over from a bone's card, the one that is about this bone"""
        fs = [f for f in lines.get((e, end), []) if set(langs) <= set(f.get('langs', BOTH))]
        if len(fs) == 1 and 'copied_from' not in fs[0]:
            return fs
        return [f for f in fs if {bone, GROUPS.get(family(bone))} & {b.split('.', 1)[0] for b in f.get('bones', [])}]

    def ask(c, end, other, langs):
        """one question about an end, for the languages whose books agree on its bone"""
        e, m = c['id'], c['id'][7:]
        ats = [ends_of(m, lang) for lang in langs]
        at = {end: ats[0][end], other: [b for b in ats[0][other] if all(b in x[other] for x in ats)]}
        right = at[end][0]
        told = said(e, end, right, langs)
        if not told:
            raise SystemExit(f'{e} {end}: no checked line about {right}')
        barred = {right}.union(*(also_named(m, end, lang) for lang in langs))
        # the place: the part of the bone next to the muscle
        pts = bones()[right][1]; d = near(pts, flesh[e]); place = pts[d < d.min() + 0.004]
        place = place[np.linspace(0, len(place) - 1, min(len(place), 60)).astype(int)]
        own = [b for x in ats for b in x['origin'] + x['insertion']]
        around = set(REG[rid]['layer_of']).union(*(bones()[b][2] for b in own))       # the muscle's region and those of its bones
        inside = INSIDE | ({'sphenoid_bone'} if right in FRONT else set())
        far = {b: float(near(place, p).min()) for b, (_, p, regions) in bones().items() if b not in barred and (b in own or (b not in inside and regions & around))}
        count = {family(right): 1}
        wrong = []

        def take(pool, most):
            for b in pool:
                k = family(b)
                if len(wrong) < most and count.get(k, 0) < (2 if k == family(right) else 1):
                    wrong.append(b); count[k] = count.get(k, 0) + 1

        kinds = [family(b) for b in at[other]]      # the other end's bones in the order of ends.py, of a row of ribs or vertebrae the nearest
        nearest = sorted([b for b in at[other] if b in far], key=lambda x: (kinds.index(family(x)), far[x], x))
        qid = f'mcq.{end}:{e}' + ('.en' if langs == ('en',) else '')
        kept = before.get(qid, [])       # (--keep: the same wrong answers as before, where none of them has become a right one)
        if right in kept and not barred & {b for b in kept if b != right} and all(b in bones() for b in kept):
            wrong = [b for b in nearest if b in kept] + [b for b in kept if b != right and b not in nearest]
        else:
            kept = None
            take(nearest, 2)
            take(sorted([b for b in far if b not in at[other]], key=lambda x: (far[x], x)), 3)
        why, why_text, shown = {right: told[0]['id']}, {}, set()
        if len(told) > 1:
            why_text[right] = {k: ' '.join(f['text'][k] for f in told) for k in langs}
        for b in wrong:
            fs = said(e, other, b, langs) if b in at[other] else []
            key = tuple(f['id'] for f in fs)
            why[b] = key[0] if key and key not in shown else None      # one line is given once, for the first bone it names
            if why[b] and len(fs) > 1:
                why_text[b] = {k: ' '.join(f['text'][k] for f in fs) for k in langs}
            shown.add(key)
        vi, en = c['names']['vi'], re.sub(r'^(?=(long head|short head) |.* (muscle|sphincter|constrictor)$)', 'the ', c['names']['en'])  # "lateral pterygoid" stands without an article (tools/wording/README.md)
        prompt = {'origin': {'vi': f'{cap(vi)} có nguyên ủy ở xương nào?', 'en': f'Which bone does {en} arise from?'},
                  'insertion': {'vi': f'{cap(vi)} bám tận vào xương nào?', 'en': f'Which bone does {en} insert on?'}}[end]
        options = kept or [right] + seeded(e + end, wrong)
        add({'item': e, 'depth': 'core', 'id': qid, 'kind': 'mcq', 'template': end,
             **({'langs': list(langs)} if langs != BOTH else {}), 'facts': [f['id'] for f in told], 'prompt': {k: prompt[k] for k in langs},
             'options': options, 'answer': right, 'why': {b: why[b] for b in options}, **({'why_text': why_text} if why_text else {}),
             'option_names': {b: {k: cap(bones()[b][0]['names'][k]) for k in langs} for b in options}})

    for c in cards:
        m = c['id'][7:]
        if m not in ENDS:
            continue
        at = {lang: ends_of(m, lang) for lang in BOTH}
        for end, other in (('origin', 'insertion'), ('insertion', 'origin')):
            if (m, end) in NOT_ASKED:
                continue
            for langs in (BOTH,) if at['vi'][end] == at['en'][end] else (('vi',), ('en',)):
                if len(at[langs[0]][end]) == 1:
                    ask(c, end, other, langs)


def cap(s):
    return s[0].upper() + s[1:]


def check_rows(muscles):
    """every checked relation row names a bone that ends.py lists for that end (a row stands for "a thoracic vertebra" or
    "a rib" with one of them)"""
    wrong = []
    for name in sorted(os.listdir(os.path.join(ROOT, 'content'))):
        if os.path.isfile(os.path.join(ROOT, 'content', name, 'relations.json')):
            F = facts_of(name)
            for r in read(f'content/{name}/relations.json').get('relations', []):
                m, end, bone = r.get('a', '')[7:], r.get('type'), r.get('b', '').split('.', 1)[0]
                if r.get('a') not in muscles or m not in ENDS or end not in ('origin', 'insertion') or bone not in bones() or F.get(r.get('fact'), {}).get('status') != 'cross_checked':
                    continue
                for lang in r.get('langs', BOTH):
                    known = ends_of(m, lang)[end] + also_named(m, end, lang)
                    if bone not in known and not (family(bone) in ('rib', 'vertebra') and family(bone) in [family(b) for b in known]):
                        wrong.append(f"{r['id']} ({name}, {lang})")
    if wrong:
        raise SystemExit('relation rows that ends.py does not know: ' + ', '.join(sorted(set(wrong))))


def show(q):
    lang = 'en' if 'en' in q['prompt'] else 'vi'
    F = facts_of(next(r for r in REG if r.endswith('_muscles') and any(c['id'] == q['item'] for c in read(f'content/{r}/cards.json')['cards'])))
    line = lambda b: '' if not q['why'][b] else ': ' + (q.get('why_text', {}).get(b) or F[q['why'][b]]['text'])[lang]
    print(f"{q['prompt'][lang]}{' (' + lang + ' alone)' if q.get('langs') else ''}\n    = {q['option_names'][q['answer']][lang]}{line(q['answer'])}")
    print('\n'.join(f"      {q['option_names'][b][lang]}{line(b)}" for b in q['options'] if b != q['answer']))


def build(rid, only_print=False, keep=False):
    reg = REG[rid]
    man = read(reg['manifest'])
    cards = read(f'content/{rid}/cards.json')['cards']
    C = {c['id']: c for c in cards}
    Q = read(f'content/{rid}/questions.json')
    before = {q['id']: q['options'] for q in Q['questions'] if q.get('by') == TAG and q.get('options')} if keep else {}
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
    areas = {}      # what each landmark covers on the close-up model: two that lie on each other are no answers to weigh against each other
    marks = read(os.path.join(os.path.dirname(reg['manifest']), 'landmark_regions.json'))['marks'] if os.path.exists(os.path.join(ROOT, os.path.dirname(reg['manifest']), 'landmark_regions.json')) else {}
    for l in L:
        lpos.setdefault(l['card'], np.array(l['p']))
        if l['id'] in marks and l['card'] not in areas:
            areas[l['card']] = triangles(marks[l['id']]['full']['t'])
    apart = lambda x, l: len(areas.get(x, set()) & areas.get(l, set())) <= 0.3 * min(len(areas.get(x, ' ')), len(areas.get(l, ' ')))      # noqa: E731
    out = []

    def add(q):
        if q['id'] not in have:
            q['by'] = TAG
            out.append(q)
            have.add(q['id'])

    def row(l):
        """places of one row on a part (compartment_3, band_2): the name of the row and the number in it; 0: not in a row"""
        m = re.fullmatch(r'(?!attachment_)(\w+)_(\d+)', l.rsplit('.', 1)[1])
        return (m[1], int(m[2])) if m else ('', 0)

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
            own = [x for x in lm[e] if x != l and C[x]['names']['vi'] != C[l]['names']['vi']]; clear = [x for x in own if apart(x, l)]; own = clear if len(clear) > 2 else own
            # (the third compartment beside the second and the fourth; a crus beside the other crus, then the places nearest to it)
            own.sort(key=lambda x: (row(x)[0] != row(l)[0], abs(row(x)[1] - row(l)[1])) if row(l)[1] else
                     (row(x)[1] > 0, x.rsplit('_', 1)[-1] != l.rsplit('_', 1)[-1], float(np.linalg.norm(lpos[x] - lpos[l])) if x in lpos and l in lpos else 9))
            kind = l.rsplit('.', 1)[1]
            near = [f'{x}.{kind}' for x in nearest(e, [x for x in ents if f'{x}.{kind}' in C], 6)]
            if l in lpos:
                near = sorted(near, key=lambda x: float(np.linalg.norm(lpos.get(x, centre[C[x]['part']]) - lpos[l])))
            choices = (own + [x for x in near if x not in own])[:3]
            if len(choices) == 3:
                add({'item': l, 'depth': C[l].get('depth', 'core'), 'id': 'mcq.identity:' + l, 'kind': 'mcq', 'template': 'identity',
                     'facts': [], 'prompt': {'vi': 'Vùng được tô sáng là chi tiết giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'},
                     'options': [l] + seeded(l, choices)})
    if 'muscle' in reg.get('layers', []):
        which_bone(rid, reg['manifest'], [c for c in cards if c['id'] in centre], facts_of(rid), add, before)
    if only_print:
        for q in out:
            if q['template'] in ('origin', 'insertion'):
                show(q)
        return len(out), {}
    for q in out:
        if q['template'] == 'identity' and all(o in C for o in before.get(q['id'], ['-'])):
            q['options'] = before[q['id']]
    Q['questions'] += out
    with open(os.path.join(ROOT, 'content', rid, 'questions.json'), 'w', encoding='utf-8') as f:
        json.dump(Q, f, ensure_ascii=False, separators=(',', ':'))
    kinds = {}
    for q in out:
        kinds[q['kind']] = kinds.get(q['kind'], 0) + 1
    return len(out), kinds


def main():
    only_print = '--ends' in sys.argv
    for rid in [a for a in sys.argv[1:] if not a.startswith('-')]:
        n, kinds = build(rid, only_print, '--keep' in sys.argv)
        print(rid, n, 'questions', kinds)


if __name__ == '__main__':
    main()
