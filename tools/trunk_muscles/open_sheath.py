"""Open the front of the rectus sheath, as textbook figures of the abdominal wall draw it (person 2026-12-21, after
the OpenStax figure "Major muscles of the body": the red rectus with its pale tendinous intersections must show).
Cut away, on both sides and all three levels:
  - the front layer of the rectus sheath (everything in front of the middle of the rectus),
  - the parts of the external and internal oblique aponeuroses that lie in front of the rectus,
along the edge of the rectus (linea semilunaris laterally, the edge next to the linea alba medially).
Triangles across the cut line are clipped, so the cut edge is a clean line. Landmark paint is carried over.
Run after tools/trunk_muscles/intersections.py and before tools/baked_lines/bake.py and tools/tendons/apply.py:
    /tmp/v/bin/python -I tools/trunk_muscles/open_sheath.py
Refuses to run twice (manifest "sheath_opened"); rebuild or restore the region's models first."""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
import intersections as IX
sys.path.insert(0, os.path.join(HERE, '..', 'tendons'))
import manual as TM
from intersections import read_glb, parts_of, write_glb, field_of_mark, region_from_field

DIR = 'models/thorax_muscles'
MARGIN_LAT, MARGIN_MED, MARGIN_END = 0.0015, 0.0005, 0.002
STEP = 0.002


class Window:
    """g(p) > 0 inside the window over one side's rectus"""
    def __init__(self, rectus):
        v = rectus['POSITION'].astype(np.float64); ax = np.abs(v[:, 0])
        self.y0, self.y1 = v[:, 1].min() - MARGIN_END, v[:, 1].max() + MARGIN_END
        ys = np.arange(v[:, 1].min(), v[:, 1].max() + STEP, STEP); lat, med = [], []
        for y in ys:
            s = ax[np.abs(v[:, 1] - y) < 0.004]
            lat.append(s.max() if len(s) else np.nan); med.append(s.min() if len(s) else np.nan)
        fill = lambda a: np.interp(ys, ys[np.isfinite(a)], np.array(a)[np.isfinite(a)])   # noqa: E731
        self.ys = ys; self.lat = gaussian_filter1d(fill(lat), 0.012 / STEP, mode='nearest'); self.med = gaussian_filter1d(fill(med), 0.012 / STEP, mode='nearest')
        self.kd = cKDTree(v[:, :2]); self.z = v[:, 2]

    def zc(self, p):
        _, ii = self.kd.query(p[:, :2], k=12)
        return self.z[ii].mean(1)

    def g(self, p, sheath):
        ax = np.abs(p[:, 0]); y = p[:, 1]
        g = np.minimum(self.y1 - y, y - self.y0)
        if sheath:      # the whole front layer, round to the edge of the muscle
            return np.minimum(g, p[:, 2] - self.zc(p))
        g = np.minimum(g, np.interp(y, self.ys, self.lat) + MARGIN_LAT - ax)
        g = np.minimum(g, ax - np.interp(y, self.ys, self.med) + MARGIN_MED)
        return np.minimum(g, p[:, 2] - 0.02)


def clip(d, g, extra):
    """keep the part of every triangle where g <= 0. d: attributes + indices; extra: {name: per-vertex array} carried too.
    Returns (new d, new extra)."""
    keys = [k for k in d if k != 'indices']
    cols = {k: [np.asarray(d[k], dtype=np.float64)] for k in keys}; ex = {k: [np.asarray(v, dtype=np.float64)] for k, v in extra.items()}
    n = len(d['POSITION']); new_rows = {k: [] for k in keys}; new_ex = {k: [] for k in extra}; cache = {}
    def cut(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in cache:
            t = g[a] / (g[a] - g[b])
            for k in keys:
                new_rows[k].append(cols[k][0][a] * (1 - t) + cols[k][0][b] * t)
            for k in extra:
                new_ex[k].append(ex[k][0][a] * (1 - t) + ex[k][0][b] * t)
            cache[key] = n + len(cache)
        return cache[key]
    out = []
    inside = g > 0
    for tri in d['indices']:
        ins = inside[tri]; c = int(ins.sum())
        if c == 0:
            out.append(tri); continue
        if c == 3:
            continue
        poly = []
        for i in range(3):
            a, b = int(tri[i]), int(tri[(i + 1) % 3])
            if not inside[a]:
                poly.append(a)
            if inside[a] != inside[b]:
                poly.append(cut(a, b))
        for i in range(1, len(poly) - 1):
            out.append([poly[0], poly[i], poly[i + 1]])
    nd = {}
    for k in keys:
        arr = np.concatenate([cols[k][0], np.array(new_rows[k]).reshape(-1, cols[k][0].shape[1]) if cols[k][0].ndim > 1 else np.array(new_rows[k])]) if new_rows[k] else cols[k][0]
        if k in ('NORMAL', '_SNORMAL'):
            arr = arr / np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-12)
        nd[k] = arr
    F = np.array(out, dtype=np.int64).reshape(-1, 3)
    used = np.unique(F); remap = -np.ones(len(nd['POSITION']), dtype=np.int64); remap[used] = np.arange(len(used))
    for k in keys:
        nd[k] = nd[k][used]
    nd['indices'] = remap[F]
    ne = {k: np.concatenate([ex[k][0], np.array(new_ex[k])])[used] if new_ex[k] else ex[k][0][used] for k in extra}
    return nd, ne


def main():
    mp = os.path.join(ROOT, DIR, 'manifest.json'); man = json.load(open(mp, encoding='utf-8'))
    if man.get('sheath_opened'):
        raise SystemExit('already opened (manifest "sheath_opened")')
    IX._mark_parts()
    regions = json.load(open(os.path.join(ROOT, DIR, 'landmark_regions.json'), encoding='utf-8'))
    jf, bf = read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb')); Pf = parts_of(jf, bf)
    win = {s: Window(Pf[f'muscle.rectus_abdominis_{s}']) for s in 'rl'}
    counts = {}
    for level in ('full', 'medium', 'low'):
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = read_glb(path); P = parts_of(j, b); new = {}
        for s in 'rl':
            for name in ('rectus_sheath', 'external_oblique', 'internal_oblique'):
                pid = f'muscle.{name}_{s}'; d = P[pid]
                g = win[s].g(d['POSITION'].astype(np.float64), name == 'rectus_sheath')
                fields = {}
                for mid, mark in regions['marks'].items():
                    rec = mark.get(level)
                    if rec and IX.mark_part(mid) == pid:
                        fields[mid] = field_of_mark({'v': d['POSITION'].astype(np.float64), 'f': d['indices']}, rec)
                nd, nf = clip(d, g, fields)
                if name != 'rectus_sheath':
                    # split the triangles that the border of the aponeurosis crosses, so that the pale tendon ends in
                    # a clean line on these coarse sheets (tools/tendons/manual.py draws the border)
                    h = TM.oblique_border(nd['POSITION'].astype(np.float64))
                    a1, f1 = clip(nd, h, nf); a2, f2 = clip(nd, -h, nf)
                    off = len(a1['POSITION'])
                    nd = {k: np.concatenate([a1[k], a2[k]]) for k in a1 if k != 'indices'}
                    nd['indices'] = np.concatenate([a1['indices'], a2['indices'] + off])
                    nf = {k: np.concatenate([f1[k], f2[k]]) for k in f1}
                for mid, fv in nf.items():
                    reg = region_from_field({'v': nd['POSITION'], 'f': nd['indices']}, fv)
                    if reg:
                        regions['marks'][mid][level] = reg
                    else:
                        regions['marks'][mid].pop(level, None)
                new[pid] = nd; counts.setdefault(pid, {})[level] = [len(d['indices']), len(nd['indices'])]
        write_glb(path, j, b, new)
        print(level, {k: v[level] for k, v in counts.items()})
    for prt in man['parts']:
        if prt['id'] in counts and isinstance(prt.get('triangles'), dict):
            prt['triangles'].update({lv: c[1] for lv, c in counts[prt['id']].items()})
    man['sheath_opened'] = {'about': 'front of the rectus sheath and the oblique aponeuroses over the rectus cut away (tools/trunk_muscles/open_sheath.py), as textbook figures draw the abdominal wall'}
    json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(regions, open(os.path.join(ROOT, DIR, 'landmark_regions.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    # the drawn lines of the cut parts: none inside the window
    lp = os.path.join(ROOT, DIR, 'extra_lines.json'); L = json.load(open(lp, encoding='utf-8'))
    for prt in L['parts']:
        pid = prt['id']; s = pid[-1]
        if not any(n in pid for n in ('rectus_sheath', 'external_oblique', 'internal_oblique')):
            continue
        for key in ('edges', 'kept'):
            e = prt.get(key) or []
            if not e:
                continue
            a = np.array(e, dtype=np.float64); mid = (a[:, 0:3] + a[:, 3:6]) / 2
            keep = win[s].g(mid, 'rectus_sheath' in pid) <= 0
            prt[key] = [row for row, k in zip(e, keep) if k]
    json.dump(L, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
