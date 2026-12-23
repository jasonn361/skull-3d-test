"""check_hold.py <region> <level> [group ...] : does a ligament keep hold of every bone it is attached to, in every movement: the area of it within 1.2 mm of the bare bone (over a joint surface it slides), and how far those points go from their place on the bone (median), with the short form of the shares. What a ligament only surrounds is not an attachment (follow.py ONLY: the radius turns inside its ring)"""

import sys, json, os
from paths import WORK, REPO, CARTILAGES
import numpy as np, follow as F, follow_region as R
from scipy.spatial import cKDTree

region, level = sys.argv[1:3]
N = np.load(os.path.join(REPO, "tools", "ligaments", "refit", "shapes", f"follow_{region}.npz"))
names = json.loads(str(N["bones"]))
L = R.models(region, level)
B, C = R.bones(level)
T = R.table()
mv = F.Moves(R.ROOT + "/content/joints.json")
bad = []
n = 0
cid = F.cid
shapes = {}
CO = F.Follow.__new__(F.Follow)
CO.all = {b: (np.asarray(x[0], float),) for b, x in B.items()}
CO.bones = [b for b in B if not b.startswith("cartilage.costal")]
CO.bi = {b: i for i, b in enumerate(CO.bones)}
CO.trees = {}  # a costal cartilage bends: its points go where the app takes them
for g, (js, poses) in R.GROUPS[region].items():
    if len(sys.argv) > 3 and g not in sys.argv[3:]:
        continue
    import pickle

    parts = pickle.load(open(f"{WORK}/fw_{region}_{g}_{level}.pkl", "rb"))["parts"]
    for k in parts:
        key = f"{level}|{k}"
        if key not in names or k not in L:
            continue
        v, f = F.weld(*L[k][:2])[:2]
        far, at = cKDTree(N[key + "|v"].astype(float)).query(v)  # (crumbs.py moves points: the shares' points stand in another order then)
        if len(v) != len(N[key + "|v"]) or far.max() > 0.03:
            print("changed shape", k, round(float(far.max()), 2))
            continue
        nm = names[key]
        I = N[key + "|i"][at].astype(int)
        w = N[key + "|w"][at] / 65535.0
        W = np.c_[w, np.maximum(0, 1 - w.sum(1))]
        X = np.zeros((len(v), len(nm)))
        [np.add.at(X, (np.arange(len(v)), I[:, j]), W[:, j]) for j in range(3)]
        S0, A = F.samples(v, f, 1.6)
        p0 = S0 @ v
        at = [
            b
            for b in B
            if cid(b) in F.ONLY.get(cid(k), T.get(cid(k)) or ())
            and (b[-2:] == k[-2:] or not k.endswith(("_r", "_l")) or not b.endswith(("_r", "_l")))
        ]
        for b in at:
            if b not in shapes:
                shapes[b] = [F.Shape(*F.weld(*x)[:2]) for x in [B[b]] + list(C.get(b, []))]
            d0 = shapes[b][0].sd(p0)
            q = d0 < 1.2
            dc = np.min([x.sd(p0) for x in shapes[b][1:]], 0) if len(shapes[b]) > 1 and not any(x in k for x in F.INNER) else d0 + 9
            q &= np.maximum(d0, 0) - np.maximum(dc, 0) < 0.2
            a0 = A[q].sum()
            n += 1
            if a0 < 1:
                continue
            worst = (1.0, 0, "")
            Xc = CO.cart(b, p0[q]) if b.startswith("cartilage.costal") else None
            for m, t in poses:
                o = mv.bones(m, t)
                Q = np.array([F.dq(o.get(x, np.eye(4))) for x in nm])
                p = (S0 @ F.pose(v, X, Q))[q]
                M = o.get(b, np.eye(4))
                at_ = (
                    F.pose(p0[q], Xc, np.array([F.dq(o.get(x, np.eye(4))) for x in CO.bones]))
                    if b.startswith("cartilage.costal")
                    else p0[q] @ M[:3, :3].T + M[:3, 3]
                )
                off = np.linalg.norm(p - at_, axis=1)
                keep = A[q][off < 1.5].sum() / a0
                if keep < worst[0]:
                    worst = (keep, float(np.median(off)), f"{m} {t}")
            if worst[0] < float(os.environ.get("LIMIT", 0.25)):
                bad.append((round(float(worst[0]), 2), k[4:], b, "mm2 %d" % a0, "median off %.1f mm" % worst[1], worst[2]))
print(region, level, "attachments", n, "lose hold (share of the end that stays within 1.5 mm of its place on the bone):", len(bad))
for x in sorted(bad):
    print("  ", *x)
