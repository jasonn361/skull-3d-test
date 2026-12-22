"""Jaw joint, both sides: the disc lies in the joint space without touching bone, the capsule goes round it, the outer ligament on the capsule; then the bands from the skull base to the jaw."""

from world import *

B = lambda s: f"bone:mandible+temporal_bone_{s}+sphenoid_bone"


def disc(W, s, t=1.0, e=0.2):
    v, f = W.src(f"tmj_disc_{s}")
    T = W.solid(f"bone:temporal_bone_{s}")
    M = W.solid("bone:mandible")
    G = Grid(v.min(0) - 3, v.max(0) + 3, 0.3)
    d = G.sd(Solid([(v, f)]))
    a = G.sd(T)
    b = G.sd(M)
    q = d < 0
    print(
        s,
        "joint space over the disc: smallest",
        round(float((a + b)[q & (a > 0) & (b > 0)].min()), 2),
        "source inside temporal",
        round(float(-a[q].min()), 2),
        "inside jaw",
        round(float(-b[q].min()), 2),
    )
    mid = np.abs(a - b) / 2 - 0.4
    core = np.maximum(
        np.maximum(mid, d - 0.7), a + b - 2.2
    )  # (where jaw and socket nearly touch, the disc goes on as a thin plate halfway between them: it stays whole)
    F = np.minimum(d, np.maximum(np.abs(b - e - t / 2) - t / 2, d - 0.7))
    F = ndi.gaussian_filter(F.astype(np.float32), 2.0)
    F = np.minimum(F, core)
    F = np.maximum(F, np.minimum(np.maximum(e - a, e - b), mid))
    x = W.shape(f"tmj_disc_{s}", *simp(*G.mesh(F, blur=0.3, minvol=20), 4000))
    W.say("disc", s, "volume", G.vol[:3])
    return x


def tube(W, s):
    """the capsule's outer face; behind and on the inner side its upper edge stops short of the socket in the source: carried on to the bone"""
    v, f = W.outer(f"tmj_capsule_{s}", B(s))
    S = W.solid(f"bone:temporal_bone_{s}+sphenoid_bone")
    e = border(v, f)
    l = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v), len(v))), directed=False)[1]
    q = np.unique(e)
    d = S.sd(v)[0]
    low = max(np.unique(l[q]), key=lambda c: d[q][l[q] == c].mean())
    t = cKDTree(v[q[l[q] == low]])  # (two edges: the lower one stays on the jaw's neck)
    v1, f1 = skirt(v, f, S, deep=0.5, reach=4.5, skip=lambda p: t.query(p)[0] < 1e-6)
    x = 1 if s == "r" else -1
    new = np.arange(len(v), len(v1))
    own = np.full(len(v1), -1)  # (skirt: which new point hangs on which edge point)
    for a in f1[len(f) :]:
        o = [c for c in a if c < len(v)]
        for c in a:
            if c >= len(v) and own[c] < 0 and len(o) == 1:
                own[c] = o[0]
            elif c >= len(v) and own[c] < 0:
                own[c] = min(o, key=lambda i: np.linalg.norm(v[i] - v1[c]))
    # at the inner back corner the way to the nearest bone would leave the joint open: there the edge follows the socket's inner margin and its back wall
    r = v[own[new]]
    g = np.degrees(np.arctan2(r[:, 2] - 7, -(x * r[:, 0] + 46)))
    g = np.where(g > 90, g - 360, g)
    A = np.array([-180, -173, -171, -165, -150, -136.0])
    Q = np.array(
        [[-35.7, 1576.6, 6.6], [-34.9, 1576.6, 4.6], [-34.9, 1576.4, 3.4], [-36.2, 1574.8, 1.0], [-38.5, 1571.5, 0.3], [-41.1, 1569.4, 0.2]]
    )
    m = (g >= A[0] - 6) & (g <= A[-1])
    v1[new[m]] = np.stack([np.interp(g[m], A, Q[:, i]) for i in range(3)], 1) * [x, 1, 1]
    return v1, f1


def fit(W):
    for s in "rl":
        b = B(s)
        g = lambda k, un=(), **kw: W.band(f"{k}_{s}", b, under=[f"{u}_{s}" for u in un], **{"m": 0.45, "fill": 6, **kw})
        disc(W, s)
        W.skin(f"tmj_capsule_{s}", b, on=[(f"part:tmj_disc_{s}", 0.3)], src=tube(W, s), L=1.1, m=0.3, n=60, relax=20, fill=6)
        g(
            "lateral_temporomandibular",
            ["tmj_capsule"],
            src=next(q for q in (W.src(f"lateral_temporomandibular_{e}") for e in "rl") if (q[0][:, 0].mean() < 0) == (s == "r")),
        )  # (taken by its place: the source has this one's right and left the wrong way round, and builds up to 9.29.0 took that over)
        g("sphenomandibular", ["tmj_capsule"], short=0, lay=0.6)
        g("pterygospinous", ["sphenomandibular"], short=0, lay=0.6)
        g("stylomandibular")
        W.shape(f"stylohyoid_{s}", *W.src(f"stylohyoid_{s}"))


TARGETS = {
    "full": dict(
        tmj_disc=420,
        tmj_capsule=700,
        lateral_temporomandibular=160,
        sphenomandibular=180,
        pterygospinous=60,
        stylomandibular=130,
        stylohyoid=340,
    )
}
TARGETS["full"] = {f"{k}_{s}": n for k, n in TARGETS["full"].items() for s in "rl"}
TARGETS["medium"] = {k: int(max(44, 0.6 * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(max(28, 0.3 * n)) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("skull")
    fit(W)
    W.save(f"{WORK}/jaw.world")
    W.dump(f"{WORK}/jaw_fit.pkl")
