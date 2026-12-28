"""crumbs.py REGION LEVEL ; crumbs.py REGION apply : the last touch on the finished shapes, after tuck_apply.py (crumbs_all.sh runs it for all regions, levels side by side).
The first form works out the moves (WORK/crumbs_REGION_LEVEL.pkl), the second puts those of the three levels into shapes/REGION.npz.

1. Even sides (EVEN): a band that was cut narrower gets its outline back on one line at every level.
2. Crumbs: a ligament ends inside the bone it holds, and here and there a crumb of it, up to 2 mm2, came out of the bone again beyond its border, ringed in ink.
   Every ligament is looked at from 26 sides, straight on; the points round a crumb go a little further into the bone, at most MOST mm.

Points only move, their number and order stay. So the shares of shapes/follow_REGION.npz still count: only the points in that file move along.
"""

import sys, os, pickle, collections
import numpy as np, scipy.ndimage as nd, igl
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from paths import REPO, WORK
import geo
from eng import Solid
from check_outline import MEM, DIR
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

SIZE, DEEP = 2.0, 0.8  # mm2, the largest crumb; mm between a crumb and the face round it
PX, WIDE, CELL, AIR = 0.15, 0.2, 60.0, 25.0  # mm a pixel, and for long parts, which are looked at piece by piece (mm) with what lies this far round them
MOST, UNDER, ROUND, STEP = 1.2, 0.15, 3.0, 0.25  # mm: a point moves no further; so far under the bone's face; so far round a crumb it is worked on; sampled every
ROUNDS, TURNS = 6, 4
LARYNX = {"vertebral_column": "larynx"}  # (one file of shapes for both layers, the shares are apart)
# part > the stretch (height y, mm) and half its width at some heights, for both sides
EVEN = {
    "vertebral_column": {
        "lig.anterior_longitudinal": [(1523.0, 6.9), (1528.0, 5.75), (1532.0, 4.85), (1535.0, 4.05), (1537.5, 3.2), (1539.5, 3.05)],
    }
}


def even(v, f, top, line):
    """the border of the outer face goes sideways onto the line, and nothing of the band (its edge, its inner face) stands out beyond it"""
    y, w = np.array(line).T
    fo = f[top[f].all(1)]
    e = np.sort(np.vstack([fo[:, [0, 1]], fo[:, [1, 2]], fo[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    rim = np.zeros(len(v), bool)
    rim[u[c == 1]] = True
    to = np.interp(v[:, 1], y, w)
    x = np.abs(v[:, 0])
    rim &= x > 0.6 * to  # (not the end across the band)
    soft = np.clip(np.minimum(v[:, 1] - y[0], y[-1] - v[:, 1]) / 1.0, 0, 1)
    out = v.copy()
    out[:, 0] = np.sign(v[:, 0]) * (x + soft * (np.where(rim, to, np.minimum(x, to)) - x))
    return out


class View:
    """all parts of a level as triangles, each with its number"""

    def __init__(s, A):
        s.A, s.ks = A, list(A)
        s.box = {k: (x[0].min(0), x[0].max(0)) for k, x in A.items()}
        s.T = {}

    def tri(s, k):
        if k not in s.T:
            s.T[k] = s.A[k][0][s.A[k][1]]
        return s.T[k]

    def put(s, k, v):
        s.A[k] = (v, s.A[k][1])
        s.box[k] = (v.min(0), v.max(0))
        s.T.pop(k, None)

    def crumbs(s, k, bones, box, was):
        """> [(area, bone, triangles of k, the points seen on it)], over all sides; and how much of k is seen (mm2) that was not at the first look, with its triangles. was: what the first look saw (filled then)"""
        v, f = s.A[k]
        lo0, hi0 = box
        n = np.maximum(1, np.ceil((hi0 - lo0) / CELL).astype(int))
        px = PX if n.prod() < 4 else WIDE
        out, more, own, first = [], [], v[f], not was
        for c0 in np.ndindex(*n):
            lo, hi = lo0 + (hi0 - lo0) * np.array(c0) / n - 1, lo0 + (hi0 - lo0) * (np.array(c0) + 1) / n + 1
            if not ((own.max(1) > lo) & (own.min(1) < hi)).all(1).any():
                continue
            T, O, I = [], [], []
            for i, q in enumerate(s.ks):
                if (s.box[q][1] < lo - AIR).any() or (s.box[q][0] > hi + AIR).any():
                    continue
                t = s.tri(q)
                z = np.nonzero(((t.max(1) > lo - AIR) & (t.min(1) < hi + AIR)).all(1))[0]
                T.append(t[z])
                O.append(np.full(len(z), i))
                I.append(z)
            me = s.ks.index(k)
            T, O, I = np.vstack(T).astype(np.float32), np.concatenate(O), np.concatenate(I)
            sc = rtcs.EmbreeScene()
            TriangleMesh(sc, T)
            c, half = (lo + hi) / 2, (hi - lo) / 2
            for side, d in enumerate(DIR):
                up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
                x = np.cross(up, d)
                x /= np.linalg.norm(x)
                y = np.cross(d, x)
                a, b = np.abs(x) @ half, np.abs(y) @ half
                W, H = int(2 * a / px) + 1, int(2 * b / px) + 1
                uu, ww = np.meshgrid(-a + np.arange(W) * px, -b + np.arange(H) * px)
                o = (c + d * CELL + uu[..., None] * x + ww[..., None] * y).reshape(-1, 3).astype(np.float32)
                r = sc.run(o, np.tile((-d).astype(np.float32), (len(o), 1)), output=1)
                g = r["primID"].reshape(H, W)
                z = np.where(g >= 0, r["tfar"].reshape(H, W), 1e3)
                w = np.where(g >= 0, O[np.maximum(g, 0)], -1)
                m = w == me
                if first:
                    was[(*c0, side)] = np.packbits(m)
                elif (*c0, side) in was:
                    q = nd.binary_opening(m & ~np.unpackbits(was[(*c0, side)], count=m.size).reshape(m.shape).astype(bool), np.ones((4, 4)))  # (not a hair along the outline)
                    more.append(np.bincount(I[g[q]], minlength=len(f)) * px * px)
                lab, cnt = nd.label(m, np.ones((3, 3)))
                if not cnt:
                    continue
                ar = np.bincount(lab.ravel(), minlength=cnt + 1)[1:] * px * px
                for j, sl in enumerate(nd.find_objects(lab)):
                    if ar[j] >= SIZE or sl[0].start < 3 or sl[1].start < 3 or sl[0].stop > H - 3 or sl[1].stop > W - 3:
                        continue
                    sl = tuple(slice(q.start - 3, q.stop + 3) for q in sl)
                    p = lab[sl] == j + 1
                    ring = nd.binary_dilation(p, iterations=2) & ~p
                    who, many = collections.Counter(w[sl][ring].tolist()).most_common(1)[0]
                    if who < 0 or many < 0.97 * ring.sum() or s.ks[who] not in bones:
                        continue
                    if abs(np.median(z[sl][ring]) - np.median(z[sl][p])) > DEEP:
                        continue
                    i, l = np.nonzero(p)
                    P = c + d * (CELL - z[sl][p])[:, None] + (-a + (sl[1].start + l) * px)[:, None] * x + (-b + (sl[0].start + i) * px)[:, None] * y
                    out.append((ar[j], s.ks[who], I[g[sl][p]], P))
        return out, np.sum(more, 0) if more else np.zeros(len(f))


def inwards(v, f, t, W, need, n, deep):
    """moves of the points that take the places W (shares of the corners of the triangles t) in by `need` along n: the least that does it, corners that lie in the bone already (deep) go first"""
    far = np.where(deep, 4.0, 1.0)[f[t]]
    by = need[:, None] * W * far / (W * W * far).sum(1)[:, None]
    push, most = np.zeros((len(v), 3)), np.zeros(len(v))
    for k in range(3):
        o = np.argsort(by[:, k])  # (the largest last: it stays)
        i = f[t[o], k]
        q = by[o, k] > most[i]
        push[i[q]], most[i[q]] = n[o][q] * by[o, k][q][:, None], by[o, k][q]
    return push


def samples(v, f, at):
    """places on the triangles near the crumbs, every STEP mm: > triangle, shares of its corners, and which of them lie at the edge of the stretch round the crumbs"""
    c = v[f]
    lo, hi = c.min(1), c.max(1)
    q = np.zeros(len(f), bool)
    for m in at:
        q |= ((lo < m + ROUND) & (hi > m - ROUND)).all(1)
    T, W = [], []
    for t in np.nonzero(q)[0]:
        n = int(np.clip(np.ceil(np.linalg.norm(c[t] - np.roll(c[t], 1, 0), axis=1).max() / STEP), 1, 80))
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        z = i + j <= n
        T.append(np.full(z.sum(), t))
        W.append(np.stack([i[z], j[z], n - i[z] - j[z]], 1) / n)
    T, W = np.concatenate(T), np.vstack(W)
    off = cKDTree(np.array(at)).query(on(v, f, T, W))[0]
    q = off < ROUND
    return T[q], W[q], off[q] > ROUND - 2 * STEP


def on(v, f, t, w):
    return (v[f[t]] * w[..., None]).sum(1)


def press(v, f, S, T, B):
    """the crumbs as islands. S: places round them (samples), T: the points seen on them. What stands out of the bone round a crumb and does not hang together with the visible part goes
    under the bone's face; where it does hang together, only what was seen of the crumb"""
    t, w, edge = S
    P, Q = on(v, f, t, w), on(v, f, *T)
    d, I, _ = B.sd(np.vstack([v, P, Q]))
    n, m = len(v), len(v) + len(P)
    deep, u = d[:n] < 0, -B.fn[I]
    out = np.nonzero(d[n:m] > -UNDER / 2)[0]
    big = np.ones(len(Q), bool)
    push = np.zeros((n, 3))
    if len(out):
        T_ = cKDTree(P[out])
        e = T_.query_pairs(1.6 * STEP, output_type="ndarray")
        lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(out),) * 2))[1]
        whole = np.zeros(lab.max() + 1, bool)
        whole[lab[edge[out]]] = True  # (goes on beyond the stretch round the crumbs: the visible part itself)
        far, k = T_.query(Q)
        seen = np.zeros(lab.max() + 1, bool)
        seen[lab[k[far < 2 * STEP]]] = True
        big = whole[lab[k]] | (far > 2 * STEP)
        k = out[seen[lab] & ~whole[lab]]
        if len(k):
            push = inwards(v, f, t[k], w[k], d[n + k] + UNDER, u[n + k], deep)
    k = np.nonzero(big & (d[m:] > -UNDER / 2) & (d[m:] < 2.0))[0]
    if len(k):
        x = inwards(v, f, T[0][k], T[1][k], d[m + k] + UNDER, u[m + k], deep)
        push = np.where((np.linalg.norm(x, axis=1) > np.linalg.norm(push, axis=1))[:, None], x, push)
    return push


def clean(region, lv, S, say=print):
    own = {k[len(lv) + 1 : -3]: (S[k].astype(float) * 1000, S[k[:-3] + "__f"].astype(np.int64)) for k in S if k.startswith(lv + "/") and k.endswith("__v")}
    A = {}
    for r in dict.fromkeys([*MEM[region], *(["larynx_cartilages"] if region in LARYNX else []), *(m + "_ligaments" for m in (region, *(("vertebral_column", "thorax", "pelvis") if region in ("vertebral_column", "thorax", "pelvis") else ())))]):
        A.update({k: geo.weld(*x) for k, x in geo.region(r, lv, REPO).items() if k not in own})
    bones = {k for k in A if not k.startswith("lig.") and not k.startswith("cart.")}
    solid = Solid([A[k] for k in sorted(bones)])
    A.update(own)
    G = View(A)
    new, total = {}, np.zeros(4)
    for k in sorted(own):
        v0, f = own[k]
        v, at, best, was, stay = v0, [], None, {}, np.zeros(len(v0), bool)
        for turn in range(TURNS + 1):
            G.put(k, v)
            C, more = G.crumbs(k, bones, (v0.min(0), v0.max(0)), was)
            z = sum(c[0] for c in C)
            if best is None:
                first = (len(C), z)
            if best is None or z + more.sum() < best[0] + best[2]:
                best = (z, len(C), more.sum(), v)
            if not C and more.sum() < 1 or turn == TURNS:
                break
            # where pressing lets another place of it come out (the other side of a thin edge), the points stay where they were
            q = np.zeros(len(v), bool)
            q[f[more > 0.3]] = True
            stay |= q & (np.linalg.norm(v - v0, axis=1) > 0.01)
            v = np.where(stay[:, None], v0, v)
            for c in C:
                m = c[3].mean(0)
                if all(np.linalg.norm(m - p) > ROUND / 4 for p in at):
                    at.append(m)
            if not C:
                continue
            t, Q = np.concatenate([c[2] for c in C]), np.vstack([c[3] for c in C])
            w = np.clip(igl.barycentric_coordinates(np.ascontiguousarray(Q), *(np.ascontiguousarray(v[f[t, i]]) for i in range(3))), 0, 1)
            T, near = (t, w / np.maximum(w.sum(1), 1e-9)[:, None]), samples(v, f, at)
            for _ in range(ROUNDS):
                x = press(v, f, near, T, solid)
                x[stay] = 0
                if not np.abs(x).max() > 1e-3:
                    break
                d = v + x - v0
                l = np.linalg.norm(d, axis=1)
                v = v0 + d * np.minimum(1.0, MOST / np.maximum(l, 1e-9))[:, None]
        z, n, more, v = best
        G.put(k, v)
        if v is not v0:
            new[k] = v
            l = np.linalg.norm(v - v0, axis=1)
            say(
                f"   {k[4:]:34s} crumbs {first[0]:4d} > {n:3d}   mm2 {first[1]:6.1f} > {z:5.1f}   points moved {int((l > 0.01).sum()):4d} of {len(v):5d}, at most {l.max():.2f} mm   seen now and not before {more:.1f} mm2",
                flush=True,
            )
        total += (first[0], n, first[1], z)
    say(region, lv, "crumbs %d > %d, mm2 %.1f > %.1f" % tuple(total), flush=True)
    return new


def go_along(lv, k, v0, v, F):
    """the same moves for the points of the stored shares, which stand in another order there"""
    a = f"{lv}|{k}|v"
    if a not in F:
        return 0
    d, i = cKDTree(v0).query(F[a].astype(float))
    assert d.max() < 0.02, (a, "the shares were made for another shape", d.max())
    F[a] = (F[a].astype(float) + (v - v0)[i]).astype(np.float32)
    return len(i)


if __name__ == "__main__":
    region, what = sys.argv[1:3]
    P = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
    S = dict(np.load(f"{P}/{region}.npz"))
    if what != "apply":
        for k, line in EVEN.get(region, {}).items():
            q = f"{what}/{k}__"
            v = S[q + "v"].astype(float) * 1000
            w = even(v, S[q + "f"].astype(np.int64), S[q + "o"] > 0, line)
            print(region, what, k, "sides even, points moved at most", round(float(np.linalg.norm(w - v, axis=1).max()), 2), "mm", flush=True)
            S[q + "v"] = (w / 1000).astype(np.float32)
        D = {k: S[f"{what}/{k}__v"].astype(float) * 1000 for k in EVEN.get(region, {})}
        pickle.dump({**D, **clean(region, what, S)}, open(f"{WORK}/crumbs_{region}_{what}.pkl", "wb"))
        sys.exit()
    F = {r: dict(np.load(f"{P}/follow_{r}.npz")) for r in (region, LARYNX.get(region)) if r}
    for lv in ("full", "medium", "low"):
        D = pickle.load(open(f"{WORK}/crumbs_{region}_{lv}.pkl", "rb"))
        n = 0
        for k, v in D.items():
            q = f"{lv}/{k}__v"
            assert len(v) == len(S[q]), q
            n += sum(go_along(lv, k, S[q].astype(float) * 1000, v, x) for x in F.values())
            S[q] = (v / 1000).astype(np.float32)
        print(region, lv, len(D), "parts,", n, "points of the shares go along")
    np.savez_compressed(f"{P}/{region}.npz", **{k: S[k] for k in sorted(S)})
    [np.savez_compressed(f"{P}/follow_{r}.npz", **x) for r, x in F.items()]
