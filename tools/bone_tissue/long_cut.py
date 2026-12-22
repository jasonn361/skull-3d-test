# Cut views of the other long bones: the app's own bone, cut lengthwise in its coronal plane, the two halves side by
# side with their cut faces forward, exactly as the femur's (femur_cut.py, whose helpers this uses). What differs from
# bone to bone is given by a spec: where the shaft begins and ends, the wall's thickness, how thick the joint cartilage
# is (where it lies comes from the model's own marks: joint_surface.py), where the epiphyseal lines run, where red marrow
# stays in the adult, and where the nutrient artery enters and which way its canal slants. Sources for each bone's spec:
# facts_research_3.json, for the hand and foot facts_research_4.json.
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import transform, unary_union

from cut_face import DEEP, fitted, lined, marrow, on_the_bone, rims, strip, under, under_lining
from femur_cut import (ENDO, PERI, _plane_normal, _spline, clip_back, meshes, read_part, section, skin, smooth_outline,
                       vertex_normals)
from geom import Mesh, merge, prism, tube
from joint_surface import along_cut, cut_ring, joint_surface, sheet
from parietal_cut import refine
from strut_groups import end_group, rungs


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


def cross_ties(curves, inner, y0, y1, sp, st, rng, sure=()):
    """Short struts between neighbouring plates (and between the outer plates and the wall), each fastened at both ends.
    sure: stretches (from, to) in which every two neighbours are tied, so that a marrow cavity that ends there is closed."""
    plates = [LineString(c) for c in curves if len(c) >= 2]
    h = sp * 0.55                                            # levels at which the plates' places are looked up
    n = int((y1 - y0) / h)

    def places(yy):
        """The walls and plates along a level, left to right: [(name, x)], one list per stretch of bone."""
        level = LineString([(-1.0, yy), (1.0, yy)])
        out = []
        for g in getattr(inner.intersection(level), 'geoms', [inner.intersection(level)]):
            if g.is_empty or g.length < sp * 0.5:
                continue
            xa, _, xe, _ = g.bounds
            at = []
            for i, p in enumerate(plates):
                q = p.intersection(g)
                if not q.is_empty:
                    at.append((i, q.centroid.x))
            out.append([('left', xa)] + sorted(at, key=lambda a: a[1]) + [('right', xe)])
        return out

    rows = [places(y0 + i * h) for i in range(n + 1)]
    ties, tied = [], {}

    def tie(i, a, xa, b, xb_, close=False):
        j = min(max(i + int(rng.integers(-1, 2)), 0), n)       # the far end sits level, a little higher or a little lower
        far = [x for r in rows[j] for name, x in r if name == b and abs(x - xb_) < sp * 1.5]
        if not far:                                            # (into the wall a little: it may slope)
            return False
        line = LineString([(xa - st * 1.5 * (a == 'left'), y0 + i * h), (far[0] + st * 1.5 * (b == 'right'), y0 + j * h)])
        if not close and any(line.distance(t) < st * 2 for _, t in tied.get((a, b), [])):
            return False                                       # (two that cross or touch would run together into a lump)
        ties.append(line.buffer(st * 0.4, quad_segs=1))
        tied.setdefault((a, b), []).append((i, line))
        return True
    for i in range(n):
        for row in rows[i]:
            for (a, xa), (b, xb_) in zip(row, row[1:]):
                if sp * 0.5 < xb_ - xa < sp * 4.0 and rng.uniform() < 0.16:
                    tie(i, a, xa, b, xb_)
    for from_, to in sure:
        levels = [i for i in range(n + 1) if from_ <= y0 + i * h <= to]
        pairs = {}
        for i in levels:
            for row in rows[i]:
                for (a, xa), (b, xb_) in zip(row, row[1:]):
                    pairs.setdefault((a, b), []).append((i, a, xa, b, xb_))
        for pair, places_ in pairs.items():
            if not any(i in levels for i, _ in tied.get(pair, [])):
                order = rng.permutation(len(places_))
                any(tie(*places_[k]) for k in order) or any(tie(*places_[k], close=True) for k in order)
    return ties


def long_bone_cut(lv, rng, glb_path, part, spec, half='back', window=None):
    """window: (end, length, times) = only that end of the back half ('top' or 'bottom', its length in metres), drawn
    `times` larger: the enlarged piece beside a thin bone's halves."""
    front = half == 'front'
    P0, I = read_part(glb_path, part)
    Q, times_, real = np.eye(3), 1.0, P0             # real: the surface's points where they lie in the body, at their own size
    if spec.get('stand'):
        # a bone that lies askew in the body (hand, foot): stood upright first, and drawn `times` larger
        Q, times_ = spec['stand'](P0, I)
        ctr = P0.mean(0)
        P0 = (P0 - ctr) @ Q.T * times_
        P0, I = refine(P0, I, h=lv['round'])        # the small bones' few flat facets rounded, as on the skull vault
        real = P0 / times_ @ Q + ctr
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
    if spec.get('turn'):
        # a bone twisted about its long axis: the saw turns with it, so that it keeps to the middle of the bone's breadth
        # as well as of its length. Each level is turned back by its angle and laid flat like the rest
        lev, fwd, ang = np.array(spec['turn']).T
        at = np.arange(lev[0], lev[-1], 0.0005)
        w = np.exp(-(np.arange(-12, 13) / 5.0) ** 2)                     # (from one given level to the next in a smooth curve)
        gentle = lambda v: np.convolve(np.pad(np.interp(at, lev, v), 12, mode='edge'), w / w.sum(), 'valid')
        yy = P[:, 1] - P[:, 1].min()
        th = np.radians(np.interp(yy, at, gentle(ang)))
        x, z = P[:, 0].copy(), P[:, 2] - np.interp(yy, at, gentle(fwd))
        P[:, 0], P[:, 2] = x * np.cos(th) + z * np.sin(th), z * np.cos(th) - x * np.sin(th)
        x, y, d, rx, ry = spec['bulge']                   # and over the floor of a hollow it swings forward on its own
        P[:, 2] -= d * np.exp(-((P[:, 0] - x) / rx) ** 2 - ((yy - y) / ry) ** 2)
    if spec.get('stand'):
        # an uneven end (a small bone's base): of the cuts within 1.5 mm (real) of the middle, the one with the cleanest outline
        best = None
        for off in np.linspace(-0.0045, 0.0045, 13) * (times_ / RAY_K):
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
    cut = section(P, I, 2, 0.0)
    cut = max(cut.geoms, key=lambda g: g.area) if hasattr(cut, 'geoms') else cut
    outline = smooth_outline(cut).simplify(lv['tol'] * 0.6)
    if hasattr(outline, 'geoms'):                    # rounding cut off a sharp corner: the bone itself is kept
        gs = sorted(outline.geoms, key=lambda g: -g.area)
        assert gs[1].area < 0.02 * gs[0].area, (part, [round(g.area * 1e6) for g in gs])
        outline = gs[0]
    assert not outline.interiors, (part, 'a hollow of the bone crosses the cut: lead the cut past it (spec turn)')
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
    # joint cartilage: on the joint surfaces the model's source marks, as thick as measured there (spec thick, m, real size)
    P, N, I, inside, on = joint_surface(glb_path, part).cut(P, N, real, I, lv['seam'] / times_)
    ct = sheet(inside, np.array([spec['thick'](p[1] / L, n[1]) for p, n in zip(P, N)]), PERI / times_) * times_
    pos, nrm, tri, src, ctp = clip_back(P, N, I, ct)
    art_t = on[src]
    parts = {'bc_compact_bone': [skin(pos, nrm, tri, 0.0)],
             'bc_periosteum': [skin(pos, nrm, tri[~art_t], PERI)],
             'bc_articular_cartilage': [skin(pos, nrm, tri[art_t], ctp)]}

    # the layers on the cut face
    dense = LineString(np.array(outline.exterior.coords)).segmentize(0.0006)
    cart_ring, covered = cut_ring(outline, *along_cut(pos, tri, art_t, ctp), PERI)
    peri_ring = outline.buffer(PERI, join_style=1).difference(covered)

    y_s0, y_s1 = spec['shaft'][0] * L, spec['shaft'][1] * L
    t_mid, t_end = spec['wall'], spec.get('shell', 0.0007)

    def wall_t(q):
        x, y = q
        if spec.get('walls'):                        # measured level by level: (share of the length from the bottom, m)
            return float(np.interp(y / L, *zip(*spec['walls'])))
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
    for z in (-DEEP, DEEP):              # (where the bone's back or front surface comes that near, the cut runs in its wall)
        inner = inner.intersection(section(P, I, 2, z))
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    inner = smooth_outline(inner, 0.0008)
    inner = max(inner.geoms, key=lambda g: g.area) if hasattr(inner, 'geoms') else inner
    compact_face = outline.difference(inner)

    # where the marrow cavity lies: the shaft's canal, its ends ragged where the spongy bone of the metaphyses begins (its
    # outline comes from the spongy bone's last whole meshes: cut_face.py, marrow)
    sp, st = lv['trab_sp'] * spec.get('trab', 1.0), lv['trab_st'] * spec.get('trab', 1.0)        # the struts' distance and width
    lines = spec['elines'](ctx)
    # (it ends at least 2.5 mm short of a growth line, with room for the struts that close it: y_c0 and y_c1 are the levels
    # where these begin, y_m0 and y_m1 the furthest they may lie. In a small toe bone the shaft runs almost up to the line)
    at = [LineString(l).intersection(outline).bounds for l in lines]
    y_m0 = max([0.0] + [b[3] + 0.0025 for b in at if b[3] < L / 2])
    y_m1 = min([L] + [b[1] - 0.0025 for b in at if b[1] > L / 2])
    y_c0, y_c1 = max(y_s0, y_m0 + 1.5 * sp), min(y_s1, y_m1 - 1.5 * sp)
    wave = min(0.004, 0.012 * L)
    top_edge = [(x, y_c1 + wave * (math.sin(x * 420) + 0.5 * math.sin(x * 1300))) for x in np.linspace(xb[0], xb[2], 30)]
    bot_edge = [(x, y_c0 + wave * (math.sin(x * 380 + 1) + 0.5 * math.sin(x * 1100))) for x in np.linspace(xb[2], xb[0], 30)]
    canal = inner.intersection(Polygon(list(bot_edge[::-1]) + list(top_edge[::-1])).buffer(0))
    if spec.get('cav_part'):
        # a tip bone's marrow cavity is small: a narrow space in the middle of its spongy bone
        mid_, wid_ = [], []
        for yy in np.linspace(canal.bounds[1], canal.bounds[3], 24):
            b = inner.intersection(box(-1, yy - 0.0002, 1, yy + 0.0002)).bounds
            mid_.append(((b[0] + b[2]) / 2, yy))
            wid_.append((b[2] - b[0]) * spec['cav_part'] / 2)
        canal = canal.intersection(Polygon([(m[0] - w, m[1]) for m, w in zip(mid_, wid_)] + [(m[0] + w, m[1]) for m, w in zip(mid_, wid_)][::-1]))
    if spec.get('no_cavity'):
        canal = Polygon()
    eline = unary_union([LineString(l).buffer(spec.get('eline', 0.0004), cap_style=2) for l in lines]).intersection(inner)
    room = inner.difference(eline)

    # trabeculae: plates square to the joint surfaces at both ends, fading into the shaft's canal, with cross-ties and a
    # sparse network between them; any fans a bone has of its own come from its spec. Drawn about 3 times thicker and
    # further apart than real, as on the femur.
    curves = [np.asarray(c) for c in spec.get('fans', lambda c_, i_: [])(ctx, inner)]
    # the plates rise from the shaft's wall and spread out under the whole joint surface (the wide end is carried on
    # the narrow shaft), so they lean outward toward the end
    def rowx(poly, yy):
        r = poly.intersection(box(-1, yy, 1, yy + 0.0005))
        return (xb[0], xb[2]) if r.is_empty else (r.bounds[0], r.bounds[2])
    curved = spec.get('curved')
    through = (spec.get('cav_part') or spec.get('no_cavity')) and not curved
    lies = inner
    if curved:
        # a bone bent like an S: its plates and its network are worked out on the straightened bone, then bent with it
        at_ = np.linspace(0.04, 0.96, 60)
        k_ = np.polyfit(at_, [sum(rowx(inner, a * L)) / 2 for a in at_], 6)
        mid_x = lambda y: np.polyval(k_, np.clip(np.asarray(y) / L, 0.02, 0.98))
        bend = lambda g, w: transform(lambda x, y: (np.asarray(x) + w * mid_x(y), y), g.segmentize(0.002)).buffer(0)
        lies = bend(inner, -1)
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
        n = max(3, int(wmin / (sp * 1.5)) | 1)           # (odd: the cavity lies between the two plates in the middle)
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
    wide, long_ = (sp * 3.4, 1.7) if curved else (sp * 2.6, 1.0)          # (the network's meshes)
    if curved:
        # a wide network in the middle; from its last meshes on, struts that run along the bone
        net = bend(meshes(bend(room, -1), [(y_s0, y_s1)], wide, st * 0.7, long_, rng), 1)
        middle = unary_union([Polygon(g.exterior) for g in getattr(net, 'geoms', [net])]).buffer(-0.2 * st)
        ends = [end_group(lambda y: rowx(lies, min(max(y, inner.bounds[1] + 0.001), inner.bounds[3] - 0.001)), y_w, y_e, sp * 1.5,
                          (wide * 0.8, st * 2.5), inner.exterior.coords, lambda x, y: x + mid_x(y), rng)
                for y_w, y_e in ((y_s0 + wide * long_, 0.0), (y_s1 - wide * long_, L))]
        curves = [max(getattr(g, 'geoms', [g]), key=lambda q: q.length) for e in ends for g in [LineString(c).difference(middle) for c in e]]
        curves = [np.array(c.coords) for c in curves if c.length > sp]
        ties = [net] + [LineString(c).buffer(st * 0.4, cap_style=2) for c in rungs(curves, [middle.exterior.coords], room, sp * 2.4, sp * 4, rng)]
    for y_w, y_e, y_j in () if through or curved else ((y_c0, 0.0, -0.005), (y_c1, L, L + 0.005)):
        a0, a1 = rowx(lies, y_w)
        ew = [rowx(lies, y_w + (y_e - y_w) * k) for k in (0.6, 0.7, 0.8, 0.9)]          # (under the whole of the end, where it is widest)
        e0, e1 = min(w[0] for w in ew), max(w[1] for w in ew)
        am = (a0 + a1) / 2
        n = max(4, int((e1 - e0) / (sp * 1.8)))
        for k in range(n + 1):
            u = k / n
            xe = e0 + (e1 - e0) * u + rng.uniform(-0.0004, 0.0004)
            xw = (a0 + (am - a0) * (u / 0.5) ** 1.6) if u < 0.5 else (a1 - (a1 - am) * ((1 - u) / 0.5) ** 1.6)
            yw = y_w + (y_w - y_e) * rng.uniform(-0.05, 0.25) * (1 - abs(2 * u - 1))       # (where they begin differs from one to the next)
            pts = [[xw, yw], [xw + (xe - xw) * 0.35, yw + (y_e - yw) * 0.45], [xe, y_w + (y_e - y_w) * 0.8], [xe, y_j]]
            curves.append(_spline([np.array(p + [0.0]) for p in pts], 16)[:, :2])
    struts = unary_union([LineString(c).buffer(st / 2, quad_segs=1) for c in curves if len(c) >= 2])
    if not curved:
        # a sparse network where the plates give way to the canal
        past = max(0.03 * L, wide * long_) + 1.5 * wave
        ends = ((0.004, L),) if through else ((0.004, y_c0 + 0.02 * L), (y_c1 - 0.02 * L, L))
        clear = 1.5 * wave + st                              # (past the canal's uneven end)
        shut = () if canal.is_empty else ((max(y_m0, y_c0 - past), y_c0 - clear), (y_c1 + clear, min(y_m1, y_c1 + past)))    # (where the cavity ends)
        ties = [t for y0_, y1_ in ends for t in cross_ties(curves, inner, y0_, y1_, sp, st, rng, shut)]
        if not through:
            ties.append(meshes(room, [(y_c0 - past, y_c0 + 0.06 * L), (y_c1 - 0.06 * L, y_c1 + past)], wide, st * 0.7, long_, rng))
    cavity, spaces = marrow(room, unary_union([struts] + ties), canal, st)
    core, lining, rest = lined(cavity, ENDO, st)
    spaces = unary_union([spaces, rest])
    tol = lv['tol'] * 0.5
    drawn = fitted({'line': eline, 'wall': compact_face, 'core': core, 'lining': lining, 'spaces': spaces,
                    'struts': room.difference(unary_union([core, lining, spaces]))}, min(tol, st * 0.3))
    fill = under(drawn['spaces'], room, drawn['core'], tol * 1.2)
    red_zone = spec.get('red', lambda c_: None)(ctx)
    red = Polygon() if red_zone is None else fill.intersection(red_zone)
    yellow = fill if red_zone is None else fill.difference(red_zone)
    face = drawn['wall']
    cart_rim, peri_rim = rims(face, (cart_ring, peri_ring), (strip(pos, parts['bc_articular_cartilage'][0].pos, tri[art_t]),
                                                             strip(pos, parts['bc_periosteum'][0].pos, tri[~art_t])), tol)
    for k, layers in on_the_bone(face, cut, cart_rim, peri_rim).items():
        parts[k] += layers
    parts['bc_spongy_bone'] = [prism(drawn['struts'], -DEEP, 0.0)]
    if not red.is_empty:
        parts['bc_red_marrow'] = [prism(red, -DEEP, -0.0006, bottom=False, walls=False)]
    parts['bc_yellow_marrow'] = [] if yellow.is_empty else [prism(yellow, -DEEP, -0.0006, bottom=False, walls=False)]
    parts['bc_endosteum'] = [] if cavity.is_empty else [prism(drawn['lining'], -DEEP, 0.0)]
    if not cavity.is_empty:
        parts['bc_yellow_marrow'].insert(0, prism(under_lining(drawn['core'], face, drawn['spaces']), -DEEP, -0.0002, bottom=False, walls=False))
    parts['bc_epiphyseal_line'] = [] if eline.is_empty else [prism(drawn['line'], -DEEP, 0.0)]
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
    # marrow cavity (in a bone without one: in the middle of its marrow, spec reach) into a branch up and one down
    if fo is not None:
        y_f, dr = fo['y'] * L, fo['dir']
        way = core if not cavity.is_empty else inner.buffer(-ENDO).intersection(box(-1, fo['reach'][0] * L, 1, fo['reach'][1] * L))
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
        cav_x = way.intersection(box(-1, y_in, 1, y_in + 0.0005)).centroid.x
        entry = np.array([cav_x, y_in, 0.0004])
        ko = spec.get('art_out', spec.get('art_r', 1.0))
        path = [f + fn * 0.03 * ko + [0, -0.02 * dr * ko, 0], f + fn * 0.012 * ko + [0, -0.004 * dr * ko, 0], f, f + (entry - f) * 0.5, entry]
        ar = spec.get('art_r', 1.0)
        art = [tube(_spline(path, 28), 0.0007 * ar, lv['tsides'])]
        cb = way.bounds
        Z = 0.0004

        def row_at(yy):
            r = way.intersection(box(-1, yy, 1, yy + 0.0005))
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
            for j, i in enumerate(range(5, len(trunk) - 4, int(fo.get('twigs', 4)))):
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

    if not spec.get('zones', True):
        return finish(parts)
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
        ep.append(bracket(min(0.002, max(0.0, y_d - g / 2 - 0.005)), y_d - g / 2, xl, 0.006))       # (a thin epiphysis' bracket still reads as one)
        me.append(bracket(y_d + g / 2, y_s0 - g / 2, xl, 0.006))
    if y_p is not None:
        ep.append(bracket(y_p + g / 2, max(L - 0.002, min(L, y_p + g / 2 + 0.005)), xl, 0.006))
        me.append(bracket(y_s1 + g / 2, y_p - g / 2, xl, 0.006))
    parts['bc_epiphysis'], parts['bc_metaphysis'] = ep, me
    parts['bc_diaphysis'] = [bracket(y_s0 + g / 2, y_s1 - g / 2, xl, 0.006)]
    parts['bc_marrow_cavity'] = []
    if not cavity.is_empty:
        t = min(0.004, 0.15 * (cb[3] - cb[1]))
        parts['bc_marrow_cavity'] = [bracket(cb[1] + t, cb[3] - t, xm, -0.006)]
    return finish(parts)


def _scar(c, end, pts, toward):
    """The line left by a growth plate, drawn through measured points. pts: (u, d) with u = share of the bone's width
    where the line runs (1 = the edge on the side `toward`, a direction of the body) and d = its distance (m) from that
    end of the bone ('top' or 'bottom'). The heights come from published scans and X-rays: facts_research_3.json."""
    L, o = c['L'], c['outline']
    ys = [L - d if end == 'top' else d for _, d in pts]
    b = o.intersection(box(-1, min(ys), 1, max(ys) + 0.0005)).bounds
    us = [u if c['dir'](toward)[0] > 0 else 1 - u for u, _ in pts]
    P = sorted((b[0] + (b[2] - b[0]) * u, y) for u, y in zip(us, ys))
    P = [(P[0][0] * 2 - P[1][0], P[0][1] * 2 - P[1][1])] + P + [(P[-1][0] * 2 - P[-2][0], P[-1][1] * 2 - P[-2][1])]     # on through the wall
    return [tuple(q) for q in _spline(np.array(P), 70)]


MEDIAL, BACK = (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)


# ------------------------------------------------------------------ tibia
def _tibia_setup(c):
    c['y_p'], c['y_d'] = c['L'] - 0.0200, 0.0222


def _tibia_elines(c):
    # upper: highest in the lateral third, lower toward the medial edge; 12-14 mm under the two joint surfaces, 16.5 mm
    # under the area between them
    up = _scar(c, 'top', [(0.02, 0.0215), (0.15, 0.0180), (0.32, 0.0165), (0.51, 0.0195), (0.67, 0.0210), (0.84, 0.0220), (0.98, 0.0238)], MEDIAL)
    # lower: about 10 mm above the inferior articular surface (which lies 12 mm above the malleolus' tip), with a small
    # rise in its medial half; the malleolus belongs to the lower epiphysis
    lo = _scar(c, 'bottom', [(0.02, 0.0220), (0.30, 0.0218), (0.56, 0.0232), (0.80, 0.0222), (0.98, 0.0220)], MEDIAL)
    return [up, lo]


TIBIA = {'limb': 'lower', 'gap': 0.105, 'setup': _tibia_setup, 'thick': lambda y, up: 0.0011 if y < 0.5 else 0.0022 if up > 0 else 0.0010, 'elines': _tibia_elines,
         'shaft': (0.17, 0.80), 'wall': 0.0048, 'foramen': {'y': 0.66, 'dir': -1, 'side': 'back'}}


def _level_line(c, y, wave=0.0012, bend=0.0):
    xb, xc = c['xb'], c['xc']
    hw = (xb[2] - xb[0]) / 2
    return [(x, y + wave * math.sin((x - xc) / hw * math.pi * 2) + bend * ((x - xc) / hw) ** 2) for x in np.linspace(xb[0], xb[2], 60)]


# ------------------------------------------------------------------ fibula
def _fibula_setup(c):
    # upper line about 14 mm under the head's tip; lower one level with the tibia's joint surface for the talus
    c['y_p'], c['y_d'] = c['L'] - 0.0140, 0.0262


FIBULA = {'limb': 'lower', 'gap': 0.05, 'window': ('top', 0.075, 3.0), 'piece_x': 0.135, 'setup': _fibula_setup, 'thick': lambda y, up: 0.0011 if y < 0.5 else 0.0010,
          'elines': lambda c: [_level_line(c, c['y_p'], 0.0008), _level_line(c, c['y_d'], 0.0008)],
          'shaft': (0.13, 0.86), 'wall': 0.0030, 'trab': 0.6, 'art_r': 0.6, 'for_r': 0.0006,
          'foramen': {'y': 0.50, 'dir': -1, 'side': 'back'}}


# ------------------------------------------------------------------ humerus
def _humerus_setup(c):
    c['m'] = 1.0 if c['med'][0] > 0 else -1.0
    c['y_p'], c['y_d'] = c['L'] - 0.0220, 0.0170


def _humerus_elines(c):
    # upper: tent-shaped, its top about 14 mm under the head's top, its ends under the greater tubercle and at the head's
    # lower edge
    up = _scar(c, 'top', [(0.02, 0.0280), (0.15, 0.0235), (0.32, 0.0175), (0.50, 0.0145), (0.68, 0.0170), (0.84, 0.0230), (0.98, 0.0300)], MEDIAL)
    # lower: from above the lateral epicondyle over the capitulum and the trochlea to the trochlea's medial edge; the
    # medial epicondyle has a line of its own across its base
    xb, w = c['xb'], c['xb'][2] - c['xb'][0]
    X = lambda u: xb[0] + w * (u if c['m'] > 0 else 1 - u)
    lo = [(X(-0.04), 0.0262), (X(0.04), 0.0236), (X(0.18), 0.0198), (X(0.38), 0.0170), (X(0.58), 0.0152), (X(0.74), 0.0116), (X(0.79), 0.0090)]
    ep = [(X(0.79), 0.0090), (X(0.82), 0.0118), (X(0.87), 0.0200), (X(0.93), 0.0290), (X(0.95), 0.0330)]
    return [up] + [[tuple(q) for q in _spline(np.array(sorted(l)), 40)] for l in (lo, ep)]


def _humerus_red(c):
    # adult red marrow may stay in the upper end (the cards' fact): in the metaphysis, under the upper epiphyseal line
    L, xb = c['L'], c['xb']
    line = _humerus_elines(c)[0]
    return Polygon(line + [(xb[2] + 0.01, L - 0.085), (xb[0] - 0.01, L - 0.085)]).buffer(0)


# the cut's way through its lower end, which is twisted against the shaft: (level above the lower end, m; how far in front
# of the shaft's middle, m; how far turned, medial side forward, degrees)
HUMERUS_TURN = [(0.0, -0.0005, 4.6), (0.015, -0.0006, 4.6), (0.021, -0.0006, 7.4), (0.0255, -0.0007, 9.7), (0.030, -0.0008, 11.3),
                (0.036, -0.0012, 12.4), (0.045, -0.0019, 13.5), (0.075, -0.0018, 13.5), (0.105, -0.0006, 8.0), (0.130, 0.0, 0.0)]
# and between the olecranon fossa behind and the coronoid fossa in front, where only a plate of bone 4 to 6 mm thick is left,
# it runs through the middle of that plate: (across, level, how far forward, its breadth and height), m
HUMERUS_BULGE = (-0.0005, 0.0290, 0.0042, 0.0090, 0.0100)

HUMERUS = {'limb': 'upper', 'gap': 0.095, 'setup': _humerus_setup, 'turn': HUMERUS_TURN, 'bulge': HUMERUS_BULGE, 'thick': lambda y, up: 0.0010 if y < 0.5 else 0.0014, 'elines': _humerus_elines,
           'red': _humerus_red, 'shaft': (0.20, 0.76), 'wall': 0.0042,
           'foramen': {'y': 0.44, 'dir': -1, 'side': 'front', 'bias': (1, 0, 0)}}


# ------------------------------------------------------------------ radius
def _radius_setup(c):
    c['y_p'], c['y_d'] = c['L'] - 0.0067, 0.0130


RADIUS = {'limb': 'upper', 'gap': 0.06, 'window': ('bottom', 0.06, 3.0), 'piece_x': 0.15, 'setup': _radius_setup, 'thick': lambda y, up: 0.0010,
          # upper: 5.5 mm under the head's surface; lower: 11 mm above the styloid process' tip, 3.5 mm above the ulnar side
          'elines': lambda c: [_scar(c, 'top', [(0.02, 0.0076), (0.5, 0.0068), (0.98, 0.0058)], MEDIAL),
                               _scar(c, 'bottom', [(0.02, 0.0118), (0.27, 0.0122), (0.5, 0.0129), (0.76, 0.0138), (0.98, 0.0144)], MEDIAL)],
          'shaft': (0.16, 0.86), 'wall': 0.0032, 'trab': 0.6, 'art_r': 0.6, 'for_r': 0.0006,
          'foramen': {'y': 0.66, 'dir': 1, 'side': 'front'}}


# ------------------------------------------------------------------ ulna (cut front to back, through the trochlear notch)
def _ulna_setup(c):
    c['y_p'], c['y_d'] = c['L'] - 0.0075, 0.0092


def _ulna_elines(c):
    # upper: a cap on the olecranon, slanting from just under its beak in front to 11 mm under its top behind; lower:
    # across the head, 4 mm above its lower surface
    return [_scar(c, 'top', [(0.02, 0.0036), (0.5, 0.0078), (0.98, 0.0114)], BACK), _level_line(c, c['y_d'], 0.0003)]


def _ulna_fans(c, inner):
    """Upper end, as on micro-CT (facts_research_3.json): the coronoid process' struts run square to its joint surface, and
    from the bottom of the trochlear notch struts spread to the front and the back of the bone."""
    s = 1.0 if c['ant'][0] > 0 else -1.0                     # the side of the drawing on which the front of the bone lies
    q = np.array(inner.exterior.coords)[:-1]
    f, L = q[:, 0] * s, c['L']
    tip = int(np.argmax(np.where(q[:, 1] > 0.7 * L, f, -1)))                              # the coronoid process' tip
    beak = int(np.argmax(np.where(q[:, 1] > q[tip, 1] + 0.012, f, -1)))                   # the olecranon's beak
    way = [(tip + k) % len(q) for k in range((beak - tip) % len(q) + 1)]                  # the notch between the two, the way
    back = [(tip - k) % len(q) for k in range((tip - beak) % len(q) + 1)]                 # round that stays in front
    notch = q[min(way, back, key=len)]
    low = int(np.argmin(notch[:, 0] * s))
    shelf = LineString(notch[:low + 1])
    out = []
    for d in np.arange(0.0035, shelf.length - 0.001, 0.0030):
        a, b = (np.array(shelf.interpolate(d + e).coords[0]) for e in (-0.003, 0.003))
        n = np.array([-(b - a)[1], (b - a)[0]])
        n *= -np.sign(n[1]) / np.linalg.norm(n)              # into the bone: down
        p = np.array(shelf.interpolate(d).coords[0])
        out.append(np.array([p - n * 0.001, p + n * 0.05]))
    for a in (-0.15, -0.6, -1.05):
        out.append(np.array([notch[low], notch[low] + 0.04 * np.array([-s * math.cos(a), math.sin(a)])]))
    ray = [LineString(o).intersection(inner) for o in out]
    ray = [min(getattr(r, 'geoms', [r]), key=lambda g, o=o: g.distance(Point(o[0]))) for r, o in zip(ray, out)]     # as far as the wall
    return [np.array(r.coords) for r in ray if r.length > 0.002]


ULNA = {'limb': 'upper', 'gap': 0.06, 'normal': (1.0, 0.0, 0.0), 'window': ('top', 0.07, 3.0), 'piece_x': 0.15, 'setup': _ulna_setup,
        'thick': lambda y, up: 0.0010, 'elines': _ulna_elines, 'fans': _ulna_fans,
        'shaft': (0.14, 0.80), 'wall': 0.0021, 'trab': 0.6, 'art_r': 0.6, 'art_out': 0.3, 'for_r': 0.0006,
        'foramen': {'y': 0.66, 'dir': 1, 'side': 'back', 'edge': (0, 0, 1)}}


# ------------------------------------------------------------------ clavicle
# It lies across the body and is bent like an S, front to back: no upright plane passes through all of it. It is cut in
# the plane of that S, into an upper and a lower half. Stood upright for the work: sternal end up, front to the right,
# top toward the viewer (build_models.py lays the halves down again).
def _clavicle_stand(P0, tris):
    ax = np.linalg.svd(P0 - P0.mean(0), full_matrices=False)[2]
    med, sup = ax[0] * np.sign(ax[0] @ MEDIAL), ax[2] * np.sign(ax[2][1])      # its longest spread, its least one
    return np.vstack([np.cross(med, sup), med, sup]), 1.0


def _clavicle_elines(c):
    # only at the sternal end: about 3.5 mm under the joint surface and parallel to it
    o, L = c['outline'], c['L']
    b = o.intersection(box(-1, 0.93 * L, 1, 2 * L)).bounds
    e = np.array([(x, o.intersection(box(x, 0.8 * L, x + 0.0002, 2 * L)).bounds[3]) for x in np.linspace(b[0], b[2], 90)[4:-4]])
    steep = np.abs(np.gradient(e[:, 1], e[:, 0]))
    e = e[steep < 0.9]                                    # the surface itself, without its rounded corners
    k = np.polyfit(e[:, 0], e[:, 1], 3)
    x = np.linspace(e[0, 0], e[-1, 0], 40)
    m = np.polyfit(e[:, 0], e[:, 1], 1)[0]
    n = np.array([m, -1.0]) / math.hypot(m, 1.0) * 0.0035
    q = np.column_stack([x, np.polyval(k, x)]) + n
    return [[tuple(q[0] + (q[0] - q[4]) / np.linalg.norm(q[0] - q[4]) * 0.02)] + [tuple(p) for p in q] + [tuple(q[-1] + (q[-1] - q[-5]) / np.linalg.norm(q[-1] - q[-5]) * 0.02)]]


CLAVICLE = {'limb': 'upper', 'gap': 0.048, 'lying': True, 'stand': _clavicle_stand, 'setup': lambda c: None, 'thick': lambda y, up: 0.0010,
            'elines': _clavicle_elines, 'zones': False, 'no_cavity': True, 'shaft': (0.27, 0.76), 'wall': 0.0026, 'curved': True,
            # (from the acromial end up: CT at seven levels and the share of bone in the cross-section, facts_research_4.json)
            'walls': [(0.0, 0.0006), (0.06, 0.0006), (0.125, 0.0011), (0.25, 0.0023), (0.375, 0.0026), (0.5, 0.0026), (0.625, 0.0025),
                      (0.75, 0.0023), (0.875, 0.0012), (0.94, 0.0007), (1.0, 0.0006)],
            'trab': 0.52, 'art_r': 0.6, 'art_out': 0.3, 'for_r': 0.0006, 'red': lambda c: box(-1, -1, 1, 1),
            'foramen': {'y': 0.5, 'dir': -1, 'side': 'back', 'edge': (0, 0, -1), 'reach': (0.29, 0.62), 'twigs': 9}}

SPECS = {'tibia': TIBIA, 'fibula': FIBULA, 'humerus': HUMERUS, 'radius': RADIUS, 'ulna': ULNA, 'clavicle': CLAVICLE}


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


# Mean thickness (mm) of the joint cartilage at each small bone's base and head: measured at the finger's middle joint
# (0.40 and 0.43), at the third toe's (0.28 and 0.26) and between the second metatarsal and its cuneiform (0.61), on the
# heads of the metacarpals 0.4-1.1; the joints in between take the value of the nearest one measured (facts_research_4.json).
CART_MM = {(False, 'meta'): (0.6, 0.7), (False, 'prox'): (0.6, 0.43), (False, 'mid'): (0.40, 0.40), (False, 'dist'): (0.40, 0.40),
           (True, 'meta'): (0.6, 0.6), (True, 'prox'): (0.5, 0.26), (True, 'mid'): (0.28, 0.26), (True, 'dist'): (0.28, 0.28)}


# The wall of each small bone as a part of its width where the shaft is narrowest, by ray 1..5 (facts_research_4.json,
# "measures": which are measured and which are set between measured neighbours).
WALL_PART = {
    (False, 'meta'): (0.185, 0.30, 0.29, 0.28, 0.235), (False, 'prox'): (0.24, 0.29, 0.29, 0.29, 0.31),
    (False, 'mid'): (None, 0.29, 0.29, 0.33, 0.32), (False, 'dist'): (0.20, 0.22, 0.22, 0.22, 0.22),
    (True, 'meta'): (0.115, 0.20, 0.23, 0.25, 0.265), (True, 'prox'): (0.17, 0.25, 0.27, 0.27, 0.285),
    (True, 'mid'): (None, 0.20, 0.20, 0.20, 0.12), (True, 'dist'): (0.075, 0.11, 0.11, 0.11, 0.11)}


# How far the growth line lies from the joint surface of its end (from the top of a head, else from the middle of the
# base's surface), as a part of the bone's length, by ray 1..5: read off published hand and foot X-rays of children whose
# plates were still open or just closing (facts_research_4.json, "measures").
LINE_PART = {
    (False, 'meta'): (0.13, 0.16, 0.16, 0.16, 0.16), (False, 'prox'): (0.115, 0.09, 0.09, 0.09, 0.11),
    (False, 'mid'): (None, 0.095, 0.095, 0.095, 0.095), (False, 'dist'): (0.155, 0.125, 0.125, 0.125, 0.125),
    (True, 'meta'): (0.11, 0.165, 0.165, 0.165, 0.165), (True, 'prox'): (0.115, 0.12, 0.12, 0.12, 0.12),
    (True, 'mid'): (None, 0.25, 0.25, 0.25, None), (True, 'dist'): (0.19, 0.30, 0.30, 0.30, 0.30)}


def _ray_bone(kind, n, foot, distal, toward):
    """kind: meta | prox | mid | dist; n: the ray's number; toward: the direction of the body that faces the viewer."""
    epi_head = kind == 'meta' and n != 1     # growth end: the head of metacarpals/metatarsals 2-5, else the base
    # the little toe's middle bone: a nearly square block, no longer than it is wide, spongy inside; whether it has a
    # growth end of its own is disputed, so none is drawn
    block = foot and kind == 'mid' and n == 5
    base_t, head_t = (t / 1000 for t in CART_MM[(foot, kind)])

    def setup(c):
        L = c['L']
        c['y_d'] = c['y_p'] = None
        if not block:
            # the end's joint surface, straight along the bone: its height and slant over the end's middle part
            o, xb = c['outline'], c['xb']
            half = o.intersection(box(-1, -1, 1, 0.2 * L) if epi_head else box(-1, 0.75 * L, 1, L + 1)).bounds
            e = [(x, o.intersection(box(x, -1, x + 0.0003, L + 1)).bounds) for x in np.linspace(half[0], half[2], 50)[6:-6]]
            e = np.array([(x, b[1] if epi_head else b[3]) for x, b in e])
            k = np.polyfit(e[:, 0], e[:, 1], 1)[0] * (0.0 if epi_head else 1.0)      # a rounded head: straight across
            xm = e[:, 0].mean()
            d = LINE_PART[(foot, kind)][n - 1] * L
            y = d if epi_head else e[12:-12, 1].mean() + k * (xm - e[12:-12, 0].mean()) - d
            c['line'] = (xm, y, k, (half[2] - half[0]) / 2)
            c['y_d'], c['y_p'] = (y, None) if epi_head else (None, y)

    def elines(c):
        if block:
            return []
        # along the end it belongs to: a base that slants (the big toe's first bone) has a slanting growth line
        (xm, y, k, hw), xb = c['line'], c['xb']
        return [[(x, y + k * (x - xm) + 0.0008 * math.sin((x - xm) / hw * math.pi * 2)) for x in np.linspace(xb[0], xb[2], 60)]]
    shaft = {'meta': (0.26, 0.76 if epi_head else 0.70), 'prox': (0.24, 0.62 if foot and n == 1 else 0.70),
             'mid': (0.28, 0.58 if foot else 0.66), 'dist': (0.34, 0.52) if foot and n != 1 else (0.36, 0.62)}[kind]
    flat = {'prox': (0.06, 0.12, 0.2, 0.3), 'mid': (0.06, 0.12, 0.2, 0.3), 'dist': (0.65, 0.8, 0.88, 0.94)}.get(kind)
    return {'stand': _stand(np.asarray(distal, float), toward, flat), 'setup': setup, 'thick': lambda y, up: base_t if y > 0.5 else head_t, 'elines': elines,
            'shaft': shaft, 'wall': 0.0055, 'wall_part': WALL_PART[(foot, kind)][n - 1], 'shell': 0.0016, 'trab': 0.8, 'eline': 0.0007,
            'cav_part': 0.24 if kind == 'dist' else None, 'no_cavity': block, 'foramen': None}


def ray_cut(lv, rng, glb, n, foot, half='back'):
    names = [('metatarsal_%d_r' if foot else 'metacarpal_%d_r') % n]
    ph = 'phalanx_%d_r' % n if foot else 'phalanx_hand_%d_r' % n
    names += ['proximal_' + ph] + (['middle_' + ph] if n != 1 else []) + ['distal_' + ph]
    kinds = ['meta', 'prox'] + (['mid'] if n != 1 else []) + ['dist']
    cs = [read_part(glb, x)[0] for x in names]
    mids = [c.mean(0) for c in cs]
    if foot:
        toward = np.array([0.0, 1.0, 0.0])      # seen from above
    else:
        toward = np.array([0.0, 0.0, 1.0])      # seen from the palm
        if n == 1:
            # the thumb is turned about its axis: its palm side lies across the flat of its first phalanx
            w = np.linalg.svd(cs[1] - mids[1], full_matrices=False)[2]
            v = w[2] if w[2] @ np.array([1.0, 0.0, 1.0]) > 0 else -w[2]
            toward = v
    out, y = {}, 0.0
    for i in reversed(range(len(names))):       # from the tip up, so that the ray stands on y = 0
        dist = mids[i + 1] - mids[i] if i + 1 < len(names) else mids[i] - mids[i - 1]
        spec = _ray_bone(kinds[i], n, foot, dist, toward)
        got = long_bone_cut(lv, rng, glb, names[i], spec, half=half)
        top = got['bc_compact_bone'].pos[:, 1].max()
        for k, m in got.items():
            m.pos[:, 1] += y
            out[k] = out[k].add(m) if k in out else m
        y += top + RAY_GAP
    return out
