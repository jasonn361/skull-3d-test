"""Detailed ethmoid, step 1: the three detail levels of the fitted mesh.
In:  tools/ethmoid_model/data/ethmoid_final.npz (V app coordinates, F): the fit (fit/) + contacts.py
Out: WORK/levels.npz  full = the fitted mesh as it is (every triangle kept: close-ups keep full detail);
     medium / low = quadric decimation (fast-simplification) of the full mesh to BUDGET triangles (far views only).
     (Blender's collapse spends the budget on the cribriform holes and tears the plates at these sizes.)
Run: python3 -I tools/ethmoid_model/make_levels.py [WORK]      (pip install fast-simplification)"""
import os, sys, numpy as np, fast_simplification as fs
WORK = sys.argv[1] if len(sys.argv) > 1 else '/tmp/eb'
BUDGET = {'medium': 24000, 'low': 7000}
d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ethmoid_final.npz')); V, F = d['V'].astype(np.float64), d['F'].astype(np.int64)
out = {'full_v': V, 'full_f': F}
for lv, n in BUDGET.items():
    v, f = fs.simplify(V.astype(np.float32), F, target_reduction=1 - n / len(F), agg=7)
    out[lv + '_v'], out[lv + '_f'] = v.astype(np.float64), f.astype(np.int64)
    print(lv, len(v), 'verts', len(f), 'tris')
np.savez(f'{WORK}/levels.npz', **out)
