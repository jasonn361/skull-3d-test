"""The small joints of the spine and the ligaments between skull, atlas and axis that the source atlas lacks. They are laid into the finished world of fit_spine.py (spine.world):
capsules of the facet joints (C2 to the sacrum), of the two lateral joints between atlas and axis and of the two between atlas and skull.
A capsule is the skin at an even distance round the joint cartilage of both bones (REFIT_CARTILAGES), from the edge of the one joint surface to the edge of the other
(radiopaedia facet-joint-capsule, kenhub zygapophyseal-joints: attached to the edges of the joint facets of both neighbouring processes)."""

import os, sys
from world import *
from ruled import ruled, along
from skimage import measure
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import geo
from paths import CARTILAGES
from fit_spine import V_, low_edge, on_disc

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
import shapes

FACETS = V_[1:]  # axis to sacrum
B = "bone:" + "+".join(V_ + ["occipital_bone"])


def pieces(v, f):
    """the loose pieces of a mesh, whose seams may be split"""
    key = np.unique(np.round(v, 3), axis=0, return_inverse=True)[1].ravel()
    e = np.vstack([key[f][:, :2], key[f][:, 1:]])
    lb = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(key.max() + 1,) * 2), directed=False)[1][key]
    return [compact(v, f[lb[f[:, 0]] == i]) for i in np.unique(lb[f[:, 0]])]


def facing(W, region, ids, bones):
    """{bone: [cartilage sheets on it]} for the sheets of these parts"""
    C = geo.region(region, "full", CARTILAGES)
    T = {b: cKDTree(refine(*W.mesh(b), 1.2)[0]) for b in bones}
    out = {}
    for i in ids:
        for v, f in pieces(*C[i]):
            b = min(bones, key=lambda k: np.median(T[k].query(v)[0]))
            out.setdefault(b, []).append((v, f))
    return out


def balloon(P, r, h=0.55, off=None):
    """the closed surface at distance r from a cloud of points; off: (function, mm) it stays that far from what the function measures the distance to"""
    lo, hi = P.min(0) - r - 3 * h, P.max(0) + r + 3 * h
    X = [np.arange(a, b, h) for a, b in zip(lo, hi)]
    G = np.stack(np.meshgrid(*X, indexing="ij"), -1)
    d = cKDTree(P).query(G.reshape(-1, 3), distance_upper_bound=r + 4 * h)[0].reshape(G.shape[:3])
    d = np.where(np.isfinite(d), d, r + 4 * h)
    if off:
        d = np.maximum(d, r + off[1] - off[0](G.reshape(-1, 3)).reshape(d.shape))
    v, f, _, _ = measure.marching_cubes(ndi.gaussian_filter(d, 0.8), r, spacing=(h,) * 3)
    v = v + lo
    vol = np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum()
    return v, (f if vol > 0 else f[:, ::-1]).astype(np.int64)


def round_joint(W, a, b, r, bones, off=None):
    """the skin round one joint: what of the balloon over both cartilage sheets lies outside the bones"""
    P = np.vstack([refine(*q, 0.5)[0] for q in (a, b)])
    v, f = balloon(P, r, off=off)
    S = W.solid(bones)
    v, f = isocut(v, f, S.sd(v)[0] + 0.25)  # (a little into the bone, W.skin trims it there)
    lb = eng.bodies(len(v), f)[f[:, 0]]
    ar = np.bincount(lb, fnormals(v, f)[1])
    return compact(v, f[lb == ar.argmax()]), np.sort(ar)[::-1][:3]


def stack(Q):
    n = np.r_[0, np.cumsum([len(v) for v, _ in Q])]
    return np.vstack([v for v, _ in Q]), np.vstack([f + o for (_, f), o in zip(Q, n)])


def capsules(W, pid, joints, r, over=(), bones=None, off=None, **kw):
    """one part of many joints: joints = [(name, sheet, sheet)]"""
    sk = []
    bones = bones or B
    for n, a, b in joints:
        src, ar = round_joint(W, a, b, r, bones, off)
        q = W.skin("_one", bones, src=src, over=list(over), **{**dict(L=1.1, m=0.35, n=50, relax=20, rl=0.6, fill=6), **kw})
        x = q["skins"][0]
        W.say(pid, n, "area", np.round(ar, 0), "faces", len(x["f"]), "edges", len(border(x["v"], x["f"])))
        sk.append(x)
    q = dict(W.parts.pop("_one"))
    W.order.remove("_one")
    q["skins"] = sk
    q["V"], q["F"] = stack([(x["v"], x["f"]) for x in sk])
    return q


def facet_joints(W, s):
    """[(name, sheet on the lower joint process of the upper bone, sheet on the upper one of the lower bone)] from axis to sacrum"""
    t = facing(W, "vertebral_column_joint_cartilages", ["cart.zygapophysial_" + s], FACETS)
    mid = lambda q: q[0][:, 1].mean()
    return [(f"{u} {l}", min(t[u], key=mid), max(t[l], key=mid)) for u, l in zip(FACETS, FACETS[1:])]


def far_out(W, bone, xs, d, box, wide=0.8):
    """for every x the point of a bone that lies farthest in direction d, inside box ((y0, y1), (z0, z1)); evened out along x"""
    v = refine(*W.mesh(bone), 0.5)[0]
    (y0, y1), (z0, z1) = box
    v = v[(v[:, 1] > y0) & (v[:, 1] < y1) & (v[:, 2] > z0) & (v[:, 2] < z1)]
    d = np.array([0, *d], float)
    P = []
    for x in xs:
        q = v[np.abs(v[:, 0] - x) < wide]
        P.append(q[np.argmax(q @ d)])
    P = np.array(P)
    P[:, 0] = xs
    P[:, 1:] = ndi.gaussian_filter1d(P[:, 1:], 1.5, axis=0, mode="nearest")
    return P


def membrane(W, pid, rows, over=(), **kw):
    """a thin sheet between two bones: rows of points across it, both ends running into the bones; `over`: ligaments it stays behind"""
    S = W.solid(B)
    a = ruled(rows, 0.9, (S, 1.0, 4.0, 0.35))
    on = [("part:" + k, 0.35) for k in over]
    return W.band(pid, B, on=on, src=a, faces=lambda v, f: [a], **{**dict(m=0.35, thick=0.75, L=0.9, rho=2.2, lay=9.0, short=0, soft=0.6, relax=16, n=50, sink=lambda p: S.sd(p)[0] < -0.2), **kw})


def strap(path, wide, thick, flare=1.2, seg=14, up=(1.0, 0, 0)):
    """a closed flat band along a path, a little broader at both ends"""
    P = along(np.array(path, float), 12)
    k = 1 + (flare - 1) * np.linspace(-1, 1, len(P)) ** 2
    m = shapes.tube(P, wide / 2 * k, thick / 2 * np.ones(len(P)), seg=seg, up=np.array(up, float))
    return m.vertices, m.faces


def fit(W, only=None):
    go = lambda k: only is None or k in only
    W.solid(B)
    W.say("bones ready")
    for s, sg in (("r", -1), ("l", 1)):
        if go("facets"):
            W.put(f"zygapophysial_capsules_{s}", capsules(W, "facets " + s, facet_joints(W, s), 2.4))
        if go("neck"):
            t = facing(W, "vertebral_column_joint_cartilages", ["cart.lateral_atlanto_axial_" + s, "cart.superior_articular_surface_of_atlas_" + s], ["atlas", "axis"])
            up, low = sorted(t["atlas"], key=lambda q: -q[0][:, 1].mean())
            W.put(f"lateral_atlantoaxial_capsule_{s}", capsules(W, "atlas and axis " + s, [("", low, t["axis"][0])], 2.4))
            c = facing(W, "skull_joint_cartilages", ["cart.occipital_condyle_" + s], ["occipital_bone"])["occipital_bone"][0]
            W.put(f"atlanto_occipital_capsule_{s}", capsules(W, "skull and atlas " + s, [("", c, up)], 2.2))
            # from the side process of the atlas, front and outer part, obliquely up and inwards to the jugular process: 5 mm wide, 2 mm thick, 26 degrees from the midline (Tubbs 2007);
            # here 21 degrees: it passes along the outer side of the capsule, between it and the muscle (rectus capitis lateralis)
            W.shape(
                f"lateral_atlanto_occipital_{s}",
                *strap([(sg * 40.4, 1542.8, -17.4), (sg * 36.8, 1549.4, -20.0), (sg * 35.2, 1554.2, -21.8), (sg * 34.4, 1558.8, -23.4)], 5.0, 2.0),
            )
    if go("neck"):
        # front: from the lower border of the anterior arch to the body of the axis, behind the anterior longitudinal ligament; half its width, height and depth of both ends (a mirrored pair of columns each)
        x = np.array([0, 3.0, 5.0, 7.0, 9.0, 10.4])
        top = np.stack([x, [1537.6, 1537.6, 1537.9, 1538.6, 1539.2, 1539.6], [-0.5, -1.6, -2.1, -2.7, -3.3, -3.9]], 1)
        mid = np.stack([x, [1533.8, 1533.8, 1534.4, 1535.8, 1536.9, 1537.3], [-0.95, -1.75, -2.05, -2.45, -3.0, -3.5]], 1)
        low = np.stack([x, [1530.2, 1530.2, 1531.2, 1533.4, 1534.7, 1535.1], [-1.3, -2.7, -3.2, -3.0, -3.0, -3.3]], 1)
        both = lambda q: np.vstack([q[:0:-1] * (-1, 1, 1), q])
        membrane(W, "anterior_atlantoaxial", [both(q) for q in (top, mid, low)])
        # the front long ligament narrows to a cord above the axis (Gray: a rounded cord in the midline from the body of the axis to the tubercle of the atlas; kenhub: narrow at its upper end); the source's is 15 mm wide there
        DB = "bone:" + "+".join(k for k in W.mesh_ids("vertebral_column_ligaments") if "disc" in k)
        BD = "bone:" + "+".join(V_ + DB[5:].split("+") + ["occipital_bone"])
        a = refine(*W.outer("anterior_longitudinal", BD), 1.2)
        half = np.interp(a[0][:, 1], [1519, 1528, 1536], [9.5, 6.0, 3.2])
        a = isocut(*a, half - np.abs(a[0][:, 0]))
        W.band(
            "anterior_longitudinal",
            BD,
            on=[(BD, 0.45, low_edge(*a)), (DB, 0.45, on_disc(W.solid(DB), *a, 0.9))],
            under=["anterior_atlantoaxial"],
            src=a,
            faces=lambda v, f: [(v, f)],
            m=0.45,
            thick=0.9,
            L=1.5,
            rho=3.0,
            lay=2.0,
            soft=1.0,
            relax=8,
            n=60,
        )
        for q in W.parts["anterior_longitudinal"]["skins"]:
            q["con"] = q["con"][:2]  # (as in fit_spine.py)
        # back: from the lower border of the posterior arch to the upper edges of the laminae of the axis
        xs = np.linspace(-14.5, 14.5, 21)
        top = far_out(W, "atlas", xs, (-1.0, 0.25), ((1528, 1546), (-46, -28)))
        low = far_out(W, "axis", xs, (1.0, 0.25), ((1518, 1534), (-46, -24)))
        membrane(W, "posterior_atlantoaxial", [top + (0, 0.5, 0), low - (0, 0.5, 0)])
        # the long bands of the cruciform ligament: from the middle of the transverse ligament up to the front edge of the foramen magnum, between the ligament of the dens and the tectorial membrane, and down to the back of the axis
        U = strap([(0, 1545.8, -16.6), (0, 1549.0, -15.3), (0, 1551.5, -13.7), (0, 1554.5, -12.2), (0, 1557.5, -10.95), (0, 1560.3, -10.0), (0, 1562.8, -8.9)], 5.4, 0.75)
        D = strap([(0, 1541.2, -16.1), (0, 1538.0, -14.95), (0, 1534.5, -14.85), (0, 1531.0, -15.1), (0, 1528.6, -15.2), (0, 1526.4, -14.5)], 4.4, 0.7)
        W.shape("cruciform_longitudinal", *stack([U, D]))


NEW = [f"{k}_{s}" for k in ("zygapophysial_capsules", "lateral_atlantoaxial_capsule", "atlanto_occipital_capsule", "lateral_atlanto_occipital") for s in "rl"] + [
    "anterior_atlantoaxial",
    "posterior_atlantoaxial",
    "cruciform_longitudinal",
    "anterior_longitudinal",
]
BASE = "spine"  # (lv.py: whose finished levels the new parts lie on)
CUT = ("ligamenta_flava", "interspinous")  # no such ligament between atlas and axis: the membrane behind takes their place (Gray, kenhub), the source draws a piece of both there
OUT = NEW + list(CUT)


def given(k, r):
    """a part of fit_spine.py as it stays: the two cut ones without their piece between atlas and axis"""
    if k not in CUT:
        return r
    v, f = np.asarray(r["V"], float), np.asarray(r["F"], np.int64)
    lb = eng.bodies(len(v), f)
    y = np.bincount(lb, v[:, 1]) / np.bincount(lb)
    keep = y[lb] < 1522
    q = dict(r)
    q["V"], q["F"] = v[keep], (np.cumsum(keep) - 1)[f[keep[f[:, 0]]]]
    if "top" in r:
        q["top"] = np.asarray(r["top"])[keep]
    if "skins" in r:
        q["skins"] = [x for x in r["skins"] if x["v"][:, 1].mean() < 1522]
    print(k, "without its piece between atlas and axis:", len(v), ">", keep.sum(), "points")
    return q


n = lambda **k: k
P2 = lambda k, q: {f"{k}_{s}": q for s in "rl"}
SIZE = lambda a, b, c, d, e, f, g, h: (
    P2("zygapophysial_capsules", a) | P2("lateral_atlantoaxial_capsule", b) | P2("atlanto_occipital_capsule", c) | P2("lateral_atlanto_occipital", d)
    | n(anterior_atlantoaxial=e, posterior_atlantoaxial=f, cruciform_longitudinal=g, anterior_longitudinal=h)
)
TARGETS = {
    "full": SIZE(2400, 200, 230, 130, 170, 300, 260, 4600),
    "medium": SIZE(1400, 130, 150, 72, 96, 170, 140, 2150),
    "low": SIZE(560, 56, 60, 40, 48, 84, 72, 1150),
}
if __name__ == "__main__":
    W = load_world(f"{WORK}/spine.world")
    fit(W, sys.argv[1].split(",") if len(sys.argv) > 1 else None)
    for k in CUT:
        W.parts[k] = given(k, W.parts[k])
    W.save(f"{WORK}/neck.world")
    W.dump(f"{WORK}/neck_fit.pkl", only=OUT)
