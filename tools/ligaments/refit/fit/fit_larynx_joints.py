"""Joints of the larynx, laid into the finished world of fit_larynx.py: the two small capsules on each side, and the ceratocricoid ligaments, which the source atlas lacks.
The capsule of the cricothyroid joint was built 8 mm too far forward, between the plate of the thyroid cartilage and the cricoid (tools/ligaments/larynx.py); it belongs round the tip of
the lower horn, in the small pit on the side of the cricoid. The capsule under the arytenoid was a coarse box that stood off both cartilages. Both are skins round their joint here."""

from world import *
from fit_hand import over
from fit_neck import capsules

T, C = "larynx.thyroid_cartilage", "larynx.cricoid_cartilage"
B = f"bone:{T}+{C}+larynx.arytenoid_cartilage_r+larynx.arytenoid_cartilage_l"
NEW = [f"ceratocricoid_{s}" for s in "rl"]
BASE = "larynx"
OUT = NEW + [f"{k}_{s}" for k in ("cricothyroid_capsule", "cricoarytenoid_capsule") for s in "rl"]


def given(k, r):
    return r


def touch(W, a, b, middle, reach, near):
    """of both cartilages the faces that lie on each other: within `near` mm of the other one, `reach` mm round the middle of the joint"""
    out = []
    for x, y in ((a, b), (b, a)):
        v, f = refine(*W.mesh(x), 0.35)
        s = W.solid("bone:" + y)
        k = (s.sd(v)[0] < near) & (np.linalg.norm(v - middle, axis=1) < reach)
        out.append(compact(v, f[k[f].all(1)]))
    return out


# the ceratocricoid ligaments of the right side (Kenhub; Hirano and others in the textbook chapter on entokey.com): from, to, the way they look, width
BANDS = [
    # front edge of the lower horn to the side of the back part of the arch, above its lower border
    ((-12.2, 1463.4, 4.9), (-11.95, 1461.6, 8.6), (-1.0, 0.1, 0.1), 1.6),
    # back lower edge of the horn to the back of the lower part of the plate
    ((-11.6, 1462.2, 3.7), (-8.6, 1460.4, 3.2), (-0.45, -0.35, -0.82), 1.5),
    # back edge of the joint facet of the horn upwards to the back of the upper part of the plate
    ((-10.5, 1462.6, 3.7), (-7.8, 1467.0, 4.8), (0.15, 0.0, -1.0), 1.5),
]
THICK = 0.35


def fit(W):
    W.solid(B)
    small = dict(L=0.5, m=0.12, rl=0.3, relax=12)
    for s, sg in (("r", -1), ("l", 1)):
        a, b = touch(W, T, C, np.array([sg * 10.8, 1462.3, 4.9]), 2.6, 0.7)
        W.put(f"cricothyroid_capsule_{s}", capsules(W, f"cricothyroid {s}", [("", a, b)], 0.75, bones=B, **small))
        a, b = touch(W, f"larynx.arytenoid_cartilage_{s}", C, np.array([sg * 5.3, 1474.1, 5.8]), 3.6, 0.6)
        W.put(f"cricoarytenoid_capsule_{s}", capsules(W, f"cricoarytenoid {s}", [("", a, b)], 0.75, bones=B, **small))
        m = np.array([-sg, 1, 1.0])
        cap = f"cricothyroid_capsule_{s}"
        q = [over(W, [B, "part:" + cap], np.multiply(a, m), np.multiply(c, m), np.multiply(o, m), w, reach=(0.5, 0.5), h=THICK, bridge=1.0, round_=0.6, room=3.5, step=0.15) for a, c, o, w in BANDS]
        W.band(f"ceratocricoid_{s}", B, on=[], under=[cap], src=q[0], faces=lambda v, f: q, m=0.8 * THICK, gap=THICK - 0.05, thick=THICK, L=0.5, short=0, soft=0.2, rho=0.6, relax=8, n=40)


SIZE = {"ceratocricoid": 190, "cricothyroid_capsule": 240, "cricoarytenoid_capsule": 280}
TARGETS = {lv: {k: int(q * SIZE[k[:-2]]) for k in OUT} for lv, q in (("full", 1.0), ("medium", 0.6), ("low", 0.32))}
if __name__ == "__main__":
    W = load_world(f"{WORK}/larynx.world")
    fit(W)
    W.save(f"{WORK}/larynx_joints.world")
    W.dump(f"{WORK}/larynx_joints_fit.pkl", only=OUT)
