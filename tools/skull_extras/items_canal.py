"""Batch 6: the mandibular canal, on its true course inside the bone. The mandible mesh has the canal as a hollow
(a gap of 1.5-2.4 mm between two inner walls): found by rays across the jaw (from the midline outwards) as the
lowest such gap at each depth, from the mandibular foramen (z 22 mm) forward to below the premolars (z 60 mm), then
up and out to the mental foramen. Drawn as a tube seen through the bone (js/regions.js 'tube'); its painted
region is the canal's own wall (within 1.3 mm of the course) and the bone round its two openings."""
import numpy as np
from sk import load, entries, unit

mm = 0.001


def course(M, s):
    """the canal on one side (s = +1 left, -1 right): [(x, y, z)] m"""
    mesh = M['full']['mandible']['mesh']
    pts = []
    for z in np.arange(22, 61, 2):
        run = []
        for y in np.arange(1500, 1545, 0.5):
            L, _, _ = mesh.ray.intersects_location([[0, y * mm, z * mm]], [[s, 0, 0]], multiple_hits=True)
            xs = sorted(abs(L[:, 0]) / mm) if len(L) else []
            if len(xs) == 4 and 0.8 < xs[2] - xs[1] < 4:
                run.append((y, (xs[1] + xs[2]) / 2))
            elif run:
                break
        if run:
            pts.append([s * np.mean([r[1] for r in run]) * mm, np.mean([r[0] for r in run]) * mm, z * mm])
    return np.array(pts)


def shapes():
    M = load()
    E = entries()
    mental = np.array(E['mandible.mental_foramen']['p'])
    foramen = np.array(E['mandible.mandibular_foramen']['p'])
    tubes = []
    for s in (-1, 1):
        c = course(M, s)
        assert len(c) >= 15, (s, len(c))
        m = mental * [s * np.sign(mental[0]), 1, 1]
        inner = m - unit([s, 0, 0.3]) * 0.002   # just inside the mental foramen's opening
        tubes.append(np.vstack([c, inner, m]))
    ends = [t[0] for t in tubes] + [t[-1] for t in tubes]
    right = tubes[0]
    mid = right[len(right) // 2]
    return {'space.mandibular_canal': {'part': 'mandible', 'kind': 'line', 'tube': tubes, 'tube_r': 0.9,
                                       'near_lines': (tubes, 0.0013), 'spots': (ends, 0.0025),
                                       'anchor': (mid, unit([-1, 0, 0.2])), 'view': unit([-0.85, 0.1, 0.5])}}
