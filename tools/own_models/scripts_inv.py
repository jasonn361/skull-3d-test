import bpy, sys, numpy as np
fn=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fn)
for o in bpy.data.objects:
    if o.type=='MESH' and any(k in o.name.lower() for k in ['femur','hip bone','coxal','rectus femoris']):
        me=o.data; mw=np.array(o.matrix_world)
        v=np.array([mw@np.array([*x.co,1]) for x in me.vertices])[:,:3]
        print(repr(o.name), len(me.vertices), len(me.polygons), v.min(0).round(3), v.max(0).round(3))
