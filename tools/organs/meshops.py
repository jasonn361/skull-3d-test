"""Mesh steps done with Blender (tools/organs): a plane cut with the cut closed, and bringing a piece down to a
triangle count (collapse decimate)."""
import numpy as np
import bpy, bmesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def to_bm(v, f):
    me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm


def from_bm(bm):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    v = np.array([x.co[:] for x in bm.verts], dtype=np.float64).reshape(-1, 3)
    f = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int64).reshape(-1, 3)
    bm.free()
    return v, f


def outward(v, f):
    return f[:, ::-1] if np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0 else f


def cut(v, f, point, normal):
    """the piece on the side the normal points away from, with the cut closed"""
    bm = to_bm(v, f)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=tuple(point), plane_no=tuple(normal), clear_outer=True)
    rim = [e for e in bm.edges if e.is_boundary]
    if rim:
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=rim)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    loose = [x for x in bm.verts if not x.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    v, f = from_bm(bm)
    return v, outward(v, f)


def capped(v, f):
    """the mesh with its open rims closed, each one on its own by a fan of triangles round the rim's middle (flat
    for a flat rim such as the cut end of a tube)"""
    v = np.asarray(v, dtype=np.float64); f = np.asarray(f, dtype=np.int64)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key = np.sort(e, axis=1)
    _, inv, count = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    nxt = {int(a): int(b) for a, b in e[count[inv.ravel()] == 1]}          # rim edges, in their triangle's direction
    extra_v, extra_f = [], []
    while nxt:
        a, b = nxt.popitem(); loop = [a]
        while b != a and b in nxt:
            loop.append(b); b = nxt.pop(b)
        if b != a or len(loop) < 3:
            continue
        mid = len(v) + len(extra_v); extra_v.append(v[loop].mean(0))
        extra_f += [(loop[(i + 1) % len(loop)], loop[i], mid) for i in range(len(loop))]     # (against the rim's direction)
    if extra_f:
        v = np.vstack([v, np.asarray(extra_v)]); f = np.vstack([f, np.asarray(extra_f, dtype=np.int64)])
    return v, outward(v, f)


def tube_mesh(line, sides=20):
    """a closed tube round a line [[x, y, z, width], ...]: (vertices, faces pointing out). Its flat sides lie on
    or outside the round tube (never inside it), so nothing kept clear of the mesh touches the tube."""
    a = np.asarray(line, dtype=np.float64)
    keep = np.r_[True, np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1) > 1e-7]
    p, r = a[keep, :3], a[keep, 3] / 2 / np.cos(np.pi / sides)
    n = len(p)
    if n < 2:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    t = np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    u = np.cross(t[0], [1.0, 0, 0]) if abs(t[0][0]) < 0.9 else np.cross(t[0], [0, 1.0, 0])
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rings = []
    for i in range(n):
        if i:                                                # (the ring's frame is carried along the line without twist)
            ax = np.cross(t[i - 1], t[i]); sn = np.linalg.norm(ax); cs = float(t[i - 1] @ t[i])
            if sn > 1e-9:
                ax /= sn
                u = u * cs + np.cross(ax, u) * sn + ax * float(ax @ u) * (1 - cs)
        u = u - t[i] * float(u @ t[i]); u /= max(np.linalg.norm(u), 1e-12)
        w = np.cross(t[i], u)
        rings.append(p[i] + r[i] * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w))
    v = np.vstack(rings + [p[:1], p[-1:]])
    j = np.arange(sides); j1 = (j + 1) % sides
    f = []
    for i in range(n - 1):
        a0, b0 = i * sides, (i + 1) * sides
        f.append(np.stack([a0 + j, a0 + j1, b0 + j1], 1)); f.append(np.stack([a0 + j, b0 + j1, b0 + j], 1))
    f.append(np.stack([np.full(sides, n * sides), j1, j], 1))                                   # the two ends, closed flat
    f.append(np.stack([np.full(sides, n * sides + 1), (n - 1) * sides + j, (n - 1) * sides + j1], 1))
    f = np.vstack(f).astype(np.int64)
    return v, outward(v, f)


def halve(v, f, wanted):
    """edges halved for as long as wanted(points, edges, lengths) picks any, the longest edge of a triangle always first: (points,
    triangles, the two ends of every new point, one array per round). The shape stays exactly as it is. v may hold more than the
    place in its first three columns (light, shade): a new point gets the mean of its two ends in all of them"""
    v, f, ends = np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64), []
    while True:
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
        key, of = np.unique(e[:, 0] * len(v) + e[:, 1], return_inverse=True); of = of.reshape(3, -1)      # (the edge at each side of each triangle)
        edge = np.stack([key // len(v), key % len(v)], 1)
        d = np.linalg.norm(v[edge[:, 0], :3] - v[edge[:, 1], :3], axis=1)
        side = d[of].argmax(0); mine = of[side, np.arange(len(f))]                             # (each triangle's longest edge)
        split = np.zeros(len(edge), bool); mark = wanted(v, edge, d)[of].any(0); was = -1
        while mark.sum() != was:                                                               # (a triangle beside one that is halved at an
            was = mark.sum(); split[mine[mark]] = True; mark |= split[of].any(0)               # edge which is not its own longest is halved first)
        # an edge is halved in this round only where it is the longest one of every triangle it belongs to
        other = np.zeros(len(edge), bool)
        for k in range(3):
            other[of[k][of[k] != mine]] = True
        now = split & ~other
        if not split.any():
            return v, f, ends
        if not now.any():
            now[np.flatnonzero(split)[d[split].argmax()]] = True
        new = np.full(len(edge), -1); new[now] = len(v) + np.arange(int(now.sum()))
        ends.append(edge[now])
        v = np.concatenate([v, v[edge[now]].mean(1)])
        out = []
        cut_ = new[of] >= 0; k = np.where(cut_.any(0), cut_.argmax(0), -1)
        out.append(f[k < 0])
        for s_ in range(3):
            t = f[k == s_]; m = new[of[s_][k == s_]]
            a, b, c = t[:, s_], t[:, (s_ + 1) % 3], t[:, (s_ + 2) % 3]
            out += [np.stack([a, m, c], 1), np.stack([m, b, c], 1)]
        f = np.concatenate(out)


def split_long(v, f, longest):
    """the triangles with no edge longer than `longest` (a painted mark needs points on both sides of its border)"""
    return halve(v, f, lambda v, edge, d: d > longest)[:2]


def decimate(v, f, target):
    """collapse decimate to about `target` triangles (never adds any)"""
    if target >= len(f):
        return v, f
    me = bpy.data.meshes.new('d'); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('dec', 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.use_collapse_triangulate = True
    ratio = target / len(f); best = None
    for _ in range(6):
        mod.ratio = max(min(ratio, 1.0), 0.0005)
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        bm = bmesh.new(); bm.from_mesh(ob.evaluated_get(dg).to_mesh())
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
        loose = [x for x in bm.verts if not x.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        vv, ff = from_bm(bm)
        ob.evaluated_get(dg).to_mesh_clear()
        n = len(ff)
        if best is None or abs(n - target) < abs(len(best[1]) - target):
            best = (vv, ff)
        if abs(n - target) <= max(4, 0.01 * target):
            break
        ratio *= target / max(n, 1)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return best


def crest_points(v, f, a, way, reach, depth):
    """The points where a tube-like stub's wall (or a chamber's, round its mouth) turns from its outer to its inner face, near
    the point a on its axis, which points along `way`: the crest of the ring it ends in, and whatever else turns there."""
    v = np.asarray(v, dtype=np.float64); f = np.asarray(f)
    s = (v - a) @ way; r = v - a - s[:, None] * way
    near = (np.linalg.norm(r, axis=1) < reach) & (np.abs(s) < depth)
    g = f[near[f].all(1)]
    fn = np.cross(v[g[:, 1]] - v[g[:, 0]], v[g[:, 2]] - v[g[:, 0]]); n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, g[:, k], fn)
    outer = (n * r).sum(1) > 0
    e = np.unique(np.sort(np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), 1), axis=0)
    return v[e[outer[e[:, 0]] != outer[e[:, 1]]]].mean(1)


def crest(v, f, a, way, reach, depth, bins=24, spread=0.008):
    """The crest of such a ring as one line round the axis: in each of `bins` directions the point furthest along the axis;
    points further than `spread` along it from the ring's middle height are dropped."""
    p = crest_points(v, f, a, way, reach, depth)
    h = (p - a) @ way; q = p - a - h[:, None] * way
    u = np.cross(way, [0.0, 0.0, 1.0] if abs(way[2]) < 0.9 else [1.0, 0.0, 0.0]); u /= np.linalg.norm(u); w = np.cross(way, u)
    turn = np.floor((np.arctan2(q @ w, q @ u) + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    ring = np.array([p[i[h[i].argmax()]] for i in (np.flatnonzero(turn == t) for t in range(bins)) if len(i)])
    k = (ring - a) @ way
    return ring[np.abs(k - np.median(k)) < spread]


def no_specks(v, f, across=0.0008):
    """without the loose specks that thinning a mesh can leave: bodies less than `across` wide"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), directed=False)[1]
    lo, hi = np.full((lab.max() + 1, 3), np.inf), np.full((lab.max() + 1, 3), -np.inf)
    np.minimum.at(lo, lab, v); np.maximum.at(hi, lab, v)
    keep = np.linalg.norm(hi - lo, axis=1)[lab] >= across
    if keep.all():
        return v, f
    return v[keep], (np.cumsum(keep) - 1)[f[keep[f[:, 0]]]]


def no_needles(v, f, thin=0.00008, rounds=12):
    """the triangles lower than `thin` turned over the longest of their sides, or drawn together where two of their points all but touch: the
    page draws a dark line along a needle that lies in a painted place, although no border runs there (its colour value changes too fast
    across it). The surface moves by less than `thin`; the points of an open rim stay. v may hold more than the place (halve): columns 3
    to 5 are taken for the points' directions when they are there"""
    v, f = np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64).copy(); P, N = v[:, :3], v[:, 3:6] if v.shape[1] >= 6 else None

    def low(t):
        a, b, c = P[t[..., 0]], P[t[..., 1]], P[t[..., 2]]; n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=-1)
        side = np.stack([np.linalg.norm(b - a, axis=-1), np.linalg.norm(c - b, axis=-1), np.linalg.norm(a - c, axis=-1)], -1); return area / np.maximum(side.max(-1), 1e-15), side, n / np.maximum(area, 1e-20)[..., None]
    for _ in range(rounds):
        h, side, n = low(f); bad = np.flatnonzero(h < thin); bad = bad[np.argsort(h[bad])]
        if not len(bad):
            break
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = e[:, 0] * len(v) + e[:, 1]; o = np.argsort(key, kind='stable'); ks = key[o]
        def find(a, b):                                                          # the triangle with the side a -> b
            i = np.searchsorted(ks, a * len(v) + b); return int(o[i] % len(f)) if i < len(ks) and ks[i] == a * len(v) + b else -1
        rim = np.zeros(len(v), bool); back = e[:, 1] * len(v) + e[:, 0]; alone = ks[np.minimum(np.searchsorted(ks, back), len(ks) - 1)] != back; rim[e[alone].ravel()] = True
        done = np.zeros(len(f), bool); same = np.arange(len(v)); touched = np.zeros(len(v), bool); turned = 0
        for i in bad.tolist():
            if done[i]:
                continue
            k = int(side[i].argmin()); a, b = int(f[i, k]), int(f[i, (k + 1) % 3])
            if side[i, k] < thin and not (rim[a] and rim[b]) and not touched[a] and not touched[b] and (N is None or N[a] @ N[b] > 0.3):      # (two points as good as one)
                a, b = (b, a) if rim[a] else (a, b); near = np.flatnonzero((f == a).any(1)); t = np.where(f[near] == a, b, f[near]); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]; was = near[~(f[near] == b).any(1)]
                if len(t) == len(was) and len(t) and (np.einsum('ij,ij->i', low(t)[2], n[was]) > 0.2)[low(t)[0] > thin / 4].all():
                    same[a] = b; touched[[a, b]] = True; touched[f[near].ravel()] = True; done[near] = True; turned += 1; continue
            k = int(side[i].argmax()); a, b, c = (int(f[i, (k + q) % 3]) for q in range(3)); j = find(b, a)
            if j < 0 or done[j] or touched[[a, b, c]].any():
                continue
            d = int(f[j].sum() - a - b)
            if d == c or touched[d] or find(c, d) >= 0 or find(d, c) >= 0:
                continue
            t = np.array([[a, d, c], [d, b, c]]); g, _, m = low(t); way = n[j] if h[j] > h[i] else m.sum(0)
            if g.min() > 1.3 * h[i] and (m @ way > 0.3).all():
                f[i], f[j] = t; done[[i, j]] = True; turned += 1
        if not turned:
            break
        f = same[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    used = np.unique(f); new = np.full(len(v), -1); new[used] = np.arange(len(used)); return v[used], new[f]
