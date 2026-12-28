"""Where the names of the landmarks of muscles, ligaments, cartilages, nerves and vessels stand.

The app writes a landmark's name at the one of its spots (a, the best first) that looks at the viewer most, and only while
nothing lies in front of that one (js/regions.js _placeLabels). The end of a muscle or a ligament lies on its bone: a single
spot in the middle of it mostly looks into the bone, and its name never comes though one sees the end well. Round a nerve or a
band one spot serves one side only. This step looks at every landmark from WAYS sides all round, with its whole layer and the
bones there, with the bones only (what covers a deep part is put away to look at it) and with its part alone (with "only this"
the app draws the other layers see-through). Where other spots bring its name to so much more of the sides that show it
(BETTER), they take the place of the one it had. The left one of a pair gets the places of the right one, where the two are
alike.

The bones' own landmarks get their spots from order.py, by the same readable().

Run after shapes.py, levels.py and pins.py, on all pages or on those named; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/labels.py [--check] ["upper_limb_muscles muscle.deltoid"]"""
import os, sys
from functools import lru_cache
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, Scene, Solid  # noqa: E402
import levels  # noqa: E402

SIGHT, FRONT = 0.12, 0.0015     # js/regions.js: a spot looks at the viewer by more than this (cosine); what lies less than this (m) in front does not cover it
BONES = ['skull', 'vertebral_column', 'thorax', 'upper_limb', 'lower_limb', 'pelvis']
WAYS, MOST = 100, 4             # from so many sides a landmark is looked at; a name has at most so many spots
BETTER, WORTH = 0.15, 0.08      # new spots are taken when the name shows from this much more of the sides (each by how much of the landmark one sees from it), one more spot when it brings this much
LITTLE = 0.03       # with other parts there: a landmark of which no side shows more than this share has no name there
ROUND = 0.05        # m: what is further than this from a part does not cover it
EDGE = 0.5          # a name at the end of its area counts about so much less than one in the middle


def sides(n):
    """So many directions, evenly all round."""
    y = 1 - (2 * np.arange(n) + 1) / n; a = np.pi * (3 - 5 ** 0.5) * np.arange(n); return np.column_stack([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)])


def some(i, n):
    """No more than so many of them, evenly spread."""
    return i[np.linspace(0, len(i) - 1, min(n, len(i))).astype(int)]


def readable(s, shows, deep, least, had, covers=(None,), edge=0):
    """The spots of a landmark (shows: what one sees of it, deep: how far each point is from the border of that), or other ones
    with which its name can be read from many more of the sides that show it. covers: what else may lie in front (a scene, or
    None: the part alone); each of them counts the same. edge: how much less a name is worth far from the middle of what one
    sees (0: all the same, and of those that are about as good the one farthest from the border is taken)."""
    ways, every = sides(WAYS), np.arange(WAYS)

    def sight(p, n):
        look = n @ ways.T; a, b = np.nonzero(look > SIGHT); o = p[a] + ways[b] * FRONT; own = np.isinf(s.cast(o, ways[b])[0]); free = np.zeros((*look.shape, len(covers)))
        for j, c in enumerate(covers):
            free[a, b, j] = own if c is None else own & np.isinf(c.cast(o, ways[b])[0])
        return look, free
    i = some(np.where(shows)[0], 600); look, free = sight(s.p[i], s.n[i]); seen = s.a[i][:, None, None] * look[:, :, None] * free; w = seen.sum(0); inner = np.where(shows & (deep > least))[0]
    w[:, w.max(0) < (LITTLE * s.a[i].sum() if len(covers) > 1 else 0)] = 0
    if not w.any() or not len(inner):
        return had
    middle = np.einsum('pvc,pk->vck', seen, s.p[i]) / np.maximum(w, 1e-30)[:, :, None]

    def off(p):
        """How far points are from the middle of what one sees, from each side (across the line of sight)."""
        d = p[:, None, None] - middle; return np.sqrt(np.maximum((d ** 2).sum(-1) - np.einsum('pvck,vk->pvc', d, ways) ** 2, 0))
    wide = 2 * np.sqrt((seen * off(s.p[i]) ** 2).sum(0) / np.maximum(w, 1e-30)) + 1e-9

    def names(p, n):
        """What a name there is worth from each side: nothing where it does not show."""
        look, free = sight(p, n); return look, free * (1 - edge * np.minimum(off(p) / wide, 1)) if edge else free
    w /= np.maximum(w.sum(0), 1e-30) * (w.sum(0) > 0).sum()
    look, free = names(*(np.array([a[k:k + 3] for a in had], float) for k in (0, 3))); now = (w * free[look.argmax(0), every]).sum()
    c = some(inner[np.argsort(-deep[inner])][:max(40, len(inner) * 2 // 3)], 400)
    if len(covers) > 1:                                 # (with other parts there it is often a narrow rim that shows)
        c = np.unique(np.r_[c, some(inner, 800)])
    look, free = names(s.p[c], s.n[c])

    def best(rest):
        """The spot that brings most beside the others (on each side the app takes the one that looks at the viewer most)."""
        top, has = np.full(WAYS, SIGHT), np.zeros((WAYS, len(covers)))
        for k in rest:
            has = np.where((look[k] > top)[:, None], free[k], has); top = np.maximum(top, look[k])
        gain = (np.where((look > top)[:, :, None], free, has) * w).sum((1, 2)); k = gain.argmax()
        if not edge:
            good = np.where(gain > gain[k] - WORTH)[0]; k = good[deep[c[good]].argmax()]
        return k, gain[k], (has * w).sum()
    out, then = [], 0.0
    while len(out) < MOST:
        k, much, then = best(out)
        if much - then < WORTH:
            break
        out.append(k); then = much
        for j in [*range(len(out))] * 2 if edge and len(out) > 1 else ():      # (the first was chosen to be seen from as many sides as it can alone)
            out[j], then, _ = best(out[:j] + out[j + 1:])
    return [[*B.r5(s.p[c[k]]), *[round(float(x), 3) for x in s.n[c[k]]]] for k in out] if then - now > BETTER else had


@lru_cache(None)
def bones():
    """Every bone of the body by its name, those of which the pages have only the right one on the left too."""
    out = {}
    for rid in BONES:
        for name, b in B.meshes(rid, 'full').items():
            out.setdefault(name, (b['v'], b['f']))
    for name in [n for n in out if n.endswith('_r') and n[:-1] + 'l' not in out]:
        v, f = out[name]; out[name[:-1] + 'l'] = v * [-1, 1, 1], f[:, ::-1]
    return out


def round_it(v, *parts):
    """What is near a part, as a scene for rays."""
    low, high = v.min(0) - ROUND, v.max(0) + ROUND
    return Scene([(n, x, f) for d in parts for n, (x, f) in d.items() if (x.max(0) > low).all() and (x.min(0) < high).all()])


def over(on, z):
    """What shows of each of a part's areas, the ones that lie on it (a higher z) taken away; one that would lose all of it is let be."""
    out = []
    for i, x in enumerate(on):
        left = x & ~np.any([on[j] for j in range(len(on)) if z[j] > z[i]] or [np.zeros(len(x), bool)], axis=0); out.append(left if left.sum() > max(LITTLE * x.sum(), 8) else x)
    return out


def mirrored(s, shows, deep, least, at):
    """The spots of the right one of a pair on the left one, where it has them too (nothing, if it does not)."""
    out = []
    for a in at:
        k = s.tree_of_places.query([-a[0], a[1], a[2]])[1]
        if np.linalg.norm(s.p[k] - [-a[0], a[1], a[2]]) > 0.001 or not shows[k] or deep[k] <= least / 2 or s.n[k] @ [-a[3], a[4], a[5]] < 0.9:
            return None
        out.append([-a[0], a[1], a[2], -a[3], a[4], a[5]])
    return out


def job(arg):
    """The spots of all landmarks of a part, and of its twin on the other side."""
    model, parts, _ = arg[1:]; out, right = [], {}; layer = {n: (b['v'], b['f']) for n, b in B.meshes(model, 'full').items()}
    for part, marks in parts:
        s = Solid.of(model, part); keys = list(marks); on = [s.painted(marks[k]['full']) for k in keys]; rest = {n: b for n, b in layer.items() if n != part}; near = (round_it(s.v, bones(), rest), round_it(s.v, bones()), None)
        for k, x, shows in zip(keys, on, over(on, [marks[k].get('z', 0) for k in keys])):
            if not shows.any():
                continue
            deep = np.zeros(len(s.p)); i = np.where(shows)[0]; far = s.p[~shows]; deep[i] = cKDTree(far).query(s.p[i])[0] if len(far) else 1; least = min(P.SPOT, deep.max() / 2); had = marks[k]['a']
            twin = mirrored(s, shows, deep, least, right[k.split('@')[0]]) if k.split('@')[0] in right else None
            at = readable(s, shows, deep, least, twin or had, near, EDGE); right.setdefault(k.split('@')[0], at); out.append((k, at))
    return out


def main(check=False, only=('',)):
    pages, jobs, n, moved = {}, [], 0, {}
    for rid, landmarks, _ in levels.pages():
        if rid in BONES:
            continue
        page = pages[rid] = P.Page(rid); parts = {}
        for l in landmarks:
            if any(o in f'{rid} {l["id"]}' for o in only) and 't' in page.marks.get(l['id'], {}).get('full', {}) and l['part'] in B.meshes(rid, 'full'):
                parts.setdefault(l['part'], {})[l['id']] = page.marks[l['id']]
        for part in parts:
            if part[-2:] != '_l' or part[:-1] + 'r' not in parts:
                both = [(p, parts[p]) for p in (part, part[:-1] + 'l' if part[-2:] == '_r' else '') if p in parts]; jobs.append((rid, rid, both, [k for _, m in both for k in m]))
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, at in found:
            n += 1
            if at != pages[rid].marks[k]['a']:
                moved.setdefault(rid, {})[k] = (pages[rid].by[k], {**pages[rid].marks[k], 'a': at})
    for rid, new in moved.items():
        print(f'{rid}: {len(new)} of {len(pages[rid].marks)}')
        if not check:
            pages[rid].write(new)
    print(f'{sum(map(len, moved.values()))} of {n} landmarks ' + ('would have' if check else 'have') + ' their name at other spots')


if __name__ == '__main__':
    flags = sys.argv[1:]; main('--check' in flags, [a for a in flags if not a.startswith('--')] or [''])
