"""Knee and upper tibiofibular joint. All numbers in mm, app coordinates (x towards the midline is less negative, y up, z front)."""

from world import *
from implicit import query
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates, gaussian_filter1d as gf
from scipy.interpolate import CubicSpline
from scipy.spatial import ConvexHull
import trimesh

FEM = "room:femur_r|cart.femoral_condyles_r"
TIB = "room:tibia_r|cart.tibial_plateau_r"
BONES = "bone:femur_r+tibia_r+patella_r+fibula_r"
ROOM_ = "room:femur_r+tibia_r+patella_r|cart.femoral_condyles_r+cart.tibial_plateau_r+cart.patella_r"
ROOM2 = "room:femur_r+tibia_r+fibula_r|cart.femoral_condyles_r+cart.tibial_plateau_r+cart.fibular_facet_of_tibia_r+cart.head_of_fibula_r"


def loft(v, f, ax, ts, m=28):
    """solid through the convex outlines of a part's cross-sections"""
    R = []
    T = trimesh.Trimesh(v, f, process=False)
    n = np.zeros(3)
    n[ax] = 1
    o = [i for i in range(3) if i != ax]
    for s in ts:
        L = trimesh.intersections.mesh_plane(T, n, n * s).reshape(-1, 3)[:, o]
        h = L[ConvexHull(L).vertices]
        h = np.vstack([h, h[:1]])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
        w = np.linspace(0, d[-1], 400)
        D = np.column_stack([np.interp(w, d, h[:, i]) for i in (0, 1)])
        c = (h.max(0) + h.min(0)) / 2
        a = np.arctan2(*(D - c).T[::-1])
        th = np.linspace(-np.pi, np.pi, m, endpoint=False)
        i = np.abs((a[None] - th[:, None] + np.pi) % (2 * np.pi) - np.pi).argmin(1)
        r = np.zeros((m, 3))
        r[:, ax] = s
        r[:, o] = D[i]
        R.append(r)
    R = np.array(R)
    k = len(R)
    V = np.vstack([R.reshape(-1, 3), R[:1].mean(1), R[-1:].mean(1)])
    return V, _tube(k, m, V)


def _tube(k, m, V):
    F = []
    for i in range(k - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            F += [[a, b, b + m], [a, b + m, a + m]]
    for j in range(m):
        F += [[k * m, (j + 1) % m, j], [k * m + 1, (k - 1) * m + j, (k - 1) * m + (j + 1) % m]]
    F = np.array(F)
    return F if np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() > 0 else F[:, ::-1]


def menisci(W):
    """They fill the free space between the femur's and the tibia's cartilage. The medial one's front horn comes forward to the front
    edge of the plateau (it lay in the contact of femur and tibia, inside both). The transverse ligament becomes a solid cord (the
    source is a hollow gutter)."""
    fem, tib = W.solid(FEM), W.solid(TIB)
    g = source("lower_limb")
    for k in ("medial_meniscus_r", "lateral_meniscus_r", "transverse_knee_r"):
        v, f = refine(*g(k), 1.5)
        v = v.copy()
        if k[0] == "m":
            w0 = ss((v[:, 2] + 32) / 14)
            v[:, 2] += 5.0 * w0
            v[:, 1] -= 1.6 * w0 * ss((-56 - v[:, 0]) / 7)
        if k[0] == "t":
            v, f = loft(v, f, 0, np.linspace(v[:, 0].min() + 0.4, v[:, 0].max() - 0.4, 30))
            v[:, 2] += 2.5 * ss((v[:, 0] + 85) / 20)
        G = Grid(v.min(0) - 2, v.max(0) + 2, 0.4 if k[0] != "t" else 0.3)
        d = G.sd(Solid([(v, f)]))
        a = G.sd(fem)
        b = G.sd(tib)
        F = np.maximum.reduce([d - (0.6 if k[0] != "t" else 0), 0.12 - a, 0.12 - b])
        if k[0] != "t":
            F = np.maximum(F, 0.6 * (1.0 - (a + b)))
        v, f = G.mesh(F, blur=0.45, minvol=20)
        W.shape(k, *simp(v, f, 9000), on=[(FEM, 0.06), (TIB, 0.06)])
        W.say(k, G.vol[:1])


def _band(W, k, x0, z0, t0, t1):
    """height of the meniscus's outer wall round its rim > distance (mm) inside the window in which it shows (positive = outside it)"""
    w = W.parts[k]["V"]
    a = np.degrees(np.arctan2(w[:, 2] - z0, w[:, 0] - x0))
    r = np.hypot(w[:, 0] - x0, w[:, 2] - z0)
    T = np.arange(-180, 180, 3.0)
    lo, hi, R = [], [], []
    for q in T:
        m = np.abs((a - q + 180) % 360 - 180) < 4.0
        if m.sum() < 15:
            lo.append(np.nan)
            hi.append(np.nan)
            R.append(np.nan)
            continue
        rm = r[m].max()
        s = m & (r > rm - 1.0)
        lo.append(w[s, 1].min())
        hi.append(w[s, 1].max())
        R.append(rm)
    lo, hi, R = map(np.array, (lo, hi, R))
    ok = ~np.isnan(lo)
    lo, hi, R = [gf(np.interp(T, T[ok], x[ok]), 2.5, mode="wrap") for x in (lo, hi, R)]

    def phi(p):
        a = np.degrees(np.arctan2(p[:, 2] - z0, p[:, 0] - x0))
        y0, y1, rr = [np.interp(a, T, x) for x in (lo, hi, R)]
        r = np.hypot(p[:, 0] - x0, p[:, 2] - z0)
        s0 = ((a - t0 + 540) % 360 - 180) * np.pi / 180 * rr
        s1 = ((t1 - a + 540) % 360 - 180) * np.pi / 180 * rr
        q = np.minimum(np.minimum(p[:, 1] - (y0 + 0.8), (y1 - 0.1) - p[:, 1]), np.minimum(s0, s1))
        return -np.where(np.abs(r - rr) < 4.0, q, -9.0)

    return phi


def capsule(W):
    """Z-Anatomy's capsule ends on the menisci's upper and lower rims, so their outer wall shows in a band between the two. The skin
    runs on inside the meniscus across that band, and the band has smooth edges."""
    k = "knee_capsule_r"
    v, f = W.src(k)
    V, F = source("lower_limb")(k)
    i = cKDTree(v).query(V)[1]
    G = i[F]
    S = set(map(tuple, np.sort(f, 1)))
    b = border(v, f)
    l = connected_components(sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), (len(v), len(v))), directed=False)[1]
    on = np.zeros(len(v), bool)
    on[b.ravel()] = True
    old = Solid([source("lower_limb")(q) for q in ("medial_meniscus_r", "lateral_meniscus_r")])
    dm = old.sd(v)[0]
    loops = [q for q in np.unique(l[b[:, 0]]) if np.median(dm[l == q]) < 0.5]
    cap = np.array([tuple(sorted(t)) not in S and on[list(t)].all() and l[t[0]] == l[t[1]] == l[t[2]] and l[t[0]] in loops for t in G])
    f = np.vstack([f, G[cap]])
    v, f = refine(*weld(v, f), 1.3)
    d0 = old.sd(v)[0]
    w = (v[:, 0] > -77) * ss((v[:, 2] + 32) / 14) * (1 - ss((np.abs(d0) - 0.6) / 4.0))
    v = v.copy()
    v[:, 2] += 5.0 * w  # beside the front horn it goes with it
    pm = _band(W, "medial_meniscus_r", -60.0, -38.0, -108.0, 44.0)
    pl = _band(W, "lateral_meniscus_r", -93.0, -30.0, 120.0, 262.0 - 360)
    phi = lambda q: np.minimum(pm(q), pl(q))
    lo = lambda q: np.clip(phi(q) * 1.3, -1.0, 0.35)
    hi = lambda q: np.where(phi(q) < 0, np.clip(phi(q) * 1.3, -1.0, 0.35), 1e3)
    W.shape(
        "_menisci",
        *(lambda P: (np.vstack([p["V"] for p in P]), np.vstack([P[0]["F"], P[1]["F"] + len(P[0]["V"])])))(
            [W.parts[q] for q in ("medial_meniscus_r", "lateral_meniscus_r")]
        ),
    )
    W.order.remove("_menisci")
    W.skin(
        k,
        BONES,
        on=[
            (ROOM_, 0.3),
            ("part:medial_meniscus_r", lambda q: np.where(q[:, 0] > -77, lo(q), -1e3), lambda q: np.where(q[:, 0] > -77, hi(q), 1e3)),
            ("part:lateral_meniscus_r", lambda q: np.where(q[:, 0] <= -77, lo(q), -1e3), lambda q: np.where(q[:, 0] <= -77, hi(q), 1e3)),
        ],
        src=(v, f),
        L=1.3,
    )
    del W.parts["_menisci"]


def bands(W):
    M = [("part:medial_meniscus_r", 0.35), ("part:lateral_meniscus_r", 0.35)]
    on = [(ROOM2, 0.5)] + M
    g = lambda k, under, **kw: W.band(k, BONES, on, under, **kw)
    g("superior_tibiofibular_capsule_r", [], lay=1.2)
    g("anterior_fibular_head_r", ["superior_tibiofibular_capsule_r", "knee_capsule_r"])
    # its outer end ran on over the tip of the fibula, under the arcuate ligament and out again on the other side
    g(
        "posterior_fibular_head_r",
        ["superior_tibiofibular_capsule_r", "knee_capsule_r"],
        edit=lambda i, v, f: compact(v, f[v[f][..., 0].max(1) > -111.5]),
    )
    size = lambda B: np.argsort([np.ptp(x[0][:, 1]) + 30 * (x[0][:, 1].max() < 430) for x in B])
    size = lambda B: sorted(range(len(B)), key=lambda i: (B[i][0][:, 1].max() > 440 and B[i][0][:, 1].min() < 420, B[i][0][:, 1].max()))
    # the deep part's long tail lies inside the tibia under the superficial part: left out below the joint line
    g(
        "tibial_collateral_r",
        ["knee_capsule_r"],
        order=size,
        edit=lambda i, v, f: (
            cut(v, f, (0, 411, 0), (0, 1, 0))
            if v[:, 1].max() < 430
            else cut(v, f, (0, 451.2, 0), (0, -1, 0)) if v[:, 1].min() > 420 else (v, f)
        ),
    )
    g("arcuate_popliteal_r", ["knee_capsule_r", "superior_tibiofibular_capsule_r", "posterior_fibular_head_r"], lay=1.8)
    g("oblique_popliteal_r", ["knee_capsule_r", "arcuate_popliteal_r"])
    g(
        "fibular_collateral_r",
        ["knee_capsule_r", "superior_tibiofibular_capsule_r", "anterior_fibular_head_r", "posterior_fibular_head_r", "arcuate_popliteal_r"],
    )


def _ylow(W):
    pv, _ = refine(*W.mesh("patella_r"), 0.6)
    X = np.arange(-112, -56, 0.5)
    y = np.array([pv[np.abs(pv[:, 0] - x) < 0.5][:, 1].min() if (np.abs(pv[:, 0] - x) < 0.5).any() else np.nan for x in X])
    y = gf(np.where(np.isnan(y), 450.0, y), 2.0)
    return lambda x: np.interp(x, X, y)


def patellar(W):
    """Z-Anatomy's rectus femoris tendon below the kneecap, a little larger than the muscle's own copy, with a top that follows the
    kneecap's lower edge (it was cut flat at the tip)"""
    z = np.load(f"{WORK}/rf.npz")
    rf = compact(*weld(z["Rectus femoris muscle.r__v"], z["Rectus femoris muscle.r__f"].astype(np.int64)))
    yl = _ylow(W)
    G = Grid([-108, 366, -6], [-62, 441, 14], 0.4)
    p = G.P
    dz = 1.4 * np.clip((p[:, 1] - (yl(p[:, 0]) - 6.0)) / 6.0, 0, 1) ** 2
    q = p.copy()
    q[:, 2] -= dz
    d = query("sd", "rf", Solid([rf]), q)[0].reshape(G.n)
    cp = G.sd(Solid([W.mesh("cart.patella_r")]))
    y = p[:, 1].reshape(G.n)
    zz = p[:, 2].reshape(G.n)
    F = np.maximum.reduce(
        [
            d - 0.45,
            y - (yl(p[:, 0]).reshape(G.n) + 2.6),
            np.where(y > 422, 0.75 * ((-1.6 + (y - 422.0) * 0.55) + dz.reshape(G.n) * 0.5 - zz), -9.0),
            0.2 - cp,
        ]
    )
    v, f = G.mesh(F, blur=0.6, minvol=200)
    W.shape("patellar_r", *simp(v, f, 12000))
    W.say("patellar_r", G.vol[:1])


def retinacula(W):
    """Two sheets on a taut skin over bone, capsule and patellar ligament; their front edge laps over the rim of the kneecap and the
    edge of the patellar ligament, their back edge ends in front of the collateral ligament (medial) and under the iliotibial tract"""
    lo, hi, h = np.array([-126, 392, -46.0]), np.array([-26, 480, 24.0]), 0.8
    n = np.ceil((hi - lo) / h).astype(int) + 1
    pts = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * h for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    pl = W.parts["patellar_r"]
    E = np.minimum.reduce(
        [
            query("sd", k, S, pts)[0]
            for k, S in (
                ("b", W.solid(BONES)),
                ("c", Solid([(W.parts["knee_capsule_r"]["V"], W.parts["knee_capsule_r"]["F"])])),
                ("l", Solid([simp(pl["V"], pl["F"], 6000)])),
            )
        ]
    ).reshape(n)
    R = 11.0
    dist = ndi.distance_transform_edt(E < R, sampling=h)
    sk = ndi.gaussian_filter(np.minimum(np.where(E < R, R - dist, E), E).astype(np.float32), 1.2 / h)
    gs = np.stack(np.gradient(sk, h), 0)
    hug = ndi.gaussian_filter(E.astype(np.float32), 1.0 / h)
    gh = np.stack(np.gradient(hug, h), 0)
    mc = lambda F, c: map_coordinates(F, c, order=1, mode="nearest")

    def at(p, w=0.0):
        c = ((p - lo) / h).T
        return (1 - w) * mc(sk, c) + w * mc(hug, c)

    def grad(p, w=0.0):
        c = ((p - lo) / h).T
        g = np.stack([(1 - w) * mc(gs[i], c) + w * mc(gh[i], c) for i in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]

    def edge_x(side):
        Y = np.arange(396, 468, 0.5)
        o = [
            [(m[np.abs(m[:, 1] - y) < 0.5][:, 0] * side).max() if (np.abs(m[:, 1] - y) < 0.5).any() else -1e9 for y in Y]
            for m in (refine(*W.mesh("patella_r"), 0.8)[0], pl["V"])
        ]
        o = np.max(o, 0)
        ok = o > -1e8
        return Y, gf(np.interp(Y, Y[ok], o[ok]), 3.0) * side

    tv = W.parts["tibial_collateral_r"]["V"]
    yy = np.arange(396, 455, 1.0)
    fr = np.array([tv[np.abs(tv[:, 1] - a) < 1.2][:, 2].max() if (np.abs(tv[:, 1] - a) < 1.2).any() else np.nan for a in yy])
    ok = ~np.isnan(fr)
    fr = gf(np.interp(yy, yy[ok], fr[ok]), 2.0)
    SH = {
        "medial_patellar_retinaculum_r": (
            1,
            [(-36, 465, -30.0), (-34.5, 460, -30.0)]
            + [
                (x, a, np.interp(a, yy, fr) + 1.0)
                for x, a in ((-34.3, 452), (-35.5, 444), (-37, 436), (-38.5, 428), (-40.5, 420), (-42, 411.5))
            ],
        ),
        "lateral_patellar_retinaculum_r": (
            -1,
            [
                (-116, 463, -24),
                (-116.5, 455, -23.5),
                (-116, 446, -22.5),
                (-115, 437, -21),
                (-113.5, 428, -19),
                (-112, 419, -17),
                (-110, 411, -14.5),
            ],
        ),
    }
    for k, (side, back) in SH.items():
        m, nu = 44, 30
        a = np.array(back, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
        B = CubicSpline(d / d[-1], a)(np.linspace(0, 1, m))
        y = np.linspace(461.5, 407.0, m)
        Y, xe = edge_x(side)
        A = np.stack([np.interp(y, Y, xe) - side * (1.7 + 0.9 * ss((y - 426) / 10)), y, np.full(m, 22.0)], 1)
        for _ in range(200):
            A[:, 2] -= np.clip(at(A) - 0.8, -0.3, 0.3)
        w = ss((np.tile(np.linspace(0, 1, nu), m) - 0.5) / 0.4)
        u = np.linspace(0, 1, nu)[None, :, None]
        Q = A[:, None] * (1 - u) + B[:, None] * u
        shp = Q.shape
        for it in range(120):
            q = Q.reshape(-1, 3)
            q = q - grad(q, w) * np.clip(at(q, w) - 1.0, -1.0, 1.0)[:, None] * 0.8
            Q = q.reshape(shp)
            if it < 112:
                S_ = Q.copy()
                S_[1:-1, 1:-1] = 0.25 * (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:])
                S_[0, 1:-1] = 0.5 * (Q[0, :-2] + Q[0, 2:])
                S_[-1, 1:-1] = 0.5 * (Q[-1, :-2] + Q[-1, 2:])
                S_[1:-1, -1] = 0.5 * (Q[:-2, -1] + Q[2:, -1])
                Q = 0.4 * Q + 0.6 * S_
                Q[:, 0, :2] = A[:, :2]
                Q[:, 0, 2] = np.where(np.abs(Q[:, 0, 2] - A[:, 2]) < 1.5, Q[:, 0, 2], A[:, 2])
                Q[:, -1, 1:] = B[:, 1:]
        q = Q.reshape(-1, 3)
        N = grad(q, w)
        r, c = np.mgrid[: m - 1, : nu - 1]
        i = (r * nu + c).ravel()
        F = np.vstack([np.stack([i, i + 1, i + nu + 1], 1), np.stack([i, i + nu + 1, i + nu], 1)])
        nn = np.cross(q[F[:, 1]] - q[F[:, 0]], q[F[:, 2]] - q[F[:, 0]])
        F = F if (nn * N[F[:, 0]]).sum() > 0 else F[:, ::-1]
        W.sheet(k, q + N * 0.35, F, BONES, on=[(ROOM_, 0.5)], under=["knee_capsule_r", "patellar_r"], m=0.6, gap=0.4, thick=0.9)
        W.say(k)


def cruciates(W):
    """The anterior cruciate's source holds every face twice. The two meniscofemoral ligaments run between the posterior cruciate, the
    femur and (the posterior one) the bands of the capsule's back wall."""
    v, f = W.src("anterior_cruciate_r")
    _, i = np.unique(np.sort(f, 1), axis=0, return_index=True)
    f = f[np.sort(i)]
    W.shape("anterior_cruciate_r", *max(bodies_of(v, f), key=lambda x: len(x[1])))
    W.shape("posterior_cruciate_r", *W.src("posterior_cruciate_r"))
    pcl, acl, fem, tib, men = [
        W.solid(k) for k in ("part:posterior_cruciate_r", "part:anterior_cruciate_r", FEM, TIB, "part:lateral_meniscus_r")
    ]
    bez = lambda a, m, b, n=48: (lambda s, c: (1 - s) ** 2 * a + 2 * (1 - s) * s * c + s**2 * b)(
        np.linspace(0, 1, n)[:, None], 2 * m - 0.5 * (a + b)
    )
    for k, a, m, b, rr, flat, avoid, front in (
        (
            "posterior_meniscofemoral_r",
            (-84.5, 431.5, -45.0),
            (-73.8, 442.6, -47.8),
            (-62.8, 451.6, -46.6),
            1.7,
            0.75,
            [pcl, acl],
            W.tops("oblique_popliteal_r") + W.tops("arcuate_popliteal_r"),
        ),
        ("anterior_meniscofemoral_r", (-83.0, 432.0, -40.0), (-74.0, 439.0, -33.5), (-64.5, 445.0, -36.0), 1.3, 1.0, [pcl, acl], []),
    ):
        a, b = np.array(a), np.array(b)
        Ia, Ca = men.near(a[None])[1:]
        Ib, Cb = fem.near(b[None])[1:]
        a, b = Ca[0], Cb[0]
        p = bez(a, np.array(m), b)
        L0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        e = np.minimum(L0, L0[-1] - L0)
        for it in range(80):
            for S in avoid + [fem, tib, men]:
                s_, I, Cc = S.sd(p)
                N = (p - Cc) * np.sign(s_)[:, None]
                N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
                r = np.minimum(rr * (flat if S in avoid else 1) + 0.3, 0.2 + 0.8 * e if S in (fem, tib, men) else 9.0)
                q = s_ < r
                q[[0, -1]] = False
                p[q] += (N * (r - s_)[:, None])[q] * 0.7
            for S in front:
                H, lat, N = S.at(p)[:3]
                r = -(0.7 + rr * flat + 0.35)
                q = (H > r) & (H < 3) & (lat < 2.2)
                q[[0, -1]] = False
                p[q] += (N * (r - H)[:, None])[q] * 0.7
            p[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
        path = np.vstack([(a - men.fn[Ia[0]] * 1.2)[None], p, (b - fem.fn[Ib[0]] * 1.6)[None]])
        T = np.gradient(path, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        ax = np.array([0, 0, 1.0])
        nn = ax - T * (T @ ax)[:, None]
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        bb = np.cross(T, nn)
        K, seg = len(path), 16
        s = 0.8 + 0.2 * np.sin(np.linspace(0, np.pi, K))
        an = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        V = np.vstack(
            [q + np.outer(np.cos(an), ni * rr * flat * si) + np.outer(np.sin(an), bi * rr * si) for q, ni, bi, si in zip(path, nn, bb, s)]
            + [path[:1], path[-1:]]
        )
        W.shape(k, V, _tube(K, seg, V))
        W.say(
            k,
            "length",
            round(np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), 1),
            "crossings",
            {
                q: crossing(refine(V, _tube(K, seg, V), 0.6), (W.parts[q]["V"], W.parts[q]["F"]))[0]
                for q in ("posterior_cruciate_r", "anterior_cruciate_r", "oblique_popliteal_r", "arcuate_popliteal_r")
            },
        )


def fit(W):
    menisci(W)
    capsule(W)
    bands(W)
    patellar(W)
    retinacula(W)
    cruciates(W)


TARGETS = {
    "full": dict(
        knee_capsule_r=2300,
        medial_meniscus_r=700,
        lateral_meniscus_r=800,
        transverse_knee_r=300,
        superior_tibiofibular_capsule_r=600,
        anterior_fibular_head_r=220,
        posterior_fibular_head_r=240,
        tibial_collateral_r=900,
        arcuate_popliteal_r=1000,
        oblique_popliteal_r=520,
        fibular_collateral_r=160,
        patellar_r=900,
        medial_patellar_retinaculum_r=1000,
        lateral_patellar_retinaculum_r=1000,
        anterior_cruciate_r=788,
        posterior_cruciate_r=788,
        posterior_meniscofemoral_r=400,
        anterior_meniscofemoral_r=260,
    ),
    "medium": dict(
        knee_capsule_r=1300,
        medial_meniscus_r=340,
        lateral_meniscus_r=440,
        transverse_knee_r=160,
        superior_tibiofibular_capsule_r=320,
        anterior_fibular_head_r=120,
        posterior_fibular_head_r=150,
        tibial_collateral_r=520,
        arcuate_popliteal_r=540,
        oblique_popliteal_r=300,
        fibular_collateral_r=100,
        patellar_r=460,
        medial_patellar_retinaculum_r=600,
        lateral_patellar_retinaculum_r=560,
        anterior_cruciate_r=360,
        posterior_cruciate_r=360,
        posterior_meniscofemoral_r=180,
        anterior_meniscofemoral_r=120,
    ),
    "low": dict(
        knee_capsule_r=800,
        medial_meniscus_r=170,
        lateral_meniscus_r=200,
        transverse_knee_r=80,
        superior_tibiofibular_capsule_r=140,
        anterior_fibular_head_r=72,
        posterior_fibular_head_r=80,
        tibial_collateral_r=240,
        arcuate_popliteal_r=230,
        oblique_popliteal_r=150,
        fibular_collateral_r=64,
        patellar_r=200,
        medial_patellar_retinaculum_r=250,
        lateral_patellar_retinaculum_r=230,
        anterior_cruciate_r=170,
        posterior_cruciate_r=120,
        posterior_meniscofemoral_r=72,
        anterior_meniscofemoral_r=52,
    ),
}
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/knee.world")
    W.dump(f"{WORK}/knee_fit.pkl")
