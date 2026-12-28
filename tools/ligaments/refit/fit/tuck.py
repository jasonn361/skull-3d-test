"""tuck.py REGION LEVEL joint,joint [--dry] : ligaments give way under the muscles and tendons that lie on them.
With the muscles on, small patches of a ligament came through a tendon that lies on it. Each region is looked at from 26 sides; where a patch of a ligament stands inside the surface of a muscle, without a step between the two, the ligament and all that lies under it is pressed a little nearer to the bone there, in proportion, so that the layers keep their order. Menisci, discs and cords stay.
"""

import sys, os, collections, itertools, pickle
from paths import WORK
import numpy as np, geo, igl, scipy.ndimage as nd
from eng import Solid, fnormals, edges
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

REG = {
    "lower_limb": (["lower_limb", "pelvis"], ["lower_limb_muscles", "pelvic_muscles"], ["pelvis_ligaments"]),
    "upper_limb": (["upper_limb", "thorax"], ["upper_limb_muscles", "thorax_muscles", "back_muscles"], ["thorax_ligaments"]),
    "vertebral_column": (
        ["vertebral_column", "skull", "thorax", "pelvis"],
        ["back_muscles", "neck_muscles", "thorax_muscles", "pelvic_muscles", "lower_limb_muscles"],
        ["thorax_ligaments", "pelvis_ligaments"],
    ),
    "thorax": (["thorax", "vertebral_column"], ["thorax_muscles", "back_muscles", "neck_muscles"], ["vertebral_column_ligaments"]),
    "pelvis": (
        ["pelvis", "vertebral_column"],
        ["pelvic_muscles", "back_muscles", "lower_limb_muscles", "thorax_muscles"],
        ["vertebral_column_ligaments"],
    ),
    "skull": (["skull", "vertebral_column"], ["head_muscles", "neck_muscles"], ["larynx_ligaments"]),
}
from paths import SOURCE as LIVE, MUSCLES as MUSC, REPO as NEW, ROOM, CARTILAGES

SH = NEW + "/tools/ligaments/refit/shapes/%s.npz"
W_, PATCH, HIDE = 600, 60.0, 0.3
MOST = {"full": 1.5, "medium": 1.5, "low": 2.2}
LOW = {"full": 0.2, "medium": 0.3, "low": 0.45}
DIP = {"full": 0.35, "medium": 0.5, "low": 0.9}
STAY = {
    "supraspinous",
    "nuchal",
    "interspinous",
}  # pixels a side; mm2: a larger area is the ligament itself; mm: how deep under the tendon's face it ends; never moved further; it may take this much of the room of the joint cartilage to come; never nearer to the bone; the muscles of both sides end on these


def load(rs, lv, root):
    P = {}
    for r in rs:
        try:
            for k, x in geo.region(r, lv, root).items():
                P.setdefault(k, geo.weld(*x))
        except AssertionError:
            pass
    return P


def shapes(region, lv):
    S = np.load(SH % region)
    ids = sorted(k[len(lv) + 1 : -3] for k in S.files if k.startswith(lv + "/") and k.endswith("__v"))
    return {i: (S[f"{lv}/{i}__v"].astype(float) * 1000, S[f"{lv}/{i}__f"].astype(np.int64), S[f"{lv}/{i}__o"] > 0) for i in ids}


def balls(joints, lv, now=None):
    """now: {part: (points, ..)}, where the parts lie now, if that is no longer as in the joint's file"""
    out = []
    for j in joints:
        F = pickle.load(open(f"{WORK}/{j}_{lv}.pkl", "rb"))
        if now:
            F = {k: now[k] for k in ("lig." + x.replace("lig.", "") for x in F) if k in now}
        V = np.vstack([np.asarray(x[0]) for x in F.values()])
        lo, hi = V.min(0), V.max(0)
        a = int(np.argmax(hi - lo))
        n = max(1, int(np.ceil((hi - lo)[a] / 75)))
        b = np.linspace(lo[a], hi[a], n + 1)
        for i in range(n):
            q = V[(V[:, a] >= b[i] - 1) & (V[:, a] <= b[i + 1] + 1)]
            if len(q) > 20:
                c = (q.min(0) + q.max(0)) / 2
                out.append((c, float(np.clip(np.linalg.norm((q.max(0) - q.min(0)) / 2) * 1.02, 22, 70))))
    return out


DIR = np.array([d for d in itertools.product((-1, 0, 1), repeat=3) if any(d)], float)


def look(P, kind, B, dirs=DIR):
    """patches of a ligament (kind 1) inside the surface of a muscle (kind 2): their points, area, and the nearest point of the muscle round the patch"""
    ks = list(P)
    T = np.vstack([P[k][0][P[k][1]] for k in ks])
    own = np.concatenate([np.full(len(P[k][1]), i) for i, k in enumerate(ks)])
    kd = np.array([kind[k] for k in ks] + [0])
    out = []
    for c, r in B:
        q = (np.abs(T.mean(1) - c) < r * 2.4).all(1)
        t_, o_ = T[q].astype(np.float32), own[q]
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, t_)
        s = 2 * r / W_
        for d in dirs:
            d = d / np.linalg.norm(d)
            up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
            x = np.cross(up, d)
            x /= np.linalg.norm(x)
            y = np.cross(d, x)
            D = r / np.tan(np.radians(15))
            e = c + d * D
            u, w = np.meshgrid((np.arange(W_) - W_ / 2 + 0.5) * s, (W_ / 2 - np.arange(W_) - 0.5) * s)
            dr = (c + u[..., None] * x + w[..., None] * y - e).reshape(-1, 3)
            dr /= np.linalg.norm(dr, axis=1)[:, None]
            h = sc.run(np.tile(e, (W_ * W_, 1)).astype(np.float32), dr.astype(np.float32), output=1)
            p = h["primID"]
            I = np.where(p >= 0, o_[p], -1).reshape(W_, W_)
            K = kd[I]
            m = K == 1
            lb, n = nd.label(m)
            if not n:
                continue
            X = (e + dr * h["tfar"][:, None]).reshape(W_, W_, 3)
            a = nd.sum(m, lb, range(1, n + 1)) * s * s
            ob = nd.find_objects(lb)
            for z in np.nonzero((a < PATCH) & (a > 0.04))[0]:
                sl = tuple(slice(max(g.start - 3, 0), g.stop + 3) for g in ob[z])
                g = lb[sl] == z + 1
                ring = nd.binary_dilation(g, iterations=2) & ~g
                mu = ring & (K[sl] == 2)
                if mu.sum() < 0.9 * ring.sum():
                    continue
                A, R = X[sl][g], X[sl][mu]
                t = cKDTree(R)
                if np.median(cKDTree(A).query(R)[0]) > 1.2:
                    continue
                k = np.linspace(0, len(A) - 1, min(len(A), 60)).astype(int)
                out.append((a[z], ks[np.bincount(I[sl][g]).argmax()], ks[np.bincount(I[sl][mu]).argmax()], A[k], R[t.query(A[k])[1]]))
    return out


def tell(o):
    c = collections.Counter()
    [c.update({(x[1].replace("lig.", ""), x[2].replace("muscle.", "")): x[0]}) for x in o]
    return f"{sum(c.values()):.0f} mm2", [(a, b, round(x, 1)) for (a, b), x in c.most_common(6)]


N4 = 4
BAR = np.array([(i / N4, j / N4, (N4 - i - j) / N4) for i in range(N4 + 1) for j in range(N4 + 1 - i)])
FACE = {
    "full": 0.05,
    "medium": 0.05,
    "low": 0.07,
}  # samples of a triangle; mm: this much of the outer face stays over the bone between its points


def below(N, bone):
    """{part: the parts that lie under it}, the deepest first: of two outer faces over the same places of the bone the nearer one is the deeper"""
    X = {}
    for k, (v, f, top) in N.items():
        f = f[top[f].all(1)]
        p = np.vstack([v[top], v[f].mean(1)])
        h, _, c = bone.sd(p)
        q = h < 12
        X[k] = h[q], c[q], cKDTree(c[q]) if q.any() else None, float(np.median(h))
    D = {k: set() for k in N}
    for k, j in itertools.combinations(N, 2):
        a, b = X[k], X[j]
        if a[2] is None or b[2] is None or (a[1].min(0) > b[1].max(0) + 1).any() or (b[1].min(0) > a[1].max(0) + 1).any():
            continue
        d, i = b[2].query(a[1])
        q = d < 0.8
        x = float(np.median(a[0][q] - b[0][i[q]])) if q.sum() > 5 else a[3] - b[3]
        D[k].add(j) if x > 0 else D[j].add(k)
    out, rest = {}, sorted(N, key=lambda k: X[k][3])
    while rest:  # (a part comes after all that lie under it; where that goes round in a ring, the one with the fewest of them left)
        k = min(rest, key=lambda k: len(D[k] & set(rest)))
        out[k] = D[k]
        rest.remove(k)
    return out


def back(V, N, bone, low):
    """between its points the face of a part that was pressed down may cut through the bone, or through a deeper part: there its points go back a little. low: the other solids, which did not move, and the joint cartilage"""
    mv = {k: np.linalg.norm(V[k] - N[k][0], axis=1) for k in N}
    deeper = below(N, bone)
    left = 0
    bx = lambda v: (v.min(0) - 1, v.max(0) + 1)
    st = {k: (Solid([(x[0], x[1])]), *bx(x[0])) for k, x in low.items()}
    S0 = {}
    for k in deeper:  # (the deepest first)
        v0, f, top = N[k]
        if mv[k].max() <= 0.01:
            continue
        F = f[(mv[k][f] > 0.01).any(1) & top[f].all(1)]
        w = np.ones(len(v0))
        d = V[k] - v0
        if not len(F):
            continue
        P = lambda v: np.einsum("qj,fjk->fqk", BAR, v[F]).reshape(-1, 3)
        p0 = P(v0)
        h0 = bone.sd(p0)[0]
        lo, hi = bx(p0)
        O = []
        for j in deeper[k]:
            a, b = bx(N[j][0])
            if (a < hi).all() and (b > lo).all():
                if j not in S0:
                    S0[j] = Solid([(N[j][0], N[j][1])])
                O.append((S0[j].sd(p0)[0], Solid([(V[j], N[j][1])]) if mv[j].max() > 0.01 else S0[j]))
        O += [(s.sd(p0)[0], s) for s, a, b in st.values() if (a < hi).all() and (b > lo).all()]
        O = [(x, s) for x, s in O if (np.abs(x) < 4).any()]
        for _ in range(16):
            p = P(v0 + d * w[:, None])
            h = bone.sd(p)[0]
            bad = (h0 > 0.02) & (h < np.minimum(FACE[lv_], h0) - 0.01)
            for x, s in O:
                bad |= (x > 0.02) & (s.sd(p)[0] < np.minimum(0.03, x) - 0.01)
            if not bad.any():
                break
            w[np.unique(F[bad.reshape(len(F), -1).any(1)])] *= 0.75
        left += int(bad.sum())
        V[k] = v0 + d * w[:, None]
    return left


def tuck(region, lv, joints, rounds=None):
    global lv_
    lv_ = lv
    rounds = rounds or 5
    br, mr, lr = REG[region]
    Bn = load(br, lv, LIVE)
    M = load(mr, lv, MUSC)
    N = shapes(region, lv)
    OL = load(lr, lv, NEW)
    Bl = balls(joints, lv)
    LO = load([region + "_ligaments"] + (["larynx_ligaments"] if region == "vertebral_column" else []), lv, LIVE)
    K = f"{ROOM}/{region}_cartilage_wanted_{lv}.glb"
    K = {k: geo.weld(*x) for k, x in geo.glb(K).items()} if os.path.exists(K) else {}
    kind = {**{k: 3 for k in Bn}, **{k: 2 for k in M}, **{k: 1 for k in [*N, *LO, *OL]}}
    print(region, lv, joints, len(Bl), "balls; on live", *tell(look({**Bn, **M, **LO, **load(lr, lv, LIVE)}, kind, Bl)), flush=True)
    lo = np.min([c - r for c, r in Bl], 0) - 10
    hi = np.max([c + r for c, r in Bl], 0) + 10
    inb = lambda x: (x[0].max(0) > lo).all() and (x[0].min(0) < hi).all()
    bone = Solid([x for x in Bn.values() if inb(x)])
    cart = Solid([x for x in [*Bn.values(), *K.values()] if inb(x)]) if K else None
    sheets = load([region + "_joint_cartilages"], lv, CARTILAGES)  # (the joint cartilage as it is: a face that lies over it is not pressed into it, or the cartilage shows through)
    V = {k: x[0].copy() for k, x in N.items()}
    un = {k: x for k, x in load([region + "_ligaments"], lv, NEW).items() if k not in N}  # (parts that were not refitted)
    for it in range(rounds + 1):
        if it:
            n = back(V, N, bone, {k: x for k, x in {**OL, **un, **sheets}.items() if inb(x)})
            print("   points of a face still under the bone or a deeper part:", n)
        o = look({**Bn, **M, **OL, **un, **{k: (V[k], N[k][1]) for k in N}}, kind, Bl)
        print(f"   round {it}:", *tell(o), flush=True)
        o = [x for x in o if x[1] in N and not N[x[1]][2].all() and x[1][4:] not in STAY]
        z = sum(x[0] for x in o)
        if it == 0 or z < best[0] - 1:
            best = (z, {k: x.copy() for k, x in V.items()})
        if it == rounds or not o:
            break
        A = np.vstack([x[3] for x in o])
        R = np.vstack([x[4] for x in o])
        d, _, C = bone.sd(A)
        hr = bone.sd(R)[0]
        T = np.clip(np.minimum(hr, d) - HIDE, LOW[lv], None)
        T = np.maximum(T, d - MOST[lv])
        T = np.maximum(T, d - np.maximum(cart.sd(A)[0] + DIP[lv], 0)) if cart is not None else T
        q = (d > LOW[lv]) & (d < 9) & (T < d - 0.01)
        C, d, s, A = C[q], d[q], (T / np.maximum(d, 1e-6))[q], A[q]
        if not len(A):
            break
        tc = cKDTree(C)
        for k, (_v, f, top) in N.items():
            if top.all() or k[4:] in STAY:
                continue
            v = V[k]
            h, _, c = bone.sd(v)
            q = np.nonzero((h > 0.05) & (tc.query(c)[0] < 9))[0]
            if not len(q):
                continue
            e = np.linalg.norm(_v[f[:, 0]] - _v[f[:, 1]], axis=1).mean()
            R1 = max(0.7, 0.5 * e)
            R2 = R1 + max(2.0, 0.8 * e)
            X = cKDTree(c[q]).sparse_distance_matrix(tc, R2, output_type="coo_matrix")
            a, b, w = X.row, X.col, X.data
            x = (h[q][a] <= d[b] + 0.3) & (np.linalg.norm(v[q][a] - A[b], axis=1) < R2 + d[b] + 1)
            a, b, w = a[x], b[x], w[x]
            y = np.clip((R2 - w) / (R2 - R1), 0, 1)
            y = y * y * (3 - 2 * y)
            z = np.zeros(len(v))
            np.maximum.at(z, q[a], (1 - s[b]) * y)
            V[k] = v - (v - c) * z[:, None]
            mv = V[k] - _v
            l = np.linalg.norm(mv, axis=1)
            V[k] = _v + mv * np.minimum(1.0, MOST[lv] / np.maximum(l, 1e-9))[:, None]
    V = best[1]  # (the best round, not always the last)
    mv = {k: np.linalg.norm(V[k] - N[k][0], axis=1) for k in N}
    print(
        "   moved most (mm, share of its points):",
        [
            (k[4:], round(float(x.max()), 2), round(float((x > 0.05).mean()), 3))
            for k, x in sorted(mv.items(), key=lambda z: -z[1].max())[:9]
            if x.max() > 0.05
        ],
        flush=True,
    )
    return {k: v for k, v in V.items() if mv[k].max() > 1e-4}


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    region, lv = a[:2]
    V = tuck(region, lv, a[2].split(","))
    if "--dry" not in sys.argv:
        pickle.dump(V, open(f'{WORK}/tuck_{region}_{lv}_{a[2].replace(",","_")}.pkl', "wb"))
