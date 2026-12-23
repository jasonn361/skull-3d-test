"""Knuckles: the palmar ligaments (plates) of the metacarpophalangeal joints, which the source atlas lacks (it has those of the interphalangeal joints). Laid into the finished world of fit_fingers.py.
A plate covers the palm side of its joint between the two collateral ligaments: firm on the front edge of the base of the proximal phalanx, loose towards the neck of the metacarpal bone (Kenhub: metacarpophalangeal joints;
en.wikipedia: palmar plate). In life it is 2 to 3 mm thick; here the flexor tendons leave room for 0.7 mm between them and the capsule. The deep transverse metacarpal ligament joins the plates of the fingers II to V: it is laid again, on their edges."""

import sys
from world import *
from fit_fingers import B, CAPS, R
from fit_hand import over

PLATE = "palmar_metacarpophalangeal_r"
CROSS = "deep_transverse_metacarpal_r"
SIDE = "collateral_metacarpophalangeal_r"


def middle(v, f):
    """the loose pieces of a part: (points, mean)"""
    lb = eng.bodies(len(v), f)
    return [(v[lb == i], v[lb == i].mean(0)) for i in range(lb.max() + 1)]


def joints(W):
    """for every joint: its middle, the way along the finger, across it and to the palm, the distance between the collateral ligaments"""
    c = [m for _, m in middle(*[np.asarray(W.parts[SIDE][k]) for k in "VF"])]
    out = []
    for i in range(1, 6):
        m, p = W.mesh(f"metacarpal_{i}_r")[0], W.mesh(f"proximal_phalanx_hand_{i}_r")[0]
        j = m[np.argsort(cKDTree(p).query(m)[0])[:40]].mean(0)
        a, b = sorted(c, key=lambda x: np.linalg.norm(x - j))[:2]
        x = p.mean(0) - j
        x /= np.linalg.norm(x)
        u = b - a
        wide = np.linalg.norm(u)
        u = u / wide
        u -= u @ x * x
        u /= np.linalg.norm(u)
        o = np.cross(x, u)
        # (the palm lies in front; at the thumb it looks to the fingers)
        o = o if o @ ([0, 0, 1.0] if i > 1 else [0.58, -0.04, 0.81]) > 0 else -o
        out.append((i, (a + b) / 2, x, u, o, wide))
    return out


def fit(W):
    W.solid(B)
    skin = middle(np.asarray(W.parts[CAPS[0]]["V"]), np.asarray(W.parts[CAPS[0]]["F"]))
    P = []
    for i, j, x, u, o, wide in joints(W):
        v = min(skin, key=lambda q: np.linalg.norm(q[1] - j))[0] - j
        front = v[(v @ o > 0) & (np.abs(v @ u) < 0.25 * np.maximum(v @ o, 0) + 1.5)]  # the capsule's wall on the palm side, near the middle
        lo, hi = np.percentile(front @ x, [1, 99])
        h = lambda s: np.median((front @ o)[np.abs(front @ x - s) < 1.2])
        a, c = j + (lo + 2.2) * x + h(lo + 2.2) * o, j + hi * x + h(hi - 0.6) * o
        W.say("joint", i, "between the side ligaments", round(wide, 1), "capsule from", round(lo, 1), "to", round(hi, 1), "to the palm", np.round(o, 2))
        P.append(over(W, [B, "part:" + CAPS[0]], a, c, o, wide - 3.0, reach=(0.8, 1.4), h=0.7, bridge=4.0, round_=2.2))
    W.band(PLATE, B, on=[], under=CAPS[:1] + [SIDE], src=P[0], faces=lambda v, f: P, m=0.6, gap=0.6, thick=0.7, L=1.2, short=0, soft=0.7, rho=2.2, relax=10, n=50)
    W.band(CROSS, B, on=[(R, 0.45)], under=CAPS[:1] + [SIDE, PLATE], m=0.45)


NEW = [PLATE, CROSS]
BASE = "fingers"
OUT = NEW


def given(k, r):
    return r


TARGETS = {"full": {PLATE: 1000, CROSS: 160}, "medium": {PLATE: 600, CROSS: 100}, "low": {PLATE: 300, CROSS: 64}}
if __name__ == "__main__":
    W = load_world(f"{WORK}/fingers.world")
    fit(W)
    W.save(f"{WORK}/plates.world")
    W.dump(f"{WORK}/plates_fit.pkl", only=OUT)
