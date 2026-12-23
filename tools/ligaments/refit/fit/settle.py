"""settle.py : the arm's finished ligaments on the wrist that was set right (tools/wrist: README.md, moved.py; place.py). Once only.
The ligaments between the bones of the hand go along as they are, by the one shift of the hand; those that run over the wrist (LAID) are laid anew (fit_wrist.py, fit_hand.py, lv.py); every other ligament of the arm stays, to the
last point. So the whole region need not be fitted again, and what was looked at and found good stays that way.

python settle.py place          shapes/upper_limb.npz takes in both, shapes/follow_upper_limb.npz the shift (its stored points go along, the shares stay)
python settle.py tuck LEVEL     tuck.py and specks.py for these two, under the tendons as they lie now > WORK/settle_LEVEL.pkl (the three levels side by side)
python settle.py apply          these moves, and the undersides end inside the sheet they lie on (under.py)
then the models, the movement (follow_region.py upper_limb LEVEL wrist) and
python settle.py shares [GROUP] shapes/follow_upper_limb.npz takes the shares of the parts laid anew from it (and of a GROUP worked out again: shoulder); then the crumbs (crumbs.py) as always"""

import sys, os, json, pickle
import numpy as np
from paths import WORK, REPO

sys.path.insert(0, os.path.join(REPO, "tools", "ligaments", "refit"))
sys.path.insert(0, os.path.join(REPO, "tools", "wrist"))
SHAPES = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
P, S = f"{SHAPES}/upper_limb.npz", f"{SHAPES}/follow_upper_limb.npz"
LEVELS = ("full", "medium", "low")
LAID = [
    f"lig.{k}_r"
    for k in """wrist_capsule radial_collateral_wrist ulnar_collateral_wrist distal_radioulnar_disc palmar_radioulnar dorsal_radioulnar palmar_ulnocarpal dorsal_ulnocarpal palmar_radiocarpal dorsal_radiocarpal
    dorsal_intercarpal palmar_intercarpal radiate_carpal interosseous_intercarpal pisohamate pisometacarpal""".split()
]
HAND = 853.0  # mm: what ended below this height in the old place, and is not laid anew, holds only bones of the hand
MARK = "mark/wrist"
# a side of a strap that had lost its straight line on a light level: place, how far round it, how far its points go (mm)
LINE = {
    ("medium", "lig.radial_collateral_wrist_r"): [((-285.6, 855.35, 28.45), 0.6, (0, -0.75, -0.4))],
    ("low", "lig.radial_collateral_wrist_r"): [((-285.5, 855.25, 28.4), 0.6, (0, -0.7, -0.4))],
}


def save(path, D):
    np.savez_compressed(path, **{k: D[k] for k in sorted(D)})


def place():
    import collect, moved

    X, Y = dict(np.load(P)), dict(np.load(S))
    assert MARK not in X, "the hand's ligaments went along already: every place may be moved once only"
    new = collect.take(["wrist", "hand"])
    shift = np.array(moved.HAND, float)
    n = {}
    for lv in LEVELS:
        for k in LAID:
            for q in "vfo":
                X[f"{lv}/{k}__{q}"] = new[f"{lv}/{k}__{q}"]
        go = [k for k in X if k.startswith(lv + "/") and k.endswith("__v") and k[len(lv) + 1 : -3] not in LAID and X[f"full/{k[len(lv) + 1:]}"][:, 1].max() * 1000 < HAND + (0 if lv == "full" else shift[1])]
        for k in go:
            X[k] = (X[k].astype(float) + shift / 1000).astype(np.float32)
            a = k[:-3].replace("/", "|") + "|v"
            Y[a] = (X[k][nearest(Y[a].astype(float) - 0, (X[k].astype(float) * 1000 - shift))].astype(float) * 1000).astype(np.float32)
        n[lv] = sorted(k[len(lv) + 1 : -3] for k in go)
    assert n["full"] == n["medium"] == n["low"], n
    X[MARK] = np.array(" ".join(n["full"]))
    save(P, X)
    save(S, Y)
    print("laid anew", len(LAID), "gone along with the hand", len(n["full"]), n["full"])


def nearest(a, b):
    """the index in b of every point of a, at the same place"""
    from scipy.spatial import cKDTree

    d, i = cKDTree(b).query(a)
    assert d.max() < 0.02, d.max()
    return i


def hand(X):
    """the ids that went along with the hand: their marks in the file"""
    return [k for k in str(X[MARK]).split() if k]


def tuck(lv):
    import tuck as tk, specks

    free = {*LAID, *hand(np.load(P))}
    N = tk.shapes("upper_limb", lv)
    J = ["wrist", "hand", "fingers", "plates"]
    tk.STAY |= {k[4:] for k in set(N) - free}
    old = tk.balls
    tk.balls = lambda joints, lv: old(joints, lv, N)
    V = {k: v for k, v in tk.tuck("upper_limb", lv, J).items() if k in free}
    pickle.dump(V, open(f"{WORK}/tuck_upper_limb_{lv}_settle.pkl", "wb"))  # (specks.py starts from it)
    D = specks.clean("upper_limb", lv, J, only=free)
    pickle.dump((V, D), open(f"{WORK}/settle_{lv}.pkl", "wb"))


def apply():
    from under import lift

    X, Y = dict(np.load(P)), dict(np.load(S))
    assert MARK in X and "mark/settled" not in X
    free = [*LAID, *hand(X)]
    for lv in LEVELS:
        V, D = pickle.load(open(f"{WORK}/settle_{lv}.pkl", "rb"))
        Q = {k[len(lv) + 1 : -3]: (X[k].astype(float) * 1000, X[k[:-3] + "__f"].astype(np.int64), X[k[:-3] + "__o"] > 0) for k in X if k.startswith(lv + "/") and k.endswith("__v")}
        Q0 = {k: x[0] for k, x in Q.items()}
        for k in free:
            Q[k] = ((V[k] if k in V else Q[k][0]) + D.get(k, 0), *Q[k][1:])
            for p, far, move in LINE.get((lv, k), ()):
                i = np.linalg.norm(Q0[k] - p, axis=1) < far
                assert i.any(), (lv, k)
                Q[k][0][i] += move
        L = {k: v for k, v in lift(Q).items() if k in free}
        n = 0
        for k in free:
            v = L[k] if k in L else Q[k][0]
            X[f"{lv}/{k}__v"] = (v / 1000).astype(np.float32)
            if k not in LAID:  # (the points of its movement shares go along)
                a = f"{lv}|{k}|v"
                Y[a] = v[nearest(Y[a].astype(float), Q0[k])].astype(np.float32)
                n += int((np.linalg.norm(v - Q0[k], axis=1) > 0.01).sum())
        print(lv, len(V), "parts give way under tendons,", len(D), "raised over tiny spots,", len(L), "undersides lifted; points moved in the parts that went along:", n)
    X["mark/settled"] = np.array([1], np.uint8)
    save(P, X)
    save(S, Y)


def shares(*groups):
    """from follow_collect.py's result the wrist's parts alone, and those of the groups that were worked out again (shoulder: when the movements of its joints had changed)"""
    import subprocess

    old = dict(np.load(S))
    subprocess.run([sys.executable, os.path.join(REPO, "tools/ligaments/refit/fit/follow_collect.py"), "upper_limb"], check=True)
    new = dict(np.load(S))
    a, b = json.loads(str(old["bones"])), json.loads(str(new["bones"]))
    parts = [*LAID, *(k for g in groups for k in pickle.load(open(f"{WORK}/fw_upper_limb_{g}_full.pkl", "rb"))["parts"])]
    for lv in LEVELS:
        for k in parts:
            q = f"{lv}|{k}"
            a[q] = b[q]
            for x in "viw":
                old[f"{q}|{x}"] = new[f"{q}|{x}"]
    old["bones"] = np.array(json.dumps(a))
    np.savez_compressed(S, **old)
    print("shares of", len(parts), "parts taken over; parts and levels", len(a))


if __name__ == "__main__":
    a = sys.argv[1:]
    dict(place=place, tuck=tuck, apply=apply, shares=shares)[a[0]](*a[1:])
