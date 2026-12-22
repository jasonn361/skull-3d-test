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
   also takes the sac up to BRIDGE past the lung's borders into the slits there (the costomediastinal recess).
   Over the lung's rounded top (lungs.py, TOP) and above the superior thoracic aperture the sac lies on the
   lung itself: the cupula is the dome over the apex, not a cast of the first ribs and the scalene muscles;
3. plus the costodiaphragmatic recess: the slit between the diaphragm and the ribs' part of the chest wall
   (narrower than SLIT) down to the line of reflection, and the room straight below the lung and that slit down
   to the same line, followed REACH steps sideways under an overhang. Beside the spine the pits behind the necks
   of the lowest ribs are closed first (close_groove): in the body ligaments and deep back muscles fill them.
   In front the left recess starts at the margin of the sternum (behind the sternum lies the heart there);
4. the whole kept WALL_GAP inside the three smooth walls and off the thymus, and on its own side of the middle
   between the two lungs. In a slit between the chest wall and the mediastinum the sac is a leaf like the
   lung's there (lungs.py): LEAF_MIN thick at least, passing a pinched spot by dipping into the walls, and
   ending where the two walls shut on each other for good. Between the diaphragm and the mediastinum (the crus
   on the spine) it ends where their slit gets narrower than END: no loose strand is left there. Between the
   chest wall and the diaphragm it does not end: below the lung's border the diaphragm lies against the chest
   wall all the way down (in this body over some ten centimetres at the side), and the recess is the space
   between the two, shut but lined by pleura, down to the line of reflection. There the sac is a sheet LEAF_MIN
   thick on the middle between the two smooth walls, whatever room they leave (so it lies up to a millimetre
   inside the diaphragm and the wall, where neither is seen), down to the line of reflection, or to the
   diaphragm's own edge if that comes first;
5. in front and beside the spine the sheets' borders are rounded: seen from the front no corner is sharper than CORNER
   (the line of reflection turns from the back of the sternum to the ribs in a bend, not in a right angle);
6. what is not joined to the lung is dropped, hollows are filled, the field is smoothed lightly and the lung's
   cover (INSIDE) restored where the smoothing took it, a small tunnel is filled (lungs.py, mend; nothing is
   cut: the sac's sheets are thin);
7. the surface is levelled (level): the walls come from a grid and leave steps of half a grid point in it, up to a
   centimetre wide. Every point goes to where the surface smoothed over LEVEL lies; where that is much farther than
   such a step (STEP) the surface has a real edge or groove, which stays. Then the edges themselves are drawn smooth
   over BORDER (even): a sheet's border keeps no teeth and no lip, and draws back by about as much. The lung stays
   under cover all the while;
8. after the mesh is brought down to KEEP triangles, it is moved off the lung wherever the lung would show
   through (COVER).

Run: /tmp/bvenv/bin/python -I tools/organs/pleura.py [WORK] [right|left]
Out: WORK/pleura_<side>.npz (pleura__v, __f), WORK/pleura_<side>_report.json"""
import sys, os, json, time
import numpy as np
import igl
import trimesh
from scipy import ndimage, sparse
from scipy.interpolate import PchipInterpolator
from scipy.sparse.linalg import splu

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from neighbours import chest  # noqa: E402
from cavity import Room  # noqa: E402
from lungs import SHUT, PINCH, DIP, TOP, mend, handle_loops  # noqa: E402
from sources import WORK as WORK_DEFAULT, safe, LOBES  # noqa: E402
import borders  # noqa: E402

H = 0.00075               # grid step
LUNG_GAP = 0.0008         # the sac's distance from the lung where it does not lie on a wall
WALL_GAP = 0.0004         # ... and from the smooth walls of the room (lungs.py keeps the lung 1.2 mm from them)
INSIDE = 0.0003           # the lung lies at least this deep in its sac
CLOSE = 0.004             # fissures and notches of the lung narrower than twice this are bridged
BRIDGE = 0.010            # room between lung and walls narrower than this belongs to the sac
CUPULA = LUNG_GAP         # ... over the lung's rounded top (lungs.py, TOP): no recess there, the sac is the dome over the apex
SLIT = 0.012              # the costodiaphragmatic recess: where diaphragm and chest wall are less than this apart
LEAF_MIN = 0.0020         # the least thickness of the sac's leaf in a slit
ROUND = 0.0010            # rounding where the sac starts to follow a wall
MIDDLE = 0.0006           # the two sacs keep this between them where they meet behind the sternum
KEEP = 40000              # triangles kept (build_raw.py brings it down to the part's count)
COVER = 0.0003            # the least depth of the lung under the finished surface
END = (0.0050, 0.0070)    # between the diaphragm and the mediastinum the sac ends where their slit gets narrower than this
SPINE = (0.001, 0.003)    # the chest wall counts as the ribs' (not the spine's) where the mediastinum's wall is this much farther
REACH = 5                 # grid steps the room below the lung is followed sideways under an overhang
GUTTER = 0.020            # below the lung, a groove of the chest wall beside the spine narrower than twice this is no room of the chest
PAD = 0.022               # the grid's margin round the lung
CORNER = 0.010            # the borders of the sheets in front and beside the spine are rounded to this radius, seen from the front
FACING_FRONT = (0.055, 0.070)  # ... as far from the midline as the first, fading out to the second (farther out the sheets turn to the side)
LEVEL, STEP = 0.0035, 0.0006  # the surface's grid steps are smoothed out over the first; what stands out much farther than the second is no step
BORDER, HOLD, LAST = 0.0025, 0.0009, 0.0007  # the sheets' borders are drawn smooth over the first, the surface held this far off the lung meanwhile, then smoothed once more over the last
FINE = 240000             # triangles while the surface is smoothed
BACK = 0.0027             # a border draws back by this much while it is smoothed, so it is built this much farther out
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
    margin = float(np.abs(sb[sb[:, 1] < y0 + 0.02][:, 0]).max())                  # the margin of the sternum's lower end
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
                      'scapular_rib_11': [round(a3, 1), round(y3, 4)], 'paravertebral_t12_l1': [round(a4, 1), round(y4, 4)], 'midclavicular_x': round(x_mcl, 4), 'sternal_margin_x': round(margin, 4)}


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


def close_groove(W, grid, top):
    """The chest wall's field with the grooves narrower than 2 x GUTTER closed below the height `top`. Beside the spine
    the necks of the lowest ribs stand off the vertebrae and leave pits behind them that go down out of the chest. In
    the body the ligaments between rib and vertebra and the deep muscles of the back fill them and the pleura passes
    in front; the app has neither, so the wall's field is closed there (over the last centimetre below `top` gradually)."""
    j = min(grid.n[1], int(np.ceil((top + 2 * GUTTER - grid.lo[1]) / grid.h)))
    part = W[:, :j]
    solid = part < 0
    grown = ndimage.distance_transform_edt(~solid, sampling=grid.h) <= GUTTER
    shut = (ndimage.distance_transform_edt(grown, sampling=grid.h) > GUTTER) | solid
    field = np.where(shut, -ndimage.distance_transform_edt(shut, sampling=grid.h) + grid.h / 2, ndimage.distance_transform_edt(~shut, sampling=grid.h) - grid.h / 2)
    field = np.minimum(part, ndimage.gaussian_filter(field.astype(np.float32), 1.5))
    y = grid.lo[1] + np.arange(j) * grid.h
    t = smoothstep((top - y) / 0.010)[None, :, None]
    out = W.copy()
    out[:, :j] = (part + t * (field - part)).astype(np.float32)
    return out


def round_borders(sac, lung, grid, zc):
    """The sac's sheets with rounded corners as seen from the front: its outline in front of the chest's middle and the one
    behind it are each opened with a disc of CORNER, and what lies outside of the opened outline goes (not the lung's own
    cover: the outline counts only farther than LUNG_GAP from the lung). `lung`: the distance from the lung."""
    X = np.abs(grid.lo[0] + np.arange(grid.n[0]) * grid.h)[:, None]
    k = int(np.clip(round((zc - grid.lo[2]) / grid.h), 1, grid.n[2] - 1))
    for half in (slice(k, None), slice(None, k)):
        seen = (sac[:, :, half] < 0).any(axis=2)
        shrunk = ndimage.distance_transform_edt(seen, sampling=grid.h) > CORNER
        opened = ndimage.distance_transform_edt(~shrunk, sampling=grid.h) <= CORNER
        d = (ndimage.distance_transform_edt(~opened, sampling=grid.h) - ndimage.distance_transform_edt(opened, sampling=grid.h)).astype(np.float32)
        d = ndimage.gaussian_filter(d, 1.5)                                      # below 0 inside the rounded outline
        d = d - np.float32(0.05) * smoothstep((X - FACING_FRONT[0]) / (FACING_FRONT[1] - FACING_FRONT[0])).astype(np.float32)
        sac[:, :, half] = np.maximum(sac[:, :, half], np.minimum(d[:, :, None], lung[:, :, half] - np.float32(LUNG_GAP)))
    return sac


def heat(v, f, over):
    """the points as the heat flow on the mesh over `over` leaves them. Only weights above 0 count, and a triangle without area (the
    collapse leaves a few) has none: so no point can leave the span of its neighbours"""
    M = igl.massmatrix(v, f, igl.MASSMATRIX_TYPE_BARYCENTRIC).diagonal()
    M = sparse.diags(np.maximum(np.nan_to_num(M), 1e-3 * np.median(M)))
    L = igl.cotmatrix(v, f).tocsr()
    L.setdiag(0)
    L.data = np.clip(np.nan_to_num(L.data, nan=0.0, posinf=0.0, neginf=0.0), 0, 50)
    L = L - sparse.diags(np.asarray(L.sum(1)).ravel())
    return splu((M - over ** 2 / 2 * L).tocsc()).solve(M @ v)


def level(v, f, lung, rounds=2):
    """the surface with its grid steps smoothed out: each point moved along its normal towards where the surface smoothed
    over LEVEL (heat flow on the mesh) lies, the less the farther that is beyond STEP (the rim of a sheet, a groove), and
    never nearer to the lung than twice INSIDE. `lung`: a function, the distance of points from the lung"""
    v = np.asarray(v, dtype=np.float64).copy(); f = np.asarray(f, dtype=np.int64); start = v.copy()
    for _ in range(rounds):
        s = heat(v, f, LEVEL)
        n = igl.per_vertex_normals(v, f)
        d = ((s - v) * n).sum(1); d /= 1 + (d / STEP) ** 4
        v += n * np.maximum(d, -np.maximum(lung(v) - 2 * INSIDE, 0))[:, None]
    return v, float(np.linalg.norm(v - start, axis=1).max())


def even(v, f, lung, beside, rounds=10):
    """the whole surface smoothed over BORDER, its edges too: each point goes to where the heat flow on the mesh takes it (not
    only along its normal, which frays an edge). What comes nearer to the lung than HOLD goes back out to there, after every one
    of many small steps: in fewer, larger ones the sac's edge would draw back past a thin edge of the lung, which then stood out
    of it. What comes into a neighbour that lies free beside the sac (the thymus) goes back too. A last, lighter smoothing (LAST)
    takes the seams between the held and the free places away. `lung`, `beside`: functions, points -> their signed distance from
    the lung (the neighbours) and the direction away from it"""
    v = np.asarray(v, dtype=np.float64).copy(); f = np.asarray(f, dtype=np.int64); start = v.copy()
    for _ in range(rounds):
        v = heat(v, f, BORDER / np.sqrt(rounds))
        for near, gap in ((beside, WALL_GAP), (lung, HOLD)):
            d, n = near(v)
            v = v + n * np.maximum(gap - d, 0)[:, None]
    v = heat(v, f, LAST)
    return v, float(np.linalg.norm(v - start, axis=1).max())


def lighter(v, f, target):
    """brought down to about `target` triangles and still one closed surface of the same kind (another count is tried where the
    collapse pinches it)"""
    want = trimesh.Trimesh(v, f, process=False).euler_number
    for share in (1, 0.97, 1.03, 0.94, 1.06, 0.9, 1.1):
        nv, nf = decimate(v, f, int(target * share))
        tm = trimesh.Trimesh(nv, nf, process=False)
        if tm.is_watertight and tm.euler_number == want:
            break
    return nv, nf


def cover(pv, pf, lung_pts, tries=6):
    """The finished surface moved off the lung where the lung would show through: every lung point less than
    COVER under it pushes the surface's nearest points out along their normals by what is missing."""
    from scipy.spatial import cKDTree
    pv = pv.copy(); moved = {'passes': 0, 'points_moved': 0, 'most_mm': 0.0}
    for _ in range(tries):
        s = sdf.signed_closest(pv, pf)(lung_pts)[0]                              # below 0 inside the sac
        bad = np.flatnonzero(s > -COVER)
        if not len(bad):
            break
        tm = trimesh.Trimesh(pv, pf, process=False)
        n = np.asarray(tm.vertex_normals)
        d, idx = cKDTree(pv).query(lung_pts[bad], k=3)
        push = np.zeros(len(pv))
        np.maximum.at(push, idx.ravel(), np.repeat(s[bad] + COVER + 0.0001, 3))
        pv += n * push[:, None]
        moved['passes'] += 1; moved['points_moved'] = max(moved['points_moved'], int((push > 0).sum())); moved['most_mm'] = max(moved['most_mm'], round(float(push.max()) * 1000, 2))
    return pv, moved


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
    lo = allv.min(0) - PAD; hi = allv.max(0) + PAD
    lo[1] = float(line(np.linspace(0, 180, 181)).min()) - BACK - 0.004
    grid = sdf.Grid(lo, hi, H)
    log(side, 'grid', grid.n.tolist(), grid.size)
    X = (grid.lo[0] + np.arange(grid.n[0]) * H)[:, None, None]
    Y = (grid.lo[1] + np.arange(grid.n[1]) * H)[None, :, None]
    Z = (grid.lo[2] + np.arange(grid.n[2]) * H)[None, None, :]
    R = {k: grid.eval(lambda P, k=k: room.at(k, P), fill=1.0) for k in 'WMD'}
    beside = (np.abs(allv[:, 0]) < 0.05) & (allv[:, 2] < zc - 0.02)
    R['W'] = close_groove(R['W'], grid, float(allv[beside, 1].min()) + 0.010)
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
    a0, up, _ = borders.inlet_plane()
    above = smoothstep(((X - a0[0]) * up[0] + (Y - a0[1]) * up[1] + (Z - a0[2]) * up[2] + 0.010) / 0.012)      # 0 in the chest .. 1 over the superior thoracic aperture
    above = np.maximum(above, smoothstep((Y - float(allv[:, 1].max()) + TOP) / 0.015))      # ... and over the rounded top of the lung
    reach = BRIDGE + above * (CUPULA - BRIDGE)
    sac = np.minimum(sac, np.where(closed, 1.0, (c_d + np.maximum(least, 0) - reach) / 2)).astype(np.float32)
    del above, reach
    # 3. the recess: the slit between diaphragm and chest wall, down to the line of reflection
    floor = (line(np.degrees(np.arctan2(np.abs(X), Z - zc))) - BACK - Y).astype(np.float32)      # above 0 below the line of reflection
    between = facing(R['W'], R['D'])                                             # 1 between the chest wall and the diaphragm's side that faces it
    between = ndimage.gaussian_filter(ndimage.maximum_filter(between, size=7), 1.0)      # ... and a little round it (the wall's field turns at the rim of a pit)
    ribs = smoothstep((R['M'] - R['W'] - SPINE[0]) / (SPINE[1] - SPINE[0]))      # 1 where the chest wall is the ribs', 0 where it is the spine's (the mediastinum's wall too)
    between *= ribs
    own = (X < -MIDDLE / 2) if side == 'right' else (X > MIDDLE / 2)             # (a recess does not cross the midline)
    if side == 'left':                                                           # ... and in front the left one ends at the sternum's margin (the heart lies on the sternum there)
        own = own & ((X > marks['sternal_margin_x']) | (Z < zc))
    zone = (Y < float(allv[:, 1].min()) + 0.10) & own
    low = zone & ~closed
    slit = np.where(low, np.maximum(np.maximum((R['D'] + R['W'] - SLIT) / 2, floor), (0.5 - between) * SLIT), 1.0).astype(np.float32)
    log('recess slit found:', int((slit < 0).sum()), 'grid points')
    sac = np.minimum(sac, slit)
    #    ... and the room straight below the lung and the recess, wide enough for a leaf, down to the same line
    free = (least > WALL_GAP + LEAF_MIN / 2) & zone & (floor < 0)
    below = sac < 0
    before = int(below.sum())
    for turn in range(3):
        for j in range(grid.n[1] - 2, -1, -1):
            below[:, j, :] |= below[:, j + 1, :] & free[:, j, :]
        if turn < 2:
            below = ndimage.binary_dilation(below, iterations=REACH, mask=free & ~below) | below
    log('room below the lung:', int(below.sum()) - before, 'grid points')
    near = ndimage.distance_transform_edt(~below, sampling=H).astype(np.float32) - (WALL_GAP + LEAF_MIN / 2 + H)      # (out to the walls again; step 4 keeps it off them)
    sac = np.minimum(sac, np.where(zone, np.maximum(floor, near), 1.0)).astype(np.float32)
    del near
    del slit, low, floor, c_d, free, below, zone
    # 4. inside the walls (a leaf in their slits), off the thymus, on its own side of the middle between the two lungs
    c = {k: np.full(grid.n, WALL_GAP, dtype=np.float32) for k in 'WMD'}
    size = int(round(PINCH / H)) + 1
    for a, b in (('W', 'D'), ('W', 'M')):
        w = R[a] + R[b]                                                          # the slit's width
        if b == 'D':                                                             # the recess: a sheet on the middle, whatever the room
            cab = WALL_GAP + between * (np.minimum(WALL_GAP, (w - LEAF_MIN) / 2) - WALL_GAP)
        else:
            wide = ndimage.minimum_filter(ndimage.maximum_filter(w, size=size), size=size)      # ... with its pinches levelled
            leaf = LEAF_MIN * smoothstep((wide - SHUT[0]) / (SHUT[1] - SHUT[0]))
            cab = WALL_GAP + facing(R[a], R[b]) * (np.maximum(np.minimum(WALL_GAP, (w - leaf) / 2), -DIP - INSIDE) - WALL_GAP)
            del wide, leaf
        c[a] = np.minimum(c[a], cab); c[b] = np.minimum(c[b], cab)
        del cab, w
    del between
    w = R['D'] + R['M']                                                          # diaphragm on mediastinum (the crus on the spine): no leaf, the sac ends
    end = facing(R['D'], R['M']) * (1 - smoothstep((w - END[0]) / (END[1] - END[0]))) * smoothstep((exact - 0.0008 - BACK) / 0.0015) * (1 - ribs)
    for k in 'DM':
        c[k] = c[k] + end * np.maximum(w / 2 + H - c[k], 0)
    del w, end, ribs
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

    # 5. rounded borders
    sac = round_borders(sac, exact, grid, zc)
    # 6. joined to the lung, no hollows
    lab, n = ndimage.label(sac < 0)
    keep = lab == np.bincount(lab[inside]).argmax()
    keep = ndimage.binary_fill_holes(keep)
    sac = np.where(keep, np.minimum(sac, -1e-5), np.maximum(sac, H)).astype(np.float32)
    del lab, keep
    sac = ndimage.gaussian_filter(np.clip(sac, -3 * H, 3 * H), 0.7)
    sac = np.minimum(sac, np.where(np.abs(lung) < 0.9, lung, 1.0) - INSIDE).astype(np.float32)      # (the smoothing draws a sharp border back; not off the lung)
    edge = np.ones(grid.n, dtype=bool); edge[1:-1, 1:-1, 1:-1] = False
    at_edge = int((edge & (sac < 0)).sum())                                      # (the sac must not reach the grid's faces)
    mended = mend(sac, grid, np.ones(grid.n, dtype=bool), tries=1)               # (a tunnel is filled; nothing is cut: the sac's sheets are thin)
    pv, pf = sdf.mesh(sac, grid)
    pv, pf, vols = sdf.keep_big(pv, pf, min_share=0.5)
    full = trimesh.Trimesh(pv, pf, process=False)
    log('sac', len(pf), 'triangles, watertight', full.is_watertight, 'volume cm3', round(abs(full.volume) * 1e6, 1), 'grid points at the grid faces', at_edge)
    # 7. and 8. levelled, its borders smooth, brought down, off the lung
    one = lambda ms: (np.concatenate([v for v, _ in ms]), np.concatenate([f + sum(len(q) for q, _ in ms[:i]) for i, (_, f) in enumerate(ms)]))   # noqa: E731
    pv, pf = lighter(pv, pf, FINE)
    pv, levelled = level(pv, pf, sdf.distance(*one(mine)))
    pv, evened = even(pv, pf, sdf.signed_closest(*one(mine)), sdf.signed_closest(*one(thymus)))
    log('levelled, no point moved farther than', round(levelled * 1000, 2), 'mm; borders smoothed, no point moved farther than', round(evened * 1000, 2), 'mm')
    if max(levelled, evened) > 0.010:
        raise SystemExit(f'{side} pleura: the smoothing threw a point {max(levelled, evened) * 1000:.0f} mm away')
    pv, pf = lighter(pv, pf, KEEP)
    lung_pts = np.concatenate([np.concatenate([v, v[f].mean(1)]) for v, f in mine])
    pv, moved = cover(pv, pf, lung_pts)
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
              'handles_mended': mended, 'moved_off_the_lung': moved, 'grid_points_at_the_grid_faces': at_edge,
              'handle_loops_mm_and_place': [[round(l * 1000, 1), [round(float(x), 4) for x in c]] for l, c in (handle_loops(pv, pf) if tm.euler_number != 2 else [])],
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
