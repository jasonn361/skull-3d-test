"""Choose the ink lines of the refitted ligaments, once, for every level.
Run (from the repo root, after the models are written): python tools/ligaments/refit/lines.py REGION      (also: larynx)
     then: ONLY=<region>_ligaments python3 -I tools/baked_lines/bake.py
In:  shapes/<REGION>.npz (collect.py), the region's full models      Out: models/<region>_ligaments/extra_lines.json
Why: the app inks every fold over 42 / 62 degrees of a part and draws a line a little in front of its place. On a thin
band that made a second line beside its outline (the hidden lower edge) and dashes on every crumple of a capsule.
A refitted sheet (a band or a capsule: a face with an inner face under it) gets no lines of its own; the app draws the
border between two parts by itself. A solid part (a meniscus, a disc, a cruciate ligament) keeps the folds that can be
seen: the app's own angles (js/inner-lines.js), runs of at least RUN mm, none inside a bone or closely under another
ligament. Cords and thin plates (PLAIN) are solid too, but their folds are only the corners of a many-sided tube or the
two borders of a plate, which the outline draws already: no lines. Parts that are not refitted find their own lines as
before ("only_listed")."""
import json, os, re, sys
import numpy as np, igl
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'baked_lines'))
import glbio  # noqa: E402
PLAIN = ('interspinous', 'intertransverse', 'nuchal', 'alar', 'apical_dens', 'transverse_atlas', 'stylohyoid')
RUN, NEAR = 8.0, 1.0        # mm: shortest run of joined lines; a line this close under another part's face is left out
region = sys.argv[1]; rid = region + '_ligaments'
js = open(os.path.join(ROOT, 'js', 'inner-lines.js')).read()
RIDGE, VALLEY = map(float, re.search(r'bone:\s*\{[^}]*full:\s*\[\s*([\d.]+)\s*,\s*([\d.]+)', js).groups())
REG = json.loads(re.search(r'var REG = (\{.*?\}); // registry', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1))
R = {r['id']: r for r in REG['regions']}


def weld(v, f):
    u, i = np.unique(np.round(v, 5), axis=0, return_inverse=True); f = i.ravel()[f]
    return u, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]


def model(r):
    e = R[r]; p = e['levels'].replace('{level}', 'full') if e.get('levels') else f'models/{r}/{r}_full.glb'
    return {k: weld(d['POSITION'].astype(float) * 1000, d['indices'].reshape(-1, 3).astype(np.int64)) for k, d in glbio.read_glb(os.path.join(ROOT, p))[1].items()}


class Solid:
    def __init__(s, v, f):
        s.v, s.f, s.lo, s.hi = v, f, v.min(0) - 2, v.max(0) + 2; s.tree = igl.AABB(); s.tree.init(v, f)

    def inside(s, p):
        o = np.zeros(len(p), bool); q = ((p > s.lo) & (p < s.hi)).all(1)
        if q.any(): o[q] = np.abs(igl.fast_winding_number(s.v, s.f, np.ascontiguousarray(p[q]))) > .5
        return o


def folds(v, f):
    """edges between two faces that turn by more than the app's angles: (point a, point b), the two face normals"""
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = c / np.maximum(np.linalg.norm(c, axis=1), 1e-12)[:, None]
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); t = np.tile(np.arange(len(f)), 3); s = np.sort(e, axis=1)
    o = np.lexsort((s[:, 1], s[:, 0])); s, t = s[o], t[o]; k = np.nonzero((s[1:] == s[:-1]).all(1))[0]; a, b = t[k], t[k + 1]; q = s[k]
    third = f[b][(f[b] != q[:, :1]) & (f[b] != q[:, 1:])]; d = (n[a] * n[b]).sum(1); up = (n[a] * (v[third] - v[q[:, 0]])).sum(1) > 0
    keep = np.where(up, d < np.cos(np.radians(VALLEY)), d < np.cos(np.radians(RIDGE))); return q[keep], n[a[keep]], n[b[keep]]


def runs(v, q):
    """length of the run of joined lines each line belongs to"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    l = np.linalg.norm(v[q[:, 0]] - v[q[:, 1]], axis=1); c = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(len(v), len(v))), directed=False)[1][q[:, 0]]
    return np.bincount(c, l, minlength=len(v))[c]


S = np.load(os.path.join(HERE, 'shapes', {'larynx': 'vertebral_column'}.get(region, region) + '.npz'))      # (one build: split_larynx.py)
bones = R[rid]['layer_of']; bones = [bones] if isinstance(bones, str) else bones
others = {k: Solid(*x) for r in [*bones, rid] if 'levels' in R[r] or os.path.exists(os.path.join(ROOT, f'models/{r}/{r}_full.glb')) for k, x in model(r).items()}
ids = sorted(k[5:-3] for k in S.files if k.startswith('full/') and k.endswith('__v') and k[5:-3] in others)
if not ids: sys.exit(0)
parts, total = [], [0, 0]
for i in ids:
    v = S[f'full/{i}__v'].astype(float) * 1000; f = S[f'full/{i}__f'].astype(np.int64); top = S[f'full/{i}__o'] > 0
    q, n1, n2 = folds(v, f); total[0] += len(q); edges = []
    if not top.all() or re.sub(r'_[rl]$', '', i[4:]) in PLAIN: q = q[:0]      # (a sheet, a cord)
    if len(q):
        N = n1 + n2; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; hid = np.zeros(len(q))
        near = [s for j, s in others.items() if j != i and (s.lo < v.max(0) + 2).all() and (s.hi > v.min(0) - 2).all()]
        for t in (.2, .5, .8):
            p = v[q[:, 0]] * (1 - t) + v[q[:, 1]] * t; h = np.zeros(len(q), bool)
            for d in np.arange(.03, NEAR + .01, .2):
                for s in near: h |= s.inside(p + N * d)
            hid += h
        k = hid < 2; q, n1, n2 = q[k], n1[k], n2[k]
    if len(q): k = runs(v, q) >= RUN; q, n1, n2 = q[k], n1[k], n2[k]
    for (a, b), x, y in zip(q, n1, n2): edges.append([round(float(z) / 1000, 5) for z in np.r_[v[a], v[b]]] + [round(float(z), 2) for z in np.r_[x, y]])
    parts.append({'id': i, 'edges': edges}); total[1] += len(edges)
json.dump({'version': 1, 'about': 'ink lines of the refitted ligaments (tools/ligaments/refit/lines.py); tools/baked_lines/bake.py puts them into baked_lines.json. '
           '"only_listed": the file holds these parts alone, the others find their own lines', 'only_listed': True, 'parts': parts},
          open(os.path.join(ROOT, 'models', rid, 'extra_lines.json'), 'w'), separators=(',', ':'))
print(rid, len(parts), 'parts, folds', total[0], 'kept', total[1], {p['id'][4:]: len(p['edges']) for p in parts})
