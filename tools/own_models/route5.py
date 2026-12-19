"""Round 5 for the far levels: quadric collapse straight from the source (vertices stay on the
source's own shape), then Delaunay edge flips (vertices never move) to cut thin triangles.
usage: python3 route5.py part lv [lv ...] -> out/<part>_L<n>.npz"""
import numpy as np, sys, pymeshlab, trimesh, gates
from build import source, TARGETS, ms_from, get
pid = sys.argv[1]; src = source(pid)
for lv in map(int, sys.argv[2:]):
    best = None
    for q in (0.3, 0.5, 0.8, 1.0):
        ms = ms_from(src.vertices, src.faces)
        ms.meshing_decimation_quadric_edge_collapse(targetfacenum=TARGETS[pid][lv], qualitythr=q, preserveboundary=True,
            preservenormal=True, preservetopology=True, optimalplacement=True, autoclean=True)
        for _ in range(3):
            ms.meshing_edge_flip_by_planar_optimization(planartype='delaunay')
        V, F = get(ms); m = trimesh.Trimesh(V, F, process=True)
        line, r = gates.gate(pid, lv, m, src, TARGETS[pid][lv]); print(q, line[:240], flush=True)
        sc = (sum(r['ok'].values()), -r['topo']['thin_pct'], -r['offset_px'])
        if best is None or sc > best[0]: best = (sc, V, F, line, q)
    np.savez(f'out/{pid}_L{lv}.npz', V=best[1], F=best[2]); print('BEST', best[3], 'q', best[4], flush=True)
