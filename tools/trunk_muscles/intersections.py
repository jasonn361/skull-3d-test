"""The tendinous intersections of rectus abdominis ("six-pack"), carved into the thorax_muscles models.

Person 2026-12-21: "There's no ab insertions, I can't see the 6 pack". Z-Anatomy's rectus abdominis is a smooth
strip with no intersections, so they are made here from the textbook rule, on Z-Anatomy's own neighbours:

  Facts (two sources agree): three transverse fibrous bands cross each rectus, one at the level of the umbilicus,
  one at the tip (extremity) of the xiphoid process and one about midway between; they are adherent in front to
  the anterior layer of the rectus sheath and rarely run through the whole thickness of the muscle (Wikipedia
  "Tendinous intersection" = Gray's Anatomy 20th ed.; Kenhub "Anterior abdominal muscles").
  VI: "trẽ gân ngang" (vi.wikipedia "Cơ thẳng bụng"; Y Cần Thơ "Cơ thành bụng").

  Levels (app metres, y up): xiphoid tip = lowest point of the thorax model's xiphoid process; umbilicus =
  Z-Anatomy's own, recovered from the rectus sheath, whose posterior layer tools/trunk_muscles/build_extra.py ends
  at the arcuate line = (umbilicus + pubic crest) / 2, so umbilicus = 2 * arcuate line - pubic crest (pubic crest =
  highest point of the hip bone within 30 mm of the midline, as build_extra.py takes it).

  Shape: each band is a shallow transverse groove in the FRONT surface of the rectus (the back surface stays: the
  bands rarely pass through), DEPTH deep at its middle, a Gaussian across (SIGMA), fading out over the last few mm
  at the medial and lateral borders. Everything lying on the front of the rectus (the anterior layer of the rectus
  sheath and the aponeuroses of the external and internal obliques and, low down, of transversus abdominis, which
  make that layer) is moved by the same amount at the same place, so the layers keep their gaps (nothing goes into
  anything) and the groove shows in the whole view, as on a living body.

  Mesh: the faces in the bands are split (longest-edge bisection, crack free, also across duplicated seam
  vertices) to EDGE[level] first, so each groove is a smooth trough on every level. Triangle order is kept (new
  triangles go at the end), so the landmark paint stored by triangle index stays valid; each painted field is
  carried onto the new corners (mean of the edge's ends) and re-encoded. NORMAL, _SNORMAL, _AUX and COLOR_0 of the
  changed parts are baked again exactly as tools/muscles/bake.py does (occluders: the three trunk muscle files +
  the trunk bones).

    /tmp/v/bin/python -I tools/trunk_muscles/intersections.py [--check]     (numpy, scipy, trimesh, embreex)
Run it again after any rebuild of thorax_muscles (tools/regions/split_pack.py), then
tools/soft_landmarks/intersections_cards.py ... see tools/trunk_muscles/README or the memory note. Idempotent:
it refuses to run twice on carved files (the manifest's "intersections" entry says they are carved)."""
import json, os, struct, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import region_from_field, field_of_mark, region_area_mm2  # noqa: E402

LEVELS = ('full', 'medium', 'low')
DIR = 'models/thorax_muscles'
SIDES = ('r', 'l')
RECTUS = 'muscle.rectus_abdominis_{s}'
COVERS = ['muscle.rectus_sheath_{s}', 'muscle.external_oblique_{s}', 'muscle.internal_oblique_{s}', 'muscle.transversus_abdominis_{s}']
DEPTH, SIGMA = 0.0025, 0.0040            # groove depth at its middle; Gaussian sigma across the band (metres)
FADE_MED, FADE_LAT = 0.004, 0.009         # fade at the medial (linea alba) and lateral (linea semilunaris) borders
EDGE = {'full': 0.0035, 'medium': 0.005, 'low': None}   # most height (y) an edge may span inside a band after splitting
# (the groove changes only along y: an edge is split when it spans more than EDGE in y, or is longer than 4 x EDGE;
# the light level is not split: far away it only needs the overall shape, and its lines are the baked ones)
BAND_HALF = 0.0045                        # half the drawn width of an intersection (they are about 1 cm wide)
COVER_K = 0.85                            # the layers over the rectus go down a little less than it (the gaps only open)
ZONE = 2.3 * SIGMA                        # band half-width where faces are split
OCCLUDERS = ['models/back_muscles/muscles_{level}.glb', 'models/pelvic_muscles/muscles_{level}.glb',
             'models/vertebral_column/vertebral_column_{level}.glb', 'models/thorax/thorax_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


# ------------------------------------------------------------------ glb in / out (every other byte kept)
def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    off = 20 + n; bl = struct.unpack('<I', b[off:off + 4])[0]; binc = b[off + 8:off + 8 + bl]
    return j, binc


def acc_data(j, binc, i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0); dt = CT[a['componentType']]; c = NC[a['type']]
    stride = bv.get('byteStride')
    if stride and stride != np.dtype(dt).itemsize * c:
        raise SystemExit('interleaved buffer views are not expected here')
    arr = np.frombuffer(binc, dtype=dt, count=a['count'] * c, offset=o).copy()
    return arr.reshape(-1, c) if c > 1 else arr


def parts_of(j, binc):
    out = {}
    for node in j['nodes']:
        if 'mesh' not in node:
            continue
        pid = (node.get('extras') or {}).get('part_id', node.get('name'))
        pr = j['meshes'][node['mesh']]['primitives'][0]
        d = {k: acc_data(j, binc, v) for k, v in pr['attributes'].items()}
        d['indices'] = acc_data(j, binc, pr['indices']).astype(np.int64).reshape(-1, 3)
        out[pid] = d
    return out


def write_glb(path, j, binc, new):
    """new: {part id: {attribute: array, 'indices': (n,3)}}: those primitives get fresh accessors; every
    accessor is then laid out again, one buffer view each (as the source files have), 4-byte aligned."""
    j = json.loads(json.dumps(j))
    data = {i: acc_data(j, binc, i) for i in range(len(j['accessors']))}
    for node in j['nodes']:
        pid = (node.get('extras') or {}).get('part_id', node.get('name'))
        if pid not in new:
            continue
        pr = j['meshes'][node['mesh']]['primitives'][0]; d = new[pid]
        for k, i in pr['attributes'].items():
            a = j['accessors'][i]; arr = d[k].astype(CT[a['componentType']])
            data[i] = arr; a['count'] = int(arr.shape[0])
            if k == 'POSITION':
                a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
        i = pr['indices']; a = j['accessors'][i]
        idx = d['indices'].reshape(-1)
        nv = d['POSITION'].shape[0]
        if nv > 65535 and a['componentType'] != 5125:
            a['componentType'] = 5125
        data[i] = idx.astype(CT[a['componentType']]); a['count'] = int(idx.shape[0])
        a.pop('min', None); a.pop('max', None)
    # lay out: the accessors in their order, one buffer view each
    out = bytearray(); views = []
    for i, a in enumerate(j['accessors']):
        old = j['bufferViews'][a['bufferView']]
        while len(out) % 4:
            out.append(0)
        arr = np.ascontiguousarray(data[i]); o = len(out); out.extend(arr.tobytes())
        bv = {'buffer': 0, 'byteOffset': o, 'byteLength': arr.nbytes}
        if 'target' in old:
            bv['target'] = old['target']
        if old.get('byteStride'):
            bv['byteStride'] = arr.dtype.itemsize * NC[a['type']]
        views.append(bv); a['bufferView'] = len(views) - 1; a['byteOffset'] = 0
    while len(out) % 4:
        out.append(0)
    j['bufferViews'] = views; j['buffers'] = [{'byteLength': len(out)}]
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    total = 12 + 8 + len(js) + 8 + len(out)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(out), 0x004E4942)); f.write(bytes(out))


# ------------------------------------------------------------------ levels and the depth field
def levels():
    th = trimesh.load(os.path.join(ROOT, 'models/thorax/thorax_full.glb'), process=False)
    xiphoid_tip = float(th.geometry['xiphoid_process'].vertices[:, 1].min())
    pv = trimesh.load(os.path.join(ROOT, 'models/pelvis/pelvis_full.glb'), process=False)
    hb = np.vstack([pv.geometry[f'hip_bone_{s}'].vertices for s in SIDES])
    crest = float(hb[np.abs(hb[:, 0]) < 0.03][:, 1].max())
    j, b = read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb')); P = parts_of(j, b)
    arcs = []
    for s in SIDES:
        sh, ra = P[f'muscle.rectus_sheath_{s}'], P[RECTUS.format(s=s)]
        shm = trimesh.Trimesh(sh['POSITION'], sh['indices'], process=False); ram = trimesh.Trimesh(ra['POSITION'], ra['indices'], process=False)
        fc = shm.triangles_center
        loc, ri, ti = ram.ray.intersects_location(fc, np.tile([0, 0, 1.0], (len(fc), 1)), multiple_hits=False)
        post = ram.face_normals[ti, 2] < -0.2           # sheath faces with the back of the rectus right in front of them
        y = np.sort(fc[ri[post], 1])
        h, e = np.histogram(y, bins=np.arange(0.85, 1.27, 0.005))
        start = next(k for k in range(len(h)) if h[k] >= 8 and h[k + 1] >= 8)   # where the posterior layer begins
        arcs.append(float(e[start]))
    arcuate = float(np.mean(arcs))
    umbilicus = 2 * arcuate - crest
    mid = (umbilicus + xiphoid_tip) / 2
    return {'xiphoid_tip': round(xiphoid_tip, 4), 'pubic_crest': round(crest, 4), 'arcuate_line': round(arcuate, 4),
            'umbilicus': round(umbilicus, 4), 'bands': [round(xiphoid_tip, 4), round(mid, 4), round(umbilicus, 4)]}


class Field:
    """depth (metres, >= 0) of the groove at a point, for one side, from the full rectus"""
    def __init__(self, rectus_full, bands, side):
        v, f = rectus_full['POSITION'].astype(np.float64), rectus_full['indices']
        self.m = trimesh.Trimesh(v, f, process=False)
        # how much the rectus' own surface moves at each of its vertices (its front: by its normal), so a layer over
        # it moves as much as the rectus right under it, never more (it would go into the muscle at the borders)
        self.kd = cKDTree(v); self.wv = np.clip((rectus_full['NORMAL'][:, 2] - 0.15) / 0.45, 0, 1)
        self.sgn = -1.0 if side == 'r' else 1.0         # anatomical right = -x
        self.bands = np.array(bands)
        ax = np.abs(v[:, 0])
        self.yy = np.arange(v[:, 1].min(), v[:, 1].max() + 1e-4, 0.002)
        med, lat = [], []
        for y in self.yy:
            k = np.abs(v[:, 1] - y) < 0.004
            med.append(ax[k].min() if k.any() else np.nan); lat.append(ax[k].max() if k.any() else np.nan)
        self.med, self.lat = np.array(med), np.array(lat)
        # the front surface's height (z) on a grid, by rays from in front
        gx = np.arange(0.0, 0.1, 0.001); gy = self.yy
        X, Y = np.meshgrid(gx, gy)
        o = np.stack([self.sgn * X.ravel(), Y.ravel(), np.full(X.size, 0.5)], 1)
        loc, ri, ti = self.m.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False)
        Z = np.full(X.size, np.nan); Z[ri] = loc[:, 2]
        self.gx, self.Z = gx, Z.reshape(X.shape)

    def borders(self, y):
        return np.interp(y, self.yy, self.med), np.interp(y, self.yy, self.lat)

    def front_z(self, p):
        ix = np.clip(np.round(np.abs(p[:, 0]) / 0.001).astype(int), 0, len(self.gx) - 1)
        iy = np.clip(np.round((p[:, 1] - self.yy[0]) / 0.002).astype(int), 0, len(self.yy) - 1)
        return self.Z[iy, ix]

    def depth(self, p):
        x, y = np.abs(p[:, 0]), p[:, 1]
        med, lat = self.borders(y)
        inside = (x > med) & (x < lat) & (self.sgn * p[:, 0] > 0)
        def ss(t):
            t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
        across = ss((x - med) / FADE_MED) * ss((lat - x) / FADE_LAT)
        along = np.exp(-0.5 * ((y[:, None] - self.bands[None, :]) / SIGMA) ** 2).max(1)
        return np.where(inside, DEPTH * across * along, 0.0)

    def in_zone(self, p):
        x, y = np.abs(p[:, 0]), p[:, 1]
        med, lat = self.borders(y)
        near = np.abs(y[:, None] - self.bands[None, :]).min(1) < ZONE
        return near & (x > med - 0.003) & (x < lat + 0.003) & (self.sgn * p[:, 0] > 0)


# ------------------------------------------------------------------ crack-free refinement
def refine(d, field, edge, moves, weld=1e-7):
    """split the faces in the bands to `edge` (longest-edge bisection); every float attribute is carried by the
    mean of the edge's ends (normals renormalised); returns the new part and, per new vertex, its two parents"""
    V = {k: a.astype(np.float64) for k, a in d.items() if k != 'indices'}
    F = [list(t) for t in d['indices']]
    pos = V['POSITION']
    # welded ids: duplicated seam vertices share an id, so an edge is split on both sides of a seam
    q = np.round(pos / weld).astype(np.int64)
    _, wid = np.unique(q, axis=0, return_inverse=True); wid = [int(x) for x in wid.ravel()]
    parents = []            # for each new vertex (in order): (a, b)
    newv = {k: [] for k in V}
    mid_of = {}             # (a, b) actual vertex pair -> new vertex
    nv0 = len(pos)

    def P(i):
        return pos[i] if i < nv0 else newv['POSITION'][i - nv0]

    def make_mid(a, b):
        key = (min(a, b), max(a, b))
        if key in mid_of:
            return mid_of[key]
        for k in V:
            va = V[k][a] if a < nv0 else newv[k][a - nv0]; vb = V[k][b] if b < nv0 else newv[k][b - nv0]
            m = (va + vb) / 2
            if k in ('NORMAL', '_SNORMAL'):
                m = m / max(np.linalg.norm(m), 1e-12)
            newv[k].append(m)
        i = nv0 + len(parents); parents.append(key); mid_of[key] = i
        wid.append(('m',) + tuple(sorted((wid[a], wid[b]), key=str)))        # the twin across a seam gets the same welded id
        return i

    while edge:
        # the faces in the zone and their longest edge, by welded ids
        pts = np.array([[P(i) for i in t] for t in F])
        cen = pts.mean(1)
        zone = field.in_zone(cen) | field.in_zone(pts[:, 0]) | field.in_zone(pts[:, 1]) | field.in_zone(pts[:, 2])
        fn = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
        zone &= moves(pts, fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None])
        ekey = lambda a, b: tuple(sorted((wid[a], wid[b]), key=str))   # noqa: E731
        faces_of = {}
        for fi, t in enumerate(F):
            for k in range(3):
                faces_of.setdefault(ekey(t[k], t[(k + 1) % 3]), []).append(fi)
        cand = []
        for fi in np.nonzero(zone)[0]:
            t = F[fi]
            L = [max(abs(P(t[(k + 1) % 3])[1] - P(t[k])[1]) / edge, np.linalg.norm(P(t[(k + 1) % 3]) - P(t[k])) / (5 * edge)) for k in range(3)]
            k = int(np.argmax(L))
            if L[k] > 1.0:
                cand.append((-L[k], ekey(t[k], t[(k + 1) % 3])))
        if not cand:
            break
        # at most one split edge per face in a round (so every split is matched on the other side: no cracks)
        todo, used = {}, set()
        for _, wkey in sorted(cand, key=lambda c: c[0]):
            fs = faces_of[wkey]
            if wkey in todo or any(fi in used for fi in fs):
                continue
            todo[wkey] = True; used.update(fs)
        # split every face holding one of those welded edges (each face once per round, on its marked edge)
        out = []
        for t in F:
            done = False
            for k in range(3):
                a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
                wkey = tuple(sorted((wid[a], wid[b]), key=str))
                if wkey in todo:
                    m = make_mid(a, b)
                    out.append(('keep', [a, m, c])); out.append(('new', [m, b, c])); done = True
                    break
            if not done:
                out.append(('keep', t))
        # keep triangle order: the first child stays in the parent's place, the rest go to the end
        first = [t for kind, t in out if kind == 'keep']
        rest = [t for kind, t in out if kind == 'new']
        F = first + rest
        # (faces split this round whose other edges are still long are split again next round)
    res = {k: (np.vstack([V[k], np.array(newv[k])]) if newv[k] else V[k]) for k in V}
    res['indices'] = np.array(F, dtype=np.int64)
    return res, parents


# ------------------------------------------------------------------ bake (as tools/muscles/bake.py)
def bake_module():
    """tools/muscles/bake.py's functions, without running its main loop"""
    src = open(os.path.join(ROOT, 'tools/muscles/bake.py'), encoding='utf-8').read()
    head = src[:src.index('\nfor level in LEVELS:')]
    head = head.replace('from parts import PARTS\n', '').replace('from config import WORK as WORK_DEFAULT, BONES, BUDGET as _BUDGET, MIN as _MIN\n', '')
    head = head.replace("args = [a for a in sys.argv[1:] if not a.startswith('-')]", 'args = []')
    head = head.replace("WORK = args[0] if len(args) > 0 else WORK_DEFAULT", "WORK = None")
    g = {'__file__': os.path.join(ROOT, 'tools/muscles/bake.py'), '__name__': 'bake_lib'}
    exec(compile(head, 'bake.py', 'exec'), g)
    return g


def crease_lib():
    src = open(os.path.join(ROOT, 'tools/baked_lines/bake.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0]
    src = src.replace("js = open('js/inner-lines.js').read()", "js = open(os.path.join(ROOT, 'js/inner-lines.js')).read()")
    sys.path.insert(0, os.path.join(ROOT, 'tools/baked_lines'))
    g = {'__file__': os.path.join(ROOT, 'tools/baked_lines/bake.py'), 'ROOT': ROOT}
    exec(compile(src, 'bake.py', 'exec'), g)
    return g


def zone_boxes(fld):
    """[x min, x max, y min, y max] per band: where the carve may have changed the creases of a part"""
    out = []
    for yb in fld.bands:
        ys = np.linspace(yb - ZONE, yb + ZONE, 9); med, lat = fld.borders(ys)
        a, b = float(np.nanmin(med) - 0.003), float(np.nanmax(lat) + 0.003)
        xa, xb = sorted((fld.sgn * a, fld.sgn * b))
        out.append([round(xa, 5), round(xb, 5), round(float(yb - ZONE), 5), round(float(yb + ZONE), 5)])
    return out


def in_boxes(m, boxes):
    k = np.zeros(len(m), bool)
    for xa, xb, ya, yb in boxes:
        k |= (m[:, 0] >= xa) & (m[:, 0] <= xb) & (m[:, 1] >= ya) & (m[:, 1] <= yb)
    return k


def load_scene_parts(path):
    sc = trimesh.load(path, process=False)
    vs, fs, off = [], [], 0
    for name in sc.graph.nodes_geometry:
        tf, gname = sc.graph[name]; g = sc.geometry[gname]
        vs.append(np.asarray(g.vertices)); fs.append(np.asarray(g.faces) + off); off += len(g.vertices)
    return np.concatenate(vs), np.concatenate(fs)


def rebake(B, parts, changed, level, seed=7):
    vs, fs, off = [], [], 0
    for pid, d in parts.items():
        vs.append(d['POSITION'].astype(np.float64)); fs.append(d['indices'] + off); off += len(d['POSITION'])
    for f in OCCLUDERS:
        v, fc = load_scene_parts(os.path.join(ROOT, f.format(level=level)))
        vs.append(v); fs.append(fc + off); off += len(v)
    whole = B['make_scene'](np.concatenate(vs), np.concatenate(fs))
    rng = np.random.default_rng(seed)
    for pid in changed:
        d = parts[pid]; v = d['POSITION'].astype(np.float64); f = d['indices']; nv = len(v)
        n, va = B['vertex_normals'](v, f)
        rot = rng.uniform(0, 2 * np.pi, nv)
        sn = B['shape_normals'](v, n, va)
        own = B['make_scene'](v, f)
        x = B['smooth_on_mesh'](B['ao'](whole, v, n, B['REACH_FINE'], rot), f, nv)
        w = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_FINE'], rot), f, nv)
        g = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_COLOR'], rot), f, nv)
        x = np.minimum(x, w)
        aux = np.stack([x, np.ones(nv), np.ones(nv), w], axis=1).clip(0, 1)
        grey = np.round((0.2 + 0.8 * g.clip(0, 1)) * 65535)
        col = np.stack([grey, grey, grey, np.full(nv, 65535)], axis=1)
        d['NORMAL'], d['_SNORMAL'], d['_AUX'], d['COLOR_0'] = n, sn, aux, col


# ------------------------------------------------------------------ the lines along the grooves
def groove_lines(P, fields, bands):
    """the drawn lines: each intersection as a band (its upper and lower edge, BAND_HALF from its middle) on the front
    of the rectus and of each layer lying on it; and the linea semilunaris (the lateral border of the rectus sheath,
    from the costal margin to the pubis) on the outermost layer, the external oblique's aponeurosis.
    Edge format of tools/baked_lines/bake.py: a xyz, b xyz, face normal 1, face normal 2."""
    def run(m, pts_xy):
        o = np.stack([pts_xy[:, 0], pts_xy[:, 1], np.full(len(pts_xy), 0.5)], 1)
        loc, ri, ti = m.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False)
        pts = np.full((len(o), 3), np.nan); nrm = np.zeros((len(o), 3))
        pts[ri] = loc; nrm[ri] = m.face_normals[ti]
        out = []
        for k in range(len(o) - 1):
            a, b = pts[k], pts[k + 1]
            if np.isnan(a).any() or np.isnan(b).any() or np.linalg.norm(a - b) > 0.006:
                continue
            out.append([round(float(x), 5) for x in a] + [round(float(x), 5) for x in b]
                       + [round(float(x), 2) for x in nrm[k]] + [round(float(x), 2) for x in nrm[k + 1]])
        return out
    res = []
    for s in SIDES:
        fld = fields[s]
        for tmpl in [RECTUS] + COVERS[:3]:     # (transversus abdominis passes behind the rectus at these levels)
            pid = tmpl.format(s=s); d = P[pid]
            m = trimesh.Trimesh(d['POSITION'].astype(np.float64), d['indices'], process=False)
            edges = []
            for yb in bands:
                for yy in (yb - BAND_HALF, yb + BAND_HALF):
                    med, lat = fld.borders(np.array([yy]))
                    xs = np.arange(med[0] + 0.0015, lat[0] - 0.0025, 0.002)
                    edges += run(m, np.stack([fld.sgn * xs, np.full(len(xs), yy)], 1))
            if tmpl == COVERS[1]:
                ys = np.arange(fld.yy[0] + 0.03, bands[0] + 0.004, 0.003)
                med, lat = fld.borders(ys)
                k = np.ones(11) / 11          # the border smoothed over 3 cm (the model's edge is jagged, the line is not)
                lat = np.convolve(np.pad(lat, 5, mode='edge'), k, mode='valid')
                edges += run(m, np.stack([fld.sgn * (lat + 0.001), ys], 1))
            if edges:
                res.append({'id': pid, 'edges': edges})
    return res


# ------------------------------------------------------------------ main
def main():
    check = '--check' in sys.argv
    man_path = os.path.join(ROOT, DIR, 'manifest.json')
    man = json.load(open(man_path, encoding='utf-8'))
    if man.get('intersections') and not check and '--lines' not in sys.argv:
        raise SystemExit('already carved (manifest "intersections"); rebuild the region first to carve again')
    L = levels(); print('levels', L)
    jf, bf = read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb')); Pf = parts_of(jf, bf)
    fields = {s: Field(Pf[RECTUS.format(s=s)], L['bands'], s) for s in SIDES}
    if check:
        return
    if '--lines' in sys.argv:          # only the lines again (the models are carved already)
        write_lines(fields, L)
        return
    B = bake_module()
    regions = json.load(open(os.path.join(ROOT, DIR, 'landmark_regions.json'), encoding='utf-8'))
    report = {'levels': L, 'depth_mm': DEPTH * 1000, 'sigma_mm': SIGMA * 1000, 'parts': {}}
    tri_counts = {}
    for level in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb')
        j, b = read_glb(path); P = parts_of(j, b)
        changed = []
        for s in SIDES:
            fld = fields[s]
            for tmpl in [RECTUS] + COVERS:
                pid = tmpl.format(s=s); d = P[pid]
                nf0, nv0 = len(d['indices']), len(d['POSITION'])
                if pid == RECTUS.format(s=s):     # its front only
                    moves = lambda pts, fn: fn[:, 2] > 0.05   # noqa: E731
                else:                             # the faces lying on the front of the rectus
                    moves = lambda pts, fn, fld=fld: (lambda fz: np.isfinite(fz) & (pts.max(1)[:, 2] > np.nan_to_num(fz, nan=9) - 0.0015))(fld.front_z(pts.mean(1)))   # noqa: E731
                nd, parents = refine(d, fld, EDGE[level], moves)
                if level == 'medium' and pid != COVERS[3].format(s=s):
                    # the part's own lines as live draws them on the medium level (js/inner-lines.js CREASE_DEG.medium,
                    # MIN_RUN.medium), from the uncarved model, their ends moved down with the carve: the carve adds no strokes
                    if 'lib' not in CREASES:
                        CREASES['lib'] = crease_lib()
                    CL = CREASES['lib']
                    V0 = d['POSITION'].astype(np.float64); F0 = d['indices']
                    e = np.array(CL['creases'](V0, F0, MED_DEG[0], MED_DEG[1], MED_RUN), float).reshape(-1, 12)
                    for c in (0, 3):
                        pe = e[:, c:c + 3]
                        if pid == RECTUS.format(s=s):
                            kd = cKDTree(V0); _, ii = kd.query(pe); w0 = np.clip((d['NORMAL'][ii, 2] - 0.15) / 0.45, 0, 1)
                        else:
                            fz0 = fld.front_z(pe); w0 = np.where(np.isfinite(fz0) & (pe[:, 2] > np.nan_to_num(fz0, nan=9) - 0.0012), 1.0, 0.0)
                            w0 = w0 * fld.wv[fld.kd.query(pe)[1]] * COVER_K
                        pe[:, 2] -= fld.depth(pe) * w0
                    CREASES[pid] = {'edges': [[round(float(x), 5) for x in q[:6]] + [round(float(x), 2) for x in q[6:]] for q in e]}
                p = nd['POSITION']
                dep = fld.depth(p)
                if pid == RECTUS.format(s=s):
                    # only the front: weight by how much the (original, carried) smooth normal looks forward
                    w = np.clip((nd['NORMAL'][:, 2] - 0.15) / 0.45, 0, 1)
                else:
                    # lying on the front of the rectus (not its back, not beside it)
                    fz = fld.front_z(p)
                    w = np.where(np.isfinite(fz) & (p[:, 2] > np.nan_to_num(fz, nan=9) - 0.0012), 1.0, 0.0)
                    w = w * fld.wv[fld.kd.query(p)[1]] * COVER_K
                move = dep * w
                nd['POSITION'] = p - np.stack([np.zeros(len(p)), np.zeros(len(p)), move], 1)
                # the landmark paint of this part on this level: carry each field onto the new corners
                for mid, mark in regions['marks'].items():
                    rec = mark.get(level)
                    if not rec or not (mark_part(mid) == pid):
                        continue
                    old = {'v': d['POSITION'].astype(np.float64), 'f': d['indices']}
                    fv = field_of_mark(old, rec)
                    fn = list(fv)
                    for a, bb in parents:
                        fn.append((fn[a] + fn[bb]) / 2)
                    fn = np.array(fn)
                    newm = {'v': nd['POSITION'], 'f': nd['indices']}
                    reg = region_from_field(newm, fn)
                    if reg:
                        mark[level] = reg
                P[pid] = nd; changed.append(pid)
                report['parts'].setdefault(pid, {})[level] = {'triangles': [nf0, len(nd['indices'])], 'vertices': [nv0, len(p)],
                                                              'moved_max_mm': round(float(move.max() * 1000), 2), 'moved_vertices': int((move > 1e-5).sum())}
                tri_counts.setdefault(pid, {})[level] = len(nd['indices'])
        rebake(B, P, changed, level)
        write_glb(path, j, b, {pid: P[pid] for pid in changed})
        print(level, 'written', {pid: report['parts'][pid][level]['triangles'] for pid in changed})
    # manifest triangle counts + a note that the files are carved
    for prt in man['parts']:
        if prt['id'] in tri_counts:
            prt.setdefault('triangles', {}).update(tri_counts[prt['id']])
    for lv in man.get('levels', []):
        pass
    man['intersections'] = {'about': 'rectus abdominis tendinous intersections carved by tools/trunk_muscles/intersections.py',
                            'bands_y': L['bands'], 'depth_mm': DEPTH * 1000}
    json.dump(man, open(man_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(regions, open(os.path.join(ROOT, DIR, 'landmark_regions.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(report, open('/tmp/intersections_report.json', 'w'), indent=1)
    write_lines(fields, L)
    print('report /tmp/intersections_report.json')


def write_lines(fields, L):
    j, b = read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb'))
    parts = {p['id']: p for p in groove_lines(parts_of(j, b), fields, L['bands'])}
    path = os.path.join(ROOT, DIR, 'extra_lines.json')
    old = {p['id']: p for p in (json.load(open(path))['parts'] if os.path.exists(path) else [])}
    for pid, q in parts.items():
        q['kept'] = (CREASES.get(pid) or old.get(pid) or {}).get('edges' if pid in CREASES else 'kept', [])
    parts = list(parts.values())
    json.dump({'version': 1, 'region': 'thorax_muscles', 'about': 'the tendinous intersections of rectus abdominis: one line along each groove '
               '(tools/trunk_muscles/intersections.py); tools/baked_lines/bake.py adds these edges to the parts\' baked lines. '
               '"only_listed": the region\'s baked_lines.json holds these parts alone (the others find their own lines on each level, as before); '
               'their lines are "kept" (the creases of the uncarved medium model, moved down with the carve: what the page drew before) + "edges"',
               'only_listed': True,
               'parts': parts}, open(os.path.join(ROOT, DIR, 'extra_lines.json'), 'w'), separators=(',', ':'))
    print('extra lines', {p['id']: len(p['edges']) for p in parts})


def mark_part(mark_id):
    """the part a stored mark lies on: '<card>@<part>' -> part; else the right part of the card's muscle"""
    if '@' in mark_id:
        return mark_id.split('@', 1)[1]
    return MARK_PART.get(mark_id)


MED_DEG, MED_RUN = (46.0, 66.0), 0.005      # js/inner-lines.js CREASE_DEG.bone.medium, MIN_RUN.medium
MARK_PART = {}
CREASES = {}     # part id -> the creases of its uncarved full model inside the bands (moved with the carve) + the boxes


def _mark_parts():
    lm = json.load(open(os.path.join(ROOT, DIR, 'landmarks.json'), encoding='utf-8'))
    for r in lm['landmarks']:
        MARK_PART[r['id']] = r['part']


if __name__ == '__main__':
    _mark_parts()
    main()
