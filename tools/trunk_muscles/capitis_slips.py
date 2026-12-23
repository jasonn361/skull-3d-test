"""The lower slips of semispinalis capitis: from the transverse processes of T2 to T6 up into its belly.

The atlas draws them as five bent ribbons of some thirty triangles each. They lie in one another, run through the middle of
longissimus and of splenius cervicis, and end in front of the belly, on the transverse processes of C6 to T1. The books: tendons from
the tips of the transverse processes of the upper six or seven thoracic vertebrae and of C7 unite in a broad muscle beneath splenius
and medial to longissimus cervicis and capitis (Gray; VTT p. 70: the second layer of the deep muscles, transverse process to above).
That room is empty in the atlas: 2 to 7 mm between splenius and semispinalis cervicis.

So: one body, five slips that lie side by side in that room and run together into the lower border of the belly.
  WAYS    the middle line of each slip on the right side (mm, x outwards), read once off level cuts of the room; the first point is
          put on the bone (START, the top of the tip of the transverse process)
  laid    the slip moves off the muscles that cover it until it fits beneath them (they never move), its broad side along them, and
          is narrower where they leave less room. It may sink into semispinalis cervicis below it: that is the same part.
  joined  one skin round the five slips and the lower end of the belly, with the grooves between them half filled (K). It lies over the
          belly's own skin at first and sinks below it bit by bit, upwards and towards the slips of the neck (SINK), so that no
          seam shows; inside the belly, END mm from the middle line of the slips, it ends
The left side is the right one mirrored (the muscles that cover them are the same within half a millimetre).

doubled.py calls made() and puts the body in the ribbons' place: run that tool, it says what comes after it.
Needs numpy, scipy, trimesh, embreex, scikit-image, fast_simplification."""
import fast_simplification
import numpy as np
import trimesh
from scipy.interpolate import make_smoothing_spline
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree
from skimage import measure

START = {'t2': (31.0, 1437.0, -51.0), 't3': (30.5, 1412.0, -68.5), 't4': (32.0, 1387.0, -75.5), 't5': (34.0, 1360.5, -83.0), 't6': (33.5, 1334.5, -88.0)}
WAYS = {
    't2': [(30.2, 1441, -49.8), (28.2, 1449, -47.5), (26.4, 1460, -44.6), (24.6, 1472, -41.6), (23.0, 1485, -37.4)],
    't3': [(29.4, 1417, -68.3), (27.4, 1424, -66.2), (26.3, 1436, -61.2), (26.0, 1448, -55.4), (25.0, 1460, -49.4), (23.5, 1472, -45.0), (22.0, 1482, -42.0), (20.9, 1491, -40.6)],
    't4': [(30.4, 1394, -75.4), (28.4, 1402, -74.3), (26.2, 1412, -71.6), (24.5, 1424, -67.9), (23.6, 1436, -63.8), (23.1, 1448, -58.9), (22.4, 1460, -52.6), (21.0, 1472, -48.0),
           (19.8, 1484, -44.6), (18.6, 1497, -43.0)],
    't5': [(32.0, 1367, -81.0), (29.4, 1378, -81.6), (27.0, 1388, -79.8), (24.6, 1400, -77.6), (22.4, 1412, -74.8), (20.9, 1424, -70.6), (20.1, 1436, -66.0), (19.7, 1448, -60.8),
           (19.1, 1460, -54.9), (17.9, 1472, -50.6), (17.3, 1484, -47.0), (16.2, 1496, -45.9), (14.9, 1507, -46.0)],
    't6': [(32.0, 1342, -85.8), (30.6, 1350, -86.6), (28.9, 1358, -87.3), (27.4, 1368, -86.6), (25.6, 1378, -86.0), (23.4, 1388, -83.6), (21.0, 1400, -81.0), (18.8, 1412, -77.4),
           (17.4, 1424, -72.7), (16.6, 1436, -67.6), (16.2, 1448, -62.0), (15.6, 1460, -56.6), (14.6, 1472, -52.4), (14.2, 1484, -49.2), (13.2, 1496, -47.9), (11.6, 1508, -48.4),
           (10.8, 1515, -49.2)]}
EVEN = 60.0                                     # how stiff the middle lines are
ALONG = 0, 6, 20, 45                            # mm from the bone: half the breadth and half the thickness wanted there
BROAD, THICK = (1.8, 1.4, 2.0, 2.9), (0.9, 0.85, 1.1, 1.5)
CLEAR, ROUND = 0.2, 16                          # mm kept from the muscles that cover it; points round a slip
LOW, HIGH = 1300, 1560                          # mm: only what lies at these heights counts
H, K, END = 0.4, 0.3, 6.0                       # the grid, how much the grooves fill, and see the text
SINK = (-0.3, 0.35), (1486.0, 1508.0), (3.5, 5.5)       # mm below the belly's skin, from the first to the second: between these heights, or this far from the slips
COUNT = {'full': 3000, 'medium': 900, 'low': 260}
COVER = 'splenius_capitis', 'splenius_cervicis', 'longissimus', 'iliocostalis', 'spinalis'     # the muscles behind and beside the room


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def level_part(m):
    k = (m.triangles[:, :, 1].max(1) > LOW) & (m.triangles[:, :, 1].min(1) < HIGH); return m.submesh([np.flatnonzero(k)], append=True) if k.any() else None


def skin(meshes, step=0.35):
    """many points of these surfaces, with the way each looks"""
    m = trimesh.util.concatenate([q for q in map(level_part, meshes) if q is not None]); p, i = trimesh.sample.sample_surface_even(m, int(m.area / step ** 2 * 1.2), seed=2); return cKDTree(p), p, m.face_normals[i]


def way(k, bone):
    """the middle line of a slip, a point every 2 mm, and how far along it each lies"""
    p, _, i = trimesh.proximity.closest_point(bone, [START[k]]); q = np.vstack([p[0] - bone.face_normals[i[0]] * 0.6, np.array(WAYS[k], float)]); w = np.r_[30, np.ones(len(q) - 2), 30]
    h = np.linspace(q[0, 1], q[-1, 1], int(q[-1, 1] - q[0, 1])); c = np.stack([make_smoothing_spline(q[:, 1], q[:, 0], w=w, lam=EVEN)(h), h, make_smoothing_spline(q[:, 1], q[:, 2], w=w, lam=EVEN)(h)], 1)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; f = np.linspace(0, s[-1], int(round(s[-1] / 2)) + 1); return np.stack([np.interp(f, s, c[:, j]) for j in range(3)], 1), f


def laid(k, bone, cover, near):
    """the rings of one slip (n, ROUND, 3) and its middle line"""
    c, f = way(k, bone); n = len(c); i = np.arange(n); left = f[-1] - f; tree, points, looks = cover
    a = np.minimum(np.interp(f, ALONG, BROAD), np.interp(left, [0, 14], [1.4, 3])); b = np.minimum(np.interp(f, ALONG, THICK), np.interp(left, [0, 14], [0.7, 2]))

    def off(p):
        """how far a point is from the cover (less than 0: inside it), and the level way out of it"""
        d, j = tree.query(p, k=6); out = np.sign(((p[:, None] - points[j]) * looks[j]).sum(2).mean(1)); m = (looks[j] / (d + 0.3)[..., None]).sum(1); m[:, 1] = 0; return d[:, 0] * np.where(out == 0, 1, out), unit(m)

    held = np.clip((i - 1) / 4, 0, 1) * np.clip((n - 2 - i) / 5, 0, 1); first, move = c.copy(), np.zeros_like(c)
    for turn in range(150):
        m = unit(gaussian_filter1d(off(c)[1], 3, axis=0, mode='nearest')); e = np.stack([-m[:, 2], 0 * m[:, 0], m[:, 0]], 1); short = np.full(n, -9.0)
        for s in (-0.7, 0, 0.7):
            short = np.maximum(short, b * np.sqrt(1 - s * s) + CLEAR + 0.1 - off(c + e * (s * a)[:, None])[0])
        move = gaussian_filter1d(move + m * (np.clip(short, 0, 1) * 0.5 * held)[:, None], 0.9 if turn < 120 else 1.4, axis=0, mode='nearest'); move[[0, -1]] = 0; c = first + move
    lean = gaussian_filter1d(np.unwrap(np.arctan2(e[:, 2], e[:, 0]), period=np.pi), 4, mode='nearest'); round_ = np.linspace(0, 2 * np.pi, ROUND, endpoint=False)
    t = unit(np.gradient(c, axis=0)); e = np.stack([np.cos(lean), np.zeros(n), np.sin(lean)], 1); e = unit(e - t * (e * t).sum(1)[:, None]); d = e[:, None] * np.cos(round_)[None, :, None] + np.cross(t, e)[:, None] * np.sin(round_)[None, :, None]
    want = 1 / np.sqrt((np.cos(round_)[None] / a[:, None]) ** 2 + (np.sin(round_)[None] / b[:, None]) ** 2); reach = np.full(n * ROUND, 9.0); at = np.repeat(c, ROUND, 0)
    hit, ray, _ = near.ray.intersects_location(at, d.reshape(-1, 3), multiple_hits=False); reach[ray] = np.linalg.norm(hit - at[ray], axis=1)
    most = np.clip((reach.reshape(n, ROUND) - CLEAR) / want, 0.15, 1); most[:2] = 1; most[-7:] = 1; q = most
    for _ in range(12):
        q = np.minimum(gaussian_filter(q, (1.5, 0.8), mode=('nearest', 'wrap')), most)
    return c[:, None] + d * (q * want)[..., None], c


def tube(ring):
    n, k = ring.shape[:2]; v = np.vstack([ring.reshape(-1, 3), ring[0].mean(0), ring[-1].mean(0)]); i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1)
    f = np.vstack([np.stack([i[:-1], j[:-1], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], i[1:]], -1).reshape(-1, 3), np.stack([np.full(k, n * k), j[0], i[0]], 1), np.stack([np.full(k, n * k + 1), i[-1], j[-1]], 1)])
    m = trimesh.Trimesh(v, f, process=False); return m if m.volume > 0 else trimesh.Trimesh(v, f[:, ::-1], process=False)


def deep(m, q, most=4.0):
    """how far each point lies outside m (less than 0: inside), up to `most`"""
    p, _ = trimesh.sample.sample_surface_even(m, int(m.area / 0.25 ** 2 * 1.3), seed=3); lo, hi = m.bounds; k = np.flatnonzero((q > lo - most).all(1) & (q < hi + most).all(1))
    f = np.full(len(q), most); f[k] = np.minimum(cKDTree(p).query(q[k], workers=-1)[0] * np.where(m.contains(q[k]), -1, 1), most); return f


def joined(slips, lines, belly):
    lo, hi = np.min([m.bounds[0] for m in slips], 0) - 3, np.max([m.bounds[1] for m in slips], 0) + END + 2; n = np.ceil((hi - lo) / H).astype(int) + 1
    p = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * H for i in range(3)], indexing='ij'), -1).reshape(-1, 3); line = np.vstack([np.vstack([c, (c[:-1] + c[1:]) / 2]) for c in lines])
    away = cKDTree(line).query(p, distance_upper_bound=END + 1, workers=-1)[0]; here = np.flatnonzero(np.isfinite(away)); q = p[here]
    t = np.clip(np.maximum((q[:, 1] - SINK[1][0]) / (SINK[1][1] - SINK[1][0]), (away[here] - SINK[2][0]) / (SINK[2][1] - SINK[2][0])), 0, 1); sink = SINK[0][0] + (SINK[0][1] - SINK[0][0]) * t * t * (3 - 2 * t)
    f = -K * np.log(sum(np.exp(-deep(m, q) / K) for m in slips) + np.exp(-(deep(belly, q) + sink) / K)); g = np.full(n.prod(), 4.0, np.float32); g[here] = np.maximum(f, away[here] - END)
    v, f, _, _ = measure.marching_cubes(gaussian_filter(g.reshape(n), 0.6), 0.0, spacing=(H,) * 3); m = trimesh.Trimesh(v + lo, f, process=False); m = max(m.split(only_watertight=False), key=lambda b: len(b.faces))
    if m.volume < 0:
        m.invert()
    return m


def made(cover, others, bones, belly):
    """{level: the body, mm, x outwards}: cover and others are the neighbours as meshes (mm, x outwards), bones the vertebrae by name"""
    c = skin(cover); rings, lines = {}, {}
    for k in WAYS:
        near = trimesh.util.concatenate([q for q in map(level_part, [*cover, *others, *[m for n, m in bones.items() if n != f'vertebra_{k}']]) if q is not None]); rings[k], lines[k] = laid(k, bones[f'vertebra_{k}'], c, near)
    m = joined([tube(r) for r in rings.values()], list(lines.values()), belly); out = {}
    for level, count in COUNT.items():
        v, f = fast_simplification.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_count=count, agg=7); q = trimesh.Trimesh(v.astype(float), f, process=False)
        q = max(q.split(only_watertight=False), key=lambda b: len(b.faces)); out[level] = q
    return out, m, rings
