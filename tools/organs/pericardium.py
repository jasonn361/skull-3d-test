"""Step 4: the pericardium (ngoại tâm mạc), which neither source model has, as one closed sac.

What it wraps (Gray's Anatomy, "The pericardium"; TeachMeAnatomy, "The pericardium"): the heart and the roots of
its great vessels: the ascending aorta and the pulmonary trunk (up to its bifurcation), the lower half of the
superior vena cava, the short piece of the inferior vena cava above the diaphragm, the last part of the four
pulmonary veins (up to the lung). Its base lies on the central tendon of the diaphragm.

How: the four chambers (heart.py, fitted by room.py), those vessel roots (Z-Anatomy's curves with their
diameters, the pulmonary trunk mesh) are joined into one solid. The sac is that solid with its cavities filled,
every groove and gap narrower than 2 x CLOSE bridged (the fibrous pericardium is a smooth bag: it does not dip
into the grooves of the heart) and FIT added all round: the surface CLOSE away from the solid is found first (its
outer skin only), then the surface CLOSE - FIT inside that one. Distances are exact near each surface and from a
distance transform of the grid elsewhere. The coronary vessels are not part of that solid (the sac does not
follow them one by one); FIT is wide enough to cover nearly all of them, and where one stands out further the
sac keeps COR_LEAST off it. Where the sac would run into a neighbour that does not give way (the trachea and
bronchi, the oesophagus, the descending aorta, the chest wall, the diaphragm) it gives way itself and keeps GAP
from it, never nearer than FIT_LEAST to the heart (room.py made that room). The lungs and the thymus are fitted
to the sac afterwards (neighbours.py, thymus.py).

Run: /tmp/bvenv/bin/python -I tools/organs/pericardium.py [WORK]
Out: WORK/pericardium.npz (pericardium__v, __f), WORK/pericardium_report.json"""
import sys, os, json, time
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from room import Fit  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, load_bp, HEART_VESSELS, LOBES, BP  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
H = 0.0005            # grid step
CLOSE = 0.006         # grooves and gaps narrower than twice this are bridged
FIT = 0.0025          # the sac's distance from what it wraps
SVC_SHARE = 0.5       # the lower half of the superior vena cava lies inside
VEIN_REACH = 0.012    # how far along each pulmonary vein the sac reaches from the left atrium
FIT_LEAST = 0.0008    # ... its least distance from the heart, where a neighbour lies right against it
COR_LEAST = 0.0004    # ... and from a coronary vessel that stands out from the wall
GAP = 0.0006          # the sac keeps this far from a neighbour that does not give way
ROUND = 0.002         # rounding where the sac meets a vessel that stands out, or starts to give way to a neighbour
STUB_GAP = 0.0015     # a pulmonary vein's piece inside the sac ends this far before the lung or a bronchus
KEEP = 80000          # triangles kept in WORK/pericardium.npz (build_raw.py brings it down to the part's count)
WALL = [('models/thorax/thorax_full.glb', ('manubrium', 'sternum_body', 'cartilage.costal_', 'rib_')),
        ('models/thorax_muscles/muscles_full.glb', ('muscle.transversus_thoracis', 'muscle.internal_intercostals', 'muscle.innermost_intercostals'))]
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def part_of(line, share=None, reach=None, from_end=False):
    """the first `share` of a line's length (or `reach` metres of it), counted from its end when from_end"""
    a = np.asarray(line, dtype=np.float64)
    if from_end:
        a = a[::-1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])
    stop = s[-1] * share if share is not None else min(reach, s[-1])
    k = np.searchsorted(s, stop)
    if k >= len(a):
        return a
    t = (stop - s[k - 1]) / max(s[k] - s[k - 1], 1e-12)
    return np.vstack([a[:k], a[k - 1] + t * (a[k] - a[k - 1])])


curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
heart = np.load(os.path.join(WORK, 'heart_fit.npz'))          # the chambers, fitted to what lies behind them (room.py)
fit = Fit(os.path.join(WORK, 'room.npz'))
for o in curves.values():                                     # ... and the vessels on and in the heart with them
    o['lines'] = [fit.warp_line(l).tolist() for l in o['lines']]
chambers = {}
for k in ('right_atrium', 'left_atrium', 'right_ventricle', 'left_ventricle'):
    chambers[k] = decimate(heart[k + '__v'].astype(np.float64), heart[k + '__f'].astype(np.int64), 60000)
log('chambers', {k: len(f) for k, (v, f) in chambers.items()})

# --- the vessel roots inside the sac ---------------------------------------------------------------------------
la_v, la_f = chambers['left_atrium']
la_dist = sdf.distance(la_v, la_f)
lines = []                                   # (line, flat start, flat end, a pulmonary vein)
lines.append((np.asarray(curves['Ascending aorta']['lines'][0]), False, True, False))
svc = np.asarray(curves['Superior vena cava']['lines'][0])                 # runs from above down to the atrium
lines.append((part_of(svc, share=SVC_SHARE, from_end=True)[::-1], True, False, False))
for name in ('Right superior pulmonary vein', 'Right inferior pulmonary vein', 'Left superior pulmonary vein', 'Left inferior pulmonary vein'):
    for line in curves[name]['lines']:
        a = np.asarray(line)
        near_start = la_dist(a[:1, :3])[0] <= la_dist(a[-1:, :3])[0]      # which end meets the left atrium
        lines.append((part_of(a, reach=VEIN_REACH, from_end=not near_start), False, False, True))
coronary = [np.asarray(line) for name in HEART_VESSELS for line in curves[name]['lines']]
pt_v, pt_f, _ = load_src('Pulmonary trunk', WORK)

# the inferior vena cava: its piece above the diaphragm (it closes the right atrium's open stump); the sac's
# floor there is the diaphragm's upper face
scene = trimesh.load(os.path.join(ROOT, 'models', 'thorax_muscles', 'muscles_full.glb'), process=False)
dia = scene.geometry['muscle.diaphragm']
dv = np.asarray(dia.vertices)
ivc_line = np.asarray(curves['Inferior vena cava (thoracic part)']['lines'][0])      # runs upward into the atrium
ivc = ivc_line[-1, :3]
near = np.hypot(dv[:, 0] - ivc[0], dv[:, 2] - ivc[2]) < 0.012
ivc_floor = float(dv[near, 1].max())
k = int(np.argmax(ivc_line[:, 1] >= ivc_floor))
lines.append((ivc_line[max(k - 1, 0):], True, False, False))
log('inferior vena cava: floor of the sac at y', round(ivc_floor, 4))

# --- the solid the sac wraps -----------------------------------------------------------------------------------
allv = np.concatenate([v for v, f in chambers.values()] + [l[0][:, :3] for l in lines] + [pt_v])
grid = sdf.Grid(allv.min(0), allv.max(0), H, pad=CLOSE + 0.006)
log('grid', grid.n.tolist(), grid.size)
# the neighbours on the grid: the airway (BodyParts3D's solid tree) and the lungs (the vein stubs stop before them) ...
air = grid.full(1.0)
for v, f in sdf.bodies(*load_bp(BP['trachea'])) + sdf.bodies(*load_bp(BP['bronchus'])):
    air = np.minimum(air, sdf.solid_field(grid, v, f, far=1.0, r=8, local=True)[0])
lung = grid.full(1.0)
for name in LOBES:
    v, f, _ = load_src(name, WORK)
    lung = np.minimum(lung, sdf.solid_field(grid, v, f, far=1.0, r=8, local=True)[0])
# ... and all the sac gives way to: the airway, the oesophagus, the descending aorta, the chest wall, the diaphragm
firm = air.copy()
ov, of_, _ = load_src('Oesophagus', WORK)
firm = np.minimum(firm, sdf.solid_field(grid, ov, of_, far=1.0, r=8, local=True)[0])
for line in json.load(open(os.path.join(WORK, 'src', '_curves.json')))['Thoracic aorta']['lines']:      # (as it is: it does not move with the heart)
    line = np.asarray(line)
    box = grid.box(line[:, :3].min(0), line[:, :3].max(0), pad=line[:, 3].max() / 2 + 0.004)
    firm = np.minimum(firm, grid.eval(lambda P: sdf.tube(P, line), where=box, fill=1.0))
solids = [(np.asarray(dia.vertices, dtype=np.float64), np.asarray(dia.faces, dtype=np.int64))]
for path, starts in WALL:
    sc = scene if path.endswith('muscles_full.glb') else trimesh.load(os.path.join(ROOT, path), process=False)
    solids += [(np.asarray(g.vertices, dtype=np.float64), np.asarray(g.faces, dtype=np.int64)) for n, g in sc.geometry.items() if n.startswith(starts)]
g_lo, g_hi = grid.lo, grid.lo + (grid.n - 1) * H
for v, f in solids:
    if (v.max(0) > g_lo).all() and (v.min(0) < g_hi).all():
        firm = np.minimum(firm, sdf.solid_field(grid, v, f, far=1.0, r=8, local=True)[0])
log('neighbours on the grid')
phi = grid.full(1.0)
height = (grid.lo[1] + np.arange(grid.n[1]) * H).astype(np.float32)[None, :, None]
for k, (v, f) in chambers.items():
    fld, _ = sdf.solid_field(grid, v, f, far=1.0, r=3, local=True)
    if k == 'right_atrium':
        # (its stump of the inferior vena cava runs on through the diaphragm: the sac stops at the floor, so the
        # stump below it is not wrapped)
        fld = np.maximum(fld, ivc_floor - height)
    phi = np.minimum(phi, fld)
    log('  field', k)
phi = np.minimum(phi, sdf.solid_field(grid, pt_v, pt_f, far=1.0, r=3, local=True)[0])
for line, fs, fe, vein in lines:
    box = grid.box(line[:, :3].min(0), line[:, :3].max(0), pad=line[:, 3].max() / 2 + 2 * H)
    fld = grid.eval(lambda P: sdf.tube(P, line, fs, fe), where=box, fill=1.0)
    if vein:            # (a pulmonary vein: its piece inside the sac stops before the lung and the bronchi)
        fld = np.maximum(fld, STUB_GAP - np.minimum(air, lung))
    phi = np.minimum(phi, fld)
# (the coronary vessels, a field of their own: many thin lines, so the nearest point of the finely resampled lines is used)
from scipy.spatial import cKDTree  # noqa: E402
pts = []
for line in coronary:
    seg = np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1)
    t = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, t[-1], H / 2)
    pts.append(np.stack([np.interp(u, t, line[:, c]) for c in range(4)], 1))
pts = np.concatenate(pts)
reach = pts[:, 3].max() / 2 + 4 * H
tree = cKDTree(pts[:, :3])


def vessels(P):
    d, i = tree.query(P, distance_upper_bound=reach, workers=-1)
    out = np.full(len(P), 1.0)
    ok = np.isfinite(d)
    out[ok] = d[ok] - pts[i[ok], 3] / 2
    return out


cor = grid.eval(vessels, where=grid.box(pts[:, :3].min(0), pts[:, :3].max(0), pad=reach), fill=1.0)
cv, cf = sdf.mesh(np.clip(phi, -2 * H, 2 * H), grid)
log('wrapped solid: surface', len(cf), 'triangles')

# --- out to CLOSE, keep the outer skin, back in to CLOSE - FIT ----------------------------------------------------
from scipy import ndimage  # noqa: E402
BAND = 3 * H


def exact_near(approx, level, dist):
    """approx - level, with the exact distance put in wherever approx is within BAND of the level"""
    out = np.clip(approx - level, -BAND, BAND).astype(np.float32)
    near = np.abs(approx - level) < BAND
    grid.eval(lambda P: dist(P) - level, where=near, out=out)
    return out


solid = phi < 0
far = ndimage.distance_transform_edt(~solid, sampling=H).astype(np.float32)          # distance to the solid, by the grid
f1 = exact_near(far, CLOSE, sdf.distance(cv, cf))
# the outside: what is further than CLOSE from the solid and joined to the edge of the grid (the cavities are not)
lab, n = ndimage.label(f1 > 0)
outside = lab == lab[0, 0, 0]
f1[(f1 > 0) & ~outside] = -BAND
hv, hf = sdf.mesh(f1, grid)
hv, hf, vols = sdf.keep_big(hv, hf, min_share=0.5)
log('skin at', CLOSE * 1000, 'mm:', len(hf), 'triangles, volume cm3', round(abs(sdf.signed_volume(hv, hf)) * 1e6, 1), '| cavities filled:', n - 1)
back = ndimage.distance_transform_edt(~outside, sampling=H).astype(np.float32)        # depth below that skin
psi = -exact_near(back, CLOSE - FIT, sdf.distance(hv, hf))
standing_out = int(((cor - COR_LEAST < 0) & (psi > 0)).sum())


def join(a, b, k, sign):
    """the smaller (sign -1) or larger (+1) of two fields, with the edge where they meet rounded over about k"""
    return (0.5 * (a + b + sign * np.sqrt((a - b) ** 2 + k * k))).astype(np.float32)


psi = join(psi, cor - COR_LEAST, ROUND, -1)                  # (a coronary vessel that stands out further than FIT: a soft ridge)
psi = join(psi, GAP - firm, ROUND, 1)                        # (the sac gives way to its firm neighbours ...)
# (... but stays FIT_LEAST off the heart and COR_LEAST off its vessels)
psi = join(psi, exact_near(np.where(solid, -H, far), FIT_LEAST, sdf.distance(cv, cf)), 0.0006, -1)
psi = join(psi, cor - COR_LEAST, 0.0006, -1)
pv, pf = sdf.mesh(psi, grid)
pv, pf, vols = sdf.keep_big(pv, pf, min_share=0.5)
m = trimesh.Trimesh(pv, pf, process=False)
log('pericardium', len(pf), 'triangles, watertight', m.is_watertight, 'volume cm3', round(abs(sdf.signed_volume(pv, pf)) * 1e6, 1))
pv, pf = decimate(pv, pf, KEEP)
m = trimesh.Trimesh(pv, pf, process=False)
log('kept', len(pf), 'triangles, watertight', m.is_watertight, '| grid points where a coronary vessel stands out of the smooth sac:', standing_out)

# --- how it sits ---------------------------------------------------------------------------------------------
def signed(v):
    """signed distance of points to the sac (below 0 inside)"""
    v = np.ascontiguousarray(v, dtype=np.float64)
    d = sdf.distance(pv, pf)(v)
    return np.where(sdf.winding(pv, pf)(v) > 0.5, -d, d)


report = {'step_mm': H * 1000, 'close_mm': CLOSE * 1000, 'fit_mm': FIT * 1000, 'triangles': int(len(pf)), 'watertight': bool(m.is_watertight),
          'volume_cm3': round(abs(sdf.signed_volume(pv, pf)) * 1e6, 1), 'bbox': [pv.min(0).round(5).tolist(), pv.max(0).round(5).tolist()], 'inside': {}, 'neighbours': {}}
for k, (v, f) in chambers.items():
    s_ = signed(v)
    report['inside'][k] = {'least_room_mm': round(float(-s_.max()) * 1000, 2), 'most_room_mm': round(float(-s_.min()) * 1000, 2), 'points_outside': int((s_ > 0).sum())}
for path, pick in (('models/thorax/thorax_full.glb', None), ('models/thorax_muscles/muscles_full.glb', None), ('models/vertebral_column/vertebral_column_full.glb', 'vertebra_t')):
    sc = trimesh.load(os.path.join(ROOT, path), process=False)
    for name, g in sc.geometry.items():
        if pick and not name.startswith(pick):
            continue
        v = np.asarray(g.vertices, dtype=np.float64)
        box = (v > pv.min(0) - 0.01).all(1) & (v < pv.max(0) + 0.01).all(1)
        if not box.any():
            continue
        s_ = signed(v[box])
        if s_.min() < 0.003:
            report['neighbours'][name] = {'nearest_mm': round(float(s_.min()) * 1000, 2), 'points_inside': int((s_ < 0).sum())}
np.savez_compressed(os.path.join(WORK, 'pericardium.npz'), pericardium__v=pv, pericardium__f=pf.astype(np.int32))
json.dump(report, open(os.path.join(WORK, 'pericardium_report.json'), 'w'), indent=1)
log(json.dumps(report['inside']))
log(json.dumps(report['neighbours']))
