"""Step 2: make the three detail levels of every part with Blender's Decimate (collapse) modifier.
Run: /tmp/bvenv/bin/python -I tools/muscles/decimate.py [WORKDIR]
In:  WORKDIR/raw.npz   Out: WORKDIR/geom_{low,medium,full}.npz (per part <id>__v float32, <id>__f int32), WORKDIR/decimate_report.json
The triangle budget of a level is shared between the parts by surface area^0.6 (a thin, finely modelled sheet such as
the iliotibial tract does not eat the budget), never more than the source has, never fewer than MIN (more for a part
made of several separate bodies)."""
import sys, os, json
import numpy as np
import bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS

args = [a for a in sys.argv[1:] if not a.startswith('-')]
WORK = args[0] if args else ('/tmp/ligaments_build' if os.environ.get('LAYER') == 'ligament' else '/tmp/muscles_build')
BUDGET = {'full': 68000, 'medium': 34000, 'low': 13600}
MIN = {'full': 420, 'medium': 260, 'low': 150}
if os.environ.get('LAYER') == 'ligament':   # (thin, small parts: a smaller budget)
    BUDGET = {'full': 30000, 'medium': 15000, 'low': 6000}
    MIN = {'full': 160, 'medium': 100, 'low': 60}
LEVELS = ['full', 'medium', 'low']
raw = np.load(os.path.join(WORK, 'raw.npz'))


def tri_area(v, f):
    return 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)


def signed_volume(v, f):
    return float(np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6.0)


def clean_source(v, f):
    """Drop stray faces, close open rims, triangles only. Returns arrays and the number of bodies."""
    me = bpy.data.meshes.new('src')
    me.from_pydata(v.tolist(), [], f.tolist())
    bm = bmesh.new(); bm.from_mesh(me)
    # (no welding: the source objects are already welded, and welding would glue two joined objects together)
    stray = [t for t in bm.faces if all(len(e.link_faces) > 2 for e in t.edges)]      # a face glued onto a closed surface
    if stray: bmesh.ops.delete(bm, geom=stray, context='FACES')
    open_edges = [e for e in bm.edges if e.is_boundary]
    filled = 0
    if open_edges:
        r = bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)
        filled = len(r['faces'])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])      # the caps come out either way round
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    vv = np.array([x.co[:] for x in bm.verts], dtype=np.float64)
    ff = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int32)
    # bodies
    seen, bodies = set(), 0
    for x in bm.verts:
        if x.index in seen: continue
        bodies += 1; stack = [x]; seen.add(x.index)
        while stack:
            y = stack.pop()
            for e in y.link_edges:
                o = e.other_vert(y)
                if o.index not in seen: seen.add(o.index); stack.append(o)
    still_open = sum(1 for e in bm.edges if e.is_boundary)
    bm.free(); bpy.data.meshes.remove(me)
    return vv, ff, bodies, filled, still_open


def decimate(v, f, target):
    """Collapse-decimate to about `target` triangles (never above it by more than a few)."""
    if target >= len(f):
        return v, f
    me = bpy.data.meshes.new('d'); me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('dec', 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.use_collapse_triangulate = True
    ratio = target / len(f); best = None
    for _ in range(6):
        mod.ratio = max(min(ratio, 1.0), 0.001)
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        em = ob.evaluated_get(dg).to_mesh()
        bm = bmesh.new(); bm.from_mesh(em)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        loose = [x for x in bm.verts if not x.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.verts.index_update()
        vv = np.array([x.co[:] for x in bm.verts], dtype=np.float64)
        ff = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int32)
        bm.free(); ob.evaluated_get(dg).to_mesh_clear()
        n = len(ff)
        if best is None or (n <= target * 1.02 and (len(best[1]) > target * 1.02 or n > len(best[1]))) or (len(best[1]) > target * 1.02 and n < len(best[1])):
            best = (vv, ff)
        if abs(n - target) <= max(4, 0.01 * target): break
        ratio *= target / max(n, 1)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return best


src, report = {}, {'parts': {}, 'levels': {}}
for pid, names in PARTS:
    v, f, bodies, filled, still_open = clean_source(raw[pid + '__v'], raw[pid + '__f'])
    if signed_volume(v, f) < 0: f = f[:, ::-1].copy()
    src[pid] = (v, f, bodies, float(tri_area(v, f).sum()))
    report['parts'][pid] = {'source_triangles': int(len(raw[pid + '__f'])), 'clean_triangles': int(len(f)), 'bodies': bodies,
                            'hole_faces_added': filled, 'open_edges_left': still_open, 'area_cm2': round(src[pid][3] * 1e4, 1)}

ids = [p for p, _ in PARTS]
area = np.array([src[p][3] for p in ids]); have = np.array([len(src[p][1]) for p in ids]); bodies = np.array([src[p][2] for p in ids])
for level in LEVELS:
    lo = np.minimum(have, np.round(MIN[level] * (1 + 0.35 * (bodies - 1))))
    a, b = 0.0, 1e9
    for _ in range(200):                       # bisection on the scale k
        k = 0.5 * (a + b); t = np.clip(k * area ** 0.6, lo, have)
        if t.sum() > BUDGET[level]: b = k
        else: a = k
    target = np.clip(a * area ** 0.6, lo, have).astype(int)
    out = {}; tot = 0
    for pid, tg in zip(ids, target):
        v, f = src[pid][0], src[pid][1]
        vv, ff = decimate(v, f, int(tg))
        used = np.unique(ff)                   # (a part kept whole can still hold loose vertices of its source)
        if len(used) != len(vv):
            remap = np.full(len(vv), -1, np.int64); remap[used] = np.arange(len(used)); vv, ff = vv[used], remap[ff]
        if signed_volume(vv, ff) < 0: ff = ff[:, ::-1].copy()
        out[pid + '__v'] = vv.astype(np.float32); out[pid + '__f'] = ff.astype(np.int32)
        report['parts'][pid][level] = {'target': int(tg), 'triangles': int(len(ff)), 'vertices': int(len(vv))}
        tot += len(ff)
    np.savez_compressed(os.path.join(WORK, f'geom_{level}.npz'), **out)
    report['levels'][level] = {'budget': BUDGET[level], 'triangles': int(tot)}
    print(level, tot)
json.dump(report, open(os.path.join(WORK, 'decimate_report.json'), 'w'), indent=1)
