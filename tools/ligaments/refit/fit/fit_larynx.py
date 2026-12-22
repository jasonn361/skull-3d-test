"""Larynx: the ligaments of the vocal and vestibular folds end on the inner side of the thyroid cartilage's angle, the sheets above and below them hang on them."""

from world import *
from fit_sc import ribbon
from scipy.interpolate import PchipInterpolator, CubicSpline

TH, CR, EP, HY = "larynx.thyroid_cartilage", "larynx.cricoid_cartilage", "larynx.epiglottis", "hyoid_bone"
AR = ["larynx.arytenoid_cartilage_r", "larynx.arytenoid_cartilage_l"]
B = "bone:" + "+".join([TH, CR, EP, HY] + AR)


def cast(v, f, p, d):
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    P = np.atleast_2d(np.asarray(p, np.float32))
    r = sc.run(P, np.tile(np.asarray(d, np.float32), (len(P), 1)), output=1)
    return np.where(r["primID"] >= 0, r["tfar"], np.nan).astype(float)


def curve(P, n):
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return PchipInterpolator(d / d[-1], P)(np.linspace(0, 1, n))


def cord(P, rx, ry, n=26, m=14):
    """a rounded cord along a curve: rx wide to each side, ry high"""
    C = curve(P, n)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    U = np.array([0, 1.0, 0]) - T * T[:, 1:2]
    U /= np.linalg.norm(U, axis=1)[:, None]
    S = np.cross(U, T)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    s = np.sqrt(np.clip(1 - np.linspace(-1, 1, n) ** 8, 0.12, 1))
    V = (
        C[:, None]
        + S[:, None] * (np.cos(a) * rx)[None, :, None] * s[:, None, None]
        + U[:, None] * (np.sin(a) * ry)[None, :, None] * s[:, None, None]
    ).reshape(-1, 3)
    r, c = np.mgrid[: n - 1, :m]
    i = (r * m + c).ravel()
    j = (r * m + (c + 1) % m).ravel()
    F = [np.stack([i, j, j + m], 1), np.stack([i, j + m, i + m], 1)]
    k = len(V)
    V = np.vstack([V, C[:1], C[-1:]])
    e = np.arange(m)
    F += [np.stack([(e + 1) % m, e, np.full(m, k)], 1), np.stack([e + (n - 1) * m, (e + 1) % m + (n - 1) * m, np.full(m, k + 1)], 1)]
    F = np.vstack(F)
    if np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() < 0:
        F = F[:, ::-1]
    return V, F


def coons(lo, up, back, front):
    """a sheet between four curves (lo, up: from back to front; back, front: from below upwards)"""
    n, m = len(lo), len(back)
    u = np.linspace(0, 1, n)[:, None, None]
    w = np.linspace(0, 1, m)[None, :, None]
    c = (1 - u) * (1 - w) * lo[0] + u * (1 - w) * lo[-1] + (1 - u) * w * up[0] + u * w * up[-1]
    return ribbon((1 - w) * lo[:, None] + w * up[:, None] + (1 - u) * back[None] + u * front[None] - c)


def out(q, d):
    v, f = q
    n, a = fnormals(v, f)
    return q if (n @ np.asarray(d, float) * a).sum() > 0 else (v, f[:, ::-1])


def fit(W):
    tv, tf = W.mesh(TH)
    inner = lambda x, y: float(10 + cast(tv, tf, [x, y, 10.0], (0, 0, 1))[0])
    M = lambda P, s: np.asarray(P, float) * (s, 1, 1)
    for y in (1466, 1468, 1470, 1472, 1474, 1476, 1477, 1478):
        print("angle, inner side at", y, round(inner(0, y), 1), round(inner(-1.5, y), 1), end=" | ")
    print()
    ves = {}
    voc = {}
    for sd, s in (("r", 1), ("l", -1)):
        a = M([(-2.95, 1473.95, 10.2), (-2.7, 1473.6, 13), (-1.75, 1472.7, 18.5), (-1.0, 1472.2, inner(-1.0, 1472.2) + 0.7)], s)
        voc[sd] = a
        W.shape("vocal_" + sd, *cord(a, 0.75, 1.05))
        b = M([(-5.35, 1477.3, 6.3), (-5.2, 1477.2, 9.0), (-4.1, 1476.8, 17), (-1.75, 1476.2, inner(-1.75, 1476.2) + 0.7)], s)
        ves[sd] = b
        W.shape("vestibular_" + sd, *cord(b, 0.65, 0.85))
    g = lambda k, q, un=(), **kw: W.band(
        k, B, src=q[0], faces=lambda v, f: q, under=list(un), **{**dict(m=0.3, gap=0.2, L=0.7, rho=1.6, soft=0.35, thick=0.6), **kw}
    )
    # from the petiole of the epiglottis down to the angle, just below the notch
    z = inner(0, 1477.6)
    g(
        "thyroepiglottic",
        [
            out(
                ribbon(
                    [
                        [(x * (1 - 0.25 * t), *p) for x in np.linspace(-2.1, 2.1, 9)]
                        for t, p in zip(
                            np.linspace(0, 1, 9),
                            curve([(1482.2, 26.4), (1481.0, 26.7), (1479.4, 27.0), (1477.8, z - 0.1), (1476.8, z - 0.8)], 9),
                        )
                    ]
                ),
                (0, 0, -1),
            )
        ],
        thick=0.8,
        soft=0.4,
        lay=0.15,
        short=0,
    )
    # quadrangular membrane: from the cord of the vestibular fold up to the aryepiglottic fold, behind on the arytenoid, in front on the epiglottis
    for sd, s in (("r", 1), ("l", -1)):
        lo = curve(ves[sd], 30) + np.array([0, 0.55, 0])
        fr = M(
            curve(
                np.vstack(
                    [
                        lo[-1] * (s, 1, 1) + [0, 0, -0.9],
                        [
                            (-1.75, 1478.2, 26.6),
                            (-1.6, 1480.0, 26.6),
                            (-1.5, 1481.8, 26.0),
                            (-2.2, 1484.1, 25.0),
                            (-3.4, 1485.8, 23.9),
                            (-4.6, 1487.5, 23.1),
                            (-6.3, 1490.1, 22.2),
                            (-7.0, 1491.7, 21.7),
                            (-7.5, 1493.3, 20.9),
                        ],
                    ]
                ),
                24,
            ),
            s,
        )
        bk = M(curve(np.vstack([lo[0] * (s, 1, 1), [(-5.2, 1478.6, 6.5), (-4.7, 1480.2, 6.4), (-4.3, 1481.2, 5.9)]]), 24), s)
        up = curve(np.vstack([bk[-1], M([(-5.9, 1482.9, 10.5), (-7.3, 1486.8, 16.0)], s), fr[-1]]), 30)
        g("quadrangular_membrane_" + sd, [out(coons(lo, up, bk, fr), (-s, 0, 0))], L=0.8, soft=0.5)
    # cricothyroid membrane: the strong middle part, and on each side a sheet from the cricoid's arch up to the vocal ligament
    P = curve([(1461.4, 19.4), (1462.8, 19.9), (1464.6, 20.35), (1467.2, 20.4)], 12)
    g(
        "median_cricothyroid",
        [
            out(
                ribbon([[(x * (1 - 0.55 * t), *p) for x in np.linspace(-3.3, 3.3, 11)] for t, p in zip(np.linspace(0, 1, 12), P)]),
                (0, 0, 1),
            )
        ],
        thick=0.8,
        soft=0.5,
    )
    cv, cf = refine(*W.mesh(CR), 0.8)
    az = np.degrees(np.arctan2(cv[:, 0], cv[:, 2] - 10))
    C = []

    def rim(q, top=True):
        w = cv[np.abs((az - q + 180) % 360 - 180) < 5]
        k = w[:, 1] > w[:, 1].max() - 0.45 if top else w[:, 1] < w[:, 1].min() + 0.45
        return w[k].mean(0)

    for sd, s in (("r", 1), ("l", -1)):
        R = np.array([rim(-s * q) for q in np.linspace(17, 97, 17)])
        R = CubicSpline(np.linspace(0, 1, 17), R)(np.linspace(0, 1, 40))
        R = ndi.gaussian_filter1d(R, 2.5, axis=0, mode="nearest") + np.array([0, -0.35, 0])
        T = curve(voc[sd], 40)[::-1] + np.array([0, -0.8, 0])
        f0 = M(curve([R[0] * (s, 1, 1), (-3.1, 1464.6, 19.3), (-2.6, 1466.8, 19.8), (-2.0, 1469.0, 20.2), T[0] * (s, 1, 1)], 20), s)
        b0 = curve([R[-1], (R[-1] + T[-1]) / 2 + np.array([-0.4 * s, 0, 0]), T[-1]], 20)
        C.append(out(coons(R, T, f0, b0), (-s, 0, 0.6)))
    g("conus_elasticus", C, soft=0.4, selforder=False)
    # a short sleeve from the cricoid's lower border to the first ring of the windpipe
    q = np.arange(0, 360, 6.0)
    R = np.array([rim(a, False) for a in q])
    R = ndi.gaussian_filter1d(R, 2.0, axis=0, mode="wrap")
    d = np.array([0, -0.962, -0.273])
    rows = [R + d * t for t in np.linspace(-0.7, 3.6, 9)]
    Q = np.array(rows)
    n = len(q)
    r, c = np.mgrid[:8, :n]
    i = (r * n + c).ravel()
    j = (r * n + (c + 1) % n).ravel()
    f = np.vstack([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)])
    v = Q.reshape(-1, 3)
    cc = v.mean(0)
    o = ((fnormals(v, f)[0] * (v[f].mean(1) - cc)).sum(1)).sum()
    g("cricotracheal", [(v, f if o > 0 else f[:, ::-1])], soft=0.0, lay=0.1, short=0)
    g(
        "hyoepiglottic",
        [
            out(
                ribbon(
                    [
                        [(x * (2.2 + 3.4 * t), *p) for x in np.linspace(-1, 1, 13)]
                        for t, p in zip(np.linspace(0, 1, 14), curve([(1496.1, 24.1), (1498.6, 29.0), (1501.2, 33.7)], 14))
                    ]
                ),
                (0, 1, 0),
            )
        ],
        thick=0.9,
        soft=0.4,
    )

    # between larynx and hyoid: the membrane, its strong middle part in front of it, and the cords at its back edges
    def sheet(pid, P, D, h, smooth, close, cut):
        """the outer face of a thin plate as one even sheet: rays from the points P along D (a grid, h mm apart), its outline drawn evenly"""
        v, f = W.src(pid)
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, v[f].astype(np.float32))
        r = sc.run(P.reshape(-1, 3).astype(np.float32), D.reshape(-1, 3).astype(np.float32), output=1)
        hit = ((r["primID"] >= 0) & (r["tfar"] < 48)).reshape(P.shape[:2])
        t = np.where(hit, r["tfar"].reshape(hit.shape), 0.0)
        w = hit.astype(float)
        g = lambda a: ndi.gaussian_filter(a, smooth / h)
        far = ndi.distance_transform_edt(~hit, return_indices=True)[1]
        t0 = t[tuple(far)]
        t1 = g(t0 * w) / np.maximum(g(w), 1e-3)
        t1 = np.where(ndi.binary_dilation(hit, iterations=3), t1, t0)
        m = ndi.binary_closing(np.pad(hit, 8), iterations=close)[8:-8, 8:-8] if close else hit
        d = (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) * h
        d = ndi.gaussian_filter(np.clip(d, -6, 6), cut / h)
        Q = P + D * t1[..., None]
        n, k = hit.shape
        a, c = np.mgrid[: n - 1, : k - 1]
        i = (a * k + c).ravel()
        F = np.vstack([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
        keep = (d.ravel()[F] > -1.5).all(1)
        V, F = compact(Q.reshape(-1, 3), F[keep])
        u = np.unique(np.vstack([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])[keep])
        q = isocut(V, F, d.ravel()[u])
        print(pid, "hit", round(hit.mean(), 2), "faces", len(q[1]))
        return q

    ph = np.radians(np.arange(-135, 135.5, 1.5))
    y = np.arange(1480, 1511, 0.45)
    D = -np.stack([np.sin(ph), 0 * ph, np.cos(ph)], 1)[None] * np.ones((len(y), 1, 1))
    P = np.array([0, 0, 6.0]) - D * 50 + np.array([0, 1, 0]) * y[:, None, None]
    q = sheet("thyrohyoid_membrane", P, D, 0.5, 1.2, 1, 0.5)
    n, a = fnormals(*q)
    q = q if ((n * (q[0][q[1]].mean(1) - [0, 1495, 6]))[:, [0, 2]].sum(1) * a).sum() > 0 else (q[0], q[1][:, ::-1])
    # its back edge runs inside the cord on each side
    hv = refine(*W.mesh(HY), 1.0)[0]
    tv = refine(tv, tf, 1.0)[0]
    cords = {}
    for sd, s in (("r", 1), ("l", -1)):
        a = tv[(s * tv[:, 0] < -14) & (tv[:, 1] > 1490)]
        a = a[np.argsort(-a[:, 1])[:12]].mean(0)
        h = hv[s * hv[:, 0] < -10]
        e = h[h[:, 2].argmin()]
        b = h[(np.linalg.norm(h - e, axis=1) < 4.5)]
        b = b[np.argsort(b[:, 1])[:10]].mean(0)
        d = (b - a) / np.linalg.norm(b - a)
        print("lateral", sd, a.round(1), b.round(1))
        cords[sd] = np.array([a - d * 0.7, (a + b) / 2 + np.array([-0.3 * s, 0, -0.3]), b + d * 0.9])
    qv, qf = q
    lim = np.full(len(qv), 9.0)
    for sd, s in (("r", 1), ("l", -1)):
        c = curve(cords[sd], 30)
        m = s * qv[:, 0] < 0
        aa = np.degrees(np.arctan2(-s * c[:, 0], c[:, 2] - 6))
        av = np.degrees(np.arctan2(-s * qv[:, 0], qv[:, 2] - 6))
        o = np.argsort(c[:, 1])
        far = np.interp(qv[:, 1], c[o, 1], aa[o])
        rad = np.hypot(qv[:, 0], qv[:, 2] - 6)
        g1 = np.radians(far - av) * rad + 0.15 + np.clip(c[0, 1] - qv[:, 1], 0, 9) * 1.5
        lim[m] = np.minimum(lim, g1)[m]
    q = isocut(qv, qf, lim)
    # the opening on each side for the internal laryngeal nerve and the superior laryngeal vessels stays where the source has it, as a clean oval
    sv, sf = W.src("thyrohyoid_membrane")
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, sv[sf].astype(np.float32))
    pa = np.radians(np.arange(-150, 150, 0.4))
    ya = np.arange(1480, 1511, 0.1)
    Da = -np.stack([np.sin(pa), 0 * pa, np.cos(pa)], 1)[None] * np.ones((len(ya), 1, 1))
    Pa = np.array([0, 0, 6.0]) - Da * 50 + np.array([0, 1, 0]) * ya[:, None, None]
    r = sc.run(Pa.reshape(-1, 3).astype(np.float32), Da.reshape(-1, 3).astype(np.float32), output=1)
    hit = ((r["primID"] >= 0) & (r["tfar"] < 48)).reshape(Pa.shape[:2])
    t = r["tfar"].reshape(hit.shape)
    lab, m = ndi.label(~hit)
    edge = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    holes = []
    for i in range(1, m + 1):
        if i in edge:
            continue
        a, b = np.nonzero(lab == i)
        near = ndi.binary_dilation(lab == i, iterations=3) & hit
        R = 50 - np.median(t[near])
        h, w = (a.max() - a.min() + 1) * 0.1, (b.max() - b.min() + 1) * np.radians(0.4) * R
        if h > 1 and w > 0.5:
            holes.append((np.degrees(pa[b].mean()), ya[a].mean(), R, w, h))
            print(
                "opening at",
                round(holes[-1][0], 1),
                "deg y",
                round(holes[-1][1], 1),
                "radius",
                round(R, 1),
                "wide",
                round(w, 1),
                "high",
                round(h, 1),
            )
    for a0, y0, R, w, h in holes:
        qv, qf = refine(*q, 0.35) if a0 == holes[0][0] else q
        an = np.degrees(np.arctan2(qv[:, 0], qv[:, 2] - 6))
        g0 = np.hypot(np.radians(an - a0) * R / (w / 2 + 0.25), (qv[:, 1] - y0) / (h / 2))
        q = isocut(qv, qf, (g0 - 1) * (w / 2 + 0.25))
    W.skin("thyrohyoid_membrane", B, src=q, L=0.9, rho=2.0, m=0.25, lay=0.2, n=40, relax=10)
    x = np.arange(-13, 13.2, 0.4)
    y = np.arange(1472, 1498, 0.4)
    X, Y = np.meshgrid(x, y)
    P = np.stack([X, Y, np.full(X.shape, 60.0)], -1)
    D = np.zeros_like(P)
    D[..., 2] = -1
    q = out(sheet("median_thyrohyoid", P, D, 0.4, 1.0, 2, 1.0), (0, 0, 1))
    W.band(
        "median_thyrohyoid",
        B,
        src=q,
        faces=lambda v, f: [q],
        under=["thyrohyoid_membrane"],
        L=0.8,
        m=0.3,
        gap=0.25,
        lay=2.2,
        thick=0.8,
        soft=0.8,
    )
    for sd in "rl":
        W.shape("lateral_thyrohyoid_" + sd, *cord(cords[sd], 1.0, 1.0))


TARGETS = {
    "full": dict(
        vocal_r=200,
        vocal_l=200,
        vestibular_r=200,
        vestibular_l=200,
        thyroepiglottic=110,
        quadrangular_membrane_r=420,
        quadrangular_membrane_l=420,
        median_cricothyroid=150,
        conus_elasticus=560,
        cricotracheal=360,
        hyoepiglottic=130,
        thyrohyoid_membrane=620,
        median_thyrohyoid=320,
        lateral_thyrohyoid_r=180,
        lateral_thyrohyoid_l=180,
    )
}
TARGETS["medium"] = {k: int(max(60, 0.55 * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(max(44, 0.27 * n)) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("vertebral_column", members=["larynx_cartilages", "skull"])
    fit(W)
    W.save(f"{WORK}/larynx.world")
    W.dump(f"{WORK}/larynx_fit.pkl")
