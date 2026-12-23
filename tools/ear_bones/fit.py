"""The three ear bones, from the OpenEar scan to the app's skull (thread "Add the ear bones", 2026-12-22; placed anew 2026-12-23).

    python3 tools/ear_bones/fit.py <folder with the OpenEar ZETA .ply files>   -> tools/ear_bones/data/ossicles.npz

Source: OpenEar library, specimen ZETA (a real adult right ear, micro-sliced and scanned), Sieber et al. 2019,
doi:10.5281/zenodo.1473724, CC BY 4.0. Files 07_3D_Models/{03_Malleus,04_Incus,05_Stapes}.ply (millimetres).

Nothing is reshaped: the bones keep their true size and the way they sit against each other. Only the specimen as a
whole is turned and moved (TURN, MOVE), so that its inner ear lies where that of the app's temporal bone would be: place.py
finds that with a second real skull, whose temporal bone fits the app's. The eardrum then lies at the inner end of the
app's bony ear canal, the nerve of the inner ear begins at the bottom of its internal acoustic meatus and the internal
carotid artery lies in its carotid canal. The left ear is the mirror of the right.
(Until 2026-12-23 four openings of the temporal bone, read by eye, gave the place: 4 to 5 mm too far in, low and forward, and
turned by 11 degrees, with the stapes in the cochlea. before() takes a place back there.)
The stapes, scanned near the limit of the resolution, has its voxel steps smoothed (Taubin, no shrinking)."""
import os, sys
import numpy as np, trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {'malleus': '03_Malleus', 'incus': '04_Incus', 'stapes': '05_Stapes'}
# specimen mm -> app mm (x to the left, y up, z forward): point @ TURN.T + MOVE
TURN = np.array([[-0.299961, 0.09842, 0.948861], [-0.119583, -0.990697, 0.064957], [0.946427, -0.093984, 0.30894]])
MOVE = np.array([-67.728, 1603.939, -37.973])
# the same until 2026-12-23
WAS = np.array([[-0.286533, 0.097529, 0.953093], [0.070958, -0.989913, 0.122629], [0.955439, 0.102766, 0.276722]]), np.array([-64.653, 1595.146, -39.621])


def before(X, way=False):
    """Points of the right ear (app mm) where they lay until then; or directions (way) as they pointed."""
    return (X if way else X - MOVE) @ TURN @ WAS[0].T + (0 if way else WAS[1])


if __name__ == '__main__':
    src = sys.argv[1]
    out = {}
    for k, stem in FILES.items():
        f = next(x for x in os.listdir(src) if stem in x)
        m = trimesh.load(os.path.join(src, f))
        if k == 'stapes':
            trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=0.53, iterations=6)
        out[k + '__v'] = ((m.vertices @ TURN.T + MOVE) / 1000).astype(np.float32)
        out[k + '__f'] = np.asarray(m.faces, np.int32)
        print(k, m.is_watertight, 'size mm', trimesh.bounds.oriented_bounds(m)[1].round(2), 'volume mm3', round(m.volume, 2))
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'data', 'ossicles.npz'), **out)
