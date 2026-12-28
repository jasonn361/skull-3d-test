"""cord.py : the upper end of the anterior longitudinal ligament, on all three levels (after fit_spine.py and fit_neck.py; fit_neck.py makes the membrane behind it).
From the body of the axis up to the tubercle of the atlas the ligament is a rounded cord in the midline (Gray; Kenhub: narrow at its upper end); the source draws it 15 mm wide up there. Everything
below the axis stays as it is. The points of the end go inwards onto the ligament's own two faces, then forwards where the membrane between atlas and axis lies behind it. Points only move, their number
and order stay, so the shares count further: the points in shapes/follow_vertebral_column.npz move along. Does nothing to an end that is narrow already."""

import os
import numpy as np
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from eng import Solid, vnormals
from follow_region import bones
from paths import REPO

PART, BEHIND = "lig.anterior_longitudinal", "lig.anterior_atlantoaxial"
HALF = [(1519.0, 7.8), (1523.0, 6.9), (1528.0, 5.75), (1532.0, 4.85), (1535.0, 4.05), (1537.5, 3.4), (1541.5, 3.1)]  # height (y, mm), half the width there; the source's is 7.8
OVER, ROOM, SOFT = 0.45, 0.12, 0.3  # mm: the outer face over the bone (half its thickness, as in fit_spine.py), the inner one before the membrane; less for each mm to the side


def on_face(v, f, x, way):
    """the depth (z) of a face at these places (x, y), looked at from in front (way -1) or from behind (1); not a number where it has none"""
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    h = sc.run(np.c_[x[:, :2], np.full(len(x), -200.0 * way)].astype(np.float32), np.tile((0.0, 0.0, float(way)), (len(x), 1)).astype(np.float32), output=1)
    return np.where(h["primID"] >= 0, way * (h["tfar"] - 200.0), np.nan)


def cord(v, f, top, bones, behind):
    """v: mm; top: the points of the outer face; bones, behind: what it lies on"""
    y, w = np.array(HALF).T
    q = v[:, 1] > y[0]
    to = v.copy()
    to[q, 0] *= np.interp(v[q, 1], y, w) / w[0]
    for face, way in ((top, -1), (~top, 1)):
        i = np.nonzero(q & face)[0]
        z = on_face(v, f, to[i], way)
        ok = np.isfinite(z) & (np.abs(z - v[i, 2]) < 2.5)  # (not at the end itself, where the ligament turns onto the bone)
        to[i[ok], 2] = z[ok]
    # what is between the moved points comes to lie in front of bone and membrane again: outwards, both faces alike, softly towards the sides
    i, f0 = np.nonzero(q)[0], f[q[f].any(1)]
    mate = np.nonzero(top)[0][cKDTree(to[top]).query(to[i])[1]]
    far = np.linalg.norm(to[i][:, None] - to[i][None], axis=2)
    k = np.array([(a, b, 4 - a - b) for a in range(5) for b in range(5 - a)]) / 4
    outer = top[f0].all(1)
    for _ in range(12):
        need = np.zeros(len(v))
        for g, wall, room in ((f0[outer], bones, OVER), (f0[~outer], behind, ROOM)):
            h = room - wall.sd(np.einsum("ki,fij->fkj", k, to[g]).reshape(-1, 3))[0].reshape(len(g), -1)
            for c in range(3):
                np.maximum.at(need, g[:, c], np.where(k[:, c] > 0.2, h, 0).max(1))
        if need.max() < 0.02:
            break
        n = vnormals(to, f[top[f].all(1)])[mate]
        to[i] += n * np.maximum(need[i][None] - SOFT * far, 0).max(1)[:, None] * 0.8
    print("  points", int(q.sum()), "moved up to %.1f mm; still missing in front of bone and membrane: %.2f mm" % (np.linalg.norm(to - v, axis=1).max(), need.max()))
    return to


if __name__ == "__main__":
    d = os.path.join(REPO, "tools", "ligaments", "refit", "shapes")
    files = [os.path.join(d, x) for x in ("vertebral_column.npz", "follow_vertebral_column.npz")]
    S, N = (dict(np.load(p)) for p in files)
    for l in ("full", "medium", "low"):
        a, b = f"{l}/{PART}__", f"{l}/{BEHIND}__"
        v = S[a + "v"].astype(float) * 1000
        if np.abs(v[v[:, 1] > 1536, 0]).max() < 5:
            print(l, "narrow already")
            continue
        print(l)
        B = bones(l)[0]
        on = Solid([(np.asarray(B[x][0], float), np.asarray(B[x][1], np.int64)) for x in ("atlas", "axis")])
        new = cord(v, S[a + "f"].astype(np.int64), S[a + "o"] == 1, on, Solid([(S[b + "v"].astype(float) * 1000, S[b + "f"].astype(np.int64))]))
        k = f"{l}|{PART}|v"
        far, i = cKDTree(v).query(N[k].astype(float))
        assert far.max() < 0.03, "its shares belong to another shape"
        S[a + "v"], N[k] = (new / 1000).astype(S[a + "v"].dtype), new[i].astype(N[k].dtype)
    [np.savez_compressed(p, **x) for p, x in zip(files, (S, N))]
