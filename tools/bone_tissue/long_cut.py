# Cut views of the other long bones: the app's own bone, cut lengthwise in its coronal plane, the two halves side by
# side with their cut faces forward, exactly as the femur's (femur_cut.py, whose helpers this uses). What differs from
# bone to bone is given by a spec: where the shaft begins and ends, the wall's thickness, which surfaces carry joint
# cartilage, where the epiphyseal lines run, where red marrow stays in the adult, and where the nutrient artery enters
# and which way its canal slants. Sources for each bone's spec: facts_research_3.json.
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from femur_cut import (ENDO, PERI, _plane_normal, _spline, clip_back, read_part, section, smooth_outline,
                       trabecular_holes, vertex_normals)
from geom import Mesh, merge, prism, tube
from parietal_cut import refine


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def clip_y(m, y0, above=True):
    """The part of a mesh above (or below) the level y0; the cut edge is left open."""
    sg = 1.0 if above else -1.0
    sd = (m.pos[:, 1] - y0) * sg
    pos, nrm, tri, cache = list(m.pos), list(m.nrm), [], {}

    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            a_, b_ = k
            u = sd[a_] / (sd[a_] - sd[b_])
            pos.append(m.pos[a_] + (m.pos[b_] - m.pos[a_]) * u)
            nn = m.nrm[a_] + (m.nrm[b_] - m.nrm[a_]) * u
            nrm.append(nn / (np.linalg.norm(nn) + 1e-15))
            cache[k] = len(pos) - 1
        return cache[k]
    for t in m.tri:
        ins = [sd[v] >= 0 for v in t]
        if all(ins):
            tri.append(list(t))
            continue
        if not any(ins):
            continue
        poly = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if ins[i]:
                poly.append(a)
            if ins[i] != ins[(i + 1) % 3]:
                poly.append(cut(a, b))
        for i in range(1, len(poly) - 1):
            tri.append([poly[0], poly[i], poly[i + 1]])
    tri = np.array(tri, np.int64).reshape(-1, 3)
    used = np.unique(tri)                      # points left on the other side are dropped
    idx = np.full(len(pos), -1)
    idx[used] = np.arange(len(used))
    return Mesh(np.array(pos)[used], np.array(nrm)[used], idx[tri])


def frame(P, I, normal=(0.0, 0.0, 1.0), fit=False):
    """Rows: across (x), along the bone (y, up), toward the viewer (z). The cut plane holds the bone's long axis and
    lies square to `normal` (the body's front-back direction for a
    coronal cut, its side-to-side direction for a sagittal one)."""
    # the bone's long axis: the straight line that best follows the middles of its cross-sections from end to end, the
    # ends counting more (a long bone's ends sit a little in front of or behind its shaft: the tibia's plateau behind,
    # the humerus' condyles in front; the textbooks' sections pass through the ends' middle)
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    C, W = [], []
    for yy in np.arange(y0 + 0.004, y1 - 0.003, 0.006):
        sc = section(P, I, 1, yy)
        if sc is not None and not sc.is_empty:
            bx = sc.bounds
            C.append(((bx[0] + bx[2]) / 2, yy, (bx[1] + bx[3]) / 2))
            W.append(3.0 if min(yy - y0, y1 - yy) < 0.1 * (y1 - y0) else 1.0)
    C, W = np.array(C), np.array(W)
    A = np.column_stack([np.ones(len(C)), C[:, 1]])
    kx = np.linalg.lstsq(A * W[:, None], C[:, 0] * W, rcond=None)[0]
    kz = np.linalg.lstsq(A * W[:, None], C[:, 2] * W, rcond=None)[0]
    ym = (y0 + y1) / 2
    org = np.array([kx[0] + kx[1] * ym, ym, kz[0] + kz[1] * ym])
    dax = np.array([kx[1], 1.0, kz[1]])
    dax /= np.linalg.norm(dax)
    n = np.array(normal, float)
    if fit:
        # a bowed bone (the radius): the plane that holds its curve, the one nearest to the asked direction
        w = np.linalg.svd((C - org) - np.outer((C - org) @ dax, dax))[2]
        v = w[1] - dax * (w[1] @ dax)          # least spread across the axis
        v /= np.linalg.norm(v)
        n = v if v @ n > 0 else -v
    n = n - dax * (n @ dax)
    n /= np.linalg.norm(n)
    xax = np.cross(dax, n)
    return np.vstack([xax, dax, n]), org


def long_bone_cut(lv, rng, glb_path, part, spec, half='back', window=None):
    """window: (end, length, times) = only that end of the back half ('top' or 'bottom', its length in metres), drawn
    `times` larger: the enlarged piece beside a thin bone's halves."""
    front = half == 'front'
    P0, I = read_part(glb_path, part)
    Q = np.eye(3)
    if spec.get('stand'):
        # a bone that lies askew in the body (hand, foot): stood upright first, and drawn `times` larger
        Q, times_ = spec['stand'](P0, I)
        P0 = (P0 - P0.mean(0)) @ Q.T * times_
        P0, I = refine(P0, I, h=lv['round'])        # the small bones' few flat facets rounded, as on the skull vault
    R, org = frame(P0, I, (0.0, 0.0, 1.0) if spec.get('stand') else spec.get('normal', (0.0, 0.0, 1.0)), spec.get('fit', False))
    P = (P0 - org) @ R.T
    # No long bone is straight front to back (the humerus' lower end leans forward, the radius bows), so a flat cut
    # would graze the canal or miss an end. The cut therefore follows the bone's own middle from end to end, like a saw
    # guided along it, and the halves are laid flat: each level is moved front-back by the (smooth) amount that brings
    # its middle onto the cut. Seen from the cut face nothing changes shape.
    mid = []
    for yy in np.arange(P[:, 1].min() + 0.004, P[:, 1].max() - 0.003, 0.006):
        sc = section(P, I, 1, yy)
        if sc is not None and not sc.is_empty:
            mid.append((yy, (sc.bounds[1] + sc.bounds[3]) / 2))
    mid = np.array(mid)
    ys = (mid[:, 0] - mid[:, 0].mean()) / np.ptp(mid[:, 0])
    kf = np.polyfit(ys, mid[:, 1], min(4, max(1, len(mid) // 3)))      # (a stubby toe bone has few levels)
    P[:, 2] -= np.polyval(kf, (P[:, 1] - mid[:, 0].mean()) / np.ptp(mid[:, 0]))
    if spec.get('stand'):
        # a small bone's uneven base: of the cuts within about 1.5 mm (real) of the middle, the one with the cleanest outline
        best = None
        for off in np.linspace(-0.0045, 0.0045, 13):
            o_ = section(P - [0, 0, off], I, 2, 0.0)
            gs = sorted(o_.geoms if hasattr(o_, 'geoms') else [o_], key=lambda g: -g.area)
            sm = smooth_outline(gs[0])
            loose = sum(g.area for g in gs[1:]) + (sum(g.area for g in sm.geoms) - max(g.area for g in sm.geoms) if hasattr(sm, 'geoms') else 0.0)
            sc_ = gs[0].area / gs[0].convex_hull.area - 2 * gs[0].length / gs[0].convex_hull.length - 20 * loose / gs[0].area - 6 * abs(off)
            if best is None or sc_ > best[0]:
                best = (sc_, off)
        P[:, 2] -= best[1]
    if front:
        P[:, 2] *= -1
        I = I[:, [0, 2, 1]]
    P[:, 1] -= P[:, 1].min()
    N = vertex_normals(P, I)
    L = P[:, 1].max()
    outline = section(P, I, 2, 0.0)
    outline = max(outline.geoms, key=lambda g: g.area) if hasattr(outline, 'geoms') else outline
    outline = smooth_outline(outline).simplify(lv['tol'] * 0.6)
    if hasattr(outline, 'geoms'):                    # rounding cut off a sharp corner: the bone itself is kept
        gs = sorted(outline.geoms, key=lambda g: -g.area)
        assert gs[1].area < 0.02 * gs[0].area, (part, [round(g.area * 1e6) for g in gs])
        outline = gs[0]
    xb = outline.bounds
    def local(d):          # a direction of the body (x toward its left, y up, z forward) in this half's frame
        v = R @ Q @ np.asarray(d, float)
        if front:
            v[2] *= -1
        return v / np.linalg.norm(v)
    # the bone is the right one: medial is toward the body's left
    ctx = {'L': L, 'xb': xb, 'xc': (xb[0] + xb[2]) / 2, 'P': P, 'outline': outline, 'front': front,
           'dir': local, 'ant': local((0, 0, 1)), 'med': local((1, 0, 0)), 'up': np.array([0.0, 1.0, 0.0])}
    spec['setup'](ctx)
    cart_t = lambda p, n: spec['cartilage'](p, n, ctx)
    ct = np.array([cart_t(p, n) for p, n in zip(P, N)])
    art_v = ct > 0.00015
    pos, nrm, tri, src = clip_back(P, N, I)
    ctp = np.zeros(len(pos))
    ctp[:len(P)] = ct
    for t_, s_ in zip(tri, src):
        for v_ in t_:
            if v_ >= len(P):
                ctp[v_] = max(ctp[v_], ct[I[s_]].mean())
    art_t = art_v[I[src]].sum(1) >= 2
    flat = np.isclose(pos[:, 2], 0)[:, None]

    def surf(sel, off):
        off = np.asarray(off)[:, None] if np.ndim(off) else off
        return Mesh(np.where(flat, pos + nrm * off * np.array([1, 1, 0]), pos + nrm * off), nrm, tri[sel])
    parts = {'bc_compact_bone': [surf(np.ones(len(tri), bool), 0.0)],
             'bc_periosteum': [surf(~art_t, PERI)],
             'bc_articular_cartilage': [surf(art_t, np.maximum(ctp, 0.0002))]}

    # the layers on the cut face
    ring_out = outline.buffer(PERI, join_style=1).difference(outline)
    dense = LineString(np.array(outline.exterior.coords)).segmentize(0.0006)
    circles, near_art = [], []
    for q in np.array(dense.coords):
        t = cart_t(np.array([q[0], q[1], 0.0]), _plane_normal(outline, q))
        if t > 0.00015:
            circles.append(Point(q).buffer(t, quad_segs=3))
            near_art.append(Point(q).buffer(0.0012, quad_segs=2))
    cart_ring = unary_union(circles).difference(outline) if circles else Polygon()
    peri_ring = ring_out.difference(unary_union(near_art)) if near_art else ring_out

    y_s0, y_s1 = spec['shaft'][0] * L, spec['shaft'][1] * L
    t_mid, t_end = spec['wall'], spec.get('shell', 0.0007)

    def wall_t(q):
        x, y = q
        if y < y_s0:
            return t_end + (t_mid - t_end) * smooth(y_s0 * 0.35, y_s0 + 0.03 * L, y)
        if y <= y_s1:
            return t_mid
        return t_end + (t_mid - t_end) * (1 - smooth(y_s1 - 0.03 * L, y_s1 + (L - y_s1) * 0.65, y))
    if spec.get('wall_part'):
        # the wall as a part of the bone's width where the shaft is narrowest (measured on CT and X-ray, facts_research_4.json)
        ws = [outline.intersection(box(-1, yy, 1, yy + 0.0005)).bounds for yy in np.linspace(y_s0, y_s1, 25)]
        t_mid = max(t_end, spec['wall_part'] * min(b[2] - b[0] for b in ws))
    inn = [q - _plane_normal(outline, q)[:2] * wall_t(q) for q in np.array(dense.coords)[:-1]]
    inner = Polygon(inn).buffer(0)
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    inner = inner.intersection(outline.buffer(-0.0006))
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    inner = smooth_outline(inner, 0.0008)
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    compact_face = outline.difference(inner)

    # marrow cavity: the shaft's canal, its ends ragged where the spongy bone of the metaphyses begins
    top_edge = [(x, y_s1 + 0.004 * math.sin(x * 420) + 0.002 * math.sin(x * 1300)) for x in np.linspace(xb[0], xb[2], 30)]
    bot_edge = [(x, y_s0 + 0.004 * math.sin(x * 380 + 1) + 0.002 * math.sin(x * 1100)) for x in np.linspace(xb[2], xb[0], 30)]
    cav_box = Polygon(list(bot_edge[::-1]) + list(top_edge[::-1])).buffer(0)
    cavity = inner.buffer(-ENDO, join_style=1).intersection(cav_box)
    ro = 0.0012 if spec.get('trab', 1.0) >= 1.0 else 0.0004      # a thin bone's canal is narrow: it must stay in one piece
    cavity = cavity.buffer(-ro, join_style=1).buffer(ro, join_style=1)
    cavity = max(cavity.geoms, key=lambda g: g.area) if hasattr(cavity, 'geoms') else cavity
    if spec.get('cav_part'):
        # a tip bone's marrow cavity is small: a narrow space in the middle of its spongy bone
        mid_, wid_ = [], []
        for yy in np.linspace(cavity.bounds[1], cavity.bounds[3], 24):
            b = inner.intersection(box(-1, yy - 0.0002, 1, yy + 0.0002)).bounds
            mid_.append(((b[0] + b[2]) / 2, yy))
            wid_.append((b[2] - b[0]) * spec['cav_part'] / 2)
        band = Polygon([(m[0] - w, m[1]) for m, w in zip(mid_, wid_)] + [(m[0] + w, m[1]) for m, w in zip(mid_, wid_)][::-1])
        cavity = cavity.intersection(band).buffer(-ro, join_style=1).buffer(ro, join_style=1)
        cavity = max(cavity.geoms, key=lambda g: g.area) if hasattr(cavity, 'geoms') else cavity
    if spec.get('no_cavity'):
        cavity = Polygon()
    endo = cavity.buffer(ENDO, join_style=1).difference(cavity).intersection(inner)

    lines = spec['elines'](ctx)
    eline = unary_union([LineString(l).buffer(spec.get('eline', 0.0004), cap_style=2) for l in lines]).intersection(inner)
    spongy = inner.difference(cavity.buffer(ENDO, join_style=1)).difference(eline.buffer(0.0002))

    # trabeculae: plates square to the joint surfaces at both ends, fading into the shaft's canal, with cross-ties and a
    # sparse network between them; any fans a bone has of its own come from its spec. Drawn about 3 times thicker and
    # further apart than real, as on the femur.
    sp, st = lv['trab_sp'] * spec.get('trab', 1.0), lv['trab_st'] * spec.get('trab', 1.0)
    curves = [np.asarray(c) for c in spec.get('fans', lambda c_, i_: [])(ctx, inner)]
    # the plates rise from the shaft's wall and spread out under the whole joint surface (the wide end is carried on
    # the narrow shaft), so they lean outward toward the end
    def rowx(poly, yy):
        r = poly.intersection(box(-1, yy, 1, yy + 0.0005))
        return (xb[0], xb[2]) if r.is_empty else (r.bounds[0], r.bounds[2])
    through = spec.get('cav_part') or spec.get('no_cavity')
    if through:
        # no wide canal: the plates run on from one end to the other, beside the small cavity, spreading where the bone widens
        lv_y = np.linspace(-0.004, L + 0.004, 30)
        rows = [rowx(inner, min(max(yy, inner.bounds[1] + 0.001), inner.bounds[3] - 0.001)) for yy in lv_y]
        # (past its widest level an end only rounds off: the plates go straight on to the joint surface)
        i0 = max(range(0, 15), key=lambda i: rows[i][1] - rows[i][0])
        i1 = max(range(15, 30), key=lambda i: rows[i][1] - rows[i][0])
        rows = [rows[min(max(i, i0), i1)] for i in range(30)]
        wmin = min(b - a for (a, b), yy in zip(rows, lv_y) if y_s0 < yy < y_s1)
        wmax = max(b - a for a, b in rows)
        n = max(2, int(wmin / (sp * 1.5)))
        for k in range(n + 1):
            u = 0.06 + 0.88 * k / n + rng.uniform(-0.02, 0.02)
            curves.append(np.array([(a + (b - a) * u, yy) for (a, b), yy in zip(rows, lv_y)]))
            if k < n:                                    # the wider ends hold more plates, rising between these
                for e0_, e1_ in ((0, 12), (18, 30)):
                    m_ = int((max(b - a for a, b in rows[e0_:e1_]) / wmin - 1) + 0.5)
                    for j in range(m_):
                        uu = u + 0.88 / n * (j + 1) / (m_ + 1)
                        cut_ = int(rng.integers(0, 4))
                        rr = list(zip(rows, lv_y))[e0_:e1_ - cut_] if e0_ == 0 else list(zip(rows, lv_y))[e0_ + cut_:e1_]
                        curves.append(np.array([(a + (b - a) * uu, yy) for (a, b), yy in rr]))
    for y_w, y_e, y_j in () if through else ((y_s0, 0.0, -0.005), (y_s1, L, L + 0.005)):
        a0, a1 = rowx(inner, y_w)
        e0, e1 = rowx(inner, y_w + (y_e - y_w) * 0.75)
        am = (a0 + a1) / 2
        n = max(4, int((e1 - e0) / (sp * 1.8)))
        for k in range(n + 1):
            u = k / n
            xe = e0 + (e1 - e0) * u + rng.uniform(-0.0004, 0.0004)
            xw = (a0 + (am - a0) * (u / 0.5) ** 1.6) if u < 0.5 else (a1 - (a1 - am) * ((1 - u) / 0.5) ** 1.6)
            yw = y_w + (y_w - y_e) * rng.uniform(-0.05, 0.25) * (1 - abs(2 * u - 1))
            pts = [[xw, yw], [xw + (xe - xw) * 0.35, yw + (y_e - yw) * 0.45], [xe, y_w + (y_e - y_w) * 0.8], [xe, y_j]]
            curves.append(_spline([np.array(p + [0.0]) for p in pts], 16)[:, :2])
    struts = unary_union([LineString(c).buffer(st / 2, quad_segs=1) for c in curves if len(c) >= 2])
    ties = []
    for x in np.arange(xb[0] + sp * 0.5, xb[2] - sp, sp * 1.8):
        for y0_, y1_ in ((0.004, L),) if through else ((0.004, y_s0 + 0.02 * L), (y_s1 - 0.02 * L, L)):
            for yy in np.arange(y0_, y1_, sp * 2.2):
                if rng.uniform() < 0.6:
                    ya = yy + rng.uniform(-0.6, 0.6) * sp
                    ties.append(LineString([(x, ya), (x + sp * 1.8, ya + rng.uniform(-0.3, 0.3) * sp)]).buffer(st * 0.4, quad_segs=1))
    bg_zone = spongy.intersection(unary_union([box(-1, y_s0 - 0.03 * L, 1, y_s0 + 0.06 * L), box(-1, y_s1 - 0.06 * L, 1, y_s1 + 0.03 * L)]))
    bg_holes = trabecular_holes(bg_zone, sp * 2.6, st * 0.7, 1.0, rng) if not bg_zone.is_empty else Polygon()
    e_ = st * 0.43                  # (its zone's own border is left out: a straight line there would read as a growth line)
    bg_in = unary_union([box(-1, y_s0 - 0.03 * L + e_, 1, y_s0 + 0.06 * L - e_), box(-1, y_s1 - 0.06 * L + e_, 1, y_s1 + 0.03 * L - e_)])
    struts = unary_union([struts] + ([] if through else [bg_zone.difference(bg_holes).intersection(bg_in)]) + ([unary_union(ties)] if ties else [])).intersection(spongy)
    holes = spongy.difference(struts)
    holes = unary_union([g for g in (holes.geoms if hasattr(holes, 'geoms') else [holes]) if g.area > (st * 0.8) ** 2])
    spongy_face = spongy.difference(holes)

    red_zone = spec.get('red', lambda c_: None)(ctx)
    red_holes = holes.intersection(red_zone) if red_zone is not None else Polygon()
    yellow_holes = holes.difference(red_zone) if red_zone is not None else holes
    D = 0.0018
    S = lambda g: g.simplify(lv['tol'] * 0.5, preserve_topology=True)
    parts['bc_periosteum'].append(prism(S(peri_ring), -D, 0.0))
    parts['bc_articular_cartilage'].append(prism(S(cart_ring), -D, 0.0))
    parts['bc_compact_bone'].append(prism(S(compact_face), -D, 0.0))
    parts['bc_spongy_bone'] = [prism(S(spongy_face), -D, 0.0, bottom=False)]
    if not red_holes.is_empty:
        parts['bc_red_marrow'] = [prism(red_holes, -D, -0.0006, bottom=False, walls=False)]
    parts['bc_yellow_marrow'] = [prism(yellow_holes, -D, -0.0006, bottom=False, walls=False)]
    parts['bc_endosteum'], parts['bc_epiphyseal_line'] = [], []
    if not cavity.is_empty:
        parts['bc_endosteum'] = [prism(S(endo), -D, 0.0)]
        parts['bc_yellow_marrow'].insert(0, prism(S(cavity), -D, -0.0002))
    if not eline.is_empty:
        parts['bc_epiphyseal_line'] = [prism(S(eline), -D, 0.0)]
    cx = (xb[0] + xb[2]) / 2

    def finish(parts):
        out = {k: merge(vv) for k, vv in parts.items() if vv}
        for k, m in out.items():
            if front:
                p_ = m.pos.copy()
                p_[:, 0] = -(p_[:, 0] - cx)
                n_ = m.nrm.copy()
                n_[:, 0] *= -1
                out[k] = Mesh(p_, n_, m.tri[:, [0, 2, 1]])
            else:
                m.pos[:, 0] -= cx
        return out

    if window:
        # one end of this half, enlarged: every layer cut off at the same level, the broken end closed with bone
        end, length, times = window
        y0 = L - length if end == 'top' else length
        keep = box(-1, y0, 1, L + 1) if end == 'top' else box(-1, -1, 1, y0)
        out = {}
        for k, vv in parts.items():
            m = clip_y(merge(vv), y0, end == 'top')
            if len(m.tri):
                out[k] = [m]
        sec = section(P, I, 1, y0)                      # the bone's cross-section there, in (x, z)
        sec = sec.intersection(box(-1, -1, 1, 0.0))
        if not sec.is_empty:
            cap = prism(sec, 0.0, 0.0005)
            sgn = -1.0 if end == 'top' else 1.0
            cp = np.column_stack([cap.pos[:, 0], y0 + sgn * cap.pos[:, 2], cap.pos[:, 1]])
            cn = np.column_stack([cap.nrm[:, 0], sgn * cap.nrm[:, 2], cap.nrm[:, 1]])
            capm = Mesh(cp, cn, cap.tri.copy())
            capm.oriented()
            out['bc_compact_bone'].append(capm)
        res = {}
        ym = (y0 + L) / 2 if end == 'top' else y0 / 2
        for k, vv in out.items():
            m = merge(vv)
            m.pos = (m.pos - [cx, ym, 0.0]) * times + [0.0, L / 2, 0.0]
            res[k] = m
        return res

    # the nutrient foramen lies on one surface only: on the half that holds it (spec foramen side)
    fo = spec.get('foramen')
    if fo is None and front:
        return finish(parts)
    if fo is not None and (fo['side'] == 'front') != front:
        return finish(parts)

    # the artery slants through the wall away from the bone's growing end (spec dir: +1 up, -1 down) and splits in the
    # marrow cavity into a branch up and one down
    if fo is not None:
        y_f, dr = fo['y'] * L, fo['dir']
        if fo.get('edge'):
            # the foramen lies on a surface that the cut passes through (spec edge: that surface's direction in the body):
            # the canal shows on the cut face itself
            e = local(fo['edge'])
            ex = np.array([q for q in np.array(dense.coords) if abs(q[1] - y_f) < 0.004])
            q = ex[np.argmax(ex[:, 0] * e[0])]
            f = np.array([q[0], q[1], 0.0006])
            fn = _plane_normal(outline, q)
            fn = np.array([fn[0], fn[1], 0.0]) / np.linalg.norm(fn[:2])
        else:
            # on the surface facing away from the cut, toward the side the spec names (bias: a direction in the body)
            bias = local(fo['bias']) if fo.get('bias') is not None else np.zeros(3)
            zmin = pos[np.abs(pos[:, 1] - y_f) < 0.012][:, 2].min()
            back = [(i, p) for i, p in enumerate(pos) if abs(p[1] - y_f) < 0.012 and p[2] < zmin * 0.45]
            i_f = min(back, key=lambda ip: ip[1][2] / abs(zmin) - 1.5 * (ip[1][0] - cx) * bias[0] / max(1e-6, (xb[2] - xb[0]) / 2))[0]
            f, fn = pos[i_f], nrm[i_f]
        u = np.cross(fn, [0, 1.0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(fn, u)
        rr = spec.get('for_r', 0.0008)
        ring = [f + fn * (PERI + 0.0003) + (u * math.cos(a) + v * math.sin(a) * 1.3) * rr for a in np.linspace(0, 2 * math.pi, lv['ring'] // 2)]
        ring.append(ring[0])
        parts['bc_nutrient_foramen'] = [tube(ring, 0.0003, lv['tsides'], caps=False)]
        y_in = f[1] + 0.012 * dr
        cav_x = cavity.intersection(box(-1, y_in, 1, y_in + 0.0005)).centroid.x
        entry = np.array([cav_x, y_in, 0.0004])
        ko = spec.get('art_out', spec.get('art_r', 1.0))
        path = [f + fn * 0.03 * ko + [0, -0.02 * dr * ko, 0], f + fn * 0.012 * ko + [0, -0.004 * dr * ko, 0], f, f + (entry - f) * 0.5, entry]
        ar = spec.get('art_r', 1.0)
        art = [tube(_spline(path, 28), 0.0007 * ar, lv['tsides'])]
        cb = cavity.bounds
        Z = 0.0004

        def row_at(yy):
            r = cavity.intersection(box(-1, yy, 1, yy + 0.0005))
            return None if r.is_empty else r.bounds
        for sgn in (1, -1):
            y_end = (cb[3] - 0.004) if sgn > 0 else (cb[1] + 0.004)
            n = max(3, int(abs(y_end - entry[1]) / 0.006))
            pts = [entry]
            for k in range(1, n + 1):
                yy = entry[1] + (y_end - entry[1]) * k / n
                rb = row_at(yy)
                if rb is None:
                    break
                pts.append([(rb[0] + rb[2]) / 2 + 0.0005 * math.sin(k * 0.9 + sgn), yy, Z])
            if len(pts) < 3:
                continue
            trunk = _spline(pts, 40)
            art.append(tube(trunk, np.linspace(0.00055, 0.0003, len(trunk)) * ar, lv['tsides']))
            for j, i in enumerate(range(5, len(trunk) - 4, 4)):
                p0 = trunk[i]
                rb = row_at(p0[1])
                if rb is None:
                    continue
                side = rb[0] + 0.0004 if j % 2 == 0 else rb[2] - 0.0004
                p2 = np.array([side, p0[1] + sgn * 0.003, Z])
                art.append(tube(_spline([p0, (p0 + p2) / 2 + [0, sgn * 0.0005, 0], p2], 10), np.linspace(0.00024, 0.00015, 10), max(4, lv['tsides'] - 2)))
            tip = trunk[-1]
            for dx in (-0.0035, 0.0, 0.0035):
                art.append(tube(_spline([tip, tip + [dx * 0.4, sgn * 0.004, 0], tip + [dx, sgn * 0.008, 0]], 10), np.linspace(0.00028, 0.00015, 10), max(4, lv['tsides'] - 2)))
        parts['bc_nutrient_artery'] = art

    # brackets beside the bone: the zones on one side, the marrow cavity on the other
    xl, xm = xb[0] - 0.012, xb[2] + 0.012
    y_d, y_p = ctx['y_d'], ctx['y_p']

    def bracket(y0, y1, x, tick):
        pts = [[x + tick, y0, 0.0], [x, y0, 0.0], [x, y1, 0.0], [x + tick, y1, 0.0]]
        fine = []
        for a, b in zip(pts[:-1], pts[1:]):
            for t in np.linspace(0, 1, 6)[:-1]:
                fine.append(np.array(a) * (1 - t) + np.array(b) * t)
        fine.append(np.array(pts[-1]))
        return tube(fine, 0.0012, lv['tsides'])
    g = 0.0025
    cb = cavity.bounds
    # an end without an epiphysis of its own (y_d or y_p None: a metacarpal's base, a finger bone's head) has no bracket:
    # it grew from the shaft's centre (the epiphysis' card says which end has one)
    ep, me = [], []
    if y_d is not None:
        ep.append(bracket(0.002, y_d - g / 2, xl, 0.006))
        me.append(bracket(y_d + g / 2, y_s0 - g / 2, xl, 0.006))
    if y_p is not None:
        ep.append(bracket(y_p + g / 2, L - 0.002, xl, 0.006))
        me.append(bracket(y_s1 + g / 2, y_p - g / 2, xl, 0.006))
    parts['bc_epiphysis'], parts['bc_metaphysis'] = ep, me
    parts['bc_diaphysis'] = [bracket(y_s0 + g / 2, y_s1 - g / 2, xl, 0.006)]
    parts['bc_marrow_cavity'] = []
    if not cavity.is_empty:
        t = min(0.004, 0.15 * (cb[3] - cb[1]))
        parts['bc_marrow_cavity'] = [bracket(cb[1] + t, cb[3] - t, xm, -0.006)]
    return finish(parts)


# ------------------------------------------------------------------ tibia
def _tibia_setup(c):
    P, L = c['P'], c['L']
    top = P[P[:, 1] > L - 0.02]
    c['x_emi'] = top[top[:, 1].argmax(), 0]                      # the intercondylar eminence
    low = P[P[:, 1] < 0.03]
    c['x_mal'] = low[low[:, 1].argmin(), 0]                      # the medial malleolus' tip
    c['m'] = 1.0 if c['x_mal'] > c['xc'] else -1.0               # which way is medial
    mid = low[np.abs(low[:, 0] - (c['xc'] - c['m'] * 0.004)) < 0.008]
    c['y_plaf'] = float(np.percentile(mid[:, 1], 10)) if len(mid) else 0.012   # the inferior articular surface's level
    c['y_d'] = c['y_plaf'] + 0.011
    c['y_p'] = L - 0.019


def _tibia_cartilage(p, n, c):
    L = c['L']
    # upper surfaces of the two condyles (the tibial plateau); none on the intercondylar area between them
    if p[1] > L - 0.016 and n[1] > 0.6:
        if abs(p[0] - c['x_emi']) < 0.0075:
            return 0.0
        return 0.003 * smooth(0.6, 0.9, n[1]) * smooth(0.0075, 0.012, abs(p[0] - c['x_emi']))
    # inferior articular surface (for the talus) and the lateral face of the medial malleolus
    if p[1] < c['y_plaf'] + 0.004 and n[1] < -0.6 and (p[0] - c['x_mal']) * c['m'] < -0.004:
        return 0.0015 * smooth(0.6, 0.85, -n[1])
    if p[1] < c['y_plaf'] + 0.001 and n[0] * c['m'] < -0.6:
        return 0.0012
    return 0.0


def _tibia_elines(c):
    L, xb, xc = c['L'], c['xb'], c['xc']
    hw = (xb[2] - xb[0]) / 2
    # upper: nearly level, a little below the plateau, dipping slightly toward both sides
    up = [(x, c['y_p'] + 0.002 * math.cos((x - xc) / hw * math.pi * 1.5) - 0.002 * ((x - xc) / hw) ** 2) for x in np.linspace(xb[0], xb[2], 60)]
    # lower: level above the inferior articular surface, the medial malleolus below it (part of the lower epiphysis)
    lo = [(x, c['y_d'] + 0.0012 * math.sin((x - xc) / hw * math.pi * 2)) for x in np.linspace(xb[0], xb[2], 60)]
    return [up, lo]


TIBIA = {'limb': 'lower', 'gap': 0.105, 'setup': _tibia_setup, 'cartilage': _tibia_cartilage, 'elines': _tibia_elines,
         'shaft': (0.17, 0.80), 'wall': 0.0048, 'foramen': {'y': 0.66, 'dir': -1, 'side': 'back'}}


def _level_line(c, y, wave=0.0012, bend=0.0):
    xb, xc = c['xb'], c['xc']
    hw = (xb[2] - xb[0]) / 2
    return [(x, y + wave * math.sin((x - xc) / hw * math.pi * 2) + bend * ((x - xc) / hw) ** 2) for x in np.linspace(xb[0], xb[2], 60)]


# ------------------------------------------------------------------ fibula
def _fibula_setup(c):
    c['y_p'], c['y_d'] = c['L'] - 0.019, 0.026


def _fibula_cartilage(p, n, c):
    L = c['L']
    # the head's facet for the tibia's lateral condyle faces up, forward and medially
    d = c['up'] * 0.75 + c['med'] * 0.5 + c['ant'] * 0.43
    if p[1] > L - 0.017 and n @ d / np.linalg.norm(d) > 0.72:
        return 0.0012
    # the lateral malleolus' facet for the talus faces medially
    if p[1] < 0.024 and p[1] > 0.004 and n @ c['med'] > 0.72:
        return 0.0012
    return 0.0


FIBULA = {'limb': 'lower', 'gap': 0.05, 'window': ('top', 0.075, 3.0), 'piece_x': 0.135, 'setup': _fibula_setup, 'cartilage': _fibula_cartilage,
          'elines': lambda c: [_level_line(c, c['y_p'], 0.0008), _level_line(c, c['y_d'], 0.0008)],
          'shaft': (0.13, 0.86), 'wall': 0.0030, 'trab': 0.6, 'art_r': 0.6, 'for_r': 0.0006,
          'foramen': {'y': 0.50, 'dir': -1, 'side': 'back'}}


# ------------------------------------------------------------------ humerus
def _humerus_setup(c):
    P, L = c['P'], c['L']
    m = 1.0 if c['med'][0] > 0 else -1.0
    c['m'] = m
    top = P[P[:, 1] > L - 0.05]
    c['x_ax'] = float(np.median(P[(P[:, 1] > 0.4 * L) & (P[:, 1] < 0.6 * L)][:, 0]))
    c['y_p'], c['y_d'] = L - 0.030, 0.024
    low = P[P[:, 1] < 0.03]
    c['x_lo'] = (low[:, 0].min(), low[:, 0].max())


def _humerus_cartilage(p, n, c):
    L, m = c['L'], c['m']
    # the head: a half ball facing medially, up and a little back
    d = c['med'] * 0.72 + c['up'] * 0.62 - c['ant'] * 0.3
    d = d / np.linalg.norm(d)
    if p[1] > L - 0.048 and (p[0] - c['x_ax']) * m > 0.002:
        k = n @ d
        if k > 0.25:
            return 0.0018 * smooth(0.25, 0.55, k)
    # the lower end: the capitulum (lateral) and the trochlea (medial); the epicondyles carry none
    if p[1] < 0.021:
        lo, hi = c['x_lo']
        w = hi - lo
        u = (p[0] - lo) / w if m > 0 else (hi - p[0]) / w          # 0 lateral edge .. 1 medial edge
        if 0.20 < u < 0.80 and (n[1] < 0.25):
            if u < 0.48 and n @ c['ant'] < -0.3:                    # the capitulum does not reach the back
                return 0.0
            return 0.0012 * smooth(0.20, 0.27, u) * (1 - smooth(0.74, 0.80, u))
    return 0.0


def _humerus_elines(c):
    L, xb, m = c['L'], c['xb'], c['m']
    # upper: tent-shaped, its top under the head's middle, lower at the greater tubercle and at the head's lower edge
    xs = np.linspace(xb[0], xb[2], 60)
    w = xb[2] - xb[0]
    up = []
    for x in xs:
        u = (x - xb[0]) / w if m > 0 else (xb[2] - x) / w             # 0 lateral .. 1 medial
        up.append((x, L - 0.036 + 0.014 * math.exp(-((u - 0.5) / 0.3) ** 2) - 0.006 * smooth(0.6, 1.0, u)))
    return [up, _level_line(c, c['y_d'], 0.001)]


def _humerus_red(c):
    # adult red marrow may stay in the upper end (the cards' fact): in the metaphysis, under the upper epiphyseal line
    L, xb = c['L'], c['xb']
    line = _humerus_elines(c)[0]
    return Polygon(line + [(xb[2] + 0.01, L - 0.085), (xb[0] - 0.01, L - 0.085)]).buffer(0)


HUMERUS = {'limb': 'upper', 'gap': 0.095, 'setup': _humerus_setup, 'cartilage': _humerus_cartilage, 'elines': _humerus_elines,
           'red': _humerus_red, 'shaft': (0.20, 0.76), 'wall': 0.0042,
           'foramen': {'y': 0.44, 'dir': -1, 'side': 'front', 'bias': (1, 0, 0)}}


# ------------------------------------------------------------------ radius
def _radius_setup(c):
    c['y_p'], c['y_d'] = c['L'] - 0.012, 0.017
    low = c['P'][c['P'][:, 1] < 0.02]
    c['x_sty'] = low[low[:, 1].argmin(), 0]                          # the styloid process' tip


def _radius_cartilage(p, n, c):
    L = c['L']
    # the head: its cupped top (for the capitulum) and its rim all round (for the ulna's radial notch and the annular ligament)
    if p[1] > L - 0.011 and (n[1] > 0.55 or (abs(n[1]) < 0.45 and p[1] > L - 0.009)):
        return 0.0010
    # the lower end: the carpal articular surface (faces down) and the ulnar notch (faces medially)
    if p[1] < 0.013 and n[1] < -0.6 and abs(p[0] - c['x_sty']) > 0.004:
        return 0.0010
    if p[1] < 0.014 and p[1] > 0.003 and n @ c['med'] > 0.75:
        return 0.0010
    return 0.0


RADIUS = {'limb': 'upper', 'gap': 0.06, 'window': ('bottom', 0.06, 3.0), 'piece_x': 0.15, 'setup': _radius_setup, 'cartilage': _radius_cartilage,
          'elines': lambda c: [_level_line(c, c['y_p'], 0.0005), _level_line(c, c['y_d'], 0.0008)],
          'shaft': (0.16, 0.86), 'wall': 0.0028, 'trab': 0.6, 'art_r': 0.6, 'for_r': 0.0006,
          'foramen': {'y': 0.66, 'dir': 1, 'side': 'front'}}


# ------------------------------------------------------------------ ulna (cut front to back, through the trochlear notch)
def _ulna_setup(c):
    P, L = c['P'], c['L']
    a = c['ant']
    top = P[P[:, 1] > L - 0.07]
    i = np.argmax(top @ a)
    c['y_cor'] = float(top[i, 1])                                    # the coronoid process' tip
    c['y_p'], c['y_d'] = L - 0.014, 0.012


def _ulna_cartilage(p, n, c):
    L = c['L']
    # the trochlear notch, from the olecranon's beak to the coronoid process' tip, faces forward
    if c['y_cor'] - 0.002 < p[1] < L - 0.003 and n @ c['ant'] > 0.35:
        return 0.0010
    # the radial notch on the coronoid process' lateral side
    if abs(p[1] - c['y_cor'] + 0.004) < 0.007 and n @ c['med'] < -0.8 and (p - c['P'].mean(0)) @ c['ant'] > 0:
        return 0.0010
    # the head: its lower surface (for the articular disc) and its lateral rim (for the radius' ulnar notch)
    if p[1] < 0.008 and (n[1] < -0.6 or n @ c['med'] < -0.7) and (p - c['P'][c['P'][:, 1] < 0.01].mean(0)) @ c['ant'] > -0.003:
        return 0.0010
    return 0.0


def _ulna_elines(c):
    # upper: across the olecranon near its top, slanting; lower: across the head
    L = c['L']
    xb = c['xb']
    s = 1.0 if c['ant'][0] > 0 else -1.0
    hw = (xb[2] - xb[0]) / 2
    up = [(x, c['y_p'] + s * 0.004 * (x - c['xc']) / hw) for x in np.linspace(xb[0], xb[2], 60)]
    return [up, _level_line(c, c['y_d'], 0.0005)]


ULNA = {'limb': 'upper', 'gap': 0.06, 'normal': (1.0, 0.0, 0.0), 'window': ('top', 0.07, 3.0), 'piece_x': 0.15, 'setup': _ulna_setup,
        'cartilage': _ulna_cartilage, 'elines': _ulna_elines,
        'shaft': (0.14, 0.80), 'wall': 0.0028, 'trab': 0.6, 'art_r': 0.6, 'art_out': 0.3, 'for_r': 0.0006,
        'foramen': {'y': 0.66, 'dir': 1, 'side': 'back', 'edge': (0, 0, 1)}}

SPECS = {'tibia': TIBIA, 'fibula': FIBULA, 'humerus': HUMERUS, 'radius': RADIUS, 'ulna': ULNA}


# ------------------------------------------------------------------ hand and foot: a ray (metacarpal or metatarsal with
# its finger's or toe's bones), each bone cut lengthwise along its own middle, laid end to end, base up
RAY_K = 3.0          # drawn this many times larger than real (the cards say so)
RAY_GAP = 0.010      # space between two bones of a ray


def _own_flat(T, tris, levels):
    """How far (radians) a bone standing along y is rolled about its length: finger and toe bones are wider than thick,
    most clearly just above the head's two condyles (the tip bones: at the base). Sections count by how flat they are."""
    lo, ht = T[:, 1].min(), np.ptp(T[:, 1])
    c = s = 0.0
    for f_ in levels:
        sc = section(T, tris, 1, lo + f_ * ht)
        if sc is None or sc.is_empty:
            continue
        sc = max(sc.geoms, key=lambda g: g.area) if hasattr(sc, 'geoms') else sc
        q = np.array(sc.segmentize(0.0002).exterior.coords)[:-1]
        ev, V = np.linalg.eigh(np.cov((q - q.mean(0)).T))
        a, w = math.atan2(V[1, 1], V[0, 1]), math.sqrt(ev[1] / ev[0]) - 1.0
        c += w * math.cos(2 * a)
        s += w * math.sin(2 * a)
    return math.atan2(s, c) / 2


def _stand(distal, toward, flat=None):
    """Rows of the upright frame: base up, `toward` (a direction of the body) facing the viewer; flat: the levels at
    which the bone shows which way it is flat (it is then turned to that side: the lesser toes lie rolled in the foot)."""
    def f(P0, tris):
        # the bone's length: the line through the middles of its shaft's cross-sections (its longest spread, or its
        # ends' corners, would run askew in a stubby bone such as the big toe's first)
        d = distal / np.linalg.norm(distal)
        for _ in range(5):
            u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.8 else [0.0, 1.0, 0.0])
            u /= np.linalg.norm(u)
            B = np.vstack([u, d, np.cross(u, d)])
            T = P0 @ B.T
            lo, ht = T[:, 1].min(), np.ptp(T[:, 1])
            C = []
            for f_ in np.linspace(0.3, 0.7, 9):
                sc = section(T, tris, 1, lo + f_ * ht)
                if sc is not None and not sc.is_empty:
                    C.append((sc.centroid.x, lo + f_ * ht, sc.centroid.y))
            C = np.array(C)
            v = np.array([np.polyfit(C[:, 1], C[:, 0], 1)[0], 1.0, np.polyfit(C[:, 1], C[:, 2], 1)[0]]) @ B
            d = d + v / np.linalg.norm(v)
            d /= np.linalg.norm(d)
        up = -d
        z = np.asarray(toward, float)
        z = z - up * (z @ up)
        z /= np.linalg.norm(z)
        if flat is not None:
            x = np.cross(up, z)
            a = _own_flat(P0 @ np.vstack([x, up, z]).T, tris, flat)
            z = z * math.cos(a) - x * math.sin(a)
        return np.vstack([np.cross(up, z), up, z]), RAY_K
    return f


# The wall of each small bone as a part of its width where the shaft is narrowest, by ray 1..5 (facts_research_4.json,
# "measures": which are measured and which are set between measured neighbours).
WALL_PART = {
    (False, 'meta'): (0.185, 0.30, 0.29, 0.28, 0.235), (False, 'prox'): (0.24, 0.29, 0.29, 0.29, 0.31),
    (False, 'mid'): (None, 0.29, 0.29, 0.33, 0.32), (False, 'dist'): (0.20, 0.22, 0.22, 0.22, 0.22),
    (True, 'meta'): (0.115, 0.20, 0.23, 0.25, 0.265), (True, 'prox'): (0.17, 0.25, 0.27, 0.27, 0.285),
    (True, 'mid'): (None, 0.20, 0.20, 0.20, 0.12), (True, 'dist'): (0.075, 0.11, 0.11, 0.11, 0.11)}


def _ray_bone(kind, n, foot, distal, toward, palm):
    """kind: meta | prox | mid | dist; n: the ray's number; palm: the direction the palm or sole faces."""
    epi_head = kind == 'meta' and n != 1     # growth end: the head of metacarpals/metatarsals 2-5, else the base
    d_epi = {'meta': 0.030, 'prox': 0.016, 'mid': 0.012, 'dist': 0.010}[kind]
    # the little toe's middle bone: a nearly square block, no longer than it is wide, spongy inside; whether it has a
    # growth end of its own is disputed, so none is drawn
    block = foot and kind == 'mid' and n == 5

    def setup(c):
        L = c['L']
        d = min(d_epi, 0.2 * L)
        c['y_d'], c['y_p'] = (None, None) if block else (d, None) if epi_head else (None, L - d)
        c['pal'] = c['dir'](palm)
        if foot and kind == 'meta' and n == 5:
            top = c['P'][c['P'][:, 1] > 0.75 * L]
            s_ = np.sign(c['med'][0])
            lo, hi = (top[:, 0] * s_).min(), (top[:, 0] * s_).max()
            c['from_lat'] = lambda p: (p[0] * s_ - lo) / (hi - lo)          # 0 = the tuberosity's side, 1 = the fourth's

    def cartilage(p, nn, c):
        L = c['L']
        db = min(0.022, 0.2 * L)
        if foot and kind == 'meta' and n == 5 and p[1] > 0.7 * L:
            # the surface for the cuboid is cut slantwise beside the tuberosity, which itself carries none; the small
            # surface for the fourth metatarsal lies on the side next to it
            u = c['from_lat'](p)
            if u > 0.36 and nn @ (c['up'] * 0.86 + c['med'] * 0.51) > 0.72 and p[1] > 0.80 * L:
                return 0.0018 * smooth(0.72, 0.85, nn @ (c['up'] * 0.86 + c['med'] * 0.51)) * smooth(0.36, 0.44, u)
            return 0.0015 if u > 0.7 and nn @ c['med'] > 0.85 and p[1] > L - 0.055 else 0.0
        if p[1] > L - db and nn[1] > 0.55:                                    # the base's joint surface
            return 0.0018 * smooth(0.55, 0.8, nn[1])
        if kind == 'meta' and p[1] > L - 0.030 and n != 1:                     # facets for the neighbouring bases
            s = nn @ c['med']
            if (s > 0.85 and n < 5 and not foot) or (s < -0.85 and n > 2 and not foot):
                return 0.0015
            if foot and ((s > 0.85 and n > 2) or (s < -0.85 and n < 5)):
                return 0.0015
        if kind != 'dist' and p[1] < min(0.030, 0.22 * L):                     # the head, reaching further on the palm's side
            k = -nn[1] * 0.85 + max(0.0, nn @ c['pal']) * 0.5
            if k > 0.5:
                return 0.0018 * smooth(0.5, 0.75, k)
        return 0.0

    def elines(c):
        if block:
            return []
        # along the end it belongs to: a base that slants (the big toe's first bone) has a slanting growth line
        o, L, xb = c['outline'], c['L'], c['xb']
        d = c['y_d'] if epi_head else L - c['y_p']
        xs = np.linspace(xb[0], xb[2], 60)
        half = o.intersection(box(-1, -1, 1, 1.2 * d) if epi_head else box(-1, 0.7 * L, 1, L + 1))     # that end only
        hb = half.bounds
        e = []
        for x in np.linspace(hb[0], hb[2], 50)[6:-6]:
            r = half.intersection(box(x, -1, x + 0.0003, L + 1))
            if not r.is_empty:
                e.append((x, r.bounds[1] if epi_head else r.bounds[3]))
        e = np.array(e)
        k = np.polyfit(e[:, 0], e[:, 1], 1)[0] * (0.0 if epi_head else 1.0)      # a rounded head: straight across
        xm, y0 = e[:, 0].mean(), e[:, 1].mean()
        hw = (hb[2] - hb[0]) / 2
        return [[(x, y0 + k * (x - xm) + (d if epi_head else -d) * 0.9 + 0.0008 * math.sin((x - xm) / hw * math.pi * 2)) for x in xs]]
    shaft = {'meta': (0.26, 0.76 if epi_head else 0.70), 'prox': (0.24, 0.62 if foot and n == 1 else 0.70), 'mid': (0.28, 0.66), 'dist': (0.36, 0.62)}[kind]
    flat = {'prox': (0.06, 0.12, 0.2, 0.3), 'mid': (0.06, 0.12, 0.2, 0.3), 'dist': (0.65, 0.8, 0.88, 0.94)}.get(kind)
    return {'stand': _stand(np.asarray(distal, float), toward, flat), 'setup': setup, 'cartilage': cartilage, 'elines': elines,
            'shaft': shaft, 'wall': 0.0055, 'wall_part': WALL_PART[(foot, kind)][n - 1], 'shell': 0.0016, 'trab': 0.8, 'eline': 0.0007,
            'cav_part': 0.36 if kind == 'dist' else None, 'no_cavity': block, 'foramen': None}


def ray_cut(lv, rng, glb, n, foot, half='back'):
    names = [('metatarsal_%d_r' if foot else 'metacarpal_%d_r') % n]
    ph = 'phalanx_%d_r' % n if foot else 'phalanx_hand_%d_r' % n
    names += ['proximal_' + ph] + (['middle_' + ph] if n != 1 else []) + ['distal_' + ph]
    kinds = ['meta', 'prox'] + (['mid'] if n != 1 else []) + ['dist']
    cs = [read_part(glb, x)[0] for x in names]
    mids = [c.mean(0) for c in cs]
    if foot:
        toward, palm = np.array([0.0, 1.0, 0.0]), np.array([0.0, -1.0, 0.0])      # seen from above
    else:
        toward = palm = np.array([0.0, 0.0, 1.0])                                 # seen from the palm
        if n == 1:
            # the thumb is turned about its axis: its palm side lies across the flat of its first phalanx
            w = np.linalg.svd(cs[1] - mids[1], full_matrices=False)[2]
            v = w[2] if w[2] @ np.array([1.0, 0.0, 1.0]) > 0 else -w[2]
            toward = palm = v
    out, y = {}, 0.0
    for i in reversed(range(len(names))):       # from the tip up, so that the ray stands on y = 0
        dist = mids[i + 1] - mids[i] if i + 1 < len(names) else mids[i] - mids[i - 1]
        spec = _ray_bone(kinds[i], n, foot, dist, toward, palm)
        got = long_bone_cut(lv, rng, glb, names[i], spec, half=half)
        top = got['bc_compact_bone'].pos[:, 1].max()
        for k, m in got.items():
            m.pos[:, 1] += y
            out[k] = out[k].add(m) if k in out else m
        y += top + RAY_GAP
    return out
