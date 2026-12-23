"""Hand: what the source atlas lacks or has in a wrong part. Laid into the finished world of fit_wrist.py (wrist.world).
The saddle joint of the thumb gets a capsule and the ligaments of its own that the textbooks give it (Kenhub: trapeziometacarpal joint; en.wikipedia: carpometacarpal joint; sizes: Gomez, Acta Orthop Belg, table II;
VJST 2244, 30 hands): anterior oblique, posterior oblique, dorsoradial, and the first intermetacarpal ligament outside the capsule. The source draws a small tile for each of them among the carpometacarpal and metacarpal ligaments
of the fingers II to V, whose own cards say II to V: those tiles go (CUT). The radiate carpal ligament, an object and a term of its own (TA98 A03.5.11.103), leaves the palmar intercarpal ligaments as it is."""

import sys
from world import *
from fit_wrist import B, CARP, LIG, lay, room_key
from fit_neck import capsules, facing, stack, strap
from fields import Grid
from skimage import measure

THUMB = ["trapezium_r", "metacarpal_1_r"]
CAP = "thumb_carpometacarpal_capsule_r"


def over(W, keys, a, c, o, wide, reach=(1.6, 1.6), h=0.6, bridge=2.5, round_=1.2, room=9, step=0.4):
    """the outer face of a band from point a to point c, laid over these solids like tape: the skin h mm above them (hollows narrower than `bridge` are bridged) between two planes, `wide` apart, that hold the line a c and look along o.
    reach: how far it goes on past a and past c; its corners are round. room, step: (mm) how far round it and how finely it looks"""
    a, c, o = (np.array(x, float) for x in (a, c, o))
    G = Grid(np.minimum(a, c) - room, np.maximum(a, c) + room, step)
    E = np.min([G.sd(W.solid(k)) for k in keys], 0)
    d = ndi.distance_transform_edt(E < bridge, sampling=G.h)
    F = np.minimum(np.where(E < bridge, bridge - d, E), E)
    v, f, _, _ = measure.marching_cubes(ndi.gaussian_filter(F.astype(np.float32), 1.2), h, spacing=(G.h,) * 3)
    v, f = v + G.lo, f.astype(np.int64)
    N, A = fnormals(v, f)
    g = np.stack(np.gradient(F, G.h), -1)[tuple(np.round((v[f].mean(1) - G.lo) / G.h).astype(int).T)]
    if (np.einsum("ij,ij->i", N, g) * A).sum() < 0:  # its faces look away from the bones
        f = f[:, ::-1]
    n = np.linalg.norm(c - a)
    x = (c - a) / n
    o = o - o @ x * x
    o /= np.linalg.norm(o)
    w = np.cross(x, o)
    s, t, u = (v - a) @ x, (v - a) @ w, (v - a) @ o
    m = (n + reach[1] - reach[0]) / 2
    half = (n + sum(reach)) / 2
    r = min(wide / 2 - 0.05, round_)
    g = r - np.hypot(np.maximum(np.abs(s - m) - (half - r), 0), np.maximum(np.abs(t) - (wide / 2 - r), 0))
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, v[f].astype(np.float32))
    v, f = isocut(v, f, g)
    # only what is seen from the side o looks to, not the far side of the bones
    N, _ = fnormals(v, f)
    q = v[f].mean(1) + 0.02 * N + 0.02 * o
    seen = (N @ o > 0) & (sc.run(q.astype(np.float32), np.tile(o.astype(np.float32), (len(q), 1)), output=1)["primID"] < 0)
    v, f = compact(v, f[seen])
    lb = eng.bodies(len(v), f)[f[:, 0]]
    return compact(v, f[lb == np.bincount(lb, fnormals(v, f)[1]).argmax()])


def thumb(W):
    s = facing(W, "upper_limb_joint_cartilages", ["cart.carpometacarpal_r"], ["trapezium_r", "trapezoid_r", "capitate_r", "hamate_r"] + [f"metacarpal_{i}_r" for i in range(1, 6)])
    mc = s["metacarpal_1_r"][0]
    T = cKDTree(refine(*mc, 0.6)[0])
    tz = min(s["trapezium_r"], key=lambda q: np.median(T.query(q[0])[0]))
    two = "bone:" + "+".join(THUMB)
    rest = W.solid("bone:" + "+".join(k + "_r" for k in CARP if k + "_r" not in THUMB))
    W.parts[PALM] = given(PALM, W.parts[PALM])
    bands = Solid([(q["V"], q["F"]) for q in [W.parts[PALM], given("dorsal_carpometacarpal_r", W.parts["dorsal_carpometacarpal_r"]), W.parts["first_intermetacarpal_r"]]])
    W.put(CAP, capsules(W, "saddle joint of the thumb", [("", mc, tz)], 2.0, bones=two, off=(lambda p: np.minimum(rest.sd(p)[0], bands.sd(p)[0] + 0.1), 0.55), over=["dorsal_carpometacarpal_r", "radial_collateral_wrist_r"]))
    # the strap from the trapezium to metacarpal II lies on the edge of the saddle joint: it is laid again, over the capsule
    a, c, o, wide = OVER
    p = over(W, [B, "part:" + CAP], a, c, o, wide)
    W.band(STRAP, B, on=[], under=[CAP], src=p, faces=lambda v, f: [(v, f)], m=0.6, thick=0.8, L=0.8, short=0, soft=0.5, rho=1.4, relax=8, n=50)
    # a point on the trapezium, a point on the base of metacarpal I, the way it looks outward in between, width, thickness
    for k, a, c, o, wide, t in BANDS:
        p = over(W, [B, "part:" + CAP], a, c, o, wide, h=t)
        W.band(k, B, on=[], under=[CAP], src=p, faces=lambda v, f: [(v, f)], m=0.8 * t, gap=t - 0.1, thick=t, L=0.8, short=0, soft=0.5, rho=1.6, relax=8, n=50)


PALM = "palmar_carpometacarpal_r"
STRAP = "palmar_trapezium_strap_r"
OVER = ((-279.2, 842.4, 29.0), (-281.3, 835.5, 29.0), (0.7, -0.1, 0.7), 2.4)
BANDS = [
    # from the tubercle of the trapezium obliquely to the ulnar side of the palmar corner of the base ("palmar beak")
    ("anterior_oblique_thumb_r", (-279.0, 847.8, 34.0), (-281.6, 839.4, 33.4), (0.55, -0.25, 0.8), 4.8, 0.9),
    # from the dorsoradial tubercle of the trapezium to the back edge of the base
    ("dorsoradial_thumb_r", (-288.6, 849.6, 23.6), (-294.8, 842.8, 26.6), (-0.75, 0.45, -0.5), 5.4, 1.4),
    # from the back of the trapezium, ulnar side, to the ulnar side of the base
    ("posterior_oblique_thumb_r", (-286.4, 842.4, 19.4), (-289.0, 837.4, 24.4), (-0.45, -0.45, -0.77), 4.0, 1.2),
]
# closed bands between two bones: the path of the middle, its ends a little inside the bones; width, thickness (mm), the way the broad side lies
CORDS = {
    # outside the capsule, from the back and thumb side of the base of metacarpal II between the two bases to the ulnar side of the palmar corner of metacarpal I
    "first_intermetacarpal_r": [
        ([(-286.6, 832.2, 21.6), (-287.0, 834.4, 23.8), (-285.6, 834.8, 26.0), (-284.0, 834.8, 28.0), (-282.6, 835.6, 30.2), (-282.3, 838.3, 31.5)], 2.6, 0.9, (-0.4, -0.77, 0.5))
    ],
    # capitate to metacarpal III, hamate to metacarpal IV, where the four bones meet
    "interosseous_carpometacarpal_r": [
        ([(-263.9, 836.2, 22.4), (-262.5, 835.1, 23.0), (-261.3, 834.2, 23.6), (-261.4, 832.6, 23.9), (-262.9, 831.0, 23.8)], 1.7, 0.8, (0, 0, 1)),
        ([(-257.6, 836.8, 23.1), (-258.9, 835.7, 23.9), (-259.8, 834.5, 24.5), (-259.9, 833.2, 24.8)], 1.8, 0.9, (0.3, 0.25, 0.9)),
    ],
}


# from the back of the styloid process of the ulna down to the back of the triquetrum (Elsevier 21969, en.wikipedia: dorsal ulnocarpal ligament), on the line of the source's object, whose third slip to the lunate
# no text gives; the ulnar collateral and the dorsal radiocarpal ligament cross its edges and are laid again over it
ULNO = ((-244.2, 858.4, 8.8), (-247.2, 850.2, 12.0), (-0.1, -0.1, -0.98), 4.2)


def ulnocarpal(W):
    a, c, o, wide = ULNO
    p = over(W, [B, "part:wrist_capsule_r"], a, c, o, wide, reach=(1.2, 0.8), h=0.7)
    W.band("dorsal_ulnocarpal_r", B, on=[], under=["wrist_capsule_r"], src=p, faces=lambda v, f: [(v, f)], m=0.6, gap=0.55, thick=0.75, L=0.8, short=0, soft=0.5, rho=1.8, relax=8, n=50)
    for k in ("dorsal_radiocarpal_r", "ulnar_collateral_wrist_r"):
        lay(W, k, room_key(), ["wrist_capsule_r", "dorsal_ulnocarpal_r", STAR] + LIG[: LIG.index(k)])


# from the front edge of the radius to the front of the lunate, under the palmar ulnocarpal ligament: the source's palmar radiocarpal ligament has only its fibres to the capitate
# (Gray, TeachMeAnatomy, en.wikipedia: to both rows of carpal bones, scaphoid, lunate and triquetrum first)
LUNATE = ((-260.6, 866.4, 26.0), (-256.6, 857.0, 25.8), (0, 0, 1.0), 5.2)


def radiolunate(W):
    a, c, o, wide = LUNATE
    p = over(W, [B, "part:wrist_capsule_r"], a, c, o, wide, reach=(1.4, 1.4), h=0.7)
    W.band("palmar_radiolunate_r", B, on=[], under=["wrist_capsule_r"], src=p, faces=lambda v, f: [(v, f)], m=0.6, gap=0.55, thick=0.75, L=0.9, short=0, soft=0.6, rho=2.0, relax=8, n=50)
    k = "palmar_ulnocarpal_r"
    lay(W, k, room_key(), ["wrist_capsule_r", "palmar_radiolunate_r", STAR] + LIG[: LIG.index(k)])


STAR = "radiate_carpal_r"  # the source's own object, with bands from the head of the capitate to the bones round it


def star(W):
    k = SPLIT[STAR]
    r = W.parts[k]
    W.parts[STAR], W.parts[k] = given(STAR, r), given(k, r)
    W.order.insert(W.order.index(k), STAR)


def fit(W):
    W.solid(B)
    W.say("bones ready")
    star(W)
    for k, q in CORDS.items():
        W.shape(k, *stack([strap(p, wide, thick, up=up) for p, wide, thick, up in q]))
    thumb(W)
    radiolunate(W)
    ulnocarpal(W)


NEW = [CAP, STRAP] + [b[0] for b in BANDS] + list(CORDS) + ["palmar_radiolunate_r", "palmar_ulnocarpal_r", "dorsal_ulnocarpal_r", "dorsal_radiocarpal_r", "ulnar_collateral_wrist_r"]
JOIN = {"palmar_radiolunate_r": "palmar_radiocarpal_r", STRAP: PALM}  # (a body of that ligament, laid on its own because it lies deeper)
SPLIT = {STAR: "palmar_intercarpal_r"}  # (lv.py: a body of a finished part that becomes a part of its own)
BASE = "wrist"  # (lv.py: whose finished levels the new parts lie on)
# the tiles of the thumb in the parts of the fingers II to V: where the middle of each lies
CUT = {
    "palmar_carpometacarpal_r": [(-288.9, 847.6, 33.6), (-280.7, 837.8, 29.0)],  # (the second one is laid again: STRAP)
    "dorsal_carpometacarpal_r": [(-290.9, 847.1, 24.3), (-289.0, 841.0, 20.6)],
    "dorsal_metacarpal_r": [(-288.0, 835.0, 23.0)],
    "palmar_metacarpal_r": [(-281.0, 834.0, 31.0)],
    "interosseous_metacarpal_r": [(-285.0, 835.0, 27.0)],
    SPLIT[STAR]: [(-265.1, 843.7, 26.2)],
}
OUT = NEW + list(CUT) + [STAR, "palmar_radiocarpal_r"]


def given(k, r):
    """a part of fit_wrist.py as it stays: without its tiles at the thumb; the star of the radiate carpal ligament alone, the intercarpal ligaments without it"""
    own = SPLIT.get(k)
    if k not in CUT and not own:
        return r
    at = CUT[own or k]
    away = lambda x: (min(np.linalg.norm(x - np.array(c)) for c in at) < (3.0 if own or k in SPLIT.values() else 2.0)) != bool(own)
    v, f = np.asarray(r["V"], float), np.asarray(r["F"], np.int64)
    lb = eng.bodies(len(v), f)
    m = np.stack([np.bincount(lb, v[:, i]) for i in range(3)], 1) / np.bincount(lb)[:, None]
    gone = np.array([away(x) for x in m])
    assert (~gone if own else gone).sum() == len(at), (k, m.round(1).tolist())
    keep = ~gone[lb]
    q = dict(r)
    q["V"], q["F"] = v[keep], (np.cumsum(keep) - 1)[f[keep[f[:, 0]]]]
    if "top" in r:
        q["top"] = np.asarray(r["top"])[keep]
    if "skins" in r:
        q["skins"] = [x for x in r["skins"] if not away(x["v"].mean(0))]
    print(k, "without", gone.sum(), "pieces:", len(v), ">", keep.sum(), "points")
    return q


# triangles at each level: full, medium, low
SIZE = {
    CAP: (420, 280, 120),
    STRAP: (65, 45, 24),
    "anterior_oblique_thumb_r": (100, 64, 36),
    "dorsoradial_thumb_r": (100, 64, 36),
    "posterior_oblique_thumb_r": (90, 56, 32),
    "first_intermetacarpal_r": (130, 80, 40),
    "interosseous_carpometacarpal_r": (180, 110, 56),
    "dorsal_ulnocarpal_r": (80, 52, 28),
    "palmar_radiolunate_r": (70, 46, 24),
    "palmar_ulnocarpal_r": (460, 300, 170),
    "dorsal_radiocarpal_r": (300, 200, 110),
    "ulnar_collateral_wrist_r": (240, 150, 80),
}
TARGETS = {lv: {k: n[i] for k, n in SIZE.items()} for i, lv in enumerate(("full", "medium", "low"))}
if __name__ == "__main__":
    W = load_world(f"{WORK}/wrist.world")
    fit(W)
    for k in CUT:
        if k != PALM and k != SPLIT[STAR]:
            W.parts[k] = given(k, W.parts[k])
    W.save(f"{WORK}/hand.world")
    W.dump(f"{WORK}/hand_fit.pkl", only=OUT, join=JOIN)
