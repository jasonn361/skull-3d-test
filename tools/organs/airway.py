"""Step 4: the airway below the larynx as closed, hollow pieces: the trachea (its neck part and its chest part),
the right and left main bronchus and the five lobar bronchi, each lobar bronchus with its segmental branches.

Geometry: BodyParts3D's trachea and bronchial tree (the real, branching tree of this body; Z-Anatomy keeps the
trachea but redrew the bronchi as plain tubes). Names: Z-Anatomy's bronchus curves, one object per named bronchus
down to the segmental bronchi (sources.BRONCHI). Every point of the tree's surface takes the name of the
Z-Anatomy tube it lies on; the finer twigs beyond Z-Anatomy's tubes take the name of the branch they grow from
(the nearest named point along the surface, not through the air). Those names are for the segmental bronchi. The left
medial basal segmental bronchus is in neither source: it is built along sources.LEFT_B7 and blended into its stem.
The source draws the cartilage rings on the trachea only; the two main bronchi get theirs here (RINGED), open at the
back like the trachea's, as every textbook figure shows them (Võ Trường Toản, figures 8.11 and 8.14).

Where one piece ends and the next begins is one straight cut (CUTS): at each branching the plane nearest the fork
that cuts the branch's tube as one round ring, so each piece shown on its own has a clean end. The trachea keeps its
fork with the carina (bifurcatio tracheae). The right main bronchus ends on one ring too, just where three tubes
leave it at the same height: the middle lobar bronchus in front, the inferior lobar bronchus, and the superior
segmental bronchus of the inferior lobe at the back. Beyond that ring the middle and the inferior lobar bronchus part
in the plane through the web between them (WEB). Everything beyond a cut belongs to the branch.

The source's tree is a little larger than the lungs that were fitted to this body: its finest twigs would come out of
the lungs' surface. So after lungs.py this step runs once more (--ends): the five lobar bronchi are built again, every
twig that would reach the surface of its own lobe cut straight across just under it (DEEP), its end closed.

The three BodyParts3D bodies (trachea, right tree, left tree) are joined, given a wall WALL thick (the tubes are
solid in the source; a lumen appears wherever a tube is wider than twice the wall) and cut into the named pieces
with a smooth boundary (sdf.py). The trachea starts under the cricotracheal ligament and is cut by the superior
thoracic aperture into its neck and chest part (borders.py). The pieces are built AT_ONCE at a time, each in a
process of its own.

Run: /tmp/bvenv/bin/python -I tools/organs/airway.py [WORK] [--only <piece>,<piece>]     (--only: these again, the others kept)
     /tmp/bvenv/bin/python -I tools/organs/airway.py [WORK] --ends                        (after lungs.py, see above)
Out: WORK/airway.npz (<piece>__v, <piece>__f), WORK/airway_names.npz (the tree's surface with the Z-Anatomy
     object of every face, for the landmark step), WORK/airway_report.json"""
import sys, os, json, time, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import igl
import trimesh
from scipy import ndimage, sparse
from scipy.interpolate import CubicSpline
from scipy.sparse import csgraph
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf  # noqa: E402
import borders  # noqa: E402
from meshops import tube_mesh  # noqa: E402
from sources import BRONCHI, BP, LEFT_B7, WORK as WORK_DEFAULT, load_bp  # noqa: E402

ARGS = sys.argv[1:]
ONE = ARGS[ARGS.index('--piece') + 1] if '--piece' in ARGS else None      # (a call of this script by itself, for one piece)
ONLY = ARGS[ARGS.index('--only') + 1] if '--only' in ARGS else None
ENDS = '--ends' in ARGS
WORK = next((a for a in ARGS if not a.startswith('--') and a not in (ONE, ONLY)), WORK_DEFAULT)
H = float(os.environ.get('AIRWAY_STEP', 0.0003))
WALL = 0.0015
SMOOTH = 0.0010
PARTS = ['trachea', 'right_main', 'right_superior', 'right_middle', 'right_inferior', 'left_main', 'left_superior', 'left_inferior']
# where each branch is cut from the piece before it, in this order: (the branch, its Z-Anatomy curve, the piece it is cut from)
CUTS = [('right_main', 'Right main bronchus', 'trachea'), ('right_superior', 'Right superior lobar bronchus', 'right_main'),
        ('right_inferior', 'Right inferior lobar bronchus', 'right_main'), ('right_middle', 'Middle lobar bronchus.r', 'right_inferior'),
        ('left_main', 'Left main bronchus', 'trachea'), ('left_superior', 'Left superior lobar bronchus', 'left_main'),
        ('left_inferior', 'Left inferior lobar bronchus', 'left_main')]
WEB = {'right_middle'}     # these two part in the plane through the web between them, not on a ring of their own
TILT = 50                  # the cut may lean this many degrees against the tube's own cross-section
ROUND_LOSS = 1.12          # the cut nearest the fork whose ring is at most this much larger than the smallest one
BLEND = 0.0020             # the branch built here runs into its stem with a rounding of this size
SEAM, SEAM_SOFT = 0.003, 0.0009   # the source's two trees begin with a small step on the trachea: smoothed over the second, this far round it
# the main bronchi's middle lines, from the fork outward; the trachea's own rings are 5.4 mm apart and 1.0 mm high
RINGED = {'right_main': ('Right main bronchus', 'Intermediate bronchus.r'), 'left_main': ('Left main bronchus',)}
RING_STEP, RING_HIGH = 0.0046, 0.0009
RING_ENDS = (50, 65)       # degrees from straight back: between these a ring runs out into the membranous wall
# the lobe each lobar bronchus and its branches lie in (lungs.py); a twig ends DEEP under the surface of its lobe when it
# would come nearer to it than NEAREST
LOBES = {'right_superior': 'Superior_lobe_of_right_lung', 'right_middle': 'Middle_lobe_of_right_lung', 'right_inferior': 'Inferior_lobe_of_right_lung',
         'left_superior': 'Superior_lobe_of_left_lung', 'left_inferior': 'Inferior_lobe_of_left_lung'}
DEEP, NEAREST = 0.005, 0.0035
ENDED = len(PARTS)         # the label of what lies beyond such an end
AT_ONCE = 4
SEED = 0.0025              # a surface point this near a named tube carries its name
t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)


PIECES = os.path.join(WORK, 'airway_pieces')


def surface():
    """the airway's outer surface: (the three bodies, all points, the outer faces, the body of every face)"""
    solids = sdf.bodies(*load_bp(BP['trachea'])) + sdf.bodies(*load_bp(BP['bronchus']))
    log('bodies', [len(f) for _, f in solids])
    # the faces where two bodies lie against each other are inside the joined airway: not part of its surface
    ext = []
    for i, (v, f) in enumerate(solids):
        c = v[f].mean(1)
        n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
        inner = np.zeros(len(f), dtype=bool)
        for j, (w, g) in enumerate(solids):
            if j != i:
                box = np.all((c > w.min(0) - 0.001) & (c < w.max(0) + 0.001), 1)
                if box.any():
                    inner[np.flatnonzero(box)] |= (sdf.winding(w, g)(c[box] - 0.0002 * n[box]) > 0.5) & (sdf.distance(w, g)(c[box]) < 0.0006)
        ext.append(~inner)
    V = np.concatenate([v for v, _ in solids]); off = np.cumsum([0] + [len(v) for v, _ in solids])
    F = np.concatenate([f[e] + off[i] for i, ((_, f), e) in enumerate(zip(solids, ext))])
    body = np.concatenate([np.full(int(e.sum()), i) for i, e in enumerate(ext)])
    log('surface triangles', len(F), 'inner faces dropped', int(sum((~e).sum() for e in ext)))
    return solids, V, F, body


def main_line(curves, solids):
    """the trachea's own middle line down to the fork: [[x, y, z, width], ...]"""
    top = borders.trachea_top()
    fork = np.array(curves['Right main bronchus']['lines'][0][-1][:3])
    tv, line = solids[0][0], []
    for y in np.arange(top + 0.004, fork[1] + 0.004, -0.002):
        m = np.abs(tv[:, 1] - y) < 0.002
        if m.sum() > 8:
            p = tv[m]
            line.append([(p[:, 0].min() + p[:, 0].max()) / 2, y, (p[:, 2].min() + p[:, 2].max()) / 2, p[:, 0].max() - p[:, 0].min()])
    return line + [[*fork, line[-1][3]]]


def names(V, F, curves, trachea_line, objects):
    """the Z-Anatomy object of every face"""
    samples, s_obj, s_rad = [], [], []
    for k, (name, part, num) in enumerate(objects):
        for ln in ([trachea_line] if k == 0 else curves[name]['lines']):
            a = np.array(ln, dtype=float)
            s = arc(a); t = np.arange(0, s[-1], 0.0004)
            samples.append(np.stack([np.interp(t, s, a[:, i]) for i in range(3)], 1))
            s_obj.append(np.full(len(t), k)); s_rad.append(np.interp(t, s, a[:, 3]) / 2)
    samples = np.concatenate(samples); s_obj = np.concatenate(s_obj); s_rad = np.concatenate(s_rad)
    used = np.unique(F)
    dist, idx = cKDTree(samples).query(V[used], k=48, distance_upper_bound=0.03)
    gap = np.where(np.isfinite(dist), dist - s_rad[np.minimum(idx, len(samples) - 1)], np.inf)   # from the tube's own surface
    best = gap.argmin(1)
    vgap = gap[np.arange(len(used)), best]
    vobj = s_obj[np.minimum(idx[np.arange(len(used)), best], len(samples) - 1)]
    seed = vgap < SEED
    log('surface points on a named tube', int(seed.sum()), 'of', len(used), '| median gap mm', round(float(np.median(vgap[seed])) * 1000, 2))
    # the rest: the nearest named point along the surface
    loc = -np.ones(len(V), dtype=np.int64); loc[used] = np.arange(len(used))
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
    G = sparse.coo_matrix((w, (loc[e[:, 0]], loc[e[:, 1]])), shape=(len(used), len(used))).tocsr()
    G = G.maximum(G.T)
    _, _, src = csgraph.dijkstra(G, directed=False, indices=np.flatnonzero(seed), min_only=True, return_predecessors=True)
    vobj = np.where(src >= 0, vobj[np.maximum(src, 0)], vobj)
    fobj = np.stack([vobj[loc[F[:, k]]] for k in range(3)], 1)
    return np.where(fobj[:, 1] == fobj[:, 2], fobj[:, 1], fobj[:, 0])          # two of three agree, else the first


def arc(a):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])


def left_b7():
    """the middle lines of the branch built here: [[x, y, z, width], ...] every half millimetre. Once the lobe has its shape
    (--ends) they run no nearer to its surface than DEEP: they move in where they would (up to 2 mm in the thin inner
    part of the lobe), both alike, so that the second one still begins on the first"""
    out = []
    for line in LEFT_B7:
        a = np.array(line) / 1000; s = arc(a)
        a = CubicSpline(s, a, bc_type='natural')(np.linspace(0, s[-1], int(s[-1] / 0.0005) + 1))
        if ENDS:
            d = np.load(os.path.join(WORK, 'lungs.npz')); name = LOBES['left_inferior']
            v, f = np.ascontiguousarray(d[name + '__v'], np.float64), np.ascontiguousarray(d[name + '__f'], np.int64)
            for _ in range(60):
                P = np.ascontiguousarray(a[:, :3])
                D, Q = depth('left_inferior', P), igl.point_mesh_squared_distance(P, v, f)[2]
                need = np.clip(DEEP + 0.0002 + a[:, 3] / 2 - D, 0, None)
                if need.max() < 0.0001:
                    break
                way = (P - Q) * np.sign(D)[:, None]; way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
                a[:, :3] += ndimage.gaussian_filter1d(need[:, None] * way, 4, axis=0, mode='nearest')
            else:
                raise SystemExit('the medial basal bronchus built here finds no room in its lobe')
        out.append(a)
    return out


def depth(piece, P):
    """how deep the points P lie in the lobe of this lobar bronchus (below 0: outside it)"""
    d = np.load(os.path.join(WORK, 'lungs.npz')); v, f = d[LOBES[piece] + '__v'], d[LOBES[piece] + '__f']
    return np.where(sdf.winding(v, f)(P) > 0.5, 1, -1) * sdf.distance(v, f)(P)


def tube_field(lines, P):
    """the distance of the points P from the round tubes along the lines (below 0 inside one)"""
    out = np.full(len(P), np.inf)
    for l in lines:
        d, i = cKDTree(l[:, :3]).query(P, k=3)
        out = np.minimum(out, (d - l[i, 3] / 2).min(1))
    return out


def ease(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ring_places(key, P, pts, cut):
    """where the points P of a main bronchus lie among its rings: (how far along it, in rings: a whole number is the middle of a band
    between two rings, a half the middle of a ring; the angle from straight back, degrees; metres from its branches).
    `pts`: the points of its smooth surface, `cut`: (point, direction) where the piece begins, in a band."""
    curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    line, end = [], np.array(curves[RINGED['right_main'][0]]['lines'][0][-1][:3])                      # (the fork)
    for c in RINGED[key]:
        l = np.array(curves[c]['lines'][0], dtype=float)[:, :3]
        l = l if np.linalg.norm(l[0] - end) < np.linalg.norm(l[-1] - end) else l[::-1]
        line.append(l); end = l[-1]
    line = np.concatenate(line); keep = np.r_[True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-4]; line = line[keep]
    s = arc(line); t = np.arange(0, s[-1], 0.0005)
    a = ndimage.gaussian_filter1d(np.stack([np.interp(t, s, line[:, k]) for k in range(3)], 1), 5, axis=0, mode='nearest')
    others = [np.array(l, dtype=float) for c, p, _ in BRONCHI if p != key and p.split('_')[0] == key.split('_')[0] for l in curves[c]['lines']]
    others = [np.stack([np.interp(np.arange(0, arc(l)[-1], 0.0005), arc(l), l[:, k]) for k in range(4)], 1) for l in others]
    pts = pts[tube_field(others, pts) > 0.001]                                   # (the tube's own wall, clear of its branches)
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)                  # noqa: E731
    for _ in range(3):                                                           # the line drawn into the middle of the tube
        tan = unit(np.gradient(a, axis=0)); u = unit(np.cross(tan, [0, 0, 1.0])); w = np.cross(tan, u)
        at, off = [], []
        for i in range(0, len(a), 4):
            d = pts - a[i]; m = (np.abs(d @ tan[i]) < 0.0012) & (np.linalg.norm(d, axis=1) < 0.014)
            x, y = d[m] @ u[i], d[m] @ w[i]
            if m.sum() > 12 and len(np.unique(np.floor(np.arctan2(y, x) / (np.pi / 4)))) == 8:         # (seen all round)
                at.append(i); off.append((x.min() + x.max()) / 2 * u[i] + (y.min() + y.max()) / 2 * w[i])
        off = np.stack([np.interp(np.arange(len(a)), at, np.array(off)[:, k]) for k in range(3)], 1)
        a = a + ndimage.gaussian_filter1d(off, 6, axis=0, mode='nearest')
    tan = unit(np.gradient(a, axis=0))
    first = np.flatnonzero((a - cut[0]) @ cut[1] > 0)[0] * 0.0005
    at, turn = np.zeros(len(P)), np.zeros(len(P))
    for k in range(0, len(P), 20000):                                            # (from all of the line that lies about as near as its nearest point:
        d = P[k:k + 20000, None] - a; far = (d ** 2).sum(2); along = (d * tan).sum(2)      # on the inner side of a bend that one jumps, and with it a ring's border)
        w = np.exp((far.min(1, keepdims=True) - far) / (2 * 0.0012 ** 2)); w /= w.sum(1, keepdims=True); at[k:k + 20000] = (w * (np.arange(len(a)) * 0.0005 + along)).sum(1)
        way, out = unit(w @ tan), unit((w[..., None] * (d - along[..., None] * tan)).sum(1)); back = unit(np.array([0, 0, -1.0]) + way * way[:, 2:3])      # (straight back, across the tube)
        turn[k:k + 20000] = np.degrees(np.arccos(np.clip((out * back).sum(1), -1, 1)))
    return (at - first) / RING_STEP, turn, tube_field(others, P)


def ring_relief(key, P, pts, cut):
    """how far the wall of a main bronchus stands out (+, a ring) or lies in (-, the band between two rings) at the points P"""
    at, turn, clear = ring_places(key, P, pts, cut)
    return RING_HIGH * (ease(0.5 - 0.5 * np.cos(2 * np.pi * at), 0.2, 0.7) - 0.5) * ease(turn, *RING_ENDS) * ease(clear, 0.0, 0.0025)


def ring_border(key, P, pts, cut):
    """below 0 on the rings of a main bronchus: metres from a ring's border (where its relief changes sign), measured along the tube. The
    first ring lies wholly below the fork, and a ring ends where a branch leaves the tube (half its height is left there)"""
    at, _, clear = ring_places(key, P, pts, cut); at = at - 0.5
    return np.maximum((np.abs(at - np.maximum(np.round(at), 0)) - np.arccos(-0.1) / (2 * np.pi)) * RING_STEP, 0.00125 - clear)


def trachea_grooves():
    """the bands between the trachea's own rings: every one lies in a plane, y = a + b x + c z. (their planes from the head down, half their
    height), measured on the finished tube: where its wall, looked at from its middle, lies in between two places that stand out"""
    kept = os.path.join(WORK, 'trachea_grooves.json')
    if os.path.exists(kept) and os.path.getmtime(kept) > os.path.getmtime(os.path.join(WORK, 'airway.npz')):
        d = json.load(open(kept)); return np.array(d['planes']), d['half']
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    d = np.load(os.path.join(WORK, 'airway.npz')); T = np.concatenate([d[k + '__v'][d[k + '__f']] for k in ('trachea_cervical', 'trachea_thoracic')]).astype(np.float32); V = T.reshape(-1, 3)
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, np.ascontiguousarray(T)); step = 0.0002; Y = np.arange(V[:, 1].min() + 0.008, V[:, 1].max() - 0.0035, step); turn = np.radians(np.arange(-100, 101, 4))      # (0: straight to the front)
    near = [V[np.abs(V[:, 1] - y) < 0.002] for y in Y[::10]]; mid = ndimage.gaussian_filter1d(np.array([(q.min(0) + q.max(0)) / 2 for q in near])[:, [0, 2]], 2, axis=0, mode='nearest'); mid = np.stack([np.interp(Y, Y[::10], m) for m in mid.T], 1)
    found = []
    for a in turn:
        w = np.array([np.sin(a), 0, np.cos(a)]); o = np.c_[mid[:, 0], Y, mid[:, 1]] + 0.03 * w; r = 0.03 - scene.run(o.astype(np.float32), np.tile(-w, (len(Y), 1)).astype(np.float32), query='DISTANCE').astype(float)
        r = ndimage.median_filter(r, 5); r -= ndimage.gaussian_filter1d(r, 0.0027 / step); low = np.flatnonzero((r == ndimage.minimum_filter1d(r, 13)) & (r < -0.0003))
        for i in low:
            lo, hi = i, i
            while lo > 0 and r[lo] < 0:
                lo -= 1
            while hi < len(r) - 1 and r[hi] < 0:
                hi += 1
            found.append([*(mid[i] + (r[i] + 0.0085) * w[[0, 2]]), Y[i], (hi - lo) * step / 2, a])
    F = np.array(found); front = np.sort(F[np.abs(F[:, 4]) < 0.04, 2])[::-1]; planes = []; slope = np.zeros(2)
    for _ in range(3):                                                           # (a band's points all round, with the slope known so far)
        planes = []; at = F[:, 2] - F[:, :2] @ slope; start = [np.median(at[(np.abs(F[:, 2] - y) < 0.0008) & (np.abs(F[:, 4]) < 0.2)]) for y in front]
        for a in start:
            k = np.abs(at - a) < 0.0012; planes.append(np.linalg.lstsq(np.c_[np.ones(k.sum()), F[k, :2]], F[k, 2], rcond=None)[0])
        slope = np.median(np.array(planes)[:, 1:], 0)
    half = float(np.median(F[np.abs(F[:, 4]) < 1.2, 3])); json.dump({'planes': np.array(planes).tolist(), 'half': half}, open(kept, 'w')); return np.array(planes), half


def between_grooves(P):
    """below 0 on the trachea's rings: metres from a ring's border. Under the last band the wall widens to the fork and has no ring"""
    planes, half = trachea_grooves(); d = P[:, 1, None] - (planes[:, 0] + P[:, [0, 2]] @ planes[:, 1:].T); return np.where(d[:, -1] < 0, half - d[:, -1], half - np.abs(d).min(1))


def ring(mesh, q, n, least):
    """the loop in which a plane cuts the surface round the point q: (area, its farthest point from q), or None; a loop
    that comes nearer to q than `least` is only a piece of the tube (where two tubes still lie against each other)"""
    sec = mesh.section(plane_origin=q, plane_normal=n)
    best = None
    u = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0])
    u /= np.linalg.norm(u); w = np.cross(n, u)
    for e in (sec.discrete if sec is not None else []):
        e = np.asarray(e)
        if len(e) < 4 or np.linalg.norm(e[0] - e[-1]) > 1e-6:
            continue
        x, y = (e - q) @ u, (e - q) @ w
        turn = np.diff(np.arctan2(y, x)); turn = (turn + np.pi) % (2 * np.pi) - np.pi
        if abs(turn.sum()) > np.pi and np.hypot(x, y).min() > least:
            A = 0.5 * abs(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))
            if best is None or A < best[0]:
                best = (A, float(np.hypot(x, y).max()))
    return best


def cut_plane(mesh, line, fork, own):
    """the straight cut between a branch and the piece it grows from: (a point on the branch's middle line, the
    direction away from the fork, the ring's reach). Planes across the branch every millimetre from the fork on, leaning
    up to TILT degrees; the one nearest the fork whose ring is at most ROUND_LOSS times the smallest ring is taken.
    `own` holds the lines of the branch's own side branches: each has to leave the tube beyond the cut (the superior
    segmental bronchus of the inferior lobe starts right opposite the middle lobar bronchus)."""
    a = np.array(line, dtype=float)
    if np.linalg.norm(a[0, :3] - fork) > np.linalg.norm(a[-1, :3] - fork):
        a = a[::-1]
    s = arc(a)
    P = lambda x: np.array([np.interp(x, s, a[:, k]) for k in range(3)])      # noqa: E731
    found = []
    for t in np.arange(0.002, min(s[-1] - 0.001, 0.022), 0.001):
        q = P(t); d = P(min(t + 0.003, s[-1])) - P(max(t - 0.003, 0)); d /= np.linalg.norm(d)
        least = np.interp(t, s, a[:, 3]) / 4                                     # (half the tube's radius)
        u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(d, u)
        rows = []
        for lean in np.radians(np.arange(0, TILT + 1, 10)):
            for turn in (np.radians(np.arange(0, 360, 30)) if lean > 0 else [0.0]):
                n = np.cos(lean) * d + np.sin(lean) * (np.cos(turn) * u + np.sin(turn) * w)
                if any(((l[:, :3] - q) @ n - l[:, 3] / 2).min() < 0 for l in own):
                    continue
                r = ring(mesh, q, n, least)
                if r:
                    rows.append((r[0], t, q, n, r[1]))
        if rows:
            found.append(min(rows, key=lambda r: r[0]))
    small = min(r[0] for r in found)
    A, t, q, n, reach = next(r for r in found if r[0] <= ROUND_LOSS * small)
    return q, n, reach, {'mm_from_the_fork': round(float(t) * 1000, 1), 'ring_mm2': round(float(A) * 1e6, 1), 'smallest_ring_mm2': round(float(small) * 1e6, 1),
                         'at': q.round(6).tolist(), 'away_from_the_fork': n.round(6).tolist()}


def web_plane(mesh, line, other, fork, ring_at, ring_n):
    """the cut between two branches that leave the same ring: the plane that halves the angle between them, through the
    web where their walls meet (the plane whose section reaches least far down between the two). Returned like cut_plane."""
    way = []
    for l in (line, other):
        l = l if np.linalg.norm(l[0, :3] - fork) < np.linalg.norm(l[-1, :3] - fork) else l[::-1]
        s = arc(l); d = np.array([np.interp(0.012, s, l[:, k]) for k in range(3)]) - l[0, :3]
        way.append(d / np.linalg.norm(d))
    n = way[0] - way[1]; n /= np.linalg.norm(n)
    b = way[0] + way[1]; b /= np.linalg.norm(b)
    off = np.arange(-0.006, 0.0061, 0.0005)
    o = fork + off[:, None] * n
    hit, ray, _ = mesh.ray.intersects_location(o, np.tile(b, (len(o), 1)), multiple_hits=False)
    deep = np.full(len(o), np.inf); deep[ray] = np.linalg.norm(hit - o[ray], axis=1)
    k = int(deep.argmin())
    top = max(0.0, (ring_at - o[k]) @ ring_n / (b @ ring_n))                     # from the ring down to the web
    q = o[k] + (top + deep[k]) / 2 * b
    sec = mesh.section(plane_origin=q, plane_normal=n).vertices
    sec = sec[((sec - ring_at) @ ring_n > 0) & ((sec - o[k]) @ b < deep[k] + 0.004) & (np.linalg.norm(sec - q, axis=1) < 0.016)]
    reach = float(np.linalg.norm(sec - q, axis=1).max())
    return q, n, reach, {'web_mm_from_the_fork': round(float(deep[k]) * 1000, 1), 'plane_mm_from_the_fork': round(float(off[k]) * 1000, 1),
                         'at': q.round(6).tolist(), 'away_from_the_fork': n.round(6).tolist()}


def split_along(V, F, which, q, n):
    """the faces `which` cut in two where the plane (q, n) crosses them, so that a border along the plane is straight
    -> (the points, the faces, the face each one was)"""
    s = (V - q) @ n
    s = np.where(np.abs(s) < 1e-8, 1e-8, s)                                      # (no point exactly on the plane)
    up = s[F[which]] > 0
    cross = which[(up.sum(1) == 1) | (up.sum(1) == 2)]
    up = s[F[cross]] > 0
    alone = np.where(up.sum(1) == 1, up.argmax(1), (~up).argmax(1))              # the corner by itself on its side
    a, b, c = (F[cross, (alone + k) % 3] for k in range(3))
    ends = np.sort(np.concatenate([np.stack([a, b], 1), np.stack([a, c], 1)]), 1)
    edge, at = np.unique(ends, axis=0, return_inverse=True)
    t = s[edge[:, 0]] / (s[edge[:, 0]] - s[edge[:, 1]])
    new = V[edge[:, 0]] + t[:, None] * (V[edge[:, 1]] - V[edge[:, 0]])
    at = at.reshape(-1) + len(V)
    ab, ac = at[:len(cross)], at[len(cross):]
    rest = np.setdiff1d(np.arange(len(F)), cross)
    return (np.concatenate([V, new]), np.concatenate([F[rest], np.stack([a, ab, ac], 1), np.stack([ab, b, c], 1), np.stack([ab, c, ac], 1)]),
            np.concatenate([rest, cross, cross, cross]))


def cut_apart(V, F, body, curves, trachea_line):
    """the pieces: beyond each cut of CUTS the branch, before it the piece it grows from; the surface's faces are split
    along the cuts -> (points, faces, the piece of every face, the face of the uncut surface each one was, the cuts)"""
    was = np.arange(len(F))
    fork = {'trachea': np.array(trachea_line[-1][:3])}
    label = np.zeros(len(F), dtype=np.int64)                                     # (all trachea first)
    rows = {}
    for piece, curve, parent in CUTS:
        line = np.array(curves[curve]['lines'][0], dtype=float)
        tree = 1 if piece.startswith('right') else 2
        mine = np.flatnonzero((body == tree) & (label == PARTS.index(parent)))
        mesh = trimesh.Trimesh(V, F[mine], process=False)
        if parent == 'trachea':
            start = fork['trachea']
        elif piece in WEB:
            start = fork[parent]
        else:                                                                    # the end of the branch's line on the parent's
            pl = np.concatenate([np.array(l)[:, :3] for c, p, _ in BRONCHI if p == parent for l in curves[c]['lines']])
            start = min((line[0, :3], line[-1, :3]), key=lambda e: np.linalg.norm(pl - e, axis=1).min())
        own = []                                                                 # its side branches, where they have left its own tube
        for c, p, number in BRONCHI:
            if p == piece and number:
                for l in curves[c]['lines']:
                    l = np.array(l, dtype=float)
                    s = arc(l); l = np.stack([np.interp(np.arange(0, s[-1], 0.0005), s, l[:, k]) for k in range(4)], 1)
                    away = np.linalg.norm(l[:, None, :3] - line[None, :, :3], axis=2).min(1)
                    l = l[(away > np.median(line[:, 3]) / 2) & (np.linalg.norm(l[:, :3] - start, axis=1) < 0.030)]
                    if len(l):
                        own.append(l)
        fork[piece] = start
        if piece in WEB:
            other = next(np.array(curves[c]['lines'][0], dtype=float) for p, c, _ in CUTS if p == parent)
            q, n, reach, rows[piece] = web_plane(mesh, line, other, start, *(np.array(rows[parent][x]) for x in ('at', 'away_from_the_fork')))
        else:
            q, n, reach, rows[piece] = cut_plane(mesh, line, start, own)
        far = V[F[mine]] - q; far = np.linalg.norm(far - (far @ n)[:, :, None] * n, axis=2).min(1)
        V, F, old = split_along(V, F, mine[far < reach + 0.004], q, n)
        body, label, was = body[old], label[old], was[old]
        mine = np.flatnonzero((body == tree) & (label == PARTS.index(parent)))
        mesh = trimesh.Trimesh(V, F[mine], process=False)
        C = V[F[mine]].mean(1)
        side = (C - q) @ n >= 0
        adj = mesh.face_adjacency; ends = V[mesh.face_adjacency_edges].mean(1) - q
        across = np.linalg.norm(ends - (ends @ n)[:, None] * n, axis=1) < reach + 0.002
        keep = ~((side[adj[:, 0]] != side[adj[:, 1]]) & across)
        lab = csgraph.connected_components(sparse.coo_matrix((np.ones(int(keep.sum())), (adj[keep, 0], adj[keep, 1])), shape=(len(mine),) * 2), directed=False)[1]
        near = side & (np.linalg.norm(C - (q + 0.002 * n), axis=1) < reach + 0.002)
        branch = lab == np.bincount(lab[near]).argmax()
        label[mine[branch]] = PARTS.index(piece)
        rows[piece].update(reach=round(float(reach), 6), faces=int(branch.sum()))
        log('cut', piece, rows[piece])
    return V, F, label, was, rows


def ends(V, F, label):
    """the twigs' ends (--ends). Along the surface from where the lobar bronchus begins: a twig that has been deeper than
    DEEP under its lobe's surface and comes nearer to it than NEAREST later on is cut straight across where it leaves the
    depth DEEP -> (points, faces, the piece of every face, ENDED beyond an end; the planes of the ends: point, direction, reach)"""
    planes = []
    for piece in LOBES:
        k = PARTS.index(piece)
        used, g = np.unique(F[label == k], return_inverse=True); g = g.reshape(-1, 3); P = V[used]
        e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]])
        G = sparse.coo_matrix((np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), shape=(len(P),) * 2).tocsr(); G = G.maximum(G.T)
        root = np.flatnonzero(np.isin(used, F[(label != k) & (label != ENDED)]))
        way, before, _ = csgraph.dijkstra(G, directed=False, indices=root, min_only=True, return_predecessors=True)
        deep = depth(piece, P); been = np.zeros(len(P), bool); out = np.zeros(len(P), bool)
        for i in np.argsort(way):
            if before[i] >= 0:
                been[i], out[i] = been[before[i]], out[before[i]]
            been[i] |= deep[i] > DEEP + 0.001
            out[i] |= been[i] and deep[i] < DEEP
        lab = csgraph.connected_components(G[out][:, out], directed=False)[1]; at = np.flatnonzero(out)
        tips = [at[lab == c] for c in np.unique(lab)]
        tips = sorted((t for t in tips if deep[t].min() < NEAREST), key=lambda t: way[t].min())
        share, done = int((label == k).sum()), 0
        for tip in tips:
            left = np.isin(used[tip], F[label == k])
            if not left.any():                                                   # (beyond an end already made)
                continue
            o = tip[left][way[tip[left]].argmin()]                               # the first point that comes too near
            mine = np.flatnonzero(label == k)
            for limit in (0.006, 0.009, 0.014):                                  # the twig's direction there, from the way to it
                ball = np.flatnonzero(csgraph.dijkstra(G, directed=False, indices=o, limit=limit) < limit)
                ball = ball[way[ball] < way[o] + 0.002]
                if len(ball) > 9:
                    break
            n = np.linalg.lstsq(P[ball] - P[ball].mean(0), way[ball] - way[ball].mean(), rcond=None)[0]; n /= np.linalg.norm(n)
            q = P[o] - 0.0004 * n                                                # its cross-section just before that point
            seg = trimesh.intersections.mesh_plane(trimesh.Trimesh(V, F[mine[np.linalg.norm(V[F[mine]] - q, axis=2).min(1) < 0.012]], process=False), n, q)
            _, end = np.unique((seg.reshape(-1, 3) * 1e7).round(), axis=0, return_inverse=True); end = end.reshape(-1, 2)
            part = csgraph.connected_components(sparse.coo_matrix((np.ones(len(end)), (end[:, 0], end[:, 1])), shape=(end.max() + 1,) * 2), directed=False)[1][end[:, 0]]
            gap = np.linalg.norm(seg - P[o], axis=2).min(1)
            for wide in (0, 0, 0.003, 0.005):                                    # (then all that is cut there: a twig whose wall is folded)
                ring_at = seg[(part == part[gap.argmin()]) | (gap < wide)].reshape(-1, 3)
                c = (ring_at.min(0) + ring_at.max(0)) / 2; c = c - ((c - q) @ n) * n
                r = np.linalg.norm(ring_at - c, axis=1).max(); reach = r + (0.0006 if wide == 0 else 0.0015)
                mine = np.flatnonzero(label == k)
                far = V[F[mine]] - c; far = np.linalg.norm(far - (far @ n)[:, :, None] * n, axis=2).min(1)
                V2, F2, was = split_along(V, F, mine[far < reach + 0.006], c, n)
                lab2 = label[was]
                mine = np.flatnonzero(lab2 == k)
                mesh = trimesh.Trimesh(V2, F2[mine], process=False)
                adj = mesh.face_adjacency; mid = V2[mesh.face_adjacency_edges].mean(1) - c
                side = (V2[F2[mine]].mean(1) - c) @ n >= 0
                across = np.linalg.norm(mid - (mid @ n)[:, None] * n, axis=1) < reach
                keep = ~((side[adj[:, 0]] != side[adj[:, 1]]) & across)
                comp = csgraph.connected_components(sparse.coo_matrix((np.ones(int(keep.sum())), (adj[keep, 0], adj[keep, 1])), shape=(len(mine),) * 2), directed=False)[1]
                gone = ~np.isin(comp, comp[np.isin(F2[mine], used[root]).any(1)])            # (all that no longer hangs on the tree)
                if gone[np.isin(F2[mine], used[o]).any(1)].all():
                    V, F, label = V2, F2, lab2
                    label[mine[gone]] = ENDED; done += 1; planes.append([*c, *n, reach])
                    break
            else:
                log('NO END FOUND', piece, 'at', (c * 1000).round(1).tolist(), 'radius mm', round(r * 1000, 1))
        pts = V[np.unique(F[label == k])]; pd = depth(piece, pts); far = np.linalg.norm(pts - P[root].mean(0), axis=1) > 0.04
        log('ends', piece, done, 'of', len(tips), 'faces', share, '->', int((label == k).sum()), '| 4 cm and more from its beginning: the shallowest point',
            round(float(pd[far].min()) * 1000, 1), 'mm deep, at', (pts[far][pd[far].argmin()] * 1000).round(1).tolist())
    return V, F, label, planes


def side_by_side(grid, V, F, fpart, lab, where, planes):
    """the labels beside the straight cuts: a grid point next to one takes the piece of the nearest face on its own side of the
    plane (next to two cuts: on its own side of both), so that the cut goes straight through the whole wall; the nearest face
    of all may lie across a corner"""
    C = V[F].mean(1)
    at, cut, side = [], [], []
    for j, (x, y, z, a, b, c, reach) in enumerate(planes):
        q, n = np.array([x, y, z]), np.array([a, b, c])
        lo, hi = grid.index_of(np.stack([q - reach - 0.005, q + reach + 0.005]))
        if np.any(lo >= hi):
            continue
        I = np.indices(hi - lo + 1).reshape(3, -1).T + lo
        I = I[where[I[:, 0], I[:, 1], I[:, 2]]]
        P = grid.lo + I * grid.h - q; s = P @ n
        m = (np.abs(s) < 0.004) & (np.linalg.norm(P - s[:, None] * n, axis=1) < reach + 0.0015)
        at.append(np.ravel_multi_index(I[m].T, grid.n)); cut.append(np.full(int(m.sum()), j)); side.append(np.where(s[m] > 0, 1, -1))
    if not at:
        return
    at, row = np.unique(np.concatenate(at), return_inverse=True)
    M = np.zeros((len(at), len(planes)), np.int8); M[row, np.concatenate(cut)] = np.concatenate(side)
    kinds, row = np.unique(M, axis=0, return_inverse=True)
    for i, kind in enumerate(kinds):
        ok = np.ones(len(F), bool)
        for j in np.flatnonzero(kind):
            q, n, reach = planes[j][:3], planes[j][3:6], planes[j][6]
            ok &= (np.linalg.norm(C - q, axis=1) < reach + 0.012) & ((C - q) @ n * kind[j] > 0)
        here, faces = at[row.reshape(-1) == i], np.flatnonzero(ok)
        if len(faces):
            lab.reshape(-1)[here] = fpart[faces[sdf.nearest_face(V, F[faces])(grid.points(here))]]


def build(key):
    """one piece as a closed solid with its wall (PIECES/<key>.npz)"""
    d = np.load(os.path.join(PIECES, '_surface.npz'))
    V, F, fpart = d['V'], d['F'], d['part']
    solids = [(d[f'v{i}'], d[f'f{i}']) for i in range(3)]
    k = PARTS.index(key)
    a0, n0, _ = borders.inlet_plane()
    R = int(np.ceil(WALL / H)) + 3
    pv = V[np.unique(F[fpart == k])]
    grid = sdf.Grid(pv.min(0), pv.max(0), H, pad=0.004)
    box = np.all((V > grid.lo - 0.002) & (V < grid.lo + grid.n * H + 0.002), 1)
    inside = sdf.inside_of(grid, solids, V[box], 2 * WALL + 6 * H)
    bnd = sdf.band(inside, R)
    dd = grid.eval(sdf.distance(V, F), where=bnd, fill=(R + 1) * H)
    phi = np.where(inside, -dd, dd).astype(np.float32)
    if key == 'left_inferior':                                              # the branch built here, blended into its stem
        lines = left_b7(); q = np.concatenate(lines)[:, :3]
        a, b = grid.index_of(np.stack([q.min(0) - 0.008, q.max(0) + 0.008])); box = tuple(slice(max(i, 0), j + 1) for i, j in zip(a, b))
        P = np.stack(np.meshgrid(*[grid.lo[c] + np.arange(grid.n[c])[box[c]] * H for c in range(3)], indexing='ij'), -1)
        t = tube_field(lines, P.reshape(-1, 3)).reshape(P.shape[:3]).astype(np.float32)
        near = np.clip(BLEND - np.abs(phi[box] - t), 0, None) / BLEND
        phi[box] = np.minimum(phi[box], t) - near ** 2 * np.float32(BLEND / 4)
        inside |= phi < 0; bnd |= np.abs(phi) <= R * H
    seam = d['seam'][np.all((d['seam'] > grid.lo - SEAM) & (d['seam'] < grid.lo + grid.n * H + SEAM), 1)]
    if len(seam):
        lo, hi = grid.index_of(np.stack([seam.min(0) - SEAM, seam.max(0) + SEAM])); box = tuple(slice(i, j + 1) for i, j in zip(lo, hi))
        P = np.stack(np.meshgrid(*[grid.lo[c] + np.arange(grid.n[c])[box[c]] * H for c in range(3)], indexing='ij'), -1)
        near = ease(-cKDTree(seam).query(P.reshape(-1, 3), distance_upper_bound=SEAM)[0].reshape(P.shape[:3]).clip(max=SEAM), -SEAM, -SEAM / 3).astype(np.float32)
        phi[box] += near * (ndimage.gaussian_filter(phi[box], SEAM_SOFT / H) - phi[box])
        inside = np.where(bnd, phi < 0, inside)
    outer = phi
    if key in RINGED:
        outer = phi - grid.eval(lambda P: ring_relief(key, P, pv, d['cut_' + key]), where=bnd & (np.abs(phi) < 0.0015), fill=0)
    lumen = -(phi + np.float32(WALL))                                       # the wall: hollow where a lumen fits
    for x in d['ends']:                                                     # (a twig's end is closed by a wall as thick)
        q, n, reach = x[:3], x[3:6], x[6] + 0.002
        a, b = np.maximum(grid.index_of(np.stack([q - reach - WALL, q + reach + WALL])), 0)
        if np.any(a >= b):
            continue
        box = tuple(slice(i, j + 1) for i, j in zip(a, b))
        P = np.stack(np.meshgrid(*[grid.lo[c] + np.arange(grid.n[c])[box[c]] * H for c in range(3)], indexing='ij'), -1) - q; s = P @ n
        shut = np.where(np.linalg.norm(P - s[..., None] * n, axis=-1) < reach, s + WALL, -1.0).astype(np.float32)
        lumen[box] = np.maximum(lumen[box], shut)
    psi = np.maximum(outer, lumen)
    nearest = sdf.nearest_face(V, F)
    lab = grid.eval(lambda P: fpart[nearest(P)], where=bnd, fill=255, dtype=np.uint8)
    side_by_side(grid, V, F, fpart, lab, bnd, d['planes'])
    wall = bnd & inside
    share = sdf.spread_shares(lab, wall, [c for c in np.unique(lab[wall])], H, SMOOTH)
    if k not in share:
        raise SystemExit(f'{key}: no wall found')
    others = np.maximum.reduce([share[c] for c in share if c != k]) if len(share) > 1 else np.zeros(grid.n, np.float32)
    g = np.where(bnd, (others - share[k]) * np.float32(1.25 * SMOOTH), np.float32(4 * H)).astype(np.float32)
    field = np.maximum(psi, g)
    del share, others, g, lab, dd, phi, outer, lumen, psi
    cuts = {key: field}
    if key == 'trachea':
        ii = np.indices(grid.n, sparse=True)
        y = (grid.lo[1] + ii[1] * H).astype(np.float32)
        s = sum(((grid.lo[a] + ii[a] * H) - a0[a]) * n0[a] for a in range(3)).astype(np.float32)      # + = toward the head
        end = borders.trachea_end()(grid.lo[0] + np.arange(grid.n[0])[:, None] * H, grid.lo[2] + np.arange(grid.n[2])[None] * H).astype(np.float32)
        top = np.maximum(field, y - end[:, None, :])
        cuts = {'trachea_cervical': np.maximum(top, -s), 'trachea_thoracic': np.maximum(field, s)}
    out, rep = {}, {}
    for name, fld in cuts.items():
        v, f = sdf.mesh(fld, grid)
        v, f, vols = sdf.keep_big(v, f, min_share=0.01)
        m = trimesh.Trimesh(v, f, process=False)
        out[name + '__v'] = v; out[name + '__f'] = f.astype(np.int32)
        rep[name] = {'triangles': int(len(f)), 'volume_cm3': round(abs(sdf.signed_volume(v, f)) * 1e6, 2), 'watertight': bool(m.is_watertight),
                     'pieces_dropped': int((vols < 0.01 * vols.max()).sum()), 'grid': grid.n.tolist()}
    np.savez(os.path.join(PIECES, key + '.npz'), report=json.dumps(rep), **out)


def in_its_own_process(key):
    r = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), WORK, '--piece', key] + ['--ends'] * ENDS, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{key}: {r.stderr[-2000:]}')
    d = np.load(os.path.join(PIECES, key + '.npz'))
    rep = json.loads(str(d['report']))
    for name in rep:
        log(name, rep[name])
    return {k: d[k] for k in d.files if k != 'report'}, rep


if __name__ == '__main__':
    os.makedirs(PIECES, exist_ok=True)
    if ONE:
        build(ONE)
        sys.exit(0)
    solids, V, F, body = surface()
    curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    trachea_line = main_line(curves, solids)
    objects = [('Trachea', 'trachea', None)] + list(BRONCHI)
    fobj = names(V, F, curves, trachea_line, objects)
    V, F, fpart, was, cuts = cut_apart(V, F, body, curves, trachea_line)
    fobj = fobj[was]
    objects.append(('Medial basal segmental bronchus of left lung, built here', 'left_inferior', 'B7'))
    nv, nf, no, np_ = [V], [F], [fobj], [fpart]
    for line in left_b7():
        v, f = tube_mesh(line)
        f = f[sdf.winding(*solids[2])(v[f].mean(1)) < 0.5]                       # (where it has left its stem)
        nf.append(f + sum(len(x) for x in nv)); nv.append(v)
        no.append(np.full(len(f), len(objects) - 1)); np_.append(np.full(len(f), PARTS.index('left_inferior')))
    np.savez_compressed(os.path.join(WORK, 'airway_names.npz'), v=np.concatenate(nv), f=np.concatenate(nf), face_object=np.concatenate(no).astype(np.int16),
                        face_part=np.concatenate(np_).astype(np.int16), parts=np.array(PARTS),
                        objects=np.array([o[0] for o in objects]), numbers=np.array([o[2] or '' for o in objects]))
    planes = [[*c['at'], *c['away_from_the_fork'], c['reach']] for c in cuts.values()]
    C, tree = V[F].mean(1), body[was] > 0
    seam = C[tree][cKDTree(C[~tree]).query(C[tree], distance_upper_bound=0.0006)[0] < 0.0006]
    log('where the trees begin on the trachea:', len(seam), 'faces, round', (seam.mean(0) * 1000).round(1).tolist())
    more = []
    if ENDS:
        V, F, fpart, more = ends(V, F, fpart)
        planes += more
        ONLY = ONLY or ','.join(LOBES)
    log('faces per piece', {PARTS[k]: int((fpart == k).sum()) for k in range(len(PARTS))})
    np.savez(os.path.join(PIECES, '_surface.npz'), V=V, F=F, part=fpart, **{f'v{i}': v for i, (v, _) in enumerate(solids)}, **{f'f{i}': f for i, (_, f) in enumerate(solids)},
             planes=np.array(planes), ends=np.array(more).reshape(-1, 7), seam=seam, **{'cut_' + p: np.array([cuts[p]['at'], cuts[p]['away_from_the_fork']]) for p in RINGED})
    a0, n0, _ = borders.inlet_plane()
    out = {}
    if ONLY:
        d = np.load(os.path.join(WORK, 'airway.npz')); out = {k: d[k] for k in d.files}
    report = {'step_mm': H * 1000, 'wall_mm': WALL * 1000, 'trachea_top_y': borders.trachea_top(), 'inlet_plane': {'point': a0.tolist(), 'normal': n0.tolist()}, 'cuts': cuts, 'pieces': {}}
    if '--cuts-only' not in ARGS:
        with ThreadPoolExecutor(AT_ONCE) as pool:
            if ONLY:
                report['pieces'] = json.load(open(os.path.join(WORK, 'airway_report.json')))['pieces']
            for o, rep in pool.map(in_its_own_process, ONLY.split(',') if ONLY else PARTS):
                out.update(o); report['pieces'].update(rep)
        np.savez_compressed(os.path.join(WORK, 'airway.npz'), **out)
        json.dump(report, open(os.path.join(WORK, 'airway_report.json'), 'w'), indent=1)
        log('saved')
