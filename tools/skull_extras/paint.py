"""Turn shapes into per-level fields (both sides for paired items on one midline part)."""
import numpy as np
from sk import load, ellipse_field, band_field, zy_field, MIR, unit, snap, dist_to_polyline


def sides(spec):
    """[(spec-like dict for one side)], the right first, then the mirrored left"""
    out = [spec]
    if spec.get('paired'):
        M = load()
        L = dict(spec)
        if 'ellipse' in spec:
            c, n, along, a, b = spec['ellipse']
            cm, nm = snap(M, spec['part'], c * MIR)
            L['ellipse'] = [cm, unit(np.asarray(n) * MIR), np.asarray(along, float) * MIR, a, b]
        if 'band' in spec:
            poly, half = spec['band']
            L['band'] = [np.asarray(poly) * MIR, half]
        if 'anchor' in spec:
            p, n = spec['anchor']
            L['anchor'] = (snap(M, spec['part'], p * MIR)[0], unit(np.asarray(n) * MIR))
        out.append(L)
    return out


def field(spec, lv):
    """< 0 inside. Coarser levels follow the full level's painted surface: distance to its inside vertices less a
    margin, on vertices facing the same way (their few vertices would otherwise leave the shape a sliver)"""
    if lv != 'full' and not {'zy', 'near', 'near_lines', 'spots'} & set(spec):   # (an outline is big: each level paints it on its own)
        from scipy.spatial import cKDTree
        M = load()
        mf, m = M['full'][spec['part']], M[lv][spec['part']]
        ff = _field(spec, 'full')
        inside = np.nonzero(ff < 0)[0]
        d, j = cKDTree(mf['v'][inside]).query(m['v'])
        f = d - spec.get('margin', 0.0015)
        bad = np.einsum('ij,ij->i', unit(m['n']), unit(mf['n'][inside[j]])) < 0.3
        f[bad] = np.maximum(f[bad], 0.004)
        return f
    return _field(spec, lv)


def _field(spec, lv):
    M = load()
    m = M[lv][spec['part']]
    f = np.full(len(m['v']), 1.0)
    for s in sides(spec):
        if 'ellipse' in s:
            c, n, along, a, b = s['ellipse']
            f = np.minimum(f, ellipse_field(m, np.asarray(c), unit(n), np.asarray(along, float), a, b, facing=spec.get('facing', 0.2), depth=spec.get('depth', 0.006)))
        if 'band' in s:
            poly, half = s['band']
            f = np.minimum(f, band_field(m, poly, half))
        if 'zy' in s:
            f = np.minimum(f, zy_field(m, s['zy'], s.get('side', (-1,))))
        if 'near' in s:   # the bone's surface where other parts sit against it (sockets: where the teeth sit)
            from scipy.spatial import cKDTree
            parts, gap = s['near']
            other = np.vstack([M[lv][p]['v'] for p in parts])
            f = np.minimum(f, cKDTree(other).query(m['v'])[0] - gap)
        if 'near_lines' in s:   # a canal's own wall: the surface round its course
            lines, gap = s['near_lines']
            for line in lines:
                f = np.minimum(f, dist_to_polyline(m['v'], np.asarray(line)) - gap)
        if 'spots' in s:   # round spots (a canal's openings)
            pts, r = s['spots']
            for p in pts:
                f = np.minimum(f, np.linalg.norm(m['v'] - np.asarray(p), axis=1) - r)
    return f


def anchors(spec):
    out = []
    for s in sides(spec):
        if 'anchor' in s:
            out.append(s['anchor'])
        elif 'ellipse' in s:
            out.append((np.asarray(s['ellipse'][0]), unit(s['ellipse'][1])))
    return out


def drawn(spec, lv, rim=1.6, steps=24):
    """The drawn form (js/regions.js ribbonOf) of a level: dots (d: centre then rim, rim at 1.6 x the ellipse, so
    the cut falls on the ellipse) for ellipses, lines (l) for bands; every point on that level's surface."""
    M = load()
    mesh = M[lv][spec['part']]['mesh']
    out = {'d': [], 'l': []}
    w = 1.0

    def onto(p, n):
        locs, _, tri = mesh.ray.intersects_location([p + n * 0.006], [-n], multiple_hits=True)
        if len(locs):
            k = np.argmin(np.linalg.norm(locs - p, axis=1))
            if np.linalg.norm(locs[k] - p) < 0.006:
                return locs[k], unit(mesh.face_normals[tri[k]])
        q, nn = snap(M, spec['part'], p, lv)
        return q, nn

    def flat(p, n):
        return [round(float(x), 5) for x in p] + [round(float(x), 3) for x in unit(n)]

    for sd in sides(spec):
        if 'ellipse' in sd:
            c, n, along, a, b = sd['ellipse']
            c, n = np.asarray(c, float), unit(n)
            along = unit(np.asarray(along, float) - np.dot(along, n) * n)
            across = unit(np.cross(n, along))
            q0, n0 = onto(c, n)
            ring = []
            for k in range(steps):
                t = 2 * np.pi * k / steps
                p = c + rim * (a * np.cos(t) * along + b * np.sin(t) * across)
                ring += flat(*onto(p, n))
            out['d'].append(flat(q0, n) + ring)
        if 'band' in sd:
            poly, half = sd['band']
            w = half * 1000
            pts = []
            for p in np.asarray(poly)[::2]:
                q, nn = snap(M, spec['part'], p, lv)
                pts += flat(q, nn)
            out['l'].append(pts)
    rec = {'w': w}
    if out['d']:
        rec['d'] = out['d']
    if out['l']:
        rec['l'] = out['l']
    return rec


def expected_mm2(spec):
    """the shape's own area (both sides), mm2"""
    if {'zy', 'near', 'near_lines', 'spots'} & set(spec):   # an outline / a contact: its painted area on the full level
        from sk import region_area_mm2
        return region_area_mm2(load()['full'][spec['part']], _field(spec, 'full'))
    tot = 0.0
    for sd in sides(spec):
        if 'ellipse' in sd:
            tot += np.pi * sd['ellipse'][3] * sd['ellipse'][4] * 1e6
        if 'band' in sd:
            poly, half = sd['band']
            tot += np.linalg.norm(np.diff(np.asarray(poly), axis=0), axis=1).sum() * 2 * half * 1e6
    return tot


def mirror_to(spec, part):
    """the same shape mirrored onto the left bone (x -> -x), snapped to its surface"""
    M = load()
    L = dict(spec)
    L['part'] = part
    L['paired'] = False
    if 'ellipse' in spec:
        c, n, along, a, b = spec['ellipse']
        cm, _ = snap(M, part, np.asarray(c) * MIR)
        L['ellipse'] = [cm, unit(np.asarray(n) * MIR), np.asarray(along, float) * MIR, a, b]
    if 'band' in spec:
        poly, half = spec['band']
        L['band'] = [np.asarray(poly) * MIR, half]
    if 'anchor' in spec:
        p, n = spec['anchor']
        L['anchor'] = (snap(M, part, np.asarray(p) * MIR)[0], unit(np.asarray(n) * MIR))
    if 'view' in spec:
        L['view'] = unit(np.asarray(spec['view']) * MIR)
    if 'zy' in spec:
        L['side'] = tuple(-s for s in spec.get('side', (-1,)))
    return L


def pieces(spec):
    """[(part, spec)] : a shape on one part, on a right bone and its mirrored left twin ('twin'), or listed pieces"""
    if 'pieces' in spec:
        return [(q['part'], {**{k: v for k, v in spec.items() if k != 'pieces'}, **q}) for q in spec['pieces']]
    if spec.get('twin'):
        r = dict(spec)
        return [(r['part'], r), (spec['twin'], mirror_to(r, spec['twin']))]
    return [(spec['part'], spec)]
