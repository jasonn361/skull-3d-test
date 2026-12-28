"""The painted areas of the light models, laid again as the detailed model has them.

A landmark's area is stored three times, once for each level of detail: a number at each corner of the triangles of its
bone (or muscle, ligament ...), and its border runs where they pass nought (js/regions.js). Many areas were painted level by
level, each by the rule that made it, on triangles of very different size, and came out in other places and sizes: a foramen
three times as wide on the light skull, an origin that covers a whole muscle. This step takes the detailed model's area for
right and lays it on the medium and the light model.

How: every point of the light model asks the points of the detailed model close to it that face the same way how far they
are from the area's border. The numbers at the corners are then the ones that bring the drawn line nearest to that border and
leave the least on its wrong side (lay() of tools/cartilage/repaint.py; "wrong" below is that area, as a share of the
landmark's size). What the light model's own triangles cannot follow stays wrong: that model is the one shown from far away.

An area is let be when it is right already (less than FINE wrong), when laying it again makes it little better (GAIN), and
when it would be lost (a hole that the light model has closed, a seam a few mm2 small). If one that would be lost shows
elsewhere on the light model (its part was built anew), or next to nothing of it shows, a round patch of its size at the nearest
corner stands for it, or the little that can be laid, whichever leaves less wrong.

The areas of the joint surfaces (tools/cartilage/joint_areas.py), the holes in the vertebrae and the sacrum
(tools/bone_tissue) and the diaphragm (tools/trunk_muscles/diaphragm_places.py) have tools of their own, on all three levels,
and are let be here too. Lines and dots that are drawn from their own points at every level (the teeth's ridges and pits, the
lips of the iliac crest) are not looked at, nor are the places that vary from person to person (typical_area): they are drawn
from patches of their own (typical_area_patches.json), their stored area only takes the taps.

Run after every tool that paints landmarks and after tidy.py, on all pages or on those named:
    /tmp/bvenv/bin/python tools/landmark_levels/levels.py [--check] ["skull temporal" "pelvis "]     (--check: writes nothing)"""
import os, re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'cartilage'))
import repaint as P  # noqa: E402
from repaint import B, J  # noqa: E402

FINE = 0.10         # an area of which less than this share is wrong is let be
GAIN = 0.03         # one that would be better by less than this share is let be too
MANY = 12000        # points on an area at most: on a large one they lie further apart than repaint.py's STEP
LEAST = 0.25        # an area that shrank below this share of its size on the light model is lost there
THEIRS = re.compile(r'sacrum\.(an|pos)terior_sacral_foramina|(atlas|axis|vertebra_c\d)\.transverse_foramen|muscle\.diaphragm\.')
FACE = (0.003, 0.0007)      # m: points that face opposite ways count as this far apart to either side (the second: for holes
                            # and canals, whose walls the light model has at another slant)


def border(v, f, q):
    """Points along the drawn border of an area: q its numbers at the three corners of every triangle."""
    neg = q < 0; k = neg.sum(1); s = np.where((k == 1) | (k == 2))[0]
    if not len(s):
        return np.zeros((0, 3))
    N, Q, X = np.where((k[s] == 1)[:, None], neg[s], ~neg[s]), q[s], v[f[s]]; r, j = np.arange(len(s)), N.argmax(1)
    a, b, c = (Q[r, (j + i) % 3] for i in range(3)); A, C, D = (X[r, (j + i) % 3] for i in range(3))
    return P.line_points(np.column_stack([A + (C - A) * (a / (a - b))[:, None], A + (D - A) * (a / (a - c))[:, None]]))


class Area:
    """One area of the detailed model: how far any point of a lighter model is from its border (m, below nought inside)."""

    def __init__(self, bone, mark):
        v, f = bone['v'], bone['f']; q = P.stored(mark, f); t = np.where((q < 0).any(1))[0]
        self.boxes = []; self.none = not len(t)
        if self.none:
            return
        lo, hi = v[f[t]].reshape(-1, 3).min(0), v[f[t]].reshape(-1, 3).max(0); self.boxes = [(lo, hi)]
        A = np.linalg.norm(np.cross(v[f[t, 1]] - v[f[t, 0]], v[f[t, 2]] - v[f[t, 0]]), axis=1).sum() / 2; self.step = max(P.STEP, np.sqrt(A / MANY))
        take, tri, w, a, p, n = P.points_near(bone, self.boxes, self.step); inside = (w * q[take][tri]).sum(1) < 0
        line = border(v, f, q); d = cKDTree(line).query(p, eps=P.ABOUT)[0] if len(line) else np.full(len(p), P.ROUND)
        self.d = np.where(inside, -d, d); self.p, self.n = p, n; self.size = float(a[inside].sum()); self.trees = {}

    def seen(self, face):
        if face not in self.trees:
            self.trees[face] = cKDTree(np.column_stack([self.p, self.n * face]))
        tree = self.trees[face]

        def there(x, n):
            y = np.column_stack([x, n * face]); out = self.d[tree.query(y, eps=0.5)[1]]; k = np.where(np.abs(out) < 4 * self.step)[0]
            if len(k):                                  # (close to the border the six nearest are asked)
                r, i = tree.query(y[k], k=6, eps=P.ABOUT); w = 1 / (r ** 2 + P.STEP ** 2); out[k] = (w * self.d[i]).sum(1) / w.sum(1)
            return out
        return there


def wrong(bone, area, far, mark):
    """How much of a light model shows an area otherwise than the detailed one, and how large it ought to be there."""
    take, tri, w, a, p, n = P.points_near(bone, area.boxes, area.step); want = far(p, n) < 0; q = P.stored(mark, bone['f'])
    has = (w * q[take][tri]).sum(1) < 0; out = np.ones(len(q), bool); out[take] = False
    t = np.where(out & (q < 0).any(1))[0]; beyond = 0.0        # (paint far from where the area is)
    if len(t):
        T, W, A = P.points_on(bone['v'], bone['f'][t], area.step); beyond = float(A[(W * q[t][T]).sum(1) < 0].sum())
    return float(a[has != want].sum()) + beyond, float(a[want].sum())


def painted(bone, area, mark):
    """How much of a light model an area covers now (m2)."""
    q = P.stored(mark, bone['f']); t = np.where((q < 0).any(1))[0]
    if not len(t):
        return 0.0
    T, W, A = P.points_on(bone['v'], bone['f'][t], area.step); return float(A[(W * q[t][T]).sum(1) < 0].sum())


def speck(bone, area):
    """What stands for an area that a light model cannot show: a round patch of its size, about the corner nearest to its middle."""
    v = bone['v']; middle = v[np.linalg.norm(v - area.p[area.d.argmin()], axis=1).argmin()]
    return P.packed(bone, np.linalg.norm(v - middle, axis=1) - np.sqrt(area.size / np.pi))


def job(arg):
    """All areas of one bone (muscle, ligament ...) on one page."""
    import tidy                                         # (here: it asks this file for the pages)
    rid, model, part, marks = arg; out = []; full = B.meshes(model, 'full')[part]
    for at, mark in marks.items():
        area = Area(full, mark['full'])
        if area.none or not area.size:
            continue
        for lv in ('medium', 'low'):
            if lv not in mark or 't' not in mark[lv]:
                continue
            m = B.meshes(model, lv)[part]; far = area.seen(FACE[0]); was, want = wrong(m, area, far, mark[lv]); k = 0
            if want < 0.6 * area.size:                  # (the light model has the place at another slant, or closed)
                far2 = area.seen(FACE[1]); was2, want2 = wrong(m, area, far2, mark[lv])
                if abs(want2 - area.size) < abs(want - area.size):
                    far, was, want, k = far2, was2, want2, 1
            row = [rid, at, part, lv, area.size * 1e6, want * 1e6, was / area.size, None, k]; out.append((row, None))
            if was < FINE * area.size:
                continue
            g, size = P.fit(m, far, area.boxes, step=area.step)[:2] if want >= LEAST * area.size else (None, 0); new = P.packed(m, g) if size else None
            if size < LEAST * area.size:
                row[7] = 'lost'
                if was > area.size or painted(m, area, mark[lv]) < LEAST * area.size:       # (what is painted lies elsewhere, or is too little to see)
                    new = min([x for x in (new, speck(m, area)) if x], key=lambda x: wrong(m, area, far, x)[0])
                    if any(new[i] != mark[lv].get(i) for i in 'tg'):
                        out[-1] = (row, new)
                continue
            new = tidy.clean(rid, model, part, lv, new)[0]; now = wrong(m, area, far, new)[0]; row[7] = now / area.size
            if was - now > GAIN * area.size:
                out[-1] = (row, new)
    return out


def pages():
    """Every page with painted areas: its id, landmarks and files."""
    for rid in sorted(os.listdir(os.path.join(B.ROOT, 'models'))):
        home = f'models/{rid}'; files = {lv: f'{home}/landmark_regions{"_" + lv if rid == "skull" else ""}.json' for lv in B.LEVELS}
        if all(os.path.exists(os.path.join(B.ROOT, p)) for p in files.values()):
            yield rid, B.read(f'{home}/landmarks.json')['landmarks'], files


def main(check=False, only=('',)):
    jobs, books = [], {}
    for rid, landmarks, files in pages():
        R = books[rid] = {p: B.read(p) for p in dict.fromkeys(files.values())}; by = {}
        for l in landmarks:
            k = l['id']
            if k.split('@')[0] in J.CARDS or k.split('@')[0] in J.LANDMARKS or 'curve' in l or THEIRS.match(k) or not any(o in f'{rid} {k}' for o in only):
                continue
            m = {x: y for r in R.values() for x, y in r['marks'].get(k, {}).items()}
            if 't' in m.get('full', {}) and 'tube' not in m['full'] and not m.get('typical_area'):
                by.setdefault(l['part'], {})[k] = m
        for part, marks in by.items():
            model = rid if part in B.meshes(rid, 'full') else B.bone_home(part)
            if model is None or any(part not in B.meshes(model, lv) for lv in B.LEVELS):       # (read once, before the work is shared out)
                print(f'{rid} {part}: no such model at every level, let be'); continue
            jobs.append((rid, model, part, marks))
    jobs.sort(key=lambda j: -len(j[3])); rows, changed = [], {}
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count()), mp_context=get_context('fork')) as pool:
        for found in pool.map(job, jobs, chunksize=1):
            for row, new in found:
                rows.append(row + [new is not None])
                if new:
                    changed.setdefault(row[0], {}).setdefault(row[1], {})[row[3]] = new
    for rid in books:
        mine = [r for r in rows if r[0] == rid]
        if mine:
            n = lambda lv, i: sum(1 for r in mine if r[3] == lv and isinstance(r[i], float) and r[i] > 0.5)       # noqa: E731
            print(f'{rid}: {len({r[1] for r in mine})} areas, {sum(r[9] for r in mine)} laid again; more than half wrong before: '
                  f'medium {n("medium", 6)}, light {n("low", 6)}; lost: {sum(r[7] == "lost" for r in mine)}')
    if not check:
        for rid, new in changed.items():
            for p, r in books[rid].items():
                for k, levels in new.items():
                    r['marks'][k].update({lv: m for lv, m in levels.items() if lv in r['marks'][k]})
                B.write(r, p)
    return rows


if __name__ == '__main__':
    flags = sys.argv[1:]; rows = main('--check' in flags, [a for a in flags if not a.startswith('--')] or [''])
    if '--rows' in flags:
        import json
        json.dump(rows, open('/tmp/lm_rows.json', 'w'))
