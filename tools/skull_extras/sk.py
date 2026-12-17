"""Skull extras: shared helpers (meshes of the skull, the existing marks, painting new marks)."""
import json, os, sys
import numpy as np
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import decode_runs, region_from_field, region_area_mm2, nearest_vertex, dist_to_polyline, r5, shortest_path  # noqa
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LEVELS = ('full', 'medium', 'low')
_M = None


def load():
    global _M
    if _M is None:
        _M = {}
        for lv in LEVELS:
            scene = trimesh.load(os.path.join(ROOT, f'models/skull_{lv}.glb'), process=False)
            _M[lv] = {}
            for name, g in scene.geometry.items():
                _M[lv][name] = {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64),
                                'n': np.asarray(g.vertex_normals, dtype=np.float64), 'mesh': g}
    return _M


def marks(lv='full'):
    return json.load(open(os.path.join(ROOT, f'models/skull/landmark_regions_{lv}.json')))['marks']


def entries():
    return {x['id']: x for x in json.load(open(os.path.join(ROOT, 'models/skull/landmarks.json')))['landmarks']}


def mark_verts(M, part, mark, lv='full'):
    m = M[lv][part]
    tri = decode_runs(mark[lv]['t'])
    return np.unique(m['f'][tri].ravel())


def unit(a):
    a = np.asarray(a, dtype=np.float64)
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


MIR = np.array([-1.0, 1.0, 1.0])


def snap(M, part, p, lv='full'):
    """nearest point on the part's surface and the normal there"""
    mesh = M[lv][part]['mesh']
    q, _, tri = trimesh.proximity.closest_point(mesh, np.asarray(p, dtype=np.float64)[None])
    return q[0], unit(mesh.face_normals[tri[0]])


def outward(M, part, p, d, lv='full', reach=0.03):
    """the surface point met going from p + d*reach back along -d (the outer surface seen from direction d)"""
    mesh = M[lv][part]['mesh']
    d = unit(d)
    locs, _, tri = mesh.ray.intersects_location([np.asarray(p) + d * reach], [-d], multiple_hits=False)
    if not len(locs):
        return snap(M, part, p, lv)
    return locs[0], unit(mesh.face_normals[tri[0]])


def ellipse_field(m, c, n, along, a, b, facing=0.2, depth=0.006):
    """< 0 inside an ellipse (half sizes a along 'along', b across) on the surface round c facing n"""
    along = unit(along - np.dot(along, n) * n)
    across = unit(np.cross(n, along))
    d = m['v'] - c
    t, s = d @ along, d @ across
    f = (np.sqrt((t / a) ** 2 + (s / b) ** 2) - 1) * min(a, b)
    bad = (unit(m['n']) @ n < facing) | (np.abs(d @ n) > depth)
    f[bad] = np.maximum(f[bad], 0.004)
    return f


def band_field(m, poly, half, n_hint=None, facing=-1.0):
    f = dist_to_polyline(m['v'], np.asarray(poly)) - half
    if n_hint is not None:
        bad = unit(m['n']) @ unit(n_hint) < facing
        f[bad] = np.maximum(f[bad], 0.004)
    return f


def top_border(M, part, sel, axis_bin, rng, step=0.0015, up=(0, 1, 0), lv='full'):
    """points of greatest 'up' per bin of coordinate axis_bin over rng, among vertices passing sel(v)"""
    v = M[lv][part]['v']
    v = v[sel(v)]
    up = np.asarray(up, float)
    out = []
    for t in np.arange(rng[0], rng[1], step):
        s = v[(v[:, axis_bin] >= t) & (v[:, axis_bin] < t + step)]
        if len(s):
            out.append(s[np.argmax(s @ up)])
    return np.array(out)


def smooth(pts, rounds=4):
    p = np.array(pts, float)
    for _ in range(rounds):
        q = p.copy()
        q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        p = q
    return p


def zy_field(m, zy, side=(-1,), lateral=0.03, facing=0.2):
    """< 0 inside a closed outline drawn in the side view (z, y; metres) on the outer side surface of the head:
    vertices on the given side(s) (x sign), at least `lateral` out from the midline, facing out that side"""
    from matplotlib.path import Path
    v, n = m['v'], unit(m['n'])
    poly = np.asarray(zy, float)
    ring = np.vstack([poly, poly[:1]])
    zyv = v[:, [2, 1]]
    d = dist_to_polyline(zyv, ring)
    ins = Path(ring).contains_points(zyv)
    f = np.where(ins, -d, d)
    ok = np.zeros(len(v), bool)
    for s in side:
        ok |= (v[:, 0] * s > lateral) & (n[:, 0] * s > facing)
    f[~ok] = np.maximum(f[~ok], 0.004)
    return f
