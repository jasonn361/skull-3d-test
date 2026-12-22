"""how unevenly a lighter face lies: area (mm2) of its triangles that look another way than the accurate skin under them"""

import numpy as np, igl
from eng import edges
from room import *


def fn_(v, f):
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    a = np.linalg.norm(c, axis=1)
    return c / np.maximum(a, 1e-12)[:, None], a / 2


def smooth_normals(v, f, n=6):
    """the skin's normals, evened over about n rings"""
    N, a = fn_(v, f)
    V = np.zeros_like(v)
    for i in range(3):
        np.add.at(V, f[:, i], N * a[:, None])
    V /= np.maximum(np.linalg.norm(V, axis=1), 1e-12)[:, None]
    e, _, _ = edges(f)
    import scipy.sparse as sp

    A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(v), len(v))).tocsr()
    for _ in range(n):
        V = V + A @ V
        V /= np.maximum(np.linalg.norm(V, axis=1), 1e-12)[:, None]
    return V


class Ref:
    def __init__(s, v, f, root):
        s.v = np.asarray(v, float)
        s.f = np.asarray(f).astype(np.int64)
        s.N = smooth_normals(s.v, s.f)
        s.t = igl.AABB()
        s.t.init(s.v, s.f)
        s.root = np.asarray(root, bool)

    def rough(s, v, f, cut=0.8, parts=False):
        n, a = fn_(v, f)
        c = np.ascontiguousarray(v[f].mean(1))
        _, I, C = s.t.squared_distance(s.v, s.f, c)
        q = s.f[np.asarray(I).ravel()]
        b = np.clip(
            np.nan_to_num(igl.barycentric_coordinates(np.ascontiguousarray(C), s.v[q[:, 0]], s.v[q[:, 1]], s.v[q[:, 2]]), nan=1 / 3), 0, 1
        )
        m = (s.N[q] * b[..., None]).sum(1)
        m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
        free = (s.root[q] * b).sum(1) < 0.34
        x = np.where(free, a * np.maximum(0, cut - (n * m).sum(1)), 0.0)
        return (x, c) if parts else float(x.sum())
