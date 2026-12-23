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
    done = []
    only = [x for x in os.environ.get('ONLY', '').split(',') if x]   # (ONLY=region,region: bake just those)
    for region, glb, man in regions():
        if only and region not in only: continue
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
        json.dump({'version': 1, 'region': region, 'from': os.path.basename(glb), 'angles': DEG, 'min_run_m': MIN_RUN,
                   'about': 'inner crease lines baked from the full level (tools/baked_lines/bake.py); each edge: a xyz, b xyz, face normal 1, face normal 2',
                   'parts': parts}, open(out, 'w'), separators=(',', ':'))
        done.append(region)
        print(region, len(parts), 'parts', sum(len(p['edges']) for p in parts), 'edges', os.path.getsize(out), 'bytes ->', out)
    flag_registry(done)
    unflag_registry(SKIP)
