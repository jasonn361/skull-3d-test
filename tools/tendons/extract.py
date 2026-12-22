"""Pale tendons, step 1: which faces of each muscle's source model are tendon.
Z-Anatomy's Startup.blend gives every muscle object a 'Tendon' material slot next to its muscle material;
the faces that use it are the tendons and aponeuroses as the model's authors drew them.
Run: /tmp/bvenv/bin/python -I tools/tendons/extract.py [BLEND] [OUT]
Out: OUT (default /tmp/tendons/source.npz): per part id <id>__v (n,3) app coordinates, <id>__f (m,3), <id>__t (m,) 1 = tendon
     and /tmp/tendons/source_report.json (per part: objects found or missing, faces, tendon faces).
App coordinates = (bx, bz, -by) of Blender world coordinates."""
import sys, os, json, importlib.util
import numpy as np
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('-')]
BLEND = args[0] if args else '/tmp/za/Z-Anatomy/Startup.blend'
OUT = args[1] if len(args) > 1 else '/tmp/tendons/source.npz'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
TENDON = ('Tendon', 'Ligament', 'Aponeurosis', 'Fascia')


def parts_of(path):
    spec = importlib.util.spec_from_file_location('_p', path); m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path)); spec.loader.exec_module(m)
    return list(m.PARTS), dict(getattr(m, 'SOURCE_NAME', {}))


M = os.path.join(HERE, '..', 'muscles')
FILES = [os.path.join(M, 'parts.py')] + [os.path.join(M, 'regions', f) for f in
         ('upper_limb_muscle.py', 'trunk_muscle.py', 'head_muscle.py', 'neck_muscle.py')]
bpy.ops.wm.open_mainfile(filepath=BLEND)
dg = bpy.context.evaluated_depsgraph_get()
out, report = {}, {}
for path in FILES:
    parts, rename = parts_of(path)
    for pid, names in parts:
        vs, fs, ts, off, info = [], [], [], 0, []
        for name in names:
            ob = bpy.data.objects.get(rename.get(name, name))
            if ob is None or ob.type != 'MESH':
                info.append({'object': name, 'missing': True}); continue
            ev = ob.evaluated_get(dg); me = ev.to_mesh()
            mats = [(m.name if m else '') for m in me.materials]
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bm.verts.ensure_lookup_table()
            mw = np.array(ob.matrix_world, dtype=np.float64)
            v = np.array([x.co[:] for x in bm.verts], dtype=np.float64)
            f = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int32).reshape(-1, 3)
            t = np.array([1 if (fc.material_index < len(mats) and mats[fc.material_index].startswith(TENDON)) else 0
                          for fc in bm.faces], dtype=np.uint8)
            bm.free(); ev.to_mesh_clear()
            w = v @ mw[:3, :3].T + mw[:3, 3]
            if np.linalg.det(mw[:3, :3]) < 0:           # mirrored object: keep faces pointing out
                f = f[:, ::-1]
            a = np.stack([w[:, 0], w[:, 2], -w[:, 1]], axis=1)
            vs.append(a); fs.append(f + off); ts.append(t); off += len(a)
            info.append({'object': name, 'faces': int(len(f)), 'tendon': int(t.sum()), 'materials': mats})
        report[pid] = info
        if vs:
            out[pid + '__v'] = np.concatenate(vs); out[pid + '__f'] = np.concatenate(fs); out[pid + '__t'] = np.concatenate(ts)
np.savez_compressed(OUT, **out)
json.dump(report, open(os.path.join(os.path.dirname(OUT), 'source_report.json'), 'w'), indent=1)
print('parts', len(report), 'with source', sum(1 for k in out if k.endswith('__v')))
