"""Arm muscles (soft tissue, 2026-12-18): everything the page needs besides the GLBs.
Same output format as tools/muscles/build_content.py (the leg's), for the member region "upper_limb_muscles"
(layer_of upper_limb; the region and layer picker, js/mix.js, joins it to the arm's bones).

Writes
- models/upper_limb_muscles/manifest.json (from build_report.json of tools/muscles/write_glb.mjs)
- models/upper_limb_muscles/landmarks.json, landmark_regions.json, typical_area_patches.json (kept if the muscle
  landmark tool has filled them; else empty)
- content/upper_limb_muscles/{pack,tree,cards,facts,tips,questions,entities,relations}.json (questions kept if
  the question tool has filled them), content/upper_limb_muscles_spread.json
- content/upper_limb_muscles/motions.json: each muscle's action as motion ids of content/joints.json (the joints
  thread's file; read from JOINTS=path while it is not on main), with those joints and motions copied in the
  format js/muscle_motion.js reads
- content/sources.json: the sources tools/arm_muscles/data.py cites; content/packs.json; the registry entry in
  index.html
Idempotent.   python3 tools/arm_muscles/build_content.py
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from data import TREE, NAMES, ATTACH, ACTIONS, SRC, SOURCES, SUBPARTS  # noqa: E402
from supply import SRC2, SOURCES2, _N, NERVE, NERVE_SRC, _A, BLOOD, TIPS, SEARCHED  # noqa: E402
SRC = {**SRC, **SRC2}
SOURCES = SOURCES + SOURCES2

MID, BONES, VIEW = 'upper_limb_muscles', 'upper_limb', 'arm_muscles_view'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, **({'separators': (',', ':')} if compact else {'indent': 1}))
        f.write('\n')


def cap(s):
    return s[0].upper() + s[1:]


report = read(f'models/{MID}/build_report.json')
arm_man = read(f'models/{BONES}/manifest.json')
arm_ent = {e['id']: e for e in read(f'content/{BONES}/entities.json')['entities']}
arm_facts = read(f'content/{BONES}/facts.json')['facts']
HOME = {m: region for region, groups in TREE.items() for g in groups for m in g[3]}
order = [p['id'][len('muscle.'):-2] for p in report['parts']]
assert sorted(order) == sorted(HOME), set(order) ^ set(HOME)

# --- facts: the new attachment rows (a row without text adds a bone to the fact above it) and the actions
facts, rel_rows, n = [], [], {}
last = None
for m, relation, bone, en, vi, src, depth in ATTACH:
    if en is None:
        assert last and last['object']['key'] == m
        if bone: rel_rows.append((m, relation, bone, last['id'], depth))
        continue
    n[m] = n.get(m, 0) + 1
    fid = f'f.{MID}.{m}.{relation}.{n[m]}'
    last = {'id': fid, 'about': 'muscle.' + m, 'kind': 'attachment', 'relation': relation,
            'object': {'key': m, 'vi': NAMES[m][0], 'en': NAMES[m][2]}, 'text': {'vi': vi, 'en': en}, 'depth': depth,
            'status': 'cross_checked', 'sources': [{'ref': SRC[s]} for s in src], 'neighbours': []}
    facts.append(last)
    if bone: rel_rows.append((m, relation, bone, fid, depth))
for f in facts:
    f['object'].pop('key')
    f['bones'] = [b for _, _, b, fid, _ in rel_rows if fid == f['id']]  # (the bone places: card ids)
for m, motions, en, vi, src in ACTIONS:
    facts.append({'id': f'f.{MID}.{m}.action', 'about': 'muscle.' + m, 'kind': 'function', 'object': {'vi': NAMES[m][0], 'en': NAMES[m][2]},
                  'text': {'vi': vi, 'en': en}, 'depth': 'core', 'status': 'cross_checked', 'sources': [{'ref': SRC[s]} for s in src],
                  'motions': motions, 'neighbours': []})

# --- nerve and blood supply (tools/arm_muscles/supply.py)
arm_ent0 = {e['id']: e for e in read(f'content/{BONES}/entities.json')['entities']}
def mname(m):
    k = arm_ent0.get('muscle.' + m)
    return (k['names']['vi'], k['names']['en']) if k else (NAMES[m][0], NAMES[m][2])
PLURAL = {'lumbricals_hand', 'palmar_interossei', 'dorsal_interossei_hand'}
for m in HOME:
    vi, en = mname(m)
    ne, nv = _N[NERVE[m]]
    be, bv = _A[BLOOD[m][0]]
    verb = 'are' if m in PLURAL else 'is'
    subj = {'lumbricals_hand': 'The lumbricals', 'palmar_interossei': 'The palmar interossei', 'dorsal_interossei_hand': 'The dorsal interossei'}.get(m, cap(en))
    facts.append({'id': f'f.{MID}.{m}.nerve', 'about': 'muscle.' + m, 'kind': 'innervation', 'object': {'vi': vi, 'en': en},
                  'text': {'vi': f'{cap(vi)} do {nv} chi phối.', 'en': f'{subj} {verb} supplied by {ne}.'}, 'depth': 'core',
                  'status': 'cross_checked', 'sources': [{'ref': SRC[s]} for s in NERVE_SRC], 'neighbours': []})
    facts.append({'id': f'f.{MID}.{m}.blood', 'about': 'muscle.' + m, 'kind': 'blood_supply', 'object': {'vi': vi, 'en': en},
                  'text': {'vi': f'{cap(vi)} do {bv} cấp máu.', 'en': f'{subj} {"receive their" if m in PLURAL else "receives its"} blood supply from {be}.'}, 'depth': 'extra',
                  'status': 'cross_checked', 'sources': [{'ref': SRC[s]} for s in BLOOD[m][1]], 'neighbours': []})
# the arm's own checked attachment rows about these muscles become this layer's facts too (same text and sources)
for f in arm_facts:
    if f.get('kind') == 'attachment' and f['status'] == 'cross_checked':
        key = next((m for m in HOME if mname(m)[1] == f['object']['en'] or NAMES[m][2] == f['object']['en']), None)
        if key:
            facts.append({**f, 'id': f'f.{MID}.{key}.from.{f["id"][2:]}', 'about': 'muscle.' + key, 'bones': [f['about']], 'copied_from': f['id']})

# --- parts, entities, cards
CODED = ['#C0453B', '#A8433A', '#D0644E', '#B8524A', '#9E3B33', '#C95C55', '#B34A3F', '#D17060']
parts, cards, entities = [], [], []
by_obj = {}
for f in arm_facts:
    if f.get('kind') == 'attachment' and f['status'] == 'cross_checked':
        by_obj.setdefault(f['object']['en'], []).append(f)
gi = {m: i for i, m in enumerate(m for groups in TREE.values() for g in groups for m in g[3])}
for i, p in enumerate(report['parts']):
    key = p['id'][len('muscle.'):-2]
    eid = 'muscle.' + key
    vi, alt, en = NAMES[key]
    known = arm_ent.get(eid)
    if known:  # the arm's own (checked) name wins
        vi, en = known['names']['vi'], known['names']['en']
    else:
        entities.append({'id': eid, 'layer': 'muscle', 'names': {'vi': vi, 'en': en}, 'vi_status': 'checked'})
    parts.append({'id': p['id'], 'class': 'muscle', 'layer': 'muscle', 'side': 'R', 'en': cap(en), 'vi': cap(vi),
                  'color': CODED[(gi[key] * 3 + i) % len(CODED)], 'material': 'muscle', 'source_object': ', '.join(p['source_objects']),
                  'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
    rows = [f for f in facts if f['about'] == eid]
    rows.sort(key=lambda f: ({'function': 0, 'origin': 1, 'attachment': 2, 'insertion': 3, 'innervation': 4, 'blood_supply': 5}
                             .get(f.get('relation') if f['kind'] == 'attachment' else f['kind'], 6), 'copied_from' not in f))
    item = lambda f: {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}
    cards.append({'id': eid, 'type': 'muscle', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': False}, 'home': HOME[key],
                  'also': [], 'text': {'core': [item(f) for f in rows if f.get('depth') == 'core'],
                                       'extra': [item(f) for f in rows if f.get('depth') != 'core']}})
for region, groups in TREE.items():
    for gid, gvi, gen, members in groups:
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': gvi, 'vi_alt': [], 'en': gen, 'vi_draft': False},
                      'home': region, 'also': [], 'text': {'core': [], 'extra': []}})

# --- relations: muscle -> bone place (the muscle card's "Chỗ bám"; the bone's card lists the muscle)
relations = []
for m, relation, bone, fid, depth in rel_rows:
    relations.append({'id': f'r.muscle.{m}.{relation}.{bone}', 'type': relation, 'a': 'muscle.' + m, 'b': bone, 'depth': depth, 'fact': fid})
seen = {r['id'] for r in relations}
assert len(seen) == len(relations), 'duplicate relation ids'

# --- manifest + (empty unless filled) landmark files
lv = report['levels']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-18.1',
    'orientation': arm_man['orientation'], 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': {'muscle': {'en': 'Muscles', 'vi': 'Cơ'}},
    'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': arm_man['licence'], 'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
lm_path = os.path.join(ROOT, f'models/{MID}/landmarks.json')
if os.path.exists(lm_path) and read(f'models/{MID}/landmarks.json').get('landmarks'):
    manifest['landmarks']['count'] = len(read(f'models/{MID}/landmarks.json')['landmarks'])
else:
    write(f'models/{MID}/landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}, True)
    write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': read(f'models/{BONES}/landmark_regions.json')['palette'], 'marks': {}}, True)
    write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none yet', 'marks': {}}, True)
write(f'models/{MID}/manifest.json', manifest)

# --- tree: the Muscles layer by arm region (the same region ids as the bones' tree)
arm_tree = read(f'content/{BONES}/tree.json')
labels = {nd['id']: nd['label'] for nd in arm_tree['nodes']}
layer = lambda r: [{'kind': 'group', 'id': gid, 'label': {'vi': vi, 'en': en}, 'children': ['muscle.' + m for m in ms]} for gid, vi, en, ms in TREE[r]]
mtree = {'version': 2, 'section': {'id': MID}, 'label': {'vi': 'Cơ chi trên', 'en': 'Muscles of the upper limb'},
         'nodes': [{'kind': 'region', 'id': 'm_' + r, 'label': labels[r], 'children': [{'kind': 'layer', 'layer': 'muscle', 'children': layer(r)}]} for r in TREE]}
C = f'content/{MID}/'
write(C + 'tree.json', mtree)
write(C + 'cards.json', {'version': 1, 'cards': cards})
write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
sub = {}
for m, sid, en, vi, obj in SUBPARTS:
    sub.setdefault(f'muscle.{m}_r', []).append({'id': sid, 'en': en, 'vi': vi, 'source_object': obj})
write(C + 'subparts.json', sub)
tparts = {}
for tid, ms, en, vi, why_en, why_vi, src in TIPS:
    # the English mnemonic (English page) and the same mnemonic quoted and explained in Vietnamese (Vietnamese page)
    refs = [{'ref': SRC[s]} for s in src]
    tip = {'id': f'{MID}.{tid}', 'subject': 'muscle.' + ms[0], 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
           'origin': {'type': 'circulating-en', 'label': 'International mnemonic', 'sources': refs, 'wording_copied': True},
           'text': {'en': en}, 'why': {'en': why_en}, 'refers_to': ['muscle.' + m for m in ms],
           'checked': {'vi_reader': None, 'status': 'checked'}}
    tip_vi = {'id': f'{MID}.{tid}.vi', 'subject': 'muscle.' + ms[0], 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
              'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tip['id'], 'sources': refs, 'wording_copied': False},
              'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': ['muscle.' + m for m in ms],
              'checked': {'vi_reader': None, 'status': 'checked'}}
    for m in ms:
        mv, me = mname(m)
        tparts.setdefault('muscle.' + m, {'names': {'vi': mv, 'vi_alt': [], 'en': me}, 'no_rule_line': False, 'tips': []})['tips'] += [tip, tip_vi]
write(C + 'tips.json', {'version': 1, 'about': 'Real memory tips only: each a mnemonic found on two sources (tools/arm_muscles/supply.py). '
                        '"checked" lists, for the muscles with no real tip, the sources searched.',
                        'parts': tparts, 'checked': {'muscle.' + m: SEARCHED for m in order if 'muscle.' + m not in tparts}})
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')) or not read(C + 'questions.json').get('questions'):
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': 'Arm muscles the upper limb data does not name (tools/arm_muscles).', 'entities': entities})
# (the origins, insertions and nerves of this file are completed by tools/relations/muscles.py: run it after this tool,
# then names.py, across.mjs and tools/soft_questions/build.py; see tools/relations/README.md)
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'origins, insertions and nerves of the muscles that no bone or nerve pack says (table: tools/relations/muscle_ends.py, written by muscles.py)', 'relations': relations, 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': mtree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': False})
# the view "Chi trên + cơ": the arm's own tree, each region with its Muscles layer after its Bones layer. The
# region and layer picker (js/mix.js) opens it for "upper limb + bones + muscles"; notes leaving a muscle page open it.
vtree = json.loads(json.dumps(arm_tree))
vtree['section'] = {'id': VIEW}
vtree['label'] = {'vi': 'Chi trên + cơ', 'en': 'Upper limb + muscles'}
for nd in vtree['nodes']:
    if nd['id'] in TREE:
        nd['children'].append({'kind': 'layer', 'layer': 'muscle', 'children': layer(nd['id'])})
write(f'content/{VIEW}/tree.json', vtree)
# spread: the three heads of the triceps and the two of the biceps are one part each already; nothing interlocks
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

# --- motions (content/joints.json of the joints thread)
jpath = os.environ.get('JOINTS') or os.path.join(ROOT, 'content/joints.json')
J = json.load(open(jpath, encoding='utf-8'))


def expand(i):
    return J['sets'][i]['motions'] if i in J['sets'] else [i]


mus, used = {}, set()
for m, ids, *_ in ACTIONS:
    lst = [x for i in ids for x in expand(i)]
    for x in lst: assert x in J['motions'], (m, x)
    mus[f'muscle.{m}_r'] = lst
    used.update(lst)
motions, joints = {}, {}
for mid in sorted(used):
    mo = dict(J['motions'][mid])
    jt = J['joints'][mo['joint']]
    mo.setdefault('moving', jt.get('moving'))
    for k in ('range', 'frame'):
        mo.pop(k, None)
    motions[mid] = mo
    # opposite motions too (the stretched muscles are found by them)
    joints[mo['joint']] = {k: jt[k] for k in ('pivot', 'axis', 'along', 'band', 'order') if k in jt}
for mid in list(motions):
    op = motions[mid].get('opposite')
    if op and op not in motions and op in J['motions']:
        mo = dict(J['motions'][op]); mo.setdefault('moving', J['joints'][mo['joint']].get('moving'))
        for k in ('range', 'frame'): mo.pop(k, None)
        motions[op] = mo
groups = {gid: ['muscle.' + x + '_r' for x in ms] for gs in TREE.values() for gid, _, _, ms in gs}
# (2026-12-18, the person: the card's Play row says what the muscle moves) the action sentence without the muscle's
# own name in front ("Cơ ngực lớn khép cánh tay..." -> "khép cánh tay..."), not every joint's movement
def _short(text, name):
    t = text.strip().rstrip('.')
    if name and t.lower().startswith(name.lower()): t = t[len(name):].lstrip(' ,:')
    return t[:1].lower() + t[1:]
labels = {}
for m, ids, en, vi, *_ in ACTIONS:
    labels[f'muscle.{m}_r'] = {'vi': _short(vi, NAMES[m][0]), 'en': _short(en, NAMES[m][2])}
write(C + 'motions.json', {'version': 2, 'about': 'joints and main actions for the muscle motion (js/muscle_motion.js); written by tools/arm_muscles/build_content.py from content/joints.json',
                           'joints': joints, 'motions': motions, 'muscles': mus, 'groups': groups, 'labels': labels})

# --- content/index.json (built by the PC's merge_content.py; the cloud adds its own entities the same way, so the
# Latin names tool and the search know them). in3d stays False like the arm's own muscle entries: the member region
# is not a picker region of its own.
idx = read('content/index.json')
for e in entities:
    idx['entities'][e['id']] = {'pack': MID, 'layer': 'muscle', 'vi': e['names']['vi'], 'en': e['names']['en'], 'in3d': False}
for k in [k for k, v in idx['entities'].items() if v.get('pack') == MID and k not in {e['id'] for e in entities}]:
    del idx['entities'][k]
open(os.path.join(ROOT, 'content/index.json'), 'w', encoding='utf-8').write(json.dumps(idx, ensure_ascii=False))  # (one line, as merge_content.py writes it)

# --- sources, packs, registry
src = read('content/sources.json')
have = {s['id'] for s in src['sources']}
add = [s for s in SOURCES if s['id'] not in have]
if add:
    src['sources'] = sorted(src['sources'] + add, key=lambda s: s['id'])
    write('content/sources.json', src)
packs = read('content/packs.json')
if not any(p['id'] == MID for p in packs['packs']):
    packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
    write('content/packs.json', packs)
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
mm = re.search(r'var REG = (\{.*?\}); // registry', s)
reg = json.loads(mm.group(1))
member = {'id': MID, 'status': 'member', 'group': 'limbs', 'layers': ['muscle'], 'pack': f'content/{MID}/pack.json',
          'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/muscles_{{level}}.glb',
          'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True,
          'layer_of': [BONES], 'motions': f'content/{MID}/motions.json',
          # (2026-12-19) the shoulder-girdle muscles turn the clavicle on the manubrium: the ribcage comes along
          # (js/mix.js, js/sections.js), or the whole arm moved as one block
          'bones_with': ['thorax']}
if os.path.exists(os.path.join(ROOT, f'models/{MID}/baked_lines.json')): member['baked_lines'] = True  # (tools/baked_lines/bake.py)
armr = next(r for r in reg['regions'] if r['id'] == BONES)
view = {'id': VIEW, 'status': 'ready', 'label': vtree['label'], 'vi_draft': False, 'group': 'limbs',
        'members': [BONES, MID], 'tree': f'content/{VIEW}/tree.json', 'layers': ['bone', 'muscle'],
        'ghost_model': {'file': f'models/{BONES}/{BONES}_ghost.glb', 'bytes': os.path.getsize(os.path.join(ROOT, f'models/{BONES}/{BONES}_ghost.glb'))},
        'motions': f'content/{MID}/motions.json', 'features': ['landmarks', 'review'], 'cases': ['landmarks', 'relations', 'review'],
        'view': {**armr['view'], 'framingCases': ['humerus_r', 'muscle.biceps_brachii_r', 'muscle.deltoid_r']},
        'review': {'skip_kinds': list(armr['review']['skip_kinds']), 'skip_ids': list(armr['review']['skip_ids'])}}
regions = [r for r in reg['regions'] if r['id'] not in (MID, VIEW)]
at = next(i for i, r in enumerate(regions) if r['id'] == BONES) + 1
reg['regions'] = regions[:at] + [view, member] + regions[at:]
s = s[:mm.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mm.end(1):]
open(p, 'w', encoding='utf-8').write(s)
print('parts', len(parts), '| new entities', len(entities), '| facts', len(facts), '| relations', len(relations),
      '| motions', len(motions), '| muscles with motion', len(mus))
