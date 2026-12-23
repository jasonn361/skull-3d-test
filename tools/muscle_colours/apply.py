"""The reds of the muscles in "Colour by bone" (person, 2026-12-22: "Unless its different colors to easily differentiate them",
then, on the preview, "The new one is good"): muscles that touch never have the same red; left and right of a muscle have the same.
The reds stand in colours.json (muscle -> red); this writes them into the "color" of every models/*_muscles/manifest.json.

RUN IT AFTER every build that adds, redraws or takes away muscles. The muscles keep the reds they have, but for as few and as small
ones as it takes to give a new one its red, or to part two that have come to touch.

usage: python3 tools/muscle_colours/apply.py            (python with numpy and scipy, about 25 s, a minute when reds must change)
       python3 tools/muscle_colours/apply.py --check    writes nothing; exit 1 when a red is missing, wrong or shared by two that touch
"""
import collections, glob, json, math, os, random, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..', '..'))
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from contacts import main as find_contacts
from concurrent.futures import ProcessPoolExecutor
from share_out import REDS, DARK, base, far

BOOK = os.path.join(HERE, 'colours.json')


def touching():
    f = os.path.join(tempfile.mkdtemp(), 'contacts.json'); find_contacts(f); c = json.load(open(f)); pale = {base(x) for x in c['pale']}
    near = collections.defaultdict(dict)
    for a, b, mm2 in c['contacts']:
        a, b = base(a), base(b)
        if a != b and a not in pale and b not in pale: near[a][b] = near[b][a] = max(mm2, near[a].get(b, 0))
    size = {}
    for k, mm2 in c['area'].items(): size[base(k)] = max(size.get(base(k), 0), mm2)
    return near, size


def stays(size, old):
    """what it costs to give a muscle another red than it has"""
    return {m: 3 + size[m] / 1000 if m in old else 0 for m in sorted(size)}


def exact(near, size, old):
    """a red for every muscle, none shared by two that touch, with the least change: an integer programme, which finds a way whenever
    there is one (settle, by chance, did not with the hand's and the throat's small muscles in: up to seven of them touch each other).
    It does not look at how far the reds stand apart. None when there is no way"""
    names = sorted(size); n = len(REDS); at = {m: i * n for i, m in enumerate(names)}; stay = stays(size, old); groups = set()
    for a in near:
        for b in near[a]:   # (all that touch each other at once, one group: far quicker than pair by pair)
            g = [a, b]
            for c in sorted(set(near[a]) & set(near[b])):
                if all(c in near[x] for x in g): g.append(c)
            groups.add(tuple(sorted(g)))
    rows = [[at[m] + k for k in range(n)] for m in names] + [[at[m] + k for m in g] for g in sorted(groups) for k in range(n)]
    A = coo_matrix((np.ones(sum(map(len, rows))), (np.repeat(np.arange(len(rows)), [len(r) for r in rows]), np.concatenate(rows))), shape=(len(rows), n * len(names))).tocsr()
    cost = np.array([stay[m] * (c != old.get(m, c)) for m in names for c in REDS])
    r = milp(cost, constraints=LinearConstraint(A, [1] * len(names) + [0] * (len(rows) - len(names)), 1), integrality=np.ones(len(cost)), bounds=Bounds(0, 1), options={'time_limit': 120})
    return None if r.x is None else {m: REDS[int(np.argmax(r.x[at[m]:at[m] + n]))] for m in names}


def settle(near, size, old, seed, start=None, rounds=1500000):
    """a red for every muscle: none shared by two that touch, as little changed as can be (a broad muscle weighs more), and what is
    changed stands out from its neighbours; start: reds that already keep all apart, to be made better in small steps only;
    returns (pairs that still share one, cost, the reds)"""
    rnd = random.Random(seed); names = sorted(size); book = dict(start) if start else {m: old.get(m) or rnd.choice(REDS) for m in names}
    differ = {(a, b): 0 if a == b else max(0, (11 / far(a, b)) ** 2 - 1) for a in REDS for b in REDS}
    stay = stays(size, old); busy = [m for m in names if near[m]]

    def own(m, c, ban):
        x = stay[m] * (c != old.get(m, c)) + 0.5 * DARK.get(c, 0) * (m not in old)
        for n, mm2 in near[m].items(): u = book[n]; x += ban if u == c else differ[c, u] * 0.02 * math.sqrt(mm2)
        return x
    for s in range(rounds):
        k = 0.7 + 0.3 * s / rounds if start else s / rounds; m, c = rnd.choice(busy), rnd.choice(REDS); o = book[m]
        # (most tries go back towards the red it had)
        if o != old.get(m, o) and rnd.random() < 0.3: c = old[m]
        if c == o: continue
        ban = 200 + 1500 * k; d = own(m, c, ban) - own(m, o, ban)
        if d <= 0 or rnd.random() < math.exp(-d / (150 * 0.002 ** k)): book[m] = c
    same = [(a, b) for a in near for b in near[a] if a < b and book[a] == book[b]]
    return len(same), sum(stay[m] for m in old if m in book and book[m] != old[m]), book


def write(book):
    """the reds into the manifests, nothing else touched; returns the parts whose red was another"""
    changed = []
    for f in sorted(glob.glob('models/*_muscles/manifest.json')):
        s = open(f, encoding='utf-8').read(); ids = [p['id'] for p in json.loads(s)['parts']]; out = s
        for i in ids:
            r = re.compile(r'("id": "' + re.escape(i) + r'",[^{}]*?"color": ")(#[0-9A-Fa-f]{6})(")')
            hit = r.search(out); assert hit, (f, i)
            if base(i) in book and hit[2] != book[base(i)]: changed.append(i); out = out[:hit.start(2)] + book[base(i)] + out[hit.end(2):]
        yield f, s, out
    write.changed = changed


def main(check):
    old = json.load(open(BOOK)); near, size = touching(); old, lost = {m: c for m, c in old.items() if m in size}, sorted(set(old) - set(size))
    new = sorted(set(size) - set(old)); same = [(a, b) for a in near for b in near[a] if a < b and a in old and old[a] == old.get(b)]
    if check:
        wrong = [f'no red yet: {m}' for m in new] + [f'touch and share {old[a]}: {a}, {b}' for a, b in same]
        list(write(old)); wrong += [f'the manifest has another red: {i}' for i in write.changed]
        print('\n'.join(wrong) or f'{len(old)} muscles, {sum(len(v) for v in near.values()) // 2} pairs touch, none shares a red'); sys.exit(bool(wrong))
    book = old
    if new or same:
        with ProcessPoolExecutor() as ex: left, _, book = min(ex.map(settle, *zip(*[(near, size, old, i) for i in range(24)])), key=lambda r: r[:2])
        if left:
            start = exact(near, size, old)
            if start:
                with ProcessPoolExecutor() as ex: left, _, book = min(ex.map(settle, *zip(*[(near, size, old, i, start, 400000) for i in range(8)])), key=lambda r: r[:2])
        if left: sys.exit(f'no way found to keep all muscles that touch apart with {len(REDS)} reds: share them out again (README.md)')
    for f, s, out in list(write(book)):
        if out != s: open(f, 'w', encoding='utf-8').write(out)
    json.dump(dict(sorted(book.items())), open(BOOK, 'w'), indent=1); open(BOOK, 'a').write('\n')
    print('gone:', lost, '| new:', {m: book[m] for m in new}, '| changed:', {m: (old[m], book[m]) for m in old if old[m] != book[m]}, '| parts written:', len(write.changed))


if __name__ == '__main__': main('--check' in sys.argv)
