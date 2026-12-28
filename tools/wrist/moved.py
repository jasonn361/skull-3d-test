# Where the places of the arm go when its wrist is set right.
#
# In the arm's first model the hand stands too far toward the little finger: the lunate lies under the ulna instead of the radius,
# and the scaphoid lies across the capitate. Held against three real wrists (open models made from scans) and against the measures
# published for X-rays, everything below the forearm has to move: the far row of wrist bones and the whole hand by one shift, each of
# the four bones of the near row by a move of its own (the pisiform without a turn). The forearm stays. How the numbers were found,
# what they were checked against and the sources: README.md beside this file.
#
#   moved(P, 'scaphoid')            places on a bone (a part id of models/upper_limb, with or without _r, _l)
#   moved(P)                        places in a soft part: above the wrist they stay, below it they go with the hand, between by degrees
#   moved(P, ends=['pisiform'])     the same for a soft part fixed to a bone of the near row: its end goes with that bone
#                                   (what ends on the radius or the ulna, like the brachioradialis, does not move: leave it out)
#   turned(N, 'scaphoid')           directions on a bone (normals, axes)
#   matrix('scaphoid')              a bone's move as a 4 x 4 matrix
#   side='l'                        the left arm, the mirror image in the plane x = 0
#   is_set_right()                  whether models/upper_limb already has the new places. Every place may be moved once only!
#
# P: points in the app's model coordinates, metres (x to the body's left, y up, z to the front).
import json
import os
import struct

import numpy as np

HAND = (-5.3, -1.6, 3.1)                                  # the hand and the far row: shift in mm, no turn
NEAR = {                                                  # the near row: centre (m), turn about the model's axes (degrees), shift of the centre (mm)
    'scaphoid':   ((-0.27038, 0.85555, 0.01758), (-23.0, 40.9, 8.3), (-6.2, 0.0, 5.1)),
    'lunate':     ((-0.25296, 0.85480, 0.01792), (-3.4, -8.3, 2.6), (-9.9, 2.3, 3.2)),
    'triquetrum': ((-0.24482, 0.84613, 0.02133), (20.3, -8.1, 14.5), (-8.1, 2.8, 1.5)),
    'pisiform':   ((-0.24375, 0.84586, 0.03206), (0.0, 0.0, 0.0), (-7.8, 3.3, 2.1)),
}
FOREARM = ('clavicle', 'scapula', 'humerus', 'radius', 'ulna')
ALONG = np.array([0.1463, 0.9658, -0.2140])               # up along the radius
MIDDLE = np.array([-0.26529, 0.84323, 0.01847])           # the middle of the capitate: from here down soft parts go wholly with the hand
STRETCH = 0.032                                           # so far above it, over the end of the radius, they begin to leave the forearm
MIRROR = np.array([-1.0, 1.0, 1.0])


def _name(bone):
    return bone[:-2] if bone[-2:] in ('_r', '_l') else bone


def _turn(degrees):
    w = np.radians(degrees)
    a = np.linalg.norm(w)
    if a == 0:
        return np.eye(3)
    x, y, z = w / a
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def _move(bone):
    """R, t of the right arm's bone: a place p goes to R p + t."""
    bone = _name(bone)
    if bone in FOREARM:
        return np.eye(3), np.zeros(3)
    if bone not in NEAR:
        return np.eye(3), np.array(HAND) / 1000
    c, w, s = (np.array(v, float) for v in NEAR[bone])
    R = _turn(w)
    return R, c + s / 1000 - R @ c


def _ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def matrix(bone, side='r'):
    R, t = _move(bone)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, t
    if side == 'l':
        F = np.diag([-1.0, 1.0, 1.0, 1.0])
        M = F @ M @ F
    return M


def turned(N, bone, side='r'):
    return np.asarray(N, float) @ matrix(bone, side)[:3, :3].T


def moved(P, bone=None, ends=(), side='r', reach=0.020):
    """ends: bones of the near row that a soft part is fixed to; what lies nearer to them than `reach` follows them, the nearest wholly."""
    P = np.asarray(P, float)
    if bone is not None:
        M = matrix(bone, side)
        return P @ M[:3, :3].T + M[:3, 3]
    Q = (P * MIRROR if side == 'l' else P).reshape(-1, 3)
    out = Q + (1 - _ease((Q - MIDDLE) @ ALONG / STRETCH))[:, None] * np.array(HAND) / 1000
    if len(ends):
        with_bone, w = [], []
        for b in ends:
            R, t = _move(b)
            c = np.array(NEAR[_name(b)][0])
            d = np.linalg.norm(Q - c, axis=1) - 0.0065                       # (these bones are about 13 mm across)
            with_bone.append(Q @ R.T + t)
            w.append(1 - _ease((d - 0.001) / (reach - 0.001)))
        w = np.array(w)
        w /= np.maximum(w.sum(0), 1)
        out = out * (1 - w.sum(0))[:, None] + np.einsum('bi,bij->ij', w, np.array(with_bone))
    return (out * MIRROR if side == 'l' else out).reshape(P.shape)


def is_set_right(path=None):
    """Whether the bones in a model file (the app's own by default) already stand in the new places."""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'models', 'upper_limb', 'upper_limb_full.glb')
    with open(path, 'rb') as f:
        f.read(12)
        n, _ = struct.unpack('<II', f.read(8))
        g = json.loads(f.read(n))
    node = next(x for x in g['nodes'] if x.get('name') in ('lunate', 'lunate_r'))
    a = g['accessors'][g['meshes'][node['mesh']]['primitives'][0]['attributes']['POSITION']]
    middle = (np.array(a['min']) + np.array(a['max'])) / 2 + np.array(node.get('translation', (0, 0, 0)))
    old = np.array(NEAR['lunate'][0])
    return bool(np.linalg.norm(middle - moved(old, 'lunate')) < np.linalg.norm(middle - old))


if __name__ == '__main__':
    print('the app\'s arm is', 'set right already' if is_set_right() else 'still in the old places')
    for b in (*NEAR, 'capitate'):
        print(f'{b:11s}', np.round(matrix(b), 5).tolist())
