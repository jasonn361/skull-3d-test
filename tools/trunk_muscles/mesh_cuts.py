"""Cuts through a part's triangles, for the tools that draw trunk muscles anew (belly_wall.py, lumbar_part.py). A part is a dict:
`indices` (its triangles) and arrays with one row per point (POSITION in mm, normals, marks); a new point takes the values between
those of the two ends of its edge."""
import numpy as np


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def split(d, g, near, zone=None, onto=False):
    """a part with its triangles split along g = 0 (g: mm, one value per point; a point within `near` of the line counts as on it):
    the part, and g at each of its points. zone (a test of points, mm): only there. onto: a point that counts as on the line is put on
    it, along the surface, so that the line runs straight"""
    P = d['POSITION']; F = np.asarray(d['indices']).reshape(-1, 3); here = np.ones(len(g), bool) if zone is None else zone(P); on = (np.abs(g) < near) & here
    if onto:
        up = np.zeros_like(P); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); size = np.linalg.norm(n, axis=1)                # the way g grows: of each triangle, then of the points
        way = sum(np.cross(n, P[F[:, (k + 2) % 3]] - P[F[:, (k + 1) % 3]]) * g[F[:, k], None] for k in range(3)) / np.maximum(size, 1e-9)[:, None]
        for k in range(3):
            np.add.at(up, F[:, k], way)
        all_ = np.zeros(len(P)); np.add.at(all_, F.ravel(), np.repeat(size, 3)); up /= np.maximum(all_, 1e-9)[:, None]; go = up * (-g / np.maximum((up ** 2).sum(1), 0.25))[:, None]
        d = {**d, 'POSITION': np.where(on[:, None], P + go * np.minimum(1, 1.5 * near / np.maximum(np.linalg.norm(go, axis=1), 1e-9))[:, None], P)}
    g = np.where(on, 0.0, g); s = np.sign(g).astype(int); n = len(g); made, share, out = {}, [], []; e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); e = e[s[e[:, 0]] * s[e[:, 1]] < 0]
    cut = set(map(tuple, e[np.ones(len(e), bool) if zone is None else zone((P[e[:, 0]] + P[e[:, 1]]) / 2)].tolist()))

    def between(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            made[key] = n + len(made); share.append(g[key[0]] / (g[key[0]] - g[key[1]]))
        return made[key]
    for t in F.tolist():
        across = [(a, b, c) for a, b, c in zip(t, t[1:] + t[:1], t[2:] + t[:2]) if s[a] * s[b] < 0]; those = [q for q in across if (min(q[:2]), max(q[:2])) in cut]
        if not those:
            out.append(t); continue
        if len(those) < len(across):                         # (at the rim of the zone: the line ends in this triangle)
            (a, b, c), = those; m = between(a, b); out += [[a, m, c], [m, b, c]]; continue
        over, under = [], []
        for a, b in zip(t, t[1:] + t[:1]):
            over += [a] if s[a] >= 0 else []; under += [a] if s[a] <= 0 else []
            if s[a] * s[b] < 0:
                m = between(a, b); over.append(m); under.append(m)
        out += [[q[0], q[i], q[i + 1]] for q in (over, under) for i in range(1, len(q) - 1)]
    pair, w = np.array(list(made) or np.zeros((0, 2)), int), np.array(share); new = {'indices': np.array(out)}
    for k, v in d.items():
        if k != 'indices':
            v = np.asarray(v, float); u = w[:, None]; v = np.concatenate([v, v[pair[:, 0]] * (1 - u) + v[pair[:, 1]] * u]) if len(pair) else v
            new[k] = unit(v) if 'NORMAL' in k else v
    return new, np.concatenate([g, np.zeros(len(pair))])


def finer(d, zone, length, longest=False):
    """a part whose edges inside the zone (a test of points, mm) are halved until none is longer than length; no cracks. longest: a
    triangle that is cut is always cut across its longest side too, so none gets thinner than it was and the halving ends at the rim of any zone"""
    d = dict(d)
    while True:
        P, F = d['POSITION'], d['indices']; e = np.sort(np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2), 1); E, at_ = np.unique(e, axis=0, return_inverse=True); at_ = at_.reshape(-1, 3)
        long = (np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) > length) & zone((P[E[:, 0]] + P[E[:, 1]]) / 2)
        if not long.any():
            return d
        if longest:
            size = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)[at_]; top = at_[np.arange(len(F)), size.argmax(1)]
            while True:
                more = top[long[at_].any(1) & ~long[top]]
                if not len(more):
                    break
                long[more] = True
        new = np.where(long, len(P) + np.cumsum(long) - 1, -1)[at_]; out = []
        for t, m in zip(F.tolist(), new.tolist()):
            n = sum(k >= 0 for k in m)
            while n and (m[0] < 0 or (n == 2 and m[1] < 0)):          # (turned until its halved edges come first)
                t, m = t[1:] + t[:1], m[1:] + m[:1]
            (a, b, c), (ab, bc, ca) = t, m
            out += [[t], [[a, ab, c], [ab, b, c]], [[ab, b, bc], [a, ab, bc], [a, bc, c]], [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]][n]
        half = E[long]; d = {k: (np.array(out) if k == 'indices' else np.concatenate([v, (v[half[:, 0]] + v[half[:, 1]]) / 2])) for k, v in d.items()}
        d['NORMAL'] = unit(d['NORMAL'])


def used_only(d):
    """points, triangles and normals without the points that nothing uses"""
    used = np.unique(d['indices']); to = np.full(len(d['POSITION']), -1); to[used] = np.arange(len(used)); return d['POSITION'][used], to[d['indices']], d['NORMAL'][used]
