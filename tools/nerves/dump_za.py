"""Step 1 (Blender): the centre lines of Z-Anatomy's nerve curves, in app coordinates.
Z-Anatomy draws peripheral nerves as Bezier curves with a round bevel (collection "7: Nervous system & Sense organs");
this keeps each spline as a polyline of (x, y, z, radius) so the tube can be rebuilt with measured thickness.
Run: /tmp/bvenv/bin/python -I tools/nerves/dump_za.py [BLEND] [OUT_JSON]
Out: {object name: {'parent': name, 'lines': [[[x, y, z, r], ...], ...]}} (metres; r = bevel depth x point radius)."""
import sys, json
import numpy as np
import bpy

args = [a for a in sys.argv[1:] if not a.startswith('-')]
BLEND = args[0] if args else '/tmp/za/Z-Anatomy/Startup.blend'
OUT = args[1] if len(args) > 1 else '/tmp/nerves_za_lines.json'
bpy.ops.wm.open_mainfile(filepath=BLEND)
col = [c for c in bpy.data.collections if c.name.startswith('7')][0]


def app(w):
    return np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)


out = {}
for o in col.all_objects:
    if o.type != 'CURVE' or o.data.bevel_depth == 0:
        continue
    mw = np.array(o.matrix_world)
    lines = []
    for s in o.data.splines:
        if s.type == 'BEZIER':
            bp = s.bezier_points
            pts = []
            for i in range(len(bp) - 1):
                p0, h0, h1, p1 = [np.array(x) for x in (bp[i].co, bp[i].handle_right, bp[i + 1].handle_left, bp[i + 1].co)]
                r0, r1 = bp[i].radius, bp[i + 1].radius
                for t in np.linspace(0, 1, 9)[:-1]:
                    q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * h0 + 3 * (1 - t) * t * t * h1 + t ** 3 * p1
                    pts.append([*q, (1 - t) * r0 + t * r1])
            pts.append([*bp[-1].co, bp[-1].radius])
        else:
            pts = [[*p.co[:3], p.radius] for p in s.points]
        a = np.array(pts, dtype=float)
        xyz = a[:, :3] @ mw[:3, :3].T + mw[:3, 3]
        lines.append(np.concatenate([app(xyz), a[:, 3:] * o.data.bevel_depth], 1).round(6).tolist())
    out[o.name] = {'parent': o.parent.name if o.parent else None, 'lines': lines}
json.dump(out, open(OUT, 'w'))
print('curves', len(out), '->', OUT)
