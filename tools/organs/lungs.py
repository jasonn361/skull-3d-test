"""Step 7: the five lung lobes, fitted into the room they have in this body.

Z-Anatomy's lobes dip into nearly everything round them (up to 5 mm into where the pericardium lies, 4 mm into
the descending aorta's tube, 3.5 mm into a vertebral body, 2 mm into the diaphragm, 1 to 2 mm into ribs and
chest muscles; the left subclavian artery runs 13 mm inside the left one) and leave no room for the pleura.
Moving their points one by one does not settle them, and cutting them against every neighbour one by one leaves
creases all over them and torn borders. So each lobe is rebuilt as a closed solid in the room's three smooth
walls (cavity.py: chest wall, mediastinum, diaphragm), the way a lung fills its room:

1. Its extent comes from the source lobe: its inside (generalized winding number, exact distance), and the gap
   between its surface and a wall is filled where the lobe lies behind it as seen straight from that wall: wholly
   when the gap is up to REACH wide, less and less up to twice that. Seen from a wall, nothing is added beside
   the lobe, so its borders stay on the source's lines: the lower borders stay at the ribs the textbooks give.
2. It keeps CLEAR from each smooth wall. In the slit between the chest wall and the diaphragm (the lower
   border) or the mediastinum (the front border) the source's leaf is far thicker than the slit (the slit is
   about 4 mm wide, under 2.5 mm over a tenth of it): there the lobe is a leaf in the middle of the slit that
   takes what the slit leaves (down to SLIT from each wall, at most LEAF thick) and never less than LEAF_MIN.
   Where the slit is pinched narrower than that (a spot less than PINCH across), the leaf dips into the walls'
   own thickness (at most DIP) rather than tear. Where the two walls close on each other for good (the heart
   against the front of the chest, the diaphragm's origin on the lower cartilages) the leaf thins out and the
   lobe ends: a lung has no room there. Between the diaphragm and the mediastinum a lobe has no such leaf. In the corner
   the diaphragm makes with the spine and the mediastinum a lower lobe ends, blunt and in one even line, where the room
   is ENDS wide (corner()): as a leaf it ran into the corner beside the spine as a knife's edge with a ragged border.
3. As a safeguard it keeps HARD from every firm neighbour itself, outside those narrow slits (this only bites
   where a neighbour stands out of its smooth wall).
4. Two lobes of one lung keep FISSURE between them (where the source lets them overlap, each keeps its half).
5. The surface is meshed and brought down to about KEEP triangles. A lobe is one body without handles: a tunnel
   or a strand a few millimetres across that the steps above leave (in a crease at the hilum) is filled or cut first.

The segment patches (Z-Anatomy paints each bronchopulmonary segment as a material on the lobe) are carried over:
every new triangle takes the material of the nearest source triangle that faces the same way, and the triangles a
patch border runs through are split along it, so the borders stay clean lines.

Run: /tmp/bvenv/bin/python -I tools/organs/lungs.py [WORK [lobe name ...]]   (lobes not named are kept as built)
Out: WORK/lungs.npz (<lobe>__v, __f, __m: the material slot of each triangle), WORK/lungs_report.json"""
import sys, os, json, time
import numpy as np
import igl
import trimesh
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import decimate  # noqa: E402
from neighbours import chest  # noqa: E402
from cavity import Room  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, safe, LOBES  # noqa: E402

H = 0.0005                # grid step
CLEAR = 0.0012            # a lung's distance from the smooth walls of its room (the pleura lies between: pleura.py)
SLIT = 0.0008             # ... in the slit between two walls, where the slit leaves no more
LEAF = 0.0025             # the thickness a lobe's leaf in a slit takes when the slit leaves it
LEAF_MIN = 0.0015         # and the least it keeps
SHUT = (-0.0002, 0.0006)  # where a slit's smooth walls close on each other the leaf thins from LEAF_MIN (slit as wide as the
                          # second) to nothing (the first; the smooth walls stand about 0.5 mm in front of the real ones)
PINCH = 0.0050            # ... unless the slit is only pinched: a narrow spot less than this across is passed
DIP = 0.00075             # as far as the leaf may dip into a smooth wall there
HARD = 0.0006             # its least distance from any firm neighbour itself (outside the narrow slits)
REACH = 0.0030            # a gap up to this wide between the source surface and the lobe's place at a wall is filled
ROUND = 0.0010            # rounding of the edge where a lobe starts to give way to a wall
FISSURE = 0.0003          # the gap between two lobes of one lung
KEEP = 10000              # triangles per lobe before its patch borders are cut in
MEND = 0.0015             # a tunnel or a strand up to twice this across that makes a handle in a lobe is closed or cut
APEX = 0.014              # the lung's top is rounded with a ball of this radius (what sticks out narrower than that goes)
SOFT = 0.0025             # ... and its ridges are softened over this width
TOP = 0.045               # both over this much of a lung's height, below its summit
ENDS = 0.0065             # a lower lobe ends where the corner between diaphragm and spine or mediastinum is this wide
BESIDE = (0.022, 0.040)   # ... up to the first from the mediastinum's wall, fading out to the second (the slit at the ribs keeps its leaf)
EVEN = 0.004              # the corner's width is averaged over this distance (so the border runs evenly past every bulge)
BLUNT = 0.004             # and the border is rounded over this width
LABEL_TURN = 0.003        # a source triangle facing the other way counts as this much further off (patches)
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


def join(a, b, k):
    """the larger of two fields (a cut), the edge where they meet rounded over k"""
    return sdf.join(a, b, k, 1)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1), 1e-12)[:, None]


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def walls_at(room, P):
    """the room's three walls at the points: distance to each, and the unit direction away from each"""
    R, g = {}, {}
    for k in 'WMD':
        R[k] = room.at(k, P).astype(np.float32)
        g[k] = unit(np.stack([room.at(k, P + e) - room.at(k, P - e) for e in np.eye(3) * H], 1)).astype(np.float32)
    return R, g


def clearances(R, g, level=None):
    """Each wall's clearance at the points: CLEAR; between the chest wall and a wall that faces it, what leaves the
    leaf its thickness (see the top of this file). level(w): a slit's width with its pinches levelled (None: as
    it is). Returns ({wall: clearance}, the least of them)."""
    c = {k: np.full(len(R['W']), CLEAR, dtype=np.float32) for k in 'WMD'}
    for a, b in (('W', 'D'), ('W', 'M')):
        w = R[a] + R[b]                                                  # the slit's width here
        wide = level(w) if level else w
        leaf = np.clip(wide - 2 * SLIT, LEAF_MIN, LEAF) * smoothstep((wide - SHUT[0]) / (SHUT[1] - SHUT[0]))
        facing = smoothstep((-(g[a] * g[b]).sum(1) - 0.2) / 0.4)        # 1 where the point lies between the two
        cab = CLEAR + facing * (np.maximum(np.minimum(CLEAR, (w - leaf) / 2), -DIP) - CLEAR)
        c[a] = np.minimum(c[a], cab); c[b] = np.minimum(c[b], cab)
    return c, np.minimum(np.minimum(c['W'], c['M']), c['D'])


def levelled(grid, flat, size):
    """-> a function: a field given at the grid points `flat`, its dips narrower than `size` grid steps filled"""
    there = np.zeros(grid.size, dtype=bool)
    there[flat] = True

    def level(w):
        full = grid.full(-1.0)
        full.reshape(-1)[flat] = w
        full = ndimage.maximum_filter(full, size=size)
        full.reshape(-1)[~there] = 1.0
        return ndimage.minimum_filter(full, size=size).reshape(-1)[flat]
    return level


def behind(phi_at, P, g, reach, step):
    """The least of the source lobe's field on the way from each point straight away from a wall (g: the unit
    direction away from it): below 0 where the lobe lies behind the point as seen from the wall."""
    out = phi_at(P)
    for t in np.arange(step, reach + step / 2, step):
        np.minimum(out, phi_at(P + t * g), out=out)
    return out


def lowest(v, centre, n=24):
    """the lowest point (y) of a set of points in each of n directions round an upright axis through centre"""
    a = ((np.arctan2(v[:, 2] - centre[2], v[:, 0] - centre[0]) + np.pi) / (2 * np.pi) * n).astype(int) % n
    out = np.full(n, np.nan)
    for k in np.unique(a):
        out[k] = v[a == k, 1].min()
    return out


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for c in range(3):
        np.add.at(n, f[:, c], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]


def patches_of(v, f, mi):
    """(points, unit normals) -> the material slot of the nearest source triangle that faces the same way"""
    w = np.array([[1, 1, 1], [3, 1, 1], [1, 3, 1], [1, 1, 3], [8, 1, 1], [1, 8, 1], [1, 1, 8], [98, 1, 1], [1, 98, 1], [1, 1, 98],
                  [9, 9, 2], [9, 2, 9], [2, 9, 9], [99, 99, 2], [99, 2, 99], [2, 99, 99]], dtype=np.float64)
    w /= w.sum(1)[:, None]
    tri = v[f]
    pts = np.einsum('sc,fcx->fsx', w, tri).reshape(-1, 3)
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
    tree = cKDTree(np.c_[pts, LABEL_TURN * np.repeat(fn, len(w), axis=0)])
    lab = np.repeat(mi, len(w))
    return lambda p, n: lab[tree.query(np.c_[p, LABEL_TURN * n], workers=-1)[1]]


def handle_loops(v, f):
    """A closed surface's handles: two loops for each (tree and cotree: every edge left over by a spanning tree of the
    points and a spanning tree of the faces closes a loop that runs round or through a handle). Shortest first."""
    from collections import deque
    edges = {}
    for fi, t in enumerate(f):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges.setdefault((min(a, b), max(a, b)), []).append(fi)
    adj = [[] for _ in range(len(v))]
    for a, b in edges:
        adj[a].append(b); adj[b].append(a)
    par = np.full(len(v), -1); tree = set()
    for root in range(len(v)):
        if par[root] >= 0:
            continue
        par[root] = root; q = deque([root])
        while q:
            u = q.popleft()
            for w in adj[u]:
                if par[w] < 0:
                    par[w] = u; tree.add((min(u, w), max(u, w))); q.append(w)
    fadj = [[] for _ in range(len(f))]
    for e, fs in edges.items():
        if e not in tree and len(fs) == 2:
            fadj[fs[0]].append((fs[1], e)); fadj[fs[1]].append((fs[0], e))
    seen = np.zeros(len(f), dtype=bool); cotree = set()
    for root in range(len(f)):
        if seen[root]:
            continue
        seen[root] = True; q = deque([root])
        while q:
            u = q.popleft()
            for w, e in fadj[u]:
                if not seen[w]:
                    seen[w] = True; cotree.add(e); q.append(w)

    def up(x):
        out = [x]
        while par[x] != x:
            x = par[x]; out.append(x)
        return out
    loops = []
    for a, b in edges:
        if (a, b) in tree or (a, b) in cotree:
            continue
        pa, pb = up(a), up(b)
        at = {x: i for i, x in enumerate(pb)}
        i = next((i for i, x in enumerate(pa) if x in at), None)
        if i is None:
            continue
        pts = v[pa[:i + 1] + pb[:at[pa[i]]][::-1]]
        loops.append((float(np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1).sum()), pts.mean(0)))
    return sorted(loops, key=lambda x: x[0])


def mend(full, grid, allowed, tries=4):
    """A lobe is one closed body without handles. Where the field leaves a tunnel through it, or a strand of it,
    a few millimetres across, the tunnel is filled (closing by MEND) or the strand cut (opening by MEND), only
    within the short loop found round that handle, and only where `allowed` (clear of the walls). In place.
    Returns what was done."""
    done = []
    for attempt in range(tries):
        mv, mf = sdf.mesh(full, grid)
        mv, mf, _ = sdf.keep_big(mv, mf, min_share=0.5)
        genus = 1 - trimesh.Trimesh(mv, mf, process=False).euler_number // 2
        if genus <= 0:
            break
        loops = [x for x in handle_loops(mv, mf) if x[0] < 0.040][:genus * 2]
        if not loops:
            break
        for length, centre in loops:
            rad = length / (2 * np.pi) + 2 * MEND
            a = np.maximum(grid.index_of(centre - rad - 2 * MEND), 0); b = np.minimum(grid.index_of(centre + rad + 2 * MEND) + 1, grid.n)
            sub = full[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
            inside = sub < 0
            ijk = np.stack(np.meshgrid(*[np.arange(a[k], b[k]) for k in range(3)], indexing='ij'), -1)
            ball = np.linalg.norm(grid.lo + ijk * grid.h - centre, axis=-1) <= rad
            ok = ball & allowed[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
            if attempt % 2 == 0:                                                             # fill a tunnel
                grown = ndimage.distance_transform_edt(~inside, sampling=grid.h) <= MEND
                closed = ndimage.distance_transform_edt(grown, sampling=grid.h) > MEND
                change = closed & ~inside & ok
                sub[change] = -0.5 * grid.h
            else:                                                                            # cut a strand
                shrunk = ndimage.distance_transform_edt(inside, sampling=grid.h) > MEND
                opened = ndimage.distance_transform_edt(~shrunk, sampling=grid.h) <= MEND
                change = inside & ~opened & ok
                sub[change] = 0.5 * grid.h
            if change.any():
                sub[...] = np.where(ndimage.binary_dilation(change, iterations=2), ndimage.gaussian_filter(sub, 0.7), sub)
            done.append({'what': 'filled' if attempt % 2 == 0 else 'cut', 'grid_points': int(change.sum()), 'loop_mm': round(length * 1000, 1),
                         'at': [round(float(x), 4) for x in centre]})
    return done


def dome(full, grid):
    """The top of a lung as a rounded dome (đỉnh phổi). Cut against the vessels, the scalene muscles and the first rib one
    by one, the summit is left with stubs and sharp ridges between the grooves; in the body it is a smooth dome with
    shallow grooves. So over the highest TOP of the lobe the field is opened with a ball of APEX and smoothed over SOFT.
    Both only ever take away, so the lobe stays off its neighbours."""
    ys = np.flatnonzero((full < 0).any(axis=(0, 2)))
    top = grid.lo[1] + ys[-1] * H
    j = max(0, int((top - TOP - 0.004 - 2 * APEX - grid.lo[1]) / H))
    part = full[:, j:]
    solid = part < 0
    depth = ndimage.distance_transform_edt(solid, sampling=H).astype(np.float32)
    core = depth > APEX
    opened = ndimage.distance_transform_edt(~core, sampling=H).astype(np.float32) - APEX if core.any() else np.full(part.shape, 1.0, dtype=np.float32)
    opened = np.maximum(opened, np.where(solid, H / 2 - depth, H / 2))
    signed = np.where(solid, H / 2 - depth, ndimage.distance_transform_edt(~solid, sampling=H).astype(np.float32) - H / 2)
    soft = ndimage.gaussian_filter(np.maximum(signed, np.minimum(opened, 0.004)).astype(np.float32), SOFT / H)
    y = grid.lo[1] + (j + np.arange(part.shape[1])) * H
    t = smoothstep((y - (top - TOP)) / 0.015)[None, :, None]
    full[:, j:] = part + t * np.maximum(np.clip(soft, -3 * H, 3 * H) - part, 0)
    return round(float(top), 4)


def corner(room, v, P, h=0.001):
    """How far each point of P lies beyond the line where a lower lobe (points v) ends in the corner between the diaphragm and
    the spine or the mediastinum (below 0: before it): where the room between them, averaged over EVEN, is ENDS wide."""
    grid = sdf.Grid(v.min(0), v.max(0), h, pad=0.012)
    at = {k: room.at(k, grid.points(np.arange(grid.size))).reshape(grid.n) for k in 'WMD'}
    free = np.minimum(np.minimum(at['W'], at['M']), at['D']) > 0
    share = ndimage.gaussian_filter(free.astype(np.float32), EVEN / h)
    wide = ndimage.gaussian_filter(np.where(free, at['D'] + np.minimum(at['M'], at['W']), 0).astype(np.float32), EVEN / h) / np.maximum(share, 1e-3)
    beyond = ENDS * (1 - smoothstep((at['M'] - BESIDE[0]) / (BESIDE[1] - BESIDE[0]))) - wide
    beyond /= np.maximum(np.sqrt(sum(a ** 2 for a in np.gradient(beyond, h))), 0.12)          # (a width -> a distance)
    return ndimage.map_coordinates(beyond, ((P - grid.lo) / h).T, order=1, mode='nearest').astype(np.float32)


def cut_in(v, f, label):
    """Split the triangles a patch border runs through along it. label(points, normals) -> patch.
    Returns (vertices, faces, the patch of each face)."""
    vn = vertex_normals(v, f)
    lv = label(v, vn)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    e = np.unique(e, axis=0)
    e = e[lv[e[:, 0]] != lv[e[:, 1]]]
    lo = np.zeros(len(e)); hi = np.ones(len(e))
    for _ in range(12):                                     # where along the edge the patch changes
        mid = (lo + hi) / 2
        p = v[e[:, 0]] + mid[:, None] * (v[e[:, 1]] - v[e[:, 0]])
        n = vn[e[:, 0]] + mid[:, None] * (vn[e[:, 1]] - vn[e[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
        same = label(p, n) == lv[e[:, 0]]
        lo = np.where(same, mid, lo); hi = np.where(same, hi, mid)
    t = np.clip((lo + hi) / 2, 0.2, 0.8)                    # (never so near a corner that a sliver is left)
    new_v = v[e[:, 0]] + t[:, None] * (v[e[:, 1]] - v[e[:, 0]])
    at = {(int(a), int(b)): len(v) + i for i, (a, b) in enumerate(e)}
    mid_of = lambda a, b: at[(min(a, b), max(a, b))]        # noqa: E731
    out_v = [v, new_v]; out_f, out_m = [], []
    extra = len(v) + len(new_v)
    centres = []
    for a, b, c in f.tolist():
        la, lb, lc = lv[a], lv[b], lv[c]
        if la == lb == lc:
            out_f.append((a, b, c)); out_m.append(la)
        elif la != lb and lb != lc and la != lc:              # three patches meet: six triangles round the middle
            g = extra + len(centres); centres.append((v[a] + v[b] + v[c]) / 3)
            ab, bc, ca = mid_of(a, b), mid_of(b, c), mid_of(c, a)
            out_f += [(a, ab, g), (ab, b, g), (b, bc, g), (bc, c, g), (c, ca, g), (ca, a, g)]
            out_m += [la, lb, lb, lc, lc, la]
        else:                                                 # one corner in another patch than the other two
            if lb == lc:
                x, y, z = a, b, c
            elif la == lc:
                x, y, z = b, c, a
            else:
                x, y, z = c, a, b
            p, q = mid_of(x, y), mid_of(z, x)
            out_f += [(x, p, q), (p, y, z), (p, z, q)]
            out_m += [lv[x], lv[y], lv[y]]
    if centres:
        out_v.append(np.asarray(centres))
    return np.vstack(out_v), np.asarray(out_f, dtype=np.int64), np.asarray(out_m, dtype=np.int32)


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    only = sys.argv[2:]
    firm = chest(WORK, log=log)
    room = Room(WORK)
    src = {n: load_src(n, WORK) for n in LOBES}
    src = {n: (np.asarray(v, dtype=np.float64), np.asarray(f, dtype=np.int64), np.asarray(mi)) for n, (v, f, mi) in src.items()}
    out, report = {}, {'lobes': {}}
    if only:                                                                                 # the others stay as built
        out = dict(np.load(os.path.join(WORK, 'lungs.npz')))
        report = json.load(open(os.path.join(WORK, 'lungs_report.json')))
    report.update({'grid_step_mm': H * 1000, 'clear_mm': CLEAR * 1000, 'hard_mm': HARD * 1000, 'vessels_counted': firm.vessels,
                   'thin_wall_vessels_left_out': firm.left_out})
    for name, (v, f, mi) in src.items():
        if only and name not in only:
            continue
        reach = 2 * REACH + CLEAR + 2 * H                                                    # as far out as a lobe can grow
        grid = sdf.Grid(v.min(0), v.max(0), H, pad=reach + 0.002)
        inside = grid.eval(sdf.winding(v, f), where=grid.box(v.min(0), v.max(0), pad=2 * H)) > 0.5
        near = inside | (ndimage.distance_transform_edt(~inside, sampling=H) < reach)
        flat = np.flatnonzero(near.ravel())
        P = grid.points(flat)
        ins = inside.ravel()[flat]
        dist = sdf.distance(v, f)(P)
        phi = np.where(ins, -dist, dist).astype(np.float32)
        del dist, inside, near
        on_grid = grid.full(reach)
        on_grid.reshape(-1)[flat] = phi
        phi_at = lambda Q: ndimage.map_coordinates(on_grid, ((Q - grid.lo) / H).T, order=1, mode='nearest')   # noqa: E731
        R, g = walls_at(room, P)
        c, c_least = clearances(R, g, levelled(grid, flat, int(round(PINCH / H)) + 1))
        least = np.minimum(np.minimum(R['W'], R['M']), R['D'])
        log(name, 'grid', grid.n.tolist(), 'points', len(P))
        # 1. the extent: the source lobe, and the gaps between it and the walls it lies behind
        field = phi.copy()
        for k in 'WMD':
            fill = 2 * phi + R[k] - 2 * REACH - c[k]                                         # below 0 in a gap narrow enough
            m = (fill < phi) & (phi > -4 * H)
            cover = np.maximum(fill[m], behind(phi_at, P[m], g[k][m].astype(np.float64), 2 * REACH + CLEAR, H))
            field[m] = np.minimum(field[m], cover)
        del on_grid
        # 4. the fissures
        side = name.split(' of ')[1]
        for other, (ov, of_, _) in src.items():
            if other != name and other.split(' of ')[1] == side:
                m = ((P > ov.min(0) - 0.004) & (P < ov.max(0) + 0.004)).all(1)
                oth = sdf.signed_closest(ov, of_)(P[m])[0]
                field[m] = join(field[m], (phi[m] - oth) / 2 + FISSURE / 2, 0.0003)
        # 2. the walls
        for k in 'WMD':
            field = join(field, c[k] - R[k], ROUND)
        ends = 0.0
        if 'Inferior' in name:
            was = field < 0
            field = join(field, corner(room, v, P), BLUNT)
            ends = float((was & (field >= 0)).sum()) * H ** 3 * 1e6
        # 3. the safeguard
        guard = (field < 2 * H) & (least < CLEAR + 0.003) & (c_least > SLIT - 1e-5)
        d = firm.signed(P[guard])
        bites = int(((HARD - d > field[guard]) & (field[guard] < 0)).sum())
        field[guard] = join(field[guard], (HARD - d).astype(np.float32), 0.0003)
        added = float(((field < 0) & (phi > 0)).sum()) * H ** 3 * 1e6
        taken = float(((field >= 0) & (phi < 0)).sum()) * H ** 3 * 1e6
        # 5. the mesh
        full = grid.full(3 * H)
        full.reshape(-1)[flat] = np.clip(field, -3 * H, 3 * H)
        full = ndimage.gaussian_filter(full, 0.7)
        allowed = grid.full(False, dtype=bool)
        allowed.reshape(-1)[flat] = least > CLEAR + MEND
        if 'Superior' in name:
            dome(full, grid)
        mended = mend(full, grid, allowed)
        mv, mf = sdf.mesh(full, grid)
        del full, allowed
        mv, mf, vols = sdf.keep_big(mv, mf, min_share=0.5)
        whole = trimesh.Trimesh(mv, mf, process=False)
        mv, mf = decimate(mv, mf, KEEP)
        nv, nf, nm = cut_in(mv, mf, patches_of(v, f, mi))
        tm = trimesh.Trimesh(nv, nf, process=False)
        # how it sits
        Q = np.concatenate([nv, nv[nf].mean(1), (nv[nf[:, [0, 1, 2]]] + nv[nf[:, [1, 2, 0]]]).reshape(-1, 3) / 2])
        S, _, G = firm.at(Q)
        RQ, gQ = walls_at(room, Q)
        slit = clearances(RQ, gQ)[1] < SLIT - 1e-5                                           # in a narrow slit
        gone = np.sqrt(np.maximum(igl.point_mesh_squared_distance(np.ascontiguousarray(v), np.ascontiguousarray(nv), np.ascontiguousarray(nf))[0], 0))
        off = sdf.signed_closest(v, f)(nv)[0]                                                # the new surface against the source's
        centre = v.mean(0)
        rise = (lowest(nv, centre) - lowest(v, centre)) * 1000                               # the lower border against the source's
        rep = {'triangles': int(len(nf)), 'watertight': bool(tm.is_watertight), 'handles': int(1 - tm.euler_number // 2), 'pieces_dropped': int((vols < 0.5 * vols.max()).sum()),
               'volume_cm3': round(abs(whole.volume) * 1e6, 1), 'source_volume_cm3': round(abs(sdf.signed_volume(v, f)) * 1e6, 1), 'added_to_the_source_cm3': round(added, 1),
               'taken_from_the_source_cm3': round(taken, 1), 'source_triangles': int(len(f)), 'grid_points_the_safeguard_cut': bites, 'handles_mended': mended, 'ends_before_the_corner_beside_the_spine_cm3': round(ends, 1),
               'nearest_neighbour_outside_slits_mm': round(float(S[~slit].min()) * 1000, 2),
               'in_narrow_slits': {'share_of_surface': round(float(slit.mean()), 3), 'nearest_neighbour_mm': round(float(S[slit].min()) * 1000, 2) if slit.any() else None,
                                   'places_inside_a_neighbour': int((S[slit] < 0).sum())},
               'nearest_by_group_mm': {firm.groups[k]: round(float(S[G == k].min()) * 1000, 2) for k in np.unique(G) if S[G == k].min() < 0.003},
               'source_points_off_the_new_surface_by_more_than_mm': {str(k): int((gone > k / 1000).sum()) for k in (1, 2, 4, 8)},
               'most_cut_away_mm': round(float(-off.min()) * 1000, 2), 'most_grown_mm': round(float(off.max()) * 1000, 2),
               'lowest_point_above_the_source_mm_in_24_directions': {'mean': round(float(np.nanmean(rise)), 2), 'most': round(float(np.nanmax(rise)), 2), 'least': round(float(np.nanmin(rise)), 2)},
               'patches': np.bincount(nm, minlength=int(mi.max()) + 1).tolist(), 'source_patches': np.bincount(mi).tolist()}
        report['lobes'][name] = rep
        out[safe(name) + '__v'] = nv; out[safe(name) + '__f'] = nf.astype(np.int32); out[safe(name) + '__m'] = nm
        log(name, json.dumps(rep))
    np.savez_compressed(os.path.join(WORK, 'lungs.npz'), **out)
    json.dump(report, open(os.path.join(WORK, 'lungs_report.json'), 'w'), indent=1)
