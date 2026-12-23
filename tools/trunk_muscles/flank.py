"""Latissimus dorsi: its front border lies on the external oblique, and its slips to the ribs lie between that muscle's slips.

In the body the latissimus covers the hindmost slips of the external oblique; its border runs down over them to the iliac
crest, where the lumbar triangle lies between the two (VTT p. 61, and p. 67, fig. 3.20). Its own slips from the last ribs
(VTT p. 68) lie between those of the external oblique, tip beside tip. In the atlas the border sinks up to 5 mm into the
external oblique between the 10th and the 11th rib, and three slips run through that muscle's tips, so the external oblique
came through the latissimus as a lump with a ragged edge at the side of the trunk.

The atlas gives the muscle as three closed bodies: the parts from the spine, from the iliac crest and from the ribs. Both
muscles are seen from the axis of the trunk (angle, height, distance):

  border   where the deep face of the iliac part lies nearer to the axis than the outer face of the external oblique, the
           sheet goes out by the difference. A smooth bump over these places, REACH wide, carries the whole thickness, so
           the sheet keeps its shape; what lies deeper than DEPTH stays where it is
  slips    the end of every slip on its rib (ON) goes back along the rib until it lies behind the external oblique's slip there
           (GAP); it gets narrower that way (SHARE). The rest of the rib part follows its ends like a taut skin, up to HOLD,
           and nothing of it comes out through the sheet over it

  top      the upper border begins at the spinous process of T6 (VTT p. 68), in the atlas at T7: spines.py moves the part from the spine

The border is laid on the external oblique of its own level; the slips of the light levels go as those of the close-up one.
Where the rib part lies on the ribs its triangles, up to 25 mm long, are cut to FINE: the painted origins of its slips are as wide as a
rib, and their edges ran in teeth. That changes neither the shape nor the shading.
The shape is read from git (SOURCE), so the tool can run again at any time;
the external oblique, the ribs and the intercostal muscles are read as they are.

    /tmp/v/bin/python tools/trunk_muscles/flank.py [--check]      (numpy, scipy, trimesh, embreex; after spines.py)
then  WORK=<any folder> python tools/soft_landmarks/build.py back_muscles --only muscle.latissimus_dorsi_r,muscle.latissimus_dorsi_l
and   python tools/landmark_levels/levels.py back_muscles      (the areas on the light models)
--check writes nothing and exits 1 when the external oblique comes through, or the stored models are not what the tool makes."""
import json, os, subprocess, sys, tempfile
import numpy as np
import trimesh
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
import spines  # noqa: E402
from sps_ribs import shade  # noqa: E402

SOURCE = 'c40207c'                      # the latissimus as the atlas has it
DIR = 'models/back_muscles'; PART = 'muscle.latissimus_dorsi_'; WALL = 'models/thorax_muscles'; OVER = 'muscle.external_oblique_'
LEVELS = ('full', 'medium', 'low')
AXIS = 20.0; ROUND = 130.0              # mm: z of the upright axis the flank is seen from; its distance from the flank (angles are kept as arcs at this distance)
STEP = 0.5; Y = np.arange(1040., 1215.1, STEP); A = np.arange(np.radians(4) * ROUND, np.radians(66) * ROUND, STEP)       # the grid: height, arc from the side to the back
CLEAR = {'full': 0.3, 'medium': 0.4, 'low': 0.6}      # mm the deep face of the sheet keeps from the external oblique
SHEET = 9.0                             # mm: two faces of the iliac part this close are the two faces of its sheet
DEPTH = (8.0, 15.0)                     # mm under the outer face: down to the first the points go all the way, from the second on they stay
REACH = 48.0                            # mm: how far round a place the sheet goes out with it
TOP = 1138.0                            # mm: above this height the rib part lies over the slip of the 9th rib and stays there
GAP = 1.5                               # mm between the slips of the two muscles
ON = 1.5                                # mm: a point of a slip this close to the outer face of a rib lies on it
SHARE = 0.2                             # of the way the front of a slip's end goes back along its rib, its hind end goes too
HOLD = 1180.0                           # mm: from this height on the rib part stays where it is
LOOSE = 0.01                            # how fast the movement dies out along the muscle
FINE = {'full': 4.5, 'medium': 7.0}     # mm: longest edge of the rib part where it lies this near to ribs 9 to 12
AT_RIB = 7.0
ROUNDS = 8


def git_glb(level):
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile(suffix='.glb') as t:
        t.write(raw); t.flush(); return IX.parts_of(*IX.read_glb(t.name))


def stored(path):
    return IX.parts_of(*IX.read_glb(os.path.join(ROOT, path)))


def shape(d):
    return np.asarray(d['POSITION'], float) * 1000, np.asarray(d['indices']).reshape(-1, 3)


def rolled(p, side):
    """height, arc, distance from the axis"""
    x = -p[:, 0] if side == 'r' else p[:, 0]; return np.stack([p[:, 1], np.arctan2(AXIS - p[:, 2], x) * ROUND, np.hypot(x, p[:, 2] - AXIS)], 1)


def unrolled(q, side):
    a = q[:, 1] / ROUND; return np.stack([q[:, 2] * np.cos(a) * (-1 if side == 'r' else 1), q[:, 0], AXIS - q[:, 2] * np.sin(a)], 1)


def faces(p, t, side, deep=False):
    """how far from the axis the outer face lies at every place of the grid (nan: nothing there); with deep the face under it too, where the two are one sheet"""
    h, a = np.meshgrid(Y, A / ROUND, indexing='ij'); s = -1 if side == 'r' else 1
    o = np.stack([0 * h, h, 0 * h + AXIS], -1).reshape(-1, 3); d = np.stack([s * np.cos(a), 0 * a, -np.sin(a)], -1).reshape(-1, 3)
    at, ray, _ = trimesh.Trimesh(p, t, process=False).ray.intersects_location(o, d, multiple_hits=True)
    r = np.linalg.norm(at - o[ray], axis=1); k = np.lexsort((-r, ray)); ray, r = ray[k], r[k]; first = np.r_[True, ray[1:] != ray[:-1]]
    out = np.full(len(o), np.nan); out[ray[first]] = r[first]
    if not deep: return out.reshape(h.shape)
    low = np.full(len(o), np.nan); i = np.nonzero(first)[0] + 1; i = i[i < len(r)]; i = i[~first[i]]; low[ray[i]] = r[i]; low[out - low > SHEET] = np.nan
    return out.reshape(h.shape), low.reshape(h.shape)


def cell(q):
    return np.clip(np.rint((q[:, 0] - Y[0]) / STEP).astype(int), 0, len(Y) - 1), np.clip(np.rint((q[:, 1] - A[0]) / STEP).astype(int), 0, len(A) - 1)


def at(G, q):
    return ndi.map_coordinates(G, [(q[:, 0] - Y[0]) / STEP, (q[:, 1] - A[0]) / STEP], order=1, mode='nearest')


def bodies(p, t):
    """which of the three bodies every point belongs to: spine, iliac crest, ribs"""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]]]); n, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(p),) * 2), directed=False)
    if n != 3: raise SystemExit(f'the latissimus has {n} bodies, not 3')
    ribs = max(range(n), key=lambda i: np.abs(p[l == i][:, 0]).min()); crest = min(range(n), key=lambda i: p[l == i][:, 1].min())
    return np.where(l == ribs, 'r', np.where(l == crest, 'c', 's'))


def lifted(p, t, kind, wall, level, side):
    """the points with the border of the iliac part on the external oblique; what is left in it"""
    q = rolled(p, side); start = q[:, 2].copy(); mine = t[(kind[t] == 'c').all(1)]; h, b = np.meshgrid(Y, A, indexing='ij'); grid = np.stack([h.ravel(), b.ravel()], 1)
    outer, _ = faces(p, mine, side, True); have = np.isfinite(outer.ravel()); far, i = cKDTree(grid[have]).query(q[:, :2])
    x = np.clip((DEPTH[1] - (outer.ravel()[have][i] - start)) / (DEPTH[1] - DEPTH[0]), 0, 1); share = x * x * (3 - 2 * x) * (far < 12); way = np.zeros(len(p))
    for _ in range(ROUNDS):
        _, deep = faces(unrolled(q, side), mine, side, True); need = np.nan_to_num(wall + CLEAR[level] - deep, nan=0.0).clip(0)
        if need.max() <= 0.02: break
        few = need[::4, ::4]; k = np.argwhere(ndi.maximum_filter(need, 4)[::4, ::4] > 0.02); size = ndi.maximum_filter(need, 4)[::4, ::4][tuple(k.T)]      # (a coarser grid is enough for a smooth bump)
        i, j = np.indices(few.shape); bump = np.zeros(few.shape)
        for (a, c), v in zip(k, size): bump = np.maximum(bump, v * np.clip(1 - ((i - a) ** 2 + (j - c) ** 2) * (4 * STEP / REACH) ** 2, 0, 1) ** 2)
        bump = ndi.gaussian_filter(bump, 2.0); bump *= need.max() / max(bump[tuple(k[size.argmax()])], 0.3 * need.max())
        way += ndi.map_coordinates(bump, [(q[:, 0] - Y[0]) / (4 * STEP), (q[:, 1] - A[0]) / (4 * STEP)], order=1, mode='constant') * share; q[:, 2] = start + way
    return unrolled(q, side), float(need.max())


def crossed(p, t, side):
    """where the deep face of a sheet has come out through its outer face: by how much, and which triangles"""
    a = A / ROUND; h, a = np.meshgrid(Y, a, indexing='ij'); s = -1 if side == 'r' else 1; o = np.stack([0 * h, h, 0 * h + AXIS], -1).reshape(-1, 3); d = np.stack([s * np.cos(a), 0 * a, -np.sin(a)], -1).reshape(-1, 3)
    m = trimesh.Trimesh(p, t, process=False); at_, ray, tri = m.ray.intersects_location(o, d, multiple_hits=True); r = np.linalg.norm(at_ - o[ray], axis=1); k = np.lexsort((-r, ray)); ray, r, tri = ray[k], r[k], tri[k]
    i = np.nonzero(np.r_[True, ray[1:] != ray[:-1]] & ((m.face_normals[tri] * d[ray]).sum(1) < 0))[0]; i = i[(i + 1 < len(r))]; i = i[ray[i + 1] == ray[i]]; return r[i] - r[i + 1], tri[i]


def apart(p, t, kind, side):
    """the two faces of the lightest sheet are only tenths of a millimetre apart: a deep face that came out through the outer one goes back in"""
    mine = t[(kind[t] == 'c').all(1)]
    for _ in range(ROUNDS):
        gap, tri = crossed(p, mine, side)
        if not len(gap) or gap.max() < 0.01: break
        down = np.zeros(len(p)); np.maximum.at(down, mine[tri].ravel(), np.repeat(gap + 0.1, 3)); q = rolled(p, side); q[:, 2] -= down; p = unrolled(q, side)
    return p


def beside(p, t, kind, wall, bed, side):
    """the rib part's slips between the external oblique's: their ends go back along their ribs, the rest follows"""
    I = np.nonzero(kind == 'r')[0]; n = len(I); back = np.full(len(p), -1); back[I] = np.arange(n); f = back[t[(kind[t] == 'r').all(1)]]; q = rolled(p, side)[I]; go = np.zeros((n, 3)); fixed = q[:, 0] > HOLD
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); w = 1 / np.linalg.norm(p[I][e[:, 0]] - p[I][e[:, 1]], axis=1).clip(0.5)
    W = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); W = diags(1 / np.asarray(W.sum(1)).ravel()) @ W
    other = np.isfinite(wall) & (Y[:, None] < TOP)
    for G in bed:
        have = np.isfinite(G); G = filled(G); on = (np.abs(q[:, 2] - at(G, q)) < ON) & have[cell(q)]; iy, ia = np.nonzero(have & (A > 45) & (A < 125))
        if on.sum() < 5: continue
        a = np.arctan(np.polyfit(A[ia], Y[iy], 1)[0]); u = q[on, 1] * np.cos(a) + q[on, 0] * np.sin(a); iy, ia = np.nonzero(have & other); end = (A[ia] * np.cos(a) + Y[iy] * np.sin(a)).max() + GAP        # u: along the rib, back
        first, last = u.min(), u.max(); more = max(end - first, 0); new = first + more + (u - first) * (last + SHARE * more - first - more) / (last - first)
        x = q[on].copy(); x[:, 1] += (new - u) * np.cos(a); x[:, 0] += (new - u) * np.sin(a); x[:, 2] += at(G, x) - at(G, q[on]); go[on] = x - q[on]; fixed |= on
    free = ~fixed; M = (diags(np.ones(n)) - diags(np.full(n, 1 - LOOSE)) @ W).tocsr(); go[free] = np.stack([spsolve(M[free][:, free].tocsc(), -(M[free][:, fixed] @ go[fixed, c])) for c in range(3)], 1)
    new = q + go; far = np.linalg.norm(go, axis=1); _, under = faces(p, t[(kind[t] == 'c').all(1)], side, True)
    top = at(np.nan_to_num(ndi.minimum_filter(np.nan_to_num(under, nan=1e3), 3), nan=1e3), new); over = (top < 9e2) & (new[:, 2] > top - 0.2) & (far > 0.05); new[over, 2] = top[over] - 0.2
    p = p.copy(); p[I] = unrolled(new, side); return p


def filled(G):
    return G[tuple(ndi.distance_transform_edt(np.isnan(G), return_distances=False, return_indices=True))]


def ground(side, level):
    """the outer faces of the ribs the slips end on"""
    B = stored(f'models/thorax/thorax_{level}.glb'); return [faces(*shape(B[f'rib_{i}_{side}']), side) for i in range(9, 13)]


def followed(p, t, kind, close, side):
    """a light level's rib part goes where the close-up one goes: by the nearest place of that shape"""
    old, new, f = close; I = np.nonzero(kind == 'r')[0]; q = rolled(p, side); m = trimesh.Trimesh(old, f, process=False); near, _, tri = trimesh.proximity.closest_point(m, p[I])
    b = trimesh.triangles.points_to_barycentric(old[f[tri]], near).clip(0, 1); b /= b.sum(1, keepdims=True); way = ((rolled(new, side) - rolled(old, side))[f[tri]] * b[..., None]).sum(1); q[I] += way
    _, under = faces(p, t[(kind[t] == 'c').all(1)], side, True); top = at(np.nan_to_num(ndi.minimum_filter(np.nan_to_num(under, nan=1e3), 3), nan=1e3), q[I]); over = (top < 9e2) & (q[I, 2] > top - 0.2) & (np.linalg.norm(way, axis=1) > 0.05)
    q[I[over], 2] = top[over] - 0.2; return unrolled(q, side)


def finer(d, level, side):
    """the part with the triangles of its rib part cut at the middle of their edges until none is longer than FINE where it lies on the ribs"""
    if level not in FINE: return d
    t = np.asarray(d['indices']).reshape(-1, 3); d = {k: np.asarray(v, float) for k, v in d.items() if k != 'indices'}; kind = bodies(d['POSITION'] * 1000, t); mine = (kind[t] == 'r').all(1)
    ribs = stored('models/thorax/thorax_full.glb'); near = cKDTree(np.concatenate([shape(ribs[f'rib_{i}_{side}'])[0] for i in range(9, 13)]))
    while True:
        p = d['POSITION'] * 1000; e = np.sort(np.stack([t, np.roll(t, -1, 1)], -1), -1); ends, of = np.unique(e.reshape(-1, 2), axis=0, return_inverse=True); of = of.reshape(-1, 3)
        long = np.zeros(len(ends), bool); long[of[mine]] = True; mid = p[ends].mean(1); size = np.linalg.norm(p[ends[:, 0]] - p[ends[:, 1]], axis=1); long &= size > FINE[level]; long[long] = near.query(mid[long])[0] < AT_RIB
        if not long.any(): break
        longest = of[np.arange(len(t)), size[of].argmax(1)]; had = 0
        while had < long.sum(): had = long.sum(); long[longest[long[of].any(1)]] = True      # (a triangle is cut at its longest edge first, or the cutting never ends)
        new = np.where(long, len(p) + np.cumsum(long) - 1, -1); d = {k: np.concatenate([v, v[ends[long]].mean(1)]) for k, v in d.items()}; p = d['POSITION'] * 1000; cut, own = [], []
        for (a, b, c), m, q in zip(t, new[of], mine):
            k = (m >= 0).sum()
            if k in (1, 2):      # (turned so that the first edge is cut, and with two of them the third is not)
                i = int(np.argmax(m >= 0)) if k == 1 else (int(np.argmin(m >= 0)) + 1) % 3; (a, b, c), m = np.roll((a, b, c), -i), np.roll(m, -i)
            if k == 0: some = [(a, b, c)]
            elif k == 1: some = [(a, m[0], c), (m[0], b, c)]
            elif k == 3: some = [(a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2])]
            else: some = [(m[0], b, m[1])] + ([(a, m[0], m[1]), (a, m[1], c)] if np.linalg.norm(p[a] - p[m[1]]) < np.linalg.norm(p[m[0]] - p[c]) else [(a, m[0], c), (m[0], m[1], c)])
            cut += some; own += [q] * len(some)
        t, mine = np.array(cut), np.array(own)
    for k in ('NORMAL', '_SNORMAL'): d[k] /= np.linalg.norm(d[k], axis=1, keepdims=True).clip(1e-9)
    return {**d, 'indices': t}


def made(close={}):
    """the points of every level and side: (level, side): the part as it was, its points now, mm of it still in the external oblique"""
    out, back = {}, {}
    for level in LEVELS:
        old = git_glb(level); muscles = stored(f'{WALL}/muscles_{level}.glb')
        for side in 'rl':
            d = old[PART + side]; p0, t = shape(d); kind = bodies(p0, t); wall = faces(*shape(muscles[OVER + side]), side); p, left = lifted(p0, t, kind, wall, level, side); p = apart(p, t, kind, side)
            if level == 'full':
                border = p.copy(); p = beside(p, t, kind, wall, ground(side, level), side); close[side] = border, p, t[(kind[t] == 'r').all(1)]
            else:
                p = followed(p, t, kind, close[side], side)
            far = np.linalg.norm(p - p0, axis=1); out[level, side] = d, p / 1000, left; back[level, side] = np.nonzero(kind == 's')[0]
            print(f'{level:6s} {side}  points moved {int((far > 0.05).sum())} of {len(p)}; border: up to {far[kind == "c"].max():.1f} mm, still in the external oblique {left:.2f} mm; slips: up to {far[kind == "r"].max():.1f} mm')
    shapes = {}
    for key, I in back.items():
        d, p, _ = out[key]; new = np.full(len(p), -1); new[I] = np.arange(len(I)); t = np.asarray(d['indices']).reshape(-1, 3); shapes[key] = p[I], new[t[(new[t] >= 0).all(1)]]
    for key, q in spines.carried('latissimus_dorsi', shapes).items(): out[key][1][back[key]] = q
    return out


def main():
    bad = []; box = {}; B = None if '--check' in sys.argv else IX.bake_module()
    new = made()
    for level in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); put = {}
        for side in 'rl':
            d, p, left = new[level, side]; pid = PART + side
            if B is None:
                have = np.asarray(P[pid]['POSITION'], float); p = finer({**d, 'POSITION': p}, level, side)['POSITION']
                if left > 0.1: bad.append(f'{level} {side}: {left:.2f} mm of the external oblique')
                if have.shape != p.shape or np.abs(have - p).max() > 2e-6: bad.append(f'{level} {side} is not what the tool makes')
                continue
            P[pid] = put[pid] = {**d, 'POSITION': p}
            if level == 'full': box[pid] = p.min(0), p.max(0)
        if B is not None: shade(B, P, put, level); IX.write_glb(path, j, b, {k: finer(d, level, k[-1]) for k, d in put.items()}); print(level, 'written')
    if B is None:
        print('LATISSIMUS DORSI OVER THE EXTERNAL OBLIQUE:', 'PASS' if not bad else 'FAIL (' + '; '.join(bad) + ')'); sys.exit(1 if bad else 0)
    mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda x: [round(float(y), 6) for y in x]   # noqa: E731
    for q in man['parts']:
        if q['id'] in box: lo, hi = box[q['id']]; q['bbox'] = {'min': r6(lo), 'max': r6(hi)}; q['center'] = r6((lo + hi) / 2)
    pretty = raw.startswith('{\n')
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))


if __name__ == '__main__':
    main()
