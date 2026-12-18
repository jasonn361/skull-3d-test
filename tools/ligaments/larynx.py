"""Larynx ligaments Z-Anatomy does not have (thread "Add ligaments to the whole body", 2026-12-18), built on the
larynx cartilages, the hyoid bone and the trachea of Z-Anatomy (the same meshes as the app's cartilages and hyoid),
from the textbook descriptions (ykhoa.org "Giải phẫu số 22: thanh quản", Wikipedia, TeachMeAnatomy, Kenhub):

  vocal ligament (r, l)        thyroid angle (inner surface) -> vocal process of the arytenoid; the free upper
                               edge of the conus elasticus (so it follows that edge of the Z-Anatomy conus mesh)
  vestibular ligament (r, l)   thyroid angle just above the vocal ligament -> anterolateral surface of the
                               arytenoid above the vocal process; lateral to the vocal ligament
  quadrangular membrane (r, l) lower free edge = vestibular ligament; front = lateral margin of the epiglottis and
                               the thyroid angle; back = arytenoid and corniculate cartilages; upper edge = the
                               aryepiglottic fold
  lateral thyrohyoid ligament (r, l)  tip of the superior horn of the thyroid -> end of the greater horn of the hyoid
                               (a round cord; Z-Anatomy's own lies above and behind both tips)
  thyro-epiglottic ligament    stalk (petiole) of the epiglottis -> inner surface of the thyroid angle, below the notch
  hyo-epiglottic ligament      anterior surface of the epiglottis -> upper border of the body of the hyoid
  cricotracheal ligament       lower border of the cricoid -> upper border of the first tracheal ring (all round)
  capsules of the cricothyroid and crico-arytenoid joints (r, l)  sleeves round the joint contacts
(Not built: the posterior crico-arytenoid ligament, whose arytenoid end the sources give differently: base vs
muscular process.)

Z-Anatomy names that do not match the structure (checked against the cartilages, 2026-12-18): its
"Quadrangular membrane.r/.l" lies between the upper border of the thyroid cartilage and the hyoid (it is the
thyrohyoid membrane) and its "Cricopharyngeal ligament.r/.l" runs from the cricoid arch to the vocal process and the
thyroid angle (it is the conus elasticus). tools/muscles/regions/vertebral_column_ligament.py maps them that way.

    /tmp/bvenv/bin/python tools/ligaments/larynx.py [in.blend out.blend]
Output: /tmp/lig/lx/larynx_built.npz (app coordinates, m); with blends, a copy holding the new objects.
"""
import os, sys
import numpy as np
import trimesh

MM = 0.001
CLEAR = 0.3


def load_parts():
    import bpy
    out = {}
    dg = bpy.context.evaluated_depsgraph_get()
    names = ['Thyroid cartilage', 'Cricoid cartilage', 'Arytenoid cartilage.r', 'Corniculate cartilage.r', 'Epiglottis',
             'Hyoid bone', 'Trachea', 'Cricopharyngeal ligament.r']
    for n in names:
        o = bpy.data.objects[n]
        e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
        v = np.array([tuple(o.matrix_world @ x.co) for x in m.vertices])
        f = np.array([tuple(t.vertices) for t in m.loop_triangles])
        e.to_mesh_clear()
        out[n] = trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]] / MM, f, process=True)   # app, mm
    return out


def frames(path):
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([1.0, 0, 0]) if abs(t[len(t) // 2][0]) < 0.9 else np.array([0, 1.0, 0])
    b = np.cross(t, ref); b /= np.linalg.norm(b, axis=1)[:, None]
    return t, np.cross(b, t), b


def tube(path, ra, rb, seg=12, up=None):
    t, n, b = frames(path)
    if up is not None:
        n = np.array([up - np.dot(up, ti) * ti for ti in t]); n /= np.linalg.norm(n, axis=1)[:, None]
        b = np.cross(t, n)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [p + np.outer(np.cos(ang), ni * ra) + np.outer(np.sin(ang), bi * rb) for p, ni, bi in zip(path, n, b)]
    v = np.vstack(rings + [path[:1], path[-1:]]); k = len(path); f = []
    for i in range(k - 1):
        for j in range(seg):
            a, c = i * seg + j, i * seg + (j + 1) % seg
            f += [[a, c, c + seg], [a, c + seg, a + seg]]
    s0, s1 = k * seg, k * seg + 1
    for j in range(seg):
        f += [[s0, (j + 1) % seg, j], [s1, (k - 1) * seg + j, (k - 1) * seg + (j + 1) % seg]]
    m = trimesh.Trimesh(v, np.array(f), process=True); m.fix_normals(); return m


def loft(rows, thick, closed=False):
    """a membrane through rows (nv, nu, 3), thick across; closed: the u direction wraps round"""
    rows = np.array(rows, float)
    if closed:
        rows = np.concatenate([rows, rows[:, :1]], axis=1)
    nv, nu = rows.shape[:2]
    du = np.gradient(rows, axis=1); dv = np.gradient(rows, axis=0)
    nrm = np.cross(du, dv); nrm /= np.linalg.norm(nrm, axis=2)[:, :, None]
    top, bot = rows + nrm * thick / 2, rows - nrm * thick / 2
    v = np.vstack([top.reshape(-1, 3), bot.reshape(-1, 3)]); N = nv * nu
    idx = lambda r, c: r * nu + c
    f = []
    for r in range(nv - 1):
        for c in range(nu - 1):
            a, b_, cc, d = idx(r, c), idx(r, c + 1), idx(r + 1, c + 1), idx(r + 1, c)
            f += [[a, b_, cc], [a, cc, d], [N + a, N + cc, N + b_], [N + a, N + d, N + cc]]
    if closed:
        for c in range(nu - 1):
            for r in (0, nv - 1):
                a, b_ = idx(r, c), idx(r, c + 1)
                f += [[a, N + a, N + b_], [a, N + b_, b_]]
        m = trimesh.Trimesh(v, np.array(f), process=False)
        m.merge_vertices(digits_vertex=6)
    else:
        rim = [idx(0, c) for c in range(nu)] + [idx(r, nu - 1) for r in range(1, nv)] + \
              [idx(nv - 1, c) for c in range(nu - 2, -1, -1)] + [idx(r, 0) for r in range(nv - 2, 0, -1)]
        for i in range(len(rim)):
            a, b_ = rim[i], rim[(i + 1) % len(rim)]
            f += [[a, N + a, N + b_], [a, N + b_, b_]]
        m = trimesh.Trimesh(v, np.array(f), process=True)
    m.fix_normals()
    return m


def nearest(mesh, p):
    return trimesh.proximity.closest_point(mesh, np.array([p], float))[0][0]


def clear(mesh, solids, ends=(), keep=1.2):
    """push vertices inside or too near a cartilage out along its surface normal, except near the ends"""
    v = mesh.vertices.copy(); free = np.ones(len(v), bool)
    for e in ends:
        free &= np.linalg.norm(v - e, axis=1) > keep
    for _ in range(3):
        for s in solids:
            cp, dist, tri = trimesh.proximity.closest_point(s, v)
            nrm = s.face_normals[tri]
            side = np.einsum('ij,ij->i', v - cp, nrm)
            bad = free & (side < CLEAR) & (dist < 4)
            v[bad] = cp[bad] + nrm[bad] * CLEAR * 1.5
    mesh.vertices = v
    return mesh


def resample(path, n):
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.array([np.interp(t, s, path[:, i]) for i in range(3)]).T


def contact_capsule(a, b, side_x, near_pt, n_hint, gap=0.5, pad=0.7, thick=0.45):
    """a sleeve round the joint where solid a meets solid b, near near_pt"""
    cp, dist, _ = trimesh.proximity.closest_point(b, a.vertices)
    pts = a.vertices[(dist < gap) & (np.linalg.norm(a.vertices - near_pt, axis=1) < 4.5)]
    c = pts.mean(0)
    n = np.asarray(n_hint, float); n /= np.linalg.norm(n)
    q = pts - c; q -= np.outer(q @ n, n)
    u, s, vt = np.linalg.svd(q, full_matrices=False)
    e1 = vt[0]; e2 = np.cross(n, e1)
    r1 = np.percentile(np.abs(q @ e1), 95) + pad; r2 = np.percentile(np.abs(q @ e2), 95) + pad
    ang = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    ring = lambda h, k: c + n * h + np.outer(np.cos(ang), e1 * r1 * k) + np.outer(np.sin(ang), e2 * r2 * k)
    rows = [ring(-1.4, 0.92), ring(-0.5, 1.0), ring(0.5, 1.0), ring(1.4, 0.92)]
    return loft(rows, thick, closed=True)


def build(P):
    T, C, A, K, E, H, TR, CONUS = (P[k] for k in ['Thyroid cartilage', 'Cricoid cartilage', 'Arytenoid cartilage.r',
                                                   'Corniculate cartilage.r', 'Epiglottis', 'Hyoid bone', 'Trachea',
                                                   'Cricopharyngeal ligament.r'])
    out = {}
    cart = [T, C, A, K, E]
    av = A.vertices
    vproc = av[np.argmax(av[:, 2])]                       # vocal process: the arytenoid's front tip
    # ---- vocal ligament: along the free upper edge of the conus, vocal process -> thyroid angle
    cv = CONUS.vertices
    top = cv[cv[:, 1] > cv[:, 1].max() - 1.2]
    zs = np.linspace(vproc[2] + 1.0, top[:, 2].max() - 0.5, 9)
    edge = np.array([top[np.abs(top[:, 2] - z) < 1.2].mean(0) for z in zs])
    t_voc = nearest(T, [-1.0, edge[len(edge) // 2][1] + 0.4, edge[-1][2] + 6])   # inner surface of the thyroid angle
    mid_e = edge[len(edge) // 2] + [0, 0.4, 0]
    voc = resample(np.array([vproc, (vproc + mid_e) / 2 + [0, 0.25, 0], mid_e, (mid_e + t_voc) / 2 + [0, 0.25, 0], t_voc]), 18)
    voc[:, 0] = np.minimum(voc[:, 0], -1.4)              # the two meet at the anterior commissure, not across it
    out['vocal'] = clear(tube(voc, 0.7, 1.0, up=np.array([0, 1.0, 0])), [T, C, A], ends=(vproc, t_voc))
    # ---- vestibular ligament: thyroid angle above the vocal ligament -> arytenoid above the vocal process
    t_ves = nearest(T, t_voc + [-0.6, 4.0, -1.0])
    a_ves = nearest(A, vproc + [-1.8, 3.6, -1.6])
    mid = (t_ves + a_ves) / 2 + [-1.6, 0.3, 0]          # bowed out: the vestibular folds lie lateral to the vocal folds
    ves = resample(np.array([a_ves, (a_ves + mid) / 2 + [-0.5, 0, 0], mid, (mid + t_ves) / 2 + [-0.5, 0, 0], t_ves]), 16)
    out['vestibular'] = clear(tube(ves, 0.7, 1.0, up=np.array([0, 1.0, 0])), [T, A], ends=(a_ves, t_ves))
    # ---- quadrangular membrane: vestibular ligament (lower edge) up to the aryepiglottic fold
    ev = E.vertices
    e_hi = ev[np.abs(ev[:, 1] - 1496.0) < 0.8]; e_hi = e_hi[np.argmin(e_hi[:, 0])]      # lateral margin, upper
    e_lo = ev[np.abs(ev[:, 1] - 1486.0) < 0.8]; e_lo = e_lo[np.argmin(e_lo[:, 0])]
    k_top = K.vertices[np.argmax(K.vertices[:, 1])]
    apex = av[np.argmax(av[:, 1])]
    lower = resample(ves, 12)[::-1]                        # front (thyroid) -> back (arytenoid)
    upper = resample(np.array([e_lo, e_hi, (e_hi + k_top) / 2 + [-1.5, -3.0, 0], k_top + [0, 0.2, 0.6]]), 12)
    rows = [lower + (upper - lower) * s for s in np.linspace(0, 1, 8)]
    rows = [r + np.outer(np.full(len(r), -1.0 * np.sin(np.pi * s)), [1, 0, 0]) for r, s in zip(rows, np.linspace(0, 1, 8))]
    out['quadrangular'] = clear(loft(rows, 0.5), [T, A, K, E], ends=tuple(lower[[0, -1]]) + (k_top, e_lo, e_hi), keep=1.0)
    # ---- thyro-epiglottic ligament (median): petiole -> thyroid angle below the notch
    pet = ev[np.argmin(ev[:, 1])] * [0, 1, 1]           # (on the midline)
    t_te = nearest(T, pet + [0, -1.2, 2.5])
    te_rows = [np.array([pet + [x, -0.2 + 1.2 * s, 0] + (t_te - pet) * s for x in np.linspace(-2.2, 2.2, 7)]) for s in np.linspace(0, 1, 5)]
    out['thyroepiglottic'] = clear(loft(te_rows, 0.8), [T, E], ends=(pet, t_te), keep=1.5)
    # ---- hyo-epiglottic ligament (median): front of the epiglottis -> upper border of the body of the hyoid
    lo, hi = [], []
    for x in np.linspace(-5.0, 5.0, 9):
        lo.append(nearest(E, [x, 1497.0, 32.0]))           # its anterior surface
        hi.append(nearest(H, [x, 1502.0, 31.5]))
    lo, hi = np.array(lo), np.array(hi)
    out['hyoepiglottic'] = clear(loft([lo + (hi - lo) * s for s in np.linspace(0, 1, 6)], 1.0), [E, H],
                                 ends=tuple(lo) + tuple(hi), keep=1.2)
    # ---- cricotracheal ligament: a collar over the junction of the cricoid and the trachea, all round
    ax = np.array([0, 0, 8.0])
    rows_lo, rows_hi = [], []
    tv, ccv = TR.vertices[TR.vertices[:, 1] > 1445], C.vertices
    for a in np.radians(np.arange(0, 360, 12)):
        d = np.array([np.cos(a), 0, np.sin(a)])
        def rim(v, top):
            rel = v - ax; ang = np.arctan2(rel[:, 2], rel[:, 0]); dd = np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi)
            s = v[dd < np.radians(9)]
            y = s[:, 1].max() if top else s[:, 1].min()
            ring = s[np.abs(s[:, 1] - y) < 2.0]
            r = np.max(np.hypot(ring[:, 0] - ax[0], ring[:, 2] - ax[2]))
            return y, r
        yt, rt = rim(tv, True); yc, rc = rim(ccv, False)
        rows_lo.append(ax + d * (rt + 0.35) + [0, yt - 1.3, 0])
        rows_hi.append(ax + d * (rc + 0.35) + [0, yc + 1.0, 0])
    rows_lo, rows_hi = np.array(rows_lo), np.array(rows_hi)
    out['cricotracheal'] = loft([rows_lo + (rows_hi - rows_lo) * s for s in np.linspace(0, 1, 4)], 0.4, closed=True)
    # ---- lateral thyrohyoid ligament: tip of the superior horn of the thyroid -> end of the greater horn of the hyoid
    # (Z-Anatomy's own lies 4 mm above and behind both tips, touching neither)
    tv, hv = T.vertices, H.vertices
    t_tip = tv[tv[:, 0] < 0][np.argmax(tv[tv[:, 0] < 0][:, 1])]
    h_end = hv[hv[:, 0] < 0][np.argmin(hv[hv[:, 0] < 0][:, 2])]
    lt = resample(np.array([t_tip, (t_tip + h_end) / 2 + [-0.4, 0, -0.6], h_end]), 12)
    out['lateral_thyrohyoid'] = clear(tube(lt, 1.1, 1.1), [T, H], ends=(t_tip, h_end), keep=1.8)
    # ---- joint capsules
    out['cricoarytenoid_capsule'] = contact_capsule(A, C, -1, np.array([-5.3, 1474.1, 5.8]), [0.15, 1.0, 0.1])
    out['cricothyroid_capsule'] = contact_capsule(T, C, -1, np.array([-11.0, 1468.0, 8.0]), [-1.0, 0.0, 0.0])
    return out


NAMES = {'lateral_thyrohyoid': 'Lateral thyrohyoid ligament (built)', 'vocal': 'Vocal ligament (built)', 'vestibular': 'Vestibular ligament (built)',
         'quadrangular': 'Quadrangular membrane (built)', 'cricoarytenoid_capsule': 'Crico-arytenoid joint capsule (built)', 'cricothyroid_capsule': 'Cricothyroid joint capsule (built)',
         'thyroepiglottic': 'Thyro-epiglottic ligament (built)', 'hyoepiglottic': 'Hyo-epiglottic ligament (built)',
         'cricotracheal': 'Cricotracheal ligament (built)'}
PAIRED = {'lateral_thyrohyoid', 'vocal', 'vestibular', 'quadrangular', 'cricoarytenoid_capsule', 'cricothyroid_capsule'}


def mirror(m):
    v = m.vertices.copy(); v[:, 0] *= -1
    r = trimesh.Trimesh(v, m.faces[:, ::-1].copy(), process=True); r.fix_normals(); return r


if __name__ == '__main__':
    import bpy
    src = sys.argv[1] if len(sys.argv) > 2 else '/tmp/za/Z-Anatomy/Startup.blend'
    bpy.ops.wm.open_mainfile(filepath=src)
    P = load_parts()
    built = build(P)
    objs = {}
    for k, m in built.items():
        if k in PAIRED:
            objs[NAMES[k] + '.r'] = m; objs[NAMES[k] + '.l'] = mirror(m)
        else:
            objs[NAMES[k]] = m
    os.makedirs('/tmp/lig/lx', exist_ok=True)
    np.savez('/tmp/lig/lx/larynx_built.npz', **{k + '|v': m.vertices * MM for k, m in objs.items()}, **{k + '|f': m.faces for k, m in objs.items()})
    for k, m in objs.items():
        print(k, len(m.faces), 'tris | watertight', m.is_watertight, '| bbox mm', np.round(m.bounds, 1).tolist())
    if len(sys.argv) > 2:
        col = bpy.data.collections.get('3: Joints') or bpy.context.scene.collection
        for k, m in objs.items():
            v = m.vertices * MM
            me = bpy.data.meshes.new(k); me.from_pydata(np.c_[v[:, 0], -v[:, 2], v[:, 1]].tolist(), [], m.faces.tolist()); me.update()
            ob = bpy.data.objects.new(k, me); col.objects.link(ob)
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
        print('saved', sys.argv[2])
