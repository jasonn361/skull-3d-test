"""denser.py REGION PART LEVEL FINER MOTION[@T] ... : a light version of a capsule gets a few more points where a movement draws its wall out over a joint surface.
The front wall of the knee's capsule lies folded above the kneecap at rest. With the knee bent it is drawn out over the groove of the thigh bone, 5 mm become 40. The lightest model had no points on these
stretches, so its flat triangles cut through the round cartilage (464 mm2 of it in one view). A raise (lift.py) cannot help there: what is missing is a point in the middle, not a higher one at the end.
Each edge of the outer face longer than LONG in such a pose that dips into bone or cartilage, where one sees that from outside, gets a point in its middle: the place of the finer level (FINER) next to it in
the pose, with its place at rest and its shares. Again, until no edge is left, ROUNDS times at most. What the finer level does not do better by GAIN stays, and a place more than ASIDE from the edge at rest is
taken for another fold of the wall. Not touched: the border, and edges under another ligament (raised there, the wall would come out of it).
A ligament that lies on a capsule gets points the same way: the capsule under it counts as what lies below, and only a ligament over it hides it. The sheets beside the kneecap are pulled tight in the bent
knee, and the capsule came through their flat triangles (34 mm2 in one view on the medium model, 229 on the low one). Such a sheet lies only tenths of a millimetre over the capsule, so finer measures count
for it (SHEET instead of WALL).
Points are only added, at the end of the list; the old ones stay as they are. The painted ends of the part on this level go along: the number at a new point is the mean of the two ends of its edge. The model's
light and shade does the same: REGION.npz gets a list LEVEL/PART__e, each new point's two ends and in its last row the number of points and triangles, and tools/muscles/bake.py bakes the part without the new
points and gives them the mean of their ends. (Baked like any other point each of them stood out as a darker spot in the stretched wall: at rest it lies in a fold.) Then the models again, and the landmark tools as after every change of a ligament (tools/landmark_levels: levels.py lays an end again where that is not good enough, curves.py draws the borders).
DRY=1 only says what it would do. SHAPES=<folder>: takes and writes the two shape files there, for a try."""

import os
import sys
import json
import numpy as np
import igl
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import lift as L, follow as F, follow_region as R
from eng import Solid, edges, vnormals
from check_outline import DIR
from paths import REPO

ROUNDS = 6
WALL, SHEET = (8.0, 0.05, 0.3, 6.0, 1.5), (5.0, 0.0, 0.15, 8.0, 0.4)  # LONG, DIP, GAIN, ASIDE (mm) and SPOT (mm2 seen in one view through one triangle): for the wall of a capsule, for a ligament on a capsule
ATTACHED, THICK, COVERED = 2.5, 0.25, 6.0  # mm: so much of an edge from an end that is attached to its bone does not count; a point lies so far over the inner face at least; a ligament so near over the wall hides it
AT = np.linspace(0, 1, 25)


def every(lv, part):
    """like lift.shares, but the shares over all bones that the file names for the part"""
    v, f, top, names, X = L.shares(lv, part)
    bones = json.loads(str(L.N["bones"]))[f"{lv}|{part}"]
    Y = np.zeros((len(v), len(bones)))
    Y[:, [bones.index(b) for b in names]] = X
    return v, f, top, bones, Y


def halve(f, side, new):
    """the triangles after points were put on edges. side: which edge lies on 01, 12, 20 of each; new: the number of an edge's point, or -1. Neighbours stay joined"""
    out = []
    for t, q in zip(f.tolist(), new[side].tolist()):
        k = sum(x >= 0 for x in q)
        if k == 0:
            out.append(t)
        elif k == 3:
            (a, b, c), (x, y, z) = t, q
            out += [[a, x, z], [x, b, y], [z, y, c], [x, y, z]]
        else:  # (turned so that the one edge with a point, or the one without, is ab)
            r = next(i for i in range(3) if (q[i] >= 0) == (k == 1))
            (a, b, c), (x, y, z) = t[r:] + t[:r], q[r:] + q[:r]
            out += [[a, x, c], [x, b, c]] if k == 1 else [[z, y, c], [a, b, y], [a, y, z]]
    return np.array(out)


def over(v, f, p, n, up):
    """how far above the places p, along n, these triangles lie (99: none), looked for from up below them"""
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    h = sc.run((p - up * n).astype(np.float32), n.astype(np.float32), output=1)
    return np.where(h["primID"] < 0, 99.0, h["tfar"] - up)


def painted(region, part, lv, f, g, ends):
    """the painted areas of the part on this level, from its triangles f to the triangles g; ends: the two points between which each new one was put"""
    sys.path.insert(0, os.path.join(REPO, "tools", "cartilage"))
    import repaint as P

    path = f"models/{region}_ligaments/landmark_regions.json"
    page, n = P.B.read(path), 0
    for k, mark in page["marks"].items():
        if k.startswith(F.cid(part) + ".") and "t" in mark.get(lv, {}):
            t = P.decode_runs(mark[lv]["t"])
            at = np.full(f.max() + 1, 127.0)
            at[f[t]] = P.stored(mark[lv], f)[t]
            assert (at[f[t]] == P.stored(mark[lv], f)[t]).all(), f"{k}: more than one number at a point"
            for a, b in ends:
                at = np.append(at, (at[a] + at[b]) / 2)
            mark[lv], n = P.packed({"f": g}, at), n + 1
    P.B.write(page, path)
    return n


def once(region, part, lv, finer, poses):
    """one round: between which points a new one was put, in their order"""
    v, f, top, names, X = every(lv, part)
    V, G, Top, Names, Y = every(finer, part)
    G = G[Top[G].all(1)]
    B, C = R.bones(lv)
    mv = F.Moves(R.ROOT + "/content/joints.json")
    face = top[f].all(1)
    fo = f[face]
    e, i, _ = edges(f)
    side = i.reshape(3, -1).T
    inner = np.bincount(side[face].ravel(), minlength=len(e)) == 2  # (not the border)
    c0, r = v.mean(0), np.linalg.norm(v - v.mean(0), axis=1).max()
    near = [b for b in B if np.linalg.norm(np.asarray(B[b][0]) - c0, axis=1).min() < r]
    who = [b for b in near for _ in range(1 + len(C.get(b, [])))]
    on = [k[len(lv) + 1 : -3] for k in L.S if k.startswith(lv + "/") and k.endswith("__v") and k != f"{lv}/{part}__v" and np.linalg.norm(L.S[k] * 1000.0 - c0, axis=1).min() < r]
    lies = [] if "capsule" in part else [k for k in on if "capsule" in k]  # (a ligament on a capsule: it may not dip under the capsule's outer face either)
    lies, on = ([L.shares(lv, k) for k in ks] for ks in (lies, [k for k in on if k not in lies and not any(x in k for x in F.INNER)]))
    LONG, DIP, GAIN, ASIDE, SPOT = SHEET if lies else WALL
    best = {}
    for m, t in poses:
        o = mv.bones(m, t)

        def posed(v, X, names):
            return F.pose(v, X, np.array([F.dq(o.get(b, np.eye(4))) for b in names]))

        p, P = posed(v, X, names), posed(V, Y, Names)
        sol = []
        for b in near:
            M = o.get(b, np.eye(4))
            sol += [(np.asarray(x[0], float) @ M[:3, :3].T + M[:3, 3], np.asarray(x[1], np.int64)) for x in [B[b], *C.get(b, [])]]
        solid, lig = Solid(sol), [(posed(w, Z, bs), g) for w, g, _, bs, Z in on]
        caps = [(posed(w, Z, bs), g) for w, g, _, bs, Z in lies]

        def under(q, n):
            """how deep places lie in bone or cartilage, or below the top of the capsule the ligament lies on (n: the way out). Its inner face counts too: where the wall folds over it lies on top"""
            d, n = -solid.sd(q)[0], n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            for a, g in caps:
                h = L.TALL - over(a, g, q + L.TALL * n, -n, 0.0)  # (looked for from above)
                d = np.maximum(d, np.where(h > 0, h, -np.inf))
            return d

        # the long edges that dip into bone, cartilage or that capsule
        long = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)
        i = np.nonzero(inner & (long > LONG))[0]
        n = vnormals(p, fo)
        q, n = (x[e[i, 0]][:, None] * (1 - AT[None, :, None]) + x[e[i, 1]][:, None] * AT[None, :, None] for x in (p, n))
        d = solid.sd(q[:, [0, -1]].reshape(-1, 3))[0].reshape(len(i), 2)
        held, far = d < 0.02, AT * long[i][:, None]
        dips = (under(q.reshape(-1, 3), n.reshape(-1, 3)).reshape(len(i), -1) > DIP) & ~((held[:, :1] & (far < ATTACHED)) | (held[:, 1:] & (long[i][:, None] - far < ATTACHED)))
        # ... where one sees it: of what shows through the wall from all sides, the triangles of the wall over it
        sh = [(p, f), *sol, *caps, *lig]
        own = np.repeat(np.r_[np.arange(len(sol) + len(caps) + 1), np.full(len(lig), L.COVER)], [len(g) for _, g in sh])
        seen = np.zeros(len(fo))
        for k in range(len(DIR)):
            for area, at, one, _, _ in L.spots(np.vstack([a[g] for a, g in sh]), own, p.mean(0), r + 3, [k]):
                if area > SPOT and (one > len(who) or F.cid(who[one - 1]) not in L.OPEN.get(F.cid(part), ())):
                    d2, j, _ = igl.point_mesh_squared_distance(np.ascontiguousarray(at), p, fo)
                    seen = np.maximum(seen, np.bincount(j[d2 < 6.25], minlength=len(fo)) * area / len(at))
        hit = np.zeros(len(e), bool)
        hit[side[face][seen > SPOT]] = True
        # ... and not under another ligament
        a, g = np.vstack([a for a, _ in lig]), np.vstack([g + k for (_, g), k in zip(lig, np.cumsum([0] + [len(a) for a, _ in lig]))])
        dips &= over(a, g, q.reshape(-1, 3), n.reshape(-1, 3), 2.0).reshape(dips.shape) > COVERED
        i = i[hit[i] & dips.any(1)]
        if not len(i):
            continue
        # the finer level's place next to the middle
        mid = (p[e[i, 0]] + p[e[i, 1]]) / 2
        _, k, c = igl.point_mesh_squared_distance(mid, P, G)
        g = G[k]
        w = np.clip(igl.barycentric_coordinates(*(np.ascontiguousarray(x) for x in (c, P[g[:, 0]], P[g[:, 1]], P[g[:, 2]]))), 0, 1)
        w /= w.sum(1)[:, None]
        rest, y = np.einsum("nk,nkc->nc", w, V[g]), np.einsum("nk,nkb->nb", w, Y[g])
        n = vnormals(p, fo)
        n = n[e[i, 0]] + n[e[i, 1]]
        gain = under(mid, n) - under(posed(rest, y, Names), n)
        aside = np.linalg.norm(rest - (v[e[i, 0]] + v[e[i, 1]]) / 2, axis=1)
        for k in np.nonzero((gain > GAIN) & (aside < ASIDE))[0]:
            if i[k] not in best or gain[k] > best[i[k]][0]:
                best[i[k]] = gain[k], rest[k], y[k]
    if not best:
        return []
    ids = sorted(best)
    new = np.full(len(e), -1)
    new[ids] = len(v) + np.arange(len(ids))
    q, y = (np.array([best[k][j] for k in ids]) for j in (1, 2))
    if (~top[f]).all(1).any():  # (the wall has an inner face below, its triangles are as wide as before: the new points stay above it)
        n = vnormals(v, fo)
        n = n[e[ids, 0]] + n[e[ids, 1]]
        n /= np.linalg.norm(n, axis=1)[:, None]
        d = over(v, f[(~top[f]).all(1)], q, n, THICK) + THICK
        q += np.where(d < 3 + THICK, d, 0)[:, None] * n
    # into the files
    bones = names + [b for b in Names if b not in names]
    z = np.zeros((len(q), max(3, len(bones))))
    z[:, [bones.index(b) for b in Names]] = y
    i = np.argsort(-z, 1, kind="stable")[:, :3]
    w = np.take_along_axis(z, i, 1)
    w /= w.sum(1)[:, None]
    for box, key, x in (
        (L.S, f"{lv}/{part}__v", q / 1000),
        (L.S, f"{lv}/{part}__o", np.ones(len(q))),
        (L.N, f"{lv}|{part}|v", q),
        (L.N, f"{lv}|{part}|i", np.where(i < len(bones), i, 0)),
        (L.N, f"{lv}|{part}|w", np.round(w[:, :2] * 65535)),
    ):
        box[key] = np.concatenate([box[key], x.astype(box[key].dtype)])
    L.S[f"{lv}/{part}__f"] = halve(f, side, new).astype(L.S[f"{lv}/{part}__f"].dtype)
    if bones != names:
        L.N["bones"] = np.array(json.dumps({**json.loads(str(L.N["bones"])), f"{lv}|{part}": bones}))
    return e[ids].tolist()


if __name__ == "__main__":
    region, part, lv, finer = sys.argv[1], "lig." + sys.argv[2], sys.argv[3], sys.argv[4]
    poses = [(x.split("@")[0], float((x.split("@") + ["1"])[1])) for x in sys.argv[5:]]
    d = os.environ.get("SHAPES", os.path.join(REPO, "tools", "ligaments", "refit", "shapes"))
    files = [os.path.join(d, x) for x in (f"{region}.npz", f"follow_{region}.npz")]
    L.S, L.N = (dict(np.load(p)) for p in files)
    was, ends, rounds = L.S[f"{lv}/{part}__f"].astype(np.int64), [], []
    while len(rounds) < ROUNDS and (not rounds or rounds[-1]):
        new = once(region, part, lv, finer, poses)
        rounds.append(len(new))
        ends += new
    now = L.S[f"{lv}/{part}__f"].astype(np.int64)
    print(f"{lv} {part[4:]}: {len(was)} > {len(now)} triangles, points added in each round: {rounds}")
    if ends:
        k = f"{lv}/{part}__e"
        L.S[k] = np.array([*(L.S[k][:-1].tolist() if k in L.S else []), *ends, (len(L.S[f"{lv}/{part}__v"]), len(now))], np.uint16)
    if not os.environ.get("DRY"):
        [np.savez_compressed(p, **x) for p, x in zip(files, (L.S, L.N))]
        if ends and "SHAPES" not in os.environ:
            print(f"{painted(region, part, lv, was, now, ends)} painted areas went along")
