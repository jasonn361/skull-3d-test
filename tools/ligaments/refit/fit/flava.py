"""The yellow ligaments, one pair between every two neighbouring vertebral arches: from the front of the lamina above to the upper margin
and the back of the lamina below. Every column (one x) is a path over the real bones; the source sheet gives the place and the width."""

from world import *


def rays(v, f, P, d):
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    r = sc.run(P.astype(np.float32), np.tile(np.asarray(d, np.float32), (len(P), 1)), output=1)
    t = r["tfar"].astype(float)
    i = r["primID"].astype(int)
    return np.where(i >= 0, t, np.nan), i


def frames(W):
    """the source sheet in the midline: its height, depth and half its width"""
    v, f = refine(*W.src("ligamenta_flava"), 2.0)
    m = v[np.abs(v[:, 0]) < 1.0]
    y = np.arange(v[:, 1].min(), v[:, 1].max(), 2.0)
    z = np.array([m[np.abs(m[:, 1] - q) < 2.5][:, 2].max() if (np.abs(m[:, 1] - q) < 2.5).any() else np.nan for q in y])
    w = np.array([np.abs(v[np.abs(v[:, 1] - q) < 2.5][:, 0]).max() for q in y])
    ok = np.isfinite(z)
    return y[ok], ndi.gaussian_filter1d(z[ok], 2), ndi.gaussian_filter1d(w[ok], 2)


def pair(W, U, L, O, a, b, w, share=0.5, step=0.5, log=None):
    """O: a point of the canal's back wall between the two arches; a: up along it, b: backwards; returns the right and left sheet (x-columns by rows)"""
    ex = np.array([1.0, 0, 0])
    X = np.arange(-w, w + 1e-6, step)
    S = np.arange(-26, 26.1, step)
    uv, uf = W.mesh(U)
    lv_, lf = W.mesh(L)
    un = fnormals(uv, uf)[0]
    P = np.stack([O + x * ex + s * a - 6 * b for x in X for s in S])
    t, i = rays(uv, uf, P, b)
    D = (t - 6).reshape(len(X), len(S))
    C = np.where(i >= 0, -(un[np.maximum(i, 0)] @ b), 0).reshape(
        D.shape
    )  # how deep the upper arch lies, and how squarely it looks into the canal
    good = np.isfinite(D) & (np.abs(D) < 9) & (C > 0.35)
    R = []
    for c in range(len(X)):
        g = good[c]
        lab, n = ndi.label(g)
        if not n:
            R.append(None)
            continue
        best = max(range(1, n + 1), key=lambda q: (lab == q).sum() - abs(S[lab == q].mean() - 8) * 0.5)
        q = np.nonzero(lab == best)[0]
        R.append((S[q[0]], S[q[-1]]))
    lo = np.array([np.nan if r is None else r[0] for r in R])
    hi = np.array([np.nan if r is None else r[1] for r in R])
    # the ridge of the lower arch at every x, seen from above
    B = np.arange(-5, 14.1, step)
    P = np.stack([O + x * ex + 30 * a + q * b for x in X for q in B])
    t, i = rays(lv_, lf, P, -a)
    H = (30 - t).reshape(len(X), len(B))
    H = np.where(H > 12, np.nan, H)
    top = np.full(len(X), np.nan)
    dep = top.copy()
    for c in range(len(X)):
        h = H[c]
        k = np.isfinite(h)
        if not k.any():
            continue
        j = np.nonzero(k)[0]
        j = j[(B[j] - B[j[0]]) < 7]
        m = np.nanmax(h[j])
        q = j[np.nonzero(h[j] > m - 0.35)[0]]
        top[c] = m
        dep[c] = B[q].mean()
    return X, S, D, lo, hi, B, H, top, dep


def even(x, s=2.0):
    """a smooth line through the values along x, gaps filled"""
    i = np.arange(len(x))
    k = np.isfinite(x)
    y = np.interp(i, i[k], x[k])
    m = ndi.median_filter(y, 5, mode="nearest")
    return ndi.gaussian_filter1d(m, s, mode="nearest")


def sheets(W, V_, log=False):
    """list of (v, f, points of the lower end), right and left for every pair of arches, faces looking into the canal"""
    y, z, w = frames(W)
    out = []
    for U, L in zip(V_[:-1], V_[1:]):
        if L == "sacrum":
            O = np.array([0, 970.0, -51.0])
            a = np.array([0, 30.0, 4.0])
            ww = 13.0
        else:

            def back(k):
                v, f = W.mesh(k)
                P = np.stack([np.r_[x, q, np.interp(q, y, z) + 4] for q in np.r_[y, y[-1] + np.arange(2, 20, 2.0)] for x in (-4.0, 4.0)])
                t, i = rays(v, f, P, (0, 0, -1))
                g = np.isfinite(t) & (t < 11)
                Y = P[g, 1]
                return Y.min(), Y.max()

            u0, u1 = back(U)
            l0, l1 = back(L)
            ym = (u0 + min(l1, u0 + 20)) / 2
            O = np.array([0, ym, np.interp(ym, y, z)])
            a = np.array([0, 16.0, np.interp(ym + 8, y, z) - np.interp(ym - 8, y, z)])
            ww = min(np.interp(ym, y, w), 12.5)
        a /= np.linalg.norm(a)
        b = np.array([0, a[2], -a[1]])
        X, S, D, lo, hi, B, H, top, dep = pair(W, U, L, O, a, b, ww + 4.0)
        n_ = np.isfinite(lo) & np.isfinite(top)
        if n_.sum() < 8:
            print("no gap found", U, L)
            continue
        raw = lo, hi
        lo, hi, top, dep = even(lo), even(hi), even(top), even(dep)
        sa = ndi.gaussian_filter1d(lo + np.minimum(0.45 * (hi - lo), 9.0), 3.0, mode="nearest")
        r = np.abs(X)
        ok = (
            n_
            & (sa - top > 2.6)
            & (r <= np.where((lo - top > 1.5) & (dep > -4.9), ww + 2.5, ww))
            & (raw[1] - raw[0] > (1.8 if L == "sacrum" else 6.0))
        )
        for c in np.nonzero(r > 4)[0]:  # (beside the arch, at the joints, its edges jump)
            q = c - int(np.sign(X[c])) * 2
            if abs(raw[0][c] - raw[0][q]) > 4.5 and L != "sacrum":
                ok[c] = False

        def depth(c, s):
            d = D[c]
            k = np.isfinite(d) & (np.abs(d) < 9)
            return np.interp(s, S[k], d[k])

        for sg in (-1, 1):
            C = [c for c in np.nonzero(sg * X > 0.3)[0]]
            C = sorted(C, key=lambda c: abs(X[c]))
            good = []
            for c in C:
                if not ok[c]:
                    break
                good.append(c)
            if len(good) < 5:
                print("narrow", U, L, sg, len(good))
                continue
            G = []
            for c in good:
                e = max(lo[c], top[c] + 0.8)
                s1 = np.arange(sa[c], e, -0.5)
                s1 = np.r_[s1, e]
                p1 = np.c_[s1, [depth(c, s) for s in s1]]
                if lo[c] > top[c] + 0.8:
                    p2 = np.array([[top[c] + 0.1, dep[c]], [top[c] - 2.4, dep[c] + 0.4]])  # over the gap to the ridge, then into the bone
                else:
                    q = depth(c, e)
                    p2 = np.array(
                        [[top[c] - 0.4, min(q - 0.3, dep[c] + 1.2)], [top[c] - 2.4, min(q - 0.6, dep[c] + 1.2)]]
                    )  # the upper lamina overlaps the lower one: down between them
                P = np.vstack([p1, p2])
                l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
                t = np.linspace(0, l[-1], 30)
                G.append(np.stack([np.interp(t, l, P[:, 0]), np.interp(t, l, P[:, 1])], 1))
            G = np.stack(G)
            G = ndi.gaussian_filter(G, (1.2, 0.8, 0), mode="nearest")
            V = O + X[good][:, None, None] * np.array([1.0, 0, 0]) + G[..., 0:1] * a + G[..., 1:2] * b
            m, n = V.shape[:2]
            I = np.arange(m * n).reshape(m, n)
            p, q, r, s = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel()
            f = np.vstack([np.stack([p, q, r], 1), np.stack([p, r, s], 1)])
            v = V.reshape(-1, 3)
            N, A = fnormals(v, f)
            if ((N @ -b) * A).sum() < 0:
                f = f[:, ::-1]
            out.append((v, f.astype(np.int64), V[:, -3:].reshape(-1, 3)))
            if log:
                print(
                    U,
                    L,
                    "right" if sg < 0 else "left",
                    "columns",
                    len(good),
                    "height %.1f to %.1f" % (np.linalg.norm(V[0, 0] - V[0, -1]), np.linalg.norm(V[-1, 0] - V[-1, -1])),
                )
    return out
