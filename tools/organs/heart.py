"""Step 2: the heart as closed pieces: the four chambers as solid walls, the four valves, the papillary muscles.

Z-Anatomy keeps the heart wall as four open surface patches (right and left atrium, right and left ventricle):
each patch is the chamber's outer surface and its inner lining, and the four meet along the grooves of the heart
and around the valve openings without being joined. Here they become four closed pieces:
  1. the wall = the space the four patches bound together (winding number, sdf.py), with the papillary muscles
     joined on (Z-Anatomy has four of the five; the anterior one of the left ventricle is the BodyParts3D piece);
  2. every point of the wall goes to the chamber whose own surface is nearest, so the pieces meet on the
     surface midway between two chambers: through the middle of both septa and across the two atrioventricular
     rings. Each chamber piece is cut out with that smooth boundary and meshed (marching cubes, step H).
The valves are separate pieces: the aortic and pulmonary valve from Z-Anatomy's three leaflets each; the tricuspid
and mitral valve from BodyParts3D, whose leaflets have the tendinous cords Z-Anatomy dropped. Neither has the anterior
leaflet of the two atrioventricular valves: leaflets.py builds those.

Run: /tmp/bvenv/bin/python -I tools/organs/heart.py [WORK]
Out: WORK/heart.npz (<piece>__v, <piece>__f in app coordinates), WORK/heart_report.json"""
import sys, os, json, time
import numpy as np
import igl
import trimesh
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf  # noqa: E402
from sources import CHAMBERS, AORTIC, PULMONARY, ZA_PAP, BP, WORK as WORK_DEFAULT, load_src, load_bp  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
H = float(os.environ.get('HEART_STEP', 0.0003))
KEYS = {'Right atrium': 'right_atrium', 'Left atrium': 'left_atrium', 'Right ventricle': 'right_ventricle', 'Left ventricle': 'left_ventricle'}
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def biggest(v, f):
    lab = sdf.face_components(f, len(v))
    k = np.bincount(lab).argmax()
    return v, f[lab == k]


# the closed BodyParts3D wall: only used to tell which way each Z-Anatomy patch faces
Vw, Fw = biggest(*load_bp(BP['heart_wall']))


def oriented(name):
    """a chamber's patches with every piece facing out of the wall"""
    v, f, _ = load_src(name, WORK)
    lab = sdf.face_components(f, len(v))
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1); n /= np.maximum(area, 1e-20)[:, None]
    c = tri.mean(1)
    out = igl.signed_distance(c + 0.0004 * n, Vw, Fw)[0] > igl.signed_distance(c - 0.0004 * n, Vw, Fw)[0]
    flipped = []
    for k in range(lab.max() + 1):
        m = lab == k
        if area[m][out[m]].sum() < 0.5 * area[m].sum():
            f[m] = f[m][:, ::-1]; flipped.append(int(m.sum()))
    return v, f, flipped


patches, report = {}, {'step_mm': H * 1000, 'chambers': {}}
for name in CHAMBERS:
    v, f, fl = oriented(name)
    patches[name] = (v, f)
    report['chambers'][KEYS[name]] = {'source_triangles': int(len(f)), 'flipped_pieces': fl}
V = np.concatenate([patches[n][0] for n in CHAMBERS])
off = np.cumsum([0] + [len(patches[n][0]) for n in CHAMBERS])
F = np.concatenate([patches[n][1] + off[i] for i, n in enumerate(CHAMBERS)])
paps = [load_src(n, WORK)[:2] for n in ZA_PAP] + [load_bp(BP['pap_lv'])]
lo = np.min([V.min(0)] + [p[0].min(0) for p in paps], 0); hi = np.max([V.max(0)] + [p[0].max(0) for p in paps], 0)
grid = sdf.Grid(lo, hi, H, pad=0.002)
log('grid', grid.n.tolist(), grid.size)

# 1. the wall, with the papillary muscles joined on
phi, inside = sdf.solid_field(grid, V, F)
log('wall field; wall volume cm3', round(float(inside.sum()) * H ** 3 * 1e6, 1))
for v, f in paps:
    p, _ = sdf.solid_field(grid, v, f, local=True)
    np.minimum(phi, p, out=phi)
inside = phi < 0
report['wall_volume_cm3'] = round(float(inside.sum()) * H ** 3 * 1e6, 1)
log('papillary muscles joined; volume cm3', report['wall_volume_cm3'])

# 2. nearest chamber
st = ndimage.generate_binary_structure(3, 1)
near = ndimage.binary_dilation(inside, st, iterations=3)
INF = np.float32(1e3)
d = [grid.eval(sdf.distance(*patches[n]), where=near, fill=INF) for n in CHAMBERS]
log('chamber distances')
# (a speck of wall that is nearest to a chamber it does not touch goes to its neighbour instead)
for _ in range(2):
    lab = np.argmin(np.stack(d), 0).astype(np.uint8)
    moved = 0
    for c in range(4):
        comp, k = ndimage.label(inside & (lab == c))
        if k <= 1:
            continue
        sizes = np.bincount(comp.ravel()); sizes[0] = 0
        small = np.isin(comp, np.flatnonzero((sizes > 0) & (np.arange(len(sizes)) != sizes.argmax())))
        moved += int(small.sum())
        d[c][ndimage.binary_dilation(small, st, iterations=2) & near] = INF
    log('stray specks moved (grid points)', moved)
    if not moved:
        break
# The patches' borders are jagged (triangle edges) and do not meet exactly, so "nearest surface" alone leaves a
# toothed boundary where two chambers meet at the heart's surface. The share of each chamber is therefore
# spread through the wall first (repeated 3x3x3 averaging over wall points only, so it never crosses a gap
# between two walls), about SMOOTH metres wide: the boundary keeps its place and loses the teeth.
SMOOTH = 0.0012
lab = np.argmin(np.stack(d), 0).astype(np.uint8)
del d
M = inside.astype(np.float32)
passes = int(round(1.5 * (SMOOTH / H) ** 2))
norm = np.maximum(ndimage.uniform_filter(M, 3, mode='constant'), 1e-6)
share = []
for c in range(4):
    x = ((lab == c) & inside).astype(np.float32)
    for _ in range(passes):
        x = ndimage.uniform_filter(x, 3, mode='constant') / norm * M
    # (outside the wall, within the meshing margin: the share of the nearest wall point's chamber, as it was)
    share.append(np.where(inside, x, (lab == c).astype(np.float32)))
    log('share spread', CHAMBERS[c], passes, 'passes')
out = {}
FAR = np.float32(4 * H)
K = np.float32(1.25 * SMOOTH)        # share difference -> about metres from the boundary
for c, name in enumerate(CHAMBERS):
    others = np.maximum.reduce([share[k] for k in range(4) if k != c])
    g = np.where(near, (others - share[c]) * K, FAR).astype(np.float32)
    v, f = sdf.mesh(np.maximum(phi, g), grid)
    v, f, vols = sdf.keep_big(v, f, min_share=0.002)
    m = trimesh.Trimesh(v, f, process=False)
    key = KEYS[name]
    out[key + '__v'] = v; out[key + '__f'] = f.astype(np.int32)
    report['chambers'][key].update({'triangles': int(len(f)), 'volume_cm3': round(abs(sdf.signed_volume(v, f)) * 1e6, 2),
                                    'watertight': bool(m.is_watertight), 'pieces_dropped': int((vols < 0.002 * vols.max()).sum())})
    log(key, report['chambers'][key])
del share

# 3. the valves
def soup(parts):
    vs, fs, o = [], [], 0
    for v, f in parts:
        vs.append(v); fs.append(f + o); o += len(v)
    return np.concatenate(vs), np.concatenate(fs)


valves = {'aortic_valve': soup([load_src(n, WORK)[:2] for n in AORTIC]),
          'pulmonary_valve': soup([load_src(n, WORK)[:2] for n in PULMONARY]),
          'tricuspid_valve': load_bp(BP['tricuspid']), 'mitral_valve': load_bp(BP['mitral'])}
report['valves'] = {}
for key, (v, f) in valves.items():
    out[key + '__v'] = v; out[key + '__f'] = f.astype(np.int32)
    report['valves'][key] = {'triangles': int(len(f)), 'watertight': bool(trimesh.Trimesh(v, f, process=False).is_watertight)}
np.savez_compressed(os.path.join(WORK, 'heart.npz'), **out)
json.dump(report, open(os.path.join(WORK, 'heart_report.json'), 'w'), indent=1)
log('saved', os.path.join(WORK, 'heart.npz'))
