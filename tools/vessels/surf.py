"""The model's own surfaces (bones, muscles, ligaments) and small tools for centre lines, shared by clear.py (no
vessel is left inside a bone) and built.py (the vessels Z-Anatomy lacks).
Axes (app): x to the body's left (the right leg's medial side is +x), y up, z forward; metres."""
import os
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

# region -> its full-detail models
FILES = {
    'lower_limb': {'bones': ['models/lower_limb/lower_limb_full.glb'],
                   'soft': ['models/lower_limb_muscles/muscles_full.glb', 'models/lower_limb_ligaments/ligaments_full.glb'],
                   'nerves': ['models/lower_limb_nerves/nerves_full.glb'],
                   # what the leg's vessels and nerves pass on their way in the neighbouring regions
                   'near_bones': [('models/vertebral_column/vertebral_column_full.glb', 'vertebra_l', 'sacrum', 'coccyx')],
                   'near_muscles': ['models/thorax_muscles/muscles_full.glb', 'models/pelvic_muscles/muscles_full.glb'],
                   # (the nerves and vessels leave the pelvis over the upper border of the sacrospinous ligament)
                   'near_ligaments': ['models/pelvis_ligaments/ligaments_full.glb'],
                   'landmarks': 'models/lower_limb/landmarks.json'},
    'upper_limb': {'bones': ['models/upper_limb/upper_limb_full.glb'],
                   'soft': ['models/upper_limb_muscles/muscles_full.glb', 'models/upper_limb_ligaments/ligaments_full.glb'],
                   'nerves': ['models/upper_limb_nerves/nerves_full.glb'],
                   # the plexus and the axillary vessels begin beside the neck and run over the chest wall
                   'near_bones': [('models/thorax/thorax_full.glb', *[f'rib_{n}_r' for n in range(1, 13)]),
                                  ('models/vertebral_column/vertebral_column_full.glb', 'vertebra_c', 'vertebra_t1', 'vertebra_t2')],
                   'near_muscles': ['models/back_muscles/muscles_full.glb', 'models/neck_muscles/muscles_full.glb', 'models/thorax_muscles/muscles_full.glb'],
                   'landmarks': 'models/upper_limb/landmarks.json'},
    # (the wall of the chest and of the belly; its muscles' own ends at the spine, the shoulder and the pelvis lie over it)
    'thorax': {'bones': ['models/thorax/thorax_full.glb'],
               'soft': ['models/thorax_muscles/muscles_full.glb', 'models/thorax_ligaments/ligaments_full.glb'],
               'nerves': ['models/thorax_nerves/nerves_full.glb'],
               'near_bones': [('models/vertebral_column/vertebral_column_full.glb', 'vertebra_'), ('models/pelvis/pelvis_full.glb', 'hip_bone')],
               'near_muscles': ['models/upper_limb_muscles/muscles_full.glb', 'models/back_muscles/muscles_full.glb',
                                ('models/lower_limb_muscles/muscles_full.glb', 'muscle.psoas', 'muscle.iliacus')],
               'landmarks': 'models/thorax/landmarks.json'},
}


# ------------------------------------------------------------------ the model's surfaces
class Surf:
    """A mesh's surface for distance questions: the exact closest point (triangles cut to 4 mm first), and inside or
    outside by the winding number, so it also answers for a muscle whose mesh is not closed."""

    def __init__(self, mesh):
        v, f = np.asarray(mesh.vertices, float), np.asarray(mesh.faces)
        self.mesh, self.tri0 = mesh, v[f]
        v2, f2 = trimesh.remesh.subdivide_to_size(v, f, 0.004, max_iter=12)
        self.tri = v2[f2]
        self.tree = cKDTree(self.tri.mean(axis=1))

    def closest(self, pts, k=20):
        pts = np.atleast_2d(np.asarray(pts, float))
        _, idx = self.tree.query(pts, k=min(k, len(self.tri)))
        n, k = idx.shape
        q = closest_on_triangles(np.repeat(pts, k, axis=0), self.tri[idx.ravel()]).reshape(n, k, 3)
        d = np.linalg.norm(q - pts[:, None], axis=2)
        r, j = np.arange(n), d.argmin(axis=1)
        return q[r, j], d[r, j]

    def inside(self, pts):
        pts = np.atleast_2d(np.asarray(pts, float))
        out = np.zeros(len(pts))
        for i0 in range(0, len(pts), 64):       # (solid angles, Van Oosterom and Strackee)
            p = pts[i0:i0 + 64]
            a, b, c = (self.tri0[None, :, j, :] - p[:, None, :] for j in range(3))
            la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
            num = np.einsum('pfi,pfi->pf', a, np.cross(b, c))
            den = la * lb * lc + np.einsum('pfi,pfi->pf', a, b) * lc + np.einsum('pfi,pfi->pf', b, c) * la + np.einsum('pfi,pfi->pf', c, a) * lb
            out[i0:i0 + 64] = (2 * np.arctan2(num, den)).sum(axis=1) / (4 * np.pi)
        return out > 0.5

    def sdist(self, pts):
        """Signed distance in metres, positive outside."""
        _, d = self.closest(pts)
        return np.where(self.inside(pts), -d, d)

    def section(self, y):
        s = self.mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        return None if s is None else np.asarray(s.vertices)


def closest_on_triangles(p, t):
    """The closest point on triangle t[i] to p[i] (Ericson, Real-Time Collision Detection, 5.1.5)."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = np.einsum('ij,ij->i', ab, ap), np.einsum('ij,ij->i', ac, ap)
    bp = p - b
    d3, d4 = np.einsum('ij,ij->i', ab, bp), np.einsum('ij,ij->i', ac, bp)
    cp = p - c
    d5, d6 = np.einsum('ij,ij->i', ab, cp), np.einsum('ij,ij->i', ac, cp)
    vc, vb, va = d1 * d4 - d3 * d2, d5 * d2 - d1 * d6, d3 * d6 - d5 * d4
    out, done = np.empty_like(p), np.zeros(len(p), bool)

    def put(mask, val):
        m = mask & ~done
        out[m] = val[m]
        done[m] = True
    with np.errstate(divide='ignore', invalid='ignore'):
        put((d1 <= 0) & (d2 <= 0), a)
        put((d3 >= 0) & (d4 <= d3), b)
        put((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + (d1 / (d1 - d3))[:, None] * ab)
        put((d6 >= 0) & (d5 <= d6), c)
        put((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + (d2 / (d2 - d6))[:, None] * ac)
        put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None] * (c - b))
        den = 1.0 / (va + vb + vc)
        put(np.ones(len(p), bool), a + ab * (vb * den)[:, None] + ac * (vc * den)[:, None])
    return out


def glb(path):
    """The meshes of a file by name; of (file, name, ...) only those whose names begin so."""
    path, *only = [path] if isinstance(path, str) else path
    sc = trimesh.load(os.path.join(ROOT, path), process=False)
    return {k: g for k, g in sc.geometry.items() if not only or k.startswith(tuple(only))}


class Model:
    """The leg's bones, muscles and ligaments (full detail), by short name: 'femur', 'adductor_magnus', 'oblique_popliteal'."""

    def __init__(self, files):
        self.g, self._s = {}, {}
        for f in files:
            self.g.update(glb(f))

    def mesh(self, name):
        for k in (name, name + '_r', 'muscle.' + name + '_r', 'lig.' + name + '_r', 'nerve.' + name + '_r'):
            if k in self.g:
                return self.g[k]
        raise KeyError(name)

    def __call__(self, name):
        if name not in self._s:
            self._s[name] = Surf(self.mesh(name))
        return self._s[name]


# ------------------------------------------------------------------ lines
def arc(a):
    """Distance along the line at every point."""
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.asarray(a)[:, :3], axis=0), axis=1))])


def step01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def smooth(a, n=3, keep=1):
    a = np.asarray(a, float).copy()
    for _ in range(n):
        a[keep:-keep] = 0.25 * a[keep - 1:-keep - 1] + 0.5 * a[keep:-keep] + 0.25 * a[keep + 1:len(a) - keep + 1]
    return a


def even(a, step=0.002):
    """The same line, with points every `step` metres."""
    s = arc(a)
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, np.asarray(a)[:, i]) for i in range(3)], axis=1)


def _normals(P, q, ins):
    """For every point, the unit direction out of the surface through its closest point q. A point lying on the
    surface itself has none of its own and takes its neighbour's."""
    n = P - q
    d = np.linalg.norm(n, axis=1)
    n = n / np.maximum(d, 1e-12)[:, None]
    n[ins] *= -1
    ok = np.where(d > 1e-6)[0]
    if len(ok):
        for i in np.where(d <= 1e-6)[0]:
            n[i] = n[ok[np.argmin(abs(ok - i))]]
    return n


def _out_of(P, others, hold=()):
    """Every point that is closer than allowed to one of `others` (surface, clearance) is moved out to that clearance."""
    for other, c in others:
        q, d = other.closest(P)
        ins = other.inside(P)
        n = _normals(P, q, ins)
        bad = ins | (d < c)
        for i in hold:
            bad[i] = False
        P[bad] = (q + n * c)[bad]
    return P


def pressed(surf, line, clr, lead=(0.006, 0.0), others=(), rounds=4):
    """The line pressed onto a surface: every point of it comes to lie `clr` metres outside `surf`, except over the
    first lead[0] and the last lead[1] metres, where it leaves its start (on the parent vessel) and reaches its end
    freely. `others`: (surface, clearance) pairs the line is also kept out of."""
    P = even(line)
    for it in range(rounds):
        s = arc(P)
        w = np.ones(len(P))
        if lead[0] > 0:
            w *= step01(s / lead[0])
        if lead[1] > 0:
            w *= step01((s[-1] - s) / lead[1])
        q, d = surf.closest(P)
        n = _normals(P, q, surf.inside(P))
        P = P + w[:, None] * (q + n * clr - P)
        P = _out_of(P, others)
        P = even(smooth(P, 2))
    # smoothing rounds a line off over a ridge and into it: where that left it too close, it goes back out
    s = arc(P)
    free = [i for i in range(len(P)) if (lead[0] > 0 and s[i] < 0.5 * lead[0]) or (lead[1] > 0 and s[-1] - s[i] < 0.5 * lead[1])]
    return _out_of(P, [(surf, clr)] + list(others), hold=free)


def kept_out(line, others, rounds=4):
    """The line moved only where it comes closer than allowed to a surface or to another vessel: `others` = (surface,
    clearance) pairs. Its two ends stay where they are."""
    P = even(line)
    for _ in range(rounds):
        P = even(smooth(_out_of(P, others, hold=(0, -1)), 2))
    return _out_of(P, others, hold=(0, -1))


class Union:
    """Several surfaces as one: the nearest of them answers."""

    def __init__(self, *surfs):
        self.s = surfs

    def closest(self, pts):
        pts = np.atleast_2d(np.asarray(pts, float))
        Q, D = self.s[0].closest(pts)
        Q, D = Q.copy(), D.copy()
        for s in self.s[1:]:
            q, d = s.closest(pts)
            m = d < D
            Q[m], D[m] = q[m], d[m]
        return Q, D

    def inside(self, pts):
        pts = np.atleast_2d(np.asarray(pts, float))
        out = np.zeros(len(pts), bool)
        for s in self.s:
            out |= s.inside(pts)
        return out


class Tube:
    """Another vessel as a surface to keep clear of (the `others` of pressed() and kept_out()): its centre line
    [x, y, z, r] with its own thickness along its length."""

    def __init__(self, line):
        a = np.asarray(line, float)
        self.p = even(a[:, :3], 0.0008)
        self.r = np.interp(arc(self.p), arc(a), a[:, 3])
        self.tree = cKDTree(self.p)

    def closest(self, pts):
        pts = np.atleast_2d(np.asarray(pts, float))
        d, i = self.tree.query(pts)
        n = (pts - self.p[i]) / np.maximum(d, 1e-9)[:, None]
        return self.p[i] + n * self.r[i][:, None], abs(d - self.r[i])

    def inside(self, pts):
        d, i = self.tree.query(np.atleast_2d(pts))
        return d < self.r[i]

    def holds(self, pts, extra=0.0):
        d, i = self.tree.query(np.atleast_2d(pts))
        return d < self.r[i] + extra


def with_r(P, r0, r1):
    """[x, y, z, r]: the radius falls evenly along the line from r0 to r1 (metres)."""
    s = arc(P)
    return np.column_stack([P, r0 + (r1 - r0) * s / max(s[-1], 1e-9)])


def nearest_i(line, p):
    return int(np.argmin(np.linalg.norm(np.asarray(line)[:, :3] - np.asarray(p)[:3], axis=1)))


def at_y(line, y):
    """The point of the line at height y (the line is taken where it first crosses that height)."""
    a = np.asarray(line, float)
    for i in range(len(a) - 1):
        y0, y1 = a[i, 1], a[i + 1, 1]
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            t = (y - y0) / (y1 - y0)
            return a[i] + t * (a[i + 1] - a[i])
    return a[int(np.argmin(abs(a[:, 1] - y)))]
