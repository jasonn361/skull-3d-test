"""Pale tendons, step 2: write each muscle vertex's tendon mark into the models.
The mark is the alpha of COLOR_0 (1 = muscle belly, 0 = tendon / aponeurosis); the cel shader draws marked
surface pale (js/cel-material.js, vTendon). Bones and every other layer keep alpha 1.
Sources of the mark, in this order:
  1. tools/tendons/manual.py RULES[part id] (a border taken from textbook figures where the source has none)
  2. WHOLE: parts that are tendon or aponeurosis all over; EVEN: parts whose source border is evened out
  3. the nearest face of the Z-Anatomy source object (tools/tendons/extract.py): its 'Tendon' material
Run: /tmp/v/bin/python -I tools/tendons/apply.py [region ...] [--only part,part]   (default: every muscle region)
--only: these parts alone ("muscle.x_r" or just "x"), every other part's mark stays as it is; where the source's file is not at hand,
the marks they have stand for the source's. Parts whose shape was changed after the source keep the marks they carry (manual.CARRIED).
Idempotent (the alpha is rewritten from scratch). Writes tools/tendons/REPORT.json (per part: share marked, source)."""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles')); sys.path.insert(0, HERE)
from intersections import read_glb, parts_of, write_glb
import manual

REGIONS = ['lower_limb_muscles', 'upper_limb_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles', 'neck_muscles']
SOURCE = os.environ.get('TENDON_SOURCE', '/tmp/tendons/source.npz'); SRC = np.load(SOURCE) if os.path.exists(SOURCE) else None
_prox = {}


SOFT = 0.02    # the mark runs from 0 to 1 over this distance each side of the border: wider than a triangle, so the
               # mark is a plain ramp across the border and the 0.5 line drawn by the shader runs straight through
               # the triangles instead of in a sawtooth along their edges


def soft(d):
    """signed distance to the border (metres, + inside the tendon) -> mark"""
    return np.clip(0.5 + np.asarray(d) / (2 * SOFT), 0.0, 1.0)


def source_mark(pid, pts):
    if pid + '__v' not in SRC.files:
        return None
    if pid not in _prox:
        v, f, t = SRC[pid + '__v'], SRC[pid + '__f'], SRC[pid + '__t'].astype(bool)
        c = np.concatenate([v[f].mean(1), v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]]); tt = np.tile(t, 4)
        _prox[pid] = (cKDTree(c[tt]) if tt.any() else None, cKDTree(c[~tt]) if (~tt).any() else None)
    kt, km = _prox[pid]
    if kt is None:
        return np.zeros(len(pts))
    if km is None:
        return np.ones(len(pts))
    return soft((km.query(pts)[0] - kt.query(pts)[0]) / 2)


def even(pid, mm):
    """the border of the source's tendon faces with its steps smoothed away over about mm millimetres, measured along the part's own
    surface: a function of points (metres) that gives the signed distance to it (metres, + inside the tendon)"""
    v, f, t = SRC[pid + '__v'], SRC[pid + '__f'], SRC[pid + '__t'].astype(bool); c = np.concatenate([v[f].mean(1), v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]]); tt = np.tile(t, 4)
    d = (cKDTree(c[~tt]).query(v)[0] - cKDTree(c[tt]).query(v)[0]) / 2; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); n = np.bincount(e[:, 0], minlength=len(v)) + np.bincount(e[:, 1], minlength=len(v)) + 1.0
    length = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).mean()
    for _ in range(max(1, int(round(1.5 * (mm / 1000 / length) ** 2 * 2)))):
        d = (d + np.bincount(e[:, 0], d[e[:, 1]], len(v)) + np.bincount(e[:, 1], d[e[:, 0]], len(v))) / n
    tree = cKDTree(v)

    def at(p):
        r, i = tree.query(np.asarray(p, float), k=4); w = 1 / (r + 1e-6); return (d[i] * w).sum(1) / w.sum(1)
    return at


def bare(a):
    """muscle.x of muscle.x_r, x_r or x"""
    a = a if a.startswith('muscle.') else 'muscle.' + a
    return a[:-2] if a.endswith(('_r', '_l')) else a


def main():
    args = sys.argv[1:]; only = set()
    if '--only' in args:
        i = args.index('--only'); only = {bare(a) for a in args[i + 1].split(',')}; del args[i:i + 2]
    elif SRC is None:
        raise SystemExit(f'{SOURCE} is not there (tools/tendons/extract.py writes it)')
    regions = [a for a in args if not a.startswith('-')] or REGIONS
    rp = os.path.join(HERE, 'REPORT.json')
    report = json.load(open(rp)) if os.path.exists(rp) else {}
    for region in regions:
        rep = report[region] = report.get(region, {}) if only else {}
        for level in ('full', 'medium', 'low'):
            path = os.path.join(ROOT, 'models', region, f'muscles_{level}.glb')
            j, binc = read_glb(path); P = parts_of(j, binc); new = {}
            for pid, d in P.items():
                pts = d['POSITION'].astype(np.float64); nrm = d['NORMAL'].astype(np.float64)
                base = bare(pid)
                if base not in only if only else base in manual.CARRIED and d['COLOR_0'][:, 3].min() < 65535:
                    if level == 'full' and not only:
                        rep[pid] = {'tendon_share': round(float(np.mean(d['COLOR_0'][:, 3] < 32768)), 3), 'from': 'source, carried along'}
                    continue
                src = source_mark(pid, pts) if SRC is not None else 1 - d['COLOR_0'][:, 3] / 65535
                how = 'source' if src is not None else 'none'
                if src is None:
                    src = np.zeros(len(pts))
                if base in manual.WHOLE:
                    t, how = np.ones(len(pts)), 'whole'
                elif base in manual.EVEN:
                    t, how = soft(even(pid, manual.EVEN[base])(pts)), 'source, evened out'
                elif base in manual.RULES:
                    t, how = manual.RULES[base](pts, nrm, src, pid, region), 'textbook border'
                else:
                    t = src
                col = d['COLOR_0'].copy()
                col[:, 3] = np.round((1.0 - np.clip(t, 0, 1)) * 65535).astype(col.dtype)
                d2 = dict(d); d2['COLOR_0'] = col; new[pid] = d2
                if level == 'full':
                    rep[pid] = {'tendon_share': round(float(np.mean(t > 0.5)), 3), 'from': how}
            write_glb(path, j, binc, new)
        mp = os.path.join(ROOT, 'models', region, 'manifest.json'); raw = open(mp).read(); m = json.loads(raw)
        vd = m.get('vertex_data', {})
        if 'COLOR_0' in vd and 'alpha' not in vd['COLOR_0']:
            vd['COLOR_0'] += '; alpha 1 = muscle belly, 0 = tendon or aponeurosis (tools/tendons)'
            json.dump(m, open(mp, 'w'), ensure_ascii=False, indent=(1 if raw.startswith('{\n ') else None), separators=(None if raw.startswith('{\n ') else (',', ':')))
        print(region, 'parts', len(rep), 'with tendon', sum(1 for v in rep.values() if v['tendon_share'] > 0))
    json.dump(report, open(rp, 'w'), indent=1, sort_keys=True)


if __name__ == '__main__':
    main()
