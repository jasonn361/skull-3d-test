"""Room for what passes behind the diaphragm's crura and through its openings (called by lumbar_part.py).

In the Z-Anatomy model the crura above the first lumbar vertebra are one thick body that lies 2 to 4 mm in front of the spine, right
where the aorta runs. In life the aorta comes down between the spine and the crura, with the azygos vein and the thoracic duct on its
right and the hemiazygos vein on its left, and leaves the chest below the median arcuate ligament at T12 (VTT p. 167; Gray).

behind    The room is worked out level by level: a string pulled taut round the front of the spine and the vessels. Seen from a line
          behind the aorta, every height and angle then has a place where the room ends, one where the back of the muscle lies and
          one where its front lies. The back goes to the end of the room; the front stays, unless less than LEAST mm would be left of the
          muscle between them. How far each goes is worked out on that grid of heights and angles, smoothed over, and read off for each
          point, so the shape stays as smooth as it was. In front of the crus the oesophagus sets the limit.
opened    The opening for the vena cava becomes as wide as the vein's outer wall (its rim grows to the wall). The opening for the
          oesophagus lost 2 mm from front to back by the step above: its front rim, the hind border of the central tendon, gives way
          as much. Both rims, eight or nine straight pieces in the atlas, become round.

What passes is in passages.json (from the threads that build the vessels and the organs of the chest) until it is in the app.
"""
import json, os
import numpy as np
import trimesh
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
from trimesh.ray.ray_pyembree import RayMeshIntersector

from even_sheet import by_area, turned
from mesh_cuts import finer

HERE = os.path.dirname(os.path.abspath(__file__))
WHAT = json.load(open(os.path.join(HERE, 'passages.json')))
VESSELS = {'aorta': 0.8, 'azygos_vein': 2.0, 'hemiazygos_vein': 2.0}   # mm left free round each (both veins may still become wider)
TAILS = {'azygos_vein': (0, 14), 'hemiazygos_vein': (14, 12)}          # mm: beyond its two ends (upper, lower) a vein's room runs out over this length
YS = np.arange(1130., 1252., 1.)                             # mm: the heights
AN = np.arange(-100., 151., 2.)                              # degrees: the angles, from the front towards the body's left
BACK = 22.                                                   # mm: the line they are measured from lies so far behind the middle of the aorta
SIDE = 4.                                                    # mm: and so far to the left of the midline
FADE = (1132., 1137.)                                        # mm: below the median arcuate ligament the crura flank the aorta: the step begins between these heights
LEAST = (4., 5.)                                             # mm of muscle at least: in front of the aorta, and on the right, where the crus is stronger
BEFORE = 0.6                                                 # mm between the crus and the oesophagus in front of it
EDGE = {'full': 6.5, 'medium': 11., 'low': 18.}              # mm: the longest edge where the shape changes
FLAT = {'full': 0., 'medium': 0.3, 'low': 1.}               # mm: by so much the long triangles of the light models cut into the room
HIATUS = {'at': (5.3, 1235.9, 2.9), 'y': 1235., 'wide': 18.8, 'deep': 11.2, 'turn': 9.}      # mm: the opening for the oesophagus, an oval seen along the oesophagus (turn: degrees, its left end towards the front)
RIM = 3.5                                                    # mm: the longest edge at the rim of an opening
LIP = 6.                                                     # mm: so far from the opening its lip is evened
EDGED = -0.15                                                # the mark of the points on the border of the tendon (lumbar_part.RIM)
INSET = 0.25                                                 # mm: the rim of the opening for the vena cava stands so far in the vein's wall


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def among(x, F):
    """for each point where the middle of its neighbours lies"""
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); e = np.concatenate([e, e[:, ::-1]])
    return np.stack([np.bincount(e[:, 0], x[e[:, 1], a], len(x)) for a in range(3)], 1) / np.maximum(np.bincount(e[:, 0], minlength=len(x)), 1)[:, None]


def rounder(d, free, rounds=4):
    """the part with rounder triangles among the points `free`: each slides along the surface towards the middle of its neighbours, and
    edges turn. The border of the tendon keeps its place"""
    x, F = d['POSITION'].copy(), d['indices']; free = free & (d['MARK'][:, 0] != EDGED)
    for _ in range(rounds):
        F = turned(x, F, free); go = among(x, F) - x; n = by_area(x, F); go -= n * (go * n).sum(1)[:, None]; x[free] += 0.5 * go[free]
    return {**d, 'POSITION': x, 'indices': turned(x, F, free)}


# ---------------------------------------------------------------- what passes
def tube(name):
    """a vessel as rows x, y, z, radius (mm)"""
    return np.array(WHAT[name]['points'], float)


def depth(p, T):
    """how deep the points p lie in a tube given as rows x, y, z, radius (mm; below 0: outside)"""
    best = np.full(len(p), -np.inf)
    for a, b in zip(T[:-1], T[1:]):
        d = b[:3] - a[:3]; t = np.clip((p - a[:3]) @ d / (d @ d), 0, 1); best = np.maximum(best, a[3] + t * (b[3] - a[3]) - np.linalg.norm(p - a[:3] - t[:, None] * d, axis=1))
    return best


def skin(name):
    """points on the outside of the room a vessel needs"""
    T = tube(name); T[:, 3] += VESSELS[name]; up, down = TAILS.get(name, (0, 0)); T = T[np.argsort(-T[:, 1])]
    ends = [[np.r_[p[:3] + unit(p[:3] - q[:3]) * long, 0.2]] if long else [] for p, q, long in ((T[0], T[5], up), (T[-1], T[-6], down))]
    T = np.concatenate([np.reshape(ends[0], (-1, 4)), T, np.reshape(ends[1], (-1, 4))]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T[:, :3], axis=0), axis=1))]; t = np.arange(0, s[-1], 0.5)
    c = ndi.gaussian_filter1d(np.stack([np.interp(t, s, T[:, k]) for k in range(4)], 1), 4, axis=0, mode='nearest'); d = unit(np.gradient(c[:, :3], axis=0)); u = unit(np.cross(d, [1., 0, 0])); v = np.cross(d, u); a = np.radians(np.arange(0, 360, 5))[:, None]
    return (c[:, None, :3] + c[:, None, 3:] * (np.cos(a) * u[:, None] + np.sin(a) * v[:, None])).reshape(-1, 3)


def middles(y):
    """x, z of the line behind the aorta at the heights y"""
    T = tube('aorta')[::-1]; return np.stack([np.full(np.shape(y), SIDE), np.interp(y, T[:, 1], ndi.gaussian_filter1d(T[:, 2], 3, mode='nearest')) - BACK], -1)


def polar(p):
    """the angle and the distance of points from that line"""
    q = p[:, [0, 2]] - middles(p[:, 1]); return np.degrees(np.arctan2(q[:, 0], q[:, 1])), np.hypot(*q.T)


def ways(a):
    return np.stack([np.sin(np.radians(a)), np.zeros(np.shape(a)), np.cos(np.radians(a))], -1)


def read(M, a, y):
    """a map of heights and angles read at the angles a and heights y"""
    return ndi.map_coordinates(M, [np.asarray(y) - YS[0], (np.asarray(a) - AN[0]) / (AN[1] - AN[0])], order=1, mode='nearest')


def meets(w, a, b):
    """how far along each way w (from 0, 0) the sides a..b of an outline lie (inf: it does not meet that side)"""
    d = b - a; den = w[:, :1] * d[None, :, 1] - w[:, 1:] * d[None, :, 0]; r = (a[None, :, 0] * d[None, :, 1] - a[None, :, 1] * d[None, :, 0]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
    return np.where(den > 1e-9, r, np.inf)


def room(spine):
    """for each height and angle how far from the line the room behind the crura reaches. spine: points on the front of the spine (mm)"""
    P = np.concatenate([skin(n) for n in VESSELS] + [spine]); w = ways(AN)[:, [0, 2]]; out = np.zeros((len(YS), len(AN)))
    for n, y in enumerate(YS):
        q = P[np.abs(P[:, 1] - y) < 0.7][:, [0, 2]] - middles(y); q = q[(np.hypot(*q.T) < 45) & (np.abs(q[:, 0]) < 30)]; h = q[ConvexHull(q).vertices]; out[n] = meets(w, h, np.roll(h, -1, 0)).min(1)
    return ndi.gaussian_filter(out, (4, 0.8), mode='nearest')


def gullet(w, y):
    """how far along each way w from the line the hind wall of the oesophagus lies at the height y"""
    T = np.array(WHAT['oesophagus']['points'], float); m = middles(y); x, z, a, b, turn = [np.interp(y, T[:, 1], T[:, k]) for k in (0, 2, 3, 4, 5)]; t = np.radians(turn); u, v = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)])
    if not T[0, 1] <= y <= T[-1, 1]:
        return np.full(len(w), np.inf)
    o = m - [x, z]; A, B = w @ u / a, w @ v / b; C, D = o @ u / a, o @ v / b; p, q, r = A * A + B * B, A * C + B * D, C * C + D * D - 1; disc = q * q - p * r; return np.where(disc > 0, (-q - np.sqrt(np.maximum(disc, 0))) / p, np.inf)


# ---------------------------------------------------------------- behind the crura
def faces(m, R):
    """where the back and the front of the muscle lie, by height and angle (nan: it has an opening there)"""
    A, Y = np.meshgrid(AN, YS); w = ways(A.ravel()); c = middles(Y.ravel()); o = np.stack([c[:, 0], Y.ravel(), c[:, 1]], 1); loc, i, f = RayMeshIntersector(m, scale_to_box=False).intersects_location(o, w, multiple_hits=True)
    t = ((loc - o[i]) * w[i]).sum(1); into = (m.face_normals[f] * w[i]).sum(1) < 0; back, front = np.full(len(o), np.nan), np.full(len(o), np.nan)
    for k in np.argsort(-t):
        if into[k] and t[k] < R.ravel()[i[k]] + 9:
            back[i[k]] = t[k]
    for k in np.argsort(-t):
        if not into[k] and 0 < t[k] - back[i[k]] < 20:
            front[i[k]] = t[k]
    back[np.isnan(front)] = np.nan; return back.reshape(A.shape), front.reshape(A.shape)


def carried(M):
    """a map with its openings filled from what lies round them, evened a little"""
    out, ok, k = M.copy(), np.isfinite(M), 1.
    while np.isnan(out).any() and k < 60:
        w, v = [ndi.gaussian_filter(q, (3 * k, 2.5 * k)) for q in (ok.astype(float), np.where(ok, M, 0))]; f = np.isnan(out) & (w > 0.02); out[f] = v[f] / w[f]; k *= 1.6
    return ndi.gaussian_filter(np.nan_to_num(out), (1.5, 1.2), mode='nearest')


def over(v, soft):
    """max(0, v) without a corner: the larger soft (mm), the rounder"""
    return soft * np.logaddexp(0, np.nan_to_num(v, nan=-1e3) / soft) + 0 * v


def behind(d, R, level, soft=0.8):
    """the part d (points in mm) with the room R behind its crura free"""
    R = R + FLAT[level]; y0, y1 = YS[0], YS[-1]

    def zone(p):
        a, r = polar(p); return (p[:, 1] > y0) & (p[:, 1] < y1) & (a > AN[0]) & (a < AN[-1]) & (r < read(R, a, p[:, 1]) + 9) & (np.abs(p[:, 0]) < 40)

    def maps(d):
        back, front = faces(trimesh.Trimesh(d['POSITION'], d['indices'], process=False), R); far = np.stack([gullet(ways(AN)[:, [0, 2]], y) for y in YS]) - BEFORE
        least = LEAST[0] + (LEAST[1] - LEAST[0]) * np.clip((-AN - 10) / 20, 0, 1)[None] * np.clip((1215 - YS) / 15, 0, 1)[:, None]; least = np.minimum(np.fmin(least, front - back), np.maximum(far - R, 1.2))
        fade = np.clip((YS - FADE[0]) / (FADE[1] - FADE[0]), 0, 1)[:, None] * np.clip((AN[-1] - AN) / 15, 0, 1)[None] * np.clip((AN - AN[0]) / 15, 0, 1)[None]
        return [carried(q) * f for q, f in ((over(R - back, soft), fade), (over(R + least - front, soft), fade), (back, 1), (front, 1))]
    go = maps(d); d = finer(d, lambda p: zone(p) & (read(np.maximum(go[0], go[1]), polar(p)[0], p[:, 1]) > 0.7), EDGE[level], longest=True); d = rounder(d, zone(d['POSITION']) & (read(np.maximum(go[0], go[1]), polar(d['POSITION'])[0], d['POSITION'][:, 1]) > 0.5)); x = d['POSITION']
    nb, nf, back, front = maps({**d, 'POSITION': x}); a, r = polar(x); y = x[:, 1]; B, G = read(back, a, y), read(front, a, y); t = np.clip((r - B) / np.maximum(G - B, 1), 0, 1)
    n = read(nb, a, y); far = (1 - t) * n + t * read(nf, a, y) - (r - B) * np.clip(1 - 3 * t, 0, 1) * np.clip(n / soft - 1, 0, 1)       # (where the back goes to the end of the room it leaves its own small dents behind)
    return {**d, 'POSITION': x + ways(a) * (far * np.exp(-(np.maximum(r - G, 0) / 5) ** 2) * zone(x))[:, None]}


# ---------------------------------------------------------------- the openings
def hole(m, c, axis, half=26., step=0.25, reach=14.):
    """the free way through the part along the axis at the place c: its area, its middle, the way across (two directions), and for each direction (10 degrees, from
    v towards u) how far from c its rim is"""
    axis = unit(np.asarray(axis, float)); v = unit(np.array([0, 0, 1.]) - axis * axis[2]); u = np.cross(v, axis); u = u * np.sign(u[0]); g = np.arange(-half, half + step / 2, step); a, b = [q.ravel() for q in np.meshgrid(g, g, indexing='ij')]
    o = np.asarray(c, float) + a[:, None] * u + b[:, None] * v - reach * axis; loc, i, _ = RayMeshIntersector(m, scale_to_box=False).intersects_location(o, np.tile(axis, (len(o), 1)), multiple_hits=True); hit = np.zeros(len(o), bool); hit[i[((loc - o[i]) * axis).sum(1) < 2 * reach]] = True
    lab, _ = ndi.label(~hit.reshape(len(g), -1)); free = (lab == lab[len(g) // 2, len(g) // 2]).ravel(); s, t = a[free], b[free]; w = np.radians(np.arange(0, 360, 10.)); r = np.arange(0, half, step / 2); F = free.reshape(len(g), -1).astype(float)
    line = ndi.map_coordinates(F, [(np.sin(w)[:, None] * r + half) / step, (np.cos(w)[:, None] * r + half) / step], order=1) < 0.5; rim = r[line.argmax(1)]
    return {'area': free.sum() * step ** 2, 'middle': np.asarray(c) + s.mean() * u + t.mean() * v, 'wide': np.ptp(s) + step, 'deep': np.ptp(t) + step, 'rim': rim, 'u': u, 'v': v, 'axis': axis, 'c': np.asarray(c, float)}


def seen(p, h):
    """the points p seen along the axis of an opening h: direction (degrees), distance from its middle line, and the rim's distance in that direction"""
    q = p - h['c']; s, t = q @ h['u'], q @ h['v']; a = np.degrees(np.arctan2(s, t)) % 360; return a, np.hypot(s, t), np.interp(a, np.arange(0, 361, 10), np.r_[h['rim'], h['rim'][0]])


def slid(x, k, to):
    """the points k go to the places `to` (x, z), along the sheet: its height there is a curved patch laid through the points themselves"""
    p = x[k]; c = p[:, [0, 2]].mean(0); f = lambda q: np.stack([np.ones(len(q)), *q.T, q[:, 0] ** 2, q[:, 0] * q[:, 1], q[:, 1] ** 2], 1); a = f(p[:, [0, 2]] - c); h = np.linalg.lstsq(a, p[:, 1], rcond=None)[0]     # noqa: E731
    x = x.copy(); x[k] = np.stack([to[:, 0], p[:, 1] + (f(to - c) - a) @ h, to[:, 1]], 1); return x


def shaped(d, c, axis, line, long, below=0.):
    """the part with its opening at c (seen along the axis) in the outline `line`: a function of the rim's heights every 10 degrees that gives
    how far from the axis the rim belongs. The sheet round it gives way, less and less over `long` mm; nothing below that height moves"""
    axis = unit(np.asarray(axis, float)); turns = np.arange(0, 361, 10); near = lambda p, h, mm: (h[1] < h[2] + mm) & (np.abs((p - c) @ axis) < 14) & (p[:, 1] > below)      # noqa: E731
    h = hole(trimesh.Trimesh(d['POSITION'], d['indices'], process=False), c, axis); d = finer(d, lambda p: near(p, seen(p, h), 1.5), RIM, longest=True); d = rounder(d, near(d['POSITION'], seen(d['POSITION'], h), 9)); x = d['POSITION']
    for _ in range(3):
        for _ in range(3):                                   # (the lip itself: evened, so that it is round and has no teeth)
            _, r, rim = seen(x, h); x = x + (among(x, d['indices']) - x) * (0.5 * np.clip((LIP - r + rim) / 3, 0, 1) * near(x, seen(x, h), LIP))[:, None]
        h = hole(trimesh.Trimesh(x, d['indices'], process=False), c, axis); a, r, rim = seen(x, h); k = near(x, (a, r, rim), long + 6); a, r, rim, p = a[k], r[k], rim[k], x[k]; by = np.abs((a[:, None] - turns[:-1] + 180) % 360 - 180) < 12
        edge = np.array([np.median(p[i, 1]) if (i := by[:, n] & (r < rim + 2.5)).any() else c[1] for n in range(36)]); more = ndi.gaussian_filter1d(line(ndi.gaussian_filter1d(edge, 1, mode='wrap')) - h['rim'], 0.6, mode='wrap')
        t = np.clip((r - rim - 1) / long, 0, 1); go = np.interp(a, turns, np.r_[more, more[0]]) * (1 - t * t * (3 - 2 * t)); s = np.radians(a); x = slid(x, k, (p + (np.sin(s)[:, None] * h['u'] + np.cos(s)[:, None] * h['v']) * go[:, None])[:, [0, 2]])
    return {**d, 'POSITION': x}


def opened(d):
    """the part d with the opening for the vena cava on the vein's outer wall and the opening for the oesophagus as a clean oval, as large as before"""
    V = WHAT['vena_cava']; rings = np.array(V['rings'], float); wall = lambda y: np.array([np.interp(h, rings[:, 0], rings[:, 1 + n]) for n, h in enumerate(y)]) - INSET       # noqa: E731
    d = shaped(d, np.array(V['at'], float), V['way'], wall, 16.)
    T = np.array(WHAT['oesophagus']['points'], float); n = np.argmin(np.abs(T[:, 1] - HIATUS['y'])); axis = T[n - 3, :3] - T[n + 3, :3]; a, b = HIATUS['wide'] / 2, HIATUS['deep'] / 2; w = np.radians(np.arange(0, 360, 10.) + HIATUS['turn'])
    return shaped(d, np.array(HIATUS['at'], float), axis, lambda y: 1 / np.hypot(np.sin(w) / a, np.cos(w) / b), 14., below=1226.)


def cleared(d, R, level):
    """the part (points in mm) with room for everything that passes behind it (R, see room) and through it"""
    return behind(opened(behind(d, R, level)), R, level, 0.15)      # (rounding the opening for the oesophagus brings its hind rim back by up to 1 mm)
