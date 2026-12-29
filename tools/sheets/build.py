"""Builds the retinacula and aponeuroses into the muscle layer of the arm and the leg (three levels of detail).

    python3 -I tools/sheets/build.py [arm] [leg]      (numpy, scipy, trimesh, embreex, shapely, manifold3d, mapbox_earcut)
    python3 -I tools/sheets/build.py arm --only bicipital_aponeurosis[,...]      these sheets alone; every other part stays as it is

1. The shapes (arm.py, leg.py) are laid once, over the detailed bones, tendons, ligaments, nerves and vessels.
2. For each level finish.py clears them of that level's own parts and gives them thickness.
   In the arm two tendons of the thumb are first moved to where the textbook has them (arm.COURSE).
3. What runs ON a strap (LIES_ON) is moved up until it is clear of the strap's outer face; what it lies next to follows
   over a few mm. Only the points that move, and the normals around them, change in those parts.
4. The parts are added to models/<region>_muscles (new nodes at the end), baked as tools/muscles/bake.py does, with the
   tendon mark (alpha 0 of COLOR_0), and entered in the manifest.
The palmaris longus is cut where the palmar aponeurosis begins (arm.PALM_CUT); its lower piece, kept in palm_piece.npz, is
the middle of the aponeurosis. Safe to run again: the parts are then laid afresh over the models as they are (the straps of the
wrist come out a little fuller each time, by up to 1.5 mm, since what lies on them has made room: to change one sheet use --only).
Run it after any rebuild of the muscles, ligaments, nerves or vessels of these regions, then landmarks.py and content.py."""
import json
import os
import re
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'trunk_muscles'), os.path.join(ROOT, 'tools', 'outward')]
import arm  # noqa: E402
import finish  # noqa: E402
import forearm  # noqa: E402
import leg  # noqa: E402
import quadriceps  # noqa: E402
import thigh  # noqa: E402
import turn  # noqa: E402
from sheet_parts import PARTS  # noqa: E402
from intersections import field_of_mark, parts_of, read_glb, region_area_mm2, region_from_field, write_glb  # noqa: E402
from wrap import MM, around, front, ride, split, unit  # noqa: E402

LEVELS = ('full', 'medium', 'low')
LIMBS = {'arm': ('upper_limb', arm), 'leg': ('lower_limb', leg)}
LAYERS = ('muscles', 'ligaments', 'nerves', 'vessels')
BESIDE_TENDON = {'full': 4 * MM, 'medium': 10 * MM, 'low': 18 * MM}
AT_CUT = {'full': 2 * MM, 'medium': 5 * MM, 'low': 12 * MM}
LONGEST = {'full': 8 * MM, 'medium': 8 * MM, 'low': 12 * MM}      # what is bent over a strap has no longer edges there
PALMARIS, PALM = 'muscle.palmaris_longus_r', 'muscle.palmar_aponeurosis_r'
CUT = (PALMARIS, *quadriceps.HEADS, quadriceps.TRACT)      # muscles that are cut off where a sheet begins (landmarks.py paints their insertions anew), and the iliotibial tract
PIECE, LAID = os.path.join(HERE, 'palm_piece.npz'), os.path.join(HERE, 'laid.json')
CLEAR = dict(gap=.15 * MM)                      # what crosses a strap runs so far above it
RISES = dict(CLEAR, bell=2.6)                   # the ulnar nerve comes up from between the flexors over a good two centimetres, not in a step
ARISES = dict(gap=-.3 * MM, below=0, deep=0, tube=1.5 * MM, soft=2 * MM)      # what arises from it sits so deep in it
DEEP = dict(gap=.15 * MM, below=9 * MM)         # the source model has this nerve of the skin under the tendons
SURAL = dict(RISES, below=6 * MM)              # the source model leads this nerve of the skin under the strap, close to the heel bone
SKIN = dict(gap=.15 * MM, below=.8 * MM, deep=2 * MM)
m = lambda how, *names: {'muscle.%s_r' % n: how for n in names}   # noqa: E731
BACK_VEINS = ('vein.small_saphenous_r', 'vein.great_saphenous_r', 'vein.dorsal_venous_arch_foot_r', 'vein.dorsal_metatarsal_r')      # one net: they move together
HAND_VEINS = ('vein.dorsal_venous_network_hand_r', 'vein.cephalic_r', 'vein.basilic_r')      # one net too
BESIDE = (*BACK_VEINS, 'nerve.saphenous_r')     # the nerve runs beside the great saphenous vein, in touch with it
FOLLOWS = dict.fromkeys((BACK_VEINS, BESIDE), ('vein.intercapitular_foot_r', 'vein.dorsal_digital_foot_r'))      # what only goes along: they come up from the sole and from the toes
LIES_ON = {
    'muscle.bicipital_aponeurosis_r': {'vein.median_cubital_r': CLEAR, 'nerve.medial_cutaneous_forearm_r': CLEAR},
    'muscle.extensor_retinaculum_hand_r': {'nerve.radial_r': CLEAR, 'nerve.ulnar_r': CLEAR, HAND_VEINS: CLEAR},
    'muscle.flexor_retinaculum_hand_r': {'nerve.ulnar_r': RISES, 'nerve.median_r': CLEAR, **m(dict(CLEAR, tube=4 * MM), 'palmaris_longus'), **m(ARISES, 'abductor_pollicis_brevis', 'flexor_pollicis_brevis', 'opponens_pollicis', 'flexor_digiti_minimi_brevis_hand', 'opponens_digiti_minimi')},
    'muscle.superior_extensor_retinaculum_r': {'nerve.superficial_fibular_r': CLEAR, BESIDE: CLEAR},
    'muscle.inferior_extensor_retinaculum_r': {'nerve.superficial_fibular_r': DEEP, 'nerve.sural_r': CLEAR, BESIDE: CLEAR},
    'muscle.superior_fibular_retinaculum_r': {'nerve.sural_r': SURAL, BACK_VEINS: CLEAR},
    'muscle.inferior_fibular_retinaculum_r': {'nerve.sural_r': CLEAR, BACK_VEINS: CLEAR},
    quadriceps.TENDON: {('artery.genicular_anastomosis_r', 'vein.genicular_r'): dict(CLEAR, below=4 * MM)},      # the arch above the kneecap
}
WAY = {'muscle.flexor_retinaculum_hand_r': (-.2, 0, 1)}        # its end turns down beside the pisiform: what lies on it moves towards the palm, not into the bone
# nerves and veins that run over the faces of several parts, once those are in place: the parts, a box, the side they are seen from
STRAPS = m(0, 'superior_extensor_retinaculum', 'inferior_extensor_retinaculum', 'superior_fibular_retinaculum', 'inferior_fibular_retinaculum')
ANKLE_ROUND = dict(p=(-.083, .045, -.035), q=(-.083, .135, -.032), up=(0, 0, 1), sides=(-175, 175), wide=70 * MM)
NEXT = dict(gap=.1 * MM, below=1.2 * MM, deep=1.5 * MM, soft=3 * MM)      # a vein or a small artery beside a nerve that was moved clear of a strap
PALM_BOX = dict(lo=(-.3003, .7604, .0331), hi=(-.2403, .8404, .0781), n=(0, 0, 1))
THEN = {'arm': [(m(0, 'lumbricals_hand', 'flexor_digitorum_superficialis', 'flexor_pollicis_brevis', 'abductor_pollicis_brevis', 'flexor_digiti_minimi_brevis_hand', 'abductor_digiti_minimi_hand', 'opponens_digiti_minimi'), front, PALM_BOX, {PALM: dict(gap=.05 * MM, below=2 * MM, deep=2 * MM, soft=2.5 * MM, bell=0)}),
                ((PALMARIS, PALM), front, dict(lo=(-.2953, .7984, .0331), hi=(-.2493, .8700, .0531), n=(0, 0, 1)), {'nerve.median_r': SKIN, 'nerve.ulnar_r': SKIN}),
                (('muscle.flexor_retinaculum_hand_r', 'muscle.flexor_carpi_ulnaris_r'), front, dict(lo=(-.2640, .8385, .0325), hi=(-.2550, .8565, .0395), n=WAY['muscle.flexor_retinaculum_hand_r']), {'nerve.ulnar_r': dict(gap=.15 * MM, below=3 * MM, deep=3 * MM)}),
                ((forearm.FCU,), around, forearm.INNER_BACK, {'nerve.medial_cutaneous_forearm_r': dict(CLEAR, deep=2 * MM)})],
        'leg': [((*STRAPS, 'nerve.sural_r', 'nerve.superficial_fibular_r'), around, ANKLE_ROUND, {BACK_VEINS: NEXT, 'artery.fibular_r': NEXT})]}


def bones(path):
    s = trimesh.load(path, process=False); return {n: (np.asarray(g.vertices, float), np.asarray(g.faces, np.int64)) for n, g in s.geometry.items()}


class Marks:
    """the painted areas and the pins of a layer's landmarks (landmark_regions.json, landmarks.json)"""

    def __init__(self, folder):
        self.path = {n: os.path.join(folder, n + '.json') for n in ('landmarks', 'landmark_regions')}; self.raw = {n: open(p, encoding='utf-8').read() for n, p in self.path.items() if os.path.exists(p)}
        d = {n: json.loads(x) for n, x in self.raw.items()}; self.d = d.get('landmark_regions', {'marks': {}}); self.areas = self.d['marks']; self.pins = d.get('landmarks', {'landmarks': []})['landmarks']; self.part = {x['id']: x['part'] for x in self.pins}

    def of(self, pid):
        return [k for k in self.areas if (k.split('@', 1)[1] if '@' in k else self.part.get(k)) == pid]

    def follow(self, pid, was, d, bones):
        """the pins of a part that was moved go with their point of the surface; where it now lies elsewhere, to the side
        of the branch that looks away from the bones, so that a landmark is looked at from outside"""
        t = cKDTree(was); v = d['POSITION'].astype(float); n = unit(d['NORMAL']); new = {}
        def at(p):
            i = int(t.query(p)[1]); h = np.linalg.norm(v[i] - was[i])
            if h < .02 * MM:
                return None
            if h > .5 * MM:
                k = np.where(np.linalg.norm(v - v[i], axis=1) < 3 * MM)[0]; k = k[np.linalg.norm(was[k] - was[i], axis=1) < 4.5 * MM]; i = int(k[np.argmax(n[k] @ unit(v[i] - bones.data[bones.query(v[i])[1]]))])
            return [round(float(x), 5) for x in v[i]], [round(float(x), 3) for x in n[i]]
        for x in self.pins:
            if x['part'] == pid and 'p' in x and (q := at(x['p'])):
                new[x['id']] = q; print(f'{"":6}   pin of {x["id"]}: {x["p"]} -> {q[0]}'); x['p'], x['n'] = q
        for k in self.of(pid):
            self.areas[k]['a'] = [[*q[0], *q[1], *a[6:]] if (q := at(a[:3])) else a for a in self.areas[k].get('a') or []]

    def write(self):
        if 'landmark_regions' in self.raw:
            tight = '": ' not in self.raw['landmark_regions'][:200]; open(self.path['landmark_regions'], 'w', encoding='utf-8').write(json.dumps(self.d, ensure_ascii=False, separators=(',', ':') if tight else None))
        if 'landmarks' in self.raw:
            out = []
            for row in self.raw['landmarks'].split('\n'):          # one landmark a line: only the lines of moved pins change
                x = json.loads(row.strip().rstrip(',')) if row.strip().startswith('{"id"') else None; y = next((q for q in self.pins if q['id'] == x['id'] and q['part'] == x['part']), x) if x else None
                out.append(row if x == y else row[:len(row) - len(row.lstrip())] + json.dumps(y, ensure_ascii=False) + (',' if row.endswith(',') else ''))
            open(self.path['landmarks'], 'w', encoding='utf-8').write('\n'.join(out))


class Level:
    """every part of the limb at one level: the bones, and the files of the soft layers"""

    def __init__(self, region, level, marks):
        self.level, self.marks, self.files, self.bones = level, marks, {}, bones(os.path.join(ROOT, 'models', region, f'{region}_{level}.glb'))
        self.fresh = set()      # the sheets laid in this run: the areas painted on them belong to the last run's triangles (landmarks.py paints them anew)
        for k in LAYERS:
            p = os.path.join(ROOT, 'models', f'{region}_{k}', f'{k}_{level}.glb')
            if os.path.exists(p):
                j, b = read_glb(p); parts = parts_of(j, b); self.files[k] = dict(kind=k, path=p, j=j, b=b, parts=parts, new=set(), was={x: d['POSITION'].astype(float) for x, d in parts.items()})

    def home(self, pid):
        return next((F for F in self.files.values() if pid in F['parts']), None)

    def shapes(self, without=()):
        """part -> (points, triangles) of everything, as the shapes are laid over it"""
        return {**self.bones, **{k: (d['POSITION'].astype(float), d['indices']) for F in self.files.values() for k, d in F['parts'].items() if k not in without}}

    def ride(self, on, straps, **how):
        """moves a part, or several that belong together, clear of straps (wrap.ride)"""
        after = FOLLOWS.get(on, ()); on = [x for x in ((on,) if isinstance(on, str) else on) if self.home(x)]
        if not on:
            return
        on += [x for x in after if self.home(x)]
        for again in (True, False):
            d = [self.home(x)['parts'][x] for x in on]; n = np.cumsum([0] + [len(x['POSITION']) for x in d]); v, most = ride(np.concatenate([x['POSITION'] for x in d]).astype(float), np.concatenate([x['indices'] + k for x, k in zip(d, n)]), straps, follows=np.repeat([x in after for x in on], np.diff(n)), **how)
            if not again or not any([self.finer(x, np.linalg.norm(v[a:b] - y['POSITION'], axis=1) > .5 * MM) for x, y, a, b in zip(on, d, n, n[1:])]):
                break
        for x, y, a, b in zip(on, d, n, n[1:]):
            if shift(y, v[a:b]):
                self.home(x)['new'].add(x); print(f'{"":6}   {x} moved by up to {np.linalg.norm(v[a:b] - self.home(x)["was"][x], axis=1).max() * 1e3:.2f} mm')

    def finer(self, pid, moves, longest=None):
        """splits the edges that are too long to bend, where points move; the painted areas are carried over. longest: metres,
        or a function (points, edges) -> which edges are"""
        F = self.home(pid); d = F['parts'][pid]; marks = self.marks[F['kind']]; M = {'v': d['POSITION'].astype(float), 'f': d['indices']}; keys = [k for k in marks.of(pid) if pid not in self.fresh and self.level in marks.areas[k]]
        q, w = split_long({**d, '_was': F['was'][pid], **{k: field_of_mark(M, marks.areas[k][self.level]) for k in keys}}, moves, longest or LONGEST[self.level])
        if not w:
            return False
        F['was'][pid] = q.pop('_was'); f = {k: q.pop(k) for k in keys}; F['parts'][pid] = q; F['new'].add(pid); print(f'{"":6}   {pid}: {len(d["indices"])} -> {len(q["indices"])} triangles')
        for k in keys:
            marks.areas[k][self.level] = region_from_field({'v': q['POSITION'].astype(float), 'f': q['indices']}, f[k])
        return True


def cut_palmaris(F, level, kept, marks):
    """takes the sheet off the muscle: the part above the cut stays, closed; returns the lower piece"""
    d = F['parts'][PALMARIS]
    if d['POSITION'][:, 1].min() > arm.PALM_CUT - 2 * MM:      # cut before
        return kept[level + '_v'].astype(float), kept[level + '_f'].astype(np.int64)
    low = arm.cut_palm({PALMARIS: (d['POSITION'].astype(float), d['indices'])})
    M = {'v': d['POSITION'].astype(float), 'f': d['indices']}
    fields = {k: field_of_mark(M, r[level]) for k, r in marks.items() if k.startswith('muscle.palmaris_longus.') and level in r}
    nd, nf, n = split(d, arm.PALM_CUT - d['POSITION'][:, 1].astype(float), fields); f = nd['indices'][:n]
    # close the end: a fan round the middle of each ring of open edges, with points of its own, so that the tendon is shaded up to its edge as it was
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); there = {tuple(x) for x in e.tolist()}; rim = {a: b for a, b in e.tolist() if (b, a) not in there and abs(nd['POSITION'][a, 1] - arm.PALM_CUT) < 1e-6 and abs(nd['POSITION'][b, 1] - arm.PALM_CUT) < 1e-6}
    cap = []; add = {k: [] for k in nd if k != 'indices'}
    while rim:
        a = next(iter(rim)); ring = [a]
        while rim.get(ring[-1]) not in (None, a):
            ring.append(rim[ring[-1]])
        for x in ring:
            rim.pop(x, None)
        c = len(nd['POSITION']) + len(add['POSITION']); r = len(ring)
        for k in add:
            add[k] += [*nd[k][ring], nd[k][ring].mean(0)]
        cap += [(c + (i + 1) % r, c + i, c + r) for i in range(r)]
    nd = {k: np.concatenate([nd[k], add[k]]) if k != 'indices' else np.concatenate([f, np.array(cap, np.int64)]) for k in nd}
    used = np.unique(nd['indices']); at = np.full(len(nd['POSITION']), -1); at[used] = np.arange(len(used)); out = {k: v[used] for k, v in nd.items() if k != 'indices'}; out['indices'] = at[nd['indices']]
    F['parts'][PALMARIS] = out; F['was'][PALMARIS] = out['POSITION'].astype(float); F['new'].add(PALMARIS); n0 = len(nd['POSITION']) - len(add['POSITION'])
    for k, v in nf.items():
        w = np.concatenate([v[:n0], np.full(len(add['POSITION']), .005)])[used]; reg = region_from_field({'v': out['POSITION'], 'f': out['indices']}, w) if (w < 0).any() else None
        if reg:
            marks[k][level] = reg
            if level == 'full':
                marks[k]['mm2'] = round(region_area_mm2({'v': out['POSITION'], 'f': out['indices']}, w), 1)
        else:
            marks[k].pop(level, None)
    kept[level + '_v'], kept[level + '_f'] = low[0].astype(np.float32), low[1].astype(np.uint16)
    return low


def cut_heads(F, level, sheets, P, marks):
    """the four parts of the quadriceps end in the common tendon that was just built at this level (quadriceps.py)"""
    S, N, T = sheets[1]['out']; wing = quadriceps.ground({'it': finish.shell(S, S + N * T[..., None])}, ['it']); joint, capsule = quadriceps.ground(P, quadriceps.JOINT), quadriceps.ground(P, [quadriceps.CAPSULE]); it = F['parts'][quadriceps.TENDON]; lid = quadriceps.lid(it['POSITION'].astype(float), it['indices'])
    for pid in (*quadriceps.HEADS, quadriceps.TRACT):
        d = F['parts'][pid]
        if quadriceps.done(d['POSITION'], pid):             # cut before
            continue
        M = {'v': d['POSITION'].astype(float), 'f': d['indices']}; area = {k: field_of_mark(M, marks.areas[k][level]) for k in marks.of(pid) if level in marks.areas[k]}; kind = d['COLOR_0'].dtype; d = {**d, **area}
        if pid == quadriceps.RECTUS:                        # its end is a curve that is seen: small triangles along it
            g = quadriceps.beyond(M['v'], pid)[0]; h = g[d['indices']]; k = np.zeros(len(g), bool); k[d['indices'][(h.min(1) < 0) & (h.max(1) > 0)]] = True; d, _w = split_long(d, k, AT_CUT[level], 2)
        d, area, n = quadriceps.cut({k: x for k, x in d.items() if k not in area}, pid, {k: d[k] for k in area}); d.update(area); v = d['POSITION'].astype(float)
        if pid != quadriceps.TRACT:
            fit = lambda v: quadriceps.fit(v, pid, sheets[1], capsule if pid == quadriceps.INTERMEDIUS else joint, wing, lid)      # noqa: E731
            for _ in range(2):
                v = d['POSITION'].astype(float); d, _w = split_long(d, np.linalg.norm(fit(v) - v, axis=1) > .4 * MM, BESIDE_TENDON[level])
            v = d['POSITION'].astype(float); d['POSITION'] = fit(v).astype(np.float32)
        area = {k: d.pop(k) for k in area}; d['COLOR_0'] = np.rint(d['COLOR_0']).astype(kind); F['parts'][pid] = d; F['was'][pid] = v; F['new'].add(pid); F.setdefault('shade', {})[pid] = {**{k: d[k] for k in ('NORMAL', '_SNORMAL')}, 'was': v, 'cap': n}; M = {'v': d['POSITION'].astype(float), 'f': d['indices']}
        print(f'{level:6} {pid[7:-2]:34} {len(d["indices"]):6} triangles, end moved by up to {np.linalg.norm(d["POSITION"] - v, axis=1).max() * 1e3:.1f} mm')
        for k, w in area.items():
            reg = region_from_field(M, w) if (w < 0).any() else None
            if reg:
                marks.areas[k][level] = reg
            else:
                marks.areas[k].pop(level, None)


def split_long(d, near, longest, rounds=5):
    """cuts edges over `longest` (metres, or a function: points, edges -> which) that have an end at the points `near` in half until there are none left; what stands at a
    point (every array of d) is the mean of the edge's ends. Returns the new arrays and how many points were added"""
    n0 = len(d['POSITION']); d = dict(d); p = np.unique(np.round(d['POSITION'], 6), axis=0, return_inverse=True)[1].ravel(); near = (np.bincount(p, near) > 0)[p]
    for _ in range(rounds):
        f = d['indices']; e, at = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0, return_inverse=True); v = d['POSITION'].astype(float); cut = (longest(v, e) if callable(longest) else np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > longest) & near[e].any(1)
        if not cut.any():
            break
        mid = np.full(len(e), -1); mid[cut] = len(v) + np.arange(cut.sum()); m = mid[at.ravel()].reshape(3, -1).T; i, j = e[cut].T; T = []
        for k in d:
            if k != 'indices':
                x = (d[k][i].astype(float) + d[k][j]) / 2; x = unit(x) if k in ('NORMAL', '_SNORMAL') else np.rint(x) if d[k].dtype.kind == 'u' else x; d[k] = np.concatenate([d[k], x.astype(d[k].dtype)])
        near = np.concatenate([near, np.ones(cut.sum(), bool)]); v = d['POSITION']; l = lambda a, b: np.linalg.norm(v[a] - v[b])   # noqa: E731
        for (a, b, c), (x, y, z) in zip(f.tolist(), m.tolist()):
            for _ in range(3):                              # turned until the cut edges come first
                if x >= 0 and (y >= 0 or z < 0):
                    break
                a, b, c, x, y, z = b, c, a, y, z, x
            if x < 0:
                T.append((a, b, c))
            elif y < 0:
                T += [(a, x, c), (x, b, c)]
            elif z < 0:
                T += [(x, b, y), *(((a, x, y), (a, y, c)) if l(a, y) <= l(x, c) else ((a, x, c), (x, y, c)))]
            else:
                T += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        d['indices'] = np.array(T, np.int64)
    return d, len(d['POSITION']) - n0


def shift(d, moved):
    """the part's points to their new places; normals (both kinds) again around what moved, everything else as it was"""
    v0 = d['POSITION'].astype(float); far = np.linalg.norm(moved - v0, axis=1); k = far > 2e-6
    if not k.any():
        return False
    B = turn.B; n0, a0 = B['vertex_normals'](v0, d['indices']); n1, a1 = B['vertex_normals'](moved, d['indices']); s0, s1 = B['shape_normals'](v0, n0, a0), B['shape_normals'](moved, n1, a1)
    for key, a, b in (('NORMAL', n0, n1), ('_SNORMAL', s0, s1)):
        c = np.linalg.norm(b - a, axis=1) > 1e-6; d[key] = np.where(c[:, None], b, d[key])
    d['POSITION'] = moved.astype(np.float32); return True


def keep_normals(d, old):
    """a muscle that was cut keeps the normals it had, also at the points its long edges were cut at: only turned as its
    surface turned there. The points of the closed end have their own"""
    B, f, n = turn.B, d['indices'], len(d['POSITION']) - old['cap']; a, b = (B['vertex_normals'](v, f) for v in (old['was'], d['POSITION'].astype(np.float64)))
    for key, x, y in (('NORMAL', a[0], b[0]), ('_SNORMAL', B['shape_normals'](old['was'], *a), B['shape_normals'](d['POSITION'].astype(np.float64), *b))):
        w = np.where((np.linalg.norm(y - x, axis=1) > 1e-6)[:, None], unit(old[key] + y - x), old[key]); w[n:] = y[n:]; d[key] = w.astype(np.float32)


def add_node(j, pid, like):
    """a node, a mesh and accessors for a new part, as the part `like` has them (write_glb fills them)"""
    pr = next(j['meshes'][n['mesh']]['primitives'][0] for n in j['nodes'] if (n.get('extras') or {}).get('part_id', n.get('name')) == like); q = json.loads(json.dumps(pr))
    def acc(i):
        j['accessors'].append(json.loads(json.dumps(j['accessors'][i]))); return len(j['accessors']) - 1
    q['attributes'] = {k: acc(i) for k, i in pr['attributes'].items()}; q['indices'] = acc(pr['indices']); j['accessors'][q['indices']]['componentType'] = 5123
    j['meshes'].append({'name': pid, 'primitives': [q]} if 'name' in j['meshes'][0] else {'primitives': [q]}); j['nodes'].append({'name': pid, 'extras': {'part_id': pid}, 'mesh': len(j['meshes']) - 1}); j['scenes'][j.get('scene', 0)]['nodes'].append(len(j['nodes']) - 1)


def blank(V, F, cut=None):
    """a new part without its shading; cut: the height of a flat end, whose faces get points of their own"""
    k = (np.abs(V[F][..., 1] - cut) < 1e-6).all(1) if cut else np.zeros(len(F), bool); u, at = np.unique(F[k], return_inverse=True); F = F.copy(); F[k] = len(V) + at.reshape(-1, 3); V = np.concatenate([V, V[u]])
    n = len(V); return dict(POSITION=V.astype(np.float32), NORMAL=np.zeros((n, 3), np.float32), COLOR_0=np.zeros((n, 4), np.uint16), _SNORMAL=np.zeros((n, 3), np.float32), _AUX=np.ones((n, 4), np.float32), indices=F)


def build(limb, only=()):
    """only: the sheets to lay (else all of the limb): nothing is corrected, cut or moved for the others"""
    region, mod = LIMBS[limb]; folder = os.path.join(ROOT, 'models', f'{region}_muscles'); marks = {k: Marks(os.path.join(ROOT, 'models', f'{region}_{k}')) for k in LAYERS}; L = {lv: Level(region, lv, marks) for lv in LEVELS}
    kept = dict(np.load(PIECE)) if os.path.exists(PIECE) else {}; P = {}; shapes = {k: f for k, f in mod.SHAPES.items() if not only or k in only}; mine = set(shapes)
    if only and quadriceps.TENDON in mine:
        raise SystemExit('the quadriceps tendon is laid with its four muscles: run the whole leg')
    if limb == 'leg' and not only:
        thigh.correct(L, marks['muscles'], shift)
    if limb == 'arm' and not only:
        forearm.correct(L, marks['muscles']); full = L['full'].shapes(); moves = {pid: f for pid in arm.COURSE if (f := arm.course(full, pid))}
        for lv in LEVELS:
            X = L[lv].files['muscles']
            for pid, f in moves.items():
                d = X['parts'][pid]; v = d['POSITION'].astype(float); shift(d, v + f(v)); X['new'].add(pid); print(f'{lv:6} {pid[7:-2]:34} moved by up to {np.linalg.norm(f(v), axis=1).max() * 1e3:.1f} mm')
    if limb == 'arm':
        low = {lv: cut_palmaris(L[lv].files['muscles'], lv, kept, marks['muscles'].areas) for lv in LEVELS}
    if limb == 'arm' and not only:
        np.savez_compressed(PIECE, **kept)
    for lv in LEVELS:
        P[lv] = L[lv].shapes(without=mine)
        if limb == 'arm':
            P[lv][arm.PIECE] = low[lv]
    sheets = {pid: f(P['full']) for pid, f in shapes.items()}; made = {}; note(sheets)
    for lv in LEVELS:
        X = L[lv].files['muscles']
        for pid, q in sheets.items():
            (V, F), up = finish.build(q, P[lv], lv); made.setdefault(pid, {})[lv] = len(F); X['parts'][pid] = blank(V, F, arm.PALM_CUT if pid == PALM else None); X['was'][pid] = X['parts'][pid]['POSITION'].astype(float); X['new'].add(pid); L[lv].fresh.add(pid)
            print(f'{lv:6} {pid[7:-2]:34} {len(F):6} triangles, closed {trimesh.Trimesh(V, F, process=False).is_watertight}, lifted by up to {max(up) * 1e3:.2f} mm')
            if pid == quadriceps.TENDON:
                cut_heads(X, lv, q, P[lv], marks['muscles'])
            for on, how in LIES_ON.get(pid, {}).items():
                L[lv].ride(on, [s['out'] for s in q if 'out' in s and s.get('top', True)], way=WAY.get(pid), **how)
        for names, seen, how, ons in THEN[limb]:
            if only and not mine & {*names, *ons}:
                continue
            now = L[lv].shapes(); face = seen(now, [x for x in names if x in now], **how)
            for on, h in ons.items():
                L[lv].ride(on, [face], **h)
        ids = sorted(x for x in X['new'] if x in mine or x in CUT)      # (in one order: the shading draws its angles from one row of numbers, and a set of names has another order in every run)
        for some in (ids, sorted(X['new'] & {*thigh.BEHIND, *forearm.AT_ULNA})):
            turn.bake(X['parts'], some, f'{region}_muscles', lv)
        for x, old in X.get('shade', {}).items():
            keep_normals(X['parts'][x], old)
        for x in ids:
            if x in mine:
                X['parts'][x]['COLOR_0'][:, 3] = 0
    for lv in LEVELS:
        for k, F in L[lv].files.items():
            names = {(n.get('extras') or {}).get('part_id', n.get('name')) for n in F['j']['nodes']}
            for pid in [x for x in shapes if k == 'muscles' and x not in names]:
                add_node(F['j'], pid, next(iter(F['parts'])))
            if F['new']:
                write_glb(F['path'], F['j'], F['b'], {x: F['parts'][x] for x in sorted(F['new'])}); print(lv, k, 'written:', len(F['new']), 'parts')
    full = L['full']; hard = cKDTree(np.concatenate([v for v, _ in full.bones.values()]))
    for k, F in full.files.items():
        for x in sorted(F['new']):
            if x not in mine and x not in CUT:
                marks[k].follow(x, F['was'][x], F['parts'][x], hard)
        if any(L[lv].files[k]['new'] for lv in LEVELS):
            marks[k].write()
    for k in {k for lv in LEVELS for k, F in L[lv].files.items() if F['new']}:
        enter(os.path.join(ROOT, 'models', f'{region}_{k}'), {lv: L[lv].files[k] for lv in LEVELS}, shapes if k == 'muscles' else {})
    if limb == 'arm':
        lines(folder, L['full'].files['muscles']['parts'], [PALMARIS, *shapes, *arm.COURSE] if not only else shapes)


def note(sheets):
    """the course of every sheet for landmarks.py: its two ends, across, and its middle, along (laid.json)"""
    laid = json.load(open(LAID)) if os.path.exists(LAID) else {}; some = lambda x, n: np.round(x[np.linspace(0, len(x) - 1, n).round().astype(int)], 5).tolist()   # noqa: E731
    for pid, q in sheets.items():
        laid[pid[7:-2]] = [dict(start=some(s['S'][:, 0], 9), end=some(s['S'][:, -1], 9), middle=some(s['S'][len(s['S']) // 2], 30)) for s in q if 'S' in s]
    json.dump(dict(sorted(laid.items())), open(LAID, 'w'), separators=(',', ':'))


def enter(folder, F, new):
    """counts, boxes and entries of the manifest"""
    p = os.path.join(folder, 'manifest.json'); man = json.load(open(p, encoding='utf-8')); at = {x['id']: x for x in man['parts']}; box = lambda v: {'min': [round(float(x), 6) for x in v.min(0)], 'max': [round(float(x), 6) for x in v.max(0)]}   # noqa: E731
    for pid in new:
        if pid not in at:
            q = PARTS[pid[7:-2]]; x = dict(id=pid, **{'class': 'muscle'}, layer='muscle', side='R', en=q['en'][0].upper() + q['en'][1:], vi=q['vi'][0].upper() + q['vi'][1:], color='#A8433A', material='muscle', source_object='made by tools/sheets/build.py'); at[pid] = x; man['parts'].append(x)
    for pid in {x for f in F.values() for x in f['new']}:
        x = at[pid]; x['triangles'] = {**(x.get('triangles') if isinstance(x.get('triangles'), dict) else {}), **{lv: int(len(F[lv]['parts'][pid]['indices'])) for lv in ('low', 'medium', 'full')}}
        v = F['full']['parts'][pid]['POSITION'].astype(float); x['bbox'] = box(v); x['center'] = [round(float(a + b) / 2, 6) for a, b in zip(v.min(0), v.max(0))]
    for lv, f in F.items():
        v = np.concatenate([d['POSITION'] for d in f['parts'].values()]).astype(float); man['levels'][lv].update(triangles=int(sum(len(d['indices']) for d in f['parts'].values())), vertices=int(len(v)), bytes=os.path.getsize(f['path']), bbox=box(v))
    raw = open(p, encoding='utf-8').read(); ind = re.search(r'\n( +)"', raw); json.dump(man, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=len(ind.group(1)) if ind else None); open(p, 'a').write('\n' if raw.endswith('\n') else '')


def lines(folder, parts, ids):
    """the baked crease lines of the parts that are new or cut (tools/baked_lines/bake.py's rule)"""
    from intersections import crease_lib
    p = os.path.join(folder, 'baked_lines.json'); d = json.load(open(p, encoding='utf-8')); B = crease_lib(); at = {x['id']: x for x in d['parts']}
    for pid in ids:
        e = B['creases'](parts[pid]['POSITION'].astype(float), parts[pid]['indices'], *B['DEG']['bone'], B['MIN_RUN'])
        if pid in at:
            at[pid]['edges'] = e
        else:
            d['parts'].append({'id': pid, 'edges': e})
    json.dump(d, open(p, 'w'), separators=(',', ':'))


if __name__ == '__main__':
    one = ['muscle.%s_r' % x for x in sys.argv[sys.argv.index('--only') + 1].split(',')] if '--only' in sys.argv else []
    for x in one:
        if not any(x in mod.SHAPES for _, mod in LIMBS.values()):
            raise SystemExit(f'no such sheet: {x}')
    for limb in [a for a in sys.argv[1:] if a in LIMBS] or LIMBS:
        if not one or any(x in LIMBS[limb][1].SHAPES for x in one):
            build(limb, one)
