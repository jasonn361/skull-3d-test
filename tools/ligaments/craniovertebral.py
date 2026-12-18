"""Craniovertebral ligaments Z-Anatomy does not have (thread "Add ligaments to the whole body", 2026-12-18):
built on the app's own atlas, axis and occipital bone (models/vertebral_column, models/skull_full.glb), from the
textbook descriptions (Kenhub "Joints and ligaments of the vertebral column", TeachMeAnatomy "The cervical spine",
Wikipedia, Elsevier Complete Anatomy):

  transverse ligament of the atlas  between the tubercles on the inner sides of the lateral masses of the atlas,
                                    arching behind the dens (holds the dens against the anterior arch)
  alar ligaments (right, left)      from the sides of the upper dens to the inner sides of the occipital condyles
  apical ligament of the dens       from the tip of the dens to the anterior margin of the foramen magnum (basion)
  tectorial membrane                from the back of the body of the axis, behind the transverse ligament, through
                                    the foramen magnum to the inner surface of the clivus; widens upwards
  anterior atlanto-occipital membrane  upper border of the anterior arch of the atlas -> anterior margin of the
                                    foramen magnum
  posterior atlanto-occipital membrane upper border of the posterior arch of the atlas -> posterior margin of the
                                    foramen magnum

Each is a swept band or a thin sheet whose ends sit on the bone; every other vertex is kept at least CLEAR from the
bones (pushed out along the nearest surface normal). Output: /tmp/lig/cv/craniovertebral.npz (app coordinates, m) and,
with bpy, a copy of Startup.blend holding the new objects (blender = (x, -z, y) of app) for tools/muscles:

    /tmp/bvenv/bin/python tools/ligaments/craniovertebral.py [Startup.blend] [out.blend]
"""
import os, sys
import numpy as np
import trimesh

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MM = 0.001
CLEAR = 0.4 * MM


def parts(path):
    s = trimesh.load(path)
    out = {}
    for node in s.graph.nodes_geometry:
        T, g = s.graph[node]
        m = s.geometry[g].copy()
        m.apply_transform(T)
        out[node] = m
    return out


V = parts(os.path.join(ROOT, 'models/vertebral_column/vertebral_column_full.glb'))
SK = parts(os.path.join(ROOT, 'models/skull_full.glb'))
AT, AX, OC = V['atlas'], V['axis'], SK['occipital_bone']
BONES = [AT, AX, OC]


def section(mesh, x):
    s = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    return np.zeros((0, 3)) if s is None else s.vertices


def frames(path):
    """tangent, normal (in the sagittal sense), binormal along a polyline"""
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([1.0, 0, 0]) if abs(t[len(t) // 2][0]) < 0.9 else np.array([0, 1.0, 0])
    b = np.cross(t, ref); b /= np.linalg.norm(b, axis=1)[:, None]
    n = np.cross(b, t)
    return t, n, b


def tube(path, ra, rb, seg=14, up=None):
    """a band swept along path: ellipse radius ra along `up` (or the frame normal), rb across"""
    t, n, b = frames(path)
    if up is not None:
        n = np.array([up - np.dot(up, ti) * ti for ti in t]); n /= np.linalg.norm(n, axis=1)[:, None]
        b = np.cross(t, n)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [p + np.outer(np.cos(ang), ni * ra) + np.outer(np.sin(ang), bi * rb) for p, ni, bi in zip(path, n, b)]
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


def sheet(lo, hi, thick, nv=10):
    """a membrane lofted from curve lo to curve hi (same count), thick across"""
    nu = len(lo)
    grid = np.array([[lo[i] + (hi[i] - lo[i]) * s for i in range(nu)] for s in np.linspace(0, 1, nv)])   # (nv, nu, 3)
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
    m = trimesh.Trimesh(v, np.array(f), process=True)
    m.fix_normals()
    return m


def clear_of_bones(mesh, keep_ends_axis=None, ends=()):
    """push vertices that lie in or too near a bone out along that bone's surface normal, except near the ends"""
    v = mesh.vertices.copy()
    free = np.ones(len(v), bool)
    for e in ends:
        free &= np.linalg.norm(v - e, axis=1) > 2.0 * MM
    for _ in range(3):
        for bone in BONES:
            cp, dist, tri = trimesh.proximity.closest_point(bone, v)
            nrm = bone.face_normals[tri]
            side = np.einsum('ij,ij->i', v - cp, nrm)
            bad = free & (side < CLEAR)
            v[bad] = cp[bad] + nrm[bad] * CLEAR * 1.5
    mesh.vertices = v
    return mesh


def nearest(mesh, p):
    cp, _, _ = trimesh.proximity.closest_point(mesh, np.array([p]))
    return cp[0]


def build():
    out = {}
    mm = lambda *a: np.array(a, float) * MM
    # ---- dens and its neighbours
    ax_v = AX.vertices
    mid = np.abs(ax_v[:, 0]) < 3 * MM
    apex = ax_v[mid][np.argmax(ax_v[mid][:, 1])]
    # transverse ligament: tubercles on the inner sides of the lateral masses, arching behind the dens
    tub_r = nearest(AT, mm(-8.5, 1541.9, -9.4))
    tub_l = nearest(AT, mm(8.5, 1541.9, -9.4))
    y_tl = (tub_r[1] + tub_l[1]) / 2 + 1.5 * MM
    back = AX.section(plane_origin=[0, y_tl, 0], plane_normal=[0, 1, 0]).vertices   # the dens at that height
    dens_back = back[:, 2].min()
    zc = (tub_r[2] + tub_l[2]) / 2
    a = abs(tub_r[0]) + 0.8 * MM
    b = zc - (dens_back - 2.0 * MM)
    t = np.linspace(0, np.pi, 25)
    path = np.c_[-a * np.cos(t), np.full_like(t, y_tl), zc - b * np.sin(t)]
    out['transverse_atlas'] = clear_of_bones(tube(path, 3.6 * MM, 1.2 * MM, up=np.array([0, 1.0, 0])), ends=(path[0], path[-1]))
    # apical ligament: dens tip -> basion
    oc_mid = section(OC, 0.0)
    low = oc_mid[(oc_mid[:, 2] > apex[2] - 3 * MM) & (oc_mid[:, 2] < apex[2] + 3 * MM)]
    basion = low[np.argmin(np.abs(low[:, 1] - (apex[1] + 9 * MM)) + 10 * np.abs(low[:, 2] - apex[2]))]
    basion = low[np.argmin(low[:, 1])] if basion is None else basion
    p0, p1 = apex + mm(0, -0.6, 0), basion + mm(0, 0.6, 0)
    path = np.array([p0 + (p1 - p0) * s for s in np.linspace(0, 1, 8)])
    out['apical_dens'] = clear_of_bones(tube(path, 1.3 * MM, 1.3 * MM), ends=(p0, p1))
    # alar ligaments: upper sides of the dens -> inner sides of the occipital condyles
    for side, sgn in (('r', -1), ('l', 1)):
        cand = ax_v[(ax_v[:, 1] > apex[1] - 4.5 * MM) & (ax_v[:, 1] < apex[1] - 1.5 * MM) & (sgn * ax_v[:, 0] > 0)]
        start = cand[np.argmax(sgn * cand[:, 0])]
        ov = OC.vertices
        cond = ov[(sgn * ov[:, 0] > 6 * MM) & (sgn * ov[:, 0] < 22 * MM) & (ov[:, 1] < apex[1] + 8 * MM) & (ov[:, 2] < start[2] - 2 * MM) & (ov[:, 2] > start[2] - 22 * MM)]
        end = cond[np.argmin(np.linalg.norm(cond - start, axis=1))]
        p0, p1 = start - np.array([sgn, 0, 0]) * 0.8 * MM, end + np.array([sgn, 0, 0]) * 0.8 * MM
        path = np.array([p0 + (p1 - p0) * s for s in np.linspace(0, 1, 10)])
        out[f'alar_{side}'] = clear_of_bones(tube(path, 2.6 * MM, 1.8 * MM, up=np.array([0, 1.0, 0])), ends=(p0, p1))
    # tectorial membrane: back of the axis body, behind the transverse ligament, up the clivus
    tl_back = out['transverse_atlas'].vertices[:, 2].min()
    ys = np.array([1522, 1530, 1537, y_tl / MM, 1550, 1556, 1561, 1565, 1569, 1573, 1577]) * MM
    zs = []
    for y in ys:
        if y <= y_tl + 0.5 * MM:
            sec = AX.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
            pts = sec.vertices[np.abs(sec.vertices[:, 0]) < 3 * MM] if sec is not None else np.zeros((0, 3))
            pts = pts[pts[:, 2] > -25 * MM]
            z = pts[:, 2].min() - 0.9 * MM if len(pts) else None
            if abs(y - y_tl) < 1e-6: z = tl_back - 0.9 * MM
        else:
            near = oc_mid[(np.abs(oc_mid[:, 1] - y) < 1.2 * MM) & (oc_mid[:, 2] > -20 * MM) & (oc_mid[:, 2] < 5 * MM)]
            z = near[:, 2].min() - 0.9 * MM if len(near) else None
        zs.append(z)
    zs = np.array([np.nan if z is None else z for z in zs], float)
    ok = ~np.isnan(zs)
    zs = np.interp(ys, ys[ok], zs[ok])
    # a smooth line (no kink behind the transverse ligament), kept behind that ligament and the bones
    fy = np.linspace(ys[0], ys[-1], 28)
    fz = np.interp(fy, ys, zs)
    for _ in range(3):
        fz[1:-1] = (fz[:-2] + fz[1:-1] + fz[2:]) / 3
    tl = out['transverse_atlas'].vertices
    for i, y in enumerate(fy):
        near = tl[np.abs(tl[:, 1] - y) < 1.5 * MM]
        if len(near): fz[i] = min(fz[i], near[:, 2].min() - 0.9 * MM)
    ys, zs = fy, fz
    # (between the dens and the clivus, nothing to follow: a smooth line behind both)
    spine = np.c_[np.zeros_like(ys), ys, zs]
    widths = np.linspace(12, 26, len(ys)) * MM
    nu = 9
    lo = np.array([spine[0] + np.array([w, 0, 0]) for w in np.linspace(-widths[0] / 2, widths[0] / 2, nu)])
    rows = [np.array([p + np.array([w, 0, 0]) for w in np.linspace(-W / 2, W / 2, nu)]) for p, W in zip(spine, widths)]
    out['tectorial'] = clear_of_bones(loft_rows(rows, 1.4 * MM), ends=tuple(rows[0]) + tuple(rows[-1]))
    # atlanto-occipital membranes
    xs = np.linspace(-11, 11, 9) * MM
    lo, hi = [], []
    for x in xs:
        a_ = section(AT, x); a_ = a_[a_[:, 2] > -6 * MM]
        o_ = section(OC, x); o_ = o_[(o_[:, 2] > -8 * MM) & (o_[:, 2] < 4 * MM) & (o_[:, 1] < 1.575)]
        lo.append(a_[np.argmax(a_[:, 1])] + mm(0, -0.5, 0)); hi.append(o_[np.argmin(o_[:, 1])] + mm(0, 0.5, 0))
    lo, hi = np.array(lo), np.array(hi)
    out['anterior_atlanto_occipital'] = clear_of_bones(sheet(lo, hi, 1.2 * MM), ends=tuple(lo) + tuple(hi))
    xs = np.linspace(-17, 17, 11) * MM
    lo, hi = [], []
    for x in xs:
        a_ = section(AT, x); a_ = a_[a_[:, 2] < -28 * MM]
        o_ = section(OC, x); o_ = o_[(o_[:, 2] < -25 * MM) & (o_[:, 1] < 1.575)]
        lo.append(a_[np.argmax(a_[:, 1])] + mm(0, -0.5, 0)); hi.append(o_[np.argmax(o_[:, 2])] + mm(0, 0, -0.5))
    lo, hi = np.array(lo), np.array(hi)
    out['posterior_atlanto_occipital'] = clear_of_bones(sheet(lo, hi, 1.2 * MM), ends=tuple(lo) + tuple(hi))
    return out


def loft_rows(rows, thick):
    rows = np.array(rows)
    m = sheet(rows[0], rows[-1], thick, nv=2)   # (template for the faces)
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


NAMES = {   # object names in the blend (Z-Anatomy style)
    'transverse_atlas': 'Transverse ligament of atlas (built)', 'apical_dens': 'Apical ligament of dens (built)',
    'alar_r': 'Alar ligament (built).r', 'alar_l': 'Alar ligament (built).l', 'tectorial': 'Tectorial membrane (built)',
    'anterior_atlanto_occipital': 'Anterior atlanto-occipital membrane (built)',
    'posterior_atlanto_occipital': 'Posterior atlanto-occipital membrane (built)'}

if __name__ == '__main__':
    out = build()
    os.makedirs('/tmp/lig/cv', exist_ok=True)
    np.savez('/tmp/lig/cv/craniovertebral.npz', **{k + '_v': m.vertices for k, m in out.items()}, **{k + '_f': m.faces for k, m in out.items()})
    for k, m in out.items():
        d = [trimesh.proximity.closest_point(b, m.vertices)[1].min() for b in BONES]
        print(k, len(m.faces), 'tris | watertight', m.is_watertight, '| closest to atlas/axis/occipital mm', np.round(np.array(d) / MM, 2),
              '| bbox mm', np.round(m.bounds / MM, 1).tolist())
    if len(sys.argv) > 2:
        import bpy
        bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
        col = bpy.data.collections.get('3: Joints') or bpy.context.scene.collection
        for k, m in out.items():
            v = m.vertices
            bv = np.c_[v[:, 0], -v[:, 2], v[:, 1]]   # app (x, y, z) = blender (x, z, -y)
            me = bpy.data.meshes.new(NAMES[k])
            me.from_pydata(bv.tolist(), [], m.faces.tolist())
            me.update()
            ob = bpy.data.objects.new(NAMES[k], me)
            col.objects.link(ob)
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
        print('saved', sys.argv[2])
