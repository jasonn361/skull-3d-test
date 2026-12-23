"""Holes in the spine's bones, painted as holes (2026-12-22): the sacral foramina at all four pairs, the transverse foramina of
C1 to C7 all round. The sacral ones were painted round the third pair only, the place of the source's own name spot, while
their cards say "four pairs" (so do Gray and the VTT lecture, book page 50); the transverse ones on one wall only, and the
view looked at that wall from the side, where no hole could be seen.

  sacrum.anterior_sacral_foramina, sacrum.posterior_sacral_foramina     the four pairs on each surface
  atlas, axis, vertebra_c3 ... vertebra_c7 .transverse_foramen          the hole in each transverse process

Painted is the wall of each hole with a narrow margin round its rim. Where a hole is, is measured on the most detailed model:

  sacrum     the bone is filled into a grid and closed with a ball that rolls over its holes but into none of them. How deep
             a place lies below that smooth outline tells a hole's rim (RIM) from its walls inside, which are painted as far
             in as the hole is one of its own: a little deeper, and it opens into the sacral canal. Where the bone is thin,
             the front hole and the back hole of a pair share the wall (SHARE). HOLES says where the holes of the model lie.
  neck       seen along the hole (NECK), light falls through it: that tube, as high as bone stands right beside it. The hole
             of the axis turns outward on its way up, so no light falls through: it is found with the ball, as in the sacrum.

A painted area is stored as one number at each corner of the bone's triangles, and its border runs where they pass nought
(js/regions.js), so it is one straight line across each triangle. The numbers written are the ones that bring that line
nearest to the rim (least squares over points on the triangles). "missed" in the report is the area on the wrong side.

The landmarks keep their colour, their order and their cards. Their names can stand beside every hole, and the view turns so
that one looks into the holes. Every region with these bones gets the same marks. Idempotent.

    python3 tools/audit_gaps/foramina.py [bone ids]        (needs numpy, scipy, trimesh, rtree)

Afterwards tools/landmark_levels/order.py and choices.py: which landmark lies on top, where the names stand, which wrong choices fit."""
import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags, vstack
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
import build as B  # noqa: E402  (read and write helpers of the landmark files)
from build import region_from_field  # noqa: E402

HOME = 'vertebral_column'
CELL = 0.0005       # m: the grid
BALL = 0.009        # m: the sacrum's ball: wider than any of the holes, smaller than the hollow of the pelvic surface
RIM = 0.0008        # m: so far below the smooth outline a hole begins
SHARE = 0.65        # the front hole's part of the way through the bone
MARGIN = 0.0016     # m: painted is what lies this near the free space of a hole, so also a narrow margin round its rim
# the holes: the middle of each on the body's right (mm; the left ones are mirror images); how deep each is painted at most
# (mm); from where the landmark is seen
HOLES = {
    'sacrum.anterior_sacral_foramina': {'front': True, 'from': [0.0, -0.655, 0.756],
                                        'at': [((-21.4, 934.0, -41.0), 7.0), ((-16.7, 922.5, -62.4), 8.0), ((-15.4, 907.8, -75.8), 8.0), ((-14.1, 889.1, -79.5), 6.0)]},
    'sacrum.posterior_sacral_foramina': {'front': False, 'from': [0.0, 0.418, -0.908],
                                         'at': [((-24.4, 944.7, -55.3), 3.5), ((-17.0, 929.0, -67.8), 4.0), ((-15.2, 908.5, -78.9), 4.0), ((-15.8, 889.1, -80.9), 4.0)]},
}
# the transverse foramina: from where one looks into them (degrees forward of straight above, below nought: backward) and how
# the tube runs; the axis: the middle of its hole on the body's right (mm)
NECK = {'atlas': (15, -10), 'vertebra_c3': (12, -10), 'vertebra_c4': (12, 0), 'vertebra_c5': (15, 10), 'vertebra_c6': (15, 12), 'vertebra_c7': (28, 28)}
AXIS = {'axis': (180 - 25, (-17.9, 1526.2, -14.0))}
AXIS_BALL = 0.0045  # m
BESIDE = 0.0012     # m: bone this near the tube is the hole's wall
TALL = 0.0035       # m: and is painted this far up and down from the middle of the ring
OPEN = 8e-6         # m2: a gap smaller than this is no hole
OFF = 0.009         # m: the canal lies nearer the midline than this
NECK_MARGIN = 0.0020
NEAR_HOLE = 0.004   # m: the pocket of a hole lies this near its middle
AROUND = 0.015      # m: and ends this near it
STEP = 0.0003       # m: the points on the bone lie this close together
ROUND = 0.005       # m: the bone's triangles are looked at this far round a hole
NEAR = 0.0015       # m: a point this far from the border counts for little when the line is laid
HOLD = 1e-3         # how much each corner's own distance counts beside the points


def filled(v, f, ball=BALL):
    """The bone as cells: its lower corner (m) and which cells lie inside (a column passes the skin an even number of times)."""
    pad = int(np.ceil(ball / CELL)) + 4
    lo = v.min(0) - pad * CELL
    n = np.ceil((v.max(0) - lo) / CELL).astype(int) + pad
    e = np.zeros((n[0], n[1], n[2] + 1), np.int16)
    for a, b, c in (v[f] - lo) / CELL:
        x, y = (np.arange(int(np.ceil(min(a[k], b[k], c[k]) - 0.5)), int(np.floor(max(a[k], b[k], c[k]) - 0.5)) + 1) for k in (0, 1))
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if not len(x) or not len(y) or abs(d) < 1e-12:
            continue
        x, y = (g.ravel() for g in np.meshgrid(x, y, indexing='ij'))
        px, py = x + 0.5 + 1e-7, y + 0.5 + 3e-7                      # (never on an edge)
        s = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d
        t = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d
        m = (s >= 0) & (t >= 0) & (s + t <= 1)
        z = (a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2]))[m]
        np.add.at(e, (x[m], y[m], np.clip(np.ceil(z - 0.5).astype(int), 0, n[2])), 1)
    return lo, np.cumsum(e, axis=2)[:, :, :-1] % 2 == 1


def pockets(v, f):
    """{landmark: points in the free space of its holes, one set per hole, right and left in turn}, and how deep a point lies
    below the smooth outline."""
    lo, bone = filled(v, f)
    far = ndi.distance_transform_edt(~bone) * CELL > BALL            # (where the ball's middle may be)
    closed = bone | (ndi.distance_transform_edt(~far) * CELL > BALL)
    some, top = closed.any(2), closed.shape[2] - 1
    middle = np.where(some, (top - closed[:, :, ::-1].argmax(2) + closed.argmax(2)) / 2, 0)
    middle = middle[tuple(ndi.distance_transform_edt(~some, return_distances=False, return_indices=True))]
    ahead = np.arange(top + 1) > middle[:, :, None]                   # (in front of the bone, or behind it)
    deep = {w: ndi.distance_transform_edt(closed | (ahead != w)) * CELL for w in (True, False)}      # (below the outline in front, below the one behind)
    out = {}
    for k, h in HOLES.items():
        out[k] = []
        for (x, y, z), depth in h['at']:
            for side in (1, -1):
                c = np.array([side * x, y, z]) / 1000
                first = np.round((c - AROUND - lo) / CELL).astype(int)
                box = tuple(slice(max(i, 0), i + round(2 * AROUND / CELL)) for i in first)
                a, b = deep[h['front']][box], deep[not h['front']][box]
                lab, _ = ndi.label((closed & ~bone)[box] & (np.minimum(a, b) > RIM) & (a < depth / 1000) & (a < (SHARE if h['front'] else 1 - SHARE) * (a + b)))
                p = lo + (np.argwhere(lab > 0) + [s.start for s in box] + 0.5) * CELL
                d = np.linalg.norm(p - c, axis=1)
                j = int(np.argmin(d))
                if d[j] > NEAR_HOLE:
                    sys.exit(f'{k}: no hole at {c}')
                name = lab[lab > 0]
                out[k].append(p[name == name[j]])
    depth_at = lambda p: np.minimum(deep[True], deep[False])[tuple(np.floor((p - lo) / CELL).astype(int).T)]
    return out, depth_at


def tubes(v, f, tilt):
    """The transverse foramina of one vertebra, right and left: the tube through which light falls, seen `tilt` degrees forward
    of straight above, where bone stands right beside it."""
    t = np.radians(tilt)
    way = np.array([0, np.cos(t), np.sin(t)])
    turn = np.stack([[1.0, 0, 0], np.cross(way, [1.0, 0, 0]), way], 1)
    lo, bone = filled(v @ turn, f, BESIDE)
    lab, n = ndi.label(~bone.any(2))
    out = []
    for j in range(1, n + 1):
        hole = lab == j
        x, y = np.argwhere(hole).mean(0)
        if j == lab[0, 0] or hole.sum() * CELL ** 2 < OPEN or abs(lo[0] + (x + 0.5) * CELL) < OFF:
            continue
        out_of, back = ndi.distance_transform_edt(~hole, return_indices=True)
        wall = np.argwhere(~hole & (out_of * CELL < BESIDE) & bone.any(2))
        low = bone[tuple(wall.T)].argmax(1)
        high = bone.shape[2] - 1 - bone[tuple(wall.T)][:, ::-1].argmax(1)
        a = np.arctan2(wall[:, 1] - y, wall[:, 0] - x)                # the ring's middle goes gently up and down round the hole
        wave = np.stack([np.ones(len(a)), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1)
        w = 1.0 / (high - low + 1)
        middle = wave @ np.linalg.lstsq(wave * w[:, None], (low + high) / 2 * w, rcond=None)[0]
        low, high = (np.clip(h, middle - TALL / CELL, middle + TALL / CELL) for h in (low, high))
        edge = np.stack([back[0][tuple(wall.T)], back[1][tuple(wall.T)]], 1)      # (the tube's own cell next to that bone)
        cells = np.concatenate([np.column_stack([np.repeat(e[None], len(z), 0), z]) for e, z in zip(edge, (np.arange(p, q + 0.5) for p, q in zip(low, high)))])
        out.append((lo + (np.unique(np.round(cells), axis=0) + 0.5) * CELL) @ turn.T)
    assert len(out) == 2, f'{len(out)} holes'
    return sorted(out, key=lambda p: p[:, 0].mean())


def bent(v, f, middle):
    """The transverse foramina of the axis, right and left."""
    lo, bone = filled(v, f, AXIS_BALL)
    far = ndi.distance_transform_edt(~bone) * CELL > AXIS_BALL
    closed = bone | (ndi.distance_transform_edt(~far) * CELL > AXIS_BALL)
    lab, _ = ndi.label(closed & ~bone & (ndi.distance_transform_edt(closed) * CELL > RIM))
    p = lo + (np.argwhere(lab > 0) + 0.5) * CELL
    name = lab[lab > 0]
    near = [int(np.argmin(np.linalg.norm(p - np.array([s * middle[0], *middle[1:]]) / 1000, axis=1))) for s in (1, -1)]
    return [p[name == name[j]] for j in near]


def points_on(v, f):
    """Points STEP apart all over these triangles: their triangle, their weights at its corners, the area each stands for."""
    tri, w, a = [], [], []
    A, C = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    area = np.linalg.norm(np.cross(A, C), axis=1) / 2
    side = np.maximum.reduce([np.linalg.norm(x, axis=1) for x in (A, C, A - C)])
    for t in range(len(f)):
        n = max(1, int(np.ceil(side[t] / STEP)))
        i, j = (g.ravel() for g in np.meshgrid(np.arange(n), np.arange(n), indexing='ij'))
        q = np.concatenate([np.stack([(i + s) / n, (j + s) / n], 1)[i + j < n - r] for r, s in ((0, 1 / 3), (1, 2 / 3))])
        tri.append(np.full(len(q), t)); w.append(np.column_stack([1 - q.sum(1), q])); a.append(np.full(len(q), area[t] / len(q)))
    return np.concatenate(tri), np.concatenate(w), np.concatenate(a)


def paint(bone, holes, margin):
    """The painted area of one level: a number at each point of the bone (below nought inside), its size and what it misses
    (mm2), and the points looked at: where they are, how near a hole and which, how the bone faces there."""
    v, f = bone['v'], bone['f']
    trees = [cKDTree(h) for h in holes]
    mids = v[f].mean(1)
    reach = np.linalg.norm(v[f] - mids[:, None], axis=2).max(1)
    take = np.where(np.min([t.query(mids)[0] for t in trees], axis=0) < reach + ROUND)[0]
    tri, w, a = points_on(v, f[take])
    p = np.einsum('ij,ijk->ik', w, v[f[take]][tri])
    gap = np.stack([t.query(p, distance_upper_bound=ROUND)[0] for t in trees])
    k = gap.min(0) < ROUND
    tri, w, a, p, gap = tri[k], w[k], a[k], p[k], gap[:, k]
    inside = gap.min(0) < margin
    d = np.empty(len(p))
    d[inside], d[~inside] = -cKDTree(p[~inside]).query(p[inside])[0], cKDTree(p[inside]).query(p[~inside])[0]
    used, c = np.unique(f[take], return_inverse=True)
    at, one = np.unique(np.round(v[used], 6), axis=0, return_inverse=True)        # (a corner that the model holds several times, once for each fold, is one)
    one = one.ravel()
    c = c.reshape(-1, 3)
    own = d[cKDTree(p).query(at)[1]]
    M = coo_matrix((w.ravel(), (np.repeat(np.arange(len(p)), 3), one[c[tri]].ravel())), shape=(len(p), len(at))).tocsr()
    s = np.sqrt(np.exp(-(d / NEAR) ** 2) * a / a.max())
    X = vstack([diags(s) @ M, diags(np.full(len(at), np.sqrt(HOLD)))]).tocsc()
    g = spsolve((X.T @ X).tocsc(), X.T @ np.concatenate([s * d, np.sqrt(HOLD) * own]))
    drawn = M @ g < 0
    out = np.full(len(v), np.abs(own).max())
    out[used] = g[one]
    x = v[f[take]]
    normal = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None] + 1e-20
    return out, a[drawn].sum() * 1e6, a[drawn != inside].sum() * 1e6, (p, gap.min(0), gap.argmin(0), normal[tri])


def spots(points, outside, n, margin, way):
    """For each hole the place for its name: on the margin, below and away from the midline as the landmark's own view shows it,
    so that the name beside it covers no hole; and how the face of the bone lies round it: [x, y, z, direction]. The first one
    gets the name in that view: the uppermost hole on the right of the picture, where there is most room."""
    p, gap, hole, normal = points
    down = np.array([0, -abs(way[2]), way[1] * np.sign(way[2])])
    out = []
    for h in range(n):
        ring = outside & (hole == h) & (gap > margin)
        rim = np.where(outside & (hole == h) & (gap < 0.7 * margin))[0]
        place = p[rim] - p[rim].mean(0)
        k = rim[np.argmax(0.5 * np.sign(p[rim, 0].mean()) * place[:, 0] + 0.87 * place @ down)]
        face = normal[ring].mean(0)
        out.append([*B.r5(p[k]), *[round(float(x), 3) for x in face / np.linalg.norm(face)]])
    first = next(a for a in out if a[0] * way[2] > 0)
    out.remove(first)
    return [first[:3] + [round(float(x), 3) for x in way], *out]


def measured(bone):
    """What is painted on one bone: {landmark: (its holes, the direction from which it is seen, margin, which points lie outside)}."""
    m = B.meshes(HOME, 'full')[bone]
    if bone == 'sacrum':
        holes, depth_at = pockets(m['v'], m['f'])
        return {k: (holes[k], np.array(h['from']), MARGIN, lambda points: depth_at(points[0]) < RIM) for k, h in HOLES.items()}
    tilt = np.radians((NECK.get(bone) or AXIS[bone])[0])
    way = np.array([0, np.cos(tilt), np.sin(tilt)])
    holes = tubes(m['v'], m['f'], NECK[bone][1]) if bone in NECK else bent(m['v'], m['f'], AXIS[bone][1])
    return {f'{bone}.transverse_foramen': (holes, way, NECK_MARGIN, lambda points: points[3] @ way > 0.35)}


def main():
    done, of = {}, {}
    for bone in sys.argv[1:] or ['sacrum', *AXIS, *NECK]:
        for k, (holes, way, margin, outside) in measured(bone).items():
            way = way / np.linalg.norm(way)
            mark, of[k] = done.setdefault(k, {}), bone
            for lv in B.LEVELS:
                m = B.meshes(HOME, lv)[bone]
                g, size, missed, points = paint(m, holes, margin)
                mark[lv] = region_from_field(m, g / np.abs(g).max(), soft_mm=1000)
                print(f'{k} {lv}: {size:.0f} mm2 at {len(holes)} holes, missed {missed:.0f}')
                if lv == 'full':
                    mark['mm2'], mark['a'] = round(size), spots(points, outside(points), len(holes), margin, way)
            mark['n'] = [round(float(x), 3) for x in way]
    for rid in B.BONE_REGIONS:
        _, home = B.model_paths(rid)
        if not os.path.exists(os.path.join(B.ROOT, home, 'landmark_regions.json')):
            continue
        L, R = B.read(f'{home}/landmarks.json'), B.read(f'{home}/landmark_regions.json')
        mine = [l for l in L['landmarks'] if l['id'] in done]
        if not mine:
            continue
        for bone in {of[l['id']] for l in mine}:
            for lv in B.LEVELS:                                       # (the marks fit only the same triangles)
                a, b = B.meshes(HOME, lv)[bone], B.meshes(rid, lv)[bone]
                if a['f'].shape != b['f'].shape or (a['f'] != b['f']).any() or np.abs(a['v'] - b['v']).max() > 1e-6:
                    sys.exit(f'{rid}: another {bone} on level {lv}')
        for l in mine:
            new, bone = done[l['id']], of[l['id']]
            R['marks'][l['id']].update({x: new[x] for x in (*B.LEVELS, 'mm2', 'a')})
            l['p'], l['n'] = new['a'][0][:3], new['n']
            l.pop('raw_gap_mm', None)
            l['lod_gap_mm'] = {lv: round(float(B.trimesh.proximity.closest_point(B.meshes(rid, lv)[bone]['mesh'], [l['p']])[1][0]) * 1000, 2) for lv in ('medium', 'low')}
        one_line = open(os.path.join(B.ROOT, home, 'landmarks.json'), encoding='utf-8').read().count('\n') < 2
        (B.write if one_line else B.write_landmarks)(L, f'{home}/landmarks.json')
        B.write(R, f'{home}/landmark_regions.json')
        print('written:', rid)


if __name__ == '__main__':
    main()
