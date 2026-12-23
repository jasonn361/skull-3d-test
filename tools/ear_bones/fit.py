"""The three ear bones, from the OpenEar scan to the app's skull (thread "Add the ear bones", 2026-12-22).

    python3 tools/ear_bones/fit.py <folder with the OpenEar ZETA .ply files>   -> tools/ear_bones/data/ossicles.npz

Source: OpenEar library, specimen ZETA (a real adult right ear, micro-sliced and scanned), Sieber et al. 2019,
doi:10.5281/zenodo.1473724, CC BY 4.0. Files 07_3D_Models/{03_Malleus,04_Incus,05_Stapes}.ply (millimetres).

Nothing is reshaped: the bones keep their true size and the way they sit against each other. Only the specimen as a
whole is turned and moved (a rigid fit) so that four places of its temporal bone lie on the same places of the app's
temporal bone (temporal_bone_r):
    the far end of the internal acoustic meatus, the stylomastoid foramen (the facial nerve's way out),
    the carotid canal, the inner end of the bony ear canal.
They then lie within 3 mm of the app's own marks (printed). The app's internal meatus is dug 2 to 4 mm too deep, so the
chain is moved the last bit (CLEAR) until the stapes has bone round it there. The left ear is the mirror of the right.
The stapes, scanned near the limit of the resolution, has its voxel steps smoothed (Taubin, no shrinking)."""
import os, sys
import numpy as np, trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {'malleus': '03_Malleus', 'incus': '04_Incus', 'stapes': '05_Stapes'}
# specimen axes -> the app's (x to the left, y up, z forward): its z points inward, its y down, its x forward
AXES = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]], float)
# (app mm, specimen mm after AXES)
MARKS = {'internal acoustic meatus': ((-31, 1581.8, -10.5), (37, -21.5, 19)),
         'stylomastoid foramen': ((-42, 1563.1, -13.8), (25.9, -35.5, 17.8)),
         'carotid canal': ((-24.1, 1574.3, 0.4), (45.5, -29.5, 25)),
         'external acoustic meatus': ((-39, 1576.3, -3.5), (30, -25.3, 25.8))}
CLEAR = np.array([-1.2, -0.6, 0.6])


def rigid():
    a = np.array([m[0] for m in MARKS.values()], float); o = np.array([m[1] for m in MARKS.values()], float)
    ca, co = a.mean(0), o.mean(0)
    U, _, Vt = np.linalg.svd((o - co).T @ (a - ca))
    Q = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    t = ca - Q @ co
    for k, d in zip(MARKS, np.linalg.norm(o @ Q.T + t - a, axis=1)):
        print(f'{k}: {d:.1f} mm from the app\'s')
    return Q @ AXES, t + CLEAR


if __name__ == '__main__':
    src = sys.argv[1]
    M, t = rigid()
    out = {}
    for k, stem in FILES.items():
        f = next(x for x in os.listdir(src) if stem in x)
        m = trimesh.load(os.path.join(src, f))
        if k == 'stapes':
            trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=0.53, iterations=6)
        out[k + '__v'] = ((m.vertices @ M.T + t) / 1000).astype(np.float32)
        out[k + '__f'] = np.asarray(m.faces, np.int32)
        print(k, m.is_watertight, 'size mm', trimesh.bounds.oriented_bounds(m)[1].round(2), 'volume mm3', round(m.volume, 2))
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'data', 'ossicles.npz'), **out)
