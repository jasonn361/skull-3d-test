"""A line's shares, brought within what a tube can follow (used by shares.py: within()): which three blocks of bones each
of its stations goes with (kept_three, pressed_out), and how their shares change from station to station (paced)."""
import itertools

import numpy as np
from scipy.linalg import lapack

FIRM = 1e4      # what a change beyond the allowance costs, against leaving the heaviest station its own shares: it is gone beyond only where there is no other way
SLOWEST = 2e-3  # an allowance smaller than this counts as this
SOME = 0.02     # a block with this share of a station is there
LITTLE = 0.005  # ... and with this it counts,
WIDE = 40       # ... so many stations further on too: a change from one block to another may take that long
BEYOND = 0.05   # where the shares change by this much more than allowed, other ways to three blocks a station are looked for (pressed_out())
AROUND = (12, 30)           # ... and the places near a step that is too fast (this many stations) are tried elsewhere, with what lies this far round it
PUSH = (0.01, 4, 300, 10)   # ... a fourth block is made dearer round by round: from the first of these (1: what leaving its own shares costs the heaviest station), this many times each round, up to this, for so many rounds


def counting(P, hard):
    """Where each block counts (station, block): where a station has a share of it, and WIDE stations to both sides."""
    out = (P >= LITTLE) | (hard[:, None] & (P > 0))
    total = np.vstack([np.zeros((1, P.shape[1]), int), np.cumsum(out, axis=0)])
    i = np.arange(len(P))
    return total[np.minimum(i + WIDE + 1, len(P))] > total[np.maximum(i - WIDE, 0)]


def lanes(there):
    """The blocks, each where it is there (station, block), put into as few lanes as there are blocks at one place, for a
    line from the neck to the hand passes thirty: (station, lane), the block that has the lane there (-1: none)."""
    runs = []
    for b in range(there.shape[1]):
        edge = np.flatnonzero(np.diff(np.r_[False, there[:, b], False].astype(int)))
        runs += [(first, last, b) for first, last in zip(edge[::2], edge[1::2])]
    out = []
    for first, last, b in sorted(runs):
        lane = next((l for l in out if (l[first:last] < 0).all()), None)
        if lane is None:
            lane = np.full(len(there), -1)
            out.append(lane)
        lane[first:last] = b
    return np.array(out).T


def within(P, w, rate, apart, hard, before=None, well=True):
    """The shares P (station, block) of one line within the allowance (rate, see paced()) and with three blocks a station:
    (the shares, by how much more than allowed they change over every step, the blocks each station keeps). w: how much
    leaving its shares costs a station; apart: see kept_three(); hard: the stations that keep theirs; before: the
    blocks kept the last time, if any, which are tried where the first choice goes too fast; well: whether other choices
    are looked for there too, which takes a hundred times longer."""
    n, q = P.shape
    there = counting(P, hard)
    if q > 3:                                                         # (what is left of a block far from where it counts goes to the one most like it)
        P = folded(P, there, apart, np.zeros(n, bool))
    lane = lanes(there)
    if lane.shape[1] > 0.8 * q:
        return chosen(P, w, rate, apart, hard, before, np.ones(P.shape, bool), well)
    # in lanes: a step passes shares between two lanes whose blocks it has at both of its stations
    i, real = np.arange(n)[:, None], lane >= 0
    stay = np.where(real[1:] & (lane[1:] == lane[:-1]), lane[1:], -1)
    both = (stay[:, :, None] >= 0) & (stay[:, None, :] >= 0)
    X, more, may = chosen(np.where(real, P[i, lane], 0), w, np.where(both, rate[i[:-1, :, None], stay[:, :, None], stay[:, None, :]], 0),
                          np.where(real[:, :, None] & real[:, None, :], apart[i[:, :, None], lane[:, :, None], lane[:, None, :]], 4 * apart.max()),
                          hard, None if before is None or before.shape != P.shape else real & before[i, lane], real, well)
    out, kept = np.zeros(P.shape), np.zeros(P.shape, bool)
    k, l = np.nonzero(real)
    out[k, lane[k, l]], kept[k, lane[k, l]] = X[k, l], may[k, l]
    return out / out.sum(axis=1)[:, None], more, kept


def chosen(P, w, rate, apart, hard, before, real, well):
    """within(), of the blocks that may have a share at each station (real)."""
    def tried(may):
        may = may & real
        return *paced(folded(P, may, apart, hard), w, rate, may, hard), may

    best = tried(kept_three(P, w, rate, apart, hard))
    if P.shape[1] > 3 and best[1].max(initial=0) > BEYOND:
        if before is not None and before.shape == P.shape and before.any(axis=1).all():
            best = min(best, tried(before), key=lambda x: x[1].max())
        if well and best[1].max() > BEYOND:
            best = min(best, tried(pressed_out(P, w, rate, apart, hard, real)), key=lambda x: x[1].max())
        if well and best[1].max() > BEYOND:
            best = min(best, tried(moved_apart(P, w, rate, apart, hard, *best, real)), key=lambda x: x[1].max())
    return best


def folded(P, may, apart, hard):
    """The shares P with those of the blocks that a station does not keep (may) given to the kept one that goes most like it."""
    if may.all():
        return P
    may = may | hard[:, None]
    to = np.where(may[:, None, :], apart, np.inf).argmin(axis=2)
    out = np.where(may, P, 0)
    np.add.at(out, (np.arange(len(P))[:, None], to), np.where(may, 0, P))
    return out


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
    # what a block still has at least on the way from a hard station: it passes its share to the blocks that are there, and
    # takes its share from them
    left, none = np.zeros(P.shape), np.zeros((1, q))
    here, others = (P[1:] >= SOME) | (P[:-1] >= SOME), ~np.eye(q, dtype=bool)
    rises, falls = np.where(here[:, None, :] & others, rate, 0).max(axis=2), np.where(here[:, :, None] & others, rate, 0).max(axis=1)
    rises, falls = np.where(rises > 0, rises, rate.max(axis=2)), np.where(falls > 0, falls, rate.max(axis=1))
    for i in np.flatnonzero(hard):
        left[i:] = np.maximum(left[i:], P[i] - np.vstack([none, np.cumsum(falls[i:], axis=0)]))
        left[:i + 1] = np.maximum(left[:i + 1], (P[i] - np.vstack([none, np.cumsum(rises[:i][::-1], axis=0)]))[::-1])
    miss += 1e3 * w.max() * apart.max() * np.einsum('ib,zb->iz', left, (~has).astype(float)) ** 2
    if len(sets) > 6:                                                 # (only those that are among the best somewhere)
        few = np.unique(np.argpartition(miss, 5, axis=1)[:, :6])
        sets, has, miss = sets[few], has[few], miss[:, few]
    # the shares that the stations have with each set, what is left out gone to one of the three
    with_, goes = np.zeros((n, len(sets), q)), apart[:, :, sets].argmin(axis=3)
    for j in range(3):
        with_[:, np.arange(len(sets)), sets[:, j]] = np.einsum('ib,ibz->iz', P, goes == j)
    # from one set to another: what they share stays, the others run out before the change and grow after it, each at the
    # cost of the nearest that stays
    a, b = np.nonzero((has.astype(int) @ has.T.astype(int) > 0) & ~np.eye(len(sets), dtype=bool))
    change = np.full((n - 1, len(sets), len(sets)), 1e30)
    change[:, np.arange(len(sets)), np.arange(len(sets))] = 0
    if len(a):
        stays, of = np.unique(has[a] & has[b], axis=0, return_inverse=True)
        cost, ramp, i, k = np.full((n - 1, len(a)), 1e-12), w[:, None, None] * with_ ** 3 / 3, np.arange(n - 1)[:, None], np.arange(q)[None, :]
        for c, stay in enumerate(stays):
            e = np.flatnonzero(of.ravel() == c)
            next_ = np.where(stay, apart, np.inf).argmin(axis=2)      # (station, block): the nearest that stays
            far = np.take_along_axis(apart, next_[:, :, None], axis=2)[:, :, 0]
            cost[:, e] += np.einsum('ieb,ib->ie', ramp[:-1][:, a[e]] * ~has[b[e]], far[:-1] / rate[i, next_[:-1], k])
            cost[:, e] += np.einsum('ieb,ib->ie', ramp[1:][:, b[e]] * ~has[a[e]], far[1:] / rate[i, k, next_[1:]])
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


def pressed_out(P, w, rate, apart, hard, every):
    """The same choice by another way, for a line that has too little room with the first one: near its end a vein of the
    chest wall passes from the ribs to the shoulder blade, the first thoracic vertebra and the arm within a few
    centimetres, one after the other, and how early each change has to begin is seen only when all of them are reckoned
    together. So the shares are first brought within the allowance with every block there is, and then what a station has
    of a fourth block is made dearer round by round (PUSH), until it is gone: the changes move apart by themselves.
    every: the blocks that may have a share at each station."""
    X, push = paced(P, w, rate, every, hard)[0], PUSH[0]
    for _ in range(PUSH[3]):
        may = kept_three(X, w, rate, apart, hard)
        if np.where(may | hard[:, None], 0, X).max() < SOME / 2:
            return may
        X = paced(P, w, rate, every, hard, np.where(may, 0, push))[0]
        push = min(push * PUSH[1], PUSH[2])
    return kept_three(X, w, rate, apart, hard)


def moved_apart(P, w, rate, apart, hard, X, more, may, real):
    """The same choice once more, from one that is nearly good (may, with its shares X that still change too fast over some
    steps: more): the places near those steps where one set of blocks takes over from another are moved along the line, or
    a set that lasts for a short way only is left out, whatever helps most, until it is slow enough or nothing helps.
    real: the blocks that may have a share at each station."""
    n, may, X, more = len(P), may.copy(), X.copy(), more.copy()
    for _ in range(AROUND[0]):
        e = int(more.argmax())
        if more[e] <= BEYOND:
            break
        lo, hi = max(e - AROUND[1], 0), min(e + AROUND[1] + 2, n)
        s, ends = slice(lo, hi), hard[lo:hi].copy()
        ends[0], ends[-1] = ends[0] or lo > 0, ends[-1] or hi < n     # (what lies further off stays as it is)
        want = np.where(ends[:, None], X[s], P[s])
        at = np.flatnonzero((may[lo + 1:hi] != may[lo:hi - 1]).any(axis=1))      # (the last station of a set, counted from lo)
        near = at[np.abs(at + lo - e) <= AROUND[0]]
        ways = []
        for c in near:
            for by in (1, 2, 4, 8):
                for way in (-1, 1):
                    m = may[s].copy()
                    if way < 0:
                        m[max(c + 1 - by, 0):c + 1] = may[lo + c + 1]
                    else:
                        m[c + 1:c + 1 + by] = may[lo + c]
                    ways.append(m)
        for c, d in zip(near[:-1], near[1:]):
            for other in (c, d + 1):
                m = may[s].copy()
                m[c + 1:d + 1] = may[lo + other]
                ways.append(m)
        best = (float((more[lo:hi - 1] ** 2).sum()), None, None, None)
        for m in (m & real[s] for m in ways):
            if not m.any(axis=1).all():
                continue
            K = np.flatnonzero((want > 1e-3).any(axis=0) | m.any(axis=0))        # (the blocks that are there)
            if (want[ends][:, np.setdiff1d(np.arange(P.shape[1]), K)] > 0).any():
                K = np.arange(P.shape[1])
            Y, fast = paced(folded(want, m, apart[s], ends)[:, K], w[s], rate[lo:hi - 1][:, K[:, None], K], m[:, K], ends)
            if (fast ** 2).sum() < 0.98 * best[0]:
                best = (float((fast ** 2).sum()), m, Y, (fast, K))
        if best[1] is None:
            break
        may[s] = best[1]
        X[s] = 0
        X[lo:hi, best[3][1]] = best[2]
        more[lo:hi - 1] = best[3][0]
    return may


def paced(P, w, rate, may, hard, dear=0):
    """The shares P (station, block) of one line, changed as little as can be (each station by its weight w) so that a
    tube can follow them, every station's shares are still shares (none under 0, their sum 1), a station has none of a
    block it does not keep (may, of kept_three()), and one that has to have its shares keeps them (hard). And for every
    step, by how much more than allowed the shares change there (1: twice as fast): between two hard stations that
    stand too close to one another they change as fast as it takes, every step by its part. dear (station, block): what a
    share costs there by itself, squared (1: as much as leaving its shares costs the heaviest station).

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
    if not np.any(dear) and ((gain[:, :, None] * loss[:, None, :] / np.maximum(loss.sum(axis=1), 1e-300)[:, None, None] * cost).sum(axis=(1, 2)) <= 1 + 1e-9).all():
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
        rd = fr * (W * (X - P) + dear * X - z + y[:, None] + back(lam))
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
        band[mid, at] = np.where(free, W + dear + z / np.maximum(X, 1e-300), 1)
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
        if not all(np.isfinite(v).all() for v in (dX, dy, dl, dF, dz, dZ, du, ds)):      # (as near as the numbers go)
            break
        t = min(far(v[m], dv[m]) for v, dv, m in ((X, dX, free), (F, dF, two > 0), (z, dz, free), (Z, dZ, two > 0), (u, du, slice(None)), (s, ds, slice(None))))
        X, y, lam, F, z, Z, u, s = X + t * dX, y + t * dy, lam + t * dl, F + t * dF, z + t * dz, Z + t * dZ, u + t * du, s + t * ds
    X = np.where(hard[:, None], P, np.where(X < 1e-6, 0, X))
    X = np.where(hard[:, None], P, X / np.maximum(X.sum(axis=1), 1e-12)[:, None])
    return X, np.maximum((F * cost).sum(axis=(1, 2)) - 1, 0)
