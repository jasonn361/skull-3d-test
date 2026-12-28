"""Landmarks that the app's textbook (VTT) teaches and the app had none for (2026-12-28): the parts of the second and the tenth
rib, the crest of the neck of the ribs, the ridges across the breastbone, the gluteal and the quadrilateral surface of the hip
bone, the lateral part of the sacrum, the intercondylar line, the joint surface of the medial malleolus, the tuberosity of the
first metatarsal and the three arches of the foot; on the skull the upper angles of the parietal bone, the groove for the
superior sagittal sinus with the pits beside it, two openings of the cheekbone, the lateral part of the occipital bone and the
two faces of the petrous part. data.py says what each is called, what its card says and from which sources;
this writes the records on the models, the cards, facts, sources, questions, relation rows and search entries. It also moves
to Core what stood under All though the book's figures label it (CORE).

What each covers on the bone is a rule: tools/landmark_levels (cage.py, trunk.py, leg.py, skull.py), for the joint surfaces
tools/cartilage/joint_areas.py. A new landmark starts in the middle of its bone with an empty area; the painting steps give it
its own, its pin and its place among the others. One that is painted already keeps what it has: a second run changes nothing.

    /tmp/bvenv/bin/python tools/vtt_landmarks/build.py [--check]
then the steps of tools/landmark_levels/README.md and of tools/relations/README.md, tools/latin_names (match.py, build.py),
tools/right_answers/check.mjs; for a new or changed text the steps of tools/wording/README.md (names/vtt_names.py and
wording/fix.py put back two small things that this one writes its own way)."""
import copy, os, sys
from functools import lru_cache
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'landmark_levels')]
import data as D  # noqa: E402
import leg  # noqa: E402
from solid import B, P, Solid, rewrite  # noqa: E402

LABEL, HIGHLIGHTED = 'made by tools/vtt_landmarks/build.py', ({'vi': 'Vùng được tô sáng là mốc giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'}, {'vi': 'Phần được tô sáng là gì?', 'en': 'What is the highlighted part?'})
PAGES = list(dict.fromkeys(rid for homes in D.PAGES.values() for rid in homes))


def cap(x):
    return x[:1].upper() + x[1:]


def put(rows, new, after=None):
    """The rows with these in the place of those of the same id; those that are new stand after a given one, or at the end."""
    at = {r['id']: i for i, r in enumerate(rows)}; fresh = [r for r in new if r['id'] not in at]
    for r in new:
        if r['id'] in at:
            rows[at[r['id']]] = r
    i = at.get(after, len(rows) - 1) + 1; rows[i:i] = fresh


@lru_cache(None)
def records(k, rid):
    """A landmark's records on a page: (id, part, whether it says its card)."""
    bone, name = k.split('.'); sides = D.PAGES[bone][rid][1]
    if 'whole' in D.LANDMARKS[k]:
        return [(f'{k}@{b}_{s}', f'{b}_{s}', True) for b in (leg.ARCHES.get(k) or (*leg.TARSUS, *leg.BASES)) for s in sides]
    if 'bones' in D.LANDMARKS[k]:
        return [(f'{k}@{b}', b, True) for b in D.LANDMARKS[k]['bones']]
    if bone.startswith('rib_'):
        return [(f'{bone}_{s}.{name}', f'{bone}_{s}', True) for s in sides]
    return [(k if s != 'l' else f'{k}@{bone}_l', f'{bone}_{s}' if s else bone, s == 'l') for s in sides or ('',)]


def models(rid):
    """The records of a page's new landmarks."""
    page = P.Page(rid); new = {r: (k, part, says) for k in D.LANDMARKS if rid in D.PAGES[k.split('.')[0]] for r, part, says in records(k, rid)}
    for r, (k, part, says) in new.items():
        if r in page.by:
            if 'pin' in D.LANDMARKS[k]:
                at, way = D.LANDMARKS[k]['pin']; side = -1 if part.endswith('_l') else 1; page.by[r].update(p=B.r5(np.array(at) / 1000 * (side, 1, 1)), n=[side * way[0], *way[1:]])
            continue
        what, bone = D.LANDMARKS[k], k.split('.')[0]; V = Solid.of(rid, part); i = np.linalg.norm(V.p - V.p.mean(0), axis=1).argmin(); p, n = B.r5(V.p[i]), [round(float(x), 3) for x in V.n[i]]; line = what['kind'] == 'line'
        l = {'id': r, 'part': part, 'kind': 'area' if 'whole' in what else what['kind'], 'pos': 'G', 'source_label': LABEL, **({'card': k} if says else {}), 'p': p, 'n': n, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}}
        page.by[r] = l; page.marks[r] = {'full': {}, 'z': 1 + max((m['z'] for x, m in page.marks.items() if page.by[x]['part'] == part), default=0), 'k': 3 if line else 0 if 'whole' in what else -1 if 'wash' in what else 1, 'a': [[*p, *n]], 'mm2': 0, 'c': len(page.marks) % len(next(iter(page.R.values()))['palette']), 'medium': {}, 'low': {}}
        there = [j for j, x in enumerate(page.L['landmarks']) if x['part'] == part]; beside = next((j for j in there if page.L['landmarks'][j]['id'] == r.replace(k.split('.')[1], what.get('after', '')) ), there[-1] if there else len(page.L['landmarks']) - 1)
        page.L['landmarks'].insert(beside + 1, l)
        for x in page.R.values():                       # (the skull has a file for each level)
            x['marks'][r] = dict.fromkeys(y for y in page.marks[r] if y not in B.LEVELS or x.get('level', y) == y)
    return page, new


def content(rid, files):
    """The cards, facts, sources, questions and search entries of a page's new landmarks."""
    F, C, Q = (files[f'content/{rid}/{x}.json'] for x in ('facts', 'cards', 'questions')); I, A, S = (files[f'content/{x}.json'] for x in ('index', 'alt_names', 'sources'))
    known = {s['id'] for s in S['sources']} | {s['id'] for s in D.SOURCES}; cards, facts = {c['id']: c for c in C['cards']}, {f['id']: f for f in F['facts']}; mine = [k for k in D.LANDMARKS if rid in D.PAGES[k.split('.')[0]]]
    put(S['sources'], [s for s in D.SOURCES if s['id'] not in {x['id'] for x in S['sources']}])

    def fact(about, f, depth):
        name, kind, vi, en, refs, *more = f; assert len(refs) > 1 and known.issuperset(refs), (about, name)
        return {'id': f'f.{about}.{name}', 'about': about, 'kind': kind, **(more[0] if more else {}), 'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []}

    for k in mine:
        what = D.LANDMARKS[k]; bone, name = k.split('.'); vi, en, la, other = what['names']; depth, first = what['depth'], what.get('first', 1); part = what.get('whole', bone); old = cards.get(k, {})
        own = [fact(k, f, depth if i < first or depth == 'all' else 'extra') for i, f in enumerate(what['facts'])]; text = [{**f['text'], 'facts_in_text': [f['id']]} for f in own]; beside = f'{bone}.{what["after"]}' if 'after' in what else None
        lines = [({'vi': a, 'en': b, 'facts_in_text': some}, top) for a, b, some, top in what['more']]
        card = {'id': k, 'type': 'landmark', 'part': part, 'kind': what['kind'], 'depth': depth, 'regions': D.PAGES[bone][rid][0], **({'whole': True, 'frame': 'own', 'view': what['view']} if 'whole' in what else {}),
                'names': {'vi': vi, 'vi_alt': other, 'en': en, **({'la': la} if la else {}), 'vi_draft': False},
                'text': {'core': text[:first] + [t for t, top in lines if top], 'extra': text[first:] + [t for t, top in lines if not top]}, 'facts': [f['id'] for f in own] + [i for t, _ in lines for i in t['facts_in_text']], 'contains': old.get('contains', []), **({'drawn': True} if 'drawn' in what else {})}
        put(F['facts'], own, next((f['id'] for f in reversed(F['facts']) if f['about'] == (beside or part)), None)); put(C['cards'], [card], beside or next(c['id'] for c in reversed(C['cards']) if c.get('part') == part)); cards[k] = card; facts.update({f['id']: f for f in own})
        if rid == next(iter(D.PAGES[bone])):
            I['entities'][k] = {'pack': rid, 'layer': 'bone', 'vi': vi, 'en': en, 'in3d': True, 'part': part, 'region': True}
        if any(x not in vi for x in other):
            A['names'][k] = {'vi': other}
        if 'landmarks' in cards.get(part, {}) and 'whole' not in what and k not in cards[part]['landmarks']:
            cards[part]['landmarks'].insert(cards[part]['landmarks'].index(beside) + 1 if beside in cards[part]['landmarks'] else len(cards[part]['landmarks']), k)
    assert all(facts.keys() >= set(cards[k]['facts']) for k in mine), [(k, set(cards[k]['facts']) - facts.keys()) for k in mine]
    for about, f in D.MORE:
        if about in cards and rid == I['entities'][about]['pack']:
            f = fact(about, f, 'extra'); put(F['facts'], [f], next(x['id'] for x in reversed(F['facts']) if x['about'] == about)); facts[f['id']] = f; put_line(cards[about], f)
    ask = Asked(cards, facts)
    for k in mine:
        was = {q['id']: q for q in Q['questions'] if q['item'] == k}; part = cards[k]['part']; beside = next((f'{k.split(".")[0]}.{D.LANDMARKS[k]["after"]}' for _ in '1' if 'after' in D.LANDMARKS[k]), part)
        put(Q['questions'], [{**q, **{x: was[q['id']][x] for x in ('options', 'why') if q['id'] in was and x in was[q['id']] and q['template'] == 'identity'}} for q in ask(k)], next((q['id'] for q in reversed(Q['questions']) if q['item'] in (beside, part)), None))
    for q in Q['questions']:
        for f, was, now in D.TYPED if (q['kind'], q['template']) == ('fill', 'attachment') else ():
            if f in q['facts'] and was in q['accept'] and now not in q['accept']:
                n = ask.named(now); q['accept'].insert(q['accept'].index(was) + 1, now); q['accept_names'][now] = n; q['accept_text'] += ask.typed(now)
    return mine


def put_line(card, f):
    """A sentence with a fact of its own on a card that is there already."""
    if f['id'] not in card['facts']:
        card['facts'].append(f['id']); card['text']['extra'].append({**f['text'], 'facts_in_text': [f['id']]})
    for line in (x for part in card['text'].values() for x in part if x.get('facts_in_text') == [f['id']]):
        line.update(f['text'])


class Asked:
    """The practice questions on a landmark, as its neighbours on the page have them. (Of its wrong choices choices.py takes out
    the ones that lie where it lies.)"""

    def __init__(self, cards, facts):
        self.cards, self.facts = cards, facts

    def named(self, k):
        """A place as the questions name it: with its bone, where its own name does not say it."""
        c = self.cards[k]; n = c['names']; b = self.cards.get(c.get('part'), c)['names'] if 'whole' not in c else n; return {x: n[x] if b[x] in n[x] or k.startswith(('rib_', 'sternum_')) else f'{n[x]} ({b[x]})' for x in ('vi', 'en')}

    def typed(self, k):
        c = self.cards[k]; n, bone = c['names'], self.cards.get(c['part'], c)['names']; full = [x for x in (f'{n["vi"]} {bone["vi"]}', f'{n["en"]} of the {bone["en"]}', f'{n["en"]} of {bone["en"]}') if 'whole' not in c and bone['vi'] not in n['vi'] and bone['en'] not in n['en']]
        return [x for x in dict.fromkeys([*full, *D.BLANK.get(k, ('', '', []))[2], *D.ALSO_TYPED.get(k, ()), *n['vi_alt']]) if x not in (n['vi'], n['en'])]

    def others(self, k):
        """Three other landmarks to choose from: of the same bone, or whole ones for a whole; the like of it first."""
        if 'others' in D.LANDMARKS[k]:
            return D.LANDMARKS[k]['others']
        c = self.cards[k]; whole = 'whole' in c; tells = lambda o: self.facts.get(f'f.{o}.identity', {}).get('status') == 'cross_checked'; like = lambda o: (self.cards[o]['kind'] != c['kind'], self.cards[o]['depth'] != c['depth'], o)
        pool = [o for o, x in self.cards.items() if x['type'] == 'landmark' and o != k and tells(o) and not o.endswith('nutrient_foramen') and (o.startswith('foot.') if whole else x['part'] == c['part'] and 'whole' not in x)]
        near = [o for o, x in self.cards.items() if x['type'] == 'landmark' and o != k and o not in pool and tells(o) and 'whole' not in x and x['part'] != c['part'] and set(x['regions']) & set(c['regions'])]; return (sorted(pool, key=like) + sorted(near, key=like))[:3]

    def __call__(self, k):
        c = self.cards[k]; own, base, n = f'f.{k}.identity', {'item': k, 'depth': c['depth']}, self.named(k); options = [k, *self.others(k)]; prompt = HIGHLIGHTED['whole' in c]
        yield {**base, 'id': f'reveal.identity:{k}', 'kind': 'reveal', 'template': 'identity', 'facts': [own]}
        yield {**base, 'id': f'point_it.identity:{k}', 'kind': 'point_it', 'template': 'identity', 'facts': [], 'prompt': {'vi': f'Chạm vào: {n["vi"]}', 'en': f'Tap: {n["en"]}'}}
        yield {**base, 'id': f'mcq.identity:{k}', 'kind': 'mcq', 'template': 'identity', 'facts': [own], 'prompt': prompt, 'options': options, 'why': {o: f'f.{o}.identity' for o in options}}
        yield {**base, 'id': f'name_it.identity:{k}', 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': options, 'accept_text': self.typed(k)}
        if k in D.BLANK:
            text, bone = self.facts[own]['text'], D.WHOLE[k.split('.')[0]] if 'whole' in c else self.cards[c['part']]['names']; vi, en = cap(D.BLANK[k][0]), 'The ' + D.BLANK[k][1]; assert text['vi'].startswith(vi) and text['en'].startswith(en), k
            blank = {'vi': '____' + text['vi'][len(vi):], 'en': 'the ____' + text['en'][len(en):]}
            yield {**base, 'id': f'fill.identity:{k}', 'kind': 'fill', 'template': 'identity', 'fact': own, 'facts': [own], 'text': {x: f'{cap(bone[x])}: {blank[x]}' for x in blank}, 'accept_text': self.typed(k)}
        for f in (self.facts[i] for i in c['facts'] if self.facts[i]['about'] == k and self.facts[i]['kind'] in ('shape', 'relation', 'development')):
            yield {**base, 'depth': f['depth'], 'id': f'reveal.shape:{k}:{f["id"]}', 'kind': 'reveal', 'template': 'shape', 'fact': f['id'], 'facts': [f['id']], 'prompt': {'vi': f'{cap(n["vi"])}: có đặc điểm gì?', 'en': f'{cap(n["en"])}: what is notable?'}}
        if k in D.ASKED and all(f in self.facts for f in (D.ASKED[k][0], *D.ASKED[k][1])):
            fact, others = D.ASKED[k]; name = lambda f: self.facts[f]['object']; place = lambda f: self.named(k if f == fact else self.facts[f]['about']); some = (fact, *others)
            yield {**base, 'depth': self.facts[fact]['depth'], 'id': f'mcq.attachment:{k}:{fact}', 'kind': 'mcq', 'template': 'attachment', 'fact': fact, 'facts': [fact], 'prompt': {'vi': f'Cơ nào sau đây bám vào {n["vi"]}?', 'en': f'Which of these muscles attaches to the {n["en"]}?'},
                   'options': [name(f)['en'] for f in some], 'answer': name(fact)['en'], 'why': {name(f)['en']: f for f in some}, 'why_text': {name(f)['en']: {'vi': f'{cap(name(f)["vi"])} bám vào {place(f)["vi"]}.', 'en': f'{cap(name(f)["en"])} attaches to the {place(f)["en"]}.'} for f in some}}


def relations(files):
    """The rows that change their end, and the new ones."""
    for pack, row, end, now, more in D.MOVED:
        rows = files[f'content/{pack}/relations.json']['relations']; r = next((r for r in rows if r['id'] == row), None)
        if r:
            r['id'] = row.replace(r[end], now); r[end] = now; r.update(more)
    for pack, row, kind, a, b, depth, fact, more, after in D.ROWS:
        put(files[f'content/{pack}/relations.json']['relations'], [{'id': row, 'type': kind, 'a': a, 'b': b, 'depth': depth, 'fact': fact, **more}], after)


def core(files):
    """Landmarks that are there already and move to the first ones: the card, its own facts and its questions."""
    for rid in (*PAGES, 'upper_limb'):
        F, C, Q = (files[f'content/{rid}/{x}.json'][x] for x in ('facts', 'cards', 'questions')); depth = {}
        for c in (c for c in C if c['id'] in D.CORE):
            c['depth'] = depth[c['id']] = 'core'; first = {f for t in c['text']['core'] for f in t['facts_in_text']}
            depth.update({f['id']: 'core' if f['id'] in first else 'extra' for f in F if f['about'] == c['id']})
        for f in (f for f in F if f['id'] in depth):
            f['depth'] = depth[f['id']]
        for q in (q for q in Q if q['item'] in depth):
            q['depth'] = depth.get(q.get('fact'), 'core')


def latin(files):
    """The Latin names, as tools/latin_names writes them: into its own table, and into the file that the pages read."""
    names, manual = files['content/latin_names.json']['names'], files['tools/latin_names/manual.json']
    for k in D.LANDMARKS:
        la = D.PARTS_OF_ARCH.get(k) or D.LATIN.get(k, D.LATIN.get(k.split('.')[1]))
        if k not in D.PARTS_OF_ARCH:
            manual[k] = la
        if la:
            la = la.split(' [')[0]; names[k] = la[0].upper() + la[1:]
    for d in (names, manual):
        some = sorted(d.items()); d.clear(); d.update(some)


def main(check=False):
    packs = PAGES + ['upper_limb', 'thorax_ligaments', 'thorax_nerves']; names = ['tools/latin_names/manual.json'] + [f'content/{x}.json' for x in ('index', 'alt_names', 'sources', 'latin_names')] + [f'content/{r}/{x}.json' for r in packs for x in ('facts', 'cards', 'questions', 'relations')]
    files = {p: B.read(p) for p in names}; was = copy.deepcopy(files); changed = 0
    for rid in PAGES:
        page, new = models(rid); there = P.Page(rid).by; mine = content(rid, files); fresh = [r for r in new if r not in there or there[r]['p'] != page.by[r]['p']]
        if fresh and not check:
            page.write({r: (page.by[r], page.marks[r]) for r in fresh})
            if rid != 'skull':                              # (its manifest does not count them)
                p = f'{page.home}/manifest.json'; m = B.read(p); m['landmarks']['count'] = len(page.L['landmarks']); rewrite(m, p)
        changed += len(fresh); print(f'{rid}: {len(mine)} landmarks, {len(new)} places on the model, {sum(r not in there for r in new)} of them new, {sum(r in there for r in fresh)} with another pin')
    core(files); relations(files); latin(files)
    for p in names:
        if files[p] != was[p]:
            changed += 1; print(p, 'would be written' if check else 'written')
            if not check:
                rewrite(files[p], p)
    print('VTT LANDMARKS: ' + ('nothing to write' if not changed else 'not written yet' if check else 'written')); return changed


if __name__ == '__main__':
    sys.exit(1 if main('--check' in sys.argv) and '--check' in sys.argv else 0)
