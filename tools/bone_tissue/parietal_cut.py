# Flat-bone cut view: the app's own right parietal bone (models/skull_full.glb), cut across in a coronal plane through
# its middle (coordinator, 2026-12-21: the cut comes from the bone itself, as the femur's does; before, this was a
# generic curved slab). Both halves are shown side by side with their cut faces forward, like the femur's.
# The cut outline is the model's own: its outer and inner surfaces give the band, and the three layers are laid in it
# in the proportions of an adult parietal bone (outer table 2.2 : diploe 2.0 : inner table 1.6; inner thinner than
# outer). Near the sutural borders the diploe stops and the two tables meet, as they do in the bone.
# Periosteum (pericranium) covers the outer surface, dura mater the inner one; both drawn thicker than real.
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from femur_cut import clip_back, read_part, section, trabecular_holes, vertex_normals
from geom import Mesh, prism, tube

T_OUT, T_DIP, T_IN = 2.2, 2.0, 1.6            # mm, adult parietal bone
T_PER, T_DURA = 0.0003, 0.0005                # pericranium, dura mater (drawn; real about 0.1 and 0.5 mm)
D = 0.0012                                    # depth of the layers drawn on the cut face


def refine(P, I, h=0.005, alpha=0.75, rounds=4):
    """The skull model's flat areas are a few very large triangles: chords that cut up to 3 mm inside the curved
    surface, so the outer and inner surfaces nearly meet where the bone is thin. Edges longer than h are split, and
    each new point is moved onto the curved surface its two ends' normals describe (Phong tessellation); edges across
    a sharp border are split without moving."""
    P = [np.asarray(q, float) for q in P]
    I = [tuple(int(v) for v in t) for t in I]
    for _ in range(rounds):
        Pa = np.array(P)
        N = vertex_normals(Pa, np.array(I))
        mid, out = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                if np.linalg.norm(Pa[a] - Pa[b]) <= h:
                    mid[k] = None
                else:
                    q = (Pa[a] + Pa[b]) / 2
                    if N[a] @ N[b] > 0.7:
                        qa = q - ((q - Pa[a]) @ N[a]) * N[a]
                        qb = q - ((q - Pa[b]) @ N[b]) * N[b]
                        q = (1 - alpha) * q + alpha * (qa + qb) / 2
                    P.append(q)
                    mid[k] = len(P) - 1
            return mid[k]
        for a, b, c in I:
            ab, bc, ca = m(a, b), m(b, c), m(c, a)
            cnt = sum(x is not None for x in (ab, bc, ca))
            if cnt == 0:
                out.append((a, b, c))
            elif cnt == 3:
                out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            elif cnt == 1:
                if ab is not None:
                    out += [(a, ab, c), (ab, b, c)]
                elif bc is not None:
                    out += [(a, b, bc), (a, bc, c)]
                else:
                    out += [(a, b, ca), (ca, b, c)]
            else:
                if ab is None:
                    out += [(a, b, bc), (a, bc, ca), (ca, bc, c)]
                elif bc is None:
                    out += [(a, ab, ca), (ab, b, c), (ab, c, ca)]
                else:
                    out += [(a, ab, c), (ab, bc, c), (ab, b, bc)]
        if len(out) == len(I):
            break
        I = out
    return np.array(P), np.array(I, np.int64)


_KIND = {}


def surface_kind(P, I, ctr):
    """1 outer surface, -1 inner surface, 0 sutural border, per triangle: a ray from the triangle straight into the bone
    meets the opposite surface; the triangle is on the outer surface when it lies farther from the skull's middle than
    that point. A ray that runs a long way inside the plate started on a border."""
    A, B, C = (P[I[:, k]] for k in range(3))
    e1, e2 = B - A, C - A
    fc0 = (A + B + C) / 3
    fn0 = np.cross(e1, e2)
    fn0 /= np.linalg.norm(fn0, axis=1, keepdims=True) + 1e-15
    kind = np.zeros(len(I), int)
    for i in range(len(I)):
        o, d = fc0[i] - fn0[i] * 1e-5, -fn0[i]
        pv = np.cross(d, e2)
        det = (e1 * pv).sum(1)
        ok = np.abs(det) > 1e-14
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = o - A
        u = (tv * pv).sum(1) * inv
        qv = np.cross(tv, e1)
        v = (qv @ d) * inv
        t = (e2 * qv).sum(1) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
        hit[i] = False
        if not hit.any():
            continue
        tt = t[hit].min()
        if tt > 0.012:
            continue
        q = o + d * tt
        kind[i] = 1 if np.linalg.norm(fc0[i] - ctr) > np.linalg.norm(q - ctr) else -1
    return kind


def _resample(line, n):
    return np.array([line.interpolate(k / (n - 1), normalized=True).coords[0] for k in range(n)])


def band(P, I):
    """The cut outline at z = 0 and its two sides: the outer surface's line and the inner surface's line."""
    S = section(P, I, 2, 0.0)
    S = max(getattr(S, 'geoms', [S]), key=lambda g: g.area)
    S = Polygon(S.exterior)
    ring = np.asarray(S.exterior.coords)[:-1]
    # the band's two ends: the ring points farthest apart; its two sides run between them
    d2 = ((ring[:, None, :] - ring[None, :, :]) ** 2).sum(-1)
    a, b = np.unravel_index(d2.argmax(), d2.shape)
    a, b = min(a, b), max(a, b)
    c1 = ring[a:b + 1]
    c2 = np.vstack([ring[b:], ring[:a + 1]])[::-1]
    # the skull's inside lies toward the midline and down: the side whose middle is farther from that point is the outer one
    inside_pt = np.array([P[:, 0].max() if abs(P[:, 0].max()) < abs(P[:, 0].min()) else P[:, 0].min(), P[:, 1].min() - 0.03])
    if np.linalg.norm(c1[len(c1) // 2] - inside_pt) < np.linalg.norm(c2[len(c2) // 2] - inside_pt):
        c1, c2 = c2, c1
    return S, LineString(c1), LineString(c2), inside_pt


def half(lv, rng, P, I, veins_at):
    """P: the bone, already placed with the cut plane at z = 0; the half with z <= 0 is kept."""
    N = vertex_normals(P, I)
    S, Lo, Li, inside_pt = band(P, I)
    n = max(120, lv['ring'] * 3)
    po = _resample(Lo, n)
    pi_ = np.array([Li.interpolate(Li.project(Point(q))).coords[0] for q in po])
    tot = T_OUT + T_DIP + T_IN

    def curve(f):
        return po + (pi_ - po) * f
    ca, cb = curve(T_OUT / tot), curve((T_OUT + T_DIP) / tot)
    # the diploe ends short of the sutural borders (4 % of the band's length at each end)
    k0, k1 = int(n * 0.04), n - int(n * 0.04)
    dip = Polygon(np.vstack([ca[k0:k1], cb[k0:k1][::-1]])).buffer(0).intersection(S)
    inner = Polygon(np.vstack([cb, pi_[::-1]])).buffer(0).intersection(S).difference(dip)
    outer = S.difference(dip).difference(inner)
    # an end cap of compact bone joins the tables: it goes with the outer table
    per = Lo.buffer(T_PER, cap_style=2).difference(S)
    dura = Li.buffer(T_DURA, cap_style=2).difference(S)
    th = np.linalg.norm(pi_ - po, axis=1)
    # the diploe's spaces (irregular, as in the femur's spongy bone) and the veins cut across
    strut = 0.00034
    holes = trabecular_holes(dip.buffer(-0.00012), 0.0011, strut, 1.0, rng)
    veins, vdisc = [], []
    for f in veins_at:
        k = int(n * f)
        c = (ca[k] + cb[k]) / 2
        r = 0.36 * th[k] * T_DIP / tot
        vdisc.append(Point(c).buffer(r, quad_segs=12))
        # a round, thin-walled channel running back through the diploe; its cut end is closed by the blood in it
        veins.append(tube([[c[0], c[1], 0.00025], [c[0], c[1], -0.0015], [c[0], c[1], -0.006]], r, max(16, lv['tsides']), caps=True))
    vh = unary_union(vdisc)
    holes = holes.difference(vh.buffer(strut * 0.7))

    pos, nrm, tri, src = clip_back(P, N, I)
    flat = np.isclose(pos[:, 2], 0)[:, None]
    ctr = np.array([inside_pt[0], inside_pt[1], P[:, 2].mean()])
    # (the same triangles in both halves and at every level: worked out once)
    kind = _KIND.get(len(I))
    if kind is None:
        kind = _KIND[len(I)] = surface_kind(P, I, ctr)
    # the sutural borders: within 3 mm of a border triangle there is neither periosteum nor dura (the sutural ligament
    # holds the bones there), and the two tables have met: all of it is compact bone, drawn with the outer table.
    # (Without this the skins and the two tables alternated from tooth to tooth along the serrated edge.)
    bv = np.unique(I[kind == 0])
    near = np.zeros(len(P), bool)
    if len(bv):
        B = P[bv]
        for k in range(0, len(P), 2000):
            near[k:k + 2000] = (((P[k:k + 2000, None, :] - B[None, :, :]) ** 2).sum(-1).min(1) < 0.003 ** 2)
    zone = near[I].any(1)[src]
    out_t, in_t = (kind[src] == 1) & ~zone, (kind[src] == -1) & ~zone
    # a membrane is one sheet: small islands of it left on single teeth of a serrated border are dropped (one sat on
    # a tooth of the front half and read as a loose fragment)
    def sheet(sel):
        idx = np.flatnonzero(sel)
        par = {}

        def find(a):
            while par.setdefault(a, a) != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for t in tri[idx]:
            a, b, c = find(int(t[0])), find(int(t[1])), find(int(t[2]))
            par[b] = a
            par[c] = a
        roots = np.array([find(int(t[0])) for t in tri[idx]])
        u, cnt = np.unique(roots, return_counts=True)
        keep = np.zeros(len(tri), bool)
        keep[idx[roots == u[cnt.argmax()]]] = True
        return keep
    out_t, in_t = sheet(out_t), sheet(in_t)
    edge_t = ~out_t & ~in_t

    def surf(sel, off):
        return Mesh(np.where(flat, pos + nrm * off * np.array([1, 1, 0]), pos + nrm * off), nrm, tri[sel])
    parts = {
        'bc_outer_table': [surf(out_t | edge_t, 0.0), prism(outer, -D, 0.0)],
        'bc_inner_table': [surf(in_t, 0.0), prism(inner, -D, 0.0)],
        'bc_periosteum_vault': [surf(out_t, T_PER), prism(per, -D, 0.0)],
        'bc_dura_mater': [surf(in_t, T_DURA), prism(dura, -D, 0.0)],
        'bc_diploe': [prism(dip.difference(holes).difference(vh), -D, 0.0)],
        'bc_red_marrow_vault': [prism(holes, -D, -0.0003, bottom=False, walls=False)],
        'bc_diploic_vein': veins,
    }
    info = {'thickness_mm': [round(float(th.min() * 1000), 2), round(float(np.median(th) * 1000), 2), round(float(th.max() * 1000), 2)],
            'band_mm': round(float(Lo.length * 1000), 1)}
    return parts, info


def parietal_cut(lv, rng, glb_path, which='back'):
    from geom import merge
    P, I = read_part(glb_path, 'parietal_bone_r')
    P = P.copy()
    c = (P.min(0) + P.max(0)) / 2
    P -= c
    P, I = refine(P, I)
    if which == 'front':
        # the front half, turned half a turn about the vertical so its cut face looks forward too (a turn, no mirror)
        P = P * np.array([-1.0, 1.0, -1.0])
    parts, info = half(lv, rng, P, I, (0.3, 0.62) if which == 'back' else (0.38, 0.7))
    parietal_cut.info[which] = info
    return {k: merge(v) for k, v in parts.items()}


parietal_cut.info = {}

BLOCK_K = 10          # the enlarged piece's scale
BLOCK_LEN = 0.010     # how much of the band it shows (m, real)
BLOCK_DEPTH = 0.007


def parietal_block(lv, rng, glb_path, at=0.3):
    """A piece of the same cut (the back half's face, round the first diploic vein), drawn BLOCK_K times larger beside
    the halves so the layers can be read: the textbooks' enlarged inset. Same outline, same proportions, same veins."""
    from geom import merge
    P, I = read_part(glb_path, 'parietal_bone_r')
    P = P - (P.min(0) + P.max(0)) / 2
    P, I = refine(P, I)
    S, Lo, Li, _ = band(P, I)
    s0 = Lo.length * at
    m = 49
    po = np.array([Lo.interpolate(s0 + (k / (m - 1) - 0.5) * BLOCK_LEN).coords[0] for k in range(m)])
    pi_ = np.array([Li.interpolate(Li.project(Point(q))).coords[0] for q in po])
    org = (po[m // 2] + pi_[m // 2]) / 2
    up = po[m // 2] - pi_[m // 2]
    up /= np.linalg.norm(up)
    right = np.array([up[1], -up[0]])
    if (po[-1] - po[0]) @ right < 0:
        right = -right

    def loc(q):
        d = q - org
        return np.column_stack([d @ right, d @ up])
    po, pi_ = loc(po), loc(pi_)
    nrm = po - pi_
    th = np.linalg.norm(nrm, axis=1)
    nrm /= th[:, None]
    tot = T_OUT + T_DIP + T_IN
    ca, cb = po + (pi_ - po) * (T_OUT / tot), po + (pi_ - po) * ((T_OUT + T_DIP) / tot)

    def strip(c0, c1):
        return Polygon(np.vstack([c0, c1[::-1]])).buffer(0)
    per, outer, dip = strip(po + nrm * T_PER, po), strip(po, ca), strip(ca, cb)
    inner, dura = strip(cb, pi_), strip(pi_, pi_ - nrm * T_DURA)
    # the model's plate is thinner than a real parietal bone (about 4 mm), so its diploe is too: the spaces are drawn
    # small enough that two to three rows of them fit, as in the bone
    strut = 0.00017
    holes = trabecular_holes(dip.buffer(-0.00007), 0.00052, strut, 1.0, rng, quad=3)
    c = (ca[m // 2] + cb[m // 2]) / 2
    r = 0.36 * th[m // 2] * T_DIP / tot
    vh = Point(c).buffer(r, quad_segs=16)
    holes = holes.difference(vh.buffer(strut * 0.7))
    dz = BLOCK_DEPTH
    parts = {
        'bc_periosteum_vault': [prism(per, -dz, 0.0)],
        'bc_outer_table': [prism(outer, -dz, 0.0)],
        'bc_inner_table': [prism(inner, -dz, 0.0)],
        'bc_dura_mater': [prism(dura, -dz, 0.0)],
        'bc_diploe': [prism(dip, -dz, -D, top=True), prism(dip.difference(holes).difference(vh), -D, 0.0)],
        # (closed cells, so a picked marrow gets its blue line round every space)
        'bc_red_marrow_vault': [prism(holes, -D, -0.00005)],
        'bc_diploic_vein': [tube([[c[0], c[1], 0.00012], [c[0], c[1], -dz / 2], [c[0], c[1], -dz + 0.0002]], r, max(24, lv['tsides']), caps=True)],
    }
    parietal_cut.info['block'] = {'scale': BLOCK_K, 'shows_mm': BLOCK_LEN * 1000, 'thickness_mm': round(float(th[m // 2] * 1000), 2)}
    return {k: merge(v) for k, v in parts.items()}
