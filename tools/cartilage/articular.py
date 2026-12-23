"""Joint-surface (articular) cartilage: thin closed shells on the app's own bones.

Where the surfaces come from: Z-Anatomy marks the joint surfaces of every bone with a "Cartilage" material
(tools/cartilage/za_surfaces.py writes them out). This step carries those marks onto the app's bones at each detail
level and raises a shell on them. Nothing is drawn where the source marks no joint surface.

For each level (full, medium, low) and each bone:
  1. The joint surface on that level's bone, ending along a smooth border. The source marks whole triangles, so its
     own border is the zigzag of their sides; class Border turns it into a smooth line through the middle of that
     zigzag that keeps every piece's area. The bone's triangles are cut along the line (every new point lies on the
     bone's own surface) and made no longer than MESH[level] allows.
  2. Which bone each triangle of the surface looks at (a ray along its normal), to tell one joint from the next on a
     bone that has several (tools/cartilage/joints_<name>.py says which surfaces make which part).
  3. The thickness at every point (layer_on_bone, one field over all of a bone's joint surfaces): the published mean of
     that surface (joints_<name>.py, with its sources), but never more than the model has room for:
       - its share of the space to the facing bone (shared in the ratio of the two cartilages' thicknesses),
       - the room under a capsule, ligament, meniscus, labrum or disc that lies over the surface (SOFT): the layer may
         lie inside such a part's body, but stays below the face through which a ray leaves it, so it never comes out
         through a cover. Only where a cover's outer face lies on the bone itself (within T_FILM) does the layer
         show there, as the bone already does. (A part that is itself shaped on the finished sheets, FITTED
         in the joints file, holds nothing down: the order is sheets first, then that part),
       - no steps: where something holds it down, the thickness changes by at most SLOPE along the surface,
       - never thinner than T_FLOOR away from the border (no bare spot inside a sheet; T_FILM where a cover lies on the bone),
     and at its border it rises from nothing to that thickness along a rounded lip (LIP_W, NARROW).
     The triangles are made finer only where the thickness needs it (the lip, the edge of a cover).
  4. The shell: the outer face (the surface pushed out by the thickness along the bone's smoothly turning normals),
     the inner face a little inside the bone. Along the border of the joint surface the two faces meet in one line on
     the bone's surface; where a part ends against another part on the same bone there is a wall. Closed, outward
     facing, the points of each bone in one run (the app moves each run with its own bone: shells.json, from which
     the model list gets each part's "on").
  5. The lines the app inks: the border of each sheet and nothing inside it (models/<member>/extra_lines.json, from
     the full level; tools/baked_lines/bake.py makes the member's baked_lines.json from it). Without it the app would
     ink every fold of more than INK degrees, the lip among them.

Run: /tmp/bvenv/bin/python -I tools/cartilage/articular.py <name> [SURFACES.npz] [WORKDIR]
     (defaults: /tmp/cartilage_build/surfaces.npz, /tmp/<member>_build; --bare: the room the sheets would like, see main)
Out: WORKDIR/geom_{full,medium,low}.npz (as tools/muscles/decimate.py writes them, and each part's shading normals
     "__n"), WORKDIR/pieces.json and its copy
     models/<member>/shells.json (which bone each run of a part's points lies on, the thickness reached and what held
     it down), models/<member>/extra_lines.json.
Then: REGION=<key> LAYER=ligament with tools/muscles/bake.py, tools/cartilage/sheet_shade.py, write_glb.mjs, check.py,
      and ONLY=<member> tools/baked_lines/bake.py (tools/cartilage/README.md has the whole order)."""
import base64, importlib.util, json, os, sys
import numpy as np
import trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
MIRRORED = ', mirrored (x -> -x)'      # how a model list names a bone made by mirroring another of the source
LEVELS = ['full', 'medium', 'low']

NEAR = 0.008        # a bone's points further than this from the source's joint surfaces are not looked at
DELTA = 0.00015     # the inner face lies this far inside the bone (no flicker against the bone's own surface)
CLEAR = 0.00005     # each of two facing cartilages keeps this far from the middle of their space
CLEAR_SOFT = 0.0001 # and this far below the outer face of a capsule, ligament, meniscus, labrum or disc that lies over it
T_FLOOR = 0.00005   # away from its border a layer is never thinner than this (two bones that touch in the model)
T_FILM = 0.000005   # ... but for the spots where the outer face of a cover all but lies on the bone: there it is a film
GRID = 6            # under a cover a triangle is looked at in a grid of points, each side in this many steps
FINER = 0.00015     # a triangle that a cover would press down by more than this in its middle is cut in two
FINER_PASSES = 5
TOLV = 0.00003      # a layer found this much above the room it has under a cover is brought down
OVERLAP = 0.0001    # between its points a layer may run this far into the room of the facing layer (two layers of one colour, inside the joint)
SLOPE = 0.5         # where a cover or a near bone holds the layer down, its thickness changes by no more than this per unit along the surface
GAIN = 0.2          # a side is cut in two only where that changes the thickness at its middle by more than this share of the thickness asked
LIP_W = 1.3         # the lip: from nothing at its border the layer rises to its thickness over this many times that thickness, in a curve that ends level
NARROW = 0.5        # on a narrow surface the layer is no thicker than this share of half the surface's width there
CONE = np.radians(25.0)
SPREAD = 0.0015     # two joints' cartilages on one bone part along a line smoothed over this much surface
SPECK = 2e-6        # m2: a separate piece of joint surface smaller than this is dropped
HOLE = 4e-6         # m2: a spot of bare bone smaller than this with joint surface all round it is closed
ISLAND = 4e-6       # m2: a patch smaller than this that looks at another bone than all round it joins its neighbour
ISLAND_LOW = 6e-5   # the same on the light model, whose few large triangles look past small bones
# the border of a joint surface (class Border)
LAT = 4             # each triangle of the source's bone is cut into LAT * LAT small ones to carry the smooth measure
RINGS = 3           # rings of triangles round the marked ones that are looked at
EVEN = 0.45         # the measure is evened out over this share of the source triangles' side at that place
EVEN_STEPS = 4      # in this many equal steps
EDIT_UNIT = 0.002   # a correction's distance of this many m counts as much as a measure of 1
EDIT_ROUND = 0.0016 # the corners it makes are rounded over this much
ROUGH_DEEP = 0.004  # a rough outline reaches this far to either side of its own plane
RING_SEAT = 0.0005  # a ring (a labrum) may be set this far into the bone it is fixed on
RING_REACH = 0.008  # and reaches no higher above it than this
RING_ROUND = 0.004  # the bone is looked at this far round it
# a joint surface the source does not mark (MARKED, ADDED and MORE in a joints file)
MARK_SIDE = 0.0014  # the bone's triangles are made this fine where the joint may lie
MARK_EVEN = 0.0010  # and the measure is evened out over this much
MARK_RINGS = 5      # rings of those triangles round the marked ones that are looked at
MARK_PATCH = 1.5e-5 # m2: a patch smaller than this that a rule finds is none
RAYS = 96           # each point looks this many ways
FACES = 0.4         # two surfaces look at each other if their normals are this much against each other (cosine)
LAPPED = 0.002      # m: two neighbouring bones of the model may run into each other by so much where they face
CORNERS = ((1 / 3, 1 / 3, 1 / 3), (0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.1, 0.8))      # where a triangle is asked whether it has any of it
SNAP = 0.1          # a border that crosses a side this near one of its ends (share of the side) goes through the end
# how fine each level's sheets are: the longest side that crosses the border (so the border's own steps are no longer;
# None: the level's bone triangles are only cut along the border), the longest side inside the sheet (None: as the
# bone's own), the error in thickness that is let be between the points, the shortest side that is still cut for it
MESH = {'full': (0.0020, 0.0060, 0.00012, 0.0010), 'medium': (0.0030, 0.0090, 0.00020, 0.0016), 'low': (None, None, 0.00050, 0.0030)}
# the app draws an ink line inside a part wherever two of its triangles turn by more than this (ridge, valley, in
# degrees: js/inner-lines.js CREASE_DEG.bone, which the parts of the ligament layer use). The folds a sheet has inside
# its border are counted with this rule (folds_mm); the app does not ink them, because the member's lines are listed
# (step 5)
INK = {'full': (42, 62, 0.0045), 'medium': (46, 66, 0.005), 'low': (50, 70, 0.006)}    # (and the shortest run of folds it still draws)


def lip(x):
    """The share of its thickness a layer has at x of the lip's width from its border (0 at the border, 1 from the
    lip's width on): a curve that starts steep and ends level."""
    return 1 - (1 - np.clip(x, 0.0, 1.0)) ** 2


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-20)


def app(v):
    """Blender world coordinates -> the app's (x, z, -y)."""
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)


def load_glb(path):
    sc = trimesh.load(path, process=False)
    out = {}
    for name in sc.graph.nodes_geometry:
        tf, g = sc.graph[name]
        assert np.allclose(tf, np.eye(4)), name
        out[name] = (np.asarray(sc.geometry[g].vertices, dtype=np.float64), np.asarray(sc.geometry[g].faces, dtype=np.int64))
    return out


def face_normals(v, f):
    return unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))


def face_areas(v, f):
    return 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)


def vertex_normals(v, f, weight=None):
    """Angle-weighted (as tools/muscles/bake.py); weight: a further weight per triangle."""
    e0 = v[f[:, 1]] - v[f[:, 0]]; e1 = v[f[:, 2]] - v[f[:, 1]]; e2 = v[f[:, 0]] - v[f[:, 2]]
    fn = unit(np.cross(e0, -e2))
    def ang(a, b):
        c = np.einsum('ij,ij->i', a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        return np.arccos(np.clip(c, -1, 1))
    w = np.stack([ang(e0, -e2), ang(e1, -e0), ang(e2, -e1)], axis=1)
    if weight is not None:
        w = w * weight[:, None]
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn * w[:, k:k + 1])
    return unit(n)


def edges_of(f):
    return np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)


def border_edges(f):
    ue, cnt = np.unique(edges_of(f), axis=0, return_counts=True)
    return ue[cnt == 1]


def face_pairs(f):
    """Pairs of faces that share an edge."""
    e = edges_of(f); fid = np.tile(np.arange(len(f)), 3)
    order = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[order], fid[order]
    same = (e[1:] == e[:-1]).all(1)
    return np.stack([fid[:-1][same], fid[1:][same]], axis=1)


class Scene:
    """Triangles of several named meshes for ray casting."""

    def __init__(self, meshes):
        self.names = [m[0] for m in meshes]
        self.first = np.cumsum([0] + [len(m[2]) for m in meshes])
        self.n = int(self.first[-1])
        if self.n:
            tri = np.concatenate([m[1][m[2]] for m in meshes]).astype(np.float32)
            self.sc = rtcs.EmbreeScene(); TriangleMesh(self.sc, np.ascontiguousarray(tri))
            self.ng = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]).astype(np.float64))

    def cast(self, o, d):
        """Distance to the first triangle met (inf: none) and its number."""
        if not self.n or not len(o):
            return np.full(len(o), np.inf), np.full(len(o), -1, dtype=np.int64)
        r = self.sc.run(np.ascontiguousarray(o, dtype=np.float32), np.ascontiguousarray(d, dtype=np.float32), output=1)
        t = r['tfar'].astype(np.float64); prim = r['primID'].astype(np.int64)
        t[prim < 0] = np.inf
        return t, prim

    def mesh_of(self, prim):
        return np.searchsorted(self.first, prim, side='right') - 1

    def way_out(self, o, d, reach):
        """Along each ray, how far it is to where the ray first comes OUT of a part (the parts are closed solids with
        their faces outward, so that is a face met from behind). Going into a part does not count: what is inside a
        part cannot be seen from outside it. inf: no way out within reach."""
        out = np.full(len(o), np.inf)
        if not self.n or not len(o):
            return out
        reach = np.broadcast_to(np.asarray(reach, dtype=np.float64), (len(o),))
        pos = np.zeros(len(o)); alive = np.arange(len(o))
        for _ in range(10):
            if not len(alive):
                break
            t, prim = self.cast(o[alive] + d[alive] * pos[alive, None], d[alive])
            dist = pos[alive] + t
            hit = np.isfinite(t) & (dist <= reach[alive])
            leaving = hit & (np.einsum('ij,ij->i', self.ng[np.maximum(prim, 0)], d[alive]) > 0)
            out[alive[leaving]] = dist[leaving]
            go = hit & ~leaving
            pos[alive[go]] = dist[go] + 2e-6
            alive = alive[go]
        return out


def cone(n):
    """The normal and six directions CONE away from it: (7, N, 3), and the cosine of each."""
    a = np.where(np.abs(n[:, 0:1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    t = unit(np.cross(n, a)); b = np.cross(n, t)
    out, cs = [n], [1.0]
    for k in range(6):
        phi = k * np.pi / 3
        out.append(unit(n * np.cos(CONE) + (t * np.cos(phi) + b * np.sin(phi)) * np.sin(CONE))); cs.append(np.cos(CONE))
    return np.stack(out), np.array(cs)


def split_edges(v, f, extra, edges, points):
    """Each edge (a, b) of `edges` gets a new point; every face on such an edge is cut in two, three or four. The
    surface stays the same, only finer, and no edge is left with a point on one side only. `extra`: arrays per face."""
    n0 = len(v)
    key = {(min(a, b), max(a, b)): n0 + k for k, (a, b) in enumerate(edges.tolist())}
    v = np.concatenate([v, points])
    out, src = [], []
    for i, (a, b, c) in enumerate(f.tolist()):
        m = [key.get((min(a, b), max(a, b))), key.get((min(b, c), max(b, c))), key.get((min(c, a), max(c, a)))]
        k = sum(x is not None for x in m)
        if k == 0:
            out.append((a, b, c)); src.append(i); continue
        if k == 3:
            tris = [(a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2])]
        elif k == 1:
            if m[1] is not None: a, b, c, m = b, c, a, [m[1], m[2], m[0]]
            elif m[2] is not None: a, b, c, m = c, a, b, [m[2], m[0], m[1]]
            tris = [(a, m[0], c), (m[0], b, c)]
        else:
            if m[0] is None: a, b, c, m = b, c, a, [m[1], m[2], m[0]]
            elif m[1] is None: a, b, c, m = c, a, b, [m[2], m[0], m[1]]
            tris = [(m[0], b, m[1])]
            if np.linalg.norm(v[a] - v[m[1]]) <= np.linalg.norm(v[m[0]] - v[c]): tris += [(a, m[0], m[1]), (a, m[1], c)]
            else: tris += [(a, m[0], c), (m[0], m[1], c)]
        out += tris; src += [i] * len(tris)
    src = np.array(src, dtype=np.int64)
    return v, np.array(out, dtype=np.int64), [e[src] for e in extra]


def components(nf, pairs):
    if not len(pairs):
        return np.arange(nf)
    g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(nf, nf))
    return connected_components(g, directed=False)[1]


def lattice(rv, rf, n):
    """Every triangle cut into n * n small ones (each side in n). Returns the points, the small triangles, the triangle
    each lies on, and node[f, i, j]: the point at step (i, j) of triangle f's own grid (i towards its second corner,
    j towards its third; -1 outside the triangle). Points on a shared side or corner are shared."""
    F, nV = len(rf), len(rv)
    pairs = np.stack([np.sort(rf[:, [a, b]], axis=1) for a, b in ((0, 1), (0, 2), (1, 2))], axis=1).reshape(-1, 2)
    ue, inv = np.unique(pairs, axis=0, return_inverse=True)
    eid = inv.reshape(F, 3)
    node = np.full((F, n + 1, n + 1), -1, dtype=np.int64)
    node[:, 0, 0] = rf[:, 0]; node[:, n, 0] = rf[:, 1]; node[:, 0, n] = rf[:, 2]
    for s in range(1, n):                              # on the sides: counted from the end with the smaller number
        node[:, s, 0] = nV + eid[:, 0] * (n - 1) + np.where(rf[:, 0] < rf[:, 1], s, n - s) - 1
        node[:, 0, s] = nV + eid[:, 1] * (n - 1) + np.where(rf[:, 0] < rf[:, 2], s, n - s) - 1
        node[:, n - s, s] = nV + eid[:, 2] * (n - 1) + np.where(rf[:, 1] < rf[:, 2], s, n - s) - 1
    base = nV + len(ue) * (n - 1); per = (n - 1) * (n - 2) // 2; c = 0
    for i in range(1, n):                              # inside
        for j in range(1, n - i):
            node[:, i, j] = base + np.arange(F) * per + c; c += 1
    P = np.zeros((base + F * per, 3))
    for i in range(n + 1):
        for j in range(n + 1 - i):
            P[node[:, i, j]] = rv[rf[:, 0]] * (1 - (i + j) / n) + rv[rf[:, 1]] * (i / n) + rv[rf[:, 2]] * (j / n)
    tris = []
    for i in range(n):
        for j in range(n - i):
            tris.append(np.stack([node[:, i, j], node[:, i + 1, j], node[:, i, j + 1]], axis=1))
            if i + j <= n - 2:
                tris.append(np.stack([node[:, i + 1, j], node[:, i + 1, j + 1], node[:, i, j + 1]], axis=1))
    return P, np.concatenate(tris), np.tile(np.arange(F), len(tris)), node


def heat(P, T, mass, amount, steps):
    """Evens out a measure given at the points of a surface as heat spreads on it. amount: how far, at each triangle
    (half the square of the spread, in m2: a spread of s takes s * s / 2). mass: each point's share of the area. A
    side whose two angles across are so wide that it would push heat the wrong way carries none. Returns the function
    that evens a measure out, in the given number of equal steps."""
    n = len(P); a, b = [], []; w = []
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        x, y = P[T[:, i]] - P[T[:, k]], P[T[:, j]] - P[T[:, k]]
        cot = (x * y).sum(1) / np.maximum(np.linalg.norm(np.cross(x, y), axis=1), 1e-20)
        a.append(T[:, i]); b.append(T[:, j]); w.append(cot / 2 * amount)
    a, b, w = np.concatenate(a), np.concatenate(b), np.concatenate(w)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    W = coo_matrix((w, (lo, hi)), shape=(n, n)).tocsr(); W.data = np.maximum(W.data, 0.0)
    W = W + W.T
    solve = splu((diags(mass) + (diags(np.asarray(W.sum(1)).ravel()) - W) / steps).tocsc()).solve

    def run(U):
        for _ in range(steps):
            U = solve(mass[:, None] * U)
        return U
    return run


def area_above(vals, area, c):
    """The area on which a measure given at the corners of triangles (vals: T x 3, straight in between) is above c."""
    x = np.sort(vals - c, axis=1)
    x0, x1, x2 = x[:, 0], x[:, 1], x[:, 2]
    fr = np.zeros(len(x))
    fr[x0 >= 0] = 1.0
    m = (x0 < 0) & (x1 >= 0)                           # one corner below: all but the corner cut off
    fr[m] = 1.0 - x0[m] ** 2 / np.maximum((x0[m] - x1[m]) * (x0[m] - x2[m]), 1e-30)
    m = (x1 < 0) & (x2 > 0)                            # one corner above
    fr[m] = x2[m] ** 2 / np.maximum((x2[m] - x0[m]) * (x2[m] - x1[m]), 1e-30)
    return float((fr * area).sum())


def border_line(P, T, phi):
    """Where a measure given at the points P of the small triangles T passes nought: points along that line, no more
    than 0.15 mm apart, and its length."""
    ph = phi[T]; sg = ph > 0; mix = sg.any(1) & ~sg.all(1)
    Tm, pm, sm = T[mix], ph[mix], sg[mix]
    x, d = [], []
    with np.errstate(divide='ignore', invalid='ignore'):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            t = pm[:, a] / (pm[:, a] - pm[:, b])
            x.append(P[Tm[:, a]] + t[:, None] * (P[Tm[:, b]] - P[Tm[:, a]])); d.append(sm[:, a] != sm[:, b])
    A = np.where(d[0][:, None], x[0], x[1]); B = np.where(d[2][:, None], x[2], x[1])
    L = np.linalg.norm(B - A, axis=1)
    ns = np.maximum(2, np.ceil(L / 0.00015).astype(int) + 1)
    sp = np.concatenate([A[k] + np.linspace(0, 1, ns[k])[:, None] * (B[k] - A[k]) for k in range(len(A))]) if len(A) else np.zeros((0, 3))
    return sp, float(L.sum())


def finer(v, f, lo, hi):
    """A bone with its triangles inside a box made no longer than MARK_SIDE, and which triangles those are."""
    used, inv = np.unique(np.round(v * 1e7).astype(np.int64), axis=0, return_inverse=True)     # (one point where the model has several)
    first = np.zeros(len(used), dtype=np.int64); first[inv.ravel()] = np.arange(len(v)); v = v[first]; f = inv.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    near = lambda: ((v[f].max(1) > lo) & (v[f].min(1) < hi)).all(1)                                  # noqa: E731
    for _ in range(14):
        E = np.unique(edges_of(f[near()]), axis=0); E = E[np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1) > MARK_SIDE]
        if not len(E):
            break
        v, f, _none = split_edges(v, f, [], E, (v[E[:, 0]] + v[E[:, 1]]) / 2)
    return v, f, np.where(near())[0]


def under_ring(ring, bone):
    """For a joint surface that ends under the middle of a closed ring fixed round it: a function that says of points on
    the bone (with its normals there) how far inside that line they lie (outside: below nought; inf away from the ring)."""
    lo, hi = ring[0].min(0) - RING_ROUND, ring[0].max(0) + RING_ROUND
    v, f, ix = finer(*bone, lo, hi); used, f = np.unique(f[ix], return_inverse=True); v, f = v[used], f.reshape(-1, 3)
    N = vertex_normals(v, f); sc = Scene([('ring', *ring)])
    covered = lambda p, n: sc.cast(p - n * RING_SEAT, n)[0] < RING_REACH                             # noqa: E731
    on = covered(v, N); E = np.unique(edges_of(f), axis=0)
    # what the ring leaves bare: the joint surface it goes round (the bare point nearest its middle is on it) and all outside
    comp = components(len(v), E[~on[E].any(1)]); bare = np.where(~on)[0]
    inner = comp[bare[np.linalg.norm(v[bare] - ring[0].mean(0), axis=1).argmin()]]; tree = cKDTree(v[bare])

    def edge(there):
        """The ring's edge towards these bare points: where it crosses the sides between them and the covered ones."""
        X = E[(there[E[:, 0]] & on[E[:, 1]]) | (on[E[:, 0]] & there[E[:, 1]])]; a, b = np.where(there[X[:, 0]], X.T, X.T[::-1])
        at = lambda t: (v[a] + t[:, None] * (v[b] - v[a]), unit(N[a] + t[:, None] * (N[b] - N[a])))  # noqa: E731
        t0, t1 = np.zeros(len(X)), np.ones(len(X))
        for _ in range(6):                             # (halved until it is found)
            t = (t0 + t1) / 2; h = covered(*at(t)); t0, t1 = np.where(h, t0, t), np.where(h, t, t1)
        return cKDTree(at(t1)[0])

    outside, inside = edge(~on & (comp != inner)), edge(~on & (comp == inner))

    def measure(p, n):
        free, within = ~covered(p, n), comp[bare[tree.query(p)[1]]] == inner
        d = outside.query(p)[0] * np.where(free & ~within, -1, 1) - inside.query(p)[0] * np.where(free & within, -1, 1)
        return np.where(((p > lo) & (p < hi)).all(1), d / 2, np.inf)
    return measure


def edited(phi, e, P, T, pieces):
    """The measure of a bone's joint surfaces after one correction of a joints file (EDITS; surface_rules.py says what
    each means). A correction is a distance on the bone: above nought inside the strip it adds or takes away; pieces:
    the measure of each piece of joint surface the source marks."""
    if e['kind'] == 'between':
        near = []
        for q in (e['a'], e['b']):
            k = min(range(len(pieces)), key=lambda k: np.linalg.norm(P[pieces[k] > 0] - np.asarray(q), axis=1).min())
            line = border_line(P, T, pieces[k])[0]; d, i = cKDTree(line).query(P)
            near.append((np.where(pieces[k] > 0, 0.0, d), unit(line[i] - P)))
        (d0, u0), (d1, u1) = near
        open_ = np.arccos(np.clip((u0 * u1).sum(1), -1, 1)) - np.radians(e['degrees'])
        return np.maximum(phi, np.where((d0 > 0) & (d1 > 0) & (d0 + d1 < e['width']), open_ * (d0 + d1) / 2, -1.0) / EDIT_UNIT)
    if e['kind'] in ('under', 'agree'):
        return np.minimum(phi, e['line'](P, vertex_normals(P, T)) / EDIT_UNIT)
    if e['kind'] == 'alike':
        k = min(range(len(pieces)), key=lambda k: np.linalg.norm(P[pieces[k] > 0] - np.asarray(e['near']), axis=1).min())
        return np.where(pieces[k] > 0, np.minimum(phi, (e['line'](P, vertex_normals(P, T)) + e['margin']) / EDIT_UNIT), phi)
    if e['kind'] in ('tip', 'rough'):
        # an outline seen straight on: how far inside each of its sides (outside: below nought) every point lies
        c = np.asarray([e['a'], e['b'], e['apex']] if e['kind'] == 'tip' else e['points'], dtype=float); N = vertex_normals(P, T); mid = c.mean(0)
        out = unit(np.linalg.svd(c - mid)[2][2][None])[0]; out = out * np.sign(out @ N[np.linalg.norm(P - mid, axis=1).argmin()])
        q = P - np.outer((P - mid) @ out, out); d = []
        for p, r in zip(c, np.roll(c, -1, axis=0)):
            m = unit(np.cross(out, r - p)[None])[0]; d.append((q - p) @ (m * np.sign(m @ (mid - p))))
        if e['kind'] == 'rough':                       # (on the side of the bone that the outline lies on, not on the far one)
            return np.minimum(phi, -np.where((N @ out > 0) & (np.abs((P - mid) @ out) < ROUGH_DEEP), np.min(d, axis=0), -1.0) / EDIT_UNIT)
        z, y, x = d; k = e['corner']; end = np.where((x < k) & (y < k), k - np.hypot(k - x, k - y), np.minimum(x, y))
        return np.maximum(phi, np.where(N @ out > 0, np.minimum(end, z + k), -1.0) / EDIT_UNIT)       # (it reaches a little into the marked piece)
    if e['kind'] == 'beyond':
        return np.minimum(phi, (np.asarray(e['point'], dtype=float) - P) @ unit(np.asarray(e['normal'], dtype=float)[None])[0] / EDIT_UNIT)
    r = P - np.asarray(e['point'], dtype=float); axis = np.asarray(e['axis'], dtype=float); axis = axis / np.linalg.norm(axis)
    r = r - np.outer(r @ axis, axis)                   # (seen along the axis)
    to = np.asarray(e['toward'], dtype=float); to = to - axis * (to @ axis); to /= np.linalg.norm(to)
    across = np.cross(axis, to)
    if e['kind'] == 'strip':
        bare = np.where(r @ to > 0, e['width'] / 2 - np.abs(r @ across), -1.0)
    elif e['kind'] == 'side':
        a = (np.radians(e['degrees']) / 2 - np.abs(np.arctan2(r @ across, r @ to))) * np.linalg.norm(r, axis=1)
        b = (np.asarray(e['edge'][0]) - P) @ unit(np.asarray(e['edge'][1], dtype=float)[None])[0]
        q = e['corner']                                # (its two upper corners are rounded by this much)
        bare = np.where((a < q) & (b < q), q - np.hypot(q - a, q - b), np.minimum(a, b))
    else:
        sys.exit(f"no such correction: {e['kind']}")
    return np.minimum(phi, -bare / EDIT_UNIT)


def without_holes(phi, T, mass):
    """The measure with every spot of bare bone smaller than HOLE closed that joint surface surrounds: what is left where
    two of the source's marks nearly meet, not a place where bone lies bare."""
    bare = phi <= 0; E = edges_of(T); E = E[bare[E].all(1)]
    piece = components(len(phi), E); area = np.bincount(piece[bare], weights=mass[bare], minlength=piece.max() + 1)
    open_ = np.zeros(len(area), dtype=bool); open_[piece[np.unique(border_edges(T))]] = True
    open_[area.argmax()] = True                        # (the outside of a small bone that is looked at all round)
    return np.where(bare & ~open_[piece] & (area[piece] < HOLE), 0.05, phi)


class Border:
    """Where a bone's joint surfaces end, as a smooth line.

    The source marks whole triangles of its bone, so the border it gives is the zigzag of their sides (several
    millimetres a step on a large bone). Living cartilage ends along a smooth line. Here every piece of joint surface
    gets a measure on the bone (1 well inside, 0 well outside): the share of marked area round each point, evened out
    over about half a source triangle on a grid LAT times finer than the source's. The piece ends where its measure
    passes the level at which the area inside is exactly the area the source marks. So the line runs through the
    middle of the zigzag, turns its corners round, moves nowhere by more than a part of one source triangle, and no
    piece gains or loses area. Nothing but the source's own marks goes into it, except where a joints file lists a
    correction with its published measurements (EDITS).

    The evening out is heat flow on the bone's surface itself, by true distance along it. The source's triangles are
    of very different sizes side by side; counted in triangles instead (as an earlier version did), the line jumped
    where a large one met small ones, which left small notches in the border. How far it reaches follows the size of
    the triangles round each place, and changes gradually from place to place."""

    def __init__(self, rv, rf, rc, edits=(), marks=None, more=None):
        """rc: the triangles of the bone rv, rf that are joint surface. marks (MARKED): a function that says of points on
        the bone, with the bone's normals there, whether they are; rc then only says which triangles have any. more (MORE):
        such a function for what belongs to it besides rc, right beside it."""
        self.rv, self.rf = rv, rf
        some = np.zeros(len(rf), dtype=bool)
        if more is not None:
            for w in CORNERS:
                some |= more(np.einsum('k,ikj->ij', w, rv[rf]), face_normals(rv, rf))
        self.ok = bool(rc.any())
        if not self.ok:
            return
        self.pq = trimesh.proximity.ProximityQuery(trimesh.Trimesh(rv, rf, process=False))
        self.near_tree = cKDTree(rv[np.unique(rf[rc])])
        take = rc | some
        for _ in range(RINGS if marks is None else MARK_RINGS):
            vm = np.zeros(len(rv), dtype=bool); vm[rf[take].ravel()] = True
            take = vm[rf].any(1)
        sub = np.where(take)[0]
        self.sub_of = np.full(len(rf), -1); self.sub_of[sub] = np.arange(len(sub))
        used = np.unique(rf[sub]); remap = np.full(len(rv), -1); remap[used] = np.arange(len(used))
        sf = remap[rf[sub]]
        P, T, par, self.node = lattice(rv[used], sf, LAT)
        mi = np.where(rc[sub])[0]
        comp = components(len(mi), face_pairs(sf[mi]))
        K = int(comp.max()) + 1
        fcomp = np.full(len(sf), -1); fcomp[mi] = comp
        tcomp = fcomp[par]; ta = face_areas(P, T); nP = len(P)
        if marks is not None:                          # (point by point, all of it one piece)
            K = 1; tcomp = np.where(marks(P[T].mean(1), face_normals(P, T)), 0, -1)
        if more is not None:                           # (the marks and what is added to them, connected anew)
            on = np.where((tcomp >= 0) | more(P[T].mean(1), face_normals(P, T)))[0]; c = components(len(on), face_pairs(T[on]))
            keep = (np.bincount(c, weights=ta[on]) >= MARK_PATCH) | (np.bincount(c, weights=tcomp[on] >= 0) > 0)
            tcomp = np.full(len(T), -1); tcomp[on] = np.where(keep, np.cumsum(keep) - 1, -1)[c]; K = int(keep.sum())
        tot = np.zeros(nP); np.add.at(tot, T.ravel(), np.repeat(ta, 3))
        U = np.zeros((nP, K)); m = tcomp >= 0
        np.add.at(U, (T[m].ravel(), np.repeat(tcomp[m], 3)), np.repeat(ta[m], 3))
        U /= np.maximum(tot, 1e-30)[:, None]
        # how far to even out at each place: the side of the source's triangles there, itself evened out over twice
        # that far, so that it changes gradually
        mass = np.maximum(tot / 3, 1e-14)
        side = np.sqrt(face_areas(rv[used], sf) * 4 / np.sqrt(3))[par]
        size = np.zeros(nP); np.add.at(size, T.ravel(), np.repeat(side * ta, 3)); size /= np.maximum(tot, 1e-30)
        size = heat(P, T, mass, np.full(len(T), float((side * ta).sum() / ta.sum()) ** 2 * 2), 1)(size[:, None])[:, 0]
        U = heat(P, T, mass, (EVEN * size[T].mean(1)) ** 2 / 2 if marks is None else np.full(len(T), MARK_EVEN ** 2 / 2), EVEN_STEPS)(U)
        phi = np.full(nP, -1.0); self.levels = []; self.marked = []; self.normals = []
        drop = {int(tcomp[np.where(m)[0][np.linalg.norm(P[T[m]].mean(1) - np.asarray(e['point']), axis=1).argmin()]]) for e in edits if e['kind'] == 'drop'}
        edits = [e for e in edits if e['kind'] != 'drop']
        for k in range(K):
            want = float(ta[tcomp == k].sum()); vals = U[:, k][T]
            lo, hi = 0.02, 0.98
            for _ in range(40):
                c = (lo + hi) / 2
                lo, hi = (c, hi) if area_above(vals, ta, c) > want else (lo, c)
            self.levels.append((lo + hi) / 2)
            if k in drop:
                continue
            self.marked.append(want)
            self.normals.append(unit((face_normals(P, T[tcomp == k]) * ta[tcomp == k][:, None]).sum(0)[None])[0])       # (which way the piece looks)
            phi = np.maximum(phi, U[:, k] - self.levels[-1])
        if edits:
            was = phi
            for e in edits:
                phi = edited(phi, e, P, T, [U[:, k] - self.levels[k] for k in range(K)])
            # (the corners where a correction meets the source's border are rounded; a straight border stays where it is,
            # and so does every stretch of the bone that no correction touches)
            stretch = components(nP, edges_of(T)); touched = np.isin(stretch, stretch[phi != was])
            phi = np.where(touched, heat(P, T, mass, np.full(len(T), EDIT_ROUND ** 2 / 2), EVEN_STEPS)(np.clip(phi, -1, 1)[:, None])[:, 0], phi)
        phi = without_holes(phi, T, mass)
        self.phi, self.grid = phi, (P, T)
        self.area = area_above(phi[T], ta, 0.0)
        # the line itself, for distances from it
        sp, self.length = border_line(P, T, phi)
        self.tree = cKDTree(sp) if len(sp) else None
        # points inside the border with their distance from it and the bone's normal there (width_at)
        ins = np.where(phi > 0)[0]
        tri_of = np.zeros(nP, dtype=np.int64); tri_of[T.ravel()] = np.repeat(par, 3)
        self.in_p = P[ins]; self.in_n = face_normals(rv[used], sf)[tri_of[ins]]
        self.in_d = self.tree.query(self.in_p)[0] if self.tree is not None and len(ins) else np.zeros(len(ins))

    def near(self, p):
        return self.near_tree.query(p)[0] < NEAR

    def at(self, p):
        """The measure at points on the bone (above nought: on a joint surface) and how far each is from the border."""
        if not len(p):
            return np.zeros(0), np.zeros(0)
        cp, _, tid = self.pq.on_surface(p)
        fi = self.sub_of[tid]; out = np.full(len(p), -1.0); m = fi >= 0
        if m.any():
            w = trimesh.triangles.points_to_barycentric(self.rv[self.rf[tid[m]]], cp[m])
            n = LAT; fi = fi[m]
            x, y = w[:, 1] * n, w[:, 2] * n
            i = np.clip(np.floor(x).astype(int), 0, n - 1); j = np.clip(np.floor(y).astype(int), 0, n - 1)
            j = np.minimum(j, n - 1 - i)
            fx, fy = x - i, y - j; s = fx + fy
            low = (s <= 1) | (i + j == n - 1)
            k = np.where(low & (s > 1), 1 / np.maximum(s, 1e-30), 1.0); fx, fy = fx * k, fy * k
            N = self.node; ph = self.phi
            lo = ph[N[fi, i, j]] * (1 - fx - fy) + ph[N[fi, i + 1, j]] * fx + ph[N[fi, i, j + 1]] * fy
            up = ph[N[fi, i + 1, np.minimum(j + 1, n)]] * (s - 1) + ph[N[fi, i + 1, j]] * (1 - fy) + ph[N[fi, i, j + 1]] * (1 - fx)
            out[m] = np.where(low, lo, up)
        d = self.tree.query(cp)[0] if self.tree is not None else np.full(len(p), np.inf)
        return out, d


class Borders:
    """The joint surfaces the source marks on a bone and those that a joints file adds to them (ADDED), as one."""

    def __init__(self, parts):
        self.parts = [b for b in parts if b.ok]
        self.ok = bool(self.parts)
        self.levels, self.marked = [c for b in self.parts for c in b.levels], [c for b in self.parts for c in b.marked]
        self.area, self.length = sum(b.area for b in self.parts), sum(b.length for b in self.parts)
        self.in_p, self.in_n, self.in_d = (np.concatenate([getattr(b, k) for b in self.parts]) for k in ('in_p', 'in_n', 'in_d'))

    def near(self, p):
        return np.any([b.near(p) for b in self.parts], axis=0)

    def at(self, p):
        phi, d = (np.stack(x) for x in zip(*[b.at(p) for b in self.parts]))
        k = phi.argmax(0), np.arange(len(p))
        return phi[k], d[k]


def runs_of(r):
    """The numbers packed as (gap, length) pairs in the app's landmark files (js/regions.js decodeRuns)."""
    out, at = [], -1
    for i in range(0, len(r), 2):
        at += r[i] + 1; out.extend(range(at, at + r[i + 1] + 1)); at += r[i + 1]
    return np.array(out, dtype=np.int64)


def painted_at(bone, marks, ids):
    """A function: do points on the bone (its full model) lie in the painted area of one of these landmarks?"""
    v, f = bone; subs = []
    for k in ids:
        m = marks[k]['full']; t = runs_of(m['t']); g = np.frombuffer(base64.b64decode(m['g']), dtype=np.int8).astype(np.float64)
        used, inv = np.unique(f[t], return_inverse=True)
        subs.append((trimesh.Trimesh(v, f[t], process=False), f[t], g[inv.reshape(-1, 3)] if len(g) == len(used) else g.reshape(-1, 3)))

    def at(p, n=None):
        out = np.zeros(len(p), dtype=bool)
        for mesh, tri, g in subs:
            cp, d, tid = trimesh.proximity.closest_point(mesh, p)
            w = trimesh.triangles.points_to_barycentric(v[tri[tid]], cp)
            out |= (d < 5e-5) & ((w * g[tid]).sum(1) < 0)
        return out
    return at


def inside_at(bone, capsule, disc):
    """A function: do points on the bone lie inside this capsule? Each looks RAYS ways over the half ball above it: a
    way that meets the capsule's inner side or the disc counts for, one that meets the capsule's outer side or nothing
    counts against, one that ends on the bone itself or starts in the capsule's own wall counts for neither."""
    S = Scene([('bone', *bone), ('capsule', *capsule)] + ([('disc', *disc)] if disc else []))
    mid = (disc or capsule)[0].mean(0)
    i = np.arange(RAYS) + 0.5; r = np.sqrt(i / RAYS); a = np.pi * (1 + 5 ** 0.5) * i
    ways = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], axis=1)

    def at(p, n):
        s = unit(np.cross(n, np.where(np.abs(n[:, 0:1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]]))); b = np.cross(n, s)
        o = p + n * 1e-4; score = np.zeros(len(p))
        for w in ways:
            d = s * w[0] + b * w[1] + n * w[2]
            t, prim = S.cast(o, d); k = np.maximum(prim, 0); m = np.where(prim >= 0, S.mesh_of(k), -1)
            q = o + d * np.where(prim >= 0, t, 0)[:, None]
            wall = np.where((S.ng[k] * d).sum(1) > 0, 0, np.where((S.ng[k] * (mid - q)).sum(1) > 0, 1, -1))
            score += np.select([m < 0, m == 0, m == 1], [-1, 0, wall], 1)
        return score > 0
    return at


def opposite_at(border, reach):
    """A function: do points on a bone lie straight across from a joint surface of the bone beside it (border: that
    bone's)? Seen along the direction in which that joint surface looks. Where the two bones of the model run into each
    other a point may lie up to LAPPED behind the joint surface."""
    S = Scene([('', border.rv, border.rf)])

    def at(p, n):
        out = np.zeros(len(p), dtype=bool)
        for m in border.normals:
            i = np.where((n @ m < -FACES) & ~out)[0]; q = p[i] + m * LAPPED
            t, prim = S.cast(q, np.broadcast_to(-m, (len(i), 3)).copy()); hit = (prim >= 0) & (t < reach + LAPPED)
            out[i[hit]] = border.at(q[hit] - m * t[hit][:, None])[0] > 0
        return out
    return at


def against_at(part, reach, near):
    """A function: do points on a bone face this part of the model from no further than reach (or lie in it)?"""
    m = trimesh.Trimesh(*part, process=False); c, r = near or ((0, 0, 0), np.inf)

    def at(p, n):
        out = np.linalg.norm(p - np.asarray(c), axis=1) < r
        if out.any():
            i = np.where(out)[0]; cp, d, _ = trimesh.proximity.closest_point(m, p[i])
            out[i] = (d < reach) & (((unit(cp - p[i]) * n[i]).sum(1) > FACES) | m.contains(p[i]))
        return out
    return at


def mirrored_at(border):
    """A function: do points on a bone lie where the other side of the bone has a joint surface, and have none themselves?"""
    def at(p, n):
        q = p * [-1, 1, 1]
        return (border.pq.on_surface(q)[1] < 0.002) & (border.at(q)[0] > 0) & (border.at(p)[0] <= 0)
    return at


def flat_face(v, f, point, degrees):
    """The triangles of a bone that make the smooth face round a point: connected with the one there, each turned away
    from the direction of the whole by no more than so many degrees."""
    N, area = face_normals(v, f), face_areas(v, f); pairs = face_pairs(f)
    seed = int(trimesh.proximity.closest_point(trimesh.Trimesh(v, f, process=False), np.asarray([point], dtype=float))[2][0])
    way = N[seed]; on = np.zeros(len(f), dtype=bool)
    for _ in range(6):
        ok = np.where(N @ way > np.cos(np.radians(degrees)))[0]; at = np.full(len(f), -1); at[ok] = np.arange(len(ok))
        c = components(len(ok), at[pairs[(at[pairs] >= 0).all(1)]]); now = np.zeros(len(f), dtype=bool)
        if at[seed] < 0:
            sys.exit(f'no smooth face of {degrees} degrees round {point}')
        now[ok[c == c[at[seed]]]] = True
        if (now == on).all():
            break
        on = now; way = unit((N[on] * area[on][:, None]).sum(0)[None])[0]
    return on


def looks_at(border, reach):
    """A function: how far from the neighbouring bone (border: that bone's) do points on a bone lie, straight out from it,
    and how far inside the neighbour's joint surface (outside: below nought) is the place they look at? No further than
    reach (else inf, inf)."""
    S = Scene([('', border.rv, border.rf)])

    def at(p, n):
        gap, deep = np.full(len(p), np.inf), np.full(len(p), np.inf)
        o = p + n * 1e-5; t, prim = S.cast(o, n); i = np.where((prim >= 0) & (t < reach))[0]
        if len(i):
            phi, d = border.at(o[i] + n[i] * t[i][:, None]); gap[i] = t[i]; deep[i] = np.minimum(d, 1.0) * np.sign(phi)
        return gap, deep
    return at


def added_at(rules, soft, bones, border_of):
    """A function: do points on a bone, with its normals there, belong to what these rules (MORE) add to its marks?"""
    fs = []
    for r in rules:
        if r['kind'] == 'across':
            fs.append(lambda p, n, look=looks_at(border_of(r['bone']), r['reach']): np.isfinite((x := look(p, n))[0]) & (x[1] > 0))
        elif r['kind'] == 'against':
            fs.append(against_at(bones.get(r['part'], soft.get(r['part'])), r['reach'], r['near']))
        else:
            sys.exit(f"no such rule beside the marks: {r['kind']}")
    return lambda p, n: np.any([f(p, n) for f in fs], axis=0)


def border_marked(rule, bone, soft, marks, edits, bones, border_of):
    """The border of a joint surface that the source does not mark, worked out from the app's own model (MARKED, ADDED)."""
    if rule['kind'] == 'painted':
        yes = painted_at(bone, marks(), rule['landmarks'])
        box = np.concatenate([bone[0][bone[1][runs_of(marks()[k]['full']['t'])]].reshape(-1, 3) for k in rule['landmarks']])
    elif rule['kind'] == 'opposite':
        other = border_of(rule['bone']); yes = opposite_at(other, rule['reach'])
        box = np.concatenate([other.in_p + s * rule['reach'] for s in (-1, 1)])
    elif rule['kind'] == 'against':
        part = bones.get(rule['part'], soft.get(rule['part'])); yes = against_at(part, rule['reach'], rule['near'])
        box = np.concatenate([part[0] + s * rule['reach'] for s in (-1, 1)])
        if rule['near']:
            box = np.asarray(rule['near'][0]) + rule['near'][1] * np.array([[-1.0], [1.0]])
    elif rule['kind'] == 'mirrored':
        other = border_of(None); yes = mirrored_at(other); box = other.in_p * [-1, 1, 1]
    else:
        see = inside_at(bone, soft[rule['capsule']], soft[rule['disc']] if rule['disc'] else None); box = soft[rule['capsule']][0]
        not_in = painted_at(bone, marks(), rule['without']) if rule['without'] else None
        yes = lambda p, n: see(p, n) & ~(not_in(p) if not_in else np.zeros(len(p), dtype=bool))      # noqa: E731
    lo, hi = box.min(0) - 0.004, box.max(0) + 0.004
    v, f, ix = finer(*bone, lo, hi)
    n = face_normals(v, f[ix]); some = np.zeros(len(f), dtype=bool)
    for w in CORNERS:
        some[ix] |= yes(np.einsum('k,ikj->ij', w, v[f[ix]]), n)
    # (inside a capsule the largest connected patch: a wall that happens to look into it from elsewhere is none of it)
    mi = np.where(some)[0]; c = components(len(mi), face_pairs(f[mi])); size = np.bincount(c, weights=face_areas(v, f[mi]))
    rc = np.zeros(len(f), dtype=bool); rc[mi[size[c] >= (size.max() if rule['kind'] == 'inside' else MARK_PATCH)]] = True
    tree = cKDTree(v[f[rc]].reshape(-1, 3))
    return Border(v, f, rc, edits, lambda p, n: yes(p, n) & (tree.query(p)[0] < 1.5 * MARK_SIDE))


def outline_at(border, near):
    """For two joint surfaces that are alike: a function that says of points on a bone (with its normals there) how far
    inside the outline of the neighbouring bone's joint surface by this point they lie (outside: below nought), seen along
    the direction in which that surface looks."""
    own = min(getattr(border, 'parts', [border]), key=lambda b: np.linalg.norm(b.in_p - near, axis=1).min())
    P, T = own.grid; T = T[(own.phi[T] > 0).all(1)]; comp = components(len(P), edges_of(T))
    ins = np.where(own.phi > 0)[0]; tree = cKDTree(P[ins]); of = lambda p: comp[ins[tree.query(p)[1]]]                    # noqa: E731
    piece = of(np.asarray(near)[None])[0]; T = T[comp[T[:, 0]] == piece]
    m = unit((face_normals(P, T) * face_areas(P, T)[:, None]).sum(0)[None])[0]
    flat = np.linalg.svd(m[None])[2][1:]               # (the plane it is seen on)
    line = cKDTree(own.tree.data[of(own.tree.data) == piece] @ flat.T); S = Scene([('', own.rv, own.rf)])

    def measure(p, n):
        q = p + m * LAPPED; t, prim = S.cast(q, np.broadcast_to(-m, p.shape).copy()); inside = np.zeros(len(p), dtype=bool)
        i = np.where((prim >= 0) & (n @ m < 0))[0]; at = q[i] - m * t[i][:, None]
        inside[i] = (own.at(at)[0] > 0) & (of(at) == piece)
        return line.query(p @ flat.T)[0] * np.where(inside, 1, -1)
    return measure


class JointBorders:
    """The border of the joint surfaces of each bone a joints file D works with: the source's marks (surf) with the
    corrections and additions D lists."""

    def __init__(self, D, surf):
        self.D, self.surf, self.borders, self._whole = D, surf, {}, {}
        self.source = {}
        for mf in D.BONE_MANIFESTS:
            for p in json.load(open(os.path.join(ROOT, mf)))['parts']:
                self.source.setdefault(p['id'], p.get('source_object'))

    def whole(self, kind):
        """The full models of the bones and of what lies over them (read once)."""
        if not self._whole:
            self._whole.update({k: {i: m for pat in pats for i, m in load_glb(os.path.join(ROOT, (pat if isinstance(pat, str) else pat[0]).format(level='full'))).items()}
                                for k, pats in (('bones', self.D.BONES), ('soft', self.D.SOFT))})
        return self._whole[kind]

    def of(self, b):
        """The smooth border of a bone's joint surfaces (made once, used at every level); None: it has none."""
        if b not in self.borders:
            D, surf, whole = self.D, self.surf, self.whole
            so = (self.source.get(b) or '').replace('/', '_')
            flip = so.endswith(MIRRORED)                   # (the app's left hip bone is the source's right one, mirrored)
            so = so[:-len(MIRRORED)] if flip else so
            self.borders[b] = None
            marked = bool(so) and so + '__v' in surf.files and bool(surf[so + '__c'].any())
            edits, rules, more, beside = (getattr(D, k, {}).get(b, ()) for k in ('EDITS', 'MARKED', 'ADDED', 'MORE'))
            edits = [{**e, 'line': under_ring(whole('soft')[e['part']], whole('bones')[b])} if e['kind'] == 'under' else
                     {**e, 'line': outline_at(self.of(e['bone']), e['near'])} if e['kind'] == 'alike' else
                     {**e, 'line': lambda p, n, look=looks_at(self.of(e['bone']), e['reach']): look(p, n)[1]} if e['kind'] == 'agree' else e for e in edits]
            if bool(rules) and marked or (more or beside) and not marked:
                sys.exit(f'{b}: MARKED is for a bone the source does not mark, ADDED and MORE for one it does')
            found = []
            if marked:
                sv, sf = getattr(D, 'placed', lambda b, p: p)(b, app(surf[so + '__v'])), surf[so + '__f'].astype(np.int64)
                if flip:
                    sv, sf = sv * [-1, 1, 1], sf[:, ::-1]
                rc = surf[so + '__c'].astype(bool)
                for r in beside:
                    if r['kind'] == 'flat':
                        rc = rc | flat_face(sv, sf, r['point'], r['degrees'])
                beside = [r for r in beside if r['kind'] != 'flat']
                found.append(Border(sv, sf, rc, edits, more=added_at(beside, whole('soft'), whole('bones'), self.of) if beside else None))
            for rule in ([rules] if isinstance(rules, dict) else rules) or more:
                found.append(border_marked(rule, whole('bones')[b], whole('soft'), lambda: json.load(open(os.path.join(ROOT, D.PAINTED)))['marks'], () if marked else edits,
                                           whole('bones'), lambda k: found[0] if k is None else self.of(k)))
            if found:
                self.borders[b] = found[0] if len(found) == 1 else Borders(found)
        return self.borders[b]


def joint_surface(v, f, border, seg, inner):
    """The source's joint surfaces carried onto a bone of the app (v, f), ending along the smooth border.
    seg, inner: the longest side across the border and inside the surface (MESH[level]; None: the level's triangles
    are only cut along the border, none is made smaller). Every new point lies on a side or a face of the bone, so the
    surface stays the bone's own. Returns points, the triangles that are joint surface, and for each the number of the
    bone's triangle it lies on."""
    idx = np.where(border.near(v))[0]
    if not len(idx):
        return None
    phi = np.full(len(v), -1.0); bd = np.full(len(v), np.inf); known = np.zeros(len(v), dtype=bool)
    phi[idx], bd[idx] = border.at(v[idx]); known[idx] = True
    parent = np.arange(len(f))

    def local_edges():
        return np.unique(edges_of(f[known[f].any(1)]), axis=0)

    def split(E, pts, vals=None):
        nonlocal v, f, parent, phi, bd, known
        v, f, (parent,) = split_edges(v, f, [parent], E, pts)
        pv, pd = border.at(pts) if vals is None else vals
        phi = np.concatenate([phi, pv]); bd = np.concatenate([bd, pd]); known = np.concatenate([known, np.ones(len(pts), dtype=bool)])

    # a thin tongue of the surface (or a gap in it) between two points of one kind: the side is cut at its middle
    for _ in range(3):
        E = local_edges(); a, b = E[:, 0], E[:, 1]
        cand = (phi[a] * phi[b] > 0) & (np.linalg.norm(v[a] - v[b], axis=1) > 0.0015)
        if not cand.any():
            break
        mid = (v[a[cand]] + v[b[cand]]) / 2; pm, dm = border.at(mid)
        diff = pm * phi[a[cand]] < 0
        if not diff.any():
            break
        split(E[cand][diff], mid[diff], (pm[diff], dm[diff]))
    # no long side across the border (so the line is round) and none too long inside the sheet
    for _ in range(14):
        E = local_edges(); a, b = E[:, 0], E[:, 1]
        L = np.linalg.norm(v[a] - v[b], axis=1); need = np.zeros(len(E), dtype=bool)
        if seg is not None:
            need |= (L > seg) & (phi[a] * phi[b] < 0)
        if inner is not None:
            need |= (L > inner) & (phi[a] > 0) & (phi[b] > 0)
        if not need.any():
            break
        split(E[need], (v[a[need]] + v[b[need]]) / 2)
    # every side that runs from the surface to off it is cut where it crosses the border
    E = local_edges(); a, b = E[:, 0], E[:, 1]
    cross = phi[a] * phi[b] < 0
    if cross.any():
        a, b = a[cross], b[cross]
        sw = phi[a] < 0; a, b = np.where(sw, b, a), np.where(sw, a, b)       # a on the surface, b off it
        lo, hi, flo, fhi = np.zeros(len(a)), np.ones(len(a)), phi[a].copy(), phi[b].copy()
        t = flo / (flo - fhi)
        for _ in range(3):
            val, _ = border.at(v[a] + t[:, None] * (v[b] - v[a])); inn = val > 0
            lo, flo = np.where(inn, t, lo), np.where(inn, val, flo)
            hi, fhi = np.where(inn, hi, t), np.where(inn, fhi, val)
            t = lo + (hi - lo) * flo / np.maximum(flo - fhi, 1e-12)
        # a crossing right beside an end of the side: the border goes through that end (no sliver is cut off)
        phi[a[t < SNAP]] = 0.0; phi[b[t > 1 - SNAP]] = 0.0
        keep = phi[a] * phi[b] < 0
        a, b, t = a[keep], b[keep], np.clip(t[keep], 0.04, 0.96)
        if len(a):
            split(np.stack([a, b], axis=1), v[a] + t[:, None] * (v[b] - v[a]), (np.zeros(len(a)), np.zeros(len(a))))
    s = np.sign(phi)[f]; n_out = (s < 0).sum(1); n_in = (s > 0).sum(1)
    assert not ((n_out > 0) & (n_in > 0)).any()
    inside = (n_out == 0) & (n_in > 0)
    amb = (n_out == 0) & (n_in == 0)            # every corner on the border: the middle decides
    if amb.any():
        inside[amb] = border.at(v[f[amb]].mean(1))[0] > 0
    if not inside.any():
        return None
    pf = f[inside]; used = np.unique(pf); remap = np.full(len(v), -1); remap[used] = np.arange(len(used))
    return v[used], remap[pf], parent[inside]


def split_by_facing(pv, pf, parent, others, reach):
    """A bone with several joints on one sheet of joint surface: the sheet is cut where the bone it looks at changes.
    Each point of the surface votes for the bone it looks at; a point that looks at nothing gets the votes of the
    points round it, evened out between them (the harmonic field), and all votes are then spread over SPREAD of
    surface, so the line between two joints' cartilage is a smooth one and not the zigzag of the triangles. The cut
    points lie on the bone's own edges, where two bones have as many votes. Returns points, triangles, their parents
    and per triangle the bone looked at (-1: none)."""
    n = vertex_normals(pv, pf)
    t, prim = others.cast(pv + n * 1e-5, n)
    lab = np.where(t < reach, others.mesh_of(np.maximum(prim, 0)), -1)
    e = np.unique(edges_of(pf), axis=0)
    nv = len(pv)
    ids = np.unique(lab[lab >= 0])
    if len(ids) < 2:
        return pv, pf, parent, np.where(components(len(pf), face_pairs(pf)) >= 0, ids[0] if len(ids) else -1, -1)
    # the surface's own measure of nearness: the usual (cotangent) weights of its sides, and the area round each point
    C = np.zeros(len(pf) * 3); I = np.zeros(len(pf) * 3, dtype=np.int64); K = I.copy(); m = len(pf)
    for j in range(3):
        o, x, y = pf[:, j], pf[:, (j + 1) % 3], pf[:, (j + 2) % 3]
        u, w = pv[x] - pv[o], pv[y] - pv[o]
        C[j * m:(j + 1) * m] = np.clip(0.5 * np.einsum('ij,ij->i', u, w) / np.maximum(np.linalg.norm(np.cross(u, w), axis=1), 1e-14), 0.02, 20.0)
        I[j * m:(j + 1) * m], K[j * m:(j + 1) * m] = x, y
    W = coo_matrix((np.concatenate([C, C]), (np.concatenate([I, K]), np.concatenate([K, I]))), shape=(nv, nv)).tocsr()
    A = np.zeros(nv); np.add.at(A, pf.ravel(), np.repeat(face_areas(pv, pf) / 3, 3))
    L = diags(np.asarray(W.sum(1)).ravel()) - W
    V = (lab[:, None] == ids[None, :]).astype(np.float64)
    know = lab >= 0
    reachable = np.isin(connected_components(W, directed=False)[1], np.unique(connected_components(W, directed=False)[1][know]))
    un = np.where(~know & reachable)[0]
    if len(un):
        lu = splu((L[un][:, un] + diags(np.full(len(un), 1e-9))).tocsc())
        V[un] = lu.solve(np.asarray(-(L[un][:, np.where(know)[0]] @ V[know])))
    V = splu((diags(A) + 0.5 * SPREAD ** 2 * L).tocsc()).solve(A[:, None] * V)
    won = V.argmax(1); lab = np.where(reachable, won, -1)
    a, b = e[:, 0], e[:, 1]
    diff = (lab[a] != lab[b]) & (lab[a] >= 0) & (lab[b] >= 0)
    if diff.any():
        a, b = a[diff], b[diff]; la, lb = lab[a], lab[b]
        da, db = V[a, la] - V[a, lb], V[b, lb] - V[b, la]          # (each end's lead for its own bone over the other end's)
        x = np.clip(da / np.maximum(da + db, 1e-12), 0.06, 0.94)
        pv, pf, (parent,) = split_edges(pv, pf, [parent], np.stack([a, b], axis=1), pv[a] + x[:, None] * (pv[b] - pv[a]))
        lab = np.concatenate([lab, np.full(len(pv) - nv, -2)])
    Lf = lab[pf]
    flab = np.where(Lf == -2, -1, Lf).max(1)               # the corners that are not cut points all look at one bone
    allcut = (Lf == -2).all(1)
    if allcut.any():                                       # where three bones' areas meet: with a neighbour
        pairs = face_pairs(pf)
        for i in np.where(allcut)[0].tolist():
            ns = [j for x, y in pairs[(pairs == i).any(1)].tolist() for j in (x, y) if j != i and flab[j] >= 0]
            flab[i] = flab[ns[0]] if ns else -1
    return pv, pf, parent, np.where(flab >= 0, ids[np.maximum(flab, 0)], -1)


def unpinch(f, nv):
    """Where two fans of triangles of one piece touch at a single point, the point is doubled, one for each fan (so the
    wall round the piece's border is a closed band on each). Returns the triangles and, for every point, the point it
    is a copy of."""
    inc = [[] for _ in range(nv)]
    for i, tri in enumerate(f.tolist()):
        for x in tri:
            inc[x].append(i)
    f0 = f.tolist(); f = f.copy(); src = list(range(nv))
    for vtx in range(nv):
        if len(inc[vtx]) < 2:
            continue
        other = {i: set(f0[i]) - {vtx} for i in inc[vtx]}
        left = set(inc[vtx]); groups = []
        while left:
            g = {left.pop()}; grow = True
            while grow:
                grow = False
                for i in list(left):
                    if any(other[i] & other[j] for j in g):
                        g.add(i); left.discard(i); grow = True
            groups.append(g)
        for g in groups[1:]:
            k = len(src); src.append(vtx)
            for i in g:
                f[i][f[i] == vtx] = k
    return f, np.array(src, dtype=np.int64)


def edge_faces(f):
    """Each side of a surface once (a < b), the triangles on it (the second -1 on a side with one) and how many."""
    de = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); fid = np.tile(np.arange(len(f)), 3)
    key = np.sort(de, axis=1)
    order = np.lexsort((key[:, 1], key[:, 0])); key, fid = key[order], fid[order]
    first = np.ones(len(key), dtype=bool); first[1:] = (key[1:] != key[:-1]).any(1)
    idx = np.where(first)[0]; cnt = np.diff(np.append(idx, len(key)))
    f2 = np.where(cnt >= 2, fid[np.minimum(idx + 1, len(key) - 1)], -1)
    return key[idx], fid[idx], f2, cnt


def normals_at(bv, bf, N, parent, p):
    """The directions N (one at each point of a bone) carried to points p on its triangles `parent`: straight between
    a triangle's three corners, so the direction turns evenly over the bone and is the same from both sides of a side."""
    w = trimesh.triangles.points_to_barycentric(bv[bf[parent]], p)
    w = np.clip(w, 0.0, 1.0); w /= np.maximum(w.sum(1), 1e-12)[:, None]
    return unit(np.einsum('ik,ikj->ij', w, N[bf[parent]]))


def cover_room(h):
    """How thick a layer may be under a cover whose outer face is h above the bone: CLEAR_SOFT below that face; where
    the cover lies nearer the bone than twice that, halfway between bone and cover; never under T_FILM (so the layer
    comes through a cover only where the bone itself does)."""
    return np.where(h >= 2 * CLEAR_SOFT, h - CLEAR_SOFT, np.maximum(0.5 * h, T_FILM))


def soften(cap, E, L, slope):
    """The largest thickness that is nowhere above cap and changes by no more than `slope` along any side."""
    t = cap.copy()
    for _ in range(600):
        new = t.copy()
        np.minimum.at(new, E[:, 0], t[E[:, 1]] + slope * L)
        np.minimum.at(new, E[:, 1], t[E[:, 0]] + slope * L)
        if float((t - new).max()) < 1e-8:
            break
        t = new
    return t


def width_at(p, n, dist, border, cap):
    """How wide the joint surface is round each point p: the radius of the largest circle on the surface that holds
    the point and lies inside the border (a narrow tongue of a wide sheet counts as narrow). The circles tried are
    those round the points themselves and round the border's own fine grid of points. Radii above `cap` count as cap."""
    cp = np.concatenate([p, border.in_p]); cn = np.concatenate([n, border.in_n]); rad = np.minimum(np.concatenate([dist, border.in_d]), cap)
    R = np.minimum(dist, cap).copy()
    order = np.argsort(-rad); order = order[rad[order] > 0]
    if not len(order):
        return R
    tree = cKDTree(p)
    for j, idx in zip(order.tolist(), tree.query_ball_point(cp[order], rad[order])):
        if not idx:
            continue
        idx = np.asarray(idx, dtype=np.int64)
        idx = idx[(R[idx] < rad[j]) & (n[idx] @ cn[j] > 0.5)]      # (not a facet on another side of the bone)
        R[idx] = rad[j]
    return R


def ink_lines(o, f, ridge, valley, min_run):
    """The length of the lines the app would ink inside a sheet's outer face (as js/inner-lines.js findCreases): the
    sides at which the face folds by more than `ridge` degrees (in a valley: `valley`), joined into runs at shared
    points. A run counts when it is at least min_run long, or touches the sheet's border (it then joins the border's
    own line, which is always drawn)."""
    E, f1, f2, cnt = edge_faces(f)
    m = cnt == 2
    if not m.any():
        return 0.0
    fn = face_normals(o, f); d = np.einsum('ij,ij->i', fn[f1[m]], fn[f2[m]])
    a, b = E[m][:, 0], E[m][:, 1]
    far = f[f2[m]].sum(1) - a - b
    up = np.einsum('ij,ij->i', o[far] - o[a], fn[f1[m]]) > 0
    crease = (d < np.cos(np.radians(valley))) | ((d < np.cos(np.radians(ridge))) & ~up)
    if not crease.any():
        return 0.0
    a, b = a[crease], b[crease]; L = np.linalg.norm(o[a] - o[b], axis=1)
    nv = len(o)
    lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(nv, nv)), directed=False)[1]
    onb = np.zeros(nv, dtype=bool); onb[np.unique(E[cnt == 1])] = True
    run = np.bincount(lab[a], weights=L, minlength=nv)
    touch = np.bincount(lab[a], weights=(onb[a] | onb[b]).astype(float), minlength=nv) > 0
    keep = (run[lab[a]] >= min_run) | touch[lab[a]]
    return float(L[keep].sum())


def layer_on_bone(bone, s, n_real, others, want_o, soft_scene, mesh):
    """The cartilage layer on one bone: its thickness at every point of the joint surfaces that parts take, as one
    field over the whole bone (so two parts that meet on it agree along their seam), on triangles made finer wherever
    the thickness changes.

    The thickness at a point is the least of
      - the thickness asked for there (the part's published mean),
      - its share of the space to the facing bone, less CLEAR (never under T_FLOOR),
      - the room under what lies over the surface (cover_room; a capsule, ligament, meniscus, labrum or disc is a
        closed solid: the layer may lie inside it, but stays below the face through which a ray leaves it),
      - what its neighbours allow: where something holds the layer down, it changes by no more than SLOPE,
    and near the border the lip: from nothing at the border it rises to that value over LIP_W times the thickness
    asked (less on a surface narrower than that), along a curve that ends level, so the lip has no step at its top.
    Then the triangles: a side is cut in two where the thickness at its middle would differ from the straight line
    between its ends by more than the level's error (down to the level's shortest side), and where the middle of a
    side or of a triangle would come through a cover or into the facing layer. What still does at the end is brought
    down, and counted."""
    bv, bf = bone
    tol, lmin = mesh[2], mesh[3]
    sel = np.where((s['taken'] >= 0) & (s['taken'] < n_real))[0]
    if not len(sel):
        return None
    f0 = s['f'][sel]; used = np.unique(f0); remap = np.full(len(s['v']), -1); remap[used] = np.arange(len(used))
    p = s['v'][used].copy(); f = remap[f0]
    parent, part, Tf = s['parent'][sel].copy(), s['taken'][sel].copy(), s['T'][sel].copy()
    share = np.minimum(np.bincount(s['parent'], weights=s['area'], minlength=len(bf)) / np.maximum(face_areas(bv, bf), 1e-30), 1.0)
    BN = vertex_normals(bv, bf, share + 0.02)      # (at the edge of a facet the layer stands on its own facet)
    border = s['border']

    def look(pts, par, T):
        """At points on the bone: the direction the layer grows in, the distance from the border, the room to the
        facing bone and the height of the outer face of what lies over the point (inf: nothing)."""
        n = normals_at(bv, bf, BN, par, pts)
        dist = border.at(pts)[1]
        hb = np.full(len(pts), np.inf); hc = np.full(len(pts), np.inf)
        dirs, cs = cone(n)
        for d, c in zip(dirs, cs):
            t, prim = others.cast(pts + d * 1e-5, d)
            tw = np.where(prim >= 0, want_o[np.maximum(prim, 0)], 0.0) if len(want_o) else np.zeros(len(pts))
            hb = np.minimum(hb, np.where(np.isfinite(t), t * c * T / np.maximum(T + tw, 1e-12) - CLEAR, np.inf))
            hc = np.minimum(hc, soft_scene.way_out(pts + d * 1e-6, d, T / c + 0.001) * c)
        return n, dist, hb, hc

    def asked(nv):
        Tv = np.full(nv, np.inf); np.minimum.at(Tv, f.ravel(), np.repeat(Tf, 3))
        return Tv

    nv = len(p)
    vpar = np.zeros(nv, dtype=np.int64); vpar[f.ravel()] = np.repeat(parent, 3)
    n, dist, hb, hc = look(p, vpar, asked(nv))
    capx = np.full(nv, np.inf)
    E, f1, f2, cnt = edge_faces(f)
    bvx = np.unique(E[cnt == 1]); rim = np.zeros(nv, dtype=bool); rim[bvx[dist[bvx] <= 0.0004]] = True

    def grow(pts, par, T):
        """New points join the surface (their numbers follow the old ones)."""
        nonlocal p, n, dist, hb, hc, capx, rim
        n2, d2, hb2, hc2 = look(pts, par, T)
        p = np.concatenate([p, pts]); n = np.concatenate([n, n2]); dist = np.concatenate([dist, d2])
        hb = np.concatenate([hb, hb2]); hc = np.concatenate([hc, hc2])
        capx = np.concatenate([capx, np.full(len(pts), np.inf)]); rim = np.concatenate([rim, np.zeros(len(pts), dtype=bool)])

    # a triangle that is all border (three sides on it) gets a point at its middle: no layer lies flat on the bone
    side_cnt = {(int(a), int(b)): int(c) for (a, b), c in zip(E, cnt)}
    lone = np.array([all(side_cnt[(min(x, y), max(x, y))] == 1 for x, y in ((a, b), (b, c), (c, a))) for a, b, c in f.tolist()], dtype=bool) & rim[f].all(1)
    if lone.any():
        k = np.where(lone)[0]; ci = len(p) + np.arange(len(k)); fa, fb, fc = f[k, 0], f[k, 1], f[k, 2]
        grow(p[f[k]].mean(1), parent[k], Tf[k])
        f = np.concatenate([f[~lone], np.stack([fa, fb, ci], 1), np.stack([fb, fc, ci], 1), np.stack([fc, fa, ci], 1)])
        parent = np.concatenate([parent[~lone], np.tile(parent[k], 3)]); part = np.concatenate([part[~lone], np.tile(part[k], 3)])
        Tf = np.concatenate([Tf[~lone], np.tile(Tf[k], 3)])

    def field():
        """The thickness at every point as things stand."""
        nv = len(p); Tv = asked(nv)
        E, f1, f2, cnt = edge_faces(f)
        L = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1)
        W = coo_matrix((np.ones(2 * len(E)), (np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]]))), shape=(nv, nv)).tocsr()
        R = width_at(p, n, np.where(rim, 0.0, dist), border, 1.05 * float(Tv.max()) / NARROW)
        w = np.maximum(np.minimum(LIP_W * Tv, 0.9 * R), 1e-6)
        Teff = np.minimum(Tv, NARROW * R)
        lipf = lip(dist / w); lipf[rim] = 0.0
        cap = np.minimum(np.minimum(Teff, capx), np.minimum(np.maximum(hb, T_FLOOR), cover_room(hc)))
        P = soften(cap, E, L, SLOPE)
        deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
        for _ in range(2):                                 # (a crest between two dips and the top of a slope are rounded: downwards only)
            P = np.minimum(P, 0.5 * P + 0.5 * (W @ P) / deg)
        return {'E': E, 'f1': f1, 'f2': f2, 'cnt': cnt, 'L': L, 'R': R, 'P': P, 't': P * lipf, 'Tv': Tv}

    seen = {}                                              # the middle of a side, looked at once: (distance from the border, bone room, cover height)
    passes = 0
    for passes in range(8):
        F = field(); E, L, P, t, R = F['E'], F['L'], F['P'], F['t'], F['R']
        m = F['cnt'] == 2
        a, b, Li, g1, g2 = E[m][:, 0], E[m][:, 1], L[m], F['f1'][m], F['f2'][m]
        both = rim[a] & rim[b]
        cand = np.where((Li > lmin) | both)[0]
        if not len(cand):
            break
        Tm = np.minimum(Tf[g1], Tf[g2])
        new = [i for i in cand.tolist() if (int(a[i]), int(b[i])) not in seen]
        if new:
            new = np.array(new)
            _, d2, hb2, hc2 = look(0.5 * (p[a[new]] + p[b[new]]), parent[g1[new]], Tm[new])
            for i, x, y, z in zip(new.tolist(), d2.tolist(), hb2.tolist(), hc2.tolist()):
                seen[(int(a[i]), int(b[i]))] = (x, y, z)
        mid = np.array([seen[(int(a[i]), int(b[i]))] for i in cand.tolist()])
        ac, bc, Lc, Tc = a[cand], b[cand], Li[cand], Tm[cand]
        Rm = 0.5 * (R[ac] + R[bc]); wm = np.maximum(np.minimum(LIP_W * Tc, 0.9 * Rm), 1e-6)
        # (the room to the facing bone is taken as it is at the two ends: the space between two bones' triangles is
        # uneven on the scale of those triangles, and following it would cost thousands of triangles for nothing seen)
        room_c = cover_room(mid[:, 2])
        capm = np.minimum(np.minimum(Tc, NARROW * Rm), np.minimum(np.maximum(0.5 * (hb[ac] + hb[bc]), T_FLOOR), room_c))
        target = np.minimum(capm, 0.5 * (P[ac] + P[bc])) * lip(mid[:, 0] / wm)
        line = 0.5 * (t[ac] + t[bc])
        thr = np.maximum(tol, GAIN * Tc)
        need = (((target - line > thr) | (line - np.minimum(room_c, np.maximum(mid[:, 1], T_FLOOR)) > thr)) & (Lc > lmin)) | both[cand]
        if not need.any():
            break
        k = cand[need]
        pts = 0.5 * (p[a[k]] + p[b[k]]); par = parent[g1[k]]
        _, f, (parent, part, Tf) = split_edges(p, f, [parent, part, Tf], np.stack([a[k], b[k]], axis=1), pts)
        grow(pts, par, Tm[k])

    # between the points: the middle of every triangle and of every side is looked at, and a close grid of points
    # wherever something lies over the surface
    wts = [(1 / 3, 1 / 3, 1 / 3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5)]
    wts += [(i / GRID, j / GRID, (GRID - i - j) / GRID) for i in range(GRID) for j in range(GRID - i + 1) if max(i, j, GRID - i - j) < GRID]

    def too_high(t):
        """Where the layer of thickness t (one number a point) comes through a cover or into the facing layer between
        its points: for each place looked at in the triangles, (those triangles, the place, how high the layer stands
        there, the room it has, comes through a cover, runs into the facing layer)."""
        o = p + n * t[:, None]; fn0 = face_normals(p, f)
        covered = np.where(np.isfinite(hc[f]).any(1))[0]
        for nw, w in enumerate(wts):
            k = np.arange(len(f)) if nw < 4 else covered
            if not len(k):
                continue
            fw, Tw, fnw = f[k], Tf[k], fn0[k]
            base = p[fw[:, 0]] * w[0] + p[fw[:, 1]] * w[1] + p[fw[:, 2]] * w[2]
            top = o[fw[:, 0]] * w[0] + o[fw[:, 1]] * w[1] + o[fw[:, 2]] * w[2]
            d = top - base; Ls = np.linalg.norm(d, axis=1); up = np.einsum('ij,ij->i', d, fnw) > 1e-7
            dn = np.where(Ls[:, None] > 1e-9, d / np.maximum(Ls, 1e-12)[:, None], fnw)
            h_c = soft_scene.way_out(base + dn * 1e-6, dn, float(Ls.max()) + 0.001)
            room_c = np.maximum(np.maximum(h_c - TOLV, 0.5 * h_c), T_FILM)
            tb, prim = others.cast(base + dn * 1e-5, dn)
            tw = np.where(prim >= 0, want_o[np.maximum(prim, 0)], 0.0) if len(want_o) else np.zeros(len(fw))
            room_b = np.where(np.isfinite(tb), np.maximum(tb * Tw / np.maximum(Tw + tw, 1e-12) - CLEAR, T_FLOOR), np.inf)
            hit_c = up & (Ls > room_c + 0.5 * T_FILM); hit_b = up & (Ls > room_b + OVERLAP) & ~hit_c
            yield k, w, Ls, np.where(hit_c, room_c, room_b + OVERLAP - TOLV), hit_c, hit_b

    # a triangle that a cover would press down by more than FINER in its middle is cut in two at its longest side, so
    # that only the part under that spot comes down
    for _ in range(FINER_PASSES if mesh[1] is not None else 0):
        press = np.zeros(len(f))
        for k, w, Ls, room, hit_c, hit_b in too_high(field()['t']):
            np.maximum.at(press, k[hit_c], (Ls - room)[hit_c])
        side = np.stack([np.linalg.norm(p[f[:, i]] - p[f[:, (i + 1) % 3]], axis=1) for i in range(3)], axis=1)
        k = np.where((press > FINER) & (side.max(1) > lmin))[0]
        if not len(k):
            break
        i = side[k].argmax(1); a, b = f[k, i], f[k, (i + 1) % 3]
        cut = np.unique(np.stack([np.minimum(a, b), np.maximum(a, b)], axis=1), axis=0)
        E, f1, f2, cnt = edge_faces(f)
        row = {(int(x), int(y)): j for j, (x, y) in enumerate(E.tolist())}
        j = np.array([row[(int(x), int(y))] for x, y in cut.tolist()])
        cut, j = cut[cnt[j] == 2], j[cnt[j] == 2]          # (a side on the border stays: the neighbour's sheet may share it)
        if not len(cut):
            break
        pts = 0.5 * (p[cut[:, 0]] + p[cut[:, 1]]); par = parent[f1[j]]; Tn = np.minimum(Tf[f1[j]], Tf[f2[j]])
        _, f, (parent, part, Tf) = split_edges(p, f, [parent, part, Tf], cut, pts)
        grow(pts, par, Tn)

    # where the layer still comes through a cover or into the facing layer, or its surface has turned over, the points
    # round that place come down
    fn0 = face_normals(p, f)
    lowered = 0
    for rnd in range(30):
        F = field(); t = F['t']
        worst = np.full(len(p), np.inf); through = into = 0
        for k, w, Ls, room, hit_c, hit_b in too_high(t):
            hit = hit_c | hit_b
            through += int(hit_c.sum()); into += int(hit_b.sum())
            if hit.any():
                # the corners that stand above the room come down, by as much as brings the middle down to it
                rm = room[hit]; fh = f[k[hit]]; th = t[fh]
                high = th > rm[:, None]; ws = np.array(w)[None, :] * high
                drop = (Ls[hit] - rm) / np.maximum(ws.sum(1), 1e-9)
                newt = np.where(high, np.maximum(th - drop[:, None], rm[:, None]), np.inf)
                for i in range(3):
                    np.minimum.at(worst, fh[:, i], newt[:, i])
        bad = np.einsum('ij,ij->i', face_normals(p + n * t[:, None], f), fn0) < 0.3
        if bad.any():
            ix = np.unique(f[bad]); ix = ix[t[ix] > T_FLOOR]
            worst[ix] = np.minimum(worst[ix], 0.7 * t[ix])
        if not np.isfinite(worst).any():
            through = into = 0
            break
        lowered = max(lowered, through + into)
        low = np.isfinite(worst); capx[low] = np.minimum(capx[low], worst[low])
    F = field()
    return {'p': p, 'n': n, 't': F['t'], 'f': f, 'part': part, 'rim': rim, 'hb': hb, 'hc': hc, 'Tv': F['Tv'], 'dist': dist, 'R': F['R'],
            'passes': passes, 'lowered': int(lowered), 'still_through': int(through), 'still_into': int(into)}


def tup(x):
    return tuple(x) if isinstance(x, (list, tuple)) else (x,)


def build_level(D, level, border_of, log, bare=False):
    """All parts at one level: {part id: (points, triangles, shading normals)}, the runs of points per bone, the border
    lines, and numbers for the report."""
    bones = {}
    for pat in D.BONES:
        # (a model of another region may be given as (file, [part ids]): only those parts are taken from it, the
        # manubrium for the arm's sternoclavicular joint)
        pat, only = (pat, None) if isinstance(pat, str) else pat
        for k, m in load_glb(os.path.join(ROOT, pat.format(level=level))).items():
            if only is None or k in only:
                bones.setdefault(k, m)
    soft = {}
    for pat in D.SOFT:
        p = os.path.join(ROOT, pat.format(level=level))
        if os.path.exists(p):
            for k, m in load_glb(p).items():
                soft.setdefault(k, m)
    fitted = getattr(D, 'FITTED', [])
    missing = [c for c in [*D.CONFORM, *fitted] if c not in soft]
    if missing:
        sys.exit(f'{level}: CONFORM or FITTED parts not found: {missing}')
    soft = {k: m for k, m in soft.items() if k not in fitted}
    ids = list(bones)
    # capsules, ligaments, menisci, labrum, discs: what lies over a surface (bare: as if nothing did)
    soft_scene = Scene([] if bare else [(k, *m) for k, m in soft.items()])
    reach = getattr(D, 'REACH', {})
    cut_bones = {sel['bone'] for part in list(D.PARTS) + [{'pieces': ps} for _, ps in D.SKIP] for sel in part['pieces'] if sel['mode'] == 'face'}
    _others = {}

    def others_of(b):
        """Every bone but b (what b's joint surfaces can look at)."""
        if b not in _others:
            _others[b] = Scene([(k, *bones[k]) for k in ids if k != b])
        return _others[b]

    # 1 and 2: the joint surface on each bone, its connected pieces and what each triangle looks at
    S = {}
    for b in ids:
        border = border_of(b)
        if border is None:
            continue
        js = joint_surface(*bones[b], border, MESH[level][0], MESH[level][1])
        if js is None:
            continue
        pv, pf, parent = js
        others = others_of(b); rb = reach.get(b, reach.get('default', 0.025))
        cut = b in cut_bones and level != 'low'
        if cut:
            pv, pf, parent, label = split_by_facing(pv, pf, parent, others, rb)
        if float(np.einsum('ij,ij->i', bones[b][0][bones[b][1][:, 0]], np.cross(bones[b][0][bones[b][1][:, 1]], bones[b][0][bones[b][1][:, 2]])).sum()) < 0:
            sys.exit(f'{b}: the bone faces inward')
        pairs = face_pairs(pf); comp = components(len(pf), pairs)
        area = face_areas(pv, pf)
        # a speck left by the cut (under SPECK) is no joint surface
        keep = (np.bincount(comp, weights=area) >= SPECK)[comp]
        if not keep.all():
            pf, parent = pf[keep], parent[keep]
            if cut:
                label = label[keep]
            pairs = face_pairs(pf); comp = components(len(pf), pairs); area = face_areas(pv, pf)
        fn = face_normals(pv, pf); cen = pv[pf].mean(1)
        if not cut:
            t, prim = others.cast(cen + fn * 1e-5, fn)
            label = np.where(t < rb, others.mesh_of(np.maximum(prim, 0)), -1)
        onames = others.names
        # a triangle that looks at nothing takes what its neighbours look at
        for _ in range(200):
            un = label < 0
            if not un.any() or not len(pairs):
                break
            cand = np.concatenate([pairs, pairs[:, ::-1]]); cand = cand[(label[cand[:, 0]] < 0) & (label[cand[:, 1]] >= 0)]
            if not len(cand):
                break
            label[cand[:, 0]] = label[cand[:, 1]]
        # one triangle alone among neighbours that all look at another bone goes with them
        for _ in range(2):
            nb = [[] for _ in range(len(pf))]
            for i, j in pairs.tolist():
                nb[i].append(j); nb[j].append(i)
            new = label.copy()
            for i, ns in enumerate(nb):
                ls = {label[j] for j in ns}
                if len(ns) >= 2 and len(ls) == 1 and label[i] not in ls:
                    new[i] = ls.pop()
            label = new
        # a patch of a few square millimetres that looks elsewhere than all round it (a corner at the edge of a facet) goes with its largest neighbour
        for _ in range(3):
            same = pairs[label[pairs[:, 0]] == label[pairs[:, 1]]] if len(pairs) else pairs
            isl = components(len(pf), same)
            isl_area = np.bincount(isl, weights=area)
            small = np.where((isl_area < (ISLAND_LOW if level == 'low' else ISLAND)) & (np.bincount(isl) > 0))[0]
            changed = False
            for k in small:
                m = isl == k
                edge = pairs[m[pairs[:, 0]] != m[pairs[:, 1]]] if len(pairs) else pairs
                if not len(edge):
                    continue
                out_face = np.where(m[edge[:, 0]], edge[:, 1], edge[:, 0])
                best = max(set(isl[out_face].tolist()), key=lambda j: isl_area[j])
                label[m] = label[isl == best][0]; changed = True
            if not changed:
                break
        names = np.array([onames[l] if l >= 0 else None for l in label], dtype=object)
        cinfo = []
        for c in np.unique(comp):
            m = comp == c; ar = {}
            for nm, a in zip(names[m], area[m]):
                ar[nm] = ar.get(nm, 0.0) + a
            cinfo.append({'c': int(c), 'area': float(area[m].sum()), 'major': max(ar, key=ar.get), 'share': ar,
                          'x': float((cen[m, 0] * area[m]).sum() / area[m].sum()), 'y': float((cen[m, 1] * area[m]).sum() / area[m].sum())})
        S[b] = {'v': pv, 'f': pf, 'parent': parent, 'comp': comp, 'names': names, 'area': area, 'cinfo': cinfo, 'taken': np.full(len(pf), -1),
                'T': np.zeros(len(pf)), 'border': border}

    # which surfaces make which part
    def lies(sel, c):
        """Does this piece lie as far out from the midline as the rule asks (and, picked as a whole, on its side: the
        right one is below nought)?"""
        lo, hi = sel.get('out') or (0, np.inf)
        return lo <= abs(c['x']) < hi and (sel['mode'] == 'face' or {'r': c['x'] < 0, 'l': c['x'] > 0, None: True}[sel.get('half')])

    def select(sel):
        s = S.get(sel['bone'])
        if s is None:
            return None, np.zeros(0, dtype=int)
        facing = tup(sel['facing'])
        if sel['mode'] == 'comp':
            cs = sorted([c for c in s['cinfo'] if c['major'] in facing and lies(sel, c)], key=lambda c: -c['area'])
            if sel.get('rank') is not None:
                cs = [cs[r] for r in tup(sel['rank']) if r < len(cs)]
            if sel.get('pick') and cs:
                cs = [max(cs, key=lambda c: c['y']) if sel['pick'] == 'highest' else min(cs, key=lambda c: c['y'])]
            return s, np.where(np.isin(s['comp'], [c['c'] for c in cs]))[0]
        m = np.array([nm in facing for nm in s['names']], dtype=bool)
        if sel.get('invert'):
            m = ~m
        m &= np.isin(s['comp'], [c['c'] for c in s['cinfo'] if lies(sel, c)])
        if sel.get('half'):
            m &= (s['v'][s['f']].mean(1)[:, 0] < 0) == (sel['half'] == 'r')
        if sel.get('within') is not None:
            m &= np.isin(s['comp'], [c['c'] for c in s['cinfo'] if c['major'] in tup(sel['within'])])
        return s, np.where(m)[0]

    plan, problems = [], []
    for pi, part in enumerate(list(D.PARTS) + [{'id': '(left out) ' + r, 'pieces': ps, 't': 0} for r, ps in D.SKIP]):
        runs = []
        for sel in part['pieces']:
            s, fi = select(sel)
            if s is None or not len(fi):
                # (a rule by triangle may find nothing on one of the bones it is written for: not every metatarsal has a facet for its neighbour)
                if (sel['mode'] == 'comp' and not (sel['maybe'] is True or level in (sel['maybe'] or ())) or s is None) and not part['id'].startswith('(left out)'):
                    problems.append(f"{part['id']}: nothing on {sel['bone']} for {sel}")
                continue
            twice = s['taken'][fi] >= 0
            if part['id'].startswith('(left out)'):
                fi = fi[~twice]                            # (what is left out is what no part took)
                if not len(fi):
                    continue
            elif twice.any():
                problems.append(f"{part['id']}: {int(twice.sum())} triangles of {sel['bone']} already taken")
            t_mm = sel.get('t', part['t'])
            if isinstance(t_mm, dict):                     # (graded: from one thickness to another along a line)
                a, z = np.asarray(t_mm['a'], dtype=float), np.asarray(t_mm['b'], dtype=float)
                x = np.clip((s['v'][s['f'][fi]].mean(1) - a) @ (z - a) / ((z - a) @ (z - a)), 0, 1)
                t_mm = t_mm['ta'] + (t_mm['tb'] - t_mm['ta']) * x
            s['taken'][fi] = pi; s['T'][fi] = np.asarray(t_mm) * 1e-3
            runs.append((sel['bone'], fi, t_mm))
        plan.append((part, runs))
    for b, s in S.items():
        left = s['taken'] < 0
        if left.any():
            for c in s['cinfo']:
                m = left & (s['comp'] == c['c'])
                if m.any():
                    seen = {}
                    for nm, a in zip(s['names'][m], s['area'][m]):
                        seen[nm] = seen.get(nm, 0.0) + a
                    problems.append(f"{b}: {m.sum()} triangles in no part ({c['area'] * 1e4:.2f} cm2 piece, looking at " + ', '.join(f"{k} {a * 1e4:.2f} cm2" for k, a in seen.items()) + ')')
    LOG = []
    for b, s in S.items():
        LOG.append(f"  {level} {b}: " + '; '.join(f"{c['area'] * 1e4:.1f} cm2 at {c['x'] * 1e3:.0f} -> " + '/'.join(f"{k}:{a * 1e4:.1f}" for k, a in sorted(c['share'].items(), key=lambda x: -x[1])) for c in sorted(s['cinfo'], key=lambda c: -c['area'])))
        log(LOG[-1])
    for part, runs in plan:
        if not runs and not part['id'].startswith('(left out)'):
            problems.append(f"{part['id']}: no surface at all")
    if problems:
        print('\n'.join(l for l in LOG if l.startswith(f'  {level} ')))
        sys.exit(f'{level}: ' + '\n  '.join(problems))

    # the thickness each bone's triangles ask for (for sharing the space between two facing cartilages)
    want = {b: np.zeros(len(bones[b][1])) for b in ids}
    for part, runs in plan:
        if part['id'].startswith('(left out)'):
            continue
        for b, fi, t in runs:
            s = S[b]
            np.maximum.at(want[b], s['parent'][fi], t * 1e-3)
    want_all = np.concatenate([want[b] for b in ids])

    # 3: the layer on each bone (its thickness at every point, on triangles made as fine as that needs)
    n_real = len(D.PARTS)
    layers, bstats = {}, {}
    for b, s in S.items():
        want_o = np.concatenate([want[k] for k in ids if k != b]) if len(ids) > 1 else np.zeros(0)
        Lr = layer_on_bone(bones[b], s, n_real, others_of(b), want_o, soft_scene, MESH[level])
        if Lr is not None:
            layers[b] = Lr
            bstats[b] = {'points': int(len(Lr['p'])), 'triangles': int(len(Lr['f'])), 'passes': Lr['passes'], 'lowered': Lr['lowered'],
                         'still_through': Lr['still_through'], 'still_into': Lr['still_into']}

    # 4: the shells, part by part
    out, pieces, stats, border_lines = {}, {}, {}, {}
    for pi, (part, runs) in enumerate(plan):
        if part['id'].startswith('(left out)'):
            continue
        vs, fs, ns, off, runinfo, st, lines, linecount = [], [], [], 0, [], [], [], []
        for b in dict.fromkeys(r[0] for r in runs):
            Lr = layers.get(b)
            fm = Lr['part'] == pi if Lr is not None else np.zeros(0, dtype=bool)
            if not fm.any():
                continue
            pf = Lr['f'][fm]; used = np.unique(pf); remap = np.full(len(Lr['p']), -1); remap[used] = np.arange(len(used))
            f, src = unpinch(remap[pf], len(used)); ix = used[src]
            p, n, t, rim = Lr['p'][ix], Lr['n'][ix], Lr['t'][ix], Lr['rim'][ix]
            nv = len(p)
            # the outer face; the inner face a little inside the bone; along the border of the joint surface the two
            # meet in one line on the bone's surface (no wall: the layer ends in nothing there). Where the part ends
            # against another part on the same bone, the wall between its two faces
            o = p + n * t[:, None]
            qi = np.where(rim, np.arange(nv), nv + np.cumsum(~rim) - 1)
            v = np.concatenate([o, (p - n * DELTA)[~rim]])
            de = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
            key = np.sort(de, axis=1); _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
            bd = de[cnt[inv.ravel()] == 1]
            a, bb = bd[:, 0], bd[:, 1]
            w1 = np.stack([bb, a, qi[a]], axis=1)[qi[a] != a]
            w2 = np.stack([bb, qi[a], qi[bb]], axis=1)[qi[bb] != bb]
            f2 = np.concatenate([f, qi[f[:, ::-1]], w1, w2])
            # the lines the app is to draw on this run: its border (where the two faces meet, or the top and the foot
            # of a wall), each with the normals of the two faces that meet there (the app draws a line while one of
            # them looks at the camera)
            fid = np.where(cnt[inv.ravel()] == 1)[0] % len(f)
            n_out = face_normals(v, f)[fid]; n_in = -face_normals(v, qi[f])[fid]
            qa, qb = qi[a], qi[bb]
            wn = unit(np.cross(v[a] - v[bb], v[np.where(qa != a, qa, qb)] - v[bb]))
            weld = (qa == a) & (qb == bb)
            run_lines = [np.concatenate([v[a], v[bb], n_out, np.where(weld[:, None], n_in, wn)], axis=1),
                         np.concatenate([v[qa], v[qb], wn, n_in], axis=1)[~weld]]
            lines.append(np.concatenate(run_lines)); linecount.append([b, int(len(lines[-1]))])
            # (the normals the sheet is shaded with: the bone's own, turning evenly under it; tools/cartilage/sheet_shade.py)
            vs.append(v); fs.append(f2 + off); ns.append(np.concatenate([n, -n[~rim]])); off += len(v)
            runinfo.append([b, int(len(v))])
            ar = face_areas(p, f); tf = t[f].mean(1)
            va = np.zeros(nv); np.add.at(va, f.ravel(), np.repeat(ar / 3, 3))      # the area that goes with each point
            share = lambda m: round(float(va[m].sum() / va.sum()), 3)               # noqa: E731
            order = np.argsort(t); cum = np.cumsum(va[order]) / va.sum()
            q = lambda x: round(float(t[order][min(np.searchsorted(cum, x), nv - 1)]) * 1e3, 2)   # noqa: E731
            T, hb, hc = Lr['Tv'][ix], Lr['hb'][ix], Lr['hc'][ix]
            st.append({'bone': b, 'cm2': round(float(ar.sum()) * 1e4, 2), 'triangles': int(len(f2)), 'faces': int(len(f)), 'border_edges': int(len(bd)),
                       'asked_mm': round(float(T.max()) * 1e3, 2), 'mean_mm': round(float((tf * ar).sum() / ar.sum()) * 1e3, 2),
                       'p10_mm': q(0.1), 'median_mm': q(0.5), 'p90_mm': q(0.9), 'max_mm': round(float(t.max()) * 1e3, 2),
                       'held_by_bone': share(hb < T), 'held_by_cover': share(cover_room(hc) < np.minimum(np.maximum(hb, T_FLOOR), T)),
                       'cover_on_bone': share(hc < 2 * CLEAR_SOFT), 'shows_through_cover': share(hc < T_FLOOR),
                       'folds_mm': round(ink_lines(o, f, INK[level][0] - 1, INK[level][1] - 1, INK[level][2]) * 1e3, 1)})
        V = np.concatenate(vs); F = np.concatenate(fs)
        # checks: closed, outward
        ue, cnt = np.unique(edges_of(F), axis=0, return_counts=True)
        vol = float(np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6)
        if (cnt != 2).any() or vol <= 0:
            sys.exit(f"{level} {part['id']}: not a closed outward shell (edges not shared by two: {(cnt != 2).sum()}, volume {vol:.3e})")
        out[part['id']] = (V, F, np.concatenate(ns)); pieces[part['id']] = runinfo; stats[part['id']] = st
        border_lines[part['id']] = (np.concatenate(lines), linecount)
    return out, pieces, stats, bstats, border_lines


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if not args:
        sys.exit('usage: articular.py <name> [SURFACES.npz] [WORKDIR] [--levels=full,medium] [--bare]')
    spec = importlib.util.spec_from_file_location('joints_' + args[0], os.path.join(HERE, f'joints_{args[0]}.py'))
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    surf = np.load(args[1] if len(args) > 1 else '/tmp/cartilage_build/surfaces.npz')
    work = args[2] if len(args) > 2 else f'/tmp/{D.MEMBER}_build'
    os.makedirs(work, exist_ok=True)
    J = JointBorders(D, surf); borders, border_of = J.borders, J.of

    only = [a.split('=')[1].split(',') for a in sys.argv[1:] if a.startswith('--levels=')]
    levels = only[0] if only else LEVELS                  # (--levels=full: a trial of one level, nothing kept in the repo)
    # --bare: the sheets as thick as the bones alone allow, as if no capsule, meniscus or labrum lay over them: the room
    # those parts should leave (for whoever shapes them; nothing kept in the repo either)
    bare = '--bare' in sys.argv
    lines = []
    report = {'member': D.MEMBER, 'levels': {}}
    for level in levels:
        out, pieces, stats, bstats, border_lines = build_level(D, level, border_of, lines.append, bare)
        if level == 'full':
            ink = border_lines
        np.savez_compressed(os.path.join(work, f'geom_{level}.npz'), **{k + '__v': v.astype(np.float32) for k, (v, f, n) in out.items()},
                            **{k + '__f': f.astype(np.int32) for k, (v, f, n) in out.items()},
                            **{k + '__n': n.astype(np.float32) for k, (v, f, n) in out.items()})
        report['levels'][level] = {'pieces': pieces, 'stats': stats, 'bones': bstats, 'triangles': int(sum(len(f) for v, f, n in out.values()))}
        print(level, 'parts', len(out), 'triangles', report['levels'][level]['triangles'])
    # the border of each bone's joint surfaces: the area the source marks and the area inside the smooth line
    report['borders'] = {b: {'pieces': len(x.levels), 'marked_cm2': round(sum(x.marked) * 1e4, 3), 'inside_cm2': round(x.area * 1e4, 3),
                             'border_mm': round(x.length * 1e3, 1), 'levels': [round(c, 3) for c in x.levels]} for b, x in borders.items() if x is not None}
    json.dump(report, open(os.path.join(work, 'pieces.json'), 'w'), indent=1)
    open(os.path.join(work, 'surfaces.txt'), 'w').write('\n'.join(lines) + '\n')
    for pid, st in report['levels'][levels[0]]['stats'].items():
        print(pid, '|', '; '.join(f"{s['bone']} {s['cm2']} cm2, {s['p10_mm']}/{s['median_mm']}/{s['p90_mm']} mm of {s['asked_mm']} (bone {s['held_by_bone']}, cover {s['held_by_cover']}, cover on the bone {s['cover_on_bone']}, folds {s['folds_mm']} mm)" for s in st))
    bad = 0
    for level in levels:
        st = [s for x in report['levels'][level]['stats'].values() for s in x]; bs = report['levels'][level]['bones'].values()
        bad += sum(x['still_through'] for x in bs)
        print(level, 'surface triangles', sum(s['faces'] for s in st), 'border edges', sum(s['border_edges'] for s in st),
              '| folds the app would ink', round(sum(s['folds_mm'] for s in st), 1), 'mm',
              '| brought down between the points', sum(x['lowered'] for x in bs), '| still through a cover', sum(x['still_through'] for x in bs),
              '| still into the facing layer', sum(x['still_into'] for x in bs))
    if bad:
        sys.exit('a sheet still comes through what lies over it')
    if levels == LEVELS and not bare:
        # (the same, kept beside the model: tools/cartilage/build_content.py writes each part's runs into the model list)
        os.makedirs(os.path.join(ROOT, 'models', D.MEMBER), exist_ok=True)
        # (and which bone each of a part's border lines lies on, in the order they are listed below: the app moves
        # each line with that bone, js/muscle_motion.js)
        report['lines'] = {k: n for k, (e, n) in ink.items()}
        json.dump(report, open(os.path.join(ROOT, 'models', D.MEMBER, 'shells.json'), 'w'), indent=1)
        # the lines the app inks on these parts: the border of each sheet, from the full level, and none inside it.
        # tools/baked_lines/bake.py copies them into models/<member>/baked_lines.json ("only_listed": no part of
        # this member finds lines of its own), which the app then lays onto every level's model
        json.dump({'only_listed': True,
                   'about': 'the border of each sheet of joint cartilage (tools/cartilage/articular.py); each edge: a xyz, b xyz, face normal 1, face normal 2',
                   'parts': [{'id': k, 'edges': [[round(float(x), 5) for x in e[:6]] + [round(float(x), 2) for x in e[6:]] for e in ink[k][0]]} for k in ink]},
                  open(os.path.join(ROOT, 'models', D.MEMBER, 'extra_lines.json'), 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main()
