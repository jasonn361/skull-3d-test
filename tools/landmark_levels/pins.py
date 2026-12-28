"""A landmark's pin and the places of its name lie on its own painted area.

The tool that paints an area sets them. But where a part was moved or drawn anew and its landmarks were carried along by
place, one can end up beside its area: on the next bone of the finger, or where a ligament was before. This step puts every
pin and every name that lies further than AWAY from the area back on it, into the piece of it that is nearest: a name where the
piece is widest, a pin half way along it (the widest place of a crest is often one of its ends).
The left one of a pair has its pin where the right one has it (APART), if its own area lies there too, so that the app turns
to both in the same way.

Let be: what is drawn as a line, as dots or along a tube (their pins are points of their own), the places that vary from
person to person (typical_area: drawn from patches of their own), and the pin of an opening, which stands in the middle of the
hole while its area runs round it (all round, or round more than half of it where its name says that it is an opening).

Run after levels.py, and after a part was moved, on all pages or on those named:
    /tmp/bvenv/bin/python tools/landmark_levels/pins.py [--check] ["upper_limb_ligaments "]     (--check: writes nothing)"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import levels  # noqa: E402
from levels import B, P, np  # noqa: E402

AWAY = 0.0015       # m: a pin or a name this far from its area lies beside it
APART = (0.004, 0.82)       # the pins of a pair that lie less than this far from being mirrored (m), and look less than this apart (cosine), are let be
WIDE, SIDES = 0.012, 20     # m, of 24: a pin with paint no further than this on so many sides stands in the middle of an opening
OPENING, RIM = re.compile('foramen|canal|meatus|aperture|hiatus'), 13          # one of these need have it on no more than so many: its rim may be open to one side


def in_a_hole(now, l):
    """Whether a pin stands in the middle of an opening: its area (now) runs round it."""
    n = np.array(l['n'], float); n /= np.linalg.norm(n); d = now.p - l['p']; d = d[np.linalg.norm(d, axis=1) < WIDE]
    x = np.cross(n, (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)); x /= np.linalg.norm(x); side = (np.arctan2(d @ np.cross(n, x), d @ x) / np.pi + 1) * 11.999
    return (np.bincount(side.astype(int), minlength=24) > 1).sum() >= (RIM if OPENING.search(l['id']) else SIDES)


def middle(now, p):
    """Where a pin that lies beside its area belongs: in the nearest piece of it, the place nearest to the piece's middle that
    is no less than half as deep as its deepest place, and the way the bone faces there."""
    i = np.flatnonzero(now.piece == now.piece[now.tree.query(p)[1]]); deep = i[now.depth[i] >= now.depth[i].max() / 2]; k = deep[np.linalg.norm(now.p[deep] - now.p[i].mean(0), axis=1).argmin()]
    return B.r5(now.p[k]), [round(float(x), 3) for x in now.n[k]]


def put_back(l, mark, model):
    """(the landmark's record, its area) with what lay beside the area put back on it, and how far off it was (m). l: the
    record, model: the page whose model has its part."""
    part = B.meshes(model, 'full')[l['part']]; g = P.stored(mark['full'], part['f'])
    if not (g < 0).any():
        return l, mark, 0
    now = P.Painted(part, g); off = lambda p: float(now.tree.query(p[:3])[0]); far = max(map(off, [l['p'], *mark['a']]))      # noqa: E731
    if off(l['p']) == far > AWAY and in_a_hole(now, l):
        far = max(map(off, mark['a']), default=0)
    if far > AWAY:
        l, names = dict(l), [s if off(s) <= AWAY else sum(now.middle(s[:3]), []) for s in mark['a']]
        mark = {**mark, 'a': [s for i, s in enumerate(names) if s not in names[:i]]}
        if off(l['p']) > AWAY and not in_a_hole(now, l):
            l['p'], l['n'] = middle(now, l['p']); P.pinned(l, model, l['part'])
    return l, mark, far


def right_of(k, L):
    """The right one of a pair, for the left one (None: it has none)."""
    at, _, _ = k.partition('@'); part = L[k]['part']; right = part[:-1] + 'r'
    return next((c for c in (at, f'{at}@{right}', k.replace(part, right, 1)) if c != k and c in L and L[c]['part'] == right), None) if part.endswith('_l') else None


def like_the_right(l, mark, right, model):
    """The record of a left one with its pin where the right one's is, or None: it is there already, or has no area there."""
    p, n = ([-right[k][0], *right[k][1:]] for k in 'pn'); unit = lambda x: np.array(x, float) / np.linalg.norm(x)      # noqa: E731
    if np.linalg.norm(np.array(p) - l['p']) < APART[0] and unit(n) @ unit(l['n']) > APART[1]:
        return None
    part = B.meshes(model, 'full')[l['part']]; now = P.Painted(part, P.stored(mark['full'], part['f'])); there = {**l, 'p': B.r5(p), 'n': n}
    if now.tree.query(p)[0] > AWAY and not in_a_hole(now, there):
        return None
    P.pinned(there, model, l['part']); return there


def job(arg):
    """The landmarks of one part that had something beside their area, or their pin elsewhere than their twin."""
    _, model, _, ids, L, marks = arg; out = []
    for k in ids:
        l, mark, far = put_back(L[k], marks[k], model); r = right_of(k, L)
        there = like_the_right(l, mark, put_back(L[r], marks[r], model)[0] if 't' in marks.get(r, {}).get('full', {}) else L[r], model) if r else None
        if far > AWAY or there:
            out.append((k, there or l, mark, far))
    return out


def main(check=False, only=('',)):
    pages, jobs, new = {}, [], {}
    for rid, landmarks, _ in levels.pages():
        page = pages[rid] = P.Page(rid); parts = {}
        for l in landmarks:
            mark = page.marks.get(l['id'], {}); full = mark.get('full', {}); model = rid if l['part'] in B.meshes(rid, 'full') else B.bone_home(l['part'])
            if any(o in f'{rid} {l["id"]}' for o in only) and 'curve' not in l and 't' in full and 'tube' not in full and not mark.get('typical_area') and model:
                parts.setdefault((model, l['part']), []).append(l['id'])
        jobs += [(rid, model, None, ids, page.by, page.marks) for (model, _), ids in parts.items()]
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, l, mark, far in found:
            new.setdefault(rid, {})[k] = l, mark; print(f'{rid} {k}: ' + (f'{far * 1e3:.1f} mm beside its area' if far > AWAY else 'its pin where the right one has it'))
    for rid, d in new.items():
        if not check:
            pages[rid].write(d)
    n = sum(map(len, new.values())); print(f'{n} landmarks with a pin or a name that ' + ('is to be moved' if check else 'was moved')); return n


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; n = main(check, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if check and n else 0)
