"""Shoulder, acromioclavicular joint and the ligaments of the coracoid process."""

from world import *

B = "bone:humerus_r+scapula_r+clavicle_r"
R = "room:humerus_r+scapula_r+clavicle_r|cart.head_of_humerus_r+cart.glenoid_cavity_r+cart.acromioclavicular_r"


def outer(W, k):
    o, _ = outer_face(*raw(W.region)(k), W.solid(B))
    W.say(k, "outer face", len(o[1]), "of", len(raw(W.region)(k)[1]))
    return o


def even_rim(G, F, blur, reach=8, soft=12.0):
    """a ring's free inner edge as one smooth line: where the ring is squeezed so thin that nothing is left of it, the edge steps back slowly on both sides (reach, soft: degrees round the ring)"""
    q = G.P[(ndi.gaussian_filter(F.astype(np.float32), blur / G.h) < 0).ravel()]
    c = q.mean(0)
    u, _, n = np.linalg.svd(q - c, full_matrices=False)[2]
    w = np.cross(n, u)
    at = lambda p: (np.hypot((p - c) @ u, (p - c) @ w), np.degrees(np.arctan2((p - c) @ w, (p - c) @ u)) % 360)
    r, a = at(q)
    i = a.astype(int)
    e = np.full(360, np.inf)
    np.minimum.at(e, i, r)
    e = ndi.minimum_filter1d(e, 3, mode="wrap")
    g = lambda x, k: ndi.gaussian_filter1d(x, k, mode="wrap")
    s = g(e, 25)
    e = g(ndi.maximum_filter1d(e - s, 2 * reach + 1, mode="wrap"), soft) + s
    r, a = at(G.P)
    return np.maximum(F, (np.interp(a, np.arange(361) + 0.5, np.r_[e, e[:1]], period=None) - r).reshape(G.n))


def carve(W, k, keep, h=0.4, m=0.12, mv=20, blur=0.4, n=6000, grow=0.0, even=False):
    """a solid part made to keep m mm clear of the given surfaces"""
    v, f = raw(W.region)(k)
    G = Grid(v.min(0) - 2, v.max(0) + 2, h)
    F = np.maximum.reduce([G.sd(Solid([(v, f)])) - grow] + [m - G.sd(W.solid(q)) for q in keep])
    F = even_rim(G, F, blur) if even else F
    W.shape(k, *simp(*G.mesh(F, blur=blur, minvol=mv), n))
    W.say(k, "solid", G.vol[:3])


def fit(W):
    carve(W, "glenoid_labrum_r", ["room:humerus_r|cart.head_of_humerus_r", "bone:cart.glenoid_cavity_r"], even=True)
    W.skin("shoulder_capsule_r", B, on=[(R, 0.45), ("part:glenoid_labrum_r", 0.25)], src=outer(W, "shoulder_capsule_r"), L=1.6, m=0.4, n=50)
    S = ["shoulder_capsule_r"]
    g = lambda k, un=S, **kw: W.band(k, B, on=[(R, 0.5)], under=un, **kw)
    g("glenohumeral_r")
    g("coracohumeral_r", S + ["glenohumeral_r"], lay=1.3)
    g("transverse_humeral_r", S + ["coracohumeral_r"])
    ac = outer(W, "acromioclavicular_capsule_r")
    W.plate("acromioclavicular_disc_r", "bone:scapula_r", "bone:clavicle_r", refine(*ac, 1.2))
    W.skin("acromioclavicular_capsule_r", B, on=[(R, 0.45), ("part:acromioclavicular_disc_r", 0.25)], src=ac, L=1.3, m=0.4, n=50)
    A = ["acromioclavicular_capsule_r"]
    g("acromioclavicular_r", A)
    for k in ("trapezoid_r", "conoid_r", "coracoacromial_r", "superior_transverse_scapular_r", "inferior_transverse_scapular_r"):
        g(k, A + S if k[:5] == "corac" else [])


TARGETS = {
    "full": dict(
        glenoid_labrum_r=800,
        shoulder_capsule_r=2200,
        glenohumeral_r=900,
        coracohumeral_r=420,
        transverse_humeral_r=300,
        acromioclavicular_disc_r=176,
        acromioclavicular_capsule_r=900,
        acromioclavicular_r=300,
        trapezoid_r=240,
        conoid_r=160,
        coracoacromial_r=120,
        superior_transverse_scapular_r=60,
        inferior_transverse_scapular_r=70,
    ),
    "medium": dict(
        glenoid_labrum_r=460,
        shoulder_capsule_r=1300,
        glenohumeral_r=560,
        coracohumeral_r=260,
        transverse_humeral_r=190,
        acromioclavicular_disc_r=140,
        acromioclavicular_capsule_r=540,
        acromioclavicular_r=190,
        trapezoid_r=150,
        conoid_r=100,
        coracoacromial_r=76,
        superior_transverse_scapular_r=40,
        inferior_transverse_scapular_r=44,
    ),
    "low": dict(
        glenoid_labrum_r=220,
        shoulder_capsule_r=560,
        glenohumeral_r=260,
        coracohumeral_r=130,
        transverse_humeral_r=90,
        acromioclavicular_disc_r=80,
        acromioclavicular_capsule_r=230,
        acromioclavicular_r=96,
        trapezoid_r=76,
        conoid_r=56,
        coracoacromial_r=40,
        superior_transverse_scapular_r=20,
        inferior_transverse_scapular_r=24,
    ),
}
if __name__ == "__main__":
    W = World("upper_limb", room=["upper_limb"])
    fit(W)
    W.save(f"{WORK}/shoulder.world")
    W.dump(f"{WORK}/shoulder_fit.pkl")
