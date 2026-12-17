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

from geom import Mesh, merge, prism, tube

PERI, CART, ENDO = 0.0009, 0.0028, 0.0007
T_SHAFT, T_END = 0.0058, 0.0012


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
    for t in I:
        pts = [ep(t[i], t[(i + 1) % 3]) for i in range(3) if (sd[t[i]] < 0) != (sd[t[(i + 1) % 3]] < 0)]
        if len(pts) == 2:
            segs.append(pts)
    return unary_union(list(polygonize(unary_union(MultiLineString(segs))))) if segs else None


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


def clip_back(P, N, I):
    """Keeps the part of the surface with z <= 0. Returns (positions, normals, triangles, kept-triangle source ids)."""
    sd = P[:, 2]
    pos, nrm, tri, src = list(P), list(N), [], []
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
    return np.array(pos), np.array(nrm), np.array(tri), np.array(src)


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


def femur_cut(lv, rng, glb_path):
    P0, I = read_part(glb_path, 'femur_r')
    R, org = coronal_frame(P0, I)
    P = (P0 - org) @ R.T
    P[:, 1] -= P[:, 1].min()          # the lower end at y = 0
    N = vertex_normals(P, I)
    L = P[:, 1].max()

    outline = section(P, I, 2, 0.0)
    outline = max(outline.geoms, key=lambda g: g.area) if hasattr(outline, 'geoms') else outline
    outline = smooth_outline(outline).simplify(lv['tol'] * 0.6)

    # the head: a sphere fitted to the top of the bone
    top = P[P[:, 1] > L - 0.03]
    A = np.c_[2 * top, np.ones(len(top))]
    sol = np.linalg.lstsq(A, (top ** 2).sum(1), rcond=None)[0]
    hc = sol[:3]
    hr = math.sqrt(sol[3] + hc @ hc)
    # joint surfaces: the head, and the lower end where the surface faces down or back (the condyles)
    def articular(p, n):
        if np.linalg.norm(p - hc) < hr + 0.003 and p[1] > hc[1] - hr * 0.55:
            return True
        return p[1] < 0.042 and (n[1] < -0.35 or n[2] < -0.55) and abs(n[0]) < 0.75
    art_v = np.array([articular(p, n) for p, n in zip(P, N)])

    pos, nrm, tri, src = clip_back(P, N, I)
    art_t = art_v[I[src]].sum(1) >= 2
    surf = lambda sel, off: Mesh(np.where(np.isclose(pos[:, 2], 0)[:, None], pos + nrm * off * np.array([1, 1, 0]), pos + nrm * off), nrm, tri[sel])
    parts = {}
    parts['bc_compact_bone'] = [surf(np.ones(len(tri), bool), 0.0)]
    parts['bc_periosteum'] = [surf(~art_t, PERI)]
    parts['bc_articular_cartilage'] = [surf(art_t, CART)]

    # 2D layers on the cut face
    xs = np.array(outline.exterior.coords)
    art_pts = [Point(p[0], p[1]) for p, a in zip(P, art_v) if a and abs(p[2]) < 0.006]
    art_zone = unary_union([p.buffer(0.005) for p in art_pts]) if art_pts else Polygon()
    ring_out = outline.buffer(PERI, join_style=1).difference(outline)
    cart_ring = outline.buffer(CART, join_style=1).difference(outline).intersection(art_zone)
    peri_ring = ring_out.difference(art_zone.buffer(0.0005))

    # where the shaft is: below the lesser trochanter, above the condyles (fractions of the length)
    y_s0, y_s1 = 0.20 * L, 0.70 * L
    bands = []
    for k in range(24):
        ya, yb = L * k / 24, L * (k + 1) / 24
        ym = (ya + yb) / 2
        if ym < y_s0:
            s = max(0.0, (ym - 0.08 * L) / (y_s0 - 0.08 * L))
        elif ym > y_s1:
            s = max(0.0, 1 - (ym - y_s1) / (0.80 * L - y_s1))
        else:
            s = 1.0
        s = s * s * (3 - 2 * s)
        t = T_END + (T_SHAFT - T_END) * s
        bands.append(outline.buffer(-t, join_style=1).intersection(box(-1, ya - 1e-4, 1, yb + 1e-4)))
    inner = smooth_outline(unary_union(bands), 0.0015)
    compact_face = outline.difference(inner)
    cav_box = box(-1, y_s0 + 0.01, 1, y_s1 - 0.01)
    cavity = outline.buffer(-T_SHAFT - ENDO, join_style=1).intersection(cav_box)
    cavity = cavity.buffer(-0.004, join_style=1).buffer(0.004, join_style=1)
    cavity = max(cavity.geoms, key=lambda g: g.area) if hasattr(cavity, 'geoms') else cavity
    endo = cavity.buffer(ENDO, join_style=1).difference(cavity).intersection(inner)

    # epiphyseal lines: across the base of the head (square to the neck) and across the lower end
    neck_dir = np.array([hc[0], hc[1]]) - np.array(inner.intersection(box(-1, L - 0.11, 1, L - 0.06)).centroid.coords[0])
    neck_dir /= np.linalg.norm(neck_dir)
    perp = np.array([-neck_dir[1], neck_dir[0]])
    base = np.array([hc[0], hc[1]]) - neck_dir * hr * 0.55
    pts = [base + perp * u + neck_dir * 0.0015 * math.sin(u * 700) for u in np.linspace(-hr * 1.3, hr * 1.3, 40)]
    line_head = LineString(pts).buffer(0.0007, cap_style=2)
    y_d = 0.034
    xb = outline.bounds
    pts = [(x, y_d + 0.002 * math.sin((x - xb[0]) * 160) + 0.0008 * math.sin(x * 900)) for x in np.linspace(xb[0], xb[2], 50)]
    line_low = LineString(pts).buffer(0.0007, cap_style=2)
    eline = unary_union([line_head, line_low]).intersection(inner)
    spongy = inner.difference(cavity.buffer(ENDO, join_style=1)).difference(eline.buffer(0.0002))

    holes = trabecular_holes(spongy, lv['trab'], lv['strut'], 1.9, rng)
    spongy_face = spongy.difference(holes)
    D = 0.0018
    S = lambda g: g.simplify(lv['tol'] * 0.5, preserve_topology=True)
    parts['bc_periosteum'].append(prism(S(peri_ring), -D, 0.0))
    parts['bc_articular_cartilage'].append(prism(S(cart_ring), -D, 0.0))
    parts['bc_compact_bone'].append(prism(S(compact_face), -D, 0.0))
    parts['bc_spongy_bone'] = [prism(S(spongy_face), -D, 0.0, bottom=False)]
    parts['bc_red_marrow'] = [prism(holes, -D, -0.0006, bottom=False, walls=False)]
    parts['bc_endosteum'] = [prism(S(endo), -D, 0.0)]
    parts['bc_yellow_marrow'] = [prism(S(cavity), -D, -0.0002)]
    parts['bc_epiphyseal_line'] = [prism(S(eline), -D, 0.0)]

    # nutrient foramen on the back of the shaft (linea aspera), a little above the middle; the artery comes
    # from behind, runs up through the wall and splits in the marrow cavity into a branch up and one down
    y_f = 0.55 * L
    back = [(i, p) for i, p in enumerate(pos) if abs(p[1] - y_f) < 0.01 and p[2] < -0.005]
    i_f = min(back, key=lambda ip: ip[1][2])[0]
    f, fn = pos[i_f], nrm[i_f]
    u = np.cross(fn, [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(fn, u)
    ring = [f + fn * (PERI + 0.0003) + (u * math.cos(a) + v * math.sin(a) * 1.4) * 0.0014 for a in np.linspace(0, 2 * math.pi, lv['ring'] // 2)]
    ring.append(ring[0])
    parts['bc_nutrient_foramen'] = [tube(ring, 0.00045, lv['tsides'], caps=False)]
    cav_x = cavity.intersection(box(-1, y_f + 0.012, 1, y_f + 0.0125)).centroid.x
    entry = np.array([cav_x, y_f + 0.012, 0.0004])
    path = [f + fn * 0.03 + [0, -0.02, 0], f + fn * 0.012 + [0, -0.004, 0], f, f + (entry - f) * 0.5, entry]
    art = [tube(_spline(path, 28), 0.0008, lv['tsides'])]
    cb = cavity.bounds
    for sgn in (1, -1):
        pts = [entry]
        for k in range(1, 13):
            yy = entry[1] + sgn * k * 0.0085
            if not (cb[1] + 0.006 < yy < cb[3] - 0.006):
                break
            row = cavity.intersection(box(-1, yy, 1, yy + 0.0005))
            if row.is_empty:
                break
            rx = row.centroid.x + 0.0025 * math.sin(k * 1.3 + sgn)
            pts.append([rx, yy, 0.0004])
        if len(pts) > 2:
            art.append(tube(_spline(pts, 30), np.linspace(0.0006, 0.0003, 30), lv['tsides']))
    parts['bc_nutrient_artery'] = art

    # brackets beside the bone: the zones (lateral side) and the marrow cavity (medial side)
    xl = outline.bounds[0] - 0.012
    xm = outline.bounds[2] + 0.012
    y_head_line = max(c[1] for c in line_head.exterior.coords) if not line_head.is_empty else L - 0.05
    y_head_line = base[1]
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
    parts['bc_metaphysis'] = [bracket(y_d + g / 2, y_s0 - g / 2, xl, 0.006), bracket(y_s1 + g / 2, L - 0.075, xl, 0.006)]
    parts['bc_diaphysis'] = [bracket(y_s0 + g / 2, y_s1 - g / 2, xl, 0.006)]
    parts['bc_marrow_cavity'] = [bracket(cb[1] + 0.004, cb[3] - 0.004, xm, -0.006)]
    out = {k: merge(vv) for k, vv in parts.items()}
    # centre the bone on x = 0
    cx = (outline.bounds[0] + outline.bounds[2]) / 2
    for m in out.values():
        m.pos[:, 0] -= cx
    return out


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
