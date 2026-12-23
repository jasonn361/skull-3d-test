"""The borders and surfaces of the long bones' shafts that the app's textbook (VTT, pages 78, 100 and 105) teaches and the app
had no landmark for (2026-12-23): the ulna's anterior surface, the femur's three surfaces and its two front borders, the
fibula's anterior and posterior border and its three surfaces. This writes their records, cards, facts, sources, questions and
search entries, and moves the muscles that arise from such a surface to it: their rows named the whole shaft before.

What each of them covers on the bone is a rule of tools/landmark_levels (shafts.py; the femur's surfaces: leg.py). A new
landmark gets its place and an empty area here; one that is there already keeps what is painted, so a second run changes nothing.

    /tmp/bvenv/bin/python tools/shaft_landmarks/build.py
then tools/landmark_levels/shapes.py for the three bones, levels.py, order.py and choices.py, tools/relations/muscles.py and
the other steps of tools/relations/README.md, tools/latin_names (match.py, build.py), tools/right_answers/check.mjs."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'landmark_levels'))
import limbs  # noqa: E402
from order import ground  # noqa: E402
from solid import B, P  # noqa: E402

VTT = 'vtt-bai-giang-giai-phau-2026'
ELSEVIER = 'https://www.elsevier.com/resources/anatomy/skeletal-system/appendicular-skeleton/'
SOURCES = [
    *({'id': 'elsevier-' + page.split('/')[0], 'title': f'{title} (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': ELSEVIER + page, 'licence': 'all rights reserved; read and cite only', 'use': 'cite', 'lang': 'en'}
      for title, page in (('Anterior surface of femur', 'anterior-surface-of-femur/23750'), ('Lateral surface of femur', 'lateral-surface-of-femur/17643'), ('Medial surface of femur', 'medial-surface-of-femur/18900'),
                          ('Medial border of femur', 'medial-border-of-femur/23676'), ('Lateral border of femur', 'lateral-border-of-femur/24557'), ('Anterior border of fibula', 'anterior-border-of-fibula/20125'),
                          ('Posterior border of fibula', 'posterior-border-of-fibula/24059'), ('Lateral surface of fibula', 'lateral-surface-of-fibula/21736'), ('Medial surface of fibula', 'medial-surface-of-fibula/21649'),
                          ('Posterior surface of fibula', 'posterior-surface-of-fibula/24503'))),
    {'id': 'wp-body-of-femur', 'title': 'Body of femur', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Body_of_femur', 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'}]
# a bone: its page, how deep its borders and surfaces are taught (as those of its neighbours on that page), its region, its name
BONES = {'ulna': ('upper_limb', 'all', ['forearm'], 'xương trụ'), 'femur': ('lower_limb', 'all', ['thigh'], 'xương đùi'), 'fibula': ('lower_limb', 'core', ['leg'], 'xương mác')}

# id: names (vi, en, Latin, other Vietnamese names); its facts (the end of the id, the kind, vi, en, sources), the first says what it is;
# what its card says beyond them: (vi, en, facts)
LANDMARKS = {
    'ulna.anterior_surface': (('mặt trước xương trụ', 'anterior surface of the ulna', 'facies anterior', ['mặt trước']), [
        ('identity', 'identity', 'Mặt trước là mặt của thân xương trụ nằm giữa bờ trước và bờ gian cốt.', 'The anterior surface is the front of the shaft of the ulna, between its anterior and interosseous borders.', ['elsevier-anterior-surface-of-ulna', 'wp-ulna']),
        ('hollow', 'shape', 'Nửa trên của mặt trước hơi lõm và có lỗ nuôi xương.', 'The upper half of the anterior surface is slightly hollow and has the nutrient foramen.', [VTT, 'wp-ulna'])],
        [('Cơ gấp các ngón sâu bám ở mặt này và mặt trong; cơ sấp vuông bám ở một phần tư dưới của nó.', 'Flexor digitorum profundus arises from it and from the medial surface; pronator quadratus arises from its lower quarter.',
          ['f.ulna.medial_surface.fdp', 'f.ulna.body.pronator_quadratus'])]),
    'femur.anterior_surface': (('mặt trước', 'anterior surface', None, []), [
        ('identity', 'identity', 'Mặt trước là mặt nhẵn và lồi của thân xương đùi, nằm giữa bờ ngoài và bờ trong.', 'The anterior surface is the smooth, convex front of the femoral shaft, between its lateral and medial borders.', ['wp-body-of-femur', 'elsevier-anterior-surface-of-femur', 'kh-femur', VTT])],
        [('Cơ rộng giữa bám từ mặt này và mặt ngoài.', 'Vastus intermedius arises from it and from the lateral surface.', ['f.femur.body.vastus_intermedius'])]),
    'femur.lateral_surface': (('mặt ngoài', 'lateral surface', None, []), [
        ('identity', 'identity', 'Mặt ngoài là mặt của thân xương đùi nằm giữa bờ ngoài và đường ráp.', 'The lateral surface is the face of the femoral shaft between the lateral border and the linea aspera.', ['wp-body-of-femur', 'elsevier-lateral-surface-of-femur', 'kh-femur', VTT])],
        [('Cơ rộng giữa bám từ mặt này và mặt trước.', 'Vastus intermedius arises from it and from the anterior surface.', ['f.femur.body.vastus_intermedius'])]),
    'femur.medial_surface': (('mặt trong', 'medial surface', None, []), [
        ('identity', 'identity', 'Mặt trong là mặt của thân xương đùi nằm giữa bờ trong và đường ráp.', 'The medial surface is the face of the femoral shaft between the medial border and the linea aspera.', ['wp-body-of-femur', 'elsevier-medial-surface-of-femur', 'kh-femur', VTT])], []),
    'femur.medial_border': (('bờ trong', 'medial border', None, []), [
        ('identity', 'identity', 'Bờ trong chạy từ đầu dưới đường gian mấu xuống phía trước lồi cầu trong, giữa mặt trước và mặt trong của thân xương đùi.',
         'The medial border runs from the lower end of the intertrochanteric line down to the front of the medial condyle, between the anterior and medial surfaces of the femoral shaft.', ['wp-body-of-femur', 'elsevier-medial-border-of-femur']),
        ('faint', 'shape', 'Bờ trong của xương đùi không rõ nét.', 'The medial border of the femur is only faintly marked.', [VTT, 'wp-body-of-femur', 'elsevier-medial-border-of-femur'])], []),
    'femur.lateral_border': (('bờ ngoài', 'lateral border', None, []), [
        ('identity', 'identity', 'Bờ ngoài chạy từ góc trước dưới của mấu chuyển lớn xuống phía trước lồi cầu ngoài, giữa mặt trước và mặt ngoài của thân xương đùi.',
         'The lateral border runs from the lower front corner of the greater trochanter down to the front of the lateral condyle, between the anterior and lateral surfaces of the femoral shaft.', ['wp-body-of-femur', 'elsevier-lateral-border-of-femur']),
        ('faint', 'shape', 'Bờ ngoài của xương đùi không rõ nét.', 'The lateral border of the femur is only faintly marked.', [VTT, 'wp-body-of-femur', 'elsevier-lateral-border-of-femur'])], []),
    'fibula.anterior_border': (('bờ trước', 'anterior border', 'margo anterior', []), [
        ('identity', 'identity', 'Bờ trước chạy từ phía trước chỏm mác xuống phía trước mắt cá ngoài, giữa mặt ngoài và mặt trong của thân xương mác.',
         'The anterior border runs from the front of the head of the fibula down to the front of the lateral malleolus, between the lateral and medial surfaces of the shaft.', ['elsevier-anterior-border-of-fibula', 'grays-fibula-1918', VTT]),
        ('fork', 'shape', 'Ở đầu dưới, bờ trước đi ra ngoài rồi chia đôi, ôm lấy mắt cá ngoài.', 'At its lower end the anterior border turns outward and splits in two, embracing the lateral malleolus.', [VTT, 'grays-fibula-1918']),
        ('septum', 'relation', 'Vách gian cơ trước cẳng chân bám vào bờ trước, ngăn cách các cơ duỗi với các cơ mác.',
         'The anterior intermuscular septum of the leg attaches to the anterior border and separates the extensor muscles from the fibular muscles.', [VTT, 'grays-fibula-1918', 'elsevier-anterior-border-of-fibula'])], []),
    'fibula.posterior_border': (('bờ sau', 'posterior border', 'margo posterior', ['bờ ngoài']), [
        ('identity', 'identity', 'Bờ sau chạy từ phía sau chỏm mác xuống bờ sau mắt cá ngoài, giữa mặt ngoài và mặt sau của thân xương mác.',
         'The posterior border runs from the back of the head of the fibula down to the back of the lateral malleolus, between the lateral and posterior surfaces of the shaft.', ['elsevier-posterior-border-of-fibula', 'grays-fibula-1918', VTT]),
        ('turn', 'shape', 'Ở phần trên thân xương, bờ sau nằm ở phía ngoài hơn là phía sau; xuống dưới nó mới quay ra sau.', 'In the upper part of the shaft the posterior border faces outward rather than backward; lower down it turns to the back.', [VTT, 'grays-fibula-1918']),
        ('septum', 'relation', 'Vách gian cơ sau cẳng chân bám vào bờ sau, ngăn cách các cơ mác với các cơ ở phía sau cẳng chân.',
         'The posterior intermuscular septum of the leg attaches to the posterior border and separates the fibular muscles from the muscles at the back of the leg.', [VTT, 'grays-fibula-1918', 'elsevier-posterior-border-of-fibula'])], []),
    'fibula.lateral_surface': (('mặt ngoài', 'lateral surface', 'facies lateralis', []), [
        ('identity', 'identity', 'Mặt ngoài là mặt của thân xương mác nằm giữa bờ trước và bờ sau.', 'The lateral surface is the face of the fibular shaft between the anterior and posterior borders.', [VTT, 'elsevier-lateral-surface-of-fibula', 'grays-fibula-1918'])],
        [('Cơ mác dài bám ở phần trên, cơ mác ngắn bám ở phần dưới của mặt này.', 'Fibularis longus arises from its upper part, fibularis brevis from its lower part.', ['f.fibula.body.fibularis_longus', 'f.fibula.body.fibularis_brevis'])]),
    'fibula.medial_surface': (('mặt trong', 'medial surface', 'facies medialis', []), [
        ('identity', 'identity', 'Mặt trong là mặt hẹp của thân xương mác nằm giữa bờ trước và bờ gian cốt.', 'The medial surface is the narrow face of the fibular shaft between the anterior and interosseous borders.', [VTT, 'elsevier-medial-surface-of-fibula', 'grays-fibula-1918'])],
        [('Cơ duỗi các ngón chân dài, cơ duỗi ngón chân cái dài và cơ mác ba bám ở mặt này.', 'Extensor digitorum longus, extensor hallucis longus and fibularis tertius arise from it.',
          ['f.fibula.body.extensor_digitorum_longus', 'f.fibula.body.extensor_hallucis_longus', 'f.fibula.body.fibularis_tertius'])]),
    'fibula.posterior_surface': (('mặt sau', 'posterior surface', 'facies posterior', []), [
        ('identity', 'identity', 'Mặt sau là mặt của thân xương mác nằm giữa bờ gian cốt và bờ sau.', 'The posterior surface is the face of the fibular shaft between the interosseous and posterior borders.', [VTT, 'elsevier-posterior-surface-of-fibula'])],
        [('Cơ dép bám ở phần trên của mặt này; cơ gấp ngón chân cái dài và cơ chày sau cũng bám ở đây.', 'Soleus arises from its upper part; flexor hallucis longus and tibialis posterior arise here too.',
          ['f.fibula.body.soleus', 'f.fibula.body.flexor_hallucis_longus', 'f.fibula.body.tibialis_posterior'])]),
}

# The muscles that arise from these surfaces: where their row stood until now, the fact that says so, the surfaces, and for the
# questions three muscles that do not arise there (a fact of each).
MUSCLES = {
    'fibularis_longus': ('fibula.body', 'f.fibula.body.fibularis_longus', ['fibula.lateral_surface'], ('f.fibula.body.soleus', 'f.fibula.body.extensor_hallucis_longus', 'f.tibia.tibialis_anterior')),
    'fibularis_brevis': ('fibula.body', 'f.fibula.body.fibularis_brevis', ['fibula.lateral_surface'], ('f.fibula.body.flexor_hallucis_longus', 'f.fibula.body.extensor_digitorum_longus', 'f.tibia.popliteus')),
    'extensor_digitorum_longus': ('fibula.body', 'f.fibula.body.extensor_digitorum_longus', ['fibula.medial_surface'], ('f.fibula.body.fibularis_longus', 'f.fibula.body.soleus', 'f.tibia.flexor_digitorum_longus')),
    'extensor_hallucis_longus': ('fibula.body', 'f.fibula.body.extensor_hallucis_longus', ['fibula.medial_surface'], ('f.fibula.body.fibularis_brevis', 'f.fibula.body.flexor_hallucis_longus', 'f.tibia.tibialis_anterior')),
    'fibularis_tertius': ('fibula.body', 'f.fibula.body.fibularis_tertius', ['fibula.medial_surface'], ('f.fibula.body.fibularis_longus', 'f.fibula.body.soleus', 'f.tibia.popliteus')),
    'soleus': ('fibula.body', 'f.fibula.body.soleus', ['fibula.posterior_surface'], ('f.fibula.body.fibularis_longus', 'f.fibula.body.extensor_digitorum_longus', 'f.tibia.tibialis_anterior')),
    'flexor_hallucis_longus': ('fibula.body', 'f.fibula.body.flexor_hallucis_longus', ['fibula.posterior_surface'], ('f.fibula.body.fibularis_brevis', 'f.fibula.body.extensor_hallucis_longus', 'f.tibia.popliteus')),
    'tibialis_posterior': ('fibula.body', 'f.fibula.body.tibialis_posterior', ['fibula.posterior_surface'], ('f.fibula.body.fibularis_longus', 'f.fibula.body.fibularis_tertius', 'f.fibula.body.extensor_hallucis_longus')),
    'vastus_intermedius': ('femur.body', 'f.femur.body.vastus_intermedius', ['femur.anterior_surface', 'femur.lateral_surface'], ('f.femur.linea_aspera.adductor_longus', 'f.femur.gluteal_tuberosity.gmax', 'f.femur.lesser_trochanter.iliopsoas')),
    'flexor_digitorum_profundus': ('ulna.medial_surface', 'f.ulna.medial_surface.fdp', ['ulna.medial_surface', 'ulna.anterior_surface'], ('f.ulna.olecranon.triceps', 'f.ulna.supinator_crest.supinator', 'f.humerus.lateral_supracondylar_ridge.brachioradialis')),
    'pronator_quadratus': ('ulna.body', 'f.ulna.body.pronator_quadratus', ['ulna.anterior_surface'], ('f.ulna.olecranon.triceps', 'f.ulna.supinator_crest.supinator', 'f.radius.radial_tuberosity.biceps')),
}
FACE = {fact: faces[0] for _, fact, faces, _ in MUSCLES.values() if len(faces) == 1}
# A fact that named the whole shaft too: now as the textbook and its second source have it.
SAID = {'f.fibula.body.tibialis_posterior': ('Cơ chày sau có một phần nguyên ủy ở mặt sau thân xương mác.', 'Tibialis posterior takes part of its origin from the back of the shaft of the fibula.', [VTT, 'tma-posterior-compartment-leg'])}
# The line of the shaft's own card that says so: its facts, the line.
LINE = {'fibula.body': (['f.fibula.body.soleus', 'f.fibula.body.flexor_hallucis_longus', 'f.fibula.body.tibialis_posterior'],
                        'Mặt sau là nguyên ủy của cơ dép (ở phần trên), cơ chày sau và cơ gấp ngón chân cái dài.', 'The back gives origin to soleus (upper part), tibialis posterior and flexor hallucis longus.')}


def write(d, p):
    """Lists and dictionaries of a shared file in the layout it has: one line or indented, its separators, its last newline."""
    old = open(os.path.join(B.ROOT, p), encoding='utf-8').read()
    how = {'indent': len(old.split('\n', 2)[1]) - len(old.split('\n', 2)[1].lstrip())} if old.count('\n') > 1 else {'separators': (',', ':')} if ' ' not in old[:14] else {}
    with open(os.path.join(B.ROOT, p), 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, **how) + ('\n' if old.endswith('\n') else ''))


def put(rows, new, after=None):
    """The rows with these in the place of those of the same id; those that are new stand after a given one, or at the end."""
    at = {r['id']: i for i, r in enumerate(rows)}; fresh = [r for r in new if r['id'] not in at]
    for r in new:
        if r['id'] in at:
            rows[at[r['id']]] = r
    i = at.get(after, len(rows) - 1) + 1; rows[i:i] = fresh; return rows


def cap(x):
    return x[:1].upper() + x[1:]


def colours(page, part, found, V):
    """A colour of the page's palette for each new landmark of a bone, the largest first: the one that is most unlike those it
    touches (for a border, unlike the bone's other borders too)."""
    rgb = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in next(iter(page.R.values()))['palette']]); on = {k: ground(V, m) for k, m in page.marks.items() if page.by[k]['part'] == part}; got = {}
    on.update({k: q if how is not None else np.any([V.strip(x, 0.0015) for x in q], 0) for k, (q, how) in found.items()})
    for k in sorted(found, key=lambda k: -V.a[on[k]].sum()):
        wide = V.near(V.p[on[k]], 0.003); beside = {got.get(j, page.marks.get(j, {}).get('c')) for j, too in on.items() if j != k and ((wide & too).any() or found[k][1] is None and j.endswith(('border', 'crest')))} - {None}
        got[k] = max(range(len(rgb)), key=lambda c: (min((np.linalg.norm(rgb[c] - rgb[b]) for b in beside), default=1e9), -c))
    return got


def places(page, bone):
    """The records of a bone's new landmarks: the middle of each, a colour, and an area that shapes.py paints."""
    part = bone + '_r'; fresh = [k for k in LANDMARKS if k.startswith(bone + '.') and k not in page.by]
    if not fresh:
        return []
    V, found = limbs.shapes(part, fresh, page.marks, page.rid); hue = colours(page, part, found, V); top = max(m['z'] for k, m in page.marks.items() if page.by[k]['part'] == part); at = max(i for i, l in enumerate(page.L['landmarks']) if l['part'] == part) + 1
    for i, k in enumerate(fresh):
        q, how = found[k]; line = how is None; p = q[0][len(q[0]) // 2] if line else V.p[q][np.linalg.norm(V.p[q] - V.p[q].mean(0), axis=1).argmin()]; n = V.n[V.tree_of_places.query(p)[1]]; p, n = B.r5(p), [round(float(x), 3) for x in n]
        page.by[k] = {'id': k, 'part': part, 'kind': 'line' if line else 'area', 'pos': 'G', 'source_label': 'made by tools/shaft_landmarks/build.py', 'p': p, 'n': n, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}, **({'region': 'line'} if line else {})}
        page.marks[k] = {'full': {}, 'z': top + 1 + i, 'k': 3 if line else 0, 'a': [[*p, *n]], 'mm2': 0, 'c': hue[k], 'medium': {}, 'low': {}}
        page.L['landmarks'].insert(at + i, page.by[k])
        for r in page.R.values():
            r['marks'][k] = dict.fromkeys(page.marks[k])
    return fresh


def content(rid):
    """The cards, facts, sources, questions, relation rows and search entries of a page's new landmarks."""
    home = f'content/{rid}'; F, C, Q, R = (B.read(f'{home}/{x}.json') for x in ('facts', 'cards', 'questions', 'relations')); I, A, S = (B.read(f'content/{x}.json') for x in ('index', 'alt_names', 'sources'))
    known = {s['id'] for s in S['sources']}; S['sources'] += [s for s in SOURCES if s['id'] not in known]; known |= {s['id'] for s in SOURCES}; mine = [k for k in LANDMARKS if BONES[k.split('.')[0]][0] == rid]
    for f in F['facts']:
        if f['id'] in SAID:
            vi, en, refs = SAID[f['id']]; f['text'] = {'vi': vi, 'en': en}; f['sources'] = [{'ref': r} for r in refs]
    for c in C['cards']:
        for t in (*c['text']['core'], *c['text']['extra']) if c['id'] in LINE else ():
            if t['facts_in_text'] == LINE[c['id']][0]:
                t.update(vi=LINE[c['id']][1], en=LINE[c['id']][2])
    last = lambda rows, key, k: next(r['id'] for r in reversed(rows) if r[key] == k)        # noqa: E731
    for k in reversed(mine):
        bone, _, name = k.partition('.'); _, depth, region, _ = BONES[bone]; (vi, en, la, other), facts, more = LANDMARKS[k]; ids = [f'f.{k}.{f[0]}' for f in facts]; old = next((c for c in C['cards'] if c['id'] == k), {})
        assert all(len(f[4]) > 1 and known.issuperset(f[4]) for f in facts), k
        put(F['facts'], [{'id': i, 'about': k, 'kind': kind, 'text': {'vi': a, 'en': b}, 'depth': depth if n == 0 or depth == 'all' else 'extra', 'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []}
                         for n, (i, (_, kind, a, b, refs)) in enumerate(zip(ids, facts))], last(F['facts'], 'about', bone + '.body'))
        text = [{'vi': a, 'en': b, 'facts_in_text': [i]} for i, (_, _, a, b, _) in zip(ids, facts)] + [{'vi': a, 'en': b, 'facts_in_text': some} for a, b, some in more]
        put(C['cards'], [{'id': k, 'type': 'landmark', 'part': bone, 'kind': 'line' if name.endswith('border') else 'area', 'depth': depth, 'regions': region, 'names': {'vi': vi, 'vi_alt': other, 'en': en, 'la': la, 'vi_draft': False},
                          'text': {'core': text[:1], 'extra': text[1:]}, 'facts': ids + [i for _, _, some in more for i in some], 'contains': old.get('contains', [])}], bone + '.body')
        I['entities'][k] = {'pack': rid, 'layer': 'bone', 'vi': vi, 'en': en, 'in3d': True, 'part': bone, 'region': True}
        if any(x not in vi for x in other):
            A['names'][k] = {'vi': other}
    cards, facts = {c['id']: c for c in C['cards']}, {f['id']: f for f in F['facts']}

    def named(k):
        """A place as the questions name it: with its bone, where its own name does not say it."""
        n = cards[k]['names']; b = cards[cards[k]['part']]['names'] if cards[k]['type'] == 'landmark' else n; return {x: n[x] if b[x] in n[x] else f'{n[x]} ({b[x]})' for x in ('vi', 'en')}

    for k in reversed(mine):
        bone = cards[k]['part']; put(Q['questions'], [q for q in asked(k, cards, facts, named)], last(Q['questions'], 'item', bone + '.body'))
    for m, (was, fact, faces, _) in MUSCLES.items():
        i = next((i for i, r in enumerate(R['relations']) if r['id'] == f'r.muscle.{m}.origin.{was}'), None)
        if i is not None:
            there = {r['id'] for r in R['relations']} - {R['relations'][i]['id']}; row = R['relations'][i]; R['relations'][i:i + 1] = [r for k in faces if (r := {**row, 'id': f'r.muscle.{m}.origin.{k}', 'b': k})['id'] not in there]
    for q in Q['questions']:                # (typed: where on the bones does this muscle attach? This surface is a right answer too)
        for face in {FACE[f] for f in q['facts'] if f in FACE} if (q['kind'], q['template']) == ('fill', 'attachment') else ():
            if face not in q['accept']:
                bone = cards[cards[face]['part']]['names']; n = cards[face]['names']; q['accept'].insert(q['accept'].index(cards[face]['part'] + '.body') + 1, face)
                q.setdefault('accept_names', {})[face] = named(face); q['accept_text'] += [f'{n["vi"]} {bone["vi"]}', f'{n["en"]} of the {bone["en"]}', f'{n["en"]} of {bone["en"]}']
    for x, d in (('facts', F), ('cards', C), ('questions', Q), ('relations', R)):
        write(d, f'{home}/{x}.json')
    for x, d in (('index', I), ('alt_names', A), ('sources', S)):
        write(d, f'content/{x}.json')
    return len(mine)


def asked(k, cards, facts, named):
    """The practice questions on a landmark. (Of its wrong choices choices.py takes out the ones that lie where it lies.)"""
    c = cards[k]; bone = cards[c['part']]['names']; vi, en = c['names']['vi'], c['names']['en']; own, base = f'f.{k}.identity', {'item': k, 'depth': c['depth']}; short = {'vi': vi.replace(' ' + bone['vi'], ''), 'en': en.replace(f' of the {bone["en"]}', '')}
    pool = [o for o, x in cards.items() if x['type'] == 'landmark' and x['part'] == c['part'] and o != k and facts.get(f'f.{o}.identity', {}).get('status') == 'cross_checked' and not o.endswith('.nutrient_foramen')]
    pool.sort(key=lambda o: (cards[o]['kind'] != c['kind'], cards[o]['depth'] != c['depth'], o)); options = [k] + pool[:3]; typed = [f'{short["vi"]} {bone["vi"]}', f'{short["en"]} of the {bone["en"]}', f'{short["en"]} of {bone["en"]}', short['vi'], short['en']]
    typed = [x for x in dict.fromkeys(typed) if x not in (vi, en)]; text = facts[own]['text']; blank = {'vi': text['vi'].replace(cap(short['vi']), '____', 1), 'en': text['en'].replace('The ' + short['en'], 'the ____', 1)}; assert '____' in blank['vi'] and '____' in blank['en'], k
    yield {**base, 'id': f'reveal.identity:{k}', 'kind': 'reveal', 'template': 'identity', 'facts': [own]}
    yield {**base, 'id': f'name_it.identity:{k}', 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': options, 'accept_text': typed}
    yield {**base, 'id': f'mcq.identity:{k}', 'kind': 'mcq', 'template': 'identity', 'facts': [own], 'prompt': {'vi': 'Vùng được tô sáng là mốc giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'}, 'options': options, 'why': {o: f'f.{o}.identity' for o in options}}
    yield {**base, 'id': f'point_it.identity:{k}', 'kind': 'point_it', 'template': 'identity', 'facts': [], 'prompt': {'vi': f'Chạm vào: {named(k)["vi"]}', 'en': f'Tap: {named(k)["en"]}'}}
    yield {**base, 'id': f'fill.identity:{k}', 'kind': 'fill', 'template': 'identity', 'fact': own, 'facts': [own], 'text': {'vi': f'{cap(bone["vi"])}: {blank["vi"]}', 'en': f'{cap(bone["en"])}: {blank["en"]}'}, 'accept_text': typed}
    for f in (facts[i] for i in c['facts'] if facts[i]['kind'] in ('shape', 'relation')):
        yield {**base, 'depth': f['depth'], 'id': f'reveal.shape:{k}:{f["id"]}', 'kind': 'reveal', 'template': 'shape', 'fact': f['id'], 'facts': [f['id']], 'prompt': {'vi': f'{cap(named(k)["vi"])}: có đặc điểm gì?', 'en': f'{cap(named(k)["en"])}: what is notable?'}}
    for m, (_, fact, faces, others) in MUSCLES.items():
        if k in faces:
            some = {facts[i]['object']['en']: (i, facts[i]['object'], named(k if i == fact else FACE.get(i, facts[i]['about']))) for i in (fact, *others)}
            yield {**base, 'depth': facts[fact]['depth'] if c['depth'] == 'core' else c['depth'], 'id': f'mcq.attachment:{k}:{fact}', 'kind': 'mcq', 'template': 'attachment', 'fact': fact, 'facts': [fact],
                   'prompt': {'vi': f'Cơ nào sau đây bám vào {named(k)["vi"]}?', 'en': f'Which of these muscles attaches to the {named(k)["en"]}?'}, 'options': list(some), 'answer': facts[fact]['object']['en'], 'why': {o: i for o, (i, _, _) in some.items()},
                   'why_text': {o: {'vi': f'{cap(n["vi"])} bám vào {w["vi"]}.', 'en': f'{cap(n["en"])} attaches to the {w["en"]}.'} for o, (_, n, w) in some.items()}}


def main():
    for rid in dict.fromkeys(b[0] for b in BONES.values()):
        page = P.Page(rid); fresh = [k for bone, b in BONES.items() if b[0] == rid for k in places(page, bone)]
        if fresh:
            page.write({k: (page.by[k], page.marks[k]) for k in fresh}); p = f'{page.home}/manifest.json'; m = B.read(p); m['landmarks']['count'] = len(page.L['landmarks']); write(m, p)
        print(f'{rid}: {content(rid)} landmarks, {len(fresh)} of them new on the model')


if __name__ == '__main__':
    main()
