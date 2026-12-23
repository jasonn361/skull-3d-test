"""The flat muscles of the back on the vertebrae the VTT book names (p. 68 and 69; person, 2026-12-22: "Follow the vtt book").

In the atlas the borders of four of them on the middle line sit one vertebra off, beside the spinous processes their cards name:

                                VTT             atlas           here
    rhomboid minor, major       C7 to T5        C6/C7 to T4     C7 and T1, T2 to T5 (the book has the two as one muscle)
    serratus posterior inferior T11 to L2       T12 to L3       T11 to L2
    latissimus dorsi, top       T6              T7              T6

Method (the unrolled back, the floor and the taut sheet are those of sps_ribs.py): the border goes along the middle line to its
new heights (BORDER) and the other end stays where it is. The fibres of the first three run straight from border to border, so
every place goes with its fibre, the less the farther out it lies (ACROSS); the latissimus' upper border runs level over the lower
corner of the shoulder blade, so a smooth map (thin plate spline) carries what lies between the spine, OUT and its lower border.
Every point keeps its distance from what lies under the sheet, smoothed to the scale of the sheet; where the deep face would sink
into that, both faces go out together, and where the muscles over the sheet leave less room than it is thick, it is as thin as
the room. The left side goes as the right one, mirrored. The latissimus is written by flank.py, which calls carried() for it.

The shape is read from git (SOURCE), so the tool can run again at any time; floor and roof are read from the models as they are.

    /tmp/v/bin/python tools/trunk_muscles/spines.py [--check]      (numpy, scipy, trimesh, embreex, Pillow)
then  tools/trunk_muscles/flank.py; tools/soft_landmarks/build.py back_muscles --only (the four muscles, both sides);
      tools/landmark_levels/levels.py back_muscles
--check writes nothing and exits 1 when a border is not on its vertebrae or the stored models are not what the tool makes."""
import json, os, subprocess, sys, tempfile
import numpy as np
import trimesh
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator, RBFInterpolator

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import intersections as IX  # noqa: E402
import sps_ribs as S  # noqa: E402

SOURCE = 'ceb56980'                     # the muscles as the atlas has them
DIR = 'models/back_muscles'; LEVELS = ('full', 'medium', 'low'); MINE = ('rhomboid_minor', 'rhomboid_major', 'serratus_posterior_inferior')
SPINE, RIBS, ARM = 'models/vertebral_column/vertebral_column_full.glb', 'models/thorax/thorax_full.glb', 'models/upper_limb/upper_limb_full.glb'
MUSCLES, WALL, ARM_MUSCLES = f'{DIR}/muscles_full.glb', 'models/thorax_muscles/muscles_full.glb', 'models/upper_limb_muscles/muscles_full.glb'
# old height on the middle line: new height (mm; straight between two of them)
BORDER = {'rhomboid_minor': {1434: 1421, 1461: 1452}, 'rhomboid_major': {1348: 1316, 1439: 1417}, 'serratus_posterior_inferior': {1022: 1048, 1136: 1160},
          'latissimus_dorsi': {1111: 1111, 1150: 1156, 1190: 1208, 1230: 1265, 1260: 1305}}
ON = {'rhomboid_minor': ('c7', 't1'), 'rhomboid_major': ('t2', 't5'), 'serratus_posterior_inferior': ('t11', 'l2'), 'latissimus_dorsi': ('t6', None)}      # the first and the last vertebra
# the other end: its lower and its upper corner in the unrolled back (mm along the back from the middle line, height)
ACROSS = {'rhomboid_minor': ((41, 1360), (36, 1387)), 'rhomboid_major': ((49, 1259), (35.5, 1361)), 'serratus_posterior_inferior': ((61, 1084), (73, 1197))}
OUT = 104.0                             # mm along the back: from here on the latissimus stays (nearer, and its upper border dips beside the spine)
DEEP = ['iliocostalis', 'longissimus', 'spinalis', 'semispinalis', 'multifidus', 'rotatores', 'splenius_cervicis', 'splenius_capitis', 'intertransversarii', 'interspinales']
UNDER = {'rhomboid_minor': ['serratus_posterior_superior'], 'rhomboid_major': ['serratus_posterior_superior'], 'serratus_posterior_inferior': [], 'latissimus_dorsi': ['rhomboid_major', 'serratus_posterior_inferior']}
OVER = {'rhomboid_minor': ['trapezius'], 'rhomboid_major': ['trapezius'], 'serratus_posterior_inferior': ['latissimus_dorsi'], 'latissimus_dorsi': ['trapezius']}
CLEAR, ROOM, LEAST = 0.2, 0.3, 0.35     # mm the deep face keeps over the floor, the outer face under the roof; the least share of its height over the floor the sheet keeps
MOVED = 8.0                             # mm: a point that goes at least this far has to fit in with the floor and the roof where it comes to lie, one that stays has not
STEP, SOFT = 1.0, 10.0                  # mm: the grid; how smooth the floor is that a sheet keeps its height over (finer, and every rib under it shows as a fold)


ATLAS = {}


def atlas(level):
    """the back muscles of a level as SOURCE has them"""
    if level not in ATLAS:
        raw = subprocess.run(['git', '-C', ROOT, 'show', f'{SOURCE}:{DIR}/muscles_{level}.glb'], check=True, capture_output=True).stdout
        with tempfile.NamedTemporaryFile(suffix='.glb') as f:
            f.write(raw); f.flush(); ATLAS[level] = IX.parts_of(*IX.read_glb(f.name))
    return ATLAS[level]


def shape(d):
    return np.asarray(d['POSITION'], float), np.asarray(d['indices']).reshape(-1, 3)


def room(name, T):
    """mm between the surface radius = T and what lies over the muscle, per cell (a large number where nothing does). The muscles over it as
    the atlas has them: the latissimus, once it is moved itself, lies on what this tool makes"""
    parts = [shape(atlas('full')[f'muscle.{m}_r']) for m in OVER[name]]; aa, bb = np.meshgrid(S.GA, S.GB); th = aa.ravel() / S.R0; out = np.full(len(th), 99.0)
    org = S.uncyl(np.stack([aa.ravel(), bb.ravel(), T.ravel() - 0.5], 1)); way = np.stack([-np.sin(th), np.zeros_like(th), -np.cos(th)], 1)
    for v, f in parts:
        at, ray, _ = trimesh.Trimesh(v * 1000, f, process=False).ray.intersects_location(org, way, multiple_hits=False); out[ray] = np.minimum(out[ray], np.linalg.norm(at - org[ray], axis=1) - 0.5)
    return out.reshape(aa.shape)


def laid_out(name, heights):
    """the unrolled back round these heights: what lies under the muscle"""
    S.STEP, S.SOFT = STEP, SOFT; S.GA = np.arange(-8, 122 + 1e-9, STEP); S.GB = np.arange(heights.min() - 50, heights.max() + 50, STEP)
    S.FLOOR = {RIBS: [f'rib_{i}_r' for i in range(1, 13)], SPINE: ['vertebra_c5', 'vertebra_c6', 'vertebra_c7'] + [f'vertebra_t{i}' for i in range(1, 13)] + [f'vertebra_l{i}' for i in range(1, 6)],
               MUSCLES: [f'muscle.{m}_r' for m in DEEP + UNDER[name]], WALL: ['muscle.levatores_costarum_r', 'muscle.external_intercostals_r', 'muscle.quadratus_lumborum_r']}
    if name == 'latissimus_dorsi': S.FLOOR.update({ARM: ['scapula_r'], ARM_MUSCLES: ['muscle.teres_major_r', 'muscle.infraspinatus_r']})
    return S.floor()[0]


def shift(name, h):
    """the new height of a height on the middle line"""
    x, y = np.array(sorted(BORDER[name].items()), float).T; return np.interp(h, x, y) + np.minimum(h - x[0], 0) + np.maximum(h - x[-1], 0)


def way(name, c):
    """the map in the unrolled back: places (mm along the back, height) to places"""
    if name not in ACROSS:
        # (its lower border lies on the part of the muscle from the ribs and the hip bone, over its whole length: that stays too)
        b = (c[:, 0].clip(0) // 4).astype(int); low = np.full(b.max() + 1, np.inf); np.minimum.at(low, b, c[:, 1])
        edge, end = np.where(c[:, 0] < 4)[0], np.where((c[:, 0] > OUT) | (c[:, 0] > 12) & (c[:, 1] < low[b] + 4))[0]; k, o = (i[::max(1, len(i) // n)] for i, n in ((edge, 90), (end, 180)))
        new = c[k, :2].copy(); new[:, 1] = shift(name, new[:, 1])
        return RBFInterpolator(np.r_[c[k, :2], c[o, :2]], np.r_[new, c[o, :2]], kernel='thin_plate_spline', smoothing=2.0)
    lo, hi = min(BORDER[name]), max(BORDER[name]); e0, e1 = np.array(ACROSS[name], float); t, s = np.meshgrid(np.linspace(-0.2, 1.4, 81), np.linspace(-0.6, 1.6, 111))      # (the share of the way along a fibre, which fibre)
    b = lo + s * (hi - lo); e = e0 + s[..., None] * (e1 - e0); at = np.stack([t * e[..., 0], (1 - t) * b + t * e[..., 1]], -1).reshape(-1, 2)
    go = LinearNDInterpolator(at, ((1 - t.clip(0, 1)) * (shift(name, b) - b)).ravel()); return lambda q: np.c_[q[:, 0], q[:, 1] + np.nan_to_num(go(q))]


def carried(name, shapes):
    """{(level, side): new points (m)} of a muscle, or of the part of it given; shapes: {(level, side): (points (m), triangles)}"""
    right = lambda key: np.asarray(shapes[key][0], float) * 1000 * ([1, 1, 1] if key[1] == 'r' else [-1, 1, 1])   # noqa: E731
    p, f = right(('full', 'r')), shapes['full', 'r'][1]; c = S.cyl(p); F = laid_out(name, np.r_[c[:, 1], shift(name, c[:, 1])])
    M = way(name, c); edge = np.where(c[:, 0] < 4)[0]
    was, cells = S.outline(c[:, :2], f, 1), S.outline(M(c[:, :2]), f, 1); T, rim, _ = S.surfaces(F, cells, True); _, _, A = S.surfaces(F, was | cells); N = S.normals(A)
    radial = lambda a: np.stack([-np.sin(a / S.R0), np.zeros_like(a), -np.cos(a / S.R0)], 1)   # noqa: E731
    level = lambda ab: (S.vec_at(N, ab[:, 0], ab[:, 1]) * radial(ab[:, 0])).sum(1)      # noqa: E731  (how squarely the smooth floor faces outwards)

    def laid(q):
        """points of the sheet at their new places, each at its old distance from the smooth floor (one that stays, stays in its depth too);
        how much of the way to a new bed each of them has (0 to 1)"""
        k = S.cyl(q); ab = M(k[:, :2]); go = S.smooth(np.linalg.norm(ab - k[:, :2], axis=1) / MOVED)
        return np.c_[ab, S.at(A, ab[:, 0], ab[:, 1]) + (k[:, 2] - S.at(A, k[:, 0], k[:, 1])) * level(k) / level(ab)], go

    k, go = laid(p); t = p[f]; w = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); turned = (w * radial(S.cyl(t.mean(1))[:, 0])).sum(1); out_, in_ = (np.zeros(len(p), bool) for _ in range(2)); out_[f[turned > 0]] = True; in_[f[turned < 0]] = True
    lack = lambda k, wide: ndi.gaussian_filter(ndi.maximum_filter(S.spread(k[in_, :2], np.clip(S.at(T, k[in_, 0], k[in_, 1]) + CLEAR - k[in_, 2], 0, None) * go[in_]), size=int(wide / STEP)), wide / 2 / STEP)   # noqa: E731
    first = lack(k, 6.0); k2 = k.copy(); k2[:, 2] += S.at(first, k[:, 0], k[:, 1]); up = first + 1.2 * lack(k2, 3.0); k2 = k.copy(); k2[:, 2] += S.at(up, k[:, 0], k[:, 1])
    high = np.clip(S.spread(k2[out_, :2], k2[out_, 2] - S.at(rim, k2[out_, 0], k2[out_, 1])), 0.5, None); fits = np.clip((room(name, rim) - ROOM) / high, LEAST, 1); fits = 1 - (1 - fits) * S.spread(k2[:, :2], go)
    fits = ndi.gaussian_filter(ndi.minimum_filter(fits, size=int(8 / STEP)), 4 / STEP); out = {}
    for key in shapes:
        q, _ = laid(right(key)); q[:, 2] += S.at(up, q[:, 0], q[:, 1]); t_ = S.at(rim, q[:, 0], q[:, 1]); q[:, 2] = np.where(q[:, 2] > t_, t_ + (q[:, 2] - t_) * S.at(fits, q[:, 0], q[:, 1]), q[:, 2])
        out[key] = S.uncyl(q) * ([1, 1, 1] if key[1] == 'r' else [-1, 1, 1]) / 1000
    q = S.cyl(out['full', 'r'] * 1000); gap = q[in_ & (go > 0.9), 2] - S.at(T, *q[in_ & (go > 0.9), :2].T); over = room(name, rim); top = q[out_, 2] - S.at(rim, *q[out_, :2].T) - S.at(over, *q[out_, :2].T); top = top[S.at(over, *q[out_, :2].T) < 90]
    print(f'{name}: border y {out["full", "r"][edge, 1].min() * 1000:.0f} to {out["full", "r"][edge, 1].max() * 1000:.0f}; moved up to {np.linalg.norm(out["full", "r"] * 1000 - p, axis=1).max():.0f} mm;',
          'deep face over the floor, mm (least, 1 %, 10 %, half):', [round(float(x), 1) for x in np.percentile(gap, [0, 1, 10, 50])], '| outer face past the roof, mm (99 %, most):', [round(float(x), 1) for x in np.percentile(top, [99, 100])] if len(top) else '-')
    return out


def tips():
    """{vertebra: (lowest, highest point of the tip of its spinous process, mm)}"""
    P = IX.parts_of(*IX.read_glb(os.path.join(ROOT, SPINE))); out = {}
    for k, d in P.items():
        if k.startswith('vertebra_'):
            q = np.asarray(d['POSITION'], float) * 1000; q = q[np.abs(q[:, 0]) < 4]; q = q[q[:, 2] < q[:, 2].min() + 4]; out[k[9:]] = q[:, 1].min(), q[:, 1].max()
    return out


def misses(name, points, T):
    """what is wrong with the border of a muscle (points in m): it has to reach over the tips of its first and last vertebra, and to keep off the next ones"""
    q = points[np.abs(points[:, 0]) < 0.004, 1] * 1000; lo, hi = q.min(), q.max(); a, b = ON[name]; names = sorted(T, key=lambda k: -T[k][0]); bad = []
    if hi < T[a][1] - 2 or a != 'c7' and hi > T[names[names.index(a) - 1]][0]: bad.append(f'{name}: its upper end at {hi:.0f} mm is not on {a.upper()}')
    if b and (lo > T[b][0] + 2 or lo < T[names[names.index(b) + 1]][1]): bad.append(f'{name}: its lower end at {lo:.0f} mm is not on {b.upper()}')
    return bad


def main():
    bad = []; T = tips(); D = {(m, lv, s): atlas(lv)[f'muscle.{m}_{s}'] for m in MINE for lv in LEVELS for s in 'rl'}; new = {}
    for m in MINE: new[m] = carried(m, {(lv, s): shape(D[m, lv, s]) for lv in LEVELS for s in 'rl'}); bad += misses(m, new[m]['full', 'r'], T)
    B = None if '--check' in sys.argv else IX.bake_module(); box = {}
    for lv in LEVELS:
        path = os.path.join(ROOT, DIR, f'muscles_{lv}.glb'); j, b = IX.read_glb(path); P = IX.parts_of(j, b); put = {}
        for m in MINE:
            for s in 'rl':
                pid, q = f'muscle.{m}_{s}', new[m][lv, s]
                if B is None:
                    have = np.asarray(P[pid]['POSITION'], float)
                    if have.shape != q.shape or np.abs(have - q).max() > 2e-6: bad.append(f'{pid} ({lv}) is not what the tool makes')
                    continue
                P[pid] = put[pid] = {**D[m, lv, s], 'POSITION': q}
                if lv == 'full': box[pid] = q.min(0), q.max(0)
        if B is not None: S.shade(B, P, put, lv); IX.write_glb(path, j, b, put); print(lv, 'written')
    if B is None:
        P = IX.parts_of(*IX.read_glb(os.path.join(ROOT, MUSCLES))); bad += misses('latissimus_dorsi', np.asarray(P['muscle.latissimus_dorsi_r']['POSITION'], float), T)
    else:
        mp = os.path.join(ROOT, DIR, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw); r6 = lambda x: [round(float(y), 6) for y in x]   # noqa: E731
        for q in man['parts']:
            if q['id'] in box: lo, hi = box[q['id']]; q['bbox'] = {'min': r6(lo), 'max': r6(hi)}; q['center'] = r6((lo + hi) / 2)
        pretty = raw.startswith('{\n')
        with open(mp, 'w', encoding='utf-8') as fh: json.dump(man, fh, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))
    print('FLAT BACK MUSCLES ON THEIR VERTEBRAE:', 'PASS' if not bad else 'FAIL (' + '; '.join(bad) + ')'); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
