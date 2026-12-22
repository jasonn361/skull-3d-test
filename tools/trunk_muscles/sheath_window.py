"""The window in the front of the rectus sheath (person 2026-12-21: "Have both" = the abs with the sheath closed, as
on a body, and with it cut away, as textbook figures such as OpenStax "Major muscles of the body" draw it).
Nothing is removed. On both sides and all three levels, the triangles of
  - the front layer of the rectus sheath,
  - the external and internal oblique aponeuroses and the transversus abdominis aponeurosis in front of the rectus
are split along the edge of the rectus (linea semilunaris laterally, the edge of the linea alba medially) and put
LAST in the part's index. The manifest part gets "window": {level: triangles before the window}; the page draws
only those when the sheath is open (js/viewer.js setWindowOpen). Landmark paint is carried over.
Run after tools/muscles/more_detail.py and before tools/tendons/apply.py (safe to run again):
    /tmp/v/bin/python -I tools/trunk_muscles/sheath_window.py"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
import intersections as IX
from intersections import read_glb, parts_of, write_glb, field_of_mark, region_from_field

DIR = 'models/thorax_muscles'
NAMES = ('rectus_sheath', 'internal_oblique', 'transversus_abdominis', 'external_oblique')     # (the external oblique last: see LIFT)
MARGIN_LAT, MARGIN_MED, MARGIN_END = 0.0015, 0.0005, 0.002
MARGIN_TOP = 0.02    # (the sheath ends in a ragged edge just above the muscle's slips to the cartilages: all of it goes)
STEP = 0.002
EPS = 1e-7
XIPHOID_TIP = 1.2209      # (content fact, tools/trunk_muscles/data.py levels)
# Shut, one clean sheet must show over the muscle. In the model the sheets cross each other and the muscle pokes through
# them in places. So the points of two sheets' windows are brought forward where needed (metres in front): the rectus
# sheath in front of the muscle, and the external oblique aponeurosis (the outermost layer of the front of the sheath)
# in front of the muscle and of the other three sheets.
LIFT = {'rectus_sheath': 0.0008, 'external_oblique': 0.0016}
LIFT_K = {'full': 1.0, 'medium': 2.5, 'low': 4.0}      # (the lighter levels' larger triangles cut corners: more room)


class Window:
    """g(p) > 0 inside the window over one side's rectus"""
    def __init__(self, rectus, pyramidalis):
        v = rectus['POSITION'].astype(np.float64); ax = np.abs(v[:, 0])
        w = np.concatenate([v, pyramidalis['POSITION'].astype(np.float64)]); self.kd_front = cKDTree(w[:, :2]); self.z_front = w[:, 2]
        self.y0, self.y1 = v[:, 1].min() - MARGIN_END, v[:, 1].max() + MARGIN_TOP
        ys = np.arange(v[:, 1].min(), v[:, 1].max() + STEP, STEP); lat, med = [], []
        for y in ys:
            s = ax[np.abs(v[:, 1] - y) < 0.004]
            lat.append(s.max() if len(s) else np.nan); med.append(s.min() if len(s) else np.nan)
        fill = lambda a: np.interp(ys, ys[np.isfinite(a)], np.array(a)[np.isfinite(a)])   # noqa: E731
        self.ys = ys; self.lat = gaussian_filter1d(fill(lat), 0.012 / STEP, mode='nearest'); self.med = gaussian_filter1d(fill(med), 0.012 / STEP, mode='nearest')
        self.kd = cKDTree(v[:, :2]); self.z = v[:, 2]

    def add_front(self, pts):
        """more points that a later sheet must lie in front of"""
        w = np.concatenate([self.kd_front.data, pts[:, :2]]); self.z_front = np.concatenate([self.z_front, pts[:, 2]]); self.kd_front = cKDTree(w)

    def front(self, p):
        """z of the foremost point within 5 mm of the points' x, y"""
        out = np.full(len(p), -np.inf)
        for i, ii in enumerate(self.kd_front.query_ball_point(p[:, :2], 0.005)):
            if ii:
                out[i] = self.z_front[ii].max()
        return out

    def zc(self, p):
        _, ii = self.kd.query(p[:, :2], k=12)
        return self.z[ii].mean(1)

    def g(self, p, sheath):
        ax = np.abs(p[:, 0]); y = p[:, 1]
        g = np.minimum(self.y1 - y, y - self.y0)
        # the linea alba stays (it ends at the tip of the xiphoid process: above it the window reaches the midline)
        g = np.minimum(g, np.where(y > XIPHOID_TIP, 1.0, ax - np.interp(y, self.ys, self.med) + MARGIN_MED))
        if sheath:      # the whole front layer, round to the lateral edge of the muscle
            return np.minimum(g, p[:, 2] - self.zc(p))
        g = np.minimum(g, np.interp(y, self.ys, self.lat) + MARGIN_LAT - ax)
        return np.minimum(g, p[:, 2] - 0.02)


def split(d, g, extra):
    """split every triangle along g = 0 (new points shared by both sides) and order the triangles: g <= 0 first, the
    window (g > 0) last. Returns (attributes + indices, extra per-vertex arrays, triangles before the window)."""
    keys = [k for k in d if k != 'indices']
    cols = {k: np.asarray(d[k], dtype=np.float64) for k in keys}; ex = {k: np.asarray(v, dtype=np.float64) for k, v in extra.items()}
    n = len(d['POSITION']); new_rows = {k: [] for k in keys}; new_ex = {k: [] for k in extra}; cache = {}
    g = np.where(np.abs(g) < EPS, 0.0, g)
    def cut(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in cache:
            t = g[key[0]] / (g[key[0]] - g[key[1]])
            for k in keys:
                new_rows[k].append(cols[k][key[0]] * (1 - t) + cols[k][key[1]] * t)
            for k in extra:
                new_ex[k].append(ex[k][key[0]] * (1 - t) + ex[k][key[1]] * t)
            cache[key] = n + len(cache)
        return cache[key]
    out, win = [], []
    for tri in d['indices']:
        s = np.sign(g[tri])
        if not (s > 0).any():
            out.append(tri); continue
        if not (s < 0).any():
            win.append(tri); continue
        pa, pb = [], []         # the two polygons: outside, window
        for i in range(3):
            a, b = int(tri[i]), int(tri[(i + 1) % 3])
            if s[i] <= 0:
                pa.append(a)
            if s[i] >= 0:
                pb.append(a)
            if s[i] * s[(i + 1) % 3] < 0:
                c = cut(a, b); pa.append(c); pb.append(c)
        for poly, to in ((pa, out), (pb, win)):
            for i in range(1, len(poly) - 1):
                to.append([poly[0], poly[i], poly[i + 1]])
    nd = {}
    for k in keys:
        arr = np.concatenate([cols[k], np.array(new_rows[k]).reshape(len(new_rows[k]), *cols[k].shape[1:])]) if new_rows[k] else cols[k]
        if k in ('NORMAL', '_SNORMAL'):
            arr = arr / np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-12)
        nd[k] = arr
    nd['indices'] = np.array(out + win, dtype=np.int64).reshape(-1, 3)
    ne = {k: np.concatenate([ex[k], np.array(new_ex[k])]) if new_ex[k] else ex[k] for k in extra}
    return nd, ne, len(out)


def lift(d, w, name, n_out, level):
    """bring the window's points forward (see LIFT); the step is spread over 8 mm around (largest nearby, then
    averaged), so that the sheet stays smooth. The window's points are then added to what later sheets must clear."""
    ids = np.unique(np.asarray(d['indices'])[n_out:]); p = np.asarray(d['POSITION'], dtype=np.float64).copy()
    if len(ids) and name in LIFT:
        q = p[ids]; need = np.maximum(w.front(q) + LIFT[name] * LIFT_K[level] - q[:, 2], 0.0)
        # (by x, y only: a sheet is a thin shell, and its outer and inner face must step forward together, or the
        # inner face would come through the outer one)
        kd = cKDTree(q[:, :2]); mx = lambda a, r: np.array([a[ii].max() for ii in kd.query_ball_point(q[:, :2], r)])   # noqa: E731
        top = mx(need, 0.008); step = np.array([top[ii].mean() for ii in kd.query_ball_point(q[:, :2], 0.004)])
        p[ids, 2] += np.maximum(step, mx(need, 0.002))
    if len(ids):
        w.add_front(p[ids])
    d = dict(d); d['POSITION'] = p
    return d


def main():
    mp = os.path.join(ROOT, DIR, 'manifest.json'); man = json.load(open(mp, encoding='utf-8'))
    IX._mark_parts()
    rp = os.path.join(ROOT, DIR, 'landmark_regions.json'); regions = json.load(open(rp, encoding='utf-8'))
    jf, bf = read_glb(os.path.join(ROOT, DIR, 'muscles_full.glb')); Pf = parts_of(jf, bf)
    counts = {}; done = {p['id']: p['window_split'] for p in man['parts'] if p.get('window_split')}
    for level in ('full', 'medium', 'low'):
        path = os.path.join(ROOT, DIR, f'muscles_{level}.glb'); j, b = read_glb(path); P = parts_of(j, b); new = {}
        win = {s: Window(Pf[f'muscle.rectus_abdominis_{s}'], Pf[f'muscle.pyramidalis_{s}']) for s in 'rl'}
        for s in 'rl':
            for name in NAMES:
                pid = f'muscle.{name}_{s}'; d = P[pid]
                if done.get(pid, {}).get(level, [0, 0])[0] == len(d['indices']):     # split already
                    counts.setdefault(pid, {})[level] = tuple(done[pid][level]); new[pid] = lift(d, win[s], name, done[pid][level][1], level); continue
                g = win[s].g(d['POSITION'].astype(np.float64), name == 'rectus_sheath')
                fields = {}
                for mid, mark in regions['marks'].items():
                    rec = mark.get(level)
                    if rec and IX.mark_part(mid) == pid:
                        fields[mid] = field_of_mark({'v': d['POSITION'].astype(np.float64), 'f': d['indices']}, rec)
                nd, nf, n_out = split(d, g, fields)
                for mid, fv in nf.items():
                    reg = region_from_field({'v': nd['POSITION'], 'f': nd['indices']}, fv)
                    if reg:
                        regions['marks'][mid][level] = reg
                    else:
                        regions['marks'][mid].pop(level, None)
                new[pid] = lift(nd, win[s], name, n_out, level); counts.setdefault(pid, {})[level] = (len(nd['indices']), n_out)
        write_glb(path, j, b, new)
        man['levels'][level]['triangles'] = int(sum(len(d['indices']) for d in parts_of(*read_glb(path)).values()))
        man['levels'][level]['bytes'] = os.path.getsize(path)
        print(level, {k: v[level] for k, v in counts.items()})
    for prt in man['parts']:
        if prt['id'] in counts:
            if isinstance(prt.get('triangles'), dict):
                prt['triangles'].update({lv: c[0] for lv, c in counts[prt['id']].items()})
            prt['window'] = {lv: c[1] for lv, c in counts[prt['id']].items()}
            prt['window_split'] = {lv: list(c) for lv, c in counts[prt['id']].items()}
    man['window'] = {'id': 'rectus_sheath', 'about': 'the front of the rectus sheath: the listed parts\' "window" triangles (the last of their index) are left out while it is open (tools/trunk_muscles/sheath_window.py)'}
    json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(regions, open(rp, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
