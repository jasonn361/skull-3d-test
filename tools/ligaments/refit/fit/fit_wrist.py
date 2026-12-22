"""Wrist: the ligaments stay on the bones where the source has them, the capsule (a loose bag round everything in the source) is drawn in under them."""

from world import *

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


def radial(v, f):
    """the radial collateral ligament comes down from the styloid process and parts into a slip to the scaphoid (deep) and one to the trapezium; the source draws them as three sheets joined along one line"""
    n = fnormals(v, f)[0]
    e, inv, c = edges(f)
    m = len(f)
    own = [[] for _ in e]
    for i, k in enumerate(inv):
        own[k].append(i % m)
    P = np.array([o for o in own if len(o) == 2 and n[o[0]] @ n[o[1]] > np.cos(np.radians(35))])
    l = connected_components(sp.coo_matrix((np.ones(len(P)), (P[:, 0], P[:, 1])), (m, m)), directed=False)[1]
    ar = np.bincount(l, fnormals(v, f)[1])
    x = v[f].mean(1)
    big = [i for i in np.nonzero(ar > 8)[0]]
    look = lambda i, d: (n[l == i] * np.array(d)).sum(1).mean() > 0
    slip = [i for i in big if x[l == i][:, 0].mean() > -284.2 and look(i, (-1, 0, 0))]
    main = [i for i in big if x[l == i][:, 0].mean() <= -284.2 and look(i, (-1, 0, 0))]
    return [compact(v, f[np.isin(l, slip)]), compact(v, f[np.isin(l, main)])]


def fit(W):
    from_room = [k for k in geo.glb(f"{ROOM}/upper_limb_cartilage_wanted_full.glb")]
    near = lambda k: (lambda v: (v[:, 1].min() < 884) & (v[:, 1].max() > 800))(W.mesh(k)[0])
    R = "room:" + "+".join(k + "_r" for k in CARP) + "|" + "+".join(k for k in from_room if near(k))
    g = raw("upper_limb")
    for k in IN:
        W.shape(k, *g(k))
    for i, k in enumerate(LIG):
        h = 1.3 if k[:6] == "radial" else 0.85
        W.band(
            k,
            B,
            on=[(R, h)],
            under=LIG[:i],
            m=h,
            faces=radial if k[:6] == "radial" else None,
            edit=(lambda i, v, f: cut(v, f, (0, 874.2, 0), (0, -1, 0)) if i < 2 else (v, f)) if k == "palmar_ulnocarpal_r" else None,
        )  # its tip on the ulna lies under the palmar radioulnar ligament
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
        opening=lambda v: np.where(
            (v[:, 2] > 28) & (np.abs(v[:, 0] + 253) < 6) & (np.abs(v[:, 1] - 840) < 7), W.solid("bone:hamate_r").sd(v)[0] - 1.0, 1.0
        ),
    )  # the pisiform and the hook of the hamate stand out of it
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
