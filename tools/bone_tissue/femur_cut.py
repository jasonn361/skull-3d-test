# Bone tissue region: the long bone is the app's own right femur (models/lower_limb/lower_limb_full.glb), cut open
# lengthwise in its coronal plane (owner, 2026-12-17: "Can we get more realistic models?"; the spec's own model 2).
# The plane holds the shaft's axis and the centre of the head, so the cut shows the head, neck, greater trochanter,
# shaft and both condyles as a textbook coronal section does. The back half is kept; the cut face looks forward (+z).
# Inside the cut outline the layers are drawn from the outline itself: compact bone thick in the shaft and thin round
# the ends, spongy bone as a network of struts (trabeculae, from a stretched Voronoi pattern so they run along the bone)
# with red marrow in its spaces, the marrow cavity with yellow marrow, endosteum, the epiphyseal lines of the head and
# of the lower end, periosteum and joint cartilage (on the head and the condyles) as skins over the outside.
import json
import math
import struct

import numpy as np
from shapely.ops import voronoi_diagram
from shapely.affinity import scale as s_scale, translate as s_translate
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from cut_face import DEEP, fitted, lined, marrow, on_the_bone, rims, strip, under, under_lining
from geom import Mesh, merge, prism, tube
from joint_surface import along_cut, cut_ring, joint_surface, sheet
from strut_groups import between, closing, end_struts, group, rungs, stop_at

# periosteum and endosteum are drawn thicker than real (real: about 0.1 mm; one cell layer) so they can be seen
PERI, ENDO = 0.00035, 0.0003

# The five groups of struts in the upper end, each as a few of its curves from one edge to the other: (x, y) in mm in the
# frame of the cut (x toward the head, y up from the lower end; UPPER_HEAD, in m, is the head's centre there). Traced after
# a coronal micro-CT section and the lines of load worked out for the same bone (Bishop et al., PeerJ 2018, figure 4), and
# after the five groups' descriptions in facts_research_3.json, "struts". Ward's triangle is the gap they leave.
UPPER_HEAD = (0.0372, 0.4318)
UPPER_GROUPS = {
    # from the inner wall below the head, dense, fanning out to the top of the head
    'principal compressive': [
        [(39.5, 410.6), (43.2, 418.3), (47.6, 427), (52.3, 435.6), (58, 444.6)],
        [(31, 404.3), (33.3, 415), (36, 427), (39, 440.5), (42.6, 455)],
        [(20.9, 391), (23.6, 403), (25.2, 418), (24.6, 434), (21.6, 450.3)]],
    # from the inner wall just below them, thin and wide apart, out to the notch and the greater trochanter
    'secondary compressive': [
        [(20, 389.6), (17.8, 398.5), (13.6, 407), (8, 415.5), (2.5, 422.3), (-1.5, 428)],
        [(17.6, 385.8), (14.7, 395), (9.5, 404), (2.3, 413), (-6.5, 422.3), (-15.5, 433.5)],
        [(15.2, 381.7), (11.5, 390.3), (5.5, 398.8), (-3, 407.3), (-13.5, 415), (-26.5, 422)],
        [(13.3, 377.2), (8.8, 385), (2, 392.5), (-7, 399.8), (-16.5, 406), (-26, 410.7)],
        [(12, 372), (6.5, 379), (-0.5, 385.5), (-8.5, 391.3), (-17.3, 396.6), (-27, 401.5)]],
    # from the outer wall below the greater trochanter, in an arch through the neck to the lower part of the head
    'principal tensile': [
        [(-25.4, 399.3), (-20.5, 408.5), (-12, 417.3), (-1, 423.4), (10.5, 428.6), (22, 435.6), (34.5, 439.3), (48, 435.8), (59.6, 427.6)],
        [(-22.5, 393.5), (-17.3, 403), (-9.5, 411), (0.5, 417), (11.8, 421.8), (23, 426.8), (34.5, 428.8), (45.5, 425.8), (55.5, 417)],
        [(-19.2, 387), (-14.3, 397), (-6.5, 405.3), (3, 411.3), (13, 415.4), (23.3, 418.6), (33, 419.6), (41.3, 416.8), (47, 410.5)]],
    # from the outer wall below those, in an arch to just past the middle of the bone
    'secondary tensile': [
        [(-18.7, 386), (-13, 394.5), (-5, 401.5), (4, 406), (14, 408.5)],
        [(-14.6, 380), (-9.5, 388), (-2, 394.8), (6, 399), (18, 401.5)],
        [(-10.7, 371.5), (-6.5, 379), (0, 385), (7, 388.5), (20.5, 390.5)]],
    # from the outer wall below the greater trochanter up along its outer side to its top
    'greater trochanter': [
        [(-26.8, 404), (-23, 410.5), (-22, 417), (-20, 424.5), (-17.5, 433.5)],
        [(-26.3, 401), (-20, 408.5), (-14.8, 415.5), (-11.5, 422), (-9.5, 430)]]}


def read_part(path, name):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    bin_ = b[20 + n + 8:]
    node = next(x for x in j['nodes'] if x.get('name') == name)
    prim = j['meshes'][node['mesh']]['primitives'][0]

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']]
        nc = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(bin_, dt, a['count'] * nc, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, nc)
    return acc(prim['attributes']['POSITION']).astype(float), acc(prim['indices']).reshape(-1, 3).astype(np.int64)


def section(P, I, axis, val):
    """The bone where the plane (axis, val) cuts it, in the two other axes. A hollow that crosses the plane is a hole in it."""
    sd = P[:, axis] - val
    oth = [k for k in range(3) if k != axis]
    cache, segs = {}, []

    def ep(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            a_, b_ = k
            u = sd[a_] / (sd[a_] - sd[b_])
            q = P[a_] + (P[b_] - P[a_]) * u
            cache[k] = (q[oth[0]], q[oth[1]])
        return cache[k]
    I = np.asarray(I)
    neg = sd[I] < 0
    for t in I[neg.any(1) & ~neg.all(1)]:        # only the triangles the level passes through
        pts = [ep(t[i], t[(i + 1) % 3]) for i in range(3) if (sd[t[i]] < 0) != (sd[t[(i + 1) % 3]] < 0)]
        if len(pts) == 2:
            segs.append(pts)
    if not segs:
        return None
    S = np.array(segs)

    def solid(g):                                # a line drawn from inside bone to far away crosses the surface an odd number of times
        q = g.representative_point()
        a, b = S[:, 0], S[:, 1]
        k = (a[:, 1] > q.y) != (b[:, 1] > q.y)
        a, b = a[k], b[k]
        return ((a[:, 0] + (q.y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])) > q.x).sum() % 2 == 1
    return unary_union([g for g in polygonize(unary_union(MultiLineString(segs))) if solid(g)])


def coronal_frame(P, I):
    # shaft axis from the centres of horizontal sections; the plane holds it and the head's centre
    C = []
    for yy in np.arange(P[:, 1].min() + 0.04, P[:, 1].max() - 0.06, 0.01):
        s = section(P, I, 1, yy)
        if s is not None and not s.is_empty:
            C.append((s.centroid.x, yy, s.centroid.y))
    C = np.array(C)
    org = C.mean(0)
    dax = np.linalg.svd(C - org)[2][0]
    dax = dax if dax[1] > 0 else -dax
    top = P[P[:, 1] > P[:, 1].max() - 0.025].mean(0)
    hv = top - (org + dax * ((top - org) @ dax))
    n = np.cross(dax, hv)
    n /= np.linalg.norm(n)
    if n[2] < 0:
        n = -n
    yax = dax - n * (dax @ n)
    yax /= np.linalg.norm(yax)
    xax = np.cross(yax, n)
    return np.vstack([xax, yax, n]), org


def vertex_normals(P, I):
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    vn = np.zeros_like(P)
    for k in range(3):
        np.add.at(vn, I[:, k], fn)
    return vn / (np.linalg.norm(vn, axis=1, keepdims=True) + 1e-15)


def clip_back(P, N, I, value=None):
    """Keeps the part of the surface with z <= 0. Returns (positions, normals, triangles, kept-triangle source ids), and
    the values given at the points (value) carried on to the new ones."""
    sd = P[:, 2]
    pos, nrm, tri, src = list(P), list(N), [], []
    val = None if value is None else list(value)
    cache = {}

    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            a_, b_ = k
            u = sd[a_] / (sd[a_] - sd[b_])
            q = P[a_] + (P[b_] - P[a_]) * u
            q[2] = 0.0
            nn = N[a_] + (N[b_] - N[a_]) * u
            pos.append(q)
            nrm.append(nn / (np.linalg.norm(nn) + 1e-15))
            if val is not None:
                val.append(val[a_] + (val[b_] - val[a_]) * u)
            cache[k] = len(pos) - 1
        return cache[k]
    for ti, t in enumerate(I):
        inside = [sd[v] <= 0 for v in t]
        if all(inside):
            tri.append(list(t))
            src.append(ti)
            continue
        if not any(inside):
            continue
        poly = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if inside[i]:
                poly.append(a)
            if inside[i] != inside[(i + 1) % 3]:
                poly.append(cut(a, b))
        for k in range(1, len(poly) - 1):
            tri.append([poly[0], poly[k], poly[k + 1]])
            src.append(ti)
    out = np.array(pos), np.array(nrm), np.array(tri), np.array(src)
    return out if val is None else out + (np.array(val),)


def skin(pos, nrm, tri, off):
    """A surface moved outward by off (one thickness, or one per point); on the cut (z = 0) it stays in the cut's plane, so
    that it meets the layer drawn on the cut face."""
    off = np.broadcast_to(np.asarray(off, float), (len(pos),))[:, None]
    flat = np.isclose(pos[:, 2], 0)[:, None]
    side = nrm * [1, 1, 0]
    side = side / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 0.3)
    return Mesh(np.where(flat, pos + side * off, pos + nrm * off), nrm, tri)


def smooth_outline(poly, r=0.0006):
    return poly.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)


def trabecular_holes(region, spacing, strut, stretch, rng, quad=1):
    """Spaces of spongy bone: Voronoi cells of jittered seeds (stretched along y so the struts run lengthwise),
    each cell shrunk by half a strut. Returns the union of the spaces inside region."""
    x0, y0, x1, y1 = region.bounds
    seeds = []
    sy = spacing * stretch
    for j, y in enumerate(np.arange(y0, y1 + sy, sy)):
        for x in np.arange(x0 + (spacing / 2 if j % 2 else 0), x1 + spacing, spacing):
            seeds.append((x + rng.uniform(-0.35, 0.35) * spacing, (y + rng.uniform(-0.35, 0.35) * sy) / stretch))
    vd = voronoi_diagram(MultiPoint(seeds), envelope=box(x0 - 0.01, y0 / stretch - 0.01, x1 + 0.01, y1 / stretch + 0.01))
    cells = []
    keep = region.buffer(-strut * 0.6)
    for c in vd.geoms:
        c = s_scale(c, 1.0, stretch, origin=(0, 0))
        h = c.buffer(-strut / 2, join_style=1, quad_segs=quad)
        if h.is_empty or h.area < (spacing * 0.25) ** 2:
            continue
        cells.append(h)
    return unary_union(cells).intersection(keep)


def meshes(region, levels, spacing, strut, stretch, rng):
    """The struts of a network that fills the given levels of a region: [(from, to)], m. Only whole meshes are drawn, so that
    it ends in the outline of the last ones, not in a line across the bone."""
    over = spacing * stretch * 1.5
    zone = region.intersection(unary_union([box(-1, a - over, 1, b + over) for a, b in levels]))
    if zone.is_empty:
        return Polygon()
    holes = trabecular_holes(zone, spacing, strut, stretch, rng)
    holes = [g for g in getattr(holes, 'geoms', [holes]) if any(a < g.centroid.y < b for a, b in levels)]
    return unary_union([g.buffer(strut, join_style=1, quad_segs=1) for g in holes]).difference(unary_union(holes))


def femur_cut(lv, rng, glb_path, half='back'):
    """half 'back': the posterior half, its cut face seen from the front. half 'front': the anterior half turned
    round (180 degrees about the bone's long axis), so its cut face faces the viewer too: the two halves lie side by
    side like an opened book. The front half is worked out mirrored (so the same rules for medial and lateral hold)
    and mirrored back at the end; it has no nutrient foramen (that is on the back) and no brackets."""
    front = half == 'front'
    P0, I = read_part(glb_path, 'femur_r')
    R, org = coronal_frame(P0, I)
    P = (P0 - org) @ R.T
    if front:
        P[:, 2] *= -1
        I = I[:, [0, 2, 1]]
    P[:, 1] -= P[:, 1].min()          # the lower end at y = 0
    N = vertex_normals(P, I)
    L = P[:, 1].max()

    cut = section(P, I, 2, 0.0)
    cut = max(cut.geoms, key=lambda g: g.area) if hasattr(cut, 'geoms') else cut
    outline = smooth_outline(cut).simplify(lv['tol'] * 0.6)

    # the head: a ball fitted to the innermost part of the upper end, then to every point that lies on it (the greater
    # trochanter reaches almost as high, so the bone's top alone would pull the ball toward it)
    def ball(q):
        A = np.c_[2 * q, np.ones(len(q))]
        sol = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]
        return sol[:3], math.sqrt(sol[3] + sol[:3] @ sol[:3])
    top = P[P[:, 1] > L - 0.045]
    hc, hr = ball(top[top[:, 0] > top[:, 0].max() - 0.03])
    for _ in range(12):
        hc, hr = ball(P[(np.abs(np.linalg.norm(P - hc, axis=1) - hr) < 0.0015) & (P[:, 1] > L - 0.06)])
    assert 0.021 < hr < 0.027, hr
    # the neck's axis, from the middle of the neck where it is narrowest to the head's centre (2D, in the cut plane)
    best = None
    for a in np.radians(np.arange(25, 66, 1)):
        d_, q_ = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        for t in np.arange(1.0, 1.5, 0.05) * hr:
            m_ = hc[:2] - d_ * t
            seg = outline.intersection(LineString([m_ - q_ * 0.04, m_ + q_ * 0.04]))
            seg = max(seg.geoms, key=lambda g: g.length) if hasattr(seg, 'geoms') else seg
            off = abs((np.array(seg.centroid.coords[0]) - hc[:2]) @ q_)
            if best is None or seg.length + 3 * off < best[0]:
                best = (seg.length + 3 * off, d_)
    neck_dir = best[1]
    perp = np.array([-neck_dir[1], neck_dir[0]])
    nd3 = np.array([neck_dir[0], neck_dir[1], 0.0])
    # fovea capitis: the pit on the head's inner side, where the bone lies deeper than the ball; bare of cartilage (the
    # ligament of the head attaches there)
    v_ = P - hc
    d_ = np.linalg.norm(v_, axis=1)
    pit = (d_ < 0.95 * hr) & (v_[:, 0] > 0.75 * d_)
    fov = (v_[pit] / d_[pit][:, None] * (0.97 - d_[pit] / hr)[:, None]).sum(0)
    fov /= np.linalg.norm(fov)

    def smooth(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
        return t * t * (3 - 2 * t)

    # joint cartilage on the head (none in the fovea) and the condyles: the joint surfaces the model's source marks, as
    # thick as measured (hip 1.4 mm, femoral condyles 2.1 mm on average: facts_research_3.json), rounded off at their edges
    P, N, I, inside, on = joint_surface(glb_path, 'femur_r').cut(P, N, P0, I, lv['seam'])
    ct = sheet(inside, np.where(P[:, 1] > L / 2, 0.0014, 0.0021), PERI)
    pos, nrm, tri, src, ctp = clip_back(P, N, I, ct)
    art_t = on[src]
    parts = {}
    parts['bc_compact_bone'] = [skin(pos, nrm, tri, 0.0)]
    # the fovea has no periosteum either (the ligament of the head attaches there)
    c_ = pos[tri].mean(1) - hc
    r_ = np.linalg.norm(c_, axis=1)
    fov_t = ~art_t & (r_ < hr + 0.004) & (c_ @ fov > math.cos(0.42) * r_)
    parts['bc_periosteum'] = [skin(pos, nrm, tri[~art_t & ~fov_t], PERI)]
    parts['bc_articular_cartilage'] = [skin(pos, nrm, tri[art_t], ctp)]

    # 2D layers on the cut face
    dense = LineString(np.array(outline.exterior.coords)).segmentize(0.0006)
    cart_ring, covered = cut_ring(outline, *along_cut(pos, tri, art_t, ctp), PERI)
    peri_ring = outline.buffer(PERI, join_style=1).difference(covered)

    # wall (compact bone) thickness round the cut outline
    y_s0, y_s1 = 0.19 * L, 0.81 * L       # the shaft: above the condyles' flare, up to the lesser trochanter
    def wall_t(q):
        x, y = q
        v = np.array([x - hc[0], y - hc[1]])
        medial = x > 0.006
        t_mid = 0.0070 if medial else 0.0065
        if y < y_s0:
            return 0.0007 + (t_mid - 0.0007) * smooth(0.06 * L, y_s0 + 0.03 * L, y)
        if y <= y_s1:
            return t_mid * (1 - 0.15 * smooth(0.55 * L, y_s1, y) * (0 if medial else 1))
        # above the shaft: the medial wall stays thick up the lower side of the neck (calcar); the lateral wall
        # thins into the greater trochanter; the upper side of the neck and the trochanter's top are thin
        below_axis = (neck_dir[0] * v[1] - neck_dir[1] * v[0]) < 0
        if below_axis and medial:
            t = 0.0045 + (0.0060 - 0.0045) * (1 - smooth(y_s1, 0.86 * L, y))
        else:
            t = 0.0010 + (t_mid * 0.85 - 0.0010) * (1 - smooth(y_s1, 0.86 * L, y))
        # a thin shell over the whole head
        k = smooth(-0.75, -0.30, (v @ neck_dir) / hr) if np.linalg.norm(v) < hr * 1.25 else 0.0
        return t + (0.0007 - t) * k
    inn = []
    for q in np.array(dense.coords)[:-1]:
        nrm2 = _plane_normal(outline, q)
        inn.append(q - nrm2[:2] * wall_t(q))
    inner = Polygon(inn).buffer(0)
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    for z in (-DEEP, DEEP):              # (where the bone's back or front surface comes that near, the cut runs in its wall)
        inner = inner.intersection(section(P, I, 2, z))
    inner = smooth_outline(inner.intersection(outline.buffer(-0.0006)), 0.0008)
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    compact_face = outline.difference(inner)

    # where the marrow cavity lies: the shaft's canal, its ends ragged where the spongy bone of the metaphyses begins (its
    # outline comes from the spongy bone's last whole meshes: cut_face.py, marrow)
    xb = outline.bounds
    top_edge = [(x, y_s1 + 0.004 * math.sin(x * 420) + 0.002 * math.sin(x * 1300)) for x in np.linspace(xb[0], xb[2], 30)]
    bot_edge = [(x, y_s0 + 0.004 * math.sin(x * 380 + 1) + 0.002 * math.sin(x * 1100)) for x in np.linspace(xb[2], xb[0], 30)]
    canal = inner.intersection(Polygon(list(bot_edge[::-1]) + list(top_edge[::-1])).buffer(0))

    # epiphyseal lines (adult scars of the growth plates), drawn about 0.8 mm wide. Their places come from published
    # scans and X-rays (facts_research_3.json):
    # head: through the middle of the head, not across the neck: from the upper head-neck junction up and in, highest in
    # the head's inner half, then down to its lower edge. Points measured on two CT scans of just closed plates, in
    # parts of the head's radius from its centre: (across the neck, upper side to lower side; along the neck).
    HEAD_LINE = [(-0.90, -0.76), (-0.77, -0.50), (-0.64, -0.26), (-0.50, -0.11), (-0.20, 0.01), (0.05, 0.15), (0.30, 0.31),
                 (0.52, 0.355), (0.75, 0.24), (0.93, 0.0), (1.04, -0.22)]
    hc2 = np.array([hc[0], hc[1]])
    pts_head = _spline(np.array([hc2 + hr * (-perp * u + neck_dir * a) for u, a in HEAD_LINE]), 60)
    line_head = LineString(pts_head).buffer(0.0004, cap_style=2)
    # greater trochanter: from the notch between trochanter and neck steeply down, then out to the lateral wall about
    # 24 mm below the trochanter's top
    tops = []
    for x in np.linspace(xb[0] + 0.012, hc[0] - 0.02, 40):
        col = outline.intersection(LineString([(x, 0.80 * L), (x, L + 0.01)]))
        if not col.is_empty:
            tops.append((x, col.bounds[3]))
    notch = min(tops, key=lambda t: t[1]) if tops else (xb[0] + 0.02, 0.92 * L)
    y_tr = max(y for x, y in tops if x <= notch[0]) if tops else 0.94 * L        # the trochanter's top in this cut
    row = outline.intersection(box(-1, y_tr - 0.0245, hc[0] - 0.02, y_tr - 0.0235)).bounds
    xl_tr = row[0]
    pts_tr = _spline(np.array([(notch[0] + 0.001, notch[1] + 0.001), (notch[0] - 0.003, notch[1] - 0.007),
                               (notch[0] * 0.6 + xl_tr * 0.4, y_tr - 0.0175), (xl_tr * 0.7 + notch[0] * 0.3, y_tr - 0.0210),
                               (xl_tr - 0.001, y_tr - 0.0245)]), 40)
    line_tr = LineString(pts_tr).buffer(0.0004, cap_style=2)
    # lower end: highest at both sides (the medial end at the adductor tubercle), a valley over each condyle and a small
    # peak between them, about 18 mm above the notch between the condyles
    low = outline.intersection(box(-1, 0.030, 1, 0.044)).bounds
    pts_low = [(low[0] + (low[2] - low[0]) * u, y) for u, y in
               ((-0.05, 0.0425), (0.02, 0.0405), (0.12, 0.0365), (0.25, 0.0345), (0.40, 0.0360), (0.50, 0.0370), (0.60, 0.0357),
                (0.75, 0.0335), (0.88, 0.0365), (0.98, 0.0415), (1.05, 0.0440))]
    y_d = 0.036
    xc_d = (xb[0] + xb[2]) / 2
    line_low = LineString(_spline(np.array(pts_low), 70)).buffer(0.0004, cap_style=2)
    eline = unary_union([line_head, line_tr, line_low]).intersection(inner)
    room = inner.difference(eline)

    # trabeculae: the five groups of the upper end (UPPER_GROUPS), with a sparse network where no group runs, and the struts
    # of the lower end. They are drawn about 3 times thicker and further apart than real (real: about
    # 0.2 mm thick, 0.6-0.8 mm apart) so they can be seen.
    sp = lv['trab_sp']
    st = lv['trab_st']
    assert np.allclose(hc[:2], UPPER_HEAD, atol=0.001), hc          # (the groups were traced on this bone's own cut)
    guides = {k: np.array(g) / 1000 for k, g in UPPER_GROUPS.items()}
    gap = 2.5 * st
    comp = group(guides['principal compressive'], sp, gap)
    comp2 = group(guides['secondary compressive'], 2.5 * sp, gap, beside=comp)
    tens = group(guides['principal tensile'], 1.25 * sp, gap)
    tens2 = stop_at(group(guides['secondary tensile'], 1.7 * sp, gap, beside=tens), comp2[0])
    troch = group(guides['greater trochanter'], 1.6 * sp, gap, beside=tens)
    upper = [(comp, 1.9), (comp2, 2.6), (tens, 2.0), (tens2, 2.4), (troch, 2.4)]
    curves = [c for g, _ in upper for c in g]
    ties = []
    for g, every in upper:
        ties += rungs(g, [c for h, _ in upper if h is not g for c in h] + ties, room, every * sp, every * 1.2 * sp, rng)
    grouped = unary_union([between(g) for g, _ in upper])
    # lower end: struts that begin square to the joint surface and run into each other on the way up to the shaft's canal
    past = max(0.02 * L, sp * 2.6) + 0.006
    lower = end_struts(inner, y_s0 + past, -1, past, cart_ring, sp, rng)
    ties += rungs(lower, [], room, sp * 2.4, sp * 4, rng)
    ties = [LineString(c).buffer(st * 0.4, cap_style=2) for c in ties]
    struts = unary_union([LineString(c).buffer(st / 2, quad_segs=1) for c in curves + lower] + ties)
    # upper end: a sparse network of thinner struts where no group runs
    net = meshes(room, [(y_s1 - 0.03 * L, L + 0.1)], sp * 2.6, st * 0.7, 1.0, rng).difference(grouped)
    struts = unary_union([struts, net])
    struts = unary_union([struts] + closing(room, struts, canal, [(y_s0 - 0.006 - st, y_s0 - past)], st, rng))
    cavity, spaces = marrow(room, struts, canal, st)
    core, lining, rest = lined(cavity, ENDO, st)
    spaces = unary_union([spaces, rest])

    # marrow in the spaces (adult): red in the neck and between the trochanters (proximal metaphysis);
    # yellow (fatty) in the head (epiphysis), the greater trochanter (apophysis), the shaft and the whole lower end.
    far = lambda u, a: tuple(hc2 + hr * (-perp * u + neck_dir * a))
    head_side = Polygon([tuple(q) for q in pts_head] + [far(2.0, -0.6), far(2.0, 2.5), far(-1.2, 2.5), far(-1.6, -0.7)]).buffer(0)
    tr_side = Polygon([tuple(q) for q in pts_tr] + [(xb[0] - 0.02, y_tr - 0.0245), (xb[0] - 0.02, L + 0.02), (notch[0] + 0.001, L + 0.02)]).buffer(0)
    red_zone = box(-1, 0.70 * L, 1, L + 0.1).difference(head_side).difference(tr_side)
    tol = lv['tol'] * 0.5
    drawn = fitted({'line': eline, 'wall': compact_face, 'core': core, 'lining': lining, 'spaces': spaces,
                    'struts': room.difference(unary_union([core, lining, spaces]))}, min(tol, st * 0.3))
    fill = under(drawn['spaces'], room, drawn['core'], tol * 1.2)
    face = drawn['wall']
    cart_rim, peri_rim = rims(face, (cart_ring, peri_ring), (strip(pos, parts['bc_articular_cartilage'][0].pos, tri[art_t]),
                                                             strip(pos, parts['bc_periosteum'][0].pos, tri[~art_t & ~fov_t])), tol)
    for k, layers in on_the_bone(face, cut, cart_rim, peri_rim).items():
        parts[k] += layers
    parts['bc_spongy_bone'] = [prism(drawn['struts'], -DEEP, 0.0)]
    parts['bc_red_marrow'] = [prism(fill.intersection(red_zone), -DEEP, -0.0006, bottom=False, walls=False)]
    parts['bc_endosteum'] = [prism(drawn['lining'], -DEEP, 0.0)]
    parts['bc_yellow_marrow'] = [prism(under_lining(drawn['core'], face, drawn['spaces']), -DEEP, -0.0002, bottom=False, walls=False),
                                 prism(fill.difference(red_zone), -DEEP, -0.0006, bottom=False, walls=False)]
    parts['bc_epiphyseal_line'] = [prism(drawn['line'], -DEEP, 0.0)]

    if front:
        out = {k: merge(vv) for k, vv in parts.items()}
        cx = (outline.bounds[0] + outline.bounds[2]) / 2
        for k, m in out.items():
            pos_ = m.pos.copy()
            pos_[:, 0] = -(pos_[:, 0] - cx)
            nrm_ = m.nrm.copy()
            nrm_[:, 0] *= -1
            out[k] = Mesh(pos_, nrm_, m.tri[:, [0, 2, 1]])
        return out

    # nutrient foramen on the back of the shaft (linea aspera), a little above the middle; the artery comes
    # from behind, runs up through the wall and splits in the marrow cavity into a branch up and one down
    y_f = 0.60 * L
    back = [(i, p) for i, p in enumerate(pos) if abs(p[1] - y_f) < 0.01 and p[2] < -0.005]
    i_f = min(back, key=lambda ip: ip[1][2])[0]
    f, fn = pos[i_f], nrm[i_f]
    u = np.cross(fn, [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(fn, u)
    ring = [f + fn * (PERI + 0.0003) + (u * math.cos(a) + v * math.sin(a) * 1.3) * 0.0008 for a in np.linspace(0, 2 * math.pi, lv['ring'] // 2)]
    ring.append(ring[0])
    parts['bc_nutrient_foramen'] = [tube(ring, 0.0003, lv['tsides'], caps=False)]
    cav_x = core.intersection(box(-1, y_f + 0.012, 1, y_f + 0.0125)).centroid.x
    entry = np.array([cav_x, y_f + 0.012, 0.0004])
    path = [f + fn * 0.03 + [0, -0.02, 0], f + fn * 0.012 + [0, -0.004, 0], f, f + (entry - f) * 0.5, entry]
    art = [tube(_spline(path, 28), 0.0008, lv['tsides'])]
    # In the marrow cavity the artery splits into an ascending and a descending branch. They run lengthwise near
    # the middle of the cavity (only gently curved), give off small side branches to the inner surface of the
    # wall all along, and near the ends of the shaft (metaphyses) break up into fine end branches.
    cb = cavity.bounds
    Z = 0.0004
    def row_at(yy):
        r = core.intersection(box(-1, yy, 1, yy + 0.0005))
        return None if r.is_empty else r.bounds
    for sgn in (1, -1):
        pts = [entry] + [np.array([x + 0.0007 * math.sin(k * 0.9 + sgn), yy, Z])
                         for k, (x, yy) in enumerate(middle_way(core, inner, entry[1], cb[3] - 0.004 if sgn > 0 else cb[1] + 0.004), 1)]
        if len(pts) < 3:
            continue
        trunk = _spline(pts, 40)
        art.append(tube(trunk, np.linspace(0.00062, 0.00034, len(trunk)), lv['tsides']))
        # side branches to the wall (endosteal surface), alternating left and right, slanting the way blood flows
        for j, i in enumerate(range(5, len(trunk) - 4, 4)):
            p0 = trunk[i]
            rb = row_at(p0[1])
            if rb is None:
                continue
            side = rb[0] + 0.0004 if j % 2 == 0 else rb[2] - 0.0004
            p2 = np.array([side, p0[1] + sgn * 0.0035, Z])
            p1 = (p0 + p2) / 2 + [0, sgn * 0.0006, 0]
            art.append(tube(_spline([p0, p1, p2], 10), np.linspace(0.00026, 0.00016, 10), max(4, lv['tsides'] - 2)))
        # end branches fanning into the metaphysis
        tip = trunk[-1]
        for dx in (-0.0045, 0.0, 0.0045):
            p2 = tip + [dx, sgn * 0.009, 0]
            p1 = tip + [dx * 0.4, sgn * 0.004, 0]
            art.append(tube(_spline([tip, p1, p2], 10), np.linspace(0.0003, 0.00015, 10), max(4, lv['tsides'] - 2)))
    parts['bc_nutrient_artery'] = art

    # brackets beside the bone: the zones (lateral side) and the marrow cavity (medial side)
    xl = outline.bounds[0] - 0.012
    xm = outline.bounds[2] + 0.012
    y_head_line = LineString(pts_head).intersection(inner).bounds[1]                # the lowest point of the head's epiphysis, at its lower edge
    def bracket(y0, y1, x, tick):
        pts = [[x + tick, y0, 0.0], [x, y0, 0.0], [x, y1, 0.0], [x + tick, y1, 0.0]]
        fine = []
        for a, b in zip(pts[:-1], pts[1:]):
            for t in np.linspace(0, 1, 6)[:-1]:
                fine.append(np.array(a) * (1 - t) + np.array(b) * t)
        fine.append(np.array(pts[-1]))
        return tube(fine, 0.0014, lv['tsides'])
    g = 0.0025
    parts['bc_epiphysis'] = [bracket(0.002, y_d - g / 2, xl, 0.006), bracket(y_head_line + g / 2, L - 0.002, xm, -0.006)]
    parts['bc_metaphysis'] = [bracket(y_d + g / 2, y_s0 - g / 2, xl, 0.006), bracket(y_s1 + g / 2, y_tr - 0.0245 - g / 2, xl, 0.006)]
    parts['bc_diaphysis'] = [bracket(y_s0 + g / 2, y_s1 - g / 2, xl, 0.006)]
    parts['bc_marrow_cavity'] = [bracket(cb[1] + 0.004, cb[3] - 0.004, xm, -0.006)]
    out = {k: merge(vv) for k, vv in parts.items()}
    # centre the bone on x = 0
    cx = (outline.bounds[0] + outline.bounds[2]) / 2
    for m in out.values():
        m.pos[:, 0] -= cx
    return out


def middle_way(cavity, walls, y0, y1, step=0.006):
    """The way of the artery along a marrow cavity from the level y0 toward y1: midway between the bone's walls, as far as
    that lies in the cavity (this ends unevenly between the struts, so its own middle swings there)."""
    out, n = [], max(3, int(abs(y1 - y0) / step))
    for y in np.linspace(y0, y1, n + 1)[1:]:
        r = walls.intersection(box(-1, y, 1, y + 0.0005)).bounds
        if not cavity.contains(Point((r[0] + r[2]) / 2, y).buffer(0.0003)):
            break
        out.append(((r[0] + r[2]) / 2, y))
    return out


def _plane_normal(poly, q, h=0.0008):
    # outward normal of a polygon's boundary at point q (2D, returned as 3D with z = 0)
    b = poly.exterior
    d = b.project(Point(q))
    a, c = np.array(b.interpolate(max(0, d - h)).coords[0]), np.array(b.interpolate(min(b.length, d + h)).coords[0])
    t = c - a
    n = np.array([t[1], -t[0]])
    n /= np.linalg.norm(n) + 1e-15
    if poly.contains(Point(q[0] + n[0] * 0.0003, q[1] + n[1] * 0.0003)):
        n = -n
    return np.array([n[0], n[1], 0.0])


def _spline(pts, n):
    p = np.asarray(pts, float)
    p = np.vstack([p[0] * 2 - p[1], p, p[-1] * 2 - p[-2]])
    out = []
    seg = len(p) - 3
    for i in range(n):
        u = i / (n - 1) * seg
        k = min(int(u), seg - 1)
        t = u - k
        p0, p1, p2, p3 = p[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)
