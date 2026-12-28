"""Ligament layer of one region (thread "Add ligaments to the whole body", 2026-12-18): everything the page needs
besides the GLBs, from tools/ligaments/data_<name>.py. Same output as the leg's build_content.py (its pattern:
member region, layer_of the bone region; card core = "Chỗ bám" + "Chức năng" facts, each with two agreeing sources;
the bone region's own cross-checked rows that name the ligament go under "more").

Writes models/<MID>/{manifest,landmarks,landmark_regions,typical_area_patches}.json,
content/<MID>/{pack,tree,cards,facts,tips,questions,entities,relations}.json, content/<MID>_spread.json,
packs.json + registry (index.html, test.html), content/index.json entities, content/sources.json,
tools/latin_names/manual.json, tools/soft_landmarks/attach_extra.json (which bones each one holds).
Questions and landmarks come after: tools/soft_landmarks/build.py <MID>, tools/soft_questions/build.py <MID>.

    python3 tools/ligaments/build_region.py upper_limb|vertebral_column|thorax|pelvis|skull
Idempotent.
"""
import importlib, json, os, re, sys


def after_colon(s):
    """sentence case after a label and a colon: "Chỗ bám: dây chằng ..." (tools/caps; proper names and acronyms keep their capital)"""
    import json as _j, os as _o
    words = _j.load(open(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), 'caps', 'proper_words.json')))['words']
    w = (re.findall(r"[^\W\d_][\w'’]*", s) or [''])[0]
    if not w or w[0] == w[0].lower() or w in words or w.upper() == w or re.search(r'[A-ZĐ]', w[1:]):
        return s
    i = s.index(w)
    return s[:i] + w[0].lower() + s[i + 1:]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
D = importlib.import_module('data_' + sys.argv[1])
MID, BR = D.MID, D.BONES_REGION
from tones import classes, dress
CODED = ['#5FA88A', '#4E9A7C', '#73B79A', '#3F8C70', '#86C2A8', '#2F7F62']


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


def registry(page='index.html'):
    s = open(os.path.join(ROOT, page), encoding='utf-8').read()
    m = re.search(r'var REG = (\{.*?\}); // registry', s)
    return (s, m, json.loads(m.group(1))) if m else (s, None, None)


_, _, REG = registry()
BREG = next(r for r in REG['regions'] if r['id'] == BR)
bman_path = BREG.get('manifest') or f'models/{BR}/manifest.json'
bman = read(bman_path)
bdir = os.path.dirname(bman_path)

# ---------------------------------------------------------------- sources
src = read('content/sources.json')
have = {x['id'] for x in src['sources']}
for s in D.SOURCES:
    if s['id'] not in have:
        src['sources'].append(s)
        have.add(s['id'])
open(os.path.join(ROOT, 'content/sources.json'), 'w', encoding='utf-8').write(json.dumps(src, ensure_ascii=False, indent=1) + '\n')   # the file's own layout

# ---------------------------------------------------------------- what the bone region already says
b_ent = {e['id']: e for e in read(f'content/{BR}/entities.json')['entities']}
b_facts = {f['id']: f for f in read(f'content/{BR}/facts.json')['facts']}
b_rel = read(f'content/{BR}/relations.json')['relations']
b_cards = {c['id']: c for c in read(f'content/{BR}/cards.json')['cards']}
marks = set()
IDX = read('content/index.json')['entities']
bone_ids = set()
for rid in [BR] + getattr(D, 'MORE_BONE_REGIONS', []):
    r = next(x for x in REG['regions'] if x['id'] == rid)
    mp = r.get('manifest') or f'models/{rid}/manifest.json'
    m = read(mp)
    bone_ids |= {p['id'][:-2] if p['id'].endswith(('_r', '_l')) else p['id'] for p in m['parts']}
    lf = m.get('landmarks', {}).get('file') or os.path.join(os.path.dirname(mp), 'landmarks.json')
    if not os.path.exists(os.path.join(ROOT, lf)): lf = f'models/{rid}/landmarks.json'   # (the skull: models/manifest.json, models/skull/landmarks.json)
    if os.path.exists(os.path.join(ROOT, lf)):
        marks |= {l['id'] for l in read(lf)['landmarks']}

report = read(f'models/{MID}/build_report.json')
HOME = {k: reg for reg, groups in D.TREE.items() for g in groups for k in g[3]}


def key_of(pid):
    k = pid[len('lig.'):]
    if k in D.L: return k, 'none'
    if k[:-2] in D.L and k[-2:] in ('_r', '_l'): return k[:-2], k[-1].upper()
    raise SystemExit(f'{pid}: no entry in data_{sys.argv[1]}.L')


keys_built = {key_of(p['id'])[0] for p in report['parts']}
assert keys_built == set(D.L) == set(HOME), (sorted(keys_built ^ set(D.L)), sorted(set(D.L) ^ set(HOME)))

parts, cards, entities, facts, relations, problems = [], [], [], [], [], []
tips_parts, tips_checked, latin, attach = {}, {}, {}, {}
TIPS = getattr(D, 'TIPS', {})
order = {k: i for i, k in enumerate(k for reg, gs in D.TREE.items() for g in gs for k in g[3])}


def need_sources(key, what, refs):
    bad = [r for r in refs if r not in have]
    if len(set(refs)) < 2 or bad:
        problems.append(f'{key} {what}: needs two known sources {refs} (unknown {bad})')


MAN = f'models/{MID}/manifest.json'
old_colour = {p['id']: p['color'] for p in read(MAN)['parts'] if 'color' in p} if os.path.exists(os.path.join(ROOT, MAN)) else {}   # (a part keeps its colour when others join the layer)
done = set()
for p in sorted(report['parts'], key=lambda p: (order[key_of(p['id'])[0]], p['id'])):
    pid = p['id']
    key, side = key_of(pid)
    e = D.L[key]
    eid = 'lig.' + key
    known = b_ent.get(eid) if e.get('known') else None
    if e.get('known') and not known:
        problems.append(f'{key}: marked known but {BR} has no entity {eid}')
    if known:
        vi, en = known['names']['vi'], known['names']['en']
        alt = list(known['names'].get('vi_alt', [])) + [a for a in e.get('alt', []) if a not in known['names'].get('vi_alt', [])]
        draft = e.get('draft', False)
    else:
        vi, en, alt = e['vi'], e['en'], list(e.get('alt', []))
        draft = e.get('draft', not e.get('src'))
    gi = next(i for i, (r, gs) in enumerate(D.TREE.items()) for g in gs if key in g[3])
    parts.append(dress({'id': pid, 'class': 'ligament', 'layer': 'ligament', 'side': side, 'en': cap(en), 'vi': cap(vi),
                  'color': old_colour.get(pid) or CODED[(gi * 2 + order[key]) % len(CODED)], 'natural': None, 'material': 'ligament',
                  'source_object': ', '.join(p['source_objects']), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']}))
    if key in done:
        continue
    done.add(key)
    if not known:
        entities.append({'id': eid, 'layer': 'ligament', 'names': {'vi': vi, 'en': en, **({'vi_alt': alt} if alt else {})},
                         'vi_status': 'draft' if draft else 'checked', **({'vi_sources': e['src']} if e.get('src') else {})})
    # the info block
    info = []
    for k, kind, rel, lab in (('A', 'attachment', 'attachment', ('Chỗ bám', 'Attachments')), ('F', 'function', None, ('Chức năng', 'Function'))):
        v = e.get(k)
        if not v:
            problems.append(f'{key}: no {k} fact'); continue
        need_sources(key, k, v[2])
        fid = f'f.l.{key}.{"o" if k == "A" else "a"}'
        text = {'vi': lab[0] + ': ' + after_colon(v[1]), 'en': lab[1] + ': ' + after_colon(v[0])}
        facts.append({'id': fid, 'about': eid, 'kind': kind, 'relation': rel, 'object': {'vi': vi, 'en': en}, 'text': text, 'depth': 'core',
                      'status': 'cross_checked', 'sources': [{'ref': r} for r in v[2]], 'neighbours': []})
        info.append({'vi': text['vi'], 'en': text['en'], 'facts_in_text': [fid]})
        if k == 'A':
            for t in (v[3] if len(v) > 3 else []):
                if t in marks or t in bone_ids or any(x.startswith(t + '@') for x in marks) or t in {re.sub(r'_[rl]\.', '.', x, count=1) for x in marks}:
                    relations.append({'id': f'r.l.{key}.{t}', 'type': 'attaches_to', 'a': eid, 'b': t, 'depth': 'core', 'fact': fid})
                else:
                    problems.append(f'{key}: relation target {t} is not a landmark or bone of {BR}')
    # the bone region's own checked rows that name it
    seen, extra = set(), []
    for r in b_rel:
        if eid not in (r['a'], r['b']) or not r.get('fact') or r['fact'] in seen: continue
        f = b_facts.get(r['fact'])
        if not f or f.get('status') != 'cross_checked': continue
        seen.add(r['fact'])
        extra.append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]})
    cards.append({'id': eid, 'type': 'ligament', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': draft}, 'home': HOME[key],
                  'also': [], 'text': {'core': info, 'extra': extra}})
    if TIPS.get(key):
        tips_parts[eid] = {'names': {'vi': vi, 'vi_alt': alt, 'en': en}, 'no_rule_line': False,
                           'tips': [dict(t, id=f'{eid}.t{n}', subject=eid) for n, t in enumerate(TIPS[key], 1)]}
    else:
        tips_checked[eid] = D.TIPS_SEARCHED
    if 'la' in e: latin[eid] = e['la']
    bad = [b for b in e.get('bones', []) if b not in bone_ids]
    if bad: problems.append(f'{key}: bones not in the model: {bad}')
    attach[eid] = {'attachments': e['bones']}

# group cards (the textbook joint each set belongs to)
groups_out = {}
for reg, gs in D.TREE.items():
    for gid, gvi, gen, ks in gs:
        if not gid: continue
        jc = b_cards.get(gid)
        if jc:
            gvi, gen = jc['names']['vi'], jc['names']['en']
        elif gid in IDX and not gvi:
            gvi, gen = IDX[gid]['vi'], IDX[gid]['en']
        cid = 'lgg.' + gid.split('.', 1)[-1] if gid.startswith('joint.') else gid
        groups_out[gid] = (cid, gvi, gen)
        cards.append({'id': cid, 'type': 'group', 'names': {'vi': cap(gvi), 'vi_alt': [], 'en': cap(gen), 'vi_draft': bool(jc and jc['names'].get('vi_draft'))},
                      'home': reg, 'also': [], 'text': {'core': [], 'extra': []}})

if problems:
    print('\n'.join(problems))
    sys.exit(1)

lv = report['levels']
write(f'models/{MID}/manifest.json', {
    'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': getattr(D, 'DATA_VERSION', '2026-12-18.1'),   # (raise it in data_<region>.py when the models change: a note's picture of an older one is then drawn again, js/still.js)
    'orientation': bman.get('orientation'), 'bbox': lv['full']['bbox'],
    'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
    'classes': classes(parts),
    'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': bman.get('licence'), 'source': report.get('source'),
    'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0}})
for f, body in (('landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}),
                ('landmark_regions.json', {'version': 1, 'section': MID, 'palette': read(f'models/{BR}/landmark_regions.json').get('palette') if os.path.exists(os.path.join(ROOT, f'models/{BR}/landmark_regions.json')) else read('models/lower_limb/landmark_regions.json')['palette'], 'marks': {}}),
                ('typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none', 'marks': {}})):
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/{f}')):   # (the landmark tool fills these: keep its work)
        write(f'models/{MID}/{f}', body, True)


def layer_children(reg):
    out = []
    for gid, vi, en, ks in D.TREE[reg]:
        kids = ['lig.' + k for k in ks]
        if gid:
            cid, gvi, gen = groups_out[gid]
            # (a tree id is letters, digits, _ and - only: the card id keeps its dot, the tree node links to it)
            out.append({'kind': 'group', 'id': cid.replace('.', '_'), 'label': {'vi': cap(gvi), 'en': cap(gen)}, 'card': cid, 'children': kids})
        else:
            out.extend(kids)
    return out


labels = {n['id']: n['label'] for n in read(f'content/{BR}/tree.json')['nodes']}
for rid in getattr(D, 'MORE_BONE_REGIONS', []):   # (a region node of another bone region, e.g. the larynx)
    if os.path.exists(os.path.join(ROOT, f'content/{rid}/tree.json')):
        for n in read(f'content/{rid}/tree.json')['nodes']:
            labels.setdefault(n['id'], n['label'])
for reg in D.TREE: assert reg in labels, (reg, list(labels))
tree = {'version': 2, 'section': {'id': MID}, 'label': {'vi': D.TITLE[0], 'en': D.TITLE[1]},
        'nodes': [{'kind': 'region', 'id': 'lg_' + r, 'label': labels[r], 'children': [{'kind': 'layer', 'layer': 'ligament', 'children': layer_children(r)}]}
                  for r in labels if r in D.TREE]}
C = f'content/{MID}/'
write(C + 'tree.json', tree)
# cards: keep the landmark cards the landmark tool added
old = read(C + 'cards.json')['cards'] if os.path.exists(os.path.join(ROOT, C + 'cards.json')) else []
write(C + 'cards.json', {'version': 1, 'cards': cards + [c for c in old if c.get('type') == 'landmark']}, compact=True)
write(C + 'facts.json', {'version': 1, 'facts': facts})
write(C + 'tips.json', {'version': 1, 'about': f'memory tips two sources share (tools/ligaments/data_{sys.argv[1]}.py); "checked": the sources looked at where none was found',
                        'parts': tips_parts, 'checked': tips_checked})
if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': f'Ligaments {BR} does not name (tools/ligaments/build_region.py).', 'entities': entities})
write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'where each ligament attaches (its "Chỗ bám" fact)', 'relations': relations, 'notes': []})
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

idx = read('content/index.json')
for c in cards:
    if c['type'] == 'ligament' and (c['id'] not in idx['entities'] or not idx['entities'][c['id']].get('in3d')):
        idx['entities'][c['id']] = {'pack': MID if c['id'] in {x['id'] for x in entities} else idx['entities'].get(c['id'], {}).get('pack', MID),
                                    'layer': 'ligament', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': True}
write('content/index.json', idx, compact=True)

man = read('tools/latin_names/manual.json')
man.update(latin)
with open(os.path.join(ROOT, 'tools/latin_names/manual.json'), 'w', encoding='utf-8') as f:
    # the file's own layout: one sorted key per line
    f.write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in sorted(man.items())) + '\n}\n')

ax = read('tools/soft_landmarks/attach_extra.json')
ax.update(attach)
write('tools/soft_landmarks/attach_extra.json', ax)

for page in ('index.html', 'test.html'):
    s, m, reg = registry(page)
    if not m: continue
    member = {'id': MID, 'status': 'member', 'group': BREG['group'], 'layers': ['ligament'], 'pack': f'content/{MID}/pack.json',
              'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/ligaments_{{level}}.glb',
              'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': getattr(D, 'LAYER_OF', [BR])}
    regions = [r for r in reg['regions'] if r['id'] != MID]
    at = max(i for i, r in enumerate(regions) if r['id'] == BR or BR in (r.get('layer_of') or [])) + 1
    reg['regions'] = regions[:at] + [member] + regions[at:]
    s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
    open(os.path.join(ROOT, page), 'w', encoding='utf-8').write(s)
print(MID, 'parts', len(parts), '| ligaments', len(done), '| new names', len(entities), '| relations', len(relations), '| facts', len(facts))
