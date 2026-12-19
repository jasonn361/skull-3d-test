"""Bake inner (crease) lines once from the detailed source, the same rule as js/inner-lines.js
findCreases at the full level (ridge 42 deg, valley 62 deg, runs under 4.5 mm dropped).
usage: python3 bake_lines.py OUT.json part [part ...]"""
import numpy as np, json, sys, glbio
_, P = glbio.read_glb('/home/user/repo/models/lower_limb/lower_limb_full.glb')
def creases(V, F, ridge=42, valley=62, min_run=0.0045):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-20
    E = {}
    for t, f in enumerate(F):
        for q in range(3):
            a, b = int(f[q]), int(f[(q + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append(t)
    cT, cC = np.cos(np.radians(ridge)), np.cos(np.radians(valley)); out = []
    for (a, b), fs in E.items():
        f1 = fs[0]; f2 = fs[1] if len(fs) > 1 else f1
        if f2 != f1:
            d = fn[f1] @ fn[f2]
            if d >= cT: continue
            if d >= cC:
                c = [w for w in F[f2] if w != a and w != b][0]
                if fn[f1] @ (V[c] - V[a]) > 0: continue
        out.append((a, b, f1, f2))
    # runs (union-find over vertices), drop short ones
    par = {}
    def find(x):
        while par.get(x, x) != x: x = par[x]
        return x
    for a, b, _, _ in out:
        ra, rb = find(a), find(b)
        if ra != rb: par[rb] = ra
    run = {}
    for a, b, _, _ in out: r = find(a); run[r] = run.get(r, 0) + np.linalg.norm(V[a] - V[b])
    keep = [e for e in out if run[find(e[0])] >= min_run]
    return [[*V[a].round(6), *V[b].round(6), *fn[f1].round(3), *fn[f2].round(3)] for a, b, f1, f2 in keep]
res = {}
for pid in sys.argv[2:]:
    V = P[pid]['POSITION'].astype(float); F = P[pid]['indices'].reshape(-1, 3).astype(int)
    res[pid] = [[float(x) for x in e] for e in creases(V, F)]; print(pid, len(res[pid]), 'edges')
json.dump({'version': 1, 'note': 'crease edges baked from the full level: a, b, face normal 1, face normal 2', 'parts': res}, open(sys.argv[1], 'w'), separators=(',', ':'))
