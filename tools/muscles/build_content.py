"""Leg muscles (phase H, soft tissue, 2026-12-17): everything the page needs besides the GLBs.

Writes
- models/lower_limb_muscles/manifest.json (the page's model list, from build_report.json of write_glb.mjs)
- models/lower_limb_muscles/landmarks.json, landmark_regions.json, typical_area_patches.json (empty: muscles
  have no landmarks yet; the combined view reads every member's files)
- content/lower_limb_muscles/{pack,tree,cards,facts,tips,questions,entities,relations}.json and
  content/lower_limb_muscles_spread.json: the member region "lower_limb_muscles" (not in the picker: no label)
- content/leg_muscles_view/tree.json: the view "Chi dưới + cơ" = the lower limb's tree with a Muscles layer
  in each region
- the two registry entries in index.html (run GT_NODE_MODULES=... node tools/muscles/build_ghost.mjs first) (on the PC: content/registry.json + tools/make_registry_block.py)

Card text = the lower limb's own attachment facts (all cross-checked, two or more sources) about that muscle;
nothing new is said. Names: the lower limb's checked muscle names; the few muscles the leg data does not name
get a Vietnamese name marked vi_draft (single source). Idempotent.   python3 tools/muscles/build_content.py
"""
import json, os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
MID, VIEW = 'lower_limb_muscles', 'leg_muscles_view'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        if compact:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        else:
            json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


# names the lower limb's data does not have (single source: vi_draft)
# group headings follow the Võ Trường Toản lecture's figure titles (Hình 5.5-5.15: 'Các cơ vùng đùi trước',
# 'Các cơ khu đùi trong', 'Cơ thắt lưng chậu', 'Các cơ khu cẳng chân trước/ngoài', 'vùng cẳng chân sau')
NEW = {
    'psoas_major': ('cơ thắt lưng lớn', 'psoas major'),
    'iliotibial_tract': ('dải chậu chày', 'iliotibial tract'),
    'calcaneal_tendon': ('gân gót', 'calcaneal tendon'),
    'lumbricals': ('các cơ giun', 'lumbricals'),
    'adductor_hallucis': ('cơ khép ngón chân cái', 'adductor hallucis'),
    'dorsal_interossei': ('các cơ gian cốt mu chân', 'dorsal interossei'),
    'plantar_interossei': ('các cơ gian cốt gan chân', 'plantar interossei'),
}
# the Z-Anatomy long head alone is this part (the short head is its own part)
RENAME = {'biceps_femoris': ('đầu dài cơ nhị đầu đùi', 'long head of biceps femoris')}

# the Parts tree: leg region -> [ (group id, vi, en, [muscles]) ]
TREE = {
    'hip': [
        ('m_gluteal', 'Các cơ vùng mông', 'Gluteal muscles',
         ['gluteus_maximus', 'gluteus_medius', 'gluteus_minimus', 'tensor_fasciae_latae', 'piriformis', 'superior_gemellus',
          'obturator_internus', 'inferior_gemellus', 'quadratus_femoris']),
        ('m_iliopsoas', 'Cơ thắt lưng chậu', 'Iliopsoas', ['psoas_major', 'iliacus']),
    ],
    'thigh': [
        ('m_thigh_ant', 'Các cơ vùng đùi trước', 'Muscles of the anterior thigh',
         ['sartorius', 'rectus_femoris', 'vastus_lateralis', 'vastus_intermedius', 'vastus_medialis']),
        ('m_thigh_med', 'Các cơ khu đùi trong', 'Muscles of the medial thigh',
         ['pectineus', 'adductor_longus', 'adductor_brevis', 'adductor_magnus', 'gracilis', 'obturator_externus']),
        ('m_thigh_post', 'Các cơ vùng đùi sau', 'Muscles of the posterior thigh',
         ['biceps_femoris', 'short_head_of_biceps_femoris', 'semitendinosus', 'semimembranosus']),
        (None, None, None, ['iliotibial_tract']),
    ],
    'leg': [
        ('m_leg_ant', 'Các cơ khu cẳng chân trước', 'Muscles of the anterior leg',
         ['tibialis_anterior', 'extensor_hallucis_longus', 'extensor_digitorum_longus', 'fibularis_tertius']),
        ('m_leg_lat', 'Các cơ khu cẳng chân ngoài', 'Muscles of the lateral leg', ['fibularis_longus', 'fibularis_brevis']),
        ('m_leg_post', 'Các cơ vùng cẳng chân sau', 'Muscles of the posterior leg',
         ['gastrocnemius', 'soleus', 'plantaris', 'calcaneal_tendon', 'popliteus', 'tibialis_posterior', 'flexor_digitorum_longus',
          'flexor_hallucis_longus']),
    ],
    'foot': [
        ('m_dorsum', 'Các cơ mu chân', 'Muscles of the dorsum of the foot', ['extensor_digitorum_brevis', 'extensor_hallucis_brevis']),
        ('m_sole', 'Các cơ gan chân', 'Muscles of the sole of the foot',
         ['abductor_hallucis', 'flexor_digitorum_brevis', 'abductor_digiti_minimi', 'quadratus_plantae', 'lumbricals',
          'flexor_hallucis_brevis', 'adductor_hallucis', 'flexor_digiti_minimi_brevis', 'plantar_interossei', 'dorsal_interossei']),
    ],
}
HOME = {m: region for region, groups in TREE.items() for g in groups for m in g[3]}
# coded colours: a few reds and browns, by compartment
CODED = ['#C0453B', '#A8433A', '#D0644E', '#B8524A', '#9E3B33', '#C95C55', '#B34A3F', '#D17060']

report = read(f'models/{MID}/build_report.json')
leg_man = read('models/lower_limb/manifest.json')
leg_ent = {e['id']: e for e in read('content/lower_limb/entities.json')['entities']}
leg_facts = read('content/lower_limb/facts.json')['facts']

parts, cards, entities, facts = [], [], [], []
from leg_info import INFO, SOURCES as INFO_SOURCES, TENDONS, TIPS, TIPS_SEARCHED
tips_parts, tips_checked = {}, {}
FIELDS = [('o', 'attachment', 'origin'), ('i', 'attachment', 'insertion'), ('a', 'function', None), ('n', 'innervation', None), ('b', 'blood_supply', None)]
LABEL = {'o': ('Nguyên ủy', 'Origin'), 'i': ('Bám tận', 'Insertion'), 'a': ('Động tác', 'Action'), 'n': ('Thần kinh', 'Nerve'), 'b': ('Mạch máu', 'Blood supply')}
_src = read('content/sources.json')
for sid, v in INFO_SOURCES.items():
    if v and sid not in {x['id'] for x in _src['sources']}:
        _src['sources'].append({'id': sid, 'title': v[0], 'publisher': v[1], 'url': v[2], 'licence': v[3] or 'not stated; read and cite only', 'use': 'cite', 'lang': 'en'})
open(os.path.join(ROOT, 'content/sources.json'), 'w', encoding='utf-8').write(json.dumps(_src, ensure_ascii=False) + ('\n' if open(os.path.join(ROOT, 'content/sources.json'), encoding='utf-8').read().endswith('\n') else ''))
known_sources, unknown_sources = {x['id'] for x in _src['sources']}, set()
order = [p['id'] for p in report['parts']]
for i, p in enumerate(report['parts']):
    pid = p['id']                       # muscle.<name>_r
    name = pid[len('muscle.'):-2]
    eid = 'muscle.' + name
    known = leg_ent.get(eid)
    if name in RENAME:
        vi, en = RENAME[name]
        draft = False
    elif known:
        vi, en, draft = known['names']['vi'], known['names']['en'], known.get('vi_status') != 'checked'
    else:
        vi, en = NEW[name]
        draft = True
        entities.append({'id': eid, 'layer': 'muscle', 'names': {'vi': vi, 'en': en}, 'vi_status': 'draft'})
    group = next(gi for gi, (r, gs) in enumerate(TREE.items()) for g in gs if name in g[3])
    parts.append({'id': pid, 'class': 'muscle', 'layer': 'muscle', 'side': 'R', 'en': en[0].upper() + en[1:], 'vi': vi[0].upper() + vi[1:],
                  'color': CODED[(group * 3 + i) % len(CODED)], 'material': 'muscle', 'source_object': ', '.join(p['source_objects']),
                  'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
    # the card: the attachment facts the lower limb holds about this muscle (origin first)
    obj = (known or {}).get('names', {}).get('en') if known else None
    rows = [f for f in leg_facts if f.get('kind') == 'attachment' and f['status'] == 'cross_checked' and obj and f['object']['en'] == obj]
    rows.sort(key=lambda f: (f['relation'] != 'origin', f['id']))
    core = [{'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]} for f in rows if f.get('depth') == 'core']
    extra = [{'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]} for f in rows if f.get('depth') != 'core']
    # the info block (tools/muscles/leg_info.py): origin, insertion, action, nerve, blood supply; the lower limb's own
    # attachment facts stay in the Relations tab (Chỗ bám) and lend their sources to the origin/insertion lines
    if name in INFO:
        core, extra = [], []
        for key, kind, rel in FIELDS:
            v = INFO[name].get(key)
            if not v:
                continue
            fid = f'f.m.{name}.{key}'
            if v[0] == 'differ':
                facts.append({'id': fid, 'about': eid, 'kind': kind, 'relation': rel, 'status': 'sources_differ', 'depth': 'core',
                              'text': {'en': v[1], 'vi': ''}, 'sources': [{'ref': r} for r in v[2]]})
                continue
            src = list(v[2])
            if rel in ('origin', 'insertion'):
                for f in rows:
                    if f['relation'] == rel:
                        src += [x['ref'] for x in f.get('sources', [])]
            src = list(dict.fromkeys(src))
            assert len(src) >= 2, (name, key, src)
            for r in src:
                if r not in known_sources:
                    unknown_sources.add(r)
            lab = ('Chức năng', 'Function') if key == 'a' and name in TENDONS else LABEL[key]
            text = {'vi': lab[0] + ': ' + v[1] + '.', 'en': lab[1] + ': ' + v[0] + '.'}
            facts.append({'id': fid, 'about': eid, 'kind': kind, 'relation': rel, 'object': {'vi': vi, 'en': en}, 'text': text,
                          'depth': 'core', 'status': 'cross_checked', 'sources': [{'ref': r} for r in src], 'neighbours': []})
            core.append({'vi': text['vi'], 'en': text['en'], 'facts_in_text': [fid]})
    card = {'id': eid, 'type': 'muscle', 'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': draft}, 'home': HOME[name],
            'also': [], 'text': {'core': core, 'extra': extra}}
    if name in TENDONS:
        card['subtype'] = 'tendon'
    # memory tips (tools/muscles/leg_info.py TIPS), or the sources looked at where none two sources share exists
    if TIPS.get(name):
        rows_t = []
        for n, (kind, otype, text, why, src, langs) in enumerate(TIPS[name], 1):
            for r in src:
                if r not in known_sources:
                    unknown_sources.add(r)
            rows_t.append({'id': f'{eid}.t{n}', 'subject': eid, 'kind': kind, 'rating': 'clean', 'langs': langs, 'text': text,
                           'refers_to': [f'f.m.{name}.a'], 'why': why,
                           'origin': {'type': otype, 'label': 'Nghĩa của tên' if otype == 'name-meaning' else 'Mẹo nhớ quốc tế',
                                      'sources': [{'ref': r} for r in src], 'wording_copied': False},
                           'checked': {'vi_reader': None, 'status': 'checked'}})
        tips_parts[eid] = {'names': {'vi': vi, 'vi_alt': [], 'en': en}, 'no_rule_line': False, 'tips': rows_t}
    else:
        tips_checked[eid] = TIPS_SEARCHED
    cards.append(card)

# the groups' own cards (opened from the Parts tree; a group card can play its members' action: js/motion_ui.js)
for region, groups in TREE.items():
    for gid, gvi, gen, members in groups:
        if not gid: continue  # (a muscle on its own in the tree: the iliotibial tract)
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': gvi, 'vi_alt': [], 'en': gen, 'vi_draft': False},
                      'home': region, 'also': [], 'text': {'core': [], 'extra': []}})

missing = sorted(set(HOME) - {p['id'][7:-2] for p in report['parts']})
assert not missing, missing

lv = report['levels']
bb = lv['full']['bbox']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-17.1',
    'orientation': leg_man['orientation'], 'bbox': bb,
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': {'muscle': {'en': 'Muscles', 'vi': 'Cơ'}},
    'parts': parts,
    'vertex_data': report.get('vertex_data'),
    'licence': leg_man['licence'],
    'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
write(f'models/{MID}/manifest.json', manifest)
write(f'models/{MID}/landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}, True)
write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': read('models/lower_limb/landmark_regions.json')['palette'], 'marks': {}}, True)
write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none (muscles have no landmarks yet)', 'marks': {}}, True)

# the member's own tree (the whole Muscles layer by region; the view below has its own)
def layer_children(region):
    out = []
    for gid, vi, en, ms in TREE[region]:
        kids = ['muscle.' + m for m in ms]
        if gid:
            out.append({'kind': 'group', 'id': gid, 'label': {'vi': vi, 'en': en}, 'children': kids})
        else:
            out.extend(kids)
    return out


leg_tree = read('content/lower_limb/tree.json')
labels = {n['id']: n['label'] for n in leg_tree['nodes']}
mtree = {'version': 2, 'section': {'id': MID}, 'label': {'vi': 'Cơ chi dưới', 'en': 'Muscles of the lower limb'},
         'nodes': [{'kind': 'region', 'id': 'm_' + r, 'label': labels[r], 'children': [{'kind': 'layer', 'layer': 'muscle', 'children': layer_children(r)}]}
                   for r in TREE]}
C = f'content/{MID}/'
write(C + 'tree.json', mtree)
write(C + 'cards.json', {'version': 1, 'cards': cards})
assert not unknown_sources, sorted(unknown_sources)
write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
write(C + 'tips.json', {'version': 1, 'about': 'memory tips two sources share (tools/muscles/leg_info.py); "checked": the sources looked at where none was found (none are made up)',
                        'parts': tips_parts, 'checked': tips_checked})
write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': 'Muscles the lower limb data does not name (tools/muscles/build_content.py).', 'entities': entities})
# (the origins, insertions and nerves of this file are completed by tools/relations/muscles.py: run it after this tool,
# then names.py, across.mjs and tools/soft_questions/build.py; see tools/relations/README.md)
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'origins, insertions and nerves of the muscles that no bone or nerve pack says (table: tools/relations/muscle_ends.py, written by muscles.py)', 'relations': [], 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': mtree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': True})
# the spread: the four heads of the quadriceps move as one piece (they interlock; apart, the vastus medialis
# was left inside the adductor magnus with the vastus intermedius selected, seen from the front)
QUAD = ['muscle.rectus_femoris_r', 'muscle.vastus_lateralis_r', 'muscle.vastus_medialis_r', 'muscle.vastus_intermedius_r']
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [QUAD], 'rules': {}})

# the view: the leg's tree, each region with its Muscles layer after its Bones layer
vtree = json.loads(json.dumps(leg_tree))
vtree['section'] = {'id': VIEW}
vtree['label'] = {'vi': 'Chi dưới + cơ', 'en': 'Lower limb + muscles'}
for n in vtree['nodes']:
    if n['id'] in TREE:
        n['children'].append({'kind': 'layer', 'layer': 'muscle', 'children': layer_children(n['id'])})
write(f'content/{VIEW}/tree.json', vtree)

# packs list (the content check tools read it)
packs = read('content/packs.json')
if not any(p['id'] == MID for p in packs['packs']):
    packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
    write('content/packs.json', packs)

# registry block in index.html
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'var REG = (\{.*?\}); // registry', s)
reg = json.loads(m.group(1))
legr = next(r for r in reg['regions'] if r['id'] == 'lower_limb')
member = {'id': MID, 'status': 'member', 'group': 'limbs', 'layers': ['muscle'], 'pack': f'content/{MID}/pack.json',
          'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/muscles_{{level}}.glb',
          'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True,
          # (the region and layer picker, js/mix.js: the leg's layer of muscles, and their actions)
          'layer_of': ['lower_limb'], 'motions': f'content/{MID}/motions.json'}
view = {'id': VIEW, 'status': 'ready', 'label': vtree['label'], 'vi_draft': True, 'group': 'limbs',
        'members': ['lower_limb', MID], 'tree': f'content/{VIEW}/tree.json', 'layers': ['bone', 'muscle'],
        'ghost_model': {'file': f'models/{VIEW}/{VIEW}_ghost.glb', 'triangles': leg_man['ghost'].get('triangles'), 'bytes': os.path.getsize(os.path.join(ROOT, f'models/{VIEW}/{VIEW}_ghost.glb'))},
        'motions': f'content/{MID}/motions.json',  # the muscles' actions on their cards (js/motion_ui.js)
        'features': ['landmarks', 'review'], 'cases': ['landmarks', 'relations', 'review'],
        'view': {**legr['view'], 'framingCases': ['femur_r', 'muscle.gastrocnemius_r', 'muscle.sartorius_r']},
        'review': {'skip_kinds': list(legr['review']['skip_kinds']), 'skip_ids': list(legr['review']['skip_ids'])}}
regions = [r for r in reg['regions'] if r['id'] not in (MID, VIEW)]
at = next(i for i, r in enumerate(regions) if r['id'] == 'leg_pelvis_view') + 1
reg['regions'] = regions[:at] + [view, member] + regions[at:]
s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
open(p, 'w', encoding='utf-8').write(s)
print('parts', len(parts), '| new names', len(entities), '| cards with text', sum(1 for c in cards if c['text']['core'] or c['text']['extra']),
      '| registry', [r['id'] for r in reg['regions']])
