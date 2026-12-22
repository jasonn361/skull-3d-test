"""Step 1 (Blender): the centre lines of Z-Anatomy's blood vessel curves, in app coordinates.
Z-Anatomy draws every vessel (the aorta and the venae cavae included) as a Bezier curve with a round bevel, in
collection "5: Cardiovascular system"; only the heart's chambers and valves are meshes. This keeps each spline as a
polyline of (x, y, z, radius), with the curve's material (Artery / Vein) and its parent, so the tubes can be rebuilt.
Run: /tmp/bvenv/bin/python -I tools/vessels/dump_za.py [BLEND] [OUT_JSON]
Out: {object name: {'parent': name, 'kind': 'artery'|'vein'|None, 'lines': [[[x, y, z, r], ...], ...]}}
     (metres; r = the tube's radius there: bevel depth x point radius x the object's scale)."""
import sys, json
import numpy as np
import bpy

args = [a for a in sys.argv[1:] if not a.startswith('-')]
BLEND = args[0] if args else '/tmp/za/Z-Anatomy/Startup.blend'
OUT = args[1] if len(args) > 1 else '/tmp/vessels_za_lines.json'
bpy.ops.wm.open_mainfile(filepath=BLEND)
col = [c for c in bpy.data.collections if c.name.startswith('5')][0]


def app(w):
    return np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)


out = {}
for o in col.all_objects:
    if o.type != 'CURVE' or o.data.bevel_depth == 0:
        continue
    mw = np.array(o.matrix_world)
    scale = float(np.cbrt(abs(np.linalg.det(mw[:3, :3]))))
    mats = [m.name.lower() for m in o.data.materials if m]
    kind = 'artery' if any('arter' in m for m in mats) else 'vein' if any('vein' in m for m in mats) else None
    lines = []
    for s in o.data.splines:
        if s.type == 'BEZIER':
            bp = s.bezier_points
            pts = []
            n = len(bp)
            for i in range(n - 1 + (1 if s.use_cyclic_u else 0)):
                a, b = bp[i], bp[(i + 1) % n]
                p0, h0, h1, p1 = [np.array(x) for x in (a.co, a.handle_right, b.handle_left, b.co)]
                r0, r1 = a.radius, b.radius
                for t in np.linspace(0, 1, 9)[:-1]:
                    q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * h0 + 3 * (1 - t) * t * t * h1 + t ** 3 * p1
                    pts.append([*q, (1 - t) * r0 + t * r1])
            last = bp[0] if s.use_cyclic_u else bp[-1]
            pts.append([*last.co, last.radius])
        else:
            pts = [[*p.co[:3], p.radius] for p in s.points]
        a = np.array(pts, dtype=float)
        if len(a) < 2:
            continue
        xyz = a[:, :3] @ mw[:3, :3].T + mw[:3, 3]
        lines.append(np.concatenate([app(xyz), a[:, 3:] * o.data.bevel_depth * scale], 1).round(6).tolist())
    out[o.name] = {'parent': o.parent.name if o.parent else None, 'kind': kind, 'mats': mats,
                   'bevel': o.data.bevel_depth, 'scale': round(scale, 5), 'lines': lines}
json.dump(out, open(OUT, 'w'))
print('curves', len(out), '->', OUT)
