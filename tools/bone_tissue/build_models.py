# Bone tissue region (brief 09, release 1c-A, first part): builds models/bone_tissue/bone_tissue_{low,medium,full}.glb
# from code, nothing downloaded. Three pieces in one scene, every layer its own part (so it can be tapped):
#   1. a long bone cut open lengthwise (spec model 2; the spec's fallback "a drawn generic long bone built from code"):
#      joint cartilage, periosteum, compact bone, spongy bone with red marrow in its spaces, epiphyseal line,
#      endosteum, yellow marrow in the marrow cavity, nutrient foramen, canal and artery; brackets for the
#      shaft, the ends, the metaphyses and the marrow cavity.
#   2. a wedge of compact bone, enlarged (spec model 4): osteons, one pulled up like a telescope to show its
#      rings (concentric lamellae), central canals, perforating canals, interstitial and outer circumferential
#      lamellae, osteocytes in their lacunae, periosteum with Sharpey's fibres, endosteum, trabeculae.
#   3. a slice of the skull vault, a flat bone (spec model 3): outer table, diploe (red marrow in its spaces),
#      inner table, periosteum (pericranium).
# Run: python3 tools/bone_tissue/build_models.py   (needs numpy, shapely, mapbox_earcut). Deterministic (seeded).
# Writes the three files and tools/bone_tissue/models_report.json (triangles, bbox per part and level).
import json
import math
import os
import sys

import numpy as np
from shapely.affinity import rotate as s_rotate, translate as s_translate, scale as s_scale
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(__file__))
from geom import (Mesh, cut_face, ellipsoid, merge, prism, revolve, rot_x, rot_y, scale, translate, tube, write_glb)

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
LEVELS = {
    # turn segments, profile step (m), spongy hole spacing (m), hole sides, tube sides
    # tol: polygons simplified to this (m); inner: turn segments of parts hidden inside the bone
    'low': dict(nseg=16, inner=6, dy=0.005, hole=0.0085, hsides=7, tsides=5, ring=20, tol=0.0005),
    'medium': dict(nseg=24, inner=8, dy=0.0035, hole=0.007, hsides=8, tsides=6, ring=28, tol=0.0003),
    'full': dict(nseg=36, inner=10, dy=0.0025, hole=0.006, hsides=9, tsides=8, ring=36, tol=0.00018),
}

# ------------------------------------------------------------------ 1. long bone (y up, cut face in z = 0, facing +z)
L = 0.40          # length (m)
RS = 0.0135       # shaft radius
RE = 0.033        # end radius
H_END = 0.028     # dome height of each end
M_FLARE = 0.085   # flare from the end's widest point down to the shaft
T_SHAFT = 0.0055  # compact bone wall in the shaft
T_END = 0.0011    # thin shell of compact bone round the ends
PERI = 0.0009     # periosteum
CART = 0.0026     # joint cartilage
ENDO = 0.0007     # endosteum
LINE_D = H_END + 0.013   # the epiphyseal line: its distance from the bone's tip


def d_of(y):
    return min(y, L - y)


def r_out(y):
    d = d_of(y)
    if d <= 0:
        return 0.0
    if d < H_END:
        return RE * math.sqrt(max(0.0, 1 - ((H_END - d) / H_END) ** 2))
    if d < H_END + M_FLARE:
        s = (d - H_END) / M_FLARE
        return RS + (RE - RS) * (0.5 + 0.5 * math.cos(math.pi * s))
    return RS


def t_wall(y):
    d = d_of(y)
    a, b = H_END + 0.35 * M_FLARE, H_END + 0.95 * M_FLARE
    if d <= a:
        return T_END
    if d >= b:
        return T_SHAFT
    s = (d - a) / (b - a)
    s = s * s * (3 - 2 * s)
    return T_END + (T_SHAFT - T_END) * s


CAV_D = H_END + 0.62 * M_FLARE   # the marrow cavity starts here (from each tip)
CAV_ROUND = 0.03


def r_cav(y):
    d = d_of(y)
    if d <= CAV_D:
        return 0.0
    k = min(1.0, (d - CAV_D) / CAV_ROUND)
    return max(0.0, (r_out(y) - t_wall(y) - ENDO)) * math.sqrt(k)


def profile(fn, dy, y0=0.0, y1=L):
    ys = np.arange(y0, y1 + 1e-9, dy)
    if ys[-1] < y1:
        ys = np.append(ys, y1)
    # the domes need finer steps near the tips
    fine = np.concatenate([np.linspace(y0, y0 + H_END, 24), np.linspace(y1 - H_END, y1, 24)])
    ys = np.unique(np.concatenate([ys, fine]))
    pts = [(fn(y), y) for y in ys]
    return [(0.0, y0)] + pts + [(0.0, y1)]


def long_bone(lv, rng):
    dy = lv['dy']
    bone = Polygon(profile(r_out, dy)).buffer(0)
    inner = Polygon(profile(lambda y: max(0.0, r_out(y) - t_wall(y)), dy)).buffer(0)
    half = box(0, -0.05, 0.2, L + 0.05)                          # r >= 0
    ends = box(0, -0.05, 0.2, H_END * 0.86).union(box(0, L - H_END * 0.86, 0.2, L + 0.05))
    cav_pts = [(r_cav(y), y) for y in np.arange(CAV_D, L - CAV_D + 1e-9, dy / 2)]
    cavity = Polygon([(0, CAV_D)] + cav_pts + [(0, L - CAV_D)]).buffer(0)
    endo = cavity.buffer(ENDO, join_style=1).difference(cavity).intersection(inner)
    spongy_all = inner.difference(cavity.buffer(ENDO, join_style=1))
    # the epiphyseal line: a thin wavy plate across the spongy bone at each end
    lines = []
    for tip, sgn in ((0.0, 1), (L, -1)):
        xs = np.linspace(0, RE, 40)
        yc = [tip + sgn * (LINE_D + 0.0035 * (x / RE) ** 2 + 0.0006 * math.sin(x * 900)) for x in xs]
        band = LineString(list(zip(xs, yc))).buffer(0.0007, cap_style=2)
        lines.append(band)
    eline = unary_union(lines).intersection(inner)
    spongy = spongy_all.difference(eline.buffer(0.0002))
    compact = bone.difference(inner)
    cart = bone.buffer(CART, join_style=1).difference(bone).intersection(half).intersection(ends)
    peri = bone.buffer(PERI, join_style=1).difference(bone).intersection(half).difference(ends.buffer(0.0004))

    # nutrient canal: a slanted slot through the shaft wall on the right (x > 0) cut face, running up and in
    y_out, y_in = 0.215, 0.205
    canal_line = LineString([(RS + 0.0008, y_out), (RS - T_SHAFT - ENDO - 0.0003, y_in)])
    canal = canal_line.buffer(0.00075, cap_style=2)

    # spongy bone's spaces (red marrow): ellipses on a jittered grid, the struts between them are the trabeculae
    sp = lv['hole']
    holes = []
    keep_in = spongy.buffer(-0.0008)
    for y in np.arange(0.001, L, sp * 0.8):
        for x in np.arange(0.001 + (sp * 0.45 if int(y / sp / 0.8) % 2 else 0), RE, sp):
            jx, jy = rng.uniform(-0.3, 0.3, 2) * sp
            p = Point(x + jx, y + jy)
            if not keep_in.contains(p):
                continue
            rx, ry = rng.uniform(0.28, 0.42) * sp, rng.uniform(0.38, 0.62) * sp
            # struts run along the lines of force: up the shaft, fanning out under the joint surface
            d = d_of(p.y)
            lean = (p.x / RE) * (0.9 if d < H_END + 0.02 else 0.35) * (1 if p.y < L / 2 else -1)
            e = s_rotate(s_scale(Point(0, 0).buffer(1, quad_segs=max(2, lv['hsides'] // 4)), rx, ry), math.degrees(lean) + rng.uniform(-15, 15))
            holes.append(s_translate(e, p.x, p.y))
    holes = unary_union(holes).intersection(keep_in)
    spongy_face = spongy.difference(holes)
    DEPTH = 0.0016

    nseg, nin, tol = lv['nseg'], lv['inner'], lv['tol']
    S = lambda g: g.simplify(tol, preserve_topology=True)
    peri, cart, compact, endo, cavity, eline, spongy = map(S, (peri, cart, compact, endo, cavity, eline, spongy))
    parts = {}
    # periosteum and cartilage: turned skins
    parts['bc_periosteum'] = [revolve(peri, nseg=nseg)]
    parts['bc_articular_cartilage'] = [revolve(cart, nseg=nseg)]
    # compact bone: turned, with its cut faces made by hand (the right one has the canal's slot)
    comp = [revolve(compact, nseg=nseg, caps=False)]
    comp.append(prism(compact, -0.0002, 0.0, frame=np.diag([-1.0, 1, 1, 1]), walls=False))
    right = compact.difference(canal)
    comp.append(prism(right, -0.0002, 0.0, walls=False))
    # the slot's walls and floor
    comp.append(prism(canal.intersection(compact), -0.0015, 0.0, top=False))
    parts['bc_compact_bone'] = comp
    parts['bc_endosteum'] = [revolve(endo, nseg=nin)]
    parts['bc_yellow_marrow'] = [revolve(cavity.difference(canal), nseg=nin)]
    parts['bc_epiphyseal_line'] = [revolve(eline, nseg=nin)]
    # spongy bone: a slab at the cut face with the spaces open; its body behind is turned, no caps
    parts['bc_spongy_bone'] = [revolve(spongy, nseg=nin, caps=False), merge([prism(spongy_face, -DEPTH, 0.0, bottom=False), prism(spongy_face, -DEPTH, 0.0, bottom=False, frame=np.diag([-1.0, 1, 1, 1]))])]
    parts['bc_red_marrow'] = [merge([prism(holes, -DEPTH, -0.0005, bottom=False, walls=False), prism(holes, -DEPTH, -0.0005, bottom=False, walls=False, frame=np.diag([-1.0, 1, 1, 1]))])]

    # nutrient artery: from behind the bone, into the canal, then a branch up and one down the marrow cavity
    a0 = np.array([RS + 0.03, y_out + 0.02, -0.03])
    a1 = np.array([RS + 0.006, y_out + 0.002, -0.004])
    mouth = np.array([RS + 0.0008, y_out, -0.0006])
    inner_end = np.array([RS - T_SHAFT - ENDO - 0.0006, y_in, -0.0006])
    path = [a0, a0 * 0.6 + a1 * 0.4 + [0.004, 0, 0], a1, mouth, inner_end]
    path = _smooth(path, 24)
    art = [tube(path, 0.00065, lv['tsides'])]
    for sgn in (1, -1):
        pts = [inner_end]
        for k in range(1, 12):
            yy = y_in + sgn * k * 0.0075
            pts.append([max(0.0012, (RS - T_SHAFT - ENDO) * (0.75 - 0.35 * k / 11) + 0.0008 * math.sin(k * 1.7)), yy, 0.0001])
        art.append(tube(_smooth(pts, 30), np.linspace(0.00055, 0.00028, 30), lv['tsides']))
    parts['bc_nutrient_artery'] = art
    # the foramen: a small dark rim round the canal's mouth on the outer surface
    ring_c = np.array([RS + PERI + 0.0002, y_out, -0.0012])
    rim = []
    for k in range(lv['ring'] // 2 + 1):
        a = math.pi * k / (lv['ring'] // 2)
        rim.append(ring_c + [0, 0.0016 * math.cos(a), -0.0016 * math.sin(a) * 0.9 + 0.0012 * (1 - math.sin(a)) * 0])
    parts['bc_nutrient_foramen'] = [tube(rim, 0.00045, lv['tsides'])]

    # brackets: the zones of a long bone (left), the marrow cavity (right)
    bx = -(RE + 0.012)

    def bracket(y0, y1, x, tick):
        pts = [[x + tick, y0, 0.0], [x, y0, 0.0], [x, y1, 0.0], [x + tick, y1, 0.0]]
        fine = []
        for a, b in zip(pts[:-1], pts[1:]):
            for t in np.linspace(0, 1, 6)[:-1]:
                fine.append(np.array(a) * (1 - t) + np.array(b) * t)
        fine.append(np.array(pts[-1]))
        return tube(fine, 0.0014, lv['tsides'])

    g = 0.0025
    parts['bc_epiphysis'] = [bracket(0.0 + 0.002, LINE_D - g / 2, bx, 0.006), bracket(L - LINE_D + g / 2, L - 0.002, bx, 0.006)]
    parts['bc_metaphysis'] = [bracket(LINE_D + g / 2, H_END + M_FLARE - g / 2, bx, 0.006),
                              bracket(L - H_END - M_FLARE + g / 2, L - LINE_D - g / 2, bx, 0.006)]
    parts['bc_diaphysis'] = [bracket(H_END + M_FLARE + g / 2, L - H_END - M_FLARE - g / 2, bx, 0.006)]
    parts['bc_marrow_cavity'] = [bracket(CAV_D + 0.01, L - CAV_D - 0.01, RE + 0.016, -0.006)]
    return {k: merge(v) for k, v in parts.items()}


def _smooth(pts, n):
    # Catmull-Rom through the points, n samples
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


# ------------------------------------------------------------------ 2. compact bone wedge (enlarged)
# Local frame: x across the wall (outer surface, periosteum, at x = -W/2; the marrow side at +W/2), y along the
# bone (the top face is a cross-section: rings), z round the bone (the front face, z = +D/2, is a lengthwise cut).
BW, BH, BD = 0.10, 0.07, 0.06


def compact_block(lv, rng):
    ring = lv['ring']
    x0 = -BW / 2
    xb = [x0, x0 + 0.004, x0 + 0.013, 0.024, 0.0255, BW / 2]   # periosteum | outer circ. lamellae | osteons | endosteum | trabeculae
    z0, z1 = -BD / 2, BD / 2
    parts = {}
    circle = lambda cx, cz, r: Point(cx, cz).buffer(r, quad_segs=max(4, ring // 4))
    # osteons: a staggered grid, the front row cut in half by the front face
    rad = 0.0088
    centres = []
    row = 0
    for zc in np.arange(z1, z0 - 0.001, -0.0165):
        off = 0.0 if row % 2 == 0 else 0.0095
        for xc in np.arange(xb[2] + 0.0095 + off, xb[3] - 0.006, 0.019):
            centres.append((xc + rng.uniform(-0.0012, 0.0012), zc + (0 if row == 0 else rng.uniform(-0.0012, 0.0012)),
                            rad * rng.uniform(0.86, 1.06)))
        row += 1
    zone = box(xb[2], z0, xb[3], z1)
    # the telescope osteon: one near the top middle (not in the front row), pulled up
    tele_i = min(range(len(centres)), key=lambda i: abs(centres[i][0] - (-0.005)) + abs(centres[i][1] - (-0.002)) + (1 if abs(centres[i][1] - z1) < 1e-6 else 0))
    sections = []   # (shape in x-z, height top) per osteon, made into stepped rings
    canal_r = 0.0016
    oste, lam, canals, cells = [], [], [], []
    osteon_disks = []
    for i, (cx, cz, r) in enumerate(centres):
        disk = circle(cx, cz, r).intersection(zone)
        osteon_disks.append(disk)
        n_rings = 5
        radii = np.linspace(canal_r, r, n_rings + 1)
        tele = i == tele_i
        for k in range(n_rings):
            band = circle(cx, cz, radii[k + 1]).difference(circle(cx, cz, radii[k])).intersection(zone)
            if band.is_empty:
                continue
            # the rings' tops alternate a little in height, so each ring's edge reads as a line
            top = BH + (0.0007 if k % 2 else 0.0)
            if tele:
                top = BH + 0.004 + 0.0065 * (n_rings - 1 - k)   # the inner rings stand highest
            (lam if tele else oste).append(prism(band, 0.0, top, frame=_xz_frame(), smooth_deg=50))
        # the central canal's wall (a short dark lining, open at both ends)
        hgt = BH + (0.004 + 0.0065 * (n_rings - 1) if tele else 0.0)
        cw = circle(cx, cz, canal_r).difference(circle(cx, cz, canal_r * 0.72)).intersection(zone)
        canals.append(prism(cw, 0.0, hgt + 0.0002, frame=_xz_frame(), smooth_deg=50))
        # osteocytes: small flat cells between the rings on the top face
        for k in range(1, n_rings):
            for a in np.linspace(0, 2 * math.pi, 5 + k, endpoint=False) + rng.uniform(0, 1):
                rr = radii[k] + rng.uniform(-0.0002, 0.0002)
                px, pz = cx + rr * math.cos(a), cz + rr * math.sin(a)
                if not zone.buffer(-0.0006).contains(Point(px, pz)):
                    continue
                top = BH + (0.0007 if (k - 1) % 2 else 0.0)
                if tele:
                    continue
                cells.append(ellipsoid([px, top, pz], [0.0009, 0.00035, 0.00045], 6, 3,
                                       frame=rot_y(-a)))
    parts['bc_osteon'] = oste
    parts['bc_concentric_lamellae'] = lam
    parts['bc_central_canal'] = canals
    parts['bc_osteocyte'] = cells
    # interstitial lamellae: the bone between the osteons
    inter = zone.difference(unary_union(osteon_disks).buffer(0.00015))
    parts['bc_interstitial_lamellae'] = [prism(inter, 0.0, BH - 0.0003, frame=_xz_frame())]
    # outer circumferential lamellae: three bands under the periosteum, tops stepped
    oc = []
    edges = np.linspace(xb[1], xb[2], 4)
    for k in range(3):
        oc.append(prism(box(edges[k], z0, edges[k + 1], z1), 0.0, BH + (0.0007 if k % 2 else 0.0), frame=_xz_frame()))
    parts['bc_outer_circumferential_lamellae'] = oc
    # periosteum: outer fibrous layer, slightly taller, its edge pulled back a little at the top corner
    parts['bc_periosteum_blk'] = [prism(box(xb[0], z0, xb[1], z1), -0.001, BH + 0.0025, frame=_xz_frame())]
    parts['bc_endosteum_blk'] = [prism(box(xb[3], z0, xb[4], z1), 0.0, BH - 0.0006, frame=_xz_frame())]
    # trabeculae: the spongy bone on the marrow side, struts round large spaces
    tr = box(xb[4], z0, xb[5], z1)
    sp = []
    for zc in np.arange(z0 + 0.004, z1, 0.0085):
        for xc in np.arange(xb[4] + 0.005, xb[5] - 0.002, 0.0085):
            p = Point(xc + rng.uniform(-0.0015, 0.0015), zc + rng.uniform(-0.0015, 0.0015))
            e = s_rotate(s_scale(Point(0, 0).buffer(1, quad_segs=3), rng.uniform(0.0024, 0.0034), rng.uniform(0.0026, 0.004)), rng.uniform(0, 180))
            sp.append(s_translate(e, p.x, p.y))
    trab = tr.difference(unary_union(sp))
    parts['bc_trabecula'] = [prism(trab, 0.0, BH * 0.82, frame=_xz_frame())]
    # perforating canals: dark channels across the front face, from the periosteum to the central canals
    front_row = [c for c in centres if abs(c[1] - z1) < 1e-6]
    perf = []
    for yy in (BH * 0.33, BH * 0.7):
        xs = [xb[0] + 0.0015] + [c[0] for c in sorted(front_row)]
        for a, b in zip(xs[:-1], xs[1:]):
            perf.append(tube([[a, yy, z1], [(a + b) / 2, yy + 0.0012, z1], [b, yy, z1]], 0.0009, lv['tsides']))
    parts['bc_perforating_canal'] = perf
    # Sharpey's fibres: from the periosteum slanting into the outer lamellae
    sh = []
    for yy in np.linspace(0.008, BH - 0.01, 6):
        for zz in (z1 - 0.0005, z1 - 0.015, z1 - 0.03, z1 - 0.045):
            sh.append(tube([[xb[0] + 0.0015, yy, zz], [xb[1] + 0.004, yy - 0.0045, zz]], 0.00035, max(4, lv['tsides'] - 2)))
    parts['bc_sharpey_fibres'] = sh
    return {k: merge(v) for k, v in parts.items() if v}


def _xz_frame():
    # (u, v, w) = (x, z, y): the flat shape lies in x-z, the thickness runs up y
    m = np.zeros((4, 4))
    m[0, 0] = 1
    m[2, 1] = 1
    m[1, 2] = 1
    m[3, 3] = 1
    return m


# ------------------------------------------------------------------ 3. skull vault slice (a flat bone)
def vault_slice(lv, rng):
    R = 0.085            # curvature radius of the vault (outer surface)
    span = math.radians(44)
    T_OUT, T_DIP, T_IN, T_PER = 0.0019, 0.0036, 0.0016, 0.0007
    depth = 0.045
    n = lv['ring']

    def arc_band(r0, r1):
        a = np.linspace(math.pi / 2 - span / 2, math.pi / 2 + span / 2, n)
        outer = [(r1 * math.cos(t), r1 * math.sin(t)) for t in a]
        inner = [(r0 * math.cos(t), r0 * math.sin(t)) for t in a[::-1]]
        return Polygon(outer + inner)

    r_in0 = R - T_PER - T_OUT - T_DIP - T_IN
    inner_t = arc_band(r_in0, r_in0 + T_IN)
    dip = arc_band(r_in0 + T_IN, r_in0 + T_IN + T_DIP)
    outer_t = arc_band(r_in0 + T_IN + T_DIP, R - T_PER)
    per = arc_band(R - T_PER, R)
    # diploe's spaces on the cut face
    holes = []
    keep = dip.buffer(-0.00035)
    for t in np.linspace(math.pi / 2 - span / 2, math.pi / 2 + span / 2, int(span * R / 0.0024)):
        for k in range(2):
            rr = r_in0 + T_IN + T_DIP * (0.3 + 0.4 * k) + rng.uniform(-0.0004, 0.0004)
            tt = t + (0.012 if k else 0) + rng.uniform(-0.006, 0.006)
            p = Point(rr * math.cos(tt), rr * math.sin(tt))
            e = s_rotate(s_scale(Point(0, 0).buffer(1, quad_segs=2), rng.uniform(0.0006, 0.0009), rng.uniform(0.0004, 0.0007)), rng.uniform(0, 180))
            holes.append(s_translate(e, p.x, p.y))
    holes = unary_union(holes).intersection(keep)
    D = 0.0012
    parts = {
        'bc_inner_table': [prism(inner_t, -depth, 0.0)],
        'bc_outer_table': [prism(outer_t, -depth, 0.0)],
        'bc_periosteum_vault': [prism(per, -depth, 0.0005)],
        'bc_diploe': [prism(dip, -depth, -D, top=True), prism(dip.difference(holes), -D, 0.0)],
        'bc_red_marrow_vault': [prism(holes, -D, -0.0003, bottom=False, walls=False)],
    }
    return {k: merge(v) for k, v in parts.items()}


# ------------------------------------------------------------------ the scene
PLACE = {
    'bone': translate(0.0, 0.0, 0.0),
    'block': translate(0.165, 0.17, -0.01) @ rot_y(-0.35),
    'vault': translate(-0.135, 0.22, 0.0) @ scale(1.8) @ translate(0, -0.075, 0),
}
# parts shared between pieces: one tappable part each (its card is the same thing in both places)
JOIN = {'bc_periosteum_blk': 'bc_periosteum', 'bc_periosteum_vault': 'bc_periosteum', 'bc_endosteum_blk': 'bc_endosteum',
        'bc_red_marrow_vault': 'bc_red_marrow'}
PIECE_OF = {}


def build(level):
    lv = LEVELS[level]
    out = {}
    for piece, fn in (('bone', long_bone), ('block', compact_block), ('vault', vault_slice)):
        rng = np.random.default_rng({'bone': 7, 'block': 11, 'vault': 13}[piece])
        for pid, m in fn(lv, rng).items():
            m = m.transformed(PLACE[piece])
            key = JOIN.get(pid, pid)
            PIECE_OF.setdefault(key, set()).add(piece)
            out[key] = out[key].add(m) if key in out else m
    return out


ORDER = [
    # long bone, outside in
    'bc_articular_cartilage', 'bc_periosteum', 'bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_epiphyseal_line',
    'bc_endosteum', 'bc_yellow_marrow', 'bc_nutrient_foramen', 'bc_nutrient_artery',
    'bc_epiphysis', 'bc_metaphysis', 'bc_diaphysis', 'bc_marrow_cavity',
    # compact bone
    'bc_osteon', 'bc_concentric_lamellae', 'bc_central_canal', 'bc_perforating_canal', 'bc_osteocyte',
    'bc_interstitial_lamellae', 'bc_outer_circumferential_lamellae', 'bc_sharpey_fibres', 'bc_trabecula',
    # flat bone
    'bc_outer_table', 'bc_diploe', 'bc_inner_table',
]


def main():
    out_dir = os.path.join(ROOT, 'models', 'bone_tissue')
    os.makedirs(out_dir, exist_ok=True)
    report = {}
    for level in LEVELS:
        parts = build(level)
        missing = set(ORDER) ^ set(parts)
        assert not missing, missing
        rows = [(pid, parts[pid]) for pid in ORDER]
        path = os.path.join(out_dir, f'bone_tissue_{level}.glb')
        size = write_glb(path, rows, 'Made from code for this site (tools/bone_tissue). CC BY-SA 4.0.')
        report[level] = {'bytes': size, 'parts': {}}
        for pid, m in rows:
            report[level]['parts'][pid] = {'triangles': int(m.triangles), 'vertices': int(len(m.pos)),
                                           'bbox': {'min': [round(float(v), 6) for v in m.pos.min(0)], 'max': [round(float(v), 6) for v in m.pos.max(0)]},
                                           'pieces': sorted(PIECE_OF.get(pid, []))}
        report[level]['triangles'] = sum(p['triangles'] for p in report[level]['parts'].values())
        print(level, report[level]['triangles'], 'triangles', size, 'bytes')
    with open(os.path.join(os.path.dirname(__file__), 'models_report.json'), 'w') as f:
        json.dump(report, f, indent=1)


if __name__ == '__main__':
    main()
