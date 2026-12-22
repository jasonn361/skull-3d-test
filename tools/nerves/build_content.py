"""Leg nerves (phase H, nerves step 1, 2026-12-18): everything the page needs besides the GLBs (built by
tools/nerves/build_paths.py + LAYER=nerve REGION=lower_limb sh tools/muscles/run_all.sh).

Writes
- models/lower_limb_nerves/manifest.json (+ empty landmarks/regions/patches the landmark tool fills)
- content/lower_limb_nerves/{pack,tree,cards,facts,tips,questions,entities,relations}.json and
  content/lower_limb_nerves_spread.json: the member region "lower_limb_nerves", the leg's layer "Thần kinh"
  (layer_of lower_limb: the region and layer picker joins it with the leg and its other layers)
- its registry entry in index.html / test.html, content/packs.json, content/index.json (for tools/latin_names),
  the new sources in content/sources.json and the nerves' Latin in tools/latin_names/manual.json

Names, groups, facts and the muscle-nerve pairs: tools/nerves/data_leg.py (two sources for every fact).
Relations: muscle -> nerve "innervated_by" (shown on both cards, under "Thần kinh" on the muscle's and "Cơ" on the
nerve's), nerve -> nerve "branch_of". Idempotent.   python3 tools/nerves/build_content.py [leg | arm | trunk | head]
Only the courses or sizes changed (same parts, names and facts): add --manifest, then nothing but the manifest is written.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import importlib
REGION_KEY = ([a for a in sys.argv[1:] if not a.startswith('-')] or ['leg'])[0]          # leg | arm | trunk (tools/nerves/data_<key>.py)
D = importlib.import_module('data_' + REGION_KEY)

MID = D.MID


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        if compact: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        else: json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def write_line(p, data):
    """content/index.json, packs.json, sources.json: one line, json.dumps' default separators (as the other tools write)."""
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, ensure_ascii=False))


def write_manual(p, data):
    """tools/latin_names/manual.json: one key per line."""
    rows = [f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in data.items()]
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(rows) + '\n}\n')


def listed(names, word):
    """'a', 'a và b', 'a, b và c'."""
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + f' {word} ' + names[-1]


def cap(s):
    return s[0].upper() + s[1:] if s else s


NATURAL = '#E2C044'   # nerves: the atlas yellow
CODED = ['#E0B526', '#CFA21A', '#E8C64A', '#BF9415', '#F0D266', '#D8AE2E']
report = read(f'models/{MID}/build_report.json')
leg_man = read(getattr(D, 'BONE_MANIFEST', f'models/{D.BONE_REGION}/manifest.json'))
mus = {c['id']: c for f in D.MUSCLE_CARDS for c in read(f)['cards']}

# ---------------------------------------------------------------- facts
facts, cards, entities, relations = [], [], [], []


def fact(fid, about, kind, vi, en, sources, depth='core', **extra):
    f = {'id': fid, 'about': about, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked',
         'sources': [{'ref': s} for s in sources], **extra}
    facts.append(f)
    return f


def line(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


parts = []
seen = set()
for i, p in enumerate(report['parts']):
    pid = p['id']
    name = pid[len('nerve.'):-2]
    vi, alt, en, la, home, parent = D.NAMES[name]
    eid = 'nerve.' + name
    k = sorted(D.NAMES).index(name) if getattr(D, 'SIDES', None) else i    # (both sides: the same colour)
    parts.append({'id': pid, 'class': 'nerve', 'layer': 'nerve', 'side': pid[-1].upper(), 'en': cap(en), 'vi': cap(vi),
                  'color': CODED[k % len(CODED)], 'natural': NATURAL, 'material': 'nerve',
                  'source_object': ', '.join(p['source_objects']), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
    if name in seen:         # (both sides real: one card, one set of facts)
        continue
    seen.add(name)
    entities.append({'id': eid, 'layer': 'nerve', 'names': {'vi': vi, 'en': en, **({'vi_alt': alt} if alt else {})}, 'vi_status': 'checked'})
    o = D.ORIGIN[name]
    fo = fact(f'f.{MID}.{name}.origin', eid, 'origin', o[0], o[1], o[2])
    fu = D.FUNCTION[name]
    ff = fact(f'f.{MID}.{name}.function', eid, 'function', fu[0], fu[1], fu[2])
    core = [line(fo), line(ff)]
    if parent:
        relations.append({'id': f'r.{eid}.branch_of.nerve.{parent}', 'type': 'branch_of', 'a': eid, 'b': 'nerve.' + parent, 'depth': 'core', 'fact': fo['id']})
    cards.append({'id': eid, 'type': 'nerve', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': False}, 'home': home,
                  'also': [], 'text': {'core': core, 'extra': []}})
# a nerve formed by two (the sural nerve; the median nerve's two roots): a row for each
for a, b in getattr(D, 'EXTRA_BRANCH', []):
    relations.append({'id': f'r.nerve.{a}.branch_of.nerve.{b}', 'type': 'branch_of', 'a': 'nerve.' + a, 'b': 'nerve.' + b,
                      'depth': 'core', 'fact': f'f.{MID}.{a}.origin'})

# nerve -> bone (runs in the costal groove ...)
for n, typ, b, fid in getattr(D, 'RELATIONS', []):
    relations.append({'id': f'r.nerve.{n}.{typ}.{b}', 'type': typ, 'a': 'nerve.' + n, 'b': b, 'depth': 'core', 'fact': fid})

# muscle -> nerve
supply_rows = {}
for m, n, src in D.SUPPLY:
    mc = mus.get('muscle.' + m)
    assert mc, m
    nvi, nen = D.NAMES[n][0], D.NAMES[n][2]
    mvi, men = D.SUPPLY_NOTE.get((m, n), (mc['names']['vi'], re.sub(r' muscle$', '', mc['names']['en'])))
    f = fact(f'f.{MID}.supply.{m}.{n}', 'nerve.' + n, 'innervation', f'{cap(nvi)} chi phối vận động {mvi}.', f'The {nen} supplies {men}.', src,
             muscle='muscle.' + m)
    relations.append({'id': f'r.muscle.{m}.innervated_by.nerve.{n}', 'type': 'innervated_by', 'a': 'muscle.' + m, 'b': 'nerve.' + n,
                      'depth': 'core', 'fact': f['id']})
    supply_rows.setdefault(n, []).append((f, mvi, men))
# the card says it in one sentence that names every muscle (each pair keeps its own fact, with its own two sources)
for c in cards:
    n = c['id'][len('nerve.'):]
    rows = supply_rows.get(n)
    if rows:
        nvi, nen = D.NAMES[n][0], D.NAMES[n][2]
        c['text']['extra'] = [{'vi': f'{cap(nvi)} chi phối vận động {listed([r[1] for r in rows], "và")}.',
                               'en': f'The {nen} supplies {listed([r[2] for r in rows], "and")}.',
                               'facts_in_text': [r[0]['id'] for r in rows]}]

# course places (landmarks made by tools/nerves/landmarks.py) that need a fact of their own
for n, cid, *_ in D.COURSE:
    if cid in D.COURSE_FACTS:
        vi, en, src = D.COURSE_FACTS[cid]
        fact(f'f.{MID}.{n}.{cid}', f'nerve.{n}.{cid}', 'course', vi, en, src)
for (n, bid), (vi, en, src) in getattr(D, 'BRANCH_FACTS', {}).items():
    fact(f'f.{MID}.{n}.{bid}', f'nerve.{n}.{bid}', 'branch', vi, en, src)
if getattr(D, 'TAILS', None):
    vi, en, src = D.WALL_FACT
    fact(f'f.{MID}.abdominal_wall', 'n_' + MID, 'course', vi, en, src)

# plexus group cards
for gid, gvi, gen, gla, members in D.GROUPS:
    t, src = D.GROUP_FACTS[gid]
    f = fact(f'f.{MID}.{gid}', gid, 'origin', t['vi'], t['en'], src)
    cards.append({'id': gid, 'type': 'group', 'names': {'vi': cap(gvi), 'vi_alt': [], 'en': cap(gen), 'vi_draft': False}, 'home': D.GROUP_HOME,
                  'also': [], 'text': {'core': [line(f)], 'extra': []}})

# ---------------------------------------------------------------- models
lv = report['levels']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-18.1',
    'orientation': leg_man['orientation'], 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': {'nerve': {'en': 'Nerves', 'vi': 'Thần kinh'}},
    'parts': parts, 'vertex_data': report.get('vertex_data'),
    'licence': leg_man['licence'] + ' ' + D.LICENCE_NOTE,
    'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
if '--manifest' in sys.argv:
    manifest['landmarks']['count'] = len(read(f'models/{MID}/landmarks.json')['landmarks'])
write(f'models/{MID}/manifest.json', manifest)
if '--manifest' in sys.argv:
    print(MID, len(parts), 'parts, manifest only')
    sys.exit()
for fn, empty in (('landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}),
                  ('landmark_regions.json', {'version': 1, 'section': MID, 'palette': read(next(f for f in (f'models/{D.BONE_REGION}/landmark_regions.json', f'models/{D.BONE_REGION}/landmark_regions_full.json') if os.path.exists(os.path.join(ROOT, f))))['palette'], 'marks': {}}),
                  ('typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none (every nerve landmark is a painted stretch of the nerve)', 'marks': {}})):
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/{fn}')):
        write(f'models/{MID}/{fn}', empty, True)

# ---------------------------------------------------------------- tree, pack, registry
GROUPS = {g[0]: g for g in D.GROUPS}


def gnode(gid):
    g = GROUPS[gid]
    return {'kind': 'group', 'id': gid, 'label': {'vi': cap(g[1]), 'en': cap(g[2])},
            'children': [gnode(x) if x in GROUPS else 'nerve.' + x for x in g[4]]}


tops = [g[0] for g in D.GROUPS if not any(g[0] in h[4] for h in D.GROUPS)]
tree = {'version': 2, 'section': {'id': MID}, 'label': D.TREE_LABEL,
        'nodes': [{'kind': 'region', 'id': D.REGION_NODE[0], 'label': D.REGION_NODE[1],
                   'children': [{'kind': 'layer', 'layer': 'nerve', 'children': [gnode(g) for g in tops]}]}]}
C = f'content/{MID}/'
old_cards = read(C + 'cards.json')['cards'] if os.path.exists(os.path.join(ROOT, C + 'cards.json')) else []
keep = [c for c in old_cards if c.get('source') and c['id'] not in {x['id'] for x in cards}]   # landmark cards from the landmark tool
write(C + 'tree.json', tree)
write(C + 'cards.json', {'version': 1, 'cards': cards + keep})
write(C + 'facts.json', {'version': 1, 'facts': facts})
tips = {'version': 1, 'about': f'Memory tips for the {D.TREE_LABEL["en"].lower()}. A tip needs a real source; where none was found the sources searched are listed under "checked".',
        'parts': {}, 'checked': {}}
real = D.tips() if hasattr(D, 'tips') else {}
for c in cards:
    if c['id'] in real:
        tips['parts'][c['id']] = {'names': {'vi': c['names']['vi'], 'vi_alt': [], 'en': c['names']['en']}, 'no_rule_line': False, 'tips': real[c['id']]}
    elif c['type'] == 'nerve':
        tips['checked'][c['id']] = D.TIPS_CHECKED
write(C + 'tips.json', tips)
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': f'The {D.TREE_LABEL["en"].lower()} (tools/nerves/build_content.py {REGION_KEY}).', 'entities': entities})
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'muscle -> nerve (innervated_by) and nerve -> nerve (branch_of); facts in facts.json',
                             'relations': relations, 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': tree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': False})
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

packs = read('content/packs.json')
if not any(p['id'] == MID for p in packs['packs']):
    packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
    write_line('content/packs.json', packs)

for page in ('index.html', 'test.html'):
    p = os.path.join(ROOT, page)
    s = open(p, encoding='utf-8').read()
    m = re.search(r'var REG = (\{.*?\}); // registry', s)
    if not m: continue
    reg = json.loads(m.group(1))
    member = {'id': MID, 'status': 'member', 'group': getattr(D, 'REG_GROUP', 'limbs'), 'layers': ['nerve'], 'pack': f'content/{MID}/pack.json',
              'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/nerves_{{level}}.glb',
              'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': [D.BONE_REGION]}
    regions = [r for r in reg['regions'] if r['id'] != MID]
    after = [i for i, r in enumerate(regions) if r['id'] in D.AFTER]
    at = max(after) + 1
    reg['regions'] = regions[:at] + [member] + regions[at:]
    s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(page, 'registry ok')

# sources
S = read('content/sources.json')
have = {x['id'] for x in S['sources']}
for s in D.SOURCES:
    if s['id'] not in have:
        S['sources'].append({'id': s['id'], 'title': s['title'], 'publisher': s['publisher'], 'url': s['url'],
                             'licence': 'CC BY-SA 4.0' if s['publisher'] == 'wikipedia' else 'not stated; read and cite only',
                             'use': 'cite', 'lang': s.get('lang', 'en')})
used = {x['ref'] for f in facts for x in f['sources']}
missing = sorted(used - {x['id'] for x in S['sources']})
assert not missing, missing
write_line('content/sources.json', S)

# content/index.json (tools/latin_names reads it) and the Latin (TA98 terms; build.py checks them)
I = read('content/index.json')
for e in entities:
    I['entities'][e['id']] = {'pack': MID, 'layer': 'nerve', 'vi': e['names']['vi'], 'en': e['names']['en'], 'in3d': True}
write_line('content/index.json', I)
# "còn gọi" (VI alternate names) live in content/alt_names.json (one line, trailing newline)
A = read('content/alt_names.json')
for n, (vi, alt, en, la, home, parent) in D.NAMES.items():
    if alt: A['names']['nerve.' + n] = {**A['names'].get('nerve.' + n, {}), 'vi': alt}
with open(os.path.join(ROOT, 'content/alt_names.json'), 'w', encoding='utf-8') as f:
    f.write(json.dumps(A, ensure_ascii=False) + '\n')
man_la = read('tools/latin_names/manual.json')
for n, (vi, alt, en, la, home, parent) in D.NAMES.items():
    man_la['nerve.' + n] = la
for gid, gvi, gen, gla, members in D.GROUPS:
    man_la[gid] = gla
write_manual('tools/latin_names/manual.json', dict(sorted(man_la.items())))
print('parts', len(parts), '| facts', len(facts), '| relations', len(relations), '| cards', len(cards))
