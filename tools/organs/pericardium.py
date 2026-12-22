"""Step 5: the pericardium (ngoại tâm mạc), which neither source model has, as one closed sac.

What it wraps (Gray's Anatomy, "The pericardium"; TeachMeAnatomy, "The pericardium"): the heart and the roots of
its great vessels: the ascending aorta and the pulmonary trunk (up to its bifurcation), the lower half of the
superior vena cava, the short piece of the inferior vena cava above the diaphragm, the last part of the four
pulmonary veins (up to the lung). Its base lies on the central tendon of the diaphragm.

How: the four chambers (heart.py, fitted by room.py), those vessel roots (Z-Anatomy's curves with their
diameters, the pulmonary trunk mesh) are joined into one solid. The sac is that solid with its cavities filled,
every groove and gap narrower than 2 x CLOSE bridged (the fibrous pericardium is a smooth bag: it does not dip
into the grooves of the heart), FIT added all round and the surface evened out over SMOOTH: the surface CLOSE away from the solid is found first (its
outer skin only), then the surface CLOSE - FIT inside that one. Distances are exact near each surface and from a
distance transform of the grid elsewhere. The coronary vessels are not part of that solid (the sac does not
follow them one by one); FIT is wide enough to cover nearly all of them, and where one stands out further the
sac swells over it broadly, so that no ridge shows the vessel through the sac. Where the sac would run into a neighbour that does not give way (the trachea and
bronchi, the oesophagus, the descending aorta, the azygos vein, the diaphragm) it gives way itself and keeps GAP
from it, never nearer than FIT_LEAST to the heart (room.py made that room). From the front chest wall it keeps
FRONT_GAP: the lungs' thin front borders and the pleura lie between the two (room.py, fit 4). The lungs and the
thymus are fitted to the sac afterwards (neighbours.py, thymus.py).

Run: /tmp/bvenv/bin/python -I tools/organs/pericardium.py [WORK]
Out: WORK/pericardium.npz (pericardium__v, __f), WORK/pericardium_report.json"""
import sys, os, json, time
import numpy as np
import trimesh
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate, capped  # noqa: E402
from room import Fit, FRONT_GAP, WALL  # noqa: E402
from neighbours import Firm  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, load_bp, HEART_VESSELS, LOBES, BP  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
H = 0.0005            # grid step
CLOSE = 0.012         # grooves and gaps narrower than twice this are bridged
SMOOTH = 0.0015       # the sac's surface is evened out over about this distance
FIT = 0.0025          # the sac's distance from what it wraps
SVC_SHARE = 0.5       # the lower half of the superior vena cava lies inside
VEIN_REACH = 0.012    # how far along each pulmonary vein the sac reaches from the left atrium
FIT_LEAST = 0.0008    # ... its least distance from the heart, where a neighbour lies right against it
COR_LEAST = 0.0004    # ... and from a coronary vessel that stands out from the wall
GAP = 0.0006          # the sac keeps this far from a neighbour that does not give way
ROUND = 0.002         # rounding where the sac starts to give way to a neighbour
COVER = 0.0005        # a coronary vessel that reaches nearer than this to the smooth sac (or out of it): the sac swells
SWELL_FLAT, SWELL_FADE = 0.0015, 0.010   # ... over it, at full height within SWELL_FLAT, fading out over SWELL_FADE
STUB_GAP = 0.0015     # a pulmonary vein's piece inside the sac ends this far before the lung or a bronchus
LID = 0.004           # thickness of the lid that closes the inferior vena cava's opening in the sac's floor
KEEP = 80000          # triangles kept in WORK/pericardium.npz (build_raw.py brings it down to the part's count)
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
# (a pulmonary vein's piece inside the sac ends flat, STUB_GAP before its wall would reach a lung or a bronchus)
hilum = [sdf.distance(*load_src(n, WORK)[:2]) for n in LOBES] + [sdf.distance(v, f) for v, f in sdf.bodies(*load_bp(BP['bronchus']))]
for name in ('Right superior pulmonary vein', 'Right inferior pulmonary vein', 'Left superior pulmonary vein', 'Left inferior pulmonary vein'):
    for line in curves[name]['lines']:
        a = np.asarray(line)
        near_start = la_dist(a[:1, :3])[0] <= la_dist(a[-1:, :3])[0]      # which end meets the left atrium
        a = part_of(a, reach=VEIN_REACH, from_end=not near_start)
        s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])
        u = np.arange(0, s_[-1], H)
        fine = np.stack([np.interp(u, s_, a[:, c]) for c in range(4)], 1)
        room_ = np.min([d(fine[:, :3]) for d in hilum], axis=0) - fine[:, 3] / 2
        stop = int(np.argmax(room_ < STUB_GAP)) if (room_ < STUB_GAP).any() else len(fine)
        if stop * H >= 0.003:
            lines.append((fine[:stop], False, True, False))
        log('  ', name, 'inside the sac for mm', round(stop * H * 1000, 1))
coronary = [np.asarray(line) for name in HEART_VESSELS for line in curves[name]['lines']]
pt_v, pt_f, _ = load_src('Pulmonary trunk', WORK)
pt_v, pt_f = capped(fit.warp(pt_v), pt_f)                    # (an open tube in the source: its two ends closed flat)

# the inferior vena cava: the right atrium's stump of it runs on down through the diaphragm. What the sac wraps
# ends level, FIT + GAP above the diaphragm's upper face, so that the sac's floor there is level with the rest of
# its base; the stump's opening in that floor is closed by a lid (see below)
scene = trimesh.load(os.path.join(ROOT, 'models', 'thorax_muscles', 'muscles_full.glb'), process=False)
dia = scene.geometry['muscle.diaphragm']
dv = np.asarray(dia.vertices)
ivc_line = np.asarray(curves['Inferior vena cava (thoracic part)']['lines'][0])      # runs upward into the atrium
ivc = ivc_line[-1, :3]
near = np.hypot(dv[:, 0] - ivc[0], dv[:, 2] - ivc[2]) < 0.012
ivc_floor = float(dv[near, 1].max()) + GAP + FIT            # (so the sac, FIT below it, lies GAP above the diaphragm)
log('inferior vena cava: what the sac wraps ends at y', round(ivc_floor, 4))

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
raw = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
for line in raw['Thoracic aorta']['lines'] + raw['Azygos vein']['lines']:      # (as they are: they do not move with the heart)
    line = np.asarray(line)
    box = grid.box(line[:, :3].min(0), line[:, :3].max(0), pad=line[:, 3].max() / 2 + 0.004)
    firm = np.minimum(firm, grid.eval(lambda P: sdf.tube(P, line), where=box, fill=1.0))
g_lo, g_hi = grid.lo, grid.lo + (grid.n - 1) * H
firm = np.minimum(firm, sdf.solid_field(grid, np.asarray(dia.vertices, dtype=np.float64), np.asarray(dia.faces, dtype=np.int64), far=1.0, r=8, local=True)[0])
front = grid.full(1.0)                                       # the front chest wall, a field of its own (FRONT_GAP)
for path, starts in WALL:
    sc = scene if path.endswith('muscles_full.glb') else trimesh.load(os.path.join(ROOT, path), process=False)
    for n, g in sc.geometry.items():
        v, f = np.asarray(g.vertices, dtype=np.float64), np.asarray(g.faces, dtype=np.int64)
        if n.startswith(starts) and (v.max(0) > g_lo).all() and (v.min(0) < g_hi).all():
            front = np.minimum(front, sdf.solid_field(grid, v, f, far=1.0, r=int(np.ceil((FRONT_GAP + ROUND) / H)) + 2, local=True)[0])
log('neighbours on the grid')
phi = grid.full(1.0)
height = (grid.lo[1] + np.arange(grid.n[1]) * H).astype(np.float32)[None, :, None]
for k, (v, f) in chambers.items():
    fld, _ = sdf.solid_field(grid, v, f, far=1.0, r=3, local=True)
    if k == 'right_atrium':
        # (its stump of the inferior vena cava runs on through the diaphragm: the sac stops at the floor, so the
        # stump below it is not wrapped; the vein's opening in the floor gets a lid, LID thick: slice by slice,
        # what the stump's wall encloses)
        fld = np.maximum(fld, ivc_floor - height)
        c = grid.index_of(ivc); r = int(round(0.030 / H))
        j0 = int(np.ceil((ivc_floor - grid.lo[1]) / H))
        for j in range(j0, j0 + int(round(LID / H)) + 1):
            sub = fld[max(c[0] - r, 0):c[0] + r + 1, j, max(c[2] - r, 0):c[2] + r + 1]
            wall = sub < 0
            sub[ndimage.binary_fill_holes(wall) & ~wall] = min(ivc_floor - (grid.lo[1] + j * H), -1e-5)
    phi = np.minimum(phi, fld)
    log('  field', k)
phi = np.minimum(phi, sdf.solid_field(grid, pt_v, pt_f, far=1.0, r=3, local=True)[0])
for line, fs, fe, vein in lines:
    box = grid.box(line[:, :3].min(0), line[:, :3].max(0), pad=line[:, 3].max() / 2 + 2 * H)
    fld = grid.eval(lambda P: sdf.tube(P, line, fs, fe), where=box, fill=1.0)
    phi = np.minimum(phi, fld)
# (the coronary vessels, a field of their own: closed tubes round their lines, read where a line is near)
from scipy.spatial import cKDTree  # noqa: E402
pts = []
tubes = Firm()
for line in coronary:
    seg = np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1)
    t = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, t[-1], H / 2)
    pts.append(np.stack([np.interp(u, t, line[:, c]) for c in range(3)], 1))
    tubes.tube('coronary vessels', line)
pts = np.concatenate(pts)
reach = max(line[:, 3].max() for line in coronary) / 2 + 4 * H
tree = cKDTree(pts)
near_line = grid.eval(lambda P: np.isfinite(tree.query(P, distance_upper_bound=reach, workers=-1)[0]),
                      where=grid.box(pts.min(0), pts.max(0), pad=reach), fill=0.0) > 0
cor = grid.eval(tubes.signed, where=near_line, fill=1.0)
del near_line
cv, cf = sdf.mesh(np.clip(phi, -2 * H, 2 * H), grid)
log('wrapped solid: surface', len(cf), 'triangles')

# --- out to CLOSE, keep the outer skin, back in to CLOSE - FIT ----------------------------------------------------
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


join = sdf.join
# a coronary vessel that reaches out of the smooth sac, or nearer than COVER to it: the sac swells over it, broadly,
# so that no ridge follows the vessel (the swelling is as high as the vessel needs within SWELL_FLAT of it and
# fades out over SWELL_FADE)
# (first the sac's field beyond the exact band, by the grid, then evened out: the curvature steps the bridging
# leaves, which would show as faint lines, go)
beyond = ndimage.distance_transform_edt(psi > 0, sampling=H).astype(np.float32) - H / 2       # how far outside the sac
psi = np.where(psi > 0.8 * BAND, np.maximum(psi, beyond), psi).astype(np.float32)
beyond = ndimage.distance_transform_edt(psi < 0, sampling=H).astype(np.float32) - H / 2       # how deep inside
psi = np.where(psi < -0.8 * BAND, np.minimum(psi, -beyond), psi).astype(np.float32)
del beyond
psi = ndimage.gaussian_filter(psi, SMOOTH / H)
lack = np.argwhere((cor - COR_LEAST < 0) & (psi > -COVER))
if len(lack):
    need = psi[tuple(lack.T)] + COVER
    r = int(np.ceil((SWELL_FLAT + SWELL_FADE) / H))
    zz = np.arange(-r, r + 1) * H
    dist = np.sqrt(zz[:, None, None] ** 2 + zz[None, :, None] ** 2 + zz[None, None, :] ** 2)
    kernel = (np.clip(1 - (np.clip(dist - SWELL_FLAT, 0, None) / SWELL_FADE) ** 2, 0, None) ** 2).astype(np.float32)
    swell = np.zeros(grid.n, dtype=np.float32)
    for (i, j, k_), e in zip(lack, need):
        a = np.maximum([i - r, j - r, k_ - r], 0); b = np.minimum([i + r + 1, j + r + 1, k_ + r + 1], grid.n)
        ka = a - [i - r, j - r, k_ - r]; kb = ka + (b - a)
        win = swell[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
        np.maximum(win, e * kernel[ka[0]:kb[0], ka[1]:kb[1], ka[2]:kb[2]], out=win)
    psi -= swell
    log('the sac swells over', len(lack), 'grid points of coronary vessels, at most mm', round(float(need.max()) * 1000, 2))
    del swell
psi = join(psi, GAP - firm, ROUND, 1)                        # (the sac gives way to its firm neighbours ...)
psi = join(psi, FRONT_GAP - front, ROUND, 1)                 # (... and leaves the lungs' front borders their room)
# (... but stays FIT_LEAST off the heart and COR_LEAST off its vessels)
psi = join(psi, exact_near(np.where(solid, -H, far), FIT_LEAST, sdf.distance(cv, cf)), 0.0006, -1)
psi = join(psi, cor - COR_LEAST, 0.0002, -1)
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
