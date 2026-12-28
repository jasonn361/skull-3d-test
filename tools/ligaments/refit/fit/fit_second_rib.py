"""Second sternocostal joint: the intra-articular ligament, which the source atlas lacks (TA98 A03.3.05.002).
A thin level plate from the inner end of the second costal cartilage to the fibrocartilage between manubrium and body of the breastbone; it parts the joint into an upper and
a lower space (Kenhub, Sternocostal joints; Gray 1918). In the models cartilage and breastbone meet without a gap, except at the back: there the plate is seen between them, further
in front its edges stand 1 to 2 mm in both, so it shows as soon as one of them is hidden, cut or see-through.
Run: python fit_second_rib.py   Out: WORK/second_rib_<level>.pkl and _top.pkl, all three levels at once (no lv.py)"""

import pickle
import igl
import geo
from paths import WORK

import numpy as np

THICK, INTO_BONE, INTO_CARTILAGE, LEAST = 1.1, 0.9, 0.9, 1.7  # mm; LEAST: how far the plate reaches from the joint line into the cartilage at least
FRONT_TO_BACK = 71.2, 80.3  # z of the joint, from the back wall to the front one
BONES = geo.region("thorax")


def inside(k, p):
    v, f = BONES[k][:2]
    return igl.fast_winding_number(v.astype(float), f.astype(np.int64), p) > 0.5


def section(z, sg, h=0.1):
    """where the line between manubrium and body meets the joint at this depth (x, y), and where the cartilage begins on that height"""
    x, y = np.arange(9.0, 24.0, h), np.arange(1347.0, 1357.0, h)
    X, Y = np.meshgrid(x, y)
    p = np.stack([sg * X.ravel(), Y.ravel(), np.full(X.size, z)], 1)
    M, B, C = (inside(k, p).reshape(X.shape) for k in ("manubrium", "sternum_body", "cartilage.costal_2_" + ("r" if sg < 0 else "l")))
    top = np.where(M.any(0), M.argmax(0), -1)  # the lowest point of the manubrium above each x
    low = np.where(B.any(0), len(y) - 1 - B[::-1].argmax(0), -1)  # the highest point of the body
    meet = (top >= 0) & (low >= 0) & (np.abs(top - low) * h < 0.8)
    i = np.nonzero(meet)[0].max()
    j = (top[i] + low[i]) // 2
    row = C[max(j - 2, 0) : j + 3].any(0)
    return x[i], y[j], x[np.nonzero(row)[0].min()]


def body(R, thick, up):
    """a closed plate round the grid of points R (rows x columns x 3), thinner at its edge; the outer face, which comes first in the list of points, looks to the side of up"""
    rows, columns = R.shape[:2]
    n = np.cross(np.gradient(R, axis=0), np.gradient(R, axis=1))
    n /= np.linalg.norm(n, axis=2)[..., None]
    n *= np.sign(n @ np.array(up, float))[..., None]
    i, j = np.indices(R.shape[:2])
    rim = (i == 0) | (i == rows - 1) | (j == 0) | (j == columns - 1)
    t = thick / 2 * np.where(rim, 0.5, 1.0)[..., None]
    N = rows * columns
    V = np.vstack([(R + n * t).reshape(-1, 3), (R - n * t).reshape(-1, 3)])
    I = np.arange(N).reshape(rows, columns)
    q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    face = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    loop = np.concatenate([I[0, :-1], I[:-1, -1], I[-1, :0:-1], I[:0:-1, 0]])
    a, b = loop, np.roll(loop, -1)
    F = np.vstack([face, face[:, ::-1] + N, np.stack([b, a, a + N], 1), np.stack([b, a + N, b + N], 1)])
    P = V[F]
    if np.einsum("ij,ij->", P[:, 0], np.cross(P[:, 1], P[:, 2])) < 0:
        F = F[:, ::-1]
    return V, F


def plate(sg, rows, columns):
    z = np.linspace(*FRONT_TO_BACK, 25)
    S = np.array([section(q, sg) for q in z])
    fit = [np.polyfit(z, S[:, i], 3) for i in range(3)]  # (an even plate through the readings)
    R = []
    for q in np.linspace(*FRONT_TO_BACK, rows):
        joint, y, cartilage = (np.polyval(c, q) for c in fit)
        a, b = joint - INTO_BONE, max(cartilage + INTO_CARTILAGE, joint + LEAST)
        R.append([(sg * x, y, q) for x in np.linspace(a, b, columns)])
    return body(np.array(R), THICK, (0, 1.0, 0))


if __name__ == "__main__":
    for level, size in (("full", (9, 5)), ("medium", (6, 4)), ("low", (4, 3))):
        out = {f"lig.intra_articular_sternocostal_{s}": plate(sg, *size) for s, sg in (("r", -1), ("l", 1))}
        pickle.dump(out, open(f"{WORK}/second_rib_{level}.pkl", "wb"))
        pickle.dump({k: np.ones(len(v), np.uint8) for k, (v, f) in out.items()}, open(f"{WORK}/second_rib_{level}_top.pkl", "wb"))
        print("second rib", level, {k: (len(v), len(f), v.min(0).round(1).tolist(), v.max(0).round(1).tolist()) for k, (v, f) in out.items()})
