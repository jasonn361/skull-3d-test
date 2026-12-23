"""Forearm: the membrane between radius and ulna stays as the source has it, on each level.
The oblique cord is laid again: the source draws it as a strip of eight points, 0.5 mm thick, that ends 1.4 mm short of the ulna. Here it is the same band (from the outer side
of the ulna's tuberosity to the radius below the radial tuberosity, its broad side to the front as in Gray, plate 330) with both ends on the bones, beside the tendon of brachialis.
Run: python fit_forearm.py   Out: WORK/forearm_<level>.pkl and _top.pkl, all three levels at once (no lv.py)"""

import pickle
import geo
from paths import WORK

import numpy as np

MEMBRANE, CORD = "lig.interosseous_membrane_forearm_r", "lig.oblique_cord_r"
# the line of each end on its bone, upper and lower corner of the band
ULNA = np.array([(-226.05, 1069.4, -31.35), (-226.05, 1061.2, -31.55)])
RADIUS = np.array([(-233.6, 1050.4, -23.5), (-236.3, 1041.8, -23.2)])
THICK, SINK = 1.0, 0.3  # mm; how far the ends stand in the bone


def cord(rings, seg):
    """a flat band with rounded edges between the two lines: each ring lies between them, so the cut ends follow the bones"""
    mid = lambda l: l.mean(0)
    d = mid(RADIUS) - mid(ULNA)
    d /= np.linalg.norm(d)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V, F = [], []
    for t in np.linspace(0, 1, rings):
        line = (1 - t) * (ULNA - SINK * d) + t * (RADIUS + SINK * d)
        half = (line[0] - line[1]) / 2 * (0.88 + 0.12 * (2 * t - 1) ** 2)  # (a little broader at both ends)
        n = np.cross(d, half)
        n *= THICK / 2 / np.linalg.norm(n)
        V.append(mid(line) + np.outer(np.cos(a), half) + np.outer(np.sin(a), n))
    V = np.vstack(V + [V[0].mean(0)[None], V[-1].mean(0)[None]])
    I = np.arange(rings * seg).reshape(rings, seg)
    J = np.roll(I, -1, 1)
    for x, y, p, q in zip(I[:-1].ravel(), J[:-1].ravel(), I[1:].ravel(), J[1:].ravel()):
        F += [(x, y, q), (x, q, p)]
    F += [(rings * seg, y, x) for x, y in zip(I[0], J[0])] + [(rings * seg + 1, x, y) for x, y in zip(I[-1], J[-1])]
    F = np.array(F)
    P = V[F]
    if np.einsum("ij,ij->", P[:, 0], np.cross(P[:, 1], P[:, 2])) < 0:
        F = F[:, ::-1]
    return V, F


for level, size in (("full", (10, 14)), ("medium", (7, 10)), ("low", (4, 8))):
    source = geo.region("upper_limb_ligaments", level)[MEMBRANE]
    out = {MEMBRANE: source[:2], CORD: cord(*size)}
    pickle.dump(out, open(f"{WORK}/forearm_{level}.pkl", "wb"))
    pickle.dump({k: np.ones(len(v), np.uint8) for k, (v, f) in out.items()}, open(f"{WORK}/forearm_{level}_top.pkl", "wb"))
    print("forearm", level, {k: (len(v), len(f)) for k, (v, f) in out.items()})
