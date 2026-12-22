# Which faces of the app's own bones are joint surfaces: writes joint_marks.json, which the cut views' builders read
# (long_cut.py, femur_cut.py), so that the joint cartilage of a cut view lies where the model's source marks it.
#
# Z-Anatomy gives the joint surfaces of every bone a material of their own ("Cartilage"). tools/cartilage/za_surfaces.py
# writes those marks out (surfaces.npz: "<object>__v", "__f", "__c" = points, triangles, joint surface or not); the app's
# full-detail limb bones are the same meshes, so every triangle finds its mark by its place.
# Left out: the fibrous joint between tibia and fibula above the ankle (no cartilage there: VTT 5.2.1.10.2 "khớp sợi").
# Filled in: the groove between the humerus' capitulum and trochlea, in which the rim of the radius' head runs (Gray's
# Anatomy; Fornalski 2003, "a point of articulation for the rim of the radial head"); the source leaves it bare.
#
# Run (needs only numpy): python3 tools/bone_tissue/joint_marks.py /path/to/surfaces.npz
import base64
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'joint_marks.json')
MODELS = ('models/lower_limb/lower_limb_full.glb', 'models/upper_limb/upper_limb_full.glb')

_MARKS = None


def marks(part, n):
    """True for each of the bone's n triangles that is a joint surface."""
    global _MARKS
    if _MARKS is None:
        with open(OUT, encoding='utf-8') as f:
            _MARKS = json.load(f)['bones']
    m = _MARKS[part]
    assert m['triangles'] == n, (part, m['triangles'], n)
    return np.unpackbits(np.frombuffer(base64.b64decode(m['on']), np.uint8))[:n].astype(bool)


def parts_of(path):
    b = open(path, 'rb').read()
    j = json.loads(b[20:20 + int.from_bytes(b[12:16], 'little')])
    return [x['name'] for x in j['nodes'] if 'mesh' in x and x['name'].endswith('_r')]


def main():
    from femur_cut import read_part
    from joint_surface import dots, nearest, pieces
    Z = np.load(sys.argv[1])
    src = {}
    for k in Z.files:
        if k.endswith('.r__c'):
            v, f = Z[k[:-1] + 'v'], Z[k[:-1] + 'f']
            v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)            # Blender's axes to the app's
            src[k[:-3]] = (v[f].mean(1), Z[k])
    mesh = {}
    for path in MODELS:
        for part in parts_of(os.path.join(ROOT, path)):
            mesh[part] = read_part(os.path.join(ROOT, path), part)
    bones = {}
    for part, (P, I) in mesh.items():
        c = P[I].mean(1)
        got = None
        for name, (sc, on) in src.items():
            if len(sc) != len(c) or np.abs(sc.mean(0) - c.mean(0)).max() > 1e-4:
                continue
            # nearest by place; exact but where a square face was cut along its other diagonal
            near = np.array([((sc - q) ** 2).sum(1).argmin() for q in c])
            gap = np.linalg.norm(sc[near] - c, axis=1)
            assert gap.max() < 0.005 and (gap > 5e-5).sum() < 0.05 * len(c), (part, gap.max(), (gap > 5e-5).sum())
            if gap.max() > 5e-5:
                print(part, (gap > 5e-5).sum(), 'triangles cut another way than in the source')
            got = on[near]
        if got is None:
            print('no marks for', part)
            continue
        bones[part] = got
    # the fibrous joint above the ankle: on the fibula, what lies above the top of the talus can only face the tibia; on the
    # tibia, the notch for the fibula, on the outer side of the lower end (the joint surface there faces down)
    top = mesh['talus_r'][0][:, 1].max()
    P, I = mesh['fibula_r']
    y = P[I].mean(1)[:, 1]
    bones['fibula_r'] &= (y < top) | (y > (P[:, 1].min() + P[:, 1].max()) / 2)
    P, I = mesh['tibia_r']
    c = P[I].mean(1)
    n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    low = bones['tibia_r'] & (c[:, 1] < P[:, 1].min() + 0.1)
    x = P[I[low]][:, :, 0]
    outer = c[:, 0] < x.min() + 0.6 * (x.max() - x.min())                    # (the right side of the body is at -x)
    bones['tibia_r'] &= ~(low & outer & (n[:, 1] > -0.6))
    # the groove between capitulum and trochlea: the bare faces with both joint surfaces close by
    P, I = mesh['humerus_r']
    c, on = P[I].mean(1), bones['humerus_r']
    lab = pieces(I, on)
    a, b = (dots(P, I[lab == k], 0.0008)[0] for k in range(lab.max() + 1) if c[lab == k][:, 1].mean() < P[:, 1].min() + 0.05)
    low = np.where(~on & (c[:, 1] < P[:, 1].min() + 0.04))[0]
    on[low[nearest(c[low], a)[1] + nearest(c[low], b)[1] < 0.0076]] = True
    out = {'about': 'Joint surfaces of the app\'s limb bones (full detail), one bit per triangle, first triangle first: tools/bone_tissue/joint_marks.py. '
                    'From Z-Anatomy (CC BY-SA 4.0): the faces that carry its "Cartilage" material.',
           'bones': {k: {'triangles': len(v), 'marked': int(v.sum()), 'on': base64.b64encode(np.packbits(v).tobytes()).decode()} for k, v in sorted(bones.items())}}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(len(bones), 'bones,', sum(v.any() for v in bones.values()), 'with joint surfaces,', os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
