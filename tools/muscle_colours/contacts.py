"""Which muscles touch: for every pair of muscle parts, the area (mm2) of the one's surface that lies within REACH of the
other's. Read from the models (medium level), whole body, every muscle region at once.

usage: python3 tools/muscle_colours/contacts.py OUT.json      (python with numpy and scipy)
"""
import glob, json, struct, sys, zlib
import numpy as np
from scipy.spatial import cKDTree

REACH = 4.0     # mm: how near counts as touching (the models keep a gap of up to about 3 mm between neighbours)
STEP = 1.0      # mm: spacing of the sample points on the surfaces
LEAST = 4.0     # mm2: less than this is a chance point, not a touch
FEW = 1.0, 16.0 # mm2: a pair with so little is counted again, on points FINE apart: a handful of points would leave it to chance (rhomboid major
FINE = 0.25     # and semispinalis, 4.5 mm apart, touched in one build and not in the next)
TYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
SIZE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def glb_parts(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + n]); bin_ = b[28 + n:]

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(TYPES[a['componentType']]); k = SIZE[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0); stride = v.get('byteStride') or t.itemsize * k
        raw = np.ndarray((a['count'], k), t, bin_, off, (stride, t.itemsize))
        return np.array(raw)
    for nd in g['nodes']:
        if 'mesh' not in nd: continue
        assert not {'matrix', 'translation', 'rotation', 'scale'} & set(nd), nd['name']
        for pr in g['meshes'][nd['mesh']]['primitives']:
            yield nd.get('extras', {}).get('part_id', nd['name']), acc(pr['attributes']['POSITION']) * 1000.0, acc(pr['indices']).reshape(-1, 3), acc(pr['attributes']['COLOR_0'])[:, 3] / 65535.0


def samples(P, F, rng, step=STEP):
    """points spread evenly over the surface, about one per step x step; all stand for the same area"""
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    n = max(60, int(ar.sum() / step ** 2))
    t = np.searchsorted(np.cumsum(ar), rng.random(n) * ar.sum()).clip(0, len(F) - 1)
    u, v = rng.random(n), rng.random(n); k = u + v > 1; u[k], v[k] = 1 - u[k], 1 - v[k]
    return a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None], ar.sum() / n


def exactly(a, b, mesh, l, h):
    """the same area on points FINE apart; only the triangles that reach into the box l..h, where the two can meet"""
    p = []
    for k in (a, b):
        P, F = mesh[k]; T = P[F]; F = F[((T.max(1) >= l) & (T.min(1) <= h)).all(1)]
        if not len(F): return 0.0
        p.append(samples(P, F, np.random.default_rng(zlib.crc32((a + b + k).encode())), FINE))
    far = REACH + FINE / 2
    return min((cKDTree(p[1 - i][0]).query(p[i][0], distance_upper_bound=far, workers=-1)[0] < far).sum() * p[i][1] for i in (0, 1))


def main(out):
    pts = {}; pale = []; mesh = {}
    for man in sorted(glob.glob('models/*_muscles/manifest.json')):
        for pid, P, F, belly in glb_parts(man.replace('manifest.json', 'muscles_medium.glb')):
            mesh[pid] = P, F; pts[pid] = samples(P, F, np.random.default_rng(zlib.crc32(pid.encode())))   # (the same points whatever other parts there are)
            if (belly < 0.5).mean() > 0.95: pale.append(pid)   # all tendon: drawn pale, its red does not show
    ids = sorted(pts); tree = {k: cKDTree(pts[k][0]) for k in ids}
    lo = np.array([pts[k][0].min(0) for k in ids]) - REACH; hi = np.array([pts[k][0].max(0) for k in ids]) + REACH
    res = []
    for i, a in enumerate(ids):
        for j in range(i + 1, len(ids)):
            if (lo[i] > hi[j]).any() or (lo[j] > hi[i]).any(): continue
            b = ids[j]
            # (a sample point is up to about STEP from the nearest one of the other surface even where they meet)
            def d(p, q, l, h):
                P = pts[p][0]; P = P[((P >= l) & (P <= h)).all(1)]
                return (tree[q].query(P, distance_upper_bound=REACH + STEP / 2, workers=-1)[0] < REACH + STEP / 2).sum() * pts[p][1]
            m = min(d(a, b, lo[j], hi[j]), d(b, a, lo[i], hi[i]))
            if FEW[0] <= m < FEW[1]: m = exactly(a, b, mesh, np.maximum(lo[i], lo[j]), np.minimum(hi[i], hi[j]))
            if m >= LEAST: res.append([a, b, round(float(m), 1)])
    res.sort(key=lambda r: -r[2])
    json.dump({'reach_mm': REACH, 'parts': ids, 'pale': sorted(pale), 'area': {k: round(float(len(pts[k][0]) * pts[k][1])) for k in ids}, 'contacts': res}, open(out, 'w'), indent=0)
    print(len(ids), 'muscles,', len(res), 'pairs that touch')


if __name__ == '__main__': main(sys.argv[1])
