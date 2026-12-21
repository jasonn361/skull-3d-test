"""Ribcage ligaments Z-Anatomy does not have (thread "Add ligaments to the whole body", 2026-12-19), built on
Z-Anatomy's own sternum, costal cartilages, ribs and vertebrae from the textbook descriptions (Kenhub "Sternocostal
joints", "Costovertebral joints"; Wikipedia; Elsevier Complete Anatomy; TeachMeAnatomy "The thoracic spine"):

  radiate sternocostal ligaments  thin fans from the front and back of the sternal end of costal cartilages 2-7 onto
                                  the front and back of the sternum (one part a side, joints 2-7)
  sternal membrane                the fibrous layer the anterior fans weave on the front of the sternum (unpaired)
  costoxiphoid ligaments          from the front and back of the 7th costal cartilage to the front and back of the
                                  xiphoid process
  superior costotransverse        from the upper border (crest) of the neck of ribs 2-12 up to the lower border of
                                  the transverse process of the vertebra above
  lateral costotransverse         from the tip of the transverse process of T1-T10 to the non-articular part of the
                                  tubercle of its own rib
  lumbocostal ligament            from the lower border of the 12th rib near its neck to the tip of the transverse
                                  process of L1

Sheets on the sternum and cartilages are laid by casting straight front-to-back (or back-to-front) onto the bones
and sitting CLEAR in front of the first surface hit; bands are flattened tubes between two points on the bones,
pushed clear of the bones along their nearest surface normal except near their ends. Both sides use their own
side's Z-Anatomy bones (.r, .l). The intra-articular sternocostal ligament (inside the 2nd joint) is left out:
Z-Anatomy's cartilage meets the sternum with no joint space to hold it.

    /tmp/bvenv/bin/python tools/ligaments/thorax.py in.blend out.blend
"""
import sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MM = 0.001
CLEAR = 0.4 * MM
NUM = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth']
STERNUM = ['Manubrium of sternum', 'Body of sternum']


def cap(s):
    return s[0].upper() + s[1:]


def rib(k, s):
    return f'{cap(NUM[k - 1])} rib.{s}'


def cart(k, s):
    return f'Costal cartilage of {NUM[k - 1]} rib.{s}'


class Mesh:
    def __init__(self, name, dg):
        o = bpy.data.objects[name]
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        self.v = np.array([tuple(ev.matrix_world @ x.co) for x in me.vertices])
        f = [list(p.vertices) for p in me.polygons]
        self.bvh = BVHTree.FromPolygons([Vector(x) for x in self.v], f)
        ev.to_mesh_clear()

    def nearest(self, p):
        loc, nrm, _, d = self.bvh.find_nearest(Vector(p))
        return np.array(loc), np.array(nrm), d


def cast(meshes, origin, d, far=0.4):
    best = None
    for m in meshes:
        loc, _, _, dist = m.bvh.ray_cast(Vector(origin), Vector(d), far)
        if loc is not None and (best is None or dist < best[1]):
            best = (np.array(loc), dist)
    return best


def sheet_mesh(grid, thick):
    nv, nu = grid.shape[:2]
    du = np.gradient(grid, axis=1); dv = np.gradient(grid, axis=0)
    nrm = np.cross(du, dv); nrm /= np.maximum(np.linalg.norm(nrm, axis=2)[:, :, None], 1e-12)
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


def decal(rows, meshes, d, thick, smooth=3):
    """rows: (nv, nu, 3) points; each is cast along d (from 6 cm before it) onto the first surface of meshes and set
    CLEAR + thick/2 before it; misses take the mean of their neighbours"""
    g = np.array(rows, float)
    d = np.array(d, float); d /= np.linalg.norm(d)
    hit = np.zeros(g.shape[:2], bool)
    for r in range(g.shape[0]):
        for c in range(g.shape[1]):
            h = cast(meshes, g[r, c] - d * 0.06, d)
            if h is not None:
                g[r, c] = h[0] - d * (CLEAR + thick / 2); hit[r, c] = True
    for _ in range(4):
        for r in range(g.shape[0]):
            for c in range(g.shape[1]):
                if not hit[r, c]:
                    nb = [g[rr, cc] for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                          if 0 <= rr < g.shape[0] and 0 <= cc < g.shape[1] and hit[rr, cc]]
                    if nb:
                        g[r, c] = np.mean(nb, axis=0); hit[r, c] = True
    # smooth along d only a little (keeps it on the bone, takes facet steps out)
    for _ in range(smooth):
        P = np.pad(g, ((1, 1), (1, 1), (0, 0)), mode='edge')
        S = 0.5 * g + 0.125 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
        # never let smoothing pull a point back into the bone: keep the larger offset along -d
        g = np.where((np.einsum('ijk,k->ij', S - g, -d) > 0)[:, :, None], S, g)
    return g, int(hit.sum()), g.shape[0] * g.shape[1]


def band(p0, p1, width, thick, avoid, n=14, seg=12, up=None):
    path = np.array([p0 + (p1 - p0) * t for t in np.linspace(0, 1, n)])
    need = thick / 2 + CLEAR
    for _ in range(4):
        for i in range(2, n - 2):
            for m in avoid:
                loc, nrm, _ = m.nearest(path[i])
                if np.dot(path[i] - loc, nrm) < need:
                    path[i] = loc + nrm * need * 1.3
        path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([0, 0, 1.0]) if up is None else np.array(up, float)
    w = np.cross(t, ref)
    w /= np.maximum(np.linalg.norm(w, axis=1)[:, None], 1e-12)
    h = np.cross(w, t)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [p + np.outer(np.cos(ang), wi * width / 2) + np.outer(np.sin(ang), hi * thick / 2) for p, wi, hi in zip(path, w, h)]
    v = np.vstack(rings + [path[:1], path[-1:]])
    f = []
    for i in range(n - 1):
        for j in range(seg):
            a, c = i * seg + j, i * seg + (j + 1) % seg
            f += [[a, c, c + seg], [a, c + seg, a + seg]]
    s0, s1 = n * seg, n * seg + 1
    for j in range(seg):
        f += [[s0, (j + 1) % seg, j], [s1, (n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg]]
    return v, f


def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(v); F += [[i + o for i in x] for x in f]; o += len(v)
    return np.vstack(V), F


def add(name, vf, coll):
    v, f = vf
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(x) for x in v], [], f)
    me.update()
    coll.objects.link(bpy.data.objects.new(name, me))


def joint_end(c, ster):
    """the cartilage's sternal end: its points within 2.5 mm of the sternum (else the 20 nearest)"""
    d = np.array([ster_d(ster, p) for p in c.v])
    J = c.v[d < 2.5 * MM]
    if len(J) < 6:
        J = c.v[np.argsort(d)[:20]]
    return J


def ster_d(ster, p):
    return min(m.nearest(p)[2] for m in ster)


def fan(c, J, ster, front, side_sign, near_w=7 * MM, far_w=9 * MM, nv=7, nu=9):
    """a radiate fan across one sternocostal joint, cast from the front (front=True) or from the back"""
    j = J.mean(0)
    hz = max(J[:, 2].max() - J[:, 2].min(), 6 * MM)
    lat = np.array([side_sign, 0, 0.0])                     # towards the cartilage
    d = np.array([0, 1.0, 0]) if front else np.array([0, -1.0, 0])
    rows = []
    for a in np.linspace(-1, 1, nv):
        row = []
        for b in np.linspace(0, 1, nu):
            x = j + lat * (near_w - b * (near_w + far_w))   # from on the cartilage (b = 0) onto the sternum (b = 1)
            half = hz * (0.45 + 0.55 * b)                   # narrow on the cartilage, fanning out on the sternum
            p = x + np.array([0, 0, a * half])
            p[1] = -0.3 if front else 0.05                  # (cast start is reset in decal)
            row.append(p)
        rows.append(row)
    rows = np.array(rows)
    # start each cast from just outside the chest wall on the right side of the sternum
    if front:
        rows[..., 1] = j[1] - 0.02
    else:
        rows[..., 1] = j[1] + 0.03
    return decal(rows + d * 0.06, [c] + ster, d, 1.0 * MM)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    dg = bpy.context.evaluated_depsgraph_get()
    coll = bpy.data.collections.get('3: Joints') or bpy.context.scene.collection
    M = {}
    def m(n):
        if n not in M:
            M[n] = Mesh(n, dg)
        return M[n]
    ster = [m(n) for n in STERNUM]
    xi = m('Xiphoid process')
    V = lambda k, lum=False: m(('Vertebra L' if lum else 'Vertebra T') + str(k))
    report = []
    for s, sg in (('r', -1), ('l', 1)):
        # ---- radiate sternocostal ligaments, joints 2-7, front and back
        parts = []
        for k in range(2, 8):
            c = m(cart(k, s))
            J = joint_end(c, ster)
            for front in (True, False):
                g, h, n = fan(c, J, ster, front, sg)
                parts.append(sheet_mesh(g, 1.0 * MM))
                report.append((f'radiate sternocostal {k}{s} {"front" if front else "back"}', f'{h}/{n} hit'))
        add(f'Radiate sternocostal ligaments (built).{s}', merge(parts), coll)
        # ---- costoxiphoid: 7th cartilage's lower sternal end -> xiphoid, front and back
        c7 = m(cart(7, s))
        tgt = xi.v[xi.v[:, 2] > np.percentile(xi.v[:, 2], 40)]
        x_mid = tgt.mean(0)
        dist = np.linalg.norm(c7.v - x_mid, axis=1)
        a = c7.v[np.argsort(dist)[:25]].mean(0)                 # the cartilage's end nearest the xiphoid
        parts = []
        for front in (True, False):
            d = np.array([0, 1.0, 0]) if front else np.array([0, -1.0, 0])
            rows = []
            for t in np.linspace(-1, 1, 5):
                row = []
                for b in np.linspace(0, 1, 8):
                    p = a + (np.array([x_mid[0] - sg * 3 * MM, 0, x_mid[2] - 2 * MM]) - a) * b
                    p = p + np.array([0, 0, t * (3.5 + 1.5 * b) * MM])
                    p[1] = (a[1] - 0.02) if front else (a[1] + 0.03)
                    row.append(p)
                rows.append(row)
            g, h, n = decal(np.array(rows) + d * 0.06, [c7, xi, ster[1]], d, 1.0 * MM)
            parts.append(sheet_mesh(g, 1.0 * MM))
            report.append((f'costoxiphoid {s} {"front" if front else "back"}', f'{h}/{n} hit'))
        add(f'Costoxiphoid ligaments (built).{s}', merge(parts), coll)
        # ---- costotransverse bands
        sup, latl = [], []
        for k in range(1, 13):
            R = m(rib(k, s))
            v = R.v
            ax = np.abs(v[:, 0])
            near = v[ax < ax.min() + 0.03]                       # the rib's last 3 cm towards the spine
            back = near[np.argsort(-near[:, 1])]
            head = v[ax < ax.min() + 5 * MM].mean(0)
            neck = v[(ax > ax.min() + 8 * MM) & (ax < ax.min() + 16 * MM)]
            if len(neck) < 4:
                continue
            nt = neck[neck[:, 2] > np.percentile(neck[:, 2], 85)].mean(0)   # upper border (crest) of the neck
            nb = neck[neck[:, 2] < np.percentile(neck[:, 2], 15)].mean(0)   # lower border
            if k >= 2:
                Va = V(k - 1)
                vs = Va.v[np.sign(Va.v[:, 0]) == sg]
                tipa = vs[np.argsort(-np.abs(vs[:, 0]))[:6]].mean(0)          # tip of the process above
                w = vs[(np.abs(vs[:, 0]) > abs(tipa[0]) - 12 * MM) & (np.abs(vs[:, 0]) < abs(tipa[0]) - 3 * MM) &
                       (vs[:, 1] > tipa[1] - 10 * MM)]
                if len(w):
                    tb = w[np.argsort(w[:, 2])[:8]].mean(0)                    # lower border of the process above
                    sup.append(band(nt, tb, 8 * MM, 2.0 * MM, [R, Va, V(k)], up=[0, 1, 0]))
                    report.append((f'superior costotransverse {k}{s}', f'{np.linalg.norm(tb - nt) / MM:.1f} mm', (nt / MM).round(0), (tb / MM).round(0)))
            if k <= 10:
                Vk = V(k)
                vs = Vk.v[np.sign(Vk.v[:, 0]) == sg]
                tip = vs[np.argsort(-np.abs(vs[:, 0]))[:6]].mean(0)            # tip of the transverse process
                rb = v[(np.linalg.norm(v - tip, axis=1) < 16 * MM) & (np.abs(v[:, 0]) > abs(tip[0]) + 2 * MM)]
                if len(rb):
                    tub = rb[np.argsort(-rb[:, 1])[:8]].mean(0)               # the rough back of the tubercle
                    if np.linalg.norm(tub - tip) > 3 * MM:
                        latl.append(band(tip, tub, 7 * MM, 2.0 * MM, [R, Vk], up=[0, 0, 1]))
                        report.append((f'lateral costotransverse {k}{s}', f'{np.linalg.norm(tub - tip) / MM:.1f} mm', (tip / MM).round(0), (tub / MM).round(0)))
            if k == 12:
                L1 = V(1, lum=True)
                w = L1.v[np.sign(L1.v[:, 0]) == sg]
                tip = w[np.argsort(-np.abs(w[:, 0]))[:6]].mean(0)
                add(f'Lumbocostal ligament (built).{s}', band(nb, tip, 10 * MM, 2.5 * MM, [R, L1, V(12)], up=[0, 1, 0]), coll)
                report.append((f'lumbocostal {s}', f'{np.linalg.norm(tip - nb) / MM:.1f} mm'))
        add(f'Superior costotransverse ligaments (built).{s}', merge(sup), coll)
        add(f'Lateral costotransverse ligaments (built).{s}', merge(latl), coll)
    # ---- sternal membrane: the front of the manubrium and body, inside the costal notches
    rows = []
    top = ster[0].v[:, 2].max() - 4 * MM
    bot = ster[1].v[:, 2].min() + 4 * MM
    for z in np.linspace(top, bot, 18):
        sv = np.vstack([s_.v for s_ in ster])
        sl = sv[np.abs(sv[:, 2] - z) < 3 * MM]
        half = (sl[:, 0].max() - sl[:, 0].min()) / 2 - 5 * MM if len(sl) else 8 * MM
        cx = sl[:, 0].mean() if len(sl) else 0.0
        y0 = sl[:, 1].min() - 0.02 if len(sl) else -0.2
        rows.append([np.array([cx + u * max(half, 4 * MM), y0, z]) for u in np.linspace(-1, 1, 9)])
    g, h, n = decal(np.array(rows) + np.array([0, 0.06, 0]), ster, [0, 1.0, 0], 0.8 * MM)
    add('Sternal membrane (built)', sheet_mesh(g, 0.8 * MM), coll)
    report.append(('sternal membrane', f'{h}/{n} hit'))
    for r in report:
        print('  ', *r)
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
    print('saved', sys.argv[2])
