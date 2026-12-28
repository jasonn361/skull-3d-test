"""follow_collect.py <region> [...] : the shares worked out by follow_region.py, all groups and levels of a region, in the short form the app reads
(three bones a point) > shapes/follow_<region>.npz. Bones that make every movement of the app together count as one.
ONLY=part,part : these parts alone, all others stay as they are in the file (for one part worked out again later, where the working folder is older than the file)."""

import sys, json, glob, pickle, os
from paths import WORK, REPO, CARTILAGES
from itertools import combinations
import numpy as np, follow as F
from scipy.spatial import cKDTree
from follow_region import HOME

ROOT = REPO
OUT = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")


def movers():
    """every list of bones that go together in one movement: the app's joints and what the muscles' Plays add to them"""
    S = set()
    for p in [ROOT + "/content/joints.json", *glob.glob(ROOT + "/content/*/motions.json")]:
        d = json.load(open(p))
        for x in [*(d.get("joints") or {}).values(), *(d.get("motions") or {}).values()]:
            if isinstance(x, dict) and x.get("moving"):
                S.add(frozenset(x["moving"]))
    return sorted(S, key=sorted)


def heaviest(X, bones, mv):
    """n x bones shares > the three bones of each point (heaviest first), their shares, and what is left over"""
    key = [tuple(b in m for m in mv) for b in bones]
    cls = {k: i for i, k in enumerate(dict.fromkeys(key))}
    c = np.array([cls[k] for k in key])
    Y = np.zeros((len(X), max(3, len(cls))))
    rep = np.zeros((len(X), max(3, len(cls))), int)
    for i in range(len(cls)):
        q = np.nonzero(c == i)[0]
        Y[:, i] = X[:, q].sum(1)
        rep[:, i] = q[X[:, q].argmax(1)]
    o = np.argsort(-Y, 1, kind="stable")[:, :3]
    W = np.take_along_axis(Y, o, 1)
    return np.take_along_axis(rep, o, 1), W / W.sum(1)[:, None], 1 - W.sum(1)


def nearest(v, X, Q, I, W, lost, far=0.02, top=7):
    """where three bones are too few for a point's shares (a broad sheet over many vertebrae): the three of its heaviest seven, and the shares of them, that keep it nearest to its place in all movements"""
    q = np.nonzero(lost > far)[0]
    if not len(q):
        return
    P = np.stack([F.pose(v[q], X[q], m) for m in Q], 1)
    one = np.zeros((len(q), len(Q), X.shape[1], 3))
    n = np.arange(len(q))  # where it goes, and where each bone alone would take it
    for b in np.nonzero(X[q].max(0) > 0)[0]:
        E = np.zeros((len(q), X.shape[1]))
        E[:, b] = 1
        one[:, :, b] = np.stack([F.pose(v[q], E, m) for m in Q], 1)
    o = np.argsort(-X[q], 1, kind="stable")[:, :top]
    best = np.full(len(q), np.inf)
    for c in combinations(range(o.shape[1]), 3):
        t = o[:, c]
        k = np.nonzero((X[q][n[:, None], t] > 0).all(1))[0]
        if not len(k):
            continue
        A = np.stack([one[k, :, t[k, j]].reshape(len(k), -1) for j in range(3)], 2)
        y = P[k].reshape(len(k), -1)
        D = A[:, :, :2] - A[:, :, 2:]
        r = y - A[:, :, 2]
        w = np.linalg.solve(np.einsum("nij,nik->njk", D, D) + 1e-6 * np.eye(2), np.einsum("nij,ni->nj", D, r)[..., None])[..., 0]
        w = np.clip(np.c_[w, 1 - w.sum(1)], 0, None)
        w /= w.sum(1)[:, None]
        e = np.abs(np.einsum("nij,nj->ni", A, w) - y).max(1)
        z = e < best[k]
        best[k[z]] = e[z]
        s = np.argsort(-w[z], 1, kind="stable")
        I[q[k[z]]] = np.take_along_axis(t[k[z]], s, 1)
        W[q[k[z]]] = np.take_along_axis(w[z], s, 1)


def pack(I, W, bones):
    """> the bones used, n x 3 indices, n x 2 shares of the first two in 1/65535 (the third has the rest)"""
    W = np.where(W < 0.0008, 0, W)
    W /= W.sum(1)[:, None]
    I = np.where(W > 0, I, I[:, :1])
    w = np.round(W[:, :2] * 65535).astype(np.uint16)
    q = W[:, 2] == 0
    w[q, 1] = 65535 - w[q, 0].astype(int)
    used = np.unique(I)
    at = np.full(len(bones), -1)
    at[used] = np.arange(len(used))
    return [bones[j] for j in used], at[I].astype(np.uint8), w


def full(names, I, w, bones):
    X = np.zeros((len(I), len(bones)))
    ix = np.array([bones.index(b) for b in names])[I]
    a = w / 65535.0
    W = np.stack([a[:, 0], a[:, 1], np.maximum(0, 1 - a.sum(1))], 1)
    [np.add.at(X, (np.arange(len(I)), ix[:, j]), W[:, j]) for j in range(3)]
    return X


def runs(region):
    """the results of a region's groups; those of a run with tag=<text> only where TAG names it, then instead of the group's plain ones"""
    tag = os.environ.get("TAG", "")
    P = sorted(glob.glob(f"{WORK}/fw_{region}_*.pkl"))
    has = lambda p: p[:-4].rsplit("_", 1)[0].endswith(tag) if tag else False
    return [
        p
        for p in P
        if (
            has(p)
            if "-" in os.path.basename(p)
            else not (tag and p[:-4].rsplit("_", 1)[0] + tag + "_" + p[:-4].rsplit("_", 1)[1] + ".pkl" in P)
        )
    ]


def along(region, out, far=0.3):
    """a last clean-up of the shapes may move a few points of a part by a hair after its shares were worked out: the stored points go along"""
    for r in (region, "vertebral_column"):  # (the larynx's shapes are in the spine's file)
        S = np.load(f"{OUT}/{r}.npz") if os.path.exists(f"{OUT}/{r}.npz") else {}
        for a in [x[:-2] for x in out if x.endswith("|v")]:
            q = a.replace("|", "/") + "__v"
            if q not in S or len(S[q]) != len(out[a + "|v"]):
                continue
            v = S[q].astype(float) * 1000
            d, i = cKDTree(v).query(out[a + "|v"].astype(float))
            if 0.01 < d.max() <= far and len(np.unique(i)) == len(v):
                out[a + "|v"] = v[i].astype(np.float32)
                print(a, "moved a hair since:", int((d > 0.01).sum()), "points go along, at most", round(float(d.max()), 2), "mm")


if __name__ == "__main__":
    mv = movers()
    M = F.Moves(ROOT + "/content/joints.json")
    print("groups of bones that move together", len(mv))
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]
    for region in sys.argv[1:]:
        out = {}
        names = {}
        for p in runs(region):
            level = p[:-4].rsplit("_", 1)[1]
            d = pickle.load(open(p, "rb"))
            bones = d["bones"]
            Q = []
            worst = []
            for n, t in d["poses"]:
                o = M.bones(n, t)
                Q.append(np.array([F.dq(o.get(b, np.eye(4))) for b in bones]))
            group = os.path.basename(p)[len(f"fw_{region}_") : -4].rsplit("_", 1)[0].split("-")[0]
            for k, (v, X) in d["parts"].items():
                if HOME.get(F.cid(k), group) != group or only and k not in only and k[4:] not in only:
                    continue
                I, W, lost = heaviest(X, bones, mv)
                nearest(v, X, Q, I, W, lost)
                nm, I, w = pack(I, W, bones)
                Z = full(nm, I, w, bones)
                e = max(np.linalg.norm(F.pose(v, X, q) - F.pose(v, Z, q), axis=1).max() for q in Q)
                worst.append((round(float(e), 2), k[4:], round(float(lost.max()), 2), len(nm)))
                a = f"{level}|{k}"
                out[a + "|v"] = v.astype(np.float32)
                out[a + "|i"] = I
                out[a + "|w"] = w
                names[a] = nm
            print(
                p.split("fw_")[1][:-4],
                "parts",
                len(worst),
                "most that the short form takes a point elsewhere (mm, what three bones leave over, bones):",
                [x for x in sorted(worst)[::-1][:4] if x[0] > 0.05],
            )
        os.makedirs(OUT, exist_ok=True)
        along(region, out)
        if only:
            old = dict(np.load(f"{OUT}/follow_{region}.npz"))
            was = json.loads(str(old.pop("bones")))
            assert all(k in was for k in names), "a new part has to be collected with its whole region"
            names, out = {**was, **names}, {**old, **out}
        np.savez_compressed(f"{OUT}/follow_{region}.npz", bones=np.array(json.dumps(names)), **out)
        print(region, "parts and levels", len(names), "kB", os.path.getsize(f"{OUT}/follow_{region}.npz") // 1000)
