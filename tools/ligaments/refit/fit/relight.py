"""relight.py REGION PART LEVEL COUNT : a light version (medium, low) of a part made of many separate plates or bands, drawn again from the full one, body by body.
One simplification over a whole part shares the triangles out badly: on the lightest level one interspinous plate kept four triangles and stood 10 mm short of its edge, others kept forty. Here each
body gets COUNT triangles, more only where it would lie further than NEAR from the full shape, and its movement (the shares) from the place of the full shape it lies on. check_levels.py measures it."""

import os
import sys
import json
import numpy as np
import igl
from scipy.spatial import cKDTree
from fields import simp
from lift import split
from paths import REPO

NEAR = {"medium": 1.2, "low": 2.0}  # mm


def apart(a, b):
    """how far two shapes lie from each other at most, both ways"""
    return max(float(np.sqrt(igl.point_mesh_squared_distance(x[0], y[0], y[1])[0].max())) for x, y in ((a, b), (b, a)))


def light(v, f, count, near):
    while True:
        a, b = simp(v, f, count)
        if count >= len(f) or (len(b) and apart((v, f), (a, b)) <= near):
            return a, b
        count += 4


def shares(p, v, f, ids, w):
    """the shares of places on a shape: those of the corners around them. ids, w: three bones and two shares for each point of the shape (the third is what is left)"""
    _, j, c = igl.point_mesh_squared_distance(p, v, f)
    t = f[j]
    bary = igl.barycentric_coordinates(*(np.ascontiguousarray(x) for x in (c, v[t[:, 0]], v[t[:, 1]], v[t[:, 2]])))
    full = np.zeros((len(v), int(ids.max()) + 1))
    w = w / 65535.0
    for k, x in enumerate((w[:, 0], w[:, 1], np.maximum(0, 1 - w.sum(1)))):
        np.add.at(full, (np.arange(len(v)), ids[:, k]), x)
    x = np.einsum("nk,nkb->nb", np.clip(bary, 0, 1), full[t])
    i = np.argsort(-x, 1, kind="stable")[:, :3]
    i = np.pad(i, ((0, 0), (0, 3 - i.shape[1])))
    s = np.take_along_axis(x, i, 1)
    if x.shape[1] < 3:
        s[:, x.shape[1] :] = 0
    s /= s.sum(1)[:, None]
    return i.astype(ids.dtype), np.round(s[:, :2] * 65535).astype(np.uint16)


if __name__ == "__main__":
    region, part, level, count = sys.argv[1], "lig." + sys.argv[2], sys.argv[3], int(sys.argv[4])
    d = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
    files = [os.path.join(d, x) for x in (f"{region}.npz", f"follow_{region}.npz")]
    S, N = (dict(np.load(p)) for p in files)
    v, f = S[f"full/{part}__v"].astype(float) * 1000, S[f"full/{part}__f"].astype(np.int64)
    assert (S[f"full/{part}__o"] == 1).all(), "a part with an inner face: its faces have to be drawn apart (W.level in world.py)"
    P, T, n = [], [], 0
    for ix in split(v, f):
        to = np.full(len(v), -1)
        to[ix] = np.arange(len(ix))
        g = to[f]
        a, b = light(v[ix], g[(g >= 0).all(1)], count, NEAR[level])
        P.append(a)
        T.append(b + n)
        n += len(a)
    P, T = np.vstack(P), np.vstack(T)
    k, old = f"full|{part}|", (S[f"{level}/{part}__v"].astype(float) * 1000, S[f"{level}/{part}__f"].astype(np.int64))
    far, i = cKDTree(N[k + "v"].astype(float)).query(v)
    assert far.max() < 0.03, "its shares belong to another shape"
    print(f"{level} {part}: {len(old[1])} triangles, {apart((v, f), old):.1f} mm from the full shape > {len(T)}, {apart((v, f), (P, T)):.1f} mm")
    ids, w = shares(P, v, f, N[k + "i"][i], N[k + "w"][i])
    a, b = f"{level}/{part}__", f"{level}|{part}|"
    S[a + "v"], S[a + "f"], S[a + "o"] = (P / 1000).astype(S[a + "v"].dtype), T.astype(S[a + "f"].dtype), np.ones(len(P), S[a + "o"].dtype)
    N[b + "v"], N[b + "i"], N[b + "w"] = P.astype(N[b + "v"].dtype), ids, w
    names = json.loads(str(N["bones"]))
    names[f"{level}|{part}"] = names[f"full|{part}"]
    N["bones"] = np.array(json.dumps(names))
    if not os.environ.get("DRY"):
        [np.savez_compressed(p, **x) for p, x in zip(files, (S, N))]
