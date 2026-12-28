"""The source's lines of the arm with the wrist set right.

In Z-Anatomy the hand stands too far toward the little finger. tools/wrist has moved the bones, the muscles and the tendons of
our model to where they belong; the source's nerve and vessel lines still lead to the old places. They are taken along here,
before anything else is done with them, the way the tendons beside them went (tools/wrist/muscles.py): what lies in the hand
goes with the hand; what comes down the front of the forearm leaves it by degrees, over the last 5 cm; what comes down its back
stays on the radius to the end of the bone.

The way points in the routes files are places of the model as it is now and are not moved again."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wrist'))
import moved as M  # noqa: E402

UP, HAND = M.ALONG / np.linalg.norm(M.ALONG), np.array(M.HAND) / 1000
FRONT, BACK = (50, -5), (17, -10)                              # where the way over begins and ends: mm along the radius above the old middle of the capitate
# (in the name of what runs on the back or lies on the radius to its end, as the radial artery does; the ulnar artery's dorsal carpal
# branch comes round the inner side from the front)
ON_BACK = ('dorsal', 'radial nerve', 'radial artery', 'posterior', 'cephalic', 'basilic', 'palmar carpal')
FROM_FRONT = ('dorsal carpal branch of ulnar artery',)


def on_back(name):
    return any(w in name.lower() for w in ON_BACK) and not any(w in name.lower() for w in FROM_FRONT)


def set_right(name, P):
    """P: points (metres; more columns, like the radius, are kept) of the line `name` where the source has them."""
    P = np.array(P, float)
    a, b = BACK if on_back(name) else FRONT
    x = np.clip((a - (P[..., :3] - M.MIDDLE) @ UP * 1000) / (a - b), 0, 1)
    P[..., :3] += (x * x * (3 - 2 * x))[..., None] * HAND
    return P


def lines(za):
    """Every line of the right arm in a dump of the source, moved in place."""
    for name, o in za.items():
        if not name.endswith('.r'):
            continue
        for k, line in enumerate(o['lines']):
            a = np.array(line, float)
            low = a[a[:, 1].argmin()]                          # (its lowest point lies in the hand or at the wrist, not in the leg)
            if low[0] < -.20 and .60 < low[1] < .90:
                o['lines'][k] = set_right(name, a).tolist()
    return za
