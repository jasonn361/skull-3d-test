"""lift.py REGION PART[,PART ...] [level ...] : a capsule covers its joint in every pose, the last tenths of a millimetre (after follow_collect.py).
At the very end of a movement the edge of a joint surface can stand out of its capsule by some tenths of a millimetre although the shares are the best there are: between the first two neck vertebrae,
with the head turned all the way, 11 mm2 of cartilage by 0.6 mm. The capsule is looked at from 26 sides in every pose of its group; round such a spot its points are raised at rest, both faces alike,
by what is missing and OVER more, at most MOST, softly towards the sides, and not into another ligament. Which way: outwards as the capsule stands in that pose, turned back.
Points only move, their number and order stay. So the shares still count: the points in shapes/follow_REGION.npz move along, as after crumbs.py. Then build the models again."""

import sys, os, json
import numpy as np, scipy.ndimage as nd, igl
from multiprocessing import Pool
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import follow as F, follow_region as R
from eng import Solid, fnormals, vnormals
from check_outline import DIR
from paths import REPO

PX, OVER, MOST, SOFT, ROOM, ROUNDS = 0.1, 0.12, 1.6, 0.3, 0.15, 10  # mm a pixel; mm; mm; mm less for each mm to the side; mm to other ligaments; tries


def spots(T, own, c, r):
    """bone or cartilage (own > 0) that shows inside the capsule's face (own 0), from every side: [(mm2, its places)]"""
    n = int(2 * r / PX)
    s = (np.arange(n) - n / 2 + 0.5) * PX
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, T.astype(np.float32))
    out = []
    for d in DIR:
        d = np.asarray(d, float) / np.linalg.norm(d)
        up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
        x = np.cross(up, d)
        x /= np.linalg.norm(x)
        X, Y = np.meshgrid(s, -s)
        e = (c + d * 60 + X[..., None] * x + Y[..., None] * np.cross(d, x)).reshape(-1, 3)
        h = sc.run(e.astype(np.float32), np.tile(-d, (n * n, 1)).astype(np.float32), output=1)
        p = h["primID"]
        I = np.where(p >= 0, own[p], -1).reshape(n, n)
        P = (e - d * h["tfar"][:, None]).reshape(n, n, 3)
        lb, _ = nd.label(I > 0)
        for j, sl in enumerate(nd.find_objects(lb)):
            sl = tuple(slice(max(a.start - 2, 0), a.stop + 2) for a in sl)
            g = lb[sl] == j + 1
            if (I[sl][nd.binary_dilation(g) & ~g] == 0).mean() > 0.9:
                out.append((g.sum() * PX**2, P[sl][g]))
    return out


def lift(region, part, lv, S, N):
    key, at = f"{lv}|{part}", f"{lv}/{part}__"
    v0, f, top = S[at + "v"].astype(float) * 1000, S[at + "f"].astype(int), S[at + "o"] == 1
    names = json.loads(str(N["bones"]))[key]
    q = cKDTree(N[key + "|v"].astype(float)).query(v0)
    assert q[0].max() < 0.03, f"{part}: its shares belong to another shape"
    w = N[key + "|w"][q[1]] / 65535.0
    W, I = np.c_[w, np.maximum(0, 1 - w.sum(1))], N[key + "|i"][q[1]].astype(int)
    X = np.zeros((len(v0), len(names)))
    [np.add.at(X, (np.arange(len(v0)), I[:, j]), W[:, j]) for j in range(3)]
    B, C = R.bones(lv)
    mv = F.Moves(R.ROOT + "/content/joints.json")
    near = [b for b in B if np.linalg.norm(np.asarray(B[b][0]) - v0.mean(0), axis=1).min() < 25 and (b in names or F.cid(b) in (R.table().get(F.cid(part)) or ()))]
    poses = next(g[1] for g in R.GROUPS[region].values() if any(any(x in names for x in mv.bones(m, t)) for m, t in g[1]))
    fo = f[top[f].all(1)]
    mate = np.where(top, np.arange(len(v0)), np.nonzero(top)[0][cKDTree(v0[top]).query(v0)[1]])
    other = [x for k, x in R.models(region, lv).items() if k != part and np.linalg.norm(x[0] - v0.mean(0), axis=1).min() < 30]
    other = Solid([(x[0], x[1].astype(np.int64)) for x in other]) if other else None
    free = other.sd(v0)[0] if other is not None else None
    side = np.linalg.norm(v0[:, None] - v0[None], axis=2)
    r = np.linalg.norm(v0 - v0.mean(0), axis=1).max() + 3
    by, best = np.zeros((len(v0), 3)), None
    for i in range(ROUNDS + 1):
        v, need, way, sizes = v0 + by[mate], np.zeros(len(v0)), np.zeros((len(v0), 3)), []
        for m, t in poses:
            o = mv.bones(m, t)
            Q = np.array([F.dq(o.get(b, np.eye(4))) for b in names])
            p = F.pose(v, X, Q)
            sh = [(p, f)]
            for b in near:
                M = o.get(b, np.eye(4))
                sh += [(np.asarray(x[0], float) @ M[:3, :3].T + M[:3, 3], x[1]) for x in [B[b], *C.get(b, [])]]
            z = spots(np.vstack([a[g] for a, g in sh]), np.repeat(np.arange(len(sh)), [len(g) for _, g in sh]), p.mean(0), r)
            sizes += [(a, f"{m} {t}") for a, _ in z]
            if not z:
                continue
            A = np.ascontiguousarray(np.vstack([y for _, y in z]))
            tree = igl.AABB()
            tree.init(p, fo)
            d2, J, K = tree.squared_distance(p, fo, A)
            J = np.asarray(J).ravel()
            fn = fnormals(p, fo)[0]
            h = ((A - K) * fn[J]).sum(1)
            q = (np.sqrt(d2) < 2.0) & (h > -0.05)
            here = np.zeros(len(v0))
            for c in range(3):
                np.maximum.at(here, fo[J[q]][:, c], np.maximum(h[q], 0) + OVER)
            q = here > need  # (the way out in the pose, turned back to where the point is at rest)
            turn = np.stack([F.pose(v + e, X, Q) - p for e in np.eye(3)], 2)
            need[q], way[q] = here[q], np.einsum("nji,nj->ni", turn, vnormals(p, fo))[q]
        area = sum(a for a, _ in sizes)
        if best is None or area < best[0] - 0.02:
            best = (area, by.copy(), max(sizes, default=(0, "")))
            first = best if i == 0 else first
        if not sizes or i == ROUNDS or not (need > 0).any():
            break
        g = need[None] * (need > 0) - SOFT * side
        j = g.argmax(1)
        new = by + way[j] * np.maximum(g[np.arange(len(j)), j], 0)[:, None] * top[:, None]
        new *= np.minimum(1, MOST / np.maximum(np.linalg.norm(new, axis=1), 1e-9))[:, None]
        if other is not None:
            d = other.sd(v0 + new)[0]
            q = (d < ROOM) & (d < free)
            new[q] = by[q]
        by = new
    print(f"{lv} {part[4:]}: shows through {first[0]:.1f} mm2 (the largest {first[2][0]:.1f}, {first[2][1]}) > {best[0]:.1f} ({best[2][0]:.1f} {best[2][1]}), points moved {int((np.linalg.norm(best[1], axis=1) > 0.01).sum())}, at most {np.linalg.norm(best[1], axis=1).max():.2f} mm", flush=True)
    new = v0 + best[1][mate]
    k = cKDTree(v0).query(N[key + "|v"].astype(float))[1]
    return {at + "v": (new / 1000).astype(S[at + "v"].dtype)}, {key + "|v": new[k].astype(N[key + "|v"].dtype)}


if __name__ == "__main__":
    region, parts = sys.argv[1], sys.argv[2].split(",")
    d = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
    files = [os.path.join(d, x) for x in (f"{region}.npz", f"follow_{region}.npz")]
    S, N = (dict(np.load(p)) for p in files)
    with Pool(int(os.environ.get("JOBS", 3))) as pool:
        for one, two in pool.starmap(lift, [(region, "lig." + p, l, S, N) for p in parts for l in sys.argv[3:] or ["full", "medium", "low"]], 1):
            S.update(one), N.update(two)
    if not os.environ.get("DRY"):
        [np.savez_compressed(p, **x) for p, x in zip(files, (S, N))]
