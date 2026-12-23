"""Membrane between tibia and fibula, ankle and subtalar joint: every band laid on the bones, deep ones first."""

import os, sys
from world import *

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import shapes  # (tools/ligaments/shapes.py)

BN = ["tibia_r", "fibula_r", "talus_r", "calcaneus_r", "navicular_r"]
B = "bone:" + "+".join(BN)
CA = ["distal_tibia", "fibular_facet_of_tibia", "lateral_malleolus", "trochlea_of_talus", "subtalar", "talocalcaneonavicular"]


def to_navicular(i, v, f):
    """The front sheet of the deltoid ligament (tibionavicular part). In the source it ends on the side of the talus, 7 mm short of the navicular. It keeps its line on the front edge of the malleolus
    and runs out from there to the inner face of the navicular at its tuberosity, and just behind that to the edge of the plantar calcaneonavicular ligament, where the source's sheet ends.
    """
    if i:
        return v, f
    line = lambda P, n: np.stack(
        [np.interp(np.linspace(0, 1, n), np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] / np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), P[:, k]) for k in range(3)], 1
    )
    top = np.array([(-54.3, 84.8, -25.5), (-54.9, 82.1, -26.4), (-55.4, 79.9, -27.2), (-55.8, 78.6, -27.9), (-55.9, 77.1, -29.0), (-56.0, 76.5, -29.8)])
    low = np.array([(-57.2, 65.5, -8.6), (-54.3, 61.0, -8.4), (-53.4, 57.6, -8.8), (-54.4, 54.8, -10.2), (-56.4, 55.4, -14.5), (-57.7, 56.6, -20.0), (-58.6, 56.9, -26.0), (-59.1, 57.5, -30.0)])
    a, b = line(top, 19), line(low, 19)
    m = shapes.sheet(a, b, 1.0, nv=17)
    return np.asarray(m.vertices), np.asarray(m.faces)


def fit(W):
    have = set(geo.glb(f"{ROOM}/lower_limb_cartilage_wanted_full.glb"))
    R = "room:" + "+".join(BN) + "|" + "+".join(f"cart.{k}_r" for k in CA if f"cart.{k}_r" in have)
    # the membrane: its front face as one even sheet with clean openings for the vessels, both long edges carried into the bones
    h = 0.6
    x = np.arange(-116, -80, h)
    y = np.arange(98, 402, h)
    X, Y = np.meshgrid(x, y)
    v, f = W.src("interosseous_membrane_leg_r")
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    P = np.stack([X, Y, np.full(X.shape, 20.0)], -1)
    r = sc.run(P.reshape(-1, 3).astype(np.float32), np.tile(np.array([0, 0, -1], np.float32), (X.size, 1)), output=1)
    hit = (r["primID"] >= 0).reshape(X.shape)
    z = np.where(hit, 20 - r["tfar"].reshape(X.shape), 0.0)
    far = ndi.distance_transform_edt(~hit, return_indices=True)[1]
    g = lambda a, k: ndi.gaussian_filter(a.astype(float), k / h)
    w = g(hit, 1.6)
    Z = g(z * hit, 1.6) / np.maximum(w, 1e-3)
    Z = np.where(w > 0.05, Z, g(z[tuple(far)], 1.6))
    d = W.solid("bone:tibia_r").sd(np.stack([X, Y, Z], -1).reshape(-1, 3))[0].reshape(X.shape)
    # outline: along the fibula the source's own line, evened; on the tibia's side into the bone; two openings for the vessels, above beside the fibula (anterior tibial) and below beside the tibia (perforating branch), where the source has them
    row = hit.any(1) & ~((y > 361) & (y < 384))
    xl = ndi.gaussian_filter1d(np.interp(y, y[row], x[hit.argmax(1)][row]), 5 / h)
    xt = np.array([np.interp(0.0, -a[b], x[b]) for a, b in ((d[r], (x > -112) & (x < -84)) for r in range(len(y)))])
    xt = ndi.gaussian_filter1d(xt, 3 / h)
    top, low = 396.5, 103.5
    m = (X > xl[:, None]) & (X < xt[:, None] + 2.2) & (Y < top) & (Y > low)
    q = (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) * h
    q = g(np.clip(q, -5, 5), 1.0)
    oval = lambda cx, cy, a, b: (np.hypot((X - cx) / a, (Y - cy) / b) - 1) * min(a, b)
    q = np.minimum(q, np.minimum(oval(-107.4, 372.5, 5.4, 8.0), oval(xt[np.abs(y - 131.5).argmin()], 131.5, 5.0, 15.5)))
    k = X.shape[1]
    a, c = np.mgrid[: X.shape[0] - 1, : k - 1]
    i = (a * k + c).ravel()
    F = np.vstack([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)])
    F = F[(q.ravel()[F] > -1.5).all(1)]
    u, j = np.unique(F, return_inverse=True)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)[u]
    o = isocut(V, j.reshape(-1, 3), q.ravel()[u])
    n, ar = fnormals(*o)
    o = o if (n[:, 2] * ar).sum() > 0 else (o[0], o[1][:, ::-1])
    print("membrane faces", len(o[1]), "area", round(ar.sum()))
    W.skin("interosseous_membrane_leg_r", "bone:tibia_r+fibula_r", src=o, L=1.6, rho=2.5, m=0.25, lay=0.6, reach=1.4, n=35, relax=6)
    g = lambda k, un=(), **kw: W.band(k, B, on=[(R, 0.5)], under=list(un), **kw)
    g("interosseous_talocalcaneal_r")
    g("posterior_tibiofibular_r", order=lambda Q: [1, 0])
    g("anterior_tibiofibular_r")
    g("deltoid_r", order=lambda Q: [0, 3, 1, 2], edit=to_navicular)
    g("anterior_talofibular_r", ["anterior_tibiofibular_r"])
    g("posterior_talofibular_r", ["posterior_tibiofibular_r"])
    g("lateral_talocalcaneal_r")
    g("medial_talocalcaneal_r", ["deltoid_r"])
    g("posterior_talocalcaneal_r")
    g("calcaneofibular_r", ["posterior_talofibular_r", "lateral_talocalcaneal_r"])
    g("talonavicular_r", fill=30)


TARGETS = {
    "full": dict(
        interosseous_membrane_leg_r=2600,
        interosseous_talocalcaneal_r=240,
        posterior_tibiofibular_r=420,
        anterior_tibiofibular_r=300,
        deltoid_r=960,
        anterior_talofibular_r=130,
        posterior_talofibular_r=130,
        lateral_talocalcaneal_r=110,
        medial_talocalcaneal_r=160,
        posterior_talocalcaneal_r=130,
        calcaneofibular_r=150,
        talonavicular_r=220,
    )
}
TARGETS["medium"] = {k: int(max(44, (0.42 if "membrane" in k else 0.6) * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(max(32, (0.17 if "membrane" in k else 0.34) * n)) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/ankle.world")
    W.dump(f"{WORK}/ankle_fit.pkl")
