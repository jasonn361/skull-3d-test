"""Batch 2 (face and nearby): the orbit's upper and lower margins, the superciliary arch, the canine fossa and
eminence, the lacrimal gland fossa, the mastoid notch and the lesser horn of the hyoid (right side; mirrored)."""
import numpy as np
from sk import load, outward, smooth, unit

mm = 0.001
ORBIT = ['frontal_bone', 'maxilla_r', 'zygomatic_bone_r', 'lacrimal_bone_r', 'nasal_bone_r', 'ethmoid_bone', 'sphenoid_bone', 'palatine_bone_r']


def P(*a):
    return np.array(a, float) * mm


def orbit_rim(M, angles, centre=(-27, 1593), front=62):
    """the orbit's margin seen from the front: going out from the orbit's middle, the first point whose surface is
    on the face (z > front mm); returns [(angle, part, point)]"""
    c = np.array(centre, float)
    out = []
    for ang in angles:
        d = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])
        for r in np.arange(8, 35, 0.25):
            xy = (c + d * r) * mm
            o = np.array([xy[0], xy[1], 0.15])
            best = None
            for p in ORBIT:
                L, _, _ = M['full'][p]['mesh'].ray.intersects_location([o], [[0, 0, -1]], multiple_hits=False)
                if len(L) and (best is None or L[0][2] > best[1][2]):
                    best = (p, L[0])
            if best and best[1][2] > front * mm:
                out.append((ang, best[0], best[1]))
                break
    return out


def shapes():
    M = load()
    S = {}
    rim = orbit_rim(M, np.arange(10, 360, 4))
    upper = [p for a, part, p in rim if part == 'frontal_bone' and 25 <= a <= 155]
    lower = [p for a, part, p in rim if part == 'maxilla_r' and 245 <= a <= 320]
    upper.sort(key=lambda p: p[0])
    lower.sort(key=lambda p: p[0])
    S['frontal_bone.supraorbital_margin'] = {'part': 'frontal_bone', 'kind': 'line', 'paired': True,
        'band': [smooth(np.array(upper), 3), 0.0018], 'anchor': (upper[len(upper) // 2], unit([0, -0.3, 1]))}
    S['maxilla.infraorbital_margin'] = {'part': 'maxilla_r', 'twin': 'maxilla_l', 'kind': 'line',
        'band': [smooth(np.array(lower), 3), 0.0018], 'anchor': (lower[len(lower) // 2], unit([0, 0.3, 1]))}
    # the superciliary arch: the brow ridge above the inner half of the upper margin
    c, n = outward(M, 'frontal_bone', P(-18, 1620, 70), [-0.15, 0.1, 1])
    S['frontal_bone.superciliary_arch'] = {'part': 'frontal_bone', 'kind': 'area', 'paired': True,
        'ellipse': [c, n, [1, 0.15, 0], 0.012, 0.004], 'facing': 0.4, 'depth': 0.004}
    # the lacrimal gland fossa: the hollow in the roof of the orbit at its front outer corner
    c, n = outward(M, 'frontal_bone', P(-36, 1600, 58), [-0.2, -1, 0.15], reach=0.012)
    S['frontal_bone.lacrimal_gland_fossa'] = {'part': 'frontal_bone', 'kind': 'area', 'paired': True,
        'ellipse': [c, n, [1, 0, 0.4], 0.007, 0.005], 'view': unit([-0.25, -0.55, 1])}
    # the canine eminence (over the canine's root) and the canine fossa beside it, under the infraorbital foramen
    c, n = outward(M, 'maxilla_r', P(-17, 1552, 70), [-0.25, 0, 1])
    S['maxilla.canine_eminence'] = {'part': 'maxilla_r', 'twin': 'maxilla_l', 'kind': 'line',
        'ellipse': [c, n, [0, 1, 0], 0.007, 0.0025], 'facing': 0.4, 'depth': 0.004}
    c, n = outward(M, 'maxilla_r', P(-24, 1556, 66), [-0.4, 0, 1])
    S['maxilla.canine_fossa'] = {'part': 'maxilla_r', 'twin': 'maxilla_l', 'kind': 'area',
        'ellipse': [c, n, [0, 1, 0], 0.006, 0.005], 'facing': 0.4, 'depth': 0.004}
    # the mastoid notch: the deep groove on the inner side of the mastoid process (seen from below)
    c, n = outward(M, 'temporal_bone_r', P(-37, 1565, -24), [0.3, -1, 0], reach=0.015)
    S['temporal_bone.mastoid_notch'] = {'part': 'temporal_bone_r', 'twin': 'temporal_bone_l', 'kind': 'line',
        'ellipse': [c, n, [0, 0, 1], 0.008, 0.0025], 'view': unit([-0.2, -1, -0.3])}
    # the lesser horn of the hyoid: the small cone where the body meets the greater horn, pointing up
    c, n = outward(M, 'hyoid_bone', P(-14, 1500, 31), [0, 1, -0.2], reach=0.012)
    S['hyoid_bone.lesser_horn'] = {'part': 'hyoid_bone', 'kind': 'point', 'paired': True,
        'ellipse': [c, n, [0, 1, 0], 0.003, 0.003], 'view': unit([-0.4, 0.6, 0.7])}
    return S
