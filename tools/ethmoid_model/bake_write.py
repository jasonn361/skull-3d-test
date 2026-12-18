"""Detailed ethmoid, step 2: put the new ethmoid into models/skull_{low,medium,full}.glb.
In:  WORK/levels.npz (make_levels.py); the current skull files (every other part is kept byte for byte, except _AUX.z,
     see below). Out: the three plain skull files (the packed .mo.glb twins are made from them by make_mo.mjs).
Per-vertex data of the new ethmoid, as the skull's own (js/cel-material.js, manifest "vertex_data"):
  NORMAL    angle-weighted smooth normal
  _SNORMAL  normals averaged with a Gaussian (sigma 5 mm, cut 10 mm; only neighbours facing the same way)
  _AUX.x    fine shadow vs the whole skull, _AUX.y cavity shadow (long reach): ray-cast, then mapped onto the scale of
            the skull's own baked values by a straight-line fit over every other bone of the same level
  _AUX.z    distance to the nearest other part / 6 mm, clipped to 1 (exact formula of the skull files, checked to 4e-5)
  _AUX.w    fine shadow of the ethmoid alone
  COLOR_0   grey = 0.2 + 0.8 x AO of the part alone (reach 40 mm), uint16 normalized
_AUX.z of every OTHER part is recomputed too (its distance to the nearest other part changed where the ethmoid did),
so the thin suture lines follow the new contacts.
Run: python3 -I tools/ethmoid_model/bake_write.py [WORK]        (needs numpy, scipy, trimesh, embreex)"""
import sys, os, json, struct
import numpy as np, trimesh
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'baked_lines'))
from glbio import read_glb  # noqa
WORK = sys.argv[1] if len(sys.argv) > 1 else '/tmp/eb'
PART = 'ethmoid_bone'
NRAYS = 96
OLD = {}   # the replaced ethmoid's vertices per level (WORK/old_ethmoid_<level>.npy, saved on the first run)
rng = np.random.default_rng(7)
_k = np.arange(NRAYS) + 0.5; _r = np.sqrt(_k / NRAYS); _phi = _k * np.pi * (3 - np.sqrt(5))
LOCAL = np.stack([_r * np.cos(_phi), _r * np.sin(_phi), np.sqrt(1 - _r ** 2)], axis=1)


def vertex_normals(v, f):
    e0 = v[f[:, 1]] - v[f[:, 0]]; e1 = v[f[:, 2]] - v[f[:, 1]]; e2 = v[f[:, 0]] - v[f[:, 2]]
    fn = np.cross(e0, -e2); fa = np.linalg.norm(fn, axis=1); fnu = fn / np.maximum(fa, 1e-20)[:, None]
    def ang(a, b):
        c = np.einsum('ij,ij->i', a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        return np.arccos(np.clip(c, -1, 1))
    w = np.stack([ang(e0, -e2), ang(e1, -e0), ang(e2, -e1)], axis=1)
    n = np.zeros_like(v); va = np.zeros(len(v))
    for k in range(3):
        np.add.at(n, f[:, k], fnu * w[:, k:k + 1]); np.add.at(va, f[:, k], fa / 6.0)
    ln = np.linalg.norm(n, axis=1); bad = ln < 1e-12
    n[~bad] /= ln[~bad, None]; n[bad] = [0, 1, 0]
    return n, va


def shape_normals(v, n, va, sigma=0.005, cut=0.010, most=6000):
    """Gaussian average of the normals over the part; on a dense mesh the neighbours are drawn from an even
    subsample of at most `most` vertices (their areas scaled up), in chunks, so memory stays small"""
    step = max(1, len(v) // most)
    sv, sn, sa = v[::step], n[::step], va[::step] * step
    tree = cKDTree(sv); out = np.zeros_like(v)
    for c in range(0, len(v), 4000):
        pv, pn = v[c:c + 4000], n[c:c + 4000]
        for i, nb in enumerate(tree.query_ball_point(pv, cut)):
            nb = np.asarray(nb, int)
            d2 = ((sv[nb] - pv[i]) ** 2).sum(1)
            w = np.exp(-d2 / (2 * sigma ** 2)) * sa[nb] * ((sn[nb] @ pn[i]) > 0)
            out[c + i] = (sn[nb] * w[:, None]).sum(0) + pn[i] * 1e-12
    ln = np.linalg.norm(out, axis=1); bad = ln < 1e-12
    out[~bad] /= ln[~bad, None]; out[bad] = n[bad]
    return out


def scene(v, f):
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, np.ascontiguousarray(v[f], dtype=np.float32)); return sc


def ao(sc, v, n, reach, hit=False):
    a = np.where(np.abs(n[:, 0:1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    t = np.cross(n, a); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(n, t)
    rot = rng.uniform(0, 2 * np.pi, len(v)); c, s = np.cos(rot), np.sin(rot)
    t2 = t * c[:, None] + b * s[:, None]; b2 = -t * s[:, None] + b * c[:, None]
    occ = np.zeros(len(v)); o = (v + n * 0.0003).astype(np.float32)
    for k in range(NRAYS):
        d = (t2 * LOCAL[k, 0] + b2 * LOCAL[k, 1] + n * LOCAL[k, 2]).astype(np.float32)
        dist = sc.run(o, d, query="DISTANCE").astype(np.float64)
        occ += (dist < reach) if hit else np.clip(1.0 - dist / reach, 0.0, 1.0)
    return 1.0 - occ / NRAYS


def smooth_on_mesh(x, f, nv):
    s = x.copy(); c = np.ones(nv)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        np.add.at(s, f[:, a], x[f[:, b]]); np.add.at(c, f[:, a], 1.0)
        np.add.at(s, f[:, b], x[f[:, a]]); np.add.at(c, f[:, b], 1.0)
    return s / c


def write_like(path, j0, parts):
    """write the skull file again with the original's nodes, meshes, materials, scene and attribute order"""
    binc = bytearray(); bvs = []; accs = []; meshes = []
    def add(arr, typ, comp, target, minmax=False, norm=False):
        arr = np.ascontiguousarray(arr)
        while len(binc) % 4: binc.append(0)
        o = len(binc); binc.extend(arr.tobytes())
        bvs.append({'buffer': 0, 'byteOffset': o, 'byteLength': arr.nbytes, 'target': target})
        a = {'bufferView': len(bvs) - 1, 'componentType': comp, 'count': int(arr.shape[0]), 'type': typ}
        if norm: a['normalized'] = True
        if minmax: a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
        accs.append(a); return len(accs) - 1
    for m in j0['meshes']:
        pr = m['primitives'][0]; d = parts[m['name']]
        at = {}
        for sem in pr['attributes']:
            if sem == 'POSITION': at[sem] = add(d[sem].astype(np.float32), 'VEC3', 5126, 34962, True)
            elif sem in ('NORMAL', '_SNORMAL'): at[sem] = add(d[sem].astype(np.float32), 'VEC3', 5126, 34962)
            elif sem == 'COLOR_0': at[sem] = add(d[sem].astype(np.uint16), 'VEC4', 5123, 34962, norm=True)
            elif sem == '_AUX': at[sem] = add(d[sem].astype(np.float32), 'VEC4', 5126, 34962)
            else: raise SystemExit('unknown attribute ' + sem)
        big = len(d['POSITION']) > 65535
        ii = add(d['indices'].astype(np.uint32 if big else np.uint16), 'SCALAR', 5125 if big else 5123, 34963)
        p2 = {k: v for k, v in pr.items() if k not in ('attributes', 'indices')}
        meshes.append({**{k: v for k, v in m.items() if k != 'primitives'}, 'primitives': [{'attributes': at, 'indices': ii, **p2}]})
    while len(binc) % 4: binc.append(0)
    j = {**{k: v for k, v in j0.items() if k not in ('meshes', 'accessors', 'bufferViews', 'buffers')},
         'meshes': meshes, 'accessors': accs, 'bufferViews': bvs, 'buffers': [{'byteLength': len(binc)}]}
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binc)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binc), 0x004E4942)); f.write(bytes(binc))


def main():
    L = np.load(f'{WORK}/levels.npz')
    report = {}
    for lv in ('low', 'medium', 'full'):
        path = os.path.join(ROOT, f'models/skull_{lv}.glb')
        j0, P = read_glb(path)
        v = L[lv + '_v'].astype(np.float64); f = L[lv + '_f'].astype(np.int64); nv = len(v)
        n, va = vertex_normals(v, f)
        e = {'POSITION': v, 'NORMAL': n, 'indices': f.ravel()}
        e['_SNORMAL'] = shape_normals(v, n, va)
        others = [k for k in P if k != PART]
        ov, of, off = [], [], 0
        for k in others:
            ov.append(P[k]['POSITION'].astype(np.float64)); of.append(P[k]['indices'].reshape(-1, 3).astype(np.int64) + off); off += len(P[k]['POSITION'])
        OV, OF = np.vstack(ov), np.vstack(of)
        whole = scene(np.vstack([OV, v]), np.vstack([OF, f + len(OV)]))
        own = scene(v, f)
        # straight-line maps from the ray-cast values onto the skull's own baked x and y (fit on the other bones)
        samp = {k: np.arange(0, len(P[k]['POSITION']), 5) for k in others if not k.startswith('tooth')}
        sv = np.vstack([P[k]['POSITION'][i] for k, i in samp.items()]).astype(np.float64)
        sn = np.vstack([P[k]['NORMAL'][i] for k, i in samp.items()]).astype(np.float64); sn /= np.linalg.norm(sn, axis=1)[:, None]
        sx = np.concatenate([P[k]['_AUX'][i, 0] for k, i in samp.items()]); sy = np.concatenate([P[k]['_AUX'][i, 1] for k, i in samp.items()])
        fx = np.polyfit(ao(whole, sv, sn, 0.010), sx, 1); fy = np.polyfit(ao(whole, sv, sn, 0.100, hit=True), sy, 1)
        x = np.polyval(fx, smooth_on_mesh(ao(whole, v, n, 0.010), f, nv)).clip(0, 1)
        y = np.polyval(fy, smooth_on_mesh(ao(whole, v, n, 0.100, hit=True), f, nv)).clip(0, 1)
        w = smooth_on_mesh(ao(own, v, n, 0.010), f, nv).clip(0, 1)
        g = smooth_on_mesh(ao(own, v, n, 0.040), f, nv).clip(0, 1)
        x = np.minimum(x, w)
        grey = np.round((0.2 + 0.8 * g) * 65535).astype(np.uint16)
        e['COLOR_0'] = np.stack([grey, grey, grey, np.full(nv, 65535, np.uint16)], axis=1)
        P[PART] = e
        # _AUX.z (suture lines) for every part, the ethmoid included: distance to the nearest other part / 6 mm
        meshes = {k: trimesh.Trimesh(P[k]['POSITION'], P[k]['indices'].reshape(-1, 3), process=False) for k in P}
        allv = np.vstack([P[k]['POSITION'] for k in P]); owner = np.concatenate([[i] * len(P[k]['POSITION']) for i, k in enumerate(P)])
        newz = {}
        for i, k in enumerate(P):
            pv = np.asarray(P[k]['POSITION'], np.float64)
            # only parts with a vertex within 6 mm of the old or new ethmoid can change; others keep their values
            if k != PART:
                near = lambda pts: np.isfinite(cKDTree(pts).query(pv, distance_upper_bound=0.0065)[0]).any()
                if not near(v) and not near(OLD[lv]):
                    continue
            om = trimesh.util.concatenate([meshes[q] for q in P if q != k])
            d = np.concatenate([trimesh.proximity.closest_point(om, pv[c:c + 1500])[1] for c in range(0, len(pv), 1500)])
            newz[k] = np.clip(d / 0.006, 0, 1)
        aux = np.stack([x, y, newz[PART], w], axis=1).astype(np.float32)
        P[PART]['_AUX'] = aux
        changed = []
        for k, z in newz.items():
            if k == PART: continue
            a = P[k]['_AUX'].copy(); dz = np.abs(a[:, 2] - z).max(); a[:, 2] = z; P[k]['_AUX'] = a
            if dz > 1e-3: changed.append(k)
        write_like(path, j0, P)
        report[lv] = {'triangles': int(len(f)), 'vertices': int(nv), 'x_fit': fx.round(3).tolist(), 'y_fit': fy.round(3).tolist(),
                      'aux_mean': aux.mean(0).round(3).tolist(), 'suture_values_changed_on': changed}
        print(lv, json.dumps(report[lv]))
    json.dump(report, open(os.path.join(WORK, 'bake_report.json'), 'w'), indent=1)


if __name__ == '__main__':
    # the old ethmoid's vertices per level (its neighbours' suture values change where it was, too)
    old = {}
    for lv in ('low', 'medium', 'full'):
        p = os.path.join(WORK, f'old_ethmoid_{lv}.npy')
        if not os.path.exists(p):
            np.save(p, read_glb(os.path.join(ROOT, f'models/skull_{lv}.glb'))[1][PART]['POSITION'])
        old[lv] = np.load(p)
    OLD.update(old)
    main()
