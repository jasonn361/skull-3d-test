"""Batch 3 (skull base, inside): the clinoid processes, hypophysial fossa, chiasmatic and carotid sulci, the
internal occipital protuberance and crest, the pharyngeal and jugular tubercles, the arcuate eminence, tegmen
tympani, trigeminal impression and the suprameatal triangle."""
import numpy as np
from sk import load, outward, smooth, unit

mm = 0.001


def P(*a):
    return np.array(a, float) * mm


def shapes():
    M = load()
    S = {}
    sp = 'sphenoid_bone'
    c, n = outward(M, sp, P(0, 1588, 17), [0, 1, 0.1], reach=0.015)
    S['sphenoid_bone.hypophysial_fossa'] = {'part': sp, 'kind': 'area', 'ellipse': [c, n, [0, 0, 1], 0.005, 0.0045],
                                            'view': unit([0, 1, -0.5]), 'facing': 0.3}
    c, n = outward(M, sp, P(0, 1600, 31), [0, 1, 0.2], reach=0.012)
    S['sphenoid_bone.chiasmatic_sulcus'] = {'part': sp, 'kind': 'line', 'ellipse': [c, n, [1, 0, 0], 0.007, 0.0025],
                                            'view': unit([0, 1, -0.4]), 'facing': 0.3}
    c, n = outward(M, sp, P(-12.9, 1600, 19.3), [0, 1, -0.6], reach=0.01)
    S['sphenoid_bone.anterior_clinoid_process'] = {'part': sp, 'kind': 'point', 'paired': True,
        'ellipse': [c, n, [0, 0, 1], 0.003, 0.0025], 'view': unit([-0.2, 1, -0.6]), 'facing': 0.0, 'depth': 0.004}
    c, n = outward(M, sp, P(-6.5, 1600, 7.9), [-0.3, 1, -0.3], reach=0.01)
    S['sphenoid_bone.posterior_clinoid_process'] = {'part': sp, 'kind': 'point', 'paired': True,
        'ellipse': [c, n, [1, 0, 0], 0.002, 0.002], 'view': unit([-0.1, 1, -0.7]), 'facing': 0.0, 'depth': 0.003}
    c, n = outward(M, sp, P(-5, 1590, 16), [-1, 0.4, 0], reach=0.02)
    S['sphenoid_bone.carotid_sulcus'] = {'part': sp, 'kind': 'line', 'paired': True,
        'ellipse': [c, n, [0, 0.3, 1], 0.006, 0.0025], 'view': unit([-0.6, 1, -0.2])}
    oc = 'occipital_bone'
    c, n = outward(M, oc, P(0, 1620, -85), [0, 0, 1], reach=0.03)
    S['occipital_bone.internal_occipital_protuberance'] = {'part': oc, 'kind': 'point',
        'ellipse': [c, n, [1, 0, 0], 0.006, 0.005], 'view': unit([0, 0.4, 1])}
    crest = []
    for y in np.arange(1.612, 1.562, -0.002):
        q, _ = outward(M, oc, np.array([0, y, -0.06]), [0, 0.2, 1], reach=0.03)
        crest.append(q)
    S['occipital_bone.internal_occipital_crest'] = {'part': oc, 'kind': 'line', 'band': [smooth(np.array(crest), 4), 0.0015],
        'anchor': (crest[len(crest) // 2], unit([0, 0.3, 1])), 'view': unit([0, 0.5, 1])}
    c, n = outward(M, oc, P(0, 1570, 1), [0, -1, 0.1], reach=0.015)
    S['occipital_bone.pharyngeal_tubercle'] = {'part': oc, 'kind': 'point', 'ellipse': [c, n, [1, 0, 0], 0.003, 0.003],
                                               'view': unit([0, -1, 0.3])}
    c, n = outward(M, oc, P(-18, 1566, -19), [0.2, 1, 0.3], reach=0.012)
    S['occipital_bone.jugular_tubercle'] = {'part': oc, 'kind': 'point', 'paired': True,
        'ellipse': [c, n, [0, 0, 1], 0.004, 0.0035], 'view': unit([0.3, 1, 0.5])}
    tb, tl = 'temporal_bone_r', 'temporal_bone_l'
    c, n = outward(M, tb, P(-38, 1580, -12), [0, 1, 0.1], reach=0.02)
    S['temporal_bone.arcuate_eminence'] = {'part': tb, 'twin': tl, 'kind': 'point', 'ellipse': [c, n, [1, 0, 0.3], 0.005, 0.004],
                                           'view': unit([-0.2, 1, 0.3])}
    c, n = outward(M, tb, P(-41, 1580, -2), [0, 1, 0.2], reach=0.02)
    S['temporal_bone.tegmen_tympani'] = {'part': tb, 'twin': tl, 'kind': 'area', 'ellipse': [c, n, [1, 0, -0.4], 0.006, 0.004],
                                         'view': unit([-0.2, 1, 0.3])}
    c, n = outward(M, tb, P(-21, 1578, -2), [0, 1, 0.4], reach=0.02)
    S['temporal_bone.trigeminal_impression'] = {'part': tb, 'twin': tl, 'kind': 'point', 'ellipse': [c, n, [1, 0, 0], 0.004, 0.0035],
                                                'view': unit([-0.1, 1, 0.5])}
    c, n = outward(M, tb, P(-44, 1582, -8), [-1, 0.1, -0.1], reach=0.02)
    S['temporal_bone.suprameatal_triangle'] = {'part': tb, 'twin': tl, 'kind': 'point', 'ellipse': [c, n, [0, 0, 1], 0.0035, 0.003],
                                               'view': unit([-1, 0.2, 0])}
    return S
