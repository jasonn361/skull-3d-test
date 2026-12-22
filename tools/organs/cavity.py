"""Step 6: the room the lungs and the pleura have in this body, as three smooth walls.

A lung is soft: it takes the shape of the room it has. Cut against every rib, muscle slip, nerve and vessel one
by one, a lobe comes out covered in creases, with torn borders where it thins out in a slit. So the firm
neighbours (neighbours.py) are first made into three smooth walls, each on its own:

  W  the chest wall with the spine (and the vessels and nerves on it),
  M  the mediastinum (pericardium, oesophagus, trachea, the great vessels, the spine behind them),
  D  the diaphragm.

For each wall, on one grid over both lungs and the recesses below them:
1. its solids are marked (exact near their surfaces, so that a thin nerve is not missed);
2. it is made thick: what lies behind the chest wall as seen from a lung's own core belongs to it (the core is
   the upright line through the lung's middle, ending CORE short of its top and bottom, so that the view goes
   up and outward at the apex and down and outward at the base), and so does what lies below the diaphragm (a
   thin muscle sheet would fade when smoothed; a lung never lies behind a rib or under the diaphragm). This
   also means nothing of a lung stays behind a vessel that runs through it in the source (the left subclavian
   artery runs 13 mm inside Z-Anatomy's and BodyParts3D's left lung, across its top): the lung keeps its summit
   behind the artery and gets the groove the textbooks draw in front of it. The spaces between the ribs are
   levelled first (BRIDGE): the models leave them open beside the spine and set the muscles back in them
   elsewhere, while in the body the wall's lining runs from rib to rib, so a lung shows the ribs as faint
   grooves, not as ridges and pits;
3. gaps narrower than twice CLOSE are closed (a vessel 5 mm off the spine and the spine are one wall to a lung;
   the mediastinum's lining runs from one of its organs to the next, not into the clefts between them);
4. it is smoothed over SMOOTH, then pushed back out wherever the smoothing let a solid stand out of it, so the
   smooth wall still holds every solid.

Kept as the distance to each wall (below 0 inside it) on the grid: WORK/cavity.npz. Because the walls are kept
apart, the slits between two of them (chest wall and diaphragm, chest wall and mediastinum) stay open down to
any width: there a lung keeps its sharp borders, and the pleura its recesses.

Run: /tmp/bvenv/bin/python -I tools/organs/cavity.py [WORK]
Out: WORK/cavity.npz (lo, h, W, M, D in millimetres as float16), WORK/cavity_report.json"""
import sys, os, json, time
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from neighbours import chest  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, LOBES  # noqa: E402

H = 0.00075               # grid step
PAD = 0.016               # the grid's margin round the lungs
BELOW = 0.125             # and how far below them it reaches (the costodiaphragmatic recesses)
SKIN = 0.00025            # a grid point this near a solid counts as in it (so that thin solids are not missed)
BAND = 3                  # grid steps round a surface that are measured exactly
BEHIND = 0.030            # how far behind its surface a wall is made thick
CORE = 0.050              # a lung's core ends this far short of its top and of its bottom
BRIDGE = 0.024            # a dip in the chest wall lower than this from top to bottom is levelled (the spaces between the ribs)
WALLS = {                 # CLOSE: gaps under twice this are closed; SMOOTH: the scale the wall is smoothed over
    'W': {'close': 0.004, 'smooth': 0.003},
    'M': {'close': 0.010, 'smooth': 0.003},
    'D': {'close': 0.002, 'smooth': 0.002},
}
DENSITY = 6e6             # surface sample points per square metre (they mark where a surface runs)
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def surface_points(v, f, density, rng):
    tri = v[f]
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    n = int(area.sum() * density)
    pick = rng.choice(len(f), n, p=area / area.sum())
    a, b = rng.random(n), rng.random(n)
    flip = a + b > 1
    a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    t = tri[pick]
    return np.concatenate([v, t[:, 0] + a[:, None] * (t[:, 1] - t[:, 0]) + b[:, None] * (t[:, 2] - t[:, 0])])


def solid_mask(grid, wall, rng):
    """the grid points inside the wall's solids or within SKIN of them"""
    wall._prepare()
    pts = surface_points(wall.v, wall.f, DENSITY, rng)
    ok = ((pts > grid.lo) & (pts < grid.lo + (grid.n - 1) * grid.h)).all(1)
    idx = grid.index_of(pts[ok])
    band = np.zeros(grid.n, dtype=bool)
    band[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    band = ndimage.binary_dilation(band, ndimage.generate_binary_structure(3, 3), iterations=BAND)
    c = 3                                                   # far from every surface only the side matters: a 3x wider grid
    coarse = sdf.Grid(grid.lo, grid.lo + (grid.n - 1) * grid.h, grid.h * c)
    far = coarse.eval(wall.inside, dtype=bool, fill=False)
    ix = [np.minimum((np.arange(grid.n[a]) + c // 2) // c, coarse.n[a] - 1) for a in range(3)]
    mask = far[np.ix_(*ix)]
    s = grid.eval(wall.signed, where=band, fill=1.0)
    mask[band] = s[band] < SKIN
    return mask, int(band.sum())


def between_ribs(mask, grid, ax, az, cols, reach, bridge):
    """Among the columns `cols` (a slice along x): the grid points that level the dips of the marked surface, seen
    along level rays from the upright axis through (ax, az). The surface's first point in each direction at each
    level is taken, and along each upright line of it a dip less than `bridge` high is filled up to where it is
    that high (at most `reach` deep)."""
    h = grid.h
    X = grid.lo[0] + np.arange(grid.n[0])[cols] * h - ax
    Z = grid.lo[2] + np.arange(grid.n[2]) * h - az
    R = np.hypot(X[:, None], Z[None, :]).astype(np.float32)
    NT = 720
    tb = ((np.arctan2(Z[None, :], X[:, None]) + np.pi) / (2 * np.pi) * NT).astype(np.int64) % NT
    rb = (R / h).astype(np.int64)
    NR = int(rb.max()) + 1
    # a grid point covers this many direction bins to either side at its radius
    wide = np.ceil(0.75 * NT / (2 * np.pi * np.maximum(np.arange(NR), 1))).astype(int)
    FAR = np.float32(1e3)
    first = np.full((grid.n[1], NT), FAR, dtype=np.float32)   # the nearest marked point in each direction at each level
    for j in range(grid.n[1]):
        m = mask[cols, j, :]
        if not m.any():
            continue
        hit = np.zeros((NR, NT), dtype=bool)
        hit[rb[m], tb[m]] = True
        for k in range(1, int(wide[3:].max()) + 1):
            rows = wide >= k
            hit[rows] |= np.roll(hit[rows], k, axis=1) | np.roll(hit[rows], -k, axis=1)
        first[j] = np.where(hit.any(0), hit.argmax(0) * h, FAR)
    level = ndimage.grey_opening(first, size=(int(round(bridge / h)), 1), mode='nearest')
    out = np.zeros((len(X), grid.n[1], grid.n[2]), dtype=bool)
    for j in range(grid.n[1]):
        lv = level[j][tb]
        out[:, j, :] = (lv < FAR) & (R >= lv) & (R <= np.minimum(first[j][tb], lv + reach))
    return out


def behind(mask, grid, core, cols, reach):
    """Among the columns `cols`: the grid points up to `reach` behind a marked point as seen from the lung's core
    (ax, az, y0, y1: the upright line through (ax, az) from height y0 to y1). Every marked point is carried
    straight away from the nearest point of the core, step by step."""
    ax, az, y0, y1 = core
    h = grid.h
    sub = mask[cols]
    idx = np.argwhere(sub)
    off = np.array([cols.start or 0, 0, 0])
    P = (grid.lo + (idx + off) * h).astype(np.float32)
    C = np.stack([np.full(len(P), ax, dtype=np.float32), np.clip(P[:, 1], y0, y1), np.full(len(P), az, dtype=np.float32)], 1)
    u = P - C
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]
    out = np.zeros(sub.shape, dtype=bool)
    hi = np.array(sub.shape) - 1
    for t in np.arange(h, reach + h / 2, h, dtype=np.float32):
        q = np.rint(idx + (t / h) * u).astype(np.int64)
        ok = ((q >= 0) & (q <= hi)).all(1)
        q = q[ok]
        out[q[:, 0], q[:, 1], q[:, 2]] = True
    return out


def below(mask, grid, reach):
    """the grid points within `reach` straight below a marked point"""
    n1 = grid.n[1]
    j = np.arange(n1, dtype=np.int32)[None, :, None]
    up = np.where(mask, j, np.int32(10 ** 6))
    nearest_above = np.minimum.accumulate(up[:, ::-1, :], axis=1)[:, ::-1, :]
    return (nearest_above - j) * grid.h <= reach


def closing(mask, r, h):
    grown = ndimage.distance_transform_edt(~mask, sampling=h) <= r
    return ndimage.distance_transform_edt(grown, sampling=h) > r


def signed(mask, h):
    """distance to a marked set, below 0 inside it (its border runs half a step from the nearest point centres on
    either side, and SKIN outside the solids: both taken back)"""
    out = np.maximum(ndimage.distance_transform_edt(~mask, sampling=h) - h / 2, 0).astype(np.float32)
    out -= np.maximum(ndimage.distance_transform_edt(mask, sampling=h) - h / 2, 0).astype(np.float32)
    return out + SKIN


def smooth_wall(R, sigma, h):
    """R smoothed over sigma, then lowered wherever the smoothing raised it above R near the wall's surface (so
    the smooth wall holds all of the wall: it rides on a wall's crests and bridges its dips)"""
    s = sigma / h
    Rs = ndimage.gaussian_filter(R, s)
    for _ in range(2):
        over = np.where((R > -0.002) & (R < 3 * sigma), np.maximum(Rs - R, 0), 0).astype(np.float32)
        over = ndimage.maximum_filter(over, size=2 * int(round(s)) + 1)
        Rs = Rs - ndimage.gaussian_filter(over, s)
    return Rs


class Room:
    """The three walls, to be asked at any point: at('W', P) -> distance to the smooth chest wall (metres, below 0
    inside it); least(P) -> the nearest of the three."""

    def __init__(self, work):
        d = np.load(os.path.join(work, 'cavity.npz'))
        self.lo, self.h = d['lo'], float(d['h'])
        self.f = {k: d[k].astype(np.float32) for k in 'WMD'}

    def at(self, key, P):
        c = ((np.asarray(P, dtype=np.float64) - self.lo) / self.h).T
        return ndimage.map_coordinates(self.f[key], c, order=1, mode='nearest') / 1000.0

    def least(self, P):
        return np.minimum(np.minimum(self.at('W', P), self.at('M', P)), self.at('D', P))


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    rng = np.random.default_rng(7)
    firm = chest(WORK, log=log)
    lobes = {n: load_src(n, WORK)[0] for n in LOBES}
    lungs = np.concatenate(list(lobes.values()))
    lo = lungs.min(0) - PAD; lo[1] -= BELOW - PAD
    grid = sdf.Grid(lo, lungs.max(0) + PAD, H)
    log('grid', grid.n.tolist(), grid.size)
    xs = grid.lo[0] + np.arange(grid.n[0]) * H
    axes = {}                                               # each lung's upright axis, its core's ends and the columns on its side
    mid = int(np.searchsorted(xs, 0.0))
    for side, cols in (('right', slice(0, mid)), ('left', slice(mid, grid.n[0]))):
        p = np.concatenate([v for n, v in lobes.items() if n.endswith(side + ' lung')])
        axes[side] = (float(p[:, 0].mean()), float(p[:, 2].mean()), float(p[:, 1].min()) + CORE, float(p[:, 1].max()) - CORE, cols)
    out = {'lo': grid.lo, 'h': np.float64(H)}
    report = {'grid': grid.n.tolist(), 'step_mm': H * 1000, 'vessels': firm.vessels, 'thin_wall_vessels_left_out': firm.left_out, 'walls': {}}
    for key, par in WALLS.items():
        wall = firm.wall(key)
        mask, measured = solid_mask(grid, wall, rng)
        log(key, 'solids marked:', int(mask.sum()), 'points,', measured, 'measured exactly;', len(wall._f), 'solids')
        solid = int(mask.sum())
        if key == 'W':
            for side, (ax, az, y0, y1, cols) in axes.items():
                mask[cols] |= between_ribs(mask, grid, ax, az, cols, BEHIND, BRIDGE)
                mask[cols] |= behind(mask, grid, (ax, az, y0, y1), cols, BEHIND)
        elif key == 'D':
            mask |= below(mask, grid, BEHIND)
        thick = int(mask.sum())
        mask = closing(mask, par['close'], H)
        log(key, 'made thick: +%d points, gaps closed: +%d' % (thick - solid, int(mask.sum()) - thick))
        R = signed(mask, H)
        Rs = smooth_wall(R, par['smooth'], H)
        near = np.abs(R) < 0.006
        d = (Rs - R)[near]
        report['walls'][key] = {'solids': len(wall._f), 'points_in_solids': solid, 'points_made_thick': thick - solid, 'points_closed': int(mask.sum()) - thick,
                                'smooth_wall_stands_off_mm': {'mean': round(float(-d.mean()) * 1000, 2), 'most': round(float(-d.min()) * 1000, 2)},
                                'solid_left_outside_smooth_wall_points': int(((Rs > 0.0002) & (R < 0))[near].sum())}
        log(key, json.dumps(report['walls'][key]))
        out[key] = np.clip(Rs * 1000, -60, 60).astype(np.float16)
        del R, Rs, mask
    np.savez(os.path.join(WORK, 'cavity.npz'), **out)
    json.dump(report, open(os.path.join(WORK, 'cavity_report.json'), 'w'), indent=1)
    log('saved')
