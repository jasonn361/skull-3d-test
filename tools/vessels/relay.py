"""Lays single nerves or vessels of a finished layer on a new course, without building the layer again: for a muscle or a
bone that was corrected after the layer was built, when only a few parts are in its way.

    LAYER=vessel REGION=lower_limb python tools/vessels/build_paths.py LINES WORK      # the courses round the models as they are now
    LAYER=vessel REGION=lower_limb python tools/vessels/planes.py WORK                 # which parts of the live lines fail, and that these pass
    python tools/vessels/relay.py lower_limb_vessels WORK artery.deep_femoral_r ... [--from REV]

Every cross-section keeps its size, its points and its triangles and is set square on the new line, in every level of detail.
So the painted areas of the landmarks stay as they are; their pins and the manifest's boxes go along. A part's piece has to
have the same lines in the same order as before (it has, when only the models round it have changed).
--from REV: the parts' shapes, lines and pins as they were in that version (git), for parts that something has bent since.

The new lines are put into tools/follow/lines, so tools/follow comes next (shares.py, check.py), then the checks of the
layer (check_links.py, tools/layer_check.py)."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'tools', 'follow'), os.path.join(ROOT, 'tools', 'trunk_muscles')]
import lib  # noqa: E402
from intersections import parts_of, read_glb, write_glb  # noqa: E402

FINE = .25e-3                 # the new line is looked at this finely
SAME_STEP = 4                 # how much an even step counts against staying near the old place
ROUNDED = {'full': 0, 'medium': .5e-3, 'low': 1.5e-3}      # so far a light model's line may leave the course, for bends its long triangles can follow


def length(L):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[:, :3], axis=0), axis=1))]


def on_line(L, s):
    a = length(L)
    return np.column_stack([np.interp(s, a, L[:, c]) for c in range(3)])


def places(old, new):
    """Where on the line `new` (its length from the start) each station of `old` goes: near its old place, in the same order,
    the steps between them as even as they were. The ends stay ends."""
    total, n = length(new)[-1], len(old)
    g = np.linspace(0, total, max(int(np.ceil(total / FINE)) + 1, 2 * n))
    P, step, h = on_line(new, g), np.diff(length(old)) * total / length(old)[-1], g[1]
    reach = np.arange(int(np.ceil(2.5 * step.max() / h)) + 1)                   # how many places a step may cover
    best, back = np.full(len(g), np.inf), np.zeros((n, len(g)), int)
    best[0] = 0
    for i in range(1, n):
        come = np.arange(len(g))[:, None] - reach
        cost = np.where(come >= 0, best[np.maximum(come, 0)] + SAME_STEP * (reach * h - step[i - 1]) ** 2, np.inf)
        cost[:, 0] = np.inf                                                     # (no two at one place)
        k = np.argmin(cost, axis=1)
        back[i] = np.arange(len(g)) - k
        best = cost[np.arange(len(g)), k] + ((P - old[i]) ** 2).sum(1)
    at = [len(g) - 1]
    for i in range(n - 1, 0, -1):
        at.append(back[i][at[-1]])
    if not np.isfinite(best[-1]) or at[-1] != 0:
        raise SystemExit('a line and its new course do not go together')
    return g[at[::-1]]


def turns(X, P, lines):
    """each station's turn (w, x, y, z): the shortest one from the old line's direction to the new one's"""
    a, b = lib.beside_on_line(np.asarray(lines, int))
    unit = lambda v: v / np.linalg.norm(v, axis=1)[:, None]   # noqa: E731
    r, t = unit(X[b] - X[a]), unit(P[b] - P[a])
    return unit(np.column_stack([1 + np.einsum('ij,ij->i', r, t), np.cross(r, t)]))


def laid(v, normals, tube, P):
    """a part's points and normals with its stations at P instead of tube['x']"""
    X, q, s = tube['x'], turns(tube['x'], P, tube['lines']), np.floor(tube['at']).astype(int)
    e, u = np.minimum(s + 1, len(X) - 1), (tube['at'] - s)[:, None]
    q = (1 - u) * q[s] + u * q[e]
    q /= np.linalg.norm(q, axis=1)[:, None]
    mid = lambda A: A[s] + u * (A[e] - A[s])   # noqa: E731
    return mid(P) + lib._rot(q, v - mid(X)), lib._rot(q, normals)


def turned_over(v, n, f):
    """the triangles that look against their points' normals: a light model's long ones, folded in a bend"""
    return np.nonzero(np.einsum('ij,ij->i', np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f].sum(1)) <= 0)[0]


def rounder(P, tube, points):
    """the line a little rounder where these points are; the ends of lines stay"""
    a, b = lib.beside_on_line(np.asarray(tube['lines'], int))
    k = np.unique(np.clip(np.floor(tube['at'][points]).astype(int)[:, None] + np.arange(-1, 3), 0, len(P) - 1))
    k = k[(a[k] < k) & (b[k] > k)]
    Q = P.copy()
    Q[k] += .2 * ((P[a[k]] + P[b[k]]) / 2 - P[k])
    return Q


def main():
    args, rev = sys.argv[1:], None
    if '--from' in args:
        i = args.index('--from')
        rev = args[i + 1]
        del args[i:i + 2]
    if len(args) < 3:
        raise SystemExit(__doc__)
    folder, work, *ids = args
    stem, here = folder.rsplit('_', 1)[1], os.path.join('models', folder)
    kept = os.path.join('tools', 'follow', 'lines', folder + '.json')
    tmp = tempfile.mkdtemp()

    def then(path, name):
        """the file at --from's version"""
        if rev is None:
            return os.path.join(ROOT, path)
        out = os.path.join(tmp, name)
        with open(out, 'wb') as f:
            f.write(subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout)
        return out
    old, new, now = (json.load(open(p)) for p in (then(kept, 'lines.json'), os.path.join(work, 'lines.json'), os.path.join(ROOT, kept)))

    # each part's old lines, and for every place on them the place on the new ones
    course = {}
    for pid in ids:
        rows = []
        for piece, ls in old[pid].items():
            if len(ls) != len(new[pid].get(piece, [])):
                raise SystemExit(f'{pid}: {piece} has other lines than before')
            for i, l in enumerate(ls):
                A, B = np.asarray(l, float), np.asarray(new[pid][piece][i], float)
                A = A[np.r_[True, np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) > 1e-9]]
                if len(A) < 2:
                    continue
                s = places(A[:, :3], B)
                P = on_line(B, s)
                rows.append((A, P))
                now[pid][piece][i] = np.round(np.column_stack([P, A[:, 3]]), 6).tolist()
        course[pid] = rows
        far = max(np.linalg.norm(A[:, :3] - P, axis=1).max() for A, P in rows)
        print(f'{pid}: laid anew, up to {far * 1e3:.1f} mm from its old place')

    # the points of every level
    moved = {}
    for level in lib.LEVELS:
        path = os.path.join(here, f'{stem}_{level}.glb')
        was = lib.parts_of(then(path, f'{level}.glb'), normals=True)
        j, b = read_glb(os.path.join(ROOT, path))
        parts, put = parts_of(j, b), {}
        for pid in ids:
            d, t = was[pid], was[pid]['tube']
            if len(d['v']) != len(parts[pid]['POSITION']) or not np.array_equal(d['f'], parts[pid]['indices']):
                raise SystemExit(f'{pid} at {level}: other triangles than in {rev}')
            P, first = np.empty_like(t['x']), np.cumsum([0, *t['lines']])
            for (A, B), a, e in zip(course[pid], first[:-1], first[1:], strict=True):
                X = t['x'][a:e]                             # this level's stations lie on the old line: the same share of the way
                s, p = length(X), length(A)
                P[a:e] = np.column_stack([np.interp(s * p[-1] / s[-1], p, B[:, c]) for c in range(3)])
            v, n = laid(d['v'], d['n'], t, P)
            Q, f, before = P, d['f'], len(turned_over(d['v'], d['n'], d['f']))
            while len(over := turned_over(v, n, f)) > before and np.linalg.norm(Q - P, axis=1).max() < ROUNDED[level]:
                Q = rounder(Q, t, f[over].ravel())
                v, n = laid(d['v'], d['n'], t, Q)
            print(f'  {level:6} {pid}: bends up to {np.linalg.norm(Q - P, axis=1).max() * 1e3:.2f} mm rounder, {len(over)} triangles turned over (before: {before})')
            put[pid] = {**parts[pid], 'POSITION': v.astype(np.float32), 'NORMAL': n.astype(np.float32)}
            if level == 'full':
                moved[pid] = cKDTree(d['v']), v, n
        write_glb(os.path.join(ROOT, path), j, b, put)

    # the pins, in both files that hold them
    def pin(pid, p):
        tree, v, n = moved[pid]
        i = tree.query(p)[1]
        return [round(float(x), 5) for x in v[i]], [round(float(x), 3) for x in n[i]]
    pins, areas = (os.path.join(here, f) for f in ('landmarks.json', 'landmark_regions.json'))
    then_pins = {(x['id'], x['part']): x for x in json.load(open(then(pins, 'pins.json')))['landmarks']}
    then_areas = json.load(open(then(areas, 'areas.json')))['marks']
    rows, part_of = [], {}
    for row in open(os.path.join(ROOT, pins), encoding='utf-8').read().split('\n'):
        x = json.loads(row.strip().rstrip(',')) if row.strip().startswith('{"id"') else None
        if x and x['part'] in ids and 'p' in x:
            x['p'], x['n'] = pin(x['part'], then_pins[x['id'], x['part']]['p'])
            row = row[:len(row) - len(row.lstrip())] + json.dumps(x, ensure_ascii=False) + (',' if row.endswith(',') else '')
        if x:
            part_of[x['id']] = x['part']
        rows.append(row)
    open(os.path.join(ROOT, pins), 'w', encoding='utf-8').write('\n'.join(rows))
    raw = open(os.path.join(ROOT, areas), encoding='utf-8').read()
    d = json.loads(raw)
    for k, mark in d['marks'].items():
        pid = k.split('@', 1)[1] if '@' in k else part_of.get(k)
        if pid in ids and mark.get('a'):
            mark['a'] = [[*q[0], *q[1], *a[6:]] for a in then_areas[k]['a'] for q in [pin(pid, a[:3])]]
    text = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    if json.dumps(json.loads(raw), ensure_ascii=False, separators=(',', ':')) != raw.rstrip('\n'):
        raise SystemExit(f'{areas} is laid out in another way than this tool writes it')
    open(os.path.join(ROOT, areas), 'w', encoding='utf-8').write(text + raw[len(raw.rstrip('\n')):])

    # the boxes
    man_path = os.path.join(ROOT, here, 'manifest.json')
    raw = open(man_path, encoding='utf-8').read()
    man = json.loads(raw)
    for x in man['parts']:
        if x['id'] in moved:
            lo, hi = moved[x['id']][1].min(0), moved[x['id']][1].max(0)
            x['bbox'] = {'min': [round(float(q), 6) for q in lo], 'max': [round(float(q), 6) for q in hi]}
            x['center'] = [round(float(q), 6) for q in (lo + hi) / 2]
    open(man_path, 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=1) + raw[len(raw.rstrip('\n')):])
    with open(os.path.join(ROOT, kept), 'w') as f:
        json.dump(now, f)
    print(f'{folder}: models, pins, boxes and lines written for {len(ids)} parts; next: tools/follow')


if __name__ == '__main__':
    main()
