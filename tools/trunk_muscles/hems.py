"""Pectoralis major: a clean border along the collarbone and the breastbone, and a lower end that lies on the belly wall.

The atlas frays this muscle where it arises: teeth 1 to 4 mm long along the breastbone and under the collarbone, folds behind
them, a ragged lower end that sinks up to 9 mm into the rectus abdominis, and a knot of points half a millimetre wide in the
corner between the two heads. Textbook plates draw one even border there (VTT p. 60, fig. 3.14). The muscle is three closed
bodies: the clavicular, the sternocostal and the abdominal head. For each of them, seen from in front:

  border   the outline between two points (HEADS) becomes its own running mean over SIGMA mm, both ends held; so it keeps its
           course over the bones and loses only the teeth
  edge     a strip along it is laid anew, front and back: rows of points beside the border (ROWS), as far out as the muscle lies at
           that distance from the border, taken in the mean over ALONG mm of its length. So the edge stays as thick and as round
           as it is, without the folds. The strip gets narrow in the pointed corners (END) and in tight bends (BEND), and its last
           row is joined to the points of the muscle further in, which stay where they are
  ground   the two lower heads lie on the external oblique and the rectus abdominis (UNDER) as those are now: neither face goes
           into them, the head is THIN at its border and gets thicker with every mm from it (ON_WALL)
  tendon   the pale mark: at the humerus the border that tools/tendons gave it, without its steps (EVEN); at the lower end, which
           comes from the rectus sheath (VTT p. 84), a hem SEAM mm wide

Border, strip and mark are taken from the close-up model and are the same on every level, with fewer points on the light ones.
The shape is read from git (SOURCE), so the tool can run again at any time; everything else in the file stays as it is. Run it
again when the belly wall changes. tools/tendons/apply.py leaves this mark alone (manual.py, CARRIED).

    /tmp/v/bin/python tools/trunk_muscles/hems.py [--check]      (numpy, scipy, shapely 2.1, trimesh, embreex)
then  python -I tools/tendons/even.py upper_limb_muscles
then  WORK=<any folder> python tools/soft_landmarks/build.py upper_limb_muscles --only muscle.pectoralis_major_r
then  python tools/outward/turn.py upper_limb_muscles --check
--check writes nothing and exits 1 when the stored models are not what the tool makes (the pale mark is even.py's to check). Where
tools/muscles/apart.py has laid the muscle beside subclavius and pectoralis minor since, only the points it moved may differ; after a
new run of this tool, run that one again."""
import json, os, subprocess, sys, tempfile, zlib
import numpy as np
import shapely
import shapely.geometry as SG
import shapely.ops as SO
import trimesh
from scipy.ndimage import gaussian_filter, gaussian_filter1d, grey_dilation, map_coordinates, minimum_filter1d
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
from sps_ribs import shade  # noqa: E402

SOURCE = '3084e995'                     # the muscle as the atlas has it
DIR = 'models/upper_limb_muscles'; PART = 'muscle.pectoralis_major_r'
BEHIND = ('models/upper_limb/upper_limb_{level}.glb', 'models/thorax/thorax_{level}.glb')
LEVELS = ('full', 'medium', 'low')
STEP = 0.25                             # mm between the points of a border line
# head: from, to (x, y; mm), on which side of the two points the border runs, SIGMA, which of its ends are corners of the muscle
HEADS = (('clavicular', (-93, 1409), (-26.7, 1396), (0, 1), 6.0, (0, 1)),
         ('sternocostal', (-27, 1394.8), (-96, 1224), (1, 0), 6.0, (1, 0)),
         ('abdominal', (-68, 1207), (-98, 1192), (0, -1), 4.0, (0, 0)))
LOWER_END = np.array([(-54.0, 1195.0), (-87.0, 1176.0)])      # between these the abdominal head arises (the rest of its line are its two sides)
KNOT = np.array([-31.6, 1399.6, 48.5])  # the knot in the corner of the clavicular head (a handle: it joins its front to its back)
ROWS = {'full': (0.5, 1.8, 4.2, 7.5), 'medium': (1.0, 3.2, 7.5), 'low': (2.0, 7.5)}       # mm from the border
APART = {'full': 2.5, 'medium': 4.0, 'low': 8.0}      # mm between the points of a row
ROUND = 1.8                             # mm: over this distance the two faces of the edge come together
END = 12.0                              # mm from a corner to the full width of the strip
BEND = 0.5                              # the strip is at most this share of the radius of a bend wide
NEAR = 2.5                              # mm: this near to an end of the border a point of the muscle counts as that end
MARGIN = 1.5                            # mm: what the strip or this much more touches is laid anew
ALONG = 6.0; ACROSS = 0.6               # mm: the mean along the border and across it
# the two lower heads lie on these muscles; how much thicker they get with every mm from the border
WALL = 'models/thorax_muscles/muscles_{level}.glb'; UNDER = ('muscle.external_oblique_r', 'muscle.rectus_abdominis_r'); ON_WALL = {'sternocostal': 0.35, 'abdominal': 0.12}
THIN = 0.8; CLEAR = {'full': 0.3, 'medium': 0.5, 'low': 1.0}      # mm: thickness at the border; between the two muscles
WALL_X = (-125.0, -12.0); WALL_Y = (1160.0, 1275.0); CELL = 0.5; HILL = 6.0      # mm: the ground looked at, its grid; the reach of the hill round a place that goes out
EVEN = 5.0; SEAM = 6.0                  # mm: steps in the border of its tendon that go; width of the tendon at the lower end


def git_glb(level):
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as t:
        t.write(raw); t.flush(); return IX.parts_of(*IX.read_glb(t.name))


def edges(t):
    return np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])


def parted(t, cut, n):
    """the bodies of the triangles t, as if they were not joined along the edges `cut`"""
    E = np.sort(edges(t), axis=1); of = np.tile(np.arange(len(t)), 3); o = np.lexsort((E[:, 1], E[:, 0])); E, of = E[o], of[o]
    i = np.flatnonzero((E[1:] == E[:-1]).all(1)); key = lambda e: np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1])   # noqa: E731
    if len(cut): i = i[~np.isin(key(E[i]), key(np.asarray(cut)))]
    return connected_components(coo_matrix((np.ones(len(i)), (of[i], of[i + 1])), shape=(len(t),) * 2), directed=False)[1]


def euler(t):
    return len(np.unique(t)) - len(np.unique(np.sort(edges(t), axis=1), axis=0)) + len(t)


def rims(t):
    """the open borders of the triangles t, as closed runs of points (the way round that the triangles beyond them would have); None
    where two of them touch"""
    half = set(map(tuple, edges(t).tolist())); r = sorted((b, a) for a, b in half if (b, a) not in half); nxt = dict(r); out = []
    if len(nxt) < len(r) or len(set(nxt.values())) < len(r): return None
    while nxt:
        L = [min(nxt)]
        while nxt[L[-1]] != L[0]: L.append(nxt[L[-1]])
        for a in L: del nxt[a]
        out.append(L)
    return sorted(out, key=len, reverse=True)


def biggest(t, n):
    b = parted(t, (), n); return t[b == np.bincount(b).argmax()]


def lid(L, w):
    """triangles over a closed run of points, its sharpest corner first"""
    L = list(L); out = []
    while len(L) > 3:
        p = w[L]; i = int(np.argmin(np.linalg.norm(np.roll(p, -1, 0) - np.roll(p, 1, 0), axis=1))); out.append((L[i - 1], L[i], L[(i + 1) % len(L)])); del L[i]
    return out + [tuple(L)]


def untied(w, t):
    """a body without its knot: the triangles round it go, and the hole they leave gets a lid"""
    for r in (2.0, 3.0, 4.0, 5.0):
        k = biggest(t[~(np.linalg.norm(w[t] - KNOT, axis=2) < r).any(1)], len(w)); holes = rims(k)
        if holes is None: continue
        out = np.vstack([k] + [np.array(lid(L, w)) for L in holes])
        if euler(out) == 2: return out
    raise SystemExit('the knot in the clavicular head does not come undone')


def drawn(q, step=STEP):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; k = np.r_[True, np.diff(s) > 1e-9]; q, s = q[k], s[k]; u = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(u, s, q[:, i]) for i in range(q.shape[1])], 1)


def meant(q, sigma):
    """the running mean along a row of values STEP apart, both ends held"""
    k = min(len(q) - 1, int(4 * sigma / STEP)); return gaussian_filter1d(np.concatenate([2 * q[0] - q[k:0:-1], q, 2 * q[-1] - q[-2:-k - 2:-1]]), sigma / STEP, axis=0, mode='nearest')[k:k + len(q)]


def run(p, a, c, way):
    """the stretch of a closed line from the point nearest a to the point nearest c, on the side `way` of the two: indices"""
    i, j = (int(np.linalg.norm(p - x, axis=1).argmin()) for x in (a, c)); n = len(p); one = np.arange(i, j + 1 if j >= i else j + n + 1) % n; two = np.arange(i, j - 1 if j <= i else j - n - 1, -1) % n
    return max((one, two), key=lambda k: drawn(p[k], 1.0).mean(0) @ np.asarray(way))


def shadow(w, t):
    P = SO.unary_union([q for q in (SG.Polygon(w[x][:, :2]).buffer(0) for x in t) if q.area > 1e-6]).buffer(0.01).buffer(-0.01); return max(getattr(P, 'geoms', [P]), key=lambda g: g.area)


class Hem:
    """the clean border of one head and the strip beside it, from the close-up model"""

    def __init__(self, w, t, a, c, way, sigma, corners):
        self.corners = corners
        out = shadow(w, t); p = np.array(out.exterior.coords)[:-1, :2]; q = p[run(p, np.array(a, float), np.array(c, float), way)]
        for _ in range(3): q = meant(drawn(q), sigma / np.sqrt(3))
        self.q = drawn(q); self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.q, axis=0), axis=1))]; self.long = self.s[-1]
        d = np.gradient(self.q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); self.n = np.stack([-d[:, 1], d[:, 0]], 1)      # into the muscle
        mid = len(self.q) // 2
        if not out.contains(SG.Point(self.q[mid] + 6 * self.n[mid])): self.n = -self.n
        turn = np.abs(gaussian_filter1d(np.gradient(self.n, self.s, axis=0), 1.5 / STEP, axis=0, mode='nearest')); room = np.minimum(1, BEND / np.maximum(np.linalg.norm(turn, axis=1), 1e-6) / ROWS['full'][-1])
        self.room = gaussian_filter1d(minimum_filter1d(room, int(6 / STEP), mode='nearest'), 2 / STEP, mode='nearest')
        # the muscle's front and back at every distance from the border, in the mean along it
        self.S = np.arange(0, self.long + 0.01, 1.0); self.D = np.arange(0, ROWS['full'][-1] + 3, 0.25); S, D = np.meshgrid(self.S, self.D, indexing='ij'); o = np.c_[self.at(S.ravel(), D.ravel(), 1.0), np.full(S.size, 400.0)]
        m = trimesh.Trimesh(w, t, process=False); loc, ray, _ = m.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=True); lo, hi = np.full(S.size, np.inf), np.full(S.size, -np.inf)
        np.minimum.at(lo, ray, loc[:, 2]); np.maximum.at(hi, ray, loc[:, 2]); some = np.isfinite(lo).reshape(S.shape).astype(float); soft = lambda x: gaussian_filter(x, (ALONG, ACROSS / 0.25), mode='nearest')   # noqa: E731
        weight = np.maximum(soft(some), 1e-9); self.front, self.back = (soft(np.where(np.isfinite(x), x, 0).reshape(S.shape)) / weight for x in (hi, lo)); self.mid = ((self.front + self.back) / 2)[:, 1]

    def width(self, s):
        x = np.clip(np.minimum(np.where(self.corners[0], s, END), np.where(self.corners[1], self.long - s, END)) / END, 0, 1); return np.sqrt(x * (2 - x)) * np.interp(s, self.s, self.room)

    def at(self, s, d, width=None):
        """x, y at the distance d (mm, inwards; times the width of the strip there) from the border, s mm along it"""
        d = d * (self.width(s) if width is None else width); return np.stack([np.interp(s, self.s, self.q[:, i]) + d * np.interp(s, self.s, self.n[:, i]) for i in (0, 1)], 1)

    def deep(self, s, d, face):
        """z there, on the front or the back"""
        d = d * self.width(s); F = self.front if face else self.back; i = np.clip(s, 0, self.S[-1] - 1e-6); j = np.clip(d / 0.25, 0, F.shape[1] - 1.001); a, b = i.astype(int), j.astype(int); u, v = i - a, j - b; a1 = np.minimum(a + 1, len(F) - 1)
        z = (F[a, b] * (1 - v) + F[a, b + 1] * v) * (1 - u) + (F[a1, b] * (1 - v) + F[a1, b + 1] * v) * u; m = np.interp(s, self.S, self.mid); r = np.clip(1 - d / ROUND, 0, 1); return m + (z - m) * np.sqrt(1 - r * r)


def between(P):
    """triangles that fill the polygon of the points P (x, y, in order): its corners as indices, seen from in front the left way round"""
    poly = SG.Polygon(P)
    if not poly.is_valid: return None
    t = np.array([[int(np.argmin(np.linalg.norm(P - c, axis=1))) for c in g.exterior.coords[:3]] for g in shapely.constrained_delaunay_triangles(poly).geoms]); a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
    turned = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0; t[turned] = t[turned][:, ::-1]; return t


def hemmed(w, t, hem, level):
    """a body with the strip in place of its frayed edge: points, triangles, how many of its own triangles stay"""
    last = ROWS[level][-1]; tri = [SG.Polygon(q).buffer(0) for q in w[t][..., :2]]; near = np.linalg.norm(w[t][:, :, None, :2] - hem.q[None, None, ::20], axis=3).min((1, 2)) < 30
    out = shadow(w, t).exterior; off = shapely.distance(out, shapely.points(w[:, :2]))
    for short in (0, 10, 20, 30):                                                                        # (where a light model is too coarse to join at an end that is no corner, the strip ends sooner)
        s0, s1 = short * (1 - hem.corners[0]), hem.long - short * (1 - hem.corners[1]); s = np.linspace(s0, s1, max(4, int(round((s1 - s0) / APART[level])) + 1)); s = s[hem.corners[0]:len(s) - hem.corners[1]]; fine = np.linspace(s0, s1, int(s1 - s0) + 1)
        for margin in (MARGIN, 2 * MARGIN, 0.5 * MARGIN, 3 * MARGIN):
            ends = []; line = [hem.at(fine, np.full(len(fine), d), None if d > 0 else 1.0) for d in (-9.0, last + margin)]; q = hem.at(fine, np.zeros(len(fine)))
            for e, k in ((0, 1), (-1, -2)):                                                              # (past such an end a little more goes, so that the strip has room to join)
                on = (q[e] - q[k]) / np.linalg.norm(q[e] - q[k]) * margin * (1 - hem.corners[e]); ends.append(np.r_[q[e] + on, np.interp(fine[e], hem.S, hem.mid)]); line = [np.vstack([x[:1] + on, x] if e == 0 else [x, x[-1:] + on]) for x in line]
            strip = SG.Polygon(np.vstack([line[0], line[1][::-1]])).buffer(0); keep = biggest(t[~np.array([k and strip.intersection(q).area > 1e-3 for k, q in zip(near, tri)])], len(w))
            for x in ends:                                                                               # (no triangle hangs on by one side at an end)
                E = np.sort(edges(keep), axis=1); _, k, c = np.unique(E, axis=0, return_inverse=True, return_counts=True); lone = (c[k.ravel()] == 1).reshape(3, -1).sum(0) > 1
                keep = keep[~(lone & (np.linalg.norm(w[keep][..., :2] - x[:2], axis=2).min(1) < NEAR))]
            L = rims(keep)
            if L is None or len(L) != 1: continue
            far = [np.linalg.norm(w[L[0]][:, :2] - x[:2], axis=1) + 100 * (off[L[0]] > 0.3) for x in ends]      # (it joins at a point of the muscle's own outline)
            for a, b in sorted(((a, b) for a in np.argsort(far[0])[:5] for b in np.argsort(far[1])[:5] if a != b), key=lambda k: far[0][k[0]] + far[1][k[1]]):
                f = joined(w, t, keep, L[0][a:] + L[0][:a], (b - a) % len(L[0]), hem, level, s, ends)
                if f is not None: return *f, len(keep)
    raise SystemExit(f'{level}: the strip does not fit')


def joined(w, t, keep, L, j, hem, level, s, ends):
    """what stays of a body (`keep`, open along the run of points L, which meets the ends of the border at its points 0 and j) and
    the strip as one closed body; None where they do not fit together"""
    n, m = len(w), len(s); pts = [w]; tip = []; pull = 0; f = [keep]; rows = (0.0,) + ROWS[level]
    for x, k, u, corner in zip(ends, (L[0], L[j]), (s, hem.long - s), hem.corners):
        if corner and np.linalg.norm((w[k] - x)[:2]) >= NEAR: tip.append(n); pts.append(x[None]); n += 1    # (of a pointed corner nothing else is left)
        else:
            tip.append(k)
            if corner: pull = pull + np.clip(1 - u / END, 0, 1)[:, None] ** 2 * (w[k] - x)                 # in a corner all rows meet in the muscle's own point
    one, two = ([tip[0]] * (tip[0] != L[0]) + q + [tip[1]] * (tip[1] != L[j]) for q in (L[:j + 1], [L[0]] + L[:j - 1:-1]))
    p = np.vstack(pts)
    if p[one][:, 2].mean() < p[two][:, 2].mean(): one, two = two, one                                    # the front way, the back way from end to end
    new = {}; ends = [np.array([tip[e]]) if hem.corners[e] else np.zeros(0, int) for e in (0, 1)]
    for face in (1, 0):
        for r, d in enumerate(rows):
            if r == 0 and not face: new[0, 0] = new[1, 0]; continue
            new[face, r] = np.r_[ends[0], n + np.arange(m), ends[1]]; pts.append(np.c_[hem.at(s, np.full(m, d)), hem.deep(s, np.full(m, d), face)] + pull); n += m
    p = np.vstack(pts)
    for face, way in ((1, one), (0, two)):
        N = [new[face, r] for r in range(len(rows))]; ring = np.r_[way, [x[-1] for x in N[:-1]] if not hem.corners[1] else [], N[-1][::-1] if not any(hem.corners) else N[-1][::-1][hem.corners[1]:len(N[-1]) - hem.corners[0]], [x[0] for x in N[:-1]][::-1] if not hem.corners[0] else []].astype(int)
        k = between(p[ring][:, :2])
        if k is None: return None
        part = [ring[k]]
        for a, b in zip(N, N[1:]):
            q = np.vstack([np.stack([a[:-1], b[:-1], b[1:]], 1), np.stack([a[:-1], b[1:], a[1:]], 1)]); q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 2] != q[:, 0])]
            x = p[q][:, :, :2]; area = (x[:, 1, 0] - x[:, 0, 0]) * (x[:, 2, 1] - x[:, 0, 1]) - (x[:, 1, 1] - x[:, 0, 1]) * (x[:, 2, 0] - x[:, 0, 0]); part.append(q if np.median(area) > 0 else q[:, ::-1])
        part = np.vstack(part); f.append(part if face else part[:, ::-1])
    f = np.vstack(f); c = np.unique(np.sort(edges(f), axis=1), axis=0, return_counts=True)[1]
    return (p, f) if (c == 2).all() and len(set(map(tuple, edges(f).tolist()))) == 3 * len(f) and euler(f) == euler(t) else None


def heights(w, t, G):
    """z of the front and of the back of a body over the grid G (x, y), nan beside it"""
    X, Y = G; o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, 400.0)]; loc, ray, _ = trimesh.Trimesh(w, t, process=False).ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=True)
    k = loc[:, 2] > 40; hi, lo = np.full(X.size, -np.inf), np.full(X.size, np.inf); np.maximum.at(hi, ray[k], loc[k, 2]); np.minimum.at(lo, ray[k], loc[k, 2]); hi[hi < 0] = lo[lo > 400] = np.nan      # (the front of the trunk, not its back)
    return hi.reshape(X.shape), lo.reshape(X.shape)


def eased(need):
    """how far a face goes out: at least what is needed, as a smooth hill round it"""
    r = int(HILL / CELL); y, x = np.ogrid[-r:r + 1, -r:r + 1]; return gaussian_filter(grey_dilation(np.clip(np.nan_to_num(need), 0, None), footprint=x * x + y * y <= r * r), 0.6 * r)


def laid(p, f, hem, slope, wall, level):
    """the points of a head that lies on the belly wall: neither of its faces inside the muscles there. Its thickness over them grows
    from THIN at the border by `slope` for every mm away from it, up to what it is"""
    X, Y = G = np.meshgrid(np.arange(*WALL_X, CELL), np.arange(*WALL_Y, CELL), indexing='ij'); front, back = heights(p, f, G); far = cKDTree(hem.q).query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape)
    thin = np.minimum(THIN + slope * far, np.maximum(front - back, THIN)); over = wall + CLEAR[level]; new_front = front + eased(over + thin - front); new_back = np.minimum(back + eased(over - back), new_front - thin)
    z = []
    for F in (front, back, new_front, new_back):                                                       # (a point on the very border: from the cells beside it)
        k = np.isfinite(F).astype(float); x = np.where(k > 0, F, 0); z.append(np.where(k > 0, x, gaussian_filter(x, 2) / np.maximum(gaussian_filter(k, 2), 1e-9)))
    i, j = (p[:, 0] - WALL_X[0]) / CELL, (p[:, 1] - WALL_Y[0]) / CELL; here = (i > 1) & (j > 1) & (i < X.shape[0] - 2) & (j < X.shape[1] - 2); fr, ba, nf, nb = (map_coordinates(q, [i[here], j[here]], order=1) for q in z)
    u = np.where(fr - ba > 0.4, np.clip((p[here, 2] - ba) / np.maximum(fr - ba, 1e-6), 0, 1), 0.5); q = p.copy(); q[here, 2] += (nb - ba) * (1 - u) + (nf - fr) * u
    return q


def calm(p, f, x, mm):
    """values at the points of a surface, spread over it as heat spreads: steps smaller than about mm are gone"""
    n = len(p); W = coo_matrix((n, n)).tocsr(); M = np.zeros(n); area = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1) / 2
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        u, v = p[f[:, a]] - p[f[:, c]], p[f[:, b]] - p[f[:, c]]; k = (u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-3); W = W + coo_matrix((np.clip(k / 2, 0.01, 10), (f[:, a], f[:, b])), shape=(n, n)).tocsr(); np.add.at(M, f[:, a], area / 3)
    W = W + W.T; return spsolve((diags(M + mm * mm / 2 * np.asarray(W.sum(1)).ravel()) - mm * mm / 2 * W).tocsc(), M * x)


def tendon(p, f, head, hem, old):
    """mm inside the tendon (minus: in the flesh), up to 20, at the points of a head: at the humerus the border the atlas has, evened
    out; at the lower end, which comes from the front of the rectus sheath (VTT p. 60), a hem of its own. old: the atlas' points, marks"""
    d = 20 - old[1][cKDTree(old[0]).query(p)[1]] * 40.0; low = p[:, 1] < 1260
    if head == 'abdominal': d[low] = -20
    d = calm(p, f, d, EVEN)
    i, j = sorted(cKDTree(hem.q).query(LOWER_END)[1])
    return np.where(low, np.maximum(d, np.clip(SEAM - cKDTree(hem.q[i:j + 1]).query(p[:, :2])[0], -20, 20)), d) if head == 'abdominal' else d


def made():
    """level: points (m), triangles and tendon mark (as the models hold it: 65535 = flesh) of the whole muscle"""
    out = {}; hem = {}; fine = {}
    for level in LEVELS:
        M = IX.parts_of(*IX.read_glb(os.path.join(ROOT, WALL.format(level=level)))); G = np.meshgrid(np.arange(*WALL_X, CELL), np.arange(*WALL_Y, CELL), indexing='ij'); wall = np.fmax(*(heights(np.asarray(M[k]['POSITION'], float) * 1000, np.asarray(M[k]['indices']).reshape(-1, 3), G)[0] for k in UNDER))
        d = git_glb(level)[PART]; w = np.asarray(d['POSITION'], float) * 1000; t = np.asarray(d['indices']).reshape(-1, 3); b = parted(t, (), len(w)); P, F, C, off = [], [], [], 0
        for (name, *border), k in zip(HEADS, sorted(np.unique(b), key=lambda k: -w[t[b == k]][..., 1].max())):
            T = untied(w, t[b == k]) if name == 'clavicular' else t[b == k]
            if level == 'full': hem[name] = Hem(w, T, *border)
            p, f, stay = hemmed(w, T, hem[name], level); p = laid(p, f, hem[name], ON_WALL[name], wall, level) if name in ON_WALL else p; i = np.unique(f); new = np.zeros(len(p), int); new[i] = np.arange(len(i)); p, f = p[i], new[f]
            if level == 'full': fine[name] = trimesh.Trimesh(p, f, process=False), tendon(p, f, name, hem[name], (w[np.unique(T)], np.asarray(d['COLOR_0'])[np.unique(T), 3] / 65535)); C.append(fine[name][1])
            else:                                                                                         # the same border on every level
                m, x = fine[name]; q, _, j = trimesh.proximity.closest_point(m, p); C.append((x[m.faces[j]] * trimesh.triangles.points_to_barycentric(m.triangles[j], q)).sum(1))
            P.append(p); F.append(f + off); off += len(p)
            print(f'{level:6s} {name:12s}  border {hem[name].long:.0f} mm; triangles {(b == k).sum()} before, {len(f)} now, {stay} of them as they were')
        out[level] = np.vstack(P) / 1000, np.vstack(F), np.round(65535 * np.clip(0.5 - np.concatenate(C) / 40, 0, 1))
    return out


def laid_apart(level, d, p):
    """whether the stored muscle is as tools/muscles/apart.py left it, with nine tenths and more of the points p this tool made still in it"""
    shape = zlib.crc32(np.asarray(d['indices']).astype(np.uint32).tobytes(), zlib.crc32(np.asarray(d['POSITION']).astype(np.float32).tobytes()))
    with open(os.path.join(ROOT, 'tools', 'muscles', 'APART.json'), encoding='utf-8') as fh:
        pairs = json.load(fh).get('upper_limb_muscles', {}).get(level, {})
    left = {s for k, v in pairs.items() for n, s in zip(k.split(' x '), v) if f'muscle.{n}_r' == PART}
    return f'{shape:08x}' in left and (cKDTree(np.asarray(d['POSITION'], float)).query(p)[0] < 2e-6).mean() > 0.9


def main():
    new = made(); bad = []; B = None if '--check' in sys.argv else IX.bake_module(); mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); note = next(q for q in man['parts'] if q['id'] == PART)
    for level in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); p, f, mark = new[level]; old = P[PART]
        if B is None:
            have = np.asarray(old['POSITION'], float)
            if (have.shape != p.shape or np.abs(have - p).max() > 2e-6 or not np.array_equal(np.asarray(old['indices']).reshape(-1, 3), f)) and not laid_apart(level, old, p): bad.append(level)
            continue
        put = {PART: {**{k: x for k, x in old.items() if k not in ('POSITION', 'indices', 'COLOR_0')}, 'POSITION': p, 'indices': f.ravel(), 'COLOR_0': np.stack([mark] * 4, 1)}}; P[PART] = put[PART]
        shade(B, P, put, level, BEHIND); IX.write_glb(path, j, b, put); note['triangles'][level] = len(f); print(level, 'written')
        man['levels'][level].update({'triangles': sum(np.asarray(x['indices']).size // 3 for x in P.values()),
                                     'vertices': sum(len(x['POSITION']) for x in P.values()), 'bytes': os.path.getsize(path)})
    if B is None:
        print('PECTORALIS MAJOR, ITS BORDER:', 'PASS' if not bad else 'FAIL (' + ', '.join(bad) + ': run the tool)'); sys.exit(1 if bad else 0)
    p = new['full'][0]; r6 = lambda x: [round(float(y), 6) for y in x]; note['bbox'] = {'min': r6(p.min(0)), 'max': r6(p.max(0))}; note['center'] = r6((p.min(0) + p.max(0)) / 2)   # noqa: E731
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


if __name__ == '__main__':
    main()
