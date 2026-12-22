"""The pelvis: the ligaments at the sacroiliac joints in their layers, the two ligaments to the ischium, the membrane of the obturator foramen, the ligaments of the pubic symphysis and of the coccyx."""

from world import *
import igl
from fit_spine import low_edge
from ruled import ruled

HB = "bone:hip_bone_r+hip_bone_l+sacrum+coccyx+vertebra_l4+vertebra_l5"
PB = "bone:hip_bone_r+hip_bone_l+lig.interpubic_disc"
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
        a = outer_face(*W.src("sacrospinous_" + s), S, (0, 0, -1))[0]
        W.band("sacrospinous_" + s, HB, src=a, faces=lambda v, f: [a], m=0.45, thick=1.3, L=1.2, rho=2.4, lay=1.2, soft=0.8)
        b = outer_face(*W.src("sacrotuberous_" + s), S, (0, 0, -1))[0]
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
    for k, up in (("superior_pubic", (0, 1, 0)), ("inferior_pubic", (0, -1, 0))):
        a = outer_face(*W.src(k), W.solid(PB), up)[0]
        W.band(
            k,
            PB,
            on=[(PB, 0.45, low_edge(*a, 0.8, 0.6))],
            src=a,
            faces=lambda v, f: [a],
            m=0.45,
            thick=1.0,
            L=1.0,
            rho=2.2,
            lay=3.0,
            short=0,
            soft=0.8,
            n=60,
        )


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
        "superior_pubic": 170 * x,
        "inferior_pubic": 170 * x,
    }


TARGETS = {"full": goal(1.0), "medium": goal(0.58), "low": {**goal(0.27), **P2("posterior_sacroiliac", 900)}}
if __name__ == "__main__":
    W = World("pelvis", members=["pelvis", "vertebral_column", "pelvis_ligaments"])
    fit(W)
    W.save(f"{WORK}/pelvis.world")
    W.dump(f"{WORK}/pelvis_fit.pkl")
