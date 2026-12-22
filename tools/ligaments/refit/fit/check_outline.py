"""check_outline.py REGION [level] [root] [part ...] : where the visible outline of a ligament ends in a thin spike or a notch (narrower than 2 x R mm) on the bone or on a deeper ligament, or against empty space.
Seen from 26 sides, straight on. Prints per part how many places and how much area (mm2); saves the places to ragged_<tag>_<region>_<level>.pkl in the working folder
"""

import sys, pickle, itertools, collections
from paths import WORK, REPO
import geo, numpy as np, scipy.ndimage as nd
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree

R, PX = 1.2, 0.3
MEM = dict(
    lower_limb=["lower_limb"],
    upper_limb=["upper_limb"],
    thorax=["thorax", "vertebral_column"],
    vertebral_column=["vertebral_column", "skull", "pelvis"],
    larynx=["larynx_cartilages", "skull"],
    pelvis=["pelvis", "vertebral_column"],
    skull=["skull"],
)


def load(region, lv, root):
    P = {}
    for m in MEM[region]:
        try:
            P.update({k: geo.weld(*x) for k, x in geo.region(m, lv, root).items()})
        except Exception as e:
            print("no", m, e)
    L = {k: geo.weld(*x) for k, x in geo.region(region + "_ligaments", lv, root).items()}
    if region in ("vertebral_column", "thorax", "pelvis"):
        for m in ("vertebral_column", "thorax", "pelvis"):
            if m != region:
                P.update({k: geo.weld(*x) for k, x in geo.region(m + "_ligaments", lv, root).items()})
    return P, L


DIR = [np.array(d, float) / np.linalg.norm(d) for d in itertools.product((-1, 0, 1), repeat=3) if any(d)]
yy, xx = np.mgrid[-5:6, -5:6]
DISC = (yy**2 + xx**2) <= (R / PX) ** 2


def places(k, A, out=None):
    v, f = A[k]
    lo, hi = v.min(0) - 3, v.max(0) + 3
    T = []
    O = []
    ks = list(A)
    for i, q in enumerate(ks):
        w, g = A[q]
        if (w.max(0) < lo - 60).any() or (w.min(0) > hi + 60).any():
            continue
        T.append(w[g])
        O.append(np.full(len(g), i))
    T = np.vstack(T).astype(np.float32)
    O = np.concatenate(O)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, T)
    me = ks.index(k)
    c = (lo + hi) / 2
    found = []
    for d in DIR:
        up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
        x = np.cross(up, d)
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        q = (v - c) @ np.c_[x, y]
        a, b = q.min(0) - 2, q.max(0) + 2
        W, H = np.ceil((b - a) / PX).astype(int) + 1
        uu, ww = np.meshgrid(a[0] + np.arange(W) * PX, a[1] + np.arange(H) * PX)
        D = 150.0
        o = (c + d * D + uu[..., None] * x + ww[..., None] * y).reshape(-1, 3).astype(np.float32)
        h = sc.run(o, np.tile(-d, (len(o), 1)).astype(np.float32), output=1)
        p = h["primID"].reshape(H, W)
        t = np.where(p >= 0, h["tfar"].reshape(H, W), 1e4)
        ID = np.where(p >= 0, O[np.maximum(p, 0)], -1)
        M = ID == me
        if M.sum() < 30:
            continue
        body = nd.binary_dilation(nd.binary_erosion(M, DISC, border_value=1), DISC)
        thin = M & ~body
        lb, n = nd.label(thin)
        near = nd.binary_dilation(body)
        face = np.where(p >= 0, np.abs(N[np.maximum(p, 0)] @ d), 0)
        if not n:
            continue
        # something in front of it (not touching) cuts the outline: not its own border
        tn = nd.minimum_filter(np.where(M, 1e4, t), 3)
        front = M & (tn < t - 0.6)
        area = np.bincount(lb.ravel(), minlength=n + 1)[1:] * PX * PX
        ob = nd.find_objects(lb)
        for z in np.nonzero(area > 0.5)[0]:
            g = lb[ob[z]] == z + 1
            if front[ob[z]][g].mean() > 0.12 or not near[ob[z]][g].any() or face[ob[z]][g].mean() < 0.6:
                continue  # (seen flat, and on a wider body: a cord is thin by nature)
            s = ob[z]
            r, cc = np.nonzero(g)
            r = r + s[0].start
            cc = cc + s[1].start
            pt = o.reshape(H, W, 3)[r, cc] - d * t[r, cc][:, None]
            found.append((area[z], pt.mean(0), d, k))
    # one place seen from several sides counts once
    found.sort(key=lambda z: -z[0])
    keep = []
    for z in found:
        if all(np.linalg.norm(z[1] - q[1]) > 2.5 for q in keep):
            keep.append(z)
    return keep


if __name__ == "__main__":
    region = sys.argv[1]
    lv = sys.argv[2] if len(sys.argv) > 2 else "full"
    root = sys.argv[3] if len(sys.argv) > 3 else REPO
    only = sys.argv[4:]
    P, L = load(region, lv, root)
    A = {**P, **L}
    tag = "live" if "main" in root or "live" in root else "new"
    res = {}
    for k in only or L:
        res[k] = places(k, A)
    tot = sum(z[0] for r in res.values() for z in r)
    print(region, lv, tag, "places", sum(len(r) for r in res.values()), "mm2 %.0f" % tot)
    for k, r in sorted(res.items(), key=lambda q: -sum(z[0] for z in q[1])):
        if r:
            print(
                "  %-52s %3d places %6.1f mm2" % (k, len(r), sum(z[0] for z in r)),
                [(round(float(z[0]), 1), z[1].round().astype(int).tolist()) for z in r[:4]],
            )
    pickle.dump(res, open(f"{WORK}/ragged_{tag}_{region}_{lv}.pkl", "wb"))
