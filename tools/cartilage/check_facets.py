"""Are the joint surfaces the right size? Two questions for every bone of a member, asked on the bones themselves:

  python tools/cartilage/check_facets.py <name> SURFACES.npz [reach mm, 4]

1. BARE HERE: which part of the bone looks at a neighbour's joint surface from close by and carries none itself. The two
   surfaces of a joint lie against each other, so a large bare share means that this bone's surface is marked too small
   (or the neighbour's too large).
2. FACES NOTHING: which part of the bone's joint surface looks at no other bone within reach, and the largest patch of it.
   A border of it is normal (a head is larger than its socket), a large patch on a flat side is rough bone marked through.

The lists only point at the places to look at: a surface is changed after published measurements (joints_<name>.py)."""
import importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import articular as A
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def largest(P, da):
    """The largest connected patch among sample points: its area, middle and points."""
    E = cKDTree(P).query_pairs(0.0009, output_type='ndarray')
    lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(P), len(P))), directed=False)[1]
    n = np.bincount(lab)
    return n.max() * da, P[lab == n.argmax()].mean(0)


def main(name, surfaces, reach):
    spec = importlib.util.spec_from_file_location('j', os.path.join(HERE, f'joints_{name}.py'))
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    J = A.JointBorders(D, np.load(surfaces)); bones = J.whole('bones')
    use = {q['bone'] for p in D.PARTS for q in p['pieces']}
    ids = [b for b in bones if b in use]
    S = A.Scene([(b, *bones[b]) for b in ids]); bare, far = [], []
    for b in ids:
        own = J.of(b)
        if own is None:
            continue
        m = trimesh.Trimesh(*bones[b], process=False); mm2 = m.area * 1e6
        P, fi = trimesh.sample.sample_surface(m, int(np.clip(mm2 * 6, 20000, 400000)), seed=1)
        N, da = m.face_normals[fi], mm2 / len(P)
        on = own.at(P)[0] > 0; start = P + N * 1e-5; t, hit = S.cast(start, N)
        who = np.where((hit >= 0) & (t < reach), S.mesh_of(np.maximum(hit, 0)), -1)
        for k in sorted(set(who[who >= 0]) - {ids.index(b)}):
            other = J.of(ids[k])
            if other is None:
                continue
            i = np.where(who == k)[0]; joint = other.at(start[i] + N[i] * t[i][:, None])[0] > 0
            both, mine = (joint & on[i]).sum() * da, (joint & ~on[i]).sum() * da
            if both + mine > 8:
                bare.append((mine / (both + mine), mine, b, ids[k]))
        lone = on & ((who < 0) | (who == ids.index(b)))
        if lone.any():
            big, at = largest(P[lone], da); far.append((big / (on.sum() * da), big, on.sum() * da, b, at))
    print(f'{name}, reach {reach * 1e3:.1f} mm\nBARE HERE, though a neighbour\'s joint surface lies opposite')
    for share, mine, b, c in sorted(bare, reverse=True):
        if mine > 6:
            print(f'  {b:26s} opposite {c:26s} {mine:5.0f} mm2, {share:4.0%} of what lies opposite')
    print('FACES NOTHING within reach: the largest patch of the joint surface')
    for share, big, all_, b, at in sorted(far, key=lambda r: -r[0]):
        print(f'  {b:26s} {big:5.0f} of {all_:5.0f} mm2, {share:4.0%}, round {np.round(at, 4).tolist()}')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) / 1e3 if len(sys.argv) > 3 else 0.004)
