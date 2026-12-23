"""Step 6: checks on the written GLBs. Run: /tmp/bvenv/bin/python -I tools/muscles/check.py [REPO_ROOT]
Exits non-zero on a hard failure (missing part, NaN, inward normals, wrong z/y channel, order differs)."""
import sys, os, json
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS
args = [a for a in sys.argv[1:] if not a.startswith('-')]
ROOT = args[0] if args else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
fail = []
from config import MEMBERS, STEM, MAT, BONES, bone_file


def sense(v, f, n):
    """(signed volume, share of vertex normals pointing away from the centroid, mean dot of vertex normal and face normal)"""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vol = float(np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6)
    fc = v[f].mean(1); c = (fc * np.linalg.norm(fn, axis=1)[:, None]).sum(0) / np.linalg.norm(fn, axis=1).sum()
    away = float((np.einsum('ij,ij->i', fn, fc - c)).sum() / (np.linalg.norm(fn, axis=1) * np.linalg.norm(fc - c, axis=1)).sum())
    fnu = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
    agree = float(np.mean([np.einsum('ij,ij->i', n[f[:, k]], fnu) for k in range(3)]))
    return vol, away, agree


def load(path):
    sc = trimesh.load(path, process=False); out = []
    for name in sc.graph.nodes_geometry:
        tf, g = sc.graph[name]; assert np.allclose(tf, np.eye(4)), name
        out.append((name, sc.geometry[g]))
    return out


b = [x for path, wanted in (bone_file(f, 'full') for f in BONES) for x in load(os.path.join(ROOT, path)) if wanted is None or x[0] in wanted]
bv = np.concatenate([np.asarray(g.vertices) for _, g in b])
s = [sense(np.asarray(g.vertices, float), np.asarray(g.faces), np.asarray(g.vertex_normals)) for n, g in b if n in ('femur_r', 'tibia_r')]
print('bones: bbox', bv.min(0).round(4).tolist(), bv.max(0).round(4).tolist(), '| femur, tibia (volume, away, normal agreement):', np.round(s, 4).tolist())
for folder, level in [(m, lv) for m in MEMBERS for lv in ('low', 'medium', 'full')]:
    ids = MEMBERS[folder]
    path = os.path.join(ROOT, f'models/{folder}/{STEM}_{level}.glb')
    gj = json.loads(open(path, 'rb').read()[20:20 + int.from_bytes(open(path, 'rb').read()[12:16], 'little')])
    parts = load(path); names = [n for n, _ in parts]
    if sorted(names) != sorted(ids) or [nd['name'] for nd in gj['nodes']] != ids: fail.append(f'{level}: part ids/order differ')
    if any(k in nd for nd in gj['nodes'] for k in ('matrix', 'translation', 'rotation', 'scale')): fail.append(f'{level}: node transform')
    if [nd.get('extras', {}).get('part_id') for nd in gj['nodes']] != ids: fail.append(f'{level}: extras.part_id')
    if gj.get('extensionsUsed') or [m['name'] for m in gj['materials']] != [MAT]: fail.append(f'{level}: extensions/material')
    modes = {p.get('mode', 4) for m in gj['meshes'] for p in m['primitives']}
    tris = verts = 0; mv = []; open_e = nonman = incons = inward = degen = 0; minvol = 1e9; aux_x = []; minaway = 9; minagree = 9
    for name, g in parts:
        v = np.asarray(g.vertices, float); f = np.asarray(g.faces); n = np.asarray(g.vertex_normals); at = g.vertex_attributes
        aux = at['_AUX']; sn = at['_SNORMAL']
        for nm, a in (('pos', v), ('normal', n), ('snormal', sn), ('aux', aux)):
            if not np.isfinite(a).all(): fail.append(f'{level}/{name}: NaN in {nm}')
        if abs(np.linalg.norm(n, axis=1) - 1).max() > 1e-3 or abs(np.linalg.norm(sn, axis=1) - 1).max() > 1e-3: fail.append(f'{level}/{name}: normal length')
        if not (aux[:, 2] == 1).all() or not (aux[:, 1] == 1).all() or aux.min() < 0 or aux.max() > 1: fail.append(f'{level}/{name}: aux range')
        if f.max() >= len(v) or len(np.unique(f)) != len(v): fail.append(f'{level}/{name}: index/unused vertex')
        vol, away, agree = sense(v, f, n)
        if vol <= 0 or agree <= 0.2: fail.append(f'{level}/{name}: normals inward (vol {vol:.2e}, agree {agree:.2f})'); inward += 1
        minvol = min(minvol, vol); minaway = min(minaway, away); minagree = min(minagree, agree)
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); _, cnt = np.unique(e, axis=0, return_counts=True)
        open_e += int((cnt == 1).sum()); nonman += int((cnt > 2).sum())
        de = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); _, c2 = np.unique(de, axis=0, return_counts=True); incons += int((c2 > 1).sum())
        degen += int((np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) < 1e-12).sum())
        tris += len(f); verts += len(v); mv.append(v); aux_x.append(aux)
    mv = np.concatenate(mv); aux_x = np.concatenate(aux_x)
    print(f'{folder} {level}: parts {len(parts)} triangles {tris} vertices {verts} bytes {os.path.getsize(path)} modes {modes} | bbox {mv.min(0).round(4).tolist()} {mv.max(0).round(4).tolist()}'
          f' | open edges {open_e} non-manifold edges {nonman} same-direction edge pairs {incons} zero-area tris {degen} inward parts {inward}'
          f' | min volume {minvol * 1e6:.2f} cm3, min away {minaway:.2f}, min normal agreement {minagree:.2f} | aux mean {aux_x.mean(0).round(3).tolist()}')
for folder, ids in MEMBERS.items():
    man = json.load(open(os.path.join(ROOT, f'models/{folder}/build_report.json')))
    if [p['id'] for p in man['parts']] != ids or any(set(p['triangles']) != {'low', 'medium', 'full'} for p in man['parts']): fail.append(f'{folder}: manifest parts')
if sorted(x for ids in MEMBERS.values() for x in ids) != sorted(p for p, _ in PARTS): fail.append('MEMBERS: not every part once')
print('FAIL' if fail else 'OK', *fail, sep='\n  ' if fail else ' ')
sys.exit(1 if fail else 0)
