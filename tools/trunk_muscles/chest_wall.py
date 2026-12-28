"""The small muscles of the chest wall, drawn anew on the app's own ribs (person, 2026-12-22: "The thorax region muscles
look too messy can we clean that up"). The Z-Anatomy ones are scan pieces: frayed edges, crumbs, gaps beside the ribs that
make them look like extra ribs, one internal intercostal missing on each side. Here every muscle keeps its textbook place:

  external intercostals   11 spaces, lower border of a rib to the upper border of the next one, from the tubercle to the
                          rib's cartilage, fibres down and forward (VTT p. 58)
  internal intercostals   11 spaces, one layer deeper, from the sternum to the angle of the rib, fibres down and back
                          (VTT p. 58)
  innermost intercostals  spaces 2 to 10, the middle part of the space, deep to the intercostal nerve (VTT p. 58; Gray:
                          the middle half, often absent in the uppermost spaces)
  levatores costarum      12 short slips from the transverse processes of C7 to T11 to the rib below, between its tubercle
                          and its angle; the lower four also a long one to the second rib below (VTT p. 58; Gray)
  subcostales             flat slips on the inside of the back wall near the angles, from a rib to the second one below
                          (VTT p. 59)
  transversus thoracis    one thin sheet on the back of the breastbone's lower half and the xiphoid process, parting into
                          slips to the backs of cartilages 2 to 6; it lies on the wall behind the breastbone (VTT p. 59; Gray)

Each space is measured on the bones first: the two ribs' middle lines are paired point by point, the ribs are cut across
at every millimetre, and the borders seen in those cuts, smoothed along the rib, are where the sheets start and end. A
sheet's edge lies 1 mm inside the bone, so what is seen is the rib's own clean border. The three layers keep their own
depth under the ribs' outer lips (DEPTH), so none runs through another; between the internal and the innermost one, 5.8 mm
under the lips, is the plane of the intercostal nerve and vessels. The left side is the right one mirrored, as the ribs are.

    python3 tools/trunk_muscles/chest_wall.py [muscle ...]      all six, or only those named (models, manifest; then
                                                                 tools/tendons/apply.py thorax_muscles)
    python3 tools/trunk_muscles/chest_wall.py --heads WORK      which slips of the levatores are short and which long, for
                                                                 tools/soft_landmarks/build.py
The transversus thoracis ends where the diaphragm starts on the xiphoid process: tools/trunk_muscles/belly_wall.py draws
the diaphragm, so that one runs first."""
import json, os, sys
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402

PACK = 'thorax_muscles'; folder = lambda pack: os.path.join(ROOT, 'models', pack)   # noqa: E731
LEVELS = ('full', 'medium', 'low')
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)   # noqa: E731


# ---------------------------------------------------------------- lines (all lengths in mm)
def way_along(P):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def at(P, s, x):
    return np.stack([np.interp(x, s, P[:, k]) for k in range(P.shape[1])], 1)


def soft(x, mm):
    """x (one value or point per mm) with its wobble taken out; its ends stay where they are"""
    n = min(int(4 * mm), len(x) - 1); x = np.asarray(x, float)
    return gaussian_filter1d(np.concatenate([2 * x[:1] - x[1:n + 1][::-1], x, 2 * x[-1:] - x[-n - 1:-1][::-1]]), mm, axis=0)[n:n + len(x)]


def over(m):
    """the edges of a mesh with their lengths, to measure ways over its surface"""
    e = m.edges_unique; w = np.linalg.norm(m.vertices[e[:, 0]] - m.vertices[e[:, 1]], axis=1); N = len(m.vertices)
    return coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(N, N)).tocsr()


def middle(m, start, n=140):
    """the middle line of a long bone, from its end beside `start` to the other one: the mean of each ring that lies equally
    far from there over the surface"""
    e = m.edges_unique; d = dijkstra(over(m), indices=np.argmin(np.linalg.norm(m.vertices - start, axis=1))); a, b = d[e[:, 0]], d[e[:, 1]]; P = []
    for t in np.linspace(3, d.max() - 3, n):
        k = (a - t) * (b - t) < 0; f = ((t - a[k]) / (b[k] - a[k]))[:, None]
        P.append((m.vertices[e[k, 0]] * (1 - f) + m.vertices[e[k, 1]] * f).mean(0))
    return np.array(P)


def head_of(m, reach=20.0):
    """where the middle line of a right rib starts: the point of its head that lies farthest back and towards the midline, of
    those within `reach` mm of the bone's end at the spine. (Of the whole bone that point can be one of the shaft: rib 11's head
    stands so far forward of its shaft that the line began 36 mm from the head, ran outside the bone for its first 35 mm, and
    everything that is measured along this rib lay as far out of place)"""
    G, v = over(m), m.vertices; a = np.argmax(dijkstra(G, indices=0)); d = dijkstra(G, indices=a); b = np.argmax(d)      # the bone's two ends
    if v[b, 0] > v[a, 0]:
        d = dijkstra(G, indices=b)
    k = np.where(d < reach)[0]; return v[k[np.argmax(v[k, 0] - 0.6 * v[k, 2])]]


class Bones:
    """the app's bones, mm"""
    def __init__(self):
        read = lambda f: IX.parts_of(*IX.read_glb(os.path.join(ROOT, f)))   # noqa: E731
        self.raw = {**read('models/thorax/thorax_full.glb'), **read('models/vertebral_column/vertebral_column_full.glb')}; self.kept = {}

    def mesh(self, pid):
        if pid not in self.kept:
            d = self.raw[pid]; self.kept[pid] = trimesh.Trimesh(np.asarray(d['POSITION'], float) * 1000, np.asarray(d['indices']).reshape(-1, 3), process=True)
        return self.kept[pid]

    # how far from the head of the rib its tubercle lies (mm; ribs 11 and 12 have none: where the back muscles leave them, which on
    # rib 11 is 21 mm from its head, beside the tip of the eleventh transverse process)
    TUBERCLE = {1: 19, 11: 21, 12: 14}

    def rib(self, n):
        """rib n of the right side with its cartilage: the middle line from the tubercle on (one point per mm), the way along it,
        where its cartilage starts, and both bones as one mesh"""
        key = ('rib', n)
        if key not in self.kept:
            m = self.mesh(f'rib_{n}_r'); P = middle(m, head_of(m)); s = way_along(P); tub = self.TUBERCLE.get(n, 30)
            bony = s[-1] - tub; P = P[s >= tub]; body = m
            if n < 11:
                c = self.mesh(f'cartilage.costal_{n}_r'); P = np.r_[P, middle(c, P[-1], 60)]; body = trimesh.util.concatenate([m, c])
            s = way_along(P); Q = soft(at(P, s, np.arange(0, s[-1], 1.0)), 5.0); q = way_along(Q)
            self.kept[key] = (Q, q, bony * q[-1] / s[-1], body)
        return self.kept[key]


# ---------------------------------------------------------------- the space between two ribs
def paired(B, n):
    """the way along rib n and along rib n + 1 at every station of space n: the chord between them stands across both"""
    (A, sa, ja, _), (C, sb, jb, _) = B.rib(n), B.rib(n + 1); ta, tb = unit(np.gradient(A, axis=0)), unit(np.gradient(C, axis=0))
    D = C[None] - A[:, None]; e = np.einsum('ijk,ijk->ij', D, unit(ta[:, None] + tb[None]))        # > 0: the lower point lies ahead
    m = int(np.searchsorted(sa, ja) // 2); got = {m: int(np.argmin(np.abs(e[m]) + 0.2 * np.linalg.norm(D[m], axis=1)))}
    for way, step in ((range(m + 1, len(A)), 1), (range(m - 1, -1, -1), -1)):
        j = got[m]
        for i in way:
            w = np.arange(max(0, j - 1), min(len(C), j + 6)) if step > 0 else np.arange(max(0, j - 5), min(len(C), j + 2))
            k = w[np.argmin(np.abs(e[i, w]))]
            if abs(e[i, k]) > 4 or (n < 10 and sa[i] > ja + 4 and step > 0):
                break
            j = int(k); got[i] = j
    ia = np.array(sorted(got)); xa, xb = sa[ia], soft(sb[np.maximum.accumulate([got[i] for i in ia])], 3)
    if n < 10:     # on between the two cartilages: to the sternum, or to where the lower one joins the upper one
        ea = sa[-1] if n < 7 else sa[np.argmin(np.linalg.norm(A - C[-1], axis=1))]; k = max(2, int(max(ea - xa[-1], sb[-1] - xb[-1])))
        xa, xb = np.r_[xa, np.linspace(xa[-1], ea, k + 1)[1:]], np.r_[xb, np.linspace(xb[-1], sb[-1], k + 1)[1:]]
    return xa, xb


class Space:
    """intercostal space n: every mm along it a frame (middle m, along t, across d from the upper rib to the lower one,
    outwards o) and the two ribs' borders in it"""
    DEPTHS = np.arange(-14, 14.01, 0.5)

    def __init__(self, B, n):
        self.n = n; (A, sa, ja, up), (C, sb, jb, low) = B.rib(n), B.rib(n + 1); xa, xb = paired(B, n)
        pa, pb = at(A, sa, xa), at(C, sb, xb); M = (pa + pb) / 2; s = way_along(M); g = np.arange(0, s[-1], 1.0); keep = np.r_[True, np.diff(s) > 1e-6]
        f = lambda P: at(P[keep], s[keep], g)                                                       # noqa: E731
        pa, pb = f(pa), f(pb); self.xa, self.xb = np.interp(g, s, xa) - ja, np.interp(g, s, xb) - jb     # (mm past each rib's cartilage joint)
        self.m = soft((pa + pb) / 2, 4); self.s = way_along(self.m); self.t = unit(np.gradient(self.m, axis=0)); d = pb - pa
        self.d = unit(soft(d - self.t * np.einsum('ij,ij->i', d, self.t)[:, None], 6)); o = np.cross(self.t, self.d); axis = self.m * [0, 1, 0] + [0, 0, 10.0]
        self.o = unit(o * np.sign(np.einsum('ij,ij->i', o, self.m - axis))[:, None])
        self.up, self.low = (self.filled([self.border(b, i, p[i], side) for i in range(len(g))]) for b, p, side in ((up, pa, 1), (low, pb, -1)))
        # the outer lip of each border (how far out the bone reaches within 2.5 mm of it), smoothed along the rib
        self.lip = {'up': self.lips(self.up, 1), 'low': self.lips(self.low, -1)}
        self.gap = soft(np.nanmin(self.low, 1) - np.nanmax(self.up, 1), 4)

    def border(self, body, i, near, side, reach=22):
        """at station i, how far across the bone reaches at every depth (NaN: no bone there); side 1: the upper rib"""
        m, t, d, o = self.m[i], self.t[i], self.d[i], self.o[i]; v = body.vertices; h = (v - m) @ t; f = body.faces; k = np.ptp(np.sign(h[f]), axis=1) > 1; f, hf = f[k], h[f[k]]; S = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            c = hf[:, a] * hf[:, b] < 0; w = np.where(c, hf[:, a] / np.where(c, hf[:, a] - hf[:, b], 1), 0)[:, None]
            S.append(np.where(c[:, None], v[f[:, a]] * (1 - w) + v[f[:, b]] * w, np.nan))
        S = np.stack(S, 1); ok = ~np.isnan(S[:, :, 0]); two = ok.sum(1) == 2; S = S[two][ok[two]].reshape(-1, 2, 3)
        S = S[np.linalg.norm(S.mean(1) - near, axis=1) < reach] - m; across, deep = S @ d, S @ o; out = np.full(len(self.DEPTHS), np.nan)
        for (a0, a1), (b0, b1) in zip(across, deep):
            k = (self.DEPTHS >= min(b0, b1)) & (self.DEPTHS <= max(b0, b1))
            if k.any() and abs(b1 - b0) > 1e-9:
                x = a0 + (self.DEPTHS[k] - b0) / (b1 - b0) * (a1 - a0); out[k] = np.fmax(out[k], x) if side > 0 else np.fmin(out[k], x)
        return out

    @staticmethod
    def filled(rows):
        """a cut that misses the bone (past its end) takes the nearest one that meets it"""
        rows = np.array(rows); ok = np.where((~np.isnan(rows)).any(1))[0]; return rows[ok[np.argmin(np.abs(np.arange(len(rows))[:, None] - ok), axis=1)]]

    def lips(self, edge, side):
        far = np.nanmax(edge, 1) if side > 0 else np.nanmin(edge, 1); near = np.abs(edge - far[:, None]) < 2.5
        return soft(np.array([self.DEPTHS[k & ~np.isnan(e)].max() for k, e in zip(near, edge)]), 8)

    def edge(self, which, depth, into):
        """how far across a sheet reaches at `depth` mm under the outer lip of that rib: `into` mm inside the bone"""
        E = self.up if which == 'up' else self.low; side = 1 if which == 'up' else -1; b = self.lip[which] - depth; out = []
        for e, x in zip(E, b):
            k = ~np.isnan(e); out.append(np.interp(x, self.DEPTHS[k], e[k]))
        out = np.array(out); return np.minimum(soft(out, 5) - into, out - 0.4) if side > 0 else np.maximum(soft(out, 5) + into, out + 0.4)


# ---------------------------------------------------------------- a sheet in a space
def ends_of(S, layer):
    """(first, last) station of a layer at the upper and at the lower rib: each end runs along the fibres"""
    s = S.s; joint = np.interp(0, (S.xa + S.xb) / 2, s) if S.n < 10 else s[-1]; bony = joint - s[0]; lean = lambda x: 0.8 * np.interp(x, s, S.gap)   # noqa: E731
    if layer == 'external':       # tubercle to the cartilage joint, the lower end ahead
        return (s[0] + 1, joint - lean(joint)), (s[0] + 1 + lean(s[0]), joint)
    if layer == 'internal':       # angle of the rib (4 cm past the tubercle) to the sternum, the upper end ahead
        a = s[0] + min(42.0, 0.3 * bony); return (a + lean(a), s[-1]), (a, s[-1] - (lean(s[-1]) if S.n >= 10 else 0))
    a, b = s[0] + 0.27 * bony, s[0] + 0.76 * bony; return (a + lean(a), b + lean(b)), (a, b)      # innermost


# (outer face, inner face) under the ribs' outer lips, mm
DEPTH = {'external': (0.7, 3.1), 'internal': (3.4, 5.6), 'innermost': (6.0, 7.4)}
SPACES = {'external': range(1, 12), 'internal': range(1, 12), 'innermost': range(2, 11)}
GRID = {'full': (7.0, 4), 'medium': (14.0, 2), 'low': (26.0, 1)}       # mm between two rings, quads across each face


def sheet(S, layer, level):
    """vertices, triangles and shape normals (each face's own, the thin rim left out) of one layer in space S"""
    step, k = GRID[level]; (a0, a1), (b0, b1) = ends_of(S, layer); n = max(4, int(round((a1 - a0) / step))); u = np.linspace(0, 1, n + 1); v = np.linspace(0, 1, k + 1); s = S.s; faces = []
    for j, depth in enumerate(DEPTH[layer]):
        ea, eb = S.edge('up', depth, 1.0), S.edge('low', depth, 1.0); la, lb = S.lip['up'] - depth, S.lip['low'] - depth; P = np.zeros((n + 1, k + 1, 3))
        for q, w in enumerate(v):
            x = a0 + (b0 - a0) * w + u * ((a1 + (b1 - a1) * w) - (a0 + (b0 - a0) * w)); g = lambda y: at(y, s, x) if y.ndim == 2 else np.interp(x, s, y)   # noqa: E731,B023
            across = g(ea) * (1 - w) + g(eb) * w; deep = g(la) * (1 - w) + g(lb) * w
            P[:, q] = g(S.m) + g(S.d) * across[:, None] + g(S.o) * deep[:, None]
        faces.append(P)
    end = np.minimum(np.linspace(0, 1, n + 1), np.linspace(1, 0, n + 1)) * (s[-1] - s[0]); return shell(*faces, np.clip(end / 5, 0.12, 1)[:, None])   # (thin at both ends)


def shell(out, inn, thin=1.0):
    """a closed sheet from the grids of its outer and its inner face (rows along it, columns across); thin: the share of its
    thickness at every point. One ring round it per row: the outer face from its first edge to its last, the inner one back"""
    mid = (out + inn) / 2; w = np.broadcast_to(thin, out.shape[:2])[..., None]; out, inn = mid + (out - mid) * w, mid + (inn - mid) * w; n, k = out.shape[0] - 1, out.shape[1] - 1
    R = np.concatenate([out, inn[:, ::-1]], 1); r = R.shape[1]; V = R.reshape(-1, 3); i, j = np.meshgrid(np.arange(n), np.arange(r), indexing='ij'); a = i * r + j; b = i * r + (j + 1) % r
    F = np.concatenate([np.stack([a, b, b + r], -1).reshape(-1, 3), np.stack([a, b + r, a + r], -1).reshape(-1, 3)]); cap = []
    for q in range(k):                     # both ends closed
        cap += [[q, r - 1 - q, q + 1], [q + 1, r - 1 - q, r - 2 - q]]
    cap = np.array(cap); F = np.concatenate([F, cap, cap[:, ::-1] + n * r]); flip = trimesh.Trimesh(V, F, process=False).volume < 0
    N = np.concatenate([grid_normals(out), -grid_normals(inn)[:, ::-1]], 1).reshape(-1, 3)
    return V, F[:, ::-1] if flip else F, -N if flip else N


def grid_normals(P):
    """the normals of a grid of points, facing the way its rows and columns turn"""
    return -unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))


# ---------------------------------------------------------------- slips laid over the bones
def seen_from(things, P, way, far=40.0):
    """how far along `way` (one direction, or one for every point) from each point of P the outermost surface of `things` lies,
    no farther out than `far` (-inf: nothing there)"""
    Q = P.reshape(-1, 3); W = np.broadcast_to(way, P.shape).reshape(-1, 3); H = np.full(len(Q), -np.inf); mid = Q.mean(0); r = np.linalg.norm(Q - mid, axis=1).max() + far
    T = np.concatenate([np.asarray(m.vertices)[m.faces] for m in things]); T = T[np.linalg.norm(T.mean(1) - mid, axis=1) < r + 15]; A, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for i, (q, w) in enumerate(zip(Q, W)):         # (Moeller and Trumbore: one ray against all triangles at once)
        h = np.cross(w, e2); d = np.einsum('ij,ij->i', e1, h); ok = np.abs(d) > 1e-9; f = np.where(ok, 1 / np.where(ok, d, 1), 0); g = q - A
        u = f * np.einsum('ij,ij->i', g, h); c = np.cross(g, e1); v = f * (c @ w); t = f * np.einsum('ij,ij->i', e2, c); k = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t < far)
        if k.any():
            H[i] = t[k].max()
    return H.reshape(P.shape[:2])


def laid(P, way, things, clear, climb=1.0, rounds=600):
    """the rows of points P (first and last row: where the slip is fastened) lifted along `way` until they lie `clear` mm over
    everything beneath, taut and even; it leaves its fastened ends by no more than `climb` mm in every mm"""
    n = len(P); s = np.stack([way_along(P[:, q]) for q in range(P.shape[1])], 1); end = np.minimum(s, s[-1] - s) * climb
    floor = np.minimum(seen_from(things, P, way) + clear, end); h = np.maximum(floor, 0) * 0; h[1:-1] = np.maximum(floor[1:-1], 0)
    for _ in range(rounds):
        g = h.copy(); g[1:-1] = (h[:-2] + h[2:]) / 2; a = np.pad(g, ((0, 0), (1, 1)), mode='edge'); g = 0.7 * g + 0.15 * (a[:, :-2] + a[:, 2:]); h[1:-1] = np.maximum(g, floor)[1:-1]
    return P + h[..., None] * way


def slip(A, C, way, things, thick, clear=0.3, rows=10):
    """a flat slip from the line of points A to the line C, over what lies beneath; thick: mm in its middle"""
    u = np.linspace(0, 1, rows + 1)[:, None, None]; P = laid(A[None] * (1 - u) + C[None] * u, way, things, clear + thick / 2); N = grid_normals(P); N *= np.sign(np.einsum('ijk,k->ij', N, way))[..., None]
    v = np.linspace(-1, 1, len(A)); across = np.sqrt(np.clip(1 - np.abs(v) ** 3, 0.03, 1)); along = np.clip(0.45 + 2.2 * np.minimum(u[:, 0, 0], 1 - u[:, 0, 0]), 0, 1); t = (along[:, None] * across[None])[..., None] * thick / 2
    return shell(P + N * t, P - N * t)


SLIP = {'full': (12, 6), 'medium': (6, 4), 'low': (4, 2)}       # quads along and across a slip


def on_rib(B, n, x, way, sink):
    """points on rib n of the right side, x mm past its tubercle, on the side that faces `way` (one, or one for each point);
    sink mm inside the bone. Beside the bone, where its neck bends: the nearest point of it"""
    Q, s, _, body = B.rib(n); P = at(Q, s, np.asarray(x, float)); far = seen_from([body], P[None], way, 25.0)[0]; ways = np.broadcast_to(way, P.shape)
    near = body.nearest.on_surface(P)[0]; return np.where(np.isfinite(far)[:, None], P + ways * np.where(np.isfinite(far), far, 0)[:, None], near) - ways * sink


def outwards(P, up=0.0):
    """out of the chest at a point (from its middle axis), leaning up; for several values of up one way each"""
    return unit(unit((P - [0, P[1], 10.0]) * [1, 0, 1]) + np.multiply.outer(up, [0, 1.0, 0]))


# where a levator ends on its rib, mm past the tubercle: between tubercle and angle (Gray); the upper ribs have their angle near it,
# the two floating ribs have none and take the slip on the same stretch of their back
ENDS = {1: (2, 13), 2: (3, 18), 3: (3, 23), 4: (3, 26), 11: (6, 31), 12: (6, 26)}


def levatores_costarum(W, level):
    """12 short slips from the tips of the transverse processes of C7 to T11, each to the upper edge and outer surface of the rib
    below; the lower four send a long one to the second rib below (Gray; VTT p. 58 for the way and the ends)"""
    B, (rows, k) = W.bones, SLIP[level]; made = []; short = {}; v = np.linspace(0, 1, k + 1); spine = ['vertebra_c7'] + [f'vertebra_t{i}' for i in range(1, 13)]
    edge = np.abs(2 * v - 1) ** 2         # (its end on the rib is a bow: on the outer surface in the middle, up to the rib's upper edge at both corners)

    def tip_of(bone):
        p = bone.vertices; p = p[p[:, 0] < 0]; return p[np.linalg.norm(p - p[np.argmin(p[:, 0])], axis=1) < 5].mean(0)
    for i in range(12):
        bone = B.mesh(spine[i]); tip = tip_of(bone); out = outwards(tip); below = i + 1
        near = [bone, B.mesh(spine[i + 1])] + [B.rib(r)[3] for r in (i, below, below + 1) if 1 <= r <= 12]
        a, b = ENDS.get(below, (3, 29)); C = on_rib(B, below, a + (b - a) * v, outwards(tip, 0.45 + 1.8 * edge), 0.8); e = unit(C[-1] - C[0])
        m = slip(tip - out * 1.0 + [0, -2.0, 0] + e * ((v - 0.5) * 9)[:, None], C, out, near, 3.0, rows=rows); short[below] = trimesh.Trimesh(m[0], m[1], process=False); made.append(m)
    for i in (7, 8, 9, 10):        # from T7 to T10, over the short slips
        bone = B.mesh(spine[i]); tip = tip_of(bone); out = outwards(tip); below = i + 2
        near = [bone, B.mesh(spine[i + 1]), short[i + 1], short[i + 2]] + [B.rib(r)[3] for r in (i, i + 1, i + 2, i + 3) if r <= 12]
        C = on_rib(B, below, 22 + 18 * v, outwards(tip, 0.3 + 1.0 * edge), 0.8); e = unit(C[-1] - C[0])
        made.append(slip(tip - out * 0.5 + [0, 0.5, 0] + e * ((v - 0.5) * 7)[:, None], C, out, near, 2.6, rows=rows))
    return made


# (rib it comes from): each ends on the second rib below, nearer to the spine; the same four on each side as in Z-Anatomy
SUBCOSTAL = (6, 7, 8, 9)


def subcostales(W, level):
    """flat slips on the inside of the back wall near the angles of the ribs, from a rib to the second one below, down and towards the
    spine as the internal intercostals run (VTT p. 59)"""
    B, (rows, k) = W.bones, SLIP[level]; made = []; v = np.linspace(0, 1, k + 1); edge = np.abs(2 * v - 1) ** 2
    for i in SUBCOSTAL:
        near = [B.rib(r)[3] for r in (i, i + 1, i + 2)] + [trimesh.Trimesh(*sheet(W.space(r), layer, 'full')[:2], process=False) for r in (i, i + 1) for layer in ('internal', 'innermost')]
        a, c = B.rib(i)[0][50], B.rib(i + 2)[0][30]; inn = -outwards((a + c) / 2)
        A = on_rib(B, i, 44 + 15 * v, -outwards(a, 0.35 + 0.8 * edge), 0.6); C = on_rib(B, i + 2, 20 + 15 * v, -outwards(c, -0.35 - 0.8 * edge), 0.6)
        made.append(slip(A, C, inn, near, 1.8, rows=rows))
    return made


# ---------------------------------------------------------------- sheets cut out of a plane
def cut_out(phi, lo, hi, cell):
    """triangles over the part of a plane where phi < 0, with its rim right on phi = 0: points (n, 2), triangles, on the rim or not"""
    xs, ys = (np.arange(a, b + cell, cell) for a, b in zip(lo, hi)); nx, ny = len(xs), len(ys); P = np.stack(np.meshgrid(xs, ys, indexing='ij'), -1).reshape(-1, 2); h = 0.05 * cell

    def onto(p, f):                                          # one step to phi = 0
        g = np.stack([(phi(p + e) - phi(p - e)) / (2 * h) for e in np.eye(2) * h], 1); w = (f / np.maximum((g ** 2).sum(1), 1e-9))[:, None] * g
        return p - w * np.minimum(1, 0.5 * cell / np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9)), np.linalg.norm(g, axis=1)
    f = phi(P); Q, g = onto(P, f); near = np.abs(f) < 0.35 * cell * np.maximum(g, 1e-6); P[near] = Q[near]; f = np.where(near, 0.0, f); P = [tuple(p) for p in P]; f = list(f); made = {}; T = []

    def between(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            w = f[a] / (f[a] - f[b]); q = np.array(P[a]) * (1 - w) + np.array(P[b]) * w
            for _ in range(2):
                q = onto(q[None], phi(q[None]))[0][0]
            made[key] = len(P); P.append(tuple(q)); f.append(0.0)
        return made[key]
    for i in range(nx - 1):
        for j in range(ny - 1):
            a, b, c, d = i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1
            for t in (((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))):
                if min(f[k] for k in t) >= 0:
                    continue
                poly = []
                for u, v in zip(t, t[1:] + t[:1]):
                    if f[u] <= 0:
                        poly.append(u)
                    if f[u] * f[v] < 0:
                        poly.append(between(u, v))
                T += [(poly[0], poly[k], poly[k + 1]) for k in range(1, len(poly) - 1)]
    T = np.array(T); used = np.unique(T); at_ = np.full(len(P), -1); at_[used] = np.arange(len(used)); return np.array(P)[used], at_[T], np.array(f)[used] == 0


def cut_whole(phi, lo, hi, cells, miss):
    """cut_out with the widest of these cells that loses no more than `miss` mm of what lies inside phi"""
    g = np.stack(np.meshgrid(*(np.arange(a, b + 1.0, 1.0) for a, b in zip(lo, hi)), indexing='ij'), -1).reshape(-1, 2); g = np.c_[g[phi(g) < 0], np.zeros((phi(g) < 0).sum())]
    for cell in cells:
        p, T, rim = cut_out(phi, lo, hi, cell)
        if trimesh.proximity.closest_point(trimesh.Trimesh(np.c_[p, np.zeros(len(p))], T, process=False), g)[1].max() <= miss:
            break
    return p, T, rim


def pillow(mid, way, T, rim, half):
    """a closed sheet from its middle points, the way out of its face at each and half its thickness there; both faces meet in the rim"""
    n = len(mid); V = np.concatenate([mid + way * half[:, None], mid - way * half[:, None]]); F = np.concatenate([T, T[:, ::-1] + n])

    def normals(P, tri):
        c = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); N = np.zeros_like(P)
        for k in range(3):
            np.add.at(N, tri[:, k], c)
        return unit(N)
    m = normals(mid, T); m = m * np.sign(np.einsum('ij,ij->i', m, way))[:, None]; flip = np.einsum('ij,ij->i', normals(mid, T), way).mean() < 0
    return V, F[:, ::-1] if flip else F, np.concatenate([m, -m])       # (each face shaded by its own fall; the thin rim takes the face's)


def membrane(H, clear, rounds=800):
    """heights on a grid: a skin drawn tight over the heights H (-inf: nothing there), `clear` above them"""
    floor = np.where(np.isfinite(H), H + clear, -1e6); h = np.where(np.isfinite(H), H + clear, np.nanmean(np.where(np.isfinite(H), H, np.nan)))
    for _ in range(rounds):
        a = np.pad(h, 1, mode='edge'); h = np.maximum((a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 4, floor)
    return h


def rolled(H, clear, ball, step):
    """heights on a grid: the skin a ball of this radius (mm) leaves when it is rolled over the heights H (-inf: nothing there),
    `clear` above them. It follows the wall's own curve and bridges only what is narrower than the ball: a skin drawn tight
    (membrane) would span the whole hollow of the chest wall and stand up to 16 mm off it"""
    from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_dilation, grey_erosion
    h = H[tuple(distance_transform_edt(~np.isfinite(H), return_indices=True)[1])]            # (a gap takes the nearest height)
    r = int(np.ceil(ball / step)); y, x = np.mgrid[-r:r + 1, -r:r + 1]; d = (x * x + y * y) * step * step
    cap = np.sqrt(np.maximum(ball * ball - d, 0)) - ball; inside = d <= ball * ball
    over = grey_erosion(grey_dilation(h, footprint=inside, structure=cap, mode='nearest'), footprint=inside, structure=cap, mode='nearest')
    return np.maximum(gaussian_filter(over, 1.0, mode='nearest'), h) + clear


def on_grid(G, lo, step, p):
    """bilinear values at points p of a grid that starts at lo"""
    q = np.clip((p - lo) / step, 0, np.array(G.shape) - 1.001); i = q.astype(int); f = q - i
    return sum(G[i[:, 0] + a, i[:, 1] + b] * np.where(a, f[:, 0], 1 - f[:, 0]) * np.where(b, f[:, 1], 1 - f[:, 1]) for a in (0, 1) for b in (0, 1))


def tapered(p, a, b, ra, rb):
    """distance (outside > 0) to a strip from a to b that is 2 ra wide at its start and 2 rb at its end, round at both"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def merged(fields, k):
    """the union of several fields with a round fillet of about k mm where they meet"""
    out = fields[0]
    for g in fields[1:]:
        h = np.clip(0.5 + 0.5 * (g - out) / k, 0, 1); out = g * (1 - h) + out * h - k * h * (1 - h)
    return out


# the slips of transversus thoracis, (x, y) from the front, mm: where each leaves the back of the breastbone and which cartilage it goes to
FAN = ((2, (-13, 1300)), (3, (-13, 1289)), (4, (-13, 1273)), (5, (-12, 1256)), (6, (-7, 1236)))
CELLS = {'full': (3.0,), 'medium': (5.0,), 'low': (8.0, 7.5, 7.0, 6.5, 6.0, 5.5, 5.0)}      # mm between the points the sheet is cut from, the widest first
MISS = 5.0      # mm of the sheet a level may lack: a slip is 9 mm wide at its tip, and too wide a cut can lose 18 mm of it


def wall_behind(W, level, lo, hi, step):
    """z (mm) on a grid of the back of the front chest wall, a hair behind it: breastbone, cartilages, ribs and internal
    intercostals as this level's models draw them; of the skin a ball rolled over it leaves; and the room (mm) between that skin
    and the diaphragm behind it (tools/trunk_muscles/belly_wall.py draws the diaphragm: run that first)"""
    bones = IX.parts_of(*IX.read_glb(os.path.join(ROOT, f'models/thorax/thorax_{level}.glb')))
    mesh = lambda k, side=1: trimesh.Trimesh(np.asarray(bones[k]['POSITION'], float) * 1000 * [side, 1, 1], np.asarray(bones[k]['indices']).reshape(-1, 3), process=False)   # noqa: E731
    things = [mesh(k, side) for k in ('sternum_body', 'xiphoid_process', 'manubrium') for side in (1, -1)]      # (both halves: the left muscle is this one mirrored)
    things += [mesh(f'{k}_{n}_r') for n in range(1, 8) for k in ('rib', 'cartilage.costal')] + [trimesh.Trimesh(*sheet(W.space(n), 'internal', level)[:2], process=False) for n in range(1, 7)]
    g = np.stack(np.meshgrid(*(np.arange(a, b + step, step) for a, b in zip(lo, hi)), indexing='ij'), -1); P = np.concatenate([g, np.full(g.shape[:2] + (1,), 80.0)], 2)
    H = seen_from(things, P, np.array([0, 0, -1.0]), 60.0); skin = rolled(H, 0.15, 15.0, step)
    # the diaphragm starts on the back of the xiphoid process too, under this muscle: how much room it leaves behind the skin
    d = IX.parts_of(*IX.read_glb(os.path.join(folder(PACK), f'muscles_{level}.glb')))['muscle.diaphragm']; v, f = np.asarray(d['POSITION'], float) * 1000, np.asarray(d['indices']).reshape(-1, 3)
    P[..., 2] = 20.0; far = seen_from([trimesh.Trimesh(v * [side, 1, 1], f, process=False) for side in (1, -1)], P, np.array([0, 0, 1.0]), 90.0)
    return 80.0 - np.where(np.isfinite(H), H + 0.15, skin), 80.0 - skin, np.clip((80.0 - skin) - (20.0 + far) - 0.6, -5, 50)


def transversus_thoracis(W, level):
    """one thin sheet on the back of the lower half of the breastbone and the xiphoid process that parts into slips to the backs of
    costal cartilages 2 to 6, the lowest nearly level, the highest nearly upright (VTT p. 59; Gray). It lies on the cartilages and
    on the internal intercostals between them"""
    B = W.bones; lo, hi, step = np.array([-100.0, 1212.0]), np.array([2.0, 1366.0]), 2.0
    if not hasattr(W, 'front'):
        W.front = {}
    if level not in W.front:
        W.front[level] = wall_behind(W, level, lo, hi, step)
    back, skin, room = W.front[level]; parts = [(a, cartilage_end(B, n)) for n, a in FAN]
    # (it ends where the diaphragm leaves it less than 0.8 mm: along the diaphragm's own start on the xiphoid process)
    phi = lambda p: np.maximum(merged([tapered(p, a, b, 10.0, 4.5) for a, b in parts] + [tapered(p, FAN[-1][1], FAN[0][1], 5.0, 5.5)], 7.0), 0.8 - on_grid(room, lo, step, p))     # noqa: E731
    p, T, rim = cut_whole(phi, lo, hi, CELLS[level], MISS); half = 0.85 * np.sqrt(np.clip(-phi(p) / 3.0, 0, 1)); half[rim] = 0
    z = lambda q: on_grid(skin, lo, step, q); e = 1.0; zv = z(p)        # noqa: E731
    w = np.array([(i, j, 8 - i - j) for i in range(9) for j in range(9 - i)]) / 8.0           # places in a triangle
    for _ in range(8):       # a flat triangle cuts the corner of a ridge of the wall under it: its points go back until it clears the wall
        q = np.einsum('sk,tkc->tsc', w, p[T]); over = (w @ zv[T].T).T - on_grid(back, lo, step, q.reshape(-1, 2)).reshape(len(T), -1)
        if over.max() <= 0:
            break
        drop = np.zeros(len(p)); np.maximum.at(drop, T.ravel(), np.repeat(np.maximum(over.max(1), 0), 3)); zv = zv - drop
    half = np.minimum(half, np.maximum(on_grid(room, lo, step, p) - (z(p) - zv), 0) / 2)       # (no thicker than the room it has)
    way = unit(np.stack([(z(p + [e, 0]) - z(p - [e, 0])) / (2 * e), (z(p + [0, e]) - z(p - [0, e])) / (2 * e), -np.ones(len(p))], 1)); mid = np.concatenate([p, zv[:, None]], 1) + way * half[:, None]
    return [pillow(mid, way, T, rim, half)]


def cartilage_end(B, n):
    """(x, y) of the place on cartilage n, a little in from its joint with the rib, where a slip of transversus thoracis ends"""
    Q, s, joint, _ = B.rib(n); q = at(Q, s, [joint + {2: 6, 3: 7, 4: 8, 5: 12, 6: 16}[n]])[0]; return q[:2]


# ---------------------------------------------------------------- into the model files
def joined(bodies):
    """several bodies as one, and the same mirrored for the left side"""
    V = np.concatenate([b[0] for b in bodies]) / 1000; N = np.concatenate([b[2] for b in bodies]); off = np.cumsum([0] + [len(b[0]) for b in bodies])
    F = np.concatenate([b[1] + o for b, o in zip(bodies, off)]); M = np.array([-1.0, 1, 1])
    return {'r': (V, F, N), 'l': (V * M, F[:, ::-1], N * M)}


def intercostals(layer):
    return lambda W, level: [sheet(W.space(n), layer, level) for n in SPACES[layer]]


class Wall:
    """the measured chest wall: bones and spaces, each measured once"""
    def __init__(self):
        self.bones, self.spaces = Bones(), {}

    def space(self, n):
        if n not in self.spaces:
            self.spaces[n] = Space(self.bones, n)
        return self.spaces[n]


MUSCLES = {'external_intercostals': intercostals('external'), 'internal_intercostals': intercostals('internal'), 'innermost_intercostals': intercostals('innermost'),
           'levatores_costarum': levatores_costarum, 'subcostales': subcostales, 'transversus_thoracis': transversus_thoracis}


def bake(B, P, put, level, seed=11, pack=PACK):
    """NORMAL, _SNORMAL, _AUX and COLOR_0 of the parts in put, as tools/muscles/bake.py bakes them"""
    vs, fs, off = [], [], 0
    for d in P.values():
        vs.append(d['POSITION'].astype(np.float64)); fs.append(np.asarray(d['indices']).reshape(-1, 3) + off); off += len(vs[-1])
    for f in [o for o in [f'models/{PACK}/muscles_{{level}}.glb'] + IX.OCCLUDERS if f'/{pack}/' not in o]:          # (what else throws a shade: the other two packs of the trunk and the bones)
        v, fc = IX.load_scene_parts(os.path.join(ROOT, f.format(level=level))); vs.append(v); fs.append(fc + off); off += len(v)
    whole = B['make_scene'](np.concatenate(vs), np.concatenate(fs)); rng = np.random.default_rng(seed)
    for pid, d in put.items():
        v, f, nv = d['POSITION'], d['indices'], len(d['POSITION']); n, _ = B['vertex_normals'](v, f); rot = rng.uniform(0, 2 * np.pi, nv)
        own = B['make_scene'](v, f); fine = lambda sc, reach: B['smooth_on_mesh'](B['ao'](sc, v, n, reach, rot), f, nv)   # noqa: E731,B023
        w = fine(own, B['REACH_FINE']); x = np.minimum(fine(whole, B['REACH_FINE']), w); g = fine(own, B['REACH_COLOR']); grey = np.round((0.2 + 0.8 * g.clip(0, 1)) * 65535)
        d.update({'NORMAL': n, '_AUX': np.stack([x, np.ones(nv), np.ones(nv), w], 1).clip(0, 1), 'COLOR_0': np.stack([grey, grey, grey, np.full(nv, 65535)], 1)})


SAME, SHADE, GREY = 1e-3, 15.0, 45.0     # mm: two points in one place; how far a change is felt in the fine shade (its rays reach 10) and in the grey (40)


def twins(old, new):
    """for each point of a new shape the point of the old one that stood in the same place and faced the same way (-1: none did)"""
    a, b = np.asarray(old['POSITION'], np.float64) * 1000, np.asarray(new['POSITION'], np.float64) * 1000; k = min(4, len(a)); row = np.arange(len(b))
    i = cKDTree(a).query(b, k=k, distance_upper_bound=SAME)[1].reshape(len(b), k)
    off = np.linalg.norm(np.r_[np.asarray(old['_SNORMAL'], np.float64), [[9.0, 9, 9]]][i] - np.asarray(new['_SNORMAL'], np.float64)[:, None], axis=2); best = off.argmin(1)
    return np.where(off[row, best] < SAME, i[row, best], -1)


def stays(was, put):
    """the points that stand where they stood keep what was baked for them, unless something changed within the bake's reach: the
    fine shade when no point of any part written here came, went or moved within SHADE of them, the grey when none of their own part
    did within GREY, the tendon's mark always (tools/tendons/apply.py sets it by the place). So a second run leaves the files as they
    are, and a run that moves one slip leaves the rest of the wall as it was. (The shade of a whole part baked again differs a
    little all over, because its rays are thrown anew and the parts round it have changed since)"""
    T = {pid: twins(was[pid], d) for pid, d in put.items() if pid in was}; new = {}
    for pid, t in T.items():
        left = np.ones(len(was[pid]['POSITION']), bool); left[t[t >= 0]] = False
        new[pid] = np.r_[np.asarray(put[pid]['POSITION'], np.float64)[t < 0], np.asarray(was[pid]['POSITION'], np.float64)[left]] * 1000
    far = lambda v, places, mm: np.ones(len(v), bool) if not len(places) else cKDTree(places).query(v)[0] > mm   # noqa: E731
    for pid, t in T.items():
        d, o = put[pid], was[pid]; v = np.asarray(d['POSITION'], np.float64) * 1000; same = t >= 0
        shade = same & far(v, np.concatenate(list(new.values())), SHADE); grey = same & far(v, new[pid], GREY)
        d['NORMAL'][shade] = o['NORMAL'][t[shade]]; d['_AUX'][shade] = o['_AUX'][t[shade]]; d['COLOR_0'][grey, :3] = o['COLOR_0'][t[grey], :3]; d['COLOR_0'][same, 3] = o['COLOR_0'][t[same], 3]


def write(make, names, made_by, pack=PACK):
    """put new shapes for both sides into a pack's three model files and its manifest; make(name, level): the bodies of the right side,
    or of a part that has no sides; made_by(name): where they come from (None: still the source's own shape)"""
    B = IX.bake_module(); count, box, sizes = {}, {}, {}
    for level in LEVELS:
        path = os.path.join(folder(pack), f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); put, was = {}, {}
        for name in names:
            bodies = make(name, level); V, F, N = bodies[0]
            for side, (V, F, N) in (joined(bodies) if f'muscle.{name}_r' in P else {'': (V / 1000, F, N)}).items():
                pid = f'muscle.{name}_{side}' if side else f'muscle.{name}'; was[pid] = P[pid]; P[pid] = put[pid] = {**P[pid], 'POSITION': V, 'indices': F, '_SNORMAL': N}; count.setdefault(pid, {})[level] = len(F)
                if level == 'full':
                    box[pid] = V.min(0), V.max(0)
        bake(B, P, put, level, pack=pack); stays(was, put); IX.write_glb(path, j, b, put); P = IX.parts_of(*IX.read_glb(path))
        sizes[level] = {'triangles': int(sum(len(d['indices']) for d in P.values())), 'vertices': int(sum(len(d['POSITION']) for d in P.values())), 'bytes': os.path.getsize(path)}
        print(level, {k: count[f'muscle.{k}_r' if f'muscle.{k}_r' in count else f'muscle.{k}'][level] for k in names}, 'whole file', sizes[level]['triangles'], 'triangles', sizes[level]['bytes'] // 1000, 'kB')
    noted(count, box, sizes, made_by, pack)


def noted(count, box, sizes, made_by, pack=PACK):
    """the new shapes in the manifest: triangles per part and level, the box of the close-up shape, the sizes of the files"""
    mp = os.path.join(folder(pack), 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda v: [round(float(x), 6) for x in v]   # noqa: E731
    for p in man['parts']:
        if p['id'] in count:
            lo, hi = box[p['id']]; p['triangles'].update(count[p['id']]); p['bbox'] = {'min': r6(lo), 'max': r6(hi)}; p['center'] = r6((lo + hi) / 2); p['no_lines'] = True; by = made_by(p['id'][7:].removesuffix('_r').removesuffix('_l')); p.update({'source_object': by} if by else {})
    for level, x in sizes.items():
        man['levels'][level].update(x)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


def heads(work):
    """which slips of the levatores costarum are short ones and which long, for tools/soft_landmarks/build.py (its WORK folder)"""
    os.makedirs(work, exist_ok=True); bodies = levatores_costarum(Wall(), 'full'); V, report = {}, {}
    for side, (v, _, _) in joined(bodies).items():
        n = [len(b[0]) for b in bodies]; pid = f'muscle.levatores_costarum_{side}'; V[pid + '__v'] = v
        report[pid] = [{'object': f'Levatores {kind} costarum.{side}', 'vertices': int(k)} for kind, k in (('breves', sum(n[:12])), ('longi', sum(n[12:])))]
    np.savez(os.path.join(work, 'raw.npz'), **V); json.dump(report, open(os.path.join(work, 'raw_report.json'), 'w', encoding='utf-8'))


def main():
    if '--heads' in sys.argv:
        return heads(sys.argv[sys.argv.index('--heads') + 1])
    W = Wall(); write(lambda name, level: MUSCLES[name](W, level), [a for a in sys.argv[1:] if not a.startswith('-')] or list(MUSCLES), lambda name: 'drawn on the app\'s ribs (tools/trunk_muscles/chest_wall.py)')


if __name__ == '__main__':
    main()
