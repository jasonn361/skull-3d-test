"""sources.py : the prepared inputs of the fits, once (about a minute). Python with bpy.
WORK/src_<region>.npz   closed copies of every source ligament (the same clean-up as tools/muscles/decimate.py), mm
WORK/rf.npz             the quadriceps tendon, patella and the muscles round the knee out of leg.blend (fit_knee.py measures the patellar ligament's room on them)
"""

import os, numpy as np, bpy, bmesh, raws
from paths import WORK, REPO, BLEND

os.makedirs(WORK, exist_ok=True)
code = open(os.path.join(REPO, "tools", "muscles", "decimate.py"), encoding="utf-8").read()
ns = {"np": np, "bpy": bpy, "bmesh": bmesh}
exec(code[code.index("def tri_area") : code.index("def decimate(")], ns)
for r in raws.D:
    out = {}
    for k, (v, f) in raws.raw(r).items():
        v, f, _open, _filled, still = ns["clean_source"](v / 1000.0, f)
        if ns["signed_volume"](v, f) < 0:
            f = f[:, ::-1]
        out[k + "__v"] = v * 1000.0
        out[k + "__f"] = f
        if still:
            print(r, k, "still open", still)
    np.savez_compressed(f"{WORK}/src_{r}.npz", **out)
    print(r, len(out) // 2, "parts")
bpy.ops.wm.open_mainfile(filepath=BLEND)
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for o in bpy.data.objects:
    n = o.name.lower()
    if (
        o.type != "MESH"
        or not n.endswith(".r")
        or not any(s in n for s in ("rectus femoris", "vastus", "patell", "iliotibial", "popliteus", "gastrocnemius", "semimembranosus"))
    ):
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    W = np.array(ev.matrix_world)
    v = np.array([x.co[:] for x in me.vertices]) @ W[:3, :3].T + W[:3, 3]
    f = np.array([t.vertices[:] for t in me.loop_triangles])
    out[o.name + "__v"] = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) * 1000
    out[o.name + "__f"] = f
    ev.to_mesh_clear()
np.savez_compressed(f"{WORK}/rf.npz", **out)
print(len(out) // 2, "parts round the knee")
