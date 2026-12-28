"""Step 3: bake the per-vertex data the app's shader reads (same layout as the bone files).
Run: /tmp/bvenv/bin/python -I tools/muscles/bake.py [WORKDIR] [REPO_ROOT]      (needs numpy, scipy, trimesh, embreex)
In:  WORKDIR/geom_{level}.npz, REPO_ROOT/models/lower_limb/lower_limb_{level}.glb (the bones, as occluders)
Out: WORKDIR/bake_{level}.bin + bake_{level}.json (read by write_glb.mjs)
  NORMAL    smooth vertex normal (angle weighted; with config.FINE_NORMALS the two lighter levels take the direction
            of the finest level's surface at the same place, so a narrow triangle left folded by the thinning does
            not show as a light or dark patch)
  _SNORMAL  shape normal: normals of the same part averaged with a Gaussian (sigma 5 mm, cut at 10 mm; only
            neighbours facing the same way, so the two faces of a thin sheet do not cancel)
  _AUX.x    fine AO against all muscles + bones (reach 10 mm; 1 open, 0 hidden)
  _AUX.y    1.0 (no cavity tone on muscles)
  _AUX.z    1.0 (no suture lines on muscles)
  _AUX.w    fine AO of the part alone (reach 10 mm)
  COLOR_0   grey = 0.2 + 0.8 * (AO of the part alone, reach 40 mm), alpha 1; uint16 normalized vec4 as the bones"""
import sys, os, json
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS
from config import WORK as WORK_DEFAULT, BONES, SHEETS, BUDGET as _BUDGET, MIN as _MIN, NO_SHADE, FINE_NORMALS, bone_file

args = [a for a in sys.argv[1:] if not a.startswith('-')]
WORK = args[0] if len(args) > 0 else WORK_DEFAULT
ROOT = args[1] if len(args) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
LEVELS = ['low', 'medium', 'full']
NRAYS, REACH_FINE, REACH_COLOR, EPS = 64, 0.010, 0.040, 0.0003
SIGMA, CUT = 0.005, 0.010


def vertex_normals(v, f, by_area=False):
    """by_area: a wide thin sheet (config.py, SHEETS): its narrow rim must not turn the normals at the edge, that showed as teeth of light and shade along the bones"""
    e0 = v[f[:, 1]] - v[f[:, 0]]; e1 = v[f[:, 2]] - v[f[:, 1]]; e2 = v[f[:, 0]] - v[f[:, 2]]
    fn = np.cross(e0, -e2); fa = np.linalg.norm(fn, axis=1); fnu = fn / np.maximum(fa, 1e-20)[:, None]
    def ang(a, b):
        c = np.einsum('ij,ij->i', a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        return np.arccos(np.clip(c, -1, 1))
    w = np.stack([ang(e0, -e2), ang(e1, -e0), ang(e2, -e1)], axis=1)
    if by_area: w = np.repeat(fa[:, None], 3, axis=1)
    n = np.zeros_like(v); va = np.zeros(len(v))
    for k in range(3):
        np.add.at(n, f[:, k], fnu * w[:, k:k + 1]); np.add.at(va, f[:, k], fa / 6.0)
    ln = np.linalg.norm(n, axis=1); bad = ln < 1e-12
    n[~bad] /= ln[~bad, None]; n[bad] = [0, 1, 0]
    return n, va


def shape_normals(v, n, va):
    tree = cKDTree(v); pairs = tree.query_pairs(CUT, output_type='ndarray')
    i = np.concatenate([pairs[:, 0], pairs[:, 1], np.arange(len(v))]); j = np.concatenate([pairs[:, 1], pairs[:, 0], np.arange(len(v))])
    d2 = ((v[i] - v[j]) ** 2).sum(1)
    w = np.exp(-d2 / (2 * SIGMA ** 2)) * (va[j] + 1e-12) * (np.einsum('ij,ij->i', n[i], n[j]) > 0)
    s = np.zeros_like(v); np.add.at(s, i, n[j] * w[:, None])
    ln = np.linalg.norm(s, axis=1); bad = ln < 1e-12
    s[~bad] /= ln[~bad, None]; s[bad] = n[bad]
    return s


def fine_normals(v, f, n, V, N):
    """the direction of the finest level's surface (points V, normals N) at each point v of a lighter one: the mean of
    the points nearest to it that face the same way (the other face of a thin sheet does not count)"""
    e = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); faces = np.zeros_like(v)      # (by area: a sliver has no say)
    for k in range(3):
        np.add.at(faces, f[:, k], e)
    faces /= np.maximum(np.linalg.norm(faces, axis=1), 1e-20)[:, None]
    d, j = cKDTree(V).query(v, k=24)
    w = np.exp(-0.5 * (d / np.maximum(d[:, :1], 0.0008)) ** 2) * np.clip(np.einsum('ijk,ik->ij', N[j], faces), 0, 1)
    m = np.einsum('ij,ijk->ik', w, N[j]); ln = np.linalg.norm(m, axis=1); ok = ln > 1e-6
    out = n.copy(); out[ok] = m[ok] / ln[ok, None]
    return out


def make_scene(v, f):
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, np.ascontiguousarray(v[f], dtype=np.float32)); return sc


_rng = np.random.default_rng(7)
_k = np.arange(NRAYS) + 0.5
_r = np.sqrt(_k / NRAYS); _phi = _k * np.pi * (3 - np.sqrt(5))
_LOCAL = np.stack([_r * np.cos(_phi), _r * np.sin(_phi), np.sqrt(1 - _r ** 2)], axis=1)   # cosine-weighted hemisphere


def ao(scene, v, n, reach, seed_rot):
    """1 = open, 0 = hidden. Each ray darkens by how near its hit is (linear, nothing beyond `reach`)."""
    a = np.where(np.abs(n[:, 0:1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    t = np.cross(n, a); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(n, t)
    c, s = np.cos(seed_rot), np.sin(seed_rot)
    t2 = t * c[:, None] + b * s[:, None]; b2 = -t * s[:, None] + b * c[:, None]
    occ = np.zeros(len(v)); o = (v + n * EPS).astype(np.float32)
    for k in range(NRAYS):
        d = (t2 * _LOCAL[k, 0] + b2 * _LOCAL[k, 1] + n * _LOCAL[k, 2]).astype(np.float32)
        dist = scene.run(o, d, query="DISTANCE").astype(np.float64)
        occ += np.clip(1.0 - dist / reach, 0.0, 1.0)
    return 1.0 - occ / NRAYS


def smooth_on_mesh(x, f, n_v, passes=1):
    for _ in range(passes):
        s = x.copy(); c = np.ones(n_v)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            np.add.at(s, f[:, a], x[f[:, b]]); np.add.at(c, f[:, a], 1.0)
            np.add.at(s, f[:, b], x[f[:, a]]); np.add.at(c, f[:, b], 1.0)
        x = s / c
    return x


def sheet(pid):
    return pid.removesuffix('_r').removesuffix('_l') in SHEETS


def load_bones(level):
    return _load_bones_all(level)


def _load_bones_one(path, wanted=None):
    sc = trimesh.load(path, process=False)
    vs, fs, off = [], [], 0
    for name in sc.graph.nodes_geometry if wanted is None else wanted:
        tf, gname = sc.graph[name]; g = sc.geometry[gname]
        assert np.allclose(tf, np.eye(4)), 'bone nodes are expected to have no transform'
        vs.append(np.asarray(g.vertices)); fs.append(np.asarray(g.faces) + off); off += len(g.vertices)
    return np.concatenate(vs), np.concatenate(fs)


def _load_bones_all(level):
    vs, fs, off = [], [], 0
    for f in BONES:   # (config.py: the region's bone models)
        path, wanted = bone_file(f, level)
        v, fc = _load_bones_one(os.path.join(ROOT, path), wanted)
        vs.append(v); fs.append(fc + off); off += len(v)
    return np.concatenate(vs), np.concatenate(fs)


finest = np.load(os.path.join(WORK, 'geom_full.npz')) if FINE_NORMALS else None
for level in LEVELS:
    geom = np.load(os.path.join(WORK, f'geom_{level}.npz'))
    bv, bf = load_bones(level)
    parts = []
    for pid, names in PARTS:
        v = geom[pid + '__v'].astype(np.float64); f = geom[pid + '__f'].astype(np.int64)
        n, va = vertex_normals(v, f, sheet(pid))
        if FINE_NORMALS and level != 'full':
            V = finest[pid + '__v'].astype(np.float64)
            n = fine_normals(v, f, n, V, vertex_normals(V, finest[pid + '__f'].astype(np.int64), sheet(pid))[0])
        parts.append({'id': pid, 'names': names, 'v': v, 'f': f, 'n': n, 'va': va})
    allv = np.concatenate([p['v'] for p in parts] + [bv]); off = np.cumsum([0] + [len(p['v']) for p in parts])
    # (config.NO_SHADE: a thin sac wrapped round other organs is left out of the scene that shades them)
    allf = np.concatenate([p['f'] + o for p, o in zip(parts, off) if p['id'] not in NO_SHADE] + [bf + off[-1]])
    whole = make_scene(allv, allf)
    blob, meta = bytearray(), []
    def put(arr):
        o = len(blob); blob.extend(np.ascontiguousarray(arr).tobytes()); return [o, len(blob) - o]
    for p in parts:
        v, f, n, va = p['v'], p['f'], p['n'], p['va']; nv = len(v)
        rot = _rng.uniform(0, 2 * np.pi, nv)
        sn = shape_normals(v, n, va)
        own_scene = make_scene(v, f)
        x = smooth_on_mesh(ao(whole, v, n, REACH_FINE, rot), f, nv)
        w = smooth_on_mesh(ao(own_scene, v, n, REACH_FINE, rot), f, nv)
        g = smooth_on_mesh(ao(own_scene, v, n, REACH_COLOR, rot), f, nv)
        x = np.minimum(x, w)                                   # the whole scene never shows more sky than the part alone
        aux = np.stack([x, np.ones(nv), np.ones(nv), w], axis=1).clip(0, 1).astype(np.float32)
        grey = np.round((0.2 + 0.8 * g.clip(0, 1)) * 65535).astype(np.uint16)
        col = np.stack([grey, grey, grey, np.full(nv, 65535, np.uint16)], axis=1)
        for name, a in (('v', v), ('n', n), ('sn', sn), ('aux', aux)):
            assert np.isfinite(a).all(), (p['id'], name)
        meta.append({'id': p['id'], 'source_objects': p['names'], 'vertices': nv, 'triangles': int(len(f)),
                     'POSITION': put(v.astype(np.float32)), 'NORMAL': put(n.astype(np.float32)), 'COLOR_0': put(col),
                     '_SNORMAL': put(sn.astype(np.float32)), '_AUX': put(aux), 'indices': put(f.astype(np.uint32)),
                     'aux_mean': aux.mean(0).round(3).tolist()})
    open(os.path.join(WORK, f'bake_{level}.bin'), 'wb').write(blob)
    json.dump({'level': level, 'parts': meta}, open(os.path.join(WORK, f'bake_{level}.json'), 'w'))
    print(level, 'parts', len(meta), 'triangles', sum(m['triangles'] for m in meta), 'vertices', sum(m['vertices'] for m in meta))
