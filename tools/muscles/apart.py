"""Muscles of the leg and the arm that stood in one another lie side by side (2026-12-28).

The source's muscles were shaped one by one: 38 pairs of neighbours stood 1.5 to 8.6 mm in each other at rest, 22 of them more than 3 mm
(soleus and fibularis longus 8.6, deltoid and triceps 7.7, vastus lateralis and the short head of biceps femoris 6.8). From outside nothing
of it shows, but each of them alone is too thick there, a cut through the limb shows two muscles in one place, and in a Play they pass
through each other. In life a fascia parts them: no place belongs to two muscles.

    python tools/muscles/apart.py             lays them side by side at the full and the medium level (six minutes on four cores)
    python tools/muscles/apart.py --check     -> APART: PASS|FAIL
    (a level, a region: only that one; --all: every pair is printed)

How, for each pair (`pair`):
  - The new common face lies between the two old ones. Each muscle gives way by its share of the thickness the two have there, a tendon
    counts as thin (`STIFF`), so that it keeps its shape and the flesh beside it makes room (`Meet`, `Between`). `!name` in PAIRS keeps
    its shape altogether: a tendon's end or a thin slip that the other muscle has to go round.
  - Only what stood in the other moves. What was seen from outside stays where it was, but for the line where the two surfaces cross,
    which is made even (`rimmed`), and so do the places at which a muscle is attached to its bone (`held_deep`; a bone's name in PAIRS:
    close to it both stay as they are, thin slips on one line of the bone).
  - The faces are cut where they need points, those points are brought to the common face (`flow`, `settled`) and spread evenly in it;
    slivers and folds go (`cleaned`, `evened`, `unfolded`). Where a face would come out through the muscle's own other side it stays
    further back, and a thin sheet of the source that had turned inside out there is put right (`righted`).
  - The tendon mark, the painted areas, the normals and the shading are read or baked again where points moved (`reread`, `looks`,
    `shaded`), landmark pins go with their place (`pins`).
What is left: most pairs under 1 mm, the deepest at the tip of gluteus maximus in vastus lateralis (2 mm, 3 at the medium level). The
light level, seen from afar, stays as it is. Two pairs of tendons under 3 mm were tried and left alone, they came out pinched: biceps
brachii with pectoralis major, brachialis with flexor digitorum profundus. Tendons that dip into a bone they pass (semimembranosus,
semitendinosus, extensor hallucis longus) were tried too: half a tendon would be left, and the bone covers the place.

APART.json keeps what the two muscles of each pair looked like when they had been laid side by side, and how deep they still are: such a
pair is left alone, one of which a muscle was built anew is done again. After any rebuild of these muscles (needs numpy, scipy, trimesh,
embreex), once tools/sheets has run; what comes after it is in the README of this folder."""
import json
import os
import sys
import zlib
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ.setdefault(_k, '1')                                  # (one pair on each core)
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.sparse import coo_matrix, diags, identity  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.sparse.linalg import spsolve  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'sheets'))
sys.path.insert(0, HERE)
import build as S  # noqa: E402
from geom import decode_runs, decode_values, encode_runs, encode_values  # noqa: E402
turn = S.turn

DONE = os.path.join(HERE, 'APART.json')
LEVELS = ('full', 'medium')
MM = .001
WORK = {'full': 1., 'medium': 1.2}                      # (mm) a pair deeper than this in each other is worked on
GAP = {'full': .15 * MM, 'medium': .2 * MM}             # what is left between two muscles
STEP = {'full': .7 * MM, 'medium': 1 * MM}              # the faces are looked at every so much
FLAT = {'full': .35 * MM, 'medium': .5 * MM}            # a point no deeper in the other than this stands on its face
SKIN = {'full': 1. * MM, 'medium': 1.4 * MM}            # a layer thinner than this that the one lays over the other is taken off it
LEFT = {'full': .8 * MM, 'medium': 1.2 * MM}            # what may stand on the other's ground
LONG = {'full': 12 * MM, 'medium': 18 * MM}             # no longer edges where a muscle gives way
SHORT = {'full': 3 * MM, 'medium': 5 * MM}              # nothing is cut finer than this
LOW = {'full': .3 * MM, 'medium': .45 * MM}             # a triangle lower than this is a sliver
OFF = {'full': .25 * MM, 'medium': .4 * MM}             # a point goes only where the face stays this near to it
TURNED = 8                                              # (so many times that where it takes a turned triangle away)
EVEN = {'full': 1.6 * MM, 'medium': 2.2 * MM, 'low': 3 * MM}     # the new face is lit as evenly as this (sigma of the mean of its normals)
ROUNDS = 12                                             # so often its points are moved apart
STIFF = .12                                             # a tendon counts as this much of its thickness when the share is set by which each gives way
LEAST = .1                                              # but each gives way by this share at least
AROUND = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z]) / 1.
AROUND /= np.linalg.norm(AROUND, axis=1)[:, None]       # 26 ways to look at a part
SHOWS = .06 * MM ** 2                                   # so much of a triangle's inner side may be seen
SHEET = .12 * MM                                        # and so thick a sheet is at least where it had turned inside out
HALF = .55                                              # and by no more than this much of its thickness, as long as the other can
BARE = 6 * MM                                           # (Meet.free)
RAYS = np.array([[.36, .48, .8], [-.8, .6, .02], [.1, -.9, .42]])
RAYS /= np.linalg.norm(RAYS, axis=1)[:, None]


REGIONS = {'lower_limb_muscles': ('lower_limb', 'pelvis'), 'upper_limb_muscles': ('upper_limb', 'thorax')}
PAIRS = {
    'lower_limb_muscles': """
        soleus fibularis_longus
        short_head_of_biceps_femoris vastus_lateralis
        gluteus_maximus vastus_lateralis !gluteus_maximus
        gastrocnemius short_head_of_biceps_femoris
        pectineus adductor_brevis femur_r
        biceps_femoris gluteus_maximus
        vastus_lateralis biceps_femoris
        adductor_longus vastus_medialis femur_r !adductor_longus
        biceps_femoris gastrocnemius
        rectus_femoris pectineus
        short_head_of_biceps_femoris plantaris
        piriformis gluteus_minimus !piriformis
        adductor_longus pectineus femur_r
        adductor_longus adductor_brevis femur_r
        popliteus short_head_of_biceps_femoris
        gastrocnemius popliteus
        fibularis_longus extensor_digitorum_longus
        gracilis adductor_longus
        semimembranosus biceps_femoris
        gastrocnemius soleus
        sartorius rectus_femoris
        extensor_digitorum_longus fibularis_brevis
        adductor_longus adductor_magnus femur_r
        adductor_magnus semimembranosus""",
    'upper_limb_muscles': """
        deltoid triceps_brachii
        deltoid infraspinatus
        biceps_brachii deltoid
        subclavius pectoralis_major
        supraspinatus deltoid !supraspinatus
        pectoralis_minor pectoralis_major
        pronator_teres brachialis
        extensor_digitorum extensor_carpi_ulnaris
        extensor_carpi_ulnaris anconeus
        triceps_brachii brachioradialis
        teres_major coracobrachialis
        extensor_digitorum abductor_pollicis_longus
        coracobrachialis triceps_brachii
        flexor_pollicis_longus flexor_digitorum_profundus"""}           # deepest first; a bone: close to it both stay as they are (Meet.free)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-18)


# ---------------------------------------------------------------- a part's surface
class Body:
    """a closed surface: its points once each (q), its triangles (f), where they face"""

    def __init__(self, p, f):
        _, self.first, inv = np.unique(np.round(p, 6), axis=0, return_index=True, return_inverse=True)
        self.inv = inv.ravel()
        self.f = self.inv[f]
        q = self.q = p[self.first].astype(float)
        t = q[self.f]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.area = np.linalg.norm(c, axis=1) / 2
        self.fn = unit(c)
        self.n = np.zeros_like(q)
        for k in range(3):
            np.add.at(self.n, self.f[:, k], c)
        self.n = unit(self.n)
        self.lo, self.hi = q.min(0), q.max(0)
        self.ray = trimesh.Trimesh(q, self.f, process=False).ray

    def holds(self, x):
        """whether the points lie in it: how often a ray leaves it, less how often it enters (two of three rays decide)"""
        n = np.zeros(len(x))
        near = ((x > self.lo) & (x < self.hi)).all(1)
        if near.any():
            y = x[near]
            m = np.zeros(len(y))
            for r in RAYS:
                _, i, t = self.ray.intersects_location(y, np.tile(r, (len(y), 1)), multiple_hits=True)
                m += np.bincount(i, np.sign(self.fn[t] @ r), len(y)) > .5
            n[near] = m
        return n > 1.5

    def leaves(self, x, d):
        """how far it is from points in the body, along d, to where it ends (0: not in it)"""
        far = np.full(len(x), np.inf)
        if len(x):
            at, i, t = self.ray.intersects_location(x, d, multiple_hits=True)
            out = (self.fn[t] * d[i]).sum(1) > 0
            np.minimum.at(far, i[out], np.linalg.norm(at[out] - x[i[out]], axis=1))
        return np.where(np.isfinite(far), far, 0)

    def by(self, x, reach=20 * MM, many=10):
        """for each point the triangles that come into question as the nearest ones (None: the surface is further off than reach)"""
        lo, hi = x.min(0) - reach, x.max(0) + reach
        k = self.around(lo, hi)
        if not len(k):
            return None
        T, y, _ = self.spots(k, 1 * MM)
        return T[cKDTree(y).query(x, k=min(many, len(y)))[1].reshape(len(x), -1)]

    def near(self, x, reach=20 * MM):
        """how far the points are from the surface, and the triangle that is nearest"""
        i = self.by(x, reach) if len(x) else None
        if i is None:
            return np.full(len(x), reach), np.zeros(len(x), int)
        far = to_triangles(x, self.q[self.f][i])
        j = far.argmin(1)
        return far[np.arange(len(x)), j], i[np.arange(len(x)), j]

    def spots(self, k, step):
        """points of the triangles k: which triangle, where, how much of its face each stands for"""
        m = np.clip(np.ceil(np.sqrt(2 * self.area[k]) / step).astype(int), 1, 40)
        T, W, A = [], [], []
        for n in np.unique(m):
            i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
            lower, upper = i + j < n, i + j < n - 1
            u = np.concatenate([i[lower] + 1 / 3, i[upper] + 2 / 3]) / n
            v = np.concatenate([j[lower] + 1 / 3, j[upper] + 2 / 3]) / n
            s = k[m == n]
            T.append(np.repeat(s, len(u)))
            W.append(np.tile(np.stack([1 - u - v, u, v], 1), (len(s), 1)))
            A.append(np.repeat(self.area[s] / len(u), len(u)))
        T, W, A = np.concatenate(T), np.concatenate(W), np.concatenate(A)
        return T, np.einsum('ij,ijk->ik', W, self.q[self.f[T]]), A

    def around(self, lo, hi):
        """the triangles in a box"""
        t = self.q[self.f]
        return np.nonzero(((t.max(1) > lo) & (t.min(1) < hi)).all(1) & (self.area > 0))[0]


def to_triangles(x, t, places=False):
    """the distances of points (n, 3) to triangles (n, k, 3, 3); places: and the nearest places of all"""
    a, b, c = t[:, :, 0], t[:, :, 1], t[:, :, 2]
    p = x[:, None]
    best, at = np.full(t.shape[:2], np.inf), np.zeros(a.shape)

    def take(y, far):
        k = far < best
        best[k], at[k] = far[k], y[k]
    for u, v in ((a, b), (b, c), (c, a)):
        w = v - u
        y = u + np.clip(((p - u) * w).sum(2) / np.maximum((w * w).sum(2), 1e-18), 0, 1)[..., None] * w
        take(y, np.linalg.norm(p - y, axis=2))
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-18)
    h = ((p - a) * n).sum(2)
    y = p - h[..., None] * n
    over = np.ones(t.shape[:2], bool)
    for u, v in ((a, b), (b, c), (c, a)):
        over &= (np.cross(v - u, y - u) * n).sum(2) >= 0
    take(y, np.where(over, np.abs(h), np.inf))
    return (best, at[np.arange(len(x)), best.argmin(1)]) if places else best


def body_of(d):
    return Body(d['POSITION'].astype(float), d['indices'])


def edges(f):
    """the edges of the triangles, each once (the lower number first), and which three each triangle has"""
    e, at = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0, return_inverse=True)
    return e, at.ravel().reshape(3, -1).T


def neighbours(b, mark):
    """the points that an edge joins to a marked one"""
    e, _ = edges(b.f)
    out = np.zeros(len(b.q), bool)
    out[e[mark[e].any(1)]] = True
    return out


# ---------------------------------------------------------------- cutting a part's triangles finer
def cut(d, body, where):
    """cuts edges of a part. where: an edge (two points of the body, the lower number first) -> how far from the first to the second.
    Everything that stands at a point is carried to the new one; the first piece of a triangle keeps the triangle's number"""
    f = d['indices']
    e, at = edges(f)
    a, b = body.inv[e[:, 0]], body.inv[e[:, 1]]
    t = np.array([where.get((p, q) if p < q else (q, p), np.nan) for p, q in zip(a.tolist(), b.tolist())])
    t = np.where(a < b, t, 1 - t)
    go = np.isfinite(t)
    if not go.any():
        return d
    n0, new = len(d['POSITION']), dict(d)
    mid = np.full(len(e), -1)
    mid[go] = n0 + np.arange(go.sum())
    i, j = e[go].T
    for k, x in d.items():
        if k not in ('indices', 'parent'):
            s = t[go].reshape([-1] + [1] * (x.ndim - 1))
            y = x[i].astype(float) * (1 - s) + x[j].astype(float) * s
            y = unit(y) if k in ('NORMAL', '_SNORMAL') else np.rint(y) if x.dtype.kind == 'u' else y
            new[k] = np.concatenate([x, y.astype(x.dtype) if k != 'old' else np.zeros(len(y))])
    v, m, first, rest, of = new['POSITION'].astype(float), mid[at], f.copy(), [], []
    far = lambda a, b: np.linalg.norm(v[a] - v[b])   # noqa: E731
    for r in np.nonzero((m >= 0).any(1))[0]:
        (a, b, c), (x, y, z) = f[r].tolist(), m[r].tolist()
        for _ in range(3):                                      # turned until the cut edges come first
            if x >= 0 and (y >= 0 or z < 0):
                break
            a, b, c, x, y, z = b, c, a, y, z, x
        if y < 0:
            T = [(a, x, c), (x, b, c)]
        elif z < 0:
            T = [(x, b, y), *(((a, x, y), (a, y, c)) if far(a, y) <= far(x, c) else ((a, x, c), (x, y, c)))]
        else:
            T = [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        first[r] = T[0]
        rest += T[1:]
        of += [d['parent'][r]] * (len(T) - 1)
    new['indices'] = np.concatenate([first, np.array(rest, np.int64).reshape(-1, 3)])
    new['parent'] = np.concatenate([d['parent'], np.array(of, np.int64)])
    return new


def refined(d, other, level):
    """no long edges where the part stands in the other"""
    for _ in range(6):
        b = body_of(d)
        k = b.around(other.lo, other.hi)
        if not len(k):
            break
        T, x, _ = b.spots(k, STEP[level])
        hit = b.f[np.unique(T[other.holds(x)])]
        e = edges(hit)[0] if len(hit) else np.zeros((0, 2), int)
        e = e[np.linalg.norm(b.q[e[:, 0]] - b.q[e[:, 1]], axis=1) > LONG[level]]
        if not len(e):
            break
        d = cut(d, b, {tuple(x): .5 for x in e.tolist()})
    return d


def seamed(d, other, level):
    """cuts the edges where they go into the other, along the line on which the two surfaces meet. Returns the part, its body and which of the
    body's points lie in the other (1), on its face (0), outside (-1)"""
    b = body_of(d)
    side = np.where(other.holds(b.q), 1, -1)
    k = np.nonzero(((b.q > other.lo - 1 * MM) & (b.q < other.hi + 1 * MM)).all(1))[0]
    if len(k):
        far, i = other.near(b.q[k])
        same = (b.n[k] * other.fn[i]).sum(1) > -.3
        c = (far < np.where((side[k] > 0) | same, FLAT[level], .02 * MM)) & ~other.holds(b.q[k] + other.fn[i] * (far + .05 * MM)[:, None])
        side[k[c]] = 0
    e, _ = edges(b.f)
    e = e[side[e[:, 0]] * side[e[:, 1]] < 0]
    if not len(e):
        return d, b, side
    a, z = np.where(side[e[:, :1]] < 0, e, e[:, ::-1]).T          # from outside to inside
    w = b.q[z] - b.q[a]
    far = np.linalg.norm(w, axis=1)
    at, i, _ = other.ray.intersects_location(b.q[a], unit(w), multiple_hits=False)
    t = np.full(len(e), np.nan)
    t[i] = np.linalg.norm(at - b.q[a[i]], axis=1) / far[i]
    t = np.where(np.isfinite(t) & (t < 1), t, .5)
    side[a[t * far < FLAT[level]]] = 0
    go = side[a] < 0
    d = cut(d, b, {((p, q) if p < q else (q, p)): (s if p < q else 1 - s) for p, q, s in zip(a[go].tolist(), z[go].tolist(), t[go].tolist())})
    c = body_of(d)
    far, i = cKDTree(b.q).query(c.q)
    return d, c, np.where(far < 1.5e-6, side[i], 0)


def rimmed(d, b, side, level, rounds=8):
    """the line along which the two surfaces cross runs in teeth where they cross at a small angle: its points slide on the muscle's own face
    until the line is even. No triangle may turn over for it"""
    e, at = edges(b.f)
    out = np.bincount(at.ravel(), np.repeat((side[b.f] < 0).any(1), 3), len(e))
    e = e[(out == 1) & (side[e] == 0).all(1)]                    # what lies outside ends at these
    n = len(b.q)
    many = np.bincount(e.ravel(), minlength=n)
    k = np.nonzero((many == 2) & (d['at bone'][b.first] < .5) & (np.bincount(b.inv, minlength=n) == 1))[0]
    if not len(k):
        return d, b, side
    N = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()[k] / 2
    t = np.nonzero(np.isin(b.f, k).any(1) & (b.area > 0))[0]
    q, far, face = b.q.copy(), 2 * FLAT[level], b.q[b.f[b.by(b.q[k], many=24)]]
    for _ in range(rounds):
        go = to_triangles(q[k] + .5 * (N @ q - q[k]), face, True)[1] - b.q[k]
        new = q.copy()
        new[k] = b.q[k] + go * np.minimum(1, far / np.maximum(np.linalg.norm(go, axis=1), 1e-12))[:, None]
        for _ in range(4):
            T = new[b.f[t]]
            bad = np.unique(b.f[t[(unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])) * b.fn[t]).sum(1) < .6]])
            if not len(bad):
                break
            new[bad] = q[bad]
        else:
            break
        q = new
    d = {**d, 'POSITION': q[b.inv], '_was': d['_was'] + (q - b.q)[b.inv]}
    c = body_of(d)
    return d, c, side[b.inv][c.first]


# ---------------------------------------------------------------- where two shall meet
class Between:
    """what two parts have in common, and in it a value that goes from -s on the one's face to 1 - s on the other's (s: the share by which the
    one gives way): a mean over both faces, the near points first (1 / distance^3: between two level faces it rises evenly). Where it is 0
    the two shall meet"""
    CELL, BLOCK, NEAR = 3 * MM, 8 * MM, 7 * MM                      # points further off than NEAR count as one for each cell

    def __init__(self, x, a, v):
        self.x, self.a, self.v = x, a, v
        key = np.column_stack([np.floor(x / self.CELL).astype(np.int64), v > 0])
        _, at, n = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        at = at.ravel()
        self.order = np.argsort(at, kind='stable')
        self.start = np.concatenate([[0], np.cumsum(n)])
        A = np.bincount(at, a)
        self.cells = np.column_stack([np.bincount(at, a * x[:, k]) / A for k in range(3)]), A, np.bincount(at, a * v) / A

    def __call__(self, p):
        val, grad = np.zeros(len(p)), np.zeros((len(p), 3))
        if not len(p):
            return val, grad
        block, at = np.unique(np.floor(p / self.BLOCK).astype(np.int64), axis=0, return_inverse=True)
        order = np.argsort(at.ravel(), kind='stable')
        ends = np.concatenate([[0], np.cumsum(np.bincount(at.ravel()))])
        X, A, V = self.cells
        for c, i, j in zip(block, ends, ends[1:]):
            mid, k = (c + .5) * self.BLOCK, order[i:j]
            near = (np.abs(X - mid) < self.BLOCK / 2 + self.NEAR).all(1)
            m = np.concatenate([self.order[self.start[r]:self.start[r + 1]] for r in np.nonzero(near)[0]] + [np.zeros(0, int)])
            x, a, v = np.concatenate([self.x[m], X[~near]]) - mid, np.concatenate([self.a[m], A[~near]]), np.concatenate([self.v[m], V[~near]])
            for n in range(0, len(k), 256):
                q = p[k[n:n + 256]] - mid
                r2 = np.maximum((q ** 2).sum(1)[:, None] + (x ** 2).sum(1) - 2 * q @ x.T, 1e-11)
                w = a / (r2 * np.sqrt(r2))
                g = -3 * w / r2
                W, S = w.sum(1), w @ v
                dw = g.sum(1)[:, None] * q - g @ x
                dv = (g @ v)[:, None] * q - g @ (v[:, None] * x)
                val[k[n:n + 256]] = S / W
                grad[k[n:n + 256]] = (dv - (S / W)[:, None] * dw) / W[:, None]
        return val, grad


def mean_near(at, x, v, a, reach):
    """the mean of v (at the points x, each standing for the area a) around the places `at`"""
    out = np.zeros(len(at))
    for i in range(0, len(at), 512):
        r2 = ((at[i:i + 512, None] - x[None]) ** 2).sum(2)
        w = a * np.exp(-(r2 - r2.min(1)[:, None]) / (2 * reach ** 2))
        out[i:i + 512] = w @ v / w.sum(1)
    return out


class Meet:
    """what a pair has in common, and the face in which the two shall meet there. parts: twice (body, sides of its points, the body as it was,
    points held by their attachment, how fleshy each point is (0 tendon, 1 belly), 0 when it keeps its shape)"""

    def __init__(self, parts, level, bone=None):
        self.level, self.was, self.bone = level, [p[2] for p in parts], bone
        X, W, N, C, H, F = [], [], [], [], [], []
        for (b, s, own, held, flesh, firm), o, yields in zip(parts, self.was[::-1], [not p[5] for p in parts[::-1]]):
            t = s[b.f]
            k = (t > 0).any(1)
            flat = np.nonzero((t == 0).all(1) & (b.area > 0))[0]
            if len(flat):
                k[flat] = o.holds(b.q[b.f[flat]].mean(1))
            k = np.nonzero(k & (b.area > 0))[0]
            if not len(k):
                break
            i, x, a = b.spots(k, STEP[level])
            deep = np.clip(o.near(x)[0] / (5 * FLAT[level]) - .2, 0, 1)      # where both have the same face it belongs to neither
            deep = deep * deep * (3 - 2 * deep)
            if yields:                                      # (or, where the other keeps its shape, to that one)
                deep[:] = 1
            deep[own.holds(x + b.fn[i] * .1 * MM)] = 0                       # (a fold in the muscle itself)
            X.append(x)
            W.append(a * (deep + 1e-7))
            N.append(k)
            H.append(held[b.f[i]].all(1))
            F.append(b.fn[i])
            i, x, a = b.spots(k, 4 * STEP[level])
            n = b.fn[i]
            thick = np.minimum(b.leaves(x - n * 2e-5, -n), 40 * MM)
            soft = max(firm, 1e-4) * (STIFF + (1 - STIFF) * np.clip(1.5 * flesh[b.f[i]].mean(1) - .25, 0, 1))
            C.append((x, a, thick * soft, np.maximum(HALF * thick / np.maximum(o.near(x)[0], .2 * MM), .02)))
        self.x = np.zeros((0, 3))
        if len(X) < 2:
            return
        v = []
        for k in (0, 1):
            x, a, thick, most = C[k]
            own, his = mean_near(x, x, thick, a, 5 * MM), mean_near(x, C[1 - k][0], C[1 - k][2], C[1 - k][1], 5 * MM)
            u = np.clip(own / np.maximum(own + his, 1e-9), LEAST, 1 - LEAST)
            other = C[1 - k][3][cKDTree(C[1 - k][0]).query(x)[1]]
            u = np.where(most + other > 1, np.clip(u, 1 - other, np.maximum(most, 1 - other)), most / (most + other))      # neither to less than half its thickness
            u = mean_near(x, x, u, a, 3 * MM)
            u = u[cKDTree(x).query(X[k])[1]]                     # the share by which this one gives way
            u = np.where(H[k], u - 1, u)                         # where it is attached the ground is its own
            v.append(-u if k == 0 else u)
        self.area = [float(p[0].area[k].sum()) for p, k in zip(parts, N)]
        self.field = Between(np.concatenate(X), np.concatenate(W), np.concatenate(v))
        self.faces = [(X[k][H[k]], F[k][H[k]]) for k in (0, 1)]
        self.grid()

    def grid(self):
        """points of the face: on a grid in what the two have in common, and, where that is thin, between their faces"""
        field = self.field
        h = {'full': 1 * MM, 'medium': 1.3 * MM}[self.level]
        x, mine = field.x, field.v < 0
        if mine.all() or not mine.any():
            return
        g = np.stack(np.meshgrid(*[np.arange(a, b, h) for a, b in zip(x.min(0) - h, x.max(0) + h)], indexing='ij'), -1).reshape(-1, 3)
        trees = [cKDTree(x[m]) for m in (mine, ~mine)]
        (d0, i), (d1, j) = (t.query(g) for t in trees)
        s = -field.v[mine][i]
        t = field.v[~mine][j]
        g = g[np.abs(d0 * t - d1 * s) < 2.5 * h * (s + t)]
        g = g[self.within(g)]
        for _ in range(4):
            v, d = field(g)
            size = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
            keep = np.abs(v) < 2.5 * h * size
            g = (g - d / size[:, None] * np.clip(v / size, -h, h)[:, None])[keep]
        v, d = field(g)
        g = [g[np.abs(v) < .1 * MM * np.linalg.norm(d, axis=1)]]
        for m, t in ((mine, trees[1]), (~mine, trees[0])):
            a = x[m]
            far, i = t.query(a)
            a, z = a[far < 2.5 * h], t.data[i[far < 2.5 * h]]
            a, z = a[::2], z[::2]
            lo, hi = np.zeros(len(a)), np.ones(len(a))
            up = 1 if m is mine else -1
            for _ in range(7):
                c = (lo + hi) / 2
                short = field(a + (z - a) * c[:, None])[0] * up < 0
                lo, hi = np.where(short, c, lo), np.where(short, hi, c)
            g.append(a + (z - a) * ((lo + hi) / 2)[:, None])
        g = np.concatenate(g)
        self.x = g[self.within(g)]

    def free(self, x):
        """by how much a place may change: not at all close to the bone at which both end as thin slips"""
        if self.bone is None or not len(x):
            return np.ones(len(x))
        t = np.clip(self.bone.near(x)[0] / BARE - 1, 0, 1)
        return t * t * (3 - 2 * t)

    def within(self, x):
        """whether the points lie in what the two have in common"""
        k = self.was[0].holds(x)
        k[k] = self.was[1].holds(x[k])
        return k

    def closed(self, x, other, high):
        """the same for points of the one's own surface, with what stands on the other's face or no higher over it than this"""
        k = other.holds(x)
        if (~k).any():
            k[~k] = other.near(x[~k])[0] < high[~k]
        return k

    def wrong(self, x, sign):
        """how far the points stand on the other's ground (metres, 0 at the face; meant for points in what the two have in common)"""
        v, g = self.field(x)
        return -v * sign / np.maximum(np.linalg.norm(g, axis=1), 1e-9)

    def to(self, x, sign, half):
        """the nearest places where the two shall meet, half the gap back on the own side: the face between them, or a face by which the other
        is attached"""
        half = np.broadcast_to(half, len(x))
        far, i = cKDTree(self.x).query(x)
        y = self.x[i].copy()
        off = far > 8 * MM                                      # (nothing to go to: another place where the two touch)
        for _ in range(3):
            v, g = self.field(y)
            size = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
            y += (g / size[:, None]) * np.clip(-v / size + sign * half, -.5 * MM, .5 * MM)[:, None]
        p, n = self.faces[1 if sign > 0 else 0]
        if len(p):
            h, j = cKDTree(p).query(x)
            k = h < far
            y[k] = p[j[k]] + n[j[k]] * half[k][:, None]
            off &= ~k
        y[off] = x[off]
        return y


# ---------------------------------------------------------------- the faces brought there
def flow(meet, b, move, start, sign):
    """moves points of one face to where the two shall meet, less half the gap: along the way on which the value changes most, or, where that
    leads out of what the two have in common, to the nearest place. start: these begin by going straight in"""
    field, level = meet.field, meet.level
    his = cKDTree(field.x[(field.v * sign > 0) & (field.a > .5 * np.median(field.a))])
    k = np.nonzero(move)[0]
    k = k[meet.wrong(b.q[k], sign) > 0]
    if not len(k):
        return k, b.q[k], 0
    x0 = b.q[k]
    thick = his.query(x0)[0]
    half = np.minimum(GAP[level] / 2, .8 * LEAST * thick)
    x, live = x0 - b.n[k] * (np.minimum(.3 * thick, .4 * MM) * start[k])[:, None], np.ones(len(k), bool)
    for _ in range(80):
        m = np.nonzero(live)[0]
        if not len(m):
            break
        v, g = field(x[m])
        size = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
        left = -v / size + sign * half[m]
        x[m] += (g / size[:, None]) * np.clip(left, -.5 * MM, .5 * MM)[:, None]
        live[m[np.abs(left) < .01 * MM]] = False
    lost = live | (np.linalg.norm(x - x0, axis=1) > 1.3 * thick + .3 * MM) | ~meet.within(x)
    if lost.any():
        x[lost] = meet.to(x0[lost], sign, half[lost])
    x = x0 + (x - x0) * meet.free(x0)[:, None]
    return k, x, int(lost.sum())


def skin(b, side, other, meet, sign):
    """points that lie a hair over the other's face on its own ground: a skin that the one would lay over the other"""
    thin = SKIN[meet.level]
    k = near = np.nonzero((side < 0) & ((b.q > other.lo - 2 * MM) & (b.q < other.hi + 2 * MM)).all(1))[0]
    free = np.zeros(len(b.q), bool)
    if len(k):
        far, i = other.near(b.q[k])
        m = (far < thin) & ((b.n[k] * other.fn[i]).sum(1) > .7)
        k, x = k[m], b.q[k[m]] - other.fn[i[m]] * (far[m] + .05 * MM)[:, None]
        m = meet.within(x)
        k, x = k[m], x[m]
        free[k] = meet.wrong(x, sign) > thin
        low = np.zeros(len(b.q), bool)
        low[near] = far < 1.2 * thin
        e, _ = edges(b.f)
        e = np.concatenate([e, e[:, ::-1]])
        e = e[side[e[:, 1]] < 0]
        for _ in range(4):                                      # its rim, where the skin turns round an edge
            n, m = np.bincount(e[:, 0], minlength=len(b.q)), np.bincount(e[:, 0], free[e[:, 1]], len(b.q))
            more = low & ~free & (m > .5 * n) & (n > 0)
            if not more.any():
                break
            free |= more
    return free


def settled(D, meet, level, rounds=6):
    """looks at the two as they are now: where one still stands deep in the other (LEFT), the faces that lie on the other's ground are cut finer and
    their points brought to where the two meet. d['out']: 1 at the points that lie outside the other, as before, and at those held by an
    attachment; they never move"""
    D, limit = list(D), LEFT[level]
    lo, hi = meet.field.x.min(0) - 1 * MM, meet.field.x.max(0) + 1 * MM
    for r in range(rounds):
        B, done = [body_of(d) for d in D], True
        for i, sign in ((0, 1), (1, -1)):
            b, o = B[i], B[1 - i]
            k = b.around(lo, hi)
            if not len(k):
                continue
            T, x, _ = b.spots(k, 1.4 * STEP[level])
            m = o.holds(x)
            T, x = T[m], x[m]
            m = o.near(x)[0] > limit
            T, x = T[m], x[m]
            m = (meet.wrong(x, sign) > limit / 2) & (meet.free(x) > .98)
            bad = b.f[np.unique(T[m])]
            if not len(bad):
                continue
            d = D[i]
            e = edges(bad)[0]
            e = e[np.linalg.norm(b.q[e[:, 0]] - b.q[e[:, 1]], axis=1) > SHORT[level]]
            d = cut(d, b, {tuple(y): .5 for y in e.tolist()}) if len(e) else dict(d)
            c = body_of(d)
            far, j = cKDTree(b.q).query(c.q)
            new = far > 1.5e-6                                  # (also between two points of the rim, where the face there lies on the other's ground)
            go = (new | (np.isin(j, bad.ravel()) & (d['out'][c.first] < .999))) & meet.within(c.q)
            go &= meet.wrong(c.q, sign) > limit / 4
            k, x, _ = flow(meet, c, go, np.zeros(len(c.q)), sign)
            if not len(k) and not len(e):
                continue
            q = c.q.copy()
            q[k] = x
            d['POSITION'] = q[c.inv]
            k = np.isin(c.inv, k)
            d['met'][k], d['out'][k] = 1, 0
            D[i], done = d, False
        if done:
            break
    return D


def facing(d, b, meet, sign):
    """the way each triangle should face: along the face in which the two meet where it has points there, else as the muscle did"""
    met = d['met'][b.first] > .5
    n = d['NORMAL'][b.first].astype(float)
    n[met] = -sign * unit(meet.field(b.q[met])[1])
    w = np.where(met[b.f].any(1)[:, None], met[b.f], True)
    return unit((n[b.f] * w[..., None]).sum(1)), n, met


def cleaned(d, meet, sign, level):
    """takes out what the cuts and moves left: points closer to each other than they need to be, slivers, faces that are turned over. Only points
    that were made here or brought to the common face go; the rest of the part keeps every point"""
    b = body_of(d)
    once = np.bincount(b.inv, minlength=len(b.q)) == 1
    want, n, met = facing(d, b, meet, sign)
    can = (met | (d['old'][b.first] < .5)) & once & (d['out'][b.first] < .999)
    low, long, off = LOW[level], 2.5 * SHORT[level], OFF[level]
    q, f = b.q, b.f.copy()
    live = b.area > 0
    at = [set() for _ in q]
    for t, r in enumerate(f.tolist()):
        for v in r:
            at[v].add(t)

    def look(T):
        """normals and heights of triangles given by their points"""
        c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        s = np.linalg.norm(c, axis=1)
        m = np.sqrt(np.maximum(((T - T[:, [1, 2, 0]]) ** 2).sum(2).max(1), 1e-20))
        return c / np.maximum(s, 1e-18)[:, None], s / m

    def way(v):
        k = met[v]
        return unit((n[v] * np.where(k.any(1)[:, None], k, True)[..., None]).sum(1))

    def bad(v, T):
        """how far triangles are from what they should be: 1 for each that is turned, up to 1 for a sliver"""
        c, h = look(T)
        return (1 - (c * way(v)).sum(1) > .5) * 1. + np.clip(1 - h / low, 0, 1)

    gone = np.zeros(len(q), bool)
    for _ in range(6):
        T = q[f]
        c, h = look(T)
        ill = live & ((h < low) | ((c * way(f)).sum(1) < .5))
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        ill = np.tile(ill, 3)
        size = np.linalg.norm(q[e[:, 0]] - q[e[:, 1]], axis=1)
        k = np.nonzero(np.tile(live, 3) & can[e].any(1) & (ill | (size < SHORT[level] / 2)))[0]
        todo = k[np.argsort(size[k])]
        done = 0
        for u, v in e[todo].tolist():
            best = None
            for u, v in ((u, v), (v, u)):
                if gone[u] or gone[v] or not can[u] or not once[v]:
                    continue
                tu, tv = at[u], at[v]
                both = tu & tv
                if len(both) != 2:
                    continue
                nu, nv = {x for t in tu for x in f[t]}, {x for t in tv for x in f[t]}
                if len(nu & nv) != 4:                           # (u, v and the two points across the edge)
                    continue
                keep = [t for t in tu if t not in both]
                if not keep:
                    continue
                new = f[keep].copy()
                new[new == u] = v
                X, Y = q[f[list(tu)]], q[new]
                if ((Y - q[v]) ** 2).sum(2).max() > long ** 2 and ((Y - q[v]) ** 2).sum(2).max() > ((X - q[u]) ** 2).sum(2).max():
                    continue
                before, after = bad(f[list(tu)], X), bad(new, Y)
                if after.sum() > before.sum() - 1e-6 and not (after.max() <= 1e-6):
                    continue
                gain = before.sum() - after.sum()
                if to_triangles(q[u][None], Y[None])[0].min() > (off if gain < .5 else TURNED * off):
                    continue
                if best is None or gain > best[0]:
                    best = gain, u, v, both, keep
            if best is None:
                continue
            _, u, v, both, keep = best
            for t in both:
                live[t] = False
                for x in f[t].tolist():
                    at[x].discard(t)
            for t in keep:
                f[t][f[t] == u] = v
                at[v].add(t)
            at[u] = set()
            gone[u] = True
            done += 1
        # edges turned the other way across their two triangles, where that is better
        for u, v in e[todo].tolist():
            if gone[u] or gone[v]:
                continue
            both = list(at[u] & at[v])
            if len(both) != 2 or not (met[f[both]].any(1).all() or can[[u, v]].all()):
                continue
            s, t = both
            r = f[s].tolist()
            i = r.index(u)
            if r[(i + 1) % 3] != v:                             # s: u, v, x; t: v, u, y
                s, t = t, s
                r = f[s].tolist()
                i = r.index(u)
                if r[(i + 1) % 3] != v:
                    continue
            x = r[(i + 2) % 3]
            y = [w for w in f[t].tolist() if w not in (u, v)]
            if len(y) != 1 or y[0] == x or at[x] & at[y[0]] or not once[[u, v, x, y[0]]].all():
                continue
            y = y[0]
            old, new = f[[s, t]], np.array([[u, y, x], [y, v, x]])
            before, after = bad(old, q[old]).sum(), bad(new, q[new]).sum()
            if after < before - .05:
                m = (q[u] + q[v]) / 2
                if to_triangles(m[None], q[new][None])[0].min() > (off if after > before - .5 else TURNED * off):
                    continue
                at[v].discard(s), at[u].discard(t), at[y].add(s), at[x].add(t)
                f[s], f[t] = new
                done += 1
        if not done:
            break
    raw = np.full(len(q), -1)
    raw[b.inv] = np.arange(len(b.inv))
    F = d['indices'].copy()
    t = np.nonzero((f != b.f).any(1) & live)[0]
    F[t] = np.where(f[t] == b.f[t], F[t], raw[f[t]])
    return kept(d, F, live)


def kept(d, F, live):
    """the part with these triangles (F), of which only the live ones stay, and without points that none of them uses"""
    n, new = len(d['POSITION']), {}
    F = F[live]
    used = np.unique(F)
    at = np.full(n, -1)
    at[used] = np.arange(len(used))
    for k, x in d.items():
        if k == 'parent':
            new[k] = x[live]
        elif k == 'indices':
            new[k] = at[F]
        elif isinstance(x, np.ndarray) and len(x) == n:
            new[k] = x[used]
        else:
            new[k] = x
    return new


def without_fins(d):
    """two triangles back to back on the same three points are no part of a surface: both go"""
    while True:
        b = body_of(d)
        way = (np.roll(b.f, -1, 1) > b.f).sum(1) == 2           # (which way round it goes, seen from its lowest point)
        key = np.unique(np.sort(b.f, 1), axis=0, return_inverse=True)[1].ravel()
        true = b.area > 0
        pairs = np.minimum(np.bincount(key, way & true), np.bincount(key, ~way & true))
        g = np.where(true, 2 * key + way, -1)
        order = np.argsort(g, kind='stable')
        rank = np.empty(len(g), int)
        rank[order] = np.arange(len(g)) - np.searchsorted(g[order], g[order])
        fin = true & (rank < pairs[key])
        if not fin.any():
            return d
        d = kept(d, d['indices'], ~fin)


def evened(d, meet, sign, rounds=ROUNDS):
    """the points where the two meet move apart in that face until the triangles are even: no folds, no slivers"""
    b = body_of(d)
    k = np.nonzero(d['met'][b.first] > .99)[0]
    if not len(k):
        return d
    e, _ = edges(b.f)
    n = len(b.q)
    W = coo_matrix((np.ones(2 * len(e)), (np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]))), shape=(n, n)).tocsr()[k]
    m = np.asarray(W.sum(1)).ravel()[:, None]
    q = b.q.copy()
    on = np.abs(meet.wrong(q[k], sign)) < GAP[meet.level]       # (the others lie on a face by which the other is attached)
    on &= meet.free(q[k]) > .98
    k, W, m = k[on], W[on], m[on]
    old = d['_was'][b.first]                                    # (the place on the muscle as it was goes along)
    for _ in range(rounds):
        x = q[k] + .5 * (W @ q / m - q[k])
        v, g = meet.field(x)
        size = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
        x += (g / size[:, None]) * np.clip(-v / size + sign * GAP[meet.level] / 2, -.5 * MM, .5 * MM)[:, None]
        ok = meet.within(x)
        w = old[k] + .5 * (W @ old / m - old[k])
        q[k[ok]] = x[ok]
        old[k[ok]] = w[ok]
    d = dict(d)
    d['POSITION'], d['_was'] = q[b.inv], old[b.inv]
    return d


def unfolded(d, meet, sign, level, lay=True, rounds=8):
    """where faces are still turned over (a thin tongue drawn back out of the other), their points are laid evenly between the points around them,
    like a skin, and brought back to the common face (lay). Each place is judged for itself: less must be turned there than before, and it may
    not stand deeper on the other's ground"""
    b = body_of(d)
    e, _ = edges(b.f)
    n = len(b.q)
    N = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    want, _, met = facing(d, b, meet, sign)
    free = (met | (d['old'][b.first] < .5)) & (d['out'][b.first] < .999)
    q, old = b.q.copy(), d['_was'][b.first]
    touched = met[b.f].any(1) & (b.area > 0)

    def turned(q):
        t = q[b.f]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        a = np.linalg.norm(c, axis=1)
        return np.where(touched & ((c / np.maximum(a, 1e-18)[:, None] * want).sum(1) < .5), a / 2, 0)

    def deep(x):
        w, k = np.zeros(len(x)), meet.within(x)
        w[k] = meet.wrong(x[k], sign)
        return w
    for rings in range(rounds):
        bad = turned(q)
        if not bad.any():
            break
        S = np.zeros(n, bool)
        S[b.f[bad > 0]] = True
        for _ in range(rings):
            S |= (N @ S.astype(float)) > 0
        S &= free
        k = np.nonzero(S)[0]
        if not len(k):
            continue
        A = N[k]
        L = (diags(np.asarray(A.sum(1)).ravel()) - A[:, k]).tocsc()
        x = np.concatenate([q, old], 1)                         # (the place on the muscle as it was goes along)
        x = spsolve(L + 1e-6 * identity(len(k), format='csc'), A[:, ~S] @ x[~S] + 1e-6 * x[k]).reshape(len(k), 6)
        new = q.copy()
        new[k] = laid(meet, x[:, :3], sign) if lay else x[:, :3]
        many, part = connected_components(A[:, k], directed=False)
        of = np.full(n, -1)
        of[k] = part
        t = of[b.f].max(1)                                      # (the free points of a triangle all belong to one place)
        less = np.bincount(t[t >= 0], turned(new)[t >= 0], many) < .98 * np.bincount(t[t >= 0], bad[t >= 0], many)
        for w, m in ((deep(q[k]), 1), (deep(new[k]), -1)):
            top = np.zeros(many)
            np.maximum.at(top, part, w)
            most = np.maximum(top, LEFT[level] * (.5 if lay else 1)) if m > 0 else most
        go = (less & (top <= most + 1e-6))[part]
        q[k[go]], old[k[go]] = new[k[go]], x[go, 3:]
    d = dict(d)
    d['POSITION'], d['_was'] = q[b.inv], old[b.inv]
    return d


def inside_out(q, f, k):
    """for the triangles k: how much of each can be seen from behind, where nothing of the part hides it (0 to 1: four places, 13 views). There the
    part's inner side shows"""
    t = q[f[k]]
    n = unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    i, j = np.nonzero(n @ AROUND.T < -.15)
    m = t.mean(1)
    x = np.concatenate([m[None], (t.transpose(1, 0, 2) + m) / 2])
    ray = trimesh.Trimesh(q, f, process=False).ray
    free = np.zeros(len(i))
    for y in x if len(i) else ():
        free += ~ray.intersects_any(y[i] + (AROUND[j] - n[i]) * .002 * MM, AROUND[j])
    return np.bincount(i, free, len(k)) / np.maximum(np.bincount(i, minlength=len(k)), 1) / 4


def righted(d, o, rounds=16):
    """(o: the part as it was) where a face was drawn through the part's own other side its inner side shows. The points there go back towards the place where they stood,
    and those around them a part of the way, until it does not. What still shows then showed in the source, too, where a sheet is thin: its two
    sides change places, and lie SHEET apart"""
    b = body_of(d)
    old, e, f = d['_was'][b.first], edges(b.f)[0], b.f
    way = b.q - old
    k = np.nonzero((cKDTree(o.q[o.f].mean(1)).query(b.q[f].mean(1))[0] > 2e-6) & (b.area > .02 * MM ** 2))[0]
    if not len(k):
        return d
    i = k[inside_out(old, f, k) * b.area[k] < SHOWS]
    much, q = np.ones(len(b.q)), b.q
    for _ in range(rounds):
        ill = i[inside_out(q, f, i) * b.area[i] > SHOWS]
        if not len(ill):
            break
        at = np.unique(f[ill])
        much[at] = np.maximum(much[at] - .25, 0)
        for _ in range(4):
            low = much.copy()
            np.minimum.at(low, e[:, 0], much[e[:, 1]] + .3)
            np.minimum.at(low, e[:, 1], much[e[:, 0]] + .3)
            much = low
        q = old + way * much[:, None]
    k = np.nonzero((cKDTree(q[np.unique(f[k])]).query(q[f].mean(1))[0] < 4 * MM) & (b.area > .02 * MM ** 2))[0]
    for _ in range(rounds):
        ill = k[inside_out(q, f, k) * b.area[k] > SHOWS]
        if not len(ill):
            break
        t = q[f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(n, axis=1)
        n /= np.maximum(area, 1e-18)[:, None]
        m = t[ill].mean(1)
        x, hit, o = trimesh.Trimesh(q, f, process=False).ray.intersects_location(m + n[ill] * .001 * MM, n[ill], multiple_hits=False)
        far, hit = np.linalg.norm(x - m[hit], axis=1), ill[hit]
        g = (far < 3 * MM) & ((n[o] * n[hit]).sum(1) < -.2)     # (the other side of the sheet stands in front of this one)
        far, hit = far[g], hit[g]
        go, all_ = np.zeros_like(q), np.zeros(len(q))
        for c in range(3):
            np.add.at(go, f[hit, c], n[hit] * ((far + SHEET) / 2 * area[hit])[:, None])
            np.add.at(all_, f[:, c], area)
        q = q + go / np.maximum(all_, 1e-18)[:, None]
    return flipped({**d, 'POSITION': q[b.inv]}, k)


def flipped(d, k):
    """where one of the triangles k still shows its back, the edge that it shares with a neighbour runs the other way, if that hides it"""
    b = body_of(d)
    q, f, once = b.q, b.f.copy(), np.bincount(b.inv, minlength=len(b.q)) == 1
    raw = np.full(len(q), -1)
    raw[b.inv] = np.arange(len(b.inv))
    F = d['indices'].copy()

    def back(f, k):
        t = q[f[k]]
        return float((inside_out(q, f, k) * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2).sum())
    for s in k[inside_out(q, f, k) * b.area[k] > SHOWS]:
        best = None
        for c in range(3):
            u, v, x = np.roll(f[s], -c)
            t = np.nonzero((f == u).any(1) & (f == v).any(1))[0]
            t = t[t != s]
            if len(t) != 1:
                continue
            y = [w for w in f[t[0]] if w not in (u, v)]
            if len(y) != 1 or y[0] == x or not once[[u, v, x, y[0]]].all() or ((f == x).any(1) & (f == y[0]).any(1)).any():
                continue
            two, g = np.array([s, t[0]]), f.copy()
            g[two] = [[u, y[0], x], [y[0], v, x]]
            left = back(g, two)
            if left < .5 * back(f, two) and (best is None or left < best[0]):
                best = left, g, two
        if best:
            f = best[1]
            F[best[2]] = raw[f[best[2]]]
    return {**d, 'indices': F}


def laid(meet, x, sign):
    """points near the common face brought onto it, less half the gap"""
    y = x.copy()
    for _ in range(6):
        v, g = meet.field(y)
        size = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
        y += (g / size[:, None]) * np.clip(-v / size + sign * GAP[meet.level] / 2, -.5 * MM, .5 * MM)[:, None]
    ok = meet.within(y) & (np.linalg.norm(y - x, axis=1) < 2.5 * MM)
    return np.where(ok[:, None], y, x)


def held_deep(D, was, level):
    """the points by which a part is attached to a bone (d['at bone']: 1), where that place lies deep in the other: there the other gives way.
    Where both are attached at one place, or lie side by side on the bone, neither is bound; nor by a corner of under 30 mm2"""
    at, out = [d['POSITION'][d['at bone'] > .5].astype(float) for d in D], []
    for d, b, o, other in zip(D, was, at[::-1], was[::-1]):
        h = np.zeros(len(b.q), bool)
        k = np.nonzero((d['at bone'][b.first] > .5) & ((b.q > other.lo) & (b.q < other.hi)).all(1))[0]
        k = k[other.holds(b.q[k])]
        if len(k):
            free = other.near(b.q[k])[0] < 4 * FLAT[level]
            if len(o):
                free |= cKDTree(o).query(b.q[k])[0] < 3 * MM
            h[k[~free]] = True
            t = np.nonzero(h[b.f].all(1))[0]
            n, m = len(b.q), b.f[t]
            lab = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[m[:, 0], m[:, 1]], np.r_[m[:, 1], m[:, 2]])), shape=(n, n)), directed=False)[1]
            size = np.bincount(lab[m[:, 0]], b.area[t], n) if len(t) else np.zeros(n)
            h &= size[lab] > 30 * MM ** 2
        out.append(h[b.inv].astype(float))
    return out


def tucked(d, firm, level, reach=.6 * MM):
    """the thin layer that a part lays round the end of the one that keeps its shape is laid just inside that one, so that it counts as its ground"""
    long = {'full': 4 * MM, 'medium': 6 * MM}[level]
    for _ in range(6):
        b = body_of(d)
        k = b.around(firm.lo - reach, firm.hi + reach)
        if not len(k):
            return d
        T, x, _ = b.spots(k, STEP[level])
        hit = edges(b.f[np.unique(T[(firm.near(x)[0] < reach) | firm.holds(x)])])[0]
        hit = hit[np.linalg.norm(b.q[hit[:, 0]] - b.q[hit[:, 1]], axis=1) > long]
        if not len(hit):
            break
        d = cut(d, b, {tuple(x): .5 for x in hit.tolist()})
    b = body_of(d)
    k = np.nonzero(((b.q > firm.lo - reach) & (b.q < firm.hi + reach)).all(1))[0]
    k = k[~firm.holds(b.q[k])]
    if len(k):
        far, i = firm.near(b.q[k])
        at, hit, _ = firm.ray.intersects_location(b.q[k], -b.n[k], multiple_hits=False)
        behind = np.zeros(len(k), bool)
        behind[hit] = np.linalg.norm(at - b.q[k[hit]], axis=1) < 1.6 * reach
        m = behind & (far < reach) & ((b.n[k] * firm.fn[i]).sum(1) > .3)
        q = b.q.copy()
        q[k[m]] -= firm.fn[i[m]] * (far[m] + .4 * MM)[:, None]
        d = {**d, 'POSITION': q[b.inv]}
    return d


def pair(D, level, bone=None, firm=(1., 1.)):
    """lays two parts (their arrays) side by side. Returns them, and the face in which they meet (none: they have nothing in common).
    bone: close to this one they stay as they are, thin slips on one line of the bone. firm: 0 for the one that keeps its shape"""
    D = [{**d, 'old': d.get('old', np.ones(len(d['POSITION'])))} for d in D]
    D = [tucked(d, body_of(o), level) if not f else d for d, o, f in zip(D, D[::-1], firm[::-1])]
    was = [body_of(d) for d in D]
    D = [{**d, 'held': h, 'old': d.get('old', np.ones(len(h)))} for d, h in zip(D, held_deep(D, was, level))]
    D = [dict(refined(d, o, level)) for d, o in zip(D, was[::-1])]
    P = []
    for i in (0, 1):
        D[i], b, s = seamed(D[i], was[1 - i], level)
        D[i], b, s = rimmed(D[i], b, s, level)
        P.append((b, s, was[i], D[i]['held'][b.first] > .5, D[i]['COLOR_0'][b.first, 3] / 65535, firm[i]))
    meet = Meet(P, level, bone)
    if not len(meet.x):
        return None, None
    note = []
    for i, sign in ((0, 1), (1, -1)):
        b, s, _, held = P[i][:4]
        s = np.where(skin(b, s, was[1 - i], meet, sign) & ~held, 0, s)
        rim = (s == 0) & neighbours(b, s < 0)
        k, x, lost = flow(meet, b, (s >= 0) & ~rim & ~held, s > 0, sign)
        q = b.q.copy()
        q[k] = x
        met = np.zeros(len(q))
        met[k] = 1
        D[i] = {**D[i], 'POSITION': q[b.inv], 'out': ((s < 0) | held | rim)[b.inv].astype(float), 'met': met[b.inv]}
        D[i] = evened(D[i], meet, sign)
        note.append((len(k), lost, float(b.area[held[b.f].all(1)].sum())))
    D = settled(D, meet, level)
    for _ in range(2):
        D = [unfolded(evened(cleaned(d, meet, sign, level), meet, sign), meet, sign, level) for d, sign in zip(D, (1, -1))]
    D = [righted(without_fins(unfolded(d, meet, sign, level, lay=False)), o) for d, sign, o in zip(D, (1, -1), was)]
    return D, (meet, was, note)


def depth(a, b, level, bone=None):
    """how deep two bodies stand in each other (mm), and where"""
    lo, hi = np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi)
    best = 0., None
    if (lo < hi).all():
        for one, other in ((a, b), (b, a)):
            k = one.around(lo, hi)
            if len(k):
                x = one.spots(k, 1.4 * STEP[level])[1]
                x = x[other.holds(x)]
                if bone is not None and len(x):
                    x = x[bone.near(x)[0] > 2 * BARE]
                if len(x):
                    far = other.near(x)[0]
                    if far.max() / MM > best[0]:
                        best = far.max() / MM, x[far.argmax()]
    return best


# ---------------------------------------------------------------- all pairs, all levels
def bones_of(region, level, _kept={}):
    if (region, level) not in _kept:
        _kept[region, level] = {n: Body(v, f) for r in REGIONS[region] for n, (v, f) in S.bones(os.path.join(ROOT, 'models', r, f'{r}_{level}.glb')).items()
                                if not n.endswith('_l')}
    return _kept[region, level]


def at_bone(job):
    """1 at the points that lie on or in a bone and look at it"""
    region, level, d = job
    b = body_of(d)
    out = np.zeros(len(b.q))
    for o in bones_of(region, level).values():
        k = np.nonzero(((b.q > o.lo - 3 * MM) & (b.q < o.hi + 3 * MM)).all(1))[0]
        if len(k):
            far, i = o.near(b.q[k])
            out[k[o.holds(b.q[k]) | ((far < 2.5 * MM) & ((b.n[k] * o.fn[i]).sum(1) < -.3))]] = 1
    return out[b.inv]


def one_pair(job):
    region, level, D, bone, firm = job
    bone = bone and bones_of(region, level)[bone]
    was = [body_of(d) for d in D]
    before = depth(*was, level, bone)[0]
    if before < WORK[level]:
        return None, f'{before:.2f} mm: left as it is'
    n = [len(d['indices']) for d in D]
    new, by = pair(D, level, bone, firm)
    if new is None:
        return None, f'{before:.2f} mm: nothing to go by'
    meet = by[0]
    after, at = depth(*[body_of(d) for d in new], level, bone)
    seen, where, much = changed(new, meet, was, level)
    go = [np.linalg.norm(d['POSITION'].astype(float) - d['_was'], axis=1).max() / MM for d in new]
    return new, (f"{before:.2f} -> {after:.2f} mm{'' if at is None else ' at ' + str(at.round(3).tolist())}; drawn back by up to {go[0]:.1f} and {go[1]:.1f}; "
                 f"triangles {n[0]} -> {len(new[0]['indices'])}, {n[1]} -> {len(new[1]['indices'])}; seen from outside: {seen:.2f} mm at {None if where is None else where.round(3).tolist()}, {much:.0f} mm2 over .3; inner side seen: {sum(shows(body_of(d), b) for d, b in zip(new, was)):.0f} mm2 ({sum(shows(b, body_of(d)) for d, b in zip(new, was)):.0f} before)")


def changed(D, meet, was, level):
    """how far what was seen of the two (what did not stand in the other) lies from their faces now: mm, where, mm2 over 0.3 mm"""
    new = [body_of(d) for d in D]
    lo, hi = meet.field.x.min(0) - 3 * MM, meet.field.x.max(0) + 3 * MM
    off, where, wide = 0., None, 0.
    for a, b in (was, was[::-1]):
        _, x, w = a.spots(a.around(lo, hi), 1.4 * STEP[level])
        i = ~b.holds(x)
        x, w = x[i], w[i]
        far = np.minimum(new[0].near(x)[0], new[1].near(x)[0])
        wide += w[far > .3 * MM].sum()
        if len(far) and far.max() > off:
            off, where = far.max(), x[far.argmax()]
    return off / MM, where, wide / MM ** 2


def shows(a, b):
    """how much of the inner side of a part shows (mm2), of the triangles that it has and b, the same part before or after, does not have"""
    k = np.nonzero((cKDTree(b.q[b.f].mean(1)).query(a.q[a.f].mean(1))[0] > 2e-6) & (a.area > 0))[0]
    return float((inside_out(a.q, a.f, k) * a.area[k]).sum()) / MM ** 2 if len(k) else 0.


def carried(marks, pid, level, d):
    """the areas painted on a part, as a value at each of its points (1: not in a painted triangle), and which triangles are painted"""
    f, tri = d['indices'], {}
    for k in marks.of(pid):
        m = marks.areas[k].get(level)
        if m:
            tri[k] = np.isin(np.arange(len(f)), decode_runs(m['t']))
            v = np.ones(len(d['POSITION']))
            v[sorted(set(f[tri[k]].ravel().tolist()))] = decode_values(m['g'])
            d['mark ' + k] = v
    return tri


def painted(marks, level, d, tri):
    """and back into the file's way: which triangles, the values at their points"""
    for k in [x[5:] for x in d if x.startswith('mark ')]:
        v = d.pop('mark ' + k)
        t = np.nonzero(tri[k][d['parent']])[0]
        t = t[(v[d['indices'][t]] < 0).any(1)]
        at = np.unique(d['indices'][t])
        marks.areas[k][level] = {'t': encode_runs(t.tolist()), 'g': encode_values(v[at].tolist())}


def reread(d, o):
    """the tendon mark and the painted areas at the points that were moved or made, read off the part as it was (o) at the place nearest to them,
    so that their borders run as they did; the normals at the place where they stood; and for every changed triangle which of the old ones it
    lies on (d['parent'])"""
    p, f = d['POSITION'].astype(float), d['indices']
    k = np.nonzero(cKDTree(o['POSITION'].astype(float)).query(p)[0] > 2e-6)[0]
    if not len(k):
        return
    b = Body(o['POSITION'].astype(float), o['indices'])
    T, y, _ = b.spots(np.nonzero(b.area > 0)[0], 1.5 * MM)
    tree, t = cKDTree(y), o['POSITION'][o['indices']].astype(float)

    def under(x, n):
        """the triangle of the old part that lies nearest and looks the same way, and the weights of its corners"""
        c = T[tree.query(x, k=24)[1]]
        A, B, C = t[c][:, :, 0], t[c][:, :, 1], t[c][:, :, 2]
        h = ((x[:, None] - A) * b.fn[c]).sum(2)
        q = x[:, None] - h[..., None] * b.fn[c]
        a2 = 2 * b.area[c]
        w = np.stack([(np.cross(C - B, q - B) * b.fn[c]).sum(2) / a2, (np.cross(A - C, q - C) * b.fn[c]).sum(2) / a2], 2)
        w = np.concatenate([w, 1 - w.sum(2, keepdims=True)], 2)
        w = np.maximum(w, 0)
        w /= w.sum(2, keepdims=True)
        z = np.einsum('ijk,ijkl->ijl', w, t[c])
        s = np.linalg.norm(z - x[:, None], axis=2) + 50 * MM * ((b.fn[c] * n[:, None]).sum(2) < .1)
        j = s.argmin(1)
        r = np.arange(len(x))
        return c[r, j], w[r, j]
    n = unit(d['NORMAL'][k].astype(float))
    c, w = under(p[k], n)
    e = o['indices'][c]
    r = np.nonzero(np.isin(f, k).any(1))[0]
    d['parent'][r] = under(p[f[r]].mean(1), unit(d['NORMAL'][f[r]].astype(float).mean(1)))[0]
    d['COLOR_0'] = d['COLOR_0'].copy()
    d['COLOR_0'][k, 3] = np.rint((o['COLOR_0'][e, 3].astype(float) * w).sum(1))
    for x in d:
        if x.startswith('mark '):
            d[x][k] = (o[x][e] * w).sum(1)
    c, w = under(d['_was'][k], n)
    e = o['indices'][c]
    for x in ('NORMAL', '_SNORMAL'):
        d[x] = d[x].copy()
        d[x][k] = unit((o[x][e].astype(float) * w[..., None]).sum(1))


def pairs_of(region):
    """[(part, part, bone or None, (0 for the one that keeps its shape, else 1) twice)]"""
    out = []
    for p in PAIRS[region].split('\n'):
        w = p.split()
        if w:
            out.append((*(f'muscle.{x}_r' for x in w[:2]), next((x for x in w[2:] if x[0] != '!'), None), tuple(0. if '!' + x in w else 1. for x in w[:2])))
    return out


def stamp(d):
    """what a part's shape looks like, in eight letters"""
    return f"{zlib.crc32(d['indices'].astype(np.uint32).tobytes(), zlib.crc32(d['POSITION'].astype(np.float32).tobytes())):08x}"


def keep(done):
    with open(DONE, 'w', encoding='utf-8') as f:
        f.write(json.dumps(done, indent=1, sort_keys=True).replace('[\n    ', '[').replace(',\n    ', ', ').replace('\n   ]', ']') + '\n')


def noted(files, region, part):
    """after another tool has changed one part: the state kept of the pairs with it. It must not stand deeper in its neighbours than before"""
    with open(DONE, encoding='utf-8') as f:
        done = json.load(f)
    for level in LEVELS:
        P, D = files[level]['parts'], done[region][level]
        for name in D:
            ids = [f'muscle.{x}_r' for x in name.split(' x ')]
            if part in ids:
                far = depth(*(body_of(P[i]) for i in ids), level)[0]
                if far > D[name][2] + .05:
                    raise SystemExit(f'{name}, {level}: {far:.2f} mm in each other, {D[name][2]} before')
                D[name] = [*(stamp(P[i]) for i in ids), D[name][2]]
    keep(done)


def main():
    pick = [a for a in sys.argv[1:] if not a.startswith('--')]
    levels = [x for x in LEVELS if x in pick] or list(LEVELS)
    regions = [x for x in REGIONS if x in pick] or list(REGIONS)
    F, M = {}, {r: S.Marks(os.path.join(ROOT, 'models', r)) for r in regions}
    for r in regions:
        for lv in turn.LEVELS:
            path = os.path.join(ROOT, 'models', r, f'muscles_{lv}.glb')
            j, b = turn.read_glb(path)
            F[r, lv] = dict(j=j, b=b, path=path, parts=turn.parts_of(j, b), new={})
    T = [(r, lv, *t) for lv in levels for r in regions for t in pairs_of(r)]
    name = lambda t: f'{t[2][7:-2]} x {t[3][7:-2]}'             # noqa: E731
    done = json.load(open(DONE, encoding='utf-8')) if os.path.exists(DONE) else {}

    def now(t):
        """how the two of a pair look, and what was kept of them"""
        return [stamp(F[t[0], t[1]]['parts'][i]) for i in t[2:4]], done.get(t[0], {}).get(t[1], {}).get(name(t), [None, None, 0])
    with ProcessPoolExecutor(4) as pool:
        def deep(T):
            """how deep the two of each pair stand in each other"""
            return zip(T, pool.map(checked, [(t[1], t[0], [{k: F[t[0], t[1]]['parts'][i][k] for k in ('POSITION', 'indices')} for i in t[2:4]], t[4]) for t in T]))
        if '--check' in sys.argv:
            bad = 0
            for t, (far, at) in deep(T):
                wrong = far > max(WORK[t[1]], now(t)[1][2] + .05)
                bad += wrong
                if wrong or '--all' in sys.argv:
                    print(f'{t[1]:6s} {name(t)}: {far:.2f} mm' + ('' if at is None else f' at {at.round(3).tolist()}'))
            print('APART:', 'FAIL' if bad else 'PASS')
            sys.exit(1 if bad else 0)
        todo = [t for t in T if now(t)[0] != now(t)[1][:2]]
        ids = sorted({(r, lv, i) for r, lv, a, b, *_ in todo for i in (a, b)})
        tri, first = {}, {}
        for (r, lv, i), bone in zip(ids, pool.map(at_bone, [(r, lv, {k: F[r, lv]['parts'][i][k] for k in ('POSITION', 'indices')}) for r, lv, i in ids])):
            d = dict(F[r, lv]['parts'][i])
            d['_was'], d['parent'] = d['POSITION'].astype(float), np.arange(len(d['indices']))
            tri[r, lv, i] = carried(M[r], i, lv, d)
            first[r, lv, i] = dict(d)
            ends = [v < 0 for k, v in d.items() if k.startswith('mark ') and k.split('@')[0].rsplit('.', 1)[1] in ('origin', 'insertion')]
            d['at bone'] = bone * np.any(ends, axis=0) if ends else np.zeros(len(bone))
            F[r, lv]['parts'][i] = d
        run = {}
        while todo or run:
            busy = {(t[0], t[1], i) for t in run.values() for i in t[2:4]}
            for t in list(todo):                                # a pair waits for the earlier ones of its two muscles
                k = {(t[0], t[1], i) for i in t[2:4]}
                if not k & busy and len(run) < 8:
                    todo.remove(t)
                    run[pool.submit(one_pair, (t[0], t[1], [F[t[0], t[1]]['parts'][i] for i in t[2:4]], *t[4:]))] = t
                busy |= k
            for f in wait(run, return_when=FIRST_COMPLETED)[0]:
                t = run.pop(f)
                new, line = f.result()
                print(f'{t[1]:6s} {name(t)}: {line}', flush=True)
                for i, d in zip(t[2:4], new or ()):
                    F[t[0], t[1]]['parts'][i] = F[t[0], t[1]]['new'][i] = d
        for t, (far, _) in deep([t for t in T if {t[2], t[3]} & set(F[t[0], t[1]]['new'])]):
            done.setdefault(t[0], {}).setdefault(t[1], {})[name(t)] = [*now(t)[0], round(float(far), 2)]
    for r in regions:
        folder, moved = os.path.join(ROOT, 'models', r), {}
        for lv in levels:
            G = F[r, lv]
            for i, d in G['new'].items():
                reread(d, first[r, lv, i])
                painted(M[r], lv, d, tri[r, lv, i])
                looks(d, lv)
                if lv == 'full':
                    moved[i] = d
            if G['new']:
                shaded(G['parts'], sorted(G['new']), r, lv)
                turn.write_glb(G['path'], G['j'], G['b'], G['new'])
        if moved:
            pins(M[r], moved, {i: first[r, 'full', i] for i in moved})
        if any(F[r, lv]['new'] for lv in levels) and len(levels) == len(LEVELS):    # (one level alone is only a trial)
            M[r].write()
            S.enter(folder, {lv: F[r, lv] for lv in turn.LEVELS}, {})
    if len(levels) == len(LEVELS):
        keep(done)


def checked(job):
    level, region, D, bone = job
    return depth(*[body_of(d) for d in D], level, bone and bones_of(region, level)[bone])


def looks(d, level):
    """the normals of the points that moved turn as the surface under them turned; the others keep theirs. The new face is lit as a smooth one:
    each of its points takes the mean of the normals around it (EVEN), and the tendon mark, a slope of some centimetres, the mean of a wider
    ground, so that its border runs as even there as beside it"""
    B, f, old, new = turn.B, d['indices'], d['_was'], d['POSITION'].astype(float)
    k = np.linalg.norm(new - old, axis=1) > 2e-6
    if not k.any():
        return
    (n0, a0), (n1, a1) = (B['vertex_normals'](v, f) for v in (old, new))
    tree = cKDTree(new)

    def mean(i, v, wide):
        near = tree.query_ball_point(new[i], 2.5 * wide)
        n, to = np.repeat(np.arange(len(i)), [len(x) for x in near]), np.concatenate(near).astype(int)
        w = np.exp(-((new[i[n]] - new[to]) ** 2).sum(1) / (2 * wide ** 2)) * (a1[to] + 1e-12) * ((n1[i[n]] * n1[to]).sum(1) > .4)
        return np.stack([np.bincount(n, x * w, len(i)) for x in v[to].T], 1) / np.bincount(n, w, len(i))[:, None]
    d['NORMAL'] = d['NORMAL'].copy()
    d['NORMAL'][k] = unit(mean(np.nonzero(k)[0], n1, EVEN[level]))
    a = d['COLOR_0'][:, 3:].astype(float)
    i = np.nonzero(k & (a[:, 0] > 0) & (a[:, 0] < 65535))[0]
    if len(i):
        d['COLOR_0'][i, 3] = np.rint(mean(i, a, 3 * EVEN[level]))[:, 0]
    sn = d['_SNORMAL'].astype(float)
    sn[k] = unit(sn[k] + (B['shape_normals'](new, n1, a1) - B['shape_normals'](old, n0, a0))[k])
    d['_SNORMAL'] = sn.astype(np.float32)


def shaded(P, ids, region, level):
    """the shadows that the muscles lay on each other, baked again where points moved"""
    keep = {i: {k: P[i][k].copy() for k in ('NORMAL', '_SNORMAL', 'COLOR_0', '_AUX')} for i in ids}
    turn.bake(P, ids, region, level)
    for i in ids:
        d, k = P[i], np.linalg.norm(P[i]['POSITION'] - P[i]['_was'], axis=1) > 2e-6
        d['NORMAL'], d['_SNORMAL'] = keep[i]['NORMAL'], keep[i]['_SNORMAL']
        for x in ('COLOR_0', '_AUX'):
            new = keep[i][x].astype(d[x].dtype)
            new[k, :3 if x == 'COLOR_0' else None] = d[x][k, :3 if x == 'COLOR_0' else None]
            d[x] = new


def pins(marks, moved, first):
    """landmark pins and the painted areas' places go with the spot of the surface on which they sit"""
    n = 0
    for part, d in moved.items():
        t, b, o = d['_was'][d['indices']], body_of(d), body_of(first[part])
        tree = cKDTree(t.mean(1))
        now = d['POSITION'][d['indices']].astype(float)

        def new(q):
            q = np.array(q, float)
            i = tree.query(q, k=min(60, len(t)))[1]
            i = i[to_triangles(q[None], t[i][None])[0].argmin()]
            x, y, z = t[i]
            w = np.linalg.lstsq(np.stack([y - x, z - x], 1), q - x, rcond=None)[0].clip(0, 1)
            p = q + (now[i] - t[i]).T @ [max(1 - w.sum(), 0), *w]
            far, at = to_triangles(p[None], b.q[b.f][b.by(p[None], many=24)], True)
            if far.min() > to_triangles(q[None], o.q[o.f][o.by(q[None], many=24)])[0].min() + .15 * MM:
                p = at[0]                                       # (the points around it are gone: the nearest place of the new face)
            return None if np.linalg.norm(p - q) < .02 * MM else [round(float(x), 5) for x in p]
        for x in marks.pins:
            if x['part'] == part and 'p' in x and (p := new(x['p'])):
                print(f"  pin of {x['id']}: {x['p']} -> {p}")
                x['p'] = p
                n += 1
        for k in marks.of(part):
            for x in marks.areas[k].get('a') or []:
                if p := new(x[:3]):
                    x[:3] = p
    print(f'  {n} landmark pins moved')


if __name__ == '__main__':
    main()
