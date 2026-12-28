"""Leg ligaments and joint capsules (phase H step 1, 2026-12-18): everything the page needs besides the GLBs
(built by LAYER=ligament sh tools/muscles/run_all.sh, part list tools/ligaments/lig_parts.py).

Writes
- models/lower_limb_ligaments/manifest.json, landmarks.json, landmark_regions.json, typical_area_patches.json
- content/lower_limb_ligaments/{pack,tree,cards,facts,tips,questions,entities,relations}.json and
  content/lower_limb_ligaments_spread.json: the member region "lower_limb_ligaments", the leg's layer "Dây chằng"
  (layer_of lower_limb: the region and layer picker, js/mix.js, joins it with the leg and its other layers)
- its registry entry in index.html

Card text = the lower limb's own cross-checked facts that name the ligament (its relation rows); nothing new is
said. Names: the lower limb's checked ligament names; the rest from Vietnamese sources (two that agree = checked;
one = vi_draft), see NEW. Idempotent.   python3 tools/ligaments/build_content.py
"""
import json, os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
MID = 'lower_limb_ligaments'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        if compact: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        else: json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


# Names the lower limb's data does not have. Sources (names only): D = "Đại cương hệ vận động" teaching notes
# (Google Docs 1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf), V = Vinmec "Khớp háng" / "Đầu gối", L = Long Châu "Giải phẫu
# cơ khớp háng", P = Pharmacity "Khớp háng", M = MSD Manuals (VI) "Đứt dây chằng khớp cổ chân",
# T = Physiotutors (VI) "Syndesmosis injury". (The VTT lecture's pages on the leg, 107 to 131, are readable since 2026-12-22: tools/names/vtt_names.py.)
# (vi, en, checked, [còn gọi])
NEW = {
    'hip_capsule': ('bao khớp hông', 'articular capsule of the hip joint', True, ['bao khớp háng']),   # bao khớp: D, L, P; khớp hông: the app's checked joint name (V: khớp háng)
    'pubofemoral': ('dây chằng mu đùi', 'pubofemoral ligament', True, []),                              # D, V, L, P
    'ischiofemoral': ('dây chằng ngồi đùi', 'ischiofemoral ligament', True, []),                         # D, V, L, P
    'zona_orbicularis': ('dây chằng vòng', 'zona orbicularis', True, []),                                # D, L
    'knee_capsule': ('bao khớp gối', 'articular capsule of the knee joint', True, []),                   # D, V
    'transverse_knee': ('dây chằng ngang gối', 'transverse ligament of the knee', True, ['dây chằng ngang khớp gối']),  # D; V
    'oblique_popliteal': ('dây chằng khoeo chéo', 'oblique popliteal ligament', True, []),               # D, V
    'arcuate_popliteal': ('dây chằng khoeo cung', 'arcuate popliteal ligament', True, []),               # D, V
    'superior_tibiofibular_capsule': ('bao khớp chày mác trên', 'articular capsule of the superior tibiofibular joint', True, []),  # bao khớp + the app's checked joint name
    'anterior_fibular_head': ('dây chằng chỏm mác trước', 'anterior ligament of the fibular head', False, []),   # D only
    'posterior_fibular_head': ('dây chằng chỏm mác sau', 'posterior ligament of the fibular head', False, []),   # D only
    'anterior_tibiofibular': ('dây chằng chày mác trước', 'anterior tibiofibular ligament', True, ['dây chằng chày mác dưới trước']),  # D; M, T
    'posterior_tibiofibular': ('dây chằng chày mác sau', 'posterior tibiofibular ligament', True, ['dây chằng chày mác dưới sau']),    # D; M, T
}
# other names of the lower limb's own ligaments, two sources each
ALT = {
    'head_of_femur': ['dây chằng tròn'],                 # D, L
    'anterior_cruciate': ['dây chằng bắt chéo trước'],   # D, V
    'posterior_cruciate': ['dây chằng bắt chéo sau'],    # D, V
    # (the main names of these four are the VTT book's, p. 111 and 131: tools/names/vtt_names.py; before 2026-12-22 these were)
    'anterior_talofibular': ['dây chằng sên mác trước'],   # M (sên-mác)
    'posterior_talofibular': ['dây chằng sên mác sau'],    # M
    'calcaneofibular': ['dây chằng gót mác'],
    'long_plantar': ['dây chằng dài ở gan chân'],
}

# the Parts tree: leg region -> [ (group id, vi, en, [ligaments]) ]; group names = the lower limb's checked joint names
TREE = {
    'hip': [('l_hip_joint', 'khớp hông', 'hip joint',
             ['hip_capsule', 'iliofemoral', 'pubofemoral', 'ischiofemoral', 'zona_orbicularis', 'acetabular_labrum', 'transverse_acetabular', 'head_of_femur'])],
    'knee': [('l_knee_joint', 'khớp gối', 'knee joint',
              ['knee_capsule', 'tibial_collateral', 'fibular_collateral', 'anterior_cruciate', 'posterior_cruciate', 'medial_meniscus', 'lateral_meniscus',
               'transverse_knee', 'oblique_popliteal', 'arcuate_popliteal']),
             ('l_superior_tibiofibular', 'khớp chày mác trên', 'superior tibiofibular joint',
              ['superior_tibiofibular_capsule', 'anterior_fibular_head', 'posterior_fibular_head'])],
    'leg': [(None, None, None, ['interosseous_membrane_leg'])],
    'ankle': [('l_inferior_tibiofibular', 'khớp chày mác dưới', 'inferior tibiofibular joint', ['anterior_tibiofibular', 'posterior_tibiofibular']),
              ('l_ankle_joint', 'khớp cổ chân', 'ankle joint', ['deltoid', 'anterior_talofibular', 'calcaneofibular', 'posterior_talofibular'])],
    'foot': None,   # (tools/ligaments/foot_data.py)
}
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foot_data as _foot
TREE['foot'] = _foot.TREE_FOOT
NEW.update(_foot.NEW)
import knee_data as _knee
TREE['knee'][0][3].extend(_knee.KNEE)
NEW.update(_knee.NEW)
HOME = {m: region for region, groups in TREE.items() for g in groups for m in g[3]}
from tones import classes, dress
CODED = ['#5FA88A', '#4E9A7C', '#73B79A', '#3F8C70', '#86C2A8', '#2F7F62']

report = read(f'models/{MID}/build_report.json')
leg_man = read('models/lower_limb/manifest.json')
leg_ent = {e['id']: e for e in read('content/lower_limb/entities.json')['entities']}
leg_facts = {f['id']: f for f in read('content/lower_limb/facts.json')['facts']}
leg_rel = read('content/lower_limb/relations.json')['relations']

parts, cards, entities, facts = [], [], [], []
# the info block and tips (tools/ligaments/lig_info.py)
from lig_info import ATTACH, INFO, SOURCES as INFO_SOURCES, COPY_TIPS, TIPS_SEARCHED


def after_colon(s):
    """sentence case after a label and a colon: "Chỗ bám: dây chằng ..." (tools/caps; proper names and acronyms keep their capital)"""
    import json as _j, os as _o
    words = _j.load(open(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), 'caps', 'proper_words.json')))['words']
    w = (re.findall(r"[^\W\d_][\w'’]*", s) or [''])[0]
    if not w or w[0] == w[0].lower() or w in words or w.upper() == w or re.search(r'[A-ZĐ]', w[1:]):
        return s
    i = s.index(w)
    return s[:i] + w[0].lower() + s[i + 1:]
_src = read('content/sources.json')
for sid, v in INFO_SOURCES.items():
    if v and sid not in {x['id'] for x in _src['sources']}:
        _src['sources'].append({'id': sid, 'title': v[0], 'publisher': v[1], 'url': v[2], 'licence': v[3] or 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'})
_txt = open(os.path.join(ROOT, 'content/sources.json'), encoding='utf-8').read()
open(os.path.join(ROOT, 'content/sources.json'), 'w', encoding='utf-8').write(json.dumps(_src, ensure_ascii=False, indent=1 if _txt.startswith('{\n') else None) + ('\n' if _txt.endswith('\n') else ''))
known_sources = {x['id'] for x in _src['sources']}
leg_tips = {t['id']: t for v in read('content/lower_limb/tips.json')['parts'].values() for t in v.get('tips', [])}
tips_parts, tips_checked = {}, {}
for i, p in enumerate(report['parts']):
    pid = p['id']                      # lig.<name>_r
    name = pid[len('lig.'):-2]
    eid = 'lig.' + name
    known = leg_ent.get(eid)
    if known:
        vi, en = known['names']['vi'], known['names']['en']
        draft = known.get('vi_status') != 'checked'
        alt = list(known['names'].get('vi_alt', [])) + [a for a in ALT.get(name, []) if a not in known['names'].get('vi_alt', [])]
    else:
        vi, en, checked, alt = NEW[name]
        draft = not checked
        entities.append({'id': eid, 'layer': 'ligament', 'names': {'vi': vi, 'en': en, **({'vi_alt': alt} if alt else {})},
                         'vi_status': 'checked' if checked else 'draft'})
    group = next(gi for gi, (r, gs) in enumerate(TREE.items()) for g in gs if name in g[3])
    parts.append(dress({'id': pid, 'class': 'ligament', 'layer': 'ligament', 'side': 'R', 'en': en[0].upper() + en[1:], 'vi': vi[0].upper() + vi[1:],
                  'color': CODED[(group * 2 + i) % len(CODED)], 'natural': None, 'material': 'ligament',
                  'source_object': ', '.join(p['source_objects']), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']}))
    # the card: the lower limb's cross-checked facts behind this ligament's relation rows
    seen, core, extra = set(), [], []
    for r in leg_rel:
        if eid not in (r['a'], r['b']) or not r.get('fact') or r['fact'] in seen: continue
        f = leg_facts.get(r['fact'])
        if not f or f.get('status') != 'cross_checked': continue
        seen.add(r['fact'])
        (core if f.get('depth') == 'core' else extra).append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]})
    if name in INFO:
        info = []
        for key, kind, rel, lab in (('o', 'attachment', 'attachment', ('Chỗ bám', 'Attachments')), ('a', 'function', None, ('Chức năng', 'Function'))):
            v = INFO[name][key]
            assert len(v[2]) >= 2 and all(r in known_sources for r in v[2]), (name, key, v[2])
            fid = f'f.l.{name}.{key}'
            text = {'vi': lab[0] + ': ' + after_colon(v[1]) + '.', 'en': lab[1] + ': ' + after_colon(v[0]) + '.'}
            facts.append({'id': fid, 'about': eid, 'kind': kind, 'relation': rel, 'object': {'vi': vi, 'en': en}, 'text': text, 'depth': 'core',
                          'status': 'cross_checked', 'sources': [{'ref': r} for r in v[2]], 'neighbours': []})
            info.append({'vi': text['vi'], 'en': text['en'], 'facts_in_text': [fid]})
        core, extra = info, core + extra   # (the leg's own fact lines move under "more")
    if COPY_TIPS.get(name):
        rows_t = []
        for n, tid in enumerate(COPY_TIPS[name], 1):
            t = dict(leg_tips[tid]); t['id'] = f'{eid}.t{n}'; t['subject'] = eid
            rows_t.append(t)
        tips_parts[eid] = {'names': {'vi': vi, 'vi_alt': alt, 'en': en}, 'no_rule_line': False, 'tips': rows_t}
    else:
        tips_checked[eid] = TIPS_SEARCHED
    cards.append({'id': eid, 'type': 'ligament', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': draft}, 'home': HOME[name],
                  'also': [], 'text': {'core': core, 'extra': extra}})

for region, groups in TREE.items():
    for gid, gvi, gen, members in groups:
        if not gid: continue
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': gvi[0].upper() + gvi[1:], 'vi_alt': [], 'en': gen[0].upper() + gen[1:], 'vi_draft': False},
                      'home': region, 'also': [], 'text': {'core': [], 'extra': []}})

missing = sorted(set(HOME) - {p['id'][4:-2] for p in report['parts']})
assert not missing, missing
extra_parts = sorted({p['id'][4:-2] for p in report['parts']} - set(HOME))
assert not extra_parts, extra_parts

lv = report['levels']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-23.1',
    'orientation': leg_man['orientation'], 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': classes(parts),
    'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': leg_man['licence'], 'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
write(f'models/{MID}/manifest.json', manifest)
write(f'models/{MID}/landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}, True)
write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': read('models/lower_limb/landmark_regions.json')['palette'], 'marks': {}}, True)
write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none (ligaments have no landmarks yet)', 'marks': {}}, True)


def layer_children(region):
    out = []
    for gid, vi, en, ls in TREE[region]:
        kids = ['lig.' + m for m in ls]
        if gid: out.append({'kind': 'group', 'id': gid, 'label': {'vi': vi[0].upper() + vi[1:], 'en': en[0].upper() + en[1:]}, 'children': kids})
        else: out.extend(kids)
    return out


labels = {n['id']: n['label'] for n in read('content/lower_limb/tree.json')['nodes']}
tree = {'version': 2, 'section': {'id': MID}, 'label': {'vi': 'Dây chằng chi dưới', 'en': 'Ligaments of the lower limb'},
        'nodes': [{'kind': 'region', 'id': 'l_' + r, 'label': labels[r], 'children': [{'kind': 'layer', 'layer': 'ligament', 'children': layer_children(r)}]}
                  for r in labels if r in TREE]}
C = f'content/{MID}/'
write(C + 'tree.json', tree)
write(C + 'cards.json', {'version': 1, 'cards': cards}, compact=True)
write(C + 'facts.json', {'version': 1, 'facts': facts})
write(C + 'tips.json', {'version': 1, 'about': 'memory tips two sources share (tools/ligaments/lig_info.py); "checked": the sources looked at where none was found',
                        'parts': tips_parts, 'checked': tips_checked})
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):  # (they come after: tools/soft_questions/build.py, which keeps the choices of the ones that are there)
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': 'Ligaments the lower limb data does not name (tools/ligaments/build_content.py).', 'entities': entities})
_rel = [{'id': f'r.l.{n}.{b}', 'type': 'attaches_to', 'a': 'lig.' + n, 'b': b, 'depth': 'core', 'fact': f'f.l.{n}.o'}
        for n, bones in list(ATTACH.items()) + list(_foot.ATTACH.items()) + list(_knee.ATTACH.items()) for b in bones]
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': "where the ligaments attach that the lower limb's own rows do not name (tools/ligaments/lig_info.py, foot_data.py, knee_data.py)", 'relations': _rel, 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': tree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': True})
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

packs = read('content/packs.json')
if not any(p['id'] == MID for p in packs['packs']):
    packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
    write('content/packs.json', packs)

for page in ('index.html', 'test.html'):
    p = os.path.join(ROOT, page)
    s = open(p, encoding='utf-8').read()
    m = re.search(r'var REG = (\{.*?\}); // registry', s)
    if not m: continue
    reg = json.loads(m.group(1))
    member = {'id': MID, 'status': 'member', 'group': 'limbs', 'layers': ['ligament'], 'pack': f'content/{MID}/pack.json',
              'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/ligaments_{{level}}.glb',
              'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': ['lower_limb']}
    regions = [r for r in reg['regions'] if r['id'] != MID]
    at = next(i for i, r in enumerate(regions) if r['id'] == 'lower_limb_muscles') + 1
    reg['regions'] = regions[:at] + [member] + regions[at:]
    s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(page, 'registry ok')
print('parts', len(parts), '| new names', len(entities), '| cards with text', sum(1 for c in cards if c['text']['core'] or c['text']['extra']))
