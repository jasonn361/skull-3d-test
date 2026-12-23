"""small helpers: a grid around a part, signed distance on it, and reading a surface back"""

from room import *
from implicit import query
from skimage import measure
from scipy import ndimage as ndi
import fast_simplification as fs


def union(*ms):
    P = []  # body by body: a part's own bodies may overlap each other
    for v, f in ms:
        lb = eng.bodies(len(v), f)[f[:, 0]]
        vol = np.bincount(lb, np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))) / 6
        for i in np.nonzero(vol > 1e-4)[0]:
            u, k = np.unique(f[lb == i], return_inverse=True)
            P.append(man(v[u], k.reshape(-1, 3)))
    a = m3.Manifold.batch_boolean(P, m3.OpType.Add) if len(P) > 1 else P[0]
    M = a.to_mesh()
    v, f = np.asarray(M.vert_properties[:, :3], float), np.asarray(M.tri_verts).astype(np.int64)
    lb = eng.bodies(len(v), f)[f[:, 0]]  # closed-off gaps between bone and cartilage are filled
    vol = np.bincount(lb, np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))) / 6
    f = f[vol[lb] > 0]
    u, i = np.unique(f, return_inverse=True)
    return v[u], i.reshape(-1, 3)


class Grid:
    def __init__(s, lo, hi, h):
        s.lo = np.asarray(lo, float)
        s.h = h
        s.n = np.ceil((np.asarray(hi) - s.lo) / h).astype(int) + 1
        s.P = np.stack(np.meshgrid(*[s.lo[i] + np.arange(s.n[i]) * h for i in range(3)], indexing="ij"), -1).reshape(-1, 3)

    def sd(s, S):
        return query("sd", "g", S, s.P)[0].reshape(s.n)

    def at(s, S):
        h, l = query("at", "g", S, s.P)
        return h.reshape(s.n), l.reshape(s.n)

    def mesh(s, F, blur=0.0, minvol=5.0, pad=True):
        if blur:
            F = ndi.gaussian_filter(F.astype(np.float32), blur / s.h)
        if pad:
            F = F.copy()
            F[[0, -1]] = 9
            F[:, [0, -1]] = 9
            F[:, :, [0, -1]] = 9
        v, f, _, _ = measure.marching_cubes(F, 0.0, spacing=(s.h,) * 3)
        v = v + s.lo
        f = f[:, ::-1].astype(np.int64)
        v, f = eng.weld(v, f)
        lb = eng.bodies(len(v), f)
        fl = lb[f[:, 0]]
        vol = np.array(
            [
                np.einsum("ij,ij->i", v[g[:, 0]], np.cross(v[g[:, 1]], v[g[:, 2]])).sum() / 6
                for g in (f[fl == i] for i in range(lb.max() + 1))
            ]
        )
        if vol.sum() < 0:
            f = f[:, ::-1]
            vol = -vol
        s.vol = np.sort(vol)[::-1][:6].round(1)
        f = f[np.isin(fl, np.nonzero(vol > minvol)[0])]
        u, i = np.unique(f, return_inverse=True)
        return v[u], i.reshape(-1, 3)


def simp(v, f, n):
    if len(f) <= n:
        return v, f
    a, b = fs.simplify(np.asarray(v, np.float32), np.asarray(f, np.int32), target_count=int(n))
    return eng.weld(a.astype(float), b.astype(np.int64))


def compact(v, f):
    u, i = np.unique(f, return_inverse=True)
    return np.asarray(v, float)[u], i.reshape(-1, 3).astype(np.int64)


def source(region):
    z = np.load(f"{WORK}/src_{region}.npz")
    return lambda k: compact(z["lig." + k + "__v"], z["lig." + k + "__f"])


import raws as _raws

_RC = {}


def raw(region):
    if region not in _RC:
        _RC[region] = _raws.raw(region)
    R = _RC[region]
    return lambda k: facing_out(*compact(*eng.weld(*R["lig." + k])))


def facing_out(v, f):
    """a few source solids are inside out (the labrum of shoulder and hip): every closed body gets its faces outwards"""
    lb = eng.bodies(len(v), f)[f[:, 0]]
    vol = np.bincount(lb, np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])))
    e, inv, c = eng.edges(f)
    op = np.zeros(len(v), bool)
    op[e[c != 2].ravel()] = True
    o = np.bincount(lb, op[f].any(1)) > 0
    t = (vol < 0) & ~o
    return (v, np.where(t[lb][:, None], f[:, ::-1], f)) if t.any() else (v, f)
