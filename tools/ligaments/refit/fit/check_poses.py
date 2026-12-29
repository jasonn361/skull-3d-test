"""check_poses.py REGION PART[,PART ...] [level ...] | check_poses.py REGION sheets [level ...] : what comes through a ligament in movement. Nothing is changed.

PART: a capsule, or a ligament that lies on one. In every pose that bends it, it is looked at from 26 sides, as lift.py does: bone and cartilage inside the outline of a capsule; the capsule as well inside
that of a ligament on it. Printed: the area over all poses and sides (mm2), the largest patch in one view, then pose by pose. These are the figures to compare before and after a change, pose by pose
(the ones lift.py prints behind its ">" are taken before some points go back, so they are too good). Patches under 0.4 mm2 do not count.
sheets: goes through all ligaments of the region that lie on a capsule and lists where the capsule comes through one of them: the largest patch in each pose, from 1 mm2 on, the side it is seen from (x, y, z)
and where it is at that moment.
SHAPES=<folder> takes the two shape files from there, for a try."""
import os
import sys
import numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
import lift as L, follow as F, follow_region as R
from check_outline import DIR
from paths import REPO


def poses(region):
    return list(dict.fromkeys(tuple(x) for g in R.GROUPS[region].values() for x in g[1]))


def sheet(job):
    """a capsule that shows as an island inside a ligament lying on it: (mm2 in one view, level, part, pose, all sides together, side, place at that moment)"""
    region, lv, part = job
    v, f, top, names, X = L.shares(lv, part)
    lo, hi, caps, out, seen = v.min(0) - 3, v.max(0) + 3, [], [], set()
    for k in [q[len(lv) + 1 : -3] for q in L.S if q.startswith(lv + "/") and q.endswith("__v") and "capsule" in q]:
        w = L.S[f"{lv}/{k}__v"] * 1000.0
        if ((w > lo) & (w < hi)).all(1).any() and cKDTree(w).query(v)[0].min() < 3:
            caps.append(L.shares(lv, k))
    if not caps:
        return []
    moves, still, face = F.Moves(os.path.join(REPO, "content", "joints.json")), np.eye(4), top[f].all(1)
    bones = sorted({*names, *(b for c in caps for b in c[3])})
    c, r, (B, C) = v.mean(0), np.linalg.norm(v - v.mean(0), axis=1).max(), R.bones(lv)
    near = [(b, x) for b in B if np.linalg.norm(np.asarray(B[b][0]) - c, axis=1).min() < r + 10 for x in [B[b], *C.get(b, [])]]  # (they hide what lies behind them)
    for m, t in [("rest", 0)] + poses(region):
        o = moves.bones(m, t) if t else {}
        key = b"".join((np.round(np.linalg.inv(o.get(bones[0], still)) @ o.get(b, still), 3) + 0.0).tobytes() for b in bones)  # (the whole limb moved: nothing changes round the part)
        if key in seen:
            continue
        seen.add(key)
        at = lambda v, names, X: F.pose(v, X, np.array([F.dq(o.get(b, still)) for b in names]))
        p = at(v, names, X)
        c = p.mean(0)
        r = np.linalg.norm(p - c, axis=1).max() + 2
        T, own = [p[f]], [np.where(face, 0, L.COVER)]
        for b, x in near:
            M = o.get(b, still)
            T.append((np.asarray(x[0], float) @ M[:3, :3].T + M[:3, 3])[x[1]])
            own.append(np.full(len(x[1]), L.COVER))
        for w, g, _, ns, Y in caps:
            q = at(w, ns, Y)[g]
            q = q[np.linalg.norm(q.mean(1) - c, axis=1) < r + 6]
            T.append(q)
            own.append(np.ones(len(q), int))
        s = [(x[0], DIR[x[3]], x[1].mean(0).round().astype(int).tolist()) for x in L.spots(np.vstack(T), np.concatenate(own), c, r, range(len(DIR))) if x[4]]
        if s:
            b = max(s, key=lambda x: x[0])
            out.append((round(float(b[0]), 1), lv, part[4:], f"{m} {t}", round(float(sum(x[0] for x in s))), b[1], b[2]))
    return out


if __name__ == "__main__":
    region, what, levels = sys.argv[1], sys.argv[2], sys.argv[3:] or ["full", "medium", "low"]
    d = os.environ.get("SHAPES", os.path.join(REPO, "tools", "ligaments", "refit", "shapes"))
    L.S, L.N = (dict(np.load(os.path.join(d, x))) for x in (f"{region}.npz", f"follow_{region}.npz"))
    L.ROUNDS, os.environ["POSES"] = 0, "1"  # (no raise: only the first look)
    with Pool(int(os.environ.get("JOBS", 4))) as pool:
        if what == "sheets":
            jobs = [(region, lv, q[len(lv) + 1 : -3]) for lv in levels for q in L.S if q.startswith(lv + "/") and q.endswith("__v") and "capsule" not in q and not any(x in q for x in F.INNER)]
            found = sorted((x for y in pool.imap(sheet, jobs, 1) for x in y if x[0] >= 1), key=lambda x: -x[0])
            for x in found:
                print(f"{x[1]:6} {x[2]}: {x[0]} mm2 in one view ({x[4]} from all sides) at {x[3]}, seen from {np.sign(np.round(x[5], 3)).astype(int).tolist()}, at {x[6]} mm")
            print(f"{len(found)} places where a capsule comes through a ligament on it")
        else:
            jobs = [(region, "lig." + p, lv, np.arange(len(L.S[f"{lv}/lig.{p}__v"]))) for p in what.split(",") for lv in levels]
            for (_, p, lv, _), (_, s) in zip(jobs, pool.imap(L.lift, jobs, 1)):
                print(f"{lv:6} {p[4:]}:" + (s.strip().split("\n")[-1].split("shows through")[1].split(">")[0] if s else " nothing over 0.4 mm2"))
                for x in s.split("\n")[:-1]:
                    print("      ", " ".join(x.split()[2:]))
