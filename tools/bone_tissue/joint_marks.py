# Which faces of the app's own bones are joint surfaces: writes joint_marks.json, which the cut views' builders read
# (long_cut.py, femur_cut.py), so that the joint cartilage of a cut view lies where the model's source marks it.
#
# Z-Anatomy gives the joint surfaces of every bone a material of their own ("Cartilage"). tools/cartilage/za_surfaces.py
# writes those marks out (surfaces.npz: "<object>__v", "__f", "__c" = points, triangles, joint surface or not); the app's
# full-detail limb bones are the same meshes, so every triangle finds its mark by its place.
# Left out: the fibrous joint between tibia and fibula above the ankle (no cartilage there: VTT 5.2.1.10.2 "khớp sợi").
# The spine: the facets of the joints between the vertebrae and those for the ribs. A few of its bones have fewer triangles in
# the app than in the source: there a triangle is marked when most of it lies on marked faces. The source marks the ends of
# the vertebral bodies too: those are left out here (no joint cartilage; the disc's cartilage end plates: spine_cut.py). It
# leaves C7 bare: its facets are the faces that lie opposite the marked ones of C6 and T1. With them the occipital condyles.
# (The joint of the dens is marked in spine_cut.py: the source has a band round the whole dens and nothing on the atlas.)
# Filled in: the groove between the humerus' capitulum and trochlea, in which the rim of the radius' head runs (Gray's
# Anatomy; Fornalski 2003, "a point of articulation for the rim of the radial head"); the source leaves it bare.
#
# Run (needs only numpy): python3 tools/bone_tissue/joint_marks.py /path/to/surfaces.npz [limbs|spine]   (one half only: the other's marks stay)
import base64
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'joint_marks.json')
MODELS = ('models/lower_limb/lower_limb_full.glb', 'models/upper_limb/upper_limb_full.glb')
SPINE = 'models/vertebral_column/vertebral_column_full.glb'
SKULL = 'models/skull_full.glb'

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


def spine(Z):
    """The marks of the vertebrae, the sacrum and the occipital bone: {part: true for each triangle that belongs to a joint facet}."""
    from femur_cut import read_part
    from joint_surface import Near, areas, dots, normals, pieces
    names = {'atlas': 'Atlas (C1)', 'axis': 'Axis (C2)', 'sacrum': 'Sacrum', 'occipital_bone': 'Occipital bone'}
    names.update({'vertebra_%s%d' % (r, i): 'Vertebra %s%d' % (r.upper(), i) for r, a, b in (('c', 3, 7), ('t', 1, 12), ('l', 1, 5)) for i in range(a, b + 1)})
    out, mesh = {}, {}
    for part, name in names.items():
        P, I = mesh[part] = read_part(os.path.join(ROOT, SKULL if part == 'occipital_bone' else SPINE), part)
        v, f, c = Z[name + '__v'], Z[name + '__f'], Z[name + '__c'].astype(bool)
        v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)                    # Blender's axes to the app's
        S, t = dots(v, f, 0.0009)
        q, k = dots(P, I, 0.0012)
        i, _ = Near(S, 0.0015)(q)
        same = (i >= 0) & ((normals(P, I)[k] * normals(v, f)[t[i]]).sum(1) > 0.3)
        on = np.bincount(k, same & c[t[i]], len(I)) > 0.5 * np.bincount(k, minlength=len(I))
        # the ends of the bodies: large marked areas about the middle; what looks to the side at their corners, in the
        # chest, is a facet for a rib's head
        _, one, w = np.unique(np.round(P * 1e6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        F, a, n = w.ravel()[I], areas(P, I), normals(P, I)
        lab = pieces(F, on)
        rib = (np.abs(n[:, 0]) > 0.6) & (np.abs(n[:, 1]) < 0.7) & part.startswith('vertebra_t')
        for j in range(lab.max() + 1):
            m = lab == j
            if abs((P[I[m]].mean(1)[:, 0] * a[m]).sum() / a[m].sum()) < 0.003 and a[m].sum() > 100e-6 and part != 'axis' or \
                    part == 'axis' and P[I[m]].mean(1)[:, 1].mean() < 1.522 and np.abs((n[m, 1] * a[m]).sum() / a[m].sum()) > 0.9:
                on[m & ~rib] = False
        lab = pieces(F, on)
        for j in range(lab.max() + 1):
            if a[lab == j].sum() < 12e-6:                                # (crumbs)
                on[lab == j] = False
        out[part] = on
    # C7: opposite its neighbours' facets
    P, I = mesh['vertebra_c7']
    q, k = dots(P, I, 0.0012)
    for part, side in (('vertebra_c6', -1), ('vertebra_t1', 1)):         # C6's lower facets, T1's upper ones
        Q, K = mesh[part]
        n = normals(Q, K)
        S, t = dots(Q, K[out[part] & (n[:, 1] * side > 0.3)], 0.0012)
        n = n[out[part] & (n[:, 1] * side > 0.3)]
        i, _ = Near(S, 0.004)(q)
        face = (i >= 0) & ((normals(P, I)[k] * n[t[i]]).sum(1) < -0.7)
        out['vertebra_c7'] |= np.bincount(k, face, len(I)) > 0.5 * np.bincount(k, minlength=len(I))
    return out


def limbs(Z):
    """The marks of the limb bones, the same."""
    from femur_cut import read_part
    from joint_surface import dots, nearest, pieces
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
    return bones


def main():
    Z, only = np.load(sys.argv[1]), sys.argv[2:]
    old = json.load(open(OUT, encoding='utf-8'))['bones'] if only else {}
    bones = {}
    for name, half in (('limbs', limbs), ('spine', spine)):
        if name in only or not only:
            bones.update(half(Z))
    new = {k: {'triangles': len(v), 'marked': int(v.sum()), 'on': base64.b64encode(np.packbits(v).tobytes()).decode()} for k, v in bones.items()}
    out = {'about': 'Joint surfaces of the app\'s limb bones, vertebrae and occipital bone (full detail), one bit per triangle, first triangle first: tools/bone_tissue/joint_marks.py. '
                    'From Z-Anatomy (CC BY-SA 4.0): the faces that carry its "Cartilage" material.',
           'bones': dict(sorted({**old, **new}.items()))}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(len(bones), 'bones,', sum(v.any() for v in bones.values()), 'with joint surfaces,', os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
