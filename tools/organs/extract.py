"""Step 1 (Blender): the Z-Anatomy objects the chest organ layer is built from, saved in app coordinates.

Z-Anatomy keeps the heart, lungs, pleura and thymus as meshes and the bronchi, oesophagus and the vessels as
bevelled curves. Meshes are saved as evaluated (with their modifiers), curves as centre lines with their own
thickness, so the later steps can rebuild solid pieces from them.

Run: /tmp/bvenv/bin/python -I tools/organs/extract.py [BLEND] [WORK]
Out: WORK/src/<object>.npz     v (n,3) app coordinates in metres, f (m,3), mi (m,) material slot of each face
     WORK/src/_objects.json    per object: material slot names, modifiers, parent
     WORK/src/_curves.json     {object: {'parent', 'lines': [[[x, y, z, diameter], ...], ...]}} (metres)
App coordinates = (bx, bz, -by) of Blender world coordinates (+Y up, +Z anterior, the body's right = -X)."""
import sys, os, json
import numpy as np
import bpy, bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sources import MESHES, CURVES, WORK as WORK_DEFAULT, safe  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('-')]
BLEND = args[0] if args else '/tmp/za/Z-Anatomy/Startup.blend'
WORK = args[1] if len(args) > 1 else WORK_DEFAULT
OUT = os.path.join(WORK, 'src')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)


def app(w):
    return np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)


# (the modifiers a piece must be read with: the left atrium's smoothing is switched off in the file's viewport, the
# other three chambers have it on; the pleura's two "solidify" shells are a drawing aid, not anatomy)
for name, opts in MESHES.items():
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise SystemExit(f'missing object {name!r}')
    for m in ob.modifiers:
        if m.type in opts.get('on', ()):
            m.show_viewport = True
        if m.type in opts.get('off', ()):
            m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
info = {}
for name in MESHES:
    ob = bpy.data.objects[name]
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    mw = np.array(ob.matrix_world, dtype=np.float64)
    v = np.array([x.co[:] for x in bm.verts], dtype=np.float64).reshape(-1, 3)
    f = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int32).reshape(-1, 3)
    mi = np.array([t.material_index for t in bm.faces], dtype=np.int32)
    bm.free()
    if np.linalg.det(mw[:3, :3]) < 0:
        f = f[:, ::-1]
    np.savez_compressed(os.path.join(OUT, safe(name) + '.npz'), v=app(v @ mw[:3, :3].T + mw[:3, 3]), f=f, mi=mi)
    info[name] = {'type': ob.type, 'triangles': int(len(f)), 'materials': [s.material.name if s.material else None for s in ob.material_slots],
                  'modifiers': [[m.type, bool(m.show_viewport)] for m in ob.modifiers], 'parent': ob.parent.name if ob.parent else None}
json.dump(info, open(os.path.join(OUT, '_objects.json'), 'w'), indent=1)

curves = {}
for name in CURVES:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'CURVE':
        raise SystemExit(f'missing curve {name!r}')
    mw = np.array(o.matrix_world)
    lines = []
    for s in o.data.splines:
        if s.type == 'BEZIER':
            bp = s.bezier_points
            pts = []
            for i in range(len(bp) - 1):
                p0, h0, h1, p1 = [np.array(x) for x in (bp[i].co, bp[i].handle_right, bp[i + 1].handle_left, bp[i + 1].co)]
                r0, r1 = bp[i].radius, bp[i + 1].radius
                for t in np.linspace(0, 1, 13)[:-1]:
                    q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * h0 + 3 * (1 - t) * t * t * h1 + t ** 3 * p1
                    pts.append([*q, (1 - t) * r0 + t * r1])
            pts.append([*bp[-1].co, bp[-1].radius])
        else:
            pts = [[*p.co[:3], p.radius] for p in s.points]
        a = np.array(pts, dtype=float)
        xyz = a[:, :3] @ mw[:3, :3].T + mw[:3, 3]
        # (a bevelled curve is as thick as 2 x bevel depth x the point's radius)
        lines.append(np.concatenate([app(xyz), a[:, 3:] * o.data.bevel_depth * 2], 1).round(6).tolist())
    curves[name] = {'parent': o.parent.name if o.parent else None, 'lines': lines}
json.dump(curves, open(os.path.join(OUT, '_curves.json'), 'w'))
print('meshes', len(MESHES), 'curves', len(CURVES), '->', OUT)
