"""Batch 6: the mandibular canal. It runs inside the bone, so it is shown as its course projected onto the outer
surface of the ramus and body (a wash, under the other marks): from the level of the mandibular foramen down and
forward, below the molar roots about a third of the way up from the lower border, to the mental foramen."""
import numpy as np
from sk import load, outward, smooth, unit

mm = 0.001
COURSE = [(22, 1540), (26, 1535), (30, 1530), (34, 1525), (38, 1521), (42, 1518), (46, 1516), (50, 1514), (54, 1513),
          (58, 1512), (62, 1511), (66, 1510)]   # (z, y) mm, right side


def shapes():
    M = load()
    pts = []
    zy = np.array(COURSE, float)
    t = np.linspace(0, len(zy) - 1, 60)
    fine = np.c_[np.interp(t, np.arange(len(zy)), zy[:, 0]), np.interp(t, np.arange(len(zy)), zy[:, 1])]
    for z, y in fine:
        c, n = outward(M, 'mandible', np.array([-30 * mm, y * mm, z * mm]), [-1, 0, 0.15], reach=0.05)
        pts.append(c)
    pts = smooth(np.array(pts), 2)
    return {'space.mandibular_canal': {'part': 'mandible', 'kind': 'line', 'k': 0, 'paired': True,
                                       'band': [pts, 0.0015], 'anchor': (pts[len(pts) // 2], unit([-1, 0, 0.3])),
                                       'view': unit([-0.85, -0.05, 0.5])}}
