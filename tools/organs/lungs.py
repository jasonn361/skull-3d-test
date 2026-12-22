"""Step 6: the five lung lobes, fitted into the room they have in this body.

Z-Anatomy's lobes are open surfaces that touch or dip into nearly everything round them (up to 5 mm into where
the pericardium lies, 4 mm into the descending aorta's tube, 3.5 mm into a vertebral body, 2 mm into the
diaphragm, 1 to 2 mm into ribs and chest muscles) and leave no room for the pleura. Moving their points one by
one does not settle them: a lung's thin borders lie in narrowing slits (between the diaphragm and the chest wall,
between the pericardium and the breastbone) where a point pushed off one side lands in the other.

So each lobe is rebuilt as a closed solid, cut exactly to its room:
1. its inside is read from the source surface (generalized winding number, exact distance near the surface);
2. it keeps CLEAR from every firm neighbour (neighbours.py: pericardium, chest wall, diaphragm, vertebrae,
   oesophagus, trachea, nerves, the vessels that do not enter a lung), the edge of each cut rounded over ROUND:
   where it had room it keeps its own surface, where it had none it is moulded on what lies there, as a lung is;
3. two lobes of one lung keep FISSURE between them (where the source lets them overlap, each keeps its half);
4. leaves thinner than THIN are dropped (a border ends where its slit gets too narrow for it);
5. the surface is meshed and brought down to about KEEP triangles.

The segment patches (Z-Anatomy paints each bronchopulmonary segment as a material on the lobe) are carried over:
every new triangle takes the material of the nearest source triangle that faces the same way, and the triangles a
patch border runs through are split along it, so the borders stay clean lines.

Run: /tmp/bvenv/bin/python -I tools/organs/lungs.py [WORK]
Out: WORK/lungs.npz (<lobe>__v, __f, __m: the material slot of each triangle), WORK/lungs_report.json"""
import sys, os, json, time
import numpy as np
import igl
import trimesh
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from neighbours import chest  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, safe, LOBES  # noqa: E402

H = 0.0006                # grid step
CLEAR = 0.0016            # a lung's distance from a firm neighbour (the pleura lies between: pleura.py)
ROUND = 0.0010            # rounding of the edge where a lobe starts to give way to a neighbour
FISSURE = 0.0003          # the gap between two lobes of one lung
THIN = 0.0012             # leaves thinner than this are dropped
DEPTH = 0.010             # how deep inside a lobe the neighbours are looked for
KEEP = 10000              # triangles per lobe before its patch borders are cut in
LABEL_TURN = 0.003        # a source triangle facing the other way counts as this much further off (patches)
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def join(a, b, k):
    """the larger of two fields (a cut), the edge where they meet rounded over k"""
    return sdf.join(a, b, k, 1)


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for c in range(3):
        np.add.at(n, f[:, c], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]


def patches_of(v, f, mi):
    """(points, unit normals) -> the material slot of the nearest source triangle that faces the same way"""
    w = np.array([[1, 1, 1], [3, 1, 1], [1, 3, 1], [1, 1, 3], [8, 1, 1], [1, 8, 1], [1, 1, 8], [98, 1, 1], [1, 98, 1], [1, 1, 98],
                  [9, 9, 2], [9, 2, 9], [2, 9, 9], [99, 99, 2], [99, 2, 99], [2, 99, 99]], dtype=np.float64)
    w /= w.sum(1)[:, None]
    tri = v[f]
    pts = np.einsum('sc,fcx->fsx', w, tri).reshape(-1, 3)
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
    tree = cKDTree(np.c_[pts, LABEL_TURN * np.repeat(fn, len(w), axis=0)])
    lab = np.repeat(mi, len(w))
    return lambda p, n: lab[tree.query(np.c_[p, LABEL_TURN * n], workers=-1)[1]]


def cut_in(v, f, label):
    """Split the triangles a patch border runs through along it. label(points, normals) -> patch.
    Returns (vertices, faces, the patch of each face)."""
    vn = vertex_normals(v, f)
    lv = label(v, vn)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    e = np.unique(e, axis=0)
    e = e[lv[e[:, 0]] != lv[e[:, 1]]]
    lo = np.zeros(len(e)); hi = np.ones(len(e))
    for _ in range(12):                                     # where along the edge the patch changes
        mid = (lo + hi) / 2
        p = v[e[:, 0]] + mid[:, None] * (v[e[:, 1]] - v[e[:, 0]])
        n = vn[e[:, 0]] + mid[:, None] * (vn[e[:, 1]] - vn[e[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
        same = label(p, n) == lv[e[:, 0]]
        lo = np.where(same, mid, lo); hi = np.where(same, hi, mid)
    t = np.clip((lo + hi) / 2, 0.2, 0.8)                    # (never so near a corner that a sliver is left)
    new_v = v[e[:, 0]] + t[:, None] * (v[e[:, 1]] - v[e[:, 0]])
    at = {(int(a), int(b)): len(v) + i for i, (a, b) in enumerate(e)}
    mid_of = lambda a, b: at[(min(a, b), max(a, b))]        # noqa: E731
    out_v = [v, new_v]; out_f, out_m = [], []
    extra = len(v) + len(new_v)
    centres = []
    for a, b, c in f.tolist():
        la, lb, lc = lv[a], lv[b], lv[c]
        if la == lb == lc:
            out_f.append((a, b, c)); out_m.append(la)
        elif la != lb and lb != lc and la != lc:              # three patches meet: six triangles round the middle
            g = extra + len(centres); centres.append((v[a] + v[b] + v[c]) / 3)
            ab, bc, ca = mid_of(a, b), mid_of(b, c), mid_of(c, a)
            out_f += [(a, ab, g), (ab, b, g), (b, bc, g), (bc, c, g), (c, ca, g), (ca, a, g)]
            out_m += [la, lb, lb, lc, lc, la]
        else:                                                 # one corner in another patch than the other two
            if lb == lc:
                x, y, z = a, b, c
            elif la == lc:
                x, y, z = b, c, a
            else:
                x, y, z = c, a, b
            p, q = mid_of(x, y), mid_of(z, x)
            out_f += [(x, p, q), (p, y, z), (p, z, q)]
            out_m += [lv[x], lv[y], lv[y]]
    if centres:
        out_v.append(np.asarray(centres))
    return np.vstack(out_v), np.asarray(out_f, dtype=np.int64), np.asarray(out_m, dtype=np.int32)


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    firm = chest(WORK, log=log)
    src = {n: load_src(n, WORK) for n in LOBES}
    src = {n: (np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64), np.asarray(mi)) for n, (v, f, mi) in src.items()}
    r_open = max(int(round(THIN / 2 / H)), 1)
    zz = np.arange(-r_open, r_open + 1)
    ball = (zz[:, None, None] ** 2 + zz[None, :, None] ** 2 + zz[None, None, :] ** 2) <= r_open ** 2
    out, report = {}, {'grid_step_mm': H * 1000, 'clear_mm': CLEAR * 1000, 'vessels_counted': firm.vessels, 'lobes': {}}
    for name, (v, f, mi) in src.items():
        grid = sdf.Grid(v.min(0), v.max(0), H, pad=0.003)
        phi, inside = sdf.solid_field(grid, v, f, r=4)
        deep = ndimage.distance_transform_edt(inside, sampling=H).astype(np.float32)
        phi = np.where(inside & (deep > 4 * H), -deep, phi).astype(np.float32)             # (the depth, beyond the exact band)
        field = phi.copy()
        side = name.split(' of ')[1]
        for other, (ov, of_, _) in src.items():                                              # the fissures
            if other != name and other.split(' of ')[1] == side:
                o = sdf.solid_field(grid, ov, of_, far=1.0, r=4, local=True)[0]
                field = join(field, (phi - o) / 2 + FISSURE / 2, 0.0003)
        near = (phi < 2 * H) & (deep < DEPTH)
        d = grid.eval(firm.signed, where=near, fill=1.0)
        field = np.where(near, join(field, CLEAR - d, ROUND), field).astype(np.float32)
        keep = ndimage.binary_opening(field < 0, ball)
        field[(field < 0) & ~keep] = H
        field = ndimage.gaussian_filter(np.clip(field, -3 * H, 3 * H), 0.7)
        mv, mf = sdf.mesh(field, grid)
        mv, mf, vols = sdf.keep_big(mv, mf, min_share=0.5)
        full = trimesh.Trimesh(mv, mf, process=False)
        mv, mf = decimate(mv, mf, KEEP)
        nv, nf, nm = cut_in(mv, mf, patches_of(v, f, mi))
        tm = trimesh.Trimesh(nv, nf, process=False)
        # how it sits
        P = np.concatenate([nv, nv[nf].mean(1)])
        S, _, G = firm.at(P)
        gone = np.sqrt(np.maximum(igl.point_mesh_squared_distance(np.ascontiguousarray(v), np.ascontiguousarray(nv), np.ascontiguousarray(nf))[0], 0))
        rep = {'triangles': int(len(nf)), 'watertight': bool(tm.is_watertight), 'pieces_dropped': int((vols < 0.5 * vols.max()).sum()),
               'volume_cm3': round(abs(full.volume) * 1e6, 1), 'source_triangles': int(len(f)),
               'nearest_neighbour_mm': round(float(S.min()) * 1000, 2), 'places_nearer_than_1mm': int((S < 0.001).sum()),
               'nearest_by_group_mm': {firm.groups[g]: round(float(S[G == g].min()) * 1000, 2) for g in np.unique(G) if S[G == g].min() < 0.004},
               'source_points_cut_away_by_more_than_mm': {str(k): int((gone > k / 1000).sum()) for k in (1, 2, 4, 8)},
               'most_cut_away_mm': round(float(gone.max()) * 1000, 2), 'patches': np.bincount(nm, minlength=int(mi.max()) + 1).tolist(),
               'source_patches': np.bincount(mi).tolist()}
        report['lobes'][name] = rep
        out[safe(name) + '__v'] = nv; out[safe(name) + '__f'] = nf.astype(np.int32); out[safe(name) + '__m'] = nm
        log(name, json.dumps(rep))
    np.savez_compressed(os.path.join(WORK, 'lungs.npz'), **out)
    json.dump(report, open(os.path.join(WORK, 'lungs_report.json'), 'w'), indent=1)
