"""Batch 5: the whole orbital margin (both sides): the ring round the orbit's opening, drawn as a line on each bone
that forms it: frontal (above and the upper lateral and medial parts), zygomatic (lateral and inferolateral),
maxilla (inferomedial, and medially the anterior lacrimal crest of its frontal process)."""
import numpy as np
from sk import load, smooth, unit
from items_face import orbit_rim
import paint

mm = 0.001


def edge(M, part, ys, pick, box):
    """for each height, the bone's vertex at the orbit's edge (pick: 'max x' = most medial on the right side for
    the lateral margin, 'min x' = most lateral for the medial margin) inside box (x0, x1, z0) mm"""
    v = M['full'][part]['v'] / mm
    out = []
    for y in ys:
        s = v[(abs(v[:, 1] - y) < 1.5) & (v[:, 0] > box[0]) & (v[:, 0] < box[1]) & (v[:, 2] > box[2])]
        if len(s):
            out.append(s[np.argmax(s[:, 0]) if pick == 'max x' else np.argmin(s[:, 0])] * mm)
    return out


def shapes():
    M = load()
    rim = {a: (p, q) for a, p, q in orbit_rim(M, np.arange(0, 360, 4))}
    frontal = [rim[a][1] for a in sorted(rim) if rim[a][0] == 'frontal_bone' and 12 <= a <= 146]
    zyg = [rim[a][1] for a in sorted(rim) if rim[a][0] == 'zygomatic_bone_r' and 148 <= a <= 172]
    zyg += edge(M, 'zygomatic_bone_r', range(1597, 1578, -3), 'max x', (-55, -42, 56))
    zyg += [rim[a][1] for a in sorted(rim) if rim[a][0] == 'zygomatic_bone_r' and 212 <= a <= 250]
    mx = [rim[a][1] for a in sorted(rim) if rim[a][0] == 'maxilla_r' and 250 <= a <= 308]
    mx += edge(M, 'maxilla_r', range(1582, 1596, 2), 'max x', (-16, -9, 66))   # the anterior lacrimal crest
    frontal_tip = [rim[a][1] for a in sorted(rim) if rim[a][0] == 'maxilla_r' and a <= 8]
    mx += frontal_tip
    half = 0.0016
    pieces = [{'part': 'frontal_bone', 'paired': True, 'band': [smooth(np.array(frontal), 3), half],
               'anchor': (frontal[len(frontal) // 2], unit([0, 0.2, 1]))}]
    for part, pts, n in [('zygomatic_bone_r', zyg, [-0.4, 0, 1]), ('maxilla_r', mx, [0, 0.2, 1])]:
        r = {'part': part, 'kind': 'line', 'band': [smooth(np.array(pts), 3), half],
             'anchor': (pts[len(pts) // 2], unit(n)), 'view': unit([-0.15, 0, 1])}
        pieces += [r, paint.mirror_to(r, part[:-1] + 'l')]
    for q in pieces:
        q.setdefault('view', unit([0, 0, 1]))
    return {'orbital_margin': {'part': 'frontal_bone', 'kind': 'line', 'pieces': pieces}}
