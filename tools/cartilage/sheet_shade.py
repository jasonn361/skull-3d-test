"""Joint-surface cartilage: what a sheet is shaded with. Run between tools/muscles/bake.py and write_glb.mjs; it changes
WORKDIR/bake_{level}.bin in two ways, because the shared bake is made for thick parts that stand free:

  1. The normals (NORMAL, and _SNORMAL averaged from it as the bake does). A sheet ends in a thin lip where its outer
     and inner face meet, and it is thinner under a meniscus or capsule that lies on the bone. The bake's normals,
     averaged over the triangles round each point, showed every triangle of the lip as a small dark or light spike
     along the border and every such place as a dent. A sheet is shaded with the bone's own normals instead (the ones
     it was raised along, geom_{level}.npz "__n"): it lies on the bone as smooth as the bone itself. Its shape is not
     changed by this, and its border is drawn in ink.
  2. The fine shadow. The bake gives every point a shadow from all that is near it (_AUX.x). A sheet of joint cartilage
     always lies against another bone, so that shadow was dark in blotches all over it, also when the other bone is
     hidden and the sheet is looked at on its own (person, 2026-12-22: "patchy"). It becomes the shadow of the part
     alone (_AUX.w).

Run: /tmp/bvenv/bin/python -I tools/cartilage/sheet_shade.py <WORKDIR>"""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

SIGMA, CUT = 0.005, 0.010      # (the reach of the averaged normals: tools/muscles/bake.py)


def shape_normals(v, n, va):
    """The normals n averaged over the points nearby that face the same way (as tools/muscles/bake.py shape_normals)."""
    pairs = cKDTree(v).query_pairs(CUT, output_type='ndarray')
    i = np.concatenate([pairs[:, 0], pairs[:, 1], np.arange(len(v))]); j = np.concatenate([pairs[:, 1], pairs[:, 0], np.arange(len(v))])
    w = np.exp(-((v[i] - v[j]) ** 2).sum(1) / (2 * SIGMA ** 2)) * (va[j] + 1e-12) * (np.einsum('ij,ij->i', n[i], n[j]) > 0)
    s = np.zeros_like(v); np.add.at(s, i, n[j] * w[:, None])
    ln = np.linalg.norm(s, axis=1); ok = ln > 1e-12
    s[ok] /= ln[ok, None]; s[~ok] = n[~ok]
    return s


def point_areas(v, f):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 6.0
    va = np.zeros(len(v)); np.add.at(va, f.ravel(), np.repeat(a, 3))
    return va


def main():
    if len(sys.argv) < 2:
        sys.exit('usage: sheet_shade.py <WORKDIR>')
    work = sys.argv[1]
    for level in ['low', 'medium', 'full']:
        jp, bp = os.path.join(work, f'bake_{level}.json'), os.path.join(work, f'bake_{level}.bin')
        meta = json.load(open(jp)); blob = bytearray(open(bp, 'rb').read())
        geom = np.load(os.path.join(work, f'geom_{level}.npz'))
        for part in meta['parts']:
            def put(name, arr):
                o, n = part[name]; raw = np.ascontiguousarray(arr.astype(np.float32)).tobytes()
                if len(raw) != n:
                    sys.exit(f"{level} {part['id']}: {name} has {n} bytes in the bake, {len(raw)} here")
                blob[o:o + n] = raw
            v, f, n = (geom[part['id'] + k].astype(t) for k, t in (('__v', np.float64), ('__f', np.int64), ('__n', np.float64)))
            put('NORMAL', n); put('_SNORMAL', shape_normals(v, n, point_areas(v, f)))
            o, k = part['_AUX']
            aux = np.frombuffer(bytes(blob[o:o + k]), dtype=np.float32).reshape(-1, 4).copy()
            aux[:, 0] = aux[:, 3]
            put('_AUX', aux)
            part['aux_mean'] = aux.mean(0).round(3).tolist()
        open(bp, 'wb').write(blob); json.dump(meta, open(jp, 'w'))
        print(level, 'parts', len(meta['parts']))


if __name__ == '__main__':
    main()
