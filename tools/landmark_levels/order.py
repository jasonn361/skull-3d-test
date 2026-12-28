"""Which landmark lies on top where some of them share ground: put so that of each as much as possible can be seen.

The app paints the landmarks of a bone one over the other, from the lowest z to the highest (js/regions.js); a tap picks the
one on top, and the name of a landmark points at one of its spots (a, the best first). One that is only shown with "all
landmarks" is striped, so that half of what lies under it shows. This step gives every landmark of the bones on the pages
below its z anew: first the smaller ones over the larger ones, then each is moved up or down as long as that shows more of
those of which little can be seen (worth()). What is not named after the bone counts less than the bone's own parts: a joint
a little less, which leaves the bone's own facet on top where both are the same ground, a space, an opening or a curve that
several parts bound half as much. The left side has the order of the right one.

A spot that then lies under another landmark moves to the middle of what still shows of its own (js/regions.js: "a point well
inside what shows of it"). A landmark that shows nowhere, on neither side, keeps its spots, and its area is marked as "under":
it comes to the top when it is picked, and until then the names of those that show go first. The teeth are let be.

The app writes a name at the spot that looks at the viewer most, and only while nothing lies in front of that one (_placeLabels
there). So a spot deep between two walls, or one side of a plate alone, leaves a landmark that is in full view without its
name. From many sides all round it is looked how much of a landmark shows and whether its name would; where other spots bring
the name to so much more of them, they are taken in place of those it had (labels.py readable()).

Run after shapes.py and levels.py, before tools/relations/painted.py; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/order.py [--check] ["skull sphenoid"]"""
import os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, Solid  # noqa: E402
from labels import BONES as PAGES, readable  # noqa: E402

JOINT, SPACE = 0.98, 0.5     # what a joint counts, and what anything else that is not named after the bone, beside the bone's own landmarks
GAIN = 1e-3         # a move that brings less than this is not made
SAME = 0.95         # two landmarks that share this much of each are the same ground
LITTLE = 0.03       # what shows of a landmark is no place for its name when it is less than this share of it
LEAST = 2e-6        # m2: or less than this
NONE = 0.1          # one of which less than this share shows is named at the end, with what lies over it


def ground(s, mark):
    """Which points of the detailed model a landmark covers: the triangles it has, or what is drawn round its places."""
    o = mark['full']
    if 't' in o:
        return s.painted(o)
    on = np.zeros(len(s.p), bool)
    for flat in o.get('l') or [x[:6] for x in o['d']]:
        x = np.array(flat, float).reshape(-1, 6); d, k = cKDTree(x[:, :3]).query(s.p, distance_upper_bound=o['w'] / 1000 + 0.0004); i = np.where(d < np.inf)[0]
        on[i[(s.n[i] * x[k[i], 3:]).sum(1) > -0.3]] = True
    return on


def side_less(part):
    return part.removesuffix('_r').removesuffix('_l')


def worth(order, kinds, area, size, striped, counts):
    """What an order (the lowest first) shows: the roots of the shares that can be seen of the landmarks, with all of them
    and with the core ones alone. kinds: which landmarks share each piece of ground; area: how large it is."""
    out = 0
    for some in (order, [k for k in order if not striped[k]]):
        left = area.copy()
        for k in reversed(some):
            take = left * kinds[:, k] * (0.5 if striped[k] else 1); left -= take; out += counts[k] * np.sqrt(take.sum() / size[k])
    return out


def ranked(on, a, striped, counts):
    """The landmarks of one bone (which points each covers; the ground of a point) from the lowest to the highest."""
    kinds, at = np.unique(on[:, on.any(0)].T, axis=0, return_inverse=True); area = np.bincount(at.ravel(), a[on.any(0)]); size = np.array([a[x].sum() for x in on]) + 1e-12
    order = sorted(range(len(on)), key=lambda k: (-round(size[k] * 1e6), striped[k], k)); best = worth(order, kinds, area, size, striped, counts); beside = (kinds[:, :, None] & kinds[:, None]).any(0); better = True
    while better:
        better = False
        for k in range(len(on)):
            rest = [j for j in order if j != k]; places = sorted({i for i, j in enumerate(rest) if beside[k, j]} | {i + 1 for i, j in enumerate(rest) if beside[k, j]})
            value, i = max(((worth(rest[:i] + [k] + rest[i:], kinds, area, size, striped, counts), -i) for i in places), default=(0, 0))
            if value > best + GAIN:
                order, best, better = rest[:-i] + [k] + rest[-i:], value, True
            for j in np.where(beside[k])[0]:            # (or the two change places)
                swap = [{k: j, j: k}.get(i, i) for i in order]; value = worth(swap, kinds, area, size, striped, counts)
                if value > best + GAIN:
                    order, best, better = swap, value, True
    for low in range(len(order)):                       # (the same ground: the one that counts more on top, also where a sliver of it shows from below)
        for high in range(low + 1, len(order)):
            j, k = order[low], order[high]
            if counts[j] > counts[k] and striped[j] == striped[k] and area[kinds[:, j] & kinds[:, k]].sum() > SAME * max(size[j], size[k]):
                order[low], order[high] = k, j
    return order


def named(sides):
    """Whether so much of a landmark shows that there is a place for its name: the same on both sides, one of which may fall just
    short of it. sides: how much shows, and how large the landmark is."""
    return min(x for x, _ in sides) >= LEAST and any(x >= LITTLE * size for x, size in sides)


def spots(s, mark, shows):
    """Its spots, each one that is covered moved to the middle of what shows of the landmark (its nearest piece, a mere sliver
    only if there is nothing else)."""
    deep = np.zeros(len(s.p)); far = s.p[~shows]; i = np.where(shows)[0]; deep[i] = cKDTree(far).query(s.p[i])[0] if len(far) else 1; piece = s.pieces(shows); out = []
    line = 't' not in mark['full']; least = mark['full']['w'] / 2000 if line else P.SPOT           # (a line: half its own half width)
    wide = i[np.isin(piece[i], piece[i[deep[i] > least]])]; i = wide if len(wide) else i; tree = cKDTree(s.p[i])
    for a in mark['a']:
        k = s.tree_of_places.query(a[:3])[1]
        if deep[k] <= least:
            j = i[piece[i] == piece[i[tree.query(a[:3])[1]]]]; k = j[deep[j].argmax()]
            if line:                                    # (on the line itself, not beside it)
                x = np.vstack([np.array(q, float).reshape(-1, 6)[:None if 'l' in mark['full'] else 1] for q in mark['full'].get('l') or mark['full']['d']]); a = x[np.linalg.norm(x[:, :3] - s.p[k], axis=1).argmin()].tolist()
            else:
                a = [*B.r5(s.p[k]), *[round(float(x), 3) for x in s.n[k]]]
        if a not in out:
            out.append(a)
    return out if line else readable(s, shows, deep, least, out)


def job(arg):
    """A bone, and its twin on the other side in the same order. Of each: its part, and by the landmark's name without the side
    its id and its marks."""
    model, parts, striped, counts = arg[1:]; found, order = {}, None
    for part, marks in sorted(parts, key=lambda x: -len(x[1])):
        s = Solid.of(model, part); on = {n: ground(s, m) for n, (_, m) in marks.items()}
        if order is None:
            names = sorted(marks); order = [names[i] for i in ranked(np.array([on[n] for n in names]), s.a, [striped[n] for n in names], [counts[n] for n in names])]
        over = np.zeros((2, len(s.p)), bool)
        for z, i in reversed([(z, n) for z, n in enumerate(order, 1) if n in marks]):
            (k, mark), free = marks[i], [on[i] & ~x for x in over]; much = s.a[free[0]].sum(); over |= on[i] & np.array([[True], [not striped[i]]])
            shows = free[0] if much > max(LITTLE * s.a[on[i]].sum(), LEAST) or striped[i] else free[1]
            part_of = lambda x: float(s.a[x].sum() / max(s.a[on[i]].sum(), 1e-12))
            over_it = sorted(((part_of(on[i] & on[n]), n) for n in order[order.index(i) + 1:] if n in marks), reverse=True)[:3] if part_of(shows) < NONE else []
            found.setdefault(i, []).append((s, k, {**{x: y for x, y in mark.items() if x != 'under'}, 'z': z}, shows, (s.a[shows].sum(), s.a[on[i]].sum()), part_of(shows), over_it))
    out = []
    for sides in found.values():
        name = named([x[4] for x in sides]); out += [(k, {**mark, 'a': spots(s, mark, shows)} if name else {**mark, 'under': 1}, share, over_it) for s, k, mark, shows, _, share, over_it in sides]
    return out


def main(check=False, only=''):
    pages, jobs, n = {}, [], 0
    for rid in PAGES:
        page = pages[rid] = P.Page(rid); parts = {}; core = {c['id']: c.get('depth') != 'all' for c in B.read(f'content/{rid}/cards.json')['cards']}
        for l in page.L['landmarks']:
            if l['id'] in page.marks and not l['part'].startswith('tooth') and 'curve' not in l and only in f'{rid} {l["part"]}':
                parts.setdefault(l['part'], []).append(l['id'])
        for part in parts:
            pair = [p for p in ((part[:-1] + 'r', part[:-1] + 'l') if part[-2:] in ('_r', '_l') else (part,)) if p in parts]; model = rid if part in B.meshes(rid, 'full') else B.bone_home(part)
            if part == pair[0]:
                both = [(p, {k.split('@')[0].replace(p + '.', side_less(p) + '.'): (k, page.marks[k]) for k in parts[p]}) for p in pair]; most = max((m for _, m in both), key=len)
                if odd := [k for _, m in both for n, (k, _) in m.items() if n not in most]:
                    sys.exit(f'{rid}: on one side only, and others on the other: {odd}')
                jobs.append((rid, model, both, {n: not core.get(page.by[k].get('card', k), True) for n, (k, _) in most.items()}, {n: 1 if n.startswith(side_less(part) + '.') else JOINT if n.startswith('joint.') else SPACE for n in most}))
    changed = {}; hidden = []
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, mark, shows, over in found:
            n += 1
            if mark != pages[rid].marks[k]:
                changed.setdefault(rid, {})[k] = (pages[rid].by[k], mark)
            if shows < NONE:
                hidden.append(f'{rid} {k} under ' + ', '.join(f'{n} {x:.2f}' for x, n in over))
    if not check:
        for rid, new in changed.items():
            pages[rid].write(new)
    print('\n'.join(sorted(hidden))); moved = sum(m['a'] != pages[r].marks[k]['a'] for r, new in changed.items() for k, (_, m) in new.items())
    print(f'{sum(map(len, changed.values()))} of {n} landmarks ' + ('would lie' if check else 'lie') + f' in another order, {moved} with another spot for the name; {len(hidden)} show nowhere until they are picked')


if __name__ == '__main__':
    flags = sys.argv[1:]; main('--check' in flags, next((a for a in flags if not a.startswith('--')), ''))
