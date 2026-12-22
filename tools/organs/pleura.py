"""Step 9: the pleura (màng phổi), one closed sac per side: the parietal pleura with the lung inside it.

Z-Anatomy's "Pleura" is only a skin round each lung: it has no recesses and follows the lung where the lung does
not reach the wall. The parietal pleura lines the wall of its half of the chest, not the lung (Gray's Anatomy,
"The pleurae"; TeachMeAnatomy, "The pleurae"): the ribs and the muscles between them (costal part), the
diaphragm (diaphragmatic part), the mediastinum (mediastinal part), and it rises over the lung's apex (cupula).
Below the lung's lower border the costal and the diaphragmatic part lie against each other: the costodiaphragmatic
recess. Its lower end is the line of pleural reflection, tied here to the model's own ribs:
  - Võ Trường Toản lecture, "Đối chiếu của phổi và màng phổi lên lồng ngực": rib X in the mid-axillary line, rib XI
    behind, ending between T12 and L1 beside the spine;
  - Gray's / TeachMeAnatomy: the 8th rib in the midclavicular line, the 10th in the mid-axillary line, the 12th
    beside the spine (its neck lies at the T12 to L1 level); in front from the xiphisternal joint.

How, on a grid, per side:
1. the lung (lungs.py), its fissures and notches narrower than 2 x CLOSE bridged, with LUNG_GAP round it;
2. plus the room between the lung and the walls of its room (cavity.py) wherever that room is narrower than
   BRIDGE: there the sac lies on the chest wall, on the diaphragm, on the mediastinum, not on the lung. This
   also takes the sac up to BRIDGE past the lung's borders into the slits there (the costomediastinal recess);
3. plus the costodiaphragmatic recess: the slit between the diaphragm and the chest wall (narrower than SLIT)
   down to the line of reflection;
4. the whole kept WALL_GAP inside the three smooth walls and off the thymus, and on its own side of the middle
   between the two lungs. In a slit between the chest wall and the diaphragm or the mediastinum the sac is a
   leaf like the lung's there (lungs.py): LEAF_MIN thick at least, passing a pinched spot by dipping into the
   walls, and ending where the two walls shut on each other for good. So a recess is one unbroken sheet down
   to the line of reflection, or to where the diaphragm meets the wall if that comes first;
5. what is not joined to the lung is dropped, hollows are filled.

Run: /tmp/bvenv/bin/python -I tools/organs/pleura.py [WORK] [right|left]
Out: WORK/pleura_<side>.npz (pleura__v, __f), WORK/pleura_<side>_report.json"""
import sys, os, json, time
import numpy as np
import trimesh
from scipy import ndimage
from scipy.interpolate import PchipInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from neighbours import chest  # noqa: E402
from cavity import Room  # noqa: E402
from lungs import SHUT, PINCH, DIP  # noqa: E402
from sources import WORK as WORK_DEFAULT, safe, LOBES  # noqa: E402

H = 0.00075               # grid step
LUNG_GAP = 0.0008         # the sac's distance from the lung where it does not lie on a wall
WALL_GAP = 0.0004         # ... and from the smooth walls of the room (lungs.py keeps the lung 1.2 mm from them)
INSIDE = 0.0003           # the lung lies at least this deep in its sac
CLOSE = 0.004             # fissures and notches of the lung narrower than twice this are bridged
BRIDGE = 0.010            # room between lung and walls narrower than this belongs to the sac
SLIT = 0.012              # the costodiaphragmatic recess: where diaphragm and chest wall are less than this apart
LEAF_MIN = 0.0020         # the least thickness of the sac's leaf in a slit
ROUND = 0.0010            # rounding where the sac starts to follow a wall
MIDDLE = 0.0006           # the two sacs keep this between them where they meet behind the sternum
KEEP = 40000              # triangles kept (build_raw.py brings it down to the part's count)
SCAPULAR = 0.10           # the scapular line's distance from the midline (the model's inferior angle lies at 0.094)
PARAVERTEBRAL = 0.035     # ... and the paravertebral line's
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


join = sdf.join


def reflection_line():
    """The lower end of the pleura round the chest, from the model's ribs: (the chest's middle z, a function
    angle -> height). The angle runs from 0 (front midline) over 90 (side) to 180 degrees (back midline)."""
    T = trimesh.load(os.path.join(ROOT, 'models', 'thorax', 'thorax_full.glb'), process=False).geometry
    S = trimesh.load(os.path.join(ROOT, 'models', 'vertebral_column', 'vertebral_column_full.glb'), process=False).geometry
    U = trimesh.load(os.path.join(ROOT, 'models', 'upper_limb', 'upper_limb_full.glb'), process=False).geometry
    ribs = np.concatenate([np.asarray(g.vertices) for n, g in T.items() if n.startswith('rib_')])
    zc = float(ribs[:, 2].min() + ribs[:, 2].max()) / 2
    cl = np.abs(np.asarray(U['clavicle_r'].vertices)[:, 0])
    x_mcl = float(cl.min() + cl.max()) / 2

    def middle(names, pick):
        v = np.concatenate([np.asarray(T[n].vertices) for n in names])
        v = v[pick(v)]
        return float(v[:, 1].min() + v[:, 1].max()) / 2, float(np.degrees(np.arctan2(np.abs(v[:, 0]).mean(), v[:, 2].mean() - zc)))

    sb = np.asarray(T['sternum_body'].vertices)
    y0 = float(sb[:, 1].min())                                                   # the xiphisternal joint
    y1, a1 = middle(['rib_8_r', 'cartilage.costal_8_r'], lambda v: (np.abs(np.abs(v[:, 0]) - x_mcl) < 0.004) & (v[:, 2] > zc))
    y2, a2 = middle(['rib_10_r'], lambda v: np.abs(v[:, 2] - zc) < 0.004)
    y3, a3 = middle(['rib_11_r'], lambda v: (np.abs(np.abs(v[:, 0]) - SCAPULAR) < 0.004) & (v[:, 2] < zc))
    t12, l1 = np.asarray(S['vertebra_t12'].vertices), np.asarray(S['vertebra_l1'].vertices)
    body = lambda v: v[v[:, 2] > np.percentile(v[:, 2], 60)]                     # noqa: E731
    y4 = (float(body(t12)[:, 1].min()) + float(body(l1)[:, 1].max())) / 2
    r12 = np.asarray(T['rib_12_r'].vertices)
    a4 = float(np.degrees(np.arctan2(PARAVERTEBRAL, r12[np.abs(r12[:, 0]) < PARAVERTEBRAL + 0.01][:, 2].mean() - zc)))
    pts = [(0.0, y0), (8.0, y0), (a1, y1), (a2, y2), (a3, y3), (a4, y4), (180.0, y4)]
    line = PchipInterpolator([p[0] for p in pts], [p[1] for p in pts])
    return zc, line, {'xiphisternal_joint': round(y0, 4), 'midclavicular_rib_8': [round(a1, 1), round(y1, 4)], 'midaxillary_rib_10': [round(a2, 1), round(y2, 4)],
                      'scapular_rib_11': [round(a3, 1), round(y3, 4)], 'paravertebral_t12_l1': [round(a4, 1), round(y4, 4)], 'midclavicular_x': round(x_mcl, 4)}


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def facing(A, B):
    """1 where the grid point lies between two walls that face each other (their fields A, B fall in opposite
    directions), 0 where they do not"""
    dot = np.zeros(A.shape, dtype=np.float32); na = np.zeros_like(dot); nb = np.zeros_like(dot)
    for axis in range(3):
        ga = np.gradient(A, axis=axis); gb = np.gradient(B, axis=axis)
        dot += ga * gb; na += ga * ga; nb += gb * gb
    return smoothstep((-dot / np.maximum(np.sqrt(na * nb), 1e-12) - 0.2) / 0.4)


def build(WORK, side):
    L = np.load(os.path.join(WORK, 'lungs.npz'))
    mine = [(L[safe(n) + '__v'].astype(np.float64), L[safe(n) + '__f'].astype(np.int64)) for n in LOBES if side in n]
    other = [(L[safe(n) + '__v'].astype(np.float64), L[safe(n) + '__f'].astype(np.int64)) for n in LOBES if side not in n]
    room = Room(WORK)
    th = np.load(os.path.join(WORK, 'thymus.npz'))
    thymus = [(th[k + '__v'].astype(np.float64), th[k + '__f'].astype(np.int64)) for k in sorted({n[:-3] for n in th.files if n.endswith('__v')})]
    zc, line, marks = reflection_line()
    log('line of reflection', json.dumps(marks))

    allv = np.concatenate([v for v, f in mine])
    lo = allv.min(0) - 0.014; hi = allv.max(0) + 0.014
    lo[1] = float(line(np.linspace(0, 180, 181)).min()) - 0.004
    grid = sdf.Grid(lo, hi, H)
    log(side, 'grid', grid.n.tolist(), grid.size)
    X = (grid.lo[0] + np.arange(grid.n[0]) * H)[:, None, None]
    Y = (grid.lo[1] + np.arange(grid.n[1]) * H)[None, :, None]
    Z = (grid.lo[2] + np.arange(grid.n[2]) * H)[None, None, :]
    R = {k: grid.eval(lambda P, k=k: room.at(k, P), fill=1.0) for k in 'WMD'}
    least = np.minimum(np.minimum(R['W'], R['M']), R['D'])

    # 1. the lung, bridged, with its gap
    lung = grid.full(1.0); inside = np.zeros(grid.n, dtype=bool)
    for v, f in mine:
        fld, ins = sdf.solid_field(grid, v, f, far=1.0, r=4, local=True)
        lung = np.minimum(lung, fld); inside |= ins
    out_d = ndimage.distance_transform_edt(~inside, sampling=H).astype(np.float32)        # distance to the lung, by the grid
    closed = ndimage.distance_transform_edt(out_d <= CLOSE, sampling=H) >= CLOSE         # the lung with its fissures bridged
    closed |= inside
    c_d = np.maximum(ndimage.distance_transform_edt(~closed, sampling=H).astype(np.float32) - H / 2, 0)
    added = closed & ~inside
    near_added = ndimage.distance_transform_edt(~added, sampling=H) < LUNG_GAP + 3 * H
    exact = np.where(np.abs(lung) < 0.9, lung, np.where(inside, -1.0, out_d)).astype(np.float32)    # (exact near the lung, by the grid beyond)
    sac = np.where(near_added, np.minimum(exact, np.where(closed, -H, c_d)), exact) - LUNG_GAP
    del near_added, added, out_d
    log('lung on the grid, bridged')

    # 2. the room between the lung and the walls
    sac = np.minimum(sac, np.where(closed, 1.0, (c_d + np.maximum(least, 0) - BRIDGE) / 2)).astype(np.float32)
    # 3. the recess: the slit between diaphragm and chest wall, down to the line of reflection
    floor = (line(np.degrees(np.arctan2(np.abs(X), Z - zc))) - Y).astype(np.float32)      # above 0 below the line of reflection
    low = (Y < float(allv[:, 1].min()) + 0.09) & ~closed
    slit = np.where(low, np.maximum((R['D'] + R['W'] - SLIT) / 2, floor), 1.0).astype(np.float32)
    log('recess slit found:', int((slit < 0).sum()), 'grid points')
    sac = np.minimum(sac, slit)
    del slit, low, floor, c_d
    # 4. inside the walls (a leaf in their slits), off the thymus, on its own side of the middle between the two lungs
    c = {k: np.full(grid.n, WALL_GAP, dtype=np.float32) for k in 'WMD'}
    size = int(round(PINCH / H)) + 1
    for a, b in (('W', 'D'), ('W', 'M')):
        w = R[a] + R[b]                                                          # the slit's width
        wide = ndimage.minimum_filter(ndimage.maximum_filter(w, size=size), size=size)      # ... with its pinches levelled
        leaf = LEAF_MIN * smoothstep((wide - SHUT[0]) / (SHUT[1] - SHUT[0]))
        cab = WALL_GAP + facing(R[a], R[b]) * (np.maximum(np.minimum(WALL_GAP, (w - leaf) / 2), -DIP - INSIDE) - WALL_GAP)
        c[a] = np.minimum(c[a], cab); c[b] = np.minimum(c[b], cab)
        del cab, w, wide, leaf
    for k in 'WMD':
        sac = join(sac, c[k] - R[k], ROUND, 1)
    del c
    for v, f in thymus:
        m = (sac < 2 * H) & grid.box(v.min(0), v.max(0), pad=0.004)
        d = grid.eval(lambda P: sdf.signed_closest(v, f)(P)[0], where=m, fill=1.0)
        sac = np.where(m, join(sac, WALL_GAP - d, ROUND, 1), sac)
    ov = np.concatenate([v for v, f in other]); off = np.cumsum([0] + [len(v) for v, f in other])[:-1]
    of_ = np.concatenate([f + o for (v, f), o in zip(other, off)])
    mid = (sac < 2 * H) & (np.abs(X) < 0.05) & (exact > -2 * H)
    d_other = grid.eval(sdf.distance(ov, of_), where=mid, fill=1.0)
    sac = np.where(mid, np.maximum(sac, (np.maximum(exact, 0) - d_other + MIDDLE) / 2), sac).astype(np.float32)
    sac = np.minimum(sac, np.where(np.abs(lung) < 0.9, lung, 1.0) - INSIDE)      # (the lung always inside)
    del d_other, mid

    # 5. joined to the lung, no hollows
    lab, n = ndimage.label(sac < 0)
    keep = lab == np.bincount(lab[inside]).argmax()
    keep = ndimage.binary_fill_holes(keep)
    sac = np.where(keep, np.minimum(sac, -1e-5), np.maximum(sac, H)).astype(np.float32)
    del lab, keep
    sac = ndimage.gaussian_filter(np.clip(sac, -3 * H, 3 * H), 0.7)
    pv, pf = sdf.mesh(sac, grid)
    pv, pf, vols = sdf.keep_big(pv, pf, min_share=0.5)
    full = trimesh.Trimesh(pv, pf, process=False)
    log('sac', len(pf), 'triangles, watertight', full.is_watertight, 'volume cm3', round(abs(full.volume) * 1e6, 1))
    pv, pf = decimate(pv, pf, KEEP)
    tm = trimesh.Trimesh(pv, pf, process=False)

    # how it sits
    at = sdf.signed_closest(pv, pf)
    lv = np.concatenate([np.concatenate([v, v[f].mean(1)]) for v, f in mine])
    s_l = at(lv)[0]
    P = np.concatenate([pv, pv[pf].mean(1)])
    firm = chest(WORK, log=log)
    for v, f in thymus:
        firm.solid('thymus', v, f)
    S, _, G = firm.at(P)
    RP = np.minimum(np.minimum(room.at('W', P), room.at('M', P)), room.at('D', P))
    a = np.degrees(np.arctan2(np.abs(pv[:, 0]), pv[:, 2] - zc))
    lowest = {f'{k}-{k + 30}': round(float(pv[(a >= k) & (a < k + 30), 1].min()), 4) for k in range(0, 180, 30) if ((a >= k) & (a < k + 30)).any()}
    wanted = {f'{k}-{k + 30}': round(float(line(np.linspace(k, k + 30, 31)).min()), 4) for k in range(0, 180, 30)}
    report = {'side': side, 'grid_step_mm': H * 1000, 'triangles': int(len(pf)), 'watertight': bool(tm.is_watertight), 'handles': int(1 - tm.euler_number // 2),
              'volume_cm3': round(abs(full.volume) * 1e6, 1), 'pieces_dropped': int((vols < 0.5 * vols.max()).sum()),
              'line_of_reflection': marks, 'lowest_point_by_sector_of_30_degrees_front_to_back': lowest, 'line_of_reflection_lowest_by_sector': wanted,
              'lung_points_outside': int((s_l > 0).sum()), 'lung_least_depth_mm': round(float(-s_l.max()) * 1000, 2),
              'nearest_smooth_wall_mm': round(float(RP.min()) * 1000, 2), 'share_of_surface_inside_a_smooth_wall': round(float((RP < 0).mean()), 4),
              'nearest_neighbour_mm': round(float(S.min()) * 1000, 2), 'places_inside_a_neighbour': int((S < 0).sum()),
              'nearest_by_group_mm': {firm.groups[g]: round(float(S[G == g].min()) * 1000, 2) for g in np.unique(G) if S[G == g].min() < 0.0003},
              'bbox': [pv.min(0).round(5).tolist(), pv.max(0).round(5).tolist()]}
    np.savez_compressed(os.path.join(WORK, f'pleura_{side}.npz'), pleura__v=pv, pleura__f=pf.astype(np.int32))
    json.dump(report, open(os.path.join(WORK, f'pleura_{side}_report.json'), 'w'), indent=1)
    log(json.dumps(report))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a not in ('right', 'left')]
    sides = [a for a in sys.argv[1:] if a in ('right', 'left')] or ['right', 'left']
    for s in sides:
        build(args[0] if args else WORK_DEFAULT, s)
