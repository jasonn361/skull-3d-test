"""Round 2 route: every level straight from the source (quadric collapse, topology kept),
then even out the triangles by tangential relaxation (each vertex slides along the surface
toward its neighbours' centre) with every vertex pulled back onto the source after each step.
usage: python3 route2.py [part ...] -> out/<part>_L<n>.npz"""
import numpy as np, trimesh, sys
from build import source, TARGETS, ms_from, get, pull_back, remesh_to
def decimate_src(src, n, q):
    ms = ms_from(src.vertices, src.faces)
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(n), qualitythr=q, preserveboundary=True,
        preservenormal=True, preservetopology=True, optimalplacement=True, autoclean=True)
    return get(ms)
def tangential_relax(V, F, src, iters=6, step=0.5, keep_sharp=True):
    m = trimesh.Trimesh(V, F, process=False)
    nb = m.vertex_neighbors
    for _ in range(iters):
        m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals
        C = np.array([V[n].mean(0) if len(n) else V[i] for i, n in enumerate(nb)])
        D = C - V; D -= (D * N).sum(1, keepdims=True) * N
        V = pull_back(V + step * D, F, src)
    return V
def flip(V, F):
    ms = ms_from(V, F); ms.meshing_edge_flip_by_planar_optimization(planartype='delaunay', pthreshold=pymeshlab_val(1.0)); return get(ms)
import pymeshlab
def pymeshlab_val(deg): return deg
def build(pid, q=0.3, iters=6, step=0.5, L0_remesh=True):
    src = source(pid); T = TARGETS[pid]; out = []
    for lv in range(4):
        if lv == 0 and L0_remesh:
            V, F = remesh_to(src, T[0]); V = pull_back(V, F, src)
        else:
            V, F = decimate_src(src, T[lv], q)
            V = tangential_relax(V, F, src, iters, step)
        np.savez(f'out/{pid}_L{lv}.npz', V=V, F=F); out.append(len(F))
    return out
if __name__ == '__main__':
    for p in (sys.argv[1:] or list(TARGETS)): print(p, build(p))
