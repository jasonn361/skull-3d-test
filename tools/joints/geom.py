"""Geometry helpers for tools/joints/build.py: the bones' meshes (every region, the full level, the app's body frame:
metres, +y up, +z to the front, the right side at -x), the painted landmark regions, and the fits the joints use."""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
REGIONS = ('lower_limb', 'upper_limb', 'vertebral_column', 'thorax', 'pelvis')
X, Y, Z = np.eye(3)


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def unit(a):
    a = np.asarray(a, dtype=np.float64)
    return a / (np.linalg.norm(a) + 1e-12)


_M, _MARKS, _L = {}, {}, {}
PART_REGION = {}
# A joint's centre or axis is often taken from a landmark. A landmark's pin and area move whenever it is painted again; a joint
# must not, muscles, ligaments and cartilage are fitted to its movement. So places.json keeps them as they were when the
# movements were made: 'pins' <region>/<id>: its place, 'marks' <region>/<id>: the triangles of its area (the full level).
PLACES = 'tools/joints/places.json'
ANEW = '--places' in sys.argv      # taken from the landmark files as they are now, and kept (build.py writes USED)
USED = {'pins': {}, 'marks': {}}   # what a run has asked for
_KEPT = {'pins': {}, 'marks': {}}


def _load():
    if _M:
        return
    if not ANEW:
        _KEPT.update(read(PLACES))
    for region in REGIONS:
        scene = trimesh.load(os.path.join(ROOT, f'models/{region}/{region}_full.glb'), process=False)
        for name, g in scene.geometry.items():
            if name not in _M:
                _M[name] = {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64)}
                PART_REGION[name] = region
        _MARKS[region] = read(f'models/{region}/landmark_regions.json')['marks']
        _L[region] = {l['id']: l for l in read(f'models/{region}/landmarks.json')['landmarks']}
    scene = trimesh.load(os.path.join(ROOT, 'models/skull_full.glb'), process=False)
    for name, g in scene.geometry.items():
        _M[name] = {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64)}
        PART_REGION[name] = 'skull'
    _L['skull'] = {l['id']: l for l in read('models/skull/landmarks.json')['landmarks']}


def parts():
    _load()
    return _M


def V(part):
    _load()
    return _M[part]['v']


def landmarks(region):
    """the landmarks of a region, by their ids (where one is: landmark())"""
    _load()
    return _L[region]


def landmark(lid, region=None):
    """where a landmark is: of this region's list, else of the first that has it"""
    _load()
    region = region or next(r for r in _L if lid in _L[r])
    k = f'{region}/{lid}'
    USED['pins'][k] = p = _KEPT['pins'].get(k) or _L[region][lid]['p']
    return np.array(p, dtype=np.float64)


def decode_runs(runs):
    out, at = [], -1
    for i in range(0, len(runs), 2):
        at += runs[i] + 1
        out.extend(range(at, at + runs[i + 1] + 1))
        at += runs[i + 1]
    return out


def mark_faces(mark, part):
    """the triangles (their corners) of a painted landmark region (the full level) on its bone"""
    _load()
    k = f'{PART_REGION[part]}/{mark}'
    USED['marks'][k] = runs = _KEPT['marks'].get(k) or _MARKS[PART_REGION[part]][mark]['full']['t']
    return _M[part]['f'][decode_runs(runs)]


def mark_points(mark, part):
    """its vertices"""
    return V(part)[np.unique(mark_faces(mark, part))]


def centre(part):
    v = V(part)
    return (v.min(0) + v.max(0)) / 2


def centroid(part):
    return V(part).mean(0)


def pca(points):
    c = points.mean(0)
    w, e = np.linalg.eigh(np.cov((points - c).T))
    return c, e[:, ::-1].T, w[::-1]  # the axes, the longest first


def long_axis(part, toward):
    """the bone's long axis (unit), pointing towards the point `toward`, through its centroid"""
    c, e, _ = pca(V(part))
    d = e[0]
    return c, d if np.dot(np.asarray(toward) - c, d) > 0 else -d


def sphere_fit(points):
    A = np.c_[2 * points, np.ones(len(points))]
    b = (points ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]
    c = x[:3]
    return c, float(np.sqrt(x[3] + c @ c))


def circle_axis_point(points, axis, guess):
    """a point on the axis of a spool-shaped surface: its points fitted by a circle in the plane across `axis`"""
    axis = unit(axis)
    u = unit(np.cross(axis, [0.3, 0.5, 0.8])); w = np.cross(axis, u)
    q = np.c_[(points - guess) @ u, (points - guess) @ w]
    A = np.c_[2 * q, np.ones(len(q))]
    x = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]
    along = ((points - guess) @ axis).mean()
    return guess + u * x[0] + w * x[1] + axis * along


def contact(a, b, slack=0.003, most=0.012):
    """where bone a faces bone b across their joint: the middle of the gap, the way from a to b, and the gap"""
    va, vb = V(a), V(b)
    da, ia = cKDTree(vb).query(va)
    db, ib = cKDTree(va).query(vb)
    gap = min(da.min(), db.min())
    lim = min(gap + slack, max(most, gap + 0.001))
    pa, pb = va[da <= lim], vb[db <= lim]
    ca, cb = pa.mean(0), pb.mean(0)
    return (ca + cb) / 2, unit(cb - ca), float(gap), np.vstack([pa, pb])


def head_of(prox, dist_point, share=0.22, most=0.014):
    """the end of a long bone that faces `dist_point`: its long axis, its vertices there, and the bone's length"""
    c, d = long_axis(prox, dist_point)
    s = (V(prox) - c) @ d
    length = s.max() - s.min()
    cut = min(length * share, most)
    return c, d, V(prox)[s >= s.max() - cut], float(length), float(s.max())


def hinge_at_head(prox, dist, medial):
    """a digit's joint, on the head of its proximal bone (the head is a pulley or a rounded head: the bone past it
    turns about the head's own centre). The bending axis is the head's widest way across the bone; the pivot is the
    head's centre: on the bone's long axis, half the head's thickness back from its end."""
    cd = centroid(dist)
    c, d, hv, length, smax = head_of(prox, cd)
    flat = hv - np.outer((hv - c) @ d, d)
    fc, fe, _ = pca(flat)
    w = fe[0] - d * (fe[0] @ d); w = unit(w)
    if w @ np.asarray(medial) < 0:
        w = -w
    t = np.cross(d, w)  # the head's thickness way (dorsal-plantar)
    th = (hv - c) @ t
    r = (th.max() - th.min()) / 2
    mid = c + w * (((hv - c) @ w).max() + ((hv - c) @ w).min()) / 2 + t * (th.max() + th.min()) / 2
    pivot = mid + d * (smax - r)
    return {'pivot': pivot, 'ml': w, 'along': unit(cd - pivot), 'r': float(r), 'd': d}


def normals_meet(mark, part):
    """where the normals of a cupped (or domed) joint surface meet: the centre it turns about.
    The point nearest, by least squares, to every line through a triangle's middle along its normal."""
    f = mark_faces(mark, part)
    v = V(part)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    keep = area > 1e-12
    n, o, w = n[keep] / area[keep, None], ((a + b + c) / 3)[keep], area[keep]
    A = np.zeros((3, 3)); B = np.zeros(3)
    for ni, oi, wi in zip(n, o, w):
        Pm = (np.eye(3) - np.outer(ni, ni)) * wi
        A += Pm; B += Pm @ oi
    return np.linalg.solve(A, B)
