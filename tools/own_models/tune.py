"""Round 4: per part and level, try a small fixed grid of remesh settings (surface-distance
check MSD x edge length, crease angle FEAT) and keep the one that passes the most gates
(ties: smaller outline offset, then smaller p95). Marks and triangle targets never change.
usage: python3 tune.py part -> out/<part>_L<n>.npz + out/tune_<part>.json"""
import numpy as np, trimesh, sys, json, itertools, route3, gates
from build import source, TARGETS
pid = sys.argv[1]; src = source(pid); res = {}
for lv, n in enumerate(TARGETS[pid]):
    best = None
    for msd, feat in itertools.product([0.01, 0.02, 0.03], [20, 30, 45]):
        route3.MSD = msd
        V, F = route3.remesh(src, n, False, feat, 20)
        m = trimesh.Trimesh(V, F, process=True)
        line, r = gates.gate(pid, lv, m, src, n)
        score = (sum(r['ok'].values()), -r['offset_px'], -r['p95'])
        if best is None or score > best[0]:
            best = (score, V, F, line, dict(msd=msd, feat=feat))
        print(msd, feat, line[:220], flush=True)
    np.savez(f'out/{pid}_L{lv}.npz', V=best[1], F=best[2]); res[lv] = dict(setting=best[4], line=best[3])
    print('BEST', best[3], best[4], flush=True)
json.dump(res, open(f'out/tune_{pid}.json', 'w'), indent=1)
