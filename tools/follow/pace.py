"""A line's shares, brought within what a tube can follow (used by shares.py): which three blocks of bones each of its
stations goes with (kept_three), and how their shares change from station to station (paced)."""
import itertools

import numpy as np
from scipy.linalg import lapack

FIRM = 1e4      # what a change beyond the allowance costs, against leaving the heaviest station its own shares: it is gone beyond only where there is no other way
SLOWEST = 2e-3  # an allowance smaller than this counts as this


def kept_three(P, w, rate, apart, hard):
    """Which three blocks every station of a line keeps (station, block), for a station goes with three bones: of all ways
    along the line the one that leaves its stations least far from where their shares P take them. What a block that is
    left out had goes to the kept one that goes most like it (apart: (station, block, block), how far the two take the
    place apart, squared, summed over the movements): behind the first rib the nerves of the arm leave out the
    vertebra, not the rib, the shoulder blade or the arm. And a block that comes or goes has to grow from nothing, or
    run out to nothing, as fast as a tube can follow (rate, see paced()): that costs what it takes the stations on the
    way there off their places, so a change is made where it is small. Beside a station that has to have its shares
    (hard) their blocks are kept until they can have run out."""
    n, q = P.shape
    if q <= 3:
        return np.ones(P.shape, bool)
    rate = np.maximum(rate, SLOWEST)
    sets = np.array(list(itertools.combinations(range(q), 3)))
    has = np.zeros((len(sets), q), bool)
    has[np.arange(len(sets))[:, None], sets] = True
    miss = w[:, None] * np.einsum('ib,ibz->iz', P, np.sqrt(np.maximum(apart[:, :, sets].min(axis=3), 0))) ** 2
    left, none = np.zeros(P.shape), np.zeros((1, q))                  # (what a block still has at least, on the way from a hard station)
    rises, falls = rate.max(axis=2), rate.max(axis=1)
    for i in np.flatnonzero(hard):
        left[i:] = np.maximum(left[i:], P[i] - np.vstack([none, np.cumsum(falls[i:], axis=0)]))
        left[:i + 1] = np.maximum(left[:i + 1], (P[i] - np.vstack([none, np.cumsum(rises[:i][::-1], axis=0)]))[::-1])
    miss += 1e3 * w.max() * apart.max() * np.einsum('ib,zb->iz', left, (~has).astype(float)) ** 2
    if len(sets) > 6:                                                 # (only those that are among the best somewhere)
        few = np.unique(np.argpartition(miss, 5, axis=1)[:, :6])
        sets, has, miss = sets[few], has[few], miss[:, few]
    # from one set to another: what they share stays, the others run out before the change and grow after it, each at the
    # cost of the nearest that stays
    a, b = np.nonzero((has.astype(int) @ has.T.astype(int) > 0) & ~np.eye(len(sets), dtype=bool))
    change = np.full((n - 1, len(sets), len(sets)), 1e30)
    change[:, np.arange(len(sets)), np.arange(len(sets))] = 0
    if len(a):
        stays, of = np.unique(has[a] & has[b], axis=0, return_inverse=True)
        out, into = (has[a] & ~has[b]).astype(float), (has[b] & ~has[a]).astype(float)
        cost, ramp, i, k = np.full((n - 1, len(a)), 1e-12), w[:, None] * P ** 3 / 3, np.arange(n - 1)[:, None], np.arange(q)[None, :]
        for c, stay in enumerate(stays):
            e = np.flatnonzero(of.ravel() == c)
            next_ = np.where(stay, apart, np.inf).argmin(axis=2)      # (station, block): the nearest that stays
            far = np.take_along_axis(apart, next_[:, :, None], axis=2)[:, :, 0]
            cost[:, e] += (ramp * far)[:-1] / rate[i, next_[:-1], k] @ out[e].T + (ramp * far)[1:] / rate[i, k, next_[1:]] @ into[e].T
        change[:, a, b] = cost
    best, back = miss[0], np.zeros((n, len(sets)), int)
    for i in range(1, n):
        way = best[:, None] + change[i - 1]
        back[i] = way.argmin(axis=0)
        best = way[back[i], np.arange(len(sets))] + miss[i]
    out = np.empty(n, int)
    out[-1] = best.argmin()
    for i in range(n - 1, 0, -1):
        out[i - 1] = back[i, out[i]]
    return has[out]


def paced(P, w, rate, may, hard):
    """The shares P (station, block) of one line, changed as little as can be (each station by its weight w) so that a
    tube can follow them, every station's shares are still shares (none under 0, their sum 1), a station has none of a
    block it does not keep (may, of kept_three()), and one that has to have its shares keeps them (hard). And for every
    step, by how much more than allowed the shares change there (1: twice as fast): between two hard stations that
    stand too close to one another they change as fast as it takes, every step by its part.

    rate (step, g, h): how much of its share block h may pass to block g over that step, if nothing else changes there.
    What passes between several blocks counts together, each by its part of what it might: where the shares of radius
    and ulna fall side by side the humerus's rises by both, and at the bent elbow the line folded; and a hundredth
    that is left of the humerus does not keep the radius from passing its share to the ulna.

    It is a quadratic program, solved by a primal-dual interior point method (Mehrotra): the shares, what passes between
    every two blocks over every step, and one allowance a step. What passes is eliminated step by step, so the system is
    a band as wide as there are blocks."""
    n, q = P.shape
    keep = may | hard[:, None]
    P = np.where(keep, P, 0)
    P = P / P.sum(axis=1)[:, None]                                    # (to the last digit: if the shares of a held station sum to 1.00002, there is no way that fits)
    d = np.diff(P, axis=0)
    cost = 1 / np.maximum(rate, SLOWEST) * ~np.eye(q, dtype=bool)
    # (quickly done where it is within the allowance as it is: what one block gains comes from the others by their losses)
    gain, loss = np.maximum(d, 0), np.maximum(-d, 0)
    if ((gain[:, :, None] * loss[:, None, :] / np.maximum(loss.sum(axis=1), 1e-300)[:, None, None] * cost).sum(axis=(1, 2)) <= 1 + 1e-9).all():
        return P, np.zeros(n - 1)
    free = may & ~hard[:, None]
    fr, any_free = free.astype(float), free.any(axis=1)
    W = np.maximum(w / max(w[~hard].max(initial=0), 1e-300), 1e-7)[:, None]
    two = (~np.eye(q, dtype=bool)).astype(float)[None] * np.ones((n - 1, 1, 1))
    size, N = 2 * q + 1, n * (2 * q + 1)
    at = np.arange(n)[:, None] * size + np.arange(q)[None, :]         # (a station's shares, their sum, then what ties them to the next station's)
    total, tie = np.arange(n) * size + q, (np.arange(n) * size)[:, None] + q + 1 + np.arange(q)[None, :]
    X = np.where(hard[:, None], P, np.where(may, 0.9 * P + 0.1 * fr / np.maximum(fr.sum(axis=1), 1)[:, None], 0))
    F = two * 0.5 / np.maximum(cost, 1e-12) / (q * (q - 1)) + two * np.maximum(np.diff(X, axis=0), 0)[:, :, None] * np.maximum(-np.diff(X, axis=0), 0)[:, None, :]   # what passes from h to g
    y, lam = np.zeros(n), np.zeros((n - 1, q))
    u = np.full(n - 1, 0.3)                                           # what the allowance pulls
    s = np.maximum(1 - (F * cost).sum(axis=(1, 2)), 0.1)              # and what is left of it
    z, Z = fr, 0.01 * two + u[:, None, None] * cost            # what the zero of each share, and of what passes, pulls
    count = fr.sum() + two.sum() + (n - 1)
    net = lambda v: v.sum(axis=2) - v.sum(axis=1)                     # (what each block gains)
    between = lambda v: v[:, :, None] - v[:, None, :]
    eye = np.eye(q)

    def back(v):
        """What pulls on the steps, as it pulls on their two stations."""
        out = np.zeros((n, q))
        out[1:] += v
        out[:-1] -= v
        return out

    def far(v, dv):
        shrink = dv < 0
        return min(1.0, 0.99 * float((v[shrink] / -dv[shrink]).min(initial=np.inf)))

    for _ in range(80):
        rd = fr * (W * (X - P) - z + y[:, None] + back(lam))
        re = np.where(any_free, X.sum(axis=1) - 1, 0)
        rs = np.diff(X, axis=0) - net(F)
        rf = two * (-between(lam) + u[:, None, None] * cost - Z)
        rb = (F * cost).sum(axis=(1, 2)) - u / FIRM + s - 1
        mu = (float((X * z).sum()) + float((F * Z).sum()) + float((s * u).sum())) / count
        big = max(1, u.max())                                         # (where there is no way within the allowance, it pulls thousands of times harder)
        if mu < 1e-9 * big and max(np.abs(re).max(), np.abs(rs).max(), np.abs(rb).max()) < 1e-7 and max(np.abs(rd).max(), np.abs(rf).max()) < 1e-6 * big or mu < 1e-13 * big:
            break
        D = two * F / np.maximum(Z, 1e-300)
        a = net(D * cost)
        k = (D * cost ** 2).sum(axis=(1, 2)) + 1 / FIRM + s / u
        both = D + D.transpose(0, 2, 1)
        S = both.sum(axis=2)[:, :, None] * eye - both - a[:, :, None] * a[:, None, :] / k[:, None, None]
        S = S + both.sum(axis=(1, 2))[:, None, None] / q ** 2         # (what one block gains the others lose: the ties of a step have no sum of their own, so it is set to nothing)
        band = np.zeros((3 * (q + 1) + 1, N))                         # (LAPACK's band form, with room above for the pivots)
        wide = q + 1
        mid = 2 * wide
        band[mid, at] = np.where(free, W + z / np.maximum(X, 1e-300), 1)
        band[mid, total] = np.where(any_free, -1e-12, 1)
        band[mid, tie[-1]] = 1
        for b in range(q):
            band[mid + b - q, total] = fr[:, b]
            band[mid + q - b, at[:, b]] = fr[:, b]
            band[mid - wide, tie[:-1, b]] = -fr[:-1, b]               # (a step's tie to its first station, both ways)
            band[mid + wide, at[:-1, b]] = -fr[:-1, b]
            band[mid + q, tie[:-1, b]] = fr[1:, b]                    # (and to its second)
            band[mid - q, at[1:, b]] = fr[1:, b]
            for c in range(q):
                band[mid + b - c, tie[:-1, c]] = -S[:, b, c]
        lu, piv, info = lapack.dgbtrf(band, wide, wide)
        if info or not np.isfinite(lu).all():
            break

        def step(cx, cf, cu):
            qf = two * (-rf - cf / np.maximum(F, 1e-300))
            fixed = (cost * D * qf).sum(axis=(1, 2)) + rb - cu / u
            rhs = np.zeros(N)
            rhs[at] = fr * (-rd - cx / np.maximum(X, 1e-300))
            rhs[total] = -re
            rhs[tie[:-1]] = -rs + net(D * qf) - a * (fixed / k)[:, None]
            v = lapack.dgbtrs(lu, wide, wide, rhs, piv)[0]
            dX, dy, dl = fr * v[at], np.where(any_free, v[total], 0), v[tie[:-1]]
            du = ((a * dl).sum(axis=1) + fixed) / k
            dF = D * (between(dl) - cost * du[:, None, None] + qf)
            return dX, dy, dl, dF, fr * (-cx - z * dX) / np.maximum(X, 1e-300), two * (-cf - Z * dF) / np.maximum(F, 1e-300), du, (-cu - s * du) / u

        dX, dy, dl, dF, dz, dZ, du, ds = step(X * z, F * Z, s * u)
        t = min(far(v[m], dv[m]) for v, dv, m in ((X, dX, free), (F, dF, two > 0), (z, dz, free), (Z, dZ, two > 0), (u, du, slice(None)), (s, ds, slice(None))))
        after = (float(((X + t * dX) * (z + t * dz)).sum()) + float(((F + t * dF) * (Z + t * dZ)).sum()) + float(((s + t * ds) * (u + t * du)).sum())) / count
        aim = (after / mu) ** 3 * mu
        dX, dy, dl, dF, dz, dZ, du, ds = step(fr * (X * z + dX * dz - aim), two * (F * Z + dF * dZ - aim), s * u + ds * du - aim)
        t = min(far(v[m], dv[m]) for v, dv, m in ((X, dX, free), (F, dF, two > 0), (z, dz, free), (Z, dZ, two > 0), (u, du, slice(None)), (s, ds, slice(None))))
        X, y, lam, F, z, Z, u, s = X + t * dX, y + t * dy, lam + t * dl, F + t * dF, z + t * dz, Z + t * dZ, u + t * du, s + t * ds
    X = np.where(hard[:, None], P, np.where(X < 1e-6, 0, X))
    X = np.where(hard[:, None], P, X / np.maximum(X.sum(axis=1), 1e-12)[:, None])
    return X, np.maximum((F * cost).sum(axis=(1, 2)) - 1, 0)
