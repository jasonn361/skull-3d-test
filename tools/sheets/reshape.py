"""Changes the shape of a part whose points carry values (normals, colours, the tendon mark, painted areas):
    bent    cuts the edges that a map would bend, then moves the points: the surface follows the map
    evened  takes the small wrinkles out of what was moved
    unfolded takes out its sharp folds
    flipped joins the same points to rounder triangles
    thinned leaves out points that the shape does without, so that the part has about as many triangles as before
    reshaped does all this to a part, change to a part of a level's file with what is painted on it
A point that is left keeps its values; one that is added has the mean of the two ends of its edge."""
import heapq

import numpy as np

import turn
from intersections import field_of_mark, region_from_field
from wrap import MM, unit

UNIT = ('NORMAL', '_SNORMAL')


def between(x, y, key):
    """the values half way between two points (whole numbers stay whole, directions stay of length 1)"""
    m = (x.astype(float) + y) / 2; return (unit(m) if key in UNIT else np.rint(m) if x.dtype.kind in 'ui' else m).astype(x.dtype)


def edges(f):
    e, at = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0, return_inverse=True); return e, at.ravel().reshape(3, -1).T


def cut(f, mid, p):
    """the triangles after some edges got a middle point (mid: its number for each side of each triangle, -1 none)"""
    T = []; l = lambda a, b: ((p[a] - p[b]) ** 2).sum()   # noqa: E731
    for (a, b, c), (x, y, z) in zip(f.tolist(), mid.tolist()):
        for _ in range(3):                                  # turned until the cut sides come first
            if x >= 0 and (y >= 0 or z < 0):
                break
            a, b, c, x, y, z = b, c, a, y, z, x
        if x < 0:
            T.append((a, b, c))
        elif y < 0:
            T += [(a, x, c), (x, b, c)]
        elif z < 0:
            T += [(x, b, y), *(((a, x, y), (a, y, c)) if l(a, y) <= l(x, c) else ((a, x, c), (x, y, c)))]
        else:
            T += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
    return np.array(T, np.int64)


def bent(d, to, tol, rounds=7):
    """d with the points moved by the map `to`; an edge whose middle would leave the straight line between its moved ends by
    more than tol is cut in half first. Returns the part and where its points came from"""
    d = {**d, 'POSITION': d['POSITION'].astype(float)}; new = to(d['POSITION'])
    for _ in range(rounds):
        f, v = d['indices'], d['POSITION']; e, side = edges(f); i, j = e.T; m = to((v[i] + v[j]) / 2); c = (np.linalg.norm(m - (new[i] + new[j]) / 2, axis=1) > tol) & (np.linalg.norm(new[i] - new[j], axis=1) > 4 * tol)
        if not c.any():
            break
        at = np.full(len(e), -1); at[c] = len(v) + np.arange(c.sum()); d = {k: x if k == 'indices' else np.concatenate([x, between(x[i[c]], x[j[c]], k)]) for k, x in d.items()}; new = np.concatenate([new, m[c]]); d['indices'] = cut(f, at[side], new)
    was = d['POSITION']; return {**d, 'POSITION': new}, was


def evened(p, f, weight, most, rounds=5, hold=None):
    """points moved towards the middle of their neighbours and back (so that nothing shrinks), as far as weight (0..1) says
    and by no more than `most`"""
    e = edges(f)[0]; w = weight[:, None]; was = p
    for _ in range(rounds):
        for step in (.5, -.52):
            l = 1 / np.maximum(np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1), .2 * MM); n = np.bincount(e.ravel(), np.repeat(l, 2), len(p)); s = np.zeros_like(p); np.add.at(s, e[:, 0], p[e[:, 1]] * l[:, None]); np.add.at(s, e[:, 1], p[e[:, 0]] * l[:, None]); p = p + step * w * (s / np.maximum(n, 1e-9)[:, None] - p)
        d = p - was; far = np.linalg.norm(d, axis=1); p = was + d * (np.minimum(far, most) / np.maximum(far, 1e-12))[:, None]
        if hold:
            p = hold(p)
    return p


def unfolded(p, f, free, most, sharp=65, rounds=60, hold=None):
    """points moved to the middle of their neighbours where the surface folds by more than `sharp` degrees, until it does not
    any more (the app draws an ink line along a sharp fold), by no more than `most` and only where `free` says so"""
    e, side = edges(f); n = len(p); was = p; two = np.bincount(side.ravel(), minlength=len(e)) == 2; at = np.argsort(side.ravel(), kind='stable') // 3; first = np.cumsum(np.bincount(side.ravel(), minlength=len(e))) - np.bincount(side.ravel(), minlength=len(e)); i, j = at[first[two]], at[first[two] + 1]; ends = e[two]; count = np.bincount(e.ravel(), minlength=n)
    for _ in range(rounds):
        fn = unit(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])); fold = ((fn[i] * fn[j]).sum(1) < np.cos(np.radians(sharp))) & free[ends].any(1)
        if not fold.any():
            break
        w = np.zeros(n); w[ends[fold]] = 1; r = w.copy(); np.maximum.at(r, e[:, 0], .5 * w[e[:, 1]]); np.maximum.at(r, e[:, 1], .5 * w[e[:, 0]]); r *= free
        s = np.zeros_like(p); np.add.at(s, e[:, 0], p[e[:, 1]]); np.add.at(s, e[:, 1], p[e[:, 0]]); p = p + .6 * r[:, None] * (s / count[:, None] - p); d = p - was; far = np.linalg.norm(d, axis=1); p = was + d * (np.minimum(far, most) / np.maximum(far, 1e-12))[:, None]
        if hold:
            p = hold(p)
    return p


def flipped(p, f, free, most, rounds=40):
    """the edge between two triangles turned to their other two corners where that makes them rounder (Delaunay) and moves the
    surface by no more than `most`: a face that was drawn out in one direction is left with slivers that lean to all sides,
    though all their corners lie on it"""
    f = f.copy(); turned = lambda a, b, c: np.cross(p[b] - p[a], p[c] - p[a]); size = lambda x: np.linalg.norm(x, axis=1)   # noqa: E731
    at = lambda a, b, c: np.arctan2(size(turned(a, b, c)), ((p[b] - p[a]) * (p[c] - p[a])).sum(1))   # noqa: E731
    for _ in range(rounds):
        e, side = edges(f); n = np.bincount(side.ravel(), minlength=len(e)); o = np.argsort(side.ravel(), kind='stable'); first = (np.cumsum(n) - n)[n == 2]; (s, x), (t, y) = (np.divmod(o[first + q], 3) for q in (0, 1))
        i, j, k, l = f[s, x], f[s, (x + 1) % 3], f[s, (x + 2) % 3], f[t, (y + 2) % 3]; way = turned(i, j, k) + turned(j, i, l); a, b = turned(i, l, k), turned(l, j, k); up = np.cross(p[j] - p[i], p[l] - p[k])
        gain = at(k, i, j) + at(l, j, i) - np.pi; there = np.isin(np.minimum(k, l) * len(p) + np.maximum(k, l), e[:, 0] * len(p) + e[:, 1])
        c = np.nonzero((gain > .02) & (f[t, y] == j) & (k != l) & ~there & free[np.stack([i, j, k, l])].all(0) & ((a * way).sum(1) > .5 * size(a) * size(way)) & ((b * way).sum(1) > .5 * size(b) * size(way)) & (np.abs(((p[k] - p[i]) * up).sum(1)) < most * size(up)))[0]
        used, made, some = np.zeros(len(f), bool), set(), False
        for q in c[np.argsort(-gain[c], kind='stable')]:
            new = (min(k[q], l[q]), max(k[q], l[q]))
            if not used[s[q]] and not used[t[q]] and new not in made:
                f[s[q]], f[t[q]] = (i[q], l[q], k[q]), (l[q], j[q], k[q]); used[s[q]] = used[t[q]] = some = True; made.add(new)
        if not some:
            break
    return f


def thinned(d, free, tol, longest, was=None):
    """leaves out points where `free` says so, as long as the surface stays within tol of where it was: always the point
    whose loss changes it least. What is left keeps its place and values. Returns the part and which points were kept"""
    p, f = d['POSITION'].astype(float), d['indices'].copy(); n = len(p); fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); area = np.linalg.norm(fn, axis=1); fn = fn / np.maximum(area, 1e-18)[:, None]
    P = np.concatenate([fn, -(fn * p[f[:, 0]]).sum(1)[:, None]], 1); Q = np.zeros((n, 4, 4)); W = np.zeros(n)
    for k in range(3):
        np.add.at(Q, f[:, k], area[:, None, None] * P[:, :, None] * P[:, None, :]); np.add.at(W, f[:, k], area)
    T = [set(x) for x in f.tolist()]; F = f.tolist(); at = [set() for _ in range(n)]
    for i, t in enumerate(F):
        for x in t:
            at[x].add(i)
    e, side = edges(f); lone = np.bincount(side.ravel(), minlength=len(e)) != 2; free = free.copy(); free[np.unique(e[lone])] = False      # the rim of an open part stays
    def cost(a, b):
        h = np.r_[p[b], 1.]; return max(float(h @ (Q[a] + Q[b]) @ h) / (W[a] + W[b]), 0.) ** .5
    near = lambda a: {x for i in at[a] for x in F[i]} - {a}   # noqa: E731
    heap = [(cost(a, b), a, b, 0) for x, y in e.tolist() for a, b in ((x, y), (y, x)) if free[a]]; heapq.heapify(heap); age = np.zeros(n, int); gone = np.zeros(n, bool)
    def fits(a, b):
        A, B = near(a), near(b); shared = at[a] & at[b]
        if len(shared) != 2 or len(A & B) != 2:
            return False
        for i in at[a] - shared:
            t = F[i]; q = [p[b] if x == a else p[x] for x in t]; o = np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]]); m = np.cross(q[1] - q[0], q[2] - q[0]); lo, lm = np.linalg.norm(o), np.linalg.norm(m); s = [np.linalg.norm(q[k] - q[k - 1]) for k in range(3)]
            if lm < 1e-12 or max(s) > longest or (lo > 1e-12 and o @ m < .7 * lo * lm) or lm < .12 * max(s) ** 2 and lm / max(s) ** 2 < .8 * lo / max(max(np.linalg.norm(p[t[k]] - p[t[k - 1]]) for k in range(3)) ** 2, 1e-18):
                return False
        return True
    while heap:
        c, a, b, when = heapq.heappop(heap)
        if c > tol:
            break
        if gone[a] or gone[b] or when != age[a] + age[b] or not fits(a, b):
            continue
        for i in list(at[a]):
            if b in F[i]:
                for x in F[i]:
                    at[x].discard(i)
                F[i] = None
            else:
                F[i] = [b if x == a else x for x in F[i]]; at[b].add(i)
        gone[a] = True; Q[b] += Q[a]; W[b] += W[a]; age[b] += 1
        for x in near(b):
            for s, t in ((x, b), (b, x)):
                if free[s]:
                    heapq.heappush(heap, (cost(s, t), s, t, age[s] + age[t]))
    keep = np.nonzero(~gone)[0]; to = np.full(n, -1); to[keep] = np.arange(len(keep)); return {k: to[np.array([t for t in F if t])] if k == 'indices' else x[keep] for k, x in d.items()}, keep


def reshaped(d, to, fine, hold, rim, mark=None, still=None, laid=None):
    """a part (and the fields that stand with its points) moved by the map `to`, evened, unfolded, flipped and thinned: the part, and
    where its points came from. fine: how far an edge may leave the bent face, how far a left out point may, the longest edge, how
    much a wrinkle may be flattened. hold(p, was, far): the points where they may lie. rim(p): the edges that are meant to be sharp.
    mark(d): its colours. still(was): points that stay where the map puts them, every one (a thin tendon). laid(p): points that the
    map has put on an even face"""
    tol, out, longest, flat = fine; d, was = bent(d, to, tol); far = np.linalg.norm(d['POSITION'] - was, axis=1); none = np.zeros(len(was), bool)
    if mark:
        d['COLOR_0'] = mark(d)
    stay = lambda p: hold(p, was, far); left = none if still is None else still(was); free = (far > .05 * MM) & ~left; even = none if laid is None else laid(d['POSITION'])   # noqa: E731
    v = evened(d['POSITION'], d['indices'], np.clip(far / (4 * MM), 0, 1) * .8 * ~(left | even), flat, hold=stay); d['indices'] = f = flipped(v, d['indices'], even, 1.5 * tol); d['POSITION'] = unfolded(v, f, free & ~rim(v), 4 * MM, hold=stay)
    d, keep = thinned(d, free, out, longest); d['indices'] = flipped(d['POSITION'], d['indices'], even[keep], 1.5 * tol); return d, was[keep]


def change(F, marks, pid, lv, how):
    """a part of a level's file (build.Level) with what is painted on it (build.Marks) as how(d) makes it: its normals turn as its
    surface turns, and `was` says where each point came from"""
    d = F['parts'][pid]; n = len(d['indices']); M = {'v': d['POSITION'].astype(float), 'f': d['indices']}; area = {k: field_of_mark(M, marks.areas[k][lv]) for k in marks.of(pid) if lv in marks.areas[k]}; B = turn.B
    d, was = how({**d, **area}); v = d['POSITION']; a, b = (B['vertex_normals'](x, d['indices']) for x in (was, v))
    e = edges(d['indices'])[0]; l = [np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1) + 1e-6 for x in (was, v)]; own = np.bincount(e.ravel(), np.repeat(np.abs(np.log(l[1] / l[0])), 2), len(v)) / np.maximum(np.bincount(e.ravel(), minlength=len(v)), 1); own = np.clip((own - .25) / .5, 0, 1)[:, None]      # (where the surface was drawn out it has its own normals)
    for key, x, y in (('NORMAL', a[0], b[0]), ('_SNORMAL', B['shape_normals'](was, *a), B['shape_normals'](v, *b))):
        d[key] = np.where((np.linalg.norm(y - x, axis=1) > 1e-6)[:, None], unit(unit(d[key] + y - x) * (1 - own) + y * own), d[key]).astype(np.float32)
    area = {k: d.pop(k) for k in area}; d['POSITION'] = v.astype(np.float32); F['parts'][pid] = d; F['was'][pid] = was; F['new'].add(pid); F.setdefault('shade', {})[pid] = {**{k: d[k] for k in ('NORMAL', '_SNORMAL')}, 'was': v, 'cap': 0}
    print(f'{lv:6} {pid[7:-2]:34} moved by up to {np.linalg.norm(v - was, axis=1).max() * 1e3:.1f} mm, {n} -> {len(d["indices"])} triangles')
    for k, w in area.items():
        reg = region_from_field({'v': v, 'f': d['indices']}, w) if (w < 0).any() else None
        if reg:
            marks.areas[k][lv] = reg
        else:
            marks.areas[k].pop(lv, None)
