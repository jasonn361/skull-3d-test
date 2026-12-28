"""The border of a landmark is a curve in every triangle it runs through.

repaint.py, shapes.py, levels.py and the painters of the soft parts give each corner of a model's triangles a number, and the
border runs straight through each triangle where the numbers pass nought. The triangles of a bone are 2 to 10 mm wide, so a
groove or a joint surface that is hardly wider gets a border like a saw. This step gives the triangles along the border six
numbers instead of three, one more for the middle of each side: between them the number changes along a parabola, and the
border is a curve (js/regions.js, valueAt). It asks the same rule, sheet of cartilage or painted area that the straight border
was made from, so nothing moves but the teeth. The heads of a muscle, which have no rule, are asked together: where two of them
meet they have one border. A muscle or a ligament may be made of several closed bodies that lie against each other or run into
each other (the strands of the back muscles, the bands of a ligament): each is taken for itself, and one that lies in the area
as a whole keeps its own edge. Many straight borders are the cleaner ones as they are: the thirds of a tooth and the ends of a
finger bone are cut by planes, and the triangles of the ethmoid are finer than what is evened out here. So each stretch of a
border is a curve only where that turns less than the straight line, and none where the two lie as good as on each other.

In a mark a level then has, besides t and g (which stay as they are, for whoever reads them),
    b   the triangles the border runs through, as runs like t
    q   their numbers, one byte each (the root of the number, so that those close to the border are the finest): of every corner
        they have, then of the middle of every side they have (its two points, the lower one first), both in the order of the
        model's points
    r   the numbers of g times this are on the scale of q
A triangle of t that is not among b lies in the area as a whole; its corners that no triangle of b has keep their number of g. Whoever paints
an area anew writes t and g only, and the border is straight until this step comes again. Let be: a canal inside the bone, which is
drawn as a tube (its r is the tube's radius), and the places that vary from person to person.

Run last of all that paint, on all pages or on those named; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/curves.py [--check] ["upper_limb " "upper_limb_muscles muscle.deltoid"]"""
import base64, os, sys
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import head_borders, levels, shapes, tidy  # noqa: E401, E402
from solid import B, P, RING, Solid  # noqa: E402
from geom import encode_runs  # noqa: E402  (tools/pelvis, on the way of repaint.py)

NOT = ('_nerves', '_vessels')
EVEN, SHRINK = 0.0015, 0.03     # m: over about this far a border is evened out, if the area changes its size by no more than this share of it
CLOSE = 0.6         # a triangle whose corners and middles are further from the border than this share of its longest side is not cut by it
SAME = 0.005        # a border that differs from the one there by less than this share of the area is let be
EVENLY = 6000       # a border may lie a bit beside its rule to run on evenly from triangle to triangle (the more the higher)
CLOSER = 0.005      # the numbers are close enough to the best ones when a step to them makes it better by less than this share
DEEP = 0.0003       # m: a number this far inside the border tells how the straight area's numbers compare with it
LOOSE = 0.5         # a number further from the border than NEAR may be wrong by about this share of itself
WIDE = 0.012        # m: what is less wide than this (an opening, a place on a tooth) is made on a model so much larger, or it would lose its shape
LITTLE = 0.00003    # m: a curve that lies less than this beside the straight border shows nothing new
LEAST = 0.4         # an area of which a light model shows less than this share keeps its straight border there
LONGER = 1.05       # on a soft part: a curve so many times longer than the straight border has teeth that tidy.py had smoothed away
N = 6               # so many steps along each side of a triangle tell which way its border runs
GRID = np.array([(1 - (i + j) / N, i / N, j / N) for i in range(N + 1) for j in range(N + 1 - i)])
_no = {(round(b * N), round(c * N)): k for k, (_, b, c) in enumerate(GRID)}
SMALL = np.array([[_no[p] for p in t] for i in range(N) for j in range(N - i) for t in ([(i, j), (i + 1, j), (i, j + 1)], [(i + 1, j), (i + 1, j + 1), (i, j + 1)])[:1 + (i + j < N - 1)]])
FINE = 0.0005       # m: turns to the left and to the right that follow each other closer than this are none
REACH = 0.008       # m: how much a border turns is told over about this far along it (or as far as its triangles are wide)
CLEAN = (1.0, 1.4)  # where the curve turns so many times as much as the straight border, that one is the cleaner (below the first number: the curve)
MORE = 1.1          # a border that then turns so many times as much as the straight one in all (and a radian more) is let be
SURE, LESS = (0.7, 0.9), 0.9    # both for an area of a bone that has no rule (most places on the teeth): its straight border is all that is known of it, so the curve has to be much the cleaner


def basis(w):
    """What the six numbers of a triangle (corners, then the middles of the sides 1-2, 2-3, 3-1) count at places in it."""
    a, b, c = w.T
    return np.column_stack([a * (2 * a - 1), b * (2 * b - 1), c * (2 * c - 1), 4 * a * b, 4 * b * c, 4 * c * a])


def kinks(T, node):
    """How much the slope of the numbers changes from triangle to triangle: rows over the nodes, two for each side that two of these
    triangles share (at two places of it), weighted by its length; a fold of the part and a splinter of a triangle count little."""
    way = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); two = np.linalg.norm(way, axis=1)[:, None] + 1e-30; way /= two
    lean = np.stack([np.cross(way, T[:, (i + 2) % 3] - T[:, (i + 1) % 3]) / two for i in range(3)], 1)      # (how each corner's share grows)
    tri = np.repeat(np.arange(len(T)), 3); j = np.tile(np.arange(3), len(T)); one, other, far = node[tri, j], node[tri, (j + 1) % 3], lean[tri, (j + 2) % 3]
    out = -far / (np.linalg.norm(far, axis=1)[:, None] + 1e-30); long = np.linalg.norm(T[tri, j] - T[tri, (j + 1) % 3], axis=1); rows = []
    for x in (0.2113, 0.7887):
        w = np.zeros((len(tri), 3)); k = np.arange(len(tri)); at = np.where(one < other, x, 1 - x); w[k, j], w[k, (j + 1) % 3] = 1 - at, at; a, b, c = w.T; o = 0 * a
        grow = np.stack([np.column_stack([4 * a - 1, o, o, 4 * b, o, 4 * c]), np.column_stack([o, 4 * b - 1, o, 4 * a, 4 * c, o]), np.column_stack([o, o, 4 * c - 1, o, 4 * b, 4 * a])], 1)
        rows.append(np.einsum('ij,ikj,ikl->il', out, lean[tri], grow))
    side = node[tri, 3 + j]; order = np.argsort(side, kind='stable'); s = side[order]; pair = np.flatnonzero((s[1:] == s[:-1]) & (np.r_[True, s[1:-1] != s[:-2]]) & (np.r_[s[2:] != s[1:-1], True])); p, q = order[pair], order[pair + 1]
    thin = np.minimum(1, two[:, 0] / long.reshape(-1, 3).max(1) / P.STEP) ** 2; flat = np.clip((way[tri[p]] * way[tri[q]]).sum(1), 0, 1) ** 4 * thin[tri[p]] * thin[tri[q]] * long[p] * EVENLY; size = node.max() + 1
    many = np.sqrt(flat / 2)[:, None]
    return coo_matrix((np.concatenate([(many * r[m]).ravel() for r in rows for m in (p, q)]), (np.concatenate([np.repeat(np.arange(len(p)) + i * len(p), 6) for i in (0, 1) for m in (p, q)]), np.concatenate([node[tri[m]].ravel() for r in rows for m in (p, q)]))), shape=(2 * len(p), size)).tocsr()


def sides(f, n):
    """A number for each side of these triangles: its two points, the lower one first."""
    a = np.stack([f, np.roll(f, -1, 1)], -1).astype(np.int64); return a.min(-1) * n + a.max(-1)


def values(mark, f, n):
    """The six numbers of every triangle of a model as an area is stored (n: how many points the model has)."""
    g = P.stored(mark, f) / 127; out = np.column_stack([g, (g + np.roll(g, -1, 1)) / 2])
    if 'b' in mark:
        t = np.asarray(P.decode_runs(mark['b']), dtype=np.int64); q = np.frombuffer(base64.b64decode(mark['q']), dtype=np.int8) / 127; q = q * np.abs(q); inner = (g < 0).all(1); inner[t] = False; out[:] = 1
        at = np.unique(f[t]); s = sides(f[t], n); side = np.unique(s); own = np.full(n, np.nan); own[at] = q[:len(at)]; g = own[f[inner]]; g = np.where(np.isnan(g), P.stored(mark, f)[inner] / 127 * mark['r'], g); out[inner] = np.column_stack([g, (g + np.roll(g, -1, 1)) / 2])
        out[t] = np.column_stack([own[f[t]], q[len(at):][np.searchsorted(side, s)]])
    return out


def lay(M, d, a, own, tight, K, g=None):
    """The numbers at the corners and middles, as repaint.lay() finds those of a straight border: first the ones that come nearest
    to how far each point really is from the border, then the least of what lies on its wrong side, by its depth; K: the kinks,
    which are to be few in both. Step by step to the lowest place, each step cut in half until it leads down. g: numbers to begin
    with that are close already."""
    near = a * np.exp(-(d / P.NEAR) ** 2); more = (0.2 / P.NEAR) ** 2; side = np.where(d < 0, -1.0, 1.0); even = diags(tight * more) + K.T @ K
    start = [own, spsolve((M.T @ diags(near * more) @ M + even).tocsc(), M.T @ (near * more * d) + tight * more * own)] if g is None else [g]

    def price(g):
        m = M @ g; e = g - own; k = K @ g; return (a * np.logaddexp(0, -side * m / P.WRONG)).sum() + ((near * more * (m - d) ** 2).sum() + (tight * more * e * e).sum() + k @ k) / 2
    g = min(start, key=price); now = price(g)
    part = 0.0
    for _ in range(40):
        m = M @ g; z = side * m / P.WRONG; q = 1 / (1 + np.exp(np.clip(z, -40, 40))); slope = M.T @ (near * more * (m - d) - a * q * side / P.WRONG) + tight * more * (g - own) + K.T @ (K @ g)
        # (first by a parabola that lies on the sum from above, then, where that comes no quicker, by the one that touches it)
        bend = q * (1 - q) if part == 1 else np.where(np.abs(z) < 1e-3, 0.25, np.tanh(z / 2) / (2 * np.where(z == 0, 1, z))); was = now
        way = spsolve((M.T @ diags(a * bend / P.WRONG ** 2 + near * more) @ M + even).tocsc(), slope); down = slope @ way
        if down < CLOSER * now and part == 1:
            break
        part = 1.0
        while part > 1e-3 and price(g - part * way) > now - 0.1 * part * down:
            part /= 2
        g = g - part * way; now = price(g); part = 1 if now > 0.7 * was else 0
    return g


def fit(bone, far, boxes, step=P.STEP):
    """The curved border of one level: the triangles near the area, the six numbers of each (m, below nought inside), how much is
    painted wrong and how large the area ought to be (m2)."""
    v, f = bone['v'], bone['f']; low, high = v[f].min(1), v[f].max(1); take = np.flatnonzero(np.any([((low < b + P.ROUND) & (high > a - P.ROUND)).all(1) for a, b in boxes], axis=0)); T = v[f[take]]
    used, c = np.unique(f[take], return_inverse=True); at, one = np.unique(np.round(v[used], 6), axis=0, return_inverse=True); one = one.reshape(-1); c = one[c.reshape(-1, 3)]; n = len(at)
    s = sides(c, n); side, k = np.unique(s, return_inverse=True); node = np.column_stack([c, n + k.reshape(-1, 3)]); X = np.vstack([at, (at[side // n] + at[side % n]) / 2])
    way = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); size = np.linalg.norm(way, axis=1) / 2; way /= 2 * size[:, None] + 1e-30; face = np.zeros_like(X); np.add.at(face, one, bone['n'][used]); np.add.at(face, node[:, 3:].ravel(), np.repeat(way, 3, 0)); face /= np.linalg.norm(face, axis=1)[:, None] + 1e-30
    own = np.clip(far(X, face), -0.05, 0.05); long = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); near = np.flatnonzero((np.abs(own[node]).min(1) < CLOSE * long + P.NEAR) | ((own[node] < 0).any(1) & (own[node] >= 0).any(1)))
    if not len(near):
        return take, own[node], 0.0, float(size[(own[node] < 0).all(1)].sum())
    # points all over the triangles the border may run through: how far they are from it, and the numbers that say so
    tri, w, a = P.points_on(v, f[take[near]], step); p, m = np.einsum('ij,ijk->ik', w, T[near][tri]), way[near][tri]; d = far(p, m); r = node[near][tri]; share = basis(w)
    least, most = np.full(len(X), np.inf), np.full(len(X), -np.inf); np.minimum.at(least, r, d[:, None]); np.maximum.at(most, r, d[:, None]); own = np.where(least <= most, np.minimum(np.maximum(own, least), most), own)
    M = coo_matrix((share.ravel(), (np.repeat(np.arange(len(p)), 6), r.ravel())), shape=(len(p), len(X))).tocsr(); free = np.unique(r); K = kinks(T[near], node[near])[:, free]; weight = np.minimum(1 + (d / P.WORSE) ** 2, 10) * a / a.max(); tight, best = np.maximum(P.HOLD, np.where(np.abs(own[free]) > P.NEAR, (P.NEAR / 0.2 / LOOSE / own[free]) ** 2, 0)), None; g = own.copy()
    for _ in range(3):
        g[free] = best = lay(M[:, free], d, weight, own[free], tight, K, best); odd = ((g < 0) & (least > 0) | (g > 0) & (most < 0))[free] & (tight < P.FAST)
        if not odd.any():
            break
        tight[odd] = P.FAST                             # (a corner or a middle with nothing but outside round it: a speck)
    inside = M @ g < 0; whole = np.ones(len(take), bool); whole[near] = False
    return take, g[node], float(a[inside != (d < 0)].sum()), float(a[d < 0].sum() + size[whole & (own[node] < 0).all(1)].sum())


def weighed(bone, marks, some, known):
    """The numbers of every triangle of a model for areas that are asked together (None: the straight borders are the cleaner ones).
    some: for each the triangles near its border, their numbers and all triangles of the bodies it runs over (None: it runs over none)."""
    old = [P.stored(m, bone['f']) / 127 for m in marks]; deep = [(x[1][:, :3] < -DEEP) & (o[x[0]] < 0) for x, o in zip(some, old) if x]
    ratio = np.concatenate([x[1][:, :3][d] / o[x[0]][d] for (x, o), d in zip([(x, o) for x, o in zip(some, old) if x], deep)]); scale = float(np.median(ratio)) if len(ratio) else 0.001
    straight = [scale * np.column_stack([o, (o + np.roll(o, -1, 1)) / 2]) for o in old]; new = cleaner(bone, [(x[0], x[1], s[x[0]]) for x, s in zip(some, straight) if x], known)
    if new is None:
        return None
    new, out, near = iter(new), [], np.zeros((len(some), len(old[0])), bool)
    for i, x in enumerate(some):
        if x:
            near[i, x[0]] = True
    for x, s in zip(some, straight):                    # (a body the border does not run over keeps its straight edge)
        s[near.any(0) if len(some) > 1 else x[2]] = scale
        if x:
            s[x[0]] = next(new)
        out.append(s)
    return shared(bone, out, near) if len(out) > 1 else out


def shared(bone, sixes, sure):
    """The numbers of the heads of a muscle, so that every place belongs to one of them and to one alone: at each corner and middle the
    lowest one and the next say how far the border between these two is. sure: the triangles whose numbers count, for each head."""
    f, n = bone['f'], len(bone['v']); node = np.column_stack([f, n + np.unique(sides(f, n), return_inverse=True)[1].reshape(-1, 3)]).ravel(); z = []
    for six, on in zip(sixes, sure):
        w = np.repeat(np.where(on, 1.0, 1e-6), 6); z.append(np.bincount(node, w * six.ravel()) / np.maximum(np.bincount(node, w), 1e-30))
    z = np.array(z); first = z.argmin(0); low = np.sort(z, 0)[:2]; z = (z - np.where(first == np.arange(len(z))[:, None], low[1], low[0])) / 2; return list(z[:, node].reshape(len(z), -1, 6))


def packed(bone, mark, six, most):
    """A level's straight area with the border of these numbers beside it. most: the largest one of any triangle that a border runs
    through (the same for areas that are asked together, so that both sides of a border are rounded alike)."""
    f, n = bone['f'], len(bone['v']); old = P.stored(mark, f) / 127; at = six @ basis(GRID).T < 0; some, all_, straight = at.any(1), at.all(1), (old < 0).all(1)
    t = np.flatnonzero(some & ~all_ | all_ & ~straight | ~some & straight)
    if not len(t) or not some.any():
        return None
    corner, i = np.unique(f[t], return_index=True); side, j = np.unique(sides(f[t], n), return_index=True); q = np.concatenate([six[t][:, :3].ravel()[i], six[t][:, 3:].ravel()[j]])
    root = np.round(np.sqrt(np.minimum(np.abs(q) / most, 1)) * 127); deep = (six[:, :3] < -DEEP) & (old < 0); q = np.where(q < 0, -np.maximum(root, 1), root).astype(np.int8)
    return {'t': mark['t'], 'g': mark['g'], 'b': encode_runs(t.tolist()), 'q': base64.b64encode(q.tobytes()).decode(), 'r': max(0.001, round(float(np.median(six[:, :3][deep] / most / old[deep])), 3)) if deep.any() else 1}


def course(bone, t, six):
    """The border that runs through these triangles, as short straight pieces: its points, the two points and the length of each piece,
    and how much it turns at every point, to the left or to the right (along the skin, so a fold of the part is no turn)."""
    X = (GRID @ bone['v'][bone['f'][t]]).reshape(-1, 3); z = (six @ basis(GRID).T).ravel(); f = (SMALL + len(GRID) * np.arange(len(t))[:, None, None]).reshape(-1, 3); n = (z[f] < 0).sum(1); some = (n == 1) | (n == 2); f, n = f[some], n[some]
    who = np.unique(np.round(X, 7), axis=0, return_inverse=True)[1].reshape(-1); m = np.arange(len(f)); on = n == 1; out = z[f] < 0; one = np.where(on, out.argmax(1), (~out).argmax(1)); a = f[m, one]; at, key = [], []
    for k in (1, 2):
        b = f[m, (one + k) % 3]; at.append(X[a] + (X[b] - X[a]) * np.clip(z[a] / (z[a] - z[b] + 1e-30), 0, 1)[:, None]); key.append(np.minimum(who[a], who[b]).astype(np.int64) * len(X) + np.maximum(who[a], who[b]))
    point, first, end = np.unique(np.concatenate(key), return_index=True, return_inverse=True); end = end.reshape(2, -1); long = np.linalg.norm(at[1] - at[0], axis=1); way = (at[1] - at[0]) * np.where(on, 1, -1)[:, None] / (long[:, None] + 1e-30)
    where, z_of = np.empty((len(X), 3)), np.empty(len(X)); where[who], z_of[who] = X, z; low, high = np.divmod(point, len(X)); inward = (where[high] - where[low]) * np.where(z_of[high] < z_of[low], 1, -1)[:, None]; inward /= np.linalg.norm(inward, axis=1)[:, None] + 1e-30
    turn, met = np.zeros(len(point)), np.zeros((2, len(point)), int); ok = long > 2e-6     # (each piece has the area on its left: what it leans to the way into the area tells how it runs)
    for i, (p, sign) in enumerate(((np.where(on, end[1], end[0]), 1), (np.where(on, end[0], end[1]), -1))):
        np.add.at(turn, p[ok], sign * np.arccos(np.clip((way * inward[p]).sum(1), -1, 1))[ok]); np.add.at(met[i], p[ok], 1)
    turn[(met != 1).any(0)] = 0; return np.concatenate(at)[first], end, long, turn


def spread(ends, long, turn, reach):
    """What a border turns, told over about this far along it, at each of its points (radians per m), and how much of it each point stands for (m)."""
    n, long = len(turn), np.maximum(long, 1e-6); i, j = ends; k = reach ** 2 / long
    A = coo_matrix((np.concatenate([long / 2 + k, long / 2 + k, -k, -k]), (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(n, n)).tocsc(); return spsolve(A, turn), np.bincount(np.r_[i, j], np.r_[long, long] / 2, n)


def turning(ends, long, turn):
    """How much a border turns to either side at each of its points (radians). A wobble finer than FINE, too fine to be seen, is none."""
    u, own = spread(ends, long, turn, FINE); return np.abs(u) * own


def crossed(six):
    """The triangles that the border of these numbers runs through."""
    at = six @ basis(GRID).T < 0; return np.flatnonzero(at.any(1) & ~at.all(1))


def whole(bone, t, six):
    """How long the border that runs through these triangles is (m), and how much it turns in all (radians)."""
    _, ends, long, turn = course(bone, t, six) if len(t) else (0, 0, np.zeros(1), None); return long.sum(), turning(ends, long, turn).sum() if len(t) else 0.0


def measured(bone, mark):
    """The same of the border of a stored area."""
    six = values(mark, bone['f'], len(bone['v'])); t = crossed(six); return whole(bone, t, six[t])


def worth(bone, curves, straight, known):
    """Whether the curves of areas that are asked together show anything new, and turn no more in all than their straight borders (less, if
    these are all that is known of them)."""
    old, new = (np.sum([measured(bone, m) for m in some], 0) for some in (straight, curves)); return sum(apart(bone, *x) for x in zip(curves, straight)) >= LITTLE * old[0] and new[1] < (MORE * old[1] + 1 if known else LESS * old[1])


def cleaner(bone, some, known=True):
    """The numbers of the curved borders of areas that are asked together, but those of the straight ones wherever these run on with
    less turning (it is a clean cut there, or the triangles are finer than what a curve evens out), one passing into the other, unless
    the curves as a whole turn less than such mixed borders; None: the straight ones are the cleaner everywhere. It is told for all of
    them at once, so that two heads of a muscle that meet keep one border. some: for each the triangles, the curve's numbers, the
    straight border's. known: whether they have a rule, or lie on a soft part, whose heads and ends are drawn no finer than this."""
    v, f, lines, mixed, curved = bone['v'], bone['f'], [], [], False
    for which in (1, 2):
        at, dense = [], []
        for one in some:
            take, six = one[0], one[which]; t = crossed(six)
            if len(t):
                T = v[f[take[t]]]; side = float(np.median(np.linalg.norm(T - np.roll(T, -1, 1), axis=2))); x, ends, long, turn = course(bone, take[t], six[t]); at.append(x); dense.append(spread(ends, long, turning(ends, long, turn), max(REACH, side))[0])
        if not at:
            return [g for _, g, _ in some]
        lines.append((cKDTree(np.concatenate(at)), np.concatenate(dense)))
    for take, g, straight in some:
        T = v[f[take]]; X = np.concatenate([T, (T + np.roll(T, -1, 1)) / 2], 1); near = np.unique(np.concatenate([crossed(g), crossed(straight)])); two = [turn[tree.query(X[near].reshape(-1, 3))[1]].reshape(-1, 6) for tree, turn in lines]
        low, high = CLEAN if known else SURE; share = np.ones(X.shape[:2]); share[near] = np.clip((high - two[0] / np.maximum(two[1], 1.0)) / (high - low), 0, 1); curved |= bool((share[near] > 0).any()); mixed.append(share * g + (1 - share) * straight)
    if not curved:
        return None
    curves = [g for _, g, _ in some]; turns = [sum(whole(bone, take[t := crossed(six)], six[t])[1] for (take, *_), six in zip(some, sixes)) for sixes in (curves, mixed)]; return curves if known and turns[0] < turns[1] else mixed


def apart(bone, one, two):
    """How much of a model two areas show otherwise (m2)."""
    f, n = bone['f'], len(bone['v']); a, b = (values(x, f, n) for x in (one, two)); t = np.flatnonzero((a < 0).any(1) | (b < 0).any(1)); tri, w, size = P.points_on(bone['v'], f[t]); s = basis(w)
    return float(size[((s * a[t][tri]).sum(1) < 0) != ((s * b[t][tri]).sum(1) < 0)].sum())


def evened(V, on, soft):
    """The outline of these points (solid.py), its border evened out over EVEN, or over less where the area would shrink or grow by
    more than SHRINK of itself (a small or a narrow one), but over no less than its rule says."""
    if not (on[V.ring[1]] != on[:, None]).any():        # (nothing, all of the part, or a piece of it that lies by itself)
        return None
    wide, size = EVEN, V.a[on].sum()
    while wide > soft and abs(V.a[V.evened(on, wide)[0] > 0.5].sum() - size) > SHRINK * size:
        wide /= 1.4
    x, i = V.evened(on, max(wide, soft)); left = (x > 0.5).any() and not (x > 0.5).all()       # (a splinter of it on another body goes)
    return V.outlined(x - 0.5, i) if left else None


def larger(bone, mark):
    """How many times larger a model has to be that one of its areas is WIDE wide at least."""
    q = P.stored(mark, bone['f']); t = np.flatnonzero((q < 0).any(1)); tri, w, a = P.points_on(bone['v'], bone['f'][t], 0.0002)
    return max(1.0, WIDE / float(a[(w * q[t][tri]).sum(1) < 0].sum()) ** 0.5)


def scaled(boxes, far, by):
    """What an area was made from, for a model so many times larger."""
    return [(a * by, b * by) for a, b in boxes], lambda x, n: far(x / by, n) * by


def bodies(bone):
    """Which of a model's closed bodies each of its triangles belongs to."""
    at, one = np.unique(np.round(bone['v'], 6), axis=0, return_inverse=True); g = one.reshape(-1)[bone['f']]; i, j = np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]]
    return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(at),) * 2), directed=False)[1][g[:, 0]]


def counterparts(light, bone, body):
    """For each triangle of a light model the body of the detailed one that its own body stands for: the one it lies on most."""
    own, there = bodies(light), []
    for m in (bone, light):
        T = m['v'][m['f']]; tri, w, a = P.points_on(m['v'], m['f'], 0.0015); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[tri]
        there.append((np.column_stack([np.einsum('ij,ijk->ik', w, T[tri]), n / (np.linalg.norm(n, axis=1)[:, None] + 1e-30) * P.FACE]), tri, a))
    (at, of, _), (x, tri, a) = there; on = body[of[cKDTree(at).query(x)[1]]]
    return coo_matrix((a, (own[tri], on)), shape=(own.max() + 1, body.max() + 1)).toarray().argmax(1)[own]


def kept(V, on, there):
    """A rule's points without the pieces and the holes that the stored area no longer has (tidy.py took them away)."""
    for k in (1, 0):
        piece = V.pieces(on == k); hit = np.unique(piece[(on == k) & (there == k)]); gone = (on == k) & ~np.isin(piece, hit); on = on ^ gone
    return on


def singly(V, body, how):
    """What how() says of each body of a part whose points are enough for it: how(the part with this body's points alone, which they are)."""
    for b in np.unique(body[V.tri]):
        i = np.flatnonzero(body[V.tri] == b)
        if len(i) > RING:
            yield from ((k, (b, *got)) for k, got in how(V if len(i) == len(V.p) else V.only(i), i) if got)


def drawn(bone, mark):
    """A stored area's own outline on a bone with its teeth evened out."""
    v, f = bone['v'], bone['f']; q = P.stored(mark, f); some = v[f][(q < 0).any(1)].reshape(-1, 3); near = ((v[f].min(1) < some.max(0) + 2 * P.ROUND) & (v[f].max(1) > some.min(0) - 2 * P.ROUND)).all(1)
    V = Solid({'v': v, 'f': f[near], 'mesh': None}); return evened(V, (V.w * q[near][V.tri]).sum(1) < 0, V.step)


def beside(bone, body, marks):
    """The outlines of stored areas of a soft part, their teeth evened out along its skin as head_borders.py and tidy.py do it: of one
    of them, or of a muscle's heads at once, so that two that meet have one border. For each: which it is, the body, its outline."""
    f, n = bone['f'], len(marks); q = np.array([P.stored(m, f) for m in marks]); t = np.flatnonzero((q < 0).any((0, 2))); tri, w, a = P.points_on(bone['v'], f[t], 0.0005)
    wide = min(EVEN, min(a[(w * one[t][tri]).sum(1) < 0].sum() for one in q) ** 0.5 / 8); V = Solid({'v': bone['v'], 'f': f, 'mesh': None}, wide / 2.2); p = (V.w * q[:, V.tri]).sum(2); whose = np.where((p < 0).any(0), p.argmin(0), n)
    for b in np.unique(body):
        i = np.flatnonzero(body[V.tri] == b)
        if len(i) <= RING or len(np.unique(whose[i])) < 2:
            continue
        skin = head_borders.Skin(V.only(i), wide, V.step); share = np.eye(n + 1)[whose[i][skin.at]]
        for _ in range(skin.rounds):
            share = skin.share @ share
        far = lambda x, m, skin=skin, share=share: head_borders.fields({'v': x, 'n': m}, skin, share, wide, min(RING, len(skin.p)))    # noqa: E731
        for h in range(n):
            on = share.argmax(1) == h
            if on.any() and not on.all():
                yield h, b, [(skin.p[on].min(0), skin.p[on].max(0))], lambda x, m, h=h, far=far: far(x, m)[h]


def asked(rid, model, part, ids, marks, body):
    """What each area's border was made from, where that is a rule or the cartilage that lies there: {landmark: [for each body of
    the part it runs over: which (None: all), the boxes the area lies in, how far a place is from the border]}."""
    out, bone = {}, B.meshes(model, 'full')
    for rules in shapes.RULES:
        some = [k for k in ids if rules.asked(rid, k)]
        if some:
            V, found = rules.shapes(part, some, marks, rid)
            for k, (on, soft) in found.items():
                if k not in out and isinstance(soft, float):
                    on = kept(V, on, V.painted(marks[k]['full'])); out[k] = [x for _, x in singly(V, body, lambda W, i: [(k, evened(W, on[i], soft))])]
    for k in ids:
        rule = P.J.CARDS.get(k.split('@')[0]) or P.J.LANDMARKS.get(k.split('@')[0]); got = P.area(P.SHEETS, rule, part, bone) if rule and k not in out else None
        if got:
            out[k] = [(None, *got)]
    return out


def itself(bone, body, marks, ids, by, soft):
    """The same for areas that are taken as they are stored: one of them, or the heads of a muscle."""
    out = {k: [] for k in ids}
    if not soft:
        got = drawn({**bone, 'v': bone['v'] * by}, marks[ids[0]]['full']); out[ids[0]] = [(None, *scaled(*got, 1 / by))] if got else []
    else:
        for h, *one in beside(bone, body, [marks[k]['full'] for k in ids]):
            out[ids[h]].append(one)
    return out


def carried(bone, far, boxes):
    """An area of the detailed model as a light one has it, twice (levels.py): points that face opposite ways count as FACE apart."""
    *_, p, n = P.points_near(bone, boxes); d = far(p, n)
    for face in levels.FACE:
        def there(x, m, tree=cKDTree(np.column_stack([p, n * face])), face=face):
            r, i = tree.query(np.column_stack([x, m * face]), k=6, eps=P.ABOUT); w = 1 / (r ** 2 + P.STEP ** 2); return (w * d[i]).sum(1) / w.sum(1)
        yield there


class Part:
    """One part on every level, and which of its bodies is which there."""

    def __init__(self, model, part, soft):
        self.on = {lv: B.meshes(model, lv)[part] for lv in B.LEVELS if part in B.meshes(model, lv)}; full = self.on['full']; body = bodies(full) if soft else np.zeros(len(full['f']), int)
        self.body = {lv: body if lv == 'full' else counterparts(b, full, body) if body.any() else np.zeros(len(b['f']), int) for lv, b in self.on.items()}

    def piece(self, lv, b, by=1.0):
        """The triangles of one of its bodies (None: all of them), and the model of these alone, so many times larger."""
        own = np.flatnonzero((self.body[lv] == b) | (b is None)); return own, {**self.on[lv], 'v': self.on[lv]['v'] * by, 'f': self.on[lv]['f'][own]}

    def fitted(self, lv, pieces, by, whole):
        """One level of an area with its border as a curve: the triangles near it, their numbers and all triangles of the bodies it runs over
        (None: nothing of it is to be a curve; False: too little of it is there), how much of it is painted wrong and how large it ought
        to be (m2, of the model so many times larger). whole: how large it is on the detailed model, body by body."""
        takes, gs, wrong, size, mine = [], [], 0.0, 0.0, np.zeros(len(self.on[lv]['f']), bool)
        for b, boxes, far in pieces:
            own, bone = self.piece(lv, b, by); boxes, far = scaled(boxes, far, by)
            if not len(own):
                continue
            if lv == 'full':
                got = fit(bone, far, boxes); whole[b] = got[3]
            else:
                light = carried(self.piece('full', b, by)[1], far, boxes); near = [(x - (by - 1) * P.ROUND, y + (by - 1) * P.ROUND) for x, y in boxes]; got = fit(bone, next(light), near)
                if got[3] < 0.6 * whole[b]:             # (it has the place at another slant, or closed)
                    got = min(got, fit(bone, next(light), near), key=lambda x: abs(x[3] - whole[b]))
            takes.append(own[got[0]]); gs.append(got[1]); wrong += got[2]; size += got[3]; mine[own] = True
        return (None if not takes else (np.concatenate(takes), np.vstack(gs), mine) if size > LEAST * sum(whole.values()) else False), wrong, size

    def laid(self, lv, marks, pieces, by, whole, known):
        """One level of the areas that are asked together: the model, and for each its mark with the border as a curve (None: the straight one
        stays), how much of it is painted wrong, how large it ought to be."""
        bone, rows = self.piece(lv, None, by)[1], [self.fitted(lv, p, by, w) for p, w in zip(pieces, whole)]; new = [None] * len(marks)
        if any(r[0] for r in rows) and not any(r[0] is False for r in rows) and (sixes := weighed(bone, marks, [r[0] for r in rows], known)):
            most = max((np.abs(six[t]).max() for six in sixes if len(t := crossed(six))), default=0.0); new = [packed(bone, m, six, most) if most else None for m, six in zip(marks, sixes)]
            if not worth(bone, [n or m for n, m in zip(new, marks)], marks, known):
                new = [None] * len(marks)
        return bone, [(n, *r[1:]) for n, r in zip(new, rows)]


def job(arg):
    """All areas of one part: for each its levels with curved borders, and how much of it (share) is painted wrong now and then."""
    rid, model, part, ids, marks, heads = arg; soft = rid.endswith(tidy.SOFT); it = Part(model, part, soft); full, body = it.on['full'], it.body['full']; found, out = asked(rid, model, part, ids, marks, body), []
    together = [k for k in ids if k in heads and not any(h in found for h in heads)]
    for these in [together] * bool(together) + [[k] for k in ids if k not in together]:
        new, whole, rows, k = {k: dict(marks[k]) for k in these}, [{} for _ in these], {k: [] for k in these}, these[0]; by = max(larger(full, marks[h]['full']) for h in these); pieces = [found[k]] if k in found else None; known = soft or k in found
        for lv in it.on:
            some = [h for h in these if 't' in marks[h].get(lv, {})]; old = [marks[h][lv] for h in some]; straight = [{i: m[i] for i in 'tg'} for m in old]; mine = [these.index(h) for h in some]
            if not some:
                continue
            got = it.laid(lv, straight, [pieces[i] for i in mine], by, [whole[i] for i in mine], known) if pieces else None
            if lv == 'full' and (got is None or soft and got[1][0][0] and measured(got[0], got[1][0][0])[0] > LONGER * measured(got[0], straight[0])[0]):       # (it has no rule, or one that is not evened out)
                whole = [{} for _ in these]; pieces = list(itself(full, body, marks, these, by, soft).values()); got = it.laid(lv, straight, pieces, by, whole, known)
            bone, got = got; far = [apart(bone, g or s, m) if g or 'b' in m else 0.0 for (g, *_), s, m in zip(got, straight, old)]
            if any(bool(g) != ('b' in m) or (x > SAME * size if len(these) == 1 else g and g != m) for (g, _, size), m, x in zip(got, old, far)):       # (both sides of a shared border at once)
                for h, (g, wrong, size), s, m in zip(some, got, straight, old):
                    if g or 'b' in m:                   # (its border is a curve now, or was one and is to be none)
                        new[h][lv] = g or s; rows[h].append((lv, wrong / size, size / by ** 2, apart(bone, g, s) / size) if g else (lv, 0.0, 0.0, 0.0))
        out += [(h, new[h], rows[h]) for h in these if rows[h]]
    return out


def main(check=False, only=('',)):
    P.SHEETS = P.Sheets(); jobs, pages = [], {}
    for rid, landmarks, _ in levels.pages():
        page = P.Page(rid); parts = {}
        for l in landmarks:
            k = l['id']
            if not rid.endswith(NOT) and any(o in f'{rid} {k}' for o in only) and 't' in (full := page.marks.get(k, {}).get('full', {})) and 'tube' not in full and not page.marks[k].get('typical_area') and 'curve' not in l:
                parts.setdefault(l['part'], []).append(k)
        for part, ids in parts.items():
            model = rid if part in B.meshes(rid, 'full') else B.bone_home(part)
            if model:
                pages[rid] = page; heads = head_borders.heads_of(page, part) if rid.endswith('_muscles') else []; one = heads if any(k in heads for k in ids) else []; rest = [k for k in ids if k not in one]      # (all heads or none)
                jobs += [(rid, model, part, some, page.marks, heads) for some in [one] * bool(one) + [rest[i:i + shapes.ATONCE] for i in range(0, len(rest), shapes.ATONCE)]]
    new, rows = {}, []
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, mark, row in found:
            new.setdefault(rid, {})[k] = pages[rid].by[k], mark; rows += [(*x, f'{rid} {k}') for x in row]
    if not check:
        for rid, d in new.items():
            pages[rid].write(d)
    for lv, wrong, size, moved, k in sorted(rows, key=lambda x: -max(x[1], x[3] / 3)):
        if wrong > 0.1 or moved > 0.3:
            print(f'{k} {lv}: {size * 1e6:.0f} mm2, {wrong:.0%} of it painted otherwise than it ought to be, {moved:.0%} otherwise than it was')
    n = sum(map(len, new.values()))
    if n <= 30:
        print('\n'.join(f'{rid} {k}' for rid, d in new.items() for k in d))
    print(f'{n} of {sum(len(j[3]) for j in jobs)} areas ' + ('would get' if check else 'got') + ' a curved border'); return n


if __name__ == '__main__':
    flags = sys.argv[1:]; n = main('--check' in flags, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if '--check' in flags and n else 0)
