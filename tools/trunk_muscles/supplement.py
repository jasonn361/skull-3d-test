"""Trunk muscles Z-Anatomy lacks, added to a copy of Startup.blend so the shared muscle tools pick them up.

1. Semispinalis capitis: from BodyParts3D 4.0 (DBCLS, CC BY-SA 2.1 JP; FMA22876 right, FMA22877 left).
   Z-Anatomy's skeleton is itself derived from BodyParts3D, so BodyParts3D's own occipital bone, C1-C7 and
   T1-T7 are registered onto Z-Anatomy's (affine, iterative closest points per bone; mean error ~1 mm, printed)
   and the muscle is carried over with the same transform.
2. Muscles no free model has are built from sources in build_extra.py (if present), shaped on Z-Anatomy's own
   neighbouring structures; each returns (name, vertices in Blender world metres, triangles).

Get BodyParts3D (only the files needed):
  git clone --filter=blob:none --no-checkout --depth 1 https://github.com/Kevin-Mattheus-Moerman/BodyParts3D.git BP
  cd BP && git checkout HEAD -- $(for f in FMA22876 FMA22877 FMA52735 FMA12519 FMA12520 FMA12521 FMA12522 FMA12523 \
      FMA12524 FMA12525 FMA9165 FMA9187 FMA9209 FMA9248 FMA9922 FMA9945 FMA9968; do echo assets/BodyParts3D_data/stl/$f.stl; done)
Needs numpy, scipy, trimesh, shapely in the Blender venv.
Run: /tmp/bvenv/bin/python -I tools/trunk_muscles/supplement.py BP_DIR [IN_BLEND] [OUT_BLEND]
Then: REGION=trunk sh tools/muscles/run_all.sh OUT_BLEND ...
"""
import sys, os
import numpy as np, trimesh, bpy
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('-')]
BP = os.path.join(args[0], 'assets/BodyParts3D_data/stl')
IN = args[1] if len(args) > 1 else '/tmp/za/Z-Anatomy/Startup.blend'
OUT = args[2] if len(args) > 2 else '/tmp/za/trunk_plus.blend'
bpy.ops.wm.open_mainfile(filepath=IN)
dg = bpy.context.evaluated_depsgraph_get()


def world(name):
    o = bpy.data.objects[name]; m = o.evaluated_get(dg).to_mesh(); M = np.array(o.matrix_world)
    v = np.array([x.co[:] for x in m.vertices]) @ M[:3, :3].T + M[:3, 3]
    return v


PAIRS = [('Occipital bone', 'FMA52735'), ('Atlas (C1)', 'FMA12519'), ('Axis (C2)', 'FMA12520')] + \
    [(f'Vertebra C{i}', f) for i, f in zip(range(3, 8), ['FMA12521', 'FMA12522', 'FMA12523', 'FMA12524', 'FMA12525'])] + \
    [(f'Vertebra T{i}', f) for i, f in zip(range(1, 8), ['FMA9165', 'FMA9187', 'FMA9209', 'FMA9248', 'FMA9922', 'FMA9945', 'FMA9968'])]


def world_full(name):
    """vertices and triangles (curves and modifiers evaluated)"""
    o = bpy.data.objects[name]; m = o.evaluated_get(dg).to_mesh(); M = np.array(o.matrix_world)
    v = np.array([x.co[:] for x in m.vertices]).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    f = np.array([[p.vertices[0], p.vertices[i], p.vertices[i + 1]] for p in m.polygons for i in range(1, len(p.vertices) - 1)], dtype=np.int64).reshape(-1, 3)
    if np.linalg.det(M[:3, :3]) < 0: f = f[:, ::-1]
    return v, f


def register():
    Z = {n: world(n) for n, _ in PAIRS}
    B = {f: trimesh.load(os.path.join(BP, f + '.stl')) for _, f in PAIRS}
    np.random.seed(0)
    bs = {f: B[f].sample(3000) for _, f in PAIRS}
    zt = {n: cKDTree(Z[n]) for n in Z}
    # start: similarity from bone centroids
    src = np.array([B[f].vertices.mean(0) for _, f in PAIRS]); dst = np.array([Z[n].mean(0) for n, _ in PAIRS])
    ms, md = src.mean(0), dst.mean(0); a, b = src - ms, dst - md
    U, s, Vt = np.linalg.svd(b.T @ a); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; sc = (s * np.diag(D)).sum() / (a ** 2).sum()
    A = np.eye(4); A[:3, :3] = sc * R; A[:3, 3] = md - sc * R @ ms
    for _ in range(30):   # affine ICP, each bone matched only to its own counterpart
        P, Q = [], []
        for n, f in PAIRS:
            p = bs[f] @ A[:3, :3].T + A[:3, 3]
            Q.append(Z[n][zt[n].query(p)[1]]); P.append(bs[f])
        P, Q = np.vstack(P), np.vstack(Q)
        sol, *_ = np.linalg.lstsq(np.hstack([P, np.ones((len(P), 1))]), Q, rcond=None)
        A = np.eye(4); A[:3, :] = sol.T
    err = {n: float(np.mean(zt[n].query(B[f].vertices @ A[:3, :3].T + A[:3, 3])[0])) for n, f in PAIRS}
    print('registration mean error (mm):', {k: round(v * 1000, 2) for k, v in err.items()})
    assert max(err.values()) < 0.003, err
    return A


def add(name, v, f, like):
    """a new mesh object in the same collections as a neighbouring Z-Anatomy muscle"""
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = bpy.data.objects.new(name, me)
    for c in bpy.data.objects[like].users_collection: c.objects.link(ob)
    return ob


sys.path.insert(0, HERE)
import slips  # noqa: E402
A = register()
for side, fma in (('r', 'FMA22876'), ('l', 'FMA22877')):
    m = trimesh.load(os.path.join(BP, fma + '.stl')); m.merge_vertices()
    v = m.vertices @ A[:3, :3].T + A[:3, 3]
    xr = world(f'Semispinalis colli muscle.{side}')[:, 0].mean()
    assert np.sign(v[:, 0].mean()) == np.sign(xr), ('side', side)   # same side as Z-Anatomy's semispinalis colli
    f = np.asarray(m.faces)
    sv, sf, rep = slips.build(world, side, v)          # its T2-T6 origin slips (slips.py)
    add(f'Semispinalis capitis muscle.{side}', np.vstack([v, sv]), np.vstack([f, sf + len(v)]), f'Semispinalis colli muscle.{side}')
    print('semispinalis capitis', side, len(f) + len(sf), 'triangles; slips', rep)

if os.path.exists(os.path.join(HERE, 'build_extra.py')):
    sys.path.insert(0, HERE)
    import build_extra
    for name, v, f, like in build_extra.build(world_full):
        add(name, v, f, like); print('built', name, len(f), 'triangles')
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
print('saved', OUT)
