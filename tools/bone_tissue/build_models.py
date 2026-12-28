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
# Run: python3 tools/bone_tissue/build_models.py   (needs numpy, shapely, mapbox_earcut; node with meshoptimizer for
# pack.mjs, which packs each file to about a fifth: npm i --prefix /tmp/gt meshoptimizer). Deterministic (seeded).
# Writes the three files and tools/bone_tissue/models_report.json (triangles, bbox per part and level).
import json
import math
import os
import subprocess
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')          # four regions are built at once: numpy must not split each further
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from shapely.affinity import rotate as s_rotate, translate as s_translate, scale as s_scale
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(__file__))
from atlas_cut import TIMES, atlas_view
from femur_cut import femur_cut, trabecular_holes
from long_cut import SPECS, long_bone_cut, ray_cut
from parietal_cut import BLOCK_K, parietal_block, parietal_cut
from patella_cut import patella_view
from sacrum_cut import sacrum_view
from spine_cut import COLUMN, disc_box, layout, spine_view
from bone_cut import MADE as BONES, View, view as bone_view
import wrist_cut, foot_cut, skull_cut  # noqa: F401, E401 (add the views of the wrist, of the foot and of the skull to bone_cut.MADE)
from rib_cut import RIBS, pieces as rib_pieces, rib, rib_view
from thorax_cut import CARTILAGE, PIECES as STERNUM_PIECES, STERNUM, TIMES as THORAX_TIMES, sternum_view
from tooth_cut import CUTS as TEETH, tooth_view
from limb_cut import DETAIL as LIMB_DETAIL, TIMES as LIMB_TIMES, VIEWS as LIMBS, limb_view, order as limb_order, spots as limb_spots, cuts as limb_cuts, pale as limb_pale, marks as limb_marks, heads as limb_heads, areas as limb_areas
from geom import (Mesh, cut_face, ellipsoid, merge, prism, revolve, rot_x, rot_y, rot_z, scale, translate, tube, write_glb)

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
LEVELS = {
    # turn segments, profile step (m), spongy hole spacing (m), hole sides, tube sides
    # tol: polygons simplified to this (m); inner: turn segments of parts hidden inside the bone
    # round: the small bones' facets longer than this are split and rounded (m, at their drawn size)
    # seam: the longest side of a triangle across the border of the joint cartilage (m, at the drawn size)
    # trab, strut: spongy bone's spaces (Voronoi seed spacing) and strut width, m
    'low': dict(nseg=16, inner=6, dy=0.005, hole=0.0085, hsides=7, tsides=5, ring=20, tol=0.0005, round=0.012, seam=0.005, trab=0.0058, strut=0.0019, trab_sp=0.0036, trab_st=0.0008, lamellae=6, canaliculi=False, cell=(4, 2)),
    'medium': dict(nseg=24, inner=8, dy=0.0035, hole=0.007, hsides=8, tsides=6, ring=28, tol=0.0003, round=0.009, seam=0.0035, trab=0.0048, strut=0.0016, trab_sp=0.0031, trab_st=0.0007, lamellae=8, canaliculi=False, cell=(5, 3)),
    'full': dict(nseg=36, inner=10, dy=0.0025, hole=0.006, hsides=9, tsides=8, ring=36, tol=0.00018, round=0.006, seam=0.0025, trab=0.0040, strut=0.0014, trab_sp=0.0027, trab_st=0.0006, lamellae=11, canaliculi=True, cell=(6, 3)),
}
# the spine's views (spine_cut.py): h: the vertebrae's facets longer than this are split and rounded (m); seam and tol as
# above; sp, st: distance and width of the struts of the spongy bone (m, in a lumbar vertebra)
LEVELS['low']['spine'] = dict(tsides=4, h=0.0075, seam=0.0034, tol=0.00025, sp=0.0021, st=0.0005)
LEVELS['medium']['spine'] = dict(tsides=5, h=0.0045, seam=0.0020, tol=0.00016, sp=0.0017, st=0.00042)
LEVELS['full']['spine'] = dict(tsides=6, h=0.0030, seam=0.0012, tol=0.0001, sp=0.0014, st=0.00036)
# the kneecap's view (patella_cut.py), as in the spine's
LEVELS['low']['patella'] = dict(tsides=4, h=0.0040, seam=0.0024, tol=0.0002, sp=0.0016, st=0.00046)
LEVELS['medium']['patella'] = dict(tsides=5, h=0.0024, seam=0.0016, tol=0.00013, sp=0.0013, st=0.0004)
LEVELS['full']['patella'] = dict(tsides=6, h=0.0014, seam=0.0010, tol=0.00008, sp=0.0011, st=0.00034)
# the views of the chest's bones (thorax_cut.py), as in the spine's; astray: how far a surface may go astray where triangles are
# left out (m)
LEVELS['low']['thorax'] = dict(tsides=4, h=0.0075, astray=0.0002, seam=0.0040, tol=0.00025, sp=0.0026, st=0.00056)
LEVELS['medium']['thorax'] = dict(tsides=5, h=0.0045, astray=0.0001, seam=0.0028, tol=0.00016, sp=0.0022, st=0.00048)
LEVELS['full']['thorax'] = dict(tsides=6, h=0.0030, astray=0.00004, seam=0.0020, tol=0.0001, sp=0.0019, st=0.00043)
# the skull's views (skull_cut.py), as in the chest's; blur, least: how far the picture of the spaces is blurred (in its steps of
# 0.12 mm) and how large the smallest of them is (mm2)
LEVELS['low']['skull'] = dict(tsides=4, h=0.0090, astray=0.0004, seam=0.0040, tol=0.00025, sp=0.0026, st=0.00056, blur=2.2, least=1.2)
LEVELS['medium']['skull'] = dict(tsides=5, h=0.0060, astray=0.0002, seam=0.0028, tol=0.00014, sp=0.0022, st=0.00048, blur=1.3, least=0.5)
LEVELS['full']['skull'] = dict(tsides=6, h=0.0045, astray=0.0001, seam=0.0020, tol=0.00008, sp=0.0019, st=0.00043, blur=0.7, least=0.16)
# the teeth's views (tooth_cut.py), all in millimetres of the real tooth: h: the tooth's facets longer than this are split and
# rounded; step, pulp: how fine the bone and the gum, and the pulp, are worked out; astray: how far a surface may go astray where
# triangles are left out; tol, sp, st as above
LEVELS['low']['tooth'] = dict(tsides=4, h=1.6, step=0.5, pulp=(0.20, 0.50, 0.20), astray=0.050, tol=0.050, sp=1.10, st=0.26)
LEVELS['medium']['tooth'] = dict(tsides=5, h=1.0, step=0.35, pulp=(0.15, 0.40, 0.15), astray=0.025, tol=0.030, sp=0.95, st=0.23)
LEVELS['full']['tooth'] = dict(tsides=6, h=0.6, step=0.22, pulp=(0.10, 0.28, 0.12), astray=0.012, tol=0.012, sp=0.85, st=0.20)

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
    """A block of compact bone from the shaft's wall, enlarged about 90 times (a real osteon is about 0.2 mm across).
    Left to right (x): periosteum (outer fibrous layer, inner cellular layer) | outer circumferential lamellae |
    osteons with interstitial lamellae between them | inner circumferential lamellae | endosteum | a trabecula of
    the spongy bone with red marrow round it. The osteons run up (y), along the bone's length; the top face is a
    cross-section, the front face a lengthwise one. Sizes at this scale (real size x 88): osteons 12-22 mm across
    (0.14-0.25 mm), central canal about 4 mm (about 50 um), lamellae about 0.6 mm (about 7 um), cement line
    0.25 mm (about 3 um), osteocyte lacunae about 1.8 x 0.9 mm (about 20 x 10 um)."""
    ring = lv['ring']
    x0 = -BW / 2
    #     fibrous | cambium | outer circ. | osteons | inner circ. | endosteum | trabecula + marrow
    xb = [x0 - 0.002, x0 + 0.0025, x0 + 0.004, x0 + 0.011, 0.018, 0.0235, 0.025, BW / 2]
    z0, z1 = -BD / 2, BD / 2
    parts = {k: [] for k in ('bc_osteon', 'bc_concentric_lamellae', 'bc_central_canal', 'bc_osteocyte', 'bc_cement_line',
                             'bc_canaliculi', 'bc_canal_vessels', 'bc_interstitial_lamellae')}
    qs = max(4, ring // 6)
    circle = lambda cx, cz, r: Point(cx, cz).buffer(r, quad_segs=qs)
    zone = box(xb[3], z0, xb[4], z1)
    n_rings = lv.get('lamellae', 10)
    canal_r = 0.002
    CEM = 0.00025
    STEP = 0.0004          # lamellae tops alternate by this much, so each lamella's edge reads as a line

    # current osteons: random, sizes vary; a later one may cut into an earlier one (remodelling)
    cur = []
    tries = 0
    while tries < 4000 and len(cur) < 40:
        tries += 1
        r = rng.uniform(0.006, 0.011)
        cx = rng.uniform(xb[3] + 0.3 * r, xb[4] - 0.3 * r)
        cz = rng.uniform(z0 + 0.2 * r, z1 + 0.3 * r)
        if all(math.hypot(cx - a, cz - b) > 0.86 * (r + c) for a, b, c in cur):
            cur.append((cx, cz, r))
    # make sure a few are cut lengthwise by the front face
    disks = [circle(cx, cz, r) for cx, cz, r in cur]
    shapes = []
    for i, d in enumerate(disks):
        later = unary_union(disks[i + 1:]).buffer(CEM) if i + 1 < len(disks) else Polygon()
        shapes.append(d.difference(later).intersection(zone))
    covered = unary_union([d.buffer(CEM) for d in disks]).intersection(zone)
    # the telescoped osteon: a whole one near the middle, away from the front face
    cand = [i for i, (cx, cz, r) in enumerate(cur) if z0 + r + 0.003 < cz < z1 - r - 0.006 and xb[3] + r < cx < xb[4] - r
            and shapes[i].area > 0.97 * math.pi * r * r * 0.98]
    tele_i = min(cand or range(len(cur)), key=lambda i: abs(cur[i][0] - (xb[3] + xb[4]) / 2) + abs(cur[i][1]))
    lam_top = lambda k: BH + (STEP if k % 2 else 0.0)

    def lacunae(cx, cz, radii, shape, top_of, tele):
        out, can = [], []
        for k in range(1, len(radii) - 1, 2):
            rr = radii[k]
            n = max(3, int(2 * math.pi * rr / 0.0035))
            for a in np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(0, 1):
                px, pz = cx + rr * math.cos(a), cz + rr * math.sin(a)
                if not shape.buffer(-0.0008).contains(Point(px, pz)):
                    continue
                top = top_of(k)
                out.append(ellipsoid([px, top, pz], [0.0009, 0.00030, 0.00045], *lv['cell'], frame=rot_y(-a)))
                if lv.get('canaliculi') or tele:
                    # fine channels: inward toward the canal and outward to the next cell, never past the cement line
                    for dr, da in ((-0.0016, 0.0), (0.0016, 0.25), (0.0014, -0.3)):
                        r2 = rr + dr
                        if r2 < canal_r or r2 > radii[-1] - 0.0004:
                            continue
                        q = LineString([(cx + (rr + math.copysign(0.0006, dr)) * math.cos(a), cz + (rr + math.copysign(0.0006, dr)) * math.sin(a)),
                                        (cx + r2 * math.cos(a + da * 0.06), cz + r2 * math.sin(a + da * 0.06))]).buffer(0.00007, cap_style=2, quad_segs=1)
                        q = q.intersection(shape)
                        if not q.is_empty:
                            can.append(prism(q, top - 0.0001, top + 0.00006, frame=_xz_frame(), bottom=False))
        return out, can

    for i, (cx, cz, r) in enumerate(cur):
        shape = shapes[i]
        if shape.is_empty:
            continue
        tele = i == tele_i
        radii = np.linspace(canal_r, r, n_rings + 1)
        if tele:
            tops = [BH + 0.004 + 0.0045 * (n_rings - 1 - k) for k in range(n_rings)]   # inner lamellae stand highest
            top_of = lambda k, tops=tops: tops[k]
        else:
            top_of = lam_top
        for k in range(n_rings):
            band = circle(cx, cz, radii[k + 1]).difference(circle(cx, cz, radii[k])).intersection(shape)
            if band.is_empty:
                continue
            parts['bc_concentric_lamellae' if tele else 'bc_osteon'].append(
                prism(band, 0.0, top_of(k), frame=_xz_frame(), smooth_deg=50, bottom=False))
        # cement line: the thin boundary round the osteon
        cem = circle(cx, cz, r + CEM).difference(circle(cx, cz, r)).intersection(zone)
        for j in range(i + 1, len(disks)):
            cem = cem.difference(disks[j])
        if not cem.is_empty:
            parts['bc_cement_line'].append(prism(cem, 0.0, BH + STEP * 1.5 + (0.004 + 0.0045 * (n_rings - 1) if tele and False else 0.0), frame=_xz_frame(), bottom=False))
        # central canal: dark lining, open; inside it a small artery and vein (with a nerve fibre, not drawn)
        hgt = top_of(0)
        cw = circle(cx, cz, canal_r).difference(circle(cx, cz, canal_r * 0.8)).intersection(zone)
        if not cw.is_empty:
            parts['bc_central_canal'].append(prism(cw, 0.0, hgt + 0.0002, frame=_xz_frame(), smooth_deg=50, bottom=False))
            if zone.buffer(-0.0015).contains(Point(cx, cz)):
                for dx, rv in ((-0.0007, 0.00045), (0.0006, 0.0006)):
                    parts['bc_canal_vessels'].append(tube([[cx + dx, 0.001, cz], [cx + dx, hgt + 0.0012, cz]], rv, max(5, lv['tsides'] - 1)))
        cells, can = lacunae(cx, cz, radii, shape, top_of, tele)
        parts['bc_osteocyte'] += cells
        parts['bc_canaliculi'] += can

    # interstitial lamellae: remnants of older osteons between the current ones, with their own arcs and cement lines
    left = zone.difference(covered)
    old = []
    for _ in range(60):
        r = rng.uniform(0.006, 0.011)
        old.append((rng.uniform(xb[3], xb[4]), rng.uniform(z0, z1), r))
    taken = Polygon()
    for cx, cz, r in old:
        frag = circle(cx, cz, r).intersection(left).difference(taken)
        if frag.area < 4e-6:
            continue
        taken = unary_union([taken, frag])
        radii = np.linspace(canal_r, r, n_rings + 1)
        for k in range(n_rings):
            band = circle(cx, cz, radii[k + 1]).difference(circle(cx, cz, radii[k])).intersection(frag)
            if not band.is_empty:
                parts['bc_interstitial_lamellae'].append(prism(band, 0.0, BH - 0.0003 + (STEP if k % 2 else 0.0), frame=_xz_frame(), bottom=False))
        cem = circle(cx, cz, r + CEM).difference(circle(cx, cz, r)).intersection(left)
        if not cem.is_empty:
            parts['bc_cement_line'].append(prism(cem, 0.0, BH + STEP * 0.8, frame=_xz_frame(), bottom=False))
    rest = left.difference(taken.buffer(1e-5))
    if not rest.is_empty:
        parts['bc_interstitial_lamellae'].append(prism(rest, 0.0, BH - 0.0003, frame=_xz_frame(), bottom=False))

    # outer and inner circumferential lamellae: thin bands round the whole wall, under the periosteum and over the
    # endosteum
    def bands(xa, xc, n, key):
        e = np.linspace(xa, xc, n + 1)
        parts.setdefault(key, [])
        for k in range(n):
            parts[key].append(prism(box(e[k], z0, e[k + 1], z1), 0.0, BH + (STEP if k % 2 else 0.0), frame=_xz_frame()))
    bands(xb[2], xb[3], max(4, int((xb[3] - xb[2]) / 0.0007)), 'bc_outer_circumferential_lamellae')
    bands(xb[4], xb[5], max(4, int((xb[5] - xb[4]) / 0.0007)), 'bc_inner_circumferential_lamellae')
    # osteocytes in the circumferential lamellae
    for xa, xc in ((xb[2], xb[3]), (xb[4], xb[5])):
        for xx in np.arange(xa + 0.0014, xc - 0.0007, 0.0028):
            for zz in np.arange(z0 + 0.002, z1 - 0.001, 0.0045):
                parts['bc_osteocyte'].append(ellipsoid([xx, BH + STEP * (round((xx - xa) / 0.0007) % 2), zz + rng.uniform(-0.001, 0.001)],
                                                       [0.00045, 0.0003, 0.0009], *lv['cell']))
    # periosteum: outer fibrous layer and inner cellular (bone-forming) layer
    parts['bc_periosteum_fibrous'] = [prism(box(xb[0], z0, xb[1], z1), -0.001, BH + 0.0025, frame=_xz_frame())]
    parts['bc_periosteum_cambium'] = [prism(box(xb[1], z0, xb[2], z1), -0.0005, BH + 0.0012, frame=_xz_frame())]
    parts['bc_endosteum_blk'] = [prism(box(xb[5], z0, xb[6], z1), 0.0, BH - 0.0006, frame=_xz_frame())]
    # a trabecula of the spongy bone (at this scale about 15 mm thick: real 0.15-0.2 mm): parallel lamellae, cells,
    # no osteons, lined with endosteum; red marrow round it
    zz = np.linspace(z0, z1, 24)
    left_edge = [(xb[6] + 0.005 + 0.002 * math.sin(z * 90 + 1), z) for z in zz]
    right_edge = [(xb[6] + 0.019 + 0.0025 * math.sin(z * 70), z) for z in zz[::-1]]
    tb = Polygon(left_edge + right_edge)
    branch = LineString([(xb[6] + 0.017, z0 + 0.012), (xb[7] + 0.01, z0 + 0.03)]).buffer(0.0035)
    tb = unary_union([tb, branch]).intersection(box(xb[6], z0, xb[7], z1))
    tb = tb.simplify(0.00025)
    lin = tb.buffer(-0.0004).simplify(0.0002)
    parts['bc_endosteum_blk'].append(prism(tb.difference(lin), 0.0, BH * 0.82 + 0.0002, frame=_xz_frame(), bottom=False))
    nb = 8
    prev = lin
    tr_parts = []
    for k in range(nb):
        nxt = lin.buffer(-(k + 1) * 0.0008, quad_segs=2).simplify(0.0002)
        band = prev.difference(nxt) if k < nb - 1 else prev
        if not band.is_empty:
            tr_parts.append(prism(band, 0.0, BH * 0.82 + (STEP if k % 2 else 0.0), frame=_xz_frame(), bottom=False))
        prev = nxt
        if nxt.is_empty:
            break
    parts['bc_trabecula'] = tr_parts
    for k in range(1, 6, 2):
        edge = lin.buffer(-k * 0.0008 - 0.0004).exterior if hasattr(lin.buffer(-k * 0.0008 - 0.0004), 'exterior') else None
        if edge is None:
            continue
        for d in np.arange(0, edge.length, 0.004):
            q = edge.interpolate(d)
            parts['bc_osteocyte'].append(ellipsoid([q.x, BH * 0.82 + (STEP if k % 2 else 0.0), q.y], [0.00045, 0.0003, 0.0009], *lv['cell']))
    marrow = box(xb[6], z0, xb[7], z1).difference(tb)
    parts['bc_red_marrow_blk'] = [prism(marrow, 0.0, BH * 0.62, frame=_xz_frame(), bottom=False)]

    # perforating (Volkmann) canals: across the wall, at right angles to the osteons, from the periosteum through the
    # circumferential lamellae to the central canals and on to the endosteum; on the front face and the top face;
    # each carries a vessel
    perf = []
    front = sorted([c for c in cur if c[1] + c[2] > z1 - 0.0005], key=lambda c: c[0])
    for yy in (BH * 0.3, BH * 0.68):
        xs = [xb[1]] + [c[0] for c in front] + [xb[6]]
        for a, b in zip(xs[:-1], xs[1:]):
            pts = [[a, yy, z1], [(a + b) / 2, yy + 0.0012, z1], [b, yy, z1]]
            perf.append(tube(pts, 0.0011, lv['tsides']))
            parts['bc_canal_vessels'].append(tube([[p[0], p[1], p[2] + 0.0009] for p in pts], 0.00045, max(5, lv['tsides'] - 1)))
    topz = sorted(cur, key=lambda c: abs(c[1] - (z0 + z1) / 2))[:1]
    for cx, cz, r in topz:
        pts = [[xb[1], BH + 0.0009, cz + 0.004], [(xb[1] + cx) / 2, BH + 0.0011, cz + 0.002], [cx, BH + 0.0009, cz]]
        perf.append(tube(pts, 0.0011, lv['tsides']))
    parts['bc_perforating_canal'] = perf
    # Sharpey's fibres: collagen from the periosteum's fibrous layer slanting into the outer lamellae
    sh = []
    for yy in np.linspace(0.008, BH - 0.01, 6):
        for zz2 in (z1 - 0.0005, z1 - 0.015, z1 - 0.03, z1 - 0.045):
            sh.append(tube([[xb[0] + 0.0015, yy, zz2], [xb[3] + 0.002, yy - 0.006, zz2]], 0.00035, max(4, lv['tsides'] - 2)))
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


# ------------------------------------------------------------------ the scene
# The cut views (person, 2026-12-18/21: no "inside bone" page; every part carries its own textbook cut, opened from
# its card). Each view is a small region of its own, hidden from the region picker:
#   bone_tissue    the femur cut lengthwise, its two halves side by side like an opened book, and beside them a wedge
#                  of the shaft's compact bone enlarged (the textbooks' "diagram of compact bone")
#   cut_flat_bone  the app's own right parietal bone cut across (coronal), its two halves side by side (the textbooks'
#                  "anatomy of a flat bone"); tools/bone_tissue/parietal_cut.py
FRONT_X = 0.135          # the front half's middle, beside the back half (room for the brackets between them)
PLACE = {
    'bone': translate(0.0, 0.0, 0.0),
    'bone_front': translate(FRONT_X, 0.0, 0.0),
    'block': translate(0.32, 0.17, -0.01) @ rot_x(0.5) @ rot_y(-0.35),   # turned so its top (the osteons cut across) shows from the front
    'vault': translate(-0.05, 0.0, 0.0),
    'vault_front': translate(0.05, 0.0, 0.0),
    # a piece of the same cut, enlarged, turned a little so its outer surface and one end show
    'vault_block': translate(0.185, 0.0, 0.0) @ rot_x(0.42) @ rot_y(-0.5) @ scale(BLOCK_K),
}
# parts shared between pieces: one tappable part each (its card is the same thing in both places)
JOIN = {'bc_red_marrow_blk': 'bc_red_marrow', 'bc_periosteum_vault': 'bc_periosteum', 'bc_endosteum_blk': 'bc_endosteum',
        'bc_red_marrow_vault': 'bc_red_marrow'}
GLB = os.path.join(ROOT, 'models', 'lower_limb', 'lower_limb_full.glb')
SKULL_GLB = os.path.join(ROOT, 'models', 'skull_full.glb')
REGIONS = {
    'bone_tissue': [('bone', lambda lv, rng: femur_cut(lv, rng, GLB), 7),
                    ('bone_front', lambda lv, rng: femur_cut(lv, rng, GLB, half='front'), 7),
                    ('block', compact_block, 11)],
    'cut_flat_bone': [('vault', lambda lv, rng: parietal_cut(lv, rng, SKULL_GLB), 13),
                      ('vault_front', lambda lv, rng: parietal_cut(lv, rng, SKULL_GLB, which='front'), 17),
                      ('vault_block', lambda lv, rng: parietal_block(lv, rng, SKULL_GLB), 19)],
}
ARM_GLB = os.path.join(ROOT, 'models', 'upper_limb', 'upper_limb_full.glb')
LONG_ORDER = ['bc_articular_cartilage', 'bc_periosteum', 'bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_epiphyseal_line',
              'bc_endosteum', 'bc_yellow_marrow', 'bc_nutrient_foramen', 'bc_nutrient_artery',
              'bc_epiphysis', 'bc_metaphysis', 'bc_diaphysis', 'bc_marrow_cavity']
# the other long bones (tools/bone_tissue/long_cut.py): region cut_<bone>, the two halves side by side
for _bone, _spec in SPECS.items():
    _glb = ARM_GLB if _spec['limb'] == 'upper' else GLB
    PLACE[_bone] = translate(0.0, 0.0, 0.0)
    PLACE[_bone + '_front'] = translate(_spec['gap'], 0.0, 0.0)
    if _spec.get('lying'):       # the clavicle lies as in the body, sternal end on the right: its lower half below, front edge down, and the upper half opened up above it, as if hinged at the back
        PLACE[_bone] = rot_z(-math.pi / 2)
        PLACE[_bone + '_front'] = rot_z(-math.pi / 2) @ translate(-_spec['gap'], 0.0, 0.0)
    REGIONS['cut_' + _bone] = [
        (_bone, lambda lv, rng, g=_glb, b=_bone, s=_spec: long_bone_cut(lv, rng, g, b + '_r', s), 23),
        (_bone + '_front', lambda lv, rng, g=_glb, b=_bone, s=_spec: long_bone_cut(lv, rng, g, b + '_r', s, half='front'), 23)]
    if _spec.get('window'):      # a thin bone: one end of the same cut enlarged beside the halves
        PLACE[_bone + '_piece'] = translate(_spec['piece_x'], 0.0, 0.0)
        REGIONS['cut_' + _bone].append((_bone + '_piece', lambda lv, rng, g=_glb, b=_bone, s=_spec: long_bone_cut(lv, rng, g, b + '_r', s, window=s['window']), 23))
# the rays of the hand and foot (a metacarpal or metatarsal with its finger's or toe's bones): cut_hand_1..5, cut_foot_1..5
for _limb, _g, _foot in (('hand', ARM_GLB, False), ('foot', GLB, True)):
    for _n in range(1, 6):
        _k = f'{_limb}_{_n}'
        PLACE[_k], PLACE[_k + '_front'] = translate(0.0, 0.0, 0.0), translate(0.11, 0.0, 0.0)
        REGIONS['cut_' + _k] = [(_k, lambda lv, rng, g=_g, n=_n, f=_foot: ray_cut(lv, rng, g, n, f), 29),
                                (_k + '_front', lambda lv, rng, g=_g, n=_n, f=_foot: ray_cut(lv, rng, g, n, f, 'front'), 29)]
# the spine: two neighbouring vertebrae with their disc, cut lengthwise in the middle and across through the disc, and the
# disc's rings enlarged (tools/bone_tissue/spine_cut.py): region cut_spine_<upper>_<lower>; its pieces come already in place
SPINE = [(_a, _b) for _a, _b in zip(COLUMN, COLUMN[1:]) if _a != 'c1']
SPINE_ORDER = ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_basivertebral_vein', 'bc_sacral_disc_remains', 'bc_vertebral_canal', 'bc_sacral_canal',
               'bc_anterior_sacral_foramina', 'bc_posterior_sacral_foramina', 'bc_sacral_hiatus',
               'bc_anulus_fibrosus', 'bc_nucleus_pulposus', 'bc_cartilage_end_plate', 'lig.anterior_longitudinal', 'lig.posterior_longitudinal',
               'lig.tectorial', 'lig.apical_dens', 'lig.alar', 'lig.transverse_atlas', 'lig.cruciform_longitudinal', 'lig.anterior_atlanto_occipital', 'lig.posterior_atlanto_occipital',
               'lig.lateral_atlanto_occipital', 'lig.atlanto_occipital_capsule', 'lig.anterior_atlantoaxial', 'lig.posterior_atlantoaxial', 'lig.lateral_atlantoaxial_capsule',
               'bc_articular_cartilage', 'lig.zygapophysial_capsules', 'lig.ligamenta_flava', 'lig.interspinous', 'lig.supraspinous', 'lig.nuchal',
               'lig.sacrococcygeal', 'lig.anterior_sacrococcygeal', 'lig.deep_posterior_sacrococcygeal', 'lig.superficial_posterior_sacrococcygeal']
for _a, _b in SPINE:
    REGIONS[f'cut_spine_{_a}_{_b}'] = [(_p, lambda lv, rng, a=_a, b=_b, p=_p: spine_view(lv['spine'], rng, a, b, p), 31 + _i)
                                       for _i, _p in enumerate(('half', 'across', 'rings'))]
# the atlas and the axis under the skull's rim: cut lengthwise in the middle, across and from side to side through the dens, and
# the joint of the dens enlarged (atlas_cut.py)
REGIONS['cut_spine_c1_c2'] = [(_p, lambda lv, rng, p=_p: atlas_view(lv['spine'], rng, p), 31 + _i) for _i, _p in enumerate(('half', 'across', 'frontal', 'joint'))]
# the sacrum with the coccyx: cut lengthwise in the middle, and across through its first foramina (sacrum_cut.py)
REGIONS['cut_sacrum'] = [(_p, lambda lv, rng, p=_p: sacrum_view(lv['spine'], rng, p), 31 + _i) for _i, _p in enumerate(('half', 'across'))]
# the kneecap: cut lengthwise beside its ridge, with the ends of the quadriceps tendon and the patellar ligament, and cut across
# at half its height (patella_cut.py)
REGIONS['cut_patella'] = [(_p, lambda lv, rng, p=_p: patella_view(lv['patella'], rng, p), 31 + _i) for _i, _p in enumerate(('half', 'across'))]
# the breastbone: cut from side to side with the ends of its costal cartilages, cut lengthwise in the middle, and enlarged the
# joint of the second costal cartilage and a slice across the body (thorax_cut.py)
REGIONS['cut_sternum'] = [(_p, lambda lv, rng, p=_p: sternum_view(lv['thorax'], rng, p), 31 + _i) for _i, _p in enumerate(STERNUM_PIECES)]
# the ribs, each with its costal cartilage: cut lengthwise along its curve, and enlarged the joint with the cartilage and a slice
# across the shaft (rib_cut.py), made from the right rib
for _n in RIBS:
    REGIONS[f'cut_rib_{_n}'] = [(_p, lambda lv, rng, n=_n, p=_p: rib_view(lv['thorax'], rng, n, p), 31 + _i) for _i, _p in enumerate(rib_pieces(_n))]
# single bones cut open (bone_cut.py): two cuts and a slice of one of them, enlarged
for _k in BONES:
    REGIONS[_k] = [(_p, lambda lv, rng, k=_k, p=_p: bone_view(k).piece(lv['skull' if k in skull_cut.VIEWS else 'thorax'], rng, p), 31 + _i) for _i, _p in enumerate(View.PIECES)]
RIB_ORDER = ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum', 'bc_costal_groove', 'vein.intercostal', 'artery.intercostal', *(f'nerve.intercostal_{_n}' for _n in RIBS),
             *(CARTILAGE % _n for _n in RIBS), 'bc_perichondrium', 'cart.heads_of_ribs', 'cart.tubercles_of_ribs']
# the teeth: each kind cut in its socket, and the edge of its gum enlarged (tooth_cut.py), made from the right tooth
for _n in TEETH:
    REGIONS['cut_tooth_' + _n] = [(_p, lambda lv, rng, n=_n, p=_p: tooth_view(lv['tooth'], rng, n, p), 31 + _i) for _i, _p in enumerate(('whole', 'edge'))]
TOOTH_ORDER = ['bc_enamel', 'bc_dentine', 'bc_dental_pulp', 'bc_pulp_chamber', 'bc_root_canal', 'bc_apical_foramen', 'bc_cementum', 'lig.periodontal', 'bc_gingiva', 'bc_gingival_sulcus',
               'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow', 'space.mandibular_canal', 'space.maxillary_sinus',
               *(f'{_k}.{_q}' for _k in ('nerve', 'artery', 'vein') for _q in ('inferior_alveolar', 'incisive', 'posterior_superior_alveolar', 'middle_superior_alveolar', 'anterior_superior_alveolar')), 'bc_superior_alveolar_veins']
# the limbs cut across (limb_cut.py): the slice with every layer of the limb at that level, and a piece of muscle enlarged
for _lv in LEVELS:
    LEVELS[_lv]['limb'] = LIMB_DETAIL[_lv]
for _k in LIMBS:
    REGIONS[_k] = [(_p, lambda lv, rng, k=_k, p=_p: limb_view(lv['limb'], rng, k, p), 31 + _i) for _i, _p in enumerate(('slice', 'piece'))]
SPINAL = ('cut_spine', 'cut_sacrum')
BOXED = (*SPINAL, 'cut_patella', 'cut_sternum', 'cut_rib', 'cut_tooth', *LIMBS, *BONES)          # (their pieces come already in place; parts can be framed on one of them)
for _p in ('half', 'across', 'rings', 'frontal', 'joint', 'whole', 'edge', 'slice', 'piece'):
    PLACE[_p] = translate(0.0, 0.0, 0.0)
PIECE_OF = {}
PIECE_BOX = {}


def build(level, region):
    lv = LEVELS[level]
    out = {}
    for piece, fn, seed in REGIONS[region]:
        rng = np.random.default_rng(seed)
        for pid, m in fn(lv, rng).items():
            m = m.transformed(PLACE[piece])
            key = JOIN.get(pid, pid)
            if piece.endswith('_piece') or region.startswith(BOXED):      # a piece's box: parts can be framed on it (build_content.py)
                lo, hi = m.box()
                bx = PIECE_BOX.setdefault((level, region, piece), [lo, hi])
                bx[0], bx[1] = np.minimum(bx[0], lo), np.maximum(bx[1], hi)
            PIECE_OF.setdefault((region, key), set()).add(piece)
            out[key] = out[key].add(m) if key in out else m
    return out


ORDER = {
    'bone_tissue': [
        # long bone, outside in
        'bc_articular_cartilage', 'bc_periosteum', 'bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_epiphyseal_line',
        'bc_endosteum', 'bc_yellow_marrow', 'bc_nutrient_foramen', 'bc_nutrient_artery',
        'bc_epiphysis', 'bc_metaphysis', 'bc_diaphysis', 'bc_marrow_cavity',
        # compact bone
        'bc_osteon', 'bc_concentric_lamellae', 'bc_central_canal', 'bc_perforating_canal', 'bc_osteocyte',
        'bc_interstitial_lamellae', 'bc_outer_circumferential_lamellae', 'bc_sharpey_fibres', 'bc_trabecula',
        'bc_cement_line', 'bc_canaliculi', 'bc_canal_vessels', 'bc_inner_circumferential_lamellae',
        'bc_periosteum_fibrous', 'bc_periosteum_cambium',
    ],
    # flat bone (its periosteum and red marrow are the same parts as the long bone's)
    'cut_flat_bone': ['bc_periosteum', 'bc_outer_table', 'bc_diploe', 'bc_red_marrow', 'bc_inner_table', 'bc_diploic_vein', 'bc_dura_mater'],
    'cut_patella': ['bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow', 'cart.patella', 'muscle.quadriceps_tendon', 'lig.patellar'],
    'cut_scapula': ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum', 'cart.glenoid_cavity', 'lig.glenoid_labrum'],
    'cut_hip_bone': ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum', 'cart.acetabulum', 'lig.acetabular_labrum', 'lig.transverse_acetabular'],
    'cut_wrist': ['radius', 'ulna', 'scaphoid', 'lunate', 'triquetrum', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate', *('metacarpal_%d' % i for i in range(1, 6)), 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow',
                  'bc_articular_cartilage', 'bc_radiocarpal_cavity', 'bc_midcarpal_cavity', 'bc_carpometacarpal_cavity', 'bc_thumb_carpometacarpal_cavity', 'bc_distal_radioulnar_cavity', 'bc_pisiform_cavity', 'bc_joint_capsules',
                  'lig.distal_radioulnar_disc', 'lig.interosseous_intercarpal', 'lig.interosseous_metacarpal', 'lig.radial_collateral_wrist', 'lig.ulnar_collateral_wrist'],
    'cut_ankle': ['tibia', 'fibula', 'talus', 'calcaneus', 'navicular', 'cuboid', 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow', 'bc_articular_cartilage',
                  'bc_talocrural_cavity', 'bc_talocalcaneal_cavity', 'bc_talocalcaneonavicular_cavity', 'bc_calcaneocuboid_cavity', 'bc_joint_capsules', 'bc_interosseous_tibiofibular_ligament',
                  'lig.posterior_tibiofibular', 'lig.deltoid', 'lig.interosseous_talocalcaneal', 'lig.lateral_talocalcaneal', 'lig.talonavicular', 'lig.plantar_calcaneocuboid', 'lig.long_plantar'],
    'cut_midfoot': ['talus', 'calcaneus', 'navicular', 'cuboid', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform', *('metatarsal_%d' % i for i in range(1, 6)), 'bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow',
                    'bc_articular_cartilage', 'bc_talocalcaneonavicular_cavity', 'bc_calcaneocuboid_cavity', 'bc_cuneonavicular_cavity', 'bc_first_tarsometatarsal_cavity', 'bc_lateral_tarsometatarsal_cavity', 'bc_joint_capsules',
                    'lig.dorsal_intercuneiform', 'lig.plantar_intercuneiform', 'lig.interosseous_intercuneiform', 'lig.dorsal_cuneocuboid', 'lig.plantar_cuneocuboid', 'lig.interosseous_cuneocuboid',
                    'lig.interosseous_cuneometatarsal', 'lig.interosseous_metatarsal'],
    'cut_skull': [*skull_cut.ORDER, 'teeth_upper', 'frontal_bone.frontal_sinus', 'sphenoid_bone.sphenoidal_sinus', 'ethmoid_bone.ethmoidal_cells', 'bc_outer_table', 'bc_diploe', 'bc_inner_table', 'bc_compact_bone', 'bc_red_marrow'],
    'cut_sternum': [*STERNUM, 'bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_manubriosternal_fibrocartilage', 'bc_articular_cartilage', 'bc_xiphisternal_cartilage',
                    *(CARTILAGE % _n for _n in range(1, 8)), 'cart.costal_notches', 'bc_sternocostal_cavity', 'bc_sternocostal_capsule', 'lig.intra_articular_sternocostal',
                    'cart.clavicular_notch'],
}


def build_level(job):
    """One level of detail of a region: its file, not packed yet, and its report."""
    region, level = job
    out_dir = os.path.join(ROOT, 'models', region)
    os.makedirs(out_dir, exist_ok=True)
    parts = build(level, region)
    order = ORDER.get(region) or (limb_order(region, parts) if region in LIMBS else [p for p in (SPINE_ORDER if region.startswith(SPINAL) else TOOTH_ORDER if region.startswith('cut_tooth') else RIB_ORDER if region.startswith('cut_rib') else LONG_ORDER) if p in parts])
    missing = set(order) ^ set(parts)
    assert not missing, (region, missing)
    rows = [(pid, parts[pid]) for pid in order]
    path = os.path.join(out_dir, f'{region}_{level}.glb')
    write_glb(path, rows, 'Made from code for this site (tools/bone_tissue). CC BY-SA 4.0.')
    rep = {'bytes': 0, 'parts': {}}
    for pid, m in rows:
        rep['parts'][pid] = {'triangles': int(m.triangles), 'vertices': int(len(m.pos)),
                             'bbox': {k: [round(float(v), 6) for v in q] for k, q in zip(('min', 'max'), m.box())},
                             'pieces': sorted(PIECE_OF.get((region, pid), []))}
    box_of = {k[2]: [round(float(v), 4) for v in np.concatenate(b)] for k, b in PIECE_BOX.items() if k[:2] == (level, region)}
    if region.startswith(BOXED):
        rep['boxes'] = box_of
        if region == 'cut_spine_c1_c2':
            rep['times'] = TIMES
        elif region.startswith('cut_spine'):
            rep['times'], rep['disc_box'] = layout(*region.split('_')[2:])[1], disc_box(*region.split('_')[2:])
        elif region in BONES:
            rep['times'] = BONES[region][1]
        elif region.startswith(('cut_sternum', 'cut_rib')):
            rep['times'] = THORAX_TIMES
            if region.startswith('cut_rib'):
                rep['looks'] = rib(int(region.split('_')[2])).looks()
        elif region in LIMBS:
            rep['times'], rep['spots'], rep['cuts'] = LIMB_TIMES, limb_spots(region), limb_cuts(region)
            rep['pale'], rep['marks'], rep['heads'], rep['areas'] = limb_pale(region), limb_marks(region), limb_heads(region), limb_areas(region)
    elif box_of:
        rep['piece_box'] = next(iter(box_of.values()))
    rep['triangles'] = sum(p['triangles'] for p in rep['parts'].values())
    return rep


def pack(region):
    """Packs a region's files; their sizes."""
    paths = [os.path.join(ROOT, 'models', region, f'{region}_{level}.glb') for level in LEVELS]
    subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack.mjs'), *paths], check=True, stdout=subprocess.DEVNULL)
    return [os.path.getsize(path) for path in paths]


def main():
    rp = os.path.join(os.path.dirname(__file__), 'models_report.json')
    only = sys.argv[1:]          # region ids to rebuild; none = all
    report = json.load(open(rp)) if only else {}
    ids = only or list(REGIONS)
    try:
        with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:      # each level of a region is built on its own
            built = pool.map(build_level, [(region, level) for region in ids for level in LEVELS])
            for region in ids:
                rep_all = {level: next(built) for level in LEVELS}
                for level, size in zip(LEVELS, pack(region)):
                    rep_all[level]['bytes'] = size
                    print(region, level, rep_all[level]['triangles'], 'triangles', size, 'bytes')
                report[region] = rep_all
    finally:                 # (the regions that were finished before one failed keep their entry)
        with open(rp, 'w') as f:
            json.dump(report, f, indent=1)


if __name__ == '__main__':
    main()
