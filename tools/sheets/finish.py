"""A sheet's grid at one level of detail: cleared of that level's own bones and tendons, with thickness and fibres.

A sheet is a dict: S (grid of its under side: rows, points along a row), T (thickness), c0 (a point on the side it lies on),
under (parts it lies on), size (grid per level), and any of
  over    how far from both ends the fastened part of the rows reaches (they stay where they are, on bone)
  loose   the far end lies on what is under it, without bone
  free    0..1 per point instead of the two above: 0 stays, 1 is pushed clear
  bands, slits, forks    the rows belong to so many bands; from which share of the length on the bands part from each other
          and each into two slips
  seed, relief, pitch    fibre bundles: which pattern (0 none), how high against the thickness, how wide
  way     the direction in which it has its thickness (without it, square to its face)
  gap     how far from what is under it, for all levels
  lone    False: a single place that seems to lie in what is under it is not cleared (wrap.lift)
  top     False: its outer face is not the outer face of the part (build.py: nothing lies on it)
or only solid: a function that takes the piece from the level's own parts."""
import numpy as np
from wrap import MM, Under, ends, fibres, grid_normals, lift, regrid, shell, union

GAP = dict(full=.25 * MM, medium=.3 * MM, low=.35 * MM)
RELIEF = dict(full=1, medium=.5, low=0)


def one(q, P, level):
    if 'solid' in q:
        return q['solid'](P), 0
    r, c = q['size'][level]; n = q.get('bands', 1); fit = lambda G: np.concatenate([regrid(g, r, c) for g in np.split(G, n)])      # noqa: E731    every band keeps its own rows
    S, T = fit(q['S']), fit(q['T']); lo, hi = S.reshape(-1, 3).min(0), S.reshape(-1, 3).max(0)
    if 'free' in q:
        free = fit(q['free'])
    else:
        free, _ = ends(S, over=q['over']); free[:, c // 2:] = 1 if q.get('loose') else free[:, c // 2:]
    S, moved = lift(S, q['c0'], Under(P, [x for x in q['under'] if x in P], lo, hi), q.get('gap', GAP[level]), free=free, lone=q.get('lone', True), soft=(.8, .8), fine=dict(full=2, medium=3, low=4)[level] if n == 1 else 1); N = np.broadcast_to(np.asarray(q['way'], float), S.shape) if 'way' in q else grid_normals(S, q['c0'], .7)
    if q.get('seed') and RELIEF[level]:
        w, l = (np.linalg.norm(np.diff(x, axis=0), axis=1).sum() for x in (S[:, c // 2], S[r // 2])); T = T * (1 + RELIEF[level] * q.get('relief', .06) * fibres(r * n, c, w, l, seed=q['seed'], pitch=q.get('pitch', 2.3 * MM)))
    q['out'] = (S, N, T)
    if n > 1:
        keep = np.ones((r * n - 1, c - 1), bool); at = lambda x: int(round(x * (c - 1)))      # noqa: E731
        for k, x in enumerate(q['slits']):                  # between two bands
            keep[(k + 1) * r - 1, at(x):] = False
        for k, x in enumerate(q['forks'] if r > 3 and r % 2 == 0 else []):      # between the two slips of a band
            keep[k * r + r // 2 - 1, at(x):] = False
        return shell(S, S + N * T[..., None], keep), moved.max()
    k = 2 if level == 'full' else 1
    return shell(regrid(S, max(r // k, 4), max(c // k, 5)), S + N * T[..., None]), moved.max()


def build(sheets, P, level):
    """the part's mesh, and how far each sheet had to be lifted. Several sheets become one closed surface; where they run
    in the same plane for long that costs more triangles than it is worth far away, so there they stay one in another. So
    does a solid of the source model: its folds cross one another, and a union would tear holes there"""
    parts = [one(q, P, level) for q in sheets]; own = [p[0] for p, q in zip(parts, sheets) if 'solid' in q]; vf = [p[0] for p, q in zip(parts, sheets) if 'solid' not in q]
    if len(vf) > 1:
        out = union(*vf, tolerance=.02 * MM if level == 'full' else .05 * MM)
        vf = [out] if level == 'full' or len(out[1]) <= 1.3 * sum(len(f) for _, f in vf) else vf
    vf = own + vf; n = np.cumsum([0] + [len(v) for v, _ in vf])
    return (np.concatenate([v for v, _ in vf]), np.concatenate([f + k for (_, f), k in zip(vf, n)])), [p[1] for p in parts]
