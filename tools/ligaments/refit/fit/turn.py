"""turn.py BONE KEEP PART.. : how far a ligament's light models turn with a bone, taken from the full model (tools/ligaments/refit, regions of the arm)

    turn.py radius_r annular_radius_r elbow_capsule_r radial_collateral_elbow_r

The shares are worked out on every level for itself, and with the few points of a light model a wall can come out going along with a turning bone far more than on the full one: the front of the
elbow's capsule went a third of the way with the radius, sank into the joint when the forearm turned, and let the cartilage through (74 mm2 on the medium level, none on the full one).
Here BONE's share at each point is the full model's (even over WIDE), what it gives up goes to the bone the point follows beside it, and the share of the bone above the joint stays: so the part bends
as before. Close to the ligament KEEP a capsule's points stay as they were, their moves fit its own. Both faces of the wall go alike. Only shares change, no shape."""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
WIDE, NEAR = 2.5, (1.5, 5.0)  # mm: how even the full model's share is taken; to the first of these from KEEP nothing changes, from the second on all


def read(S, N, bones, level, part):
    """points (mm), which are on the outer face, its normals there, and each point's shares (the shares are listed in another order than the shape's points)"""
    key = f"{level}|{part}"
    v, f, o = (S[f"{level}/{part}__{k}"] for k in "vfo")
    v, o = v.astype(float) * 1000, o == 1
    fo = f[o[f].all(1)]
    n = np.zeros_like(v)
    np.add.at(n, fo.ravel(), np.repeat(np.cross(v[fo[:, 1]] - v[fo[:, 0]], v[fo[:, 2]] - v[fo[:, 0]]), 3, axis=0))
    w = N[key + "|w"] / 65535.0
    x = np.zeros((len(v), len(bones[key])))
    for j, a in enumerate((w[:, 0], w[:, 1], 1 - w.sum(1))):
        np.add.at(x, (np.arange(len(v)), N[key + "|i"][:, j].astype(int)), a)
    d, at = cKDTree(N[key + "|v"].astype(float)).query(v)
    assert d.max() < 0.03, f"{part}: its shares belong to another shape"
    return v, o, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], x[at]


def write(N, level, part, v, x):
    key = f"{level}|{part}"
    x = x[cKDTree(v).query(N[key + "|v"].astype(float))[1]]
    i = np.argsort(-x, axis=1, kind="stable")[:, :3]
    w = np.round(np.take_along_axis(x, i, 1)[:, :2] * 65535).astype(int)
    w[:, 1] = np.minimum(w[:, 1], 65535 - w[:, 0])
    N[key + "|i"], N[key + "|w"] = i.astype(N[key + "|i"].dtype), w.astype(N[key + "|w"].dtype)


def main(bone, keep, parts, region="upper_limb"):
    at = os.path.join(HERE, "..", "shapes")
    S, N = np.load(f"{at}/{region}.npz"), dict(np.load(f"{at}/follow_{region}.npz"))
    bones = json.loads(str(N["bones"]))
    for part in ("lig." + p for p in parts):
        V, O, M, full = read(S, N, bones, "full", part)
        for level in ("medium", "low"):
            names = bones[f"{level}|{part}"]
            assert names == bones[f"full|{part}"] and len(names) == 3, f"{part}: three bones, the same on every level"
            b, first = names.index(bone), 0  # (the bone above the joint is listed first)
            rest = 3 - b - first
            v, o, n, was = read(S, N, bones, level, part)
            top = np.nonzero(o)[0]
            mate = np.where(o, np.arange(len(v)), top[cKDTree(v[top]).query(v)[1]])
            w = np.exp(-0.5 * (np.linalg.norm(v[top][:, None] - V[O][None], axis=2) / WIDE) ** 2) * np.maximum(n[top] @ M[O].T, 0) ** 4 + 1e-12
            new = was[:, b].copy()
            new[top] = (w @ full[O, b]) / w.sum(1)
            new = np.minimum(new[mate], 1 - was[:, first])
            if "_capsule" in part:
                near = trimesh.Trimesh(S[f"{level}/lig.{keep}__v"] * 1000.0, S[f"{level}/lig.{keep}__f"], process=False)
                q = np.clip((trimesh.proximity.closest_point(near, v)[1] - NEAR[0]) / (NEAR[1] - NEAR[0]), 0, 1)
                new = was[:, b] + (new - was[:, b]) * q * q * (3 - 2 * q)
            x = was.copy()
            x[:, b], x[:, rest] = new, 1 - was[:, first] - new
            write(N, level, part, v, x)
            print(level, part[4:], f"{(np.abs(x - was).max(1) > 0.05).sum()} of {len(v)} points turn otherwise, by a share of {np.abs(x - was).max():.2f} at most")
    np.savez_compressed(f"{at}/follow_{region}.npz", **N)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
