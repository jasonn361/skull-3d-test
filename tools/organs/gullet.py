"""The lower oesophagus led through the opening of the app's diaphragm and past the aorta (step 10, called by
build_raw.py).

Z-Anatomy's oesophagus passes its own diaphragm a few millimetres beside the oesophageal hiatus: seen in slices, it
lies up to 3.5 mm in the muscle between y 1.200 and 1.239, first too far to the right in the opening itself, then,
below it, too far back in the crura. Behind the heart (y 1.24 to 1.30) it also lies up to 3.2 mm in the descending
aorta. The muscle's opening and the aorta are where they are, so the tube gives way: every height between FROM and TO
is moved sideways as a whole (its shape and width stay), by the smallest shift that takes it GAP off the diaphragm,
the vertebrae, the aorta, the sac of the heart and the pleural sacs, with the shifts of neighbouring heights as alike
as possible (the cheapest path through all heights, then smoothed). In the opening itself (HIATUS) it asks for MIDDLE on
every side instead of GAP: there the tube stands in the middle of the hole, not against one of its rims. The tube's lower
end keeps the place END gives it, whatever changes above: the stomach is fitted to it. Where the way is narrower than the tube (between
the aorta, the heart's sac and the right pleura, by up to half a millimetre), its wall is pressed in by what is
missing. Above TO nothing moves: there the heart, the airway and the sacs were fitted to the source's own oesophagus.

Used as: v = gullet.through_the_hiatus(v, WORK)"""
import os, sys, json
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import tube_mesh  # noqa: E402

FROM, TO = 1.190, 1.313      # the heights (y) in which it may move; at TO it is back in the source's place
STEP = 0.003                 # one height every
GAP = 0.0005                 # wanted distance from its neighbours
FAR = 0.008                  # the farthest shift tried
GRID = 0.0005                # shifts tried in steps of this
STIFF = 6.0                  # how strongly neighbouring heights hold together (against the size of the shift, 1)
HIATUS = (1.226, 1.250)      # the heights of the opening in the diaphragm
MIDDLE = 0.0020              # ... and the distance from its rims the tube asks for there (the hole is 3 to 4 mm wider than the tube)
END = ((0.0, 0.0010), (0.0, 0.0010), (0.0, 0.0015))   # the shifts (x, z) of the lowest heights, from FROM up


def neighbours(WORK):
    import trimesh
    out = []
    for path, starts in (('models/thorax_muscles/muscles_full.glb', ('muscle.diaphragm',)), ('models/vertebral_column/vertebral_column_full.glb', ('vertebra_t1', 'vertebra_t9', 'vertebra_t8', 'vertebra_l1'))):
        for name, g in trimesh.load(os.path.join(ROOT, path), process=False).geometry.items():
            if name.startswith(starts):
                out.append((name, np.asarray(g.vertices, dtype=np.float64), np.asarray(g.faces, dtype=np.int64)))
    curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    for i, line in enumerate(curves['Thoracic aorta']['lines']):
        out.append((f'aorta {i}', *tube_mesh(line)))
    for file, key in (('pericardium', 'pericardium'), ('pleura_right', 'pleura'), ('pleura_left', 'pleura')):
        d = np.load(os.path.join(WORK, file + '.npz'))
        out.append((file, d[key + '__v'].astype(np.float64), d[key + '__f'].astype(np.int64)))
    return out


def clearance(P, solids):
    """the least distance of the points from the solids (below 0 inside one)"""
    s = np.full(len(P), 1.0)
    for _, v, f in solids:
        near = ((P > v.min(0) - 0.01) & (P < v.max(0) + 0.01)).all(1)
        if near.any():
            s[near] = np.minimum(s[near], sdf.signed_closest(v, f)(P[near])[0])
    return s


def off(P, solids, gap, tries=8, reach=0.0025):
    """the points moved off the solids, by what is missing to `gap`, their neighbours within `reach` along with them"""
    from scipy.spatial import cKDTree
    P = P.copy()
    for _ in range(tries):
        push = np.zeros(P.shape)
        for _, v, f in solids:
            near = np.flatnonzero(((P > v.min(0) - 0.003) & (P < v.max(0) + 0.003)).all(1))
            if not len(near):
                continue
            s, n = sdf.signed_closest(v, f)(P[near])
            m = s < gap
            push[near[m]] += n[m] * (gap - s[m] + 0.00005)[:, None]
        size = np.linalg.norm(push, axis=1)
        if size.max() < 1e-6:
            break
        src = np.flatnonzero(size > 0)
        d = cKDTree(P[src]).sparse_distance_matrix(cKDTree(P), reach, output_type='coo_matrix')
        w = 1 - d.data / reach
        soft = np.zeros(P.shape); tot = np.zeros(len(P))
        np.add.at(soft, d.col, push[src][d.row] * w[:, None]); np.add.at(tot, d.col, w)
        soft /= np.maximum(tot, 1.0)[:, None]
        P += np.where(size[:, None] > 0, push, soft)
    return P


def through_the_hiatus(v, WORK, log=print):
    solids = neighbours(WORK)
    ys = np.arange(FROM, TO + STEP / 2, STEP)
    way = way_past(v, solids, ys)
    at = PchipInterpolator(ys, way, axis=0)
    out = v.copy()
    m = v[:, 1] < TO
    sh = at(np.clip(v[m, 1], FROM, TO))
    out[m, 0] += sh[:, 0]; out[m, 2] += sh[:, 1]
    out[m] = off(out[m], solids, GAP / 2)                                        # (what is still too near where the way is narrow)
    c0, c1 = clearance(v[m], solids), clearance(out[m], solids)
    log('oesophagus at the hiatus: nearest neighbour', round(float(c0.min()) * 1000, 2), '->', round(float(c1.min()) * 1000, 2), 'mm; farthest shift',
        round(float(np.linalg.norm(way, axis=1).max()) * 1000, 1), 'mm; shifts (y: right-left, front-back mm)',
        {round(float(y), 3): [round(float(a) * 1000, 1) for a in w] for y, w in zip(ys[::3], way[::3])})
    return out


def way_past(v, solids, ys):
    """the shift (x, z) of every height that takes the tube GAP off its neighbours, in the diaphragm's opening MIDDLE off them"""
    k = np.arange(-int(FAR / GRID), int(FAR / GRID) + 1) * GRID
    shifts = np.array([(dx, dz) for dx in k for dz in k if dx * dx + dz * dz <= FAR * FAR])
    cost = np.zeros((len(ys), len(shifts)))
    size = (shifts ** 2).sum(1) * 1e6
    for i, y in enumerate(ys):
        s = v[np.abs(v[:, 1] - y) < STEP * 0.75]
        if not len(s):
            cost[i] = size
            continue
        P = (s[None] + np.stack([shifts[:, 0], np.zeros(len(shifts)), shifts[:, 1]], 1)[:, None]).reshape(-1, 3)
        c = clearance(P, solids).reshape(len(shifts), -1).min(1)
        cost[i] = size + np.maximum(GAP - c, 0) * 1e3 * 100
        if HIATUS[0] <= y <= HIATUS[1]:
            cost[i] += np.maximum(MIDDLE - c, 0) * 1e3 * 400
    for i, end in enumerate(END):
        cost[i] = np.where(np.linalg.norm(shifts - end, axis=1) < 1e-6, 0, 1e9)
    cost[-1] = np.where(size == 0, 0, 1e9); cost[-2] = np.where(size <= 0.3, cost[-2], 1e9)
    pair = ((shifts[:, None] - shifts[None]) ** 2).sum(2) * 1e6 * STIFF
    best = cost[0].copy(); back = []
    for i in range(1, len(ys)):
        t = best[:, None] + pair
        b = t.argmin(0); back.append(b); best = t[b, np.arange(len(shifts))] + cost[i]
    path = [int(best.argmin())]
    for b in back[::-1]:
        path.append(int(b[path[-1]]))
    way = shifts[path[::-1]]
    return np.stack([gaussian_filter1d(way[:, 0], 1.0, mode='nearest'), gaussian_filter1d(way[:, 1], 1.0, mode='nearest')], 1)


if __name__ == '__main__':
    from sources import WORK as WORK_DEFAULT, load_src
    W = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    through_the_hiatus(load_src('Oesophagus', W)[0], W)
