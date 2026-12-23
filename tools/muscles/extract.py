"""Step 1: read the muscle objects from Z-Anatomy's Startup.blend and save them, per part, in app coordinates.
Run: /tmp/bvenv/bin/python -I tools/muscles/extract.py [BLEND] [WORKDIR]
Out: WORKDIR/raw.npz (per part: <id>__v float64 (n,3), <id>__f int32 (m,3)) and WORKDIR/raw_report.json
App coordinates = (bx, bz, -by) of Blender world coordinates (metres, +Y up, +Z anterior, anatomical right = -X)."""
import sys, os, json
import numpy as np
import bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import PARTS, SHAPED
from config import WORK as WORK_DEFAULT

args = [a for a in sys.argv[1:] if not a.startswith('-')]
BLEND = args[0] if len(args) > 0 else '/tmp/za/Z-Anatomy/Startup.blend'
WORK = args[1] if len(args) > 1 else WORK_DEFAULT
os.makedirs(WORK, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)
dg = bpy.context.evaluated_depsgraph_get()
out, report = {}, {}
for pid, names in PARTS:
    if pid in SHAPED: continue
    vs, fs, off, info = [], [], 0, []
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != 'MESH':
            raise SystemExit(f'missing object {name!r} for part {pid}')
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.verts.ensure_lookup_table()
        mw = np.array(ob.matrix_world, dtype=np.float64)
        v = np.array([x.co[:] for x in bm.verts], dtype=np.float64)
        f = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int32)
        bm.free(); ev.to_mesh_clear()
        w = v @ mw[:3, :3].T + mw[:3, 3]
        if np.linalg.det(mw[:3, :3]) < 0:           # mirrored object: keep faces pointing out
            f = f[:, ::-1]
        a = np.stack([w[:, 0], w[:, 2], -w[:, 1]], axis=1)
        vs.append(a); fs.append(f + off); off += len(a)
        info.append({'object': name, 'vertices': int(len(a)), 'triangles': int(len(f)),
                     'modifiers': [m.type for m in ob.modifiers], 'det_sign': float(np.sign(np.linalg.det(mw[:3, :3]))),
                     'parent': ob.parent.name if ob.parent else None})
    out[pid + '__v'] = np.concatenate(vs); out[pid + '__f'] = np.concatenate(fs)
    report[pid] = info
# reference: the femur, to prove the coordinate conversion against the app's bone file
ob = bpy.data.objects.get('Femur.r')
if ob is not None:
    me = ob.evaluated_get(dg).to_mesh(); mw = np.array(ob.matrix_world)
    v = np.array([x.co[:] for x in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    a = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    report['_femur_check'] = {'min': a.min(0).round(4).tolist(), 'max': a.max(0).round(4).tolist()}
np.savez_compressed(os.path.join(WORK, 'raw.npz'), **out)
json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
print('parts', len(report) - ('_femur_check' in report), 'triangles', sum(len(out[k]) for k in out if k.endswith('__f')), 'femur', report.get('_femur_check'))
