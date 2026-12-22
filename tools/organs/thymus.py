"""Step 8: the thymus (tuyến ức), fitted into the room it has in this body.

Both source models place the thymus where it cannot be: its left lobe runs up to 2 cm deep into the right
ventricle's outflow and the pulmonary trunk, its right lobe a few millimetres into the pericardium. Where it
belongs (Gray's Anatomy, "The thymus"; TeachMeAnatomy, "The thymus"): in the superior and anterior mediastinum,
behind the manubrium and the upper body of the sternum, in front of the great vessels and the upper pericardium,
between the two pleural sacs.

The fit, front to back only (so the gland keeps its outline seen from the front):
1. Per column (x, y) the room is found: from the pericardium or great vessel behind (ROOM_BEHIND in front of it)
   to the lung or the chest wall in front. A column with less than OPEN room is closed.
2. Over the open columns each lobe is moved forward until its back rests on the pericardium and the vessels (one
   smooth move for both lobes, so they keep their place beside each other).
3. What then still lies in the pericardium, in a lung or in the chest wall is cut away, edges rounded; the gland
   so keeps its own surface wherever it has room and is moulded on its neighbours where it has not. Leaves
   thinner than THIN are dropped. In this body the outer lower part of the left lobe goes: the left lung lies
   on the pericardium there, with no room between them.
4. The cuts leave the lower ends and the outer borders ragged, and the source has a deep pit in the right lobe. Pits
   narrower than twice PIT are filled, and seen from the front each lobe keeps only what a disc of radius END fits
   into, so its ends are round.

Run: /tmp/bvenv/bin/python -I tools/organs/thymus.py [WORK]
Out: WORK/thymus.npz (thymus_r, thymus_l), WORK/thymus_report.json"""
import sys, os, json
import numpy as np
import trimesh
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
import room  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, safe, LOBES  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
H = 0.0003                # grid step
CELL = 0.0005             # the column fields' step
ROOM_BEHIND = 0.0005      # the gland's distance from the pericardium and the great vessels
ROOM_LUNG = 0.0010        # ... from a lung (the pleura lies between)
ROOM_WALL = 0.0005        # ... from the sternum, the cartilages, the ribs and the muscles between them
OPEN = 0.0015             # a column with less room than this is closed
THIN = 0.0012             # leaves thinner than this are dropped
ROUND = 0.0006            # rounding of the edges where the gland is cut
PIT, END = 0.0020, 0.0032
LOBES_OF = (('thymus_r', 'Right lobe of thymus'), ('thymus_l', 'Left lobe of thymus'))
ON = ['Ascending aorta', 'Aortic arch', 'Superior vena cava', 'Left brachiocephalic vein', 'Right brachiocephalic vein', 'Brachiocephalic trunk']
WALL = [('models/thorax/thorax_full.glb', ('manubrium', 'sternum_body', 'cartilage.costal_', 'rib_')),
        ('models/thorax_muscles/muscles_full.glb', ('muscle.transversus_thoracis', 'muscle.internal_intercostals', 'muscle.innermost_intercostals',
                                                    'muscle.external_intercostals'))]


def smax(a, b, k=ROUND):
    return 0.5 * (a + b + np.sqrt((a - b) ** 2 + k * k))


def away(mask):
    """distance (metres, below 0 inside) from the border of a mask on the step H"""
    d = lambda m: ndimage.distance_transform_edt(m, sampling=H) - 0.5 * H       # noqa: E731
    return np.where(mask, -d(mask), d(~mask))


def rounded(inside, lim):
    """the solid without pits and with round ends (4. above), as a field; lim: the room's limits"""
    full = away(inside | ((away(away(inside) < PIT) + PIT < 0) & (lim < 0)))
    lying = (full < 0).any(2)
    outline = away(ndimage.distance_transform_edt(~(away(lying) < -END), sampling=H) < END - 0.5 * H)
    outline = ndimage.gaussian_filter(outline, 0.0008 / H).astype(np.float32)
    solid = ndimage.gaussian_filter(np.clip(full, -5 * H, 5 * H), 0.0006 / H).astype(np.float32)
    return sdf.join(solid, np.broadcast_to(outline[:, :, None], solid.shape), 0.0012, 1)


lobes = {k: load_src(n, WORK)[:2] for k, n in LOBES_OF}
lobes = {k: (np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64)) for k, (v, f) in lobes.items()}
p = np.load(os.path.join(WORK, 'pericardium.npz'))
sac = (np.ascontiguousarray(p['pericardium__v'], dtype=np.float64), np.ascontiguousarray(p['pericardium__f'], dtype=np.int64))
curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
tubes = [np.asarray(l, dtype=np.float64) for n in ON for l in curves[n]['lines']]
st = np.load(os.path.join(WORK, 'lungs.npz'))                  # the lobes as lungs.py fitted them
lungs = [(np.ascontiguousarray(st[safe(n) + '__v'], dtype=np.float64), np.ascontiguousarray(st[safe(n) + '__f'], dtype=np.int64)) for n in LOBES]
wall = []
for path, starts in WALL:
    for name, g in trimesh.load(os.path.join(ROOT, path), process=False).geometry.items():
        if name.startswith(starts):
            wall.append((np.asarray(g.vertices, dtype=np.float64), np.asarray(g.faces, dtype=np.int64)))

# --- 1. the room, column by column ------------------------------------------------------------------------------
allv = np.concatenate([v for v, f in lobes.values()])
m = room.Map(allv[:, :2].min(0) - 0.008, allv[:, :2].max(0) + 0.008, CELL)
hi = m.lo + (m.n - 1) * CELL


def box(q, zmin=None):
    ok = (q[:, 0] > m.lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > m.lo[1]) & (q[:, 1] < hi[1])
    return q[ok]


behind = box(np.concatenate([room.samples(*sac, CELL / 2)] + [room.tube_samples(l, CELL / 2) for l in tubes]))
S = m.most(behind, 1)                                    # the front of what lies behind
S_all = np.where(np.isnan(S), -1.0, S)


def in_front(q):
    """the points of q that lie in front of the pericardium and vessels of their column"""
    q = box(q)
    ij = m.index(q)
    return q[q[:, 2] > S_all[ij[:, 0], ij[:, 1]] - 0.001]


W = m.most(in_front(np.concatenate([room.samples(v, f, CELL / 2) for v, f in wall])), -1)      # the back of the chest wall
W = room.spread(W)                                       # (a column between two ribs with no muscle sampled: its neighbours')
L = m.most(in_front(np.concatenate([room.samples(v, f, CELL / 2) for v, f in lungs])), -1)      # the back of the lung in front
front = np.fmin(W - ROOM_WALL, L - ROOM_LUNG)
space = front - (S + ROOM_BEHIND)
is_open = ~np.isnan(S) & (space >= OPEN)

# --- 2. forward onto the pericardium and the vessels -------------------------------------------------------------
pts = np.concatenate([room.samples(v, f, CELL / 2) for v, f in lobes.values()])
back = m.most(pts, -1)
here = ~np.isnan(back)
need = np.where(here & is_open, np.maximum(S + ROOM_BEHIND - back, 0), 0.0)
move = room.envelope(need, sigma=0.002 / CELL)
moved = {k: (np.c_[v[:, :2], v[:, 2] + m.at(move, v)], f) for k, (v, f) in lobes.items()}

# --- 3. cut to the room ------------------------------------------------------------------------------------------
allm = np.concatenate([v for v, f in moved.values()])
grid = sdf.Grid(allm.min(0), allm.max(0), H, pad=0.003)
sac_at = sdf.signed_closest(*sac)
lung_at = [sdf.signed_closest(v, f) for v, f in lungs]
wall_v = np.concatenate([v for v, f in wall]); off = np.cumsum([0] + [len(v) for v, f in wall])[:-1]
wall_f = np.concatenate([f + o for (v, f), o in zip(wall, off)])
wall_d = sdf.distance(wall_v, wall_f)
W_s = room.envelope(W, sigma=0.001 / CELL, sign=-1)       # (smoothed, never in front of the wall itself)
L_far = np.where(np.isnan(L), 1.0, L)


def limits(P):
    """the largest of the gland's limits at the points P (below 0: inside the room)"""
    s = sac_at(P)[0]
    for l in tubes:
        s = np.minimum(s, sdf.tube(P, l))
    out = ROOM_BEHIND - s
    lung = np.full(len(P), np.inf)
    for at in lung_at:
        lung = np.minimum(lung, at(P)[0])
    out = smax(out, ROOM_LUNG - lung)
    out = smax(out, ROOM_WALL - wall_d(P))
    out = smax(out, P[:, 2] - (m.at(W_s, P) - ROOM_WALL))
    return smax(out, P[:, 2] - m.at(L_far, P))


out, report = {}, {'grid_step_mm': H * 1000, 'room_behind_mm': ROOM_BEHIND * 1000, 'room_lung_mm': ROOM_LUNG * 1000, 'room_wall_mm': ROOM_WALL * 1000,
                   'most_moved_forward_mm': round(float(move.max()) * 1000, 2), 'lobes': {}}
ball = ndimage.generate_binary_structure(3, 1)
r_open = int(round(THIN / 2 / H))
zz = np.arange(-r_open, r_open + 1)
ball = (zz[:, None, None] ** 2 + zz[None, :, None] ** 2 + zz[None, None, :] ** 2) <= r_open ** 2
for k, (v, f) in moved.items():
    phi, inside = sdf.solid_field(grid, v, f, r=5, local=True)
    cand = phi < 2 * H
    lim = grid.eval(limits, where=cand, fill=1.0)
    field = np.where(cand, smax(phi, lim), phi).astype(np.float32)
    keep = ndimage.binary_opening(field < 0, ball)
    mv, mf = sdf.mesh(rounded((field < 0) & keep, lim), grid)
    mv, mf, vols = sdf.keep_big(mv, mf, min_share=0.05)
    tm = trimesh.Trimesh(mv, mf, process=False)
    src = trimesh.Trimesh(*lobes[k], process=False)
    # how it sits
    near_sac = sac_at(mv)[0]
    for l in tubes:
        near_sac = np.minimum(near_sac, sdf.tube(mv, l))
    near_lung = np.min([at(mv)[0] for at in lung_at], axis=0)
    near_wall = wall_d(mv)
    area = lambda vv: float((~np.isnan(m.most(vv, 1))).sum()) * CELL * CELL * 1e4       # noqa: E731
    report['lobes'][k] = {'triangles': int(len(mf)), 'watertight': bool(tm.is_watertight), 'bodies': int((vols >= 0.05 * vols.max()).sum()),
                          'volume_cm3': round(abs(tm.volume) * 1e6, 2), 'source_volume_cm3': round(abs(src.volume) * 1e6, 2),
                          'seen_from_the_front_cm2': round(area(room.samples(mv, mf, CELL / 2)), 2),
                          'source_seen_from_the_front_cm2': round(area(room.samples(*lobes[k], CELL / 2)), 2),
                          'nearest_pericardium_or_vessel_mm': round(float(near_sac.min()) * 1000, 2), 'nearest_lung_mm': round(float(near_lung.min()) * 1000, 2),
                          'nearest_chest_wall_mm': round(float(near_wall.min()) * 1000, 2), 'bbox': [mv.min(0).round(5).tolist(), mv.max(0).round(5).tolist()]}
    out[k + '__v'] = mv; out[k + '__f'] = mf.astype(np.int32)
    print(k, json.dumps(report['lobes'][k]), flush=True)
np.savez_compressed(os.path.join(WORK, 'thymus.npz'), **out)
json.dump(report, open(os.path.join(WORK, 'thymus_report.json'), 'w'), indent=1)
