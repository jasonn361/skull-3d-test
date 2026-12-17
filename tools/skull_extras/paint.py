"""Turn shapes into per-level fields (both sides for paired items on one midline part)."""
import numpy as np
from sk import load, ellipse_field, band_field, MIR, unit, snap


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
    return f


def anchors(spec):
    out = []
    for s in sides(spec):
        if 'anchor' in s:
            out.append(s['anchor'])
        elif 'ellipse' in s:
            out.append((np.asarray(s['ellipse'][0]), unit(s['ellipse'][1])))
    return out
