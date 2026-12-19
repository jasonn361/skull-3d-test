"""Foot ligaments (thread "Add ligaments to the whole body", 2026-12-19): one change to a Z-Anatomy mesh before the
leg's ligament layer is built from the blend.

  long plantar ligament   Z-Anatomy's "Long plantar ligament.r" also spreads medially onto the medial cuneiform
                          and the base of the first metatarsal, which the textbooks do not describe (Wikipedia
                          "Long plantar ligament": calcaneus -> cuboid tuberosity, superficial fibres to the bases
                          of metatarsals 2-4; Kenhub "Joints and ligaments of the foot": the same, metatarsals 2-4).
                          The faces medial to the base of the second metatarsal (x > -80.5 mm in Blender, the
                          right foot lies at negative x) are left out; the rest is the mesh as it is.
                          New object: "Long plantar ligament (built).r".

    /tmp/bvenv/bin/python tools/ligaments/foot.py in.blend out.blend
"""
import sys
import bpy

CUT_X = -0.0805   # m (Blender x): the medial edge of the base of the second metatarsal (models/lower_limb manifest)

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    src = bpy.data.objects['Long plantar ligament.r']
    dg = bpy.context.evaluated_depsgraph_get()
    ev = src.evaluated_get(dg)
    me = ev.to_mesh()
    W = ev.matrix_world
    vs = [W @ v.co for v in me.vertices]
    keep = [list(p.vertices) for p in me.polygons if all(vs[i].x <= CUT_X for i in p.vertices)]
    used = sorted({i for f in keep for i in f})
    at = {old: new for new, old in enumerate(used)}
    new = bpy.data.meshes.new('Long plantar ligament (built).r')
    new.from_pydata([tuple(vs[i]) for i in used], [], [[at[i] for i in f] for f in keep])
    new.update()
    ob = bpy.data.objects.new('Long plantar ligament (built).r', new)
    (bpy.data.collections.get('3: Joints') or bpy.context.scene.collection).objects.link(ob)
    print('long plantar: kept', len(keep), 'of', len(me.polygons), 'faces;', 'x range mm',
          round(min(vs[i].x for i in used) * 1000, 1), round(max(vs[i].x for i in used) * 1000, 1))
    ev.to_mesh_clear()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
    print('saved', sys.argv[2])
