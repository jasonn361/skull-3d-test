"""Nothing lies over the rectus abdominis (person 2026-12-22: "remove the sheath for the rectus abdominus"; it takes the
place of "Have both" of the day before, a window in the sheath that opened and closed).
On both sides and all three levels
  - the rectus sheath leaves the model (its card, its facts and every note made on it stay: tools/trunk_muscles/no_sheath.py),
  - the external oblique, the internal oblique and the transversus abdominis end at the lateral edge of the rectus, the
    linea semilunaris: their aponeuroses, which make the sheath, are cut there along one smooth line, in front of the muscle
    and behind it. The linea alba stays. They are smooth sheets: no line is drawn on them ("no_lines", js/inner-lines.js).
Landmark paint is carried over; a loose crumb left beside the cut goes.
(tools/trunk_muscles/belly_wall.py, which runs after this, draws the three flat muscles anew from the source build and ends them
at the same line: of this tool's work on them only the sheath's leaving stays in the models. The cut is kept for a build that
stops before that one.)
Run after tools/trunk_muscles/intersections.py (which finds the arcuate line on the sheath) and tools/muscles/more_detail.py,
and before tools/tendons/apply.py (safe to run again: what is cut already has nothing more to give):
    /tmp/v/bin/python -I tools/trunk_muscles/free_rectus.py"""
import sys, os, json
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
import intersections as IX
from intersections import read_glb, parts_of, field_of_mark, region_from_field

DIR = 'models/thorax_muscles'
GOES = 'muscle.rectus_sheath'
FLAT = ('external_oblique', 'internal_oblique', 'transversus_abdominis')
MARGIN_LAT, MARGIN_END = 0.0015, 0.002       # (metres beside the muscle's edge, and past its two ends)
MARGIN_TOP = 0.02     # (above the muscle's slips to the cartilages the sheets run on to the xiphoid process: that goes too)
FRONT = 0.02          # (z: the front of the trunk; the muscles' backs reach round to the spine)
STEP = 0.002
EPS = 1e-7
CRUMB = 0.03          # a loose bit with less than this share of its muscle's surface goes


class Edge:
    """g(p) > 0 where a point lies over, behind or beyond one side's rectus: medial to its lateral edge"""
    def __init__(self, rectus):
        v = rectus['POSITION'].astype(np.float64); ax = np.abs(v[:, 0])
        self.y0, self.y1 = v[:, 1].min() - MARGIN_END, v[:, 1].max() + MARGIN_TOP
        ys = np.arange(v[:, 1].min(), v[:, 1].max() + STEP, STEP); lat = []
        for y in ys:
            s = ax[np.abs(v[:, 1] - y) < 0.004]; lat.append(s.max() if len(s) else np.nan)
        lat = np.interp(ys, ys[np.isfinite(lat)], np.array(lat)[np.isfinite(lat)])
        self.ys, self.lat = ys, gaussian_filter1d(lat, 0.012 / STEP, mode='nearest')

    def g(self, p):
        g = np.minimum(self.y1 - p[:, 1], p[:, 1] - self.y0)
        g = np.minimum(g, np.interp(p[:, 1], self.ys, self.lat) + MARGIN_LAT - np.abs(p[:, 0]))
        return np.minimum(g, p[:, 2] - FRONT)


def cut(d, g, extra):
    """the part without what has g > 0, its triangles split along g = 0; (attributes and indices, extra per-vertex arrays)"""
    keys = [k for k in d if k != 'indices']
    cols = {k: np.asarray(d[k], dtype=np.float64) for k in keys}; ex = {k: np.asarray(v, dtype=np.float64) for k, v in extra.items()}
    n = len(d['POSITION']); new_rows = {k: [] for k in keys}; new_ex = {k: [] for k in extra}; seen = {}
    g = np.where(np.abs(g) < EPS, 0.0, g)

    def at(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in seen:
            t = g[key[0]] / (g[key[0]] - g[key[1]])
            for k in keys:
                new_rows[k].append(cols[k][key[0]] * (1 - t) + cols[k][key[1]] * t)
            for k in extra:
                new_ex[k].append(ex[k][key[0]] * (1 - t) + ex[k][key[1]] * t)
            seen[key] = n + len(seen)
        return seen[key]
    out = []
    for tri in np.asarray(d['indices']).reshape(-1, 3):
        s = np.sign(g[tri])
        if not (s > 0).any():
            out.append(tri); continue
        if not (s < 0).any():
            continue
        poly = []
        for i in range(3):
            a, b = int(tri[i]), int(tri[(i + 1) % 3])
            if s[i] <= 0:
                poly.append(a)
            if s[i] * s[(i + 1) % 3] < 0:
                poly.append(at(a, b))
        for i in range(1, len(poly) - 1):
            out.append([poly[0], poly[i], poly[i + 1]])
    nd = {}
    for k in keys:
        arr = np.concatenate([cols[k], np.array(new_rows[k]).reshape(len(new_rows[k]), *cols[k].shape[1:])]) if new_rows[k] else cols[k]
        if k in ('NORMAL', '_SNORMAL'):
            arr = arr / np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-12)
        nd[k] = arr
    nd['indices'] = np.array(out, dtype=np.int64).reshape(-1, 3)
    return nd, {k: np.concatenate([ex[k], np.array(new_ex[k])]) if new_ex[k] else ex[k] for k in extra}


def tidy(d, extra):
    """no loose crumbs, no point that nothing uses"""
    f = d['indices']; m = trimesh.Trimesh(d['POSITION'], f, process=False); q = np.unique(np.round(d['POSITION'] / 1e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    lab = trimesh.graph.connected_component_labels(trimesh.Trimesh(np.zeros((q.max() + 1, 3)), q[f], process=False).face_adjacency, node_count=len(f))
    area = np.bincount(lab, m.area_faces); f = f[area[lab] >= CRUMB * area.sum()]
    used = np.unique(f); at = np.full(len(d['POSITION']), -1); at[used] = np.arange(len(used))
    return {**{k: v[used] for k, v in d.items() if k != 'indices'}, 'indices': at[f]}, {k: v[used] for k, v in extra.items()}


def without(j, binc, gone):
    """the glb without some parts: their nodes and meshes go, and every accessor nobody uses any more"""
    j = json.loads(json.dumps(j)); part = lambda n: (n.get('extras') or {}).get('part_id', n.get('name'))   # noqa: E731
    drop = [i for i, n in enumerate(j['nodes']) if part(n) in gone]
    if not drop:
        return j
    at = {}; nodes = []
    for i, n in enumerate(j['nodes']):
        if i not in drop:
            at[i] = len(nodes); nodes.append(n)
    for n in nodes:
        if 'children' in n:
            n['children'] = [at[c] for c in n['children'] if c in at]
    for s in j['scenes']:
        s['nodes'] = [at[c] for c in s['nodes'] if c in at]
    meshes, mat = [], {}
    for n in nodes:
        if 'mesh' in n:
            if n['mesh'] not in mat:
                mat[n['mesh']] = len(meshes); meshes.append(j['meshes'][n['mesh']])
            n['mesh'] = mat[n['mesh']]
    use = sorted({i for m in meshes for p in m['primitives'] for i in [*p['attributes'].values(), p['indices']]}); to = {i: k for k, i in enumerate(use)}
    for m in meshes:
        for p in m['primitives']:
            p['attributes'] = {k: to[i] for k, i in p['attributes'].items()}; p['indices'] = to[p['indices']]
    j['nodes'], j['meshes'], j['accessors'] = nodes, meshes, [j['accessors'][i] for i in use]
    return j


def main():
    mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw)
    IX._mark_parts()
    rp = os.path.join(ROOT, DIR, 'landmark_regions.json'); regions = json.load(open(rp, encoding='utf-8'))
    sides = 'rl'; gone = {f'{GOES}_{s}' for s in sides}; box = {}
    full = parts_of(*read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb'))); edge = {s: Edge(full[f'muscle.rectus_abdominis_{s}']) for s in sides}
    count = {}
    for level in ('full', 'medium', 'low'):
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = read_glb(path); P = parts_of(j, b); new = {}
        for s in sides:
            for name in FLAT:
                pid = f'muscle.{name}_{s}'; d = P[pid]; mesh = {'v': d['POSITION'].astype(np.float64), 'f': d['indices']}
                fields = {mid: field_of_mark(mesh, mark[level]) for mid, mark in regions['marks'].items() if mark.get(level) and IX.mark_part(mid) == pid}
                nd, nf = tidy(*cut(d, edge[s].g(mesh['v']), fields))
                for mid, fv in nf.items():
                    reg = region_from_field({'v': nd['POSITION'], 'f': nd['indices']}, fv)
                    if reg:
                        regions['marks'][mid][level] = reg
                    else:
                        regions['marks'][mid].pop(level, None)
                new[pid] = nd; count.setdefault(pid, {})[level] = len(nd['indices'])
                if level == 'full':
                    box[pid] = nd['POSITION'].min(0), nd['POSITION'].max(0)
                print(' ', level, pid, len(d['indices']), '->', len(nd['indices']))
        IX.write_glb(path, without(j, b, gone), b, new)
        P = parts_of(*read_glb(path)); at = np.concatenate([d['POSITION'] for d in P.values()])
        man['levels'][level].update(triangles=int(sum(len(d['indices']) for d in P.values())), vertices=len(at), bytes=os.path.getsize(path),
                                    bbox={'min': [round(float(x), 6) for x in at.min(0)], 'max': [round(float(x), 6) for x in at.max(0)]})
    man['parts'] = [p for p in man['parts'] if p['id'] not in gone]; man.pop('window', None)
    for p in man['parts']:
        p.pop('window', None); p.pop('window_split', None)
        if p['id'] in count:
            lo, hi = box[p['id']]; p['triangles'].update(count[p['id']]); p['no_lines'] = True
            p['bbox'] = {'min': [round(float(x), 6) for x in lo], 'max': [round(float(x), 6) for x in hi]}; p['center'] = [round(float(x), 6) for x in (lo + hi) / 2]
    # (the list of landmarks has a line for each: the lines of the others stay as they are)
    lp = os.path.join(ROOT, DIR, 'landmarks.json'); lines = open(lp, encoding='utf-8').read().split('\n')
    row = lambda x: x.strip().startswith('{"id"'); ours = [k for k, x in enumerate(lines) if row(x) and json.loads(x.strip().rstrip(','))['part'] in gone]   # noqa: E731
    print('landmarks that go:', [json.loads(lines[k].strip().rstrip(','))['id'] for k in ours])
    lines = [x for k, x in enumerate(lines) if k not in ours]; last = max(k for k, x in enumerate(lines) if row(x)); lines[last] = lines[last].rstrip(',')
    left = {r['id'] for r in json.loads('\n'.join(lines))['landmarks']}
    regions['marks'] = {k: v for k, v in regions['marks'].items() if k.split('@')[0] in left}; man['landmarks']['count'] = len(left)
    open(lp, 'w', encoding='utf-8').write('\n'.join(lines))
    with open(mp, 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=1 if raw.startswith('{\n') else None, separators=None if raw.startswith('{\n') else (',', ':'))
    json.dump(regions, open(rp, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
