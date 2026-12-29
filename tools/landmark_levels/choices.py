"""Practice questions on a painted landmark ("Which landmark is in the highlighted area?", "Name it"): no wrong choice may lie
where the right one lies.

The choices were picked when the questions were made (tools/practice_gaps, tools/skull_questions, tools/pelvis), by the areas
the landmarks had then. This step looks at them again once the areas are painted anew. A wrong choice that shares SHARE of the
smaller one's ground with the right one, or whose place lies closer to it than NEAR, makes way for another landmark of the
bone: the same rules as when they were made, those shown in the same depth first. So does one that by its card holds the right
one or lies in it ("contains"), one whose card is gone (one_card.py), and one that is listed twice. Where a bone has none left that lies elsewhere, the
choice comes from another bone of the page, from one close by if there is any. A joint's choices are other joints. The name of the question decides which one is
taken, so a second run changes nothing, and what is right already is let be.

A landmark that is no main part of its bone (js/main_parts.js) is never asked for in writing (person, 2026-12-28), so its "Name it"
needs choices too: one that has none, here or in its multiple choice question, gets them the same way. Without a "Name it", its
sentence with a blank gets them. (Of the teeth the choices are other places of the same tooth, set by hand.)

Run after order.py, then tools/right_answers/check.mjs:
    /tmp/bvenv/bin/python tools/landmark_levels/choices.py [--check] ["skull mcq.identity:maxilla"]"""
import hashlib, json, os, random, re, subprocess, sys, unicodedata
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from order import PAGES, ground  # noqa: E402
from solid import B, P, Solid  # noqa: E402

SHARE, NEAR = 0.1, 0.006        # (the second in m)
LINE = 0.002                    # m: a landmark drawn as a line takes this much to either side of it
FEWEST = 2                      # wrong choices a question has at least
USUAL = 4                       # choices of a question that had none


def fold(x):
    x = unicodedata.normalize('NFD', x or ''); return re.sub(r'\s+', ' ', re.sub('[\u0300-\u036f]', '', x).replace('đ', 'd').lower()).strip()


def main_parts():
    """The landmarks that may be asked for in writing."""
    code = "import('./js/main_parts.js').then((m) => console.log(JSON.stringify([...m.MAIN_PARTS])))"
    return set(json.loads(subprocess.run(['node', '-e', code], cwd=os.path.join(HERE, '..', '..'), capture_output=True, text=True, check=True).stdout))


def without_choices(questions, names, written):
    """The questions that would have to be answered in writing: one of each landmark that has no choices anywhere."""
    asked = [q for q in questions if q['template'] == 'identity' and q['item'] in names and q['item'] not in written]
    have = {q['item'] for q in asked if q['kind'] in ('mcq', 'name_it') and q.get('options')}
    bare = {}
    for kind in ('name_it', 'fill'):
        for q in asked:
            if q['kind'] == kind and q['item'] not in have and not q.get('options'):
                bare.setdefault(q['item'], q)
    return {q['id'] for q in bare.values()}


class Places:
    """Where the landmarks of a page lie, by the name of their card: on every bone it has a part of, of a pair on the right one."""

    def __init__(self, rid):
        self.rid, self.page, self.of, self.made = rid, P.Page(rid), defaultdict(dict), {}
        for k, l in self.page.by.items():
            if k in self.page.marks and not l['part'].endswith('_l'):
                self.of[l.get('card', k)][l['part']] = k

    def ground(self, k):
        if k not in self.made:
            l = self.page.by[k]; part = l['part']; s = Solid.of(self.rid if part in B.meshes(self.rid, 'full') else B.bone_home(part), part)
            self.made[k] = s, s.near(np.vstack([np.array(w) for w in l['curve']['full']]), LINE) if 'curve' in l else ground(s, self.page.marks[k]), np.array(l['p'])
        return self.made[k]

    def steps(self, a, b):
        """How far two landmarks lie from each other, in steps of 2 cm."""
        return int(min(np.linalg.norm(np.array(self.page.by[x]['p']) - self.page.by[y]['p']) for x in self.of[a].values() for y in self.of[b].values()) / 0.02)

    def apart(self, a, b):
        """Whether two landmarks lie in different places."""
        for part in self.of[a].keys() & self.of[b].keys():
            (s, on, p), (_, too, q) = self.ground(self.of[a][part]), self.ground(self.of[b][part])
            if np.linalg.norm(p - q) < NEAR or s.a[on & too].sum() >= SHARE * min(s.a[on].sum(), s.a[too].sum()):
                return False
        return a != b


def main(check=False, only=''):
    total = 0; sent = B.read('content/renames.json')['renames']; written = main_parts()
    for rid in PAGES:
        home = f'content/{rid}'; cards = {c['id']: c for c in B.read(f'{home}/cards.json')['cards']}; book = B.read(f'{home}/questions.json'); at = Places(rid); ident, by_part, n = {}, defaultdict(list), 0
        for f in B.read(f'{home}/facts.json')['facts']:
            if f['kind'] == 'identity' and f.get('status') == 'cross_checked' and len(f.get('sources') or []) >= 2:
                ident.setdefault(f['about'], f['id'])
        names = {i: {fold(c['names']['vi']), fold(c['names']['en'])} for i, c in cards.items() if c['type'] == 'landmark'}; deep = lambda i: cards[i].get('depth') == 'core'; whole = lambda i: bool(cards[i].get('whole'))  # noqa: E731, E702
        inside = lambda a, b: b in cards[a].get('contains', ()) or a in cards[b].get('contains', ()); elsewhere = lambda i, o: at.apart(i, o) and not inside(i, o)  # noqa: E731
        varies = {l.get('card', l['id']) for l in at.page.L['landmarks'] if l.get('typical_area')}; joint = lambda i: i.startswith('joint.')  # noqa: E731
        for i in names:
            if at.of.get(i) and i not in varies and not cards[i]['part'].startswith('tooth'):
                by_part[cards[i]['part']].append(i)
        bare = without_choices(book['questions'], names, written)
        for q in book['questions']:
            i, has = q['item'], q.get('options') or []; want = USUAL if q['id'] in bare else len(has)
            if q['template'] != 'identity' or q['kind'] not in ('mcq', 'name_it') and not (q['kind'] == 'fill' and (has or q['id'] in bare)) or i not in names or not at.of.get(i) or cards[i]['part'].startswith('tooth') or only not in f'{rid} {q["id"]}' or not all(o in names or o in sent for o in has):
                continue
            keep = [o for o in dict.fromkeys(has or [i]) if o == i or o in names and elsewhere(i, o)]
            if len(keep) == max(want, 1):
                continue
            used = set().union(*(names[o] for o in keep)); r = random.Random(int(hashlib.md5(('choices:' + i).encode()).hexdigest()[:8], 16)); own = cards[i]['part']
            here, there = ([o for p, k in by_part.items() if (p == own) == same for o in k if joint(o) == joint(i)] for same in (True, False))
            # a place on the next bone by the same name as one that lies on this one here (the tuberosity at a toe's tip) is no wrong answer either
            last = lambda o: o.rsplit('.', 1)[-1]; near = {last(o) for o in by_part[own] if o != i and not elsewhere(i, o)}; there = [o for o in there if last(o) not in near]  # noqa: E731
            for pool, least, far in ((here, want, False), (there, FEWEST + 1, True)):
                pool = [o for o in pool if o not in has]; r.shuffle(pool); pool.sort(key=lambda o: (whole(o) != whole(i), deep(o) != deep(i), at.steps(i, o) if far else 0))
                for o in pool:
                    if len(keep) >= least:
                        break
                    if not names[o] & used and elsewhere(i, o):
                        keep.append(o); used |= names[o]
            if len(keep) <= FEWEST:
                print(f'{rid} {q["id"]}: too few other landmarks'); continue
            gone = [o for o in has if o not in keep]; came = [o for o in keep if o not in has]; q['options'] = keep; n += 1; print(f'{rid} {q["id"]}: {", ".join(gone)} > {", ".join(came) or "none"}')
            if 'why' in q or q['kind'] == 'mcq':
                q['why'] = {o: ident[o] for o in keep if o in ident}
                if not q['why']:
                    del q['why']
        total += n
        if n and not check:
            B.write(book, f'{home}/questions.json')
    print(f'{total} questions ' + ('would get' if check else 'have') + ' other choices')


if __name__ == '__main__':
    flags = sys.argv[1:]; main('--check' in flags, next((a for a in flags if not a.startswith('--')), ''))
