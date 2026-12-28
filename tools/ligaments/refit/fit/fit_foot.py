"""Tarsus and metatarsus: each short band laid on the bones it joins, deep ones first; the long plantar ligament as one sheet over them.
Two things are not as in the source: its interosseous cuneometatarsal pieces ran straight through the joint surfaces, here they are the three bands of the textbook
(BETWEEN); and it joins the bases of the first and second metatarsals, which no ligament does (en.wikipedia Intermetatarsal joints, PMC9301181), so those pieces are left out."""

import os, sys
from world import *
from ruled import along

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
import shapes

BN = ["talus_r", "calcaneus_r", "navicular_r", "cuboid_r", "medial_cuneiform_r", "intermediate_cuneiform_r", "lateral_cuneiform_r"] + [
    f"metatarsal_{i}_r" for i in range(1, 6)
]
B = "bone:" + "+".join(BN)
CA = [
    "subtalar",
    "talocalcaneonavicular",
    "calcaneocuboid",
    "cuneocuboid",
    "cuneonavicular",
    "intercuneiform",
    "intermetatarsal",
    "tarsometatarsal",
]


def fork(W, i, v, f):
    """the forked ligament: its slip to the navicular ends behind the band between cuboid and navicular; the source's lower corner runs across that band"""
    if len(f) < 60:
        return v, f
    q = W.parts["dorsal_cuboideonavicular_r"]["skins"][0]
    v, f = refine(v, f, 0.5)
    h, l = Sheet(q["v"], q["f"]).at(v)[:2]
    v, f = isocut(v, f, heat(v, f, np.where(np.abs(h) < 3.5, l, 3.0), 0.5) - 0.75)
    lb = eng.bodies(len(v), f)[f[:, 0]]
    return compact(v, f[lb == np.bincount(lb, fnormals(v, f)[1]).argmax()])


def to_deltoid(i, v, f):
    """The plantar calcaneonavicular (spring) ligament up to the deltoid ligament. The source has only its strap below the head of the talus, 5 to 10 mm short of the deltoid's lower edge, so the
    head's cartilage lay bare on the inner side of the foot. Its inner border blends with the front part of the deltoid ligament (en.wikipedia Plantar calcaneonavicular ligament, Deltoid ligament):
    that is the superomedial calcaneonavicular ligament, from the sustentaculum tali to the upper inner part of the navicular (radiopaedia 81853). One sheet: outer edge and inner edge of the
    source's strap, then the lower edge of the deltoid ligament, each from the calcaneus forward to the navicular."""
    outer = [(-66.4, 49.4, -27.6), (-68.7, 49.3, -25.0), (-69.4, 50.0, -22.0), (-70.1, 51.0, -18.0), (-70.6, 51.7, -14.0), (-70.9, 51.8, -10.4)]
    inner = [(-62.1, 51.9, -29.8), (-62.9, 52.3, -26.0), (-63.6, 52.5, -22.0), (-64.3, 52.9, -18.0), (-65.1, 53.1, -14.0), (-65.8, 52.9, -9.6)]
    upper = [(-59.4, 55.2, -32.2), (-58.5, 56.8, -27.0), (-58.0, 56.8, -22.5), (-57.2, 56.1, -18.0), (-56.2, 55.4, -13.6), (-54.9, 55.1, -9.4)]
    rows = []
    for a, b, c in zip(*(along(np.array(P), 25) for P in (outer, inner, upper))):  # (across the ligament: the curve through its three places)
        k = np.linalg.norm(b - a) / (np.linalg.norm(b - a) + np.linalg.norm(c - b))
        rows.append([a * (t - k) * (t - 1) / k + b * t * (t - 1) / (k * (k - 1)) + c * t * (t - k) / (1 - k) for t in np.linspace(0, 1, 15)])
    m = shapes.loft_rows(rows, 1.0)
    return np.asarray(m.vertices), np.asarray(m.faces)


# the interosseous cuneometatarsal ligaments: end on the cuneiform, end on the metatarsal (each a little inside the bone), half height, half thickness
BETWEEN = [
    # medial cuneiform to the base of metatarsal II, the Lisfranc ligament: outwards, forwards and a little down, below the small facet between the two bones; PMC7364469: 5.9 long, 5.9 high, 4.2 thick
    ((-76.4, 51.6, 19.9), (-83.4, 49.6, 24.4), 2.95, 2.05),
    # lateral cuneiform to the near corner of metatarsal II
    ((-87.4, 45.2, 10.9), (-86.4, 45.9, 17.2), 1.1, 0.8),
    # outer corner of the lateral cuneiform to metatarsal III
    ((-91.6, 41.9, 9.8), (-95.9, 41.8, 16.3), 1.4, 0.9),
]


def cuneometatarsal():
    V, F, n = [], [], 0
    for a, b, h, t in BETWEEN:
        s = np.linspace(0, 1, 6)[:, None]
        wide = 1 + 0.22 * (2 * s[:, 0] - 1) ** 2  # a little broader where it holds
        m = shapes.tube(np.array(a) * (1 - s) + np.array(b) * s, h * wide, t * wide, seg=12, up=np.array([0, 1.0, 0]))
        V.append(m.vertices)
        F.append(m.faces + n)
        n += len(m.vertices)
    return np.vstack(V), np.vstack(F)


def outer_three(i, v, f):
    """between the bases of metatarsals II to V only"""
    return None if v[:, 0].mean() > -87 else (v, f)


def fit(W):
    have = set(geo.glb(f"{ROOM}/lower_limb_cartilage_wanted_full.glb"))
    R = "room:" + "+".join(BN) + "|" + "+".join(f"cart.{k}_r" for k in CA if f"cart.{k}_r" in have)
    g = lambda k, un=(), **kw: W.band(k, B, on=[(R, 0.5)], under=list(un), **{"fill": 8, **kw})
    for k in ("interosseous_cuneocuboid_r", "interosseous_intercuneiform_r"):
        W.shape(k, *W.src(k))
    W.shape("interosseous_cuneometatarsal_r", *cuneometatarsal())
    B3 = [q for i, q in enumerate(bodies_of(*W.src("interosseous_metatarsal_r"))) if outer_three(i, *q)]
    W.shape("interosseous_metatarsal_r", np.vstack([v for v, _ in B3]), np.vstack([f + sum(len(v) for v, _ in B3[:i]) for i, (_, f) in enumerate(B3)]))
    # back of the foot
    g("dorsal_cuboideonavicular_r")
    g("bifurcate_r", edit=lambda i, v, f: fork(W, i, v, f))
    g("dorsal_calcaneocuboid_r")
    g("dorsal_cuneocuboid_r")
    g("dorsal_intercuneiform_r")
    g("dorsal_cuneonavicular_r", ["dorsal_cuboideonavicular_r"])
    g("dorsal_tarsometatarsal_r")
    g("dorsal_metatarsal_r", ["dorsal_tarsometatarsal_r"], edit=outer_three)
    # sole
    D = []
    for k in (
        "plantar_cuboideonavicular_r",
        "plantar_cuneocuboid_r",
        "plantar_intercuneiform_r",
        "plantar_cuneonavicular_r",
        "plantar_tarsometatarsal_r",
        "plantar_metatarsal_r",
        "plantar_calcaneonavicular_r",
        "plantar_calcaneocuboid_r",
    ):
        g(k, D, **({"plantar_metatarsal_r": dict(edit=outer_three), "plantar_calcaneonavicular_r": dict(edit=to_deltoid)}.get(k, {})))
        D.append(k)
    # the long plantar ligament: its lower face as one even sheet (torn and ragged along the inner edge in the source)
    h = 0.45
    x = np.arange(-124, -72, h)
    z = np.arange(-74, 36, h)
    X, Z = np.meshgrid(x, z)
    v, f = W.src("long_plantar_r")
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    P = np.stack([X, np.full(X.shape, -30.0), Z], -1)
    r = sc.run(P.reshape(-1, 3).astype(np.float32), np.tile(np.array([0, 1, 0], np.float32), (X.size, 1)), output=1)
    hit = (r["primID"] >= 0).reshape(X.shape)
    y = np.where(hit, -30 + r["tfar"].reshape(X.shape), 0.0)
    gs = lambda a, k: ndi.gaussian_filter(a.astype(float), k / h)
    core = ndi.binary_opening(ndi.binary_closing(np.pad(hit, 12), iterations=2)[12:-12, 12:-12], iterations=2)
    lb, n = ndi.label(core)
    core = lb == 1 + np.bincount(lb[lb > 0].ravel() - 1).argmax()
    far = ndi.distance_transform_edt(~(hit & core), return_indices=True)[1]
    y0 = y[tuple(far)]
    Y = gs(y0, 1.0)
    q = np.clip((ndi.distance_transform_edt(core) - ndi.distance_transform_edt(~core)) * h, -5, 5)
    w = ss((Z + 14) / 12)
    q = gs(q, 1.0) * w + gs(q, 3.0) * (1 - w)
    k = X.shape[1]
    a, c = np.mgrid[: X.shape[0] - 1, : k - 1]
    i = (a * k + c).ravel()
    F = np.vstack([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
    F = F[(q.ravel()[F] > -1.5).all(1)]
    u, j = np.unique(F, return_inverse=True)
    o = isocut(np.stack([X, Y, Z], -1).reshape(-1, 3)[u], j.reshape(-1, 3), q.ravel()[u])
    n, ar = fnormals(*o)
    o = o if (n[:, 1] * ar).sum() < 0 else (o[0], o[1][:, ::-1])
    print("long plantar faces", len(o[1]), "area", round(ar.sum()))
    g("long_plantar_r", D, faces=lambda v, f: [o], thick=1.5, L=1.3, rho=2.5, soft=1.2)


TARGETS = {
    "full": dict(
        interosseous_cuneocuboid_r=80,
        interosseous_intercuneiform_r=24,
        interosseous_cuneometatarsal_r=300,
        interosseous_metatarsal_r=36,
        dorsal_cuboideonavicular_r=72,
        bifurcate_r=240,
        dorsal_calcaneocuboid_r=80,
        dorsal_cuneocuboid_r=80,
        dorsal_intercuneiform_r=160,
        dorsal_cuneonavicular_r=300,
        dorsal_tarsometatarsal_r=640,
        dorsal_metatarsal_r=230,
        plantar_cuboideonavicular_r=72,
        plantar_cuneocuboid_r=80,
        plantar_intercuneiform_r=150,
        plantar_cuneonavicular_r=260,
        plantar_tarsometatarsal_r=360,
        plantar_metatarsal_r=200,
        plantar_calcaneonavicular_r=260,
        plantar_calcaneocuboid_r=200,
        long_plantar_r=1300,
    )
}
TARGETS["medium"] = {k: int(n if k[:5] == "inter" else max(44, (0.45 if "long" in k else 0.6) * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(n if k[:5] == "inter" else max(28, (0.2 if "long" in k else 0.32) * n)) for k, n in TARGETS["full"].items()}
TARGETS["medium"]["interosseous_cuneometatarsal_r"], TARGETS["low"]["interosseous_cuneometatarsal_r"] = 180, 84
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/foot.world")
    W.dump(f"{WORK}/foot_fit.pkl")
