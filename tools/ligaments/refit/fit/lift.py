"""lift.py REGION PART[,PART ...] [level ...] : a capsule covers its joint in every pose, the last tenths of a millimetre (after follow_collect.py). A part of several bodies (the facet joints): body by body.
At the very end of a movement the edge of a joint surface can stand out of its capsule although the shares are the best there are: between the first two neck vertebrae, with the head turned all the way,
11 mm2 of cartilage by 0.6 mm; behind the outer condyle of the thigh bone, with the lower leg turned inwards, 550 mm2 by 1.9 mm. The capsule is looked at from 26 sides in every pose that bends it; round
such a spot its points are raised at rest, both faces alike, by what is missing and OVER more, at most MOST, softly towards the sides. Which way: outwards as the capsule stands in that pose, turned back.
What lies on the capsule (ligaments within NEAR of its outer face) is raised with it.
Points only move, their number and order stay. So the shares still count: the points in shapes/follow_REGION.npz move along, as after crumbs.py. Then build the models again. DRY=1 only says what it would do, JOBS = how many at a time."""

import sys, os, json
import numpy as np, scipy.ndimage as nd, igl
from multiprocessing import Pool
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import follow as F, follow_region as R
from eng import Solid, fnormals, vnormals
from check_outline import DIR
from paths import REPO

PX, LEAST, OVER, MOST, SOFT, NEAR, ROUNDS = 0.1, 0.4, 0.12, 2.0, 0.3, (1.0, 2.5), 12  # mm a pixel (more for a large part); mm2 of a spot that counts; mm; mm; mm less for each mm to the side; what is as near as the
# first (mm) goes along with it, what is further than the second does not; tries
OPEN = {"lig.knee_capsule": ("patella",)}  # a bone that lies in an opening of its capsule: seen there it does not come through it


def spots(T, own, c, r, sides):
    """bone or cartilage (own > 0) that shows inside the capsule's face (own 0), from these sides: [(mm2, its places, which one, side)]"""
    px = max(PX, r / 250)
    n = int(2 * r / px)
    s = (np.arange(n) - n / 2 + 0.5) * px
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, T.astype(np.float32))
    out = []
    for side in sides:
        d = np.asarray(DIR[side], float) / np.linalg.norm(DIR[side])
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
            if min(a.start for a in sl) == 0 or max(a.stop for a in sl) == n:
                continue
            sl = tuple(slice(max(a.start - 2, 0), a.stop + 2) for a in sl)
            g = lb[sl] == j + 1
            if (I[sl][nd.binary_dilation(g) & ~g] == 0).mean() > 0.9:
                out.append((g.sum() * px**2, P[sl][g], np.bincount(I[sl][g]).argmax(), side))
    return out


def split(v, f):
    """the closed bodies of a part: the points of each"""
    e = np.vstack([f[:, :2], f[:, 1:]])
    at = connected_components(coo_matrix((np.ones(len(e)), e.T), shape=(len(v),) * 2), directed=False)[1]
    return [np.nonzero(at == i)[0] for i in range(at.max() + 1)]


def lift(job):
    """one body of a part on one level > how far each of its points goes (mm), and what to say"""
    region, part, lv, ix = job
    key, at = f"{lv}|{part}", f"{lv}/{part}__"
    v0 = S[at + "v"][ix].astype(float) * 1000
    to = np.full(len(S[at + "v"]), -1)
    to[ix] = np.arange(len(ix))
    f = to[S[at + "f"].astype(int)]
    f, top = f[(f >= 0).all(1)], S[at + "o"][ix] == 1
    names = json.loads(str(N["bones"]))[key]
    q = cKDTree(N[key + "|v"].astype(float)).query(v0)
    assert q[0].max() < 0.03, f"{part}: its shares belong to another shape"
    w = N[key + "|w"][q[1]] / 65535.0
    W, I = np.c_[w, np.maximum(0, 1 - w.sum(1))], N[key + "|i"][q[1]].astype(int)
    X = np.zeros((len(v0), len(names)))
    [np.add.at(X, (np.arange(len(v0)), I[:, j]), W[:, j]) for j in range(3)]
    names, X = [b for b, x in zip(names, X.any(0)) if x], X[:, X.any(0)]
    B, C = R.bones(lv)
    mv = F.Moves(R.ROOT + "/content/joints.json")
    c0, r = v0.mean(0), np.linalg.norm(v0 - v0.mean(0), axis=1).max() + 3
    near = [b for b in B if np.linalg.norm(np.asarray(B[b][0]) - c0, axis=1).min() < r + 10 and (b in names or F.cid(b) in (R.table().get(F.cid(part)) or ()))]
    at_rest = np.eye(4)
    bends = lambda o: len({np.round(o.get(b, at_rest), 6).tobytes() for b in names}) > 1  # (its own bones move against each other)
    poses = [x for x in dict.fromkeys(tuple(x) for g in R.GROUPS[region].values() for x in g[1]) if bends(mv.bones(*x))]
    fo = f[top[f].all(1)]
    mate = np.where(top, np.arange(len(v0)), np.nonzero(top)[0][cKDTree(v0[top]).query(v0)[1]])
    side = np.linalg.norm(v0[:, None] - v0[None], axis=2)
    who = [None] + [b for b in near for _ in range(1 + len(C.get(b, [])))]
    by, first, best, todo = np.zeros((len(v0), 3)), None, None, None
    for i in range(ROUNDS + 1):
        v, need, way, sizes, more = v0 + by[mate], np.zeros(len(v0)), np.zeros((len(v0), 3)), [], []
        whole = todo is None  # (from all sides in all poses at first and at the end, in between only where something showed)
        for m, t in poses if whole else dict.fromkeys(x[:2] for x in todo):
            o = mv.bones(m, t)
            Q = np.array([F.dq(o.get(b, np.eye(4))) for b in names])
            p = F.pose(v, X, Q)
            sh = [(p, f)]
            for b in near:
                M = o.get(b, np.eye(4))
                sh += [(np.asarray(x[0], float) @ M[:3, :3].T + M[:3, 3], x[1]) for x in [B[b], *C.get(b, [])]]
            sides = range(len(DIR)) if whole else sorted({x[2] for x in todo if x[:2] == (m, t)})
            z = spots(np.vstack([a[g] for a, g in sh]), np.repeat(np.arange(len(sh)), [len(g) for _, g in sh]), p.mean(0), r, sides)
            z = [x for x in z if F.cid(who[x[2]]) not in OPEN.get(F.cid(part), ())]
            if not z:
                continue
            A, one = np.ascontiguousarray(np.vstack([x[1] for x in z])), np.repeat(np.arange(len(z)), [len(x[1]) for x in z])
            tree = igl.AABB()
            tree.init(p, fo)
            d2, J, K = tree.squared_distance(p, fo, A)
            J = np.asarray(J).ravel()
            fn = fnormals(p, fo)[0]
            h = ((A - K) * fn[J]).sum(1)
            q = (np.sqrt(d2) < 2.5) & (h > -0.05)
            through = np.bincount(one, q) > np.bincount(one) / 2  # (not the bone one sees through the open end of a capsule round it, as at the toes)
            sizes += [(x[0], f"{m} {t}") for x, y in zip(z, through) if y]
            more += [(m, t, x[3]) for x, y in zip(z, through) if y]
            q &= through[one]
            here = np.zeros(len(v0))
            for c in range(3):
                np.maximum.at(here, fo[J[q]][:, c], np.maximum(h[q], 0) + OVER)
            q = here > need  # (the way out in the pose, turned back to where the point is at rest)
            turn = np.stack([F.pose(v + e, X, Q) - p for e in np.eye(3)], 2)
            need[q], way[q] = here[q], np.einsum("nji,nj->ni", turn, vnormals(p, fo))[q]
        worst = max(sizes, default=(0, ""))
        if whole:
            now = (sum(a for a, _ in sizes), by.copy(), worst)
            first, best = first or now, now if best is None or now[0] < best[0] - 0.02 else best
            if worst[0] < LEAST or (i and now[0] > 0.7 * last):
                break
            last = now[0]
        todo = sorted(set(more)) if worst[0] >= LEAST and i < ROUNDS - 1 else None
        if todo is None:
            continue
        g = need[None] * (need > 0) - SOFT * side
        j = g.argmax(1)
        by = by + way[j] * np.maximum(g[np.arange(len(j)), j], 0)[:, None] * top[:, None]
        by *= np.minimum(1, MOST / np.maximum(np.linalg.norm(by, axis=1), 1e-9))[:, None]
    say = f"{lv} {part[4:]} at {c0.round().astype(int).tolist()}: shows through {first[0]:.1f} mm2 (the largest {first[2][0]:.1f}, {first[2][1]}) > {best[0]:.1f} ({best[2][0]:.1f} {best[2][1]}), "
    far = np.linalg.norm(best[1], axis=1)
    return best[1][mate], say + f"points moved {int((far > 0.01).sum())}, at most {far.max():.2f} mm" if first[2][0] >= LEAST else ""


def along(lv, part, by, bare):
    """what lies on the raised capsule goes with it (by: how far each point of the capsule goes, mm; S still holds where they were): [(part, how far each of its points goes)]"""
    at = f"{lv}/{part}__"
    v, f, top = S[at + "v"].astype(float) * 1000, S[at + "f"].astype(np.int64), S[at + "o"] == 1
    fo = f[top[f].all(1)]
    n, out = fnormals(v, fo)[0], []
    lo, hi = v[np.abs(by).max(1) > 0].min(0) - NEAR[1], v[np.abs(by).max(1) > 0].max(0) + NEAR[1]
    for k in [q[:-3] for q in S if q.startswith(lv + "/") and q.endswith("__v") and q != at + "v" and not any(x in q for x in F.INNER)]:
        p = S[k + "__v"].astype(float) * 1000
        if not ((p > lo) & (p < hi)).all(1).any():
            continue
        d2, J, K = igl.point_mesh_squared_distance(p, v, fo)
        c = igl.barycentric_coordinates(*(np.ascontiguousarray(x) for x in (K, v[fo[J, 0]], v[fo[J, 1]], v[fo[J, 2]])))
        u = (c[..., None] * by[fo[J]]).sum(1) * (F.ss((NEAR[1] - np.sqrt(d2)) / (NEAR[1] - NEAR[0])) * (((p - K) * n[J]).sum(1) > -0.1))[:, None]
        far = np.linalg.norm(u, axis=1)
        if far.max() < 0.02:
            continue
        # (its other side goes the same way, or a band would lose its thickness; its ends stay on their bones)
        g = far[None] * (far > 0) - SOFT / 2 * np.linalg.norm(p[:, None] - p[None], axis=2)
        j = g.argmax(1)
        u = u[j] / np.maximum(far[j], 1e-9)[:, None] * np.maximum(g[np.arange(len(j)), j], 0)[:, None]
        t = S[k + "__o"] == 1
        d = bare(p)
        if t.any() and not t.all():
            d = np.minimum(d, d[np.where(t, np.nonzero(~t)[0][cKDTree(p[~t]).query(p)[1]], np.nonzero(t)[0][cKDTree(p[t]).query(p)[1]])])
        out.append((k[len(lv) + 1 :], u * F.ss(d / 0.5)[:, None]))
    return out


def move(lv, part, by):
    """the points of a part, in its shape and in its shares"""
    k, a = S[f"{lv}/{part}__v"], f"{lv}|{part}|v"
    i = cKDTree(k.astype(float) * 1000).query(N[a].astype(float))[1]
    N[a] = (N[a] + by[i]).astype(N[a].dtype)
    k += (by / 1000).astype(k.dtype)


if __name__ == "__main__":
    region, parts = sys.argv[1], ["lig." + p for p in sys.argv[2].split(",")]
    d = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
    files = [os.path.join(d, x) for x in (f"{region}.npz", f"follow_{region}.npz")]
    S, N = (dict(np.load(p)) for p in files)
    jobs = [(region, p, l, ix) for p in parts for l in sys.argv[3:] or ["full", "medium", "low"] for ix in split(S[f"{l}/{p}__v"], S[f"{l}/{p}__f"].astype(int))]
    raised = {}
    with Pool(int(os.environ.get("JOBS", 3))) as pool:
        for (_, p, l, ix), (by, say) in zip(jobs, pool.imap(lift, jobs, 1)):
            if say:
                print(say, flush=True)
            if by.any():
                raised.setdefault((l, p), np.zeros((len(S[f"{l}/{p}__v"]), 3)))[ix] = by
    for (l, p), by in raised.items():
        B = R.bones(l)[0]
        bare = Solid([(np.asarray(x[0], float), np.asarray(x[1], np.int64)) for b, x in B.items() if np.linalg.norm(np.asarray(x[0]) - S[f"{l}/{p}__v"].mean(0) * 1000, axis=1).min() < 120])
        for k, u in along(l, p, by, lambda q: bare.sd(q)[0]):
            print(f"{l} {k[4:]}: goes along with {p[4:]}, at most {np.linalg.norm(u, axis=1).max():.2f} mm")
            move(l, k, u)
        move(l, p, by)
    if not os.environ.get("DRY"):
        [np.savez_compressed(p, **x) for p, x in zip(files, (S, N))]
