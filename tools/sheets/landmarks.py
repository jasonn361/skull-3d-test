"""The landmarks of the retinacula and aponeuroses ("Mốc" tab), painted on the parts; nothing stands on a card only.
    python3 -I tools/sheets/landmarks.py [arm] [leg]      (numpy, scipy, trimesh; after build.py and content.py)
    python3 -I tools/sheets/landmarks.py arm --only bicipital_aponeurosis      after build.py --only: these sheets' alone, each
                       in the place it had; what others have painted since stays as it is

Names, sentences and depth are in sheet_parts.py (MARKS); where each place lies is found here on the models:
  attachment_<bone>    the last 5 mm of a strap (or of the sole's sheet) at that end of its course (laid.json, written by
                       build.py); of the others what lies within a few mm of the bone, or of the place on it that the book names, as
                       tools/soft_landmarks paints a ligament's; a spot near two of the ends belongs to the nearer one
  compartment_<n>      the extensor retinaculum of the hand where the tendons of that compartment are the nearest
  band_<n>             the bands of the palm and the sole, from the place where they part
  stem, upper_limb, lower_limb      the limbs of the Y, from the place where they part, without the attachments
  origin, insertion, <...>_layer    the quadriceps tendon: along the flesh that ends on it, on the kneecap, and the rest by the layer
                       it belongs to
The pin of each stands on the outer face. The insertions of the muscles that build.py cuts off where a sheet begins are painted
anew too (CUT_ON; tools/soft_landmarks/attach_extra.json leads that tool to the same place), with the pin where the place is seen
from outside (the end lies against the sheet: the middle of what is painted looks at the sheet, and its name showed from no side);
and the ends of the muscles that thigh.py and forearm.py move at the femur and the ulna, as tools/soft_landmarks paints them.
Idempotent: the cards and marks it made (source TAG) are replaced; tools/soft_landmarks/build.py leaves them alone."""
import importlib.util
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'trunk_muscles'), os.path.join(HERE, '..', 'outward')]
import arm  # noqa: E402
import forearm  # noqa: E402
import leg  # noqa: E402
import quadriceps  # noqa: E402
import thigh  # noqa: E402
from content import fact_id, shared  # noqa: E402
from sheet_parts import MARKS, PACK, PARTS  # noqa: E402
from wrap import MM, grid_normals, unit  # noqa: E402

spec = importlib.util.spec_from_file_location('soft_landmarks_build', os.path.join(HERE, '..', 'soft_landmarks', 'build.py'))      # (this folder has a build.py too)
SL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SL)
TAG = 'made by tools/sheets/landmarks.py'
SL.target_points = (lambda known: lambda bone, mark: forearm.border(*mark) if isinstance(mark, tuple) else known(bone, mark))(SL.target_points)
BANDS, LEAST = (3 * MM, 4 * MM, 5 * MM, 6.5 * MM, 8 * MM), 25.0            # how far round its bone an attachment is painted: the first that gives so many mm2
EDGE = 5 * MM           # and how far from the end of a strap
AT = {'superior_extensor_retinaculum': dict(attachment_fibula='start', attachment_tibia='end'), 'inferior_extensor_retinaculum': dict(attachment_calcaneus='start', attachment_tibia='end'),
      'superior_fibular_retinaculum': dict(attachment_fibula='start', attachment_calcaneus='end'), 'inferior_fibular_retinaculum': dict(attachment_inferior_extensor_retinaculum='start', attachment_calcaneus='end'),
      'flexor_retinaculum_foot': dict(attachment_tibia='start', attachment_calcaneus='end'), 'plantar_aponeurosis': dict(attachment_calcaneus='start'), 'extensor_retinaculum_hand': dict(attachment_radius='start', attachment_triquetrum='end', attachment_pisiform='end')}
ROOMS = {1: ('abductor_pollicis_longus', 'extensor_pollicis_brevis'), 2: ('extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis'), 3: ('extensor_pollicis_longus',),
         4: ('extensor_digitorum', 'extensor_indicis'), 5: ('extensor_digiti_minimi',), 6: ('extensor_carpi_ulnaris',)}
COLOURS = (0, 1, 3, 2, 4, 10, 6, 5, 7)         # places of the palette, so that neighbours differ clearly
SOFT_ENDS = {'origin': 'muscle.biceps_brachii_r', 'attachment_flexor_retinaculum': 'muscle.flexor_retinaculum_hand_r', 'attachment_inferior_extensor_retinaculum': 'muscle.inferior_extensor_retinaculum_r'}

CUT_ON = {'upper_limb_muscles': {'muscle.palmaris_longus_r': 'muscle.palmar_aponeurosis_r'}, 'lower_limb_muscles': dict.fromkeys(quadriceps.HEADS, quadriceps.TENDON)}
MOVED = {'lower_limb_muscles': thigh.AT_FEMUR, 'upper_limb_muscles': forearm.AT_ULNA}


def dense(part, n=0):
    """the points of a surface: its corners and the middle of each triangle, or n steps along every edge"""
    if not n:
        return np.vstack([part['v'], part['v'][part['f']].mean(axis=1)])
    k = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n; return np.einsum('kc,fcx->fkx', k, part['v'][part['f']]).reshape(-1, 3)


def way(points, n=20):
    """a line of points, n to each step"""
    p = np.asarray(points, float); t = np.linspace(0, len(p) - 1, (len(p) - 1) * n + 1)
    return np.stack([np.interp(t, np.arange(len(p)), p[:, k]) for k in range(3)], 1)


class Limb:
    """the detailed parts round the sheets of one limb"""

    def __init__(self, rid):
        self.rid, self.soft = rid, SL.meshes(rid, 'full'); self.bones = {}; self.laid = json.load(open(os.path.join(HERE, 'laid.json')))
        for home in SL.BONE_REGIONS:
            if home == rid.rsplit('_', 1)[0]:
                self.bones = SL.meshes(home, 'full')
        self.P = {n: (m['v'], m['f']) for n, m in {**self.bones, **self.soft}.items()}

    def levels(self, pid):
        return {lv: SL.meshes(self.rid, lv)[f'muscle.{pid}_r']['v'] for lv in SL.LEVELS}

    def end(self, pid, mark):
        """points of what an end of the sheet is fixed to"""
        if isinstance(mark, dict):
            return dense(self.soft[SOFT_ENDS[mark['key']]])
        if (pid, mark) == ('extensor_retinaculum_hand', 'radius'):         # its front edge: over the rest of the bone the strap only runs
            return arm.radius_edge(self.P)
        bone = mark.split('.')[0]
        return SL.target_points(f'{bone}_r', mark if '.' in mark else None)

    def outer(self, pid, key=None):
        """the points of a sheet's outer face: they look away from what lies nearest, and do not stand in it (a strap's end sits a
        little in its bone). The quadriceps tendon lies in the flesh: what is seen of it from the front, and of its deep layer the back"""
        me = f'muscle.{pid}_r'; m = self.soft[me]
        if me == quadriceps.TENDON:
            return m['n'][:, 2] < -.8 if key == 'deep_layer' else (m['n'][:, 2] > .2) & (quadriceps.seen(self.P, self.P, m['v'] + m['n'] * .3 * MM, m['n']) > 30 * MM)
        mine = {f'muscle.{p}_r' for p in PARTS}
        rest = [x for n, x in {**self.bones, **self.soft}.items() if n not in mine]; t = cKDTree(np.concatenate([x['v'] for x in rest])); d, i = t.query(m['v']); out = m['v'] - t.data[i]
        return (np.einsum('ij,ij->i', out, m['n']) > .5 * d) & (np.einsum('ij,ij->i', out, np.concatenate([x['n'] for x in rest])[i]) > 0)

    def free(self, part, which):
        """of these points of a part, the ones seen from outside: nothing at all stands in front of them (within 30 mm a deep
        muscle has such points too, where a gap between its neighbours lets the line through)"""
        m = self.soft[part]; out = np.zeros(len(m['v']), bool); i = np.nonzero(which)[0]
        out[i] = np.isinf(quadriceps.seen(self.P, self.P, m['v'][i] + m['n'][i] * .3 * MM, m['n'][i])); return out


def attachments(limb, pid, marks):
    """the ends of a sheet: how far each point is from the end, less what is painted round it. Every point goes to its nearest
    end; one that a neighbour leaves too little (the pisiform beside the triquetrum, the scaphoid beside the trapezium) takes
    its place first"""
    v = limb.levels(pid); full = limb.soft[f'muscle.{pid}_r']; d = {}; out = {}; at = AT.get(pid, {}); edge = {}
    for k, x in marks:
        p = limb.end(pid, x); far = {lv: SL.field_to(p, v[lv]) for lv in v}; gap = far['full'].min(); d[k] = {lv: far[lv] - gap for lv in v}
        if gap > 3 * MM:
            raise SystemExit(f'{pid}: {k} lies {gap * 1000:.1f} mm from its end')
        if k in at:
            t = cKDTree(way(limb.laid[pid][0][at[k]])); edge[k] = {lv: t.query(v[lv])[0] - EDGE for lv in v}

    def paint(k, first=False):
        for i, band in enumerate(BANDS):
            others = [o for o in d if o != k and at.get(o) == at.get(k)]
            if at:                                          # a strap's end: at its edge, a small bone a little beyond the middle between the two
                f = {lv: np.max([edge[k][lv], *[d[k][lv] - d[o][lv] - first * i * .5 * MM for o in others]], axis=0) for lv in v}
            else:
                f = {lv: np.max([d[k][lv] - band, *[d[k][lv] - d[o][lv] for o in others if not first]], axis=0) for lv in v}
            if SL.region_area_mm2(full, f['full']) >= LEAST:
                break
        return f
    for k in d:
        out[k] = paint(k)
    small = [k for k in d if SL.region_area_mm2(full, out[k]['full']) < LEAST]
    for k in small:
        out[k] = paint(k, True)
    return {k: f if k in small else {lv: np.max([f[lv], *[-out[s][lv] for s in small]], axis=0) for lv in v} for k, f in out.items()}


def rooms(limb, pid, n):
    """over the tendons of compartment n: each tendon is seen from the strap (the point of its outer face nearest to the
    tendon's middle, mm by mm along the arm), and a point of the strap goes to the tendon it is nearest to there"""
    m = limb.soft[f'muscle.{pid}_r']; v = m['v'][limb.outer(pid)]; t = cKDTree(v); seen = {}
    for k, names in ROOMS.items():
        line = []
        for x in names:
            way = np.array([arm.section(limb.P, [f'muscle.{x}_r'], y).mean(axis=0) for y in np.arange(v[:, 1].min(), v[:, 1].max(), 1 * MM)]); d, i = t.query(way)
            p = v[i][(d < 7 * MM) & (np.abs(v[i][:, 1] - way[:, 1]) < 1.5 * MM)]; line.append(gaussian_filter1d(p, 3, axis=0, mode='nearest'))
        seen[k] = cKDTree(np.concatenate(line))

    def field(v):
        x = {k: s.query(v)[0] for k, s in seen.items()}
        return np.maximum(x[n] - np.min([x[k] for k in x if k != n], axis=0) + .5 * MM, x[n] - 5 * MM)
    return field


def finger_band(limb, n):
    x0, x1, y0, y1, half = arm.BANDS[n]; end = arm.finger(limb.P, n)

    def field(v):
        t = np.clip((y0 - v[:, 1]) / (y0 - y1), 0, 1); mid = (x0 + x1) / 2 * (1 - t) + end * t; wide = (x1 - x0) / 2 * (1 - t) + (half * MM + 1 * MM) * t
        return np.max([np.abs(v[:, 0] - mid) - wide, v[:, 1] - y0 - 1 * MM, y1 - 1 * MM - v[:, 1]], axis=0)
    return field


def toe_band(limb, k):
    x, fork, end = leg.ray(limb.P, k)

    def field(v):
        z = v[:, 2]; t = np.clip((z - fork) / (end - fork), 0, 1); wide = leg.HALF[k] + 1 * MM + t * t * (3 - 2 * t) * 2.1 * MM
        return np.maximum(np.abs(v[:, 0] - x(np.clip(z, leg.Z[0], end))) - wide, leg.PART + 3 * MM - z)
    return field


def limb_of_y(limb, pid, key):
    """nearest to the middle of that limb"""
    upper, lower = (way(s['middle']) for s in limb.laid[pid]); cut = lambda p: np.argmin(np.linalg.norm(p - np.mean(leg.PARTING, axis=0), axis=1))      # noqa: E731
    i, j = cut(upper), cut(lower); t = {'stem': cKDTree(np.concatenate([upper[:i], lower[:j]])), 'upper_limb': cKDTree(upper[i:]), 'lower_limb': cKDTree(lower[j:])}

    def field(v):
        d = {k: x.query(v)[0] for k, x in t.items()}
        return d[key] - np.min([d[k] for k in d if k != key], axis=0)
    return field


def far_end(limb, pid):
    """the last cm of the bicipital aponeurosis, where it joins the fascia"""
    t = cKDTree(dense(limb.soft['muscle.biceps_brachii_r'])); last = t.query(limb.levels(pid)['full'])[0].max() - 10 * MM
    return lambda v: last - t.query(v)[0]


def tendon(limb, pid):
    """the quadriceps tendon: its three layers, each where the tendon as built is nearest to it; its insertion, what lies on
    the kneecap; its origin, along the flesh that ends on its front and sides and at the upper end of the deep layer"""
    v = limb.levels(pid); parts = {**limb.bones, **limb.soft}; near = {}; out = {}
    for key, q in zip(('deep_layer', 'middle_layer', 'superficial_layer'), quadriceps.layers({**limb.P, **{n: (m['v'], m['f']) for n, m in SL.meshes('lower_limb_ligaments', 'full').items()}})):
        n = np.asarray(q['way'], float) if 'way' in q else grid_normals(q['S'], q['c0'], .7); t = np.broadcast_to(np.asarray(q['T'])[..., None], q['S'].shape); near[key] = cKDTree(np.concatenate([(q['S'] + n * t * k).reshape(-1, 3) for k in (0, .5, 1)]))
        if key == 'deep_layer':
            upper = q['S'][:, 0, 1].min() - 8 * MM
    flesh, bone = np.concatenate([dense(parts[n], 3) for n in quadriceps.HEADS if n != quadriceps.INTERMEDIUS]), dense(parts[quadriceps.KNEECAP], 9)
    for lv in v:
        d = {k: t.query(v[lv])[0] for k, t in near.items()}; mine = {k: d[k] - np.min([d[x] for x in d if x != k], axis=0) for k in d}; deep = mine['deep_layer']
        ends = {'insertion': SL.field_to(bone, v[lv]) - BANDS[0], 'origin': np.minimum(np.maximum(SL.field_to(flesh, v[lv]) - BANDS[0], -deep), np.maximum(upper - v[lv][:, 1], deep))}; ends['origin'] = np.maximum(ends['origin'], -ends['insertion'])
        for k, f in {**ends, **{k: np.max([f, *(-e for e in ends.values())], axis=0) for k, f in mine.items()}}.items():
            out.setdefault(k, {})[lv] = f
    return out


def place(limb, pid, key):
    kind, n = key.rsplit('_', 1) if key[-1].isdigit() else (key, None)
    if kind == 'compartment':
        return rooms(limb, pid, int(n))
    if kind == 'band':
        return finger_band(limb, int(n)) if pid == 'palmar_aponeurosis' else toe_band(limb, int(n) - 1)
    return far_end(limb, pid) if key == 'attachment_antebrachial_fascia' else limb_of_y(limb, pid, key)


def fields(limb, pid):
    """{mark key: {level: field, below 0 inside}}, in the order of MARKS"""
    if f'muscle.{pid}_r' == quadriceps.TENDON:
        f = tendon(limb, pid); return {x['key']: f[x['key']] for x in MARKS[pid]}
    keyed = [(x['key'] if isinstance(x, dict) else 'attachment_' + x.split('.')[0], x) for x in MARKS[pid]]
    ends = attachments(limb, pid, [(k, x) for k, x in keyed if isinstance(x, str) or k in SOFT_ENDS]); v = limb.levels(pid); out = {}
    for k, x in keyed:
        if k not in ends:
            f = place(limb, pid, k); out[k] = {lv: np.maximum(f(v[lv]), np.max([-e[lv] for e in ends.values()] or [np.full(len(v[lv]), -1.)], axis=0)) for lv in v}
        else:
            out[k] = ends[k]
    return out


def card(pid, key, x):
    q = PARTS[pid]; me = f'muscle.{pid}'
    if isinstance(x, str):
        (vi, en), depth, line = SL.attach_names.attachment_names(q['vi'], q['en'], *SL.bone_names(x.split('.')[0])), 'core', 'attachments'
        text = next((a, b) for k, _, a, b, _ in q['lines'] if k == line)
    else:
        vi, en, depth, line, text = x['vi'], x['en'], x.get('depth', 'core'), x['line'], x['text']
    fact = fact_id(pid, line)
    return {'id': f'{me}.{key}', 'type': 'landmark', 'part': me, 'kind': 'area', 'depth': depth, 'regions': [q['home']],
            'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': False},
            'text': {'core': [{'vi': text[0], 'en': text[1], 'facts_in_text': [fact]}], 'extra': []}, 'facts': [fact], 'source': TAG, 'found_by': 'the shape of the part'}


def pin(m, field, outer):
    """a point near the middle of the painted place, on the outer face"""
    i = np.nonzero((field < 0) & outer)[0]; i = i if len(i) else np.nonzero(field < 0)[0]
    k = i[np.argmin(np.linalg.norm(m['v'][i] - m['v'][i].mean(axis=0), axis=1))]
    return SL.r5(m['v'][k]), [round(float(x), 3) for x in unit(m['n'][k])]


def swap(rows, new, only):
    """the new rows with only=…: each where the old one of its name stood"""
    fresh = {x['id']: x for x in new}
    return [fresh.pop(x['id'], x) for x in rows if x['id'] in fresh or not any(x['id'].startswith(f'muscle.{p}.') for p in only)] + list(fresh.values())


def build(rid, only=()):
    limb = Limb(rid); _, folder = SL.model_paths(rid); cards, put_cards = shared(f'content/{rid}/cards.json'); areas, put_areas = shared(f'{folder}/landmark_regions.json'); man = SL.read(f'{folder}/manifest.json'); pins = SL.read(f'{folder}/landmarks.json')
    old = {l['id'] for l in pins['landmarks'] if l.get('source_label') == TAG and (not only or l['id'].split('.')[1] in only)}; were = pins['landmarks'], cards['cards']
    pins['landmarks'], cards['cards'] = ([], []) if only else ([l for l in were[0] if l['id'] not in old], [c for c in were[1] if c.get('source') != TAG])
    for k in old:
        areas['marks'].pop(k, None)
    for pid in (p for p in PARTS if PACK[p] == rid and (not only or p in only)):
        part = f'muscle.{pid}_r'; m = limb.soft[part]
        for i, ((key, f), x) in enumerate(zip(fields(limb, pid).items(), MARKS[pid])):
            mark, _ = SL.store(rid, part, f, COLOURS[i]); one = card(pid, key, x)
            if mark is None:
                raise SystemExit(f'{pid}: {key} is empty on a level')
            p, n = pin(m, f['full'], limb.outer(pid, key)); mark['a'] = [[*p, *n]]; areas['marks'][one['id']] = mark; cards['cards'].append(one)
            pins['landmarks'].append({'id': one['id'], 'card': one['id'], 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG, 'p': p, 'n': n, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            print(f'{pid:32} {key:42} {mark["mm2"]:7.1f} mm2   {one["names"]["vi"]} | {one["names"]["en"]}')
    if only:
        pins['landmarks'], cards['cards'] = swap(were[0], pins['landmarks'], only), swap(were[1], cards['cards'], only)
    again = [] if only else [(part, 'insertion', [(sheet, None)]) for part, sheet in CUT_ON[rid].items()] + [(part, end, forearm.fixed(part, SL.attachments(part[:-2], part, [])[0][end])) for part, end in MOVED.get(rid, {}).items()]
    for part, end, on in again:
        k = f'{part[:-2]}.{end}'; f, gap = SL.paint(rid, part, on, [rid]); mark, _ = SL.store(rid, part, f, areas['marks'][k]['c']); areas['marks'][k] = mark
        # (its pin too on the face that is seen: the end lies against the sheet, so the middle of what is painted looks at the sheet, and the name would show from no side)
        p, n = pin(limb.soft[part], f['full'], limb.free(part, f['full'] < 0)); mark['a'] = [[*p, *n]]
        rec = next(l for l in pins['landmarks'] if l['id'] == k); rec['p'], rec['n'] = p, n; print(f'{k} {mark["mm2"]} mm2, {gap * 1000:.2f} mm from {" + ".join(m if isinstance(m, str) else b for b, m in on)}, pin {[round(x * 1000) for x in p]} looks {n}')
    put_cards(); put_areas(); SL.write_landmarks(pins, f'{folder}/landmarks.json'); man['landmarks']['count'] = len(pins['landmarks']); SL.write_pretty(man, f'{folder}/manifest.json')


if __name__ == '__main__':
    one = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else []
    assert all(p in PARTS for p in one), f'no such sheet: {one}'
    for limb_name in [a for a in sys.argv[1:] if a in ('arm', 'leg')] or ['arm', 'leg']:
        build({'arm': 'upper_limb_muscles', 'leg': 'lower_limb_muscles'}[limb_name], one)
