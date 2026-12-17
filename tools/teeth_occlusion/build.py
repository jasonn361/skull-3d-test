"""Tooth numbering and occlusion (2026-12-17; brief 14 side items, thread "Add tooth numbering and occlusion
cards"): seven topic cards on the Teeth region (tooth numbering in FDI, Universal and Palmer; occlusion;
the curves of Spee and Wilson; Angle's classes; overjet; overbite), their facts and sources, and
models/skull/occlusion_marks.json: what each card shows on the model (js/dental_marks.js): numbers on every
tooth, the curves through the real cusp tips of the model, the Angle cusp and groove, the incisor overlaps.

Idempotent and owns only its own ids: it removes, then adds again, its cards, facts, sources, index rows and
the teeth region's "extra_cards"; it never touches models/skull/landmarks.json or the region files. Run it
again after merging main, then python3 tools/skull_questions/build.py.

    python3 tools/teeth_occlusion/build.py
"""
import json, os, sys
sys.dont_write_bytecode = True  # (no __pycache__ in the repository)
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from content import SOURCES, FACTS, CARDS  # noqa: E402

CARD_IDS = [c[0] for c in CARDS]
OWN_FACTS = {f['id'] for f in FACTS}


def P(p): return os.path.join(ROOT, p)
def read(p): return json.load(open(P(p), encoding='utf-8'))
def write(obj, p, spaced=False):
    with open(P(p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':'))


# ---------------- content
sources = read('content/sources.json')
own_src = {s['id'] for s in SOURCES}
sources['sources'] = [s for s in sources['sources'] if s['id'] not in own_src] + SOURCES
known_src = {s['id'] for s in sources['sources']}

facts = read('content/skull/facts.json')
facts['facts'] = [f for f in facts['facts'] if f['id'] not in OWN_FACTS] + FACTS
fact_by = {f['id']: f for f in facts['facts']}
WIKI = 'wikipedia'
pub = {s['id']: s.get('publisher') for s in sources['sources']}
for f in FACTS:
    refs = [r['ref'] for r in f['sources']]
    assert all(r in known_src for r in refs), (f['id'], refs)
    assert len(refs) >= 2 and any(pub[r] != WIKI for r in refs), ('two independent sources', f['id'])

cards = read('content/skull/cards.json')
rest = [c for c in cards['cards'] if c['id'] not in CARD_IDS]
mine = []
for cid, names, core, extra in CARDS:
    for fid in core + extra:
        f = fact_by[fid]
        assert f['status'] == 'cross_checked' and len(f['sources']) >= 2, fid
    row = lambda fid: {'vi': fact_by[fid]['text']['vi'], 'en': fact_by[fid]['text']['en'], 'facts_in_text': [fid]}
    mine.append({'id': cid, 'type': 'region', 'topic': True, 'names': dict(names), 'home': 'teeth',
                 'text': {'core': [row(x) for x in core], 'extra': [row(x) for x in extra]},
                 'facts': list(dict.fromkeys(core + extra))})
cards['cards'] = rest + mine

tree = read('content/skull/tree.json')
teeth_node = next(n for n in tree['nodes'] if n.get('id') == 'teeth')
teeth_node['extra_cards'] = CARD_IDS

index = read('content/index.json')
for cid, names, *_ in CARDS:
    index['entities'][cid] = {'pack': 'skull', 'layer': 'bone', 'vi': names['vi'], 'en': names['en'], 'in3d': False, 'topic': True}

# ---------------- what the cards show on the model
L = {l['id']: l for l in read('models/skull/landmarks.json')['landmarks']}
card_names = {c['id']: c['names'] for c in rest}
scene = trimesh.load(P('models/skull_full.glb'))


def verts(name):
    for n in scene.graph.nodes_geometry:
        T, g = scene.graph[n]
        if g == name or n == name:
            return trimesh.transform_points(scene.geometry[g].vertices, T)
    raise KeyError(name)


VC = {}
def V(part):
    if part not in VC: VC[part] = verts(part)
    return VC[part]


def tip(lid, up, r=0.002):
    """the real cusp tip by the landmark's pin: the highest (lower teeth) or lowest (upper teeth) vertex within r"""
    l = L[lid]; v = V(l['part']); p = np.array(l['p'])
    near = v[np.linalg.norm(v - p, axis=1) < r]
    return near[near[:, 1].argmax() if up else near[:, 1].argmin()]


R5 = lambda a: [round(float(x), 6) for x in a]
QCOL = {'1': '#E8735A', '2': '#4F8FE0', '3': '#3FAE7A', '4': '#C58BE0'}
SYM = {'1': '{n}┘', '2': '└{n}', '3': '┌{n}', '4': '{n}┐'}


def universal(q, n):
    return {'1': 9 - n, '2': 8 + n, '3': 25 - n, '4': 24 + n}[q]


teeth = {}
for l in L.values():
    if l['card'] == 'tooth.facial_surface' and l['part'].startswith('tooth_'):
        t = l['part']; q, n = t[6], int(t[7])
        teeth[t] = {'p': R5(l['p']), 'n': R5(l['n']), 'fdi': t[6:8], 'universal': str(universal(q, n)), 'palmer': SYM[q].format(n=n), 'q': q}
assert len(teeth) == 28, len(teeth)
upper = sorted(t for t in teeth if teeth[t]['q'] in '12'); lower = sorted(t for t in teeth if teeth[t]['q'] in '34')

curves, dots = [], []
LIFT = 0.0005
for side, q, s in (('r', '4', -1), ('l', '3', 1)):
    ids = [f'teeth.lower_canine.cusp_tip@tooth_{q}3', f'teeth.lower_first_premolar.buccal_cusp@tooth_{q}4', f'teeth.lower_second_premolar.buccal_cusp@tooth_{q}5',
           f'teeth.lower_first_molar.mesiobuccal_cusp@tooth_{q}6', f'teeth.lower_first_molar.distobuccal_cusp@tooth_{q}6', f'teeth.lower_first_molar.distal_cusp@tooth_{q}6',
           f'teeth.lower_second_molar.mesiobuccal_cusp@tooth_{q}7', f'teeth.lower_second_molar.distobuccal_cusp@tooth_{q}7']
    pts = [tip(i, True) + [0, LIFT, 0] for i in ids]
    curves.append({'id': 'spee_' + side, 'card': 'occlusion.curve_of_spee', 'part': 'mandible', 'points': [R5(p) for p in pts], 'via': ids, 'anchor': 'below'})
# Wilson: across the lower second molars (buccal and lingual mesial cusps, both sides); on this model the first molars' buccal and lingual tips are level
w_ids = ['teeth.lower_second_molar.mesiobuccal_cusp@tooth_47', 'teeth.lower_second_molar.mesiolingual_cusp@tooth_47',
         'teeth.lower_second_molar.mesiolingual_cusp@tooth_37', 'teeth.lower_second_molar.mesiobuccal_cusp@tooth_37']
wp = [tip(i, True) + [0, LIFT, 0] for i in w_ids]
curves.append({'id': 'wilson', 'card': 'occlusion.curve_of_wilson', 'part': 'mandible', 'points': [R5(p) for p in wp], 'via': w_ids, 'anchor': 'below'})
assert wp[0][1] > wp[1][1] and wp[3][1] > wp[2][1], 'the buccal cusps of the lower second molars must stand higher than the lingual ones'

# Angle: the upper first molar's mesiobuccal cusp tip and the lower first molar's buccal (mesiobuccal) groove, both sides
cusp_nm = card_names['teeth.upper_first_molar.mesiobuccal_cusp']; groove_nm = card_names['teeth.lower_first_molar.mesiobuccal_groove']
for uq, lq in (('1', '4'), ('2', '3')):
    c = tip(f'teeth.upper_first_molar.mesiobuccal_cusp@tooth_{uq}6', False)
    g = np.array(L[f'teeth.lower_first_molar.mesiobuccal_groove@tooth_{lq}6']['p'])
    dots.append({'card': 'occlusion.angle_classes', 'part': f'tooth_{uq}6', 'p': R5(c), 'colour': '#E8735A',
                 'label': {'vi': f'{cusp_nm["vi"]} ({uq}6)', 'en': f'{cusp_nm["en"]} ({uq}6)'}, 'anchor': 'above'})
    dots.append({'card': 'occlusion.angle_classes', 'part': f'tooth_{lq}6', 'p': R5(g), 'colour': '#3FAE7A',
                 'label': {'vi': f'{groove_nm["vi"]} ({lq}6)', 'en': f'{groove_nm["en"]} ({lq}6)'}, 'anchor': 'below'})
    curves.append({'id': f'angle_{uq}', 'card': 'occlusion.angle_classes', 'part': f'tooth_{uq}6', 'points': [R5(c), R5(g)], 'thin': True})

# incisors: the overjet (horizontal) and the overbite (vertical) as drawn on this model, both central pairs
marks_ok = []
for uq, lq, s in (('1', '4', -1), ('2', '3', 1)):
    u = V(f'tooth_{uq}1'); lo = V(f'tooth_{lq}1')
    yu = u[:, 1].min(); edge = u[u[:, 1] < yu + 0.0005]
    e = edge[edge[:, 2].argmax()]                          # the upper incisal edge, its labial corner
    band = lo[np.abs(lo[:, 1] - yu) < 0.0004]
    zl = band[:, 2].max()                                  # the lower incisor's labial face at that height
    yl = lo[:, 1].max()                                    # the lower incisal edge
    x = float(e[0])
    assert e[2] > zl and yl > yu, 'the model must show a positive overjet and overbite here'
    marks_ok.append(True)
    curves.append({'id': f'overjet_{uq}', 'card': 'occlusion.overjet', 'part': f'tooth_{uq}1',
                   'points': [R5([x, yu, zl]), R5([x, yu, e[2]])], 'ticks': True, 'anchor': 'below'})
    zf = float(e[2]) + 0.0012
    curves.append({'id': f'overbite_{uq}', 'card': 'occlusion.overbite', 'part': f'tooth_{uq}1',
                   'points': [R5([x, yl, zf]), R5([x, yu, zf])], 'ticks': True, 'anchor': 'right'})

incisors = ['tooth_11', 'tooth_21', 'tooth_31', 'tooth_41']
spee_teeth = [t for t in lower if t[7] in '34567']
marks = {
    'version': 1, 'units': 'm', 'frame': 'manifest',
    'about': 'BUILT by tools/teeth_occlusion/build.py; never edited. What each tooth-numbering and occlusion card shows on the model (js/dental_marks.js). Points are in the manifest frame (each part\'s own).',
    'teeth': teeth, 'quadrant_colours': QCOL,
    'cards': {
        'teeth_numbering': {'view': 'front', 'frame': upper + lower, 'tints': 'quadrants', 'labels': 'numbering'},
        'occlusion': {'view': 'front', 'frame': upper + lower, 'tints': 'arches', 'labels': 'fdi'},
        'occlusion.curve_of_spee': {'view': 'right', 'frame': spee_teeth + [t for t in upper if t[6] == '1'], 'focus': spee_teeth + ['mandible']},
        'occlusion.curve_of_wilson': {'view': 'front', 'frame': ['tooth_37', 'tooth_47', 'tooth_36', 'tooth_46'], 'focus': ['tooth_37', 'tooth_47', 'mandible']},
        'occlusion.angle_classes': {'close': 0.04, 'box': [d['p'] for d in dots if d['part'] in ('tooth_16', 'tooth_46')], 'margin': 0.009, 'view': 'right', 'frame': ['tooth_16', 'tooth_46', 'tooth_15', 'tooth_45', 'tooth_17', 'tooth_47'], 'focus': ['tooth_16', 'tooth_46', 'tooth_26', 'tooth_36']},
        'occlusion.overjet': {'close': 0.035, 'box': [p for c in curves if c['id'] in ('overjet_1', 'overbite_1') for p in c['points']], 'margin': 0.01, 'view': 'right', 'frame': incisors, 'focus': incisors},
        'occlusion.overbite': {'close': 0.035, 'box': [p for c in curves if c['id'] in ('overjet_1', 'overbite_1') for p in c['points']], 'margin': 0.01, 'view': 'right', 'frame': incisors, 'focus': incisors},
    },
    'curves': curves, 'dots': dots,
}
assert set(marks['cards']) == set(CARD_IDS)

write(sources, 'content/sources.json', spaced=True)
write(facts, 'content/skull/facts.json')
write(cards, 'content/skull/cards.json')
write(tree, 'content/skull/tree.json')
write(index, 'content/index.json', spaced=True)
write(marks, 'models/skull/occlusion_marks.json')
print('cards', len(mine), '| facts', len(FACTS), '| sources', len(SOURCES), '| curves', len(curves), '| dots', len(dots), '| teeth', len(teeth))
