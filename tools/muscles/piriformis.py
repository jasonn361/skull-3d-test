"""The piriformis lies in front of the sacrospinous ligament, leaves the pelvis over its upper border, and leaves an opening above it (2026-12-28).

The source's muscle hung with its lower hind edge through the ligament, up to 5.8 mm deep, and closed the gap below it. VTT (p. 101) lets it
arise from the pelvic face of the sacrum and from that ligament; it leaves through the greater sciatic foramen, whose lower border the
ligament is, and the sciatic, pudendal and inferior gluteal nerves and vessels leave between the two (Gray; en.wikipedia.org Greater
sciatic foramen).

Its upper border lay against the hip bone all along the top of the greater sciatic notch. The superior gluteal vessels and nerve leave there,
between the notch and the muscle (the same sources), so that border goes down a little.

    python tools/muscles/piriformis.py            lays it so, all three levels (what lies well stays untouched: it can run at any time)
    python tools/muscles/piriformis.py --check    -> PIRIFORMIS: PASS|FAIL

How: under the notch its upper border goes down by DROP, which fades out along its way and downwards; a sharp fin that the source had there,
hidden while the border lay against the bone, is taken off (Fins). At the exit its lower border goes up by LIFT, which fades out over the
lower part of the muscle and along its way. Where its hind face still stands behind the front of the ligament it comes forwards, and the
front face only as far as the muscle would get too thin (LEAST); that fades out over the surface around. The long triangles that bend are
cut first (LONG); the painted ends keep their borders. Its origin on the sacrum, all of it beside x -75 mm and its tendon stay where they
are; landmark pins and spots go along. After any rebuild of this muscle or of the ligament, on the finished models, after apart.py (needs
numpy, scipy, trimesh, embreex); then the curved borders of its ends (tools/landmark_levels/curves.py) and the nerves and vessels that
leave above and below it."""
import json
import os
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, grey_opening, map_coordinates, maximum_filter

import apart as AP
import beside as BS

MM, STEP = BS.MM, .8 * BS.MM                                       # the grid it is seen on
REGION, ME, LIG = 'lower_limb_muscles', 'muscle.piriformis_r', 'lig.sacrospinous_r'
START = np.array([-30, 898, -62]) * MM                              # on its way, where it leaves the sacrum; WAY goes to the trochanter
WAY = AP.unit(np.array([-95., -32, 40]))
UP = AP.unit(np.array([0, 1., 0]) - WAY * WAY[1])
FRONT = np.cross(WAY, UP)
FRONT *= np.sign(FRONT[2])
AXES = np.stack([WAY, UP, FRONT])
LIFT, HIGH = 5.5 * MM, 26 * MM                                      # so far its lower border goes up; so high above it nothing moves any more
ALONG = np.array([1, 15, 25, 48]) * MM                              # from the sacrum: no lift, all of it, all of it, no lift
GAP = {'full': .3 * MM, 'medium': -.2 * MM, 'low': -.5 * MM}        # between muscle and ligament (a sheet 1.2 mm thick: on the lighter models it may touch)
FAIL = {'full': .1 * MM, 'medium': .4 * MM, 'low': .7 * MM}         # deeper in the ligament than this: --check fails
FLAT, SLOPE = 1.5 * MM, .35                                         # the change begins to fade so far off, and so fast
LONG = {'full': 7 * MM, 'medium': 12 * MM, 'low': 18 * MM}          # no longer edges where it bends
LEAST = .55                                                         # it keeps this share of its thickness
DROP, DEEP = 4.0 * MM, 26 * MM                                      # so far its upper border goes down; so deep below it nothing moves any more
UNDER = np.array([5, 18, 29, 46]) * MM                              # from the sacrum: no drop, all of it, all of it, no drop
OPEN = {'full': 2.8 * MM, 'medium': 2.3 * MM, 'low': 1.6 * MM}      # the least room between it and the notch (the vessels are 2 mm thick)
NARROW, LOW, RIM = 2.4 * MM, .4 * MM, 3 * MM                        # what is narrower than twice the first on its upper face, and higher than the second, is a fin; near its border only
BONE = 'hip_bone_r'


def smooth(t):
    return (1 - np.cos(np.pi * np.clip(t, 0, 1))) / 2


def border(q, f, upper=False):
    """the height of its lower or its upper border at each station, as a function"""
    s = BS.Sheet(q, f, np.stack([AXES[0], AXES[2], AXES[1]]))
    a, u = (np.arange(s.q[:, k].min(), s.q[:, k].max(), STEP) for k in (0, 1))
    h = s.faces(np.stack(np.meshgrid(a, u, indexing='ij'), -1).reshape(-1, 2))[int(upper)].reshape(len(a), len(u))
    k = np.isfinite(h).any(1)
    return lambda x: np.interp(x, a[k], (np.nanmax if upper else np.nanmin)(h[k], axis=1))


def lift(p, low):
    """how far its lower border goes up at the exit from the pelvis, and what lies above it with it"""
    a, h, _ = ((p - START) @ AXES.T).T
    go = smooth((a - ALONG[0]) / (ALONG[1] - ALONG[0])) * smooth((ALONG[3] - a) / (ALONG[3] - ALONG[2]))
    return LIFT * go * smooth(1 - (h - low(a)) / HIGH)


def drop(p, top, fins):
    """how far its upper border goes down under the notch, and what lies below it with it"""
    a, h, _ = ((p - START) @ AXES.T).T
    far = smooth((UNDER[3] - a) / (UNDER[3] - UNDER[2]))
    down = DROP * smooth((a - UNDER[0]) / (UNDER[1] - UNDER[0])) * smooth(1 - (top(a) - h) / DEEP)
    return far * (down + smooth((a - 2 * UNDER[0]) / NARROW) * smooth(2 - (top(a) - h) / RIM) * fins.over(p))


class Fins:
    """its upper face, and the narrow crests that stand out of it"""
    def __init__(self, q, f):
        s = BS.Sheet(q, f, Notch.ACROSS)
        self.lo, hi = s.q.min(0)[:2] - 2 * STEP, s.q.max(0)[:2] + 2 * STEP
        at = np.stack(np.meshgrid(*(np.arange(self.lo[k], hi[k], STEP) for k in (0, 1)), indexing='ij'), -1)
        h = s.faces(at.reshape(-1, 2))[1].reshape(at.shape[:2])
        h = h[tuple(distance_transform_edt(np.isnan(h), return_distances=False, return_indices=True))]
        r = np.arange(-NARROW, NARROW + STEP / 2, STEP)
        self.face = grey_opening(h, footprint=np.hypot(r[:, None], r) <= NARROW)
        self.high = maximum_filter(np.where(h - self.face > LOW, h - self.face, 0), 3)      # (its edge lies between the places looked at)

    def over(self, p):
        """how far a point of a crest stands above that"""
        q = (p - START) @ Notch.ACROSS.T
        face, high = (map_coordinates(x, ((q[:, :2] - self.lo) / STEP).T, order=1, mode='nearest') for x in (self.face, self.high))
        return np.minimum((q[:, 2] - face).clip(0), high)


class Notch:
    """the under side of the hip bone above it"""
    ACROSS = np.stack([AXES[0], AXES[2], AXES[1]])

    def __init__(self, bone):
        q, f = (bone['POSITION'].astype(float) - START) @ self.ACROSS.T, bone['indices']
        t = q[f]
        m = t.mean(1)
        down = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] * np.linalg.det(self.ACROSS) < 0
        near = (m[:, 0] > -10 * MM) & (m[:, 0] < 70 * MM) & (np.abs(m[:, 1]) < 40 * MM) & (m[:, 2] > 15 * MM)
        self.roof = BS.Sheet(bone['POSITION'].astype(float) - START, f[down & near], self.ACROSS)

    def room(self, d):
        """the least height between it and the notch where the vessels pass"""
        s = BS.Sheet(d['POSITION'].astype(float) - START, d['indices'], self.ACROSS)
        at = np.stack(np.meshgrid(np.arange(UNDER[1], UNDER[2], STEP), np.arange(s.q[:, 1].min(), s.q[:, 1].max(), STEP), indexing='ij'), -1)
        return np.nanmin(self.roof.faces(at.reshape(-1, 2))[0] - s.faces(at.reshape(-1, 2))[1])


class Wall:
    """the front of the ligament as the muscle sees it, and how far the muscle gives way before it (worked out on the full models)"""
    def __init__(self, lig, p, f):
        g = self.of(lig)
        self.lo, hi = g.q.min(0)[:2] - 25 * MM, g.q.max(0)[:2] + 25 * MM
        n = np.ceil((hi - self.lo) / STEP).astype(int) + 1
        at = np.stack(np.meshgrid(*(self.lo[k] + STEP * np.arange(n[k]) for k in (0, 1)), indexing='ij'), -1).reshape(-1, 2)
        hind, front = (x.reshape(n) for x in BS.Sheet(p - START, f, AXES).faces(at))
        need = np.nan_to_num(g.faces(at)[1].reshape(n) + GAP['full'] - hind).clip(0)
        self.hind = BS.spread(need, FLAT, STEP)                     # its hind face, and its front where it would get too thin
        self.front = np.minimum(BS.spread((self.hind - (1 - LEAST) * np.nan_to_num(front - hind)).clip(0), 0, STEP), self.hind)

    @staticmethod
    def of(lig):
        return BS.Sheet(lig['POSITION'].astype(float) - START, lig['indices'], AXES)

    def go(self, p, f):
        """how far each point comes forwards"""
        s = BS.Sheet(p - START, f, AXES)
        x, y = s.faces(s.q[:, :2])
        h = np.nan_to_num(np.clip((s.q[:, 2] - x) / np.maximum(y - x, 1e-9), 0, 1), nan=.5)      # its place between hind face and front
        k = ((s.q[:, :2] - self.lo) / STEP).T
        return (1 - h) * map_coordinates(self.hind, k, order=1) + h * map_coordinates(self.front, k, order=1)


def finer(d, move, front, level):
    """the long triangles that bend are cut: those of its borders, and those that reach behind the ligament's front"""
    for _ in range(5):
        b = AP.body_of(d)
        T, x, _ = b.spots(np.arange(len(b.f)), 1 * MM)
        up = move(x)
        x = (x - START) @ AXES.T
        x[:, 1] += up
        e = AP.edges(b.f[np.unique(T[(np.abs(up) > DROP / 3) | (front is not None and np.nan_to_num(front.faces(x[:, :2])[1] - x[:, 2]) > 0)])])[0]
        e = e[np.linalg.norm(b.q[e[:, 0]] - b.q[e[:, 1]], axis=1) > LONG[level]]
        if not len(e):
            break
        d = AP.cut(d, b, {tuple(x): .5 for x in e.tolist()})
    return d


def pushed(p, f, wall, lig, level):
    """in front of the ligament wherever that reaches"""
    _, first, inv = np.unique(np.round(p, 6), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    q, t = p[first], inv[f]
    go = np.zeros(len(q))
    np.maximum.at(go, inv, wall.go(p, f))
    b = AP.Body(p, f)
    T, x, _ = b.spots(np.arange(len(f)), .7 * MM)                   # what is left where a triangle reaches over the ligament's border
    w = weights(x, b.q[b.f][T])
    x = (x - START) @ AXES.T
    front = wall.of(lig).faces(x[:, :2])[1] + GAP[level]
    k = np.isfinite(front)
    T, w, short = t[T[k]], w[k], (front - x[:, 2])[k]
    far = np.linalg.norm(q[:, None] - q[None], axis=2)
    for _ in range(60):
        left = short - (w * go[T]).sum(1)
        if left.max() < .03 * MM:
            break
        more = np.zeros(len(q))
        for i in range(3):
            np.maximum.at(more, T[:, i], (left.clip(0) * w[:, i] / (w ** 2).sum(1)))
        go += (more[None] - SLOPE * far).max(1).clip(0)
    return p + go[inv][:, None] * FRONT


def weights(x, t):
    """where the points lie in their triangles"""
    a, b, c = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], x - t[:, 0]
    aa, ab, bb, ca, cb = ((u * v).sum(1) for u, v in ((a, a), (a, b), (b, b), (c, a), (c, b)))
    d = np.maximum(aa * bb - ab * ab, 1e-30)
    v, w = (bb * ca - ab * cb) / d, (aa * cb - ab * ca) / d
    return np.stack([1 - v - w, v, w], 1)


def models(level):
    """the muscles' file and its parts, the ligament, the hip bone"""
    path = os.path.join(BS.ROOT, 'models', REGION, f'muscles_{level}.glb')
    j, b = BS.turn.read_glb(path)
    lig = BS.turn.parts_of(*BS.turn.read_glb(os.path.join(BS.ROOT, 'models', 'pelvis_ligaments', f'ligaments_{level}.glb')))[LIG]
    bone = BS.turn.parts_of(*BS.turn.read_glb(os.path.join(BS.ROOT, 'models', 'pelvis', f'pelvis_{level}.glb')))[BONE]
    return path, j, b, BS.turn.parts_of(j, b), lig, Notch(bone)


def deep(d, lig, level):
    return AP.depth(AP.body_of(d), AP.body_of(lig), 'full' if level == 'full' else 'medium')[0] * MM


def noted(files):
    """the state apart.py keeps of the pairs with this muscle: it did not move where they meet"""
    with open(AP.DONE, encoding='utf-8') as f:
        done = json.load(f)
    for level in AP.LEVELS:
        P, D = files[level]['parts'], done[REGION][level]
        for name in D:
            ids = [f'muscle.{x}_r' for x in name.split(' x ')]
            if ME in ids:
                far = AP.depth(*(AP.body_of(P[i]) for i in ids), level)[0]
                if far > D[name][2] + .05:
                    raise SystemExit(f'{name}, {level}: {far:.2f} mm in each other, {D[name][2]} before')
                D[name] = [*(AP.stamp(P[i]) for i in ids), D[name][2]]
    AP.keep(done)


def main():
    check, bad, files, first = '--check' in sys.argv, 0, {}, {}
    M = {x: models(x) for x in BS.turn.LEVELS}
    folder = os.path.join(BS.ROOT, 'models', REGION)
    marks, full, wall = BS.S.Marks(folder), M['full'][3][ME], None
    low, top = (border(full['POSITION'].astype(float) - START, full['indices'], x) for x in (False, True))
    fins = Fins(full['POSITION'].astype(float) - START, full['indices'])
    for level, (path, j, b, P, lig, notch) in M.items():
        d = P[ME]
        far, room = deep(d, lig, level), notch.room(d)
        behind, shut = far > FAIL[level], room < OPEN[level]
        bad += behind + shut
        files[level] = dict(parts=P, new=set(), path=path)
        if check or not (behind or shut):
            print(f'{level:6s} {far / MM:.2f} mm in the ligament, {room / MM:.2f} mm of room under the notch')
            continue
        d = dict(d, _was=d['POSITION'].astype(float), parent=np.arange(len(d['indices'])))
        painted = AP.carried(marks, ME, level, d)
        first[level] = dict(d)
        move = lambda p: (lift(p, low) if behind else 0) - (drop(p, top, fins) if shut else 0)      # noqa: E731
        d = finer(d, move, Wall.of(lig) if behind else None, level)
        p = d['_was'] + move(d['_was'])[:, None] * UP
        if behind:
            wall = wall or Wall(lig, p, d['indices'])
            p = pushed(p, d['indices'], wall, lig, level)
        d['POSITION'] = np.where((np.linalg.norm(p - d['_was'], axis=1) < .01 * MM)[:, None], d['_was'], p).astype(np.float32)
        AP.looks(d, level)
        if len(d['indices']) > len(first[level]['indices']):
            AP.painted(marks, level, d, painted)
        P[ME] = d
        AP.shaded(P, [ME], REGION, level)
        go = np.linalg.norm(p - d['_was'], axis=1)
        x = p[go > .05 * MM, 0] / MM
        print(f"{level:6s} {far / MM:.2f} -> {deep(d, lig, level) / MM:.2f} mm in the ligament, {room / MM:.2f} -> {notch.room(d) / MM:.2f} mm of room under the notch; moves by up to {go.max() / MM:.1f} mm, x {x.min():.0f} to {x.max():.0f}; triangles {len(first[level]['indices'])} -> {len(d['indices'])}")
        BS.turn.write_glb(path, j, b, {ME: d})
        files[level]['new'].add(ME)
    if check:
        print('PIRIFORMIS:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)
    if first:
        AP.pins(marks, {ME: files['full']['parts'][ME]}, {ME: first['full']})
        marks.write()
        BS.S.enter(folder, files, {})
        noted(files)


if __name__ == '__main__':
    main()
