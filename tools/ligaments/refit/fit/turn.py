"""turn.py level BONE KEEP PART.. | firm BONE PART X,Y,Z SHARE WIDE : last touches to how ligaments of the arm go along with their bones. Only shares change (shapes/follow_upper_limb.npz), no shape

    turn.py level radius_r annular_radius_r elbow_capsule_r radial_collateral_elbow_r
    turn.py firm ulna_r elbow_capsule_r -219.3,1096,-19 0.3 8

level: how far the light models of a part turn with BONE is taken from the full model. The shares are worked out on every level for itself, and with the few points of a light model a wall can come out
going along with a turning bone far more than on the full one: the front of the elbow's capsule went a third of the way with the radius, sank into the joint when the forearm turned, and let the cartilage
through (74 mm2 on the medium level, none on the full one). BONE's share at each point becomes the full model's (even over WIDE), what it gives up goes to the bone the point follows beside it, and the
share of the bone above the joint stays: so the part bends as before. Close to the ligament KEEP the points stay as they were, their moves fit its own.
firm: round a place (mm, at rest) a wall goes along more with BONE, on every level: the points there give up SHARE of what the other bones have, less with the distance (a bell of this width, mm). The tip of
the ulna's coronoid process came through the front of the elbow's capsule when the elbow bent and the forearm turned at once.
Both faces of a wall go alike in both."""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

AT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shapes")
WIDE, NEAR = 2.5, (7.0, 14.0)  # mm: how even the full model's share is taken; to the first of these from KEEP nothing changes, from the second on all
S, N = np.load(f"{AT}/upper_limb.npz"), dict(np.load(f"{AT}/follow_upper_limb.npz"))
BONES = json.loads(str(N["bones"]))


def read(level, part):
    """points (mm), the point of the outer face each belongs to, the normals there, and each point's shares (they are listed in another order than the shape's points)"""
    key = f"{level}|{part}"
    v, f, o = (S[f"{level}/{part}__{k}"] for k in "vfo")
    v, o = v.astype(float) * 1000, o == 1
    fo, top = f[o[f].all(1)], np.nonzero(o)[0]
    n = np.zeros_like(v)
    np.add.at(n, fo.ravel(), np.repeat(np.cross(v[fo[:, 1]] - v[fo[:, 0]], v[fo[:, 2]] - v[fo[:, 0]]), 3, axis=0))
    mate = np.where(o, np.arange(len(v)), top[cKDTree(v[top]).query(v)[1]])
    w = N[key + "|w"] / 65535.0
    x = np.zeros((len(v), len(BONES[key])))
    for j, a in enumerate((w[:, 0], w[:, 1], 1 - w.sum(1))):
        np.add.at(x, (np.arange(len(v)), N[key + "|i"][:, j].astype(int)), a)
    d, at = cKDTree(N[key + "|v"].astype(float)).query(v)
    assert d.max() < 0.03, f"{part}: its shares belong to another shape"
    return v, mate, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], x[at]


def write(level, part, v, was, x):
    key = f"{level}|{part}"
    by = np.abs(x - was).max(1)
    print(level, part[4:], f"{(by > 0.05).sum()} of {len(v)} points go otherwise, by a share of {by.max():.2f} at most")
    x = x[cKDTree(v).query(N[key + "|v"].astype(float))[1]]
    i = np.argsort(-x, axis=1, kind="stable")[:, :3]
    w = np.round(np.take_along_axis(x, i, 1)[:, :2] * 65535).astype(int)
    w[:, 1] = np.minimum(w[:, 1], 65535 - w[:, 0])
    N[key + "|i"], N[key + "|w"] = i.astype(N[key + "|i"].dtype), w.astype(N[key + "|w"].dtype)


def level(bone, keep, *parts):
    for part in ("lig." + p for p in parts):
        V, up, M, full = read("full", part)
        O = np.unique(up)
        for lv in ("medium", "low"):
            names = BONES[f"{lv}|{part}"]
            assert names == BONES[f"full|{part}"] and len(names) == 3, f"{part}: three bones, the same on every level"
            b, first = names.index(bone), 0  # (the bone above the joint is listed first)
            v, mate, n, was = read(lv, part)
            top = np.unique(mate)
            w = np.exp(-0.5 * (np.linalg.norm(v[top][:, None] - V[O][None], axis=2) / WIDE) ** 2) * np.maximum(n[top] @ M[O].T, 0) ** 4 + 1e-12
            new = was[:, b].copy()
            new[top] = (w @ full[O, b]) / w.sum(1)
            near = trimesh.Trimesh(S[f"{lv}/lig.{keep}__v"] * 1000.0, S[f"{lv}/lig.{keep}__f"], process=False)
            q = np.clip((trimesh.proximity.closest_point(near, v)[1] - NEAR[0]) / (NEAR[1] - NEAR[0]), 0, 1)
            new = was[:, b] + (np.minimum(new[mate], 1 - was[:, first]) - was[:, b]) * q * q * (3 - 2 * q)
            x = was.copy()
            x[:, b], x[:, 3 - b - first] = new, 1 - was[:, first] - new
            write(lv, part, v, was, x)


def firm(bone, part, place, share, wide):
    part, c = "lig." + part, np.array([float(x) for x in place.split(",")])
    for lv in ("full", "medium", "low"):
        v, mate, _, was = read(lv, part)
        g = (float(share) * np.exp(-0.5 * (np.linalg.norm(v - c, axis=1) / float(wide)) ** 2))[mate]
        x = was * (1 - g)[:, None]
        x[:, BONES[f"{lv}|{part}"].index(bone)] += g
        write(lv, part, v, was, x)


if __name__ == "__main__":
    {"level": level, "firm": firm}[sys.argv[1]](*sys.argv[2:])
    np.savez_compressed(f"{AT}/follow_upper_limb.npz", **N)
