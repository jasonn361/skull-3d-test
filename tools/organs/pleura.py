"""Step 8: the pleura (màng phổi), one closed sac per side: the parietal pleura with the lung inside it.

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
2. plus the room between the lung and its firm neighbours (neighbours.py, and the thymus) wherever that room is
   narrower than BRIDGE: there the sac lies on the wall, on the diaphragm, on the mediastinum, not on the lung;
3. plus the recess: the slit between the diaphragm and the chest wall (narrower than SLIT) above the line of
   reflection;
4. the whole kept WALL_GAP off every firm neighbour and on its own side of the middle between the two lungs;
   what is not joined to the lung is dropped, leaves thinner than THIN too.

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
from neighbours import chest, Firm, MODELS  # noqa: E402
from sources import WORK as WORK_DEFAULT, safe, LOBES  # noqa: E402

H = 0.00075               # grid step
LUNG_GAP = 0.0008         # the sac's distance from the lung it holds
WALL_GAP = 0.0005         # ... and from a firm neighbour (lungs.py keeps the lung 1.6 mm from them)
CLOSE = 0.004             # fissures and notches of the lung narrower than twice this are bridged
BRIDGE = 0.010            # room between lung and neighbours narrower than this belongs to the sac
SLIT = 0.012              # the recess: where diaphragm and chest wall are less than this apart
THIN = 0.0012             # leaves thinner than this are dropped
ROUND = 0.0010            # rounding where the sac starts to follow a neighbour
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


def build(WORK, side):
    L = np.load(os.path.join(WORK, 'lungs.npz'))
    mine = [(L[safe(n) + '__v'].astype(np.float64), L[safe(n) + '__f'].astype(np.int64)) for n in LOBES if side in n]
    other = [(L[safe(n) + '__v'].astype(np.float64), L[safe(n) + '__f'].astype(np.int64)) for n in LOBES if side not in n]
    firm = chest(WORK, log=log)
    th = np.load(os.path.join(WORK, 'thymus.npz'))
    for k in sorted({n[:-3] for n in th.files if n.endswith('__v')}):
        firm.solid('thymus', th[k + '__v'], th[k + '__f'])
    wall, dia = Firm(), Firm()                      # the chest wall and the diaphragm on their own, for the recess
    for path, rules in MODELS[:3]:
        for name, g in trimesh.load(os.path.join(ROOT, path), process=False).geometry.items():
            group = next((grp for start, grp in rules.items() if name.startswith(start)), None)
            if group == 'diaphragm':
                dia.solid(group, g.vertices, g.faces)
            elif group:
                wall.solid(group, g.vertices, g.faces)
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
    A = np.where(near_added, np.minimum(exact, np.where(closed, -H, c_d)), exact) - LUNG_GAP
    del near_added, added
    log('lung on the grid, bridged')

    # 3. the recess: the slit between diaphragm and chest wall, above the line of reflection
    floor = (line(np.degrees(np.arctan2(np.abs(X), Z - zc))) - Y).astype(np.float32)      # above 0 below the line of reflection
    low = (Y < float(allv[:, 1].min()) + 0.07) & (floor < 2 * H) & ~closed
    d_dia = grid.eval(dia.signed, where=low, fill=1.0)
    cand = low & (d_dia < SLIT) & (d_dia > 0)
    d_wall = grid.eval(wall.signed, where=cand, fill=1.0)
    C = np.where(cand, np.maximum((d_dia + d_wall - SLIT) / 2, floor), 1.0).astype(np.float32)
    cand &= C < 2 * H
    del low, d_dia, d_wall
    log('recess slit found:', int((C < 0).sum()), 'grid points')

    # 2. the room between the lung and its neighbours, and 4. the neighbours themselves
    near = ((c_d <= BRIDGE + 2 * H) & ~closed) | cand | (closed & ~inside)
    d_firm = grid.eval(firm.signed, where=near, fill=1.0)
    log('neighbours read at', int(near.sum()), 'grid points')
    B = np.where(near & ~closed, (c_d + np.maximum(d_firm, 0) - BRIDGE) / 2, 1.0).astype(np.float32)
    sac = np.minimum(np.minimum(A, B), C)
    sac = np.where(near, join(sac, WALL_GAP - d_firm, ROUND, 1), sac)
    # ... its own side of the middle between the two lungs
    ov = np.concatenate([v for v, f in other]); off = np.cumsum([0] + [len(v) for v, f in other])[:-1]
    of_ = np.concatenate([f + o for (v, f), o in zip(other, off)])
    mid = (sac < 2 * H) & (np.abs(X) < 0.05) & (exact > -2 * H)
    d_other = grid.eval(sdf.distance(ov, of_), where=mid, fill=1.0)
    sac = np.where(mid, np.maximum(sac, (np.maximum(exact, 0) - d_other + MIDDLE) / 2), sac).astype(np.float32)
    sac = np.minimum(sac, np.where(np.abs(lung) < 0.9, lung, 1.0) - 0.0003)      # (the lung always inside)
    del A, B, C, d_other, mid

    # joined to the lung, no thin leaves, no hollows
    lab, n = ndimage.label(sac < 0)
    keep = lab == np.bincount(lab[inside]).argmax()
    r_open = max(int(round(THIN / 2 / H)), 1)
    zz = np.arange(-r_open, r_open + 1)
    ball = (zz[:, None, None] ** 2 + zz[None, :, None] ** 2 + zz[None, None, :] ** 2) <= r_open ** 2
    keep = ndimage.binary_opening(keep, ball) | inside
    lab, n = ndimage.label(keep)
    keep = lab == np.bincount(lab[inside]).argmax()
    keep = ndimage.binary_fill_holes(keep)
    sac = np.where(keep, np.minimum(sac, -1e-5), np.maximum(sac, H)).astype(np.float32)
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
    S, _, G = firm.at(P)
    a = np.degrees(np.arctan2(np.abs(pv[:, 0]), pv[:, 2] - zc))
    lowest = {f'{k}-{k + 30}': round(float(pv[(a >= k) & (a < k + 30), 1].min()), 4) for k in range(0, 180, 30) if ((a >= k) & (a < k + 30)).any()}
    report = {'side': side, 'grid_step_mm': H * 1000, 'triangles': int(len(pf)), 'watertight': bool(tm.is_watertight), 'volume_cm3': round(abs(full.volume) * 1e6, 1),
              'line_of_reflection': marks, 'lowest_point_by_sector_of_30_degrees_front_to_back': lowest,
              'lung_points_outside': int((s_l > 0).sum()), 'lung_least_depth_mm': round(float(-s_l.max()) * 1000, 2),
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
