import bpy, sys, numpy as np, bmesh
fn, names, out = sys.argv[-3], sys.argv[-2].split(','), sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fn)
d={}
for nm in names:
    o=bpy.data.objects[nm]; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=bm.faces[:])
    mw=np.array(o.matrix_world); V=np.array([v.co[:] for v in bm.verts]); V=(np.c_[V,np.ones(len(V))]@mw.T)[:,:3]
    F=np.array([[v.index for v in f.verts] for f in bm.faces])
    V=np.c_[V[:,0],V[:,2],-V[:,1]]  # Blender Z-up -> app Y-up, +Z anterior
    d[nm+'|V']=V; d[nm+'|F']=F
np.savez(out,**d)
