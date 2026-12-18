"""Batch 7: the dental alveoli (tooth sockets) of the maxilla and the mandible: the bone's surface where the teeth's
roots sit (within 0.8 mm of a tooth), seen when the teeth are moved away."""
from sk import unit

UPPER_R = [f'tooth_1{i}' for i in range(1, 8)]
UPPER_L = [f'tooth_2{i}' for i in range(1, 8)]
LOWER = [f'tooth_{q}{i}' for q in (3, 4) for i in range(1, 8)]
GAP = 0.0008


def shapes():
    from sk import load
    import numpy as np
    from scipy.spatial import cKDTree
    M = load()['full']

    def anchor(part, teeth):
        v = M[part]['v']
        d, _ = cKDTree(np.vstack([M[t]['v'] for t in teeth])).query(v)
        sock = v[d < GAP]
        c = sock[np.argmin(np.linalg.norm(sock - sock.mean(0), axis=1))]
        return (c, unit([0, -1 if part.startswith('maxilla') else 1, 0.2]))

    return {
        'maxilla.dental_alveoli': {'part': 'maxilla_r', 'kind': 'area', 'pieces': [
            {'part': 'maxilla_r', 'near': (UPPER_R, GAP), 'anchor': anchor('maxilla_r', UPPER_R), 'view': unit([-0.3, -1, 0.3])},
            {'part': 'maxilla_l', 'near': (UPPER_L, GAP), 'anchor': anchor('maxilla_l', UPPER_L), 'view': unit([0.3, -1, 0.3])}]},
        'mandible.dental_alveoli': {'part': 'mandible', 'kind': 'area', 'near': (LOWER, GAP),
                                    'anchor': anchor('mandible', LOWER), 'view': unit([0, 1, 0.4])},
    }
