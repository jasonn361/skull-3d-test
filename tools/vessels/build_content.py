"""Vessels (arteries and veins): everything the page needs besides the GLBs (built by tools/vessels/build_paths.py +
LAYER=vessel REGION=<region> sh tools/muscles/run_all.sh).   python3 tools/vessels/build_content.py [leg]

Writes
- models/<region>_vessels/manifest.json (+ empty landmarks/regions/patches the landmark tool fills)
- content/<region>_vessels/{pack,tree,cards,facts,tips,questions,entities,relations}.json and
  content/<region>_vessels_spread.json: the member region, the bone region's layer "Mạch máu" (layer_of: the region and
  layer picker joins it with the bones and the other layers; never a region of its own in the picker)
- its registry entry in index.html / test.html, content/packs.json, content/index.json (for tools/latin_names),
  content/textbook_regions.json (the "textbook" gate), the new sources in content/sources.json, the "còn gọi" and
  English alternates in content/alt_names.json, the Latin in tools/latin_names/manual.json and the two vessel relation
  types in content/relation_types.json ("continuation_of", "tributary_of": the textbook's own words "chạy tiếp theo",
  "đổ vào"; a vein is not a branch).

Names, groups, facts and relations: tools/vessels/data_<key>.py (two sources for every fact).
One card per vessel, type "vessel" (tools/layer_check.py reads the info block by card type); an artery or a vein by
its id (artery.<name> / vein.<name>) and its class in the manifest. Idempotent.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import importlib
REGION_KEY = (sys.argv[1:] or ['leg'])[0]          # leg | arm | trunk | head | heart (tools/vessels/data_<key>.py)
D = importlib.import_module('data_' + REGION_KEY)
# data ready, curve not in the model yet (see data_<region>.LATER): left out of everything until it is a part
LATER = set(getattr(D, 'LATER', ()))
if LATER:
    D.NAMES = {k: v for k, v in D.NAMES.items() if k not in LATER}
    D.ORIGIN = {k: v for k, v in D.ORIGIN.items() if k not in LATER}
    D.FUNCTION = {k: v for k, v in D.FUNCTION.items() if k not in LATER}
    D.LINKS = [r for r in D.LINKS if r[0] not in LATER and r[2] not in LATER]
    D.GROUPS = [(g, vi, en, la, [m for m in members if m not in LATER]) for g, vi, en, la, members in D.GROUPS]
    D.SUPPLY = [(m, a) for m, a in D.SUPPLY if 'artery.' + a not in LATER]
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


FORMS = [(kw, tail) for kw in ({}, {'indent': 1}, {'indent': 2}, {'separators': (',', ':')}) for tail in ('', '\n')]


def shared(p):
    """A file other tools write too (content/index.json, packs.json, sources.json, ...): its data and a writer that keeps
    the layout the file has now (one line or indented, with or without a last newline), so a rerun changes only our rows."""
    text = open(os.path.join(ROOT, p), encoding='utf-8').read()
    data = json.loads(text)
    form = next(((kw, tail) for kw, tail in FORMS if json.dumps(data, ensure_ascii=False, **kw) + tail == text), None)
    if form is None:
        raise SystemExit(f'{p}: layout not recognised; not written')

    def put(new):
        out = json.dumps(new, ensure_ascii=False, **form[0]) + form[1]
        if out != text:
            open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(out)
    return data, put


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


CLASSES = {'artery': {'en': 'Arteries', 'vi': 'Động mạch'}, 'vein': {'en': 'Veins', 'vi': 'Tĩnh mạch'}}
NATURAL = {'artery': '#C8463C', 'vein': '#4A78B8'}          # the atlas red and blue
CODED = {'artery': ['#C8463C', '#B5382F', '#D65A4E', '#A83228', '#DD6E60', '#BE4035'],
         'vein': ['#4A78B8', '#3D69A6', '#5C89C6', '#345C96', '#6E98D0', '#4370AE']}
# vessel -> vessel relation types the vessel layer adds (content/relation_types.json)
NEW_TYPES = {
    'continuation_of': {'a': ['vessel'], 'b': ['vessel'], 'phrase_a': {'vi': 'chạy tiếp theo {b}', 'en': 'continuation of {b}'},
                        'phrase_b': {'vi': 'tiếp tục thành {a}', 'en': 'continues as {a}'}},
    'tributary_of': {'a': ['vessel'], 'b': ['vessel'], 'phrase_a': {'vi': 'đổ vào {b}', 'en': 'drains into {b}'},
                     'phrase_b': {'vi': 'nhận {a}', 'en': 'receives {a}'}},
}
report = read(f'models/{MID}/build_report.json')
bone_man = read(getattr(D, 'BONE_MANIFEST', f'models/{D.BONE_REGION}/manifest.json'))
mus = {c['id']: c for f in D.MUSCLE_CARDS for c in read(f)['cards']}
mus_facts = {x['id']: x for f in getattr(D, 'MUSCLE_FACTS', []) for x in read(f)['facts']}

facts, cards, entities, relations, problems = [], [], [], [], []


def fact(fid, about, kind, vi, en, sources, depth='core', **extra):
    if len(set(sources)) < 2:
        problems.append(f'{fid}: fewer than two sources')
    f = {'id': fid, 'about': about, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked',
         'sources': [{'ref': s} for s in sources], **extra}
    facts.append(f)
    return f


def line(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


def short(eid):
    return eid.replace('.', '_')


def entity(pid):
    """part id -> its card: without its side, where it has one (the heart's own vessels have none)"""
    return pid[:-2] if pid.endswith(('_r', '_l')) else pid


# ---------------------------------------------------------------- parts, cards, facts
parts, seen = [], set()
order = {eid: i for i, eid in enumerate(D.NAMES)}
for p in report['parts']:
    pid = p['id']
    eid = entity(pid)
    kind = eid.split('.')[0]
    if eid not in D.NAMES:
        problems.append(f'{pid}: no name in data')
        continue
    vi, alt, en, alt_en, la, home, draft = D.NAMES[eid]
    parts.append({'id': pid, 'class': kind, 'layer': 'vessel', 'side': pid[-1].upper() if eid != pid else 'none', 'en': cap(en), 'vi': cap(vi),
                  'color': CODED[kind][order[eid] % len(CODED[kind])], 'natural': NATURAL[kind], 'material': 'vessel',
                  'source_object': ', '.join(dict.fromkeys(o.split('#')[0].split('<')[0].split('>')[0] for x in p['source_objects'] for o in x.split('+'))), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
    if eid in seen:          # (both sides real: one card, one set of facts)
        continue
    seen.add(eid)
    entities.append({'id': eid, 'layer': 'vessel', 'names': {'vi': vi, 'en': en, **({'vi_alt': alt} if alt else {})},
                     'vi_status': 'draft' if draft else 'checked'})
    core = []
    for what, kindname in ((D.ORIGIN, 'origin'), (D.FUNCTION, 'function')):
        if eid in what:
            t = what[eid]
            core.append(line(fact(f'f.{MID}.{short(eid)}.{kindname}', eid, kindname, t[0], t[1], t[2])))
        else:
            problems.append(f'{eid}: no {kindname} fact')
    cards.append({'id': eid, 'type': 'vessel', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': bool(draft)},
                  'home': home, 'also': [], 'text': {'core': core, 'extra': []}})
for eid in D.NAMES:
    if eid not in seen:
        problems.append(f'{eid}: named in data but not a part of the model')

# vessels the relations name that are not parts here (the iliac vessels come with the trunk)
for eid, (vi, en) in getattr(D, 'OUTSIDE', {}).items():
    entities.append({'id': eid, 'layer': 'vessel', 'names': {'vi': vi, 'en': en}, 'vi_status': 'checked'})
known = seen | set(getattr(D, 'OUTSIDE', {}))

# vessel -> vessel
for a, typ, b in D.LINKS:
    if a not in seen or b not in known:
        problems.append(f'link {a} {typ} {b}: unknown vessel')
        continue
    relations.append({'id': f'r.{a}.{typ}.{b}', 'type': typ, 'a': a, 'b': b, 'depth': 'core', 'fact': f'f.{MID}.{short(a)}.origin'})

# muscle -> artery (the muscle's own cross-checked blood-supply fact names the artery)
supply_rows = {}
for m, a in D.SUPPLY:
    mc, mf, eid = mus.get('muscle.' + m), mus_facts.get(f'f.m.{m}.b'), 'artery.' + a
    if not mc or not mf or mf.get('status') != 'cross_checked' or eid not in seen:
        problems.append(f'supply {m} <- {a}: no muscle card, no checked blood-supply fact, or no such artery')
        continue
    avi, aen = D.NAMES[eid][0], D.NAMES[eid][2]
    mvi, men = mc['names']['vi'], re.sub(r' muscles?$', '', mc['names']['en'])
    plural = avi.startswith('các ')
    f = fact(f'f.{MID}.supply.{m}.{a}', eid, 'supply', f'{cap(avi)} cấp máu cho {mvi}.',
             f'The {aen} {"supply" if plural or aen.endswith("arteries") else "supplies"} {men}.', [s['ref'] for s in mf['sources']], muscle='muscle.' + m)
    relations.append({'id': f'r.muscle.{m}.supplied_by.{eid}', 'type': 'supplied_by', 'a': 'muscle.' + m, 'b': eid, 'depth': 'core', 'fact': f['id']})
    supply_rows.setdefault(eid, []).append((f, mvi, men))
# the card says it in one sentence that names every muscle (each pair keeps its own fact, with its own two sources)
for c in cards:
    rows = supply_rows.get(c['id'])
    if rows:
        avi, aen = D.NAMES[c['id']][0], D.NAMES[c['id']][2]
        verb = 'supply' if avi.startswith('các ') or aen.endswith('arteries') else 'supplies'
        c['text']['extra'] = [{'vi': f'{cap(avi)} cấp máu cho {listed([r[1] for r in rows], "và")}.',
                               'en': f'The {aen} {verb} {listed([r[2] for r in rows], "and")}.',
                               'facts_in_text': [r[0]['id'] for r in rows]}]

# where a pulse is felt: a clinical fact, said on the artery's card after what it supplies
by_id = {c['id']: c for c in cards}
for eid, (cid, vi, en, src) in getattr(D, 'CLINICAL', {}).items():
    if eid not in by_id:
        problems.append(f'clinical {eid}: no such vessel')
        continue
    by_id[eid]['text']['extra'].append(line(fact(f'f.{MID}.{short(eid)}.{cid}', eid, 'clinical', vi, en, src)))

# vessel -> bone landmark / space rows and the course places (tools/vessels/landmarks.py paints them)
for a, typ, b, fid in getattr(D, 'RELATIONS', []):
    if a not in seen and b not in seen:             # (the vessel is the far end where an organ is supplied or drained by it)
        problems.append(f'relation {a} {typ} {b}: unknown vessel')
        continue
    relations.append({'id': f'r.{a}.{typ}.{b}', 'type': typ, 'a': a, 'b': b, 'depth': 'core', 'fact': fid})
for row in D.COURSE:
    eid, cid = row[0], row[1]
    if cid in D.COURSE_FACTS:
        vi, en, src = D.COURSE_FACTS[cid]
        fact(f'f.{MID}.{short(eid)}.{cid}', f'{eid}.{cid}', 'course', vi, en, src)
for (eid, bid), (vi, en, src) in getattr(D, 'BRANCH_FACTS', {}).items():
    fact(f'f.{MID}.{short(eid)}.{bid}', f'{eid}.{bid}', 'branch', vi, en, src)

# the textbook headings' cards
for gid, gvi, gen, gla, members in D.GROUPS:
    t, src = D.GROUP_FACTS[gid]
    f = fact(f'f.{MID}.{gid}', gid, 'origin', t['vi'], t['en'], src)
    cards.append({'id': gid, 'type': 'group', 'names': {'vi': cap(gvi), 'vi_alt': [], 'en': cap(gen), 'vi_draft': False}, 'home': D.GROUP_HOME,
                  'also': [], 'text': {'core': [line(f)], 'extra': []}})

# ---------------------------------------------------------------- models
lv = report['levels']
manifest = {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-21.1',
    'orientation': bone_man['orientation'], 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': {k: v for k, v in CLASSES.items() if any(p['class'] == k for p in parts)},
    'parts': parts, 'vertex_data': report.get('vertex_data'),
    'licence': bone_man['licence'] + ' ' + D.LICENCE_NOTE,
    'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
}
old_man = read(f'models/{MID}/manifest.json') if os.path.exists(os.path.join(ROOT, f'models/{MID}/manifest.json')) else {}
if old_man.get('landmarks', {}).get('count') and os.path.exists(os.path.join(ROOT, f'models/{MID}/landmarks.json')):
    manifest['landmarks']['count'] = old_man['landmarks']['count']
write(f'models/{MID}/manifest.json', manifest)
palette_file = next(f for f in (f'models/{D.BONE_REGION}/landmark_regions.json', f'models/{D.BONE_REGION}/landmark_regions_full.json')
                    if os.path.exists(os.path.join(ROOT, f)))
for fn, empty in (('landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}),
                  ('landmark_regions.json', {'version': 1, 'section': MID, 'palette': read(palette_file)['palette'], 'marks': {}}),
                  ('typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32,
                                                 'about': 'none (every vessel landmark is a painted stretch of the vessel)', 'marks': {}})):
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/{fn}')):
        write(f'models/{MID}/{fn}', empty, True)

# ---------------------------------------------------------------- tree, pack, registry
GROUPS = {g[0]: g for g in D.GROUPS}


def gnode(gid):
    g = GROUPS[gid]
    return {'kind': 'group', 'id': gid, 'label': {'vi': cap(g[1]), 'en': cap(g[2])},
            'children': [gnode(x) if x in GROUPS else x for x in g[4]]}


placed = [x for g in D.GROUPS for x in g[4] if x not in GROUPS]
for eid in seen:
    if placed.count(eid) != 1:
        problems.append(f'{eid}: listed {placed.count(eid)} times in the tree')
tops = [gnode(g[0]) for g in D.GROUPS if not any(g[0] in h[4] for h in D.GROUPS)]
if getattr(D, 'WITHIN', None):          # (inside a group of another member, which has its card: the heart's vessels in "Tim")
    tops = [{'kind': 'group', 'id': D.WITHIN[0], 'label': D.WITHIN[1], 'children': tops}]
tree = {'version': 2, 'section': {'id': MID}, 'label': D.TREE_LABEL,
        'nodes': [{'kind': 'region', 'id': D.REGION_NODE[0], 'label': D.REGION_NODE[1],
                   'children': [{'kind': 'layer', 'layer': 'vessel', 'children': tops}]}]}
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
    elif c['type'] == 'vessel':
        tips['checked'][c['id']] = D.TIPS_CHECKED
write(C + 'tips.json', tips)
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': f'The {D.TREE_LABEL["en"].lower()} (tools/vessels/build_content.py {REGION_KEY}).', 'entities': entities})
write(C + 'relations.json', {'version': 1, 'pack': MID,
                             'about': 'vessel -> vessel (branch_of, continuation_of, tributary_of), muscle -> artery (supplied_by) and vessel -> bone landmark or space (passes_through, borders); facts in facts.json',
                             'relations': relations, 'notes': []})
write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': tree['label'],
                        'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                        'features': {'relations': True},
                        'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                        'vi_draft': False})
write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

packs, put = shared('content/packs.json')
if not any(p['id'] == MID for p in packs['packs']):
    packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
put(packs)

for page in ('index.html', 'test.html'):
    p = os.path.join(ROOT, page)
    s = open(p, encoding='utf-8').read()
    m = re.search(r'var REG = (\{.*?\}); // registry', s)
    if not m: continue
    reg = json.loads(m.group(1))
    member = {'id': MID, 'status': 'member', 'group': getattr(D, 'REG_GROUP', 'limbs'), 'layers': ['vessel'], 'pack': f'content/{MID}/pack.json',
              'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/vessels_{{level}}.glb',
              'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': [D.BONE_REGION]}
    old = next((r for r in reg['regions'] if r['id'] == MID), None)
    if old == member:
        print(page, 'registry unchanged')
        continue
    regions = [r for r in reg['regions'] if r['id'] != MID]
    after = [i for i, r in enumerate(regions) if r['id'] in D.AFTER]
    at = max(after) + 1
    reg['regions'] = regions[:at] + [member] + regions[at:]
    s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(page, 'registry ok')

# the vessel relation types
RT, put = shared('content/relation_types.json')
for k, v in NEW_TYPES.items():
    RT['types'].setdefault(k, v)
for k, ends in [(k, (v['a'], v['b'])) for k, v in NEW_TYPES.items()] + list(getattr(D, 'TYPE_ENDS', {}).items()):
    for end, layers in zip('ab', ends):              # (added to what other layers wrote there)
        RT['types'][k][end] += [x for x in layers if x not in RT['types'][k][end]]
put(RT)

# the textbook gate: which region this layer belongs to and its exact parts
TB, put = shared('content/textbook_regions.json')
TB['members'][MID] = {'region': D.BONE_REGION, 'layer': 'vessel', 'textbook': getattr(D, 'TEXTBOOK', "the region's own chapter (Y Hà Nội) and TA98, as built"),
                      'parts': sorted(seen)}
put(TB)

# sources
S, put = shared('content/sources.json')
have = {x['id'] for x in S['sources']}
for s in D.SOURCES:
    if s['id'] not in have:
        S['sources'].append({'id': s['id'], 'title': s['title'], 'publisher': s['publisher'], 'url': s['url'],
                             'licence': s.get('licence') or ('CC BY-SA 4.0' if s['publisher'] == 'wikipedia' else 'not stated; read and cite only'),
                             'use': 'cite', 'lang': s.get('lang', 'en')})
# a source this layer once listed and no longer reads (DROPPED_SOURCES): its record goes, unless a content file still cites it
for sid in getattr(D, 'DROPPED_SOURCES', []):
    cited = False
    for folder, _, names in os.walk(os.path.join(ROOT, 'content')):
        for name in names:
            if name.endswith('.json') and not (folder.endswith('content') and name == 'sources.json') \
                    and not folder.endswith(os.sep + MID) and f'"{sid}"' in open(os.path.join(folder, name), encoding='utf-8').read():
                cited = True
    if not cited and not any(x['ref'] == sid for f in facts for x in f['sources']):
        S['sources'] = [x for x in S['sources'] if x['id'] != sid]
used = {x['ref'] for f in facts for x in f['sources']}
missing = sorted(used - {x['id'] for x in S['sources']})
if missing:
    problems.append('sources not in content/sources.json: ' + ', '.join(missing))
put(S)

# content/index.json (tools/latin_names reads it) and the Latin (TA98 terms; build.py checks them)
I, put = shared('content/index.json')
for e in entities:
    if e['id'] in seen:
        I['entities'][e['id']] = {'pack': MID, 'layer': 'vessel', 'vi': e['names']['vi'], 'en': e['names']['en'], 'in3d': True}
    elif e['id'] not in I['entities']:
        I['entities'][e['id']] = {'pack': MID, 'layer': 'vessel', 'vi': e['names']['vi'], 'en': e['names']['en'], 'in3d': False}
# a named branch that the data gives with its other names and its Latin, (vessel, piece): (id, vi, en, [còn gọi], [English
# alternates], Latin): it is searched for like a vessel of its own (the card itself is made by landmarks.py)
branch_rows = [(f'{key[0]}.{b[0]}', *b[1:]) for key, b in D.BRANCHES.items() if len(b) > 3]
for lid, vi, en, alt, alt_en, la in branch_rows:
    I['entities'][lid] = {'pack': MID, 'layer': 'vessel', 'vi': vi, 'en': en, 'in3d': True, 'part': lid.rsplit('.', 1)[0], 'region': True}
put(I)
# "còn gọi" (VI alternate names) and English alternates live in content/alt_names.json (one line, trailing newline)
A, put = shared('content/alt_names.json')
for eid, (vi, alt, en, alt_en, la, home, draft) in D.NAMES.items():
    row = {**A['names'].get(eid, {}), **({'vi': alt} if alt else {}), **({'en': alt_en} if alt_en else {})}
    if row: A['names'][eid] = row
for lid, vi, en, alt, alt_en, la in branch_rows:
    row = {**A['names'].get(lid, {}), **({'vi': alt} if alt else {}), **({'en': alt_en} if alt_en else {})}
    if row: A['names'][lid] = row
put(A)
man_la = read('tools/latin_names/manual.json')
for eid, (vi, alt, en, alt_en, la, home, draft) in D.NAMES.items():
    man_la[eid] = la
for gid, gvi, gen, gla, members in D.GROUPS:
    man_la[gid] = gla
for lid, vi, en, alt, alt_en, la in branch_rows:
    man_la[lid] = la
write_manual('tools/latin_names/manual.json', dict(sorted(man_la.items())))
print('parts', len(parts), '| facts', len(facts), '| relations', len(relations), '| cards', len(cards))
if problems:
    print('PROBLEMS')
    print('\n'.join('  ' + p for p in problems))
    sys.exit(1)
