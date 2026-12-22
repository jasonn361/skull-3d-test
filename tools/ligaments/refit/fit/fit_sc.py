"""Sternoclavicular joint. The disc lies in the space between the two bones and ends on the capsule all round; the ligaments lie on the capsule."""

from world import *
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
import trimesh
from unfold import folded

B = "bone:clavicle_r+manubrium+rib_1_r+cartilage.costal_1_r"
R = "room:clavicle_r+manubrium+rib_1_r+cartilage.costal_1_r|cart.sternal_end_of_clavicle_r"
CAP = "sternoclavicular_capsule_r"


def cross(solid, ax, val):
    n = np.zeros(3)
    n[ax] = 1
    return trimesh.intersections.mesh_plane(trimesh.Trimesh(solid.v, solid.f, process=False), n, n * val).reshape(-1, 3)


def string(P, a, b, up, n=60):
    """a string pulled tight from a to b over the points P of a plane, on the side that `up` looks to"""
    e = (b - a) / np.linalg.norm(b - a)
    u = up - e * (up @ e)
    u /= np.linalg.norm(u)
    x = (P - a) @ e
    y = (P - a) @ u
    L = np.linalg.norm(b - a)
    k = (x > 0) & (x < L) & (y > 0)
    q = np.vstack([[0, 0], [L, 0], np.stack([x[k], y[k]], 1)])
    if len(q) > 3:
        h = q[ConvexHull(q).vertices]
        h = h[np.argsort(h[:, 0])]
        h = h[(h[:, 1] > 1e-6) | (h[:, 0] < 1e-6) | (h[:, 0] > L - 1e-6)]
    else:
        h = q[:2]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    return a + np.interp(t, d, h[:, 0])[:, None] * e + np.interp(t, d, h[:, 1])[:, None] * u


def ribbon(rows):
    """a sheet through rows of points"""
    Q = np.array(rows)
    m, n = Q.shape[:2]
    r, c = np.mgrid[: m - 1, : n - 1]
    i = (r * n + c).ravel()
    return Q.reshape(-1, 3), np.vstack([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])


def turned(v, f, d):
    return (v, f) if (fnormals(v, f)[0] @ np.asarray(d, float) * fnormals(v, f)[1]).sum() > 0 else (v, f[:, ::-1])


def even_end(W, pid, bones, sig=2.8, reach=3.5):
    """the capsule's end inside the bones of the trunk, which are not there when the arm is shown alone: its border follows a smooth line instead of every edge of these bones"""
    r = W.parts[pid]
    k = r["skins"][0]
    v, f = k["v"], k["f"]
    S = W.solid(bones)
    b = border(v, f)
    nx = dict(map(tuple, b))
    u = set(nx)
    D = np.zeros_like(v)
    P = []
    while u:
        a = u.pop()
        L = [a]
        c = nx[a]
        while c in u:
            u.discard(c)
            L.append(c)
            c = nx[c]
        p = v[L]
        if len(L) < 12 or (S.sd(p)[0] < 0.5).mean() < 0.6:
            continue
        d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
        t = np.r_[0, np.cumsum(d)]
        n = int(t[-1] / 0.15)
        x = np.linspace(0, t[-1], n, endpoint=False)
        q = np.stack([np.interp(x, t, np.r_[p[:, i], p[:1, i]]) for i in range(3)], 1)
        q = ndi.gaussian_filter1d(q, sig / (t[-1] / n), axis=0, mode="wrap")
        g = np.stack([np.interp(t[:-1], x, q[:, i], period=t[-1]) for i in range(3)], 1)
        D[L] = g - p
        P.append(L)
    if P:
        L = np.concatenate(P)
        d, i = cKDTree(v[L]).query(v)
        w = 1 - np.clip(d / reach, 0, 1)
        v += D[L][i] * (w * w * (3 - 2 * w))[:, None]
        r["V"] = v.copy()
        W.put(pid, r)
        W.say(
            pid,
            "border inside the trunk bones evened, moved by up to",
            round(float(np.linalg.norm(D, axis=1).max()), 2),
            "folded",
            int(folded(v, f).sum()),
        )


def fit(W):
    g = raw("upper_limb")
    o, _ = outer_face(*g(CAP), W.solid(B))
    cap = refine(*o, 1.2)
    W.say("capsule outer face", len(o[1]), "of", len(g(CAP)[1]))
    W.plate("sternoclavicular_disc_r", "room:clavicle_r|cart.sternal_end_of_clavicle_r", "bone:manubrium+rib_1_r+cartilage.costal_1_r", cap)
    W.skin(CAP, B, on=[(R, 0.45), ("part:sternoclavicular_disc_r", 0.3)], src=o, L=1.2, m=0.4, n=50)
    even_end(W, CAP, "bone:manubrium+rib_1_r+cartilage.costal_1_r")
    # beside the capsule, not through it: 4 mm further along the first costal cartilage and the clavicle's costal tuberosity
    v, f = refine(*g("costoclavicular_r"), 1.0)
    G = Grid(v.min(0) - 6, v.max(0) + 3, 0.35)
    s = Solid([(v + [-4.2, 0.2, 0], f)])
    t = W.tops(CAP)[0]
    h, l = G.at(t)
    W.shape(
        "costoclavicular_r",
        *simp(*G.mesh(np.maximum(G.sd(s) - 0.3, np.where(l < 2, 0.5 - h, -9)), blur=0.6, minvol=20), 2000),
        on=[],
        under=[],
    )
    W.band("anterior_sternoclavicular_r", B, on=[(R, 0.5)], under=[CAP])
    W.band("posterior_sternoclavicular_r", B, on=[(R, 0.5)], under=[CAP])
    # from one clavicle to the other over the notch of the sternum: the source goes straight through the capsule into the joint; here it runs over the top of it to the upper edge of the clavicle's end
    v, f = g("interclavicular_r")
    P = W.parts[CAP]
    Q = Solid([(P["V"], P["F"])])
    bone = W.solid(B)
    e = cross(Solid([(v, f)]), 0, -0.6)
    e = e[np.argsort(e[:, 2])]
    bz = np.arange(e[:, 2].min() + 0.2, e[:, 2].max(), 0.5)
    y0 = np.array([e[np.abs(e[:, 2] - z) < 0.8][:, 1].max() if (np.abs(e[:, 2] - z) < 0.8).any() else np.nan for z in bz])
    k = ~np.isnan(y0)
    y0 = lambda z, bz=bz[k], y=y0[k]: np.interp(z, bz, y)
    W.say(
        "interclavicular at the midline z",
        round(e[:, 2].min(), 1),
        round(e[:, 2].max(), 1),
        "y",
        [round(float(y0(z)), 1) for z in (31, 34, 37, 40, 43)],
    )
    out = []
    for z in np.arange(31.0, 43.6, 0.9):
        X = np.vstack([cross(Q, 2, z), cross(bone, 2, z)])
        cl = cross(W.solid("bone:clavicle_r"), 2, z)
        top = cl[(cl[:, 0] > -24.5) & (cl[:, 0] < -17)]
        b = top[np.argmax(top[:, 1] + 0.35 * top[:, 0])] + np.array([-1.2, 0.3, 0])
        a = np.array([0.0, y0(z), z])
        out.append(string(X[X[:, 1] > 1396], a, b, np.array([1.0, 1.4, 0]), 44))
    q = turned(*ribbon(out), (0.5, 1, 0.2))
    W.band(
        "interclavicular_r",
        B,
        on=[(R, 0.5)],
        under=[CAP, "anterior_sternoclavicular_r", "posterior_sternoclavicular_r"],
        src=q,
        faces=lambda v, f: [(v, f)],
        lay=3.0,
        short=0,
    )


TARGETS = {
    "full": dict(
        sternoclavicular_disc_r=300,
        sternoclavicular_capsule_r=800,
        costoclavicular_r=120,
        anterior_sternoclavicular_r=300,
        posterior_sternoclavicular_r=240,
        interclavicular_r=260,
    ),
    "medium": dict(
        sternoclavicular_disc_r=180,
        sternoclavicular_capsule_r=520,
        costoclavicular_r=72,
        anterior_sternoclavicular_r=200,
        posterior_sternoclavicular_r=160,
        interclavicular_r=170,
    ),
    "low": dict(
        sternoclavicular_disc_r=110,
        sternoclavicular_capsule_r=240,
        costoclavicular_r=36,
        anterior_sternoclavicular_r=100,
        posterior_sternoclavicular_r=90,
        interclavicular_r=90,
    ),
}
if __name__ == "__main__":
    W = World("upper_limb", members=["upper_limb", "thorax"], room=["upper_limb"])
    fit(W)
    W.save(f"{WORK}/sc.world")
    W.dump(f"{WORK}/sc_fit.pkl")
