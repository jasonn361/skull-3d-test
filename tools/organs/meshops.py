"""Mesh steps done with Blender (tools/organs): a plane cut with the cut closed, and bringing a piece down to a
triangle count (collapse decimate)."""
import numpy as np
import bpy, bmesh


def to_bm(v, f):
    me = bpy.data.meshes.new('m'); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm


def from_bm(bm):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    v = np.array([x.co[:] for x in bm.verts], dtype=np.float64).reshape(-1, 3)
    f = np.array([[x.index for x in t.verts] for t in bm.faces], dtype=np.int64).reshape(-1, 3)
    bm.free()
    return v, f


def outward(v, f):
    return f[:, ::-1] if np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0 else f


def cut(v, f, point, normal):
    """the piece on the side the normal points away from, with the cut closed"""
    bm = to_bm(v, f)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=tuple(point), plane_no=tuple(normal), clear_outer=True)
    rim = [e for e in bm.edges if e.is_boundary]
    if rim:
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=rim)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    loose = [x for x in bm.verts if not x.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    v, f = from_bm(bm)
    return v, outward(v, f)


def decimate(v, f, target):
    """collapse decimate to about `target` triangles (never adds any)"""
    if target >= len(f):
        return v, f
    me = bpy.data.meshes.new('d'); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('dec', 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.use_collapse_triangulate = True
    ratio = target / len(f); best = None
    for _ in range(6):
        mod.ratio = max(min(ratio, 1.0), 0.0005)
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        bm = bmesh.new(); bm.from_mesh(ob.evaluated_get(dg).to_mesh())
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
        loose = [x for x in bm.verts if not x.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        vv, ff = from_bm(bm)
        ob.evaluated_get(dg).to_mesh_clear()
        n = len(ff)
        if best is None or abs(n - target) < abs(len(best[1]) - target):
            best = (vv, ff)
        if abs(n - target) <= max(4, 0.01 * target):
            break
        ratio *= target / max(n, 1)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return best
