"""Knee ligaments Z-Anatomy does not have (thread "Add ligaments to the whole body", 2026-12-19): the two
meniscofemoral ligaments, built on Z-Anatomy's own lateral meniscus, posterior cruciate ligament and femur.

  posterior meniscofemoral ligament (of Wrisberg)  from the posterior horn of the lateral meniscus, up and medially
                       BEHIND the posterior cruciate ligament, to the lateral side of the medial femoral condyle,
                       deep in the intercondylar fossa (Wikipedia "Posterior meniscofemoral ligament", Elsevier
                       Complete Anatomy, Kenhub "Knee joint", Y Hà Nội "Các xương và khớp của chi dưới")
  anterior meniscofemoral ligament (of Humphry)    the same two ends, passing IN FRONT of the posterior cruciate
                       ligament (Wikipedia "Anterior meniscofemoral ligament", Elsevier, Kenhub, Y Hà Nội)

Femoral ends: the posterior one lands just behind and above the femoral footprint of the posterior cruciate
ligament, the anterior one just in front of and below it (Elsevier: both on the lateral side of the medial condyle,
each crossing the PCL obliquely). Each is a round band (posterior about half the PCL's thickness, anterior thinner)
swept along a curve through the two ends and a point beside the PCL, then pushed clear of the PCL, the ACL and the
bones along their nearest surface normal, except within 2 mm of its own ends.

Patellar retinacula: Z-Anatomy's "Medial/Lateral patellar retinaculum.r" are narrow straps that run straight back
from the middle of the patella's border and stop short of the tibia, so both are rebuilt as sheets (Radiopaedia
"Medial/Lateral patellar retinaculum", Elsevier Complete Anatomy, Y Hà Nội):
  front edge  the border of the patella from its upper end to its apex, then the edge of the patellar ligament
              for about 14 mm (where the retinaculum blends with it)
  back edge   from in front of the femoral epicondyle (medially the medial patellofemoral ligament's femoral end,
              laterally the iliotibial tract's front) down to the tibial condyle below the joint line, in front of
              the collateral ligament
  between     lies on the bones and the collateral ligaments, pushed clear of them, blending with the joint
              capsule as the sources describe; 1 mm thick.

Patellar ligament: Z-Anatomy draws it as the lower end of "Rectus femoris muscle.r" (no object of its own). The
faces of that mesh reaching below the apex of the patella (z < PATELLA_APEX_Z) are copied out (points above it brought
down to its level, a straight cut), moved 0.2 mm
outwards along their normals (so the copy does not flicker against the muscle when both layers are on), and saved
as "Patellar ligament (built).r": apex of the patella -> tibial tuberosity (Wikipedia "Patellar tendon", Kenhub
"The knee joint", Y Hà Nội).

    /tmp/bvenv/bin/python tools/ligaments/knee.py in.blend out.blend
"""
import sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MM = 0.001
CLEAR = 0.3 * MM

# Blender metres, right knee (lateral = more negative x, posterior = +y, up = +z); read off the Z-Anatomy meshes:
# lateral meniscus posterior horn ends at about (-84.5, 40, 433) mm beside the PCL; the PCL's femoral end is centred
# at (-65, 42.6, 449.8) mm and spans y 37-48 mm there.
BANDS = {
    'Posterior meniscofemoral ligament (built).r': dict(start=(-83.0, 46.0, 432.0), mid=(-72.0, 53.5, 443.0),
                                                       end=(-63.5, 51.0, 452.0), r=2.0),
    'Anterior meniscofemoral ligament (built).r': dict(start=(-83.0, 40.0, 432.0), mid=(-74.0, 33.5, 439.0),
                                                      end=(-64.5, 36.0, 445.0), r=1.3),
}
AVOID = ['Posterior cruciate ligament.r', 'Anterior cruciate ligament.r', 'Femur.r', 'Tibia.r']

# retinacula: rows from top to bottom, (front point, back point) in mm (Blender), read off Z-Anatomy's patella,
# femur, tibia and collateral ligaments (superficial tibial collateral front edge y = 13 mm, fibular collateral y >= 36)
SHEETS = {
    'Medial patellar retinaculum (built).r': [
        ((-78.0, -6.0, 463.0), (-35.0, 20.0, 468.0)),
        ((-69.0, -13.0, 455.0), (-35.5, 18.5, 459.0)),
        ((-63.0, -10.5, 447.0), (-36.5, 17.0, 450.0)),
        ((-65.5, -4.5, 436.0), (-38.0, 15.0, 440.0)),
        ((-77.0, -4.5, 428.0), (-40.0, 13.0, 430.0)),
        ((-83.0, -5.0, 422.0), (-41.0, 11.5, 421.0)),
        ((-80.0, -6.0, 410.0), (-42.0, 10.0, 412.0)),
    ],
    'Lateral patellar retinaculum (built).r': [
        ((-95.0, -11.0, 463.0), (-116.0, 22.0, 462.0)),
        ((-104.0, -11.0, 455.0), (-116.5, 21.0, 454.0)),
        ((-106.0, -9.0, 447.0), (-116.0, 19.5, 446.0)),
        ((-103.0, -7.0, 438.0), (-115.0, 18.0, 437.0)),
        ((-93.0, -8.0, 428.0), (-113.5, 16.0, 428.0)),
        ((-90.0, -6.0, 422.0), (-112.0, 14.0, 420.0)),
        ((-93.0, -6.0, 410.0), (-110.0, 12.0, 412.0)),
    ],
}
SHEET_AVOID = ['Femur.r', 'Tibia.r', 'Patella.r',
               'Superficial part of tibial collateral ligament.r', 'Fibular collateral ligament.r']
THICK = 1.0 * MM
PATELLA_APEX_Z = 0.4235   # m (Blender z): the apex of Z-Anatomy's right patella is at 423.8 mm
AXIS = (-0.075, 0.020)   # m: the knee's long axis (Blender x, y), between the condyles


def sheet_mesh(grid, thick):
    nv, nu = grid.shape[:2]
    du = np.gradient(grid, axis=1); dv = np.gradient(grid, axis=0)
    nrm = np.cross(du, dv); nrm /= np.linalg.norm(nrm, axis=2)[:, :, None]
    top, bot = grid + nrm * thick / 2, grid - nrm * thick / 2
    v = np.vstack([top.reshape(-1, 3), bot.reshape(-1, 3)])
    N = nv * nu
    idx = lambda r, c: r * nu + c
    f = []
    for r in range(nv - 1):
        for c in range(nu - 1):
            a, b_, cc, d = idx(r, c), idx(r, c + 1), idx(r + 1, c + 1), idx(r + 1, c)
            f += [[a, b_, cc], [a, cc, d], [N + a, N + cc, N + b_], [N + a, N + d, N + cc]]
    rim = [idx(0, c) for c in range(nu)] + [idx(r, nu - 1) for r in range(1, nv)] + \
          [idx(nv - 1, c) for c in range(nu - 2, -1, -1)] + [idx(r, 0) for r in range(nv - 2, 0, -1)]
    for i in range(len(rim)):
        a, b_ = rim[i], rim[(i + 1) % len(rim)]
        f += [[a, N + a, N + b_], [a, N + b_, b_]]
    return v, f


def build_sheet(rows, trees, nu=12, sub=3):
    """rows of (front, back) -> grid, refined to sub rows between each given row, then laid onto the knee: each point
    moves along the horizontal line from the knee's long axis through it until it sits CLEAR outside the outermost
    surface there (bones and collateral ligaments), and the distances are smoothed without going back inside"""
    R = np.array([[np.array(a), np.array(b)] for a, b in rows]) * MM
    fine = []
    for i in range(len(R) - 1):
        for s in np.linspace(0, 1, sub, endpoint=False):
            fine.append(R[i] * (1 - s) + R[i + 1] * s)
    fine.append(R[-1])
    fine = np.array(fine)
    u = np.linspace(0, 1, nu)[None, :, None]
    grid = fine[:, :1, :] * (1 - u) + fine[:, 1:, :] * u          # (rows, nu, 3)
    need = THICK / 2 + 0.4 * MM
    nr, nc = grid.shape[:2]
    dirs = np.zeros_like(grid); rmin = np.zeros((nr, nc)); rad = np.zeros((nr, nc))
    for r in range(nr):
        for c in range(nc):
            p = grid[r, c]
            d = np.array([p[0] - AXIS[0], p[1] - AXIS[1], 0.0]); rad[r, c] = np.linalg.norm(d); d /= rad[r, c]
            dirs[r, c] = d
            o = np.array([AXIS[0], AXIS[1], p[2]])
            far = 0.0
            for n in SHEET_AVOID:
                loc, _, _, dist = trees[n].ray_cast(Vector(o + d * 0.2), Vector(-d), 0.2)
                if loc is not None:
                    far = max(far, 0.2 - dist)
            rmin[r, c] = far + need if far > 0 else rad[r, c]
    # the front column stays on the patella's border (where it attaches); elsewhere a local maximum (3 x 3), then
    # smoothing, so the sheet passes over bumps instead of following every facet
    rmin[:, 0] = rad[:, 0]
    pad = np.pad(rmin, 1, mode='edge')
    R2 = np.max([pad[i:i + nr, j:j + nc] for i in range(3) for j in range(3)], axis=0)
    R2[:, 0] = rad[:, 0]
    for _ in range(10):
        P = np.pad(R2, 1, mode='edge')
        S = 0.5 * R2 + 0.125 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
        S[:, 0] = rad[:, 0]
        R2 = np.maximum(S, rmin)
    for r in range(nr):
        for c in range(1, nc):
            grid[r, c, 0] = AXIS[0] + dirs[r, c, 0] * R2[r, c]
            grid[r, c, 1] = AXIS[1] + dirs[r, c, 1] * R2[r, c]
    worst = {}
    for n in SHEET_AVOID:
        ds = []
        for r in range(nr):
            for c in range(nc):
                loc, nrm, _, _ = trees[n].find_nearest(Vector(grid[r, c]))
                ds.append(np.linalg.norm(grid[r, c] - np.array(loc)) * np.sign(np.dot(grid[r, c] - np.array(loc), np.array(nrm)) or 1))
        worst[n] = round((min(ds) - THICK / 2) / MM, 2)
    return grid, worst


def world_mesh(name, dg):
    o = bpy.data.objects[name]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    v = [ev.matrix_world @ x.co for x in me.vertices]
    f = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return v, f


def bvh(name, dg):
    v, f = world_mesh(name, dg)
    return BVHTree.FromPolygons(v, f)


def bezier(a, m, b, n=24):
    t = np.linspace(0, 1, n)[:, None]
    c = 2 * m - 0.5 * (a + b)          # control point so the curve passes through m at t = 0.5
    return (1 - t) ** 2 * a + 2 * (1 - t) * t * c + t ** 2 * b


def tube(path, r, seg=12):
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([1.0, 0, 0])
    b = np.cross(t, ref); b /= np.linalg.norm(b, axis=1)[:, None]
    n = np.cross(b, t)
    # taper a little at the ends, where the fibres fan into the meniscus and the bone
    k = len(path)
    s = 0.75 + 0.25 * np.sin(np.linspace(0, np.pi, k))
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [p + np.outer(np.cos(ang), ni * r * si) + np.outer(np.sin(ang), bi * r * si) for p, ni, bi, si in zip(path, n, b, s)]
    v = np.vstack(rings + [path[:1], path[-1:]])
    f = []
    for i in range(k - 1):
        for j in range(seg):
            a, c = i * seg + j, i * seg + (j + 1) % seg
            f += [[a, c, c + seg], [a, c + seg, a + seg]]
    s0, s1 = k * seg, k * seg + 1
    for j in range(seg):
        f += [[s0, (j + 1) % seg, j], [s1, (k - 1) * seg + j, (k - 1) * seg + (j + 1) % seg]]
    return v, f


def snap(tree, p):
    loc, _, _, _ = tree.find_nearest(Vector(p))
    return np.array(loc)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {n: bvh(n, dg) for n in set(AVOID + SHEET_AVOID + ['Lateral meniscus.r'])}
    coll = bpy.data.collections.get('3: Joints') or bpy.context.scene.collection
    for name, d in BANDS.items():
        a = snap(trees['Lateral meniscus.r'], np.array(d['start']) * MM)
        b = snap(trees['Femur.r'], np.array(d['end']) * MM)
        r = d['r'] * MM
        path = bezier(a, np.array(d['mid']) * MM, b)
        for _ in range(6):
            for n in AVOID:
                for i in range(1, len(path) - 1):
                    p = path[i]
                    if min(np.linalg.norm(p - a), np.linalg.norm(p - b)) < 2 * MM:
                        continue
                    loc, nrm, _, _ = trees[n].find_nearest(Vector(p))
                    loc, nrm = np.array(loc), np.array(nrm)
                    side = np.dot(p - loc, nrm)
                    if side < r + CLEAR:
                        path[i] = loc + nrm * (r + CLEAR * 1.5)
            # smooth, ends fixed
            path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
        # report the clearance left after smoothing
        worst = {}
        for n in AVOID:
            ds = []
            for i in range(len(path)):
                p = path[i]
                if min(np.linalg.norm(p - a), np.linalg.norm(p - b)) < 2 * MM:
                    continue
                loc, nrm, _, _ = trees[n].find_nearest(Vector(p))
                ds.append(np.dot(p - np.array(loc), np.array(nrm)) - r)
            worst[n] = round(min(ds) / MM, 2) if ds else None
        v, f = tube(path, r)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(x) for x in v], [], f)
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        L = np.sum(np.linalg.norm(np.diff(path, axis=0), axis=1))
        print(name, 'start', (a / MM).round(1), 'end', (b / MM).round(1), 'length mm', round(L / MM, 1),
              'surface clearance mm', worst)
    for name, rows in SHEETS.items():
        grid, worst = build_sheet(rows, trees)
        v, f = sheet_mesh(grid, THICK)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(x) for x in v], [], f)
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        print(name, 'rows', grid.shape[0], 'z mm', round(grid[..., 2].min() / MM, 1), '-', round(grid[..., 2].max() / MM, 1),
              'clearance mm', worst)
    # patellar ligament: the part of the rectus femoris mesh below the patella's apex
    src = bpy.data.objects['Rectus femoris muscle.r']
    ev = src.evaluated_get(dg)
    me = ev.to_mesh()
    W = ev.matrix_world
    vs = [W @ v.co for v in me.vertices]
    nr = [(W.to_3x3() @ v.normal).normalized() for v in me.vertices]
    # faces that reach below the apex; their vertices above it are brought down onto the apex's level, so the cut
    # is a clean straight edge where the ligament meets the patella
    keep = [list(p.vertices) for p in me.polygons if any(vs[i].z < PATELLA_APEX_Z for i in p.vertices)]
    used = sorted({i for f in keep for i in f})
    at = {old: new for new, old in enumerate(used)}
    def place(i):
        q = vs[i] + nr[i] * 0.0002
        q.z = min(q.z, PATELLA_APEX_Z)
        return tuple(q)
    pl = bpy.data.meshes.new('Patellar ligament (built).r')
    pl.from_pydata([place(i) for i in used], [], [[at[i] for i in f] for f in keep])
    pl.update()
    coll.objects.link(bpy.data.objects.new('Patellar ligament (built).r', pl))
    zs = [vs[i].z for i in used]
    print('patellar ligament: kept', len(keep), 'of', len(me.polygons), 'faces; z mm', round(min(zs) * 1000, 1), '-', round(max(zs) * 1000, 1))
    ev.to_mesh_clear()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
    print('saved', sys.argv[2])
