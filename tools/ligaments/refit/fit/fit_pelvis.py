"""The pelvis: the ligaments at the sacroiliac joints in their layers, the two ligaments to the ischium, the membrane of the obturator foramen and the ligaments between sacrum and coccyx. (The pubic symphysis: fit_symphysis.py)"""

from world import *
import igl
from ruled import ruled
from span import spanned, along, plane_of, flat

HB = "bone:hip_bone_r+hip_bone_l+sacrum+coccyx+vertebra_l4+vertebra_l5"
CB = "bone:sacrum+coccyx+lig.sacrococcygeal"


def leaves(W, s):
    """the ligament behind the joint: the source has a side sheet that splits into two medial ones along a line. Gives the superficial sheet (side + upper leaf) and the deep one (lower leaf, carried on under the side sheet as far as the hip bone)"""
    v, f = W.src("posterior_sacroiliac_" + s)
    F, rim, a = faces_of(v, f)
    n, _ = fnormals(v, f)
    back = [q for q, A in F if (n[q][:, 2] * a[q]).sum() < 0]
    box = [np.abs(v[np.unique(f[q])][:, 0]).max() for q in back]
    o = np.argsort(box)[::-1]
    side, m1, m2 = back[o[0]], back[o[1]], back[o[2]]
    h, l, _ = Sheet(*compact(v, f[m1])).at(refine(*compact(v, f[m2]), 2.0)[0])[:3]
    up, low = (m2, m1) if np.median(h[l < 0.3]) > 0 else (m1, m2)
    J = cKDTree(v[np.intersect1d(np.unique(f[side]), np.unique(f[low]))])
    near = J.query(v[f[side]].mean(1))[0] < 9.0
    sup, dp = compact(v, f[np.r_[side, up]]), compact(v, f[np.r_[side[near], low]])
    sup, dp = closed_slits(*sup), closed_slits(*dp)
    sup = refine(*sup, 1.5)
    dp = refine(*dp, 1.5)
    # the deep leaf runs about 2 mm further to the middle than the upper one: the upper one is carried on to that edge (the crest of the sacrum), the deep one ends under it
    A, B = outline(*sup), outline(*dp)
    tb = cKDTree(dp[0][B])
    med = lambda p, x=29.0: (np.abs(p[:, 0]) < x) & (p[:, 1] < 945)
    b = border(*sup)
    q = np.zeros(len(sup[0]), bool)
    q[A] = True
    d, i = tb.query(sup[0])
    q &= med(sup[0]) & (d < 5.0) & (d > 0.3)
    w_ = np.clip((29 - np.abs(sup[0][:, 0])) / 9.0, 0, 1)
    w_ = (w_ * w_ * (3 - 2 * w_))[:, None]
    T = sup[0] + w_ * (dp[0][B][i] - sup[0])
    new = np.full(len(q), -1)
    new[q] = len(q) + np.arange(q.sum())
    X = []
    for a_, c in b:
        if q[a_] and q[c]:
            X += [[c, a_, new[a_]], [c, new[a_], new[c]]]
    # which points of the deep leaf lie beyond the upper one's outline: their nearest place on it (its holes closed) is on that outline
    V, F = filled(*sup)
    E = max(loops(*sup), key=lambda e: np.linalg.norm(sup[0][e[:, 0]] - sup[0][e[:, 1]], axis=1).sum())
    O = cKDTree(np.vstack([sup[0][E[:, 0]] * (1 - t) + sup[0][E[:, 1]] * t for t in np.arange(0, 1, 0.04)]))
    V, F = np.ascontiguousarray(V), np.ascontiguousarray(F).astype(np.int64)
    tr = igl.AABB()
    tr.init(V, F)
    D, _i, C = tr.squared_distance(V, F, np.ascontiguousarray(dp[0]))
    beyond = O.query(C)[0] < 0.06
    g = np.where(med(dp[0], 36.0) & (D < 25), np.where(beyond, -1.0, 1.0) * O.query(dp[0])[0] - 1.6, 5.0)
    sup = weld(np.vstack([sup[0], T[q]]), np.vstack([sup[1], np.array(X, np.int64).reshape(-1, 3)]), 1e-3)
    print("   strip", len(X), "cut from the deep leaf", int((g < 0).sum()))
    return compact(*sup), isocut(*dp, g)


def loops(v, f):
    b = border(v, f)
    l = connected_components(sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), (len(v), len(v))), directed=False)[1]
    return [b[l[b[:, 0]] == c] for c in np.unique(l[b[:, 0]])]


def outline(v, f):
    """the points of the longest edge"""
    return np.unique(max(loops(v, f), key=lambda e: np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).sum()))


def filled(v, f):
    """without its holes (all edges but the longest one closed by a fan)"""
    L = loops(v, f)
    k = int(np.argmax([np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).sum() for e in L]))
    V, F = [v], [f]
    n = len(v)
    for i, e in enumerate(L):
        if i != k:
            V.append(v[np.unique(e)].mean(0)[None])
            F.append(np.c_[e[:, 1], e[:, 0], np.full(len(e), n)])
            n += 1
    return np.vstack(V), np.vstack(F)


def closed_slits(v, f):
    """holes of up to four sides are filled"""
    out = [f]
    for e in loops(v, f):
        if len(e) <= 4:
            nx = {int(a): int(c) for a, c in e}
            a = int(e[0, 0])
            p = [a]
            while nx.get(p[-1], a) != a and len(p) < 6:
                p.append(nx[p[-1]])
            out.append(np.array([[p[0], p[i + 1], p[i]] for i in range(1, len(p) - 1)], np.int64).reshape(-1, 3))
    return v, np.vstack(out)


def near_edge(W, v, f, base, at=0.75, slope=0.35, free=1.6):
    """like low_edge, but where the source's edge spans a hollow (further than `free` from the bone) it goes on spanning it"""
    r, g = refine(*weld(v, f), 1.0)
    b = np.unique(border(r, g))
    t = cKDTree(r[b])
    d = W.solid(base).sd(r[b])[0]
    x = np.maximum(0, d - free)
    q = t.query(r[b], k=9)[1]
    x = x[q].mean(1)
    return lambda p: (lambda D, i: at + slope * D + 1.6 * x[i])(*t.query(p))


def into(W, v, f, base, deep=1.4, reach=1.6):
    """a sheet spread between bones: its rims are carried on into them"""
    return skirt(*refine(*weld(v, f), 1.2), W.solid(base), deep=deep, reach=reach)


def ring_of(v, f):
    """the longest edge of an open sheet as its points in order"""
    e = max(loops(v, f), key=lambda e: np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).sum())
    nb = {}
    for a, c in e:
        nb.setdefault(int(a), []).append(int(c))
        nb.setdefault(int(c), []).append(int(a))
    ring = [int(e[0, 0])]
    while len(ring) <= len(e):
        nx = [q for q in nb[ring[-1]] if len(ring) == 1 or q != ring[-2]]
        if not nx or nx[0] == ring[0]:
            break
        ring.append(nx[0])
    return ring


def to_coccyx(W, v, f, far=None, back=0.0, short=0.0, step=1.2):
    """One of the two ligaments to the ischium (the left one's outer face), carried on from the tip of the sacrum, where the source's sheet ends,
    down the side of the joint and of the coccyx to the tip of its transverse process: both are attached to the coccyx too (their cards name it).
    far None: the new lower edge runs straight from that tip to the bone at the far end of the old lower edge (the fibres to the ischial spine);
    far (mm): it meets the old lower edge that far from the old corner, in an arc that runs on in the old edge's direction.
    back: how far behind the bones' side edge the new attachment lies (the ligament to the tuberosity is the one behind).
    short: the new attachment ends that far (mm) before the tip (the ligament to the tuberosity holds the upper coccyx only; the tip is left to the
    ligament in front and to the small one between sacrum and coccyx)."""
    v, f = refine(*weld(v, f), step)
    ring = ring_of(v, f)
    P = v[ring]
    n = len(ring)
    i0 = int(np.argmin(np.abs(P[:, 0]) + 0.3 * P[:, 1]))  # the old lower inner corner
    dB = W.solid(HB).sd(P)[0]
    way = 1 if dB[np.arange(i0 + 3, i0 + 9) % n].mean() > dB[np.arange(i0 - 8, i0 - 2) % n].mean() else -1  # (along the free lower edge)
    ch, l, seen = [i0], 0.0, False
    while len(ch) < n:
        k = (ch[-1] + way) % n
        l += np.linalg.norm(P[k] - P[ch[-1]])
        ch.append(k)
        seen |= dB[k] > 3.0
        if (far is not None and l >= far) or (far is None and seen and dB[k] < 2.5):
            break
    C = P[ch]
    corner, R = C[0], C[-1]
    # the side edge of sacrum, disc and coccyx from the corner's height down to the tip of the coccyx's transverse process
    X = []
    for k in ("sacrum", "lig.sacrococcygeal", "coccyx"):
        q, g = W.mesh(k)
        I, bw = samples(q, g, 0.5)
        X.append(np.einsum("ij,ijk->ik", bw, q[g[I]]))
    X = np.vstack(X)
    X = X[X[:, 0] > 0]
    cx = W.mesh("coccyx")[0]
    T = cx[np.argmax(cx[:, 0])]
    ys = np.linspace(corner[1], T[1], max(4, int(np.ceil((corner[1] - T[1]) / 0.6)) + 1))
    E = np.array([(lambda q: q[np.argmax(q[:, 0])])(X[np.abs(X[:, 1] - y) < 0.5]) for y in ys])
    for _ in range(3):
        E[1:-1] = (E[:-2] + 2 * E[1:-1] + E[2:]) / 4
    E[-1] = T
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]
    if short:
        m = int(np.searchsorted(t, t[-1] - short))
        E = np.vstack([E[:m], [np.interp(t[-1] - short, t, E[:, i]) for i in range(3)]])
        t = np.r_[t[:m], t[-1] - short]
    w_ = np.clip(1 - t / 4.0, 0, 1)
    w_ = w_ * w_ * (3 - 2 * w_)
    E = (
        E + w_[:, None] * (corner - E[0]) + np.outer(1 - w_, (0.0, 0.0, -back))
    )  # (it leaves the old corner where that lies and reaches the edge within 4 mm)
    base = along(E, step)
    T = base[-1]
    # the new part is drawn in the mean plane of the old lower edge and the new attachment; its heights over that plane come afterwards
    pl = plane_of(np.vstack([C, base]))
    C2, T2 = flat(C, pl)[0], flat(base, pl)[0][-1]
    if far is None:
        K, new = len(ch) - 1, along(np.array([C2[-1], T2]), step)
    else:
        # an arc through the tip that touches the old edge at R: there it has the old edge's direction (taken over 5 mm to both sides)
        sr = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[(ch[-1] + way * np.arange(40)) % n], axis=0), axis=1))]
        fw = flat(P[[(ch[-1] + way * int(np.searchsorted(sr, 5.0))) % n]], pl)[0][0]
        sb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[::-1], axis=0), axis=1))]
        bk = C2[::-1][min(int(np.searchsorted(sb, 5.0)), len(C) - 1)]
        g = (fw - bk) / np.linalg.norm(fw - bk)
        d = T2 - C2[-1]
        nn = d - g * (d @ g)
        nn /= np.linalg.norm(nn)
        rho = (d @ d) / (2 * (d @ nn))
        c = C2[-1] + rho * nn
        th = np.arctan2((T2 - c) @ -g, (T2 - c) @ -nn)
        A = np.array(
            [c + rho * (np.cos(x) * -nn + np.sin(x) * -g) for x in np.linspace(0, th, max(8, int(rho * th / 0.2)))]
        )  # from R to the tip
        # (the last stretch of the old edge before R runs so close to the arc that nothing fits between: the new part ends where they part)
        dist = np.array([np.linalg.norm(A - p, axis=1).min() for p in C2])
        K = int(np.nonzero(dist > 0.35)[0].max()) + 1
        new = along(np.vstack([C2[K], A[np.linalg.norm(A - C2[K], axis=1).argmin() + 1 :]]), step)
    # the new lower edge finds its own height (it is free); the part leaves the old sheet without a crease and is held on the new attachment
    new = pl[0] + np.outer(new[:, 0], pl[1]) + np.outer(new[:, 1], pl[2])
    num = [ring[k] for k in ch[: K + 1]]
    V, F = spanned(
        np.vstack([C[: K + 1], new[1:-1], base[::-1][:-1]]), step, plane=pl, free=range(K + 1, K + len(new) - 1), sheet=(v, f, num)
    )
    ix = np.r_[num, len(v) + np.arange(len(V) - K - 1)]
    F = ix[F]
    # (turned like the sheet: the two triangles at the first piece of the old edge, the old one and the new one, name its two points in opposite orders)
    a_, b_ = ring[ch[0]], ring[ch[1]]
    order = lambda T3: next(bool(x[(list(x).index(a_) + 1) % 3] == b_) for x in T3 if a_ in x and b_ in x)
    if order(f) == order(F):
        F = F[:, ::-1]
    W.say(
        "to the coccyx: old edge points",
        K + 1,
        "new points",
        len(V) - K - 1,
        "triangles",
        len(F),
        "meets the old edge at",
        C[K].round(1),
        "tip",
        T.round(1),
    )
    return np.vstack([v, V[K + 1 :]]), np.vstack([f, F])


def to_ischium(W, k, s, S, far, back=0.0, short=0.0):
    """the outer face of one of the two big ligaments to the ischium, carried on to the coccyx. The right one is the left one mirrored: the source's right ones stand up to 5 mm off the sacrum, the left ones lie on it, and the bones are mirror images"""
    v, f = to_coccyx(W, *outer_face(*W.src(k + "_l"), S, (0, 0, -1))[0], far, back, short)
    return (v, f) if s == "l" else (v * (-1.0, 1.0, 1.0), f[:, ::-1])


# the iliolumbar ligament's fibres in the source: rows of points across each of its two bands, from the iliac crest to the transverse process of L4 and of L5
FIBRES = [[(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), (13, 12, 11, 10)], [(0, 1, 3), (2, 4, 6), (5, 7, 8), (9, 10, 11), (12, 13, 14)]]


def iliolumbar(W, s, S):
    """its two bands as smooth sheets of fibres, both ends running into the bones"""
    Q = []
    for ref, rows, q in zip(bodies_of(*W.src("iliolumbar_r")), FIBRES, bodies_of(*W.src("iliolumbar_" + s))):
        r = outer_face(*ref, S)[0][0]
        o, g = outer_face(*q, S)[0]
        d, i = cKDTree(o).query(r * (-1, 1, 1) if s == "l" else r)
        assert d.max() < 0.3
        v, f = ruled([o[i[list(k)]] for k in rows], 1.1, (S, 1.0, 5.0, 0.35))
        n = fnormals(v, f)[0]
        m = fnormals(o, g)[0][cKDTree(o[g].mean(1)).query(v[f].mean(1))[1]]
        Q.append((v, f if (n * m).sum(1).mean() > 0 else f[:, ::-1]))
    return Q


def fit(W):
    W.solid(HB)
    W.say("bones ready")
    S = W.solid(HB)
    inb = lambda p: S.sd(p)[0] < -0.3
    for s in "rl":
        a = W.outer("anterior_sacroiliac_" + s, HB)
        W.band(
            "anterior_sacroiliac_" + s,
            HB,
            on=[(HB, 0.45, near_edge(W, *a, HB))],
            src=a,
            faces=lambda v, f: [a],
            m=0.45,
            thick=0.9,
            L=1.4,
            rho=2.8,
            lay=2.0,
            short=0,
            soft=1.0,
            relax=8,
            n=50,
        )
        a = refine(*outer_face(*W.src("interosseous_sacroiliac_" + s), S, (0, 0, -1))[0], 1.0)
        a = isocut(*a, 965.2 - a[0][:, 1])
        a = into(W, *a, HB)
        W.band(
            "interosseous_sacroiliac_" + s,
            HB,
            src=a,
            faces=lambda v, f: [a],
            m=0.4,
            thick=0.9,
            L=1.2,
            rho=2.4,
            lay=9.0,
            short=0,
            soft=0.0,
            sink=inb,
            relax=10,
            n=50,
        )
        sup, dp = leaves(W, s)
        W.say("leaves", len(sup[1]), len(dp[1]))
        W.band(
            "posterior_sacroiliac_" + s,
            HB,
            under=["interosseous_sacroiliac_" + s],
            src=sup,
            faces=lambda v, f: [dp, sup],
            m=0.45,
            thick=0.8,
            L=1.4,
            rho=2.8,
            lay=3.0,
            short=0,
            soft=0.8,
            relax=8,
            n=60,
        )
        Q = iliolumbar(W, s, S)
        W.band(
            "iliolumbar_" + s,
            HB,
            src=Q[0],
            faces=lambda v, f: Q,
            m=0.45,
            thick=1.2,
            L=1.2,
            rho=2.4,
            lay=9.0,
            short=0,
            soft=0.0,
            sink=inb,
            n=50,
            relax=6,
        )
        a = to_ischium(W, "sacrospinous", s, S, None)
        W.band("sacrospinous_" + s, HB, src=a, faces=lambda v, f: [a], m=0.45, thick=1.3, L=1.2, rho=2.4, lay=1.2, soft=0.8)
        b = to_ischium(W, "sacrotuberous", s, S, 30.0, 1.8, 5.0)
        W.band(
            "sacrotuberous_" + s,
            HB,
            under=["sacrospinous_" + s, "posterior_sacroiliac_" + s],
            src=b,
            faces=lambda v, f: [b],
            m=0.45,
            thick=1.5,
            L=1.2,
            rho=2.4,
            lay=1.5,
            soft=0.8,
            gap=1.6,
        )  # (it hangs free: its front face stays behind the sacrospinous ligament)
        o = W.outer("obturator_membrane_" + s, HB)
        o = into(W, *o, HB)
        W.band(
            "obturator_membrane_" + s,
            HB,
            src=o,
            faces=lambda v, f: [o],
            m=0.4,
            thick=0.8,
            L=1.2,
            rho=2.4,
            lay=9.0,
            short=0,
            soft=0.0,
            sink=inb,
            relax=10,
            n=50,
        )
        W.band("intercornual_" + s, CB, m=0.45, thick=0.9, L=0.9, rho=1.8, lay=2.5, short=0, soft=0.6, up=(0, 0, -1))
        # (at the edge of sacrum and coccyx, behind the ligament to the ischial tuberosity, which covers the gap between the two bones from the front)
        W.band(
            "lateral_sacrococcygeal_" + s,
            CB,
            under=["sacrotuberous_" + s],
            m=0.45,
            thick=1.1,
            L=0.9,
            rho=1.8,
            lay=2.5,
            short=0,
            soft=0.6,
            up=(0, 0, -1),
        )
    # between sacrum and coccyx in the midline (shaped on these bones: tools/ligaments/sacrococcygeal.py): in front; behind, the deep one on the bodies and the superficial one over the end of the canal
    for k, up, th, un in (
        ("anterior_sacrococcygeal", (0, 0, 1), 0.9, []),
        ("deep_posterior_sacrococcygeal", (0, 0, -1), 0.8, []),
        ("superficial_posterior_sacrococcygeal", (0, 0, -1), 0.9, ["deep_posterior_sacrococcygeal"]),
    ):
        W.band(k, CB, under=un, m=0.45, thick=th, L=0.9, rho=1.8, lay=2.5, short=0, soft=0.5, up=up)


P2 = lambda k, n_: {f"{k}_{s}": n_ for s in "rl"}


def goal(x):
    return {
        **P2("anterior_sacroiliac", 560 * x),
        **P2("interosseous_sacroiliac", 260 * x),
        **P2("posterior_sacroiliac", 2600 * x),
        **P2("iliolumbar", 260 * x),
        **P2("sacrospinous", 360 * x),
        **P2("sacrotuberous", 560 * x),
        **P2("obturator_membrane", 560 * x),
        **P2("intercornual", 90 * x),
        **P2("lateral_sacrococcygeal", 120 * x),
        "anterior_sacrococcygeal": 140 * x,
        "deep_posterior_sacrococcygeal": 110 * x,
        "superficial_posterior_sacrococcygeal": 220 * x,
    }


TARGETS = {"full": goal(1.0), "medium": goal(0.58), "low": {**goal(0.27), **P2("posterior_sacroiliac", 900)}}
if __name__ == "__main__":
    W = World("pelvis", members=["pelvis", "vertebral_column", "pelvis_ligaments"])
    fit(W)
    W.save(f"{WORK}/pelvis.world")
    W.dump(f"{WORK}/pelvis_fit.pkl")
