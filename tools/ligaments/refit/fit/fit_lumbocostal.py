"""Lumbocostal ligament, laid again. The source atlas lacks it (TA98 A03.3.04.009); the first one stood with its edge to the front, on the right two thirds of it inside the diaphragm.
It is the strong upper end of the middle layer of the thoracolumbar fascia: from the lower border of the twelfth rib beside its neck to the tip of the transverse process of the first lumbar
vertebra, 1 to 4.5 cm long, on the plane of these processes: diaphragm and quadratus lumborum lie in front of it (Cureus 2017, "The forgotten lumbocostal ligament", 20 sides; Gray 1918,
lumbodorsal fascia: the layer behind the quadratus is attached to this ligament above).
A thin band, broad at the rib and narrow at the process, pulled tight between the two; it gives way to the diaphragm and to the muscles between the processes. The atlas' quadratus lumborum runs
behind the processes at its upper end, which is wrong; the band keeps to the bones, so that it lies as it should once that muscle is put right.
Run: python fit_lumbocostal.py   Out: WORK/lumbocostal_<level>.pkl and _top.pkl, all three levels at once (no lv.py)"""

import pickle
import numpy as np
import geo
from eng import Solid
from fit_second_rib import body
from paths import REPO, WORK
from scipy.interpolate import RectBivariateSpline
from world import refine

THICK = 0.8  # mm, like the other bands between ribs and spine
SIZE = {"full": (10, 5), "medium": (6, 4), "low": (4, 3)}  # points along and across
INTO = {"full": 0.5, "medium": 0.6, "low": 0.8}  # mm: how deep the ends stand in the bones
CLEAR = 0.2  # mm between the band and a muscle
RIB = 15.0, 19.8  # mm from the inner end of the rib, measured sideways: the edge of the band on its lower border, up to where the quadratus lumborum begins
TIP = 0.8, 0.2, -2.0  # the middle of its other edge, inside the end of the process: mm from the tip, above the middle of its height, in front of the middle of its depth
NARROW = 3.0  # mm: its width there; it lies in the plane of the band, so that the band does not twist
WAY = "muscle.diaphragm", "muscle.intertransversarii", "muscle.quadratus_lumborum", "nerve.subcostal", "lig.intertransverse"
MESH = {}
for r in ("thorax", "vertebral_column", "thorax_muscles", "back_muscles", "thorax_nerves", "vertebral_column_ligaments"):
    MESH.update({k: geo.weld(*x)[:2] for k, x in geo.region(r, "full", REPO).items() if k in ("vertebra_l1", "muscle.diaphragm") or k[:-2] in WAY or k[:-2] == "rib_12"})


def ends(sg):
    """the two lines on which the band is attached, each from front to back"""
    s = "l" if sg > 0 else "r"
    v, f = MESH["rib_12_" + s]
    x = sg * v[:, 0] - (sg * v[:, 0]).min()
    c = np.array([v[(x > a) & (x < a + 5)].mean(0) for a in np.arange(6.0, 30.0, 2.0)])  # its axis there
    w = refine(v, f, 0.8)[0]
    at, low = [], []
    for i in range(1, len(c) - 1):
        d = c[i + 1] - c[i - 1]
        d /= np.linalg.norm(d)
        down = np.array([0, -1.0, 0]) + d * d[1]
        q = w[np.abs((w - c[i]) @ d) < 0.7]
        low.append(q[np.argmax((q - c[i]) @ down)])
        at.append(sg * low[-1][0] - (sg * v[:, 0]).min())
    fit = [np.polyfit(at, np.array(low)[:, i], 2) for i in range(3)]  # (an even line through the lowest points)
    rib = lambda t: np.stack([np.polyval(p, RIB[0] + (RIB[1] - RIB[0]) * t) for p in fit], -1)
    v = MESH["vertebra_l1"][0]
    x = sg * v[:, 0]
    q = v[x > x.max() - 7]
    c = np.array([sg * (x.max() - TIP[0]), (q[:, 1].max() + q[:, 1].min()) / 2 + TIP[1], (q[:, 2].max() + q[:, 2].min()) / 2 + TIP[2]])
    w = (rib(1.0) - rib(0.0)) * (1, 0, 1)
    return rib, lambda t: c + (t - 0.5)[:, None] * NARROW * w / np.linalg.norm(w)


def band(sg, rows=25, columns=9, free=5, rounds=600):
    """the middle surface: rows from the rib to the process"""
    s = "l" if sg > 0 else "r"
    t = np.linspace(0, 1, columns)
    a, b = (g(t) for g in ends(sg))
    R = a + (b - a) * np.linspace(0, 1, rows)[:, None, None]
    l = np.linalg.norm(R[:, -1] - R[:, 0], axis=1)
    wide = l[0] + (l[-1] - l[0]) * np.linspace(0, 1, rows)
    wide[0] = wide[-1] = 0
    way = [Solid([MESH[k if k in MESH else f"{k}_{s}"]]) for k in WAY]
    bones = Solid([MESH["rib_12_" + s], MESH["vertebra_l1"]])
    for i in range(rounds):
        R[1:-1] += 0.5 * ((R[2:] + R[:-2]) / 2 - R[1:-1])
        side = (R[:, 2:] + R[:, :-2]) / 2 - R[:, 1:-1]
        R[1:-1, 1:-1] += 0.25 * side[1:-1]
        d = R[:, -1] - R[:, 0]  # (as broad as the way from one end to the other asks for: the back edge gives)
        l = np.linalg.norm(d, axis=1)
        R += (d / l[:, None] * np.maximum(wide - l, 0)[:, None])[:, None] * t[None, :, None]
        p = R[1:-1].reshape(-1, 3)
        for S, clear in [(q, CLEAR) for q in way] + [(bones, 0.0)]:
            d, _, c = S.sd(p)
            if S is bones:
                d[-free * columns :] = 9  # (there it goes into the process)
            need = np.maximum(THICK / 2 + clear - d, 0)
            n = (p - c) * np.sign(d)[:, None]
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            p = p + n * np.minimum(need, 0.3)[:, None]
        R[1:-1] = p.reshape(rows - 2, columns, 3)
    return R


def level(R, sg, size, into):
    """fewer points, and the upper end a little inside the rib"""
    u, w = np.linspace(0, 1, R.shape[0]), np.linspace(0, 1, R.shape[1])
    P = np.stack([RectBivariateSpline(u, w, R[..., i], s=0.02)(np.linspace(0, 1, size[0]), np.linspace(0, 1, size[1])) for i in range(3)], -1)
    d = P[0] - P[1]
    P[0] += d / np.linalg.norm(d, axis=1)[:, None] * into
    return body(P, THICK, (0, 0, -1.0))


if __name__ == "__main__":
    B = {s: band(sg) for s, sg in (("r", -1), ("l", 1))}
    for lv, size in SIZE.items():
        out = {f"lig.lumbocostal_{s}": level(R, 1 if s == "l" else -1, size, INTO[lv]) for s, R in B.items()}
        pickle.dump(out, open(f"{WORK}/lumbocostal_{lv}.pkl", "wb"))
        pickle.dump({k: (np.arange(len(v)) < len(v) // 2).astype(np.uint8) for k, (v, f) in out.items()}, open(f"{WORK}/lumbocostal_{lv}_top.pkl", "wb"))
        print("lumbocostal", lv, {k: (len(v), len(f), v.min(0).round(1).tolist(), v.max(0).round(1).tolist()) for k, (v, f) in out.items()})
    pickle.dump(B, open(f"{WORK}/lumbocostal_middle.pkl", "wb"))
