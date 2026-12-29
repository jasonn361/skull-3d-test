"""Trunk muscles (phase H, thread "Add trunk muscles", 2026-12-18): everything the page needs besides the GLBs
(built by REGION=trunk sh tools/muscles/run_all.sh, part list tools/muscles/regions/trunk_muscle.py).

Writes
- models/trunk_muscles/manifest.json (+ empty landmarks.json, landmark_regions.json, typical_area_patches.json
  until the shared muscle landmark builder fills them)
- content/trunk_muscles/{pack,tree,cards,facts,tips,questions,entities,relations}.json and
  content/trunk_muscles_spread.json: the member region "trunk_muscles", the Muscles layer of the spine,
  thorax and pelvis (layer_of: the region and layer picker, js/mix.js)
- new source entries in content/sources.json, the packs list, and the registry entry in index.html/test.html

Names, grouping and facts: tools/trunk_muscles/data.py (every fact cross-checked by two sources or more).
Both sides are real parts (muscle.<name>_r / _l) sharing one card (muscle.<name>); the diaphragm, linea alba and
external anal sphincter are single midline parts. Idempotent.   python3 tools/trunk_muscles/build_content.py

The groups of the lists are set after this by tools/textbook_groups/apply.py (the textbook's, since 2026-12-28): run it next.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from data import TREE, NAMES, SUBPARTS, F, SOURCES  # noqa: E402
MID = 'trunk_muscles'
BASES = ['vertebral_column', 'thorax', 'pelvis']


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        if compact: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        else: json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def cap(s):
    return s[0].upper() + s[1:]


def walk(groups):
    """(group id or None, vi, en, members, parent group id) for every group and subgroup, in order"""
    for g in groups:
        gid, vi, en, ms = g
        if ms and isinstance(ms[0], tuple):
            yield gid, vi, en, [], None
            for sg in ms: yield sg[0], sg[1], sg[2], sg[3], gid
        else:
            yield gid, vi, en, ms, None


report = read(f'models/{MID}/build_report.json')
thx = read('models/thorax/manifest.json')
HOME = {}       # muscle name -> tree region id
GROUP = {}      # muscle name -> innermost group id
for rid, rvi, ren, groups in TREE:
    for gid, vi, en, ms, parent in walk(groups):
        for m in ms: HOME[m] = rid; GROUP[m] = gid or rid
assert set(HOME) == set(NAMES), sorted(set(HOME) ^ set(NAMES))
assert set(F) == set(NAMES), sorted(set(F) ^ set(NAMES))

# known entity names in the bone packs (the bone facts already name some of these muscles)
known = {}
for b in ('lower_limb', 'upper_limb', 'vertebral_column', 'thorax', 'pelvis', 'skull'):
    try: ents = read(f'content/{b}/entities.json')['entities']
    except FileNotFoundError: continue
    for e in ents:
        if e['id'].startswith('muscle.') and e.get('names'): known[e['id']] = e

CODED = {'t_back': ['#B8473D', '#A23C33', '#C85A4C', '#9A3A30', '#C0544A'], 't_thorax': ['#B0503F', '#C46552', '#9E4436'],
         't_abdomen': ['#C24A42', '#AE3F37', '#D06253', '#B8574A'], 't_pelvic_floor': ['#A8433A', '#C0574C']}
parts = []
for i, p in enumerate(report['parts']):
    pid = p['id']
    m = re.match(r'muscle\.(.+?)(_r|_l)?$', pid)
    name, suf = m.group(1), m.group(2)
    vi, alt, en, checked, kind = NAMES[name]
    side = {'_r': 'R', '_l': 'L', None: None}[suf]
    sv = {'R': ' (phải)', 'L': ' (trái)', None: ''}[side]
    se = {'R': ' (right)', 'L': ' (left)', None: ''}[side]
    pal = CODED[HOME[name]]
    parts.append({'id': pid, 'class': 'muscle', 'layer': 'muscle', **({'side': side} if side else {}),
                  'en': cap(en) + se, 'vi': cap(vi) + sv, 'color': pal[sorted(NAMES).index(name) % len(pal)], 'material': 'muscle',
                  'source_object': ', '.join(p['source_objects']), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})

# facts (kind attachment for origin/insertion/course, function for actions, innervation for nerves)
KIND = {'origin': 'attachment', 'insertion': 'attachment', 'course': 'attachment', 'action': 'function', 'nerve': 'innervation', 'blood': 'blood_supply'}
facts, cards, entities = [], [], []
for name in NAMES:
    vi, alt, en, checked, kind = NAMES[name]
    eid = 'muscle.' + name
    rows = []
    for rel, about, tvi, ten, srcs in F[name]:
        assert len(srcs) >= 2, (name, rel)
        fid = f'f.{name}.{rel}'
        facts.append({'id': fid, 'about': eid, 'kind': KIND[rel], 'relation': rel, 'object': {'vi': vi, 'en': en},
                      'bones': about, 'text': {'vi': tvi, 'en': ten}, 'depth': 'core' if rel in ('origin', 'insertion', 'course', 'action') else 'extra',
                      'status': 'cross_checked', 'sources': [{'ref': s} for s in srcs], 'neighbours': []})
        rows.append({'vi': tvi, 'en': ten, 'facts_in_text': [fid]})
    core = [r for r, f in zip(rows, F[name]) if f[0] in ('origin', 'insertion', 'course', 'action')]
    extra = [r for r, f in zip(rows, F[name]) if f[0] not in ('origin', 'insertion', 'course', 'action')]
    cards.append({'id': eid, 'type': 'aponeurosis' if kind == 'aponeurosis' else 'muscle', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': not checked},
                  'home': HOME[name], 'also': [], 'text': {'core': core, 'extra': extra}})
    # every muscle here (also those a bone pack names: in a view without that pack it would read as a bone)
    entities.append({'id': eid, 'layer': 'muscle', 'names': {'vi': vi, **({'vi_alt': alt} if alt else {}), 'en': en},
                     'vi_status': 'checked' if checked else 'draft', **({'kind': 'aponeurosis'} if kind == 'aponeurosis' else {})})

for rid, rvi, ren, groups in TREE:
    for gid, gvi, gen, ms, parent in walk(groups):
        if not gid: continue
        entities.append({'id': gid, 'layer': 'muscle', 'card': True, 'members': (['muscle.' + m for m in ms] if ms else
                         [sg[0] for g in groups if g[0] == gid for sg in g[3]])})
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': cap(gvi), 'vi_alt': [], 'en': cap(gen), 'vi_draft': gid == 'm_segmental'},
                      'home': rid, 'also': [], 'text': {'core': [], 'extra': []}})

# relations: muscle -> the bones it is attached to (group "attachments", shown as Chỗ bám on the card)
import glob
existing = set()
for f in glob.glob(os.path.join(ROOT, 'content/*/relations.json')):
    if os.path.basename(os.path.dirname(f)) == MID: continue
    for r in json.load(open(f, encoding='utf-8'))['relations']: existing.add((r.get('a'), r.get('b'), r.get('type')))
# a bone place on a relation row is a card id (one card stands for e.g. every thoracic spinous process); the
# exact landmark ids stay in the facts' "bones" (for painting the attachment on the right vertebra/rib), and
# tools/relations/muscles.py puts the exact vertebrae and ribs in the place of the rows made here
ALLCARDS = {}
for f in glob.glob(os.path.join(ROOT, 'content/*/cards.json')):
    if os.path.basename(os.path.dirname(f)) == MID: continue
    for c in json.load(open(f, encoding='utf-8'))['cards']:
        if c.get('names'): ALLCARDS.setdefault(c['id'], c)
for f in glob.glob(os.path.join(ROOT, 'content/*/entities.json')):
    if os.path.basename(os.path.dirname(f)) == MID: continue
    for c in json.load(open(f, encoding='utf-8'))['entities']:
        if c.get('names') and c.get('layer') == 'bone': ALLCARDS.setdefault(c['id'], c)
REP = {'c': 'vertebra_c4', 't': 'vertebra_t8', 'l': 'vertebra_l3'}


def card_of(b):
    b = re.sub(r'_(r|l)(?=\.|$)', '', b)
    if b in ALLCARDS: return b
    m = re.match(r'vertebra_([ctl])\d+(\..+)?$', b)
    if m:
        for c in (REP[m.group(1)] + (m.group(2) or ''),):
            if c in ALLCARDS: return c
    m = re.match(r'rib_\d+(\..+)$', b)
    if m and 'rib_6' + m.group(1) in ALLCARDS: return 'rib_6' + m.group(1)
    raise KeyError(b)


TYPE = {'origin': 'origin', 'insertion': 'insertion', 'course': 'attaches_to'}
relations = []
for name in NAMES:
    for rel, about, *_ in F[name]:
        if rel not in TYPE: continue
        for b in dict.fromkeys(card_of(x) for x in about):
            key = ('muscle.' + name, b, TYPE[rel])
            if key in existing: continue     # (a bone pack already holds this row)
            existing.add(key)
            relations.append({'id': f'r.muscle.{name}.{TYPE[rel]}.{b}', 'type': TYPE[rel], 'a': key[0], 'b': b, 'depth': 'core', 'fact': f'f.{name}.{rel}'})

for b in sorted({r['b'] for r in relations}):
    c = ALLCARDS[b]
    entities.append({'id': b, 'layer': 'bone', 'external': True, 'names': {'vi': c['names']['vi'], 'en': c['names']['en']}, 'vi_status': 'checked'})

lv = report['levels']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-18.1',
    'orientation': thx['orientation'], 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': {'muscle': {'en': 'Muscles', 'vi': 'Cơ'}},
    'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': thx['licence'], 'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
write(f'models/{MID}/manifest.json', manifest)
# (the shared muscle landmark builder fills these; written here only when missing)
for fn, data in (('landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}),
                 ('landmark_regions.json', {'version': 1, 'section': MID, 'palette': read('models/thorax/landmark_regions.json')['palette'], 'marks': {}}),
                 ('typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none yet', 'marks': {}})):
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/{fn}')): write(f'models/{MID}/{fn}', data, True)


def children(ms):
    out = []
    for m in ms:
        out += ['muscle.' + m + s for s in (('_r', '_l') if any(p['id'] == f'muscle.{m}_r' for p in parts) else ('',))]
    return out


def layer_children(groups):
    out = []
    for g in groups:
        gid, vi, en, ms = g
        if ms and isinstance(ms[0], tuple):
            out.append({'kind': 'group', 'id': gid, 'label': {'vi': cap(vi), 'en': cap(en)},
                        'children': [{'kind': 'group', 'id': s[0], 'label': {'vi': cap(s[1]), 'en': cap(s[2])}, 'children': children(s[3])} for s in ms]})
        elif gid:
            out.append({'kind': 'group', 'id': gid, 'label': {'vi': cap(vi), 'en': cap(en)}, 'children': children(ms)})
        else:
            out.extend(children(ms))
    return out


tree = {'version': 2, 'section': {'id': MID}, 'label': {'vi': 'Cơ thân mình', 'en': 'Muscles of the trunk'},
        'nodes': [{'kind': 'region', 'id': rid, 'label': {'vi': rvi, 'en': ren}, 'children': [{'kind': 'layer', 'layer': 'muscle', 'children': layer_children(groups)}]}
                  for rid, rvi, ren, groups in TREE]}
C = f'content/{MID}/'
write(C + 'tree.json', tree)
write(C + 'cards.json', {'version': 1, 'cards': cards})
write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
import tips as T  # noqa: E402
_tipped = {}
for eid, ts in T.TIPS.items():
    vi, alt, en = NAMES[eid.split('.', 1)[1]][:3]
    _tipped[eid] = {'names': {'vi': vi, 'vi_alt': alt, 'en': en}, 'no_rule_line': False, 'tips': ts}
assert not set(T.CHECKED) & set(T.TIPS)
assert set(T.CHECKED) | set(T.TIPS) >= {'muscle.' + n for n, v in NAMES.items() if v[4] == 'muscle'}, 'every muscle needs tips or a searched list'
SOURCES.update(T.SOURCES)
write(C + 'tips.json', {'version': 1, 'about': 'Trunk muscle memory tips (tools/trunk_muscles/tips.py): real circulating mnemonics only, two sources each; "checked" lists the sources searched for the muscles with none.',
                        'parts': _tipped, 'checked': {k: [{'ref': s} for s in v] for k, v in T.CHECKED.items()}})
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': 'Trunk muscles the bone data does not name (tools/trunk_muscles/build_content.py).', 'entities': entities})
# (the origins, insertions and nerves of this file are completed by tools/relations/muscles.py: run it after this tool,
# then names.py, across.mjs and tools/soft_questions/build.py; see tools/relations/README.md)
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'origins, insertions and nerves of the muscles that no bone or nerve pack says (table: tools/relations/muscle_ends.py, written by muscles.py)', 'relations': relations, 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': tree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': True})
# spread: the left and right halves of the same sheet move apart freely; nothing joined
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

# sources
src = read('content/sources.json')
have = {s['id'] for s in src['sources']}
for sid, v in SOURCES.items():
    if sid in have: continue
    assert v, f'source {sid} expected in sources.json'
    title, pub, url = v
    src['sources'].append({'id': sid, 'title': title, 'publisher': pub, 'url': url, 'licence': 'read and cite only', 'use': 'cite', 'lang': 'en'})
write('content/sources.json', src)
used = {s['ref'] for f in facts for s in f['sources']}
missing = used - {s['id'] for s in src['sources']}
assert not missing, missing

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
    member = {'id': MID, 'status': 'member', 'group': 'trunk', 'layers': ['muscle'], 'pack': f'content/{MID}/pack.json',
              'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/muscles_{{level}}.glb',
              'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': BASES}
    if os.path.exists(os.path.join(ROOT, f'content/{MID}/motions.json')): member['motions'] = f'content/{MID}/motions.json'
    # (2026-12-18) the trapezius, latissimus, rhomboids and levator scapulae move the arm's bones: js/mix.js brings them
    # (2026-12-19, the person: "the thorax muscles move the entire model") and the spine bends on the pelvis: with the
    # ribcage alone on, a lumbar bend turned every bone shown as one block, so the spine and pelvis come too
    member['bones_with'] = ['vertebral_column', 'pelvis', 'upper_limb']
    regions = [r for r in reg['regions'] if r['id'] != MID]
    at = max(i for i, r in enumerate(regions) if r.get('status') == 'member') + 1
    reg['regions'] = regions[:at] + [member] + regions[at:]
    s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(page, 'registry ok')
print('parts', len(parts), '| muscles', len(NAMES), '| facts', len(facts), '| relations', len(relations), '| entities', len(entities))

# content/index.json (built on the PC by tools/merge_content.py, not in the cloud): add the new trunk muscles so
# rows elsewhere can name them and the Latin tool sees them. Entities the bone packs already list stay as they are.
idx = read('content/index.json')
for name in NAMES:
    eid = 'muscle.' + name
    if eid not in idx['entities']:
        vi, alt, en, checked, kind = NAMES[name]
        idx['entities'][eid] = {'pack': MID, 'layer': 'muscle', 'vi': vi, 'en': en, 'in3d': True}
for rid, rvi, ren, groups in TREE:
    for gid, gvi, gen, ms, parent in walk(groups):
        if gid and gid not in idx['entities']:
            idx['entities'][gid] = {'pack': MID, 'layer': 'muscle', 'vi': cap(gvi), 'en': cap(gen), 'in3d': False}
write('content/index.json', idx, True)

# the pieces a muscle model is made of (TA subdivisions): the shared landmark builder makes them the muscle's
# own landmarks ("parts"). {part id: [{id, en, vi, source_object}]}
sub = {}
for p in report['parts']:
    m = re.match(r'muscle\.(.+?)(_r|_l)?$', p['id'])
    name = m.group(1)
    if name not in SUBPARTS: continue
    objs = p['source_objects']
    assert len(objs) == len(SUBPARTS[name]), (p['id'], objs)
    if name == 'trapezius': objs = objs[::-1]   # (the atlas gives its upper and lower part each other's names)
    sub[p['id']] = [{'id': f'muscle.{name}.{k}', 'en': en, 'vi': vi, 'source_object': o} for (k, vi, en), o in zip(SUBPARTS[name], objs)]
write(f'content/{MID}/subparts.json', sub)
print('subparts', len(sub))
