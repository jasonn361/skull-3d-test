"""Two landmarks that touch have different colours.

The tools that make landmarks hand out the colours of the palette in turn ("c" in landmark_regions*.json), the same one on
every part that a card shows on. So now and then two that lie side by side came out alike and look like one place. This step
gives one of the two another colour, the one that differs most from all that it touches (and, if it can be, from what else
the part has); the others keep theirs. A landmark that shows nowhere until it is picked ("under", order.py) counts for
nothing here, and the teeth are let be: they have more places on one ground than there are colours.

Run after order.py, on all pages or on those named; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/colours.py [--check] ["upper_limb "]     (--check: writes nothing)"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import levels, order  # noqa: E402
from levels import B, P, np  # noqa: E402
from solid import Solid  # noqa: E402

TOUCH = 0.0015      # m: two landmarks this close to each other touch
APART = 0.15        # two on the same part that do not touch count as this much less alike than they are


def seen(colour):
    """A colour as the eye takes it (OKLab, Ottosson 2020): two that look alike lie close together."""
    c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    lms = np.cbrt(np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]]) @ c)
    return np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]]) @ lms


def job(arg):
    """The cards that a part shows, two by two, and whether they touch."""
    model, part, marks = arg; s = Solid.of(model, part); on = {}
    for k, mark in marks.items():
        x = order.ground(s, mark); on[k.split('@')[0]] = on.get(k.split('@')[0], False) | x
    wide = {k: s.near(s.p[x], TOUCH) if x.any() else x for k, x in on.items()}
    return [(a, b, bool((wide[a] & on[b]).any())) for a in on for b in on if a < b]


def other(alike, beside, colour, look):
    """Of two cards of one colour that touch the one that changes, and its new colour: (how much it then differs from the
    others, how few of them it touches, card, colour), the best one. None: every colour is taken by what they touch.
    beside: {card: {another one on its parts: they touch}}."""
    return max(((round(min(np.linalg.norm(look[q] - look[colour[b]]) + (0 if touch else APART) for b, touch in beside[k].items()), 4), -sum(beside[k].values()), k, q)
                for k in alike for q in range(len(look)) if q not in {colour[b] for b, touch in beside[k].items() if touch}), default=None)


def main(check=False, only=('',)):
    pages, jobs, n = {}, [], 0
    for rid, landmarks, _ in levels.pages():
        if not any(f'{rid} '.startswith(o) for o in only):
            continue
        page = pages[rid] = P.Page(rid); parts = {}
        for l in landmarks:
            mark = page.marks.get(l['id'], {}); full = mark.get('full', {}); model = rid if l['part'] in B.meshes(rid, 'full') else B.bone_home(l['part'])
            if model and not l['part'].startswith('tooth') and not {'under', 'typical_area'} & set(mark) and 'tube' not in full and {'t', 'l', 'd'} & set(full):
                parts.setdefault((model, l['part']), {})[l['id']] = mark
        jobs += [(rid, model, part, marks) for (model, part), marks in parts.items() if len(marks) > 1]
    beside = {rid: {} for rid in pages}
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count()), mp_context=get_context('fork')) as pool:
        for (rid, *_), pairs in zip(jobs, pool.map(job, [j[1:] for j in jobs], chunksize=1)):
            for a, b, touch in pairs:
                for x, y in ((a, b), (b, a)):
                    near = beside[rid].setdefault(x, {}); near[y] = near.get(y, False) or touch
    for rid, page in pages.items():
        near = beside[rid]; colour = {k.split('@')[0]: m['c'] for k, m in page.marks.items()}; was = dict(colour); look = [seen(c) for c in next(iter(page.R.values()))['palette']]
        while alike := sorted((a, b) for a in near for b in near[a] if a < b and near[a][b] and colour[a] == colour[b]):
            better = [x for pair in alike if (x := other(pair, near, colour, look))]
            if not better:
                print(f'{rid}: no colour left for {alike}'); break
            far, _, k, q = max(better)
            print(f'{rid} {k}: touches {", ".join(b for b in sorted(near[k]) if near[k][b] and colour[b] == colour[k])}, both had colour {colour[k]}, it gets {q} ({far:.2f} from the others)'); colour[k] = q
        new = {k: (page.by[k], {**m, 'c': colour[k.split('@')[0]]}) for k, m in page.marks.items() if colour[k.split('@')[0]] != was[k.split('@')[0]]}; n += sum(colour[k] != was[k] for k in colour)
        if new and not check:
            page.write(new)
    print(f'{n} cards ' + ('would get another colour' if check else 'got another colour'))
    return n


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; n = main(check, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if check and n else 0)
