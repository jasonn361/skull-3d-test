"""Wrist: the ligaments stay on the bones where the source has them, the capsule (a loose bag round everything in the source) is drawn in under them."""

from world import *
import itertools

CARP = ["radius", "ulna", "scaphoid", "lunate", "triquetrum", "pisiform", "trapezium", "trapezoid", "capitate", "hamate"] + [
    f"metacarpal_{i}" for i in range(1, 6)
]
B = "bone:" + "+".join(k + "_r" for k in CARP)
LIG = [
    "palmar_carpometacarpal_r",
    "dorsal_carpometacarpal_r",
    "dorsal_metacarpal_r",
    "palmar_metacarpal_r",
    "pisohamate_r",
    "pisometacarpal_r",
    "palmar_intercarpal_r",
    "dorsal_intercarpal_r",
    "palmar_ulnocarpal_r",
    "palmar_radiocarpal_r",
    "dorsal_radiocarpal_r",
    "radial_collateral_wrist_r",
    "ulnar_collateral_wrist_r",
    "palmar_radioulnar_r",
    "dorsal_radioulnar_r",
]
IN = ["interosseous_intercarpal_r", "interosseous_metacarpal_r", "distal_radioulnar_disc_r"]


def strap(hv, x, a, o, w, half, wide, over=4.5):
    """the outer face of one strap with rounded corners, laid on the bones: from its middle x, `half` mm along a to both sides, `wide` mm along w, seen along o; it bridges hollows up to `over` mm long"""
    S = np.arange(-half - 1.2, half + 1.21, 0.4)
    T = np.arange(-wide / 2 - 0.8, wide / 2 + 0.81, 0.4)
    s_, t_ = np.meshgrid(S, T, indexing="ij")
    p = x + s_[..., None] * a + t_[..., None] * w
    h = np.full(s_.size, np.nan)
    l, i, _ = hv.intersects_location((p + 14 * o).reshape(-1, 3), np.tile(-o, (s_.size, 1)), multiple_hits=False)
    h[i] = (l - p.reshape(-1, 3)[i]) @ o
    h = h.reshape(s_.shape)
    bad = ~(np.abs(h) < 6)
    far = ndi.distance_transform_edt(bad, return_indices=True)[1]
    h = h[tuple(far)]
    k = np.ones((int(over / 0.4) | 1, int(2 / 0.4) | 1), bool)
    h = ndi.gaussian_filter(ndi.grey_closing(h, footprint=k), 1.6)
    r = min(wide / 2 - 0.05, 1.1)
    g = r - np.hypot(np.maximum(np.abs(s_) - (half - r), 0), np.maximum(np.abs(t_) - (wide / 2 - r), 0))
    I = np.arange(s_.size).reshape(s_.shape)
    e, f_, g_, h_ = I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]
    f = np.vstack([np.stack([e.ravel(), f_.ravel(), g_.ravel()], 1), np.stack([e.ravel(), g_.ravel(), h_.ravel()], 1)])
    v = (p + (h + 0.6)[..., None] * o).reshape(-1, 3)
    f = f if (fnormals(v, f)[0] @ o).mean() > 0 else f[:, ::-1]
    return isocut(v, f.astype(np.int64), g.ravel())


def ray_bones(W):
    HB = W.solid(B)
    return trimesh.Trimesh(HB.v, HB.f, process=False).ray


def radial(W):
    """the radial collateral ligament: a flat band from the tip of the styloid process past the scaphoid to the trapezium, and under its front edge a slip to the scaphoid (the source: three sheets joined along one line, partly in the bone)"""
    out = []
    for p0, p1, o, wide, on, over in (
        ((-285.4, 859.2, 19.4), (-281.4, 855.5, 23.9), (-0.62, -0.1, 0.6), 3.0, 0.6, 7.0),
        ((-286.2, 858.6, 18.3), (-284.7, 851.6, 22.9), (-0.756, -0.1, 0.33), 5.2, 1.5, 9.0),
    ):
        p0, p1, o = map(np.array, (p0, p1, o))
        d = p1 - p0
        n = np.linalg.norm(d)
        a = d / n
        o = o - o @ a * a
        o /= np.linalg.norm(o)
        out.append(strap(ray_bones(W), (p0 + p1) / 2, a, o, np.cross(o, a), n / 2 + on, wide, over))
    return out


# The carpometacarpal ligaments: short separate straps from a carpal bone over the joint line onto the base of a metacarpal bone (Gray 1918; Nakamura et al. 2001, J Hand Surg Am 26:1016). The source draws each as a small
# four sided tile right over the joint line, and neighbours touch at their corners. Here every tile becomes a strap: the same two bones, the same place on the joint line, from one bone square across the joint to the other
STRAPS = {
    "dorsal_carpometacarpal_r": [
        ("hamate", 5, (-246.8, 832.1, 18.6)),
        ("hamate", 4, (-253.9, 831.5, 15.0)),
        ("capitate", 4, (-260.3, 832.2, 12.8)),
        ("capitate", 3, (-266.0, 832.6, 12.1)),
        ("capitate", 3, (-269.8, 834.5, 11.6)),
        ("trapezoid", 3, (-273.1, 834.2, 12.8)),
        ("trapezoid", 2, (-275.7, 832.6, 15.2)),
        ("trapezoid", 2, (-281.6, 835.8, 17.3)),
        ("trapezium", 2, (-283.9, 837.1, 19.8)),
        ("trapezium", 1, (-287.7, 840.6, 22.3)),
        ("trapezium", 1, (-289.6, 846.4, 25.1)),
    ],
    "palmar_carpometacarpal_r": [
        ("hamate", 5, (-251.0, 835.6, 28.6)),
        ("hamate", 4, (-258.0, 835.4, 23.7)),
        ("capitate", 4, (-262.3, 834.2, 23.7)),
        ("capitate", 3, (-267.8, 834.2, 25.8)),
        ("capitate", 2, (-270.6, 834.7, 27.2)),
        ("trapezoid", 2, (-276.0, 835.4, 29.0)),
        ("trapezium", 2, (-280.1, 839.8, 30.2)),
        ("trapezium", 1, (-289.5, 846.6, 33.4)),
    ],
}
REACH, WIDE, SLIM, APART = 3.4, 3.2, 2.0, 0.9  # mm: so far onto each bone; the widest, the narrowest; between neighbours


def straps(W, pid):
    """the outer faces of a row of straps, one patch each"""
    HB = W.solid(B)
    hv = ray_bones(W)
    U = np.array([d for d in itertools.product((-1, 0, 1), repeat=3) if any(d)], float)
    U /= np.linalg.norm(U, axis=1)[:, None]
    Q = []
    for c, m, at in STRAPS[pid]:
        at = np.array(at)
        C, M = W.solid(f"bone:{c}_r"), W.solid(f"bone:metacarpal_{m}_r")
        d = HB.sd(at + 5 * U)[0]
        o = (U * np.maximum(d, 0)[:, None]).sum(0)
        o /= np.linalg.norm(o)
        q = at + o
        E = 0.8 * np.eye(3)
        diff = lambda p: C.sd(p)[0] - M.sd(p)[0]
        a = diff(q + E) - diff(q - E)
        a -= a @ o * o
        a /= np.linalg.norm(a)
        t = np.linspace(-4, 4, 81)
        t0 = t[np.abs(diff(q + t[:, None] * a)).argmin()]
        Q.append([at + t0 * a, a, o, np.cross(o, a), WIDE])
    # neighbours keep apart: their near ends give way to both sides, then they get narrower, until there is room between them
    n = len(Q)
    E = np.array([[q[0] - REACH * q[1], q[0] + REACH * q[1]] for q in Q])
    O = np.array([q[2] for q in Q])
    X0 = np.array([q[0] for q in Q])
    wide = np.full(n, WIDE)
    T = np.linspace(0, 1, 13)
    for it in range(400):
        moved = False
        push = np.zeros_like(E)
        for i in range(n):
            for j in range(i + 1, n):
                A, C_ = E[i][0] + T[:, None] * (E[i][1] - E[i][0]), E[j][0] + T[:, None] * (E[j][1] - E[j][0])
                D = np.linalg.norm(A[:, None] - C_[None], axis=2)
                k, l = np.unravel_index(D.argmin(), D.shape)
                need = (wide[i] + wide[j]) / 2 + APART - D[k, l]
                if need <= 0.02:
                    continue
                moved = True
                u = X0[i] - X0[j]
                u -= u @ (O[i] + O[j]) / 2 * (O[i] + O[j]) / 2
                u /= np.linalg.norm(u)
                d = min(need, 0.3) / 2 * u
                for e, t in ((0, 1 - T[k]), (1, T[k])):
                    push[i, e] += t * d
                for e, t in ((0, 1 - T[l]), (1, T[l])):
                    push[j, e] -= t * d
        if not moved:
            break
        E += push
        m_ = E.mean(1)
        a_ = E[:, 1] - E[:, 0]
        a_ -= (a_ * O).sum(1)[:, None] * O
        a_ /= np.linalg.norm(a_, axis=1)[:, None]
        m_ = X0 + (m_ - X0) * np.minimum(1, 2.0 / np.maximum(np.linalg.norm(m_ - X0, axis=1), 1e-9))[:, None]
        E = np.stack([m_ - REACH * a_, m_ + REACH * a_], 1)
        if it > 60 and it % 10 == 0:
            wide = np.maximum(wide - 0.1, SLIM)
    for i, (c, m, _) in enumerate(STRAPS[pid]):
        C, M = W.solid(f"bone:{c}_r"), W.solid(f"bone:metacarpal_{m}_r")
        a = (E[i][1] - E[i][0]) / (2 * REACH)
        x = E[i].mean(0)
        t = np.linspace(-2.5, 2.5, 51)
        g = C.sd(x + O[i] + t[:, None] * a)[0] - M.sd(x + O[i] + t[:, None] * a)[0]
        Q[i] = [x + t[np.abs(g).argmin()] * a, a, O[i], np.cross(O[i], a), wide[i]]
    out = []
    for (c, m, _), (x, a, o, w, wd) in zip(STRAPS[pid], Q):
        out.append(strap(hv, x, a, o, w, REACH, wd))
    W.say(pid, "straps", [(c, m, round(q[4], 1)) for (c, m, _), q in zip(STRAPS[pid], Q)])
    return out


PAST = dict(hand=3.0, ulna=3.0, notch=3.0, radius=9.0)


def ends(W, v, past=PAST):
    """where the capsule ends: on the hand 3 mm past the edge of the joint surface of the first row of carpal bones; on the ulna 3 mm past the lower half of its head; between the two forearm bones 3 mm past the radius's ulnar notch (its
    pouch there); on the radius where the source ends it. The source's bag runs on over the whole carpus to the metacarpal bones and hides every ligament and bone there, and strays over the front of the ulna; the capsule of the wrist
    joint is attached to the radius, the ulna and the first row, at the margins of their joint surfaces (TeachMeAnatomy, Kenhub: wrist joint; the card's own fact)
    """
    C = geo.glb(f"{ROOM}/upper_limb_cartilage_wanted_full.glb")
    d = lambda S: np.abs(S.sd(v)[0])
    c = lambda k: d(Solid([C["cart." + k]]))
    u, g = C["cart.head_of_ulna_r"][:2]
    u, g = np.asarray(u, float), np.asarray(g)
    g = g[(u[g][:, :, 1] < 866).all(1)]
    top = np.maximum.reduce(
        [past["ulna"] - d(Solid([(u, g)])), past["notch"] - c("ulnar_notch_of_radius_r"), past["radius"] - c("carpal_surface_of_radius_r")]
    )
    a, h = d(W.solid("bone:radius_r+ulna_r")), d(W.solid("bone:" + "+".join(k + "_r" for k in CARP[2:])))
    return np.minimum(np.maximum(past["hand"] - c("proximal_carpal_row_r"), h - a), np.maximum(top, a - h))


def deep_first(B):
    """the palmar intercarpal ligament: the short pieces between two neighbours lie under the star that spreads from the capitate; the long one from the triquetrum to the scaphoid lies on it (as in the source)"""
    n = [len(f) for _, f in B]
    star = int(np.argmax(n))
    long = int(np.argsort(n)[-2])
    return [i for i in range(len(B)) if i not in (star, long)] + [star, long]


def room_key():
    """bones and wrist cartilage as one skin"""
    near = lambda v: (v[:, 1].min() < 884) & (v[:, 1].max() > 800)
    C = geo.glb(f"{ROOM}/upper_limb_cartilage_wanted_full.glb")
    return "room:" + "+".join(k + "_r" for k in CARP) + "|" + "+".join(k for k in C if near(C[k][0]))


def lay(W, k, R, under, P={}):
    """one ligament of the wrist on the bones and on those under it"""
    h = 0.85
    return W.band(
        k,
        B,
        on=[(R, h)],
        under=under,
        m=h,
        faces=(lambda v, f: P[k]) if k in P else None,
        order=deep_first if k == "palmar_intercarpal_r" else None,
        **(dict(short=0, soft=0.5) if k in P else {}),
        edit=(lambda i, v, f: cut(v, f, (0, 874.2, 0), (0, -1, 0)) if i < 2 else (v, f)) if k == "palmar_ulnocarpal_r" else None,
    )  # its tip on the ulna lies under the palmar radioulnar ligament


def fit(W):
    R = room_key()
    g = raw("upper_limb")
    for k in IN:
        W.shape(k, *g(k))
    P = {**{k: straps(W, k) for k in STRAPS}, "radial_collateral_wrist_r": radial(W)}
    for i, k in enumerate(LIG):
        lay(W, k, R, LIG[:i], P)
    W.skin(
        "wrist_capsule_r",
        B,
        on=[(R, 0.45)] + [("part:" + k, 0.2) for k in IN],
        over=LIG,
        hug=5.0,
        gap=0.35,
        L=1.3,
        m=0.35,
        relax=40,
        n=55,
        rl=0.4,
        opening=lambda v: ends(W, v),
    )
    W.below("wrist_capsule_r", LIG)


TARGETS = {
    "full": dict(
        wrist_capsule_r=1500,
        interosseous_intercarpal_r=60,
        interosseous_metacarpal_r=48,
        distal_radioulnar_disc_r=28,
        palmar_carpometacarpal_r=520,
        dorsal_carpometacarpal_r=400,
        dorsal_metacarpal_r=160,
        palmar_metacarpal_r=160,
        pisohamate_r=36,
        pisometacarpal_r=48,
        palmar_intercarpal_r=1000,
        dorsal_intercarpal_r=640,
        palmar_ulnocarpal_r=460,
        palmar_radiocarpal_r=140,
        dorsal_radiocarpal_r=300,
        radial_collateral_wrist_r=150,
        ulnar_collateral_wrist_r=240,
        palmar_radioulnar_r=140,
        dorsal_radioulnar_r=60,
    ),
    "medium": dict(
        wrist_capsule_r=1050,
        interosseous_intercarpal_r=60,
        interosseous_metacarpal_r=48,
        distal_radioulnar_disc_r=28,
        palmar_carpometacarpal_r=360,
        dorsal_carpometacarpal_r=260,
        dorsal_metacarpal_r=100,
        palmar_metacarpal_r=100,
        pisohamate_r=24,
        pisometacarpal_r=32,
        palmar_intercarpal_r=640,
        dorsal_intercarpal_r=420,
        palmar_ulnocarpal_r=300,
        palmar_radiocarpal_r=90,
        dorsal_radiocarpal_r=200,
        radial_collateral_wrist_r=96,
        ulnar_collateral_wrist_r=150,
        palmar_radioulnar_r=90,
        dorsal_radioulnar_r=40,
    ),
    "low": dict(
        wrist_capsule_r=460,
        interosseous_intercarpal_r=60,
        interosseous_metacarpal_r=48,
        distal_radioulnar_disc_r=28,
        palmar_carpometacarpal_r=190,
        dorsal_carpometacarpal_r=150,
        dorsal_metacarpal_r=64,
        palmar_metacarpal_r=64,
        pisohamate_r=16,
        pisometacarpal_r=20,
        palmar_intercarpal_r=300,
        dorsal_intercarpal_r=200,
        palmar_ulnocarpal_r=170,
        palmar_radiocarpal_r=48,
        dorsal_radiocarpal_r=110,
        radial_collateral_wrist_r=56,
        ulnar_collateral_wrist_r=80,
        palmar_radioulnar_r=50,
        dorsal_radioulnar_r=20,
    ),
}
if __name__ == "__main__":
    W = World("upper_limb", room=["upper_limb"])
    fit(W)
    W.save(f"{WORK}/wrist.world")
    W.dump(f"{WORK}/wrist_fit.pkl")
