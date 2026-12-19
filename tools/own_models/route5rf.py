"""Round 5 for the muscle: screened Poisson rebuild of a fresh closed surface from dense samples
of the source (points + normals), then isotropic remesh to each target, reprojected onto the source.
usage: python3 route5rf.py -> out/rectus_femoris_r_L<n>.npz"""
import numpy as np, pymeshlab, trimesh, gates, route3
from build import source, TARGETS, ms_from, get, pull_back
pid = 'rectus_femoris_r'; src = source(pid)
P, fi = trimesh.sample.sample_surface_even(src, 120000, seed=3); N = src.face_normals[fi]
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(vertex_matrix=P, v_normals_matrix=N))
ms.generate_surface_reconstruction_screened_poisson(depth=9, preclean=True)
ms.meshing_remove_connected_component_by_face_number(mincomponentsize=500)
V, F = get(ms); base = trimesh.Trimesh(V, F, process=True); print('poisson', len(base.faces), base.is_watertight, base.euler_number)
for lv, n in enumerate(TARGETS[pid]):
    best = None
    for msd, feat in [(0.02, 30), (0.03, 45), (0.05, 60)]:
        route3.MSD = msd; v, f = route3.remesh(base, n, False, feat, 20); v = pull_back(v, f, src)
        m = trimesh.Trimesh(v, f, process=True); line, r = gates.gate(pid, lv, m, src, n)
        sc = (sum(r['ok'].values()), -r['topo']['thin_pct'], -r['offset_px']); print(msd, feat, line[:250], flush=True)
        if best is None or sc > best[0]: best = (sc, v, f, line)
    np.savez(f'out/{pid}_L{lv}.npz', V=best[1], F=best[2]); print('BEST', best[3], flush=True)
