"""Wrist: the ligaments stay on the bones where the source has them, the capsule (a loose bag round everything in the source) is drawn in under them."""

from world import *
from fields import Grid
from tape import fan
from paths import REPO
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
        ((-285.4, 859.2, 19.4), (-287.6, 855.5, 29.0), (-0.62, -0.1, 0.6), 3.0, 0.6, 7.0),
        ((-286.2, 858.6, 18.3), (-290.0, 850.0, 26.0), (-0.756, -0.1, 0.33), 5.2, 1.5, 9.0),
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
        ("hamate", 5, (-252.1, 830.5, 21.7)),
        ("hamate", 4, (-259.2, 829.9, 18.1)),
        ("capitate", 4, (-265.6, 830.6, 15.9)),
        ("capitate", 3, (-271.3, 831.0, 15.2)),
        ("capitate", 3, (-275.1, 832.9, 14.7)),
        ("trapezoid", 3, (-278.4, 832.6, 15.9)),
        ("trapezoid", 2, (-281.0, 831.0, 18.3)),
        ("trapezoid", 2, (-286.9, 834.2, 20.4)),
        ("trapezium", 2, (-289.2, 835.5, 22.9)),
        ("trapezium", 1, (-293.0, 839.0, 25.4)),
        ("trapezium", 1, (-294.9, 844.8, 28.2)),
    ],
    "palmar_carpometacarpal_r": [
        ("hamate", 5, (-256.3, 834.0, 31.7)),
        ("hamate", 4, (-263.3, 833.8, 26.8)),
        ("capitate", 4, (-267.6, 832.6, 26.8)),
        ("capitate", 3, (-273.1, 832.6, 28.9)),
        ("capitate", 2, (-275.9, 833.1, 30.3)),
        ("trapezoid", 2, (-281.3, 833.8, 32.1)),
        ("trapezium", 2, (-285.4, 838.2, 33.3)),
        ("trapezium", 1, (-294.8, 845.0, 36.5)),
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


# The bands between the forearm and the carpal bones. The source draws them for a carpus that stands too far toward the little finger (tools/wrist): with the bones in their right places each runs from its own place on the forearm to the
# bones its card names (Gray 1918; Kenhub, TeachMeAnatomy: wrist joint), with the source's widths. One sheet each: the bones it is seen over, the way it looks, its slips (points its middle runs through, its width there)
COURSES = {
    # from the front edge of the radius, thumb's half, past the inner side of the scaphoid's tubercle to the front of the capitate
    "palmar_radiocarpal_r": [
        ("radius scaphoid lunate capitate", (0, 0, 1), 9.0, [([(-278.4, 866.4, 22), (-272.8, 860.2, 24), (-271.7, 853.5, 27), (-271.0, 845.0, 28)], [6.8, 4.8, 4.2, 4.0])]),
    ],
    # from the front of the head of the ulna to the lunate and the capitate, from the root of its styloid process to the triquetrum
    "palmar_ulnocarpal_r": [
        (
            "ulna lunate triquetrum capitate",
            (0.1, 0, 1),
            8.0,
            [
                ([(-247.6, 872.6, 18), (-252.4, 864.8, 22), (-260.8, 858.2, 29)], [4.2, 4.2, 4.6]),
                ([(-245.6, 872.0, 18), (-254.3, 860.2, 26), (-269.5, 843.0, 28)], [4.4, 4.2, 4.2]),
            ],
        ),
        ("ulna triquetrum", (0.55, 0, 0.83), 8.0, [([(-242.5, 866.0, 15), (-246.5, 859.5, 20), (-251.5, 853.0, 26)], [4.0, 3.6, 3.8])]),
    ],
    # from the back edge of the radius to the triquetrum, with a slip to the lunate and one to the scaphoid
    "dorsal_radiocarpal_r": [
        (
            "radius scaphoid lunate triquetrum",
            (0, 0.1, -1),
            5.0,
            [
                ([(-264.6, 862.4, 7), (-259.8, 855.5, 13), (-252.8, 849.8, 15)], [9.0, 6.5, 5.0]),
                ([(-271.0, 861.2, 6), (-265.8, 852.6, 13)], [6.4, 4.4]),
                ([(-277.2, 860.6, 9), (-274.4, 852.4, 12)], [7.0, 4.4]),
                ([(-261.6, 863.4, 7), (-272.0, 861.4, 6), (-279.4, 860.6, 10)], [2.6, 2.6, 2.6]),  # (their common edge on the radius)
            ],
        ),
    ],
    # from the styloid process of the ulna to the pisiform and to the inner side of the triquetrum
    "ulnar_collateral_wrist_r": [
        (
            "ulna triquetrum pisiform",
            (1, 0, 0.05),
            11.0,
            [([(-242.0, 860.6, 8), (-246.0, 856.2, 18), (-248.0, 851.2, 33)], [4.4, 4.0, 4.0]), ([(-242.4, 859.2, 8.6), (-249.0, 847.2, 18.5)], [4.0, 3.8])],
        ),
    ],
}


GROUND = {  # the deeper ligament that a sheet is stretched over too, not only over the bones
    "palmar_radiocarpal_r": "palmar_intercarpal_r",
    "palmar_ulnocarpal_r": "palmar_intercarpal_r",
    "dorsal_radiocarpal_r": "dorsal_intercarpal_r",
}


def courses(W, pid):
    deep = [("part:" + GROUND[pid], 0.45)] if pid in GROUND else []
    return [fan(W, ["bone:" + "+".join(b + "_r" for b in on.split())] + deep, slips, o, bridge=bridge, h=0.85) for on, o, bridge, slips in COURSES[pid]]


PAST = dict(hand=3.0, ulna=3.0, notch=3.0, radius=3.5)


def ends(W, v, past=PAST):
    """where the capsule ends (> 0: on it, in mm): about 3 mm past the edge of the joint surface of the radius, of the first row of carpal bones and of the lower half of the ulna's head; between the two forearm bones 3 mm past the
    radius's ulnar notch (its pouch there); where it spans from the forearm to the first row it is whole. The source's bag runs on over the whole carpus to the metacarpal bones and hides every ligament and bone there, and strays over
    the front of the ulna; the capsule of the wrist joint is attached to the radius, the ulna and the first row, at the margins of their joint surfaces (TeachMeAnatomy, Kenhub: wrist joint; the card's own fact)
    """
    C = geo.glb(f"{ROOM}/upper_limb_cartilage_wanted_full.glb")
    d = lambda S: np.abs(S.sd(v)[0])
    c = lambda k: d(Solid([C["cart." + k]]))
    b = lambda ks: d(W.solid("bone:" + "+".join(k + "_r" for k in ks)))
    t = W.solid("bone:triquetrum_r")  # (its joint surface for the disc is not painted out to its rim: its upper end counts as such)
    t = t.v, t.f[(t.v[t.f][:, :, 1] > 852.0).all(1)]
    u, g = C["cart.head_of_ulna_r"][:2]
    u, g = np.asarray(u, float), np.asarray(g)
    g = g[(u[g][:, :, 1] < 866).all(1)]
    top = np.maximum.reduce(
        [past["ulna"] - d(Solid([(u, g)])), past["notch"] - c("ulnar_notch_of_radius_r"), past["radius"] - c("carpal_surface_of_radius_r")]
    )
    lid = 872.4 + 3.6 * np.clip((v[:, 2] - 13) / 3, 0, 1)  # (the pouch rises in front of the lower end of the interosseous membrane, not behind it)
    top = np.minimum(top, lid - v[:, 1])
    a, near, far = b(CARP[:2]), b(CARP[2:5]), b(CARP[5:])
    h = np.minimum(near, far)
    on = np.minimum(np.maximum(past["hand"] - np.minimum(c("proximal_carpal_row_r"), d(Solid([t])) + 1.5), h - a), np.maximum(top, a - h))
    return np.maximum(on, np.minimum.reduce([np.minimum(near, a) - 1.2, 8 - np.maximum(near, a), far - near]))


def membrane():
    """the interosseous membrane of the forearm as it is (shapes/): the capsule's pouch lies against its lower end, not in it"""
    Z = np.load(os.path.join(REPO, "tools", "ligaments", "refit", "shapes", "upper_limb.npz"))
    v, f = (Z[f"full/lig.interosseous_membrane_forearm_r__{q}"] for q in "vf")
    return v.astype(float) * 1000, f.astype(np.int64)


def bag(W, over, step=0.6, bridge=6.0, h=0.5, gap=0.35):
    """the capsule: a taut skin h mm over the bone ends with their cartilage, the disc, the lower end of the interosseous membrane and the carpal bones without the pisiform, hollows narrower than twice `bridge` are bridged; it stays `gap` under the faces of the ligaments on it
    and dips into the bone where it ends. (The source's bag was drawn for the old place of the carpus, and wide.)"""
    G = Grid((-298, 838, -8), (-234, 890, 46), step)
    R = room_key().split(":")[1].split("|")
    E = np.minimum(G.sd(W.solid("room:" + "+".join(k for k in R[0].split("+") if "pisiform" not in k) + "|" + R[1])), G.sd(W.solid("part:distal_radioulnar_disc_r")))
    E = np.minimum(E, G.sd(Solid([membrane()])))
    d = ndi.distance_transform_edt(E < bridge, sampling=G.h)
    F = ndi.gaussian_filter(np.minimum(np.where(E < bridge, bridge - d, E), E).astype(np.float32), 0.8 / G.h)
    n = np.nonzero(np.abs(F.ravel()) < 3.5)[0]  # (all that follows happens near the skin)
    g = np.full(F.size, -4.0)
    g[n] = ends(W, G.P[n])
    g = ndi.grey_closing(g.reshape(G.n), size=(int(4.8 / G.h) | 1,) * 3)  # (its edge is one even line, without holes)
    g = ndi.gaussian_filter(g.astype(np.float32), 1.2 / G.h)
    t = np.clip(g / 1.5, 0, 1)
    t = t * t * (3 - 2 * t)
    F = np.minimum(F - (h + 0.6) * t + 0.6, E - h * t + 0.6 * (1 - t))  # (0.6 mm inside the bone where it ends)
    F0 = F.copy()
    for k in over:
        for top in W.tops(k):
            i = n[((G.P[n] > top.v.min(0) - 4) & (G.P[n] < top.v.max(0) + 4)).all(1)]
            x, l = top.at(G.P[i])[:2]
            q = (l < 0.3) & (np.abs(x) < 4) & (t.flat[i] > 0)
            F.flat[i[q]] = np.maximum(F.flat[i[q]], x[q] + gap)
    soft = ndi.gaussian_filter(ndi.grey_dilation(F - F0, size=(int(2.4 / G.h) | 1,) * 3), 0.8 / G.h)  # (the edge of a ligament leaves no crease in it)
    F = np.maximum(F, F0 + soft * np.clip(g / 1.5 - 1, 0, 1))
    t = np.clip(g / 0.9, 0, 1)
    t = t * t * (3 - 2 * t)
    F = np.minimum(F, E - 0.2 * t + 0.6 * (1 - t))  # (never into the bone under the end of a ligament)
    v, f = G.mesh(F, blur=0.35, minvol=50)[:2]
    g = ndi.map_coordinates(g, ((v - G.lo) / G.h).T, order=1)
    v, f = isocut(v, f, g + 0.9)
    lb = eng.bodies(len(v), f)[f[:, 0]]
    return compact(v, f[lb == np.bincount(lb, fnormals(v, f)[1]).argmax()])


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


def own_faces(W, k):
    """the outer faces of the parts that are not laid from the source's faces; None for the others"""
    if not hasattr(W, "own"):
        W.own = {}
    if k not in W.own:
        W.own[k] = straps(W, k) if k in STRAPS else radial(W) if k == "radial_collateral_wrist_r" else courses(W, k) if k in COURSES else None
    return W.own[k]


def lay(W, k, R, under):
    """one ligament of the wrist on the bones and on those under it"""
    h = 0.85
    P = own_faces(W, k)
    return W.band(
        k,
        B,
        on=[(R, h)],
        under=under,
        m=h,
        faces=(lambda v, f: P) if P else None,
        order=deep_first if k == "palmar_intercarpal_r" else None,
        **(dict(short=0, soft=0.5) if P else {}),
        **(dict(relax=8, n=50, fill=6) if k in COURSES else {}),
    )


def fit(W):
    R = room_key()
    g = raw("upper_limb")
    for k in IN:
        W.shape(k, *g(k))
    for i, k in enumerate(LIG):
        lay(W, k, R, LIG[:i])
    W.skin("wrist_capsule_r", B, src=bag(W, LIG), sk=False, lay=0.12, on=[(R, 0.4)] + [("part:" + k, 0.2) for k in IN], over=LIG, gap=0.35, L=1.3, m=0.35, relax=0, n=0)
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
