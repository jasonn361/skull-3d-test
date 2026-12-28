"""Faces that start as a taut skin over bones: a band laid on like tape (over), a sheet with several slips that follow their own lines (fan), a joint capsule (skin_over)."""

from world import *
from fields import Grid
from skimage import measure
from scipy.interpolate import CubicSpline


def skin_over(W, keys, lo, hi, h, bridge, step=0.4):
    """the skin h mm above these solids between the corners lo and hi, hollows narrower than twice `bridge` are bridged; its faces look away from the solids. keys: as in World.solid, or (key, mm): over that solid the skin lies
    this much lower than h"""
    G = Grid(lo, hi, step)
    E = np.min([G.sd(W.solid(k)) + e for k, e in [k if isinstance(k, tuple) else (k, 0.0) for k in keys]], 0)
    d = ndi.distance_transform_edt(E < bridge, sampling=G.h)
    F = np.minimum(np.where(E < bridge, bridge - d, E), E)
    v, f, _, _ = measure.marching_cubes(ndi.gaussian_filter(F.astype(np.float32), 1.2), h, spacing=(G.h,) * 3)
    v, f = v + G.lo, f.astype(np.int64)
    N, A = fnormals(v, f)
    g = np.stack(np.gradient(F, G.h), -1)[tuple(np.round((v[f].mean(1) - G.lo) / G.h).astype(int).T)]
    return v, f if (np.einsum("ij,ij->i", N, g) * A).sum() >= 0 else f[:, ::-1]


def cut_seen(v, f, g, o):
    """of the skin what lies where g > 0 and is seen from the side o looks to, not the far side of the bones; the largest piece"""
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    v, f = isocut(v, f, g)
    N, _ = fnormals(v, f)
    q = v[f].mean(1) + 0.02 * N + 0.02 * o
    seen = (N @ o > 0) & (sc.run(q.astype(np.float32), np.tile(o.astype(np.float32), (len(q), 1)), output=1)["primID"] < 0)
    v, f = compact(v, f[seen])
    lb = eng.bodies(len(v), f)[f[:, 0]]
    return compact(v, f[lb == np.bincount(lb, fnormals(v, f)[1]).argmax()])


def over(W, keys, a, c, o, wide, reach=(1.6, 1.6), h=0.6, bridge=2.5, round_=1.2, room=9, step=0.4):
    """the outer face of a band from point a to point c, laid over these solids like tape: the skin h mm above them (hollows narrower than `bridge` are bridged) between two planes, `wide` apart, that hold the line a c and look along o.
    reach: how far it goes on past a and past c; its corners are round. room, step: (mm) how far round it and how finely it looks"""
    a, c, o = (np.array(x, float) for x in (a, c, o))
    v, f = skin_over(W, keys, np.minimum(a, c) - room, np.maximum(a, c) + room, h, bridge, step)
    n = np.linalg.norm(c - a)
    x = (c - a) / n
    o = o - o @ x * x
    o /= np.linalg.norm(o)
    w = np.cross(x, o)
    s, t = (v - a) @ x, (v - a) @ w
    m = (n + reach[1] - reach[0]) / 2
    half = (n + sum(reach)) / 2
    r = min(wide / 2 - 0.05, round_)
    return cut_seen(v, f, r - np.hypot(np.maximum(np.abs(s - m) - (half - r), 0), np.maximum(np.abs(t) - (wide / 2 - r), 0)), o)


def fan(W, keys, slips, o, reach=1.0, h=0.7, bridge=4.0, round_=1.2, room=9, step=0.4):
    """the outer face of one sheet with several slips over these solids, seen along o. slips: [(points its middle runs through, its width at each of them)]; reach: how far a slip goes on past its first and its last point"""
    o = np.array(o, float) / np.linalg.norm(o)
    P = np.vstack([np.array(p, float) for p, _ in slips])
    room = max(room, bridge + 5)  # (nearer to the edge of the grid nothing says where the open side of a hollow is)
    v, f = skin_over(W, keys, P.min(0) - room, P.max(0) + room, h, bridge, step)
    flat = lambda x: x - (x @ o)[..., None] * o
    g = np.full(len(v), -9.0)
    for p, wide in slips:
        p = flat(np.array(p, float))
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        q = CubicSpline(l, p) if len(p) > 2 else (lambda s, p=p, l=l: p[0] + np.asarray(s)[:, None] / l[-1] * (p[1] - p[0]))
        s = np.arange(0, l[-1] + 0.1, 0.2)
        c = q(s)
        a = np.gradient(c, axis=0)
        a /= np.linalg.norm(a, axis=1)[:, None]
        i = cKDTree(c).query(flat(v))[1]
        e = flat(v) - c[i]
        t = np.einsum("ij,ij->i", e, a[i])
        side = np.linalg.norm(e - t[:, None] * a[i], axis=1)
        t = s[i] + t
        half = np.interp(t, l, wide) / 2
        r = np.minimum(half - 0.05, round_)
        g = np.maximum(g, r - np.hypot(np.maximum(np.abs(t - l[-1] / 2) - (l[-1] / 2 + reach - r), 0), np.maximum(side - (half - r), 0)))
    return cut_seen(v, f, g, o)
