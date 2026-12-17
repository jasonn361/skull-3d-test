"""Bake every region's inner (crease) lines once from its detailed (full) model.
The page draws these same lines on every detail level, laid onto the surface on screen, so a
light model never draws stray lines of its own (person, 2026-12-17). Same rule as
js/inner-lines.js findCreases at the full level: the angles and the shortest run are read from
that file, per material (bone, tooth).
usage (from the repo root): python3 -I tools/baked_lines/bake.py   -> models/<region>/baked_lines.json
       (the skull: models/skull/baked_lines.json). Rerun after any model or crease-angle change."""
import json, re, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio
js = open('js/inner-lines.js').read()
DEG = {m: tuple(map(float, re.search(m + r":\s*\{[^}]*full:\s*\[\s*([\d.]+)\s*,\s*([\d.]+)", js).groups())) for m in ('bone', 'tooth')}
MIN_RUN = float(re.search(r"MIN_RUN = \{[^}]*full:\s*([\d.]+)", js).group(1))
TOOTH = tuple(float(x) for x in os.environ.get('TOOTH', '35,20,0.0015').split(','))  # ridge deg, valley deg, shortest run m
REGIONS = {  # region: (full model, manifest)
    'skull': ('models/skull_full.glb', 'models/manifest.json'),
    'vertebral_column': ('models/vertebral_column/vertebral_column_full.glb', 'models/vertebral_column/manifest.json'),
    'pelvis': ('models/pelvis/pelvis_full.glb', 'models/pelvis/manifest.json'),
    'thorax': ('models/thorax/thorax_full.glb', 'models/thorax/manifest.json'),
    'upper_limb': ('models/upper_limb/upper_limb_full.glb', 'models/upper_limb/manifest.json'),
    'lower_limb': ('models/lower_limb/lower_limb_full.glb', 'models/lower_limb/manifest.json'),
}
def creases(V, F, ridge, valley, min_run, any_order=False):
    """crease edges as findCreases finds them: [a, b, face normal 1, face normal 2] per edge.
    any_order: a valley may take a SMALLER angle than a ridge (the teeth: grooves are what matter)."""
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-30
    E = {}
    for t, f in enumerate(F):
        for q in range(3):
            a, b = int(f[q]), int(f[(q + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append(t)
    cT, cC = np.cos(np.radians(ridge)), np.cos(np.radians(valley)); out = []
    for (a, b), fs in E.items():
        f1 = fs[0]; f2 = fs[1] if len(fs) > 1 else f1
        if f2 != f1:
            d = fn[f1] @ fn[f2]
            c = [w for w in F[f2] if w != a and w != b][0]
            is_valley = fn[f1] @ (V[c] - V[a]) > 0
            if any_order:
                if d >= (cC if is_valley else cT): continue
            else:
                if d >= cT: continue
                if d >= cC and is_valley: continue
        out.append((a, b, f1, f2))
    par = {}
    def find(x):
        while par.get(x, x) != x: x = par[x]
        return x
    for a, b, _, _ in out:
        ra, rb = find(a), find(b)
        if ra != rb: par[rb] = ra
    run = {}
    for a, b, _, _ in out: r = find(a); run[r] = run.get(r, 0) + float(np.linalg.norm(V[a] - V[b]))
    keep = [e for e in out if run[find(e[0])] >= min_run]
    return [[round(float(x), 6) for x in V[a]] + [round(float(x), 6) for x in V[b]] + [round(float(x), 3) for x in fn[f1]] + [round(float(x), 3) for x in fn[f2]] for a, b, f1, f2 in keep]
if __name__ == '__main__':
    for region, (glb, man) in REGIONS.items():
        if not os.path.exists(glb): print('skip', region, '(no', glb + ')'); continue
        mat = {p['id']: p.get('material', 'bone') for p in json.load(open(man))['parts']}
        _, P = glbio.read_glb(glb)
        parts = []
        for pid, d in P.items():
            V = d['POSITION'].astype(float); F = d['indices'].reshape(-1, 3).astype(np.int64)
            # merge duplicate vertices (as the page's crease finder sees the indexed mesh as is: keep the index)
            if mat.get(pid) == 'tooth':
                # teeth (2026-12-17): their grooves and ridges baked here, in place of the on-screen
                # crease pass of edge-ink.js (whose light-model facets drew stray strokes)
                edges = creases(V, F, TOOTH[0], TOOTH[1], TOOTH[2], any_order=True)
            else:
                r, v = DEG.get(mat.get(pid, 'bone'), DEG['bone'])
                edges = creases(V, F, r, v, MIN_RUN)
            parts.append({'id': pid, 'edges': edges})
        out = os.path.join(os.path.dirname(man), 'baked_lines.json') if region != 'skull' else 'models/skull/baked_lines.json'
        json.dump({'version': 1, 'region': region, 'from': os.path.basename(glb), 'angles': DEG, 'min_run_m': MIN_RUN,
                   'about': 'inner crease lines baked from the full level (tools/baked_lines/bake.py); each edge: a xyz, b xyz, face normal 1, face normal 2',
                   'parts': parts}, open(out, 'w'), separators=(',', ':'))
        print(region, len(parts), 'parts', sum(len(p['edges']) for p in parts), 'edges', os.path.getsize(out), 'bytes ->', out)
