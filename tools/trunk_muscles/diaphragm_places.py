"""The places of the diaphragm that textbooks name (after tools/trunk_muscles/lumbar_part.py has given it its shape): their painted
areas on every level and their records. The words (cards, facts, names, tip, questions) are written by diaphragm_content.py.

  openings       the margin of the caval opening, of the oesophageal hiatus and of the aortic hiatus: a hole cannot be painted
  lumbar part    the two crura, the median, the two medial and the two lateral arcuate ligaments
  parts          sternal, costal and lumbar part, from the border of the diaphragm up to the central tendon
  central tendon where the tendon mark of the model lies (COLOR_0 alpha under one half), without the pale crura
  domes          a round patch on top of each

VTT names the oesophageal and the aortic opening, the crura, the lumbar part and the domes (pp. 14, 167, 199, 218, 228 to 230, 253,
263, 264, 268); the others stand in Hà Nội "Các cơ và mạc của cổ và thân" 2.4 and in Gray. Where each lies on the muscle:

  crura          from their tips up to the central tendon. Hà Nội 2.4, TeachMeAnatomy: fibres of the right crus cross to the left in
                 front of the aorta and run round the oesophagus, so both margins of that opening belong to the right crus
  arcuate lig.   median: the arch in which the inner edges of the crura meet; medial: from the crus to the tip of the first lumbar
                 transverse process, over psoas major; lateral: from there over quadratus lumborum to the twelfth rib
  sternal part   as wide as the xiphoid process it springs from; costal part: what lies between it and the lumbar part

The lines are measured on the close-up model (rims of the openings, lower border of the arches) and serve all three levels. The
borders between the parts and beside the crura are those lumbar_part.py cuts the triangles along (borders), so they run clean.

    /tmp/v/bin/python tools/trunk_muscles/diaphragm_places.py [--check]     (numpy, scipy, trimesh, embreex; 5 seconds)
--check writes nothing; it exits 1 when the stored areas are not the ones this tool makes from the models as they are."""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'pelvis')]
import intersections as IX  # noqa: E402
import lumbar_part as LP  # noqa: E402
from geom import region_from_field, region_area_mm2, r5  # noqa: E402

DIR, PART, LEVELS, RAMP, TENDON = LP.DIR, LP.PART, LP.LEVELS, LP.RAMP, LP.TENDON
TAG = 'made by tools/trunk_muscles/diaphragm_places.py'
HAIR = {'full': 0.35, 'medium': 1.2, 'low': 2.5}   # mm: neighbouring areas overlap by this much, so that no seam shows between them (the points on a border lie so near to it)
SPINE = np.array([0., -20.])                       # x, z of the middle of the vertebral bodies
ARCH = 1094.0               # mm: the height at which the medial arch leaves the side of the crus
WIDE = {'full': 1.0, 'medium': 1.3, 'low': 2.0}    # the bands are wider on the lighter models, whose triangles are wider


def model(pack, level, part):
    d = IX.parts_of(*IX.read_glb(os.path.join(ROOT, 'models', pack, next(f for f in sorted(os.listdir(os.path.join(ROOT, 'models', pack))) if f.endswith(f'_{level}.glb')))))[part]
    return np.asarray(d['POSITION'], float) * 1000, np.asarray(d['indices']).reshape(-1, 3), d


# ---------------------------------------------------------------- the lines, on the close-up model
def ring(s, c, axis, reach, high=14.0, turns=1):
    """the rim of a hole: in every direction from the line through c along `axis` the nearest point of the sheet (72 points)"""
    for _ in range(turns + 1):
        w = np.asarray(axis, float) / np.linalg.norm(axis); u = np.cross(w, [1, 0, 0]); u /= np.linalg.norm(u); t = np.cross(w, u)
        q = s - c; h = q @ w; p = q - h[:, None] * w; r = np.linalg.norm(p, axis=1); k = (np.abs(h) < high) & (r < reach); a = np.floor((np.degrees(np.arctan2(p[k] @ t, p[k] @ u)) + 180) / 5).astype(int) % 72
        S, R = s[k], r[k]; out = np.array([S[a == i][np.argmin(R[a == i])] for i in range(72) if (a == i).any()])
        axis = np.linalg.svd(out - out.mean(0), full_matrices=False)[2][2] * np.sign(np.linalg.svd(out - out.mean(0), full_matrices=False)[2][2] @ w); c = out.mean(0)      # the plane of the rim
    return out


def lines():
    """the rims of the openings and the lower border of the arches (mm), and how far the lateral arches and the xiphoid process reach"""
    v, f, _ = model('thorax_muscles', 'full', PART); s = trimesh.sample.sample_surface(trimesh.Trimesh(v, f, process=False), 400000, seed=1)[0]; L = {}
    L['caval_opening'] = ring(s, np.array([-16., 1247., 18.]), (0, 1, 0), 24)
    L['oesophageal_hiatus'] = ring(s, np.array([4., 1235., 5.]), (0, .76, -.65), 20)
    a = ring(s, np.array([3.5, 1124., 12.]), (0, .2, 1), 40, high=22, turns=0); L['aortic_hiatus'] = a[a[:, 1] > 1100]      # (open below: only its arch and sides)
    q = s[(s[:, 1] < 1190) & (s[:, 2] < 30)]; L['rib'], L['xiphoid'] = LP.reaches()
    for side, name in ((-1, 'right'), (1, 'left')):
        p = q[q[:, 0] * side > 0]; x = p[:, 0] * side; a = np.degrees(np.arctan2(x - SPINE[0], p[:, 2] - SPINE[1])); near = np.hypot(x, p[:, 2] - SPINE[1]) < 52
        low = lambda k: p[k][np.argmin(p[k][:, 1])]                                                          # noqa: E731,B023
        L['medial_' + name] = np.array([low(k) for k in [near & (a >= b) & (a < b + 4) & (x > 22) & (x < 39) for b in range(34, 122, 4)] if k.any()]); L['medial_' + name] = L['medial_' + name][L['medial_' + name][:, 1] > ARCH]
        L['lateral_' + name] = np.array([low(k) for k in [(x >= b) & (x < b + 1.5) & (p[:, 2] < -30) for b in np.arange(37, L['rib'], 1.5)] if k.any()])
    return L


# ---------------------------------------------------------------- the areas: for every point how far outside the area it lies (mm, < 0 inside)
def fields(v, alpha, L, wide=1.0):
    x, y, z = v.T; far = lambda name, w: cKDTree(np.vstack([thick(L[n]) for n in name])).query(v)[0] - w * wide          # noqa: E731
    top = np.maximum.reduce; tendon = np.where(y > TENDON, (alpha - 0.5) * 2 * RAMP, RAMP); by = {k: f for k, (f, _) in LP.borders(v, L['rib'], L['xiphoid']).items()}
    lumbar = top([by['lumbar'], z - 30]); sternal = top([by['sternal'], 45 - z]); crus = top([lumbar, -tendon])
    dome = lambda cx, cz: top([np.hypot(x - cx, z - cz) - 34, 1200 - y])                                               # noqa: E731
    return {
        'central_tendon': tendon,
        'sternal_part': top([sternal, -tendon]), 'costal_part': top([-tendon, -lumbar, -sternal]), 'lumbar_part': crus,
        'right_dome': dome(-62, 30), 'left_dome': dome(58, 5),
        'right_crus': top([crus, by['right crus'], by['crura']]), 'left_crus': top([crus, -by['right crus'], by['crura']]),
        'median_arcuate_ligament': top([far(['aortic_hiatus'], 6), 1137 - y]),
        'medial_arcuate_ligament': far(['medial_right', 'medial_left'], 5.5), 'lateral_arcuate_ligament': far(['lateral_right', 'lateral_left'], 5.5),
        'caval_opening': far(['caval_opening'], 4.5), 'oesophageal_hiatus': far(['oesophageal_hiatus'], 4), 'aortic_hiatus': top([far(['aortic_hiatus'], 4), 1116 - y])}


def thick(line, step=0.5):
    """points along a line, half a millimetre apart"""
    n = np.maximum(1, (np.linalg.norm(np.diff(line, axis=0), axis=1) / step).astype(int)); n[np.linalg.norm(np.diff(line, axis=0), axis=1) > 12] = 1
    return np.vstack([line[i] + (line[i + 1] - line[i]) * np.arange(k)[:, None] / k for i, k in enumerate(n)] + [line[-1:]])


# id: (which of two areas lies on top, colour of the palette, where its name goes: the sides it is seen from, best first; one name place per side for a pair)
FRONT, BACK, BELOW, ABOVE, UNDER = (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0), (0, -0.4, 1)        # (UNDER: from in front and a little below, past the front border)
LOOK = {
    'costal_part': (0.50, 1, [((0.6, 0, 0.8), None), ((-0.6, 0, 0.8), None), (BACK, None)]),
    'lumbar_part': (0.50, 2, [(BACK, None), (FRONT, None)]),
    'sternal_part': (0.50, 8, [(FRONT, None), (ABOVE, None), (BELOW, None)]),
    'central_tendon': (0.55, 10, [(ABOVE, None), (BELOW, None)]),
    'right_dome': (0.60, 5, [((0, 0.8, 0.6), None), (BELOW, None)]),
    'left_dome': (0.60, 11, [((0, 0.8, 0.6), None), (BELOW, None)]),
    'right_crus': (0.72, 6, [(UNDER, None), (BACK, None)]),
    'left_crus': (0.72, 7, [(UNDER, None), (BACK, None)]),
    'lateral_arcuate_ligament': (0.75, 9, [(UNDER, -1), (UNDER, 1), (BACK, -1), (BACK, 1)]),
    'medial_arcuate_ligament': (0.76, 3, [(UNDER, -1), (UNDER, 1), (BACK, -1), (BACK, 1)]),
    'aortic_hiatus': (0.80, 0, [(UNDER, None), (BACK, None)]),
    'median_arcuate_ligament': (0.82, 5, [(UNDER, None), (BACK, None)]),
    'oesophageal_hiatus': (0.84, 9, [(BELOW, None), (ABOVE, None)]),
    'caval_opening': (0.84, 1, [((0, 0.8, -0.6), None), (BELOW, None)]),
}


# Places seen from above or from below: the surface there points almost straight up or down, so its own direction would turn the body any
# way round. They are looked at from in front of the body: front at the lower edge from above, at the upper edge from below (the openings
# from below, as VTT p. 66, fig. 3.19 shows the muscle; from above the ribs and the breastbone stand before them).
OVER, FROM_BELOW = (0, 0.940, 0.342), (0, -0.940, 0.342)
VIEW = {'central_tendon': OVER, 'caval_opening': FROM_BELOW, 'right_dome': (0, 0.8, 0.6), 'left_dome': (0, 0.8, 0.6), 'oesophageal_hiatus': FROM_BELOW}


def spots(v, n, f, sides):
    """the places for a name: of the points that look the way it is seen from (the app turns the model so that this place faces the
    viewer) the one deepest inside the area"""
    out = []
    for way, side in sides:
        look = n @ (np.asarray(way, float) / np.linalg.norm(way)); k = np.flatnonzero((f < 0) & (look > 0.45) & (True if side is None else v[:, 0] * side > 0))
        if len(k):
            k = k[look[k] > look[k].max() - 0.05]; i = k[np.argmin(f[k])]; out.append([*r5(v[i] / 1000), *[round(float(c), 3) for c in n[i] / np.linalg.norm(n[i])]])
    return out


def marks():
    L = lines(); out = {}
    for lv in LEVELS:
        v, faces, d = model('thorax_muscles', lv, PART); n = np.asarray(d['NORMAL'], float); F = fields(v, d['COLOR_0'][:, 3] / 65535.0, L, WIDE[lv]); m = {'v': v / 1000, 'f': faces}
        for k, (z, c, sides) in LOOK.items():
            f = (F[k] - HAIR[lv] * k.endswith(('part', 'tendon', 'crus'))) / 1000; reg = region_from_field(m, f, soft_mm=1.0, span=True)
            if not reg:
                raise SystemExit(f'{k} {lv}: no painted area')
            mk = out.setdefault(k, {'z': z, 'k': 2, 'c': c}); mk[lv] = reg
            if lv == 'full':
                mk['a'] = spots(v, n, F[k], sides); mk['mm2'] = round(region_area_mm2(m, f), 1)
                if not mk['a']:
                    raise SystemExit(f'{k}: no place for its name')
    return out


def main():
    mk = marks(); rp, lp = os.path.join(ROOT, DIR, 'landmark_regions.json'), os.path.join(ROOT, DIR, 'landmarks.json')
    R = json.load(open(rp, encoding='utf-8')); Lm = json.load(open(lp, encoding='utf-8')); ids = {f'{PART}.{k}' for k in mk}
    if '--check' in sys.argv:
        bad = [k for k in mk if json.loads(json.dumps(mk[k])) != R['marks'].get(f'{PART}.{k}')] + sorted(ids - {x['id'] for x in Lm['landmarks']})
        print('THE NAMED PLACES OF THE DIAPHRAGM:', 'other than stored: ' + ', '.join(bad) if bad else f'PASS ({len(mk)} areas)'); sys.exit(1 if bad else 0)
    import importlib.util
    sp = importlib.util.spec_from_file_location('slb', os.path.join(ROOT, 'tools/soft_landmarks/build.py')); slb = importlib.util.module_from_spec(sp); sp.loader.exec_module(slb)
    Lm['landmarks'] = [x for x in Lm['landmarks'] if x['id'] not in ids]
    for k, m in mk.items():
        lid = f'{PART}.{k}'; R['marks'][lid] = m
        Lm['landmarks'].append({'id': lid, 'card': lid, 'part': PART, 'kind': 'area', 'pos': 'G', 'source_label': TAG, 'p': m['a'][0][:3], 'n': list(VIEW.get(k, m['a'][0][3:])), 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
        print(f"{k:26s} {m['mm2']:9.1f} mm2, {len(m['a'])} places for its name")
    with open(rp, 'w', encoding='utf-8') as h:
        h.write(json.dumps(R, ensure_ascii=False, separators=(',', ':')))
    slb.write_landmarks(Lm, lp)


if __name__ == '__main__':
    main()
