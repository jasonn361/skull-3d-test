"""bones, and bones + cartilage as one skin (outer faces only)"""

from paths import WORK
import numpy as np, geo, eng, igl, manifold3d as m3


def man(v, f):
    try:
        return m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
    except Exception:  # a few bones have a pinched edge or a slit of a few hundredths of a millimetre: mended for the measuring only
        import pymeshfix

        m = pymeshfix.MeshFix(np.asarray(v, np.float64), np.asarray(f, np.int32))
        m.repair(joincomp=False, remove_smallest_components=False)
        V = np.asarray(m.points if hasattr(m, "points") else m.v)
        F = np.asarray(m.faces if hasattr(m, "faces") else m.f)
        F = F.reshape(-1, 4)[:, 1:] if F.ndim == 1 else F
        return m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))


class Skin(eng.Solid):
    """union of closed solids; distances only to its outside faces, so a point inside is pushed out and never to an inner wall"""

    def __init__(s, ms, L=1.2):
        ms2 = [eng.refine(v, f, L) if L else (v, f) for v, f in ms]
        super().__init__(ms2)
        c = s.v[s.f].mean(1) + s.fn * 0.02
        keep = igl.fast_winding_number(s.v, s.f, np.ascontiguousarray(c)) < 0.5
        s.wv, s.wf = np.vstack([m[0] for m in ms]), None
        o = 0
        F = []
        for v, f in ms:
            F.append(f + o)
            o += len(v)
        s.wf = np.vstack(F).astype(np.int64)
        s.f = s.f[keep]
        s.fn = s.fn[keep]
        s.fa = s.fa[keep]
        s.own = s.own[keep]
        s.tree = igl.AABB()
        s.tree.init(s.v, s.f)

    def sd(s, p):
        d, I, C = s.near(p)
        w = igl.fast_winding_number(s.wv, s.wf, np.ascontiguousarray(p))
        return np.where(w > 0.5, -d, d), I, C
