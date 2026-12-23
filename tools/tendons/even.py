"""Pale tendons, step 3: the border between a muscle's belly and its tendon runs evenly.

The source marks whole triangles as tendon, so its border is a sawtooth as wide as those triangles (up to 10 mm on the big muscles).
Here the border is taken as rows of points on the part's own surface, and each row loses the waves shorter than about four of those
triangles. Longer waves, the row's place and with it the size of the tendon stay (all of them together: 3 % of the tendons' surface, 1 to
2 mm on the mean). A row that is even already (a border drawn from a textbook in manual.py, the tendon of the quadriceps) stays as it is.
EVEN.json keeps what the mark of every part looked like when it had been evened: such a part is left alone, a part whose mark was written
anew is evened again.
The other levels get the same border: their corner values are fitted so that the line which the shader draws through their larger
triangles crosses every edge where the border does.

    python3 -I tools/tendons/even.py [region ...] [--check] [--root DIR]     (default: every muscle region; numpy, scipy; half a minute)

Run it last, after apply.py, tools/sheets and whatever else writes a tendon mark. Only the alpha of COLOR_0 changes.
--check: writes nothing, names the parts whose border is still to be evened."""
import json
import os
import sys
import zlib

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'wrist'))
from glb_edit import Glb  # noqa: E402

REGIONS = ['lower_limb_muscles', 'upper_limb_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles', 'neck_muscles']
LEVELS = ('full', 'medium', 'low')
SOFT = 0.02       # as in apply.py: the mark runs from 0 to 1 over this distance each side of the border
STEP = 0.0007     # the border is worked on as points this far apart
TEETH = 1.4       # times the length of the triangles at the border: waves shorter than about four of them are teeth
LEAST, MOST = 0.003, 0.016
RAGGED = 1.2      # a row that would get shorter by less than this is even already
GAIN = 0.98       # a part whose rows all together would keep more than this of their length stays as it is
SPECK = 0.006     # an island of tendon or belly smaller than 1.5 squares of this size goes to what is round it
CRUMB = 0.02      # a piece of belly smaller than this share of the largest one is none: the source left it red at a tendon's end
SIDE = 0.008      # half of how far apart the two faces of a thin sheet count
FACE = 0.003      # the same when a place of another level of detail is looked for
SAME = 0.5        # how much the way along the border counts when the nearest point of it is looked for
# borders that manual.py draws as a smooth line on a narrow sheet: its two turns round the sheet's edges would count as teeth
SMOOTH = {'muscle.auricularis_superior'}


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1), 1e-12)[:, None]


class Surface:
    """a part's surface with every place once. of: the place of each vertex"""

    def __init__(self, V, T):
        u, i = np.unique(np.round(V * 1e6).astype(np.int64), axis=0, return_inverse=True)
        self.of = i.ravel()
        self.P = np.zeros((len(u), 3))
        self.P[self.of] = V
        T = self.of[T]
        self.T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        a, b, c = (self.P[self.T[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        s = np.maximum(np.linalg.norm(n, axis=1), 1e-14)
        self.N, self.area = n / s[:, None], s / 2
        self.n = unit(np.stack([np.bincount(self.T.ravel(), np.repeat(n[:, k], 3), len(u)) for k in range(3)], 1))
        self.edges = np.unique(np.sort(np.concatenate([self.T[:, [0, 1]], self.T[:, [1, 2]], self.T[:, [2, 0]]]), 1), axis=0)

    def crossed(self, g):
        """the triangles that the line g = 0 runs through"""
        s = g[self.T] > 0
        return s.any(1) & ~s.all(1)

    def pieces(self, g, side):
        """the pieces of tendon (side True) or belly (False): for every place the size in square metres of the one it belongs to as it
        shows, nought on the other side"""
        v = g[self.T]
        s = (v > 0) == side
        one = np.where((s.sum(1) == 2)[:, None], ~s, s).argmax(1)      # the corner that is alone on its side
        r = np.arange(len(v))
        a, b, c = v[r, one], v[r, (one + 1) % 3], v[r, (one + 2) % 3]
        cut = s.any(1) & ~s.all(1)
        tip = a * a / np.where(cut, (a - b) * (a - c), 1)
        shown = np.where(cut, np.where(s[r, one], tip, 1 - tip), s[:, 0]) * self.area
        own = (g > 0) == side
        e = self.edges[own[self.edges].all(1)]
        n, piece = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(self.P),) * 2), directed=False)
        some = s.any(1)
        return np.where(own, np.bincount(piece[self.T[r, s.argmax(1)]][some], shown[some], n)[piece], 0)

    def without_specks(self, g, least):
        """g with the pieces smaller than `least` given to the other side"""
        for side in (True, False):
            size = self.pieces(g, side)
            g = np.where(((g > 0) == side) & (size < least), -0.001 if side else 0.001, g)
        return g


def loops(S, g):
    """the line g = 0: its places on the surface's edges, with the surface's normal and the way to the tendon's side there; the two corners
    of each edge; and the rows (places one after the other, closed or open)"""
    q = S.crossed(g)
    T, s, N = S.T[q], g[S.T[q]] > 0, S.N[q]
    one = np.where((s.sum(1) == 2)[:, None], ~s, s).argmax(1)          # the corner that is alone on its side
    r = np.arange(len(T))
    k, a, b = T[r, one], T[r, (one + 1) % 3], T[r, (one + 2) % 3]
    ends = np.sort(np.concatenate([np.stack([k, a], 1), np.stack([k, b], 1)]), 1)
    ends, link = np.unique(ends, axis=0, return_inverse=True)
    link = link.reshape(2, -1).T
    x, y = ends.T
    P = S.P[x] + (S.P[y] - S.P[x]) * (g[x] / (g[x] - g[y]))[:, None]
    way = np.cross(N, P[link[:, 1]] - P[link[:, 0]])
    way *= np.where(((S.P[k] - P[link[:, 0]]) * way).sum(1) * np.where(g[k] > 0, 1, -1) < 0, -1, 1)[:, None]
    both = np.concatenate([link[:, 0], link[:, 1]])

    def mean(v):
        return unit(np.stack([np.bincount(both, np.tile(v[:, i], 2), len(P)) for i in range(3)], 1))
    at = [[] for _ in P]
    for i, (u, v) in enumerate(link.tolist()):
        at[u].append((i, v))
        at[v].append((i, u))
    done, rows = [False] * len(T), []
    for start in sorted(range(len(P)), key=lambda u: len(at[u]) != 1):     # (open rows from their ends)
        while True:
            row, u = [start], start
            while True:
                step = next(((i, v) for i, v in at[u] if not done[i]), None)
                if step is None:
                    break
                done[step[0]] = True
                u = step[1]
                row.append(u)
            if len(row) == 1:
                break
            closed = u == start
            rows.append((np.array(row[:-1] if closed else row), closed))
    return np.hstack([P, mean(N), mean(way)]), ends, rows


def along(X, closed):
    """the same row with its points (the first three columns) evenly spaced; its length"""
    if closed:
        X = np.concatenate([X, X[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X[:, :3], axis=0), axis=1))]
    n = max(8, int(round(s[-1] / STEP)))
    at = np.linspace(0, s[-1], n + (not closed), endpoint=not closed)
    return np.stack([np.interp(at, s, x) for x in X.T], 1), s[-1]


def calm(X, wave, length, closed):
    """X along the row without its waves shorter than about four times `wave`"""
    n = len(X)
    if not closed:                                         # (turned round its ends, so that they stay)
        X = np.concatenate([X, (2 * X[-1] - X[::-1])[1:-1]])
        rise = np.arange(len(X))[:, None] / len(X) * (X[-1] + X[1] - 2 * X[0])
        X, length = X - rise, length * 2
    k = np.fft.rfftfreq(len(X), length / len(X)) * 2 * np.pi * wave
    X = np.fft.irfft(np.fft.rfft(X, axis=0) * ((1 + k * k / 2) * np.exp(-k * k / 2))[:, None], len(X), axis=0)
    return X if closed else (X + rise)[:n]


def evened(X, length, closed, wave):
    """the row without its teeth"""
    for _ in range(3):                                     # (three times, as the teeth make the way along the row longer than it is)
        X, length = along(calm(X, min(wave, length / 8), length, closed), closed)
    return X


class Border:
    """the even border of a part. Called with places and normals: the signed distance to it, + on the tendon's side"""

    def __init__(self, S, d, wave, speck):
        """S: the full level, d: signed distance to the border as it was, wave: how far it is evened, speck: the least piece"""
        self.speck = speck
        nodes, ends, rows = loops(S, d)
        spot = np.zeros((len(nodes), 3))                   # where on which row: on a circle as long as the row
        for i, (row, closed) in enumerate(rows):
            P = nodes[row, :3]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            size = max((s[-1] + np.linalg.norm(P[0] - P[-1]) if closed else 2 * s[-1]) / (2 * np.pi), 1e-6)
            spot[row] = np.stack([np.cos(s / size) * size, np.sin(s / size) * size, np.full(len(s), i * 10.0)], 1)
        self.look(S, d, nodes, ends, spot)
        beside = cKDTree(np.hstack([self.P, self.n * SIDE]))
        old, new = [], []
        self.before = self.after = 0
        for row, closed in rows:
            X, before = along(np.hstack([nodes[row], spot[row]]), closed)
            Y, after = self.laid(evened(X, before, closed, wave), closed, beside)
            if before < RAGGED * after:                    # even already
                Y, after = self.laid(X, closed, beside)[0], before
            old.append(X[:, :3])
            new.append(Y)
            self.before += before
            self.after += after
        new = np.concatenate(new)
        self.line, self.way = new[:, :3], new[:, 6:9]
        self.tree = cKDTree(np.hstack([self.line, new[:, 3:6] * SIDE, new[:, 9:] * SAME]))
        # how far from each point of the even border places can have changed sides
        tree = cKDTree(self.line)
        far, i = tree.query(np.concatenate(old))
        self.reach = np.zeros(len(self.line))
        np.maximum.at(self.reach, i, far)
        near = tree.query(self.line, k=min(12, len(self.line)), distance_upper_bound=0.004)[1].reshape(len(self.line), -1).clip(max=len(self.line) - 1)
        for _ in range(2):                                 # (the same for the points a few mm to either side)
            self.reach = self.reach[near].max(1)
        self.reach += 0.002

    def look(self, S, d, nodes, ends, spot, near=0.0195, step=0.002):
        """the surface as points no more than `step` apart near the border: place, normal, distance to the border as it was, and the spot of
        that border which is the nearest one along the surface"""
        k = len(S.P) + np.arange(len(nodes))
        i, j = np.concatenate([S.edges[:, 0], ends[:, 0], ends[:, 1]]), np.concatenate([S.edges[:, 1], k, k])
        P = np.concatenate([S.P, nodes[:, :3]])
        way = coo_matrix((np.linalg.norm(P[i] - P[j], axis=1) + 1e-9, (i, j)), shape=(len(P),) * 2).tocsr()
        far, _, source = dijkstra(way, directed=False, indices=k, min_only=True, return_predecessors=True)
        far, source = far[:len(S.P)], np.maximum(source - len(S.P), 0)[:len(S.P)]
        T = S.T[np.abs(d)[S.T].min(1) < near]
        m = np.clip(np.ceil(np.linalg.norm(S.P[T] - S.P[T][:, [1, 2, 0]], axis=2).max(1) / step), 1, 14).astype(int)
        P, n, v, w = [S.P], [S.n], [d], [spot[source]]
        for k in range(2, 15):                             # triangles whose edges are cut in k
            t = T[m == k]
            if len(t):
                b = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)]) / k
                p = np.einsum('wc,tcx->twx', b, S.P[t])
                P.append(p.reshape(-1, 3))
                n.append(np.einsum('wc,tcx->twx', b, S.n[t]).reshape(-1, 3))
                v.append(np.einsum('wc,tc->tw', b, d[t]).ravel())
                c = (np.linalg.norm(p[:, :, None] - S.P[t][:, None], axis=3) + far[t][:, None]).argmin(2)
                w.append(spot[source[np.take_along_axis(t, c, 1)]].reshape(-1, 3))
        self.P, self.n, self.v, self.spot = np.concatenate(P), unit(np.concatenate(n)), np.concatenate(v), np.concatenate(w)
        self.places = cKDTree(np.hstack([self.P, self.n * FACE]))

    def laid(self, X, closed, beside):
        """a row laid on the surface: place, normal, way to the tendon's side, spot; its length there"""
        i = beside.query(np.hstack([X[:, :3], unit(X[:, 3:6]) * SIDE]))[1]
        N = self.n[i]
        P = X[:, :3] - ((X[:, :3] - self.P[i]) * N).sum(1)[:, None] * N
        t = np.roll(P, -2, 0) - np.roll(P, 2, 0) if closed else np.gradient(P, axis=0)
        w = unit(np.cross(N, unit(t)))
        w *= np.where((w * X[:, 6:9]).sum(1) < 0, -1, 1)[:, None]
        length = np.linalg.norm(np.diff(P, axis=0), axis=1).sum() + (np.linalg.norm(P[0] - P[-1]) if closed else 0)
        return np.hstack([P, N, w, X[:, 9:]]), length

    def __call__(self, P, n):
        j = self.places.query(np.hstack([P, n * FACE]))[1]
        i = self.tree.query(np.hstack([P, self.n[j] * SIDE, self.spot[j] * SAME]))[1]
        v = P - self.line[i]
        far = np.linalg.norm(v, axis=1)
        # (what lay further from the border than it moved, by place or by its mark, stays on its side)
        near = (far < self.reach[i]) & (np.abs(self.v[j]) < self.reach[i])
        g = np.where(near, (v * self.way[i]).sum(1), np.where(self.v[j] > 0, far, -far))
        return np.where(np.abs(g) < 1e-7, -1e-7, g)


def fitted(S, border):
    """the distances for the corners of S, so that the straight line drawn through each triangle crosses its edges where the border does"""
    d = border(S.P, S.n)
    e = S.edges[np.abs(d[S.edges]).min(1) < 0.012]
    if not len(e):
        return d
    k = 17                                                 # the border looked for at this many places of each edge
    w = np.linspace(0, 1, k)[None, :, None]
    p = (S.P[e[:, 0]][:, None] * (1 - w) + S.P[e[:, 1]][:, None] * w).reshape(-1, 3)
    n = (S.n[e[:, 0]][:, None] * (1 - w) + S.n[e[:, 1]][:, None] * w).reshape(-1, 3)
    g = border(p, unit(n)).reshape(-1, k)
    s = g > 0
    q = (s[:, 1:] != s[:, :-1]).sum(1) == 1
    i = (s[q, 1:] != s[q, :-1]).argmax(1)
    r = np.arange(len(i))
    a, b = g[q][r, i], g[q][r, i + 1]
    t = (i + a / (a - b)) / (k - 1)                        # the share of the edge at which it is crossed
    f = e[q]
    far = np.linalg.norm(S.P[f[:, 0]] - S.P[f[:, 1]], axis=1)
    A = coo_matrix((np.concatenate([1 - t, t]), (np.tile(r, 2), np.concatenate([f[:, 0], f[:, 1]]))), shape=(len(f), len(d))).tocsr()
    x = spsolve((A.T @ diags(0.04 / far) @ A + diags(np.full(len(d), 0.02))).tocsc(), 0.02 * d)
    x = np.where(d > 0, np.maximum(x, np.minimum(d, 3e-4)), np.minimum(x, np.maximum(d, -3e-4)))     # (each corner stays on its side)
    return S.without_specks(np.where(np.isin(np.arange(len(d)), f), x, d), border.speck)


def even(part):
    """part: the levels of one muscle, { level: arrays in place }. -> (the border's length before, after) in metres; None: it has none, or
    an even one"""
    p = part['full']
    top = np.iinfo(p['COLOR_0'].dtype).max
    S = Surface(np.array(p['POSITION'], float), np.array(p['tri'], int))
    d = np.zeros(len(S.P))
    d[S.of] = (0.5 - p['COLOR_0'][:, 3] / top) * 2 * SOFT
    d = np.where(np.abs(d) < 1e-7, -1e-7, d)
    q = S.T[S.crossed(d)]
    if not len(q):
        return None
    edge = float(np.linalg.norm(S.P[q] - S.P[q][:, [1, 2, 0]], axis=2).mean())
    speck = 1.5 * min(edge, SPECK) ** 2
    d = S.without_specks(d, speck)
    for _ in range(3):
        if not S.crossed(d).any():
            return None
        border = Border(S, d, float(np.clip(TEETH * edge, LEAST, MOST)), speck)
        x = fitted(S, border)
        size = S.pieces(x, False)
        lost = (size > 0) & (size < CRUMB * size.max())
        if not lost.any():
            break
        d = np.where(lost, 0.005, d)                       # (red left over at the end of a tendon)
    if border.after > GAIN * border.before:
        return None
    for level, p in part.items():
        s = S if level == 'full' else Surface(np.array(p['POSITION'], float), np.array(p['tri'], int))
        g = x if level == 'full' else fitted(s, border)
        p['COLOR_0'][:, 3] = np.round(np.clip(0.5 - g[s.of] / (2 * SOFT), 0, 1) * top).astype(p['COLOR_0'].dtype)
    return border.before, border.after


def stamp(p):
    """what a part's tendon mark looks like, in eight letters"""
    return f"{zlib.crc32(np.ascontiguousarray(p['COLOR_0'][:, 3]).tobytes()):08x}"


def main():
    args = sys.argv[1:]
    root = os.path.join(HERE, '..', '..')
    if '--root' in args:
        i = args.index('--root')
        root = args[i + 1]
        del args[i:i + 2]
    check, bad = '--check' in args, 0
    path = os.path.join(root, 'tools', 'tendons', 'EVEN.json')
    done = json.load(open(path)) if os.path.exists(path) else {}
    for region in [a for a in args if not a.startswith('-')] or REGIONS:
        files = {level: Glb(os.path.join(root, 'models', region, f'muscles_{level}.glb')) for level in LEVELS}
        levels = {level: g.parts() for level, g in files.items()}
        was = done.get(region, {})
        now = {pid: s for pid, s in was.items() if pid in levels['full'] and s == stamp(levels['full'][pid])}
        ragged = []
        for pid in levels['full']:
            got = None if pid in now or pid[:-2] in SMOOTH else even({level: P[pid] for level, P in levels.items() if pid in P})
            if got:
                ragged.append(f'{pid[7:]} {got[0] * 1000:.0f} > {got[1] * 1000:.0f} mm')
                now[pid] = stamp(levels['full'][pid])
        if not check:
            done[region] = now
            for g in files.values() if ragged else ():
                g.save()
        bad += len(ragged)
        print(region, len(levels['full']), 'parts:', len(ragged), 'evened,', len(now) - len(ragged), 'before' + (': ' + ', '.join(ragged) if check and ragged else ''))
    if check:
        print('EVEN:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)
    json.dump(done, open(path, 'w'), indent=1, sort_keys=True)


if __name__ == '__main__':
    main()
