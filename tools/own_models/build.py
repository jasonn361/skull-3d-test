"""Build the pilot's clean models: four levels per part (L0 closest .. L3 farthest).
Route 'clean': isotropic remesh of the source (even triangles, reprojected onto the source),
coarser levels by quadric collapse of L0 with topology kept, then every vertex pulled back
onto the source surface. Triangle targets are fixed in TARGETS (decided before measuring).
usage: python3 build.py   -> out/<part>_L<n>.npz (V,F) and out/build_log.txt"""
import numpy as np, pymeshlab, trimesh, sys, json
TARGETS = {  # fixed 2026-12-17 before any measurement; reasons in REPORT.md
    'femur_r':          [8000, 4000, 2000, 1000],
    'hip_bone_r':       [10000, 5000, 2500, 1200],
    'rectus_femoris_r': [6000, 3000, 1500, 700],
}
def source(pid):
    if pid == 'rectus_femoris_r':
        z = np.load('src/fbx_rf.npz'); k = 'Rectus femoris muscle.r'
    else:
        z = np.load('src/app_bones.npz'); k = pid
    m = trimesh.Trimesh(z[k + '|V'], z[k + '|F'], process=True)
    return m
def ms_from(V, F):
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(np.asarray(V, float), np.asarray(F, np.int32))); return ms
def get(ms):
    m = ms.current_mesh(); return m.vertex_matrix().copy(), m.face_matrix().copy()
def pull_back(V, F, src, iters=1):
    for _ in range(iters):
        cp, _, _ = trimesh.proximity.closest_point(src, V); V = cp
    return V
def remesh_to(src, n):
    # isotropic remesh: pick edge length from area so the count lands near n, then correct
    A = src.area; L = np.sqrt(4 * A / (np.sqrt(3) * n))
    for _ in range(6):
        ms = ms_from(src.vertices, src.faces)
        ms.meshing_isotropic_explicit_remeshing(iterations=12, targetlen=pymeshlab.PureValue(L),
            featuredeg=60, checksurfdist=True, maxsurfdist=pymeshlab.PureValue(L * 0.05), reprojectflag=True, adaptive=False)
        V, F = get(ms)
        r = len(F) / n
        if abs(r - 1) < 0.04: break
        L *= np.sqrt(r)
    return V, F
def decimate(V, F, n):
    ms = ms_from(V, F)
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(n), qualitythr=0.5, preserveboundary=True,
        preservenormal=True, preservetopology=True, optimalplacement=True, autoclean=True)
    return get(ms)
def relax(V, F, src, rounds=2):
    # tangential smoothing of the vertex layout to even out triangles, then pull back
    for _ in range(rounds):
        ms = ms_from(V, F); ms.apply_coord_laplacian_smoothing(stepsmoothnum=1, cotangentweight=False)
        V, F = get(ms); V = pull_back(V, F, src)
    return V, F
if __name__ == '__main__':
    parts = sys.argv[1:] or list(TARGETS)
    log = open('out/build_log.txt', 'a')
    for pid in parts:
        src = source(pid); T = TARGETS[pid]
        V0, F0 = remesh_to(src, T[0]); V0 = pull_back(V0, F0, src)
        np.savez(f'out/{pid}_L0.npz', V=V0, F=F0)
        prevV, prevF = V0, F0
        for lv in (1, 2, 3):
            V, F = decimate(prevV, prevF, T[lv]); V, F = relax(V, F, src, 1)
            np.savez(f'out/{pid}_L{lv}.npz', V=V, F=F); prevV, prevF = V, F
            print(pid, lv, len(F), file=log, flush=True)
        print(pid, 'L0', len(F0), file=log, flush=True)
