"""Small helpers for ligaments that are shaped on the app's own bones because the source atlas has none
(craniovertebral.py, sacrococcygeal.py): load a model's parts, sweep a band along a line, loft a thin sheet.
App coordinates, metres."""
import numpy as np
import trimesh

MM = 0.001


def parts(path):
    s = trimesh.load(path)
    out = {}
    for node in s.graph.nodes_geometry:
        T, g = s.graph[node]
        m = s.geometry[g].copy()
        m.apply_transform(T)
        out[node] = m
    return out


def frames(path):
    """tangent, normal (in the sagittal sense), binormal along a polyline"""
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([1.0, 0, 0]) if abs(t[len(t) // 2][0]) < 0.9 else np.array([0, 1.0, 0])
    b = np.cross(t, ref); b /= np.linalg.norm(b, axis=1)[:, None]
    n = np.cross(b, t)
    return t, n, b


def tube(path, ra, rb, seg=14, up=None):
    """a band swept along path: ellipse radius ra along `up` (or the frame normal), rb across; each one number, or one for every point of the path"""
    ra, rb = (np.broadcast_to(r, len(path)) for r in (ra, rb))
    t, n, b = frames(path)
    if up is not None:
        n = np.array([up - np.dot(up, ti) * ti for ti in t]); n /= np.linalg.norm(n, axis=1)[:, None]
        b = np.cross(t, n)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [p + np.outer(np.cos(ang), ni * r) + np.outer(np.sin(ang), bi * q) for p, ni, bi, r, q in zip(path, n, b, ra, rb)]
    v = np.vstack(rings + [path[:1], path[-1:]])
    f = []
    k = len(path)
    for i in range(k - 1):
        for j in range(seg):
            a, c = i * seg + j, i * seg + (j + 1) % seg
            f += [[a, c, c + seg], [a, c + seg, a + seg]]
    s0, s1 = k * seg, k * seg + 1
    for j in range(seg):
        f += [[s0, (j + 1) % seg, j], [s1, (k - 1) * seg + j, (k - 1) * seg + (j + 1) % seg]]
    return trimesh.Trimesh(v, np.array(f), process=True)


def loft_rows(rows, thick):
    """a membrane through rows of points (each row from one side edge to the other), thick across"""
    rows = np.array(rows)
    nv, nu = rows.shape[:2]
    du = np.gradient(rows, axis=1); dv = np.gradient(rows, axis=0)
    nrm = np.cross(du, dv); nrm /= np.linalg.norm(nrm, axis=2)[:, :, None]
    top, bot = rows + nrm * thick / 2, rows - nrm * thick / 2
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
    m = trimesh.Trimesh(v, np.array(f), process=True)
    m.fix_normals()
    return m


def sheet(lo, hi, thick, nv=10):
    """a membrane lofted from curve lo to curve hi (same count), thick across"""
    return loft_rows([[lo[i] + (hi[i] - lo[i]) * s for i in range(len(lo))] for s in np.linspace(0, 1, nv)], thick)


def to_blend(out, names, src, dst):
    """the shapes as new objects in a copy of the source file's joints collection (blender = (x, -z, y) of app)"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=src)
    col = bpy.data.collections.get('3: Joints') or bpy.context.scene.collection
    for k, m in out.items():
        v = m.vertices
        me = bpy.data.meshes.new(names[k])
        me.from_pydata(np.c_[v[:, 0], -v[:, 2], v[:, 1]].tolist(), [], m.faces.tolist())
        me.update()
        col.objects.link(bpy.data.objects.new(names[k], me))
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print('saved', dst)
