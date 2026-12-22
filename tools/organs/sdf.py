"""Distance fields on a regular grid (tools/organs): the way open, overlapping or separate source surfaces are
turned into closed solid pieces.

A piece's inside is read with the generalized winding number (libigl's fast winding number: about 1 inside, 0
outside, and it stays well defined where source patches leave small gaps or overlap), its surface with the exact
distance to the source triangles. field = -distance inside, +distance outside; its zero surface is meshed with
marching cubes. Unions are the minimum of fields, cuts the maximum."""
import numpy as np
import igl
from scipy import ndimage
from skimage import measure

CHUNK = 2_000_000


class Grid:
    def __init__(self, lo, hi, h, pad=0.0):
        self.h = float(h)
        self.lo = np.asarray(lo, dtype=np.float64) - pad
        self.n = np.ceil((np.asarray(hi, dtype=np.float64) + pad - self.lo) / self.h).astype(int) + 1
        self.size = int(np.prod(self.n))

    def points(self, flat):
        i, j, k = np.unravel_index(flat, self.n)
        return self.lo + np.stack([i, j, k], 1) * self.h

    def index_of(self, p):
        return np.clip(np.round((np.asarray(p) - self.lo) / self.h).astype(int), 0, self.n - 1)

    def box(self, lo, hi, pad=0.0):
        """mask of the grid points inside a box"""
        a = self.index_of(np.asarray(lo) - pad); b = self.index_of(np.asarray(hi) + pad) + 1
        m = np.zeros(self.n, dtype=bool)
        m[a[0]:b[0], a[1]:b[1], a[2]:b[2]] = True
        return m

    def full(self, value, dtype=np.float32):
        return np.full(self.n, value, dtype=dtype)

    def eval(self, fn, where=None, out=None, fill=0.0, dtype=np.float32):
        """fn(points (m,3)) -> (m,) evaluated on the grid points flagged in `where` (all when None), in chunks."""
        out = self.full(fill, dtype) if out is None else out
        flat = np.arange(self.size) if where is None else np.flatnonzero(where.ravel())
        o = out.reshape(-1)
        for a in range(0, len(flat), CHUNK):
            sl = flat[a:a + CHUNK]
            o[sl] = fn(self.points(sl))
        return out


def winding(V, F):
    V = np.ascontiguousarray(V, dtype=np.float64); F = np.ascontiguousarray(F, dtype=np.int64)
    return lambda P: igl.fast_winding_number(V, F, np.ascontiguousarray(P))


def distance(V, F):
    V = np.ascontiguousarray(V, dtype=np.float64); F = np.ascontiguousarray(F, dtype=np.int64)
    return lambda P: np.sqrt(np.maximum(igl.point_mesh_squared_distance(np.ascontiguousarray(P), V, F)[0], 0))


def near_mask(grid, V, reach, coarse=8):
    """the grid points within about `reach` of the points V (found on a grid `coarse` times wider, so it is cheap)"""
    from scipy.spatial import cKDTree
    nc = -(-grid.n // coarse)
    ii = np.stack(np.meshgrid(*[np.arange(k) for k in nc], indexing='ij'), -1).reshape(-1, 3)
    c = grid.lo + (ii * coarse + (coarse - 1) / 2) * grid.h
    d, _ = cKDTree(V).query(c, distance_upper_bound=reach + coarse * grid.h)
    m = np.isfinite(d).reshape(nc)
    for ax in range(3):
        m = np.repeat(m, coarse, axis=ax)
    return m[:grid.n[0], :grid.n[1], :grid.n[2]]


def inside_of(grid, solids, V_all, reach):
    """Inside mask of the union of closed solids [(V, F), ...]: exact within `reach` of the surface, from a 4x
    wider grid elsewhere (deep inside or far outside, where only the side matters)."""
    c = 4
    coarse = Grid(grid.lo, grid.lo + (grid.n - 1) * grid.h, grid.h * c)
    far = np.zeros(coarse.n, dtype=bool)
    for V, F in solids:
        far |= coarse.eval(winding(V, F), where=coarse.box(V.min(0), V.max(0), pad=2 * coarse.h)) > 0.5
    # (each coarse point stands for the fine points around it)
    idx = [np.minimum((np.arange(grid.n[a]) + c // 2) // c, coarse.n[a] - 1) for a in range(3)]
    inside = far[np.ix_(*idx)]
    near = near_mask(grid, V_all, reach)
    fine = np.zeros(grid.n, dtype=bool)
    for V, F in solids:
        fine |= grid.eval(winding(V, F), where=near & grid.box(V.min(0), V.max(0), pad=2 * grid.h)) > 0.5
    inside[near] = fine[near]
    return inside


def band(inside, r=2):
    """the grid points within r steps of the surface of a mask"""
    st = ndimage.generate_binary_structure(3, 1)
    return ndimage.binary_dilation(inside, st, iterations=r) & ~ndimage.binary_erosion(inside, st, iterations=r)


def solid_field(grid, V, F, far=None, r=3, inside=None, local=False):
    """Signed distance of the solid a (possibly gappy) oriented surface bounds: exact near the surface (within r
    steps), +-far elsewhere. local: only look inside the surface's own bounding box (a small piece on a big
    grid). Returns (field, inside mask)."""
    far = far if far is not None else (r + 1) * grid.h
    if inside is None:
        where = grid.box(V.min(0), V.max(0), pad=2 * grid.h) if local else None
        inside = grid.eval(winding(V, F), where=where) > 0.5
    d = grid.eval(distance(V, F), where=band(inside, r), fill=far)
    return np.where(inside, -d, d).astype(np.float32), inside


def nearest_face(V, F):
    V = np.ascontiguousarray(V, dtype=np.float64); F = np.ascontiguousarray(F, dtype=np.int64)
    return lambda P: igl.point_mesh_squared_distance(np.ascontiguousarray(P), V, F)[1]


def spread_shares(lab, wall, labels, h, smooth):
    """Share of each label through the wall mask after spreading it about `smooth` metres (repeated 3x3x3
    averaging over wall points only, so a share never crosses a gap). Returns {label: float32 grid}."""
    M = wall.astype(np.float32)
    norm = np.maximum(ndimage.uniform_filter(M, 3, mode='constant'), 1e-6)
    passes = int(round(1.5 * (smooth / h) ** 2))
    out = {}
    for c in labels:
        x = ((lab == c) & wall).astype(np.float32)
        for _ in range(passes):
            x = ndimage.uniform_filter(x, 3, mode='constant') / norm * M
        out[c] = np.where(wall, x, (lab == c).astype(np.float32))
    return out


def mesh(field, grid, level=0.0):
    """marching cubes of field < level, as (vertices in app coordinates, faces pointing out)"""
    if not ((field < level).any() and (field > level).any()):
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    idx = np.argwhere(field < level)
    a = np.maximum(idx.min(0) - 2, 0); b = np.minimum(idx.max(0) + 3, grid.n)
    sub = field[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
    v, f, _, _ = measure.marching_cubes(sub, level=level, spacing=(grid.h,) * 3, allow_degenerate=False)
    v = v + grid.lo + a * grid.h
    f = f.astype(np.int64)
    if signed_volume(v, f) < 0:
        f = f[:, ::-1]
    return v, f


def signed_volume(v, f):
    return float(np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6.0)


def face_components(f, nv):
    """connected pieces of a triangle soup: a label per face"""
    parent = np.arange(nv)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, c in f:
        ra, rb, rc = find(a), find(b), find(c)
        if ra != rb:
            parent[rb] = ra
        if ra != rc:
            parent[find(rc)] = ra
    roots = np.array([find(x) for x in range(nv)])
    _, lab = np.unique(roots[f[:, 0]], return_inverse=True)
    return lab


def keep_big(v, f, min_volume=0.0, min_share=0.0):
    """drop the small separate pieces of a mesh (volume below min_volume or below min_share of the biggest)"""
    lab = face_components(f, len(v))
    vols = np.array([abs(signed_volume(v, f[lab == k])) for k in range(lab.max() + 1)])
    ok = np.flatnonzero((vols >= min_volume) & (vols >= min_share * vols.max()))
    f = f[np.isin(lab, ok)]
    used = np.unique(f)
    re = -np.ones(len(v), dtype=np.int64); re[used] = np.arange(len(used))
    return v[used], re[f], vols


def bodies(v, f, min_tris=100):
    """the separate closed bodies of a mesh, as [(vertices, faces), ...] (scraps under min_tris triangles dropped)"""
    lab = face_components(f, len(v))
    out = []
    for k in np.flatnonzero(np.bincount(lab) >= min_tris):
        ff = f[lab == k]; used = np.unique(ff)
        re = -np.ones(len(v), dtype=np.int64); re[used] = np.arange(len(used))
        out.append((v[used], re[ff]))
    return out


def join(a, b, k, sign):
    """The smaller (sign -1: a union) or the larger (sign +1: a cut) of two fields, with the edge where they meet
    rounded over k. Further than k apart the result is exactly the smaller (larger) one, so a field leaves no
    mark on the other from a distance; at the edge the cut takes k / 4 more, the union adds k / 4."""
    h = np.clip(0.5 + 0.5 * sign * (a - b) / k, 0, 1)
    return (b + (a - b) * h + sign * k * h * (1 - h)).astype(np.float32)


def signed_closest(V, F):
    """P -> (signed distance to the closed surface, below 0 inside; the unit direction pointing away from it at
    the nearest surface point)"""
    V = np.ascontiguousarray(V, dtype=np.float64); F = np.ascontiguousarray(F, dtype=np.int64)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]

    def at(P):
        P = np.ascontiguousarray(P, dtype=np.float64)
        d2, face, C = igl.point_mesh_squared_distance(P, V, F)
        d = np.sqrt(np.maximum(d2, 0))
        inside = igl.fast_winding_number(V, F, P) > 0.5
        n = (P - C) / np.maximum(d, 1e-12)[:, None]
        n[inside] *= -1
        flat = d < 1e-7
        n[flat] = fn[face[flat]]
        return np.where(inside, -d, d), n
    return at


def tube(P, line, flat_start=False, flat_end=False):
    """signed distance (about) to a tube round a polyline [[x, y, z, diameter], ...]"""
    a = np.asarray(line, dtype=np.float64); p0, p1 = a[:-1, :3], a[1:, :3]; r0, r1 = a[:-1, 3] / 2, a[1:, 3] / 2
    d = p1 - p0; L2 = np.maximum((d * d).sum(1), 1e-18)
    out = np.full(len(P), np.inf)
    for i in range(len(d)):
        t = np.clip(((P - p0[i]) @ d[i]) / L2[i], 0, 1)
        out = np.minimum(out, np.linalg.norm(P - (p0[i] + t[:, None] * d[i]), axis=1) - (r0[i] + t * (r1[i] - r0[i])))
    if flat_start:
        n = -d[0] / np.sqrt(L2[0]); out = np.maximum(out, (P - p0[0]) @ n)
    if flat_end:
        n = d[-1] / np.sqrt(L2[-1]); out = np.maximum(out, (P - p1[-1]) @ n)
    return out
