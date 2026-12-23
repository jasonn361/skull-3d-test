"""Step 0 of the joint-surface cartilage: which faces of each Z-Anatomy bone are joint surfaces.

Z-Anatomy gives every bone two materials: a bone material and "Cartilage" on its joint surfaces. This writes, for
every mesh object that has both, its points (Blender world coordinates, modifiers applied), its triangles and one
flag per triangle (True: a joint surface). tools/cartilage/articular.py reads the file.

Run: /tmp/bvenv/bin/python -I tools/cartilage/za_surfaces.py -- /tmp/za/Z-Anatomy/Startup.blend /tmp/cartilage_build/surfaces.npz
Keys of the file: "<object name>__v" (n, 3) float64, "<object name>__f" (m, 3) int32, "<object name>__c" (m,) bool."""
import os, sys
import bpy
import numpy as np

i = sys.argv.index('--')
blend, out = sys.argv[i + 1], sys.argv[i + 2]
bpy.ops.wm.open_mainfile(filepath=blend)
dg = bpy.context.evaluated_depsgraph_get()
res, n = {}, 0
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    names = [m.name if m else '' for m in o.data.materials]
    ci = [k for k, nm in enumerate(names) if nm.lower().startswith('cartilage')]
    bi = [k for k, nm in enumerate(names) if nm.lower().startswith('bone')]
    if not ci or not bi:
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    M = np.array(o.matrix_world)
    v = np.array([list(x.co) for x in me.vertices], dtype=np.float64)
    v = (M[:3, :3] @ v.T).T + M[:3, 3]
    t = np.array([list(x.vertices) for x in me.loop_triangles], dtype=np.int32)
    tm = np.array([x.material_index for x in me.loop_triangles], dtype=np.int32)
    ev.to_mesh_clear()
    key = o.name.replace('/', '_')
    res[key + '__v'], res[key + '__f'], res[key + '__c'] = v, t, np.isin(tm, ci)
    n += 1
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
np.savez_compressed(out, **res)
print('objects with joint surfaces:', n, '->', out)
