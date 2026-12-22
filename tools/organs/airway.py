"""Step 3: the airway below the larynx as closed, hollow pieces: the trachea (its neck part and its chest part),
the right and left main bronchus and the five lobar bronchi, each lobar bronchus with its segmental branches.

Geometry: BodyParts3D's trachea and bronchial tree (the real, branching tree of this body; Z-Anatomy keeps the
trachea but redrew the bronchi as plain tubes). Names: Z-Anatomy's bronchus curves, one object per named bronchus
down to the segmental bronchi (sources.BRONCHI). Every point of the tree's surface takes the name of the
Z-Anatomy tube it lies on; the finer twigs beyond Z-Anatomy's tubes take the name of the branch they grow from
(the nearest named point along the surface, not through the air).

The three BodyParts3D bodies (trachea, right tree, left tree) are joined, given a wall WALL thick (the tubes are
solid in the source; a lumen appears wherever a tube is wider than twice the wall) and cut into the named pieces
with a smooth boundary (sdf.py). The trachea starts under the cricotracheal ligament and is cut by the superior
thoracic aperture into its neck and chest part (borders.py).

Run: /tmp/bvenv/bin/python -I tools/organs/airway.py [WORK]
Out: WORK/airway.npz (<piece>__v, <piece>__f), WORK/airway_names.npz (the tree's surface with the Z-Anatomy
     object of every face, for the landmark step), WORK/airway_report.json"""
import sys, os, json, time
import numpy as np
import trimesh
from scipy import ndimage, sparse
from scipy.sparse import csgraph
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf  # noqa: E402
import borders  # noqa: E402
from sources import BRONCHI, BP, WORK as WORK_DEFAULT, load_bp  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
H = float(os.environ.get('AIRWAY_STEP', 0.0003))
WALL = 0.0015
SMOOTH = 0.0010
PARTS = ['trachea', 'right_main', 'right_superior', 'right_middle', 'right_inferior', 'left_main', 'left_superior', 'left_inferior']
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


solids = sdf.bodies(*load_bp(BP['trachea'])) + sdf.bodies(*load_bp(BP['bronchus']))
log('bodies', [len(f) for _, f in solids])

# the faces where two bodies lie against each other are inside the joined airway: not part of its surface
ext = []
for i, (v, f) in enumerate(solids):
    c = v[f].mean(1)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
    inner = np.zeros(len(f), dtype=bool)
    for j, (w, g) in enumerate(solids):
        if j != i:
            box = np.all((c > w.min(0) - 0.001) & (c < w.max(0) + 0.001), 1)
            if box.any():
                inner[np.flatnonzero(box)] |= (sdf.winding(w, g)(c[box] - 0.0002 * n[box]) > 0.5) & (sdf.distance(w, g)(c[box]) < 0.0006)
    ext.append(~inner)
V = np.concatenate([v for v, _ in solids]); off = np.cumsum([0] + [len(v) for v, _ in solids])
F = np.concatenate([f[e] + off[i] for i, ((_, f), e) in enumerate(zip(solids, ext))])
log('surface triangles', len(F), 'inner faces dropped', int(sum((~e).sum() for e in ext)))

# --- names -------------------------------------------------------------------------------------------------------
curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
TOP = borders.trachea_top()
carina = np.array(curves['Right main bronchus']['lines'][0][-1][:3])
tv = solids[0][0]
line = []
for y in np.arange(TOP + 0.004, carina[1] + 0.004, -0.002):
    m = np.abs(tv[:, 1] - y) < 0.002
    if m.sum() > 8:
        p = tv[m]
        line.append([(p[:, 0].min() + p[:, 0].max()) / 2, y, (p[:, 2].min() + p[:, 2].max()) / 2, p[:, 0].max() - p[:, 0].min()])
line.append([*carina, line[-1][3]])
OBJECTS = [('Trachea', 'trachea', None)] + list(BRONCHI)
samples, s_obj, s_rad = [], [], []
for k, (name, part, num) in enumerate(OBJECTS):
    for ln in ([line] if k == 0 else curves[name]['lines']):
        a = np.array(ln, dtype=float)
        seg = np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
        t = np.arange(0, s[-1], 0.0004)
        samples.append(np.stack([np.interp(t, s, a[:, i]) for i in range(3)], 1))
        s_obj.append(np.full(len(t), k)); s_rad.append(np.interp(t, s, a[:, 3]) / 2)
samples = np.concatenate(samples); s_obj = np.concatenate(s_obj); s_rad = np.concatenate(s_rad)
used = np.unique(F)
dist, idx = cKDTree(samples).query(V[used], k=48, distance_upper_bound=0.03)
gap = np.where(np.isfinite(dist), dist - s_rad[np.minimum(idx, len(samples) - 1)], np.inf)   # from the tube's own surface
best = gap.argmin(1)
vgap = gap[np.arange(len(used)), best]
vobj = s_obj[np.minimum(idx[np.arange(len(used)), best], len(samples) - 1)]
SEED = 0.0025
seed = vgap < SEED
log('surface points on a named tube', int(seed.sum()), 'of', len(used), '| median gap mm', round(float(np.median(vgap[seed])) * 1000, 2))
# the rest: the nearest named point along the surface
loc = -np.ones(len(V), dtype=np.int64); loc[used] = np.arange(len(used))
e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
G = sparse.coo_matrix((w, (loc[e[:, 0]], loc[e[:, 1]])), shape=(len(used), len(used))).tocsr()
G = G.maximum(G.T)
_, _, src = csgraph.dijkstra(G, directed=False, indices=np.flatnonzero(seed), min_only=True, return_predecessors=True)
vobj = np.where(src >= 0, vobj[np.maximum(src, 0)], vobj)
fobj = np.stack([vobj[loc[F[:, k]]] for k in range(3)], 1)
fobj = np.where(fobj[:, 1] == fobj[:, 2], fobj[:, 1], fobj[:, 0])          # two of three agree, else the first
part_of = np.array([PARTS.index(p) for _, p, _ in OBJECTS])
fpart = part_of[fobj]
np.savez_compressed(os.path.join(WORK, 'airway_names.npz'), v=V, f=F, face_object=fobj.astype(np.int16),
                    objects=np.array([o[0] for o in OBJECTS]), numbers=np.array([o[2] or '' for o in OBJECTS]))
log('faces per piece', {PARTS[k]: int((fpart == k).sum()) for k in range(len(PARTS))})

# --- pieces --------------------------------------------------------------------------------------------------------
a0, n0, _ = borders.inlet_plane()
st = ndimage.generate_binary_structure(3, 1)
out, report = {}, {'step_mm': H * 1000, 'wall_mm': WALL * 1000, 'trachea_top_y': TOP, 'inlet_plane': {'point': a0.tolist(), 'normal': n0.tolist()}, 'pieces': {}}
R = int(np.ceil(WALL / H)) + 3
nearest = sdf.nearest_face(V, F)
dist_fn = sdf.distance(V, F)
for k, key in enumerate(PARTS):
    pv = V[np.unique(F[fpart == k])]
    grid = sdf.Grid(pv.min(0), pv.max(0), H, pad=0.004)
    box = np.all((V > grid.lo - 0.002) & (V < grid.lo + grid.n * H + 0.002), 1)
    inside = sdf.inside_of(grid, solids, V[box], 2 * WALL + 6 * H)
    bnd = sdf.band(inside, R)
    d = grid.eval(dist_fn, where=bnd, fill=(R + 1) * H)
    phi = np.where(inside, -d, d).astype(np.float32)
    psi = np.maximum(phi, -(phi + np.float32(WALL)))                        # the wall: hollow where a lumen fits
    lab = grid.eval(lambda P: fpart[nearest(P)], where=bnd, fill=255, dtype=np.uint8)
    wall = bnd & inside
    share = sdf.spread_shares(lab, wall, [c for c in np.unique(lab[wall])], H, SMOOTH)
    if k not in share:
        raise SystemExit(f'{key}: no wall found')
    others = np.maximum.reduce([share[c] for c in share if c != k]) if len(share) > 1 else np.zeros(grid.n, np.float32)
    g = np.where(bnd, (others - share[k]) * np.float32(1.25 * SMOOTH), np.float32(4 * H)).astype(np.float32)
    field = np.maximum(psi, g)
    del share, others, g, lab, d, phi, psi
    cuts = {key: field}
    if key == 'trachea':
        ii = np.indices(grid.n, sparse=True)
        y = (grid.lo[1] + ii[1] * H).astype(np.float32)
        s = sum(((grid.lo[a] + ii[a] * H) - a0[a]) * n0[a] for a in range(3)).astype(np.float32)      # + = toward the head
        top = np.maximum(field, y - np.float32(TOP))
        cuts = {'trachea_cervical': np.maximum(top, -s), 'trachea_thoracic': np.maximum(field, s)}
    for name, fld in cuts.items():
        v, f = sdf.mesh(fld, grid)
        v, f, vols = sdf.keep_big(v, f, min_share=0.01)
        m = trimesh.Trimesh(v, f, process=False)
        out[name + '__v'] = v; out[name + '__f'] = f.astype(np.int32)
        report['pieces'][name] = {'triangles': int(len(f)), 'volume_cm3': round(abs(sdf.signed_volume(v, f)) * 1e6, 2), 'watertight': bool(m.is_watertight),
                                  'pieces_dropped': int((vols < 0.01 * vols.max()).sum()), 'grid': grid.n.tolist()}
        log(name, report['pieces'][name])
np.savez_compressed(os.path.join(WORK, 'airway.npz'), **out)
json.dump(report, open(os.path.join(WORK, 'airway_report.json'), 'w'), indent=1)
log('saved')
