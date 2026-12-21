"""Round 3 route: every level is its own isotropic remesh of the source (curvature-adaptive edge
length when ADAPT, crease edges kept above FEAT degrees), vertices reprojected onto the source.
usage: python3 route3.py part adapt(0/1) featdeg -> out/<part>_L<n>.npz"""
import numpy as np, pymeshlab, sys
from build import source, TARGETS, ms_from, get, pull_back
MSD = float(__import__("os").environ.get("MSD", "0.03"))
def remesh(src, n, adaptive, feat, iters=int(__import__("os").environ.get("IT", "15"))):
    A = src.area; L = np.sqrt(4 * A / (np.sqrt(3) * n)) * (0.75 if adaptive else 1)
    best = None
    for _ in range(6):
        ms = ms_from(src.vertices, src.faces)
        ms.meshing_isotropic_explicit_remeshing(iterations=iters, targetlen=pymeshlab.PureValue(L), featuredeg=feat,
            checksurfdist=True, maxsurfdist=pymeshlab.PureValue(L * MSD), reprojectflag=True, adaptive=adaptive)
        V, F = get(ms); r = len(F) / n
        if best is None or abs(r - 1) < abs(len(best[1]) / n - 1): best = (V, F)
        if abs(r - 1) < 0.06: break
        L *= np.sqrt(r) ** (1.0 if not adaptive else 0.8)
    V, F = best; return pull_back(V, F, src), F
if __name__ == '__main__':
    pid, ad, feat = sys.argv[1], bool(int(sys.argv[2])), float(sys.argv[3])
    src = source(pid)
    for lv, n in enumerate(TARGETS[pid]):
        V, F = remesh(src, n, ad, feat); np.savez(f'out/{pid}_L{lv}.npz', V=V, F=F); print(pid, lv, len(F))
