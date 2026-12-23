"""The three detail levels of the ear bones, both sides, with the per-point data the app's shader reads.

    python3 tools/ear_bones/build_models.py     (needs numpy, scipy, trimesh, embreex, fast-simplification)

The same layout as tools/muscles/bake.py, but every reach is scaled to bones of 3 to 9 mm (the shared step averages
normals over 10 mm, more than a whole ear bone, which flattens them) and only the bones themselves cast shadow: the
app's temporal bone is solid round them, so with it as an occluder they would be black.
Also writes models/ear_bones/{ossicles_*.glb, build_report.json}."""
import json, os, struct, sys
import numpy as np, trimesh, fast_simplification
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
BONES = ('malleus', 'incus', 'stapes')
TRIS = {'full': None, 'medium': {'malleus': 1500, 'incus': 1500, 'stapes': 1300}, 'low': {'malleus': 500, 'incus': 500, 'stapes': 700}}
NRAYS, FINE, WIDE, EPS, SIGMA, CUT = 64, 0.0012, 0.004, 0.00002, 0.0004, 0.0009


def normals(v, f):
    m = trimesh.Trimesh(v, f, process=False); n = np.array(m.vertex_normals); return n / np.linalg.norm(n, axis=1)[:, None], m


def shape_normals(v, n, m):
    va = np.zeros(len(v)); [np.add.at(va, m.faces[:, k], m.area_faces / 3) for k in range(3)]
    p = cKDTree(v).query_pairs(CUT, output_type='ndarray')
    i = np.concatenate([p[:, 0], p[:, 1], np.arange(len(v))]); j = np.concatenate([p[:, 1], p[:, 0], np.arange(len(v))])
    w = np.exp(-((v[i] - v[j]) ** 2).sum(1) / (2 * SIGMA ** 2)) * va[j] * (np.einsum('ij,ij->i', n[i], n[j]) > 0)
    s = np.zeros_like(v); np.add.at(s, i, n[j] * w[:, None]); return s / np.linalg.norm(s, axis=1)[:, None]


K = np.arange(NRAYS) + .5
LOCAL = np.stack([np.sqrt(K / NRAYS) * np.cos(K * np.pi * (3 - 5 ** .5)), np.sqrt(K / NRAYS) * np.sin(K * np.pi * (3 - 5 ** .5)), np.sqrt(1 - K / NRAYS)], 1)


def scene(v, f):
    # (embree works in float32 near 1.58 m, where a step is 0.0001 mm: moved to the origin and enlarged)
    s = rtcs.EmbreeScene(); TriangleMesh(s, np.ascontiguousarray(v[f] * 1000, np.float32)); return s


def ao(sc, v, n, reach):
    a = np.where(np.abs(n[:, :1]) < .9, [[1., 0, 0]], [[0, 1., 0]]); t = np.cross(n, a); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(n, t)
    occ = np.zeros(len(v)); o = ((v + n * EPS) * 1000).astype(np.float32)
    for l in LOCAL:
        d = sc.run(o, (t * l[0] + b * l[1] + n * l[2]).astype(np.float32), query='DISTANCE').astype(float) / 1000
        occ += np.clip(1 - d / reach, 0, 1)
    return 1 - occ / NRAYS


def even(x, f):
    s, c = x.copy(), np.ones(len(x))
    for a, b in ((0, 1), (1, 2), (2, 0)):
        np.add.at(s, f[:, a], x[f[:, b]]); np.add.at(c, f[:, a], 1); np.add.at(s, f[:, b], x[f[:, a]]); np.add.at(c, f[:, b], 1)
    return s / c


def glb(path, parts):
    blob, views, accs, nodes, meshes = bytearray(), [], [], [], []
    def put(a, typ, ct, target, norm=False, mm=False):
        while len(blob) % 4: blob.append(0)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob.extend(a.tobytes())
        acc = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
        if norm: acc['normalized'] = True
        if mm: acc['min'], acc['max'] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(acc); return len(accs) - 1
    for p in parts:
        at = {'POSITION': put(p['v'], 'VEC3', 5126, 34962, mm=True), 'NORMAL': put(p['n'], 'VEC3', 5126, 34962),
              'COLOR_0': put(p['col'], 'VEC4', 5123, 34962, True), '_SNORMAL': put(p['sn'], 'VEC3', 5126, 34962), '_AUX': put(p['aux'], 'VEC4', 5126, 34962)}
        meshes.append({'name': p['id'], 'primitives': [{'attributes': at, 'mode': 4, 'material': 0, 'indices': put(p['f'].reshape(-1).astype(np.uint16), 'SCALAR', 5123, 34963)}]})
        nodes.append({'name': p['id'], 'mesh': len(meshes) - 1, 'extras': {'part_id': p['id']}})
    while len(blob) % 4: blob.append(0)
    j = {'asset': {'version': '2.0', 'generator': 'tools/ear_bones', 'copyright': 'From the OpenEar library (Sieber et al. 2019, doi:10.5281/zenodo.1473724), CC BY 4.0. Placed, simplified, mirrored.'},
         'scene': 0, 'scenes': [{'name': 'ear_bones', 'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
         'materials': [{'name': 'bone', 'pbrMetallicRoughness': {'baseColorFactor': [.89, .7, .51, 1], 'metallicFactor': 0, 'roughnessFactor': .8}, 'doubleSided': True}],
         'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(path, 'wb') as h:
        h.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(blob)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


d = np.load(os.path.join(HERE, 'data', 'ossicles.npz'))
out = os.path.join(ROOT, 'models', 'ear_bones'); os.makedirs(out, exist_ok=True)
box = lambda v: {'min': [round(float(x), 6) for x in v.min(0)], 'max': [round(float(x), 6) for x in v.max(0)]}
rep = {'source': 'OpenEar library, specimen ZETA (Sieber et al. 2019, doi:10.5281/zenodo.1473724), CC BY 4.0', 'levels': {}, 'parts': []}
info = {}
for lv, tris in TRIS.items():
    geo = {}
    for b in BONES:
        v, f = d[b + '__v'].astype(float), d[b + '__f']
        if tris:
            c = v.mean(0); vv, f = fast_simplification.simplify(((v - c) * 1000).astype(np.float32), f, target_count=tris[b], agg=7); v = vv / 1000. + c
            m = trimesh.Trimesh(v, f, process=False); assert m.is_watertight, (b, lv)
        geo[b] = (v, f)
    allv = np.concatenate([geo[b][0] for b in BONES]); org = allv.mean(0)
    off = np.cumsum([0] + [len(geo[b][0]) for b in BONES]); whole = scene(allv - org, np.concatenate([geo[b][1] + o for b, o in zip(BONES, off)]))
    parts = []
    for b in BONES:
        v, f = geo[b]; n, m = normals(v - org, f); assert m.volume > 0
        own = scene(v - org, f); w = even(ao(own, v - org, n, FINE), f); x = np.minimum(even(ao(whole, v - org, n, FINE), f), w); g = even(ao(own, v - org, n, WIDE), f)
        sn = shape_normals(v - org, n, m); one = np.ones(len(v)); q = np.round((.2 + .8 * g.clip(0, 1)) * 65535).astype(np.uint16)
        for s in ('r', 'l'):
            k = np.array([1. if s == 'r' else -1., 1, 1])
            parts.append({'id': f'{b}_{s}', 'v': (v * k).astype(np.float32), 'n': (n * k).astype(np.float32), 'sn': (sn * k).astype(np.float32),
                          'f': f if s == 'r' else f[:, ::-1], 'col': np.stack([q, q, q, np.full(len(v), 65535, np.uint16)], 1), 'aux': np.stack([x, one, one, w], 1).clip(0, 1).astype(np.float32)})
    p = f'models/ear_bones/ossicles_{lv}.glb'; glb(os.path.join(ROOT, p), parts)
    av = np.concatenate([q['v'] for q in parts])
    rep['levels'][lv] = {'file': p, 'triangles': sum(len(q['f']) for q in parts), 'vertices': len(av), 'bytes': os.path.getsize(os.path.join(ROOT, p)), 'bbox': box(av)}
    for q in parts:
        e = info.setdefault(q['id'], {'id': q['id'], 'source_objects': [{'malleus': '03_Malleus', 'incus': '04_Incus', 'stapes': '05_Stapes'}[q['id'][:-2]]], 'triangles': {}, 'vertices': {}})
        e['triangles'][lv], e['vertices'][lv] = len(q['f']), len(q['v'])
        if lv == 'full': e['bbox'] = box(q['v']); e['center'] = [round((a + c) / 2, 6) for a, c in zip(e['bbox']['min'], e['bbox']['max'])]
rep['levels'] = {k: rep['levels'][k] for k in ('low', 'medium', 'full')}; rep['parts'] = list(info.values())
rep['vertex_data'] = {'POSITION': 'vec3 f32', 'NORMAL': 'vec3 f32 smooth', 'COLOR_0': 'vec4 u16 normalized, grey AO of the part alone (reach 4 mm), 0.2..1',
                      '_SNORMAL': 'vec3 f32, normals averaged over 0.9 mm on the same part', '_AUX': 'vec4 f32: x fine AO vs the three ear bones (reach 1.2 mm), y 1, z 1, w fine AO of the part alone'}
json.dump(rep, open(os.path.join(out, 'build_report.json'), 'w'), indent=1)
print(rep['levels'])
