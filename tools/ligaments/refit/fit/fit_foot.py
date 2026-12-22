"""Tarsus and metatarsus: each short band laid on the bones it joins, deep ones first; the long plantar ligament as one sheet over them."""

from world import *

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


def fit(W):
    have = set(geo.glb(f"{ROOM}/lower_limb_cartilage_wanted_full.glb"))
    R = "room:" + "+".join(BN) + "|" + "+".join(f"cart.{k}_r" for k in CA if f"cart.{k}_r" in have)
    g = lambda k, un=(), **kw: W.band(k, B, on=[(R, 0.5)], under=list(un), **{"fill": 8, **kw})
    for k in ("interosseous_cuneocuboid_r", "interosseous_intercuneiform_r", "interosseous_cuneometatarsal_r", "interosseous_metatarsal_r"):
        W.shape(k, *W.src(k))
    # back of the foot
    g("dorsal_cuboideonavicular_r")
    g("bifurcate_r", edit=lambda i, v, f: fork(W, i, v, f))
    g("dorsal_calcaneocuboid_r")
    g("dorsal_cuneocuboid_r")
    g("dorsal_intercuneiform_r")
    g("dorsal_cuneonavicular_r", ["dorsal_cuboideonavicular_r"])
    g("dorsal_tarsometatarsal_r")
    g("dorsal_metatarsal_r", ["dorsal_tarsometatarsal_r"])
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
        g(k, D)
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
        interosseous_cuneometatarsal_r=36,
        interosseous_metatarsal_r=48,
        dorsal_cuboideonavicular_r=72,
        bifurcate_r=240,
        dorsal_calcaneocuboid_r=80,
        dorsal_cuneocuboid_r=80,
        dorsal_intercuneiform_r=160,
        dorsal_cuneonavicular_r=300,
        dorsal_tarsometatarsal_r=640,
        dorsal_metatarsal_r=300,
        plantar_cuboideonavicular_r=72,
        plantar_cuneocuboid_r=80,
        plantar_intercuneiform_r=150,
        plantar_cuneonavicular_r=260,
        plantar_tarsometatarsal_r=360,
        plantar_metatarsal_r=260,
        plantar_calcaneonavicular_r=110,
        plantar_calcaneocuboid_r=200,
        long_plantar_r=1300,
    )
}
TARGETS["medium"] = {k: int(n if k[:5] == "inter" else max(44, (0.45 if "long" in k else 0.6) * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(n if k[:5] == "inter" else max(28, (0.2 if "long" in k else 0.32) * n)) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/foot.world")
    W.dump(f"{WORK}/foot_fit.pkl")
