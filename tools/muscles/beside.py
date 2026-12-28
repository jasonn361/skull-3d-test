"""Two muscles that ran through each other at rest lie beside each other (2026-12-23).

The source's muscles were shaped one by one. Every muscle of the app was looked at from 26 sides for places where a neighbour comes out
in the middle of it (one ray every 0.4 mm). In the views the app shows there were two such pairs:
  - the muscle that lifts the upper eyelid: its front edge stood out of the ring muscle of the eye, a pale arch over each eye. It goes
    down behind that muscle to the lid's plate (Gray; en.wikipedia.org Levator palpebrae superioris, Orbicularis oculi)
  - the subscapularis and the serratus anterior, up to 4.4 mm through each other between the shoulder blade and the ribs. The one lies
    on the blade, the other on the ribs, each gives way by the same share of its thickness

    python tools/muscles/beside.py            lays them so, all three levels (what lies well stays untouched: it can run at any time)
    python tools/muscles/beside.py --check    -> BESIDE: PASS|FAIL

How: seen along one direction (`way`, from the lower to the upper one) both are sheets. Where the lower one's upper face stands above
the upper one's lower face, its points go down, or both sheets get thinner; the change fades out over the surface around (`SLOPE`).
Points and triangles keep their numbers, so what is painted on them stays; landmark pins and spots go along. After any rebuild of these
muscles (needs numpy, scipy, trimesh, embreex); then tools/nerves/build_paths.py and tools/vessels/planes.py for the arm, and
tools/trunk_muscles/sps_ribs.py --check: the serratus posterior superior lies under the two at the shoulder blade; and
tools/motions/peaks.py: what it names is solved again with tools/motions/drape.py (the worked-out shoulder shapes hold frames of
these two; the file that peaks.py calls better is kept, solved again is not always better)."""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, grey_dilation, map_coordinates
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'sheets'))
import build as S  # noqa: E402
turn = S.turn

MM = 0.001
GAP = {'full': 0.15 * MM, 'medium': 0.25 * MM, 'low': 0.4 * MM}     # what is left between them
FAIL = {'full': 0.15 * MM, 'medium': 0.25 * MM, 'low': 0.7 * MM}    # deeper into each other than this: --check fails
STEP, SLOPE, LEAST = 0.4 * MM, 0.35, 0.4                            # the grid; how fast the change fades; a sheet keeps this share of its thickness
PAIRS = [
    # region, lower, upper, way, sides, only: which points of the lower one, whole: the lower one gives way alone and keeps its thickness
    dict(region='head_muscles', lower='muscle.levator_palpebrae_superioris', upper='muscle.orbicularis_oculi', way=(0, .41, .91), sides='rl',
         only=lambda p: p[:, 2] > .066, whole=True),
    dict(region='upper_limb_muscles', lower='muscle.subscapularis', upper='muscle.serratus_anterior', way=(.52, 0, .85), sides='r', whole=False),
]


class Sheet:
    """a part seen along `way`: the heights of its lower and its upper face at a place (across, up)"""
    def __init__(self, p, f, axes):
        self.q = p @ axes.T
        self.scene = turn.B['make_scene'](self.q, f)

    def faces(self, at):
        lo, hi = self.q[:, 2].min() - 1 * MM, self.q[:, 2].max() + 1 * MM
        out = []
        for start, d in ((lo, 1), (hi, -1)):
            o = np.column_stack([at, np.full(len(at), start)]).astype(np.float32)
            r = self.scene.run(o, np.tile(np.float32([0, 0, d]), (len(o), 1)), output=True)
            out.append(np.where(r['primID'] >= 0, start + d * r['tfar'], np.nan))
        return out


def axes_of(way):
    n = np.array(way, float) / np.linalg.norm(way)
    a = np.cross([0, 1, 0], n)
    a /= np.linalg.norm(a)
    return np.stack([a, np.cross(n, a), n])


def spread(need, flat, step=STEP):
    """a change on the grid that fades out over the surface around it, nowhere less than what is needed (`flat`: it starts to fade that
    far off, so that a long triangle whose middle stands out finds its corners moved)"""
    out = np.zeros_like(need)
    for _ in range(6):
        left = np.where(need > 0, need - out, 0).clip(0)
        if left.max() < .02 * MM:
            break
        r = int(np.ceil((left.max() / SLOPE + flat) / step)) + 1
        y, x = np.mgrid[-r:r + 1, -r:r + 1]
        out += gaussian_filter(np.maximum(grey_dilation(left, structure=-SLOPE * np.maximum(step * np.hypot(x, y) - flat, 0)), 0), 1 * MM / step)
    return out


def heights(low, up, pair, axes):
    """the grid over which both lie, and there the four faces from low to high"""
    a, b = (s.q if s is up or 'only' not in pair else s.q[pair['only'](s.q @ axes)] for s in (low, up))
    lo, hi = np.maximum(a.min(0), b.min(0))[:2] - 15 * MM, np.minimum(a.max(0), b.max(0))[:2] + 15 * MM
    n = np.ceil((hi - lo) / STEP).astype(int) + 1
    at = np.stack(np.meshgrid(lo[0] + STEP * np.arange(n[0]), lo[1] + STEP * np.arange(n[1]), indexing='ij'), -1)
    F = [h.reshape(n) for s in (low, up) for h in s.faces(at.reshape(-1, 2))]
    if 'only' in pair:
        F[1][~pair['only'](np.dstack([at, F[1]]).reshape(-1, 3) @ axes).reshape(n)] = np.nan
    return lo, F


def lay(P, pair, side, level, check):
    """moves the points of the two parts of one level; returns how deep they stood in each other"""
    way = np.array(pair['way']) * ([1, 1, 1] if side == 'r' else [-1, 1, 1])
    axes, ids = axes_of(way), [f'{pair[k]}_{side}' for k in ('lower', 'upper')]
    p = [P[i]['POSITION'].astype(float) for i in ids]
    was = None
    for n in range(12):
        low, up = (Sheet(x, P[i]['indices'], axes) for x, i in zip(p, ids))
        lo, (b0, f1, s0, s1) = heights(low, up, pair, axes)
        close = np.nan_to_num(f1 - s0, nan=-1)
        if was is None:
            was = close.max()
        if check or close.max() < (GAP[level] / 6 if n else FAIL[level]):
            break
        k = close > -GAP[level]
        need = [np.zeros_like(b0) for _ in range(4)]                # lower face, upper face of the one, of the other: how far down, or up
        if pair['whole']:
            need[0][k] = need[1][k] = close[k] + GAP[level]
        else:
            t, u, room = f1[k] - b0[k], s1[k] - s0[k], s1[k] - b0[k] - GAP[level]
            r = np.clip(room / np.maximum(t + u, 1e-9), LEAST, 1)
            more = np.maximum((t + u) * r - room, 0) / 2             # (too little room for both: into the bone behind each)
            need[0][k], need[1][k] = more, t * (1 - r) + more
            need[2][k], need[3][k] = u * (1 - r) + more, more
        for j, (s, sign) in enumerate(((low, -1), (up, 1))):
            a, b = (spread(x, .5 * n * MM) if x.any() else x for x in need[2 * j:2 * j + 2])
            at = ((s.q[:, :2] - lo) / STEP).T
            x, y = s.faces(s.q[:, :2])
            h = np.nan_to_num(np.clip((s.q[:, 2] - x) / np.maximum(y - x, 1e-9), 0, 1), nan=.5)
            go = (1 - h) * map_coordinates(a, at, order=1) + h * map_coordinates(b, at, order=1)
            p[j] = p[j] + sign * go[:, None] * axes[2]
    return was, dict(zip(ids, p))


def turned(d, new):
    """the points at their new places; both kinds of normals turn as the surface under them turned"""
    B, f, old = turn.B, d['indices'], d['POSITION'].astype(float)
    a, b = (B['vertex_normals'](v, f) for v in (old, new))
    for key, x, y in (('NORMAL', a[0], b[0]), ('_SNORMAL', B['shape_normals'](old, *a), B['shape_normals'](new, *b))):
        k = np.linalg.norm(y - x, axis=1) > 1e-6
        n = d[key].astype(float)
        n[k] += y[k] - x[k]
        n[k] /= np.linalg.norm(n[k], axis=1)[:, None]
        d[key] = n.astype(np.float32)
    d['POSITION'] = new.astype(np.float32)


def shaded(P, ids, region, level):
    """the shadows that muscles lay on each other are baked again; the normals and the tendon mark stay"""
    keep = {i: {k: P[i][k].copy() for k in ('NORMAL', '_SNORMAL', 'COLOR_0')} for i in ids}
    turn.bake(P, ids, region, level)
    for i in ids:
        P[i]['NORMAL'], P[i]['_SNORMAL'] = keep[i]['NORMAL'], keep[i]['_SNORMAL']
        P[i]['COLOR_0'][:, 3] = keep[i]['COLOR_0'][:, 3]


def pins(folder, moved):
    """landmark pins, painted spots and lines of the parts go with the point of the full level they sit on"""
    marks, n = S.Marks(folder), 0
    path = os.path.join(folder, 'baked_lines.json')
    lines = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'parts': []}
    for part, (was, now) in moved.items():
        tree = cKDTree(was)

        def to(q):
            q = np.array(q, float).reshape(-1, 3)
            return q + (now - was)[tree.query(q)[1]]

        def new(q):
            r = [round(float(c), 5) for c in to(q)[0]]
            return r if np.linalg.norm(np.array(r) - q) > .02 * MM else q
        for x in marks.pins:
            if x['part'] == part and 'p' in x:
                n += x['p'] != new(x['p'])
                x['p'] = new(x['p'])
        for k in marks.of(part):
            for x in marks.areas[k].get('a') or []:
                x[:3] = new(x[:3])
        for x in lines['parts']:
            if x['id'] == part and x['edges']:
                x['edges'] = np.round(to(x['edges']), 5).reshape(-1, 6).tolist()
    if n:
        marks.write()
        print(f'  {n} landmark pins moved')
    if lines['parts']:
        json.dump(lines, open(path, 'w'), separators=(',', ':'))


def main():
    check, bad = '--check' in sys.argv, 0
    for region in sorted({x['region'] for x in PAIRS}):
        folder, moved, files = os.path.join(ROOT, 'models', region), {}, {}
        for level in turn.LEVELS:
            path = os.path.join(folder, f'muscles_{level}.glb')
            j, b = turn.read_glb(path)
            P, new = turn.parts_of(j, b), {}
            for pair in (x for x in PAIRS if x['region'] == region):
                for side in pair['sides']:
                    deep, at = lay(P, pair, side, level, check)
                    bad += check and deep > FAIL[level]
                    print(f"{level:6s} {pair['lower'][7:]}_{side} x {pair['upper'][7:]}_{side}: {max(deep, 0) / MM:.2f} mm" + ('' if check else f" -> {max(lay({k: {**P[k], 'POSITION': v} for k, v in at.items()}, pair, side, level, True)[0], 0) / MM:.2f}"))
                    for k, v in at.items():
                        go = np.linalg.norm(v - P[k]['POSITION'], axis=1).max()
                        if go > 1e-6:
                            print(f'         {k[7:]} moves by up to {go / MM:.1f} mm')
                            if level == 'full':
                                moved[k] = P[k]['POSITION'].astype(float), v
                            turned(P[k], v)
                            new[k] = P[k]
            if new:
                shaded(P, sorted(new), region, level)
                turn.write_glb(path, j, b, new)
            files[level] = dict(parts=P, new=set(new), path=path)
        if moved:
            pins(folder, moved)
        if any(x['new'] for x in files.values()):
            S.enter(folder, files, {})
    if check:
        print('BESIDE:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
