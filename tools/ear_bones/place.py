"""Where the scanned ear stands in the app's temporal bone: prints TURN and MOVE for fit.py. About three minutes.

    python3 tools/ear_bones/place.py EAR SKULL       EAR: the folder with the OpenEar ZETA .ply files, SKULL: the one with the skull's scan

The app's temporal bone is solid, so it has no inner ear to go by. A second real skull has one: the micro-CT that tools/skull_ct/ct.py
reads (source and licence there), bent until its surface follows the app's bones; round the temporal bone 0.3 mm are left between the two
(the middle one of all distances). In it the inner ear is a hollow in the hardest bone of the body, so its wall is plain to see. The inner
ear of the OpenEar specimen, a cast of the same hollow, is laid on that wall as one rigid piece, and the ear bones go with it.

It starts from the place it has now and from seven others round it, turned and moved at random; the closest fit is taken. (2026-12-23: six
of the seven end where the first one does, 0.25 mm from the wall in the middle, 4 of 5 points within 0.5 mm. Left free, the size stays
the same within half a percent. The eardrum then closes the ear canal, the facial nerve lies in its canal and the ear bones stand free
in the middle ear.)"""
import os
import sys

import numpy as np
import trimesh
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'skull_ct')]
import ct  # noqa: E402
import fit  # noqa: E402

TEMPORAL = np.array([[-82.0, 1545, -58], [-6, 1628, 40]])              # the box of the temporal bone and that of the ear in it, app mm
EAR, STEP = np.array([[-60.0, 1560, -30], [-14, 1605, 16]]), 0.2
WALL = 105                                                             # so bright is the skull's scan where bone begins (blurred by a voxel)


def wall(folder):
    """The walls of the hollows in the second skull's temporal bone, in the app's frame: points and the directions into the bone."""
    rng = np.random.default_rng(1)
    v = ct.values(folder)
    near = lambda X: np.linalg.norm(np.maximum(np.maximum(TEMPORAL[0] - X, X - TEMPORAL[1]), 0), axis=1)
    bend = ct.Bend(ct.outside(ct.filled(ct.coarse(v))), ct.skin(rng), near, rng)
    fine = [np.arange(a, b, STEP) for a, b in EAR.T]
    wide = [np.linspace(a, b, int((b - a) / 3) + 2) for a, b in EAR.T]                     # (the bend is smooth: worked out here and there)
    Y = bend(np.stack(np.meshgrid(*wide, indexing='ij'), -1))
    at = np.stack(np.meshgrid(*((f - w[0]) / (w[1] - w[0]) for f, w in zip(fine, wide)), indexing='ij'))
    g = ct.at(v, np.stack([ni.map_coordinates(Y[..., k], at, order=1, mode='nearest') for k in range(3)], -1), True)
    g = ni.gaussian_filter(g, 1.0)
    rim = (g > WALL) & ~ni.binary_erosion(g > WALL)
    n = np.stack([d[rim] for d in np.gradient(g)], 1)
    size = np.linalg.norm(n, axis=1)
    return (np.argwhere(rim) * STEP + EAR[0])[size > 4], n[size > 4] / size[size > 4, None]


def cast(folder):
    """The outside of the specimen's inner ear, in its own mm: points and the directions out of it. The scan has its two halves, which
    leave out what parts them in the cochlea: put together and closed there."""
    halves = [trimesh.load(os.path.join(folder, next(f for f in os.listdir(folder) if k in f))) for k in ('01_Scala', '02_Scala')]
    lo, hi = (f([m.bounds[k] for m in halves], axis=0) for k, f in ((0, np.min), (1, np.max)))
    axes = [np.arange(a - 1, b + 1, 0.125) for a, b in zip(lo, hi)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), -1)
    full = np.any([m.contains(grid.reshape(-1, 3)) for m in halves], axis=0).reshape(grid.shape[:3])
    full = ni.binary_closing(full, ni.iterate_structure(ni.generate_binary_structure(3, 1), 4))
    rim = full & ~ni.binary_erosion(full)
    n = -np.stack([d[rim] for d in np.gradient(ni.gaussian_filter(full.astype(np.float32), 1.2))], 1)
    return grid[rim], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def laid(X, N, turn, move, walls):
    """The rigid way that lays the points X with the directions N on the walls, from the way given: turn, move, how far they stay off."""
    (Q, M), tree = walls[:2], walls[2]
    for far, alike in ((3, 0.5),) * 15 + ((2, 0.6),) * 20 + ((1.5, 0.7),) * 25 + ((1.2, 0.75),) * 25:
        x, n = X @ turn.T + move, N @ turn.T
        d, j = tree.query(x, 16, distance_upper_bound=far, workers=4)
        d = np.where((M[np.minimum(j, len(Q) - 1)] * n[:, None]).sum(2) > alike, d, np.inf)       # (only a wall that faces the same way)
        k = d.argmin(1)
        ok = np.isfinite(d[np.arange(len(k)), k])
        p, q, m = x[ok], Q[j[ok, k[ok]]], M[j[ok, k[ok]]]
        c, off = p.mean(0), ((q - p) * m).sum(1)
        w = 1 / np.maximum(np.abs(off), 0.15)
        s = np.linalg.lstsq(np.hstack([np.cross(p - c, m), m]) * w[:, None], off * w, rcond=None)[0]
        more = Rotation.from_rotvec(s[:3]).as_matrix()
        turn, move = more @ turn, more @ (move - c) + c + s[3:]
    return turn, move, np.quantile(tree.query(X @ turn.T + move)[0], (0.5, 0.8, 0.95))


if __name__ == '__main__':
    walls = wall(sys.argv[2])
    walls = (*walls, cKDTree(walls[0]))
    X, N = cast(sys.argv[1])
    rng = np.random.default_rng(3)
    some = rng.permutation(len(X))[:6000]
    ways = []
    for k in range(8):
        turn, move = fit.TURN, fit.MOVE
        if k:
            c = X.mean(0) @ turn.T + move
            more = Rotation.from_rotvec(rng.normal(0, np.radians(7), 3)).as_matrix()
            turn, move = more @ turn, more @ (move - c) + c + rng.normal(0, 1.2, 3)
        ways.append(laid(X[some], N[some], turn, move, walls))
        print(f'start {k}: {ways[-1][2].round(2)} mm from the wall (middle, 80 %, 95 %)')
    turn, move, _ = min(ways, key=lambda w: w[2][1])
    print('TURN =', turn.round(6).tolist(), '\nMOVE =', move.round(3).tolist())
