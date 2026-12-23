"""Front of the chest: the membrane on the breastbone, the fans of the 2nd to 7th rib cartilages on it (front and back), the bands to the xiphoid."""

import pickle
from world import *

CC = [f"cartilage.costal_{k}_{s}" for s in "rl" for k in range(1, 8)]
ST = ["manubrium", "sternum_body", "xiphoid_process"]
B = "bone:" + "+".join(ST + CC)


def cast(v, f, P, d):
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    r = sc.run(P.astype(np.float32), np.tile(np.asarray(d, np.float32), (len(P), 1)), output=1)
    return r["primID"], r["tfar"].astype(float)


class Front:
    """the chest wall seen from the front (sg 1) or from inside (sg -1) as a height over the x, y plane, h mm apart"""

    def __init__(s, W, sg, h=0.5, box=(-75, 75, 1200, 1420)):
        s.sg, s.h, s.box = sg, h, box
        s.x = np.arange(box[0], box[1] + h, h)
        s.y = np.arange(box[2], box[3] + h, h)
        s.X, s.Y = np.meshgrid(s.x, s.y)
        M = [(k, *W.mesh(k)) for k in ST + CC]
        Z = np.full(s.X.shape, -1e3)
        s.own = np.full(s.X.shape, -1)
        s.nz = np.zeros(s.X.shape)
        for i, (k, v, f) in enumerate(M):
            p, t = cast(v, f, np.stack([s.X.ravel(), s.Y.ravel(), np.full(s.X.size, sg * 300.0)], 1), (0, 0, -sg))
            z = (300 - t).reshape(Z.shape)
            n = np.abs(fnormals(v, f)[0][p, 2]).reshape(Z.shape)
            q = (p.reshape(Z.shape) >= 0) & (z > Z)
            Z[q] = z[q]
            s.own[q] = i
            s.nz[q] = n[q]
        s.names = [m[0] for m in M]
        s.Z = Z
        s.hit = Z > -900
        far = ndi.distance_transform_edt(~s.hit, return_indices=True)[1]
        z = Z[tuple(far)]
        r = int(5 / h)
        yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
        k = (xx**2 + yy**2) <= r * r
        s.E = ndi.gaussian_filter(
            ndi.grey_closing(z, footprint=k), 1.2 / h
        )  # (an even surface over the small dips between bone and cartilage)
        s.in_ = (
            ndi.distance_transform_edt(s.hit) - ndi.distance_transform_edt(~s.hit)
        ) * h + 0.4  # mm inside the outline of bone and cartilage together

    def seen(s, shapes):
        """where other shapes stand in front"""
        o = np.zeros(s.X.shape, bool)
        for v, f in shapes:
            p, t = cast(v, f, np.stack([s.X.ravel(), s.Y.ravel(), np.full(s.X.size, s.sg * 300.0)], 1), (0, 0, -s.sg))
            o |= (p >= 0).reshape(o.shape) & ((s.sg * (300 - t).reshape(o.shape) * s.sg) > s.Z - 3)
        return o

    def on(s, *ks):
        return np.isin(s.own, [s.names.index(k) for k in ks])

    def patch(s, g):
        """the sheet over the places where g (mm inside its outline) is positive"""
        m = ndi.binary_dilation(g > 0, iterations=2)
        I = np.full(g.shape, -1)
        I[m] = np.arange(m.sum())
        v = np.stack([s.X[m], s.Y[m], s.sg * s.E[m]], 1)
        a, b, c, d = I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]
        q = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
        f = np.vstack([np.stack([a[q], b[q], c[q]], 1), np.stack([a[q], c[q], d[q]], 1)])
        f = f if s.sg > 0 else f[:, ::-1]
        return isocut(v, f.astype(np.int64), g[m])


def inside(mask, h, cut, soft):
    """mm inside the outline of a mask drawn in by `cut`, its corners rounded"""
    d = (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)) * h
    return ndi.gaussian_filter(np.clip(d - cut, -8, 8), soft / h)


def joints(W):
    """for every true rib from the 2nd on: the middle of the cartilage's end on the breastbone, its height there and the direction the cartilage comes from"""
    S = W.solid("bone:manubrium+sternum_body")
    J = {}
    for s in "rl":
        for k in range(2, 8):
            v, f = W.mesh(f"cartilage.costal_{k}_{s}")
            v, f = refine(v, f, 1.5)
            d = S.sd(v)[0]
            e = v[d < 2.5] if (d < 2.5).sum() > 8 else v[np.argsort(d)[:30]]
            j = e.mean(0)
            near = v[(np.linalg.norm(v - j, axis=1) > 9) & (np.linalg.norm(v - j, axis=1) < 15)]
            a = near.mean(0) - j
            J[s, k] = (j, np.percentile(e[:, 1], 95) - np.percentile(e[:, 1], 5), a / np.linalg.norm(a))
    return J


def fit(W):
    RB = "bone:" + "+".join(
        ST + [f"rib_{k}_{s}" for s in "rl" for k in range(1, 13)] + [f"cartilage.costal_{k}_{s}" for s in "rl" for k in range(1, 11)]
    )
    for s in "rl":
        q = "external_intercostal_membrane_" + s
        W.skin(
            q, RB, src=W.outer(q, RB), L=2.0, rho=5.0, m=0.25, lay=0.2, n=40, relax=10, reach=3.6, side=True
        )  # (its edges reach the ribs)
    J = joints(W)
    for q, (j, h, a) in J.items():
        print(q, j.round(1), "height", round(h, 1), "from", a.round(2))
    F, K = Front(W, 1), Front(W, -1)
    m = F.on("manubrium", "sternum_body") & (F.nz > 0.35)
    sc = pickle.load(open(f"{WORK}/sc_fit.pkl", "rb"))
    o = F.seen([(np.asarray(v) * (q, 1, 1), np.asarray(f)) for k, (v, f) in sc.items() for q in (1, -1)])
    o = ndi.binary_dilation(o, iterations=6)  # (the collarbone joint's ligaments, on both sides, keep their place)
    m = ndi.binary_opening(ndi.binary_closing(m, iterations=8), iterations=8)
    g = np.minimum(inside(m, F.h, 4.0, 2.0), inside(~o, F.h, 0.0, 1.5))
    r = int(6 / F.h)
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    g = inside(ndi.binary_opening(g > 0, structure=(xx**2 + yy**2) <= r * r), F.h, 0.0, 1.5)
    W.F, W.K, W.J = F, K, J
    W.band("sternal_membrane", B, src=F.patch(g), faces=lambda v, f: [(v, f)], m=0.45, thick=0.6, soft=0.0, n=60)
    for s in "rl":
        P = []
        X = []
        for V in (F, K):
            for k in range(2, 8):
                j, h, a = J[s, k]
                sg = 1 if s == "l" else -1
                a2 = a[:2] / np.linalg.norm(a[:2])
                hz = max(h, 6.0) * 0.5
                back = 3.5 + hz * 0.75
                A = j[:2] + a2 * back
                FAR = back + 11.0
                u, w = V.X - A[0], V.Y - A[1]
                al = -(u * a2[0] + w * a2[1])
                up = (u * -a2[1] + w * a2[0]) * np.sign(a2[0])  # al: from the cartilage towards the breastbone, up: across it
                g = np.minimum(FAR - np.hypot(al, up * 0.8), al + 1.5)
                for t, o in ((1, k - 1), (-1, k + 1)):  # its sides run apart until, at the far edge, they come near the neighbour's
                    half = hz * 0.82
                    far = hz + 0.5 * FAR
                    if (s, o) in J:
                        q = J[s, o][0][:2]
                        n = q - j[:2]
                        L = np.linalg.norm(n)
                        n /= L
                        far = min(far, L / 2 - 0.8)
                        g = np.minimum(g, L / 2 - 0.8 - ((V.X - j[0]) * n[0] + (V.Y - j[1]) * n[1]))
                    sl = np.clip((far - half) / FAR, 0.0, 0.6)
                    g = np.minimum(g, ((half + al * sl) - t * up) / np.hypot(1, sl))
                g = np.minimum(g, V.in_)
                g = np.minimum(g, sg * V.X - 0.6)
                g = ndi.gaussian_filter(np.clip(g, -6, 6), 1.0 / V.h)
                P.append(V.patch(g))
            # from the 7th cartilage across to the xiphoid process, below its fan (g)
            q = j[:2] + a2 * 9.0
            n = np.array([-a2[1], a2[0]]) * np.sign(-a2[1] * -sg)
            e = np.array([sg * 3.6, 1228.5])
            c = e - q
            L = np.linalg.norm(c)
            c /= L
            al = (V.X - q[0]) * c[0] + (V.Y - q[1]) * c[1]
            ac = np.abs((V.X - q[0]) * -c[1] + (V.Y - q[1]) * c[0])
            g = np.minimum(
                np.minimum(np.minimum(al + 2.0, L + 1.5 - al), 2.9 + 0.05 * al - ac),
                np.minimum(-g - 0.9, np.minimum(sg * V.X - 0.7, V.in_ + 3.5)),
            )
            X.append(V.patch(ndi.gaussian_filter(np.clip(g, -6, 6), 0.7 / V.h)))
        W.band(
            "radiate_sternocostal_" + s,
            B,
            src=P[0],
            faces=lambda v, f: P,
            under=["sternal_membrane", "external_intercostal_membrane_" + s],
            m=0.45,
            thick=0.7,
            soft=0.6,
            n=60,
        )
        W.band(
            "costoxiphoid_" + s,
            B,
            src=X[0],
            faces=lambda v, f: X,
            under=["sternal_membrane", "radiate_sternocostal_" + s],
            m=0.45,
            thick=0.7,
            soft=0.5,
            n=60,
        )


TARGETS = {
    "full": dict(
        external_intercostal_membrane_r=1500,
        external_intercostal_membrane_l=1500,
        sternal_membrane=900,
        radiate_sternocostal_r=1900,
        radiate_sternocostal_l=1900,
        costoxiphoid_r=150,
        costoxiphoid_l=150,
    ),
    "medium": dict(
        external_intercostal_membrane_r=900,
        external_intercostal_membrane_l=900,
        sternal_membrane=560,
        radiate_sternocostal_r=1200,
        radiate_sternocostal_l=1200,
        costoxiphoid_r=100,
        costoxiphoid_l=100,
    ),
    "low": dict(
        external_intercostal_membrane_r=420,
        external_intercostal_membrane_l=420,
        sternal_membrane=300,
        radiate_sternocostal_r=560,
        radiate_sternocostal_l=560,
        costoxiphoid_r=60,
        costoxiphoid_l=60,
    ),
}
if __name__ == "__main__":
    W = World("thorax", room=None)
    fit(W)
    W.save(f"{WORK}/sternum.world")
    W.dump(f"{WORK}/sternum_fit.pkl")
