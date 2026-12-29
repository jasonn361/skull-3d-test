"""lift.py REGION PART[,PART ...] [level ...] : a capsule covers its joint in every pose, the last tenths of a millimetre (after follow_collect.py). A part of several bodies (the facet joints): body by body.
At the very end of a movement the edge of a joint surface can stand out of its capsule although the shares are the best there are: between the first two neck vertebrae, with the head turned all the way,
11 mm2 of cartilage by 0.6 mm; behind the outer condyle of the thigh bone, with the lower leg turned inwards, 550 mm2 by 1.9 mm. The capsule is looked at from 26 sides in every pose that bends it; round
such a spot its points are raised at rest, both faces alike, by what is missing and OVER more, at most MOST, softly towards the sides. Which way: outwards as the capsule stands in that pose, turned back.
What lies on the capsule (ligaments within NEAR of its outer face) is raised with it, and its underside stays inside the capsule (under.py), no further than MOST from where it was.
For a PART that is no capsule but a ligament lying on one, the capsule counts as what lies below, like bone and cartilage: it may not come through its ligament either (the sheets beside the kneecap in the
bent knee, 78 mm2 in one view on the full model and 34 on the medium one).
Points only move, their number and order stay. So the shares still count: the points in shapes/follow_REGION.npz move along, as after crumbs.py. Then build the models again. DRY=1 only says what it would do, JOBS = how many at a time, MOST = the highest raise (mm) if not 2, ROUND = x,y,z,WIDE (mm): only round there, POSES=1 lists what shows through pose by pose as it is before the raise. SHAPES=<folder>: takes and
writes the two shape files there, for a try."""

import sys, os, json
import numpy as np, scipy.ndimage as nd, igl
from multiprocessing import Pool
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import follow as F, follow_region as R, tuck
from eng import Solid, fnormals, vnormals
from check_outline import DIR
from paths import REPO

PX, LEAST, OVER, MOST, SOFT, NEAR, ROUNDS = 0.1, 0.4, 0.12, 2.0, 0.3, (1.0, 2.5), 12  # mm a pixel (more for a large part); mm2 of a spot that counts; mm; mm; mm less for each mm to the side; what is as near as the
# first (mm) goes along with it, what is further than the second does not; tries
MOST = float(os.environ.get("MOST", MOST))  # (MOST=0.45: a part with no place further than half a millimetre from its old surface is not drawn anew for the notes pinned on it, tools/places/step.py)
ROUND = [float(x) for x in os.environ.get("ROUND", "").split(",") if x]  # x,y,z,WIDE (mm, at rest): only what shows this far round a place counts, and only there points rise; both end at 1.5 times WIDE
TALL, FURTHER, WORTH = 3.0, 0.8, 2.0  # what stands higher over a ligament (mm) is a fold beside it; how far a ligament on the capsule goes further than the capsule at most, and from what area in one pose on (mm2)
OPEN = {"lig.knee_capsule": ("patella",)}  # a bone that lies in an opening of its capsule: seen there it does not come through it
EDGE = {"lig.knee_capsule": ("lig.medial_meniscus", "lig.lateral_meniscus")}  # what shows in a gap of the capsule: beside it (up to 3 mm) the capsule stays, or the gap loses its even border
HIGH, OVERLAID = 6.0, {}  # mm: a muscle further away is no limit; the muscles of a region on a level, once they are read
COVER, INSIDE = -2, -1
STEEP, WIDE = 0.35, 2.5  # mm for each mm to the side: from point to point a raise changes by no more, or the face gets folds; mm: the breadth over which points rise side by side
GENTLE, BROAD = 0.1, 6.0  # a raise that is found is drawn out to the sides: it falls by about so much for each mm (where there is room), smoothed over so many mm


def spots(T, own, c, r, sides):
    """bone or cartilage (own > 0) that shows inside the capsule's face (own 0), alone or beside what lies on it (own COVER), from these sides: [(mm2, its places, which one, side, whether the capsule is all round it)]"""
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
        I = np.where(p >= 0, own[p], INSIDE).reshape(n, n)
        P = (e - d * h["tfar"][:, None]).reshape(n, n, 3)
        lb, _ = nd.label(I > 0)
        for j, sl in enumerate(nd.find_objects(lb)):
            if min(a.start for a in sl) == 0 or max(a.stop for a in sl) == n:
                continue
            sl = tuple(slice(max(a.start - 2, 0), a.stop + 2) for a in sl)
            g = lb[sl] == j + 1
            ring = I[sl][nd.binary_dilation(g) & ~g]
            if np.isin(ring, (0, COVER)).mean() > 0.9 and (ring == 0).mean() > 0.3:
                out.append((g.sum() * px**2, P[sl][g], np.bincount(I[sl][g]).argmax(), side, (ring == 0).mean() > 0.9))
    return out


def places(v, f):
    """places about half a millimetre apart on these faces: where they are, each as triangle and weights of its corners, and its share of the area"""
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    cut = np.clip(np.ceil(np.sqrt(a / 0.12)), 1, 40).astype(int)
    at = [(t, (3 * np.array(q) + 1) / (3 * m)) for t, m in enumerate(cut) for q in ((x, y, m - 1 - x - y) for x in range(m) for y in range(m - x))]
    at = np.array([t for t, _ in at]), np.array([w for _, w in at])
    return (v[f[at[0]]] * at[1][..., None]).sum(1), at, (a / np.bincount(at[0], minlength=len(f)))[at[0]]


def split(v, f):
    """the closed bodies of a part: the points of each"""
    e = np.vstack([f[:, :2], f[:, 1:]])
    at = connected_components(coo_matrix((np.ones(len(e)), e.T), shape=(len(v),) * 2), directed=False)[1]
    return [np.nonzero(at == i)[0] for i in range(at.max() + 1)]


def shares(lv, part, ix=None):
    """a part (or the points ix of it): points (mm), faces, which points are on its outer face, and which bones each point follows by what share"""
    key, at = f"{lv}|{part}", f"{lv}/{part}__"
    ix = np.arange(len(S[at + "v"])) if ix is None else ix
    v = S[at + "v"][ix].astype(float) * 1000
    to = np.full(len(S[at + "v"]), -1)
    to[ix] = np.arange(len(ix))
    f = to[S[at + "f"].astype(int)]
    names = json.loads(str(N["bones"]))[key]
    q = cKDTree(N[key + "|v"].astype(float)).query(v)
    assert q[0].max() < 0.03, f"{part}: its shares belong to another shape"
    w = N[key + "|w"][q[1]] / 65535.0
    W, I = np.c_[w, np.maximum(0, 1 - w.sum(1))], N[key + "|i"][q[1]].astype(int)
    X = np.zeros((len(v), len(names)))
    [np.add.at(X, (np.arange(len(v)), I[:, j]), W[:, j]) for j in range(3)]
    return v, f[(f >= 0).all(1)], S[at + "o"][ix] == 1, [b for b, x in zip(names, X.any(0)) if x], X[:, X.any(0)]


def room(region, lv, p, n):
    """how far places (mm) can rise along n before they come out of a muscle or tendon that lies over them; HIGH where none does"""
    if (region, lv) not in OVERLAID:
        P = tuck.load(tuck.REG[region][1], lv, tuck.MUSC)
        T = np.vstack([np.asarray(x[0], float)[x[1]] for x in P.values()])
        n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, T.astype(np.float32))
        OVERLAID[region, lv] = sc, n_
    sc, n_ = OVERLAID[region, lv]
    far, out, going = np.zeros(len(p)), np.full(len(p), HIGH), np.ones(len(p), bool)
    for _ in range(6):  # (into the first one, and out of it)
        if not going.any():
            break
        i = np.nonzero(going)[0]
        h = sc.run((p[i] + n[i] * far[i, None]).astype(np.float32), n[i].astype(np.float32), output=1)
        t, k = far[i] + h["tfar"], h["primID"]
        hit = (k >= 0) & (t < HIGH)
        leaves = hit & ((n_[k] * n[i]).sum(1) > 0)
        out[i[leaves]] = np.maximum(t[leaves] - tuck.LOW[lv], 0)
        far[i], going[i] = t + 1e-3, hit & ~leaves
    return out


def headroom(region, lv, v, fo):
    """for each point of a ligament's outer face (fo): how far it can rise (mm) before the face round it comes out of the muscle on it"""
    p, at, _ = places(v, fo)
    n = (vnormals(v, fo)[fo[at[0]]] * at[1][..., None]).sum(1)
    high, out = room(region, lv, p, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]), np.full(len(v), HIGH)
    for c in range(3):
        q = at[1][:, c] > 0.15
        np.minimum.at(out, fo[at[0][q], c], high[q])
    return out


def beside(v, f):
    """how far the points of an outer face (f) are from each other, mm; the wall across, which looks the other way, does not count"""
    n = vnormals(v, f)
    d = np.linalg.norm(v[:, None] - v[None], axis=2)
    d[n @ n.T < 0.2] = np.inf
    np.fill_diagonal(d, 0)
    return d


def even(by, d, most=None):
    """a raise without folds (by: how far each point of an outer face goes; d: beside()): nowhere steeper than STEEP, neighbours side by side. most: how far each may go; without it the higher ones give way"""
    m = np.linalg.norm(by, axis=1)
    m = (m[None] + STEEP * d).min(1) if most is None else np.minimum((most[None] + STEEP * d).min(1), (m[None] - STEEP * d).max(1))
    way = np.exp(-((d / WIDE) ** 2)) @ by
    return way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None] * m[:, None]


def sweep(by, d, n):
    """the same raise or a little more, drawn out to the sides, so that the face rises in one sweep and not with a bump at each point that needed it (by, d: as in even(); n: the way out at each point)"""
    m, g = np.linalg.norm(by, axis=1), np.exp(-((d / BROAD) ** 2))
    g /= g.sum(1)[:, None]
    high = (m[None] - GENTLE * d).max(1)
    for _ in range(12):  # (smoothing takes the tops down: from a little higher, until each point has what it needs)
        less = m - g @ high
        if less.max() < 0.02:
            break
        high += np.maximum((less[None] - GENTLE * d).max(1), 0)
    way = g @ by + 0.05 * n
    return way / np.linalg.norm(way, axis=1)[:, None] * np.maximum(g @ high, 0)[:, None]


def lift(job):
    """one body of a part on one level > how far each of its points goes (mm), and what to say"""
    region, part, lv, ix = job
    v0, f, top, names, X = shares(lv, part, ix)
    B, C = R.bones(lv)
    mv = F.Moves(R.ROOT + "/content/joints.json")
    c0, r = v0.mean(0), np.linalg.norm(v0 - v0.mean(0), axis=1).max() + 3
    near = [b for b in B if np.linalg.norm(np.asarray(B[b][0]) - c0, axis=1).min() < r + 10 and (b in names or F.cid(b) in (R.table().get(F.cid(part)) or ()))]
    at_rest = np.eye(4)
    bends = lambda o: len({np.round(o.get(b, at_rest), 6).tobytes() for b in names}) > 1  # (its own bones move against each other)
    poses = [x for x in dict.fromkeys(tuple(x) for g in R.GROUPS[region].values() for x in g[1]) if bends(mv.bones(*x))]
    fo = f[top[f].all(1)]
    e, i = np.unique(np.sort(np.stack([fo[:, [1, 2]], fo[:, [2, 0]], fo[:, [0, 1]]], 1), 2).reshape(-1, 2), axis=0, return_inverse=True)
    rim = (np.bincount(i.ravel())[i.ravel()] == 1).reshape(-1, 3)  # the border of the outer face: which side of each triangle, by the corner opposite to it
    mate = np.where(top, np.arange(len(v0)), np.nonzero(top)[0][cKDTree(v0[top]).query(v0)[1]])
    side = np.linalg.norm(v0[:, None] - v0[None], axis=2)
    who, gristle = [None] + [b for b in near for _ in range(1 + len(C.get(b, [])))], [False] + [j > 0 for b in near for j in range(1 + len(C.get(b, [])))]
    # the other ligaments round it: what lies inside the joint, and what lies on the capsule and hides it
    other = {q[len(lv) + 1 : -3]: shares(lv, q[len(lv) + 1 : -3]) for q in S if q.startswith(lv + "/") and q.endswith("__v") and q != f"{lv}/{part}__v" and np.linalg.norm(S[q] * 1000.0 - c0, axis=1).min() < r}
    kind = {k: INSIDE if any(x in k for x in F.INNER) else COVER for k in other}
    below = [] if "capsule" in part else [k for k in other if "capsule" in k]  # (the capsule a ligament lies on may not come through it either)
    who, gristle = who + below, gristle + [True] * len(below)
    most = np.full(len(v0), MOST)
    ends = [places(x[0], x[1])[0] for k, x in other.items() if kind[k] == COVER and k not in below]
    if ends:  # (where such a ligament is attached to its bone it cannot give way: there the capsule under it stays)
        ends = np.vstack(ends)
        ends = ends[np.linalg.norm(ends - c0, axis=1) < r + 3]
        ends = ends[Solid([(np.asarray(B[b][0], float), np.asarray(B[b][1], np.int64)) for b in B if np.linalg.norm(np.asarray(B[b][0]) - c0, axis=1).min() < r + 10]).sd(ends)[0] < 0.4]
        if len(ends):
            most *= F.ss((cKDTree(ends).query(v0[mate])[0] - 0.3) / 1.2)
    k = e[np.bincount(i.ravel()) == 1]  # (its border stays where it is: round a window of the capsule, too, one sees every tenth of a millimetre)
    most *= F.ss(cKDTree(np.vstack([v0[k[:, 0]] * (1 - t) + v0[k[:, 1]] * t for t in np.linspace(0, 1, 9)])).query(v0[mate])[0] / 1.5)
    for q in EDGE.get(F.cid(part), ()):
        q = f"{lv}/{q}{part[-2:]}__"
        d = Solid([(S[q + "v"].astype(float) * 1000, S[q + "f"].astype(np.int64))]).sd(v0)[0]
        most = np.minimum(most, MOST * F.ss((np.minimum(d, d[mate]) - 0.8) / 2.2))
    most = np.minimum(most, headroom(region, lv, v0, fo)[mate])  # (nor may it come out of the muscle or tendon that lies on it)
    if ROUND:  # (only round one place)
        most *= F.ss(3 - 2 * np.linalg.norm(v0[mate] - ROUND[:3], axis=1) / ROUND[3])
    out = np.nonzero(top)[0]
    apart = beside(v0[out], np.searchsorted(out, fo))

    def look(by, todo=None):
        """what shows through with this raise, from all sides in all poses or only in these: how much each point lacks (mm), its way out, the spots, where they were seen"""
        v, need, way, sizes, more = v0 + by[mate], np.zeros(len(v0)), np.zeros((len(v0), 3)), [], []
        for m, t in poses if todo is None else dict.fromkeys(x[:2] for x in todo):
            o = mv.bones(m, t)
            Q = np.array([F.dq(o.get(b, np.eye(4))) for b in names])
            p = F.pose(v, X, Q)
            sh = [(p, f)]
            for b in near:
                M = o.get(b, np.eye(4))
                sh += [(np.asarray(x[0], float) @ M[:3, :3].T + M[:3, 3], x[1]) for x in [B[b], *C.get(b, [])]]
            posed = {k: F.pose(w, Y, np.array([F.dq(o.get(b, np.eye(4))) for b in bs])) for k, (w, _, _, bs, Y) in other.items()}
            sh += [(posed[k], other[k][1]) for k in below]
            own = [np.full(len(g), i) for i, (_, g) in enumerate(sh)]
            for k in [k for k in other if k not in below]:
                sh.append((posed[k], other[k][1]))
                own.append(np.full(len(other[k][1]), kind[k]))
            sides = range(len(DIR)) if todo is None else sorted({x[2] for x in todo if x[:2] == (m, t)})
            z = spots(np.vstack([a[g] for a, g in sh]), np.concatenate(own), p.mean(0), r, sides)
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
            c = igl.barycentric_coordinates(*(np.ascontiguousarray(x) for x in (K, p[fo[J, 0]], p[fo[J, 1]], p[fo[J, 2]])))
            q &= ~((c < 0.02) & rim[J]).any(1)  # (not the bone one sees beside the capsule's border or through its open end, as at the toes)
            high = np.zeros(len(z))
            np.maximum.at(high, one, h)
            alone = np.array([x[4] or gristle[x[2]] for x in z])  # (a bone may stand out between the capsule and a ligament on it, cartilage may not)
            through = (np.bincount(one, q) > np.bincount(one) / 2) & (alone | (high < 0.5))
            if ROUND:
                through &= np.array([np.linalg.norm(v0[fo[J[one == k]]].mean((0, 1)) - ROUND[:3]) < 1.5 * ROUND[3] for k in range(len(z))])
            sizes += [(x[0], f"{m} {t}") for x, y in zip(z, through) if y]
            more += [(m, t, x[3]) for x, y in zip(z, through) if y]
            q &= through[one]
            here = np.zeros(len(v0))
            for c in range(3):
                np.maximum.at(here, fo[J[q]][:, c], np.maximum(h[q], 0) + OVER)
            q = here > need  # (the way out in the pose, turned back to where the point is at rest)
            turn = np.stack([F.pose(v + e, X, Q) - p for e in np.eye(3)], 2)
            need[q], way[q] = here[q], np.einsum("nji,nj->ni", turn, vnormals(p, fo))[q]
        return need, way, sizes, more

    by, cap, first, best, todo = np.zeros((len(v0), 3)), np.zeros(len(v0)), None, None, None
    for i in range(ROUNDS + 1):
        whole = todo is None  # (from all sides in all poses at first and at the end, in between only where something showed)
        need, way, sizes, more = look(by, todo)
        worst = max(sizes, default=(0, ""))
        if whole:
            now = (sum(a for a, _ in sizes), by.copy(), worst, sizes)
            first, best = first or now, now if best is None or now[0] < 0.85 * best[0] else best  # (a raise that brings little is none)
            if worst[0] < LEAST or (i and now[0] > 0.7 * last):
                break
            last = now[0]
        todo = sorted(set(more)) if worst[0] >= LEAST and i < ROUNDS - 1 else None
        if todo is None:
            continue
        g = need[None] * (need > 0) - SOFT * side
        j = g.argmax(1)
        by = by + way[j] * np.maximum(g[np.arange(len(j)), j], 0)[:, None] * top[:, None]
        cap = np.maximum(cap, (1.5 * need[None] * (need > 0) - SOFT * side).max(1))  # (beside a held place the others would go on rising)
        by *= np.minimum(1, np.minimum(most, cap) / np.maximum(np.linalg.norm(by, axis=1), 1e-9))[:, None]
        by[out] = even(by[out], apart, most[out])
    if best[1].any():
        by = best[1].copy()
        by[out] = even(sweep(by[out], apart, vnormals(v0, fo)[out]), apart, most[out])
        sizes = look(by)[2]
        if max(sizes, default=(0, ""))[0] <= best[2][0] + LEAST and sum(a for a, _ in sizes) <= 1.1 * best[0] + 2:
            best = sum(a for a, _ in sizes), by, max(sizes, default=(0, "")), sizes
    say = f"{lv} {part[4:]} at {c0.round().astype(int).tolist()}: shows through {first[0]:.1f} mm2 (the largest {first[2][0]:.1f}, {first[2][1]}) > {best[0]:.1f} ({best[2][0]:.1f} {best[2][1]}), "
    far = np.linalg.norm(best[1], axis=1)
    if os.environ.get("POSES"):  # (the sum over all poses can hide one pose that got worse)
        per = {}
        for a, k in first[3]:
            per.setdefault(k, []).append(a)
        say = "".join(f"  {lv} {part[4:]} {k}: {sum(x):.1f} mm2 (the largest {max(x):.1f})\n" for k, x in per.items()) + say
    return best[1][mate], say + f"points moved {int((far > 0.01).sum())}, at most {far.max():.2f} mm" if first[2][0] >= LEAST else ""


def along(region, lv, part, by, bare):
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
        u *= F.ss(d / 0.5)[:, None]
        g = S[k + "__f"].astype(np.int64)
        high = headroom(region, lv, p, g[t[g].all(1)] if t.any() else g)
        if t.any() and not t.all():
            high = high[np.where(t, np.arange(len(p)), np.nonzero(t)[0][cKDTree(p[t]).query(p)[1]])]
        out.append((k[len(lv) + 1 :], u * np.minimum(1, high / np.maximum(np.linalg.norm(u, axis=1), 1e-9))[:, None]))
    return out


def higher(v, X, fo, at, caps, o):
    """how far the outer faces of these capsules stand over places (at: triangle, weights of its corners) of a ligament's outer face in a pose, mm; 0 = not, or more than TALL, which is a fold beside it"""
    still = np.eye(4)
    p = F.pose(v, X[1], np.array([F.dq(o.get(b, still)) for b in X[0]]))
    n, k, w = vnormals(p, fo), fo[at[0]], at[1][..., None]
    d = (n[k] * w).sum(1)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    sc = rtcs.EmbreeScene()
    T = [F.pose(x[0], x[4], np.array([F.dq(o.get(b, still)) for b in x[3]]))[x[1][x[2][x[1]].all(1)]] for x in caps]
    TriangleMesh(sc, np.vstack(T).astype(np.float32))
    h = sc.run((p[k] * w).sum(1).astype(np.float32), d.astype(np.float32), output=1)
    return np.where((h["primID"] >= 0) & (h["tfar"] < TALL), h["tfar"], 0), p, n, h["primID"]


def over(job):
    """one body of a ligament on raised capsules lies on them as before, at rest and in every pose that bends it: where a capsule stands over its outer face by more than it did in that pose before the
    raise (was: both shapes then), its points go outwards, both sides alike > how far each goes (mm), and what to say"""
    region, part, lv, ix, caps, bare, was = job
    v0, f, top, names, X = shares(lv, part, ix)
    c0, r = v0.mean(0), np.linalg.norm(v0 - v0.mean(0), axis=1).max() + 2
    caps = [(k, *shares(lv, k)) for k in caps if np.linalg.norm(S[f"{lv}/{k}__v"] * 1000.0 - c0, axis=1).min() < r]
    if not caps:
        return np.zeros((len(v0), 3)), ""
    old, caps = [(was[k], *x) for k, _, *x in caps], [x for _, *x in caps]
    mv, still = F.Moves(R.ROOT + "/content/joints.json"), np.eye(4)
    every = {*names, *(b for x in caps for b in x[3])}
    poses = [{}] + [o for o in (mv.bones(*x) for x in dict.fromkeys(tuple(x) for g in R.GROUPS[region].values() for x in g[1])) if len({np.round(o.get(b, still), 6).tobytes() for b in every}) > 1]
    fo = f[top[f].all(1)]
    _, at, area = places(v0, fo)
    free = [higher(was[part][ix], (names, X), fo, at, old, o)[0] for o in poses]
    mate = np.where(top, np.arange(len(v0)), np.nonzero(top)[0][cKDTree(v0[top]).query(v0)[1]])
    side, by, cap = np.linalg.norm(v0[:, None] - v0[None], axis=2), np.zeros((len(v0), 3)), np.zeros(len(v0))
    hold = F.ss(np.minimum(bare, bare[mate]) / 0.5)[:, None]  # (its ends stay on their bones)
    high = np.minimum(FURTHER, headroom(region, lv, v0, fo)[mate])
    out = np.nonzero(top)[0]
    apart = beside(v0[out], np.searchsorted(out, fo))
    first, best = None, None
    for i in range(ROUNDS + 1):
        v, need, way, sizes = v0 + by[mate], np.zeros(len(v0)), np.zeros((len(v0), 3)), []
        for o, was_so in zip(poses, free):
            h, p, n, _ = higher(v, (names, X), fo, at, caps, o)
            q = h > was_so + 0.03
            sizes.append(area[q].sum())
            if not q.any():
                continue
            here = np.zeros(len(v0))
            [np.maximum.at(here, fo[at[0][q], c], (h - was_so)[q] + OVER / 2) for c in range(3)]
            j = here > need
            turn = np.stack([F.pose(v + e, X, np.array([F.dq(o.get(b, still)) for b in names])) - p for e in np.eye(3)], 2)
            need[j], way[j] = here[j], np.einsum("nji,nj->ni", turn, n)[j]
        now = (sum(sizes), max(sizes), by.copy(), sum(x * x for x in sizes), sizes[0])  # (one large place is worse than many small ones)
        first, best = first or now, now if best is None or now[3] < 0.6 * best[3] else best
        if not need.any() or (first[1] < WORTH and first[4] < 0.3):
            break
        g = need[None] * (need > 0) - SOFT * side
        j = g.argmax(1)
        by += way[j] * np.maximum(g[np.arange(len(j)), j], 0)[:, None] * top[:, None] * hold
        cap = np.maximum(cap, (2 * need[None] * (need > 0) - SOFT * side).max(1))
        by *= np.minimum(1, np.minimum(high, cap) / np.maximum(np.linalg.norm(by, axis=1), 1e-9))[:, None]
        by[out] = even(by[out], apart, (high * hold[:, 0])[out])
    far = np.linalg.norm(best[2], axis=1).max()
    say = f"{lv} {part[4:]} at {c0.round().astype(int).tolist()}: a capsule stood over {first[0]:.1f} mm2 more of it ({first[1]:.1f} in one pose) > {best[0]:.1f} ({best[1]:.1f}), at most {far:.2f} mm further"
    return best[2][mate], say if first[1] >= LEAST else ""


def within(gone, u, most):
    """how much of its step u a point that has gone already may take, to end no further than most from where it stood"""
    a, b, c = (u * u).sum(1), (gone * u).sum(1), (gone * gone).sum(1) - most**2
    t = (-b + np.sqrt(np.maximum(b * b - a * c, 0))) / np.maximum(a, 1e-12)
    return np.clip(np.where(a > 1e-12, t, 0), 0, 1)


def move(lv, part, by):
    """the points of a part, in its shape and in its shares"""
    k, a = S[f"{lv}/{part}__v"], f"{lv}|{part}|v"
    i = cKDTree(k.astype(float) * 1000).query(N[a].astype(float))[1]
    N[a] = (N[a] + by[i]).astype(N[a].dtype)
    k += (by / 1000).astype(k.dtype)


def lower(region, lv, part, riders, was):
    """a raised capsule goes back where at rest it stands over a ligament on it by more than before the raise (the ligament is held by its bone there), or comes out of a muscle > how far each point goes"""
    v, f, top = S[f"{lv}/{part}__v"].astype(float) * 1000, S[f"{lv}/{part}__f"].astype(np.int64), S[f"{lv}/{part}__o"] == 1
    fo, up = f[top[f].all(1)], v - was[part]
    far, back, one = np.linalg.norm(up, axis=1), np.zeros(len(v)), np.ones((len(v), 1))
    mate = np.where(top, np.arange(len(v)), np.nonzero(top)[0][cKDTree(was[part][top]).query(was[part])[1]])
    side = np.linalg.norm(was[part][:, None] - was[part][None], axis=2)
    on = []
    for k in riders:
        w, g, t = S[f"{lv}/{k}__v"].astype(float) * 1000, S[f"{lv}/{k}__f"].astype(np.int64), S[f"{lv}/{k}__o"] == 1
        g = g[t[g].all(1)]
        at = places(w, g)[1]
        so = (["still"], np.ones((len(w), 1)))
        on.append((w, so, g, at, higher(was[k], so, g, at, [(was[part], f, top, so[0], one)], {})[0]))
    own = places(v, fo)[1]
    at_rest = (was[part][fo[own[0]]] * own[1][..., None]).sum(1)

    def out_of(w):  # (which places of its outer face come out of a muscle. Looked for along the way each place goes, not above it: beside the edge of a muscle a place that goes a little sideways is not under it any more and still came out of nothing)
        d = (w[fo[own[0]]] * own[1][..., None]).sum(1) - at_rest
        far = np.linalg.norm(d, axis=1)
        return far > np.maximum(room(region, lv, at_rest, d / np.maximum(far, 1e-9)[:, None]), 0.02)

    for _ in range(ROUNDS):
        need = np.zeros(len(v))
        q = out_of(v - up * (back / np.maximum(far, 1e-9))[:, None])
        [np.maximum.at(need, fo[own[0][q], c], (far - back)[fo[own[0][q], c]] / 2 + 0.02) for c in range(3)]
        for w, so, g, at, free in on:
            h, _, _, hit = higher(w, so, g, at, [(v - up * (back / np.maximum(far, 1e-9))[:, None], f, top, so[0], one)], {})
            q = h > free + 0.03
            q &= (back < far - 0.02)[fo[hit]].any(1) & (hit >= 0)  # (what is down already is not the cause)
            [np.maximum.at(need, fo[hit[q], c], (h - free)[q] + OVER / 2) for c in range(3)]
        if not (need > 0).any():
            break
        back = np.minimum(far, back + np.maximum((need[None] * (need > 0) - SOFT * side).max(1), 0))
        back = np.minimum(far, back[mate])
    left = up * (1 - back / np.maximum(far, 1e-9))[:, None]
    for ix in split(was[part], f):  # (without a fold between what goes back and what stays)
        out = ix[top[ix]]
        left[out] = even(left[out], beside(was[part][out], np.searchsorted(out, fo[np.isin(fo[:, 0], out)])))
    return left[mate] - up


def settle(region, on, was):
    """on: {(level, ligament): (the raised capsules it lies on, how far each of its points is from the bones, which of them went along)}, was: {level: {part: its points before the raise, mm}}"""
    jobs = [(region, k, l, ix, caps, d[ix], {q: was[l][q] for q in (k, *caps)}) for (l, k), (caps, d, went) in on.items() for ix in split(S[f"{l}/{k}__v"], S[f"{l}/{k}__f"].astype(int)) if went[ix].any()]
    by, told = {q: np.zeros((len(x[1]), 3)) for q, x in on.items()}, []
    with Pool(int(os.environ.get("JOBS", 3))) as pool:
        for (_, k, l, ix, *_), (u, say) in zip(jobs, pool.imap(over, jobs, 1)):
            by[l, k][ix] = u
            told += [say] if say else []
    [move(l, k, u) for (l, k), u in by.items() if u.any()]
    return told


if __name__ == "__main__":
    region, parts = sys.argv[1], ["lig." + p for p in sys.argv[2].split(",")]
    d = os.environ.get("SHAPES", os.path.join(REPO, "tools", "ligaments", "refit", "shapes"))
    files = [os.path.join(d, x) for x in (f"{region}.npz", f"follow_{region}.npz")]
    S, N = (dict(np.load(p)) for p in files)
    jobs = [(region, p, l, ix) for p in parts for l in sys.argv[3:] or ["full", "medium", "low"] for ix in split(S[f"{l}/{p}__v"], S[f"{l}/{p}__f"].astype(int))]
    was = {l: {k[len(l) + 1 : -3]: S[k].astype(float) * 1000 for k in S if k.startswith(l + "/") and k.endswith("__v")} for l in ("full", "medium", "low")}
    raised, keep = {}, os.environ.get("RAISED", "")  # (a file that keeps what the slow first step found, to try the rest again)
    if os.path.exists(keep):
        raised = {tuple(k.split("|")): x for k, x in np.load(keep).items()}
    else:
        with Pool(int(os.environ.get("JOBS", 3))) as pool:
            for (_, p, l, ix), (by, say) in zip(jobs, pool.imap(lift, jobs, 1)):
                if say:
                    print(say, flush=True)
                if by.any():
                    raised.setdefault((l, p), np.zeros((len(S[f"{l}/{p}__v"]), 3)))[ix] = by
        if keep:
            np.savez(keep, **{"|".join(k): x for k, x in raised.items()})
    bare = {}
    for l, p in raised:
        c = S[f"{l}/{p}__v"].mean(0) * 1000
        bare[l, p] = Solid([(np.asarray(x[0], float), np.asarray(x[1], np.int64)) for x in R.bones(l)[0].values() if np.linalg.norm(np.asarray(x[0]) - c, axis=1).min() < 120])
    first = {k: x.copy() for k, x in S.items() if k.endswith("__v")}, {k: x.copy() for k, x in N.items() if k.endswith("|v")}
    for turn in range(4):  # (where the capsule has to stay down for the sake of a ligament on it, that ligament stays too: from the start again)
        S.update({k: x.copy() for k, x in first[0].items()})
        N.update(first[1])
        on, say = {}, []
        for (l, p), by in raised.items():
            for k, u in along(region, l, p, by, lambda q: bare[l, p].sd(q)[0]):
                say.append(f"{l} {k[4:]}: goes along with {p[4:]}, at most {np.linalg.norm(u, axis=1).max():.2f} mm")
                move(l, k, u)
                d = bare[l, p].sd(S[f"{l}/{k}__v"].astype(float) * 1000)[0]
                q = on.setdefault((l, k), ([], np.full(len(d), np.inf), np.zeros(len(d), bool)))
                on[l, k] = (q[0] + [p], np.minimum(q[1], d), q[2] | u.any(1))
            move(l, p, by)
        say += settle(region, on, was)
        again = False
        for l, p in raised:
            u = lower(region, l, p, [k for (m, k), (caps, *_) in on.items() if m == l and p in caps], was[l])
            if np.abs(u).max() > 0.02:
                say.append(f"{l} {p[4:]}: back where a bone holds the ligament on it or a muscle lies on it, {int((np.abs(u).max(1) > 0.02).sum())} points, at most {np.linalg.norm(u, axis=1).max():.2f} mm (turn {turn + 1})")
                raised[l, p], again = raised[l, p] + u, True
                if turn == 3:
                    move(l, p, u)
        if not again:
            break
        print("\n".join(x for x in say if ": back " in x), flush=True)
    import under

    for l in sorted({l for l, _ in raised}):  # the undersides of the ligaments that went along still end inside the capsule they lie on: with the bones hidden they would come through its inner face
        ks = sorted({p for m, p in raised if m == l} | {k for (m, k), (_, _, went) in on.items() if m == l and went.any()})
        P = {k: (S[f"{l}/{k}__v"].astype(float) * 1000, S[f"{l}/{k}__f"].astype(np.int64), S[f"{l}/{k}__o"] == 1) for k in ks}
        for k, v in under.lift(P).items():
            if (l, k) in on:
                u = v - P[k][0]
                u *= within(P[k][0] - first[0][f"{l}/{k}__v"].astype(float) * 1000, u, MOST)[:, None]
                move(l, k, u)
                say.append(f"{l} {k[4:]}: its underside stays inside the capsule, {int((np.abs(u).max(1) > 0.005).sum())} points, at most {np.linalg.norm(u, axis=1).max():.2f} mm")
    print("\n".join(x for x in say if ": back " not in x))
    if not os.environ.get("DRY"):
        [np.savez_compressed(p, **x) for p, x in zip(files, (S, N))]
