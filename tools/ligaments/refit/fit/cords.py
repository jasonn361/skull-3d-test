"""Round cords: rebuilt along the centre line of the source's cord, one piece from bone to bone, both ends inside the bone."""

from world import *


def tube(P, r, n=10, cap=True):
    """a closed round cord through the points P; r: radius, or one for every point"""
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], (0, 0, 1.0) if abs(T[0][2]) < 0.9 else (1.0, 0, 0))
    R = []
    for i, t in enumerate(T):
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        a = np.arange(n) * 2 * np.pi / n
        R.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    V = np.vstack(R + [P[:1], P[-1:]])
    m = len(P)
    F = []
    for i in range(m - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            F += [(a, b, c), (a, c, d)]
    for j in range(n):
        F += [(m * n, (j + 1) % n, j), (m * n + 1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n)]
    F = np.array(F, np.int64)
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
    return V, F if vol > 0 else F[:, ::-1]


def centre(v, f, step=1.0, window=0.8):
    """the middle and the radius of an upright cord at every height"""
    v = refine(v, f, 0.8)[0]
    ys = np.arange(v[:, 1].min() + 0.4, v[:, 1].max() - 0.3, step)
    P = []
    r = []
    for y in ys:
        q = v[np.abs(v[:, 1] - y) < window]
        if len(q) < 4:
            continue
        c = q.mean(0)
        c = (q.min(0) + q.max(0)) / 2
        P.append((c[0], y, c[2]))
        r.append(np.median(np.linalg.norm(q[:, [0, 2]] - c[[0, 2]], axis=1)))
    return np.array(P), np.array(r)


def sections(v, f, xs, axis=0, w=0.45):
    """a thick band's cross-sections at the given x: middle, long and short half-width, the long one's direction (in the y, z plane)"""
    v = refine(v, f, 0.5)[0]
    out = []
    for x in xs:
        q = v[np.abs(v[:, 0] - x) < w][:, 1:]
        c = (q.min(0) + q.max(0)) / 2
        u = np.linalg.svd(q - q.mean(0), full_matrices=False)[2]
        a = (q - c) @ u.T
        c = c + ((a.min(0) + a.max(0)) / 2) @ u
        a = (q - c) @ u.T
        d = u[0] * np.sign(u[0][0])
        out.append(np.r_[c, np.abs(a).max(0), d])
    return np.array(out)


def sweep(xs, S, n=16, flat=2.4):
    """a closed band with rounded edges through such sections"""
    R = []
    a = np.arange(n) * 2 * np.pi / n
    co, si = np.cos(a), np.sin(a)
    co = np.sign(co) * np.abs(co) ** (2 / flat)
    si = np.sign(si) * np.abs(si) ** (2 / flat)
    for x, (cy, cz, h, t, uy, uz) in zip(xs, S):
        l = np.hypot(uy, uz)
        uy, uz = uy / l, uz / l
        R.append(np.stack([np.full(n, x), cy + h * co * uy - t * si * uz, cz + h * co * uz + t * si * uy], 1))
    m = len(xs)
    V = np.vstack(R + [R[0].mean(0)[None], R[-1].mean(0)[None]])
    F = []
    for i in range(m - 1):
        for j in range(n):
            p, q, r, s = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            F += [(p, q, r), (p, r, s)]
    for j in range(n):
        F += [(m * n, (j + 1) % n, j), (m * n + 1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n)]
    F = np.array(F, np.int64)
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
    return V, F if vol > 0 else F[:, ::-1]


def longer(v, f, more=1.0):
    """a sheet between two bones, both ends carried on by `more` mm into them (it runs mostly upright)"""
    lo = v[v[:, 1] < np.percentile(v[:, 1], 12)].mean(0)
    hi = v[v[:, 1] > np.percentile(v[:, 1], 88)].mean(0)
    d = hi - lo
    d[0] = 0
    d /= np.linalg.norm(d)
    a = (v - (lo + hi) / 2) @ d
    r = np.abs(a).max()
    return v + np.outer(a / r * more, d), f


def between_processes(W, V_, s, near, r=1.05):
    """the cords between the transverse processes of one side: (points of each cord), from the source's middle line; one that passes a vertebra by is led to its process; it keeps clear of `near`"""
    v, f = W.src("intertransverse_" + s)
    P, _r = centre(v, f)
    sg = 1 if s == "l" else -1
    P = ndi.gaussian_filter1d(P, 2.0, axis=0, mode="nearest")
    K = V_[:-1]
    hit = []
    for k in K:
        S = Solid([W.mesh(k)])
        d = S.sd(P)[0]
        q = np.nonzero(d < 0)[0]
        if len(q):
            hit.append((k, P[q[-1]], P[q[0]], S))
            continue
        m = refine(*W.mesh(k), 1.0)[0]
        ax = sg * m[:, 0]
        t = m[(ax > ax.max() - 7) & (ax < ax.max() - 1)]
        c = (t.min(0) + t.max(0)) / 2
        hit.append((k, c, c, S))
        print("   led to", k, s, c.round(1))
    out = []
    for (ka, _a, a, Sa), (kb, b, _b, Sb) in zip(
        hit[:-1], hit[1:]
    ):  # a: lowest point in the upper process; b: highest one in the lower process
        y = P[:, 1]
        m = (y < a[1] - 0.5) & (y > b[1] + 0.5)
        led = np.allclose(a, _a) or np.allclose(b, _b)
        q = np.vstack([a[None], P[m][::-1] if not led else np.zeros((0, 3)), b[None]])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        n = max(8, int(l[-1] / 1.0))
        q = np.stack([np.interp(np.linspace(0, l[-1], n), l, q[:, i]) for i in range(3)], 1)
        d0 = (q[-1] - q[0]) / np.linalg.norm(q[-1] - q[0])
        for it in range(60):  # a string that moves aside
            w = q.copy()
            w[1:-1] += 0.4 * ((q[:-2] + q[2:]) / 2 - q[1:-1])
            g = near.sd(w)[0] if near is not None else np.full(n, 9.0)
            C = near.sd(w)[2] if near is not None else w
            e = np.clip(r + 0.35 - g, 0, 0.5)
            N = (w - C) * np.where(g < 0, -1, 1)[:, None]
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
            w[1:-1] += (N * e[:, None])[1:-1]
            q = w
        da, db = Sa.sd(q)[0], Sb.sd(q)[0]
        i = np.nonzero(da > -1.8)[0]
        j = np.nonzero(db > -1.8)[0]
        q = q[max(0, i[0] - 1) : j[-1] + 2]
        out.append(q)
    return out
