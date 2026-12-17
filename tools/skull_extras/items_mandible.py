"""Mandible batch: where each new landmark lies on the mandible (right side; paired ones mirrored)."""
import numpy as np
from sk import load, outward, top_border, smooth, unit, snap

mm = 0.001


def P(*a):
    return np.array(a, float) * mm


def shapes():
    M = load()
    S = {}
    # the mandibular notch: the upper border of the ramus between the coronoid process and the condyle
    raw = top_border(M, 'mandible', lambda v: v[:, 0] < -0.03, 2, (0.016, 0.043))
    poly = smooth(raw, 6)
    low = poly[np.argmin(poly[:, 1])]
    S['mandible.mandibular_notch'] = {'kind': 'line', 'band': [poly, 0.002], 'anchor': (low, unit([-0.3, 1, 0]))}
    # the coronoid notch: the hollow of the ramus's front border below the coronoid process
    raw = top_border(M, 'mandible', lambda v: v[:, 0] < -0.03, 1, (1.533, 1.556), up=(0, 0, 1))
    poly = smooth(raw, 6)
    deep = poly[np.argmin(poly[:, 2])]
    S['mandible.coronoid_notch'] = {'kind': 'line', 'band': [poly, 0.0022], 'anchor': (deep, unit([0, 0, 1]))}
    # the pterygoid fovea: the small pit on the front of the neck, just under the head
    c, n = outward(M, 'mandible', P(-43, 1569, 6), [0.25, 0.1, 1])
    S['mandible.pterygoid_fovea'] = {'kind': 'point', 'ellipse': [c, n, [0, 1, 0], 0.0035, 0.003]}
    # the retromolar triangle: the bone of the alveolar crest behind the last molar
    c, n = outward(M, 'mandible', P(-30, 1530, 36), [0.6, 1, 0.3], reach=0.012)
    S['mandible.retromolar_triangle'] = {'kind': 'area', 'ellipse': [c, n, [0, 0, 1], 0.0075, 0.005]}
    # the submandibular fossa: inner surface of the body under the back of the mylohyoid line
    c, n = outward(M, 'mandible', P(-22, 1513, 40), [1, -0.25, 0])
    S['mandible.submandibular_fossa'] = {'kind': 'area', 'ellipse': [c, n, [-0.25, 0.15, 1], 0.011, 0.006]}
    # the sublingual fossa: inner surface above the front of the mylohyoid line, beside the mental spines
    c, n = outward(M, 'mandible', P(-12, 1517, 60), [0.6, 0.15, -1])
    S['mandible.sublingual_fossa'] = {'kind': 'area', 'ellipse': [c, n, [-0.6, 0, 1], 0.008, 0.005]}
    # the mental tubercle: a bump on the lower chin on each side of the mental protuberance
    c, n = outward(M, 'mandible', P(-10, 1502, 70), [-0.1, -0.25, 1])
    S['mandible.mental_tubercle'] = {'kind': 'point', 'ellipse': [c, n, [1, 0, 0], 0.005, 0.0042], 'facing': 0.5, 'depth': 0.003}
    # the masseteric and pterygoid tuberosities: the rough outer and inner surfaces of the angle
    c, n = outward(M, 'mandible', P(-42, 1530, 17), [-1, -0.2, -0.1])
    S['mandible.masseteric_tuberosity'] = {'kind': 'area', 'ellipse': [c, n, [0, 0.8, -0.6], 0.011, 0.008]}
    c, n = outward(M, 'mandible', P(-40, 1530, 17), [1, -0.2, -0.1], reach=0.012)
    S['mandible.pterygoid_tuberosity'] = {'kind': 'area', 'ellipse': [c, n, [0, 0.8, -0.6], 0.011, 0.008]}
    VIEW = {'mandible.pterygoid_tuberosity': [0.55, -0.35, -0.75], 'mandible.submandibular_fossa': [0.6, -0.35, -0.7],
            'mandible.sublingual_fossa': [0.35, 0.35, -0.85], 'mandible.retromolar_triangle': [0.3, 0.85, 0.4],
            'mandible.coronoid_notch': [-0.45, 0.1, 1], 'mandible.mandibular_notch': [-0.8, 0.5, 0.2]}
    for k, v in VIEW.items():
        S[k]['view'] = unit(v)
    for k, s in S.items():
        s['part'] = 'mandible'
        s['paired'] = True
    return S
