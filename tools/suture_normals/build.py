"""The shape normal of the skull vault beside its sutures, without the side walls of the suture.

The vault's bones meet in serrated edges. A point on such an edge belongs to the outer (or inner) table and to the thin
side wall of the suture at once, so its ordinary normal leans sideways, and so does the average made from it
(_SNORMAL). The triangles of the vault are up to 15 mm long there: under smooth shading each leaning corner drew a light
or dark streak away from the suture, like a pucker in cloth. Here _SNORMAL is averaged again, for the points within
10 mm of an edge point, from clean directions:
  - an edge point (closer than 6 mm to another part: _AUX.z < 1; the two parietals leave each other out of _AUX.z,
    so their distance to each other is measured here) counts with the direction of the outer or inner table there: its
    largest face that looks away from or towards the braincase (the largest of all where none does), and those within
    about 41 degrees of it. The faces of the side wall drop out;
  - every other point with its ordinary normal;
  - the same Gaussian as the skull files' own (sigma 5 mm, cut 10 mm), over neighbours that face the same way.
Only _SNORMAL of the four bones of the vault changes (js/sections.js VAULT); every other byte of the files stays.
Used by js/cel-material.js (uSutN). Safe to run again: the result depends on positions, triangles, NORMAL and _AUX only.

Run: python3 -I tools/suture_normals/build.py        (needs numpy, scipy)
then node tools/ethmoid_model/make_mo.mjs            (the packed twins of the three files)"""
import os, json, struct
import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BONES = ('frontal_bone', 'occipital_bone', 'parietal_bone_l', 'parietal_bone_r')
PAIR = {'parietal_bone_l': 'parietal_bone_r', 'parietal_bone_r': 'parietal_bone_l'}
EDGE = 0.006                     # metres: closer than this to another part, a point counts as being on an edge
SIGMA, CUT = 0.005, 0.010        # metres, as the skull files' own average
SAME, NEAR = 0.75, 0.3           # cosines: faces that count with the largest one; neighbours that face the same way
BRAIN = np.array([0, 1.625, -0.025])         # the middle of the braincase, as in js/cel-material.js
TABLE = 0.6                      # cosine: a face that looks this much away from or towards it belongs to a table
TYPES = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
SIZE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1), 1e-20)[:, None]


def clean_directions(v, n, f, edge):
    """each point's direction without the side walls of a suture, and its share of the surface"""
    # points at the same place (split where the shading breaks) share their faces
    _, w = np.unique(np.round(v * 1e6).astype(np.int64), axis=0, return_inverse=True)
    w = w.reshape(-1)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    size = np.linalg.norm(c, axis=1)
    share = np.zeros(len(v))
    for k in range(3):
        np.add.at(share, f[:, k], size / 6.0)
    def faces_of(corner, count):
        order = np.argsort(corner, kind='stable')
        start = np.searchsorted(corner[order], np.arange(count + 1))
        face = np.repeat(np.arange(len(f)), 3)[order]
        return lambda i: face[start[i]:start[i + 1]]
    own, here = faces_of(f.ravel(), len(v)), faces_of(w[f.ravel()], int(w.max()) + 1)
    out = unit(n.copy())
    for i in edge:
        t = own(i)
        t = t[size[t] > 0]
        if not len(t):
            continue
        # the largest face with this very point as a corner that belongs to a table of the vault, and those at the same
        # place that look the same way
        r = v[i] - BRAIN
        table = t[np.abs(c[t] @ r) > TABLE * size[t] * np.linalg.norm(r)]
        t = table if len(table) else t
        best = t[np.argmax(size[t])]
        t = np.unique(here(w[i]))
        d = c[t[(c[t] @ c[best]) > SAME * size[t] * size[best]]].sum(0)
        out[i] = d / np.linalg.norm(d)
    return out, share


def shape_normals(v, d, share, at):
    tree = cKDTree(v)
    out = np.zeros((len(at), 3))
    for k, nb in enumerate(tree.query_ball_point(v[at], CUT)):
        nb = np.asarray(nb, int)
        i = at[k]
        w = np.exp(-((v[nb] - v[i]) ** 2).sum(1) / (2 * SIGMA ** 2)) * share[nb] * ((d[nb] @ d[i]) > NEAR)
        out[k] = (d[nb] * w[:, None]).sum(0) + d[i] * 1e-12
    return unit(out)


def main():
    for level in ('low', 'medium', 'full'):
        path = os.path.join(ROOT, 'models', f'skull_{level}.glb')
        b = bytearray(open(path, 'rb').read())
        size = struct.unpack('<I', b[12:16])[0]
        j = json.loads(bytes(b[20:20 + size]))
        base = 28 + size

        def view(i):
            a = j['accessors'][i]
            bv = j['bufferViews'][a['bufferView']]
            c = SIZE[a['type']]
            o = base + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            assert bv.get('byteStride') in (None, c * np.dtype(TYPES[a['componentType']]).itemsize)
            x = np.frombuffer(b, TYPES[a['componentType']], count=a['count'] * c, offset=o)
            return x.reshape(-1, c) if c > 1 else x

        parts = {}
        for node in j['nodes']:
            part = (node.get('extras') or {}).get('part_id', node.get('name'))
            if part in BONES and 'mesh' in node:
                parts[part] = j['meshes'][node['mesh']]['primitives'][0]
        for part, pr in parts.items():
            at = pr['attributes']
            v = view(at['POSITION']).astype(np.float64)
            n = view(at['NORMAL']).astype(np.float64)
            f = view(pr['indices']).astype(np.int64).reshape(-1, 3)
            on_edge = view(at['_AUX'])[:, 2] < 0.999
            if part in PAIR:
                on_edge |= cKDTree(view(parts[PAIR[part]]['attributes']['POSITION'])).query(v)[0] < EDGE
            edge = np.nonzero(on_edge)[0]
            d, share = clean_directions(v, n, f, edge)
            near = np.unique(np.concatenate([np.asarray(x, int) for x in cKDTree(v).query_ball_point(v[edge], CUT)]))
            new = shape_normals(v, d, share, near)
            old = view(at['_SNORMAL'])
            turn = np.degrees(np.arccos(np.clip((unit(old[near].astype(np.float64)) * new).sum(1), -1, 1)))
            assert np.isfinite(new).all()
            old[near] = new.astype(np.float32)          # in place: old is a view of b
            print(f'{level:6s} {part:16s} {len(v):6d} points, {len(edge):5d} on an edge, {len(near):5d} averaged again, '
                  f'turned by {turn.mean():.1f} degrees on average, {np.percentile(turn, 95):.0f} at most for 95 %')
        with open(path, 'wb') as out:
            out.write(b)


main()
