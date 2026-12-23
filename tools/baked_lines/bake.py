"""Bake every region's inner (crease) lines once from its detailed (full) model.
The page draws these same lines on every detail level, laid onto the surface on screen, so a
light model never draws stray lines of its own (person, 2026-12-17). Same rule as
js/inner-lines.js findCreases at the full level: the angles and the shortest run are read from
that file, per material (bone, tooth).
The tendons and sheets among the muscles, pale all over (2026-12-23): the folds js/inner-lines.js draws on the detailed one
(its angles and shortest run for `muscle`), without those that lie inside it (in_sight), and with a 13th number per edge:
on which of the lighter levels it is drawn (on_level). A muscle with a belly takes no line (js/inner-lines.js, fleshy) and is
not listed. Needs scipy, trimesh and embreex.
usage (from the repo root): python3 -I tools/baked_lines/bake.py   -> models/<region>/baked_lines.json
       (the skull: models/skull/baked_lines.json). Rerun after any model or crease-angle change.
       ONLY=region,region: just those. --check: writes nothing, exits 1 when a stored file is not what the models give."""
import json, re, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio
js = open('js/inner-lines.js').read()
DEG = {m: tuple(map(float, re.search(m + r":\s*\{[^}]*full:\s*\[\s*([\d.]+)\s*,\s*([\d.]+)", js).groups())) for m in ('bone', 'tooth', 'muscle')}
MIN_RUN = float(re.search(r"MIN_RUN = \{[^}]*full:\s*([\d.]+)", js).group(1))
MUSCLE_RUN = float(re.search(r"MIN_RUN_MUSCLE = ([\d.]+)", js).group(1))
TOOTH = tuple(float(x) for x in os.environ.get('TOOTH', '35,20,0.0015').split(','))  # ridge deg, valley deg, shortest run m
# the inside-bone view (code-made models; its spongy-bone lattice has some 87,000 crease edges, a
# 6 MB file and as many line quads on every level, also on the light levels slow devices fall back to)
SKIP = {'bone_tissue'}
# scanned parts (2026-12-17): the detailed ethmoid (Ualde scan, tools/ethmoid_model) is a dense scan with
# holes, slivers and a band of cribriform foramina; the plain rule drew some 25,000 stray strokes on it.
# For these parts: only edges shared by exactly two faces, no sliver faces (smallest angle under 12 deg),
# no faces in the listed regions, stricter angles and a longer shortest run.
SCANNED = {('skull', 'ethmoid_bone'): {'regions': ('tools/ethmoid_model/data/regions_full.npz', ('cribriform_plate',)),
                                       'min_angle': 12.0, 'ridge': 60.0, 'valley': 75.0, 'min_run': 0.012}}
def scanned_faces_ok(V, F, cfg):
    T = V[F]; ang = []
    for i in range(3):
        u = T[:, (i + 1) % 3] - T[:, i]; w = T[:, (i + 2) % 3] - T[:, i]
        ang.append(np.degrees(np.arccos(np.clip((u * w).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1) + 1e-30), -1, 1))))
    ok = np.min(ang, 0) >= cfg['min_angle']
    path, names = cfg['regions']; R = np.load(path)
    for n in names: ok[R[n]] = False
    return ok
def scraps(V, F):
    """Faces that are no surface: leftovers of a cut inside a bone, in the plane where its two mirrored halves were
    joined (2026-12-23: 27 slivers in the xiphoid process, 83 in T8, one in L4). The corner between such a leftover
    and the surface was drawn as a black line down the middle of a smooth bone. A leftover lies in the midplane and
    ends in an open edge, or hangs on the surface by an edge of three or more faces; the true median face of a
    paired bone (maxilla, nasal bone) does neither."""
    flat = np.nonzero((np.abs(V[F][:, :, 0]) < 2e-5).all(1))[0]; out = np.zeros(len(F), bool)
    if not len(flat): return out
    E = {}; edges = lambda f: [(min(f[q], f[(q + 1) % 3]), max(f[q], f[(q + 1) % 3])) for q in range(3)]
    for f in F:
        for e in edges(f): E[e] = E.get(e, 0) + 1
    mine = {}
    for t in flat:
        for e in edges(F[t]): mine.setdefault(e, []).append(t)
    todo = [t for t in flat if any(E[e] != 2 for e in edges(F[t]))]; out[todo] = True
    while todo:   # the rest of the same flat leftover
        for e in edges(F[todo.pop()]):
            for u in mine[e]:
                if not out[u]: out[u] = True; todo.append(u)
    return out
def regions():
    """every ready or member region in the registry (index.html) with its own detailed model: (id, model, manifest)"""
    html = open('index.html').read(); i = html.index('"regions"'); a = html.rfind('{', 0, i); depth = 0
    for k in range(a, len(html)):
        depth += {'{': 1, '}': -1}.get(html[k], 0)
        if depth == 0: break
    out = []
    for r in json.loads(html[a:k + 1])['regions']:
        if r.get('members'): continue  # a joined view uses its members' files
        if r['id'] in SKIP: continue
        rid = r['id']
        glb = (r['levels'].replace('{level}', 'full') if r.get('levels') else f'models/{rid}/{rid}_full.glb')
        man = r.get('manifest') or f'models/{rid}/manifest.json'
        if os.path.exists(glb) and os.path.exists(man): out.append((rid, glb, man))
    return out
def creases(V, F, ridge, valley, min_run, any_order=False, face_ok=None):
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
        if face_ok is not None and (len(fs) != 2 or not (face_ok[fs[0]] and face_ok[fs[1]])): continue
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
    return [[round(float(x), 5) for x in V[a]] + [round(float(x), 5) for x in V[b]] + [round(float(x), 2) for x in fn[f1]] + [round(float(x), 2) for x in fn[f2]] for a, b, f1, f2 in keep]
def in_sight(V, F, edges, share=0.12, rays=64, reach=0.03):
    """The edges one can see. Some of these parts are several closed bodies that lie in one another: a body's border inside
    its neighbour is a fold like any other, and the detailed model hides it; laid on a lighter model it would come out on
    the surface as a dash. An edge stays when, from just above it, at least `share` of the directions on its outer side are
    free of the same part over `reach` metres."""
    if not edges: return edges
    import trimesh
    E = np.array(edges); mid = (E[:, :3] + E[:, 3:6]) / 2; n = E[:, 6:9] + E[:, 9:12]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    i = np.arange(rays) + 0.5; t = np.pi * (1 + 5 ** 0.5) * i; z = 1 - 2 * i / rays; r = np.sqrt(1 - z * z); D = np.stack([r * np.cos(t), r * np.sin(t), z], 1)
    out = np.einsum('ik,jk->ij', n, D) > 0.05; e, d = np.nonzero(out)
    # (embree works in single precision: millimetres)
    hit = trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(V * 1000, F, process=False))
    loc, ray, _ = hit.intersects_location((mid[e] + n[e] * 2e-4) * 1000, D[d], multiple_hits=False)
    shut = np.zeros(len(e), bool); shut[ray] = np.linalg.norm(loc / 1000 - mid[e][ray], axis=1) < reach
    free = np.bincount(e, ~shut, len(E)) / np.maximum(1, np.bincount(e, minlength=len(E)))
    return [x for x, k in zip(edges, free) if k >= share]
LIGHT = (('medium', 1, 0.003), ('low', 2, 0.004))   # level, its bit in an edge's 13th number, how far a fold of that level may lie (m)
def on_level(edges, light):
    """The lighter levels an edge is drawn on: those that have a fold there too. A shallow groove of the detailed sheet is
    gone from a model of fewer triangles, and its line lay on the smooth face there as a scratch. What is left of a run
    has to be as long as any run. light: level -> (V, F) of the same part."""
    from scipy.spatial import cKDTree
    if not edges: return edges
    E = np.array(edges); mid = (E[:, :3] + E[:, 3:6]) / 2; bits = np.zeros(len(E), int)
    ends = np.unique(np.round(E[:, :6].reshape(-1, 3), 5), axis=0, return_inverse=True)[1].reshape(-1, 2)
    for level, bit, near in LIGHT:
        if level not in light: continue
        L = np.array(creases(*light[level], 50.0, 70.0, 0.0)).reshape(-1, 12)
        if not len(L): continue
        n = np.maximum(1, np.ceil(np.linalg.norm(L[:, :3] - L[:, 3:6], axis=1) / 0.001).astype(int)); i = np.repeat(np.arange(len(L)), n)
        k = np.concatenate([(np.arange(m) + 0.5) / m for m in n]); keep = cKDTree(L[i, :3] + (L[i, 3:6] - L[i, :3]) * k[:, None]).query(mid)[0] < near
        par = {}
        def find(x):
            while par.get(x, x) != x: x = par[x]
            return x
        for a, b in ends[keep]:
            if find(a) != find(b): par[find(b)] = find(a)
        run = {}
        for (a, b), e in zip(ends[keep], E[keep]): run[find(a)] = run.get(find(a), 0) + float(np.linalg.norm(e[:3] - e[3:6]))
        bits[keep] += np.array([bit if run[find(a)] >= MUSCLE_RUN else 0 for a, _ in ends[keep]], int)
    return [x + [int(b)] for x, b in zip(edges, bits) if b]
def unflag_registry(ids):
    html = open('index.html').read()
    for rid in ids: html = html.replace('"id":"%s","baked_lines":true' % rid, '"id":"%s"' % rid)
    open('index.html', 'w').write(html)
def flag_registry(ids):
    """mark each baked region in the registry block of index.html ("baked_lines": true), so the page
    reads its file; regions without a file are left unmarked (they find their own lines)"""
    html = open('index.html').read()
    for rid in ids:
        for pat in ('"id":"%s"' % rid, '"id": "%s"' % rid):
            i = html.find(pat)
            if i < 0: continue
            if '"baked_lines"' in html[i:i + len(pat) + 22]: break
            html = html[:i + len(pat)] + ',"baked_lines":true' + html[i + len(pat):]
            break
    open('index.html', 'w').write(html)
if __name__ == '__main__':
    done = []; old = []; empty = []; check = '--check' in sys.argv
    only = [x for x in os.environ.get('ONLY', '').split(',') if x]   # (ONLY=region,region: bake just those)
    for region, glb, man in regions():
        if only and region not in only: continue
        listed = json.load(open(man))['parts']; mat = {p['id']: p.get('material', 'bone') for p in listed}; plain = {p['id'] for p in listed if p.get('no_lines')}
        _, P = glbio.read_glb(glb)
        light = {l: glbio.read_glb(glb.replace('_full.glb', f'_{l}.glb'))[1] for l, _, _ in LIGHT} if 'muscle' in mat.values() else {}
        parts = []
        for pid, d in P.items():
            V = d['POSITION'].astype(float); F = d['indices'].reshape(-1, 3).astype(np.int64)
            # merge duplicate vertices (as the page's crease finder sees the indexed mesh as is: keep the index)
            if mat.get(pid) == 'tooth':
                # teeth (2026-12-17): their grooves and ridges baked here, in place of the on-screen
                # crease pass of edge-ink.js (whose light-model facets drew stray strokes)
                edges = creases(V, F, TOOTH[0], TOOTH[1], TOOTH[2], any_order=True)
            elif mat.get(pid) == 'muscle':
                if d['COLOR_0'].shape[1] == 4 and (d['COLOR_0'][:, 3] > 32767).any(): continue   # (as fleshy() there: the alpha is 1 on a belly, 0 on a tendon)
                edges = [] if pid in plain else in_sight(V, F, creases(V, F, *DEG['muscle'], MUSCLE_RUN))
                edges = on_level(edges, {l: (Q[pid]['POSITION'].astype(float), Q[pid]['indices'].reshape(-1, 3).astype(np.int64)) for l, Q in light.items() if pid in Q})
            elif (region, pid) in SCANNED:
                cfg = SCANNED[(region, pid)]
                edges = creases(V, F, cfg['ridge'], cfg['valley'], cfg['min_run'], face_ok=scanned_faces_ok(V, F, cfg))
            else:
                r, v = DEG.get(mat.get(pid, 'bone'), DEG['bone'])
                edges = creases(V, F[~scraps(V, F)], r, v, MIN_RUN)
            parts.append({'id': pid, 'edges': edges})
        # lines a region's own tool draws that are no crease of the mesh (2026-12-21: the tendinous intersections of
        # rectus abdominis, tools/trunk_muscles/intersections.py): models/<region>/extra_lines.json, same edge format
        extra = f'models/{region}/extra_lines.json'
        if os.path.exists(extra):
            X = json.load(open(extra)); add = {p['id']: p for p in X['parts']}
            if X.get('only_listed'):   # these parts alone are baked: their lines as listed; the rest find their own
                parts = [{'id': p['id'], 'edges': p.get('kept', []) + p.get('edges', [])} for p in X['parts']]
            else:
                for p in parts:
                    if p['id'] in add: p['edges'] = p['edges'] + add[p['id']].get('edges', [])
        out = f'models/{region}/baked_lines.json'
        if check:
            now = {p['id']: p['edges'] for p in json.load(open(out))['parts']} if os.path.exists(out) else {}
            off = [p['id'] for p in parts if json.loads(json.dumps(p['edges'])) != now.get(p['id'])] + [q for q in now if q not in {p['id'] for p in parts}]
            print('ok ' if not off else 'OLD', region, *off[:6], f'and {len(off) - 6} more' if len(off) > 6 else '')
            if off: old.append(region)
            continue
        if not parts:   # (a muscle layer without a single tendon or sheet of its own)
            if os.path.exists(out): os.remove(out)
            empty.append(region); print(region, 'nothing to bake'); continue
        json.dump({'version': 1, 'region': region, 'from': os.path.basename(glb), 'angles': DEG, 'min_run_m': MIN_RUN,
                   'about': 'inner crease lines baked from the full level (tools/baked_lines/bake.py); each edge: a xyz, b xyz, face normal 1, face normal 2',
                   'parts': parts}, open(out, 'w'), separators=(',', ':'))
        done.append(region)
        print(region, len(parts), 'parts', sum(len(p['edges']) for p in parts), 'edges', os.path.getsize(out), 'bytes ->', out)
    if check: print('BAKED LINES:', 'PASS' if not old else 'FAIL (run the tool for ' + ', '.join(old) + ')'); sys.exit(bool(old))
    flag_registry(done)
    unflag_registry([*SKIP, *empty])
